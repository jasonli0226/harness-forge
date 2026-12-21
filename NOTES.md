# Harness Forge: review notes

Review of `docs/research/harness-forge-design.md` (exported from the Grok/Cursor canvas page), checked against the local machine on 2026-12-07.

## The idea in one paragraph

A pi skill in which a strong model watches its own work (live mode) or reads past session logs (offline mode), then writes a lean, verified "lite" skill folder for a named smaller model. Nothing ships until a paired evaluation shows that the small model passes more held-out tasks with the harness than without it, with no regressions and a known cost. The pipeline is Capture → Distill → Verify → Package. The strong model is the only author, and small models only produce traces.

## What is strong about the design

- **It rests on the right premise.** The design does not assume that a strong-model skill helps a weak model. It cites evidence that such a skill can hurt one (for example, gpt-5.4-mini dropping from 48.0 to 39.5), so verification is the core of the design and not an afterthought.
- **Evidence before prose.** Every lesson must trace to a failure, a correction or a verified success, and provenance stays in `harness/provenance.jsonl`.
- **Code before words.** The artifact taxonomy prefers validators and scripts to prose. This is the cheapest way to make a small model reliable.
- **Small by default.** It sets a hard token budget (about 800 tokens for SKILL.md and at most 3 modules), backed by the SkillsBench length ablation, where "comprehensive" skills gave only +0.7 pp.
- **Auditable output.** The manifest records the target executor, eval results and a review date, which also enables staleness checks later.
- **A clear kill switch.** "If the lift does not appear in phases 0–1, stop."

## Concerns and gaps

1. **Offline mode has almost no fuel today.** `~/.pi/agent/sessions/` holds 70 sessions. **None** come from `pi-seedata`, and at most a couple come from `pi-slides-skill`. Most come from `jas` (29). The design's Phase 1 is called the "offline MVP", but for the pilot skill there are no logs to distill. The traces will have to be *generated* by running the strong model and the small model on the task set. In practice, the first thing to build is the **task set and the paired-eval runner**, not the log adapter.
2. **The pi log format is now known (this closes an open question).** Each session is JSONL with the entry types `session` (version, cwd), `model_change` (provider, modelId), `thinking_level_change` and `message`. Messages have the roles `user`, `assistant`, `toolResult` and `system`. Assistant content blocks are `thinking`, `text` and `toolCall`. Entries link through `id`/`parentId`, so **sessions are trees, not linear transcripts**: the adapter must pick a branch (probably the leaf path) when it linearizes. Thinking blocks are present, which is useful for contrast but has to be redacted.
3. **Eval cost is large.** One eval round is 20 held-out tasks × 3 trials × 4 conditions (no harness, existing skill, new harness, strong ceiling) = **240 runs**. Per-artifact ablation adds 60 more runs per artifact, and every Distill→Verify loop repeats it. We need a per-harness budget before Phase 1, and a cheap small model makes this much easier.
4. **The gate is statistically ambitious.** The gate asks for "+10 points with a CI that excludes zero" on 20 tasks × 3 trials. Because trials within a task are correlated, there are only about 20 effectively independent units. A paired bootstrap at the task level will be wide, so a real +10 could fail the gate. Options: 30–40 held-out tasks, or report the CI and gate on the point estimate for the pilot.
5. **The 2026 citations are unverified.** The design's author says they read them only for method and did not reproduce them, and I have not checked them either. Treat the figures as motivation, not as expected gains.
6. **Live mode depends on self-report.** The design already mitigates this by cross-checking the journal against tool calls. It is also deferred to Phase 3, which is correct.
7. **The name differs.** The design leans toward repo `pi-harness-skill`, but this folder is `pi-harness-forge`. The skill name `harness-forge` works either way.

## Answers found locally to the design's open questions

| Question | Finding |
|---|---|
| Where do pi logs live, and what shape are they? | `~/.pi/agent/sessions/<cwd-slug>/<timestamp>_<uuid>.jsonl`. The shape is described in concern 2 above. pi version 1.6.0. |
| Is pi-seedata a good pilot? | Yes, on verifiability. It has `schemas/dataset-spec.json`, a validate step and a pytest suite, and SKILL.md is 102 lines. But it has zero logged pi sessions, so all traces must be generated. |
| Is pi-slides-skill a good second pilot? | It is still second. Visual outputs are harder to judge, and it has very few logs. |

## Model choice (proposed 2026-12-07)

pi already routes through OpenRouter (`defaultProvider: openrouter`, `defaultModel: z-ai/glm-5.3`), so one API key covers every model below. Prices are OpenRouter list prices in USD per million tokens (input/output), fetched on 2026-12-07.

| Role | Model id | Price in / out |
|---|---|---|
| Strong author and ceiling | `z-ai/glm-5.3` | 0.07 / 1.40 |
| Weak executor A | `z-ai/glm-5.3-flash` | 0.036 / 0.08 |
| Weak executor B | `deepseek/deepseek-v4.1-flash-1017` | 0.02 / 0.20 |

- Pin dated or versioned ids in the manifest, never the `~...-latest` aliases, because an alias can change under a harness and silently invalidate its eval.
- "DeepSeek" must mean the **flash** tier. `deepseek-v4-pro` is a strong model, not a weak one.
- Using two weak executors from different families tests whether one harness transfers or whether each executor needs its own.
- The main risk is that modern flash models are good enough that the seedata baseline is already near 100%. Phase 0 measures this before anything else is built.
- A rough cost guess (my assumption: about 100k input and 10k output tokens per agent run, without caching) is about $0.005 per flash run and $0.02 per GLM 5.3 run. One full eval round is then a few dollars. Measure the real per-run tokens in Phase 0.

## Still open (needs Jason)

- Kimi (`moonshotai/kimi-k3.1-pro`, 0.25 / 8.10) was dropped on cost. GLM 5.3 is both author and ceiling. If GLM 5.3 turns out too weak as an author, `z-ai/glm-5.4` (1.40 / 4.40) is the upgrade path.
- Set a dollar budget per harness.
- How will the runner drive pi headlessly for batch evals (non-interactive mode, a container or temp workdir per run)?
- Is a sibling `seedata-lite` skill acceptable? (The design recommends it, and so do I.)
- Should the jas-agent Go harness load these skills? (The design suggests deferring this.)

## Similar work on the market (checked 2026-12-07)

No mature product covers the whole loop (a strong author, a *named* weak executor, a contrast of traces, a paired-eval gate, a sibling lite skill). The pieces exist separately:

| Project | What it does | Gap compared with Harness Forge |
|---|---|---|
| [agent-skill-eval](https://pypi.org/project/agent-skill-eval/) (MIT, v0.14.0, Nov 2026) | Runs real agent CLIs with and without a skill. Grades with state-diff checks plus an LLM rubric. Reports pass^k, tokens and cost. | Evaluation only. Supports Claude Code, Codex and OpenCode, but not pi or jas. **Candidate to reuse or extend for Verify.** |
| [skill-eval](https://github.com/ethanchen-ai/skill-eval) (MIT, 1 star) | Off-vs-on A/B tests across models, including "can a smaller model replace a larger one". | Evaluation only, and explicitly never edits skills. |
| [SkillOpt](https://github.com/david-spies/SkillOpt) (MIT, 0 stars) | An optimizer model rewrites `## Instructions` against a golden set, with a train/holdout split and a reject-if-no-gain rule. | No traces, no executor-specific lite skill, prose only (no scripts or validators). |
| [optimize-skill](https://github.com/kais-radwan/optimize-skill) (no license, 3 commits) | Mines Claude Code and Codex history and compiles deterministic steps into TypeScript helpers, keeping the frontier model only where it is needed. | Closest in spirit ("code before words"), but very early and with no pi support. |
| skill-optimizer repos (several) | Shrink SKILL.md to cut tokens. | Compression only, with no lift measurement for a weak model. |
| Research: [Trace2Skill](https://arxiv.org/pdf/2603.25158), [SKILL-DISCO](https://arxiv.org/pdf/2606.26669v1), [Learning by Doing](https://arxiv.org/pdf/2611.01386), [ClawTrace](https://arxiv.org/html/2604.23853), [SkillGenBench](https://arxiv.org/pdf/2605.18693) | Methods that turn traces into skills, some showing transfer to smaller models. | Papers, not tools for pi or jas. |

**What sets Harness Forge apart:** it is built for one named weak executor, it contrasts strong and weak traces, it ships scripts and validators rather than prose, and it supports pi and jas natively.

**On portability:** pi skills already follow the [Agent Skills open standard](https://agentskills.io/) (now under the Linux Foundation's AAIF, with 70+ adopting agents). So a *produced* harness folder is portable by default. The part that is specific to each agent is the **eval runner**, which must drive each agent headlessly. Design it as one adapter per agent (pi first, then jas, then optionally Claude Code and Codex).

## Verdict

**Worth starting, with the plan reordered.** The core bet ("does a strong-model-written lite skill measurably lift a small model on pi-seedata?") is cheap to test and has a clear stop condition. The proposed first milestone:

1. **Phase 0:** build the seedata task set (about 25–40 tasks, each with a deterministic verifier built on seedata's validate step and schema) and a paired-eval runner that drives pi headlessly and records traces in pi's native JSONL.
2. Measure the baselines: small model with no skill, small model with the existing skill, and the strong model as the ceiling. **Stop here if the small model's baseline is already near 100% or near 0%.**
3. **Phase 1:** a pi-native adapter (branch linearization, redaction), Distill with the four-failure-mode checklist, and a packager. Generic JSONL support comes later.

The eval runner is the reusable core. Every later phase and pilot depends on it.

## Result (milestone 1, v2 re-run, 2026-12-22)

Reports: `reports/2026-12-10-m1-ceiling-dev.md` (v2 ceiling) and `reports/2026-12-22-m1-baseline-v2.md` (v2 baseline). The baseline ran 612 runs (34 tasks × 3 trials × 3 models × 2 conditions), and all 612 were graded. The v1 numbers (`reports/2026-12-10-m1-baseline.md`) are superseded: they were graded with the `edited_tests` artifact that commit 68c21c9 fixed.

- **Ceiling admission (dev).** GLM 5.3 passed 42/42 dev runs. No dev task was below the 2/3 bar, so none were dropped or rewritten.
- **Stop gate (held-out, condition `none`, 20 paired tasks): neither weak model qualifies.**
  - glm-5.3-flash: 88.3% against a ceiling of 93.3%, above the 85% headroom limit. Gap +5.0 pts, CI lower bound −3.3 pts.
  - deepseek-v4.1-flash: 95.0% against 93.3%, with no headroom. Gap −1.7 pts, CI lower bound −6.7 pts.
  - The verdict is the same as v1: the flash models are about as good as the ceiling on this task set, so there is no gap for a harness to close.
- **Original skill, original − none (held-out):**
  - glm-5.3-flash: −5.0 pts [−15.0, +3.3], 1 regression.
  - deepseek-v4.1-flash: −3.3 pts [−8.3, +0.0], 0 regressions.
  - glm-5.3: −1.7 pts [−6.7, +3.3], 1 regression.
  - Every CI includes zero, so on held-out the skill neither measurably helps nor hurts any model.
  - On dev, all three models are at 85.7–100% with or without the skill, and every CI includes zero.
- **skill_loaded rate in `original` runs (all splits):**
  - glm-5.3-flash: 0/102 (0.0%).
  - deepseek-v4.1-flash: 2/102 (2.0%).
  - glm-5.3: 18/102 (17.6%).
  - The weak models still almost never load the skill, so `original` mostly measured "skill available but unused". Separating the skill's effect from the model ignoring it needs the `original-forced` arm (R9), which the report now supports (#2).
- **Errors.** agent_error+timeout was 0.0% in every cell. Failures by reason, all splits and conditions:
  - glm-5.3-flash: 26 hidden_tests_failed.
  - deepseek: 8 hidden_tests_failed.
  - glm-5.3: 9 hidden_tests_failed, 1 edited_tests.
  - `edited_tests` fell from 23 runs in v1 to 1, which confirms that the v1 count was mostly the grading artifact.
- **Run incident.** The baseline was paused at 88/612 on 2026-12-09 and resumed on 2026-12-22. During the resume, a leaked OpenRouter key was found on the bwrap command line (fixed in #4) and rotated while the runner was still going. 62 dev runs (d08–d11) got 401 responses. pi exits 0 in that case, so they were graded as `hidden_tests_failed`. They were moved to `runs/m1-baseline-quarantine-401/` and re-run on the new key, and the grader now reports such runs as `agent_error` (#5). Held-out runs were not affected, so the gate verdict does not depend on this.
- **Spend.** The baseline logged $1.50 in total (estimate $2.10).
- **Thinking-level deviation.** Unchanged from v1: pi does not serve off/medium for the GLM 5.3 models, so the runs pinned glm-5.3 `high`, glm-5.3-flash `low` and deepseek `off`. Jason accepted this deviation.
- **Next step: decide between the planned second look and stopping.**
  - The spec prescribes a second look when neither model qualifies: retune dev task difficulty on the dev set only, re-run the held-out baseline and evaluate the gate again.
  - The held-out ceiling (93.3%) is barely above glm-5.3-flash and below deepseek, so making tasks harder may not open a gap. If the second look also fails the gate, stop and write up the finding: on small bug-fix tasks, current flash models match GLM 5.3, and the original skill has no measurable effect.
