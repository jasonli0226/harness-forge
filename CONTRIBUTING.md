# Contributing

Thanks for your interest in Harness Forge. The highest-value contributions
are **bug-fix tasks** — the task set is the instrument, and a leaky or unfair
task poisons every number downstream.

This guide covers the tooling setup, how the repo is laid out, and how to
author and validate a task. It is written for milestone 1's coding-bug task
set; the loader and checker are generic and will accept other verifiable task
kinds later.

## Setup

Linux, Python 3.12, [uv](https://docs.astral.sh/uv/), and `bwrap` (the task
checker runs pytest inside bubblewrap, no network).

```sh
git clone https://github.com/jasonli0226/harness-forge
cd harness-forge
uv sync
uv run pytest -q          # the runner's own tests
uv run hforge tasks check # the task set must be all ok before any PR
```

## Repository layout

```
src/harness_forge/     the hforge package
  models.py            shared dataclasses (RunSpec, Event, Trace, Usage)
  config.py            experiment config (pydantic, extra=forbid)
  tasks.py             task format, loader, materialization, check_task
  sandbox.py           bwrap argv construction and bind guards
  adapters/            agent adapters: pi (real), fake (tests)
  trace.py             pi session JSONL -> normalized events
  grade.py             clean-tree grading and trace rules
  runner.py            experiment scheduling, budget, resume, scrubbing
  report.py            aggregation, paired bootstrap, stop gate
  cli.py               hforge tasks | run | report
tasks/                 the task set (d* = dev, h* = held-out)
experiments/           experiment YAML files
skills/                vendored skill under test
docs/                  research, specs, plans
runs/                  run output (gitignored)
reports/               generated reports (committed)
```

## Writing a bug-fix task

A task is a planted bug in a small, self-contained Python package, plus the
material an agent needs to find and fix it, plus the material that decides
whether it really did.

### Layout

```
tasks/h21-my-task/
├── task.yaml
├── repo/
│   ├── mypkg/…              # 40–200 lines of stdlib-only source
│   ├── tests/test_repro.py  # the visible repro (what the agent sees)
│   └── CHANGELOG.md         # required for `regression` tasks
├── hidden/tests/test_hidden.py
├── reference.patch
└── naive.patch
```

### task.yaml

```yaml
id: h21-my-task            # matches the directory name
split: heldout             # dev | heldout
category: state_caching    # see the category table below
prompt: |
  <symptom report in a user's voice, plus the repro command>
repro_path: tests/test_repro.py
expected_test_count: 6     # hidden + repro tests; asserted at grade time
timeout_s: 600
```

`status: dropped` with `dropped_reason` retires a task without deleting it.

### The five checks (what `hforge tasks check` enforces)

The checker builds a sandboxed tree for each case and runs pytest there:

1. **repro fails as-is.** `tests/test_repro.py` must fail on the unmodified
   `repo/` — the bug is real and reachable from what the agent sees.
2. **hidden tests fail as-is.** Something is actually planted; the hidden
   tests are not decorative.
3. **reference.patch fixes everything.** Applied to a fresh tree plus
   `hidden/`, all tests pass, none are skipped, and the executed count
   equals `expected_test_count`.
4. **naive.patch fails at least one hidden test.** The lazy, symptom-shaped
   fix passes the repro but does not pass the hidden set — otherwise the
   hidden tests are too weak to measure anything. `naive.patch` is optional
   but strongly expected.
5. **no leaks.** No file under `repo/` contains the word `hidden` (this
   catches the common mistake of referencing the hidden tree from the
   visible code).

### Fairness rules (not machine-checkable — reviewers check these)

These are the rules task authors and reviewers apply beyond the checker.
A task that violates them gets rejected in review even if `tasks check`
passes.

- **Symptom, never cause.** The prompt describes what the user observed and
  gives a repro command. It never names the buggy module, the boundary or
  the fix. A test comment may restate a documented contract ("Monday 08:00
  in Denver"), but should not point at the mechanism.
- **Contracts are stated.** Every behaviour a hidden test checks appears in
  a docstring. A correct, contract-following agent must be able to pass. We
  do not test undocumented behaviour.
- **No giveaways.** No `bug`/`fixme`/`todo`/`hack`/`wrong`/`broken`/`hidden`
  in code, comments or names, and no magic values that only make sense with
  the fix applied. Don't place the precise contract in the docstring of the
  faulty line itself — that converts a debugging task into a reading task.
- **Category fidelity.**

  | Category | What must be true |
  |---|---|
  | `off_by_one` | a boundary is off by one; the symptom is at the edge |
  | `state_caching` | a cache or stored structure goes stale or is mutated |
  | `parsing_encoding` | a format/encoding edge case is mishandled |
  | `error_path` | an exception path is wrong (leaked resource, partial commit, swallowed error) |
  | `distant_symptom` | the cause lives in a different module than the observed failure |
  | `interaction` | each unit is correct under its own docstring; the fault is at the seam; hidden tests go only through the seam |
  | `ordering_time` | injected clock or explicit arrival order; no wall clock, no sleeps |
  | `regression` | a CHANGELOG-versioned change broke previously-working behaviour; the broken case worked before it |

- **Independence.** dev and held-out tasks must not share a domain *and* a
  trick. Two tasks may both involve money if the planted mechanisms differ;
  the same truncation bug in two money domains is a reject.
- **Stdlib only** in `repo/` (plus pytest in tests). 40–200 source lines.
- **No escapes.** Hidden tests never rely on file paths outside the repo, on
  wall-clock time, or on network. Every patched run must be deterministic.

### Verifying your task before opening a PR

```sh
uv run hforge tasks check --task h21-my-task
```

Then, in a scratch copy, apply the patches by hand and confirm:

- `reference.patch` passes `tests/test_repro.py` and `hidden/tests/`
- `naive.patch` passes the repro and fails at least one hidden test
- with `-W error`, the reference tree raises no SyntaxWarnings (catches
  bad escape sequences)
- `repo/` contains none of the giveaway words:
  `grep -rniE "bug|fixme|todo|hack|wrong|broken|hidden" tasks/h21-my-task/repo`

### Reviewing checklist

When reviewing a task PR, verify in `/tmp` scratch copies (never by mutating
your checkout):

- [ ] all five machine checks pass
- [ ] the prompt reads like a bug report, not a spec of the fix
- [ ] hidden tests only assert documented contracts
- [ ] the naive patch is the fix a lazy agent would really write
- [ ] the category matches the table above
- [ ] no trick overlap with an existing task of the same domain
- [ ] the difficulty is in a sane band: a strong model should pass it;
      a repro-only patch should not

## Other contributions

- **Runner code.** Follow the existing style: small modules, plain
  dataclasses, `pytest` with the fake adapter (no API calls in tests).
  Anything that touches grading, the sandbox or scrubbing needs extra
  review scrutiny — those paths are security-sensitive.
- **Docs.** Fix or extend anything above; the design docs under `docs/`
  describe intent, and the code is the source of truth where they drift.
- **Adapters.** The `AgentAdapter` protocol (command, session_path,
  normalize, usage) is designed for more agents than pi. A new adapter is a
  welcome contribution, but discuss it in an issue first: trace format and
  grading rules constrain what an adapter can accept.

## License

By contributing you agree that your contributions are licensed under the
MIT License.
