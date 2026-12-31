"""ARES report parsing, run context, and artifact discovery tests."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from ares_tools.ares.artifacts import detect_data_prefix, inspect_payload, inspect_run
from ares_tools.core.errors import (
    EXIT_ARTIFACT,
    EXIT_IO,
    ArtifactError,
    FileIOError,
    InputError,
)

FIXTURE_RUN = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma"


def _copy_fixture(tmp_path: Path) -> Path:
    run = tmp_path / "run"
    shutil.copytree(FIXTURE_RUN, run)
    return run


def _report(**overrides: object) -> dict[str, object]:
    report: dict[str, object] = {
        "schema": 1,
        "calculation": "scf",
        "status": "completed",
        "summary": {"converged": True},
        "artifacts": [],
    }
    report.update(overrides)
    return report


def _write_run(
    tmp_path: Path,
    *,
    report: dict[str, object] | None = None,
    report_name: str = "ares.json",
    config_text: str = "[control]\n",
    extra_files: tuple[str, ...] = (),
) -> Path:
    run = tmp_path / "run"
    run.mkdir(parents=True, exist_ok=True)
    (run / "ares.toml").write_text(config_text, encoding="utf-8")
    if report is not None:
        report_path = run / report_name
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report), encoding="utf-8")
    for name in extra_files:
        path = run / name
        if name.endswith("/"):
            path.mkdir(parents=True, exist_ok=True)
        elif not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("", encoding="utf-8")
    return run


def test_inspect_real_fixture():
    context = inspect_run(FIXTURE_RUN)

    assert context.directory == FIXTURE_RUN.resolve()
    assert context.config == (FIXTURE_RUN / "ares.toml").resolve()
    assert context.report == (FIXTURE_RUN / "ares.json").resolve()
    assert context.prefix == "ares"
    assert context.outdir == FIXTURE_RUN.resolve()
    assert context.calculation == "scf"
    assert context.status == "completed"
    assert context.converged is True
    assert context.nkpoints == 1
    assert context.nbands == 8
    assert context.nspin == 1
    assert context.fermi_energy_ha == pytest.approx(0.29305229735446225)
    assert [artifact.kind for artifact in context.artifacts] == [
        "log",
        "report",
        "steps",
        "other",
        "eigen",
        "other",
    ]
    assert [artifact.exists for artifact in context.artifacts] == [
        False,
        True,
        True,
        True,
        True,
        False,
    ]
    assert context.artifacts[3].path == FIXTURE_RUN.resolve()


def test_inspect_payload_is_schema_1_with_absolute_paths():
    payload = inspect_payload(inspect_run(FIXTURE_RUN))

    assert list(payload) == [
        "schema",
        "directory",
        "config",
        "report",
        "calculation",
        "status",
        "converged",
        "prefix",
        "outdir",
        "nkpoints",
        "nbands",
        "nspin",
        "artifacts",
    ]
    assert payload["schema"] == 1
    for key in ("directory", "config", "report", "outdir"):
        assert Path(str(payload[key])).is_absolute()
    assert payload["artifacts"][0] == {
        "kind": "log",
        "path": str((FIXTURE_RUN / "ares.log").resolve()),
        "exists": False,
    }


def test_inspect_defaults_to_current_directory(tmp_path, monkeypatch):
    run = _copy_fixture(tmp_path)
    monkeypatch.chdir(run)

    context = inspect_run()

    assert context.directory == run.resolve()
    assert context.config == (run / "ares.toml").resolve()
    assert context.report == (run / "ares.json").resolve()


def test_inspect_does_not_scan_directory_for_unlisted_artifacts(tmp_path):
    run = _copy_fixture(tmp_path)
    (run / "ares.bands.dat").write_text("not listed", encoding="utf-8")

    context = inspect_run(run)

    assert all(artifact.kind != "bands" for artifact in context.artifacts)
    assert [artifact.kind for artifact in context.artifacts] == [
        "log",
        "report",
        "steps",
        "other",
        "eigen",
        "other",
    ]


def test_inspect_uses_report_not_log_for_scientific_fields(tmp_path):
    run = _copy_fixture(tmp_path)
    (run / "ares.log").write_text(
        "calculation: bands\nstatus: failed\nconverged: false\n",
        encoding="utf-8",
    )

    context = inspect_run(run)

    assert context.calculation == "scf"
    assert context.status == "completed"
    assert context.converged is True
    assert context.artifacts[0].kind == "log"
    assert context.artifacts[0].exists is True


def test_prefix_and_outdir_from_config(tmp_path):
    run = _write_run(
        tmp_path,
        config_text='[control]\nprefix = "custom"\noutdir = "work"\n',
        report=_report(),
        report_name="work/custom.json",
    )

    context = inspect_run(run)

    assert context.prefix == "custom"
    assert context.outdir == (run / "work").resolve()
    assert context.report == (run / "work" / "custom.json").resolve()


def test_prefix_and_outdir_overrides_take_precedence(tmp_path):
    run = _write_run(
        tmp_path,
        config_text='[control]\nprefix = "from_config"\noutdir = "from_config"\n',
        report=_report(),
        report_name="work/other.json",
    )

    context = inspect_run(run, prefix="other", outdir="work")

    assert context.prefix == "other"
    assert context.outdir == (run / "work").resolve()
    assert context.report == (run / "work" / "other.json").resolve()


def test_explicit_config_uses_cwd_and_config_directory_for_outdir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config_dir = tmp_path / "config"
    run_dir = tmp_path / "run"
    config_dir.mkdir()
    run_dir.mkdir()
    (config_dir / "ares.toml").write_text("[control]\n", encoding="utf-8")
    (config_dir / "ares.json").write_text(
        json.dumps(_report(artifacts=["data.txt"])),
        encoding="utf-8",
    )
    (config_dir / "data.txt").write_text("", encoding="utf-8")

    context = inspect_run(run_dir, config="config/ares.toml")

    assert context.directory == run_dir.resolve()
    assert context.config == (config_dir / "ares.toml").resolve()
    assert context.outdir == config_dir.resolve()
    assert context.report == (config_dir / "ares.json").resolve()
    assert context.artifacts[0].path == (config_dir / "data.txt").resolve()


def test_running_report_converged_and_counts_are_null(tmp_path):
    run = _write_run(
        tmp_path,
        report=_report(status="running", summary={"converged": None}),
    )

    context = inspect_run(run)

    assert context.status == "running"
    assert context.converged is None
    assert context.nkpoints is None
    assert context.nbands is None
    assert context.nspin is None


def test_unknown_report_fields_are_ignored(tmp_path):
    run = _write_run(
        tmp_path,
        report=_report(
            future_top_level={"ignored": True},
            system={"future_system": 1},
        ),
    )

    context = inspect_run(run)

    assert context.calculation == "scf"
    assert context.status == "completed"
    assert context.nkpoints is None


def test_artifact_kind_mapping(tmp_path):
    artifacts = [
        "ares.json",
        "ares.log",
        "ares.steps",
        "ares.eigen.dat",
        "ares.bands.proj.dat",
        "ares.bands.dat",
        "ares.dos.dat",
        "ares.pdos.dat",
        "ares.optics.dat",
        "ares.relax.json",
        "state/",
    ]
    run = _write_run(tmp_path, report=_report(artifacts=artifacts), extra_files=tuple(artifacts))

    context = inspect_run(run)

    assert [artifact.kind for artifact in context.artifacts] == [
        "report",
        "log",
        "steps",
        "eigen",
        "bands_projection",
        "bands",
        "dos",
        "pdos",
        "optics",
        "other",
        "other",
    ]
    assert all(artifact.exists for artifact in context.artifacts)


def test_artifact_kind_mapping_for_current_ares_outputs(tmp_path):
    artifacts = [
        "ares.input.toml",
        "ares.pao.json",
        "ares.pao.log",
    ]
    run = _write_run(tmp_path, report=_report(artifacts=artifacts), extra_files=tuple(artifacts))

    context = inspect_run(run)

    assert [artifact.kind for artifact in context.artifacts] == [
        "input_snapshot",
        "pao_model",
        "pao_log",
    ]
    assert all(artifact.exists for artifact in context.artifacts)


def test_missing_report_is_an_artifact_error(tmp_path):
    run = _write_run(tmp_path, report=None)
    report_path = (run / "ares.json").resolve()

    with pytest.raises(ArtifactError) as error:
        inspect_run(run)

    assert error.value.exit_code == EXIT_ARTIFACT
    assert f"ARES report not found: {report_path}" in str(error.value)


def test_unsupported_report_schema_is_an_artifact_error(tmp_path):
    run = _write_run(tmp_path, report=_report(schema=2))

    with pytest.raises(ArtifactError, match="unsupported schema 2") as error:
        inspect_run(run)

    assert error.value.exit_code == EXIT_ARTIFACT


def test_invalid_report_json_is_an_artifact_error(tmp_path):
    run = _write_run(tmp_path, report=None)
    (run / "ares.json").write_text("{not json", encoding="utf-8")

    with pytest.raises(ArtifactError, match="invalid JSON") as error:
        inspect_run(run)

    assert error.value.exit_code == EXIT_ARTIFACT


def test_report_must_be_a_json_object(tmp_path):
    run = _write_run(tmp_path, report=[])

    with pytest.raises(ArtifactError, match="expected a JSON object"):
        inspect_run(run)


@pytest.mark.parametrize(
    "field",
    ["schema", "calculation", "status", "summary", "artifacts"],
)
def test_report_missing_required_fields(tmp_path, field):
    report = _report()
    report.pop(field)
    run = _write_run(tmp_path, report=report)

    with pytest.raises(ArtifactError) as error:
        inspect_run(run)

    assert error.value.exit_code == EXIT_ARTIFACT
    assert f"missing required field '{field}'" in str(error.value)


def test_report_missing_converged_field(tmp_path):
    run = _write_run(tmp_path, report=_report(summary={}))

    with pytest.raises(ArtifactError) as error:
        inspect_run(run)

    assert "missing required field 'summary.converged'" in str(error.value)


@pytest.mark.parametrize(
    ("report", "message"),
    [
        (_report(status="queued"), "field 'status' must be one of"),
        (_report(calculation=""), "field 'calculation' must be a non-empty string"),
        (_report(summary={"converged": "yes"}), "must be a boolean or null"),
        (_report(artifacts=[1]), "must be a non-empty path string"),
    ],
)
def test_invalid_report_fields(tmp_path, report, message):
    run = _write_run(tmp_path, report=report)

    with pytest.raises(ArtifactError, match=message):
        inspect_run(run)


def test_missing_configuration_is_an_io_error(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "ares.json").write_text(json.dumps(_report()), encoding="utf-8")

    with pytest.raises(FileIOError) as error:
        inspect_run(run)

    assert error.value.exit_code == EXIT_IO
    assert "cannot read configuration file" in str(error.value)


def test_config_prefix_must_be_a_nonempty_string(tmp_path):
    run = _write_run(tmp_path, config_text="[control]\nprefix = 1\n", report=_report())

    with pytest.raises(InputError, match=r"field 'control.prefix' must be a non-empty string"):
        inspect_run(run)


def test_empty_override_is_an_input_error(tmp_path):
    run = _write_run(tmp_path, report=_report())

    with pytest.raises(InputError, match="prefix override must be a non-empty string"):
        inspect_run(run, prefix="")


def test_detect_data_prefix_reads_config_prefix(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    (run / "ares.toml").write_text('[control]\nPREFIX = "si2"\n', encoding="utf-8")

    assert detect_data_prefix(run) == ("si2", ())


def test_detect_data_prefix_scans_directory(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "si2.bands.dat").write_text("data", encoding="utf-8")
    (out / "si2.eigen.dat").write_text("data", encoding="utf-8")

    assert detect_data_prefix(tmp_path / "run", outdir=out) == ("si2", ())


def test_detect_data_prefix_handles_current_pao_sidecars(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    for name in (
        "si2.bands.dat",
        "si2.pao.json",
        "si2.pao.log",
        "si2.input.toml",
    ):
        (out / name).write_text("data", encoding="utf-8")

    assert detect_data_prefix(tmp_path / "run", outdir=out) == ("si2", ())


def test_detect_data_prefix_reports_multiple_prefixes(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "alpha.bands.dat").write_text("data", encoding="utf-8")
    (out / "beta.bands.dat").write_text("data", encoding="utf-8")

    assert detect_data_prefix(tmp_path / "run", outdir=out) == (
        None,
        ("alpha", "beta"),
    )


def test_inspect_classifies_report_pao_artifacts(tmp_path):
    run = _write_run(
        tmp_path,
        report=_report(
            calculation="pao",
            artifacts=["ares.pao.dos.dat", "ares.pao.bands.eigen.dat"],
        ),
        extra_files=("ares.pao.dos.dat", "ares.pao.bands.eigen.dat"),
    )

    context = inspect_run(run)
    kinds = [artifact.kind for artifact in context.artifacts if artifact.path.suffix == ".dat"]
    assert "pao_dos" in kinds
    assert "pao_eigen" in kinds


def test_resolve_result_root_merges_pao_snapshot(tmp_path):
    from ares_tools.ares.artifacts import resolve_result_root

    run = tmp_path / "run"
    run.mkdir()
    cfg = run / "ares.toml"
    cfg.write_text(
        '[control]\ncalculation = "pao"\nprefix = "si"\noutdir = "."\n',
        encoding="utf-8",
    )
    (run / "si.input.toml").write_text(
        '[control]\ncalculation = "pao"\nprefix = "si"\noutdir = "."\n'
        '[pao]\npao_conductivity = true\npao_conductivity_components = ["xx"]\n',
        encoding="utf-8",
    )
    root = resolve_result_root(run, config=cfg)
    assert root.document is not None
    pao = root.document["pao"]
    assert pao["pao_conductivity"] is True
    assert pao["pao_conductivity_components"] == ["xx"]


def test_resolve_data_source_explicit_file_uses_file_location_for_report(tmp_path):
    from ares_tools.ares.artifacts import resolve_data_source

    other = tmp_path / "other"
    other.mkdir()
    bands_file = other / "other.bands.dat"
    bands_file.write_text("data", encoding="utf-8")
    (other / "other.json").write_text(
        json.dumps(
            _report(
                calculation="bands",
                summary={"converged": True, "fermi_energy_ha": -0.25},
            )
        ),
        encoding="utf-8",
    )
    cfg = tmp_path / "ares.toml"
    cfg.write_text('[control]\nprefix = "local"\noutdir = "."\n', encoding="utf-8")

    source = resolve_data_source(
        tmp_path,
        config=cfg,
        file=bands_file,
        kinds=("bands",),
    )
    assert source.prefix == "other"
    assert source.outdir == other.resolve()
    assert source.report == (other / "other.json").resolve()
    assert source.fermi_energy_ha == pytest.approx(-0.25)
