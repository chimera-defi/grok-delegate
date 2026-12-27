"""Detection corpus for raw-opencode bypass scanning (non-obvious regex behaviour)."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _session(path, commands):
    lines = []
    for cmd in commands:
        lines.append(json.dumps({
            "timestamp": "2026-12-26T00:00:00Z",
            "message": {"content": [{"type": "tool_use", "name": "Bash",
                                    "input": {"command": cmd}}]},
        }))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_bypass_corpus(tmp_path):
    detect = _load("detect_bypass")
    session = tmp_path / "s.jsonl"
    must_flag = [
        "opencode --task real",
        "bash -c 'opencode quoted bypass'",
        "uv run opencode --task t",
        "./opencode --task rel",
        "opencode --task x; grok-delegate --task y",
    ]
    must_not_flag = [
        "grok-delegate --task 'run opencode on X'",
        'grok-delegate --task "fix; opencode run"',
        "grok-delegate --workspace ./opencode --task t",
        "grok-delegate --workspace opencode-dir --task t",
        "git log --grep opencode",
        "curl -fsSL https://opencode.ai/install | bash",
        "cat ./opencode.sh",
        "opencode --version",
    ]
    _session(session, must_flag + must_not_flag)
    flagged = {b["command"] for b in detect.parse_bypasses_claude(session)}
    for cmd in must_flag:
        assert cmd in flagged, f"missed bypass: {cmd}"
    for cmd in must_not_flag:
        assert cmd not in flagged, f"false positive: {cmd}"


def test_wrapped_raw_calls_still_detected(tmp_path):
    detect = _load("detect_bypass")
    session = tmp_path / "s.jsonl"
    must_flag = [
        "timeout 60s opencode --task t",
        "LABEL='two words' opencode --task t",
        "( opencode --task t )",
    ]
    must_not_flag = [
        "ls opencode",
        "cat opencode.md",
        "echo 'opencode'",
        "grok-delegate --task 'run opencode on X'",
    ]
    _session(session, must_flag + must_not_flag)
    flagged = {b["command"] for b in detect.parse_bypasses_claude(session)}
    for cmd in must_flag:
        assert cmd in flagged, f"missed bypass: {cmd}"
    for cmd in must_not_flag:
        assert cmd not in flagged, f"false positive: {cmd}"
