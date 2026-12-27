"""Regression tests for delegate exit/fallback logic and the telemetry alert gate."""
import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
VALID = "## Result\nok\n## Evidence\nfile.py:1\n## Next steps\nnone\n"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_success_with_benign_stderr_is_not_auth_error():
    delegate = _load("delegate")
    assert delegate.classify_error(0, "Connected to local cache", True) == "unknown"


def test_valid_output_with_benign_stderr_is_returned(tmp_path, monkeypatch, capsys):
    delegate = _load("delegate")
    monkeypatch.setattr(delegate, "current_repo_root", lambda default_root=None: tmp_path)
    monkeypatch.setattr(delegate, "estimate_repo_scale", lambda root: {"files": 0, "mb": 0})
    monkeypatch.setattr(delegate, "save_task_to_history", lambda root, task: None)
    monkeypatch.setattr(delegate, "record_telemetry", lambda **kwargs: None)
    monkeypatch.setattr(delegate, "call_opencode", lambda task, timeout: (0, VALID, "Connected to xAI cache\n", 1.0))
    monkeypatch.setattr(sys, "argv", ["delegate.py", "--task", "t", "--task-class", "research"])
    assert delegate.main() == 0
    assert "## Result" in capsys.readouterr().out


def test_schema_invalid_fallback_is_recorded_in_telemetry(tmp_path, monkeypatch):
    delegate = _load("delegate")
    recorded = {}
    monkeypatch.setattr(delegate, "current_repo_root", lambda default_root=None: tmp_path)
    monkeypatch.setattr(delegate, "estimate_repo_scale", lambda root: {"files": 0, "mb": 0})
    monkeypatch.setattr(delegate, "save_task_to_history", lambda root, task: None)
    monkeypatch.setattr(delegate, "record_telemetry", lambda **kwargs: recorded.update(kwargs))
    monkeypatch.setattr(delegate, "call_opencode", lambda task, timeout: (0, "no headings", "", 1.0))
    real_run = subprocess.run

    def fake_run(cmd, *args, **kwargs):
        if cmd and cmd[0] == "codex":
            return subprocess.CompletedProcess(cmd, 0, "codex output", "")
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(delegate.subprocess, "run", fake_run)
    monkeypatch.setattr(sys, "argv", ["delegate.py", "--task", "t", "--task-class", "research"])
    assert delegate.main() == 0
    assert recorded["fallback_used"] is True
    assert recorded["fallback_reason"] == "schema_invalid"


def test_camelcase_provider_auth_errors_are_classified_as_auth():
    delegate = _load("delegate")
    for stderr in ("AuthenticationError: please retry", "UnauthorizedError: invalid api key",
                   "OAuthError: invalid_grant", "Error: NotAuthenticated"):
        assert delegate.classify_error(1, stderr, False) == "auth_error", stderr
    assert delegate.classify_error(1, "Connected to local cache", False) == "provider_error"


def test_ci_alert_gate_command_parses(tmp_path, monkeypatch):
    telemetry = _load("grok_delegate_telemetry")
    monkeypatch.setattr(sys, "argv", [
        "grok_delegate_telemetry.py", "summary", "--repo-root", str(tmp_path), "--days", "1",
        "--alert", "--fallback-threshold", "0.5", "--auth-threshold", "0.1",
    ])
    assert telemetry.main() == 0


@pytest.mark.parametrize("scale", [{"files": "inf"}, {"mb": float("-inf")}])
def test_summary_treats_infinite_repo_counts_as_zero(scale):
    telemetry = _load("grok_delegate_telemetry")
    summary = telemetry.summarize([{
        "event": "delegate_invocation",
        "fallback_reason": "timeout",
        "meta": {"repo_scale": scale},
    }])
    assert summary["timeouts"] == 1
    assert summary["timeouts_in_large_repos"] == 0
    assert summary["repo_scale_distribution"] == {"normal": 1}


def test_repo_root_fallback_without_git(monkeypatch):
    telemetry = _load("grok_delegate_telemetry")

    def no_git(*args, **kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr(telemetry.subprocess, "run", no_git)
    assert telemetry.repo_root_from_script() == ROOT


def test_codex_fallback_passes_task_after_option_terminator(tmp_path, monkeypatch):
    delegate = _load("delegate")
    monkeypatch.setattr(delegate, "current_repo_root", lambda default_root=None: tmp_path)
    monkeypatch.setattr(delegate, "estimate_repo_scale", lambda root: {"files": 0, "mb": 0})
    monkeypatch.setattr(delegate, "save_task_to_history", lambda root, task: None)
    monkeypatch.setattr(delegate, "record_telemetry", lambda **kwargs: None)
    monkeypatch.setattr(delegate, "call_opencode", lambda task, timeout: (0, "no headings", "", 1.0))
    real_run = subprocess.run
    codex_cmd = []

    def fake_run(cmd, *args, **kwargs):
        if cmd and cmd[0] == "codex":
            codex_cmd.extend(cmd)
            return subprocess.CompletedProcess(cmd, 0, "codex output", "")
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(delegate.subprocess, "run", fake_run)
    task = "--dangerously-bypass-approvals-and-sandbox"
    monkeypatch.setattr(sys, "argv", ["delegate.py", f"--task={task}", "--task-class", "research"])
    assert delegate.main() == 0
    assert codex_cmd == ["codex", "exec", "--", task]
