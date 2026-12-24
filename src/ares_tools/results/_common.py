"""结果表文件头、列和数值行的共享解析辅助。"""

from __future__ import annotations

import math

from ares_tools.core.errors import ArtifactError

__all__ = [
    "parse_finite_float",
    "parse_header_fields",
    "parse_int",
    "parse_optional_bool",
    "parse_optional_float",
    "parse_optional_int",
]

_UNAVAILABLE = "unavailable"


def parse_header_fields(line: str) -> dict[str, str]:
    """Extract ``key=value`` tokens from one ARES header/comment line."""

    fields: dict[str, str] = {}
    for token in line.strip().split():
        if "=" in token:
            key, value = token.split("=", 1)
            fields[key] = value
    return fields


def parse_finite_float(value: str, *, context: str) -> float:
    """Parse a required finite float."""

    try:
        result = float(value)
    except ValueError as error:
        raise ArtifactError(f"{context}: expected a finite number, got {value!r}") from error
    if not math.isfinite(result):
        raise ArtifactError(f"{context}: expected a finite number, got {value!r}")
    return result


def parse_int(value: str, *, context: str) -> int:
    """Parse a required integer."""

    try:
        return int(value)
    except ValueError as error:
        raise ArtifactError(f"{context}: expected an integer, got {value!r}") from error


def parse_optional_float(value: str, *, context: str) -> float | None:
    """Parse a finite float or ARES's explicit ``unavailable`` marker."""

    if value == _UNAVAILABLE:
        return None
    return parse_finite_float(value, context=context)


def parse_optional_int(value: str, *, context: str) -> int | None:
    """Parse an integer or ARES's explicit ``unavailable`` marker."""

    if value == _UNAVAILABLE:
        return None
    return parse_int(value, context=context)


def parse_optional_bool(value: str, *, context: str) -> bool | None:
    """Parse ``true``/``false`` or ARES's explicit ``unavailable`` marker."""

    if value == _UNAVAILABLE:
        return None
    if value == "true":
        return True
    if value == "false":
        return False
    raise ArtifactError(f"{context}: expected true, false, or unavailable, got {value!r}")
