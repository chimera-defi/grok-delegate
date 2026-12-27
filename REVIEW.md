# Adversarial review — branch swarm-5c046e1372b8097db501f886

Base commit: `f66642c47ca0caf4804b18559e74da76493d5eec`
Frozen diff: `git diff f66642c^1 f66642c` — 5 files, +208 / -101 (PR #13 from
`lane/rv-sec-grok-delegate-t122613-swarm`: commits `c32c62d`, `da65a79`, `9f7fda9`, `d5e6a9d`).

## 1. What was asked but not done

- **`mask_delegate_task_args` only cuts at `--task` / `--template`.** A wrapper call that carries
  another option value before the task is still reported as a bypass:
  `grok-delegate --workspace ./opencode --task t` and
  `grok-delegate --workspace opencode-dir --task t` both land in `parse_bypasses_claude`.
  Reproduced with the committed test corpus plus those two commands; the base commit's
  `DELEGATE_CMD_RE` gate (`if GROK_SUBAGENT_RE.search(cmd) and not DELEGATE_CMD_RE.search(cmd)`)
  did not flag them, so this is a regression introduced by the diff. Cutting at
  `m.end()` instead of scanning for flags fixes both. **Not fixed here** — kept to one module
  per the brief; the fix is one line plus one corpus entry.
- **`detect_auth_error` lost camelCase SDK error names** (see §4 for the bug I did fix, in the
  other direction). Its word-boundary patterns `(?<![a-z0-9])word(?![a-z0-9])` cannot match
  `AuthenticationError`, `UnauthorizedError`, `OAuthError`, `NotAuthenticated`, so
  `classify_error` returns `provider_error`. Fixed in this branch.
- **`plan_prompt.py` lost its `script_root()` helper.** Nothing else in the tree calls it, so it
  is a dead-function removal rather than a break; the tests load the module by path and pass.
- **Docs left contradicting the code.** `AGENTS.md` still says
  `./skills/grok-delegate/scripts/plan_prompt.py`, a path the repo `.gitignore`s (`skills/`) and
  that does not exist in the checkout. The same file marks the repo retired while keeping the
  block that says bypassing the wrapper "will be detected and reported", which
  `scripts/detect_bypass.py` does with a regex list. Not fixed (docs).

## 2. Silent deletions

- `c32c62d` deletes the `kimi-delegate` and `devin-delegate` routing blocks from `AGENTS.md`
  (-47 lines). This matches the stated intent ("retired wrappers ... are dropped") and matches
  `README.md`, but the deletion is only described in a commit trailer; the review confirms no
  code referenced those wrappers (`git grep -i kimi|devin` finds only `AGENTS.md`).
- `plan_prompt.py`: `script_root()` removed (see §1). No callers.
- No other deletions: `git log --diff-filter=D --since=3.days` is empty.

## 3. Stale-base damage

- The branch is at `f66642c`, which is also the tip of `origin/main` at review time, so the diff
  is current with the base it claims.
- `d5e6a9d` (takopi) touches a file the rest of the diff does not, and is *not* in the diff
  (`git diff f66642c^1 f66642c` lists 5 files, takopi is not one) — it was already merged
  through `82c023c`/`9f7fda9` ancestry, so nothing is double-counted.
- No branch in the repository (`origin/lane/*`, `origin/haiku/*`, `origin/tidy/*`) carries a
  competing fix for the auth-classification bug: `git grep AuthenticationError` over every
  remote ref finds nothing.

## 4. Numbers recomputed, not trusted

Commands run, with their own output:

- Changed files in the last day, by changed lines (`git log --since=1.day --numstat`):
  `scripts/delegate.py` 285, `scripts/detect_bypass.py` 95,
  `scripts/tests/test_detect_bypass_detection.py` 72,
  `scripts/grok_delegate_telemetry.py` 67, `scripts/tests/test_delegate_regressions.py` 59,
  `AGENTS.md` 51, `scripts/plan_prompt.py` 20, `takopi_command_grok.py` 12,
  `.githooks/commit-msg` 8. The single most-changed file is `scripts/delegate.py`, which is the
  file the bug hunt was done in.
- Diff totals: 5 files, +208 / -101 — matches the brief's 208/101 for the frozen diff.
- Test files touched by the diff: `scripts/tests/test_detect_bypass_detection.py` only.
  `uvx pytest scripts/tests/test_detect_bypass_detection.py -q` → 2 passed at base.

## 5. Untested paths left in the diff

- `mask_delegate_task_args` has no direct unit test; it is only exercised through the corpus.
  The `--workspace ./opencode` gap (§1) is exactly the path the corpus misses.
- `_cfg_int` / `_cfg_float` cover `bool`, non-numeric and overflow, but nothing covers
  `config.get(key)` returning a dict/list (raises `TypeError` — covered) or a `float('nan')`
  (passes `_cfg_float`, then `math.isfinite` handles it). Headless.
- `load_repo_config` got an `isinstance(overrides, dict)` guard; a `.grok-delegate.json`
  holding a list is untested.
- `detect_bypass.detect_bypasses(claude_sessions_root=...)` is a new parameter with no test;
  the CLI flag `--claude-sessions` is likewise untested.

## 6. Bug hunt result

File: `scripts/delegate.py` (most changed in the last day).

Bug: `detect_auth_error` word-boundary patterns never matched camelCase provider error class
names, so `classify_error(1, "AuthenticationError: ...", False)` returned `provider_error`
instead of `auth_error`. That skips the manual-resume path (rc 126) and sends the user down the
Codex fallback instead of telling them to re-connect. Reproduction before the fix:

```
'AuthenticationError: please retry'   detect=False class=provider_error
'UnauthorizedError: invalid api key'  detect=False class=provider_error
'OAuthError: invalid_grant'           detect=False class=provider_error
```

Fix: match the same patterns against a camelCase-split copy of stderr as well as the lowercased
original. No pattern was weakened and the benign case `Connected to local cache` still classifies
as `provider_error`.

Test: one test added to the file the diff touches
(`test_camelcase_provider_auth_errors_are_classified_as_auth`). Command:
`uvx pytest scripts/tests/test_delegate_regressions.py -q` → 9 passed after the fix; the same
file fails (8 passed, 1 failed) with the fix stashed, so the test does test the change.

No `lane/*` branch had this fix; see §3.

## 7. What is left

- The `--workspace ./opencode` false positive in `scripts/detect_bypass.py` (§1) — one line, one
  corpus entry, deliberately left to keep to one module.
- `AGENTS.md` still references the gitignored `./skills/grok-delegate/scripts/plan_prompt.py` path.

## 8. Commands that prove it

```sh
git diff --stat f66642c^1 f66642c
git log --since=1.day --numstat
uvx pytest scripts/tests/test_detect_bypass_detection.py -q   # 2 passed at base
uvx pytest scripts/tests/test_delegate_regressions.py -q      # 9 passed after the fix
```
