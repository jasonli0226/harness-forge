"""A scripted stand-in for pi, run inside the same sandbox, for end-to-end tests."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

import harness_forge
from harness_forge.adapters.base import KEY_ENV, session_dir
from harness_forge.models import RunSpec, Trace
from harness_forge.sandbox import python_runtime_binds, sandbox_path_env, sandbox_python
from harness_forge.trace import parse_pi_session

FakeMode = Literal["reference", "noop", "crash", "leak"]
FAKE_SESSION = "fake.jsonl"
REFERENCE_PATCH = "reference.patch"
FAKE_AGENT_MODULE = "harness_forge.adapters.fake_agent"
SRC_DIR = Path(harness_forge.__file__).resolve().parent.parent


@dataclass(frozen=True)
class FakeAdapter:
    """Modes: `reference` applies the task's reference.patch, `noop` changes nothing,
    `crash` exits 1 with no session, `leak` writes its environment (including
    OPENROUTER_API_KEY) into a tool result. `cost_usd` is reported as the session cost.
    """

    mode: FakeMode
    tasks_dir: Path
    cost_usd: float = 0.0

    name: str = "fake"
    needs_network: bool = False

    def _patch(self, task_id: str) -> Path:
        return Path(self.tasks_dir).resolve() / task_id / REFERENCE_PATCH

    def command(self, run: RunSpec) -> list[str]:
        return [
            str(sandbox_python()), "-m", FAKE_AGENT_MODULE,
            "--mode", self.mode,
            "--patch", str(self._patch(run.task_id)),
            "--session-dir", str(session_dir(run.run_dir)),
            "--cost-usd", repr(float(self.cost_usd)),
            "--prompt", run.prompt,
        ]

    def session_path(self, run_dir: Path) -> Path | None:
        path = session_dir(run_dir) / FAKE_SESSION
        return path if path.is_file() else None

    def trace(self, run: RunSpec) -> Trace | None:
        path = self.session_path(run.run_dir)
        return None if path is None else parse_pi_session(path, run.run_id)

    def ro_binds(self) -> list[Path]:
        # Only the reference patches, never a task's hidden/ tests.
        patches = sorted(Path(self.tasks_dir).resolve().glob(f"*/{REFERENCE_PATCH}"))
        return [*python_runtime_binds(), SRC_DIR, *patches]

    def home_files(self) -> dict[str, Path]:
        return {}

    def env(self, run: RunSpec) -> dict[str, str]:
        env = {"PATH": sandbox_path_env(), "PYTHONPATH": str(SRC_DIR)}
        key = os.environ.get(KEY_ENV)
        if key:  # passed through so `leak` mode can exercise secret scrubbing
            env[KEY_ENV] = key
        return env
