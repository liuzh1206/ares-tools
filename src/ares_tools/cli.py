"""命令行入口：argparse、子命令、交互菜单和退出码。

只做参数解析、交互和错误转退出码，业务逻辑放在各模块。
负责 ``arestools`` console script 的 ``main`` 入口（设计文档第 4 节）。
"""

from __future__ import annotations

from collections.abc import Sequence


def main(argv: Sequence[str] | None = None) -> int:
    """``arestools`` 命令行入口。"""
    raise NotImplementedError("arestools CLI 尚未实现")
