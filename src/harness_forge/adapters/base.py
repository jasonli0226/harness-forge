"""The agent adapter protocol and the glue that runs an adapter in the sandbox."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable

from harness_forge.models import RunSpec, Trace
from harness_forge.sandbox import SandboxCommand, sandbox_command

SESSION_DIRNAME = "session"
KEY_ENV = "OPENROUTER_API_KEY"


def session_dir(run_dir: Path) -> Path:
    """Where every adapter writes its raw session log (`<run_dir>/session`)."""
    return run_dir / SESSION_DIRNAME


@runtime_checkable
class AgentAdapter(Protocol):
    name: str
    needs_network: bool

    def command(self, run: RunSpec) -> list[str]:
        """argv the sandbox executes, with cwd = run.workspace."""
        ...

    def session_path(self, run_dir: Path) -> Path | None:
        """The raw session log under `session_dir(run_dir)`, or None if none was written."""
        ...

    def trace(self, run: RunSpec) -> Trace | None:
        """The parsed session, or None when there is no session."""
        ...

    def ro_binds(self) -> list[Path]:
        """Host paths the agent needs read-only, bound at the same absolute path."""
        ...

    def home_files(self) -> dict[str, Path]:
        """Non-secret files seeded into the sandbox HOME (relative path -> host file)."""
        ...

    def env(self, run: RunSpec) -> dict[str, str]:
        """The complete sandbox environment (nothing is inherited from the host)."""
        ...


def sandboxed_command(adapter: AgentAdapter, run: RunSpec) -> SandboxCommand:
    """The full bwrap argv and environment for one run of `adapter`.

    Creates `session_dir(run.run_dir)` and binds it writable next to the workspace,
    and binds `run.skill_dir` read-only when the run has one. `run.workspace` must
    already exist.
    """
    sessions = session_dir(run.run_dir)
    sessions.mkdir(parents=True, exist_ok=True)
    ro = list(adapter.ro_binds())
    if run.skill_dir is not None:
        ro.append(Path(run.skill_dir))
    return sandbox_command(
        adapter.command(run), run.workspace, ro, adapter.env(run),
        adapter.needs_network, adapter.home_files(), rw_binds=[sessions],
    )
