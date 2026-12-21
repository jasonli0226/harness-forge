import subprocess
import tempfile
import uuid
from pathlib import Path

import pytest

from harness_forge.sandbox import (
    SANDBOX_HOME,
    python_runtime_binds,
    sandbox_command,
    sandbox_path_env,
)
from harness_forge.tasks import load_tasks, materialize, run_pytest

TASKS_DIR = Path(__file__).resolve().parent.parent / "tasks"
EXAMPLE = "_example_off_by_one"


def _run(cmd: str, workspace: Path, *, network=False, home_files=None, env=None):
    cmd = sandbox_command(
        ["sh", "-c", cmd], workspace, python_runtime_binds(),
        {"PATH": sandbox_path_env(), **(env or {})}, network, home_files or {},
    )
    return subprocess.run(cmd.argv, env=cmd.env, capture_output=True, text=True, timeout=60,
                          check=False)


# ---------------------------------------------------------------- argv shape

def test_argv_shares_net_only_when_asked(tmp_path):
    off = sandbox_command(["true"], tmp_path, [], {"PATH": "/usr/bin"}, False).argv
    on = sandbox_command(["true"], tmp_path, [], {"PATH": "/usr/bin"}, True).argv
    assert "--unshare-all" in off and "--unshare-all" in on
    assert "--share-net" not in off
    assert "--share-net" in on
    assert "--die-with-parent" in off
    assert off[-2:] == ["--", "true"] or off[-1] == "true"


def test_argv_forces_sandbox_home_and_rejects_bad_home_files(tmp_path):
    cmd = sandbox_command(["true"], tmp_path, [], {"PATH": "/usr/bin", "HOME": "/root"}, False)
    assert cmd.env == {"PATH": "/usr/bin", "HOME": str(SANDBOX_HOME)}
    src = tmp_path / "f"
    src.write_text("x")
    for bad in ("/abs/path", "../escape", "a/../../b"):
        with pytest.raises(ValueError):
            sandbox_command(["true"], tmp_path, [], {}, False, {bad: src})


def test_env_values_never_appear_in_argv(tmp_path):
    # argv is world-readable via /proc/<pid>/cmdline; secrets must travel in the environ
    secret = "sk-test-" + uuid.uuid4().hex
    cmd = sandbox_command(["true"], tmp_path, [], {"PATH": "/usr/bin", "KEY": secret}, False)
    assert cmd.env["KEY"] == secret
    assert not any(secret in a for a in cmd.argv)
    assert "--setenv" not in cmd.argv and "--clearenv" not in cmd.argv


# ---------------------------------------------------------------- behaviour


@pytest.mark.bwrap
def test_sandbox_sees_only_the_given_env(tmp_path, monkeypatch):
    monkeypatch.setenv("HFORGE_HOST_ONLY", "leaked")
    res = _run('printf "%s|%s|%s" "${HFORGE_HOST_ONLY:-unset}" "$GIVEN" "$HOME"', tmp_path,
               env={"GIVEN": "yes"})
    assert res.returncode == 0, res.stderr
    assert res.stdout == f"unset|yes|{SANDBOX_HOME}"

@pytest.mark.bwrap
def test_sandbox_cannot_write_outside_workspace(tmp_path):
    ws = tmp_path / "ws"
    ws.mkdir()
    probe = f"hforge-probe-{uuid.uuid4().hex}"
    host_tmp = Path(tempfile.gettempdir()) / probe
    venv_target = python_runtime_binds()[0] / probe
    res = _run(
        f'echo x > "$HOME/../{probe}"; echo x > /tmp/{probe}; '
        f'echo x > "{venv_target}" && echo VENV_WRITABLE; echo ok > inside.txt',
        ws,
    )
    assert res.returncode == 0, res.stderr
    assert "VENV_WRITABLE" not in res.stdout
    assert not host_tmp.exists()
    assert not (SANDBOX_HOME.parent / probe).exists()
    assert not venv_target.exists()
    assert (ws / "inside.txt").read_text() == "ok\n"


@pytest.mark.bwrap
def test_sandbox_home_is_empty(tmp_path):
    res = _run('ls -A "$HOME"; echo "home=$HOME"', tmp_path)
    assert res.returncode == 0, res.stderr
    assert res.stdout == f"home={SANDBOX_HOME}\n"


@pytest.mark.bwrap
def test_sandbox_home_files_are_seeded_and_home_stays_writable(tmp_path):
    src = tmp_path / "store.json"
    src.write_text('{"k": 1}')
    ws = tmp_path / "ws"
    ws.mkdir()
    res = _run(
        'cat "$HOME/.pi/agent/models-store.json"; echo; '
        'echo "{}" > "$HOME/.pi/agent/auth.json" && echo writable',
        ws, home_files={".pi/agent/models-store.json": src},
    )
    assert res.returncode == 0, res.stderr
    assert res.stdout.splitlines() == ['{"k": 1}', "writable"]


@pytest.mark.bwrap
def test_sandbox_no_network_when_disabled(tmp_path):
    res = _run(
        "python -c \"import socket; socket.create_connection(('1.1.1.1',53),2)\"", tmp_path,
    )
    assert res.returncode != 0
    assert "Network is unreachable" in res.stderr or "Errno" in res.stderr


@pytest.mark.bwrap
def test_sandbox_gives_python_and_pytest(tmp_path):
    res = _run("python --version && python3 --version && pytest --version", tmp_path)
    assert res.returncode == 0, res.stderr


# ---------------------------------------------------------------- run_pytest

def _example_tree(tmp_path: Path) -> Path:
    task = {t.id: t for t in load_tasks(TASKS_DIR, "dev", include_inactive=True)}[EXAMPLE]
    tree = tmp_path / "tree"
    materialize(task, tree)
    return tree


def _junit_dirs() -> set[str]:
    return {p.name for p in Path(tempfile.gettempdir()).glob("hforge-junit-*")}


@pytest.mark.bwrap
def test_pytest_runs_in_sandbox(tmp_path):
    tree = _example_tree(tmp_path)
    (tree / "tests" / "test_sandboxed.py").write_text(
        "import os, socket, pytest\n"
        "def test_home_is_sandbox_home():\n"
        f"    assert os.environ['HOME'] == {str(SANDBOX_HOME)!r}\n"
        "def test_no_network():\n"
        "    with pytest.raises(OSError):\n"
        "        socket.create_connection(('1.1.1.1', 53), 2)\n"
    )
    before = _junit_dirs()
    res = run_pytest(tree, 60)
    assert res.ran == 1 + 2  # the visible repro test + the two probes
    assert res.failed == 1  # only the planted repro failure
    assert res.exit_code == 1
    assert res.junit_path is None
    assert _junit_dirs() == before  # temp junit dir cleaned up


@pytest.mark.bwrap
def test_run_pytest_copies_junit_when_asked(tmp_path):
    tree = _example_tree(tmp_path)
    dest = tmp_path / "out" / "junit.xml"
    res = run_pytest(tree, 60, junit_path=dest)
    assert res.junit_path == dest
    assert "<testsuite" in dest.read_text()
