"""hforge command line interface."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

NOT_WIRED_EXIT = 2
ERROR_EXIT = 1
FAKE_MODES = ("reference", "noop", "crash", "leak")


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
    run.add_argument("--tasks-dir", type=Path, default=Path("tasks"))
    run.add_argument("--runs-dir", type=Path, default=Path("runs"))
    run.add_argument("--fake-mode", choices=FAKE_MODES, default="reference",
                     help="fake agent behaviour (only used when the experiment's agent is fake)")

    report = sub.add_parser("report", help="aggregate runs into a report")
    report.add_argument("runs_dir", type=Path)
    report.add_argument("--out", type=Path)
    report.add_argument("--tasks-dir", type=Path, default=Path("tasks"))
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


def _dry_run(cfg, groups) -> int:
    from collections import Counter

    from harness_forge.runner import preflight

    runs = [r for g in groups for r in g]
    cells = Counter((r.model_id, r.condition) for r in runs)
    for model in cfg.models:
        for condition in cfg.conditions:
            print(f"{model.id} x {condition}: {cells[(model.id, condition)]}")
    pending = sum(1 for r in runs if not (r.run_dir / "grade.json").is_file())
    print(f"total runs: {len(runs)}")
    print(f"pending runs: {pending}")
    print(f"estimate: ${preflight(cfg, groups):.2f} (budget ${cfg.budget_usd:.2f})")
    return 0


def _make_adapter(cfg, tasks_dir: Path, fake_mode: str):
    from harness_forge.adapters import FakeAdapter, PiAdapter

    if cfg.agent == "fake":
        return FakeAdapter(fake_mode, tasks_dir)
    return PiAdapter.from_host()


def _run(experiment: Path, dry_run: bool, tasks_dir: Path, runs_dir: Path,
         fake_mode: str) -> int:
    import os

    from harness_forge.adapters.base import KEY_ENV
    from harness_forge.config import load_experiment
    from harness_forge.runner import (
        PreflightOverBudget, load_split_tasks, plan_runs, run_experiment,
    )

    cfg = load_experiment(experiment)
    if dry_run:
        try:
            tasks = load_split_tasks(tasks_dir, cfg.split, cfg.tasks)
        except ValueError as exc:
            print(f"hforge run: {exc}", file=sys.stderr)
            return ERROR_EXIT
        return _dry_run(cfg, plan_runs(cfg, tasks, runs_dir))
    key = os.environ.get(KEY_ENV)
    secrets = [key] if key else []
    try:
        adapter = _make_adapter(cfg, tasks_dir, fake_mode)
        summary = run_experiment(cfg, tasks_dir, runs_dir, adapter, secrets)
    except (PreflightOverBudget, RuntimeError, ValueError) as exc:
        print(f"hforge run: {exc}", file=sys.stderr)
        return ERROR_EXIT
    print(f"done: {summary.done}, skipped: {summary.skipped}, "
          f"spent: ${summary.spent_usd:.2f}, stopped_for_budget: {summary.stopped_for_budget}")
    return 0


def _report(runs_dir: Path, out: Path | None, tasks_dir: Path) -> int:
    import json

    from harness_forge.report import load_grades, render_markdown
    from harness_forge.tasks import load_tasks

    meta_path = runs_dir / "meta.json"
    if not meta_path.is_file():
        print(f"hforge report: no meta.json in {runs_dir}", file=sys.stderr)
        return ERROR_EXIT
    try:
        meta = json.loads(meta_path.read_text())
        grades = load_grades(runs_dir)
        tasks = load_tasks(tasks_dir, "all", include_inactive=True)
    except (OSError, ValueError) as exc:
        print(f"hforge report: {exc}", file=sys.stderr)
        return ERROR_EXIT
    if not grades:
        print(f"hforge report: no grade.json files under {runs_dir}", file=sys.stderr)
        return ERROR_EXIT
    try:
        text = render_markdown(grades, tasks, meta)
    except KeyError as exc:
        print(f"hforge report: missing field {exc} in {meta_path} or a grade.json under "
              f"{runs_dir}", file=sys.stderr)
        return ERROR_EXIT
    if out is None:
        print(text, end="")
    else:
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text)
        print(f"wrote {out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "tasks" and args.tasks_command == "check":
        return _tasks_check(args.task, args.tasks_dir)
    if args.command == "run":
        return _run(args.experiment, args.dry_run, args.tasks_dir, args.runs_dir, args.fake_mode)
    if args.command == "report":
        return _report(args.runs_dir, args.out, args.tasks_dir)
    print(f"hforge {args.command}: not implemented yet", file=sys.stderr)
    return NOT_WIRED_EXIT


if __name__ == "__main__":
    sys.exit(main())
