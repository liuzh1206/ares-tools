"""CLI entry point, dispatch, and error-to-exit-code mapping."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from ares_tools import __version__
from ares_tools.core.errors import (
    EXIT_USAGE,
    AresToolsError,
    UsageError,
)
from ares_tools.core.schemas import ARES_REPORT_SCHEMA

from . import menu
from .options import _PAO_PROPERTY_VALUE_KEYS, add_run_location_options  # noqa: F401
from .parser import register_subcommands


def _version_text() -> str:
    return f"arestools {__version__} (ARES report schema {ARES_REPORT_SCHEMA})"


def _register_subcommands(subparsers: argparse._SubParsersAction) -> None:
    register_subcommands(subparsers)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="arestools",
        description="ARES input/output and configuration tools",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=_version_text(),
        help="show the package version and supported ARES report schema",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="COMMAND")
    _register_subcommands(subparsers)
    return parser


def _is_interactive() -> bool:
    return bool(sys.stdin.isatty() and sys.stdout.isatty())


def _fail(error: AresToolsError) -> int:
    print(f"arestools: {error}", file=sys.stderr)
    return error.exit_code


def _run_menu() -> int:
    if not _is_interactive():
        raise UsageError(
            "the interactive menu requires an interactive terminal",
            hint="run arestools from a terminal or use a subcommand",
        )
    return menu.run(execute=main, preflight=main)


def _dispatch(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        print(
            "arestools: no command handler is available; use --help to see available commands.",
            file=sys.stderr,
        )
        return EXIT_USAGE
    return int(handler(args))


def main(argv: Sequence[str] | None = None) -> int:
    """``arestools`` 命令行入口。"""
    parser = build_parser()
    args_list = list(sys.argv[1:] if argv is None else argv)
    if not args_list:
        if _is_interactive():
            try:
                return _run_menu()
            except AresToolsError as error:
                return _fail(error)
        parser.print_help()
        print(
            "arestools: a subcommand is required in non-interactive mode; "
            "use --help or a subcommand.",
            file=sys.stderr,
        )
        return EXIT_USAGE
    try:
        args = parser.parse_args(args_list)
    except SystemExit as exc:
        code = exc.code
        return code if isinstance(code, int) else EXIT_USAGE
    try:
        return _dispatch(args, parser)
    except AresToolsError as error:
        return _fail(error)
