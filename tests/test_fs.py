"""Atomic file-writing tests."""

from __future__ import annotations

import pytest

from ares_tools.core.errors import EXIT_IO, FileIOError
from ares_tools.core.fs import backup_file, write_bytes, write_text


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


def test_backup_file_creates_first_backup(tmp_path):
    target = tmp_path / "ares.toml"
    target.write_text("original\n", encoding="utf-8")

    backup = backup_file(target)

    assert backup == tmp_path / "ares.toml.bak"
    assert backup.read_text(encoding="utf-8") == "original\n"
    assert target.read_text(encoding="utf-8") == "original\n"


def test_backup_file_increments_without_overwriting(tmp_path):
    target = tmp_path / "ares.toml"
    target.write_text("original\n", encoding="utf-8")
    (tmp_path / "ares.toml.bak").write_text("old1\n", encoding="utf-8")
    (tmp_path / "ares.toml.bak.1").write_text("old2\n", encoding="utf-8")

    backup = backup_file(target)

    assert backup == tmp_path / "ares.toml.bak.2"
    assert (tmp_path / "ares.toml.bak").read_text(encoding="utf-8") == "old1\n"
    assert (tmp_path / "ares.toml.bak.1").read_text(encoding="utf-8") == "old2\n"
    assert backup.read_text(encoding="utf-8") == "original\n"


def test_backup_file_missing_target_is_io_error(tmp_path):
    with pytest.raises(FileIOError):
        backup_file(tmp_path / "missing.toml")
