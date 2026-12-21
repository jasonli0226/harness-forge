import json
import shutil
import subprocess
from pathlib import Path

import pytest

from harness_forge.adapters import FakeAdapter, PiAdapter, sandboxed_command
from harness_forge.models import RunSpec, make_run_id
from harness_forge.sandbox import python_runtime_binds
from harness_forge.tasks import load_tasks, materialize, run_pytest

TASKS_DIR = Path(__file__).resolve().parent.parent / "tasks"
EXAMPLE = "_example_off_by_one"
DUMMY_KEY = "sk-or-dummy-0123456789abcdef"
PROMPT = "Fix the bug."
COMMON = [
    "-p", "--mode", "json", "--model", "openrouter/z-ai/glm-5.3-flash", "--thinking", "off",
    "--offline", "--no-context-files", "--no-extensions", "--no-prompt-templates", "--no-mcp",
]


def _run(tmp_path: Path, condition="none", skill_dir=None, task_id=EXAMPLE) -> RunSpec:
    model = "z-ai/glm-5.3-flash"
    run_dir = tmp_path / "runs" / "exp" / "dev" / make_run_id(task_id, model, condition, 1)
    return RunSpec(
        run_id=make_run_id(task_id, model, condition, 1), experiment="exp", split="dev",
        task_id=task_id, model_id=model, thinking="off", condition=condition, trial=1,
        prompt=PROMPT, skill_dir=skill_dir, timeout_s=60, run_dir=run_dir,
        workspace=run_dir / "workspace",
    )


def _fake_pi_home(tmp_path: Path) -> tuple[Path, Path, Path]:
    """A fake host: ~/.pi/agent with a launcher, an install dir, auth.json and a node dir."""
    home = tmp_path / "home"
    agent = home / ".pi" / "agent"
    (agent / "bin").mkdir(parents=True)
    (agent / "install").mkdir()
    launcher = agent / "bin" / "pi"
    launcher.write_text("#!/bin/sh\n")
    launcher.chmod(0o755)
    (agent / "auth.json").write_text('{"secret": true}')
    (agent / "models-store.json").write_text("{}")
    user_bin = home / ".local" / "bin"
    user_bin.mkdir(parents=True)
    (user_bin / "pi").symlink_to(launcher)
    node_dir = tmp_path / "node" / "v24"
    (node_dir / "bin").mkdir(parents=True)
    node = node_dir / "bin" / "node"
    node.write_text("#!/bin/sh\n")
    node.chmod(0o755)
    return home, user_bin, node_dir


def _pi(tmp_path: Path, monkeypatch) -> tuple[PiAdapter, Path]:
    home, user_bin, node_dir = _fake_pi_home(tmp_path)
    monkeypatch.setenv("PATH", f"{user_bin}:{node_dir / 'bin'}:/usr/bin:/bin")
    return PiAdapter.from_host(home=home), home


# ---------------------------------------------------------------- pi argv

@pytest.mark.parametrize("condition", ["none", "original", "lite", "original-forced"])
def test_pi_argv_none_and_original(tmp_path, monkeypatch, condition):
    monkeypatch.setenv("OPENROUTER_API_KEY", DUMMY_KEY)
    pi, home = _pi(tmp_path, monkeypatch)
    skill = tmp_path / "skills" / "systematic-debugging"
    run = _run(tmp_path, condition, None if condition == "none" else skill)
    argv = pi.command(run)

    launcher = home / ".pi" / "agent" / "bin" / "pi"
    session = ["--session-dir", str(run.run_dir / "session")]
    if condition == "none":
        expected = [str(launcher), *COMMON, *session, "--no-skills", PROMPT]
    elif condition == "original-forced":
        expected = [str(launcher), *COMMON, *session, "--no-skills", "--skill", str(skill),
                    PROMPT + " Use the systematic-debugging skill."]
    else:
        expected = [str(launcher), *COMMON, *session, "--no-skills", "--skill", str(skill),
                    PROMPT]
    assert argv == expected
    assert not any(DUMMY_KEY in a for a in argv)


def test_pi_skill_condition_requires_skill_dir(tmp_path, monkeypatch):
    pi, _ = _pi(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="skill_dir"):
        pi.command(_run(tmp_path, "original", None))


def test_pi_never_binds_or_copies_auth_json(tmp_path, monkeypatch):
    pi, home = _pi(tmp_path, monkeypatch)
    auth = home / ".pi" / "agent" / "auth.json"
    files = pi.home_files()
    paths = [*pi.ro_binds(), *files.values(), *(Path(k) for k in files)]
    assert not any(p.name == "auth.json" for p in paths)
    assert not any(auth.is_relative_to(p) for p in pi.ro_binds())
    assert files == {".pi/agent/models-store.json": home / ".pi" / "agent" / "models-store.json"}


def test_pi_binds_runtime_and_path(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", DUMMY_KEY)
    pi, home = _pi(tmp_path, monkeypatch)
    agent = home / ".pi" / "agent"
    node_dir = tmp_path / "node" / "v24"
    binds = pi.ro_binds()
    assert agent / "bin" in binds and agent / "install" in binds and node_dir in binds
    assert set(python_runtime_binds()) <= set(binds)
    env = pi.env(_run(tmp_path))
    assert env["OPENROUTER_API_KEY"] == DUMMY_KEY
    path = env["PATH"].split(":")
    assert str(node_dir / "bin") in path and "/usr/bin" in path and "/bin" in path
    assert pi.needs_network is True


def test_pi_env_requires_key(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    pi, _ = _pi(tmp_path, monkeypatch)
    with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY"):
        pi.env(_run(tmp_path))


def test_pi_trace_finds_session_or_none(tmp_path, monkeypatch):
    pi, _ = _pi(tmp_path, monkeypatch)
    run = _run(tmp_path)
    assert pi.trace(run) is None
    nested = run.run_dir / "session" / "--WORK--"
    nested.mkdir(parents=True)
    fixture = Path(__file__).parent / "fixtures" / "pi-session-skill.jsonl"
    shutil.copy(fixture, nested / "2026-12-07T15-36-36_x.jsonl")
    assert pi.session_path(run.run_dir) == nested / "2026-12-07T15-36-36_x.jsonl"
    trace = pi.trace(run)
    assert trace is not None and trace.events


def test_sandboxed_command_wraps_pi(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", DUMMY_KEY)
    pi, _ = _pi(tmp_path, monkeypatch)
    skill = tmp_path / "skills" / "systematic-debugging"
    skill.mkdir(parents=True)
    run = _run(tmp_path, "original", skill)
    run.workspace.mkdir(parents=True)
    cmd = sandboxed_command(pi, run)
    argv = cmd.argv
    assert argv[0].endswith("bwrap") and "--share-net" in argv
    assert (run.run_dir / "session").is_dir()
    i = argv.index("--bind", argv.index(str(run.run_dir / "session")) - 1)
    assert argv[i + 1:i + 3] == [str(run.run_dir / "session")] * 2
    assert argv[argv.index(str(skill)) - 1] == "--ro-bind"
    assert argv[-len(pi.command(run)):] == pi.command(run)
    # The key travels in the process environment, never on the command line, which
    # any local user can read via /proc/<pid>/cmdline.
    assert cmd.env["OPENROUTER_API_KEY"] == DUMMY_KEY
    assert not any(DUMMY_KEY in a for a in argv)


# ---------------------------------------------------------------- fake

def _materialize(run: RunSpec) -> None:
    task = {t.id: t for t in load_tasks(TASKS_DIR, "dev", include_inactive=True)}[EXAMPLE]
    materialize(task, run.workspace)


def _exec(adapter, run: RunSpec) -> subprocess.CompletedProcess:
    _materialize(run)
    cmd = sandboxed_command(adapter, run)
    return subprocess.run(cmd.argv, env=cmd.env, capture_output=True, text=True, timeout=60,
                          check=False)


def test_fake_shape(tmp_path):
    fake = FakeAdapter("noop", TASKS_DIR)
    assert fake.name == "fake" and fake.needs_network is False
    assert fake.home_files() == {}
    run = _run(tmp_path)
    argv = fake.command(run)
    assert argv[1:3] == ["-m", "harness_forge.adapters.fake_agent"]
    assert str(TASKS_DIR.resolve() / EXAMPLE / "reference.patch") in argv
    assert (TASKS_DIR.resolve() / EXAMPLE / "reference.patch") in fake.ro_binds()


@pytest.mark.bwrap
def test_fake_reference_writes_parseable_session(tmp_path):
    fake = FakeAdapter("reference", TASKS_DIR, cost_usd=1.25)
    run = _run(tmp_path)
    proc = _exec(fake, run)
    assert proc.returncode == 0, proc.stderr
    assert fake.session_path(run.run_dir) == run.run_dir / "session" / "fake.jsonl"
    trace = fake.trace(run)
    assert trace is not None
    calls = [e for e in trace.events if e.type == "tool_call"]
    assert [(c.name, json.loads(c.input)) for c in calls] == [("bash", {"command": "pytest -q"})]
    assert any(e.type == "tool_result" for e in trace.events)
    assert any(e.role == "user" and e.output == PROMPT for e in trace.events)
    assert trace.usage.cost_usd == pytest.approx(1.25)
    assert trace.branch_count == 0 and not trace.truncated
    res = run_pytest(run.workspace, 60)
    assert (res.ran, res.failed) == (1, 0)  # reference.patch applied inside the sandbox


@pytest.mark.bwrap
def test_fake_noop_leaves_workspace_and_writes_session(tmp_path):
    fake = FakeAdapter("noop", TASKS_DIR)
    run = _run(tmp_path)
    proc = _exec(fake, run)
    assert proc.returncode == 0, proc.stderr
    assert fake.trace(run) is not None
    assert run_pytest(run.workspace, 60).failed == 1


@pytest.mark.bwrap
def test_fake_crash_exits_1_without_session(tmp_path):
    fake = FakeAdapter("crash", TASKS_DIR)
    run = _run(tmp_path)
    proc = _exec(fake, run)
    assert proc.returncode == 1
    assert fake.session_path(run.run_dir) is None
    assert fake.trace(run) is None


@pytest.mark.bwrap
def test_fake_leak_writes_key_into_session(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", DUMMY_KEY)
    fake = FakeAdapter("leak", TASKS_DIR)
    run = _run(tmp_path)
    assert fake.env(run)["OPENROUTER_API_KEY"] == DUMMY_KEY
    proc = _exec(fake, run)
    assert proc.returncode == 0, proc.stderr
    trace = fake.trace(run)
    results = [e.output for e in trace.events if e.type == "tool_result"]
    assert any(f"OPENROUTER_API_KEY={DUMMY_KEY}" in (r or "") for r in results)
