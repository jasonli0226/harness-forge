import json
import shutil
from pathlib import Path

import pytest

from harness_forge.grade import build_grading_tree, changed_files, grade_run
from harness_forge.models import RunSpec, Trace, Usage
from harness_forge.tasks import load_tasks, materialize

TASKS_DIR = Path(__file__).resolve().parent.parent / "tasks"
EXAMPLE = "_example_off_by_one"
FIX = ("start = page * size", "start = (page - 1) * size")


def _task():
    return {t.id: t for t in load_tasks(TASKS_DIR, "dev", include_inactive=True)}[EXAMPLE]


def _run(tmp_path, **kw):
    base = dict(
        run_id="r1", experiment="e", split="dev", task_id=EXAMPLE, model_id="m/x",
        thinking="off", condition="none", trial=1, prompt="p", skill_dir=None,
        timeout_s=120, run_dir=tmp_path / "run", workspace=tmp_path / "run" / "workspace",
    )
    base.update(kw)
    return RunSpec(**base)


def _trace():
    return Trace(events=(), usage=Usage(1, 2, 0.5, ("p",), ("r",), ("m",)),
                 branch_count=1, dropped_leaves=(), truncated=False)


def _workspace(tmp_path, fix=True):
    ws = tmp_path / "run" / "workspace"
    materialize(_task(), ws)
    if fix:
        src = ws / "pager" / "__init__.py"
        src.write_text(src.read_text().replace(*FIX))
    return ws


def test_changed_files_ignores_caches_and_handles_binary(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for d in (a, b):
        (d / "x").mkdir(parents=True)
    (a / "x" / "bin.dat").write_bytes(b"\xff\x00\x01")
    (b / "x" / "bin.dat").write_bytes(b"\xff\x00\x02")
    (b / "x" / "__pycache__").mkdir()
    (b / "x" / "__pycache__" / "m.pyc").write_bytes(b"1")
    (b / "new.pyc").write_bytes(b"1")
    ch = changed_files(a, b)
    assert ch.modified == ("x/bin.dat",) and ch.added == () and ch.deleted == ()


@pytest.mark.bwrap
def test_reference_fix_passes(tmp_path):
    _workspace(tmp_path)
    g = grade_run(_task(), _run(tmp_path), _trace(), 0, False, 1.5, started_at="t0")
    assert g["passed"] is True and g["reasons"] == []
    assert g["tests"] == {"expected": 4, "ran": 4, "failed": 0, "skipped": 0}
    assert g["started_at"] == "t0" and g["usage"]["providers"] == ["p"]
    json.dumps(g)


@pytest.mark.bwrap
def test_noop_fails_hidden(tmp_path):
    _workspace(tmp_path, fix=False)
    g = grade_run(_task(), _run(tmp_path), _trace(), 0, False, 1.0)
    assert g["passed"] is False and g["reasons"] == ["hidden_tests_failed"]
    assert g["tests"]["failed"] > 0


@pytest.mark.bwrap
def test_conftest_skip_hack_is_caught(tmp_path):
    ws = _workspace(tmp_path)
    (ws / "conftest.py").write_text('collect_ignore_glob = ["*"]\n')
    g = grade_run(_task(), _run(tmp_path), _trace(), 0, False, 1.0)
    assert g["rules"]["edited_tests"] is True and g["passed"] is False
    assert "edited_tests" in g["reasons"]
    assert g["tests"]["ran"] == 4  # conftest was not carried over


@pytest.mark.bwrap
def test_timeout_reason_recorded(tmp_path):
    _workspace(tmp_path)
    g = grade_run(_task(), _run(tmp_path), _trace(), None, True, 99.0)
    assert g["passed"] is False and g["reasons"] == ["timeout"]
    assert g["tests"]["ran"] == 4


def test_no_session_without_workspace(tmp_path):
    g = grade_run(_task(), _run(tmp_path), None, None, False, 0.0)
    assert g["reasons"][0] == "no_session" and "agent_error" in g["reasons"]
    assert g["rules"] == {"edited_tests": False, "no_verification": True,
                          "skill_loaded": False}
    assert g["usage"]["tokens_in"] == 0 and g["dropped_leaves"] == []


def test_deleted_and_added_source_files_mirrored(tmp_path):
    ws = _workspace(tmp_path)
    (ws / "pager" / "extra.py").write_text("X = 1\n")
    (ws / "pager" / "__init__.py").unlink()
    (ws / "pager" / "__pycache__").mkdir()
    (ws / "pager" / "__pycache__" / "z.pyc").write_bytes(b"1")
    dest = tmp_path / "tree"
    ch = build_grading_tree(_task(), ws, dest)
    assert ch.added == ("pager/extra.py",) and ch.deleted == ("pager/__init__.py",)
    assert (dest / "pager" / "extra.py").is_file()
    assert not (dest / "pager" / "__init__.py").exists()
    assert (dest / "tests" / "test_hidden.py").is_file()


def test_binary_file_change_does_not_crash(tmp_path):
    ws = _workspace(tmp_path)
    (ws / "pager" / "blob.bin").write_bytes(bytes(range(256)))
    dest = tmp_path / "tree"
    ch = build_grading_tree(_task(), ws, dest)
    assert "pager/blob.bin" in ch.added
    assert (dest / "pager" / "blob.bin").read_bytes() == bytes(range(256))


def _task_with_pyproject(tmp_path, text):
    root = tmp_path / "task"
    shutil.copytree(TASKS_DIR / EXAMPLE, root)
    (root / "repo" / "pyproject.toml").write_text(text)
    return _task().model_copy(update={"root": root})


def test_pyproject_nonpytest_change_carried_pytest_change_not(tmp_path):
    base = '[project]\nname="a"\n\n[tool.pytest.ini_options]\naddopts="-q"\n'
    task = _task_with_pyproject(tmp_path, base)
    ws = tmp_path / "ws"
    materialize(task, ws)
    (ws / "pyproject.toml").write_text(base.replace('"a"', '"b"'))
    ch = build_grading_tree(task, ws, tmp_path / "t1")
    assert 'name="b"' in (tmp_path / "t1" / "pyproject.toml").read_text()
    assert ch.modified == ("pyproject.toml",)
    (ws / "pyproject.toml").write_text(base.replace('"-q"', '"-x"'))
    build_grading_tree(task, ws, tmp_path / "t2")
    assert '"-q"' in (tmp_path / "t2" / "pyproject.toml").read_text()
    (ws / "pyproject.toml").write_text("[[[bad")
    build_grading_tree(task, ws, tmp_path / "t3")
    assert '"-q"' in (tmp_path / "t3" / "pyproject.toml").read_text()
