"""Tests for the PAO projection, U/V solve and ares-pao property stages."""

from __future__ import annotations

from pathlib import Path

import pytest

from ares_tools.ares import config
from ares_tools.ares.pao import merge_pao_properties, validate_pao_model_intent
from ares_tools.cli import main
from ares_tools.core.errors import EXIT_INPUT, FileIOError, InputError

SCF_INPUT = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"

_LINE_KPOINTS = (
    '[kpoints]\nmode = "line"\nnpoints = 4\npath = [["G", 0.0, 0.0, 0.0], ["X", 0.5, 0.0, 0.0]]\n'
)
_LINE_FRAGMENT = {
    "mode": "line",
    "npoints": 8,
    "path": [["G", 0.0, 0.0, 0.0], ["X", 0.5, 0.0, 0.0]],
}


def _projection(tmp_path: Path) -> Path:
    output = tmp_path / "projection-input.toml"
    assert (
        main(
            [
                "pao",
                "projection",
                "--from",
                str(SCF_INPUT),
                "--pao-basis",
                "upf",
                "--pao-interp",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    return output


def test_pao_projection_generates_from_scf(tmp_path):
    output = tmp_path / "projection.toml"

    assert (
        main(
            [
                "pao",
                "projection",
                "--from",
                str(SCF_INPUT),
                "--pao-basis",
                "upf",
                "--pao-interp",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    raw = output.read_text(encoding="utf-8")
    assert "PAOBAS = 1" in raw
    assert "# " in raw
    document = config.load(output)
    pao = document["pao"]
    assert document["control"]["calculation"] == "pao"
    assert pao["pao_basis"] == "upf"
    assert pao["pao_interp"] is True
    assert not any(key.startswith(("pao_acbn0", "pao_eacbn0", "pao_hk", "pao_dos")) for key in pao)


def test_pao_projection_adds_common_defaults(tmp_path):
    output = tmp_path / "projection.toml"

    assert (
        main(
            [
                "pao",
                "projection",
                "--from",
                str(SCF_INPUT),
                "-o",
                str(output),
            ]
        )
        == 0
    )

    pao = config.load(output)["pao"]
    assert pao["pao_basis"] == "auto"
    assert pao["pao_threshold"] == pytest.approx(0.95)
    assert pao["pao_shift"] == "overlap"
    assert pao["pao_nspinor"] == 1
    text = output.read_text(encoding="utf-8")
    assert "# Basis codes: 0=auto, 1=UPF, 2=generated radial tables." in text


def test_pao_projection_rejects_uv_and_property_fields(tmp_path):
    with pytest.raises(InputError, match="use pao uv"):
        config.derive_config(
            source_path=SCF_INPUT,
            task="pao",
            output_path=tmp_path / "projection.toml",
            pao_options={"pao_acbn0": True},
            pao_intent="projection",
        )
    with pytest.raises(InputError, match="cannot contain property tasks"):
        validate_pao_model_intent({"pao_hk": True}, "projection")


def test_pao_uv_requires_u_v_fields(tmp_path):
    with pytest.raises(InputError, match="requires pao_acbn0"):
        config.derive_config(
            source_path=SCF_INPUT,
            task="pao",
            output_path=tmp_path / "pao_uv.toml",
            pao_options={"pao_interp": True},
            pao_intent="uv",
        )


def test_pao_uv_generates_u_v_stage(tmp_path):
    output = tmp_path / "pao_uv.toml"

    assert (
        main(
            [
                "pao",
                "uv",
                "--from",
                str(SCF_INPUT),
                "--pao-basis",
                "upf",
                "--pao-interp",
                "--pao-acbn0",
                "--pao-eacbn0",
                "--pao-eacbn0-v-cutoff",
                "2.6",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    pao = config.load(output)["pao"]
    assert pao["pao_acbn0"] is True
    assert pao["pao_acbn0_max_iter"] == 1
    assert pao["pao_acbn0_tol"] == pytest.approx(0.0003674932217565499)
    assert pao["pao_acbn0_mixing"] == 1.0
    assert pao["pao_eacbn0"] is True
    assert pao["pao_eacbn0_max_iter"] == 50
    assert pao["pao_eacbn0_tol"] == pytest.approx(0.0003674932217565499)
    assert pao["pao_eacbn0_mixing"] == 1.0
    assert pao["pao_eacbn0_v_cutoff"] == pytest.approx(2.6)
    assert pao["pao_eacbn0_v_init"] == pytest.approx(0.0003674932217565499)
    assert pao["pao_basis"] == "upf"
    assert pao["pao_threshold"] == pytest.approx(0.95)
    assert pao["pao_shift"] == "overlap"
    assert pao["pao_nspinor"] == 1
    assert pao["pao_interp"] is True


def test_pao_uv_rejects_property_tasks():
    with pytest.raises(InputError, match="cannot contain property tasks"):
        validate_pao_model_intent({"pao_acbn0": True, "pao_hk": True}, "uv")


def test_pao_properties_accept_sparse_only():
    pao = merge_pao_properties(
        {"pao_interp": True},
        overrides={"pao_sparse": "save"},
    )

    assert pao["pao_sparse"] == "save"


def test_pao_properties_preserve_sparse_from_source():
    pao = merge_pao_properties(
        {"pao_interp": True, "pao_sparse": "save"},
        overrides={"pao_bands": True},
    )

    assert pao["pao_sparse"] == "save"
    assert pao["pao_bands"] is True


def test_pao_properties_accept_hrs_full_fft_only():
    pao = merge_pao_properties(
        {"pao_interp": True},
        overrides={"pao_hrs_full_fft": True},
    )

    assert pao["pao_hrs_full_fft"] is True


@pytest.mark.parametrize(
    "transform",
    [
        {"pao_efield": [1.0, 0.0, 0.0]},
        {"pao_doubling": [2, 1, 1]},
        {"pao_cut": [True, False, False]},
        {"pao_external_hubbard_u": [0.1, 0.0]},
    ],
)
def test_pao_properties_accept_model_transform_only(transform):
    pao = merge_pao_properties(
        {"pao_interp": True},
        overrides=transform,
    )

    for key, value in transform.items():
        assert pao[key] == value


def test_pao_properties_reject_default_model_transforms_only():
    with pytest.raises(InputError, match="at least one property task"):
        merge_pao_properties(
            {"pao_interp": True},
            overrides={
                "pao_efield": [0.0, 0.0, 0.0],
                "pao_bfield": [0.0, 0.0, 0.0],
                "pao_doubling": [1, 1, 1],
                "pao_cut": [False, False, False],
                "pao_external_hubbard_u": [0.0, 0.0],
            },
        )


def test_pao_properties_treat_sparse_none_as_off():
    with pytest.raises(InputError, match="at least one property task"):
        merge_pao_properties(
            {"pao_interp": True},
            overrides={"pao_sparse": "none"},
        )


@pytest.mark.parametrize(
    ("pao", "intent"),
    [
        ({"pao_sparse": "save"}, "projection"),
        ({"pao_hrs_full_fft": True}, "projection"),
        ({"pao_efield": [1.0, 0.0, 0.0]}, "projection"),
        ({"pao_adaptive": True}, "projection"),
        ({"pao_position_dipoles": True}, "projection"),
        ({"pao_acbn0": True, "pao_sparse": "save"}, "uv"),
        ({"pao_acbn0": True, "pao_doubling": [2, 1, 1]}, "uv"),
    ],
)
def test_pao_model_intent_rejects_standalone_post_processing(pao, intent):
    with pytest.raises(InputError, match="standalone"):
        validate_pao_model_intent(pao, intent)


@pytest.mark.parametrize(
    "pao",
    [
        {"pao_efield": [0.0, 0.0, 0.0]},
        {"pao_doubling": [1, 1, 1]},
        {"pao_cut": [False, False, False]},
        {"pao_external_hubbard_u": [0.0, 0.0]},
    ],
)
def test_pao_model_intent_allows_default_model_transforms(pao):
    validate_pao_model_intent(pao, "projection")


def test_pao_properties_reads_projection_input(tmp_path):
    projection = _projection(tmp_path)
    output = tmp_path / "pao_properties.toml"

    assert (
        main(
            [
                "pao",
                "properties",
                "--from",
                str(projection),
                "--pao-hk",
                "--pao-dos",
                "--pao-dos-grid",
                "2",
                "2",
                "3",
                "--pao-dos-energy",
                "-10",
                "2",
                "101",
                "--pao-temperature-k",
                "300",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    raw = output.read_text(encoding="utf-8")
    assert "PAOHK = true" in raw
    assert "PAOACB" not in raw
    document = config.load(output)
    pao = document["pao"]
    assert set(document) == {"control", "pao"}
    assert document["control"] == {"calculation": "pao", "prefix": "ares", "outdir": "."}
    assert pao["pao_hk"] is True
    assert pao["pao_dos"] is True
    assert pao["pao_dos_grid"] == [2, 2, 3]
    assert pao["pao_dos_energy"] == pytest.approx([-10.0, 2.0, 101.0])
    assert pao["pao_dos_delta"] == pytest.approx(0.01)
    assert pao["pao_temperature_k"] == pytest.approx(300.0)
    assert "pao_basis" not in pao


def test_pao_properties_include_selected_task_defaults(tmp_path):
    projection = _projection(tmp_path)
    output = tmp_path / "pao_properties.toml"

    assert (
        main(
            [
                "pao",
                "properties",
                "--from",
                str(projection),
                "--pao-dos",
                "--pao-optics",
                "--pao-transport",
                "--pao-conductivity",
                "--pao-topology",
                "--pao-doping",
                "1e19",
                "--pao-kappa",
                "--pao-emissivity",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    pao = config.load(output)["pao"]
    assert pao["pao_dos_energy"] == pytest.approx([-10.0, 2.0, 1000.0])
    assert pao["pao_dos_delta"] == pytest.approx(0.01)
    assert pao["pao_optics_energy"] == pytest.approx([0.0, 10.0, 501.0])
    assert pao["pao_optics_eta_ev"] == pytest.approx(0.1)
    assert pao["pao_optics_intrasmear_ev"] == pytest.approx(0.05)
    assert pao["pao_optics_degauss_ev"] == pytest.approx(0.1)
    assert pao["pao_jdos_smeartype"] == "gauss"
    assert pao["pao_transport_energy"] == pytest.approx([-2.0, 2.0, 500.0])
    assert pao["pao_temperature_k"] == pytest.approx(300.0)
    assert pao["pao_tau_fs"] == pytest.approx(10.0)
    assert pao["pao_conductivity_energy"] == pytest.approx([-10.0, 2.0, 1000.0])
    assert pao["pao_conductivity_delta_ev"] == pytest.approx(0.01)
    assert pao["pao_doping_energy"] == pytest.approx([-1.0, 1.0, 1000.0])
    assert pao["pao_topology_mode"] == "berry"
    assert pao["pao_topology_plane"] == "xy"
    assert pao["pao_topology_search"] == [8, 8, 8]
    assert pao["pao_topology_k3"] == pytest.approx(0.0)
    assert "pao_dos_grid" not in pao
    assert "pao_optics_grid" not in pao


def test_pao_properties_need_a_property_task(tmp_path):
    projection = _projection(tmp_path)
    with pytest.raises(InputError, match="at least one property task"):
        config.generate_pao_config(
            source_path=projection,
            output_path=tmp_path / "pao_properties.toml",
        )


def test_pao_properties_generate_sparse_files_mode(tmp_path):
    projection = _projection(tmp_path)
    output = tmp_path / "pao_properties.toml"

    config.generate_pao_config(
        source_path=projection,
        output_path=output,
        overrides={"pao_sparse": "save"},
    )

    pao = config.load(output)["pao"]
    assert pao["pao_sparse"] == "save"
    text = output.read_text(encoding="utf-8")
    assert "# Sparse package codes: 0=off, 1=save, 2=load." in text


def test_pao_properties_can_omit_comments(tmp_path):
    projection = _projection(tmp_path)
    output = tmp_path / "pao_properties.toml"

    config.generate_pao_config(
        source_path=projection,
        output_path=output,
        overrides={"pao_sparse": "save"},
        comments=False,
    )

    text = output.read_text(encoding="utf-8")
    assert "# Sparse package codes:" not in text


def test_pao_properties_require_model_source(tmp_path):
    with pytest.raises(InputError, match="PAO assembly model"):
        config.generate_pao_config(
            source_path=SCF_INPUT,
            output_path=tmp_path / "pao_properties.toml",
        )


def test_pao_properties_accepts_nscf_assembly_source(tmp_path):
    source = tmp_path / "nscf.toml"
    source.write_text(
        "[CTRL]\nCALC = 1\n[PAO]\nPAOBAS = 2\n",
        encoding="utf-8",
    )
    output = tmp_path / "pao_properties.toml"

    config.generate_pao_config(
        source_path=source,
        output_path=output,
        overrides={"pao_hk": True},
    )

    document = config.load(output)
    assert document["control"] == {"calculation": "pao", "prefix": "ares", "outdir": "."}
    assert document["pao"] == {"pao_hk": True}


def test_pao_properties_accepts_pao_without_pao_table(tmp_path):
    source = tmp_path / "pao.toml"
    source.write_text("[CTRL]\nCALC = 10\n", encoding="utf-8")
    output = tmp_path / "pao_properties.toml"

    config.generate_pao_config(
        source_path=source,
        output_path=output,
        overrides={"pao_hk": True},
    )

    document = config.load(output)
    assert document["control"] == {"calculation": "pao", "prefix": "ares", "outdir": "."}
    assert document["pao"] == {"pao_hk": True}


def test_pao_properties_reject_removed_pao_keys(tmp_path):
    source = tmp_path / "old.toml"
    source.write_text("[CTRL]\nCALC = 10\n[PAO]\nPAOMOD = 1\n", encoding="utf-8")

    with pytest.raises(InputError, match="removed ARES2026 key"):
        config.generate_pao_config(
            source_path=source,
            output_path=tmp_path / "pao_properties.toml",
            overrides={"pao_hk": True},
        )


def test_pao_properties_reject_files_work_source(tmp_path):
    source = tmp_path / "files.toml"
    source.write_text("[CTRL]\nCALC = 10\n[PAO]\nPAOHK = true\n", encoding="utf-8")

    with pytest.raises(InputError, match="assembly source"):
        config.generate_pao_config(
            source_path=source,
            output_path=tmp_path / "pao_properties.toml",
            overrides={"pao_dos": True},
        )


def test_pao_properties_require_line_kpoints_for_bands(tmp_path):
    projection = _projection(tmp_path)

    with pytest.raises(InputError, match="pao_bands requires a line"):
        config.generate_pao_config(
            source_path=projection,
            output_path=tmp_path / "pao_properties.toml",
            overrides={"pao_bands": True},
        )


def test_pao_properties_accept_core_direct_flags(tmp_path):
    projection = _projection(tmp_path)
    output = tmp_path / "pao_properties.toml"

    assert (
        main(
            [
                "pao",
                "properties",
                "--from",
                str(projection),
                "--pao-fermi-surface",
                "0.1",
                "0.2",
                "--pao-topology",
                "--pao-topology-mode",
                "weyl",
                "--pao-topology-grid",
                "4",
                "4",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    pao = config.load(output)["pao"]
    assert pao["pao_fermi_surface"] == pytest.approx([0.1, 0.2])
    assert pao["pao_topology"] is True
    assert pao["pao_topology_mode"] == "weyl"
    assert pao["pao_topology_grid"] == [4, 4]


def test_pao_properties_rebase_direct_paths(tmp_path, monkeypatch):
    projection = _projection(tmp_path)
    (tmp_path / "kpath.dat").write_text("2\n0 0 0 1\n0.5 0 0 1\n", encoding="utf-8")
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    output = output_dir / "pao_properties.toml"
    monkeypatch.chdir(tmp_path)

    config.generate_pao_config(
        source_path=projection,
        overrides={"pao_pbands": "kpath.dat"},
        output_path=output,
    )

    document = config.load(output)
    assert document["control"] == {"calculation": "pao", "prefix": "ares", "outdir": ".."}
    assert document["pao"]["pao_pbands"] == "../kpath.dat"


def test_pao_properties_write_only_control_pao_and_optional_kpoints(tmp_path):
    source = tmp_path / "model.toml"
    source.write_text(
        '[control]\ncalculation = "pao"\nprefix = "si"\noutdir = "run"\n'
        '[pao]\npao_basis = "upf"\n' + _LINE_KPOINTS,
        encoding="utf-8",
    )
    output = tmp_path / "pao_properties.toml"

    config.generate_pao_config(
        source_path=source,
        output_path=output,
        overrides={"pao_hk": True},
    )

    document = config.load(output)
    assert set(document) == {"control", "pao"}
    assert document["control"] == {"calculation": "pao", "prefix": "si", "outdir": "run"}
    assert document["pao"] == {"pao_hk": True}
    assert config.check_config(output).ok

    config.generate_pao_config(
        source_path=source,
        output_path=output,
        overrides={"pao_bands": True},
        force=True,
    )

    document = config.load(output)
    assert set(document) == {"control", "pao", "kpoints"}
    assert document["kpoints"]["mode"] == "line"
    assert document["kpoints"]["npoints"] == 4
    assert config.check_config(output).ok


def test_pao_properties_output_uses_uppercase_keys_and_numeric_enums(tmp_path):
    source = tmp_path / "model.toml"
    source.write_text(
        '[control]\ncalculation = "pao"\nprefix = "si"\noutdir = "run"\n[pao]\npao_basis = "upf"\n',
        encoding="utf-8",
    )
    output = tmp_path / "pao_properties.toml"

    config.generate_pao_config(
        source_path=source,
        output_path=output,
        overrides={"pao_bands": True},
        kpoints_fragment=_LINE_FRAGMENT,
    )

    text = output.read_text(encoding="utf-8")
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", "[")) or "=" not in stripped:
            continue
        key = stripped.split("=", 1)[0].strip()
        assert key == key.upper(), key
    assert "CALC = 10" in text
    assert "KMODE = 4" in text


def test_pao_properties_rebase_source_outdir_and_defaults(tmp_path):
    source_dir = tmp_path / "work"
    source_dir.mkdir()
    source = source_dir / "model.toml"
    source.write_text(
        '[control]\ncalculation = "pao"\nprefix = "si"\noutdir = "run"\n[pao]\npao_basis = "upf"\n',
        encoding="utf-8",
    )
    output_dir = tmp_path / "elsewhere"
    output_dir.mkdir()
    output = output_dir / "pao_properties.toml"

    config.generate_pao_config(
        source_path=source,
        output_path=output,
        overrides={"pao_hk": True},
    )

    document = config.load(output)
    assert document["control"]["prefix"] == "si"
    assert (output_dir / document["control"]["outdir"]).resolve() == (source_dir / "run").resolve()

    default_source = source_dir / "default.toml"
    default_source.write_text(
        '[control]\ncalculation = "pao"\n[pao]\npao_basis = "upf"\n',
        encoding="utf-8",
    )
    config.generate_pao_config(
        source_path=default_source,
        output_path=output,
        overrides={"pao_hk": True},
        force=True,
    )

    document = config.load(output)
    assert document["control"] == {"calculation": "pao", "prefix": "ares", "outdir": "../work"}


def test_pao_properties_bands_read_live_snapshot_kpoints(tmp_path):
    source_dir = tmp_path / "work"
    outdir = source_dir / "run"
    outdir.mkdir(parents=True)
    (outdir / "si.input.toml").write_text(
        '[control]\ncalculation = "pao"\nprefix = "si"\noutdir = "run"\n' + _LINE_KPOINTS,
        encoding="utf-8",
    )
    source = source_dir / "model.toml"
    source.write_text(
        '[control]\nprefix = "si"\noutdir = "run"\n[pao]\npao_basis = "upf"\n',
        encoding="utf-8",
    )
    output = source_dir / "pao_properties.toml"

    config.generate_pao_config(
        source_path=source,
        output_path=output,
        overrides={"pao_bands": True},
    )

    document = config.load(output)
    assert document["kpoints"]["mode"] == "line"
    assert document["kpoints"]["npoints"] == 4


def test_pao_properties_accept_direct_kpoints_for_bands(tmp_path):
    source = tmp_path / "model.toml"
    source.write_text(
        '[control]\ncalculation = "pao"\nprefix = "si"\noutdir = "run"\n[pao]\npao_basis = "upf"\n',
        encoding="utf-8",
    )
    output = tmp_path / "pao_properties.toml"

    config.generate_pao_config(
        source_path=source,
        output_path=output,
        overrides={"pao_bands": True},
        kpoints_fragment=_LINE_FRAGMENT,
    )

    document = config.load(output)
    assert document["control"]["calculation"] == "pao"
    assert document["kpoints"]["mode"] == "line"
    assert document["kpoints"]["npoints"] == 8


def test_pao_properties_explicit_kpoints_override_source(tmp_path):
    source = tmp_path / "model.toml"
    source.write_text(
        '[control]\ncalculation = "pao"\nprefix = "si"\noutdir = "run"\n'
        '[pao]\npao_basis = "upf"\n'
        '[kpoints]\nmode = "gamma"\n',
        encoding="utf-8",
    )
    output = tmp_path / "pao_properties.toml"

    config.generate_pao_config(
        source_path=source,
        output_path=output,
        overrides={"pao_bands": True},
        kpoints_fragment=_LINE_FRAGMENT,
    )

    assert config.load(output)["kpoints"]["mode"] == "line"


def test_pao_properties_read_kpoints_fragment_file(tmp_path):
    source = tmp_path / "model.toml"
    source.write_text(
        '[control]\ncalculation = "pao"\nprefix = "si"\noutdir = "run"\n[pao]\npao_basis = "upf"\n',
        encoding="utf-8",
    )
    fragment = tmp_path / "band-path.toml"
    fragment.write_text(_LINE_KPOINTS, encoding="utf-8")
    output = tmp_path / "pao_properties.toml"

    config.generate_pao_config(
        source_path=source,
        output_path=output,
        overrides={"pao_bands": True},
        kpoints_path=fragment,
    )

    assert config.load(output)["kpoints"]["npoints"] == 4

    with pytest.raises(FileIOError, match="overwrite an input file"):
        config.generate_pao_config(
            source_path=source,
            output_path=fragment,
            overrides={"pao_bands": True},
            kpoints_path=fragment,
        )


def test_pao_properties_reject_kpoints_without_bands(tmp_path):
    source = tmp_path / "model.toml"
    source.write_text(
        '[control]\ncalculation = "pao"\nprefix = "si"\noutdir = "run"\n[pao]\npao_basis = "upf"\n',
        encoding="utf-8",
    )

    with pytest.raises(InputError, match="only used with pao_bands"):
        config.generate_pao_config(
            source_path=source,
            output_path=tmp_path / "pao_properties.toml",
            overrides={"pao_hk": True},
            kpoints_fragment=_LINE_FRAGMENT,
        )


def test_pao_properties_reject_non_line_explicit_kpoints(tmp_path):
    source = tmp_path / "model.toml"
    source.write_text(
        '[control]\ncalculation = "pao"\nprefix = "si"\noutdir = "run"\n[pao]\npao_basis = "upf"\n',
        encoding="utf-8",
    )

    with pytest.raises(InputError, match="pao_bands requires a line"):
        config.generate_pao_config(
            source_path=source,
            output_path=tmp_path / "pao_properties.toml",
            overrides={"pao_bands": True},
            kpoints_fragment={"mode": "gamma"},
        )


@pytest.mark.parametrize(
    "snapshot",
    [
        None,
        '[control]\nprefix = "si"\noutdir = "run"\n[kpoints]\nmode = "gamma"\n',
    ],
)
def test_pao_properties_bands_reject_non_line_or_missing_snapshot(tmp_path, snapshot):
    source_dir = tmp_path / "work"
    outdir = source_dir / "run"
    outdir.mkdir(parents=True)
    if snapshot is not None:
        (outdir / "si.input.toml").write_text(snapshot, encoding="utf-8")
    source = source_dir / "model.toml"
    source.write_text(
        '[control]\nprefix = "si"\noutdir = "run"\n[pao]\npao_basis = "upf"\n',
        encoding="utf-8",
    )

    with pytest.raises(InputError, match="pao_bands requires a line"):
        config.generate_pao_config(
            source_path=source,
            output_path=source_dir / "pao_properties.toml",
            overrides={"pao_bands": True},
        )


def test_pao_properties_refuse_snapshot_output_path(tmp_path):
    source_dir = tmp_path / "work"
    outdir = source_dir / "run"
    outdir.mkdir(parents=True)
    source = source_dir / "model.toml"
    source.write_text(
        '[control]\ncalculation = "pao"\nprefix = "si"\noutdir = "run"\n[pao]\npao_basis = "upf"\n',
        encoding="utf-8",
    )

    with pytest.raises(FileIOError, match="source run snapshot"):
        config.generate_pao_config(
            source_path=source,
            output_path=outdir / "si.input.toml",
            overrides={"pao_hk": True},
        )

    assert list(outdir.iterdir()) == []


def test_pao_properties_only_notice_unknown_fields_in_written_blocks(tmp_path):
    source = tmp_path / "model.toml"
    source.write_text(
        '[control]\ncalculation = "pao"\nprefix = "si"\noutdir = "run"\n'
        "[system]\nfuture_option = 1\n"
        '[pao]\npao_basis = "upf"\npao_future = 2\n',
        encoding="utf-8",
    )

    _document, notices = config.build_pao_config(
        source_path=source,
        output_path=tmp_path / "pao_properties.toml",
        overrides={"pao_hk": True},
    )

    assert not any("system.future_option" in notice for notice in notices)
    assert "unknown field 'pao.pao_future' preserved" in notices


def test_pao_properties_do_not_accept_program_target(tmp_path, capsys):
    projection = _projection(tmp_path)
    assert (
        main(
            [
                "pao",
                "properties",
                "--from",
                str(projection),
                "--program",
                "ares",
                "-o",
                str(tmp_path / "out.toml"),
            ]
        )
        != 0
    )
    assert "unrecognized arguments: --program" in capsys.readouterr().err


def test_cli_pao_properties_reports_missing_projection(tmp_path, capsys):
    source = tmp_path / "not-pao.toml"
    source.write_text(SCF_INPUT.read_text(encoding="utf-8"), encoding="utf-8")
    assert (
        main(
            [
                "pao",
                "properties",
                "--from",
                str(source),
                "-o",
                str(tmp_path / "out.toml"),
            ]
        )
        == EXIT_INPUT
    )
    assert "PAO assembly model" in capsys.readouterr().err


def test_cli_pao_properties_accepts_line_kpoints(tmp_path):
    projection = _projection(tmp_path)
    output = tmp_path / "pao_properties.toml"

    assert (
        main(
            [
                "pao",
                "properties",
                "--from",
                str(projection),
                "--pao-bands",
                "--kpoints",
                "line",
                "--path",
                "G:0,0,0;X:0.5,0,0",
                "--npoints",
                "8",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    document = config.load(output)
    assert document["control"]["calculation"] == "pao"
    assert document["kpoints"]["mode"] == "line"
    assert document["kpoints"]["npoints"] == 8


def test_cli_pao_properties_accepts_kpoints_fragment_file(tmp_path):
    projection = _projection(tmp_path)
    fragment = tmp_path / "band-path.toml"
    fragment.write_text(_LINE_KPOINTS, encoding="utf-8")
    output = tmp_path / "pao_properties.toml"

    assert (
        main(
            [
                "pao",
                "properties",
                "--from",
                str(projection),
                "--pao-bands",
                "--kpoints",
                str(fragment),
                "-o",
                str(output),
            ]
        )
        == 0
    )

    assert config.load(output)["kpoints"]["npoints"] == 4


def test_cli_pao_properties_rejects_non_line_kpoints_mode(tmp_path, capsys):
    projection = _projection(tmp_path)

    assert (
        main(
            [
                "pao",
                "properties",
                "--from",
                str(projection),
                "--pao-bands",
                "--kpoints",
                "gamma",
                "-o",
                str(tmp_path / "pao_properties.toml"),
            ]
        )
        == EXIT_INPUT
    )
    assert "only supports --kpoints line" in capsys.readouterr().err


def test_pao_emissivity_alone_is_valid_property_task(tmp_path):
    source = _projection(tmp_path)
    output = tmp_path / "pao_emissivity.toml"

    assert (
        main(
            [
                "pao",
                "properties",
                "--from",
                str(source),
                "--pao-emissivity",
                "-o",
                str(output),
            ]
        )
        == 0
    )
    parsed = config.load(output)
    assert parsed["pao"]["pao_emissivity"] is True
    assert "pao_optics_energy" in parsed["pao"]


def test_validate_pao_properties_rejects_invalid_parameters():
    from ares_tools.ares.pao import validate_pao_properties

    validate_pao_properties({"pao_hk": True, "pao_dos_energy": [-1.0, 1.0, 100.0]})
    with pytest.raises(InputError, match="minimum"):
        validate_pao_properties({"pao_hk": True, "pao_dos_energy": [1.0, -1.0, 100.0]})
    with pytest.raises(InputError, match="integer >= 2"):
        validate_pao_properties({"pao_hk": True, "pao_dos_energy": [-1.0, 1.0, 10.5]})
    with pytest.raises(InputError, match="positive finite"):
        validate_pao_properties({"pao_hk": True, "pao_dos_delta": 0.0})
    with pytest.raises(InputError, match="positive finite"):
        validate_pao_properties({"pao_hk": True, "pao_tau_fs": -1.0})
    with pytest.raises(InputError, match="unsupported pao_jdos_smeartype"):
        validate_pao_properties({"pao_hk": True, "pao_jdos_smeartype": "cosine"})
    with pytest.raises(InputError, match="unknown PAO parameter"):
        validate_pao_properties({"pao_hk": True}, unknown_source={"pao_future": 1})
