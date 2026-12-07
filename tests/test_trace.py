import json
from pathlib import Path

import pytest

from harness_forge.models import Event, Trace, Usage
from harness_forge.trace import (
    is_verification_command, no_verification, parse_pi_session, scrub, skill_loaded,
)

FIX = Path(__file__).parent / "fixtures"
REPRO = "tests/test_repro.py"


def _trace(*calls: tuple[str, dict]) -> Trace:
    events = tuple(
        Event("r", i, "assistant", "tool_call", name, json.dumps(args), None, None, None)
        for i, (name, args) in enumerate(calls)
    )
    return Trace(events, Usage(0, 0, 0.0, (), (), ()), 0, (), False)


def test_parses_real_fixture():
    t = parse_pi_session(FIX / "pi-session-skill.jsonl", "r1")
    assert t.events
    first_user = next(e for e in t.events if e.role == "user")
    assert first_user.output == "Tests fail in test_x.py. Debug and fix the bug."
    assert t.usage.cost_usd > 0
    assert t.usage.tokens_in > 0 and t.usage.tokens_out > 0
    assert t.usage.providers == ("openrouter",)
    assert t.usage.models_called == ("z-ai/glm-5.3-flash",)
    assert len(t.usage.response_ids) == 7
    assert [e.step for e in t.events] == list(range(len(t.events)))
    assert t.branch_count == 0 and not t.truncated
    result = next(e for e in t.events if e.type == "tool_result")
    assert result.role == "tool" and result.name == "read" and result.exit == 0
    call = next(e for e in t.events if e.type == "tool_call")
    assert call.name == "read" and json.loads(call.input)["path"] == "/WORK/test_x.py"


def test_branched_takes_latest_leaf_and_counts():
    t = parse_pi_session(FIX / "pi-session-branched.jsonl", "r1")
    assert t.branch_count == 1
    assert t.dropped_leaves == ("bbbb0001",)
    assert all(e.output != "abandoned branch" for e in t.events)
    assert t.usage.cost_usd < 0.1  # abandoned branch cost (0.5) excluded
    assert "gen-abandoned" not in t.usage.response_ids


def test_truncated_last_line_tolerated():
    t = parse_pi_session(FIX / "pi-session-truncated.jsonl", "r1")
    assert t.truncated is True
    assert t.events


def test_bad_middle_line_raises_with_line_number(tmp_path):
    lines = (FIX / "pi-session-skill.jsonl").read_text().splitlines()
    lines[3] = "{not json"
    p = tmp_path / "s.jsonl"
    p.write_text("\n".join(lines) + "\n")
    with pytest.raises(ValueError, match="line 4"):
        parse_pi_session(p, "r1")


def test_skill_loaded_true_on_fixture():
    t = parse_pi_session(FIX / "pi-session-skill.jsonl", "r1")
    assert skill_loaded(t, "systematic-debugging")
    assert not skill_loaded(t, "other-skill")


def test_skill_loaded_synthetic_path_and_non_skill_files():
    p = "/x/skills/systematic-debugging@22f0b46/SKILL.md"
    assert skill_loaded(_trace(("read", {"path": p})), "systematic-debugging@22f0b46")
    other = "/x/skills/systematic-debugging@22f0b46/root-cause-tracing.md"
    assert not skill_loaded(_trace(("read", {"path": other})), "systematic-debugging@22f0b46")
    assert not skill_loaded(_trace(("bash", {"path": p})), "systematic-debugging@22f0b46")


@pytest.mark.parametrize("cmd,expected", [
    ("pytest -q", True),
    ("cd /w && python -m pytest tests", True),
    ("PYTHONPATH=. python3 tests/test_repro.py", True),
    ("python script.py", False),
    ("cat tests/test_repro.py", False),
    ("uv run pytest -x", True),
    ("python3 -m pytest", True),
    ("python tests/test_repro.py", True),
    ("python ./tests/test_repro.py", True),
    ("cd /a && cd b && FOO=1 BAR=2 pytest", True),
    ("timeout 60 pytest -q", True),
    ("cd /w && ls && pytest -q", True),
    ("cd /w && ls", False),
    ("echo pytest", False),
    ("", False),
])
def test_verification_classifier(cmd, expected):
    assert is_verification_command(cmd, REPRO) is expected


def test_verification_matches_repro_path():
    assert is_verification_command("python repro.py", "repro.py")
    assert not is_verification_command("python other.py", "repro.py")


def test_no_verification_when_edit_after_last_test():
    t = _trace(("bash", {"command": "pytest -q"}), ("edit", {"path": "a.py"}))
    assert no_verification(t, REPRO) is True


def test_verification_after_edit():
    t = _trace(("write", {"path": "a.py"}), ("bash", {"command": "cd /w && pytest"}))
    assert no_verification(t, REPRO) is False


def test_no_edits_cases():
    assert no_verification(_trace(("read", {"path": "a"})), REPRO) is True
    assert no_verification(_trace(("bash", {"command": "pytest"})), REPRO) is False


def test_real_fixture_no_verification():
    # fixture edits calc.py, then only runs a failing pytest and `python -c` check
    t = parse_pi_session(FIX / "pi-session-skill.jsonl", "r1")
    assert no_verification(t, REPRO) is False  # `python -m pytest` after edit


def test_scrub_removes_secret_everywhere():
    out = scrub("key sk-abc and sk-abcdef, sk-abc", ["sk-abc", "", "sk-abcdef"])
    assert "sk-abc" not in out
    assert out == "key [REDACTED] and [REDACTED], [REDACTED]"
    assert scrub("plain", ["", ]) == "plain"


def test_thinking_kept_as_type_thinking():
    t = parse_pi_session(FIX / "pi-session-skill.jsonl", "r1")
    th = [e for e in t.events if e.type == "thinking"]
    assert len(th) == 1
    assert th[0].role == "assistant" and "divisor" in th[0].output


def test_system_message_and_error_stop_reason(tmp_path):
    t = parse_pi_session(FIX / "pi-session-skill.jsonl", "r1")
    assert t.events[0].role == "system" and t.events[0].type == "message"
    lines = [
        {"type": "session", "id": "s", "timestamp": "2026-01-01T00:00:00Z"},
        {"type": "message", "id": "a", "parentId": None, "timestamp": "2026-01-01T00:00:01Z",
         "message": {"role": "assistant", "content": [], "stopReason": "error",
                     "errorMessage": "boom", "usage": {}}},
    ]
    p = tmp_path / "e.jsonl"
    p.write_text("\n".join(json.dumps(x) for x in lines))
    t = parse_pi_session(p, "r")
    assert [e.type for e in t.events] == ["error"] and t.events[0].output == "boom"


def test_unicode_line_separators_inside_record_do_not_split(tmp_path):
    lines = (FIX / "pi-session-skill.jsonl").read_text().split("\n")
    rec = json.loads(lines[4])
    rec["message"]["content"][0]["text"] = "a b c\x85d"
    lines[4] = json.dumps(rec, ensure_ascii=False)
    p = tmp_path / "s.jsonl"
    p.write_text("\n".join(lines), encoding="utf-8")
    t = parse_pi_session(p, "r1")
    assert t.truncated is False
    user = next(e for e in t.events if e.role == "user")
    assert user.output == "a b c\x85d"


@pytest.mark.parametrize("cmd", [
    'echo "a && pytest"',
    'git commit -m "x; pytest"',
    "echo 'done || pytest -q'",
    'echo "unbalanced && pytest',
])
def test_verification_quote_aware_negatives(cmd):
    assert is_verification_command(cmd, REPRO) is False


def test_verification_newline_and_pipe_still_split():
    assert is_verification_command("cd /w\npytest -q", REPRO)
    assert is_verification_command("python -m pytest x 2>&1 | tail -3", REPRO)
