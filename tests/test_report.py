import json
import math
from types import SimpleNamespace

import pytest

from harness_forge.cli import main
from harness_forge.report import (
    load_grades, paired_bootstrap, regressions, render_markdown, stop_gate, task_pass_frac,
)

CEIL, W1, W2 = "z-ai/glm-5.3", "z-ai/glm-5.3-flash", "deepseek/deepseek-v4.1-flash-1017"
GATE_NOTE = ("the gap compares strong configuration (z-ai/glm-5.3, thinking medium) with "
             "weak configuration (z-ai/glm-5.3-flash thinking off; "
             "deepseek/deepseek-v4.1-flash-1017 thinking off)")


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
    for s in ("# Experiment report: exp", "## Main table", "## Stop gate", "## Flags", "## Per-task",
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


def test_gate_uses_common_task_set():
    # weak ran t0..t9 (rate 0.5 overall) but only t0..t4 are shared with the ceiling;
    # all weak passes sit outside the common set, so the common weak rate is 0.0.
    weak = [g(f"t{i}", W1, "none", i >= 5) for i in range(10)]
    ceil = [g(f"t{i}", CEIL, "none", True) for i in range(5)]
    r = stop_gate(ceil + weak, meta())[W1]
    assert r["weak_rate"] == 0.0 and r["gap"] == 1.0
    assert not r["headroom_ok"] and not r["qualifies"]


def test_gate_common_set_headroom_ok_only_on_common():
    # whole weak rate is 0.75 (15/20), but on the 10 common tasks it is 0.5
    weak = [g(f"t{i}", W1, "none", i >= 5) for i in range(10)]
    weak += [g(f"u{i}", W1, "none", True) for i in range(10)]
    ceil = [g(f"t{i}", CEIL, "none", True) for i in range(10)]
    r = stop_gate(ceil + weak, meta())[W1]
    assert r["weak_rate"] == pytest.approx(0.5) and r["headroom_ok"] and r["qualifies"]
    assert r["n_paired"] == 10
    gate = render_markdown(ceil + weak, [], meta()).split("## Stop gate")[1].split("## Flags")[0]
    assert "weak none rate (paired tasks)" in gate and "paired set" in gate
    assert "| paired tasks |" in gate and f"| {W1} | 10 |" in gate


def test_est_cost_none_renders_na():
    m = meta()
    m["config"]["models"][1]["est_cost_usd"] = None
    del m["config"]["models"][2]["est_cost_usd"]
    md = render_markdown(rate_grades(CEIL, 10) + rate_grades(W1, 5), [], m)
    assert "est cost n/a/run" in md


def test_key_usage_zero_values_are_not_missing():
    gr = [g("a", W1, "none", True, cost=0.0)]
    md = render_markdown(gr, [], meta(0, 0))
    assert "key usage not available" not in md
    md = render_markdown(gr, [], meta(0.0, 0.0))
    assert "key usage not available" not in md
    assert "key usage not available" in render_markdown(gr, [], meta(0.0, None))


def test_headroom_bounds_are_epsilon_tolerant():
    low = rate_grades(W1, 3, n=20)  # 0.15 exactly-ish
    edge = [g(f"t{i}", W1, "none", i < 17) for i in range(20)]  # 0.85
    ceil20 = rate_grades(CEIL, 20, n=20)
    assert stop_gate(ceil20 + low, meta())[W1]["headroom_ok"]
    assert stop_gate(ceil20 + edge, meta())[W1]["headroom_ok"]
    # float noise just past the bound must not flip the verdict
    import harness_forge.report as rep
    assert rep._in_headroom(rep.HEADROOM_MAX + 1e-12)
    assert rep._in_headroom(rep.HEADROOM_MIN - 1e-12)
    assert not rep._in_headroom(rep.HEADROOM_MAX + 1e-3)


def test_gap_large_but_ci_crosses_zero_does_not_qualify():
    # per-task diffs: +1 on 4 tasks, -1 on 3, 0 on 3 -> gap 0.1... need >= 0.15: use 5 up, 3 down
    ceil, weak = [], []
    for i in range(10):
        c, w = (True, False) if i < 5 else (False, True) if i < 8 else (True, True)
        ceil.append(g(f"t{i}", CEIL, "none", c))
        weak.append(g(f"t{i}", W1, "none", w))
    r = stop_gate(ceil + weak, meta())[W1]
    assert r["gap"] >= 0.15 and r["gap_lo"] <= 0 and r["headroom_ok"]
    assert r["qualifies"] is False


def test_cli_report_missing_key_is_one_line_error(tmp_path, capsys):
    (tmp_path / "meta.json").write_text(json.dumps(meta()))
    d = tmp_path / "heldout" / "r1"
    d.mkdir(parents=True)
    bad = g("a", W1, "none", True)
    del bad["usage"]
    (d / "grade.json").write_text(json.dumps(bad))
    assert main(["report", str(tmp_path), "--tasks-dir", str(tmp_path / "none")]) == 1
    err = capsys.readouterr().err
    assert err.count("\n") == 1 and "usage" in err and "Traceback" not in err


def _main_rows(md, split="heldout"):
    section = md.split("## Main table")[1].split(f"### {split}")[1].split("###")[0]
    return [line for line in section.splitlines() if line.startswith("| ")]


def test_bootstrap_min_tasks_suppresses_ci():
    # two tasks with diffs 0 and 1 give a degenerate [0, 1] interval; report no CI
    d, lo, hi = paired_bootstrap({"a": 1.0, "b": 1.0}, {"a": 1.0, "b": 0.0}, min_tasks=10)
    assert d == 0.5 and math.isnan(lo) and math.isnan(hi)


def test_forced_condition_gets_ci_and_regressions():
    none = [g(f"t{i}", W1, "none", True) for i in range(10)]
    forced = [g(f"t{i}", W1, "original-forced", i >= 3) for i in range(10)]
    md = render_markdown(none + forced, [], meta())
    header, *rows = _main_rows(md)
    assert "CI of condition − none" in header and "CI of original" not in header
    row = next(r for r in rows if "| original-forced |" in r)
    cells = [c.strip() for c in row.strip("|").split("|")]
    assert cells[4].startswith("-30.0 pts [") and cells[4].endswith("(n=10)")
    assert cells[5] == "3"


def test_ci_column_shows_common_task_count_when_ci_missing():
    none = [g(f"t{i}", W1, "none", True) for i in range(3)]
    orig = [g(f"t{i}", W1, "original", i > 0) for i in range(3)]
    row = next(r for r in _main_rows(render_markdown(none + orig, [], meta()))
               if "| original |" in r)
    assert "-33.3 pts [n/a] (n=3)" in row


def test_skill_load_breakdown_counts_and_rates():
    runs = [g("t0", W1, "original-forced", True, rules={"skill_loaded": True}),
            g("t1", W1, "original-forced", False, rules={"skill_loaded": True}),
            g("t2", W1, "original-forced", True),
            g("t3", W1, "original-forced", False),
            g("t4", W1, "original-forced", False),
            g("t0", W1, "none", True)]
    md = render_markdown(runs, [], meta())
    section = md.split("## Skill-load breakdown")[1].split("## ")[0]
    assert "Descriptive only" in section and "not what loading the skill causes" in section
    assert ("| " + W1 + " | original-forced | heldout | 5 | 2/5 (40.0%) | "
            "1/2 (50.0%) | 1/3 (33.3%) |") in section
    assert "| none |" not in section


def test_skill_load_breakdown_empty_subset_is_na():
    runs = [g("t0", W1, "original", True), g("t1", W1, "original", False)]
    section = render_markdown(runs, [], meta()).split("## Skill-load breakdown")[1]
    assert "| 2 | 0/2 (0.0%) | 0/0 (n/a) | 1/2 (50.0%) |" in section


def test_gate_qualifies_with_few_paired_tasks():
    # the CI display minimum must not change the gate: 5 paired tasks still get a CI
    ceil = [g(f"t{i}", CEIL, "none", True) for i in range(5)]
    weak = [g(f"t{i}", W1, "none", i < 2) for i in range(5)]
    r = stop_gate(ceil + weak, meta())[W1]
    assert r["n_paired"] == 5 and r["gap_lo"] > 0 and r["qualifies"]


def test_skill_ci_and_regressions_use_common_tasks_only():
    none = [g(f"t{i}", W1, "none", True) for i in range(5)]
    forced = [g(f"t{i}", W1, "original-forced", i not in (0, 1, 2, 5)) for i in range(10)]
    row = next(r for r in _main_rows(render_markdown(none + forced, [], meta()))
               if "| original-forced |" in r)
    cells = [c.strip() for c in row.strip("|").split("|")]
    assert cells[4] == "-60.0 pts [n/a] (n=5)" and cells[5] == "3"


def test_skill_load_breakdown_is_a_valid_table():
    runs = [g("t0", W1, "original", True), g("t1", W1, "original", False)]
    section = render_markdown(runs, [], meta()).split("## Skill-load breakdown")[1].split("## ")[0]
    rows = [line for line in section.splitlines() if line.startswith("|")]
    widths = {line.count("|") for line in rows}
    assert len(widths) == 1, rows
