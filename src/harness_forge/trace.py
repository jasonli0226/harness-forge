"""Normalize pi session JSONL files into Trace objects and grade helpers."""

from __future__ import annotations

import json
import re
import shlex
from pathlib import Path, PurePosixPath
from typing import Any, Sequence

from harness_forge.models import Event, Trace, Usage

REDACTED = "[REDACTED]"
EDIT_TOOLS = frozenset({"write", "edit"})
SKILL_FILE = "SKILL.md"
_PYTEST_PREFIXES = ("pytest", "python -m pytest", "python3 -m pytest", "uv run pytest")
_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=\S*$")
_SEPARATOR_CHARS = ";&|\n"


# --------------------------------------------------------------------------
# Parsing
# --------------------------------------------------------------------------

def _read_entries(path: Path) -> tuple[list[dict[str, Any]], bool]:
    # Split on "\n" only: str.splitlines also splits on U+2028/U+2029/\x85, which
    # JS JSON.stringify leaves unescaped inside strings.
    lines = path.read_text(encoding="utf-8").split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    entries: list[dict[str, Any]] = []
    truncated = False
    for num, line in enumerate(lines, start=1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
            if not isinstance(obj, dict):
                raise ValueError("not an object")
        except ValueError as exc:
            if num == len(lines):
                truncated = True
                continue
            raise ValueError(f"{path}: unparseable JSON on line {num}: {exc}") from exc
        entries.append(obj)
    return entries, truncated


def _choose_path(
    tree: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], tuple[str, ...]]:
    by_id = {e["id"]: e for e in tree}
    parents = {e.get("parentId") for e in tree}
    leaves = [e for e in tree if e["id"] not in parents]
    if not leaves:
        return [], ()
    # latest timestamp wins; ties broken by file order (last wins). ISO-8601 sorts lexically.
    best = max(enumerate(leaves), key=lambda p: (str(p[1].get("timestamp") or ""), p[0]))[1]
    chain: list[dict[str, Any]] = []
    seen: set[str] = set()
    node: dict[str, Any] | None = best
    while node is not None and node["id"] not in seen:
        seen.add(node["id"])
        chain.append(node)
        node = by_id.get(node.get("parentId"))
    chain.reverse()
    dropped = tuple(e["id"] for e in leaves if e is not best)
    return chain, dropped


def _text_of(content: Any) -> str:
    if isinstance(content, str):
        return content
    if not isinstance(content, list):
        return ""
    parts = [b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"]
    return "\n".join(parts)


def _exit_code(msg: dict[str, Any]) -> int:
    for src in (msg, msg.get("details")):
        if isinstance(src, dict):
            code = src.get("exitCode")
            if isinstance(code, int) and not isinstance(code, bool):
                return code
    return 1 if msg.get("isError") else 0


def _message_events(
    entry: dict[str, Any], run_id: str, start: int,
    tool_names: dict[str, str],
) -> list[Event]:
    msg = entry.get("message") or {}
    role = msg.get("role")
    ts = entry.get("timestamp")
    out: list[Event] = []

    def add(r: str, typ: str, **kw: Any) -> None:
        out.append(Event(
            run_id=run_id, step=start + len(out), role=r, type=typ,
            name=kw.get("name"), input=kw.get("input"), output=kw.get("output"),
            exit=kw.get("exit"), ts=ts,
        ))

    if role in ("user", "system"):
        add(role, "message", output=_text_of(msg.get("content")))
    elif role == "assistant":
        content = msg.get("content")
        for block in content if isinstance(content, list) else []:
            btype = block.get("type")
            if btype == "text":
                add("assistant", "message", output=block.get("text", ""))
            elif btype == "thinking":
                add("assistant", "thinking", output=block.get("thinking", ""))
            elif btype == "toolCall":
                tool_names[block.get("id", "")] = block.get("name", "")
                add("assistant", "tool_call", name=block.get("name"),
                    input=json.dumps(block.get("arguments", {}), sort_keys=True))
        if msg.get("stopReason") == "error":
            add("assistant", "error", output=str(msg.get("errorMessage") or "error"))
    elif role == "toolResult":
        name = msg.get("toolName") or tool_names.get(msg.get("toolCallId", ""))
        add("tool", "tool_result", name=name, output=_text_of(msg.get("content")),
            exit=_exit_code(msg))
    return out


def _dedupe(items: list[str]) -> tuple[str, ...]:
    return tuple(dict.fromkeys(i for i in items if i))


def _num(value: Any) -> float:
    return float(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else 0.0


def parse_pi_session(path: Path, run_id: str) -> Trace:
    entries, truncated = _read_entries(Path(path))
    tree = [e for e in entries if e.get("id") is not None and e.get("type") != "session"]
    chain, dropped = _choose_path(tree)
    leaf_count = len(dropped) + (1 if chain else 0)

    events: list[Event] = []
    tool_names: dict[str, str] = {}
    tin = tout = 0
    cost = 0.0
    providers: list[str] = []
    response_ids: list[str] = []
    models: list[str] = []

    for entry in chain:
        etype = entry.get("type")
        if etype == "model_change":
            models.append(entry.get("modelId", ""))
            providers.append(entry.get("provider", ""))
        elif etype == "message":
            msg = entry.get("message") or {}
            if msg.get("role") == "assistant":
                usage = msg.get("usage") or {}
                tin += int(_num(usage.get("input")))
                tout += int(_num(usage.get("output")))
                cost += _num((usage.get("cost") or {}).get("total"))
                providers.append(msg.get("provider", ""))
                response_ids.append(msg.get("responseId", ""))
                models.append(msg.get("model", ""))
            events.extend(_message_events(entry, run_id, len(events), tool_names))

    usage_total = Usage(
        tokens_in=tin, tokens_out=tout, cost_usd=cost,
        providers=_dedupe(providers), response_ids=_dedupe(response_ids),
        models_called=_dedupe(models),
    )
    return Trace(
        events=tuple(events), usage=usage_total,
        branch_count=max(leaf_count - 1, 0), dropped_leaves=dropped,
        truncated=truncated,
    )


# --------------------------------------------------------------------------
# Trace metrics
# --------------------------------------------------------------------------

def _tool_args(event: Event) -> dict[str, Any]:
    try:
        args = json.loads(event.input or "{}")
    except ValueError:
        return {}
    return args if isinstance(args, dict) else {}


def skill_loaded(trace: Trace, skill_dir_name: str) -> bool:
    for ev in trace.events:
        if ev.type != "tool_call" or ev.name != "read":
            continue
        path = _tool_args(ev).get("path")
        if not isinstance(path, str):
            continue
        parts = PurePosixPath(path).parts
        if parts and parts[-1] == SKILL_FILE and skill_dir_name in parts[:-1]:
            return True
    return False


def _strip_prefixes(tokens: list[str]) -> list[str]:
    while tokens:
        if _ASSIGN_RE.match(tokens[0]):
            tokens = tokens[1:]
        elif tokens[0] == "timeout" and len(tokens) > 2 and tokens[1].rstrip("smhd").replace(".", "").isdigit():
            tokens = tokens[2:]
        else:
            break
    return tokens


def _tokens_are_verification(tokens: list[str], repro_path: str) -> bool:
    tokens = _strip_prefixes(tokens)
    if not tokens:
        return False
    head = " ".join(tokens[:4])
    for prefix in _PYTEST_PREFIXES:
        if head == prefix or head.startswith(prefix + " "):
            return True
    if tokens[0] in ("python", "python3") and len(tokens) > 1:
        target = tokens[1]
        norm = target[2:] if target.startswith("./") else target
        return norm.startswith("tests/") or target == repro_path or norm == repro_path
    return False


def _split_segments(cmd: str) -> list[list[str]] | None:
    """Quote-aware split on &&, ||, ;, |, & and newlines. None if quotes are unbalanced."""
    lexer = shlex.shlex(cmd, posix=True, punctuation_chars=_SEPARATOR_CHARS + "()<>")
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    segments: list[list[str]] = [[]]
    try:
        for tok in lexer:
            if set(tok) <= set(_SEPARATOR_CHARS):
                segments.append([])
            else:
                segments[-1].append(tok)
    except ValueError:
        return None
    return segments


def is_verification_command(cmd: str, repro_path: str) -> bool:
    """True if any chained segment (after stripping cd, VAR=val, timeout) runs tests.

    Quote-aware: operators inside quotes do not split. Unparseable quoting gives False.
    """
    segments = _split_segments(cmd)
    if segments is None:
        return False
    return any(_tokens_are_verification(seg, repro_path) for seg in segments)


def no_verification(trace: Trace, repro_path: str) -> bool:
    last_edit = -1
    last_verify = -1
    for idx, ev in enumerate(trace.events):
        if ev.type != "tool_call":
            continue
        if ev.name in EDIT_TOOLS:
            last_edit = idx
        elif ev.name == "bash":
            command = _tool_args(ev).get("command")
            if isinstance(command, str) and is_verification_command(command, repro_path):
                last_verify = idx
    if last_edit < 0:
        return last_verify < 0
    return last_verify < last_edit


# --------------------------------------------------------------------------
# Scrubbing
# --------------------------------------------------------------------------

def scrub(text: str, secrets: Sequence[str]) -> str:
    for secret in sorted({s for s in secrets if s}, key=len, reverse=True):
        text = text.replace(secret, REDACTED)
    return text
