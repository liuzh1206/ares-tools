"""ARES input configuration loading tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from ares_tools.ares import config
from ares_tools.core.errors import EXIT_INPUT, EXIT_IO, FileIOError, InputError

FIXTURE_INPUT = Path(__file__).parent / "fixtures" / "ares_runs" / "scf_si_gamma" / "ares.toml"
BANDS_INPUT = Path(__file__).parent / "fixtures" / "ares_runs" / "bands_si_gamma" / "ares.toml"


def test_load_normalizes_real_ares_input():
    document = config.load(FIXTURE_INPUT)

    assert document["control"] == {"structure": "POSCAR", "compute_stress": True}
    assert document["system"]["occupations"] == "smearing"
    assert document["system"]["smearing"] == "gaussian"
    assert document["system"]["input_dft"] == "lda"
    assert document["electrons"]["startingwfc"] == "atomic+random"
    assert document["kpoints"] == {"mode": "gamma"}


def test_load_accepts_uppercase_names_and_numeric_enums(tmp_path):
    path = tmp_path / "ares.toml"
    path.write_text('[CTRL]\nCALC = 0\nPREFIX = "sample"\n', encoding="utf-8")

    document = config.load(path)

    assert document == {"control": {"calculation": "scf", "prefix": "sample"}}


def test_load_accepts_lowercase_names_and_string_enum_values(tmp_path):
    path = tmp_path / "ares.toml"
    path.write_text(
        "[control]\n"
        'calculation = "relax"\n'
        "[kpoints]\n"
        'mode = "gamma"\n'
        "[output]\n"
        'rho_formats = ["xsf", "aresbin"]\n',
        encoding="utf-8",
    )

    document = config.load(path)

    assert document == {
        "control": {"calculation": "relax"},
        "kpoints": {"mode": "gamma"},
        "output": {"rho_formats": ["xsf", "aresbin"]},
    }


def test_load_accepts_ares_mixed_type_line_path():
    document = config.load(BANDS_INPUT)

    assert document["kpoints"] == {
        "mode": "line",
        "npoints": 4,
        "path": [
            ["G", 0.0, 0.0, 0.0],
            [0.5, 0.0, 0.5],
            ["L", 0.5, 0.5, 0.5],
        ],
    }


def test_load_still_rejects_an_invalid_array_after_mixed_type_fallback(tmp_path):
    path = tmp_path / "ares.toml"
    path.write_text(
        '[kpoints]\npath = [["G", 0, 0, 0]]\nbad = [1, , 2]\n',
        encoding="utf-8",
    )

    with pytest.raises(InputError, match="invalid TOML"):
        config.load(path)


def test_load_missing_file_is_an_io_error(tmp_path):
    path = tmp_path / "missing.toml"

    with pytest.raises(FileIOError) as error:
        config.load(path)

    assert error.value.exit_code == EXIT_IO
    assert "cannot read configuration file" in str(error.value)
    assert str(path) in str(error.value)


def test_load_invalid_utf8_is_an_input_error(tmp_path):
    path = tmp_path / "ares.toml"
    path.write_bytes(b"\xff\xfe")

    with pytest.raises(InputError) as error:
        config.load(path)

    assert error.value.exit_code == EXIT_INPUT
    assert "not valid UTF-8" in str(error.value)


def test_load_invalid_toml_is_an_input_error(tmp_path):
    path = tmp_path / "ares.toml"
    path.write_text("[control\n", encoding="utf-8")

    with pytest.raises(InputError) as error:
        config.load(path)

    assert error.value.exit_code == EXIT_INPUT
    assert "invalid TOML" in str(error.value)
    assert str(path) in str(error.value)


def test_load_vocabulary_error_identifies_the_configuration_file(tmp_path):
    path = tmp_path / "ares.toml"
    path.write_text("[system]\noccupations = 99\n", encoding="utf-8")

    with pytest.raises(InputError) as error:
        config.load(path)

    message = str(error.value)
    assert str(path) in message
    assert "unknown code 99" in message


def test_load_does_not_modify_the_source(tmp_path):
    path = tmp_path / "ares.toml"
    path.write_text('[control]\nprefix = "keep"\n', encoding="utf-8")
    before = path.read_bytes()

    config.load(path)

    assert path.read_bytes() == before
