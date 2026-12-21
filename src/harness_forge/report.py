"""`hforge report`: aggregate graded runs into a Markdown report and evaluate the stop gate."""

from __future__ import annotations

import json
import math
import os
import random
from collections import defaultdict
from pathlib import Path
from typing import Any

from harness_forge.runner import SKILL_CONDITIONS

__all__ = [
    "load_grades", "task_pass_frac", "paired_bootstrap", "regressions", "stop_gate",
    "render_markdown",
]

BOOTSTRAP_N = 10_000
CI_LOW_PCT, CI_HIGH_PCT = 0.025, 0.975
MIN_BOOTSTRAP_TASKS = 2   # stop gate; unchanged so the gate keeps its pre-registered rule
MIN_CI_DISPLAY_TASKS = 10  # report CIs; fewer common tasks give a degenerate percentile interval
NONE_HI_FRAC = 2 / 3   # `none` must pass at least 2 of 3 trials ...
ORIG_LO_FRAC = 1 / 3   # ... and `original` at most 1 of 3 for a regression
FRAC_EPS = 1e-9
HEADROOM_MIN, HEADROOM_MAX = 0.15, 0.85
GAP_MIN = 0.15
KEY_DELTA_TOLERANCE_USD = 0.50
SPLITS = ("dev", "heldout")
GATE_SPLIT = "heldout"
BASE_CONDITION = "none"
NA = "n/a"
HEADROOM_EPS = 1e-9
NO_CEILING = "no ceiling model in this experiment"


def load_grades(runs_dir: Path) -> list[dict]:
    """Read every grade.json under runs_dir (recursive); symlinks are never followed."""
    grades = []
    for root, dirs, files in os.walk(runs_dir, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not (Path(root) / d).is_symlink())
        if "grade.json" in files:
            path = Path(root) / "grade.json"
            if path.is_symlink():
                continue
            try:
                grades.append(json.loads(path.read_text()))
            except (OSError, ValueError) as exc:
                raise ValueError(f"cannot read {path}: {exc}") from exc
    return sorted(grades, key=lambda g: g.get("run_id", ""))


def _cell(grades, model, condition, split) -> list[dict]:
    return [g for g in grades if g["model_id"] == model and g["condition"] == condition
            and g["split"] == split]


def task_pass_frac(grades, model, condition, split) -> dict[str, float]:
    """Per-task fraction of trials passed for one model x condition x split cell."""
    counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for g in _cell(grades, model, condition, split):
        counts[g["task_id"]][0] += 1 if g["passed"] else 0
        counts[g["task_id"]][1] += 1
    return {t: p / n for t, (p, n) in counts.items()}


def _mean(xs) -> float:
    xs = list(xs)
    return sum(xs) / len(xs) if xs else math.nan


def paired_bootstrap(a: dict[str, float], b: dict[str, float], n: int = BOOTSTRAP_N,
                     seed: int = 0, min_tasks: int = MIN_BOOTSTRAP_TASKS
                     ) -> tuple[float, float, float]:
    """mean(a - b) over common tasks with a 95% percentile bootstrap CI over tasks."""
    common = sorted(set(a) & set(b))
    diffs = [a[t] - b[t] for t in common]
    mean_diff = _mean(diffs)
    if len(diffs) < min_tasks:
        return mean_diff, math.nan, math.nan
    rng = random.Random(seed)
    k = len(diffs)
    means = sorted(sum(rng.choices(diffs, k=k)) / k for _ in range(n))
    return mean_diff, means[int(CI_LOW_PCT * n)], means[min(n - 1, int(CI_HIGH_PCT * n))]


def regressions(none: dict[str, float], original: dict[str, float]) -> list[str]:
    return sorted(t for t in set(none) & set(original)
                  if none[t] >= NONE_HI_FRAC - FRAC_EPS and original[t] <= ORIG_LO_FRAC + FRAC_EPS)


def _models(meta) -> list[dict]:
    return meta.get("config", {}).get("models", [])


def _ceiling(meta) -> str | None:
    return next((m["id"] for m in _models(meta) if m.get("role") == "ceiling"), None)


def _in_headroom(rate: float) -> bool:
    return HEADROOM_MIN - HEADROOM_EPS <= rate <= HEADROOM_MAX + HEADROOM_EPS


def _gate_note(meta) -> str:
    def desc(m):
        return f"{m['id']}, thinking {m.get('thinking', '?')}"
    ceiling = _ceiling(meta)
    strong = [m for m in _models(meta) if m["id"] == ceiling]
    weak = [m for m in _models(meta) if m["id"] != ceiling]
    strong_txt = desc(strong[0]) if strong else NA
    weak_txt = "; ".join(f"{m['id']} thinking {m.get('thinking', '?')}" for m in weak) or NA
    return (f"the gap compares strong configuration ({strong_txt}) "
            f"with weak configuration ({weak_txt})")


def stop_gate(grades, meta) -> dict[str, dict[str, Any]]:
    """Per weak model, evaluated on the held-out split with condition `none` only."""
    ceiling = _ceiling(meta)
    ceil_fracs = task_pass_frac(grades, ceiling, BASE_CONDITION, GATE_SPLIT) if ceiling else {}
    result = {}
    for m in _models(meta):
        if m["id"] == ceiling:
            continue
        all_weak = task_pass_frac(grades, m["id"], BASE_CONDITION, GATE_SPLIT)
        # every gate quantity is computed over the paired set (tasks both models ran)
        common = set(all_weak) & set(ceil_fracs) if ceiling else set(all_weak)
        weak = {t: all_weak[t] for t in common}
        rate = _mean(weak.values())
        headroom = bool(weak) and _in_headroom(rate)
        gap = gap_lo = math.nan
        if ceiling and common:
            gap, gap_lo, _ = paired_bootstrap(
                {t: ceil_fracs[t] for t in common}, {t: weak[t] for t in common})
        qualifies = bool(ceiling and headroom and gap >= GAP_MIN - FRAC_EPS and gap_lo > 0)
        result[m["id"]] = {"headroom_ok": headroom, "gap": gap, "gap_lo": gap_lo,
                           "qualifies": qualifies, "weak_rate": rate, "n_paired": len(common),
                           "ceiling_rate": _mean(ceil_fracs[t] for t in common) if ceiling and common else math.nan}
    return result


# --- rendering -------------------------------------------------------------------------

def _pct(x: float) -> str:
    return NA if math.isnan(x) else f"{x * 100:.1f}%"


def _num(x: float, fmt: str = ".3f") -> str:
    return NA if math.isnan(x) else format(x, fmt)


def _usd(x) -> str:
    return NA if x is None else f"${x:.4f}"


def _table(header: list[str], rows: list[list[str]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return lines


def _conditions(grades) -> list[str]:
    seen = sorted({g["condition"] for g in grades},
                  key=lambda c: (c != BASE_CONDITION, c not in SKILL_CONDITIONS, c))
    return seen


def _model_ids(grades, meta) -> list[str]:
    ids = [m["id"] for m in _models(meta)]
    return ids + sorted({g["model_id"] for g in grades} - set(ids))


def _header(grades, meta) -> list[str]:
    cfg = meta.get("config", {})
    lines = [f"# Experiment report: {cfg.get('name', 'unknown')}", "",
             f"- date: {meta.get('started_at') or NA}",
             f"- git SHA: {meta.get('git_sha') or NA}", "- models:"]
    specs = {m["id"]: m for m in _models(meta)}
    for mid in _model_ids(grades, meta):
        mine = [g for g in grades if g["model_id"] == mid]
        providers = sorted({p for g in mine for p in g["usage"].get("providers", [])})
        served = sorted({str(g.get("thinking_served")) for g in mine})
        spec = specs.get(mid, {})
        lines.append(
            f"  - {mid} (role {spec.get('role', '?')}, thinking configured "
            f"{spec.get('thinking', '?')}, est cost {_usd(spec.get('est_cost_usd'))}/run): "
            f"providers served {', '.join(providers) or NA}; "
            f"thinking served {', '.join(served) or NA}")
    if meta.get("stopped_for_budget"):
        lines.append("- WARNING: the experiment stopped early for budget")
    return lines


def _ci_text(model, cond, grades, split) -> str:
    none = task_pass_frac(grades, model, BASE_CONDITION, split)
    treated = task_pass_frac(grades, model, cond, split)
    d, lo, hi = paired_bootstrap(treated, none, min_tasks=MIN_CI_DISPLAY_TASKS)
    if math.isnan(d):
        return NA
    ci = NA if math.isnan(lo) else f"{lo * 100:+.1f}, {hi * 100:+.1f}"
    return f"{d * 100:+.1f} pts [{ci}] (n={len(set(treated) & set(none))})"


def _main_row(model, cond, grades, split) -> list[str] | None:
    runs = _cell(grades, model, cond, split)
    if not runs:
        return None
    n = len(runs)
    rate = lambda pred: _pct(sum(1 for g in runs if pred(g)) / n)  # noqa: E731
    passed = sum(1 for g in runs if g["passed"])
    cost = sum(g["usage"]["cost_usd"] for g in runs)
    tokens = _mean(g["usage"]["tokens_in"] + g["usage"]["tokens_out"] for g in runs)
    is_skill = cond in SKILL_CONDITIONS
    reg = len(regressions(task_pass_frac(grades, model, BASE_CONDITION, split),
                          task_pass_frac(grades, model, cond, split))) if is_skill else None
    return [
        model, cond, str(n),
        _pct(_mean(task_pass_frac(grades, model, cond, split).values())),
        _ci_text(model, cond, grades, split) if is_skill else "—",
        str(reg) if is_skill else "—",
        rate(lambda g: g["rules"].get("skill_loaded")),
        rate(lambda g: g["rules"].get("no_verification")),
        f"{tokens:.0f}",
        f"${cost / passed:.4f}" if passed else NA,
        rate(lambda g: any(r in ("agent_error", "timeout") for r in g.get("reasons", []))),
        rate(lambda g: g.get("branch_count", 0) > 0),
    ]


def _main_tables(grades, meta) -> list[str]:
    lines = ["## Main table", ""]
    header = ["model", "condition", "runs", "pass rate", "CI of condition − none", "regressions",
              "skill-load", "no_verification", "mean tokens", "cost/success",
              "agent_error+timeout", "branch"]
    for split in SPLITS:
        rows = [r for m in _model_ids(grades, meta) for c in _conditions(grades)
                if (r := _main_row(m, c, grades, split))]
        lines += [f"### {split}", ""]
        lines += _table(header, rows) if rows else ["No runs for this split."]
        lines.append("")
    return lines


def _count_rate(k: int, n: int) -> str:
    return f"{k}/{n} ({_pct(k / n) if n else NA})"


def _skill_load_section(grades, meta) -> list[str]:
    lines = ["## Skill-load breakdown", "",
             "Descriptive only: the model chooses whether to read `SKILL.md`, so loaded and "
             "unloaded runs can differ in other ways (for example, task difficulty). The "
             "loaded-versus-unloaded gap is not what loading the skill causes; use the paired "
             "CI of condition − none for that.", ""]
    rows = []
    for split in SPLITS:
        for m in _model_ids(grades, meta):
            for c in (c for c in _conditions(grades) if c in SKILL_CONDITIONS):
                runs = _cell(grades, m, c, split)
                if not runs:
                    continue
                loaded = [g for g in runs if g["rules"].get("skill_loaded")]
                unloaded = [g for g in runs if not g["rules"].get("skill_loaded")]
                passes = lambda rs: sum(1 for g in rs if g["passed"])  # noqa: E731
                rows.append([m, c, split, str(len(runs)), _count_rate(len(loaded), len(runs)),
                             _count_rate(passes(loaded), len(loaded)),
                             _count_rate(passes(unloaded), len(unloaded))])
    if not rows:
        return lines + ["No skill-mounting runs.", ""]
    return lines + _table(["model", "condition", "split", "runs", "skill loaded",
                           "pass (loaded)", "pass (not loaded)"], rows) + [""]


def _gate_section(grades, meta) -> list[str]:
    lines = ["## Stop gate", "", f"Note: {_gate_note(meta)}.", "",
             "Evaluated on the held-out split, condition `none`, per weak model, over the "
             "tasks shared with the ceiling model (paired set); rates may differ from the "
             "main table, which covers all tasks.", ""]
    if _ceiling(meta) is None:
        return lines + [f"{NO_CEILING}; no weak model qualifies.", ""]
    res = stop_gate(grades, meta)
    rows = [[m, str(r["n_paired"]), _pct(r["weak_rate"]), _pct(r["ceiling_rate"]), "yes" if r["headroom_ok"] else "no",
             _num(r["gap"]) if math.isnan(r["gap"]) else f"{r['gap'] * 100:+.1f} pts",
             NA if math.isnan(r["gap_lo"]) else f"{r['gap_lo'] * 100:+.1f} pts",
             "QUALIFIES" if r["qualifies"] else "does not qualify"] for m, r in res.items()]
    return lines + _table(["weak model", "paired tasks", "weak none rate (paired tasks)",
                           "ceiling none rate (paired tasks)",
                           "headroom 15-85%", "gap", "gap CI lower bound", "result"], rows) + [""]


def _norm_model(model_id: str) -> str:
    """Compare model ids suffix-insensitively: keep the part after the last '/'.

    "z-ai/glm-5.3", "openrouter/z-ai/glm-5.3" and "glm-5.3" all normalize to "glm-5.3".
    """
    return model_id.rsplit("/", 1)[-1]


def _flags(grades, meta) -> list[str]:
    lines = ["## Flags", ""]
    flags = []
    cells = defaultdict(set)
    for g in grades:
        cells[(g["model_id"], g["condition"], g["split"])].update(g["usage"].get("providers", []))
    for (m, c, s), provs in sorted(cells.items()):
        if len(provs) > 1:
            flags.append(f"cell {m} x {c} ({s}) served by multiple providers: "
                         f"{', '.join(sorted(provs))}")
    for g in grades:
        extra = [x for x in g["usage"].get("models_called", [])
                 if _norm_model(x) != _norm_model(g["model_id"])]
        if extra:
            flags.append(f"run {g['run_id']} called other models: {', '.join(sorted(set(extra)))}")
    start, end = meta.get("key_usage_start"), meta.get("key_usage_end")
    nums = (int, float)
    if (start is not None and end is not None and isinstance(start, nums)
            and isinstance(end, nums) and not isinstance(start, bool)
            and not isinstance(end, bool)):
        logged = sum(g["usage"]["cost_usd"] for g in grades)
        delta = end - start
        if delta - logged > KEY_DELTA_TOLERANCE_USD:
            flags.append(f"key usage delta ${delta:.2f} exceeds logged cost ${logged:.2f} "
                         f"by more than ${KEY_DELTA_TOLERANCE_USD:.2f}")
    else:
        lines += ["key usage not available", ""]
    lines += [f"- {f}" for f in flags] if flags else ["No flags raised."]
    return lines + [""]


def _per_task(grades, meta) -> list[str]:
    lines = ["## Per-task results", ""]
    cols = [(m, c) for m in _model_ids(grades, meta) for c in _conditions(grades)]
    for split in SPLITS:
        sg = [g for g in grades if g["split"] == split]
        lines += [f"### {split}", ""]
        if not sg:
            lines += ["No runs for this split.", ""]
            continue
        rows = []
        for t in sorted({g["task_id"] for g in sg}):
            row = [t]
            for m, c in cols:
                runs = [g for g in sg if g["task_id"] == t and g["model_id"] == m
                        and g["condition"] == c]
                row.append(f"{sum(1 for g in runs if g['passed'])}/{len(runs)}" if runs else "—")
            rows.append(row)
        lines += _table(["task"] + [f"{m} / {c}" for m, c in cols], rows) + [""]
    return lines


def _dropped(tasks) -> list[str]:
    lines = ["## Dropped tasks", ""]
    dropped = [t for t in tasks if t.status == "dropped"]
    if not dropped:
        return lines + ["None.", ""]
    return lines + [f"- {t.id}: {t.dropped_reason or 'no reason given'}" for t in dropped] + [""]


def render_markdown(grades, tasks, meta) -> str:
    parts = (_header(grades, meta) + [""] + _main_tables(grades, meta)
             + _skill_load_section(grades, meta) + _gate_section(grades, meta) + _flags(grades, meta)
             + _per_task(grades, meta) + _dropped(tasks))
    return "\n".join(parts).rstrip() + "\n"
