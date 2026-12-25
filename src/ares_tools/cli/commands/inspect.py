"""Run-inspection CLI handler."""

from __future__ import annotations

import argparse
import json

from ares_tools.ares.artifacts import (
    RunContext,
    inspect_payload,
    inspect_run,
)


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
