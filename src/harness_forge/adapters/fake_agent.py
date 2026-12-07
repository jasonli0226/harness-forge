"""Entry point for the fake agent: `python -m harness_forge.adapters.fake_agent`.

Runs inside the sandbox with cwd = the workspace and writes a minimal pi-format
session (same entry shapes as pi 1.6.0) that `parse_pi_session` reads.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SESSION_FILE = "fake.jsonl"
FAKE_PROVIDER = "fake"
FAKE_MODEL = "fake/agent"
VERIFY_COMMAND = "pytest -q"
CANNED_PYTEST_OUTPUT = "(fake agent: pytest not executed)"
CRASH_EXIT = 1
PATCH_FAILED_EXIT = 2


def _parse_args(argv: list[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="fake_agent")
    parser.add_argument("--mode", required=True, choices=["reference", "noop", "crash", "leak"])
    parser.add_argument("--patch", type=Path, required=True)
    parser.add_argument("--session-dir", type=Path, required=True)
    parser.add_argument("--cost-usd", type=float, default=0.0)
    parser.add_argument("--prompt", default="")
    return parser.parse_args(argv)


def _usage(cost: float) -> dict[str, Any]:
    return {
        "input": 100, "output": 20, "cacheRead": 0, "cacheWrite": 0, "reasoning": 0,
        "totalTokens": 120,
        "cost": {"input": cost, "output": 0.0, "cacheRead": 0.0, "cacheWrite": 0.0,
                 "total": cost, "totalFromProvider": True},
    }


def _assistant(content: list[dict[str, Any]], cost: float, stop: str) -> dict[str, Any]:
    return {
        "role": "assistant", "content": content, "provider": FAKE_PROVIDER,
        "model": FAKE_MODEL, "api": "fake", "responseId": f"fake-{uuid.uuid4().hex[:12]}",
        "usage": _usage(cost), "stopReason": stop,
    }


def _entries(prompt: str, tool_output: str, cost: float) -> list[dict[str, Any]]:
    start = datetime.now(timezone.utc)
    call_id = f"call_{uuid.uuid4().hex[:8]}"
    bodies: list[dict[str, Any]] = [
        {"type": "model_change", "provider": FAKE_PROVIDER, "modelId": FAKE_MODEL},
        {"type": "thinking_level_change", "thinkingLevel": "off"},
        {"type": "message", "message": {"role": "user", "content": [
            {"type": "text", "text": prompt}]}},
        {"type": "message", "message": _assistant([{
            "type": "toolCall", "id": call_id, "name": "bash",
            "arguments": {"command": VERIFY_COMMAND}}], cost, "toolUse")},
        {"type": "message", "message": {
            "role": "toolResult", "toolCallId": call_id, "toolName": "bash",
            "content": [{"type": "text", "text": tool_output}], "isError": False}},
        {"type": "message", "message": _assistant(
            [{"type": "text", "text": "Done."}], 0.0, "stop")},
    ]
    header = {"type": "session", "version": 3, "id": str(uuid.uuid4()),
              "timestamp": start.isoformat(), "cwd": os.getcwd()}
    entries = [header]
    parent: str | None = None
    for step, body in enumerate(bodies, start=1):
        entry_id = uuid.uuid4().hex[:8]
        ts = (start + timedelta(milliseconds=step)).isoformat()
        entries.append({**body, "id": entry_id, "parentId": parent, "timestamp": ts})
        parent = entry_id
    return entries


def _apply_patch(patch: Path) -> None:
    proc = subprocess.run(["git", "apply", str(patch)], capture_output=True, text=True,
                          check=False)
    if proc.returncode != 0:
        print(f"fake_agent: git apply failed: {proc.stderr.strip()}", file=sys.stderr)
        sys.exit(PATCH_FAILED_EXIT)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    if args.mode == "crash":
        print("fake_agent: simulated crash", file=sys.stderr)
        return CRASH_EXIT
    if args.mode == "reference":
        _apply_patch(args.patch)
    if args.mode == "leak":  # simulates the agent running `env`
        output = "\n".join(f"{k}={v}" for k, v in sorted(os.environ.items()))
    else:
        output = CANNED_PYTEST_OUTPUT
    args.session_dir.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(e) for e in _entries(args.prompt, output, args.cost_usd)]
    (args.session_dir / SESSION_FILE).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
