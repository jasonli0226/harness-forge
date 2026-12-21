# Harness Forge

A paired-evaluation runner for agent skills and harnesses. `hforge` runs a
coding agent headlessly, inside a sandbox, on a set of planted-bug tasks —
with and without a skill — grades every run on hidden tests, and reports the
paired difference with a confidence interval and a pre-registered stop gate.

The question it answers: **does a skill written for strong models actually
help a weaker, cheaper model — or hurt it?** Skills authored against frontier
models can measurably degrade small ones. Harness Forge measures the lift (or
regression) before anything ships.

Milestone 1 ships the instrument: 34 planted-bug Python tasks (14 dev, 20
held-out), a sandboxed runner driving [pi](https://github.com/badlogic/pi-mono)
headlessly, a cheat-resistant grader, and a report with a paired bootstrap.
The planned milestone 2 uses the same runner to *distill* a slim "lite" skill
for a named weak model from strong-model traces — and ships it only if the
gate passes.

## How it works

```
task folder ──▶ fresh workspace ──▶ sandboxed agent run ──▶ session log
                                                           │
run_dir ◀── grade.json ◀── clean grading tree (hidden tests) ◀── normalized trace
                │
report.md ◀── paired bootstrap over tasks, stop gate
```

- **Sandbox.** Every agent run executes under [bubblewrap](https://github.com/containers/bubblewrap)
  (`bwrap`) with a fresh copy of the task repo, no network by default, a
  wall-clock timeout, and a seeded `HOME`. The agent never sees the host.
- **Grading.** The grader builds a *clean tree*: the original repo plus the
  agent's non-test source changes plus `hidden/` tests. Changes to tests,
  conftests or pytest configuration are **not** carried over, and the
  collected-test count is asserted — an agent cannot pass by editing the
  tests or skipping collection. Grading itself runs with no network.
- **Trace rules.** The normalized session trace is checked for
  `edited_tests` (fail), `no_verification` (recorded as a behaviour metric)
  and `skill_loaded`.
- **Secrets.** Every stored text file is scrubbed for the API key. The key is
  never placed in argv and never written unredacted.
- **Budget.** Each experiment file carries a `budget_usd` cap with a preflight
  estimate; spend is tracked from pi's per-message usage, and the run stops
  cleanly at the cap (task-major scheduling keeps paired cells complete).
- **Resume.** Interrupted runs resume: run directories without a
  `grade.json` are wiped and redone; completed runs are skipped.

## Install

Linux, Python 3.12, [uv](https://docs.astral.sh/uv/), `bwrap`, and pi 1.6+.

```sh
git clone https://github.com/jasonli0226/harness-forge
cd harness-forge
uv sync
uv run hforge --help
```

Authenticate pi with an OpenRouter key (a dedicated, credit-limited eval key
is strongly recommended — agents can read the environment):

```sh
export OPENROUTER_API_KEY=sk-or-...
```

## Quickstart

```sh
# 1. Validate the task set (34 tasks must all be ok)
uv run hforge tasks check

# 2. Run an experiment (experiments/m1-smoke.yaml is the cheap one)
uv run hforge run experiments/m1-smoke.yaml

# 3. Aggregate into a Markdown report
uv run hforge report runs/m1-smoke
```

An experiment file pins everything that matters:

```yaml
# experiments/m1-baseline.yaml
name: m1-baseline
agent: pi
split: all                # dev | heldout | all
trials: 3
timeout_s: 600
parallel: 4
budget_usd: 10
models:
  - { id: z-ai/glm-5.3-flash, thinking: off }
  - { id: deepseek/deepseek-v4.1-flash-1017, thinking: off }
  - { id: z-ai/glm-5.3, thinking: medium, role: ceiling }
conditions: [none, original]
```

Model ids are pinned (never `~latest` aliases). `conditions` selects the
skill contrast: `none` runs bare, `original` mounts the vendored skill
(`skills/systematic-debugging@22f0b46/`), and `original-forced` mounts the
same skill and appends ` Use the systematic-debugging skill.` to the task
prompt. `original-forced` does not inline the skill body: the model still has
to read `SKILL.md`, so `skill_loaded` can be false.

## The task format

Each task is a directory under `tasks/`:

```
tasks/d01-text-wrap/
├── task.yaml              # id, split, category, prompt, repro_path, expected_test_count, timeout_s
├── repo/                  # the buggy project (stdlib-only Python + pytest)
│   ├── <package>/…
│   └── tests/test_repro.py
├── hidden/tests/          # hidden tests, mirrored onto repo/ paths at grade time
├── reference.patch        # the correct fix — must pass everything
└── naive.patch            # the plausible lazy fix — passes repro, must fail hidden
```

Authoring rules (enforced by `hforge tasks check`):

- The prompt describes a *symptom* in a user's voice. It never names the
  cause, the fix or the file layout.
- `hidden/tests/` mirrors repo-relative paths and is copied over the tree at
  grade time; the agent can never see it.
- Every behaviour a hidden test checks is stated in a docstring — a correct,
  contract-following agent must be able to pass.
- `reference.patch` passes repro + hidden; `naive.patch` passes repro and
  fails at least one hidden test.
- No giveaway words (`bug`, `fixme`, `todo`, `hack`, `wrong`, `broken`,
  `hidden`) anywhere in `repo/`.

Categories: `off_by_one`, `state_caching`, `parsing_encoding`, `error_path`,
`distant_symptom`, `interaction`, `ordering_time`, `regression`.

## The report

`hforge report` writes Markdown with, per model × condition:

- pass rate and, for each skill-mounting condition (`original`,
  `original-forced`), a 95% paired bootstrap CI over tasks for
  `condition − none`, with the number of common tasks; the interval is
  `n/a` below 10 common tasks
- regressions (tasks the bare model passes that the skill breaks)
- a descriptive skill-load breakdown: runs, skill-load rate, and pass rate
  among runs that did and did not read `SKILL.md`, each with counts
- skill-load rate and `no_verification` rate
- tokens, cost per success, agent-error and timeout rates, branch rate
- the **stop gate** per weak model, pre-registered: headroom between 15% and
  85%, a ≥15-point gap to the strong ceiling, and a CI lower bound above 0
- flags for multi-provider cells and cost anomalies

## Design docs

- `docs/research/harness-forge-design.md` — the full Harness Forge design
  (Capture → Distill → Verify → Package).
- `NOTES.md` — the design review, market scan and model choice.

## License

MIT.

## Setup for a real run

1. Install dependencies: `uv sync`.
2. Install `bwrap` (bubblewrap), for example `sudo apt install bubblewrap`. Every
   agent run executes inside it.
3. Create a dedicated, credit-limited OpenRouter key and export it. Agents can
   read their environment, so never reuse a personal key:

   ```sh
   export OPENROUTER_API_KEY=sk-or-...
   ```

4. Run the three commands:

   ```sh
   uv run hforge tasks check                   # validate the 34 tasks
   uv run hforge run experiments/m1-smoke.yaml # add --dry-run to see the estimate only
   uv run hforge report runs/m1-smoke          # aggregate the graded runs
   ```

Experiments live in `experiments/`: `m1-smoke` (one task, about $0.02),
`m1-ceiling-dev` (ceiling model on the dev split) and `m1-baseline` (the full
spec). An optional `tasks:` list restricts a run to specific task ids.

### Deviation: thinking levels

The spec pinned `z-ai/glm-5.3-flash` to `thinking: off` and `z-ai/glm-5.3` to
`medium`. pi cannot serve those levels for these models: its model catalog
(`~/.pi/agent/models-store.json`) maps `off: null` and `medium: null` in
`thinkingLevelMap` for both, so pi clamps `off` to `low` and `medium` to `high`
(visible as the `thinking_level_change` entry in each session log). The
experiment files therefore pin the levels actually served: `low` for
`glm-5.3-flash` and `high` for `glm-5.3`. DeepSeek honors `off`. The report's
stop-gate note still says "thinking medium vs off"; read it as high vs low.
