# Harness Forge: a strong-model skill that builds harnesses for small models

Design for a pi skill in which a strong LLM turns live work or session logs into a verified skill folder that a smaller, cheaper LLM can follow. It covers prior work, the pipeline, the output format, the evaluation loop and an MVP plan.

Exported from the [Harness Forge design](https://cursor.com/canvas/store-5944ee4d-1ef2-45c9-9014-c9bb81b9bde0/2ce48e1d-ffc5-47ae-b317-9a6dbbcfd7ee) Page.

## Contents

- [Problem and goal](#problem-and-goal)
- [Prior work and what we borrow](#prior-work-and-what-we-borrow)
- [What the evidence says about small models](#what-the-evidence-says-about-small-models)
- [Design principles](#design-principles)
- [Two modes: live and offline](#two-modes-live-and-offline)
- [Pipeline](#pipeline)
- [Harness artifact taxonomy](#harness-artifact-taxonomy)
- [Output folder format](#output-folder-format)
- [Evaluation loop and acceptance metrics](#evaluation-loop-and-acceptance-metrics)
- [Handling log formats](#handling-log-formats)
- [Risks](#risks)
- [Phased MVP plan](#phased-mvp-plan)
- [Open questions for Jason](#open-questions-for-jason)
- [References](#references)

> **The short version.** Recent 2026 papers support the premise but add a warning. A skill written by a strong model can leave a weak model no better off, or worse off. The fix that works in the literature is to contrast strong and weak traces, test every change by re-running the small model, and keep the result short. Harness Forge is built around those three habits.

## Problem and goal

Strong models fill gaps in a harness silently: they infer a missing step, notice a bad output and retry. Small models skip the step, miss the output problem and stop. Today Jason writes each pi skill by hand for one model. The goal is to let a strong model do that work, from evidence, for a named smaller model.

| | |
|---|---|
| **Input** | A task the strong model is doing now (live mode) or session logs and traces of past runs (offline mode). |
| **Output** | A pi-compatible skill folder: lean SKILL.md, references, scripts and validators, fixtures, and an evaluation record. |
| **Consumer** | A specific smaller or cheaper model, named in the manifest, running the same kind of task. |
| **Success** | On held-out tasks the small model passes more often with the harness than without, with no regressions and a known cost. |
| **Out of scope** | Weight training, fine-tuning and any hosted CI/CD product. The harness here means prompts, playbooks, checklists, templates, examples, scripts, validators, retries and guardrails. |

## Prior work and what we borrow

Older work shows how to store and refine experience. Newer work, mostly 2026 preprints, tests the exact strong-to-weak transfer we want. Figures are the authors' own, on their benchmarks.

### Foundations, 2023 to 2025

| Work | What it showed | What we borrow |
|---|---|---|
| Voyager (2023) | Verified, executable skills stored in a library and retrieved top-5 per task. Reached wood, stone and iron tech-tree tiers 15.3x, 8.5x and 6.4x faster than baselines; the only method to reach diamond (1 of 3 trials). | Store skills as code where possible, and admit a skill only after it has been verified. |
| Reflexion (2023) | Turns failure feedback into a verbal lesson used on the next try, with no weight updates. 91.0% pass@1 on HumanEval against 80.1% for single-sample GPT-4. | Use verifier output as the learning signal, not the model's opinion of itself. |
| ExpeL (2023) | Extracts rules from success and failure pairs and from batches of successes. Rules are added, edited, upvoted or downvoted and dropped at zero. Also retrieves similar successful trajectories as demonstrations. | Rule lifecycle with votes, and pairing a failed and a successful run for the same task. |
| Agent Workflow Memory (2024) | Induces reusable sub-routines from trajectories and replaces task-specific values with placeholders. WebArena success 35.5% against 23.5% for BrowserGym, in about two fewer steps per task. | Segment logs into sub-task workflows and abstract values into parameters. |
| DSPy MIPROv2 (2024) | Jointly optimizes instructions and few-shot demonstrations against a metric. Best overall on a seven-task Llama-3-8B benchmark, up to 13% over other optimizers. | Treat the harness as something optimized against a metric on a dev set, not written once. |
| GEPA (2025) | Reads trajectories in natural language, proposes prompt edits and keeps a Pareto set of candidates. On Qwen3 8B the six-task aggregate rose from 45.23 to 54.85, against 47.84 for MIPROv2 and 48.91 for GRPO, with up to 35x fewer rollouts than GRPO. | Reflective rewrite from traces plus a Pareto set so one task does not dominate. |
| ACE, Agentic Context Engineering (2025) | Evolves a playbook through generate, reflect and curate roles. AppWorld average 59.4% against 42.4% for plain ReAct. | Incremental curation of a playbook, rather than rewriting it from scratch each time. |
| Anthropic Agent Skills | Progressive disclosure: name and description always loaded, body loaded on trigger, references and scripts only when needed. Scripts handle deterministic work so only their output enters context. | The folder contract. It already matches pi's skill layout. |
| Anthropic context and harness posts | Treat context as a curated resource. For long tasks use an initializer, a feature list marked failing, a progress file and one feature per session. | Explicit progress state and a clean handoff for multi-session tasks. |

### Strong-to-weak transfer, 2026

| Work | What it showed | What we borrow |
|---|---|---|
| SkillsBench | 87 tasks with deterministic verifiers. Curated skills lifted average pass rate from 33.9% to 50.5% across 18 model and harness setups. Skills the agents wrote themselves before solving ended 8.1 to 11.5 points below no skill. | Paired with and without evaluation, three trials per cell, and no skills written from imagination before the task. |
| Evolving to Match Capabilities | Across 103 skill-sensitive task and skill pairs, skills lifted one strong model by 31.1 points and hurt a 4B-class model by 8.8. In 86% of weak-model failures the violated requirement was already written in the skill. A strong rewriter using a fixed meta-skill improved weak executors by 5.1 to 14.1 points; weak models rewriting their own skills ended below the original. | The four failure modes (tool execution, context management, instruction following, verification) as our rewrite checklist, and strong model as the only author. |
| Skill Transfer | Compares strong and weak traces with a graph edit distance, then runs a diagnoser and patcher loop. The original skill was worse than no skill in six of eight weak setups. Adapted skill took gpt-4.1-mini from 15.5 to 48.5 on SpreadsheetBench. | Trace divergence as the signal, a fixed task batch the strong model solves, and best iterate chosen on a held-out set. |
| SKILL-KD | Contrasts a teacher trace with a student failure, writes a patch, re-runs the student, and consolidates edits to prevent drift. Ablating the teacher, the re-run or the consolidation lowered the five-benchmark average from 66.8 to 62.1, 59.0 and 58.7. | The contrastive patch, the re-run gate and a consolidation step with edit history. |
| D-Skill | Builds one skill document offline from paired teacher and student rollouts with no further environment access. Closes 75% to 95% of the teacher-student gap at 5.7x to 8.3x lower inference cost per task. | Offline mode can work from fixed traces, and cost per task is the headline metric. |
| Context rot (Chroma) and Lost in the Middle | Performance degrades as input grows across 18 tested models, even on simple tasks. Accuracy is worse when the relevant text sits in the middle of a long context. | A hard budget for harness length, with the key rule at the start or end of each file. |

> Most of the 2026 papers are recent preprints that I read for method and headline numbers; I did not reproduce them. Their model names and benchmarks differ from Jason's setup, so treat them as design guidance, not as promised gains.

## What the evidence says about small models

Three results shape the design. A strong-model skill can mislead a small model. Shorter skills beat exhaustive ones. And a skill rewritten for the weaker executor recovers most of the loss.

| Condition | gpt-4.1-mini | gpt-5.4-mini |
|---|---:|---:|
| No skill | 15.5% | 48.0% |
| Skill written for the strong model | 25.5% | 39.5% |
| Skill adapted to the weak model | 48.5% | 51.5% |

SpreadsheetBench pass rate from the Skill Transfer paper. For gpt-5.4-mini the strong-model skill lowered the score from 48.0 to 39.5 before adaptation raised it to 51.5.

### Skill length against gain

| Skill length | Gain over no skill |
|---|---:|
| Standard length | +21.5 pp |
| Compact | +19.0 pp |
| Detailed | +14.5 pp |
| Comprehensive | +0.7 pp |

### Number of skills against gain

| Number of skills | Gain over no skill |
|---|---:|
| 2 to 3 skills | +19.0 pp |
| 1 skill | +18.0 pp |
| 4 or more skills | +10.1 pp |

Both charts are SkillsBench ablations (percentage-point gain over no skill). What helps small models in the sources: explicit steps with an action, target and completion condition; scripts for fragile steps; an independent final check; the user task stated first and clearly separated from examples; and error-handling hints. What hurts: long or exhaustive documents, several overlapping skills, and examples a model mistakes for its current task.

## Design principles

1. Write for the executor. Every instruction names an action, a target and a done-when condition, phrased for the named small model.
2. Evidence before prose. A lesson enters the harness only if it traces to a failure, a correction or a verified success in a log.
3. Contrast beats summary. Where possible pair a strong-model trace with a small-model trace of the same task and write the gap.
4. Code before words. If a step can be checked or done deterministically, ship a script or validator instead of a paragraph.
5. Small by default. At most three reference modules, a short SKILL.md, and a hard token budget that Verify enforces.
6. The strong model is the only author. Small models run the harness and produce traces; they do not rewrite it.
7. Nothing ships unverified. Every artifact is kept only if the paired evaluation shows it helps or is neutral and cheap.

## Two modes: live and offline

| | Live mode | Offline mode |
|---|---|---|
| Trigger | The strong model is doing the task and the user asks it to also leave a harness behind. | Session logs already exist; the user points the skill at a folder of JSONL files. |
| Capture | A running journal of decisions, error and fix pairs, commands that worked, user corrections and checks it ran. Written as it goes, because the model knows its reasoning then. | Ingest, normalize and redact the logs, split them into episodes, and label each episode's outcome. |
| Strength | Cheap, and the rationale behind each step is fresh. | Many runs, so recurring failures and real user corrections are visible. |
| Weakness | One run only, and self-reported notes can be wrong. | Logs may lack outcome labels and may hold secrets. |
| Check against traces | Distill checks the journal against the actual tool calls and the final verifier result. | Distill mines recurring patterns, and replays the small model on a sample of the same tasks to get contrast. |
| Output | A first-draft harness for that task type. | A harness backed by several episodes, with provenance links. |

The modes share distill, verify and package. A hybrid is the strongest setup: live capture gives the strong trace, a shadow run of the small model gives the weak trace, and Distill writes the gap.

## Pipeline

```mermaid
flowchart LR
  src(["Strong-model run or session logs"])
  capture["1 Capture<br/>Normalize, redact, label outcome"]
  distill["2 Distill<br/>Failures and gaps become artifacts"]
  verify{"3 Verify<br/>Paired eval on held-out tasks"}
  package["4 Package<br/>Skill folder, manifest, provenance"]
  out(["Small model runs the skill"])
  src --> capture --> distill --> verify
  verify -->|accept| package --> out
  verify -.->|reject and revise| distill
```

1. **Capture.** Convert any supported log into one normalized episode format. Redact secrets and personal data. Truncate large tool outputs. Attach an outcome label from a verifier, an exit code or an explicit user acceptance.
2. **Distill.** Find the first failure in each failed episode, the recovery steps, and the user corrections. Choose an artifact type for each lesson using the taxonomy below. Write the first draft with the meta-skill checklist: action, target, done-when; task first; independent final check.
3. **Verify.** Run the named small model on dev and held-out tasks with and without the harness. Ablate each artifact. Keep what helps or is free. Send failures back to Distill, with the failing trace attached.
4. **Package.** Emit the skill folder, a manifest with the target model and evaluation results, and a provenance file linking each artifact to its source traces. Record a version.

## Harness artifact taxonomy

| Artifact | Use it for | Small-model risk | Choose when |
|---|---|---|---|
| Validator script | Checking an output against a schema, rule or threshold | Low. The model only reads pass or fail with a reason. | The output can be checked by code. |
| Wrapper or helper script | A fragile or multi-step operation done the same way every time | Low. Fewer decisions to get wrong. | The same sequence appears in most successful traces. |
| Preflight check | Environment, paths, tools and inputs before work starts | Low | Traces show early failures from missing tools or wrong paths. |
| Checklist at point of use | A step the model skips | Medium. Long lists get ignored. | Traces show a missed step, not a misunderstood one. |
| Output contract and template | Exact shape of the deliverable | Low | Format or naming errors recur. |
| Worked example | A pattern that is hard to describe | Medium. Models may copy values or treat it as the task. | Prose failed twice. Keep one, parameterized and labelled as example. |
| Short prose rule | Judgment calls and priorities | Medium | No deterministic check exists. One line, action, target, done-when. |
| Retry and escalation rule | What to do after an error | Low | Traces show the model stopping after one tool error. |
| Guardrail | Limits on scope, paths and destructive actions | Low | A failure could cause damage or leave scope. |

```mermaid
flowchart TD
  lesson(["Candidate lesson from traces"])
  d1{"Can code check or do it deterministically?"}
  script["Script or validator<br/>Prefer this"]
  d2{"Is the failure a skipped step?"}
  check["Checklist item where the step happens"]
  d3{"Is it a format or style error?"}
  tmpl["Template or one parameterized example"]
  rule["One-line prose rule<br/>Action, target, done-when"]
  lesson --> d1
  d1 -->|yes| script
  d1 -->|no| d2
  d2 -->|yes| check
  d2 -->|no| d3
  d3 -->|yes| tmpl
  d3 -->|no| rule
```

**Script over prose when**

- The check is binary or numeric.
- The step is repeated across runs and rarely varies.
- A wrong result is costly or silent.
- The model's own arithmetic, parsing or formatting is unreliable.

**Prose over script when**

- The decision depends on context a script cannot see.
- Inputs vary too much to parameterize.
- The script would take longer to maintain than the lesson stays true.
- The lesson is a priority or a tone, not a procedure.

## Output folder format

The output is a normal pi skill. It follows the layout in pi-slides-skill and pi-seedata: a `skills/` directory, one folder per skill, a `SKILL.md` with frontmatter, plus `references/` and `scripts/`. I read the file lists of both repos; I have not run either. The harness data sits beside the skill content, not inside what the small model loads.

```
skills/
  seedata-lite/                    # sibling skill, written for one tier of model
    SKILL.md                       # lean: task first, 10-40 lines of steps, links
    references/
      playbook.md                  # ordered steps with done-when conditions
      pitfalls.md                  # top failures from traces, one line each
      output-contract.md           # exact shape of the deliverable
    scripts/
      preflight.mjs                # environment and input checks
      validate-output.mjs          # pass or fail with a reason
      fix-common.mjs               # deterministic repair for frequent errors
    fixtures/
      worked-example.md            # one parameterized example, labelled as example
    harness/                       # not loaded by the small model
      manifest.json                # target model, source runs, versions, eval results
      provenance.jsonl             # artifact id -> source trace ids and episode spans
      evals/
        dev.jsonl                  # tasks used while distilling
        heldout.jsonl              # tasks never shown to the distiller
        rubric.md
      reports/
        2026-12-paired-eval.md
      CHANGELOG.md
```

```json
{
  "harness_version": "0.1.0",
  "target_skill": "seedata",
  "built_by": "strong-model-id",
  "target_executors": ["small-model-id"],
  "mode": "offline",
  "source": { "episodes": 24, "date_range": ["2026-11-01", "2026-12-05"] },
  "budget": { "skill_md_tokens_max": 800, "reference_modules_max": 3 },
  "eval": {
    "heldout_tasks": 20,
    "trials_per_cell": 3,
    "baseline_pass": null,
    "harness_pass": null,
    "report": "reports/2026-12-paired-eval.md"
  },
  "review_after_days": 60
}
```

Values left null are filled by Verify. The manifest is what makes a harness auditable and lets Harness Forge flag it stale later.

## Evaluation loop and acceptance metrics

1. **Split tasks.** Dev tasks drive distillation. Held-out tasks are never shown to the distiller. Keep a small set of fresh tasks from later logs as a drift check.
2. **Run paired conditions.** Same tasks, same container, same settings: small model with no harness, small model with the existing hand-written skill if any, small model with the new harness. Add the strong model with no harness as a ceiling.
3. **Repeat.** Three trials per task and condition, as SkillsBench does, because single runs are noisy.
4. **Ablate.** Remove each artifact in turn. Drop any artifact that does not move pass rate or cost.
5. **Gate and package.** Ship only if every gate below passes. Otherwise return the failing traces to Distill.

**(1)**

$$
g = \frac{pass(harness) − pass(baseline)}{1 − pass(baseline)}
$$

Normalized gain, as defined in SkillsBench, is the share of the remaining headroom the harness closes. It lets a gain from 20% and a gain from 70% be compared fairly.

| Metric | Definition | Proposed gate |
|---|---|---|
| Held-out lift | Pass rate with harness minus without, paired by task | At least +10 points, and the confidence interval excludes zero |
| Regression rate | Tasks the baseline passes that the harness now fails | At most 5% of baseline passes |
| Cost per success | Total tokens and tool calls divided by passing runs, including harness tokens loaded | No higher than baseline, or the lift justifies it |
| Gap closed | Share of the strong-minus-small gap the harness recovers | Reported, with no hard gate |
| Harness size | Tokens in SKILL.md plus loaded references, number of modules | Within the manifest budget; at most three modules |
| Artifact value | Ablation result per artifact | Each artifact helps or is neutral and cheap |
| Strong-model safety | Strong model with and without the harness | No significant drop |
| Drift check | Pass rate on fresh tasks from later logs | Within a few points of held-out |

> The gates are my proposals for the pilot, not figures from the literature. Tune them after the first two or three harnesses show the natural noise level.

## Handling log formats

Start with generic JSONL: one JSON object per line, in order. An adapter maps whatever fields exist into one normalized event, so later formats only need a new adapter.

```
{"episode":"e-0142","step":7,"t":"2026-12-02T10:14:03+09:00",
 "role":"assistant|user|tool",
 "type":"message|tool_call|tool_result|error|final",
 "name":"bash","input":"...","output":"...","exit":1,
 "outcome":null}
// outcome on the last event of an episode: "pass" | "fail" | "unknown"
// with an optional "signal": "verifier" | "user_accept" | "user_correction"
```

| Format | Status | Notes |
|---|---|---|
| Generic JSONL transcript | MVP | Field mapping given in a small config file. Unknown fields are kept but ignored. |
| pi session logs | Needs a sample | I have not seen the real format. Adapter after Jason confirms where logs live and their shape. |
| Chat-message transcripts from model APIs | Later | Role and content arrays map cleanly to the normalized events. |
| Tracing exports such as OpenTelemetry spans | Later | Useful for tool-heavy agents; spans need ordering and outcome inference. |

- Redact secrets, tokens and personal data before any model reads a log, and keep the raw logs out of the output folder.
- Episodes with outcome unknown are used for patterns only, never as proof that a step works.
- Cap tool outputs per event so one long dump does not crowd out the useful steps.
- Prefer logs with a verifier result. Without one, ask the user to label a sample.

## Risks

| Risk | How it shows up | Mitigation |
|---|---|---|
| Overfitting to seen tasks | Harness passes dev tasks, fails new ones. Examples get copied literally. | Held-out and fresh-task splits, parameterized examples, abstract values like Agent Workflow Memory, and reject lessons seen in only one episode unless they are a script. |
| Harness bloat | Each fix adds a line; the harness grows until the small model loses the plot. | Hard token and module budget, ablation per artifact, ExpeL-style rule removal, and a consolidation pass before packaging. |
| Stale harness | Tool versions, APIs or the base skill change and the harness quietly misleads. | Manifest records source versions and a review date; validators fail loudly; re-run the held-out set when the parent skill changes. |
| Wrong lessons from self-reported notes | The live journal records a belief, not what happened. | Cross-check every journal claim against tool calls and the verifier result. |
| Gaming the verifier | Harness teaches the shortcut that passes the check without doing the task. | Keep a rubric for human review of a sample, and vary the checks between dev and held-out. |
| Hurting the strong model | Over-explicit steps slow or constrain a capable model. | Ship as a separate lite skill, and run the strong model as a safety condition. |
| Sensitive data in logs | Secrets or customer data end up in a skill folder. | Redact on ingest, scan the output folder, and store provenance as ids and spans, not raw text. |

## Phased MVP plan

| Phase | Scope | Exit criterion |
|---|---|---|
| 0. Setup | Pick the pilot skill, the strong model and one or two small models. Build a task set of about 20 held-out and a few dev tasks, each with a verifier. | Baseline pass rates for the small model are measured and are not already near 100%. |
| 1. Offline MVP | Generic JSONL adapter, redaction, episode labelling, a distill prompt using the four failure modes, a paired-eval runner and a packager. | One harness for the pilot skill passes all gates on held-out tasks. |
| 2. Contrast and consolidate | Shadow-run the small model to get paired traces. Add the SKILL-KD style patch and consolidation, and ablation per artifact. | Higher lift or a smaller harness than phase 1 on the same tasks. |
| 3. Live mode | Journal format and a closing step that runs Distill at the end of a task. | A harness built from one live session matches the offline harness within noise. |
| 4. Second pilot and maintenance | Run on a second, different skill. Add staleness checks and a re-verify command. | Gates pass on both pilots without per-skill code changes. |

Phases 0 and 1 are the real test of the idea. If the lift does not appear there, stop and revisit before building live mode.

## Open questions for Jason

| Question | Why it matters | My lean |
|---|---|---|
| Repo and skill name | Fits your `pi-*` naming and the install story. | Repo `pi-harness-skill`, skill `harness-forge`. Easy to change. |
| Which small models? | A harness is written for a named executor. A 4B local model and a cheap hosted model need different harnesses. | One local model and one cheap API model, both named in the manifest. |
| Pilot skill | Needs a verifier, a baseline below 100%, and a few logged runs. | pi-seedata first: it has a spec schema and validate step, so pass and fail are objective. pi-slides-skill second: it has check and review scripts but outputs are visual, heavier to run and harder to judge. |
| Where do pi session logs live and what do they look like? | Decides whether the first adapter is generic JSONL only or also pi-native. | Share one sample with secrets removed. |
| Sibling lite skill or tier overlay inside one skill? | The small model should not load strong-model material. | Sibling skill folder, such as `seedata-lite`. |
| Can small models propose patches? | Evidence says weak models rewriting their own skills end below the original. | No. Strong model authors; small models only produce traces. |
| Who is the strong author and what budget per harness? | Distill and Verify runs cost tokens. | Set a per-harness budget in the manifest. |
| Does your jas-agent Go harness need to load these skills? | Affects whether the manifest needs a runtime-neutral loader spec. | Keep the folder plain pi format for now. |

## References

- [SkillsBench: Benchmarking How Well Agent Skills Work Across Diverse Tasks](https://arxiv.org/html/2602.12670) — arxiv.org
- [Evolving to Match Capabilities: Improving Harness Self-Evolution via Skill Adaptation](https://arxiv.org/html/2610.33024) — arxiv.org
- [Skill Transfer: Adapting Agent Skills from Strong to Weak Agents](https://arxiv.org/html/2611.18624v1) — arxiv.org
- [SKILL-KD: Contrastive Skill Distillation for LLM Agents](https://arxiv.org/abs/2607.28048) — arxiv.org
- [D-Skill: Distilling Teacher Knowledge through Agent Skills](https://arxiv.org/abs/2610.28914) — arxiv.org
- [Voyager: An Open-Ended Embodied Agent with Large Language Models](https://arxiv.org/abs/2305.16291) — arxiv.org
- [Reflexion: Language Agents with Verbal Reinforcement Learning](https://arxiv.org/abs/2303.11366) — arxiv.org
- [ExpeL: LLM Agents Are Experiential Learners](https://arxiv.org/html/2308.10144) — arxiv.org
- [Agent Workflow Memory](https://arxiv.org/abs/2409.07429) — arxiv.org
- [Optimizing Instructions and Demonstrations for Multi-Stage Language Model Programs (MIPRO)](https://aclanthology.org/2024.emnlp-main.525/) — aclanthology.org
- [GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning](https://arxiv.org/abs/2507.19457) — arxiv.org
- [Agentic Context Engineering: Evolving Contexts for Self-Improving Language Models](https://arxiv.org/abs/2510.04618) — arxiv.org
- [Equipping agents for the real world with Agent Skills](https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills) — anthropic.com
- [Effective context engineering for AI agents](https://www.anthropic.com/research/effective-context-engineering-for-ai-agents) — anthropic.com
- [Effective harnesses for long-running agents](https://www.anthropic.com/research/effective-harnesses-for-long-running-agents) — anthropic.com
- [Context Rot: How Increasing Input Tokens Impacts LLM Performance](https://research.trychroma.com/context-rot) — research.trychroma.com
- [Lost in the Middle: How Language Models Use Long Contexts](https://arxiv.org/abs/2307.03172) — arxiv.org
- [pi-slides-skill repository](https://github.com/jasonli0226/pi-slides-skill) — github.com
