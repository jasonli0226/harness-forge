"""hforge command line interface."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

NOT_WIRED_EXIT = 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="hforge")
    sub = parser.add_subparsers(dest="command", required=True)

    tasks = sub.add_parser("tasks", help="task set commands")
    tasks_sub = tasks.add_subparsers(dest="tasks_command", required=True)
    check = tasks_sub.add_parser("check", help="validate the task set")
    check.add_argument("--task", metavar="ID")

    run = sub.add_parser("run", help="run an experiment")
    run.add_argument("experiment", type=Path)
    run.add_argument("--dry-run", action="store_true")

    report = sub.add_parser("report", help="aggregate runs into a report")
    report.add_argument("runs_dir", type=Path)
    report.add_argument("--out", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    print(f"hforge {args.command}: not implemented yet", file=sys.stderr)
    return NOT_WIRED_EXIT


if __name__ == "__main__":
    sys.exit(main())
