import json
import os
import shutil
import subprocess
from dataclasses import dataclass, replace
from pathlib import Path

import pytest
import yaml

from harness_forge import runner
from harness_forge.adapters import FakeAdapter
from harness_forge.cli import main
from harness_forge.config import ExperimentConfig, ModelSpec
from harness_forge.models import RunSpec
from harness_forge.runner import (
    PreflightOverBudget, key_usage_usd, plan_runs, preflight, run_experiment, scrub_tree,
    write_diff,
)
from harness_forge.sandbox import assert_safe_binds
from harness_forge.tasks import load_tasks

REPO_TASKS = Path(__file__).resolve().parent.parent / "tasks"
EXAMPLE = "_example_off_by_one"
SECRET = "sk-or-v1-test-secret-0123456789abcdef"
MODEL = "z-ai/glm-5.3-flash"
REAL_KEY_USAGE = runner.key_usage_usd
LAYOUT = ("workspace", "session", "grade.json", "trace.jsonl", "diff.patch",
          "stdout.txt", "stderr.txt")


def _tasks_dir(tmp_path: Path, ids=("task_a",)) -> Path:
    """Copies of the example task, made active dev tasks under new ids."""
    tasks_dir = tmp_path / "tasks"
    for task_id in ids:
        dest = tasks_dir / task_id
        shutil.copytree(REPO_TASKS / EXAMPLE, dest)
        data = yaml.safe_load((dest / "task.yaml").read_text())
        data.update(id=task_id, status="active", split="dev")
        (dest / "task.yaml").write_text(yaml.safe_dump(data))
    return tasks_dir


def _cfg(**kw) -> ExperimentConfig:
    base = dict(
        name="exp", agent="fake", split="dev", trials=1, parallel=2, budget_usd=10.0,
        seed=0, models=[ModelSpec(id=MODEL, thinking="off")], conditions=["none"],
    )
    base.update(kw)
    return ExperimentConfig.model_validate(base)


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    def boom():
        raise AssertionError("key_usage_usd must not be called for fake runs")
    monkeypatch.setattr(runner, "key_usage_usd", boom)


def _grade(runs: Path, run_id: str, split="dev", exp="exp") -> dict:
    return json.loads((runs / exp / split / run_id / "grade.json").read_text())


def _run_ids(runs: Path, exp="exp", split="dev") -> list[str]:
    root = runs / exp / split
    return sorted(p.name for p in root.iterdir()) if root.is_dir() else []


# ------------------------------------------------------------------ e2e

@pytest.mark.bwrap
def test_e2e_reference_passes_noop_fails(tmp_path):
    tasks_dir = _tasks_dir(tmp_path)
    for mode in ("reference", "noop"):
        runs = tmp_path / f"runs-{mode}"
        summary = run_experiment(_cfg(), tasks_dir, runs, FakeAdapter(mode, tasks_dir), [])
        assert (summary.done, summary.skipped, summary.stopped_for_budget) == (1, 0, False)
        run_id = f"task_a__{MODEL.replace('/', '_')}__none__t1"
        run_dir = runs / "exp" / "dev" / run_id
        for name in LAYOUT:
            assert (run_dir / name).exists(), name
        grade = _grade(runs, run_id)
        assert grade["thinking_served"] == "off"
        events = [json.loads(line) for line in (run_dir / "trace.jsonl").read_text().splitlines()]
        assert events and {"run_id", "step", "type"} <= events[0].keys()
        diff = (run_dir / "diff.patch").read_text()
        meta = json.loads((runs / "exp" / "meta.json").read_text())
        assert meta["config"]["name"] == "exp"
        assert {"git_sha", "key_usage_start", "key_usage_end", "started_at",
                "finished_at", "stopped_for_budget"} <= meta.keys()
        assert meta["key_usage_start"] is None and meta["finished_at"]
        if mode == "reference":
            assert grade["passed"] is True and grade["reasons"] == []
            assert "pager/__init__.py" in diff
        else:
            assert grade["passed"] is False
            assert "hidden_tests_failed" in grade["reasons"]
            assert diff == ""


def test_order_shuffled_within_task_but_deterministic(tmp_path):
    tasks_dir = _tasks_dir(tmp_path, ids=("task_a", "task_b"))
    tasks = load_tasks(tasks_dir, "dev")
    cfg = _cfg(
        trials=3, conditions=["none", "original"],
        models=[ModelSpec(id=MODEL, thinking="off"), ModelSpec(id="x/y", thinking="off")],
    )
    skill = tmp_path / "skill"
    skill.mkdir()
    runs = tmp_path / "runs"
    groups = plan_runs(cfg, tasks, runs, skill_dir=skill)
    again = plan_runs(cfg, tasks, runs, skill_dir=skill)
    ids = [[r.run_id for r in g] for g in groups]
    assert ids == [[r.run_id for r in g] for g in again]
    assert [{r.task_id for r in g} for g in groups] == [{"task_a"}, {"task_b"}]
    assert all(len(g) == 12 and len(set(g)) == 12 for g in ids)
    assert any(g != sorted(g) for g in ids)  # shuffled
    other = plan_runs(cfg.model_copy(update={"seed": 1}), tasks, runs, skill_dir=skill)
    assert [[r.run_id for r in g] for g in other] != ids
    run = groups[0][0]
    assert run.run_dir == runs / "exp" / "dev" / run.run_id
    assert run.workspace == run.run_dir / "workspace"
    assert run.skill_dir == (skill.resolve() if run.condition == "original" else None)
    assert run.timeout_s == 120  # min(cfg 600, task 120)


def test_plan_lite_not_supported(tmp_path):
    tasks = load_tasks(_tasks_dir(tmp_path), "dev")
    with pytest.raises(ValueError, match="lite"):
        plan_runs(_cfg(conditions=["lite"]), tasks, tmp_path / "runs")


def test_plan_runs_resolves_relative_runs_root(tmp_path, monkeypatch):
    tasks = load_tasks(_tasks_dir(tmp_path), "dev")
    monkeypatch.chdir(tmp_path)
    run = plan_runs(_cfg(), tasks, Path("runs"))[0][0]
    # a relative --session-dir would be created under the agent's cwd inside the sandbox
    assert run.run_dir.is_absolute() and run.workspace.is_absolute()
    assert run.run_dir.parent.parent == (tmp_path / "runs" / "exp").resolve()


def test_split_all_runs_dev_then_heldout(tmp_path):
    tasks_dir = _tasks_dir(tmp_path, ids=("a_held", "b_dev"))
    data = yaml.safe_load((tasks_dir / "a_held" / "task.yaml").read_text())
    data["split"] = "heldout"
    (tasks_dir / "a_held" / "task.yaml").write_text(yaml.safe_dump(data))
    tasks = runner.load_split_tasks(tasks_dir, "all")
    assert [t.id for t in tasks] == ["b_dev", "a_held"]
    groups = plan_runs(_cfg(split="all"), tasks, tmp_path / "runs")
    assert groups[1][0].run_dir.parent.name == "heldout"


def test_load_split_tasks_allowlist(tmp_path):
    tasks_dir = _tasks_dir(tmp_path, ids=("a", "b", "c"))
    assert [t.id for t in runner.load_split_tasks(tasks_dir, "dev", ["c", "a"])] == ["a", "c"]
    with pytest.raises(ValueError, match="unknown task id.*nope"):
        runner.load_split_tasks(tasks_dir, "dev", ["a", "nope"])


def test_cli_dry_run_unknown_allowlisted_task(tmp_path, capsys):
    tasks_dir = _tasks_dir(tmp_path)
    exp = tmp_path / "exp.yaml"
    exp.write_text(yaml.safe_dump({
        "name": "x", "agent": "fake", "split": "dev", "trials": 1, "budget_usd": 1,
        "models": [{"id": MODEL, "thinking": "off"}], "conditions": ["none"],
        "tasks": ["nope"]}))
    rc = main(["run", str(exp), "--dry-run", "--tasks-dir", str(tasks_dir),
               "--runs-dir", str(tmp_path / "runs")])
    assert rc != 0
    assert "nope" in capsys.readouterr().err


@pytest.mark.bwrap
def test_resume_skips_graded_and_redoes_partial(tmp_path):
    tasks_dir = _tasks_dir(tmp_path)
    runs = tmp_path / "runs"
    cfg = _cfg(trials=2)
    adapter = FakeAdapter("reference", tasks_dir, cost_usd=0.5)
    run_experiment(cfg, tasks_dir, runs, adapter, [])
    kept, redo = _run_ids(runs)
    kept_grade = runs / "exp" / "dev" / kept / "grade.json"
    before = kept_grade.read_bytes(), kept_grade.stat().st_mtime_ns
    (runs / "exp" / "dev" / redo / "grade.json").unlink()
    marker = runs / "exp" / "dev" / redo / "partial-marker"
    marker.write_text("x")
    summary = run_experiment(cfg, tasks_dir, runs, adapter, [])
    assert (summary.done, summary.skipped) == (1, 1)
    assert not marker.exists()
    assert _grade(runs, redo)["passed"] is True
    assert (kept_grade.read_bytes(), kept_grade.stat().st_mtime_ns) == before
    assert summary.spent_usd == pytest.approx(1.0)  # previous graded run + redone run


def test_preflight_refuses_over_budget(tmp_path):
    tasks_dir = _tasks_dir(tmp_path)
    runs = tmp_path / "runs"
    cfg = _cfg(trials=3, budget_usd=2.0,
               models=[ModelSpec(id=MODEL, thinking="off", est_cost_usd=1.0)])
    tasks = load_tasks(tasks_dir, "dev")
    groups = plan_runs(cfg, tasks, runs)
    assert preflight(cfg, groups) == pytest.approx(3.0)
    with pytest.raises(PreflightOverBudget, match=r"3\.00"):
        run_experiment(cfg, tasks_dir, runs, FakeAdapter("noop", tasks_dir), [])
    assert not (runs / "exp" / "dev").exists()
    graded = groups[0][0].run_dir
    graded.mkdir(parents=True)
    (graded / "grade.json").write_text("{}")
    assert preflight(cfg, groups) == pytest.approx(2.0)  # only pending runs count


@pytest.mark.bwrap
def test_stops_after_group_when_budget_hit(tmp_path):
    tasks_dir = _tasks_dir(tmp_path, ids=("task_a", "task_b", "task_c"))
    runs = tmp_path / "runs"
    cfg = _cfg(trials=2, budget_usd=2.5)
    summary = run_experiment(cfg, tasks_dir, runs, FakeAdapter("noop", tasks_dir, 1.0), [])
    assert summary.stopped_for_budget is True
    assert summary.done == 4
    assert summary.spent_usd == pytest.approx(4.0)
    ids = _run_ids(runs)
    assert sorted({i.split("__")[0] for i in ids}) == ["task_a", "task_b"]
    assert all((runs / "exp" / "dev" / i / "grade.json").is_file() for i in ids)
    meta = json.loads((runs / "exp" / "meta.json").read_text())
    assert meta["stopped_for_budget"] is True


@pytest.mark.bwrap
def test_crash_graded_agent_error_and_continues(tmp_path):
    tasks_dir = _tasks_dir(tmp_path, ids=("task_a", "task_b"))
    runs = tmp_path / "runs"
    summary = run_experiment(_cfg(), tasks_dir, runs, FakeAdapter("crash", tasks_dir), [])
    assert summary.done == 2
    for run_id in _run_ids(runs):
        grade = _grade(runs, run_id)
        assert grade["passed"] is False
        assert {"agent_error", "no_session"} <= set(grade["reasons"])
        assert grade["exit_code"] == 1 and grade["thinking_served"] is None
        stderr = (runs / "exp" / "dev" / run_id / "stderr.txt").read_text()
        assert "simulated crash" in stderr


@pytest.mark.bwrap
def test_secret_scrubbed_from_all_run_files(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", SECRET)
    tasks_dir = _tasks_dir(tmp_path)
    runs = tmp_path / "runs"
    run_experiment(_cfg(), tasks_dir, runs, FakeAdapter("leak", tasks_dir), [SECRET])
    session = next((runs / "exp" / "dev").glob("*/session/fake.jsonl")).read_text()
    assert "OPENROUTER_API_KEY=[REDACTED]" in session  # the leak happened and was scrubbed
    proc = subprocess.run(["grep", "-rF", SECRET, str(runs)], capture_output=True, check=False)
    assert proc.returncode == 1, proc.stdout


# ---------------------------------------------------------- run details

@dataclass(frozen=True)
class _Wrapped:
    """Delegates to a FakeAdapter, overriding single behaviours."""

    inner: FakeAdapter
    argv: tuple[str, ...] | None = None
    many_sessions: bool = False
    name: str = "fake"
    needs_network: bool = False

    def command(self, run):
        return list(self.argv) if self.argv else self.inner.command(run)

    def session_path(self, run_dir):
        if self.many_sessions:
            raise ValueError("expected one pi session, found 2")
        return self.inner.session_path(run_dir)

    def trace(self, run):
        self.session_path(run.run_dir)
        return self.inner.trace(run)

    def ro_binds(self):
        return self.inner.ro_binds()

    def home_files(self):
        return {}

    def env(self, run):
        return self.inner.env(run)


@pytest.mark.bwrap
def test_multiple_sessions_graded_no_session(tmp_path):
    tasks_dir = _tasks_dir(tmp_path)
    runs = tmp_path / "runs"
    adapter = _Wrapped(FakeAdapter("reference", tasks_dir), many_sessions=True)
    assert run_experiment(_cfg(), tasks_dir, runs, adapter, []).done == 1
    run_id = _run_ids(runs)[0]
    grade = _grade(runs, run_id)
    assert grade["passed"] is False and "no_session" in grade["reasons"]
    assert "found 2" in (runs / "exp" / "dev" / run_id / "stderr.txt").read_text()


@pytest.mark.bwrap
def test_timeout_kills_and_grades(tmp_path):
    tasks_dir = _tasks_dir(tmp_path)
    runs = tmp_path / "runs"
    adapter = _Wrapped(FakeAdapter("noop", tasks_dir), argv=("/bin/sh", "-c", "sleep 60"))
    summary = run_experiment(_cfg(timeout_s=1), tasks_dir, runs, adapter, [])
    assert summary.done == 1
    grade = _grade(runs, _run_ids(runs)[0])
    assert "timeout" in grade["reasons"] and grade["exit_code"] is None
    assert grade["wall_s"] < 30


def test_needs_network_requires_key(tmp_path, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    tasks_dir = _tasks_dir(tmp_path)
    adapter = replace(_Wrapped(FakeAdapter("noop", tasks_dir)), needs_network=True)
    with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY"):
        run_experiment(_cfg(), tasks_dir, tmp_path / "runs", adapter, [])


# ---------------------------------------------------------- R14 symlinks

def test_scrub_tree_skips_symlinks_and_redacts_regular_files(tmp_path):
    outside = tmp_path / "host.txt"
    outside.write_text(f"host {SECRET}")
    run_dir = tmp_path / "run"
    (run_dir / "sub").mkdir(parents=True)
    (run_dir / "sub" / "a.txt").write_text(f"x {SECRET} y {SECRET}")
    (run_dir / "b.bin").write_bytes(b"\x00\xff" + SECRET.encode())
    (run_dir / "clean.txt").write_text("nothing")
    (run_dir / "link.txt").symlink_to(outside)
    (run_dir / "linkdir").symlink_to(tmp_path)
    scrub_tree(run_dir, [SECRET])
    assert (run_dir / "sub" / "a.txt").read_text() == "x [REDACTED] y [REDACTED]"
    assert (run_dir / "b.bin").read_bytes() == b"\x00\xff[REDACTED]"
    assert outside.read_text() == f"host {SECRET}"
    assert (run_dir / "link.txt").is_symlink()


def test_diff_does_not_inline_symlink_targets(tmp_path):
    host = tmp_path / "host-secret.txt"
    host.write_text("HOST FILE CONTENTS 42\n")
    repo = REPO_TASKS / EXAMPLE / "repo"
    workspace = tmp_path / "ws"
    shutil.copytree(repo, workspace)
    (workspace / "evil.txt").symlink_to(host)
    (workspace / "pager" / "__init__.py").write_text("# changed\n")
    dest = tmp_path / "diff.patch"
    write_diff(repo, workspace, dest, [])
    diff = dest.read_text()
    assert "# changed" in diff
    assert str(host) in diff  # link text only
    assert "HOST FILE CONTENTS" not in diff


# ---------------------------------------------------------------- R12

def _argv(*binds: tuple[str, str]) -> list[str]:
    argv = ["/usr/bin/bwrap", "--die-with-parent", "--unshare-all",
            "--ro-bind", "/usr", "/usr", "--symlink", "X", "--bind", "--tmpfs", "/tmp"]
    for flag, src in binds:
        argv += [flag, src, src]
    return [*argv, "--", "--bind", "/", "/"]


@pytest.mark.parametrize("src", [
    "/", "/home", str(Path.home()), str(Path.home() / ".pi"),
    str(Path.home() / ".pi" / "agent"), str(Path.home() / ".pi" / "agent" / "auth.json"),
    str(Path.home() / ".pi" / ".." / ".pi"),
])
@pytest.mark.parametrize("flag", ["--ro-bind", "--bind"])
def test_assert_safe_binds_rejects_sensitive_sources(flag, src):
    with pytest.raises(ValueError, match="unsafe"):
        assert_safe_binds(_argv((flag, src)))


def test_assert_safe_binds_allows_normal_binds(tmp_path):
    assert_safe_binds(_argv(("--ro-bind", str(Path.home() / ".pi" / "agent" / "bin")),
                            ("--bind", str(tmp_path)), ("--ro-bind", "/etc")))
    # a sensitive path used only as the destination is fine
    assert_safe_binds(["bwrap", "--ro-bind", str(tmp_path), "/home", "--", "true"])


def test_assert_safe_binds_rejects_unknown_option():
    with pytest.raises(ValueError, match="unknown"):
        assert_safe_binds(["bwrap", "--bind-try", "/", "/", "--", "true"])


# ------------------------------------------------------------ key usage

def test_key_usage_usd(monkeypatch):
    seen = {}

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return json.dumps({"data": {"usage": 1.25}}).encode()

    def fake_urlopen(req, timeout):
        seen["auth"] = req.get_header("Authorization")
        seen["url"], seen["timeout"] = req.full_url, timeout
        return Resp()

    monkeypatch.setenv("OPENROUTER_API_KEY", SECRET)
    monkeypatch.setattr(runner.urllib.request, "urlopen", fake_urlopen)
    assert REAL_KEY_USAGE() == 1.25
    assert seen == {"auth": f"Bearer {SECRET}",
                    "url": "https://openrouter.ai/api/v1/key", "timeout": 10}

    def failing(req, timeout):
        raise OSError("down")

    monkeypatch.setattr(runner.urllib.request, "urlopen", failing)
    assert REAL_KEY_USAGE() is None
    monkeypatch.delenv("OPENROUTER_API_KEY")
    assert REAL_KEY_USAGE() is None


# ------------------------------------------------------------------ CLI

def _experiment_file(tmp_path: Path, **kw) -> Path:
    data = _cfg(**kw).model_dump(mode="json")
    path = tmp_path / "exp.yaml"
    path.write_text(yaml.safe_dump(data))
    return path


def test_cli_dry_run_prints_counts_without_key(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    tasks_dir = _tasks_dir(tmp_path, ids=("task_a", "task_b"))
    exp = _experiment_file(
        tmp_path, agent="pi", trials=3, conditions=["none", "original"],
        models=[ModelSpec(id=MODEL, thinking="off", est_cost_usd=0.1)],
    )
    runs = tmp_path / "runs"
    code = main(["run", str(exp), "--dry-run", "--tasks-dir", str(tasks_dir),
                 "--runs-dir", str(runs)])
    out = capsys.readouterr().out
    assert code == 0
    assert f"{MODEL} x none: 6" in out and f"{MODEL} x original: 6" in out
    assert "total runs: 12" in out and "pending runs: 12" in out
    assert "estimate: $1.20" in out
    assert not runs.exists()


@pytest.mark.bwrap
def test_cli_runs_fake_experiment(tmp_path, capsys):
    tasks_dir = _tasks_dir(tmp_path)
    runs = tmp_path / "runs"
    code = main(["run", str(_experiment_file(tmp_path)), "--tasks-dir", str(tasks_dir),
                 "--runs-dir", str(runs), "--fake-mode", "reference"])
    assert code == 0
    assert _grade(runs, _run_ids(runs)[0])["passed"] is True
    assert "done: 1" in capsys.readouterr().out


def test_cli_refuses_over_budget(tmp_path, capsys):
    tasks_dir = _tasks_dir(tmp_path)
    exp = _experiment_file(tmp_path, budget_usd=0.5,
                           models=[ModelSpec(id=MODEL, thinking="off", est_cost_usd=1.0)])
    code = main(["run", str(exp), "--tasks-dir", str(tasks_dir),
                 "--runs-dir", str(tmp_path / "runs")])
    assert code == 1
    assert "1.00" in capsys.readouterr().err


# ------------------------------------------- malformed sessions / harness errors

MALFORMED_SESSIONS = [
    '{"type":"message","id":"a","message":"str"}',  # AttributeError in the parser
    '{"id":[1]}',  # TypeError in the parser
]


def _no_secret_under(root: Path) -> None:
    proc = subprocess.run(["grep", "-rF", SECRET, str(root)], capture_output=True, check=False)
    assert proc.returncode == 1, proc.stdout


@pytest.mark.bwrap
@pytest.mark.parametrize("line", MALFORMED_SESSIONS)
def test_malformed_session_graded_no_session_and_scrubbed(tmp_path, monkeypatch, line):
    monkeypatch.setenv("OPENROUTER_API_KEY", SECRET)
    tasks_dir = _tasks_dir(tmp_path)
    runs = tmp_path / "runs"
    script = (f"printf '%s\\n' '{line}' \"$OPENROUTER_API_KEY\" > ../session/fake.jsonl; "
              'echo "$OPENROUTER_API_KEY" > leaked.txt')
    adapter = _Wrapped(FakeAdapter("noop", tasks_dir), argv=("/bin/sh", "-c", script))
    summary = run_experiment(_cfg(trials=2), tasks_dir, runs, adapter, [SECRET])
    assert summary.done == 2  # the first malformed run did not stop the experiment
    for run_id in _run_ids(runs):
        run_dir = runs / "exp" / "dev" / run_id
        assert (run_dir / "session" / "fake.jsonl").is_file()
        assert "[REDACTED]" in (run_dir / "workspace" / "leaked.txt").read_text()
        grade = _grade(runs, run_id)
        assert grade["passed"] is False and "no_session" in grade["reasons"]
        stderr = (run_dir / "stderr.txt").read_text()
        assert "hforge: session unreadable: " in stderr
        assert "str" not in stderr.split("session unreadable: ")[1].split()[0].lower()
    _no_secret_under(runs)


@pytest.mark.bwrap
def test_grading_error_still_scrubs_run_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", SECRET)
    tasks_dir = _tasks_dir(tmp_path)
    runs = tmp_path / "runs"

    def broken_grade(*a, **kw):
        raise RuntimeError("grading harness failed")

    monkeypatch.setattr(runner, "grade_run", broken_grade)
    with pytest.raises(RuntimeError, match="grading harness failed"):
        run_experiment(_cfg(), tasks_dir, runs, FakeAdapter("leak", tasks_dir), [SECRET])
    run_dir = runs / "exp" / "dev" / _run_ids(runs)[0]
    assert not (run_dir / "grade.json").exists()
    assert "OPENROUTER_API_KEY=[REDACTED]" in (run_dir / "session" / "fake.jsonl").read_text()
    _no_secret_under(runs)
