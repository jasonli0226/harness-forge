"""Experiment config loading and validation."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator

from harness_forge.models import Condition, make_run_id, model_slug

__all__ = ["ModelSpec", "ExperimentConfig", "load_experiment", "model_slug", "make_run_id"]


class ModelSpec(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str
    thinking: str
    role: Literal["weak", "ceiling"] = "weak"
    est_cost_usd: float = 0.0

    @field_validator("thinking", mode="before")
    @classmethod
    def _yaml_bool(cls, v: object) -> object:
        # YAML 1.1 parses an unquoted `off`/`on` as a bool.
        if isinstance(v, bool):
            return "on" if v else "off"
        return v

    @field_validator("id")
    @classmethod
    def _pinned(cls, v: str) -> str:
        if v.startswith("~"):
            raise ValueError(f"model id {v!r} is a '~' latest alias; pin an exact model id")
        return v


class ExperimentConfig(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str
    agent: Literal["pi", "fake"]
    split: Literal["dev", "heldout", "all"]
    trials: int = Field(ge=1)
    timeout_s: int = 600
    parallel: int = 4
    budget_usd: float
    seed: int = 0
    models: list[ModelSpec] = Field(min_length=1)
    conditions: list[Condition] = Field(min_length=1)
    tasks: list[str] | None = Field(default=None, min_length=1)  # allowlist; None = whole split


def load_experiment(path: Path) -> ExperimentConfig:
    data = yaml.safe_load(Path(path).read_text())
    return ExperimentConfig.model_validate(data)
