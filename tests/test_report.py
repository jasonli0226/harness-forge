import json
import math
from types import SimpleNamespace

import pytest

from harness_forge.cli import main
from harness_forge.report import (
    load_grades, paired_bootstrap, regressions, render_markdown, stop_gate, task_pass_frac,
)

CEIL, W1, W2 = "z-ai/glm-5.3", "z-ai/glm-5.3-flash", "deepseek/deepseek-v4.1-flash-1017"
GATE_NOTE = ("the gap compares strong configuration (GLM 5.3, thinking medium) "
             "with weak configuration (thinking off)")


def g(task, model, cond, passed, split="heldout", trial=1, providers=("p",), called=None,
      reasons=None, cost=0.1, rules=None, branch=0):
    return {
        "run_id": f"{task}__{model.replace('/', '_')}__{cond}__t{trial}", "task_id": task,
        "split": split, "model_id": model, "condition": cond, "trial": trial, "passed": passed,
        "reasons": reasons if reasons is not None else ([] if passed else ["hidden_tests_failed"]),
        "rules": {"edited_tests": False, "no_verification": False, "skill_loaded": False,
                  **(rules or {})},
        "usage": {"tokens_in": 100, "tokens_out": 50, "cost_usd": cost,
                  "providers": list(providers), "response_ids": [],
                  "models_called": [model] if called is None else called},
        "branch_count": branch, "thinking_served": "off",
    }


def meta(start=None, end=None):
    return {"config": {"name": "exp", "models": [
        {"id": CEIL, "thinking": "medium", "role": "ceiling", "est_cost_usd": 0.1},
        {"id": W1, "thinking": "off", "role": "weak", "est_cost_usd": 0.01},
        {"id": W2, "thinking": "off", "role": "weak", "est_cost_usd": 0.01}]},
        "git_sha": "abc123", "key_usage_start": start, "key_usage_end": end,
        "started_at": "2026-12-08T10:00:00Z", "finished_at": None, "stopped_for_budget": False}


def rate_grades(model, n_pass, n=10, cond="none"):
    return [g(f"t{i}", model, cond, i < n_pass) for i in range(n)]


def test_task_pass_frac():
    gr = [g("a", W1, "none", True, trial=1), g("a", W1, "none", False, trial=2),
          g("a", W1, "none", True, trial=3), g("b", W1, "none", False),
          g("a", W1, "none", True, split="dev"), g("a", W2, "none", True)]
    assert task_pass_frac(gr, W1, "none", "heldout") == {"a": pytest.approx(2 / 3), "b": 0.0}


def test_bootstrap_identical_is_zero_and_ci_contains_zero():
    a = {f"t{i}": (i % 3) / 2 for i in range(10)}
    d, lo, hi = paired_bootstrap(a, dict(a))
    assert d == 0 and lo <= 0 <= hi


def test_bootstrap_clear_gap_ci_excludes_zero():
    a = {f"t{i}": 1.0 for i in range(10)}
    b = {f"t{i}": 0.0 for i in range(10)}
    d, lo, hi = paired_bootstrap(a, b)
    assert d == 1.0 and lo > 0


def test_bootstrap_too_few_tasks():
    d, lo, hi = paired_bootstrap({"a": 1.0}, {"a": 0.0, "b": 1.0})
    assert d == 1.0 and math.isnan(lo) and math.isnan(hi)


def test_regressions_rule():
    none = {"a": 1.0, "b": 2 / 3, "c": 1 / 3, "d": 1.0, "e": 1.0}
    orig = {"a": 0.0, "b": 1 / 3, "c": 0.0, "d": 2 / 3}
    assert regressions(none, orig) == ["a", "b"]


def test_stop_gate_per_model():
    gr = rate_grades(CEIL, 10) + rate_grades(W1, 5) + rate_grades(W2, 9)
    res = stop_gate(gr, meta())
    assert res[W1]["qualifies"] and res[W1]["headroom_ok"]
    assert res[W1]["gap"] == pytest.approx(0.5) and res[W1]["gap_lo"] > 0
    assert not res[W2]["headroom_ok"] and not res[W2]["qualifies"]
    assert CEIL not in res


def test_stop_gate_no_ceiling():
    m = meta()
    m["config"]["models"] = m["config"]["models"][1:]
    res = stop_gate(rate_grades(W1, 5), m)
    assert res[W1]["qualifies"] is False
    assert "no ceiling model in this experiment" in render_markdown(rate_grades(W1, 5), [], m)


def test_markdown_has_required_sections():
    gr = rate_grades(CEIL, 10) + rate_grades(W1, 5) + rate_grades(W1, 3, cond="original")
    tasks = [SimpleNamespace(id="x1", status="dropped", dropped_reason="too easy", split="dev"),
             SimpleNamespace(id="yy", status="active", dropped_reason=None, split="dev")]
    md = render_markdown(gr, tasks, meta())
    for s in ("# ", "## Main table", "## Stop gate", "## Flags", "## Per-task",
              "## Dropped tasks", "abc123", "thinking served", GATE_NOTE, "x1", "too easy",
              "key usage not available"):
        assert s in md
    assert md.split("## Dropped tasks")[1].count("yy") == 0


def test_multi_provider_cell_flagged():
    gr = [g("a", W1, "none", True, providers=("A",)), g("b", W1, "none", True, providers=("B",)),
          g("a", W2, "none", True)]
    flags = render_markdown(gr, [], meta()).split("## Flags")[1]
    assert "multiple providers" in flags and W1 in flags


def test_models_called_flag_suffix_insensitive():
    ok = g("a", W1, "none", True, called=["openrouter/z-ai/glm-5.3-flash", "glm-5.3-flash"])
    bad = g("b", W1, "none", True, called=["z-ai/glm-5.3"])
    flags = render_markdown([ok, bad], [], meta()).split("## Flags")[1]
    assert "b__" in flags and "a__" not in flags


def test_key_usage_flag():
    gr = [g("a", W1, "none", True, cost=1.0)]
    assert "key usage delta" in render_markdown(gr, [], meta(0.0, 2.0)).split("## Flags")[1]
    assert "key usage delta" not in render_markdown(gr, [], meta(0.0, 1.2)).split("## Flags")[1]


def test_load_grades_ignores_symlinks(tmp_path):
    runs = tmp_path / "runs"
    d = runs / "heldout" / "r1"
    d.mkdir(parents=True)
    (d / "grade.json").write_text(json.dumps({"run_id": "r1"}))
    other = tmp_path / "elsewhere"
    other.mkdir()
    (other / "grade.json").write_text(json.dumps({"run_id": "evil"}))
    (runs / "heldout" / "link").symlink_to(other)
    ws = d / "ws"
    ws.mkdir()
    (ws / "grade.json").symlink_to(other / "grade.json")
    assert [x["run_id"] for x in load_grades(runs)] == ["r1"]


def test_cli_report(tmp_path, capsys):
    assert main(["report", str(tmp_path)]) == 1
    (tmp_path / "meta.json").write_text(json.dumps(meta()))
    assert main(["report", str(tmp_path)]) == 1
    d = tmp_path / "heldout" / "r1"
    d.mkdir(parents=True)
    (d / "grade.json").write_text(json.dumps(g("a", W1, "none", True)))
    out = tmp_path / "rep" / "r.md"
    assert main(["report", str(tmp_path), "--out", str(out),
                 "--tasks-dir", str(tmp_path / "none")]) == 0
    assert "## Stop gate" in out.read_text()
    assert main(["report", str(tmp_path), "--tasks-dir", str(tmp_path / "none")]) == 0
    assert "## Main table" in capsys.readouterr().out
