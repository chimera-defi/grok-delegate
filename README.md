# Grok Delegate

> **Retired 2026-10-27.** We no longer use or maintain this; it stays here for reference.

Delegate bounded coding tasks to Grok Build model via OpenCode integration with envelope/fallback telemetry.

## Overview

Grok Delegate provides a structured wrapper around xAI's Grok Build model through the OpenCode CLI. It ensures proper task delegation with telemetry, fallback mechanisms, and authentication handling.

## Installation

1. **Install OpenCode** (one-time):
   ```bash
   curl -fsSL https://opencode.ai/install | bash
   ```

2. **Connect to xAI**:
   ```bash
   opencode
   /connect
   # Select "xAI" as the service
   # Choose your sign-in method:
   # - xAI Grok OAuth (SuperGrok Subscription) → opens browser
   # - xAI Grok OAuth (Headless / Remote / VPS) → gives a code + URL
   ```

3. **Install this skill from the checkout root**. The setup script creates skill links, configures Git hooks for this checkout, writes the wrapper to `~/.local/bin` and runs an environment check. Make sure `~/.local/bin` is on `PATH`.
   ```bash
   bash setup.sh
   grok-delegate --help
   ```

## Usage

### Basic delegation
```bash
grok-delegate --task "Implement a new feature for user authentication"
```

### With task class
```bash
grok-delegate --task "Refactor the user service" --task-class refactor
```

### Using templates
List templates with `--templates`. Selecting `--template NAME` replaces the task and its class and sends any `{task}` placeholder literally. For a specific bug, supply the description and class directly.

```bash
grok-delegate --templates
grok-delegate --task "Investigate the empty search result on page two" --task-class debug
```

### Interactive mode
```bash
grok-delegate --interactive
```

### Environment check
```bash
grok-delegate --check
```

## Task Classes

- `implement` - New feature implementation
- `refactor` - Code restructuring and improvement  
- `debug` - Bug investigation and fixing
- `migrate` - Code migration and upgrades
- `architecture` - Architectural analysis and suggestions
- `research` - Codebase exploration and analysis

## Configuration

Create a `.grok-delegate.json` file in your repo root for per-repo settings:

```json
{
  "max_timeout_seconds": 600,
  "large_repo_threshold_files": 20000
}
```

The wrapper scales a 60-second base timeout by task class and repo size. Use `--timeout 90` to override the computed timeout for one task.

## Authentication

If you encounter authentication errors:

1. Launch OpenCode: `opencode`
2. Run: `/connect`
3. Select "xAI" as the service
4. Choose your sign-in method
5. After connecting, retry your task

## Fallback

Authentication failures exit with code 126. A missing OpenCode installation also stops the run. For other nonzero exits or invalid output, the wrapper attempts a fallback with the Codex CLI.

## Telemetry

Task history and telemetry are stored in `artifacts/grok-delegate/` in your repository.

## License

MIT
