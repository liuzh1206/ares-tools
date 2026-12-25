"""Help and version menu actions."""

from __future__ import annotations

from .engine import MenuContext, _execute


def _action_help(ctx: MenuContext) -> None:
    _execute(ctx, ["--help"])


def _action_version(ctx: MenuContext) -> None:
    _execute(ctx, ["--version"])
