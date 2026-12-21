"""Shared runtime types used across harness_forge."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal

Condition = Literal["none", "original", "original-forced", "lite"]
Category = Literal[
    "off_by_one", "state_caching", "parsing_encoding", "error_path",
    "distant_symptom", "interaction", "ordering_time", "regression",
]


def model_slug(model_id: str) -> str:
    return model_id.replace("/", "_")


def make_run_id(task_id: str, model_id: str, condition: str, trial: int) -> str:
    return f"{task_id}__{model_slug(model_id)}__{condition}__t{trial}"


@dataclass(frozen=True)
class RunSpec:
    run_id: str
    experiment: str
    split: Literal["dev", "heldout"]
    task_id: str
    model_id: str
    thinking: str
    condition: Condition
    trial: int  # 1-based
    prompt: str
    skill_dir: Path | None
    timeout_s: int
    run_dir: Path  # runs/<experiment>/<split>/<run_id>/
    workspace: Path  # run_dir / "workspace"


@dataclass(frozen=True)
class Event:
    run_id: str
    step: int
    role: str
    type: str  # message|thinking|tool_call|tool_result|error|final
    name: str | None
    input: str | None
    output: str | None
    exit: int | None
    ts: str | None


@dataclass(frozen=True)
class Usage:
    tokens_in: int
    tokens_out: int
    cost_usd: float
    providers: tuple[str, ...]
    response_ids: tuple[str, ...]
    models_called: tuple[str, ...]


@dataclass(frozen=True)
class Trace:
    events: tuple[Event, ...]
    usage: Usage
    branch_count: int
    dropped_leaves: tuple[str, ...]
    truncated: bool
