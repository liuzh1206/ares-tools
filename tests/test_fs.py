"""Atomic file-writing tests."""

from __future__ import annotations

import pytest

from ares_tools.core.errors import EXIT_IO, FileIOError
from ares_tools.core.fs import write_bytes, write_text


def test_write_text_creates_a_file(tmp_path):
    target = tmp_path / "out.txt"

    write_text(target, "first\n")

    assert target.read_text(encoding="utf-8") == "first\n"
    assert [path.name for path in tmp_path.iterdir()] == ["out.txt"]


def test_write_bytes_creates_a_binary_file(tmp_path):
    target = tmp_path / "out.bin"

    write_bytes(target, b"\x00\xff\n")

    assert target.read_bytes() == b"\x00\xff\n"
    assert [path.name for path in tmp_path.iterdir()] == ["out.bin"]


def test_write_text_refuses_to_replace_without_force(tmp_path):
    target = tmp_path / "out.txt"
    target.write_text("keep\n", encoding="utf-8")

    with pytest.raises(FileIOError) as error:
        write_text(target, "replace\n")

    assert error.value.exit_code == EXIT_IO
    assert "already exists" in str(error.value)
    assert target.read_text(encoding="utf-8") == "keep\n"


def test_write_text_replaces_with_force(tmp_path):
    target = tmp_path / "out.txt"
    target.write_text("old\n", encoding="utf-8")

    write_text(target, "new\n", force=True)

    assert target.read_text(encoding="utf-8") == "new\n"


def test_write_text_missing_parent_is_an_io_error(tmp_path):
    target = tmp_path / "missing" / "out.txt"

    with pytest.raises(FileIOError) as error:
        write_text(target, "text\n")

    assert error.value.exit_code == EXIT_IO
    assert not target.parent.exists()


def test_write_text_refuses_a_directory_target(tmp_path):
    target = tmp_path / "out"
    target.mkdir()

    with pytest.raises(FileIOError):
        write_text(target, "text\n", force=True)
