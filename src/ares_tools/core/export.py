"""导出基础设施：把 Dataset 写为 CSV、TSV 或 JSON。"""

from __future__ import annotations

import csv
import io
import json

from ares_tools.core.errors import InputError
from ares_tools.core.schemas import Dataset

__all__ = ["render_dataset"]

_FORMATS = frozenset({"csv", "tsv", "dat", "json"})


def render_dataset(
    dataset: Dataset,
    format: str,
    *,
    include_metadata: bool = True,
) -> str:
    """Render a neutral Dataset as CSV, TSV, or JSON text."""

    if format not in _FORMATS:
        allowed = ", ".join(sorted(_FORMATS))
        raise InputError(f"unsupported export format {format!r}", hint=f"use one of: {allowed}")
    _validate_dataset(dataset)

    if format == "json":
        return _render_json(dataset)
    delimiter = {"csv": ",", "tsv": "\t", "dat": " "}[format]
    return _render_delimited(dataset, delimiter, include_metadata=include_metadata)


def _validate_dataset(dataset: Dataset) -> None:
    names = [column.name for column in dataset.columns]
    if any(not name for name in names):
        raise InputError("dataset column names must be non-empty")
    for index, row in enumerate(dataset.rows):
        if len(row) != len(dataset.columns):
            raise InputError(
                f"dataset row {index} has {len(row)} values but {len(dataset.columns)} columns"
            )


def _column_payload(dataset: Dataset) -> list[dict[str, object]]:
    return [{"name": column.name, "unit": column.unit} for column in dataset.columns]


def _render_json(dataset: Dataset) -> str:
    payload = {
        "schema": dataset.schema,
        "kind": dataset.kind,
        "metadata": dataset.metadata,
        "columns": _column_payload(dataset),
        "rows": [list(row) for row in dataset.rows],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def _render_delimited(
    dataset: Dataset,
    delimiter: str,
    *,
    include_metadata: bool,
) -> str:
    output = io.StringIO(newline="")
    if include_metadata:
        output.write(f"# schema={dataset.schema}\n")
        output.write(f"# kind={dataset.kind}\n")
        output.write(
            "# columns="
            + json.dumps(
                _column_payload(dataset),
                ensure_ascii=False,
                separators=(",", ":"),
            )
            + "\n"
        )
        output.write(
            "# metadata="
            + json.dumps(dataset.metadata, ensure_ascii=False, separators=(",", ":"))
            + "\n"
        )
    writer = csv.writer(output, delimiter=delimiter, lineterminator="\n")
    writer.writerow([column.name for column in dataset.columns])
    for row in dataset.rows:
        writer.writerow([_cell(value) for value in row])
    return output.getvalue()


def _cell(value: object) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return repr(value)
    return str(value)
