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
    check.add_argument("--tasks-dir", type=Path, default=Path("tasks"))

    run = sub.add_parser("run", help="run an experiment")
    run.add_argument("experiment", type=Path)
    run.add_argument("--dry-run", action="store_true")

    report = sub.add_parser("report", help="aggregate runs into a report")
    report.add_argument("runs_dir", type=Path)
    report.add_argument("--out", type=Path)
    return parser


def _tasks_check(task_id: str | None, tasks_dir: Path) -> int:
    from harness_forge.tasks import check_task, load_tasks

    if task_id is not None:
        tasks = [t for t in load_tasks(tasks_dir, "all", include_inactive=True) if t.id == task_id]
        if not tasks:
            print(f"{task_id}: FAIL\n  task not found in {tasks_dir}")
            return 1
    else:
        tasks = load_tasks(tasks_dir, "all")
    failed = False
    for task in tasks:
        problems = check_task(task)
        if problems:
            failed = True
            print(f"{task.id}: FAIL")
            for problem in problems:
                print(f"  {problem}")
        else:
            print(f"{task.id}: ok")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "tasks" and args.tasks_command == "check":
        return _tasks_check(args.task, args.tasks_dir)
    print(f"hforge {args.command}: not implemented yet", file=sys.stderr)
    return NOT_WIRED_EXIT


if __name__ == "__main__":
    sys.exit(main())
