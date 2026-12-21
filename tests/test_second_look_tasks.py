"""Rules for the second-look tasks (docs/superpowers/specs/2026-12-22-second-look-harder-tasks-design.md)."""

from pathlib import Path

import pytest

from harness_forge.tasks import load_tasks

TASKS_DIR = Path(__file__).resolve().parent.parent / "tasks"
NEW_DEV_IDS = tuple(f"d{n}" for n in range(15, 23))
NEW_HELDOUT_IDS = tuple(f"h{n}" for n in range(21, 41))
NEW_CATEGORIES = {"distant_symptom", "interaction", "state_caching"}
MIN_MODULES, MAX_MODULES = 5, 9
MIN_LINES, MAX_LINES = 300, 700
NEW_TIMEOUT_S = 900


def _prefix(task_id: str) -> str:
    return task_id.split("-", 1)[0]


def _source_files(task) -> list[Path]:
    repo = task.root / "repo"
    return [p for p in repo.rglob("*.py")
            if "tests" not in p.relative_to(repo).parts and p.name != "__init__.py"]


def _violations(task) -> list[str]:
    files = _source_files(task)
    lines = sum(len(p.read_text().splitlines()) for p in files)
    problems = []
    if not MIN_MODULES <= len(files) <= MAX_MODULES:
        problems.append(f"{len(files)} modules, want {MIN_MODULES}-{MAX_MODULES}")
    if not MIN_LINES <= lines <= MAX_LINES:
        problems.append(f"{lines} source lines, want {MIN_LINES}-{MAX_LINES}")
    if task.category not in NEW_CATEGORIES:
        problems.append(f"category {task.category} not in {sorted(NEW_CATEGORIES)}")
    if task.timeout_s != NEW_TIMEOUT_S:
        problems.append(f"timeout_s {task.timeout_s}, want {NEW_TIMEOUT_S}")
    want_split = "dev" if _prefix(task.id) in NEW_DEV_IDS else "heldout"
    if task.split != want_split:
        problems.append(f"split {task.split}, want {want_split}")
    return problems


ALL_TASKS = load_tasks(TASKS_DIR, "all", include_inactive=True)
NEW_TASKS = [t for t in ALL_TASKS if _prefix(t.id) in NEW_DEV_IDS + NEW_HELDOUT_IDS]


@pytest.mark.parametrize("task", NEW_TASKS, ids=lambda t: t.id)
def test_new_task_follows_second_look_rules(task):
    assert _violations(task) == []


def test_no_task_ids_beyond_second_look_ranges():
    numbered = {_prefix(t.id) for t in ALL_TASKS if not t.id.startswith("_")}
    old = {f"d{n:02d}" for n in range(1, 15)} | {f"h{n:02d}" for n in range(1, 21)}
    assert numbered <= old | set(NEW_DEV_IDS) | set(NEW_HELDOUT_IDS)


def test_rules_reject_an_old_small_task():
    old = next(t for t in ALL_TASKS if t.id == "d11-sensor-stats")
    problems = _violations(old)
    assert any("source lines" in p for p in problems)
    assert any("timeout_s" in p for p in problems)
