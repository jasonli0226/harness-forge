"""Task format, loader, workspace materialization and the task checker."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from collections.abc import Callable, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from harness_forge.models import Category
from harness_forge.sandbox import (
    bwrap_path, python_runtime_binds, sandbox_command, sandbox_path_env, sandbox_python,
)

__all__ = [
    "Task", "PytestResult", "load_tasks", "materialize", "run_pytest", "check_task",
]

DEFAULT_TIMEOUT_S = 600
CHECK_PYTEST_TIMEOUT_S = 120
ACTIVE_STATUSES = ("active",)
HIDDEN_MARKER = "hidden"
TIMEOUT_EXIT = -1
PYTEST_OK_EXITS = (0, 1)  # all passed / some tests failed; anything else is abnormal
NO_RESULTS = "pytest produced no results (timeout or collection failure)"


class Task(BaseModel):
    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True)

    id: str
    split: Literal["dev", "heldout"]
    category: Category
    prompt: str
    repro_path: str
    expected_test_count: int = Field(ge=1)
    timeout_s: int = DEFAULT_TIMEOUT_S
    status: Literal["active", "dropped", "example"] = "active"
    dropped_reason: str | None = None
    root: Path = Field(default=Path("."), exclude=True)


@dataclass(frozen=True)
class PytestResult:
    ran: int
    failed: int
    skipped: int
    exit_code: int  # pytest's exit code; -1 on timeout
    # Where the junit XML was kept: the caller's `junit_path`, or None when the caller
    # did not ask for it (the temp copy is always deleted).
    junit_path: Path | None


def _load_task(task_yaml: Path) -> Task:
    data = yaml.safe_load(task_yaml.read_text())
    if not isinstance(data, dict):
        raise ValueError(f"{task_yaml}: expected a mapping")
    task = Task.model_validate(data)
    return task.model_copy(update={"root": task_yaml.parent})


def load_tasks(tasks_dir: Path, split: str, include_inactive: bool = False) -> list[Task]:
    """Load tasks of `split` ('dev', 'heldout' or 'all'), sorted by id."""
    tasks = []
    for task_yaml in sorted(Path(tasks_dir).glob("*/task.yaml")):
        task = _load_task(task_yaml)
        if split != "all" and task.split != split:
            continue
        if not include_inactive and task.status not in ACTIVE_STATUSES:
            continue
        tasks.append(task)
    return sorted(tasks, key=lambda t: t.id)


def materialize(task: Task, dest: Path) -> None:
    """Copy the task's `repo/` (never `hidden/`) into `dest`."""
    shutil.copytree(task.root / "repo", dest, dirs_exist_ok=True)


def _parse_junit(junit_path: Path) -> tuple[int, int, int]:
    ran = failed = skipped = 0
    if not junit_path.is_file() or junit_path.stat().st_size == 0:
        return ran, failed, skipped
    try:
        root = ET.parse(junit_path).getroot()
    except ET.ParseError:
        return ran, failed, skipped
    for case in root.iter("testcase"):
        if case.find("skipped") is not None:
            skipped += 1
            continue
        ran += 1
        if case.find("failure") is not None or case.find("error") is not None:
            failed += 1
    return ran, failed, skipped


def run_pytest(
    tree: Path,
    timeout_s: int,
    network: bool = False,
    args: Sequence[str] = (),
    junit_path: Path | None = None,
) -> PytestResult:
    """Run pytest on `tree` inside the bwrap sandbox (no network by default).

    junit XML is written to a temp dir that is bound into the sandbox and always
    removed afterwards; pass `junit_path` to keep a copy there.
    """
    bwrap_path()  # fail fast with a clear message when bwrap is missing
    tree = Path(tree).absolute()
    junit_dir = Path(tempfile.mkdtemp(prefix="hforge-junit-"))
    try:
        junit_tmp = junit_dir / "junit.xml"
        inner = [
            str(sandbox_python()), "-m", "pytest", "-p", "no:cacheprovider",
            f"--junitxml={junit_tmp}", "-q", *args,
        ]
        env = {"PATH": sandbox_path_env(), "PYTHONDONTWRITEBYTECODE": "1"}
        cmd = sandbox_command(
            inner, tree, python_runtime_binds(), env, network, rw_binds=[junit_dir],
        )
        try:
            proc = subprocess.run(
                cmd.argv, env=cmd.env, capture_output=True, text=True, timeout=timeout_s,
                check=False,
            )
            exit_code = proc.returncode
        except subprocess.TimeoutExpired:
            exit_code = TIMEOUT_EXIT
        ran, failed, skipped = _parse_junit(junit_tmp)
        kept = None
        if junit_path is not None and junit_tmp.is_file():
            junit_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(junit_tmp, junit_path)
            kept = junit_path
        return PytestResult(ran, failed, skipped, exit_code, kept)
    finally:
        shutil.rmtree(junit_dir, ignore_errors=True)


@contextmanager
def _fresh_tree(task: Task, *, patch: str | None = None, hidden: bool = False):
    """A fresh temp copy of repo/, optionally patched and overlaid with hidden/."""
    tmp = Path(tempfile.mkdtemp(prefix="hforge-check-"))
    try:
        tree = tmp / "tree"
        materialize(task, tree)
        if patch is not None:
            _apply_patch(tree, task.root / patch)
        if hidden:
            shutil.copytree(task.root / "hidden", tree, dirs_exist_ok=True)
        yield tree
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _apply_patch(tree: Path, patch_path: Path) -> None:
    proc = subprocess.run(
        ["git", "apply", str(patch_path.resolve())],
        cwd=tree, capture_output=True, text=True, check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git apply {patch_path.name} failed: {proc.stderr.strip()}")


def _run_in(task: Task, *, patch=None, hidden=False, args=()) -> PytestResult:
    with _fresh_tree(task, patch=patch, hidden=hidden) as tree:
        timeout = min(task.timeout_s, CHECK_PYTEST_TIMEOUT_S)
        return run_pytest(tree, timeout, args=args)


def _abnormal(label: str, res: PytestResult) -> list[str]:
    """A run with no results or an abnormal exit is its own problem, not a pass/fail."""
    if res.ran == 0:
        return [f"{label}: {NO_RESULTS}"]
    if res.exit_code not in PYTEST_OK_EXITS:
        return [f"{label}: pytest exited with code {res.exit_code} "
                "(collection error or interruption)"]
    return []


def _check_repro_fails(task: Task) -> list[str]:
    res = _run_in(task, args=[task.repro_path])
    if abnormal := _abnormal("repro test", res):
        return abnormal
    if res.failed == 0:
        return [f"repro test {task.repro_path} does not fail on repo/ as-is"]
    return []


def _hidden_test_paths(task: Task) -> list[str]:
    hidden = task.root / "hidden"
    return sorted(p.relative_to(hidden).as_posix() for p in hidden.rglob("test_*.py"))


def _check_hidden_fails(task: Task) -> list[str]:
    res = _run_in(task, hidden=True, args=_hidden_test_paths(task))
    if abnormal := _abnormal("hidden tests", res):
        return abnormal
    if res.failed == 0:
        return ["hidden tests pass without any patch (nothing planted)"]
    return []


def _check_reference(task: Task) -> list[str]:
    try:
        res = _run_in(task, patch="reference.patch", hidden=True)
    except RuntimeError as exc:
        return [f"reference patch: {exc}"]
    if abnormal := _abnormal("reference patch", res):
        return abnormal
    problems = []
    if res.failed or res.exit_code != 0:
        problems.append(
            f"reference patch does not fix everything (failed={res.failed}, "
            f"exit={res.exit_code})"
        )
    if res.skipped:
        problems.append(f"reference run skipped {res.skipped} test(s)")
    if res.ran != task.expected_test_count:
        problems.append(
            f"expected_test_count is {task.expected_test_count} but reference run "
            f"executed {res.ran}"
        )
    return problems


def _check_naive(task: Task) -> list[str]:
    if not (task.root / "naive.patch").is_file():
        return []
    try:
        res = _run_in(task, patch="naive.patch", hidden=True, args=_hidden_test_paths(task))
    except RuntimeError as exc:
        return [f"naive patch: {exc}"]
    if abnormal := _abnormal("naive patch", res):
        return abnormal
    if res.failed == 0:
        return ["naive patch passes all hidden tests (hidden tests too weak)"]
    return []


def _check_no_hidden_reference(task: Task) -> list[str]:
    problems = []
    for path in sorted((task.root / "repo").rglob("*")):
        if not path.is_file():
            continue
        try:
            text = path.read_text(errors="replace")
        except OSError:
            continue
        if HIDDEN_MARKER in text:
            rel = path.relative_to(task.root / "repo").as_posix()
            problems.append(f"repo/{rel} references '{HIDDEN_MARKER}'")
    return problems


def check_task(task: Task) -> list[str]:
    """Return the problems found with `task`; empty means the task is OK."""
    checks: list[Callable[[Task], list[str]]] = [
        _check_repro_fails,
        _check_hidden_fails,
        _check_reference,
        _check_naive,
        _check_no_hidden_reference,
    ]
    problems: list[str] = []
    for check in checks:
        try:
            problems.extend(check(task))
        except Exception as exc:  # surface any harness failure as a problem
            problems.append(f"{check.__name__.removeprefix('_check_')}: {exc}")
    return problems
