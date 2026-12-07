"""Grade agent runs on a clean tree that receives only non-test source changes."""

from __future__ import annotations

import filecmp
import shutil
import tempfile
import tomllib
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path, PurePosixPath
from typing import Any

from harness_forge.models import RunSpec, Trace, Usage
from harness_forge.tasks import PytestResult, Task, run_pytest
from harness_forge.trace import no_verification, skill_loaded

__all__ = [
    "TEST_CONFIG_PATTERNS", "Changes", "changed_files", "build_grading_tree", "grade_run",
]

TEST_CONFIG_PATTERNS = (
    "tests/**", "**/conftest*.py", "pytest.ini", "setup.cfg", "tox.ini", "pyproject.toml",
)
PYPROJECT = "pyproject.toml"
TESTS_PREFIX = "tests/"
CONFTEST_GLOB = "conftest*.py"
ROOT_CONFIG_FILES = ("pytest.ini", "setup.cfg", "tox.ini")
MAX_PYTEST_TIMEOUT_S = 300
IGNORED_DIRS = ("__pycache__", ".pytest_cache")
IGNORED_SUFFIXES = (".pyc",)


@dataclass(frozen=True)
class Changes:
    added: tuple[str, ...] = ()
    modified: tuple[str, ...] = ()
    deleted: tuple[str, ...] = ()

    def all_paths(self) -> tuple[str, ...]:
        return tuple(sorted({*self.added, *self.modified, *self.deleted}))


def _is_ignored(rel: PurePosixPath) -> bool:
    return any(part in IGNORED_DIRS for part in rel.parts) or rel.suffix in IGNORED_SUFFIXES


def _list_files(root: Path) -> set[str]:
    files = set()
    for path in root.rglob("*"):
        if not path.is_file() and not path.is_symlink():
            continue
        rel = PurePosixPath(path.relative_to(root).as_posix())
        if not _is_ignored(rel):
            files.add(str(rel))
    return files


def changed_files(original: Path, workspace: Path) -> Changes:
    """Compare two trees byte for byte; paths are repo-relative POSIX strings."""
    old, new = _list_files(original), _list_files(workspace)
    modified = tuple(sorted(
        p for p in old & new
        if not filecmp.cmp(original / p, workspace / p, shallow=False)
    ))
    return Changes(
        added=tuple(sorted(new - old)), modified=modified, deleted=tuple(sorted(old - new)),
    )


def _is_test_config_path(rel: str) -> bool:
    if rel.startswith(TESTS_PREFIX):
        return True
    if fnmatchcase(PurePosixPath(rel).name, CONFTEST_GLOB):
        return True
    return rel in ROOT_CONFIG_FILES or rel == PYPROJECT


def _pytest_tables(path: Path) -> dict[str, Any] | None:
    """The `[tool.pytest*]` tables of a pyproject; None when unparseable."""
    if not path.is_file():
        return {}
    try:
        tool = tomllib.loads(path.read_text(encoding="utf-8")).get("tool", {})
    except (tomllib.TOMLDecodeError, UnicodeDecodeError, OSError):
        return None
    return {k: v for k, v in tool.items() if k.startswith("pytest")}


def _pyproject_pytest_changed(original: Path, workspace: Path) -> bool:
    new = _pytest_tables(workspace / PYPROJECT)
    return new is None or new != _pytest_tables(original / PYPROJECT)


def _is_test_config_edit(rel: str, original: Path, workspace: Path) -> bool:
    if rel == PYPROJECT:
        return _pyproject_pytest_changed(original, workspace)
    return _is_test_config_path(rel)


def build_grading_tree(task: Task, workspace: Path, dest: Path) -> Changes:
    """Copy repo/, carry over non-test changes from `workspace`, overlay hidden/."""
    original = task.root / "repo"
    changes = changed_files(original, workspace)
    shutil.copytree(original, dest, dirs_exist_ok=True)
    for rel in changes.all_paths():
        if _is_test_config_edit(rel, original, workspace):
            continue
        target = dest / rel
        if rel in changes.deleted:
            target.unlink(missing_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(workspace / rel, target)
    hidden = task.root / "hidden"
    if hidden.is_dir():
        shutil.copytree(hidden, dest, dirs_exist_ok=True)
    return changes


def _usage_dict(usage: Usage | None) -> dict[str, Any]:
    if usage is None:
        return {"tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0,
                "providers": [], "response_ids": [], "models_called": []}
    return {
        "tokens_in": usage.tokens_in, "tokens_out": usage.tokens_out,
        "cost_usd": usage.cost_usd, "providers": list(usage.providers),
        "response_ids": list(usage.response_ids), "models_called": list(usage.models_called),
    }


def _grade_tree(task: Task, run: RunSpec) -> tuple[PytestResult | None, bool]:
    """Run the hidden tests on a clean tree. Returns (result or None, edited_tests)."""
    if not run.workspace.is_dir():
        return None, False
    tmp = Path(tempfile.mkdtemp(prefix="hforge-grade-"))
    try:
        tree = tmp / "tree"
        changes = build_grading_tree(task, run.workspace, tree)
        original = task.root / "repo"
        edited = any(_is_test_config_edit(p, original, run.workspace)
                     for p in changes.all_paths())
        timeout = min(task.timeout_s or run.timeout_s, MAX_PYTEST_TIMEOUT_S)
        return run_pytest(tree, timeout_s=timeout), edited
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _reasons(
    task: Task, trace: Trace | None, exit_code: int | None, timed_out: bool,
    edited_tests: bool, result: PytestResult | None,
) -> list[str]:
    reasons = []
    if trace is None:
        reasons.append("no_session")
    if exit_code != 0 and not timed_out:
        reasons.append("agent_error")
    if timed_out:
        reasons.append("timeout")
    if edited_tests:
        reasons.append("edited_tests")
    if result is not None and (result.ran != task.expected_test_count or result.skipped):
        reasons.append("collection_mismatch")
    if result is not None and result.failed:
        reasons.append("hidden_tests_failed")
    return reasons


def grade_run(
    task: Task, run: RunSpec, trace: Trace | None, exit_code: int | None,
    timed_out: bool, wall_s: float, *, started_at: str = "",
) -> dict[str, Any]:
    """Grade one run and return the grade.json dict."""
    result, edited_tests = _grade_tree(task, run)
    ran, failed, skipped = (
        (result.ran, result.failed, result.skipped) if result else (0, 0, 0)
    )
    passed = (
        not timed_out and trace is not None and exit_code == 0 and not edited_tests
        and result is not None and ran == task.expected_test_count
        and skipped == 0 and failed == 0
    )
    skill_ok = bool(trace and run.skill_dir is not None
                    and skill_loaded(trace, run.skill_dir.name))
    return {
        "run_id": run.run_id, "task_id": run.task_id, "split": run.split,
        "model_id": run.model_id, "condition": run.condition, "trial": run.trial,
        "passed": passed,
        "reasons": _reasons(task, trace, exit_code, timed_out, edited_tests, result),
        "tests": {"expected": task.expected_test_count, "ran": ran,
                  "failed": failed, "skipped": skipped},
        "rules": {
            "edited_tests": edited_tests,
            "no_verification": True if trace is None
            else no_verification(trace, task.repro_path),
            "skill_loaded": skill_ok,
        },
        "usage": _usage_dict(trace.usage if trace else None),
        "branch_count": trace.branch_count if trace else 0,
        "dropped_leaves": list(trace.dropped_leaves) if trace else [],
        "truncated": trace.truncated if trace else False,
        "wall_s": wall_s, "started_at": started_at, "exit_code": exit_code,
    }
