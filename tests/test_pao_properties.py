"""Tests for PAO property and standalone ares-pao input generation."""

from __future__ import annotations

from pathlib import Path

import pytest

from ares_tools.ares import config
from ares_tools.cli import main
from ares_tools.core.errors import EXIT_INPUT, InputError

SCF_INPUT = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"


def _model(tmp_path: Path, *extra: str) -> Path:
    model = tmp_path / "model.toml"
    assert (
        main(
            [
                "config",
                "derive",
                "--from",
                str(SCF_INPUT),
                "--task",
                "pao",
                "--pao-interp",
                *extra,
                "-o",
                str(model),
            ]
        )
        == 0
    )
    return model


def _fragment(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "props.toml"
    path.write_text(text, encoding="utf-8")
    return path


def test_pao_run_merges_properties_and_keeps_model_fields(tmp_path):
    model = _model(tmp_path, "--pao-basis", "upf")
    fragment = _fragment(
        tmp_path,
        "[PAO]\nPAOHK = true\nPAODSG = [2, 2, 2]\nPAODSE = [-10, 2, 101]\n",
    )
    output = tmp_path / "properties.toml"

    assert (
        main(
            [
                "pao",
                "run",
                "--from",
                str(model),
                "--pao-file",
                str(fragment),
                "--pao-dos",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    pao = config.load(output)["pao"]
    assert pao["pao_mode"] == "run"
    assert pao["pao_basis"] == "upf"
    assert pao["pao_interp"] is True
    assert pao["pao_hk"] is True
    assert pao["pao_dos"] is True
    assert pao["pao_dos_grid"] == [2, 2, 2]


def test_pao_files_requires_postprocessing_and_strips_projection_keys(tmp_path):
    model = _model(
        tmp_path,
        "--pao-basis",
        "upf",
        "--pao-acbn0",
        "--pao-hubbard-card",
    )
    fragment = _fragment(tmp_path, "[PAO]\nPAOHK = true\n")
    output = tmp_path / "replay.toml"

    assert (
        main(
            [
                "pao",
                "files",
                "--from",
                str(model),
                "--pao-file",
                str(fragment),
                "-o",
                str(output),
            ]
        )
        == 0
    )

    raw = output.read_text(encoding="utf-8")
    assert "PAOMOD = 2" in raw
    assert "PAOHK = true" in raw
    assert "PAOACB" not in raw
    document = config.load(output)
    pao = document["pao"]
    assert document["control"]["calculation"] == "pao"
    assert pao["pao_mode"] == "files"
    assert pao["pao_hk"] is True
    assert "pao_basis" not in pao
    assert "pao_acbn0" not in pao
    assert "pao_hubbard_card" not in pao


def test_pao_run_needs_a_property_task(tmp_path):
    model = _model(tmp_path)
    with pytest.raises(InputError, match="at least one post-processing"):
        config.generate_pao_config(
            source_path=model,
            mode="run",
            output_path=tmp_path / "properties.toml",
        )


def test_pao_files_rejects_fragment_assembly_fields(tmp_path):
    model = _model(tmp_path)
    fragment = _fragment(tmp_path, "[PAO]\nPAOBAS = 1\n")
    with pytest.raises(InputError, match="cannot re-project"):
        config.generate_pao_config(
            source_path=model,
            mode="files",
            pao_fragment_path=fragment,
            output_path=tmp_path / "replay.toml",
        )


def test_pao_files_needs_a_property_task(tmp_path):
    model = _model(tmp_path)
    with pytest.raises(InputError, match="at least one post-processing"):
        config.generate_pao_config(
            source_path=model,
            mode="files",
            output_path=tmp_path / "replay.toml",
        )


def test_pao_run_requires_interp_for_properties(tmp_path):
    model = _model(tmp_path)
    model.write_text(
        model.read_text(encoding="utf-8").replace("PAOINT = true", "PAOINT = false"),
        encoding="utf-8",
    )
    with pytest.raises(InputError, match="requires pao_interp"):
        config.generate_pao_config(
            source_path=model,
            mode="run",
            overrides={"pao_hk": True},
            output_path=tmp_path / "properties.toml",
        )


def test_pao_files_accepts_direct_property_flag_without_fragment(tmp_path):
    model = _model(tmp_path)
    output = tmp_path / "replay.toml"

    assert (
        main(
            [
                "pao",
                "files",
                "--from",
                str(model),
                "--pao-hk",
                "-o",
                str(output),
            ]
        )
        == 0
    )

    pao = config.load(output)["pao"]
    assert pao["pao_mode"] == "files"
    assert pao["pao_hk"] is True


def test_pao_fragment_mode_must_match_subcommand(tmp_path):
    model = _model(tmp_path)
    fragment = _fragment(tmp_path, "[PAO]\nPAOMOD = 1\nPAOHK = true\n")
    with pytest.raises(InputError, match="requires 'files'"):
        config.generate_pao_config(
            source_path=model,
            mode="files",
            pao_fragment_path=fragment,
            output_path=tmp_path / "replay.toml",
        )


def test_pao_fragment_paths_are_rebased_to_output_directory(tmp_path):
    model = _model(tmp_path)
    fragment_dir = tmp_path / "fragment"
    fragment_dir.mkdir()
    (fragment_dir / "kpath.dat").write_text("2\n0 0 0 1\n0.5 0 0 1\n", encoding="utf-8")
    fragment = _fragment(fragment_dir, '[PAO]\nPAOPBD = "kpath.dat"\n')
    output_dir = tmp_path / "output"
    output_dir.mkdir()
    output = output_dir / "replay.toml"

    config.generate_pao_config(
        source_path=model,
        mode="files",
        pao_fragment_path=fragment,
        output_path=output,
    )

    assert config.load(output)["pao"]["pao_pbands"] == "../fragment/kpath.dat"


def test_pao_properties_require_pao_model_source(tmp_path):
    with pytest.raises(InputError, match="calculation = pao"):
        config.generate_pao_config(
            source_path=SCF_INPUT,
            mode="files",
            output_path=tmp_path / "replay.toml",
        )


def test_cli_pao_reports_missing_model(tmp_path, capsys):
    source = tmp_path / "not-pao.toml"
    source.write_text(SCF_INPUT.read_text(encoding="utf-8"), encoding="utf-8")
    assert (
        main(["pao", "files", "--from", str(source), "-o", str(tmp_path / "out.toml")])
        == EXIT_INPUT
    )
    assert "calculation = pao" in capsys.readouterr().err
