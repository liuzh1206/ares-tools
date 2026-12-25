"""ares_tools: ARES 的 Python 输入输出与配置工具。"""

from __future__ import annotations

from collections.abc import Sequence

from ares_tools.ares.artifacts import inspect_run
from ares_tools.ares.config import (
    build_derived_config,
    build_init_config,
    build_pao_config,
    check_config,
)
from ares_tools.ares.epc import EpcInput
from ares_tools.ares.input import AresInput
from ares_tools.ares.structure_edit import align_z, fix_atoms, supercell, vacuum
from ares_tools.ares.structures import read_structure, render_structure, write_structure

__version__ = "0.4.0"


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command-line interface and return its exit code."""
    from ares_tools.cli import main as cli_main

    return cli_main(argv)


__all__ = [
    "__version__",
    "AresInput",
    "EpcInput",
    "align_z",
    "build_derived_config",
    "build_init_config",
    "build_pao_config",
    "check_config",
    "fix_atoms",
    "inspect_run",
    "main",
    "read_structure",
    "render_structure",
    "supercell",
    "vacuum",
    "write_structure",
]
