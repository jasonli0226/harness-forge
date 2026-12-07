# pi headless spike findings (pi 1.6.0)

Spike run 2026-12-08. Model `openrouter/z-ai/glm-5.3-flash`, `--thinking off`.
Task: tiny `calc.py` (`average` divides by `len(xs)+1`) plus `test_x.py`.
Four completed runs cost about $0.005 in total. One run hung and produced nothing.

## Runs

| # | HOME | flags | result | skill read? |
|---|------|-------|--------|-------------|
| 1 | empty | brief flags (`--no-skills --skill <dir>`) | HUNG, killed after 300s, no stdout, no session | n/a |
| 1b | empty | same as 1 plus `--offline` | exit 0, session written | yes |
| 2 | empty | `--skill <dir>` only (no `--no-skills`), `--offline` | exit 0 | no |
| 3 | real | same as 1, no `--offline` | exit 0 | no |
| 4 | empty plus copied `models-store.json` | same as 1, no `--offline` | exit 0 | no |

The skill was read in 1 of 4 completed runs. That clears the "never read across
3 tries" trigger in the brief, so no spec change is required. It does mean a
skill read is not guaranteed: on a one-line bug the model usually skips it. The
runner must record skill reads as a trace metric (see c) and not assume them.

## Critical finding: an empty HOME hangs pi at startup

With a truly empty `HOME` and no `--offline`, pi prints nothing and never exits
(killed by `timeout` with exit 124). Cause is not a missing key. It is a
startup network operation, most likely the model catalog fetch, that stalls.
Two fixes, either works:

1. Pass `--offline` (same as `PI_OFFLINE=1`). The empty-`HOME` run then exits 0
   and `OPENROUTER_API_KEY` is picked up from the environment, with no
   `auth.json` at all.
2. Copy `~/.pi/agent/models-store.json` into `$HOME/.pi/agent/`. Run 4 then
   worked with no `--offline`.

Recommendation: do both. Use `--offline` for determinism, and seed
`models-store.json` so model resolution does not depend on a catalog fetch.
Always wrap the run in a hard `timeout`, because a stall gives no output at all.

pi creates empty `{}` files `auth.json` and `models-store.json` in an empty
`HOME` at startup, so `$HOME/.pi/agent/` must be writable (or pre-created).

Run 3 (real `HOME`) differs from the empty-`HOME` runs in one visible way:
the system prompt gains an `addendum` section from `~/.pi/agent/APPEND_SYSTEM.md`
(a terse-style prompt). An empty `HOME` therefore also keeps the user's global
prompt additions out of the eval, which is desirable. Do not copy
`APPEND_SYSTEM.md`, `AGENTS.md`, `settings.json` or `trust.json`.

## Answers

### (a) Does `--skill` load under `--no-skills`? Flag set

Yes. `--no-skills` disables discovery only, and explicit `--skill <path>` still
loads (run 1b: exactly one skill listed). Recommended flag set:

Skill condition:
```
pi -p --mode json --model openrouter/z-ai/glm-5.3-flash --thinking off \
   --no-skills --skill <abs skill dir> \
   --no-context-files --no-extensions --no-prompt-templates --no-mcp \
   --offline --session-dir <dir> "<prompt>"
```
Baseline condition: same, without `--skill`. An empty `HOME` already leaves no
discoverable skills (run 2 listed only the explicit one), but keep `--no-skills`
as a guard.

Caveat: `--thinking off` is not honored by this model. Session entries show
`thinkingLevel: "low"` and `usage.reasoning` is a few tokens. Record the level
from the session, do not assume off.

### (b) How the skill appears in context

Listed, not inlined. The system prompt has a `<skills>` section with an
`<available_skills>` block holding `<name>`, `<description>` (the SKILL.md
frontmatter) and `<location>` (the SKILL.md path exactly as passed to `--skill`,
symlinks not resolved). The text tells the model to "use the read tool to load a
skill's file when the task matches". The body is only in context if the model
reads it. In `--mode json` / session files the system prompt is a `message` entry
with `role: "system"`, `content: ""`, and a `sections` object with keys
`preamble, tools, rules, docs, [addendum,] skills, cwd` (skills text lives in
`sections.skills`). The entry also has `toolsAdded` (full tool schemas).

### (c) Trace signature of a skill read

An assistant `message` with a content block:
`{"type":"toolCall","id":...,"name":"read","arguments":{"path":"<skill dir>/SKILL.md","offset":0,"limit":100}}`.
Tool name is `read` (lowercase), argument key is `path` (absolute or relative as
the model chose; `offset`/`limit` may be present or null). Detect with
`name == "read"` and `basename(path) == "SKILL.md"` inside the skill directory.
Other files in the skill dir (e.g. `root-cause-tracing.md`) are also plain `read`
calls. The matching result is the next `message` with `role: "toolResult"`,
`toolName: "read"`, whose `toolCallId` equals the call block's `id` (its
`parentId` is also the assistant message id). In JSON stdout the same call also appears as
`tool_execution_start` with `toolName` and `args` (`args.path`). Other tools seen:
`bash` (`command`, `timeout`), `edit` (`path`, `edits[{oldText,newText}]`),
`write` (`path`, `content`).

### (d) What pi needs in HOME

Nothing secret. `OPENROUTER_API_KEY` from the environment is enough: no
`auth.json` needed (never copy it). Needed or useful in `$HOME/.pi/agent/`:
- `models-store.json`: non-secret model catalog (`{"openrouter": {"models": ..., "checkedAt": ...}}`, about 450 KB; grep for the key: 0 hits). Copy it. Without it, and without `--offline`, startup hangs (above).
- Nothing else. `settings.json` (packages, default model), `trust.json`,
  `AGENTS.md`, `APPEND_SYSTEM.md`, `skills/`, `extensions/`, `git/`, `sessions/` are
  not needed and should not be copied. All behavior comes from CLI flags.
The directory must be writable (pi writes empty `auth.json`/`models-store.json`
placeholders). Sessions go to `--session-dir`, nothing was written to
`~/.pi/agent/sessions`.

### (e) Where usage, cost, provider, responseId live

On each `message` entry with `role: "assistant"` (session JSONL), under
`message`:
- `usage.{input,output,cacheRead,cacheWrite,reasoning,totalTokens}`
- `usage.cost.{input,output,cacheRead,cacheWrite,total}` in USD, plus
  `usage.cost.totalFromProvider: true` (OpenRouter-reported total)
- `provider` (`openrouter`), `model` (`z-ai/glm-5.3-flash`), `api`
  (`openai-completions`)
- `responseId` (`gen-...`, the OpenRouter generation id), `stopReason`,
  `rawStopReason`, `durationMs`, `thinkingLevel`, `timestamp` (epoch ms)
Run cost = sum of `usage.cost.total` over assistant messages. Entry ids:
every entry has `id` and `parentId`; the first `message` (system) hangs off the
`thinking_level_change` entry. Header entries: `session` (`version: 3`, `id`,
`timestamp`, `cwd`), `model_change` (`provider`, `modelId`),
`thinking_level_change` (`thinkingLevel`). Caveat: `cacheRead` tokens appear on
later turns, so billable input is lower than `input + cacheRead`.

### (f) What `--mode json` stdout contains

Newline-delimited JSON, every line parses, nothing on stderr in the success
case. First line is the `session` header (same as the session file's first
line). Then events: `agent_start`, `turn_start`, `message_start`/`message_end`
(carrying the full `message`, including system, user, assistant, toolResult),
`message_update` (streaming deltas, many; carries a running `usage` and an
`assistantMessageEvent` such as `toolcall_start`), `tool_execution_start`
(`toolCallId`, `toolName`, `args`), `tool_execution_update`
(`partialResult`), `tool_execution_end` (`result`, `isError`, `durationMs`),
`turn_end` (`message`, `toolResults`), `agent_end` (`messages`, `willRetry`),
and finally `agent_settled` (`aborted`). A 6-turn run was about 60 to 90 KB of
stdout versus about 18 KB for the session file. The session file is the better
trace source (no streaming noise); stdout is useful for liveness and the final
`agent_settled`. Note `message_update.usage` is a running partial (starts at
zero), use the final `message_end` or the session file for totals.

### (g) Absolute paths to bind read-only

- Launcher: `/home/jason/.local/bin/pi` -> `../../.pi/agent/bin/pi` (a POSIX
  `sh` script). It resolves its own symlink and reads
  `<agent>/install/current-version` (`1.6.0`), then execs
  `/home/jason/.pi/agent/install/releases/1.6.0/node_modules/.bin/pi`
  (-> `.../node_modules/@earendil-works/pi-coding-agent/dist/bundle/cli.js`,
  shebang `#!/usr/bin/env node`). It also prepends
  `$HOME/.local/share/pi-node/current/bin` to PATH if it exists (it does not on
  this machine) and exports `PI_MANAGED_INSTALL_ROOT`.
- Bind `/home/jason/.pi/agent/bin` and `/home/jason/.pi/agent/install` read-only
  (166 MB for 1.6.0; the launcher needs `install/current-version`, and the
  system prompt points the model at docs under `install/releases/1.6.0`). Keep
  the same absolute paths inside the sandbox, because the launcher derives
  everything from its own location. Alternatively skip the launcher and run
  `node <cli.js>` directly with `PI_MANAGED_INSTALL_ROOT` set (not verified).
- Node: `/home/jason/.nvm/versions/node/v24.22.1/bin/node` (found via PATH;
  nvm, not system node). Bind `/home/jason/.nvm/versions/node/v24.22.1` read-only
  and put its `bin` on PATH inside the sandbox.
- The `bash` tool spawns whatever is on PATH. Tasks run `python` and `pytest`
  (the spike machine's pyenv python had no pytest, so the model fell back to a
  `python -c` check). The sandbox needs a Python with pytest on PATH, bound
  read-only (e.g. a venv or `/home/jason/.pyenv/versions/3.12.13`).
- pi needs outbound HTTPS to `openrouter.ai`, so the sandbox must share the net
  namespace (or provide egress) and `OPENROUTER_API_KEY` in the environment.

## Other notes for later tasks

- Wrap every run in `timeout`; a startup stall emits no output and no session.
- Session file name: `<ISO timestamp>_<session id>.jsonl` inside `--session-dir`.
- The model rewrites files via the `edit` tool; the agent in run 1b also ran
  its own verification via `bash` (`python -c ...`).
- Fixture `tests/fixtures/pi-session-skill.jsonl` is the run-1b session
  (skill read at turn 3), scrubbed: `/home/jason` -> `/HOME`, temp dir ->
  `/WORK`, skill dir -> `/SKILLS/systematic-debugging`, empty home ->
  `/EMPTYHOME`. `grep -c "$OPENROUTER_API_KEY"` on it prints 0.
