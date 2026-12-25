"""Minimal pure-stdlib parser for ARES-EPC's deterministic YAML 1.2 subset and
YAML-frontmatter ``.dat`` files.

Adapted from ARES-EPC `utils/ares_epc_tools/io/yaml_lite.py` (commit 7907333) so
the result parser stays dependency-free.

This module intentionally uses only the Python standard library (no PyYAML,
NumPy, or h5py) so it can be imported safely in lightweight CLI and test paths.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

_INT_RE = re.compile(r"^[+-]?[0-9]+$")
_HEX_INT_RE = re.compile(r"^0x[0-9a-fA-F]+$")
_OCT_INT_RE = re.compile(r"^0o[0-7]+$")
_FLOAT_RE = re.compile(r"^[+-]?(?:(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+)$")

_DOUBLE_ESCAPES = {
    "\\": "\\",
    '"': '"',
    "/": "/",
    "n": "\n",
    "r": "\r",
    "t": "\t",
    "b": "\b",
    "f": "\f",
    "0": "\0",
}


@dataclass(frozen=True)
class _Line:
    line_no: int
    indent: int
    text: str


def _strip_comment(raw: str, line_no: int) -> str:
    in_single = False
    in_double = False
    escape = False
    i = 0
    n = len(raw)
    while i < n:
        ch = raw[i]
        if in_double:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_double = False
        elif in_single:
            if ch == "'":
                if i + 1 < n and raw[i + 1] == "'":
                    i += 1
                else:
                    in_single = False
        else:
            if ch == '"':
                in_double = True
            elif ch == "'":
                in_single = True
            elif ch == "#" and (i == 0 or raw[i - 1] in (" ", "\t")):
                return raw[:i].rstrip()
        i += 1
    if in_double or in_single:
        raise ValueError(f"line {line_no}: unterminated quoted string")
    return raw.rstrip()


def _preprocess(text: str) -> list[_Line]:
    lines: list[_Line] = []
    started = False
    for line_no, raw in enumerate(text.splitlines(), start=1):
        cleaned = _strip_comment(raw, line_no)
        if not cleaned or not cleaned.strip():
            continue
        stripped_leading = cleaned.lstrip(" ")
        indent = len(cleaned) - len(stripped_leading)
        if stripped_leading.startswith("\t"):
            raise ValueError(f"line {line_no}: tab indentation is not supported in YAML")
        if indent == 0 and stripped_leading == "---" and not started:
            started = True
            continue
        if indent == 0 and stripped_leading == "...":
            break
        started = True
        lines.append(_Line(line_no=line_no, indent=indent, text=stripped_leading))
    return lines


def _parse_double_quoted(text: str, start: int, line_no: int) -> tuple[str, int]:
    out: list[str] = []
    i = start + 1
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            return "".join(out), i + 1
        if ch == "\\":
            i += 1
            if i >= n:
                raise ValueError(f"line {line_no}: unterminated escape sequence")
            esc = text[i]
            if esc in _DOUBLE_ESCAPES:
                out.append(_DOUBLE_ESCAPES[esc])
                i += 1
            elif esc in ("x", "u", "U"):
                width = {"x": 2, "u": 4, "U": 8}[esc]
                hex_digits = text[i + 1 : i + 1 + width]
                if len(hex_digits) != width:
                    raise ValueError(f"line {line_no}: truncated '\\{esc}' escape")
                try:
                    out.append(chr(int(hex_digits, 16)))
                except ValueError as err:
                    raise ValueError(
                        f"line {line_no}: invalid '\\{esc}{hex_digits}' escape"
                    ) from err
                i += 1 + width
            else:
                raise ValueError(f"line {line_no}: unsupported escape sequence '\\{esc}'")
        else:
            out.append(ch)
            i += 1
    raise ValueError(f"line {line_no}: unterminated double-quoted string")


def _parse_single_quoted(text: str, start: int, line_no: int) -> tuple[str, int]:
    out: list[str] = []
    i = start + 1
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "'":
            if i + 1 < n and text[i + 1] == "'":
                out.append("'")
                i += 2
            else:
                return "".join(out), i + 1
        else:
            out.append(ch)
            i += 1
    raise ValueError(f"line {line_no}: unterminated single-quoted string")


def _parse_bare_scalar(token: str) -> Any:
    if token in ("true", "True", "TRUE"):
        return True
    if token in ("false", "False", "FALSE"):
        return False
    if token in ("null", "Null", "NULL", "~"):
        return None
    if token in (".nan", ".NaN", ".NAN"):
        return float("nan")
    if token in (".inf", ".Inf", ".INF", "+.inf", "+.Inf", "+.INF"):
        return float("inf")
    if token in ("-.inf", "-.Inf", "-.INF"):
        return float("-inf")
    if _INT_RE.match(token):
        return int(token, 10)
    if _HEX_INT_RE.match(token):
        return int(token, 16)
    if _OCT_INT_RE.match(token):
        return int(token, 8)
    if _FLOAT_RE.match(token):
        return float(token)
    return token


def _skip_ws(text: str, pos: int) -> int:
    n = len(text)
    while pos < n and text[pos] in (" ", "\t"):
        pos += 1
    return pos


def _parse_flow_sequence(text: str, start: int, line_no: int) -> tuple[list[Any], int]:
    pos = _skip_ws(text, start + 1)
    n = len(text)
    if pos < n and text[pos] == "]":
        return [], pos + 1
    items: list[Any] = []
    while True:
        pos = _skip_ws(text, pos)
        if pos >= n:
            raise ValueError(f"line {line_no}: unterminated inline sequence")
        if text[pos] == "]":
            return items, pos + 1
        if text[pos] == ",":
            raise ValueError(f"line {line_no}: empty item in inline sequence")
        value, pos = _parse_flow_value(text, pos, line_no, ",]")
        items.append(value)
        pos = _skip_ws(text, pos)
        if pos >= n:
            raise ValueError(f"line {line_no}: unterminated inline sequence")
        if text[pos] == ",":
            pos += 1
            continue
        if text[pos] == "]":
            return items, pos + 1
        raise ValueError(
            f"line {line_no}: expected ',' or ']' in inline sequence, found {text[pos]!r}"
        )


def _parse_flow_mapping(text: str, start: int, line_no: int) -> tuple[dict[Any, Any], int]:
    pos = _skip_ws(text, start + 1)
    n = len(text)
    if pos < n and text[pos] == "}":
        return {}, pos + 1
    result: dict[Any, Any] = {}
    while True:
        pos = _skip_ws(text, pos)
        if pos >= n:
            raise ValueError(f"line {line_no}: unterminated inline mapping")
        if text[pos] == "}":
            return result, pos + 1
        if text[pos] == '"':
            key, pos = _parse_double_quoted(text, pos, line_no)
        elif text[pos] == "'":
            key, pos = _parse_single_quoted(text, pos, line_no)
        else:
            key_start = pos
            while pos < n:
                ch = text[pos]
                if ch in (",", "}"):
                    break
                if ch == ":" and (pos + 1 == n or text[pos + 1] in (" ", "\t", ",", "}")):
                    break
                pos += 1
            key_raw = text[key_start:pos].strip()
            if not key_raw:
                raise ValueError(f"line {line_no}: empty key in inline mapping")
            key = _parse_bare_scalar(key_raw)
        pos = _skip_ws(text, pos)
        if pos >= n or text[pos] != ":":
            raise ValueError(f"line {line_no}: expected ':' after inline mapping key")
        pos = _skip_ws(text, pos + 1)
        if pos < n and text[pos] in (",", "}"):
            value: Any = None
        else:
            value, pos = _parse_flow_value(text, pos, line_no, ",}")
        result[key] = value
        pos = _skip_ws(text, pos)
        if pos >= n:
            raise ValueError(f"line {line_no}: unterminated inline mapping")
        if text[pos] == ",":
            pos += 1
            continue
        if text[pos] == "}":
            return result, pos + 1
        raise ValueError(
            f"line {line_no}: expected ',' or '}}' in inline mapping, found {text[pos]!r}"
        )


def _parse_flow_value(text: str, start: int, line_no: int, stop_chars: str) -> tuple[Any, int]:
    pos = _skip_ws(text, start)
    n = len(text)
    if pos >= n:
        return None, pos
    ch = text[pos]
    if ch == '"':
        return _parse_double_quoted(text, pos, line_no)
    if ch == "'":
        return _parse_single_quoted(text, pos, line_no)
    if ch == "[":
        return _parse_flow_sequence(text, pos, line_no)
    if ch == "{":
        return _parse_flow_mapping(text, pos, line_no)
    end = pos
    while end < n and text[end] not in stop_chars:
        if text[end] in ('"', "'", "[", "{"):
            raise ValueError(f"line {line_no}: unexpected {text[end]!r} inside bare scalar")
        end += 1
    return _parse_bare_scalar(text[pos:end].strip()), end


def _parse_value(token: str, line_no: int) -> Any:
    stripped = token.strip()
    if not stripped:
        return None
    value, end = _parse_flow_value(stripped, 0, line_no, "")
    end = _skip_ws(stripped, end)
    if end != len(stripped):
        raise ValueError(f"line {line_no}: unexpected trailing content {stripped[end:]!r}")
    return value


def _is_seq_line(text: str) -> bool:
    return text == "-" or (len(text) >= 2 and text[0] == "-" and text[1] in (" ", "\t"))


def _split_mapping_entry(text: str, line_no: int) -> tuple[Any, str] | None:
    if not text or text[0] in ("[", "{"):
        return None
    n = len(text)
    if text[0] == '"':
        key, pos = _parse_double_quoted(text, 0, line_no)
        pos = _skip_ws(text, pos)
        if pos < n and text[pos] == ":" and (pos + 1 == n or text[pos + 1] in (" ", "\t")):
            return key, text[pos + 1 :].strip()
        return None
    if text[0] == "'":
        key, pos = _parse_single_quoted(text, 0, line_no)
        pos = _skip_ws(text, pos)
        if pos < n and text[pos] == ":" and (pos + 1 == n or text[pos + 1] in (" ", "\t")):
            return key, text[pos + 1 :].strip()
        return None
    for i, ch in enumerate(text):
        if ch in ('"', "'", "[", "{", "]", "}"):
            return None
        if ch == ":" and (i + 1 == n or text[i + 1] in (" ", "\t")):
            key_raw = text[:i].strip()
            if not key_raw:
                raise ValueError(f"line {line_no}: empty mapping key")
            return _parse_bare_scalar(key_raw), text[i + 1 :].strip()
    return None


def _parse_sequence(
    lines: list[_Line],
    idx: int,
    seq_indent: int,
    first_line: _Line | None = None,
) -> tuple[list[Any], int]:
    items: list[Any] = []
    n = len(lines)
    while idx < n:
        line = first_line if first_line is not None else lines[idx]
        first_line = None
        if line.indent < seq_indent:
            break
        if line.indent > seq_indent:
            raise ValueError(
                f"line {line.line_no}: unexpected indentation {line.indent} (expected {seq_indent})"
            )
        if not _is_seq_line(line.text):
            break
        if line.text == "-":
            idx += 1
            if idx < n and lines[idx].indent > seq_indent:
                value, idx = _parse_block(lines, idx, lines[idx].indent)
            else:
                value = None
            items.append(value)
            continue
        after_dash = line.text[1:]
        stripped = after_dash.lstrip(" ")
        if not stripped or stripped[0] == "\t":
            raise ValueError(f"line {line.line_no}: tab indentation after '-' is not supported")
        item_indent = seq_indent + 1 + (len(after_dash) - len(stripped))
        virtual = _Line(line_no=line.line_no, indent=item_indent, text=stripped)
        if _is_seq_line(stripped):
            value, idx = _parse_sequence(lines, idx, item_indent, first_line=virtual)
            items.append(value)
        elif _split_mapping_entry(stripped, line.line_no) is not None:
            value, idx = _parse_mapping(lines, idx, item_indent, first_line=virtual)
            items.append(value)
        else:
            items.append(_parse_value(stripped, line.line_no))
            idx += 1
    return items, idx


def _parse_mapping(
    lines: list[_Line],
    idx: int,
    map_indent: int,
    first_line: _Line | None = None,
) -> tuple[dict[Any, Any], int]:
    mapping: dict[Any, Any] = {}
    n = len(lines)
    while idx < n:
        line = first_line if first_line is not None else lines[idx]
        first_line = None
        if line.indent < map_indent:
            break
        if line.indent > map_indent:
            raise ValueError(
                f"line {line.line_no}: unexpected indentation {line.indent} (expected {map_indent})"
            )
        if _is_seq_line(line.text):
            raise ValueError(f"line {line.line_no}: unexpected sequence item inside mapping")
        entry = _split_mapping_entry(line.text, line.line_no)
        if entry is None:
            raise ValueError(f"line {line.line_no}: expected 'key: value' mapping entry")
        key, val_raw = entry
        idx += 1
        if val_raw:
            value = _parse_value(val_raw, line.line_no)
        elif idx < n and lines[idx].indent > map_indent:
            value, idx = _parse_block(lines, idx, lines[idx].indent)
        elif idx < n and lines[idx].indent == map_indent and _is_seq_line(lines[idx].text):
            value, idx = _parse_sequence(lines, idx, map_indent)
        else:
            value = None
        mapping[key] = value
    return mapping, idx


def _parse_block(lines: list[_Line], idx: int, expected_indent: int) -> tuple[Any, int]:
    first = lines[idx]
    if _is_seq_line(first.text):
        return _parse_sequence(lines, idx, expected_indent)
    if _split_mapping_entry(first.text, first.line_no) is not None:
        return _parse_mapping(lines, idx, expected_indent)
    return _parse_value(first.text, first.line_no), idx + 1


def parse_yaml(text: str) -> Any:
    """Parse ARES-EPC's deterministic YAML 1.2 subset into Python objects."""
    lines = _preprocess(text)
    if not lines:
        return None
    value, idx = _parse_block(lines, 0, lines[0].indent)
    if idx != len(lines):
        raise ValueError(f"line {lines[idx].line_no}: unexpected trailing content or indentation")
    return value


def parse_dat_frontmatter(text: str) -> tuple[dict[str, Any], list[str]]:
    """Extract a ``# ---`` ... ``# ---`` YAML frontmatter block and trailing data lines.

    Lines inside the fence have a leading ``# `` (or bare ``#``) stripped before
    being parsed with :func:`parse_yaml`.  Data lines are all non-empty lines
    after the closing fence that do not begin with ``#``.
    """
    raw_lines = text.splitlines()
    idx = 0
    n = len(raw_lines)
    while idx < n and not raw_lines[idx].strip():
        idx += 1
    if idx >= n or raw_lines[idx].strip() != "# ---":
        raise ValueError("missing '# ---' YAML frontmatter opening fence")
    idx += 1

    yaml_lines: list[str] = []
    closed = False
    while idx < n:
        raw = raw_lines[idx]
        if raw.strip() == "# ---":
            closed = True
            idx += 1
            break
        if raw.startswith("# "):
            yaml_lines.append(raw[2:])
        elif raw.startswith("#"):
            yaml_lines.append(raw[1:])
        else:
            raise ValueError(f"line {idx + 1}: YAML frontmatter line must start with '#'")
        idx += 1

    if not closed:
        raise ValueError("unterminated '# ---' YAML frontmatter block")

    meta = parse_yaml("\n".join(yaml_lines))
    if not isinstance(meta, dict):
        raise ValueError("YAML frontmatter must be a mapping")

    data_lines: list[str] = []
    for raw in raw_lines[idx:]:
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        data_lines.append(stripped)

    return meta, data_lines
