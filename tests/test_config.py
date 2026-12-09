from pathlib import Path

import pytest
from pydantic import ValidationError

from harness_forge.config import load_experiment
from harness_forge.models import make_run_id

VALID = """
name: m1-baseline
agent: pi
split: all
trials: 3
timeout_s: 600
parallel: 4
budget_usd: 10
models:
  - { id: z-ai/glm-5.3-flash, thinking: off }
  - { id: deepseek/deepseek-v4.1-flash-1017, thinking: off }
  - { id: z-ai/glm-5.3, thinking: medium, role: ceiling }
conditions: [none, original]
"""


def _write(tmp_path: Path, text: str) -> Path:
    p = tmp_path / "exp.yaml"
    p.write_text(text)
    return p


def test_load_valid_experiment(tmp_path):
    cfg = load_experiment(_write(tmp_path, VALID))
    assert cfg.name == "m1-baseline"
    assert cfg.models[2].role == "ceiling"
    assert cfg.models[0].role == "weak"
    assert cfg.models[0].thinking == "off"
    assert cfg.conditions == ["none", "original"]


def test_rejects_latest_alias(tmp_path):
    text = VALID.replace("z-ai/glm-5.3-flash", "~z-ai/glm-latest")
    with pytest.raises(ValidationError, match="pin"):
        load_experiment(_write(tmp_path, text))


def test_rejects_unknown_condition(tmp_path):
    text = VALID.replace("[none, original]", "[none, bogus]")
    with pytest.raises(ValidationError):
        load_experiment(_write(tmp_path, text))


def test_run_id_format():
    assert (
        make_run_id("t01", "z-ai/glm-5.3-flash", "none", 1)
        == "t01__z-ai_glm-5.3-flash__none__t1"
    )


def test_tasks_allowlist(tmp_path):
    assert load_experiment(_write(tmp_path, VALID)).tasks is None
    cfg = load_experiment(_write(tmp_path, VALID + "tasks: [d01, d02]\n"))
    assert cfg.tasks == ["d01", "d02"]
    with pytest.raises(ValidationError):
        load_experiment(_write(tmp_path, VALID + "tasks: []\n"))


def test_experiment_thinking_levels_are_served_by_pi_catalog():
    """pi clamps a level its catalog maps to null (glm-5.3: off, medium), so pin served ones."""
    import json
    import yaml

    store = Path.home() / ".pi/agent/models-store.json"
    if not store.is_file():
        pytest.skip("no pi model catalog on this host")
    catalog = {m["id"]: m for m in json.loads(store.read_text())["openrouter"]["models"]}
    for exp in sorted((Path(__file__).resolve().parent.parent / "experiments").glob("*.yaml")):
        for m in yaml.safe_load(exp.read_text())["models"]:
            level_map = catalog.get(m["id"], {}).get("thinkingLevelMap", {})
            level = "off" if m["thinking"] is False else m["thinking"]
            assert level_map.get(level, level) is not None, f"{exp.name}: {m['id']} {level}"
