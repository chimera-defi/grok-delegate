# Agent Rules

> **Retired 2026-10-27.** We no longer use or maintain this repo; it stays here for reference.

## Commit Format
Use:

```text
type(scope): subject [Agent: Grok Build]
```

## Attribution
- Commit trailer: `Co-authored-by: Chimera <chimera_defi@proton.me>`
- PR body must include:
  - `**Agent:** Grok Build`
  - `**Co-authored-by:** Chimera <chimera_defi@proton.me>`
  - `## Original Request`

## Skill Lifecycle
- This repo is retired: keep it standalone and reference-only, matching README.md.
- No new routing blocks or wrappers are added here; retired wrappers (kimi-delegate, devin-delegate) are dropped.

<!-- grok-delegate:begin -->
## Grok Delegate Routing — MANDATORY

All Grok Build subagent calls MUST route through the skill wrapper. Direct OpenCode calls are **prohibited** — they bypass telemetry, fallback, auth detection, and timeout scaling.

- **One-liner:** `grok-delegate --task "..."`
- **Interactive:** `grok-delegate --interactive`
- **Long path (fallback):** `./skills/grok-delegate/scripts/delegate.py --task "..."`

**Why this matters:**
- Structured envelopes prevent vague handoffs
- Auto-scaling timeouts prevent hangs on large repos
- Auth error detection gives explicit resume steps instead of silent failures
- Codex fallback ensures tasks always complete
- Telemetry enables continuous improvement

**Bypassing the wrapper will be detected and reported.**

- Always produce an envelope first with `./skills/grok-delegate/scripts/plan_prompt.py --task "..."`.
- Keep delegation scoped and include acceptance criteria.
- If Grok fails, keep fallback enabled and inspect telemetry (`./skills/grok-delegate/scripts/grok_delegate_telemetry.py summary --days 14`).
<!-- grok-delegate:end -->


