"""Configuration fragment apply tests."""

from __future__ import annotations

from pathlib import Path

import pytest

from ares_tools.ares import config
from ares_tools.core.errors import FileIOError, InputError

BASE_TARGET = """# preamble
[CTRL]
CALC = 0

[KPTS]
KMODE = 0

# before future
[FUTURE]
VALUE = 1
"""


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def _apply(
    tmp_path: Path,
    target_text: str,
    fragment_text: str,
    **options,
):
    target = _write(tmp_path, "target.toml", target_text)
    fragment = _write(tmp_path, "fragment.toml", fragment_text)
    return config.apply_fragment(target, fragment, **options), target


def test_append_new_section_preserves_existing_text(tmp_path):
    fragment = "[system]\necutwfc = 10\n"

    result, target = _apply(tmp_path, BASE_TARGET, fragment)
    text = target.read_text(encoding="utf-8")

    assert result.changed
    assert result.backup is not None
    assert result.backup.read_text(encoding="utf-8") == BASE_TARGET
    assert text.startswith(BASE_TARGET)
    assert "[SYS]\nECUT = 10\n" in text
    assert "# before future\n[FUTURE]\nVALUE = 1\n" in text


def test_existing_section_requires_replace(tmp_path):
    target = _write(tmp_path, "target.toml", BASE_TARGET)
    fragment = _write(
        tmp_path,
        "fragment.toml",
        "[kpoints]\nKMODE = 1\nKGRID = [2, 2, 2]\n",
    )

    with pytest.raises(InputError, match="already exists"):
        config.apply_fragment(target, fragment)

    assert target.read_text(encoding="utf-8") == BASE_TARGET
    assert not (tmp_path / "target.toml.bak").exists()


def test_replace_section_identity_and_preserve_comments(tmp_path):
    target_text = (
        "# top\n"
        "[CTRL]\n"
        "CALC = 0\n"
        "\n"
        "# before kpts\n"
        "[KPTS]\n"
        "KMODE = 0\n"
        "\n"
        "# before future\n"
        "[FUTURE]\n"
        "VALUE = 1\n"
        "# tail\n"
    )
    result, target = _apply(
        tmp_path,
        target_text,
        "[kpoints]\nKMODE = 1\nKGRID = [2, 2, 2]\n",
        replace=True,
    )
    text = target.read_text(encoding="utf-8")

    assert result.changed
    assert text.startswith("# top\n[CTRL]\nCALC = 0\n\n# before kpts\n")
    assert "# before future\n[FUTURE]\nVALUE = 1\n# tail\n" in text
    assert "[KPTS]\nKMODE = 1\nKGRID = [ 2, 2, 2,]\n" in text


def test_replace_only_simple_section_preserves_nested_table(tmp_path):
    target_text = "[CTRL]\nCALC = 0\n[CTRL.STATS]\nTIMING = 0\n[SYS]\nECUT = 10\n"
    _result, target = _apply(
        tmp_path,
        target_text,
        "[control]\nCALC = 5\n",
        replace=True,
    )
    text = target.read_text(encoding="utf-8")

    assert "[CTRL]\nCALC = 5\n" in text
    assert "[CTRL.STATS]\nTIMING = 0\n" in text
    assert "[SYS]\nECUT = 10\n" in text


def test_append_after_missing_final_newline(tmp_path):
    target_text = "# no newline\n[CTRL]\nCALC = 0"
    _result, target = _apply(
        tmp_path,
        target_text,
        "[system]\nECUT = 10\n",
    )
    text = target.read_text(encoding="utf-8")

    assert text.startswith(target_text + "\n[SYS]\n")
    assert "[CTRL]\nCALC = 0\n\n[SYS]" not in text


def test_append_preserves_array_table_sections(tmp_path):
    target_text = '[CTRL]\nCALC = 0\n[[SPEC]]\nLABEL = "Si"\nPSEUDO = "Si.UPF"\n[KPTS]\nKMODE = 0\n'
    _result, target = _apply(
        tmp_path,
        target_text,
        "[system]\nECUT = 10\n",
    )
    text = target.read_text(encoding="utf-8")

    assert text.startswith(target_text)
    assert '[[SPEC]]\nLABEL = "Si"\nPSEUDO = "Si.UPF"\n' in text


def test_second_identical_apply_is_noop(tmp_path):
    target = _write(tmp_path, "target.toml", BASE_TARGET)
    fragment = _write(
        tmp_path,
        "fragment.toml",
        "[kpoints]\nKMODE = 1\nKGRID = [2, 2, 2]\n",
    )
    first = config.apply_fragment(target, fragment, replace=True)
    assert first.changed

    second = config.apply_fragment(target, fragment, replace=True)

    assert not second.changed
    assert second.backup is None
    assert second.diff == ""


def test_dry_run_does_not_write_or_backup(tmp_path):
    target = _write(tmp_path, "target.toml", BASE_TARGET)
    before = target.read_bytes()
    fragment = _write(
        tmp_path,
        "fragment.toml",
        "[kpoints]\nKMODE = 1\nKGRID = [2, 2, 2]\n",
    )

    result = config.apply_fragment(target, fragment, replace=True, dry_run=True)

    assert result.changed
    assert result.backup is None
    assert result.diff
    assert target.read_bytes() == before
    assert not (tmp_path / "target.toml.bak").exists()


@pytest.mark.parametrize(
    "fragment_text",
    [
        "",
        "# only a comment\n",
        "ROOT = 1\n",
        "[CTRL]\n[CTRL.STATS]\nTIMING = 0\n",
        "[CTRL]\nSTATS = { timing = true }\n",
        '[[SPEC]]\nLABEL = "Si"\nPSEUDO = "Si.UPF"\n',
        '[SPEC]\nLABEL = "Si"\nPSEUDO = "Si.UPF"\n',
        "[IONS]\n[[IONS.FIX]]\nATOMS = [1]\n",
    ],
)
def test_fragment_rejects_non_simple_structures(tmp_path, fragment_text):
    target = _write(tmp_path, "target.toml", BASE_TARGET)
    before = target.read_bytes()
    fragment = _write(tmp_path, "fragment.toml", fragment_text)

    with pytest.raises(InputError):
        config.apply_fragment(target, fragment)

    assert target.read_bytes() == before


def test_unknown_fragment_fields_are_preserved_and_warned(tmp_path):
    target = _write(tmp_path, "target.toml", "[KPTS]\nKMODE = 0\n")
    fragment = _write(
        tmp_path,
        "fragment.toml",
        "[control]\nfuture_option = 1\n[future]\nVALUE = 2\n",
    )

    result = config.apply_fragment(target, fragment)
    text = target.read_text(encoding="utf-8")

    assert result.changed
    assert any("control.future_option" in warning for warning in result.warnings)
    assert any("'future'" in warning for warning in result.warnings)
    assert "[CTRL]\nfuture_option = 1\n" in text
    assert "[future]\nVALUE = 2\n" in text


def test_multiline_array_does_not_confuse_section_boundaries(tmp_path):
    target_text = "[KPTS]\nKMODE = 3\nKPOINTS = [\n  [0.0, 0.0, 0.0, 1.0],\n]\n[SYS]\nECUT = 10\n"
    _result, target = _apply(
        tmp_path,
        target_text,
        "[kpoints]\nKMODE = 1\nKGRID = [2, 2, 2]\n",
        replace=True,
    )
    text = target.read_text(encoding="utf-8")

    assert "[KPTS]\nKMODE = 1\nKGRID = [ 2, 2, 2,]\n" in text
    assert "[SYS]\nECUT = 10\n" in text


def test_multiline_string_does_not_confuse_section_boundaries(tmp_path):
    target_text = '[CTRL]\nSTRUCT = """\n[FAKE]\n"""\n[SYS]\nECUT = 10\n'
    _result, target = _apply(
        tmp_path,
        target_text,
        "[system]\nECUT = 20\n",
        replace=True,
    )
    text = target.read_text(encoding="utf-8")

    assert 'STRUCT = """\n[FAKE]\n"""\n' in text
    assert "[SYS]\nECUT = 20\n" in text


def test_existing_backup_is_not_overwritten(tmp_path):
    target = _write(tmp_path, "target.toml", BASE_TARGET)
    fragment = _write(
        tmp_path,
        "fragment.toml",
        "[system]\nECUT = 10\n",
    )
    old_backup = tmp_path / "target.toml.bak"
    old_backup.write_text("keep\n", encoding="utf-8")

    result = config.apply_fragment(target, fragment)

    assert result.backup == tmp_path / "target.toml.bak.1"
    assert old_backup.read_text(encoding="utf-8") == "keep\n"
    assert result.backup.read_text(encoding="utf-8") == BASE_TARGET


def test_invalid_target_or_fragment_is_an_input_error(tmp_path):
    target = _write(tmp_path, "target.toml", "[CTRL\n")
    fragment = _write(tmp_path, "fragment.toml", "[SYS]\nECUT = 10\n")

    with pytest.raises(InputError):
        config.apply_fragment(target, fragment)

    target = _write(tmp_path, "target.toml", BASE_TARGET)
    fragment = _write(tmp_path, "fragment.toml", "[SYS\n")
    with pytest.raises(InputError):
        config.apply_fragment(target, fragment)


def test_missing_inputs_are_io_errors(tmp_path):
    target = _write(tmp_path, "target.toml", BASE_TARGET)
    fragment = _write(tmp_path, "fragment.toml", "[SYS]\nECUT = 10\n")

    with pytest.raises(FileIOError):
        config.apply_fragment(tmp_path / "missing.toml", fragment)
    with pytest.raises(FileIOError):
        config.apply_fragment(target, tmp_path / "missing.toml")


def test_merged_invalid_toml_is_rejected_without_writing(tmp_path):
    target_text = "[KPTS]\nKMODE = 0\n[[future]]\nVALUE = 1\n"
    target = _write(tmp_path, "target.toml", target_text)
    before = target.read_bytes()
    fragment = _write(tmp_path, "fragment.toml", "[future]\nVALUE = 2\n")

    with pytest.raises(InputError):
        config.apply_fragment(target, fragment)

    assert target.read_bytes() == before
    assert not (tmp_path / "target.toml.bak").exists()


def test_apply_can_use_crlf_and_preserve_untouched_bytes(tmp_path):
    target_text = "[CTRL]\r\nCALC = 0\r\n\r\n[KPTS]\r\nKMODE = 0\r\n"
    target = tmp_path / "target.toml"
    target.write_bytes(target_text.encode("utf-8"))
    fragment = _write(
        tmp_path,
        "fragment.toml",
        "[kpoints]\nKMODE = 1\nKGRID = [2, 2, 2]\n",
    )

    config.apply_fragment(target, fragment, replace=True)

    text = target.read_bytes()
    assert text.startswith(b"[CTRL]\r\nCALC = 0\r\n\r\n")
    assert b"[KPTS]\nKMODE = 1\n" in text
