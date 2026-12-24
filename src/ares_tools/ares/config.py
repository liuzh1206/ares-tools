"""读取、生成、派生、应用 TOML 配置。

负责结构化的读写、任务派生和格式检查，不负责判断 ARES 的全部物理约束。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import toml

from ares_tools.ares import vocabulary
from ares_tools.core.errors import FileIOError, InputError

__all__ = ["load"]


def load(path: str | Path) -> dict[str, Any]:
    """Read an ARES input TOML file and return the normalized vocabulary model.

    Parameters
    ----------
    path:
        Input TOML file to read.

    Returns
    -------
    dict[str, Any]
        Document using canonical lowercase names and enum words internally.

    Raises
    ------
    FileIOError
        The file cannot be read.
    InputError
        The file is not valid UTF-8 or TOML, or violates the ARES vocabulary.
    """

    source = Path(path)
    try:
        text = source.read_text(encoding="utf-8")
    except UnicodeDecodeError as error:
        raise InputError(
            f"configuration file {source} is not valid UTF-8",
            hint="save the configuration file as UTF-8",
        ) from error
    except OSError as error:
        detail = error.strerror or str(error)
        raise FileIOError(
            f"cannot read configuration file {source}: {detail}",
            hint="check that the path exists and is readable",
        ) from error

    try:
        document = toml.loads(text)
    except toml.TomlDecodeError as error:
        raise InputError(
            f"invalid TOML in configuration file {source}: {error}",
            hint="check the TOML syntax around the reported position",
        ) from error

    try:
        return vocabulary.normalize_document(document)
    except InputError as error:
        raise InputError(
            f"configuration file {source}: {error.message}",
            hint=error.hint,
        ) from error
