"""The pi coding agent adapter (pi 1.6.0, see docs/research/pi-headless-findings.md)."""

from __future__ import annotations

import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from harness_forge.adapters.base import KEY_ENV, session_dir
from harness_forge.models import RunSpec, Trace
from harness_forge.sandbox import python_runtime_binds, sandbox_path_env
from harness_forge.trace import parse_pi_session

PROVIDER = "openrouter"
MODELS_STORE_REL = ".pi/agent/models-store.json"
FORCED_SUFFIX = " Use the systematic-debugging skill."
SKILL_CONDITIONS = ("original", "lite", "original-forced")
# Isolation flags for every run (Global Constraints + findings: --offline avoids the
# startup catalog-fetch hang in an empty HOME).
BASE_FLAGS = ("-p", "--mode", "json")
ISOLATION_FLAGS = (
    "--offline", "--no-context-files", "--no-extensions", "--no-prompt-templates", "--no-mcp",
)


def _which_real(name: str) -> Path:
    found = shutil.which(name)
    if found is None:
        raise RuntimeError(f"{name!r} is not on PATH; it is required to run the pi adapter")
    return Path(found).resolve()


@dataclass(frozen=True)
class PiAdapter:
    """pi run headlessly; never sees the host HOME, auth.json or user config.

    `launcher` is the resolved `~/.pi/agent/bin/pi` script. It derives the install
    from its own location, so `bin/` and `install/` are bound at their host paths.
    `node_dir` is the node install whose `bin/` holds `node` (pi's shebang uses
    `/usr/bin/env node`). `models_store` is the non-secret model catalog seeded into
    the sandbox HOME, or None to skip it.
    """

    launcher: Path
    node_dir: Path
    models_store: Path | None

    name: str = "pi"
    needs_network: bool = True

    @classmethod
    def from_host(cls, home: Path | None = None) -> PiAdapter:
        home = Path.home() if home is None else Path(home)
        launcher = _which_real("pi")
        node_dir = _which_real("node").parent.parent
        store = home / MODELS_STORE_REL
        return cls(launcher, node_dir, store if store.is_file() else None)

    @property
    def _agent_dir(self) -> Path:
        return self.launcher.parent.parent

    def command(self, run: RunSpec) -> list[str]:
        prompt = run.prompt
        skill_flags = ["--no-skills"]
        if run.condition in SKILL_CONDITIONS:
            if run.skill_dir is None:
                raise ValueError(f"condition {run.condition!r} needs a skill_dir ({run.run_id})")
            skill_flags += ["--skill", str(run.skill_dir)]
        if run.condition == "original-forced":
            prompt += FORCED_SUFFIX
        return [
            str(self.launcher), *BASE_FLAGS,
            "--model", f"{PROVIDER}/{run.model_id}", "--thinking", run.thinking,
            *ISOLATION_FLAGS,
            "--session-dir", str(session_dir(run.run_dir)),
            *skill_flags, prompt,
        ]

    def session_path(self, run_dir: Path) -> Path | None:
        sessions = session_dir(run_dir)
        found = sorted(sessions.rglob("*.jsonl")) if sessions.is_dir() else []
        if len(found) > 1:
            raise ValueError(f"expected one pi session under {sessions}, found {len(found)}")
        return found[0] if found else None

    def trace(self, run: RunSpec) -> Trace | None:
        path = self.session_path(run.run_dir)
        return None if path is None else parse_pi_session(path, run.run_id)

    def ro_binds(self) -> list[Path]:
        agent = self._agent_dir
        return [agent / "bin", agent / "install", self.node_dir, *python_runtime_binds()]

    def home_files(self) -> dict[str, Path]:
        # Only the model catalog. Never auth.json, settings, AGENTS.md or APPEND_SYSTEM.md.
        return {} if self.models_store is None else {MODELS_STORE_REL: self.models_store}

    def env(self, run: RunSpec) -> dict[str, str]:
        key = os.environ.get(KEY_ENV)
        if not key:
            raise RuntimeError(f"{KEY_ENV} is not set; the pi adapter needs it")
        return {"PATH": sandbox_path_env(self.node_dir / "bin"), KEY_ENV: key}
