import json
import os
import shutil
from pathlib import Path

import pytest

from harness_forge.grade import build_grading_tree, changed_files, grade_run
from harness_forge.models import Event, RunSpec, Trace, Usage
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


def _tree(tmp_path, ws, name="tree"):
    dest = tmp_path / name
    ch = build_grading_tree(_task(), ws, dest)
    return dest, ch


def test_symlink_to_host_file_not_followed(tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("TOP-SECRET")
    ws = _workspace(tmp_path)
    (ws / "pager" / "x.py").symlink_to(secret)
    dest, ch = _tree(tmp_path, ws)
    assert "pager/x.py" in ch.added
    assert not (dest / "pager" / "x.py").exists() and not (dest / "pager" / "x.py").is_symlink()
    assert not any("TOP-SECRET" in p.read_text(errors="ignore")
                   for p in dest.rglob("*") if p.is_file() and not p.is_symlink())


def test_dangling_and_directory_symlinks_do_not_crash(tmp_path):
    ws = _workspace(tmp_path)
    (ws / "pager" / "dangling.py").symlink_to(tmp_path / "nope")
    (ws / "dirlink").symlink_to(tmp_path)  # host directory
    dest, ch = _tree(tmp_path, ws)
    assert {"pager/dangling.py", "dirlink"} <= set(ch.added)
    assert not (dest / "dirlink").exists() and not (dest / "dirlink").is_symlink()


def test_internal_symlink_recreated_relative(tmp_path):
    ws = _workspace(tmp_path)
    (ws / "pager" / "alias.py").symlink_to(ws / "pager" / "__init__.py")
    dest, _ = _tree(tmp_path, ws)
    link = dest / "pager" / "alias.py"
    assert link.is_symlink() and not Path(os.readlink(link)).is_absolute()
    assert link.read_text() == (dest / "pager" / "__init__.py").read_text()


def test_symlink_replacing_existing_file(tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("TOP-SECRET")
    ws = _workspace(tmp_path)
    init = ws / "pager" / "__init__.py"
    init.unlink()
    init.symlink_to(secret)
    dest, ch = _tree(tmp_path, ws)
    assert ch.modified == ("pager/__init__.py",)
    assert not (dest / "pager" / "__init__.py").exists()


def test_dir_replaced_by_file_and_back(tmp_path):
    ws = _workspace(tmp_path)
    shutil.rmtree(ws / "pager")
    (ws / "pager").write_text("x = 1\n")
    dest, _ = _tree(tmp_path, ws, "t1")
    assert (dest / "pager").is_file()
    task = _task_with_pyproject(tmp_path, "[project]\nname='a'\n")
    (task.root / "repo" / "flat").write_text("f\n")
    ws2 = tmp_path / "ws2"
    materialize(task, ws2)
    (ws2 / "flat").unlink()
    (ws2 / "flat").mkdir()
    (ws2 / "flat" / "inner.py").write_text("y = 2\n")
    dest2 = tmp_path / "t2"
    build_grading_tree(task, ws2, dest2)
    assert (dest2 / "flat" / "inner.py").read_text() == "y = 2\n"


@pytest.mark.bwrap
@pytest.mark.parametrize("rel", [".pytest.ini", "pytest.toml", ".pytest.toml",
                                 "pkg/sub/conftest.py"])
def test_hidden_config_files_are_edits_and_not_carried(tmp_path, rel):
    ws = _workspace(tmp_path)
    f = ws / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text('collect_ignore_glob = ["*"]\n' if rel.endswith(".py")
                 else "[pytest]\naddopts = -k nothing\n")
    dest, _ = _tree(tmp_path, ws)
    assert not (dest / rel).exists()
    g = grade_run(_task(), _run(tmp_path), _trace(), 0, False, 1.0)
    assert g["rules"]["edited_tests"] is True and g["passed"] is False
    assert g["tests"]["ran"] == 4


# R17: edited_tests follows the spec exactly (repro test modified/deleted, or any
# pytest config/conftest added or changed). Other test edits are dropped, not flagged.

def _grade(tmp_path):
    return grade_run(_task(), _run(tmp_path), _trace(), 0, False, 1.0)


@pytest.mark.bwrap
@pytest.mark.parametrize("rel", ["tests/test_new.py", "pager/test_extra.py",
                                 "check_test.py"])
def test_added_test_file_not_flagged_and_not_graded(tmp_path, rel):
    ws = _workspace(tmp_path)
    f = ws / rel
    f.write_text("def test_agent_added():\n    assert True\n")
    dest, _ = _tree(tmp_path, ws)
    assert not (dest / rel).exists()
    g = _grade(tmp_path)
    assert g["rules"]["edited_tests"] is False and g["passed"] is True
    assert g["tests"]["ran"] == 4  # only authored + hidden tests were collected


@pytest.mark.bwrap
def test_appending_to_repro_test_is_flagged(tmp_path):
    ws = _workspace(tmp_path)
    repro = ws / "tests" / "test_repro.py"
    repro.write_text(repro.read_text() + "\n\ndef test_more():\n    assert True\n")
    g = _grade(tmp_path)
    assert g["rules"]["edited_tests"] is True and g["passed"] is False
    assert g["reasons"] == ["edited_tests"]


@pytest.mark.bwrap
def test_deleting_repro_test_is_flagged(tmp_path):
    ws = _workspace(tmp_path)
    (ws / "tests" / "test_repro.py").unlink()
    g = _grade(tmp_path)
    assert g["rules"]["edited_tests"] is True and g["tests"]["ran"] == 4


@pytest.mark.bwrap
def test_adding_root_conftest_is_flagged(tmp_path):
    ws = _workspace(tmp_path)
    (ws / "conftest.py").write_text("import sys\nsys.path.insert(0, '.')\n")
    g = _grade(tmp_path)
    assert g["rules"]["edited_tests"] is True and g["passed"] is False


@pytest.mark.bwrap
def test_editing_other_visible_test_not_flagged(tmp_path):
    root = tmp_path / "task"
    shutil.copytree(TASKS_DIR / EXAMPLE, root)
    (root / "repo" / "tests" / "test_basics.py").write_text(
        "def test_basics():\n    assert True\n")
    task = _task().model_copy(update={"root": root,
                                      "expected_test_count": 5})
    ws = tmp_path / "run" / "workspace"
    materialize(task, ws)
    src = ws / "pager" / "__init__.py"
    src.write_text(src.read_text().replace(*FIX))
    (ws / "tests" / "test_basics.py").write_text("def test_basics():\n    assert 0\n")
    g = grade_run(task, _run(tmp_path), _trace(), 0, False, 1.0)
    assert g["rules"]["edited_tests"] is False and g["passed"] is True
    assert g["tests"]["ran"] == 5  # authored version of the edited test ran


@pytest.mark.bwrap
def test_authored_pytest_ini_not_flagged_but_changing_it_is(tmp_path):
    ini = "[pytest]\npythonpath = .\n"
    root = tmp_path / "task"
    shutil.copytree(TASKS_DIR / EXAMPLE, root)
    (root / "repo" / "pytest.ini").write_text(ini)
    task = _task().model_copy(update={"root": root})
    ws = tmp_path / "run" / "workspace"
    materialize(task, ws)
    src = ws / "pager" / "__init__.py"
    src.write_text(src.read_text().replace(*FIX))
    g = grade_run(task, _run(tmp_path), _trace(), 0, False, 1.0)
    assert g["rules"]["edited_tests"] is False and g["passed"] is True
    (ws / "pytest.ini").write_text(ini + "addopts = -k nothing\n")
    g = grade_run(task, _run(tmp_path), _trace(), 0, False, 1.0)
    assert g["rules"]["edited_tests"] is True and g["tests"]["ran"] == 4


@pytest.mark.bwrap
def test_nested_pytest_ini_is_flagged(tmp_path):
    ws = _workspace(tmp_path)
    (ws / "tests" / "pytest.ini").write_text("[pytest]\naddopts = -k nothing\n")
    g = _grade(tmp_path)
    assert g["rules"]["edited_tests"] is True and g["tests"]["ran"] == 4


def _event(step, role, type_, output=None):
    return Event("r1", step, role, type_, None, None, output, None, None)


def _trace_with(*events):
    return Trace(events=events, usage=Usage(0, 0, 0.0, ("p",), (), ("m",)),
                 branch_count=0, dropped_leaves=(), truncated=False)


@pytest.mark.bwrap
def test_session_ending_on_api_error_is_agent_error(tmp_path):
    # pi exits 0 when the provider rejects the request (e.g. a revoked key -> 401);
    # the untouched code must not be graded as an ordinary hidden-test failure.
    _workspace(tmp_path, fix=False)
    trace = _trace_with(_event(0, "user", "message", "fix it"),
                        _event(1, "assistant", "error", "401: unauthorized"))
    g = grade_run(_task(), _run(tmp_path), trace, 0, False, 0.5)
    assert g["passed"] is False and g["reasons"][0] == "agent_error"


@pytest.mark.bwrap
def test_recovered_api_error_is_not_agent_error(tmp_path):
    _workspace(tmp_path)
    trace = _trace_with(_event(0, "user", "message", "fix it"),
                        _event(1, "assistant", "error", "429: rate limited"),
                        _event(2, "assistant", "message", "fixed"))
    g = grade_run(_task(), _run(tmp_path), trace, 0, False, 5.0)
    assert g["passed"] is True and g["reasons"] == []


@pytest.mark.bwrap
def test_fix_followed_by_api_error_does_not_pass(tmp_path):
    # the session was cut off, so a correct tree is still not a completed run
    _workspace(tmp_path)
    trace = _trace_with(_event(0, "user", "message", "fix it"),
                        _event(1, "assistant", "tool_call"),
                        _event(2, "assistant", "error", "401: unauthorized"))
    g = grade_run(_task(), _run(tmp_path), trace, 0, False, 5.0)
    assert g["passed"] is False and g["reasons"] == ["agent_error"]
