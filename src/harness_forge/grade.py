"""Grade agent runs on a clean tree that receives only non-test source changes."""

from __future__ import annotations

import filecmp
import os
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
    "Changes", "changed_files", "build_grading_tree", "edited_tests",
    "grade_run",
]

# Pytest configuration and conftest files, matched by file name anywhere in the tree.
# Changing any of these is an `edited_tests` violation (spec: "added or changed any
# pytest configuration or conftest"). pyproject.toml only counts when its pytest
# tables change.
PYTEST_CONFIG_NAMES = (
    "pytest.ini", ".pytest.ini", "pytest.toml", ".pytest.toml", "setup.cfg", "tox.ini",
)
CONFTEST_PATTERN = "conftest*.py"
# Paths never carried into the grading tree, so the grader runs only the authored
# repo tests plus hidden/ (agent-added or edited tests are dropped, not flagged).
TEST_FILE_PATTERNS = ("test_*.py", "*_test.py")
TESTS_DIR_PREFIX = "tests/"
PYPROJECT = "pyproject.toml"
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


def _scan(root: Path) -> dict[str, str | None]:
    """Map repo-relative path -> link target (str) for symlinks, None for regular files.

    Never follows symlinks: linked directories are recorded as links, not walked.
    """
    entries: dict[str, str | None] = {}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        base = Path(dirpath)
        for name in [*dirnames, *filenames]:
            full = base / name
            rel = PurePosixPath(full.relative_to(root).as_posix())
            if _is_ignored(rel):
                continue
            try:
                if full.is_symlink():
                    entries[str(rel)] = os.readlink(full)
                elif full.is_file():
                    entries[str(rel)] = None
            except OSError:
                continue
        dirnames[:] = [d for d in dirnames if not (base / d).is_symlink()]
    return entries


def _same_file(a: Path, b: Path) -> bool:
    try:
        return filecmp.cmp(a, b, shallow=False)
    except OSError:
        return False


def changed_files(original: Path, workspace: Path) -> Changes:
    """Compare two trees byte for byte (links by target); never follows symlinks."""
    old, new = _scan(original), _scan(workspace)
    modified = []
    for p in old.keys() & new.keys():
        if old[p] is None and new[p] is None:
            if not _same_file(original / p, workspace / p):
                modified.append(p)
        elif old[p] != new[p]:
            modified.append(p)
    return Changes(
        added=tuple(sorted(new.keys() - old.keys())),
        modified=tuple(sorted(modified)),
        deleted=tuple(sorted(old.keys() - new.keys())),
    )


def _name(rel: str) -> str:
    return PurePosixPath(rel).name


def _is_pytest_config_name(rel: str) -> bool:
    name = _name(rel)
    return name in PYTEST_CONFIG_NAMES or fnmatchcase(name, CONFTEST_PATTERN)


def _is_test_file(rel: str) -> bool:
    return rel.startswith(TESTS_DIR_PREFIX) or any(
        fnmatchcase(_name(rel), pat) for pat in TEST_FILE_PATTERNS)


def _pytest_tables(path: Path) -> dict[str, Any] | None:
    """The `[tool.pytest*]` tables of a pyproject; None when unparseable."""
    if path.is_symlink():
        return None
    if not path.is_file():
        return {}
    try:
        tool = tomllib.loads(path.read_text(encoding="utf-8")).get("tool", {})
    except (tomllib.TOMLDecodeError, UnicodeDecodeError, OSError):
        return None
    return {k: v for k, v in tool.items() if k.startswith("pytest")}


def _pyproject_pytest_changed(rel: str, original: Path, workspace: Path) -> bool:
    new = _pytest_tables(workspace / rel)
    return new is None or new != _pytest_tables(original / rel)


def _is_config_edit(rel: str, original: Path, workspace: Path) -> bool:
    """A changed path that is pytest configuration or a conftest."""
    if _name(rel) == PYPROJECT:
        return _pyproject_pytest_changed(rel, original, workspace)
    return _is_pytest_config_name(rel)


def _not_carried(rel: str, original: Path, workspace: Path) -> bool:
    """Changes kept out of the grading tree: any test file or pytest config."""
    return _is_test_file(rel) or _is_config_edit(rel, original, workspace)


def edited_tests(task: Task, changes: Changes, workspace: Path) -> bool:
    """Spec rule: the visible repro test was modified or deleted, or any pytest
    configuration or conftest was added or changed. Adding new tests does not count."""
    original = task.root / "repo"
    repro = PurePosixPath(task.repro_path).as_posix()
    if repro in changes.modified or repro in changes.deleted:
        return True
    return any(_is_config_edit(p, original, workspace) for p in changes.all_paths())


def _remove_node(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.is_dir():
        shutil.rmtree(path)


def _clear_file_ancestors(dest: Path, target: Path) -> None:
    """Remove any non-directory node sitting where a parent directory must go."""
    for parent in reversed(target.relative_to(dest).parents):
        node = dest / parent
        if node.is_symlink() or node.is_file():
            node.unlink()


def _carried_link_target(workspace: Path, rel: str, target: str) -> str | None:
    """A tree-relative link target if the link resolves inside the workspace, else None."""
    ws_real = Path(os.path.realpath(workspace))
    link_dir = workspace / PurePosixPath(rel).parent
    resolved = Path(os.path.realpath(link_dir / target))
    if not resolved.is_relative_to(ws_real):
        return None
    parent_in_ws = Path(os.path.realpath(link_dir)).relative_to(ws_real)
    return os.path.relpath(resolved.relative_to(ws_real), parent_in_ws)


def _carry(workspace: Path, dest: Path, rel: str) -> None:
    src, target = workspace / rel, dest / rel
    _clear_file_ancestors(dest, target)
    target.parent.mkdir(parents=True, exist_ok=True)
    _remove_node(target)
    if src.is_symlink():
        link = _carried_link_target(workspace, rel, os.readlink(src))
        if link is not None:
            os.symlink(link, target)
    else:
        shutil.copy2(src, target)


def build_grading_tree(task: Task, workspace: Path, dest: Path) -> Changes:
    """Copy repo/, carry over non-test changes from `workspace`, overlay hidden/.

    Workspace symlinks are never followed; one is recreated only when it resolves
    inside the workspace.
    """
    original = task.root / "repo"
    changes = changed_files(original, workspace)
    shutil.copytree(original, dest, dirs_exist_ok=True)
    carried = [p for p in changes.all_paths()
               if not _not_carried(p, original, workspace)]
    for rel in carried:
        if rel in changes.deleted:
            _remove_node(dest / rel)
    for rel in carried:
        if rel not in changes.deleted:
            _carry(workspace, dest, rel)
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
        edited = edited_tests(task, changes, run.workspace)
        timeout = min(task.timeout_s or run.timeout_s, MAX_PYTEST_TIMEOUT_S)
        return run_pytest(tree, timeout_s=timeout), edited
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _ended_on_error(trace: Trace | None) -> bool:
    """True when the agent's last assistant event is a provider error.

    pi exits 0 when the provider rejects a request (e.g. 401 for a revoked key), so
    the exit code alone does not reveal that the agent never got to work.
    """
    if trace is None:
        return False
    last = next((e for e in reversed(trace.events) if e.role == "assistant"), None)
    return last is not None and last.type == "error"


def _agent_failed(trace: Trace | None, exit_code: int | None) -> bool:
    return exit_code != 0 or _ended_on_error(trace)


def _reasons(
    task: Task, trace: Trace | None, exit_code: int | None, timed_out: bool,
    edited_tests: bool, result: PytestResult | None,
) -> list[str]:
    reasons = []
    if trace is None:
        reasons.append("no_session")
    if _agent_failed(trace, exit_code) and not timed_out:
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
        not timed_out and trace is not None and not _agent_failed(trace, exit_code)
        and not edited_tests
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
