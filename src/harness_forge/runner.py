"""Run an experiment: models x conditions x tasks x trials, each in a fresh sandbox.

Layout: `runs/<experiment>/meta.json` and, per run, `runs/<experiment>/<split>/<run_id>/`
with `workspace/`, `session/`, `grade.json`, `trace.jsonl`, `diff.patch`,
`stdout.txt` and `stderr.txt`. `grade.json` is written last: a run dir with it is
complete (skipped on resume), a run dir without it is wiped and redone.

Nothing under a run dir is ever opened through a symlink: the agent controls the
workspace and session dirs, and following a link there could read or rewrite host files.
"""

from __future__ import annotations

import json
import os
import random
import shutil
import signal
import stat
import subprocess
import time
import urllib.request
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from harness_forge.adapters.base import KEY_ENV, AgentAdapter, sandboxed_command, session_dir
from harness_forge.config import ExperimentConfig
from harness_forge.grade import grade_run
from harness_forge.models import RunSpec, Trace, make_run_id
from harness_forge.sandbox import assert_safe_binds
from harness_forge.tasks import Task, load_tasks, materialize

__all__ = [
    "DEFAULT_SKILL_DIR", "PreflightOverBudget", "RunSummary", "load_split_tasks", "plan_runs",
    "preflight", "run_experiment", "key_usage_usd", "scrub_tree", "write_diff",
]

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SKILL_DIR = REPO_ROOT / "skills" / "systematic-debugging@22f0b46"
SKILL_CONDITIONS = ("original", "original-forced")
UNSUPPORTED_CONDITIONS = ("lite",)
SPLIT_ORDER = ("dev", "heldout")
GRADE_FILE = "grade.json"
META_FILE = "meta.json"
KEY_URL = "https://openrouter.ai/api/v1/key"
KEY_TIMEOUT_S = 10
KILL_GRACE_S = 10
REDACTED = b"[REDACTED]"
DIFF_OK_EXITS = (0, 1)  # git diff: 0 = same, 1 = differences
THINKING_ENTRY = "thinking_level_change"


class PreflightOverBudget(RuntimeError):
    """The estimated cost of the pending runs exceeds the experiment budget."""


@dataclass(frozen=True)
class RunSummary:
    done: int
    skipped: int
    stopped_for_budget: bool
    spent_usd: float


@dataclass(frozen=True)
class _Outcome:
    exit_code: int | None
    timed_out: bool
    stdout: bytes
    stderr: bytes
    wall_s: float
    started_at: str


# ---------------------------------------------------------------- planning

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_split_tasks(
    tasks_dir: Path, split: str, only: list[str] | None = None,
) -> list[Task]:
    """Active tasks of `split`; for 'all', the dev tasks then the heldout tasks.

    `only` is an allowlist of task ids (split order is kept); an id that is not an
    active task of the split raises ValueError.
    """
    splits = SPLIT_ORDER if split == "all" else (split,)
    tasks = [t for s in splits for t in load_tasks(tasks_dir, s)]
    if only is None:
        return tasks
    unknown = sorted(set(only) - {t.id for t in tasks})
    if unknown:
        raise ValueError(f"unknown task id(s) in tasks allowlist for split {split!r}: "
                         + ", ".join(unknown))
    return [t for t in tasks if t.id in set(only)]


def _skill_dir(condition: str, skill_dir: Path) -> Path | None:
    if condition in UNSUPPORTED_CONDITIONS:
        raise ValueError(f"condition {condition!r} is not supported yet")
    return Path(skill_dir).resolve() if condition in SKILL_CONDITIONS else None


def _group(cfg: ExperimentConfig, task: Task, runs_root: Path, skill_dir: Path) -> list[RunSpec]:
    group = []
    for model in cfg.models:
        for condition in cfg.conditions:
            for trial in range(1, cfg.trials + 1):
                run_id = make_run_id(task.id, model.id, condition, trial)
                run_dir = Path(runs_root).resolve() / cfg.name / task.split / run_id
                group.append(RunSpec(
                    run_id=run_id, experiment=cfg.name, split=task.split, task_id=task.id,
                    model_id=model.id, thinking=model.thinking, condition=condition,
                    trial=trial, prompt=task.prompt,
                    skill_dir=_skill_dir(condition, skill_dir),
                    timeout_s=min(cfg.timeout_s, task.timeout_s),
                    run_dir=run_dir, workspace=run_dir / "workspace",
                ))
    random.Random(f"{cfg.seed}:{task.id}").shuffle(group)
    return group


def plan_runs(
    cfg: ExperimentConfig, tasks: list[Task], runs_root: Path,
    *, skill_dir: Path = DEFAULT_SKILL_DIR,
) -> list[list[RunSpec]]:
    """One group per task, in task order; each group shuffled with a per-task seed."""
    return [_group(cfg, task, runs_root, skill_dir) for task in tasks]


def _is_graded(run: RunSpec) -> bool:
    return (run.run_dir / GRADE_FILE).is_file()


def preflight(cfg: ExperimentConfig, groups: list[list[RunSpec]]) -> float:
    """Estimated USD of the pending (ungraded) runs."""
    est = {m.id: m.est_cost_usd for m in cfg.models}
    return sum(est[r.model_id] for g in groups for r in g if not _is_graded(r))


# --------------------------------------------------------------- artifacts

def _is_regular(path: Path) -> bool:
    try:
        return stat.S_ISREG(os.lstat(path).st_mode)
    except OSError:
        return False


def _write_bytes(path: Path, data: bytes) -> None:
    """Write without following a symlink at `path` (O_NOFOLLOW)."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW
    fd = os.open(path, flags, 0o644)
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)


def _scrub_bytes(data: bytes, secrets: Sequence[str]) -> bytes:
    for secret in sorted({s for s in secrets if s}, key=len, reverse=True):
        data = data.replace(secret.encode("utf-8"), REDACTED)
    return data


def _write_artifact(path: Path, data: bytes, secrets: Sequence[str]) -> None:
    _write_bytes(path, _scrub_bytes(data, secrets))


def _scrub_file(path: Path, secrets: Sequence[str]) -> None:
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "rb") as fh:
        if not stat.S_ISREG(os.fstat(fh.fileno()).st_mode):
            return
        data = fh.read()
    scrubbed = _scrub_bytes(data, secrets)
    if scrubbed != data:
        _write_bytes(path, scrubbed)


def scrub_tree(root: Path, secrets: Sequence[str]) -> None:
    """Redact `secrets` in every regular file under `root`; never follows symlinks."""
    if not any(secrets):
        return
    for dirpath, _dirnames, filenames in os.walk(root, followlinks=False):
        for name in filenames:
            path = Path(dirpath) / name
            if _is_regular(path):
                _scrub_file(path, secrets)


def _git_env() -> dict[str, str]:
    env = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null"}
    for key in ("PATH", "HOME"):
        if key in os.environ:
            env[key] = os.environ[key]
    return env


def write_diff(repo: Path, workspace: Path, dest: Path, secrets: Sequence[str]) -> str | None:
    """Write `git diff --no-index` of `repo` vs `workspace` to `dest`.

    git shows symlinks as their link text and never follows them. Returns an error
    note when git fails (the diff is then written empty), else None.
    """
    proc = subprocess.run(
        ["git", "diff", "--no-index", "--no-color", "--no-ext-diff", "--no-textconv", "--",
         str(Path(repo).absolute()), str(Path(workspace).absolute())],
        capture_output=True, env=_git_env(), cwd=dest.parent, check=False,
    )
    if proc.returncode not in DIFF_OK_EXITS:
        _write_bytes(dest, b"")
        err = proc.stderr.decode("utf-8", "replace").strip()
        return f"git diff failed (exit {proc.returncode}): {err}"
    _write_artifact(dest, proc.stdout, secrets)
    return None


def _trace_jsonl(trace: Trace | None) -> bytes:
    if trace is None:
        return b""
    lines = [json.dumps(asdict(e), ensure_ascii=False) for e in trace.events]
    return ("\n".join(lines) + "\n").encode("utf-8") if lines else b""


# --------------------------------------------------------------- one run

def _execute(argv: list[str], env: dict[str, str], cwd: Path, timeout_s: int) -> _Outcome:
    started_at = _now()
    t0 = time.monotonic()
    proc = subprocess.Popen(
        argv, env=env, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        stdin=subprocess.DEVNULL, start_new_session=True,
    )
    try:
        out, err = proc.communicate(timeout=timeout_s)
        return _Outcome(proc.returncode, False, out, err, time.monotonic() - t0, started_at)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        try:
            out, err = proc.communicate(timeout=KILL_GRACE_S)
        except subprocess.TimeoutExpired:
            proc.kill()
            out, err = b"", b""
        return _Outcome(None, True, out or b"", err or b"", time.monotonic() - t0, started_at)


def _session_file(adapter: AgentAdapter, run: RunSpec) -> tuple[Path | None, str | None]:
    """The session log if it is a regular file inside the session dir, plus a note."""
    try:
        path = adapter.session_path(run.run_dir)
    except ValueError as exc:
        return None, f"session not graded: {exc}"
    if path is None:
        return None, None
    sessions = Path(os.path.realpath(session_dir(run.run_dir)))
    if not _is_regular(path) or not Path(os.path.realpath(path)).is_relative_to(sessions):
        return None, f"session not graded: {path.name} is not a regular file in the session dir"
    return path, None


def _load_trace(adapter: AgentAdapter, run: RunSpec) -> tuple[Trace | None, Path | None, str | None]:
    path, note = _session_file(adapter, run)
    if path is None:
        return None, None, note
    try:
        return adapter.trace(run), path, None
    except Exception as exc:  # noqa: BLE001 - agent-controlled input; type name only
        return None, path, f"session unreadable: {type(exc).__name__}"


def _thinking_served(path: Path | None) -> str | None:
    """The last thinking level recorded in the session log, or None."""
    if path is None or not _is_regular(path):
        return None
    level = None
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    with os.fdopen(fd, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if isinstance(entry, dict) and entry.get("type") == THINKING_ENTRY:
                value = entry.get("thinkingLevel")
                level = value if isinstance(value, str) else None
    return level


def _prepare(run: RunSpec) -> None:
    if run.run_dir.is_symlink():
        run.run_dir.unlink()
    elif run.run_dir.exists():
        shutil.rmtree(run.run_dir)
    run.run_dir.mkdir(parents=True)


def run_one(
    run: RunSpec, task: Task, adapter: AgentAdapter, secrets: Sequence[str],
) -> dict[str, Any]:
    """Execute, grade and store one run; returns its grade dict.

    The run dir is scrubbed even when a harness step raises (the exception still
    propagates, and the run is redone on resume since grade.json is missing).
    """
    _prepare(run)
    try:
        materialize(task, run.workspace)
        cmd = sandboxed_command(adapter, run)
        assert_safe_binds(cmd.argv)
        outcome = _execute(cmd.argv, cmd.env, run.workspace, run.timeout_s)
        trace, session, note = _load_trace(adapter, run)
        grade = grade_run(task, run, trace, outcome.exit_code, outcome.timed_out,
                          outcome.wall_s, started_at=outcome.started_at)
        grade["thinking_served"] = _thinking_served(session)

        notes = [n for n in (note, write_diff(task.root / "repo", run.workspace,
                                              run.run_dir / "diff.patch", secrets)) if n]
        stderr = outcome.stderr + b"".join(f"\nhforge: {n}\n".encode() for n in notes)
        _write_artifact(run.run_dir / "stdout.txt", outcome.stdout, secrets)
        _write_artifact(run.run_dir / "stderr.txt", stderr, secrets)
        _write_artifact(run.run_dir / "trace.jsonl", _trace_jsonl(trace), secrets)
    finally:
        scrub_tree(run.run_dir, secrets)
    data = json.dumps(grade, indent=2, ensure_ascii=False).encode("utf-8")
    _write_artifact(run.run_dir / GRADE_FILE, data, secrets)
    return grade


# ------------------------------------------------------------ experiment

def key_usage_usd() -> float | None:
    """The OpenRouter key's lifetime usage in USD, or None on any error.

    The key and the response headers are never logged.
    """
    key = os.environ.get(KEY_ENV)
    if not key:
        return None
    req = urllib.request.Request(KEY_URL, headers={"Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(req, timeout=KEY_TIMEOUT_S) as resp:
            usage = json.loads(resp.read())["data"]["usage"]
        return float(usage)
    except Exception:  # noqa: BLE001 - any failure means "unknown", never fatal
        return None


def _git_sha() -> str | None:
    try:
        proc = subprocess.run(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, env=_git_env(),
                              capture_output=True, text=True, check=False, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return (proc.stdout.strip() or None) if proc.returncode == 0 else None


def _previous_spend(exp_dir: Path) -> float:
    total = 0.0
    for path in exp_dir.glob(f"*/*/{GRADE_FILE}"):
        if not _is_regular(path):
            continue
        try:
            total += float(json.loads(path.read_text())["usage"]["cost_usd"])
        except (ValueError, KeyError, TypeError, OSError):
            continue
    return total


def _write_meta(exp_dir: Path, meta: dict[str, Any]) -> None:
    exp_dir.mkdir(parents=True, exist_ok=True)
    _write_bytes(exp_dir / META_FILE, json.dumps(meta, indent=2).encode("utf-8"))


def _key_usage(adapter: AgentAdapter) -> float | None:
    return key_usage_usd() if adapter.needs_network else None


def _run_group(
    pending: list[RunSpec], tasks: dict[str, Task], adapter: AgentAdapter,
    secrets: Sequence[str], parallel: int,
) -> list[dict[str, Any]]:
    with ThreadPoolExecutor(max_workers=parallel) as pool:
        return list(pool.map(lambda r: run_one(r, tasks[r.task_id], adapter, secrets), pending))


def _status_line(grade: dict[str, Any]) -> str:
    verdict = "PASS" if grade["passed"] else "FAIL"
    reasons = ",".join(grade["reasons"])
    return f"{grade['run_id']}: {verdict}" + (f" ({reasons})" if reasons else "")


def run_experiment(
    cfg: ExperimentConfig, tasks_dir: Path, runs_root: Path, adapter: AgentAdapter,
    secrets: list[str], *, skill_dir: Path = DEFAULT_SKILL_DIR,
    log: Callable[[str], None] = print,
) -> RunSummary:
    """Run every pending run of `cfg`, one task group at a time, within the budget."""
    if adapter.needs_network and not os.environ.get(KEY_ENV):
        raise RuntimeError(f"{KEY_ENV} is not set; the {adapter.name} adapter needs it")
    tasks = load_split_tasks(tasks_dir, cfg.split, cfg.tasks)
    by_id = {t.id: t for t in tasks}
    groups = plan_runs(cfg, tasks, runs_root, skill_dir=skill_dir)
    estimate = preflight(cfg, groups)
    if estimate > cfg.budget_usd:
        raise PreflightOverBudget(
            f"preflight estimate ${estimate:.2f} exceeds budget ${cfg.budget_usd:.2f}")

    exp_dir = Path(runs_root) / cfg.name
    meta: dict[str, Any] = {
        "config": cfg.model_dump(mode="json"), "git_sha": _git_sha(),
        "key_usage_start": _key_usage(adapter), "key_usage_end": None,
        "started_at": _now(), "finished_at": None, "stopped_for_budget": False,
    }
    _write_meta(exp_dir, meta)
    spent = _previous_spend(exp_dir)
    done = skipped = 0
    stopped = False
    try:
        for group in groups:
            pending = [r for r in group if not _is_graded(r)]
            if pending and spent >= cfg.budget_usd:  # after each group, and on resume
                stopped = True
                break
            skipped += len(group) - len(pending)
            grades = _run_group(pending, by_id, adapter, secrets, cfg.parallel)
            for grade in grades:
                log(_status_line(grade))
                spent += float(grade["usage"]["cost_usd"])
            done += len(grades)
    finally:
        meta.update(key_usage_end=_key_usage(adapter), finished_at=_now(),
                    stopped_for_budget=stopped)
        _write_meta(exp_dir, meta)
    return RunSummary(done=done, skipped=skipped, stopped_for_budget=stopped, spent_usd=spent)
