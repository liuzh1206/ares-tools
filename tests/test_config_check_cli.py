"""CLI tests for config check."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import toml

from ares_tools.cli import main
from ares_tools.core.errors import EXIT_INPUT, EXIT_IO

BASE_DOCUMENT: dict[str, object] = {
    "control": {"calculation": 0, "structure": "POSCAR"},
    "species": [{"label": "Si", "pseudo": "Si.UPF"}],
    "system": {"ecutwfc": 10.0, "ecutrho": 40.0, "vdw_correction": 0},
    "kpoints": {"mode": 0},
}


def _write(tmp_path: Path, document: dict[str, object]) -> Path:
    path = tmp_path / "ares.toml"
    path.write_text(toml.dumps(document), encoding="utf-8")
    return path


def test_cli_check_defaults_to_ares_toml_and_prints_ok(tmp_path, monkeypatch, capsys):
    path = _write(tmp_path, BASE_DOCUMENT)
    monkeypatch.chdir(tmp_path)

    assert main(["config", "check"]) == 0
    captured = capsys.readouterr()

    assert captured.out == f"OK: {path.resolve()}\n"
    assert captured.err == ""
    assert path.read_bytes()


def test_cli_check_text_errors_and_summary(tmp_path, capsys):
    document = copy.deepcopy(BASE_DOCUMENT)
    document["species"][0].pop("pseudo")  # type: ignore[union-attr,index]
    path = _write(tmp_path, document)

    assert main(["config", "check", str(path)]) == EXIT_INPUT
    captured = capsys.readouterr()

    assert "ERROR [missing_key] species[0].pseudo:" in captured.out
    assert "error(s): 1, warning(s): 0" in captured.out
    assert captured.err == ""


def test_cli_check_warning_keeps_exit_zero(tmp_path, capsys):
    document = copy.deepcopy(BASE_DOCUMENT)
    document["control"]["future_option"] = 1  # type: ignore[index]
    path = _write(tmp_path, document)

    assert main(["config", "check", str(path)]) == 0
    captured = capsys.readouterr()

    assert "WARNING [unknown_field] control.future_option:" in captured.out
    assert "error(s): 0, warning(s): 1" in captured.out
    assert captured.err == ""


def test_cli_check_json_valid_and_warning(tmp_path, capsys):
    document = copy.deepcopy(BASE_DOCUMENT)
    document["control"]["future_option"] = 1  # type: ignore[index]
    path = _write(tmp_path, document)

    assert main(["config", "check", str(path), "--json"]) == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)

    assert payload["schema"] == 1
    assert payload["file"] == str(path.resolve())
    assert payload["ok"] is True
    assert payload["errors"] == []
    assert payload["warnings"][0]["code"] == "unknown_field"
    assert captured.err == ""


def test_cli_check_json_errors_exit_three(tmp_path, capsys):
    document = copy.deepcopy(BASE_DOCUMENT)
    document["species"][0].pop("pseudo")  # type: ignore[union-attr,index]
    path = _write(tmp_path, document)

    assert main(["config", "check", str(path), "--json"]) == EXIT_INPUT
    captured = capsys.readouterr()
    payload = json.loads(captured.out)

    assert payload["ok"] is False
    assert payload["errors"][0]["code"] == "missing_key"
    assert captured.err == ""


def test_cli_check_json_parse_error(tmp_path, capsys):
    path = tmp_path / "ares.toml"
    path.write_text("[control\n", encoding="utf-8")

    assert main(["config", "check", str(path), "--json"]) == EXIT_INPUT
    captured = capsys.readouterr()
    payload = json.loads(captured.out)

    assert payload["ok"] is False
    assert payload["errors"][0]["code"] == "invalid_input"
    assert captured.err == ""


def test_cli_check_missing_file_is_io_error(tmp_path, capsys):
    assert main(["config", "check", str(tmp_path / "missing.toml")]) == EXIT_IO
    captured = capsys.readouterr()

    assert captured.out == ""
    assert "cannot read configuration file" in captured.err


def test_cli_check_is_read_only(tmp_path, capsys):
    document = copy.deepcopy(BASE_DOCUMENT)
    document["control"]["future_option"] = 1  # type: ignore[index]
    path = _write(tmp_path, document)
    before = path.read_bytes()

    assert main(["config", "check", str(path), "--json"]) == 0
    capsys.readouterr()
    assert path.read_bytes() == before
