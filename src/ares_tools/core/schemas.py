"""数据文件版本、列、单位和中立导出数据模型。"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

ARES_REPORT_SCHEMA = 1
INSPECT_SCHEMA = 1
ARES_EIGEN_SCHEMA = 1
ARES_BANDS_SCHEMAS = (1, 2)
ARES_DOS_SCHEMA = 1
ARES_PDOS_SCHEMA = 1
ARES_OPTICS_SCHEMA = 1
DATASET_SCHEMA = 1
CONFIG_CHECK_SCHEMA = 1


@dataclass(frozen=True)
class ColumnSpec:
    """One exported column and its optional unit."""

    name: str
    unit: str | None = None


@dataclass(frozen=True)
class Dataset:
    """Neutral table used by CSV, TSV, and JSON export."""

    schema: int
    kind: str
    metadata: Mapping[str, object]
    columns: tuple[ColumnSpec, ...]
    rows: tuple[tuple[object, ...], ...]
