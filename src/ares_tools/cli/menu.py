"""最小交互菜单；只通过同一个命令行入口执行菜单项。"""

from __future__ import annotations

import sys
from collections.abc import Callable, Sequence

from ares_tools.core.errors import EXIT_OK

MenuEntry = tuple[str, tuple[str, ...]]

MENU_ENTRIES: tuple[MenuEntry, ...] = (
    ("help", ("--help",)),
    ("version", ("--version",)),
)


def _print_menu() -> None:
    print("arestools menu")
    for index, (label, argv) in enumerate(MENU_ENTRIES, start=1):
        print(f"  {index}. {label}  (arestools {' '.join(argv)})")
    print("  0. exit")


def run(execute: Callable[[Sequence[str]], int]) -> int:
    """Run the minimal menu until exit; execute receives equivalent CLI argv."""
    while True:
        _print_menu()
        try:
            choice = input("Select an option: ").strip()
        except EOFError:
            print()
            return EXIT_OK
        if choice in {"0", "q", "quit"}:
            return EXIT_OK
        if choice.isdigit():
            index = int(choice)
            if 1 <= index <= len(MENU_ENTRIES):
                argv = MENU_ENTRIES[index - 1][1]
                print(f"arestools {' '.join(argv)}")
                execute(argv)
                continue
        print(f"Invalid selection: {choice!r}", file=sys.stderr)
