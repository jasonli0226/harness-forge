# Harness Forge milestone 1: bug-fix task set and paired-eval runner

Date: 2026-12-07
Status: draft for approval
Background: `docs/research/harness-forge-design.md` (the full Harness Forge design) and `NOTES.md` (the review, market scan and model choice).

## Intent and why

Harness Forge will be a portable Agent Skill. A strong, cheap model uses it to write a slim "lite" skill for a named weaker, cheaper model, and the lite skill ships only if a paired evaluation shows that it helps. Jason wants it usable from pi, jas and other agents, so that cheap models can run work that today needs a skill written by hand for a strong model.

The whole idea rests on one measurable claim: **for a skill written for strong models, a strong-model rewrite raises the weak model's pass rate on held-out tasks.** The literature says that the original skill can even hurt a weak model. Milestone 1 builds the instrument that measures this, and runs the baseline. Everything later (Distill, Package, live mode, the jas adapter) depends on this instrument, and the project stops here if the baseline shows that there is nothing to win.

## Decisions already made (by Jason)

- The first pilot is a coding skill: **superpowers `systematic-debugging`**, as installed in pi at `~/.pi/agent/git/github.com/obra/superpowers/skills/systematic-debugging/` (MIT license, commit `22f0b46`). Its SKILL.md is about 1,450 words, well over the roughly 800-token budget for small models, which makes it a good stress test.
- Approach: **our own small runner** rather than extending agent-skill-eval. We borrow agent-skill-eval's result layout where it is cheap to do so.
- Models, all through OpenRouter (pi's configured default provider):
  - Strong author and ceiling: `z-ai/glm-5.3`. Kimi was rejected on cost. `z-ai/glm-5.4` is the upgrade path.
  - Weak executor A: `z-ai/glm-5.3-flash`.
  - Weak executor B: `deepseek/deepseek-v4.1-flash-1017`.
- The repo and skill are named `harness-forge`. The folder will be renamed from `pi-harness-forge` after this session.

## Goals

1. A task set of about 30 small Python bug-fix tasks, each with a bug report, a visible repro and hidden tests, split into dev and held-out.
2. A CLI that runs one agent (pi) with a chosen model and skill condition on every task, isolated, with repeated trials, and keeps the full session log of every run.
3. A grader that decides pass or fail from the hidden tests, plus rule checks on the trace.
4. A report: pass rate per model × condition with a paired confidence interval, regressions, tokens, cost and the skill-load rate.
5. The baseline result: weak models with no skill and with the original skill, and GLM 5.3 with no skill as the ceiling.

## Non-goals (milestone 1)

- Distill, meaning writing the lite skill. That is milestone 2, which reuses this runner unchanged.
- The jas adapter, the Claude Code and Codex adapters, and the generic JSONL log adapter. The adapter interface is designed for them, but only pi is built.
- Live mode, the offline mining of past sessions, packaging, and the manifest/provenance files.
- Any UI. Output is files and a Markdown report.

## Anti-goals (a failure even if it "works")

- **Leaky tasks.** If the agent can see or edit the hidden tests, or if the fix is guessable from the file layout, the numbers are meaningless.
- **Non-reproducible runs.** Unpinned model ids, `~latest` aliases, an unpinned skill version, or the user's own `~/.pi` skills and AGENTS.md leaking into a run.
- **Running arbitrary model-written shell commands on the host unsandboxed.**
- **Secrets in logs, reports or the repo.** This includes the OpenRouter key and anything from `~/.pi/agent/auth.json`.
- **A task set the strong model also fails.** A task GLM 5.3 cannot solve measures nothing about transfer.

## Constraints

- Linux, Python 3.12, `uv`, pi 1.6.0. `bwrap` and Docker are available.
- The cost budget is about $10 per full baseline round (my call, unconfirmed). Measure the real per-run token cost on the dev set first.
- pi headless interface (from `pi --help`): `pi -p --mode json --model <provider/id> --thinking <level> --no-skills --skill <dir> --no-context-files --no-extensions --no-prompt-templates --no-mcp --session-dir <dir> "<prompt>"`.

## Approaches considered

| Approach | Trade-off | Outcome |
|---|---|---|
| **Own Python runner** | We write everything, but we control the trace format and isolation, which Distill (milestone 2) needs. | **Chosen.** |
| Extend agent-skill-eval with a pi adapter | Repeats, cost and reporting come for free, but it is built around agent-vs-agent rather than model-vs-model comparison, has no trace-first design, and depends on outside release timing. | Rejected. We borrow its result format instead. |
| TypeScript runner (pi is an npm package) | Closer to pi, but Jason's evaluation and benchmarking projects (jev-benchmark, pi-seedata) are Python with `uv`, and the tasks are Python. | Rejected. |

## Design

### Repo layout

```
harness-forge/
  pyproject.toml                  # uv project, CLI entry point `hforge`
  src/harness_forge/
    cli.py                        # hforge run | grade | report | tasks
    config.py                     # experiment config loading and validation (pydantic)
    tasks.py                      # task loading, checks, workspace materialization
    sandbox.py                    # bwrap command builder
    adapters/
      base.py                     # AgentAdapter protocol
      pi.py                       # pi headless adapter
    grade.py                      # hidden tests + trace rule checks
    trace.py                      # pi session JSONL -> normalized events
    report.py                     # aggregate, paired bootstrap, Markdown report
  tasks/
    <task-id>/
      task.yaml                   # id, split, category, prompt, timeouts
      repo/                       # what the agent sees (code, visible repro test)
      hidden/                     # hidden tests, copied in only at grading
      reference.patch             # known-good fix, used only by `hforge tasks check`
  skills/
    systematic-debugging@22f0b46/ # vendored, pinned copy of the original skill
  experiments/
    m1-baseline.yaml              # models x conditions x trials x split
  runs/                           # gitignored: per-run workspaces, sessions, grades
  reports/                        # committed Markdown reports
  docs/
```

The Harness Forge *skill* itself (`skills/harness-forge/SKILL.md`) is not part of milestone 1.

### Task set

- **About 30 tasks:** 10 dev and 20 held-out. Each is a small, self-contained Python package (1–5 modules, standard library only, so there is no dependency install in the sandbox), with a pytest suite.
- **Bug categories,** spread evenly so that no single kind dominates: off-by-one and boundary errors, wrong state or caching, a parsing or encoding edge case, a wrong error-handling path, a misleading symptom where the failure shows up far from its cause (this is what systematic-debugging is for), a fault that only shows when two functions interact, a flaky ordering or time dependence made deterministic, and a regression where a "fix" in one place broke another.
- **What the agent gets:** the bug report as a user prompt ("Users report X. Repro: `pytest tests/test_repro.py`. Fix the bug."), plus the repo with a visible failing repro test.
- **Hidden tests** cover the real fix, including cases a surface patch to the repro would miss. They are copied into the workspace only after the agent has finished.
- **Authoring.** Tasks are written by a strong model (Claude, during implementation) and then machine-checked by `hforge tasks check`:
  1. In the unfixed repo, the visible repro fails and the hidden tests fail.
  2. With `reference.patch` applied, all tests pass.
  3. A naive patch that only special-cases the repro inputs still fails the hidden tests. Where practical, this is written as `naive.patch` and checked too.
- **The ceiling filter runs on dev only.** A dev task is admitted only if GLM 5.3 with no skill solves it at least 2 times out of 3. Held-out tasks are validated by the patch checks alone, never filtered by a model, because filtering held-out on GLM 5.3 would build the strong-weak gap into the stop gate by construction. GLM 5.3's held-out pass rate is measured fresh, as the ceiling cell of the baseline. A held-out task that GLM 5.3 fails stays in, which lowers the ceiling honestly, and is listed in the report. To leave room for dropped dev tasks, author about 14 dev tasks to end with about 10.

### Conditions

| Condition | pi skill flags |
|---|---|
| `none` | `--no-skills` |
| `original` | `--no-skills --skill skills/systematic-debugging@22f0b46` |
| `lite` (milestone 2) | `--no-skills --skill <generated lite skill>` |

The same prompt is used in every condition. The prompt does not name the skill, so whether the model chooses to load it is part of what is measured. The **skill-load rate** (did the trace read the skill's SKILL.md?) is reported per model × condition, because a skill that is never opened cannot help.

Every run also passes `--no-context-files --no-extensions --no-prompt-templates --no-mcp`, so that nothing from Jason's own pi setup leaks in. The model and thinking level are pinned per model in the experiment file (`thinking: off` for the flash models and `medium` for GLM 5.3, by default; this is my call and can be tuned on the dev set).

### Run isolation (bwrap)

Each run gets a fresh copy of `tasks/<id>/repo/` in `runs/<experiment>/<run-id>/workspace/`. pi runs inside `bwrap` with:

- The workspace bind-mounted read-write as the working directory.
- `/usr`, `/bin`, `/lib*`, `/etc` mounted read-only, plus the pi install and the vendored skill directory read-only.
- A fresh, empty `HOME` (a tmpfs). `~/.pi` is not visible, so neither are the user's skills, settings and sessions.
- Network on, because pi has to reach OpenRouter.
- The OpenRouter key passed via `OPENROUTER_API_KEY` (pi's `--api-key` would show the key in `ps`), read by the runner from the environment. The runner fails at startup if it is missing, and the key is never written to any file.
- A per-run wall-clock timeout (default 10 minutes). On timeout the run is killed and graded as a fail with reason `timeout`.

Docker is the later, portable alternative. bwrap is chosen for milestone 1 because it starts in milliseconds and can reuse the host's pi.

### Grading

After the agent exits, the grader:

1. Snapshots the workspace diff against the original repo (kept as `diff.patch`).
2. Copies `hidden/` into a *separate copy* of the agent's final workspace and runs `pytest -q` there, inside bwrap with **no network**, with a timeout.
3. Applies the trace rule checks to the normalized trace:
   - `edited_tests`: the agent modified or deleted the visible repro test, which counts as a fail ("made the test pass by changing it").
   - `no_verification`: the agent's final message claims a fix but the trace has no test run after the last edit. This is recorded, not failed, as a behaviour metric.
   - `skill_loaded`: the trace read the skill's SKILL.md.

**Pass** means all hidden tests pass and there is no failing rule. Each result is written to `grade.json`: pass/fail, failure reasons, test counts, tokens in/out, cost, wall time, turns and the rule flags.

### Trace normalization

`trace.py` converts the pi session JSONL into the normalized event format from the research design (episode, step, role, type, name, input, output, exit, outcome). pi sessions are trees linked by `id`/`parentId`; a headless `-p` run should be a single path, so the adapter follows the leaf path and **fails loudly if it finds a branch**, rather than guessing. Thinking blocks are kept in the raw session but dropped from the normalized events by default. Raw sessions stay in `runs/`, which is gitignored.

### Adapter interface

```python
class AgentAdapter(Protocol):
    name: str
    def command(self, run: RunSpec) -> list[str]: ...            # argv for the sandbox to execute
    def session_path(self, run_dir: Path) -> Path: ...           # where the raw log lands
    def normalize(self, session: Path) -> list[Event]: ...       # raw log -> normalized events
    def usage(self, session: Path) -> Usage: ...                 # tokens and cost if reported
```

pi is the only implementation in milestone 1. The jas adapter maps onto `jas run --json` later.

### Experiment config and the CLI

```yaml
# experiments/m1-baseline.yaml
name: m1-baseline
agent: pi
split: all                # dev | heldout | all
trials: 3
timeout_s: 600
parallel: 4
budget_usd: 10            # per experiment file; see "Budget enforcement"
models:
  - { id: z-ai/glm-5.3-flash, thinking: off }
  - { id: deepseek/deepseek-v4.1-flash-1017, thinking: off }
  - { id: z-ai/glm-5.3, thinking: medium, role: ceiling }
conditions: [none, original]
```

- `hforge tasks check [--task ID]`: validates the task set (the three authoring checks above).
- `hforge run experiments/m1-baseline.yaml`: schedules model × condition × task × trial, skips runs that already have a `grade.json` (so an interrupted run can resume), and enforces the budget.
- `hforge report runs/m1-baseline`: aggregates and writes `reports/<date>-m1-baseline.md`.

Cost comes from pi's per-message usage in the session log, which already includes cost.

### Budget enforcement

The budget is per experiment file, and it covers every run that file schedules. The dev ceiling-admission runs are their own experiment file with their own small budget.

- **Preflight:** before scheduling, estimate cost as (number of runs) × (mean cost per run for that model, measured on the dev smoke runs), and refuse to start if the estimate exceeds the budget.
- **Task-major scheduling:** schedule one task at a time across all of its model × condition × trial cells. If spend reaches the budget mid-run, finish the in-flight task and stop. Every task that was started then has complete cells, so the paired bootstrap stays valid on the tasks that were run.

### Splits and what milestone 2 may see

The baseline runs on **both** splits. Weak-model `none` and `original` failures on **dev** are the raw material for Distill in milestone 2. The **held-out** runs are for measurement only. Runs are stored as `runs/<experiment>/<split>/...`, and milestone 2's Distill will be given only the `dev` subtree. Held-out traces must never be passed to the author model.

### Model pinning

GLM ids have no dated version on OpenRouter, and OpenRouter may route one id to different upstream providers. Milestone 1 **records** what was served: the provider and `responseId` from each session, stored in `grade.json`. The report lists the provider mix per model, and flags any model × condition cell served by more than one provider. Enforcing a fixed upstream provider (pi provider-routing config injected into the sandbox `HOME`) is deferred until the data shows that the mix matters.

### Report

For each model × condition: pass rate (mean of task-level pass fractions), a 95% paired bootstrap confidence interval over tasks for `original − none`, the regression count (tasks that `none` passes in at least 2 of 3 trials and `original` passes in at most 1 of 3), the skill-load rate, mean tokens, cost per success, and the `no_verification` rate. It also includes a per-task table and a list of dropped tasks with reasons.

### The stop gate (the end of milestone 1)

Milestone 2 goes ahead only if, on held-out tasks, **at least one weak model** has a `none` pass rate between 15% and 85% (there is headroom, and it is not hopeless) **and** GLM 5.3's pass rate exceeds it by at least 15 points (there is a gap worth closing). Otherwise we either retune task difficulty once on the dev set and re-measure, or stop and write up the finding.

The milestone 1 report also states the result that matters on its own: **does the original systematic-debugging skill help or hurt each flash model?**

### Testing the runner itself

- Unit tests for trace normalization (from a recorded real pi session fixture, scrubbed), grading rules, the bootstrap and config validation.
- A `fake` adapter that applies `reference.patch` (should pass) or does nothing (should fail), used in an end-to-end test of run → grade → report with no API calls.
- One real smoke run (1 task × 1 model × `none` × 1 trial) before any full round.

## Left to the builder

- The sandbox's own Python with pytest. Use a `uv`-managed Python 3.12 venv, mounted read-only. Do not rely on the host's `python3`, which may lack pytest.

- The exact bwrap flags, and how to locate pi's runtime (node and its modules) for read-only mounts.
- Whether pi's JSON-mode stdout or the session file is the better usage source.
- The exact wording of task prompts, inside the shape given above.
- Concurrency mechanics (a thread pool is fine).

## Calls I made (for Jason to check)

- systematic-debugging rather than TDD, because the tasks are bug fixes.
- Python standard-library-only tasks, 10 dev and 20 held-out.
- bwrap rather than Docker for milestone 1.
- A $10 budget per experiment file, with a preflight estimate and task-major scheduling.
- The ceiling filter runs on dev only. Held-out tasks are validated by patches, and GLM 5.3's held-out score is a fresh measurement.
- The baseline runs on both splits, and milestone 2's Distill only ever sees dev traces.
- Models are pinned by recording the served provider, not by enforcing one, for now.
- Thinking levels: off for the flash models, medium for GLM 5.3.
- Editing the repro test counts as a fail. Skipping verification is recorded, not failed.
- Stop-gate thresholds of 15–85% headroom and a 15-point strong-weak gap.
- The prompt never names the skill, so the skill-load rate is measured rather than forced.
