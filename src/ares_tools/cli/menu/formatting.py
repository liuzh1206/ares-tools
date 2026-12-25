"""Shared menu formatting, color and touched-field state helpers."""

from __future__ import annotations

import os
import sys
from collections.abc import Sequence
from contextvars import ContextVar

_COLOR_RESET = "\033[0m"
_COLOR_COMMAND = "36"
_COLOR_ERROR = "31"
_COLOR_WARNING = "33"
_COLOR_SUCCESS = "32"
_COLOR_NOTE = "36"
_ACTIVE_TOUCHED: ContextVar[set[str] | None] = ContextVar("_ACTIVE_TOUCHED", default=None)


def _color_enabled(stream: object) -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("CLICOLOR") == "0":
        return False
    if os.environ.get("TERM", "").lower() == "dumb":
        return False
    return bool(getattr(stream, "isatty", lambda: False)())


def _color_line(line: str, code: str, stream: object) -> str:
    if not _color_enabled(stream):
        return line
    return f"\033[{code}m{line}{_COLOR_RESET}"


def _summary_line(
    text: str,
    *,
    required: bool = False,
    warning: bool = False,
    keys: Sequence[str] = (),
) -> str:
    if warning:
        return _color_line(text, _COLOR_WARNING, sys.stdout)
    if required:
        return _color_line(text, _COLOR_ERROR, sys.stdout)
    touched = _ACTIVE_TOUCHED.get() or set()
    if any(any(label == key or label.startswith(key) for label in touched) for key in keys):
        return _color_line(text, _COLOR_SUCCESS, sys.stdout)
    return text
