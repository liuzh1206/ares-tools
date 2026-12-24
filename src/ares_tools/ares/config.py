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


class _AresTomlDecoder(toml.TomlDecoder):
    """TOML decoder that accepts ARES mixed-type arrays such as k-point paths."""

    def __init__(self) -> None:
        super().__init__()

    def load_array(self, a: str) -> list[object]:
        body = a[1:-1].strip()
        if not body:
            return []

        items: list[str] = []
        start = 0
        depth = 0
        quote: str | None = None
        escaped = False
        for index, char in enumerate(body):
            if quote is not None:
                if quote == '"' and escaped:
                    escaped = False
                elif quote == '"' and char == "\\":
                    escaped = True
                elif char == quote:
                    quote = None
                continue
            if char in ('"', "'"):
                quote = char
                continue
            if char in "[{":
                depth += 1
                continue
            if char in "]}":
                depth -= 1
                if depth < 0:
                    raise ValueError("unbalanced closing bracket in array")
                continue
            if char == "," and depth == 0:
                items.append(body[start:index])
                start = index + 1
        if quote is not None:
            raise ValueError("unterminated string in array")
        if depth != 0:
            raise ValueError("unbalanced bracket in array")
        items.append(body[start:])

        values: list[object] = []
        for index, item in enumerate(items):
            stripped = item.strip()
            if not stripped:
                if index == len(items) - 1:
                    continue
                raise ValueError("empty array element")
            value, _kind = self.load_value(stripped)
            values.append(value)
        return values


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
        if "Not a homogeneous array" not in str(error):
            raise _invalid_toml(source, error) from error
        try:
            document = toml.loads(text, decoder=_AresTomlDecoder())
        except toml.TomlDecodeError as relaxed_error:
            raise _invalid_toml(source, relaxed_error) from relaxed_error

    try:
        return vocabulary.normalize_document(document)
    except InputError as error:
        raise InputError(
            f"configuration file {source}: {error.message}",
            hint=error.hint,
        ) from error


def _invalid_toml(source: Path, error: toml.TomlDecodeError) -> InputError:
    return InputError(
        f"invalid TOML in configuration file {source}: {error}",
        hint="check the TOML syntax around the reported position",
    )
