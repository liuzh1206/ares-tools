"""命令行入口：argparse、子命令、交互菜单和退出码。

只做参数解析、交互和错误转退出码，业务逻辑放在各模块。
负责 ``arestools`` console script 的 ``main`` 入口（设计文档第 4 节）。
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from ares_tools import __version__
from ares_tools.ares.artifacts import RunContext, inspect_payload, inspect_run
from ares_tools.core.errors import (
    EXIT_USAGE,
    AresToolsError,
    UsageError,
)
from ares_tools.core.schemas import ARES_REPORT_SCHEMA

from . import menu


def _version_text() -> str:
    return f"arestools {__version__} (ARES report schema {ARES_REPORT_SCHEMA})"


def add_run_location_options(parser: argparse.ArgumentParser) -> None:
    """Add the shared run-location options used by run-oriented subcommands."""
    parser.add_argument(
        "--dir",
        default=".",
        metavar="RUN",
        help="run directory (default: current directory)",
    )
    parser.add_argument(
        "--config",
        default=None,
        metavar="FILE",
        help="input TOML file (default: <dir>/ares.toml)",
    )
    parser.add_argument(
        "--prefix",
        default=None,
        metavar="P",
        help="override the prefix from the configuration",
    )
    parser.add_argument(
        "--outdir",
        default=None,
        metavar="DIR",
        help="override the outdir from the configuration",
    )


def _register_subcommands(subparsers: argparse._SubParsersAction) -> None:
    """Register subcommands; later tasks add their parsers here."""

    inspect_parser = subparsers.add_parser(
        "inspect",
        help="inspect an ARES run directory and report",
        description="Inspect an ARES run directory, its report, and declared artifacts.",
    )
    add_run_location_options(inspect_parser)
    inspect_parser.add_argument(
        "--json",
        action="store_true",
        help="print the stable JSON schema 1 output",
    )
    inspect_parser.set_defaults(handler=_handle_inspect)


def _inspect_text(context: RunContext) -> str:
    def scalar(value: object) -> str:
        if value is None:
            return "unavailable"
        if isinstance(value, bool):
            return "true" if value else "false"
        return str(value)

    lines = [
        f"directory: {context.directory}",
        f"config: {context.config}",
        f"report: {context.report}",
        f"calculation: {context.calculation}",
        f"status: {context.status}",
        f"converged: {scalar(context.converged)}",
        f"prefix: {context.prefix}",
        f"outdir: {context.outdir}",
        f"nkpoints: {scalar(context.nkpoints)}",
        f"nbands: {scalar(context.nbands)}",
        f"nspin: {scalar(context.nspin)}",
    ]
    if context.artifacts:
        lines.append("artifacts:")
        for artifact in context.artifacts:
            state = "exists" if artifact.exists else "missing"
            lines.append(f"  {artifact.kind} {state} {artifact.path}")
    else:
        lines.append("artifacts: (none)")
    return "\n".join(lines)


def _handle_inspect(args: argparse.Namespace) -> int:
    context = inspect_run(
        args.dir,
        config=args.config,
        prefix=args.prefix,
        outdir=args.outdir,
    )
    if args.json:
        print(json.dumps(inspect_payload(context), indent=2, ensure_ascii=False))
    else:
        print(_inspect_text(context))
    return 0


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
    parser.add_argument(
        "--menu",
        action="store_true",
        help="enter the interactive menu (interactive terminal only)",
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
            "--menu requires an interactive terminal",
            hint="run arestools from a terminal or use a subcommand",
        )
    return menu.run(execute=main)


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
        if args.menu:
            return _run_menu()
        return _dispatch(args, parser)
    except AresToolsError as error:
        return _fail(error)
