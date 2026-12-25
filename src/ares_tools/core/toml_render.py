"""Readable TOML rendering for generated ARES input files.

The stock ``toml`` writer keeps every array on one line. Generated k-point
paths, explicit point lists and generator matrices are arrays of arrays, so
that output is hard to read. This encoder keeps scalar arrays inline and
writes arrays that contain sub-arrays as one item per line.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import toml


class _ReadableEncoder(toml.TomlEncoder):
    """TOML encoder with multi-line arrays of arrays."""

    def dump_list(self, value: Any) -> str:
        if any(isinstance(item, (list, tuple)) for item in value):
            return self._multiline_list(value)
        return self._inline_list(value)

    def _inline_list(self, value: Any) -> str:
        return "[" + ", ".join(self._inline_value(item) for item in value) + "]"

    def _inline_value(self, value: Any) -> str:
        if isinstance(value, (list, tuple)):
            return self._inline_list(value)
        return str(self.dump_value(value))

    def _multiline_list(self, value: Any) -> str:
        lines = ["["]
        lines.extend(f"  {self._inline_value(item)}," for item in value)
        lines.append("]")
        return "\n".join(lines)


def dumps(document: Mapping[str, Any]) -> str:
    """Render an already-emitted TOML document with readable nested arrays."""

    return toml.dumps(document, encoder=_ReadableEncoder(document.__class__))
