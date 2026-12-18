import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_parent_context_tokens_include_context_file(tmp_path):
    context = tmp_path / "context.txt"
    context.write_text("word " * 500, encoding="utf-8")
    context_text = context.read_text(encoding="utf-8")

    delegate = _load("delegate")
    envelope = delegate.build_envelope("Summarize", "research", str(context), ".")
    assert envelope["context"] == context_text
    assert envelope["metrics"]["parent_context_tokens"] == delegate.estimate_tokens(
        "Summarize\n" + context_text
    )
    assert envelope["metrics"]["parent_context_tokens"] > delegate.estimate_tokens("Summarize")

    plan_prompt = _load("plan_prompt")
    planned = plan_prompt.build_envelope("Summarize", "research", context_text)
    assert planned["context"] == context_text
    assert planned["metrics"]["parent_context_tokens"] == plan_prompt.estimate_tokens(
        "Summarize\n" + context_text
    )
