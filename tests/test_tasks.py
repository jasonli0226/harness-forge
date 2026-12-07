import shutil
from pathlib import Path

import pytest

from harness_forge.cli import main
from harness_forge import tasks as tasks_mod
from harness_forge.tasks import PytestResult, check_task, load_tasks, materialize

TASKS_DIR = Path(__file__).resolve().parent.parent / "tasks"
EXAMPLE = "_example_off_by_one"


def _example(include_inactive: bool = True):
    return {t.id: t for t in load_tasks(TASKS_DIR, "dev", include_inactive=True)}[EXAMPLE]


def _copy_example(tmp_path: Path):
    dest = tmp_path / "tasks"
    shutil.copytree(TASKS_DIR / EXAMPLE, dest / EXAMPLE)
    return dest


@pytest.mark.bwrap
def test_example_task_passes_check():
    assert check_task(_example()) == []


@pytest.mark.bwrap
def test_check_flags_reference_that_does_not_fix(tmp_path):
    tasks_dir = _copy_example(tmp_path)
    (tasks_dir / EXAMPLE / "reference.patch").write_text(
        (tasks_dir / EXAMPLE / "naive.patch").read_text()
    )
    task = {t.id: t for t in load_tasks(tasks_dir, "dev", include_inactive=True)}[EXAMPLE]
    problems = check_task(task)
    assert any("reference" in p for p in problems)


@pytest.mark.bwrap
def test_check_flags_count_mismatch(tmp_path):
    tasks_dir = _copy_example(tmp_path)
    yaml_path = tasks_dir / EXAMPLE / "task.yaml"
    yaml_path.write_text(
        yaml_path.read_text().replace("expected_test_count: 4", "expected_test_count: 5")
    )
    task = {t.id: t for t in load_tasks(tasks_dir, "dev", include_inactive=True)}[EXAMPLE]
    problems = check_task(task)
    assert any("expected_test_count" in p for p in problems)


def test_load_tasks_filters_split_and_status(tmp_path):
    tasks_dir = _copy_example(tmp_path)
    assert load_tasks(tasks_dir, "dev") == []
    assert [t.id for t in load_tasks(tasks_dir, "dev", include_inactive=True)] == [EXAMPLE]
    assert load_tasks(tasks_dir, "heldout", include_inactive=True) == []
    yaml_path = tasks_dir / EXAMPLE / "task.yaml"
    yaml_path.write_text(yaml_path.read_text().replace("status: example", "status: active"))
    assert [t.id for t in load_tasks(tasks_dir, "dev")] == [EXAMPLE]
    assert [t.id for t in load_tasks(tasks_dir, "all")] == [EXAMPLE]


def test_materialize_excludes_hidden(tmp_path):
    dest = tmp_path / "ws"
    materialize(_example(), dest)
    assert (dest / "pager" / "__init__.py").is_file()
    assert (dest / "tests" / "test_repro.py").is_file()
    assert not (dest / "hidden").exists()
    assert not (dest / "tests" / "test_hidden.py").exists()


@pytest.mark.bwrap
def test_cli_tasks_check_example(capsys):
    code = main(["tasks", "check", "--task", EXAMPLE, "--tasks-dir", str(TASKS_DIR)])
    assert code == 0
    assert capsys.readouterr().out.strip() == f"{EXAMPLE}: ok"


def test_cli_tasks_check_unknown_task(capsys):
    code = main(["tasks", "check", "--task", "nope", "--tasks-dir", str(TASKS_DIR)])
    assert code == 1


@pytest.mark.bwrap
def test_cli_tasks_check_all_skips_example(capsys):
    code = main(["tasks", "check", "--tasks-dir", str(TASKS_DIR)])
    assert code == 0
    assert EXAMPLE not in capsys.readouterr().out


@pytest.mark.bwrap
@pytest.mark.parametrize("text", ["hidden/tests"])
def test_check_flags_hidden_reference_in_repo(tmp_path, text):
    tasks_dir = _copy_example(tmp_path)
    (tasks_dir / EXAMPLE / "repo" / "pager" / "extra.py").write_text(f"# {text}\n")
    task = {t.id: t for t in load_tasks(tasks_dir, "dev", include_inactive=True)}[EXAMPLE]
    assert any("hidden" in p for p in check_task(task))


NO_RESULTS = "pytest produced no results (timeout or collection failure)"


def test_check_reports_no_results_separately(monkeypatch):
    monkeypatch.setattr(tasks_mod, "_apply_patch", lambda tree, patch: None)
    monkeypatch.setattr(tasks_mod, "run_pytest", lambda *a, **k: PytestResult(0, 0, 0, -1, None))
    problems = check_task(_example())
    assert sum(NO_RESULTS in p for p in problems) == 4  # repro, hidden, reference, naive
    assert not any("does not fail" in p or "pass" in p for p in problems)
    assert not any("expected_test_count" in p for p in problems)


def test_check_reports_collection_error(monkeypatch):
    # A collection error shows up as one errored testcase with pytest exit code 2.
    monkeypatch.setattr(tasks_mod, "run_pytest", lambda *a, **k: PytestResult(1, 1, 0, 2, None))
    problems = check_task(_example())
    assert any("exited with code 2" in p for p in problems)
