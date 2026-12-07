# Harness Forge Milestone 1 (Eval Runner) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build `hforge`, a Python CLI that runs pi headlessly, inside bwrap, on a set of planted-bug Python tasks. It runs each task with and without the systematic-debugging skill, grades every run on hidden tests and trace rules, and reports paired pass rates and the pre-registered stop gate.

**Architecture:** The pipeline is: a task folder → a fresh workspace → a bwrap-sandboxed agent run (behind an adapter: pi for real, `fake` for tests) → the session log is normalized into events → a clean grading tree runs the hidden tests → `grade.json` → the report aggregates with a paired bootstrap. Each step is a small module with plain dataclass interfaces. Runs are stored as `runs/<experiment>/<split>/<run_id>/`.

**Tech Stack:** Python 3.12, `uv`, pydantic v2, PyYAML, pytest (in the runner, and inside the sandbox for the tasks), bwrap, and pi 1.6.0 via OpenRouter.

**Spec:** `docs/superpowers/specs/2026-12-07-harness-forge-eval-runner-design.md` (approved 2026-12-08). Read it alongside this plan.

## Global Constraints

- Python 3.12, managed with `uv`. The package is `harness_forge` under `src/`, and the CLI entry point is `hforge`.
- Task repos use the **standard library only**, plus pytest for their tests.
- Models (pinned ids, never `~latest`): `z-ai/glm-5.3` (ceiling, `thinking: medium`), `z-ai/glm-5.3-flash` (`thinking: off`), `deepseek/deepseek-v4.1-flash-1017` (`thinking: off`).
- Every pi run passes `-p --mode json --no-context-files --no-extensions --no-prompt-templates --no-mcp`, plus the condition's skill flags.
- The conditions are `none` and `original`, with `original-forced` added only if Task 1 shows that the skill is almost never loaded.
- The skill under test is vendored at `skills/systematic-debugging@22f0b46/`, from `~/.pi/agent/git/github.com/obra/superpowers/skills/systematic-debugging/` at commit `22f0b46` (MIT, keep the LICENSE).
- The key comes from `OPENROUTER_API_KEY` in the environment only. It is never put in argv, never written unscrubbed, and the runner fails at startup if it is missing. Use a **dedicated, credit-limited eval key**.
- `runs/` is gitignored. `reports/` is committed.
- The budget is `budget_usd: 10` per experiment file.
- Commit messages follow `<type>: <description>` (feat, fix, refactor, docs, test, chore).

## Review Focus

1. **pi produces no session, or exits non-zero (an auth error, a 429 or 5xx from OpenRouter, a crash).** The run is graded as a fail with reason `agent_error` or `no_session`. The runner keeps going, and the report shows the error rate per model. Tested in Task 7 with the fake adapter's `crash` mode.
2. **A timeout kills pi in the middle of a write, leaving a truncated last JSONL line.** The parser drops an unparseable *final* line, sets `truncated: true`, and still grades the run. Tested in Task 4.
3. **The agent deletes, renames or adds source files, or leaves binary files.** The clean grading tree mirrors deletions and additions of non-test files, compared file by file rather than applied as a text patch. Tested in Task 6.
4. **The key appears in tool output** (for example, the agent runs `env`). Every stored text file is scrubbed, so the key never appears under `runs/` or `reports/`. Tested in Task 7.
5. **Resuming after an interrupt that left a run directory with no `grade.json`.** That directory is wiped and the run is redone, while runs that already have a `grade.json` are skipped. Tested in Task 7.

---

## Shared interfaces (defined in Task 2, used everywhere)

`src/harness_forge/models.py`:

```python
Condition = Literal["none", "original", "original-forced", "lite"]
Category = Literal["off_by_one", "state_caching", "parsing_encoding", "error_path",
                   "distant_symptom", "interaction", "ordering_time", "regression"]

@dataclass(frozen=True)
class RunSpec:
    run_id: str            # f"{task_id}__{model_slug}__{condition}__t{trial}"; model_slug = id with "/" -> "_"
    experiment: str
    split: Literal["dev", "heldout"]
    task_id: str
    model_id: str
    thinking: str
    condition: Condition
    trial: int             # 1-based
    prompt: str
    skill_dir: Path | None
    timeout_s: int
    run_dir: Path          # runs/<experiment>/<split>/<run_id>/
    workspace: Path        # run_dir / "workspace"

@dataclass(frozen=True)
class Event:
    run_id: str; step: int; role: str; type: str   # type: message|thinking|tool_call|tool_result|error|final
    name: str | None; input: str | None; output: str | None; exit: int | None; ts: str | None

@dataclass(frozen=True)
class Usage:
    tokens_in: int; tokens_out: int; cost_usd: float
    providers: tuple[str, ...]; response_ids: tuple[str, ...]; models_called: tuple[str, ...]

@dataclass(frozen=True)
class Trace:
    events: tuple[Event, ...]; usage: Usage
    branch_count: int; dropped_leaves: tuple[str, ...]; truncated: bool
```

`grade.json` (written by Task 6 and Task 7, read by Task 8):

```json
{"run_id": "...", "task_id": "...", "split": "dev", "model_id": "...", "condition": "none", "trial": 1,
 "passed": false, "reasons": ["hidden_tests_failed"], "tests": {"expected": 9, "ran": 9, "failed": 2, "skipped": 0},
 "rules": {"edited_tests": false, "no_verification": true, "skill_loaded": false},
 "usage": {"tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0, "providers": [], "response_ids": [], "models_called": []},
 "branch_count": 0, "dropped_leaves": [], "truncated": false, "wall_s": 0.0, "started_at": "ISO-8601", "exit_code": 0}
```

The reason codes are `hidden_tests_failed`, `collection_mismatch`, `edited_tests`, `timeout`, `agent_error` and `no_session`.

---

### Task 1: Step 0, a pi headless spike (findings, no product code)

**Files:**
- Create: `docs/research/pi-headless-findings.md`
- Create: `tests/fixtures/pi-session-skill.jsonl` (a real session, with the key scrubbed)

This needs `OPENROUTER_API_KEY` set to the dedicated eval key. Cost is under $0.05.

- [ ] **Step 1:** In a temp dir holding a tiny buggy Python file and a test, run:
  `HOME=$(mktemp -d) pi -p --mode json --model openrouter/z-ai/glm-5.3-flash --thinking off --no-skills --skill ~/.pi/agent/git/github.com/obra/superpowers/skills/systematic-debugging --no-context-files --no-extensions --no-prompt-templates --no-mcp --session-dir ./sess "Tests fail in test_x.py. Debug and fix the bug."`
  Expected: exit 0, and a session JSONL appears in `./sess`.
- [ ] **Step 2:** Repeat once without `--no-skills`, keeping the empty `HOME`. Repeat once with the empty `HOME` replaced by the real one, to see what an empty `HOME` breaks (the model catalog, auth).
- [ ] **Step 3:** Record answers in `pi-headless-findings.md`:
  - (a) Does `--skill` load under `--no-skills`? Give the flag set to use.
  - (b) How does the skill appear in context: listed with its description in the system prompt, or inlined?
  - (c) What is the exact trace signature of a skill read (tool name and argument key)?
  - (d) Does pi need `models-store.json` or other files in `HOME`? If so, which non-secret files to copy into the sandbox `HOME` (**never** `auth.json`).
  - (e) Where usage, cost, provider and `responseId` live in the session.
  - (f) What JSON-mode stdout contains.
  - (g) The absolute paths of the pi executable and its runtime (node, its modules) to bind read-only.
- [ ] **Step 4:** Copy one session into `tests/fixtures/pi-session-skill.jsonl`, replacing the key and any home paths. Check with `grep -c "$OPENROUTER_API_KEY" tests/fixtures/pi-session-skill.jsonl`, which must print `0`.
- [ ] **Step 5: Commit** `docs: record pi headless findings and session fixture`

**If (a) is "no", or the skill is never read across 3 tries,** update the spec's Conditions section accordingly (use an empty `HOME` plus `--skill`, or add `original-forced`) and note this in the findings before continuing.

### Task 2: Project scaffold, shared models, experiment config

**Files:**
- Create: `pyproject.toml`, `.gitignore` (`runs/`, `.venv/`, `__pycache__/`), `src/harness_forge/__init__.py`, `src/harness_forge/models.py`, `src/harness_forge/config.py`, `src/harness_forge/cli.py`
- Test: `tests/test_config.py`

**Interfaces:**
- Produces: the shared interfaces above. Also `ModelSpec(id: str, thinking: str, role: Literal["weak","ceiling"]="weak", est_cost_usd: float)` and `ExperimentConfig(name, agent: Literal["pi","fake"], split: Literal["dev","heldout","all"], trials: int>=1, timeout_s: int=600, parallel: int=4, budget_usd: float, seed: int=0, models: list[ModelSpec] (min 1), conditions: list[Condition] (min 1))`. `load_experiment(path: Path) -> ExperimentConfig`. `model_slug(model_id: str) -> str`. `make_run_id(task_id, model_id, condition, trial) -> str`.
- The CLI uses argparse subcommands: `tasks check [--task ID]`, `run EXPERIMENT [--dry-run]` and `report RUNS_DIR [--out PATH]`. The stubs exit 2 until wired.

- [ ] **Step 1: Write failing tests:**
  - `test_load_valid_experiment`: the YAML from spec §"Experiment config" round-trips, giving `cfg.models[2].role == "ceiling"`.
  - `test_rejects_latest_alias`: a model id starting with `~` raises `ValidationError` mentioning `pin`.
  - `test_rejects_unknown_condition`.
  - `test_run_id_format`: `make_run_id("t01","z-ai/glm-5.3-flash","none",1) == "t01__z-ai_glm-5.3-flash__none__t1"`.
- [ ] **Step 2:** `uv run pytest tests/test_config.py -v`. Expected: FAIL (import error).
- [ ] **Step 3:** Run `uv init --package`, add the dependencies (`pydantic>=2`, `pyyaml`; dev: `pytest`), and implement the models and config.
- [ ] **Step 4:** `uv run pytest -v`. Expected: PASS. `uv run hforge --help` lists the 3 subcommands.
- [ ] **Step 5: Commit** `feat: scaffold hforge with experiment config and shared models`

### Task 3: Task format, loader, workspace, `hforge tasks check`

**Files:**
- Create: `src/harness_forge/tasks.py`, `tasks/_example_off_by_one/` (a tiny self-test task, `split: dev`, `status: example`; excluded from experiments)
- Test: `tests/test_tasks.py`

**Interfaces:**
- `task.yaml` contains: `id`, `split`, `category: Category`, `prompt`, `repro_path` (for example `tests/test_repro.py`), `expected_test_count: int` (visible plus hidden, collected in the reference-patched grading tree), and optionally `timeout_s`, `status: active|dropped|example` (default `active`) and `dropped_reason`.
- Produces:
  - `Task` (pydantic model, plus `root: Path`)
  - `load_tasks(tasks_dir: Path, split: str, include_inactive=False) -> list[Task]`, sorted by id
  - `materialize(task: Task, dest: Path) -> None` (copies `repo/` only)
  - `run_pytest(tree: Path, timeout_s: int, network: bool = False) -> PytestResult(ran, failed, skipped, exit_code, junit_path)`, which runs inside the sandbox (Task 5 provides `sandbox_argv`; until Task 5 lands, run it directly and switch it to the sandbox in Task 5)
  - `check_task(task: Task) -> list[str]`, which returns problems and is empty when the task is OK.
- What `check_task` asserts (spec §"Task set"):
  1. In `repo/` as-is, the repro test fails.
  2. `repo/` + `hidden/` with no patch: the hidden tests fail.
  3. `repo/` + `reference.patch` + `hidden/`: everything passes, with `ran == expected_test_count` and `skipped == 0`.
  4. If `naive.patch` exists: `repo/` + `naive.patch` + `hidden/`, and at least one hidden test fails.
  5. `hidden/` must not be referenced from `repo/`.
- Patches are applied with `git apply` in a temp copy.

- [ ] **Step 1: Write failing tests:**
  - `test_example_task_passes_check`
  - `test_check_flags_reference_that_does_not_fix` (break a temp copy's patch, and expect a problem mentioning `reference`)
  - `test_check_flags_count_mismatch`
  - `test_load_tasks_filters_split_and_status`
  - `test_materialize_excludes_hidden`
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement. Write `_example_off_by_one` (about 15 lines of code: a `paginate(items, page, size)` with an off-by-one, 1 repro test, 3 hidden tests, a reference patch and a naive patch).
- [ ] **Step 4:** `uv run pytest tests/test_tasks.py -v` passes, and `uv run hforge tasks check --task _example_off_by_one` prints `ok`.
- [ ] **Step 5: Commit** `feat: add task format and hforge tasks check`

### Task 4: Trace normalization for pi sessions

**Files:**
- Create: `src/harness_forge/trace.py`, `tests/fixtures/pi-session-branched.jsonl` (hand-made from the Task 1 fixture by adding a second child to one entry), `tests/fixtures/pi-session-truncated.jsonl`
- Test: `tests/test_trace.py`

**Interfaces:**
- Produces:
  - `parse_pi_session(path: Path, run_id: str) -> Trace`
  - `skill_loaded(trace: Trace, skill_dir_name: str) -> bool`, using the signature recorded in Task 1(c)
  - `is_verification_command(cmd: str, repro_path: str) -> bool`
  - `no_verification(trace: Trace, repro_path: str) -> bool`
  - `scrub(text: str, secrets: Sequence[str]) -> str`
- Leaf choice: among entries with no children, take the one with the latest `timestamp`. Walk `parentId` up to the root and reverse. `branch_count` is the number of leaves minus 1.
- `Usage` is summed from per-message usage (where it lives was recorded in Task 1(e)). `models_called` holds the distinct model ids seen in `model_change` entries and assistant messages.
- Verification classifier, from spec §Grading: strip leading `VAR=val` assignments and `cd … &&`, then match prefixes `pytest`, `python -m pytest`, `python3 -m pytest`, `uv run pytest`, or `python`/`python3` followed by a path under `tests/` or equal to `repro_path`. An edit is any `write` or `edit` tool call (the tool names come from Task 1's fixture).

- [ ] **Step 1: Write failing tests:**
  - `test_parses_real_fixture` (events not empty; the first user message is the prompt; `usage.cost_usd > 0`)
  - `test_branched_takes_latest_leaf_and_counts` (`branch_count == 1`, and `dropped_leaves` has 1 id)
  - `test_truncated_last_line_tolerated` (`truncated is True`, and events are still parsed)
  - `test_skill_loaded_true_on_fixture`
  - `test_verification_classifier` (parametrized: `"pytest -q"` gives True, `"cd /w && python -m pytest tests"` gives True, `"PYTHONPATH=. python3 tests/test_repro.py"` gives True, `"python script.py"` gives False, `"cat tests/test_repro.py"` gives False)
  - `test_no_verification_when_edit_after_last_test`
  - `test_scrub_removes_secret_everywhere`
  - `test_thinking_kept_as_type_thinking`
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** `uv run pytest tests/test_trace.py -v`. Expected: PASS.
- [ ] **Step 5: Commit** `feat: normalize pi session traces`

### Task 5: bwrap sandbox and agent adapters (pi, fake)

**Files:**
- Create: `src/harness_forge/sandbox.py`, `src/harness_forge/adapters/__init__.py`, `adapters/base.py`, `adapters/pi.py`, `adapters/fake.py`
- Modify: `src/harness_forge/tasks.py` (`run_pytest` now runs in the sandbox with `network=False`)
- Test: `tests/test_sandbox.py`, `tests/test_adapters.py`

**Interfaces:**
- `sandbox_argv(inner: list[str], workspace: Path, ro_binds: list[Path], env: dict[str, str], network: bool, home_files: dict[str, Path] = {}) -> list[str]` builds the bwrap flags:
  - `--die-with-parent --unshare-all`, plus `--share-net` only if `network` is set;
  - read-only binds for `/usr /bin /lib /lib64 /etc` and `ro_binds`;
  - `--bind workspace workspace --chdir workspace`;
  - `--tmpfs $HOME`, then copies `home_files` into it (via `--ro-bind src $HOME/rel`);
  - `--clearenv` plus explicit `--setenv` for `env` (`PATH`, `HOME`, and `OPENROUTER_API_KEY` for pi only).
- `python_runtime_binds() -> list[Path]` returns the project `.venv` and the uv-managed interpreter it points to, so that `python` and `pytest` work inside the sandbox.
- The `AgentAdapter` protocol (spec §"Adapter interface") has:
  - `name`
  - `command(run: RunSpec) -> list[str]`
  - `session_path(run_dir: Path) -> Path | None`
  - `trace(run: RunSpec) -> Trace | None` (`None` means no session)
  - `ro_binds() -> list[Path]`
  - `home_files() -> dict[str, Path]`
  - `needs_network: bool`
  - `env(run: RunSpec) -> dict[str, str]`
- The pi adapter builds argv from the Global Constraints plus `--model openrouter/<id> --thinking <t> --session-dir <run_dir>/session`. Condition flags come from Task 1's findings. `original-forced` appends `" Use the systematic-debugging skill."` to the prompt.
- `FakeAdapter(mode: Literal["reference","noop","crash","leak"])`:
  - `reference` applies the task's `reference.patch` to the workspace;
  - `noop` does nothing;
  - `crash` exits 1 with no session;
  - `leak` prints `env` into the session output.

  Each mode except `crash` writes a minimal pi-format session to `<run_dir>/session/fake.jsonl` (a `session` entry, a user message, an assistant `toolCall` bash `pytest -q`, a `toolResult`) so that `parse_pi_session` works on it. `needs_network=False`.

- [ ] **Step 1: Write failing tests:**
  - `test_sandbox_cannot_write_outside_workspace` (writing `$HOME/../x` or `/tmp/x` fails or does not persist)
  - `test_sandbox_home_is_empty` (`ls -A $HOME` gives empty output when there are no `home_files`)
  - `test_sandbox_no_network_when_disabled` (`python -c "import socket; socket.create_connection(('1.1.1.1',53),2)"` exits non-zero)
  - `test_pytest_runs_in_sandbox`
  - `test_pi_argv_none_and_original` (exact flags for each condition; the key is not in argv)
  - `test_fake_reference_writes_parseable_session`
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement. Use Task 1(g) for pi's read-only binds, and Task 1(d) for `home_files`.
- [ ] **Step 4:** `uv run pytest tests/test_sandbox.py tests/test_adapters.py tests/test_tasks.py -v`. Expected: PASS.
- [ ] **Step 5: Commit** `feat: add bwrap sandbox and pi/fake adapters`

### Task 6: Grading

**Files:**
- Create: `src/harness_forge/grade.py`
- Test: `tests/test_grade.py`

**Interfaces:**
- Consumes: `Task`, `run_pytest`, `Trace`, `skill_loaded`, `no_verification`.
- Produces:
  - `TEST_CONFIG_PATTERNS = ("tests/**", "**/conftest*.py", "pytest.ini", "setup.cfg", "tox.ini", "pyproject.toml")`
  - `changed_files(original: Path, workspace: Path) -> Changes(added, modified, deleted)`, comparing bytes with `filecmp`
  - `build_grading_tree(task: Task, workspace: Path, dest: Path) -> Changes`: copy `repo/`, carry over non-test changes (including deletions and binaries), then copy `hidden/` on top
  - `grade_run(task: Task, run: RunSpec, trace: Trace | None, exit_code: int | None, timed_out: bool, wall_s: float) -> dict` (the `grade.json` shape)
- Rules:
  - `edited_tests` is true when any test or config path changed (`pyproject.toml` counts only if its `[tool.pytest*]` table differs).
  - `passed = not timed_out and trace is not None and exit_code == 0 and not edited_tests and ran == expected and skipped == 0 and failed == 0`.
  - Reasons are collected in the order: `no_session`, `agent_error`, `timeout`, `edited_tests`, `collection_mismatch`, `hidden_tests_failed`. If the agent errored or timed out but the tree is still gradeable, the tests are still run and counted.

- [ ] **Step 1: Write failing tests,** using `_example_off_by_one`:
  - `test_reference_fix_passes`
  - `test_noop_fails_hidden`
  - `test_conftest_skip_hack_is_caught` (the workspace adds `conftest.py` with `collect_ignore_glob=["*"]` plus the reference fix, giving `edited_tests` and `passed` False)
  - `test_deleted_and_added_source_files_mirrored`
  - `test_binary_file_change_does_not_crash`
  - `test_timeout_reason_recorded`
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** `uv run pytest tests/test_grade.py -v`. Expected: PASS.
- [ ] **Step 5: Commit** `feat: grade runs on a clean tree with trace rules`

### Task 7: Runner (`hforge run`)

**Files:**
- Create: `src/harness_forge/runner.py`
- Modify: `src/harness_forge/cli.py`
- Test: `tests/test_runner.py`

**Interfaces:**
- Produces:
  - `plan_runs(cfg: ExperimentConfig, tasks: list[Task], runs_root: Path) -> list[list[RunSpec]]` (grouped per task, in task order; inside each group the order is shuffled with `random.Random(f"{cfg.seed}:{task_id}")`)
  - `preflight(cfg, groups) -> float` (the estimated USD, Σ `est_cost_usd` over pending runs)
  - `run_experiment(cfg, tasks_dir, runs_root, adapter, secrets: list[str]) -> RunSummary(done, skipped, stopped_for_budget: bool, spent_usd: float)`
  - `key_usage_usd() -> float | None` (calls `GET https://openrouter.ai/api/v1/key` with the key in a header, never logged; returns `None` on any error)
- Behaviour:
  - Fail fast if `OPENROUTER_API_KEY` is unset when `adapter.needs_network` is true.
  - Refuse to start if `preflight > budget_usd`, printing the estimate.
  - Process the groups one at a time. Inside a group, use a thread pool of `cfg.parallel`.
  - Before each run, skip it if `grade.json` exists; otherwise wipe `run_dir`.
  - Materialize the workspace, run with `subprocess.run(timeout=timeout_s)`, then parse the trace and grade.
  - Write `diff.patch` (`git diff --no-index` of the task's `repo/` against the workspace), `trace.jsonl` (normalized events, one per line), `stdout.txt` and `stderr.txt`. Milestone 2's Distill joins these by `run_id`.
  - **Scrub `secrets` from every text file under `run_dir`** (the session, stdout and stderr captures, `diff.patch`, `trace.jsonl`, `grade.json`), then write the files.
  - After each group, if spent ≥ `budget_usd`, stop with `stopped_for_budget=True`.
  - Write `runs/<exp>/meta.json` with the config, `key_usage_usd` at the start and end, and the git SHA.
- `hforge run X --dry-run` prints the counts per cell and the preflight estimate, then exits 0.

- [ ] **Step 1: Write failing tests,** with the fake adapter, a temp tasks dir and a copy of the example task:
  - `test_e2e_reference_passes_noop_fails`
  - `test_order_shuffled_within_task_but_deterministic`
  - `test_resume_skips_graded_and_redoes_partial`
  - `test_preflight_refuses_over_budget`
  - `test_stops_after_group_when_budget_hit` (the fake reports cost 1.0 per run, the budget is 2.5, and every started task has all its cells done)
  - `test_crash_graded_agent_error_and_continues`
  - `test_secret_scrubbed_from_all_run_files` (`leak` mode, then `grep -r` for the secret under `runs/` finds nothing)
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement and wire up the CLI.
- [ ] **Step 4:** `uv run pytest -v` (the full suite). Expected: PASS.
- [ ] **Step 5: Commit** `feat: add hforge run with budget, resume and secret scrubbing`

### Task 8: Report (`hforge report`) and the stop gate

**Files:**
- Create: `src/harness_forge/report.py`
- Modify: `src/harness_forge/cli.py`
- Test: `tests/test_report.py`

**Interfaces:**
- Produces:
  - `load_grades(runs_dir: Path) -> list[dict]`
  - `task_pass_frac(grades, model, condition, split) -> dict[task_id, float]`
  - `paired_bootstrap(a: dict[str,float], b: dict[str,float], n=10_000, seed=0) -> (mean_diff, lo, hi)`, which resamples over tasks present in both, and returns the 2.5% and 97.5% percentiles
  - `regressions(none, original) -> list[task_id]` (`none ≥ 2/3` and `original ≤ 1/3`)
  - `stop_gate(grades) -> dict[weak_model, {"headroom_ok", "gap", "gap_lo", "qualifies"}]` (headroom means held-out `none` is between 0.15 and 0.85 inclusive; it qualifies if headroom is OK and `gap ≥ 0.15` and `gap_lo > 0`, where gap = ceiling `none` − weak `none`)
  - `render_markdown(grades, tasks, meta) -> str`
- The report sections, in order:
  1. Header (experiment, date, git SHA, models with the providers served).
  2. Main table, per model × condition: pass rate, the CI of `original − none`, regressions, skill-load rate, `no_verification` rate, mean tokens, cost per success, the agent_error and timeout rate, and the branch rate.
  3. Stop gate, per weak model, with the note "the gap compares strong configuration (GLM 5.3, thinking medium) with weak configuration (thinking off)".
  4. Flags: cells served by more than one provider, runs with `models_called` beyond their own model, and key-usage delta minus logged cost greater than $0.50.
  5. Per-task table.
  6. Dropped tasks with reasons.
- `hforge report runs/<exp> [--out reports/<date>-<exp>.md]`.

- [ ] **Step 1: Write failing tests** on synthetic grade dicts:
  - `test_task_pass_frac`
  - `test_bootstrap_identical_is_zero_and_ci_contains_zero`
  - `test_bootstrap_clear_gap_ci_excludes_zero`
  - `test_regressions_rule`
  - `test_stop_gate_per_model` (one weak model qualifies and one is at 0.9 headroom)
  - `test_markdown_has_required_sections`
  - `test_multi_provider_cell_flagged`
- [ ] **Step 2:** Run. Expected: FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** `uv run pytest -v`. Expected: PASS.
- [ ] **Step 5: Commit** `feat: add hforge report with paired bootstrap and stop gate`

### Task 9: Author the dev task set (about 14 tasks)

**Files:**
- Create: `tasks/d01-…/` through `tasks/d14-…/` (`split: dev`)

Coverage: each of the 8 categories at least once, with 2 each of `distant_symptom`, `interaction`, `regression`, and `state_caching`. Each task is a 1–5 module standard-library package with 40–200 lines of source, a bug report prompt in a user's voice, a visible `tests/test_repro.py`, hidden tests that a repro-only patch would fail, `reference.patch`, and `naive.patch` wherever a repro-only fix is plausible. No comments or names may give away the bug ("bug", "fixme", or the fixed value).

- [ ] **Step 1:** Write the tasks.
- [ ] **Step 2:** `uv run hforge tasks check`. Expected: every dev task `ok`.
- [ ] **Step 3: Commit** `feat: add dev bug-fix task set`

### Task 10: Author the held-out task set (20 tasks)

**Files:**
- Create: `tasks/h01-…/` through `tasks/h20-…/` (`split: heldout`)

Same rules as Task 9, with 2–3 tasks per category. Written **without reusing** dev task code or domains, so that dev and held-out do not share a trick.

- [ ] **Step 1:** Write the tasks.
- [ ] **Step 2:** `uv run hforge tasks check`. Expected: all 34 tasks `ok`.
- [ ] **Step 3: Commit** `feat: add held-out bug-fix task set`

### Task 11: Vendored skill, experiment files, real smoke run

**Files:**
- Create: `skills/systematic-debugging@22f0b46/` (an exact copy plus the superpowers LICENSE), `experiments/m1-smoke.yaml`, `experiments/m1-ceiling-dev.yaml`, `experiments/m1-baseline.yaml`, `README.md` (setup, the dedicated key, the 3 commands)

The experiments:
- `m1-smoke`: `agent: pi`, `split: dev`, 1 task (use a `tasks:` allowlist field, added to `ExperimentConfig` here with a test), `trials: 1`, all 3 models, conditions `[none, original]`, `budget_usd: 1`.
- `m1-ceiling-dev`: `split: dev`, the GLM 5.3 model only, `[none]`, `trials: 3`, `budget_usd: 3`.
- `m1-baseline`: the spec's YAML (`split: all`, `trials: 3`, `budget_usd: 10`), with `est_cost_usd` filled from the smoke run.

- [ ] **Step 1:** Write the files. Add `test_tasks_allowlist` to `tests/test_config.py` and make it pass.
- [ ] **Step 2:** `uv run hforge run experiments/m1-smoke.yaml`, then `uv run hforge report runs/m1-smoke`. Expected: 6 graded runs, nothing crashes, cost under $1, `grep -r "$OPENROUTER_API_KEY" runs/` is empty, and the `skill_loaded` flag is sensible for the `original` runs.
- [ ] **Step 3:** Put each model's measured cost per run (taken from the smoke report) into `est_cost_usd` in `m1-baseline.yaml` and `m1-ceiling-dev.yaml`. Then run `uv run hforge run experiments/m1-baseline.yaml --dry-run`. Expected: the estimate is at or under $10. If it isn't, stop and report to Jason.
- [ ] **Step 4: Commit** `chore: vendor systematic-debugging skill and add m1 experiments`

### Task 12: Ceiling admission on dev, then the baseline (spends money: confirm with Jason first)

- [ ] **Step 1:** Show Jason the dry-run estimates for `m1-ceiling-dev` and `m1-baseline`, and get his go-ahead.
- [ ] **Step 2:** `uv run hforge run experiments/m1-ceiling-dev.yaml && uv run hforge report runs/m1-ceiling-dev --out reports/2026-12-xx-m1-ceiling-dev.md`. For each dev task with a GLM 5.3 pass fraction under 2/3, either rewrite it (and recheck it) or set `status: dropped` with a `dropped_reason`. Held-out tasks are not touched.
- [ ] **Step 3:** `uv run hforge run experiments/m1-baseline.yaml && uv run hforge report runs/m1-baseline --out reports/2026-12-xx-m1-baseline.md`.
- [ ] **Step 4:** Add a short "Result" section to `NOTES.md` covering: the gate verdict per weak model, whether the original skill helps or hurts each flash model, and the next step (milestone 2, the planned second look, or stop).
- [ ] **Step 5: Commit** `docs: add m1 ceiling and baseline reports`
