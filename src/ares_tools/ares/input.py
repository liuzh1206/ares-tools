"""Writable ARES input documents for Python scripts.

The object stores the normalized vocabulary model internally and emits ARES TOML
on write. It is intentionally thin over the existing builders and vocabulary;
it does not run ARES or add scientific validation beyond the local config checks.
"""

from __future__ import annotations

import copy
import re
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from ares_tools.ares import vocabulary
from ares_tools.ares.config import (
    build_derived_config,
    build_init_config,
    build_pao_config,
    check_config_document,
    render_commented_toml,
    render_toml,
)
from ares_tools.ares.config import load as load_config
from ares_tools.core.errors import InputError, UsageError
from ares_tools.core.fs import write_text

__all__ = ["AresInput"]

_PATH_COMPONENT = re.compile(r"(?P<name>[A-Za-z_][A-Za-z0-9_]*)(?:\[(?P<index>\d+)\])?")
_MISSING = object()


def _parse_path(path: str | Sequence[str | int]) -> list[str | int]:
    if isinstance(path, str):
        text = path.strip()
        if not text:
            raise InputError("input path must not be empty")
        parts: list[str | int] = []
        for raw in text.split("."):
            token = raw.strip()
            if not token:
                raise InputError(
                    f"invalid input path {path!r}",
                    hint="use dotted ARES names and [index] for array entries",
                )
            if token.isdigit():
                parts.append(int(token))
                continue
            match = _PATH_COMPONENT.fullmatch(token)
            if match is None:
                raise InputError(
                    f"invalid input path component {token!r}",
                    hint="use ARES block/field names and [index] for array entries",
                )
            parts.append(match.group("name"))
            if match.group("index") is not None:
                parts.append(int(match.group("index")))
        return parts
    if isinstance(path, Sequence) and not isinstance(path, (str, bytes)):
        parts = []
        for item in path:
            if isinstance(item, bool) or not isinstance(item, (str, int)):
                raise InputError("input path parts must be names or non-negative indexes")
            if isinstance(item, int):
                if item < 0:
                    raise InputError("input path indexes must be non-negative")
                parts.append(item)
            else:
                if not item:
                    raise InputError("input path parts must not be empty")
                parts.append(item)
        if not parts:
            raise InputError("input path must not be empty")
        return parts
    raise InputError("input path must be a dotted string or a sequence of names and indexes")


def _child_scope(scope: str, canonical: str) -> str | None:
    child = f"{scope}.{canonical}" if scope else canonical
    return child if child in vocabulary.NAME_TABLE else None


def _normalize(document: Mapping[str, Any]) -> dict[str, Any]:
    return vocabulary.normalize_document(document)


class AresInput:
    """A mutable ARES input document with vocabulary-aware parameter edits.

    Paths use ARES block/key names separated by dots, with ``[index]`` for
    table-array entries. Every name accepts either the official uppercase ARES
    spelling or the canonical lowercase spelling. Values accept ARES enum words
    or numeric codes and booleans or ``1``/``0``; written TOML always uses
    uppercase names, numeric enums and ``true``/``false``.
    """

    def __init__(
        self,
        document: Mapping[str, Any] | None = None,
        *,
        notices: Sequence[str] = (),
    ) -> None:
        if document is None:
            document = {}
        if not isinstance(document, Mapping):
            raise InputError("ARES input document must be a mapping")
        self._document = _normalize(document)
        self.notices = list(notices)

    @classmethod
    def from_document(
        cls,
        document: Mapping[str, Any],
        *,
        notices: Sequence[str] = (),
    ) -> AresInput:
        """Wrap a generated or loaded ARES document."""

        return cls(document, notices=notices)

    @classmethod
    def load(cls, path: str | Path) -> AresInput:
        """Read an existing ARES TOML file."""

        return cls(load_config(path))

    @classmethod
    def from_init(cls, **options: Any) -> AresInput:
        """Build a template with :func:`build_init_config` without writing it."""

        return cls(build_init_config(**options))

    @classmethod
    def from_derived(cls, **options: Any) -> AresInput:
        """Build a template with :func:`build_derived_config` without writing it."""

        document, notices = build_derived_config(**options)
        return cls(document, notices=notices)

    @classmethod
    def from_pao_properties(cls, **options: Any) -> AresInput:
        """Build a PAO property template with :func:`build_pao_config`."""

        document, notices = build_pao_config(**options)
        return cls(document, notices=notices)

    def copy(self) -> AresInput:
        """Return an independent copy of this input document."""

        return type(self)(self._document, notices=self.notices)

    def to_dict(self) -> dict[str, Any]:
        """Return a copy of the canonical vocabulary model."""

        return copy.deepcopy(self._document)

    def to_ares_dict(self) -> dict[str, Any]:
        """Return a copy in ARES output form (uppercase names, numeric enums)."""

        return vocabulary.emit_document(self._document)

    def render(self, *, comments: bool = True) -> str:
        """Render the document as ARES TOML text, with field comments by default."""

        document = self.to_ares_dict()
        if comments:
            return render_commented_toml(document)
        return render_toml(document)

    def validate(self):
        """Run the local ``config check`` rules on this document."""

        return check_config_document(self._document, source="<memory>")

    def unknown_fields(self) -> list[str]:
        """Return paths of fields that are not in the current ARES vocabulary."""

        return vocabulary.unknown_fields(self._document)

    def write(
        self,
        path: str | Path,
        *,
        force: bool = False,
        validate: bool = True,
        comments: bool = True,
    ) -> Path:
        """Write the input atomically, checking it first by default.

        Pass ``comments=False`` to write plain TOML without field comments.
        """

        if str(path) == "-":
            raise UsageError(
                "AresInput.write requires a file path",
                hint="use render() for text or write a real file path",
            )
        target = Path(path)
        if validate:
            report = self.validate()
            if report.errors:
                first = report.errors[0]
                raise InputError(
                    f"input validation failed at {first.path}: {first.message}",
                    hint="fix the document or pass validate=False to write it anyway",
                )
        write_text(target, self.render(comments=comments), force=force)
        return target

    def get(self, path: str | Sequence[str | int], default: Any = None) -> Any:
        """Read a normalized value; return ``default`` when the path is missing."""

        parts = _parse_path(path)
        current: Any = self._document
        scope = ""
        for index, part in enumerate(parts):
            last = index == len(parts) - 1
            if isinstance(part, int):
                if not isinstance(current, list):
                    raise InputError(
                        f"input path {path!r} uses an index where a table array is not present"
                    )
                if part >= len(current):
                    return default
                current = current[part]
                continue
            canonical = vocabulary.canonical_name(scope, part)
            child = _child_scope(scope, canonical)
            if not isinstance(current, dict) or canonical not in current:
                return default
            current = current[canonical]
            if child is None:
                if not last:
                    raise InputError(
                        f"input path {path!r} continues past scalar field {part!r}",
                        hint="only table fields can contain further parameters",
                    )
                break
            scope = child
        return copy.deepcopy(current)

    def set(self, path: str | Sequence[str | int], value: Any) -> None:
        """Set a parameter, creating missing intermediate tables."""

        parts = _parse_path(path)
        working = copy.deepcopy(self._document)
        current: Any = working
        scope = ""
        for index, part in enumerate(parts):
            last = index == len(parts) - 1
            if isinstance(part, int):
                if not isinstance(current, list):
                    raise InputError(
                        f"input path {path!r} uses an index where a table array is not present"
                    )
                if part >= len(current):
                    raise InputError(
                        f"table array index {part} is out of range in {path!r}",
                        hint="use append() to add a new table-array entry first",
                    )
                if last:
                    current[part] = copy.deepcopy(value)
                    break
                current = current[part]
                continue
            canonical = vocabulary.canonical_name(scope, part)
            child = _child_scope(scope, canonical)
            if not isinstance(current, dict):
                raise InputError(f"input path {path!r} descends into a non-table value")
            if last:
                current[canonical] = copy.deepcopy(value)
                break
            if child is None:
                raise InputError(
                    f"input path {path!r} continues past scalar field {part!r}",
                    hint="only table fields can contain further parameters",
                )
            existing = current.get(canonical, _MISSING)
            if isinstance(parts[index + 1], int):
                if existing is _MISSING:
                    raise InputError(
                        f"table array {part!r} is not present",
                        hint="use append() to add a new table-array entry first",
                    )
                if not isinstance(existing, list):
                    raise InputError(f"{part!r} is not a table array")
                current = existing
            else:
                if existing is _MISSING:
                    existing = {}
                    current[canonical] = existing
                if not isinstance(existing, dict):
                    raise InputError(f"{part!r} is not a table")
                current = existing
            scope = child
        self._document = _normalize(working)

    def append(self, path: str | Sequence[str | int], item: Any) -> None:
        """Append an entry to a list field or table array."""

        parts = _parse_path(path)
        working = copy.deepcopy(self._document)
        current: Any = working
        scope = ""
        for index, part in enumerate(parts):
            last = index == len(parts) - 1
            if isinstance(part, int):
                if not isinstance(current, list):
                    raise InputError(
                        f"input path {path!r} uses an index where a table array is not present"
                    )
                if part >= len(current):
                    raise InputError(
                        f"table array index {part} is out of range in {path!r}",
                        hint="use append() to add a new table-array entry first",
                    )
                if last:
                    raise InputError("cannot append to an indexed field")
                current = current[part]
                continue
            canonical = vocabulary.canonical_name(scope, part)
            child = _child_scope(scope, canonical)
            if not isinstance(current, dict):
                raise InputError(f"input path {path!r} descends into a non-table value")
            if last:
                existing = current.get(canonical, _MISSING)
                if existing is _MISSING:
                    current[canonical] = [copy.deepcopy(item)]
                elif isinstance(existing, list):
                    existing.append(copy.deepcopy(item))
                else:
                    raise InputError(f"{part!r} is not a list")
                break
            if child is None:
                raise InputError(
                    f"input path {path!r} continues past scalar field {part!r}",
                    hint="only table fields can contain further parameters",
                )
            existing = current.get(canonical, _MISSING)
            if isinstance(parts[index + 1], int):
                if existing is _MISSING:
                    raise InputError(
                        f"table array {part!r} is not present",
                        hint="use append() to add a new table-array entry first",
                    )
                if not isinstance(existing, list):
                    raise InputError(f"{part!r} is not a table array")
                current = existing
            else:
                if existing is _MISSING:
                    existing = {}
                    current[canonical] = existing
                if not isinstance(existing, dict):
                    raise InputError(f"{part!r} is not a table")
                current = existing
            scope = child
        self._document = _normalize(working)

    def remove(self, path: str | Sequence[str | int]) -> None:
        """Remove a parameter; empty parent tables are not pruned."""

        parts = _parse_path(path)
        working = copy.deepcopy(self._document)
        current: Any = working
        scope = ""
        for index, part in enumerate(parts):
            last = index == len(parts) - 1
            if isinstance(part, int):
                if not isinstance(current, list):
                    raise InputError(
                        f"input path {path!r} uses an index where a table array is not present"
                    )
                if part >= len(current):
                    raise InputError(f"input path {path!r} does not exist")
                if last:
                    del current[part]
                    break
                current = current[part]
                continue
            canonical = vocabulary.canonical_name(scope, part)
            child = _child_scope(scope, canonical)
            if not isinstance(current, dict) or canonical not in current:
                raise InputError(f"input path {path!r} does not exist")
            if last:
                del current[canonical]
                break
            if child is None:
                raise InputError(
                    f"input path {path!r} continues past scalar field {part!r}",
                    hint="only table fields can contain further parameters",
                )
            current = current[canonical]
            scope = child
        self._document = _normalize(working)
