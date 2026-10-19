---
description: "Editor and CI integration: VS Code/Cursor/JetBrains extensions, GitHub Actions via claude-code-action@v1 (verbatim official workflows), the Code Review product, GitLab CI/CD, and headless claude -p with --bare, permission baselines, and output formats. Read when the project has CI or when IDE integration is wanted."
read_when:
  - "the project has CI (GitHub Actions, GitLab CI/CD, or similar)"
  - "setting up IDE integration (VS Code, Cursor, JetBrains)"
  - "scripting Claude Code non-interactively (claude -p) or in unattended jobs"
topics: [ide, vscode, jetbrains, github-actions, gitlab-ci, code-review, ci-cd, headless, bare-mode]
verified: 2026-10-19
claude_code_version: "2.1.303"
---

# Chapter 13: Editor Integration & CI/CD

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Monorepos & Parallel Workflows](12-monorepo-parallel.md) · **Next:** [Vercel Integration](14-vercel.md)

## Editor & Surface Integration

Claude Code runs as: a terminal CLI, a **desktop app** (`claude --desktop` opens it on the current directory, 2.1.285+), **cloud sessions** (`claude --cloud "<task>"`; see [Chapter 17](17-cloud-sessions-routines.md)), and **IDE extensions**.

### VS Code / Cursor

- Install the official **Claude Code VS Code extension** for the chat panel, or run the CLI in the integrated terminal and connect with `/ide`. The extension bundles a private copy of the CLI for its panel and **does not put `claude` on your PATH** — the standalone CLI install is still required for terminal use and for commands like `claude mcp add`.
- When connected, Claude sees your current editor selection and the path of the active file on each prompt (the transcript shows `⧉ Selected N lines from <file>`). A `Read` deny rule for a sensitive file (e.g. `.env`) keeps both its selected text and its open-file notice away from Claude.
- Diagnostics: the CLI reads VS Code's Problems panel through `mcp__ide__getDiagnostics`; the chat panel uses a separate built-in server, `mcp__claude-vscode__getDiagnostics` (2.1.285+). Name both in hooks or permission rules that should cover diagnostics everywhere.

### JetBrains IDEs

The official plugin runs the `claude` command in the IDE's integrated terminal and connects to it — it does not bundle the CLI, so `claude` must be on your PATH (or set the plugin's **Claude command** path setting). From an external terminal, `/ide` connects to a running IDE and installs the plugin if it's missing. Claude reads IDE inspection diagnostics only when it calls `getDiagnostics`; it doesn't request them on its own after edits.

### Terminal + editor split (any editor)

**Left:** terminal with Claude Code. **Right:** editor showing files. Claude edits files, the editor auto-reloads, you review in real time. `Ctrl+G` (or `Ctrl+X Ctrl+E`) opens your current *prompt* in your default text editor (useful for long prompts — not for opening project files).

### Cloud ↔ terminal

`/teleport` (alias `/tp`) pulls a cloud session into your terminal (fetches branch + conversation); `/remote-control` (alias `/rc`) lets you continue a local session from another device. Both need a claude.ai subscription (Pro, Max, Team, Enterprise); API keys are not supported, and on Team/Enterprise an Owner must first enable the Remote Control toggle in admin settings. Details in [Chapter 17](17-cloud-sessions-routines.md).

## CI/CD Integration

### GitHub Actions — the official path

Use the official **`anthropics/claude-code-action@v1`** (GA — workflows still on `@beta` should be migrated: change `@beta` to `@v1`, drop the `mode` input, rename `direct_prompt` to `prompt`, move `max_turns`/`model` into `claude_args`). The fastest setup is interactive:

```
/install-github-app
```

What it does (requires repo admin and an authenticated `gh` CLI): installs the Claude GitHub App, saves a credential as a repository secret — `ANTHROPIC_API_KEY` for an API key, or `CLAUDE_CODE_OAUTH_TOKEN` for a subscription token created with `claude setup-token` — then pushes a branch with the workflow files you select and opens a pull request for you to merge. It works only with github.com remotes; in a GitLab repo it prints a notice and exits (see [GitLab CI/CD](https://code.claude.com/docs/en/gitlab-ci-cd), a GitLab-maintained beta integration). The generated review workflow posts findings as inline PR comments since 2.1.229; to update an older one, re-run `/install-github-app` and choose **Update workflow file with latest version**. Bedrock / Google Agent Platform / Foundry users: see the official docs for the OIDC-based setup.

The action runs in one of two modes: **interactive** (no `prompt` input — Claude waits for the trigger phrase, `@claude` by default, in issue/PR comments) or **automation** (a `prompt` input — Claude runs on the event without a mention). In both, the triggering user must have write access and must be human (bots need `allowed_bots`).

**Basic workflow — responds to `@claude` mentions in issues/PRs** (official sample):

```yaml
name: Claude Code
on:
  issue_comment:
    types: [created]
  pull_request_review_comment:
    types: [created]
jobs:
  claude:
    if: contains(github.event.comment.body, '@claude')
    runs-on: ubuntu-latest
    permissions:
      contents: write
      pull-requests: write
      issues: write
      id-token: write
      actions: read
    steps:
      - uses: actions/checkout@v6
        with:
          fetch-depth: 1
      - uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
```

Not boilerplate: `id-token: write` is required for the action's default GitHub App authentication; `actions: read` lets Claude read CI results; `actions/checkout` gives Claude a working copy; the `if` keeps runners from starting on comments without `@claude`. If you authenticate with a subscription, replace the `anthropic_api_key` line with `claude_code_oauth_token: ${{ secrets.CLAUDE_CODE_OAUTH_TOKEN }}` in any example.

**Automated PR review on every PR** (official sample — runs the bundled `code-review` plugin skill):

```yaml
name: Code Review
on:
  pull_request:
    types: [opened, synchronize, ready_for_review, reopened]
jobs:
  review:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      pull-requests: read
      issues: read
      id-token: write
    steps:
      - uses: actions/checkout@v6
        with:
          fetch-depth: 1
      - uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          plugin_marketplaces: "https://github.com/anthropics/claude-code.git"
          plugins: "code-review@claude-code-plugins"
          prompt: "/code-review:code-review --comment ${{ github.repository }}/pull/${{ github.event.pull_request.number }}"
          claude_args: '--allowedTools "mcp__github_inline_comment__create_inline_comment"'
```

Two lines decide where the review goes: without `--comment` Claude posts nothing (findings only appear in the run log), and the `claude_args` allowlist is what makes the action start the MCP server that posts inline comments — keep it even though the skill's own `allowed-tools` names the same tool. Claude skips drafts, closed PRs, trivial/automated PRs, and PRs it already commented on. On public repos, fork PRs get no secrets, so reviews run only for same-repo branches.

**Scheduled automation** (official sample): a plain-text prompt has **no shell or GitHub API access** until you grant tools via `--allowedTools` in `claude_args` or a `permissions.allow` rule in the `settings` input.

```yaml
name: Daily Report
on:
  schedule:
    - cron: "0 9 * * *"
jobs:
  report:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      issues: read
      id-token: write
    steps:
      - uses: anthropics/claude-code-action@v1
        with:
          anthropic_api_key: ${{ secrets.ANTHROPIC_API_KEY }}
          prompt: "Generate a summary of yesterday's commits and open issues"
          claude_args: |
            --model claude-opus-5-5
            --allowedTools "mcp__github__list_commits,mcp__github__list_issues"
```

Key action inputs (each is a `with:` key): `prompt` (plain text or a `/skill` invocation; for a repo skill run `actions/checkout` first, for a plugin skill use `plugins` + `plugin_marketplaces` and the namespaced `/plugin:skill`), `claude_args` (any CLI flags: `--max-turns`, `--model`, `--allowedTools`, `--mcp-config`, …), `anthropic_api_key` / `claude_code_oauth_token`, `github_token` (omit to act as the Claude GitHub App — passing `GITHUB_TOKEN` stops CI from running on Claude's commits), `settings` (JSON string or path), `trigger_phrase`, `use_bedrock` / `use_vertex` / `use_foundry`.

Best practices (official): keep secrets in repository secrets; grant the workflow only the permissions it needs and review Claude's changes before merging; keep CLAUDE.md concise — the action reads it on every run; bound cost with `--max-turns`, workflow-level timeouts, and GitHub concurrency controls.

### Code Review (the managed product) vs. the action

**Code Review** is a separate Team/Enterprise product: an Owner turns it on, Claude reviews every pull request in the chosen GitHub repositories on Anthropic infrastructure (find → verify → rank → post inline comments + a check run), never approves or blocks a merge, and can be re-run with an `@claude review` comment. It reads review guidance from a `REVIEW.md` on the base or default branch (never from the PR's own changes) — see [Chapter 16](16-project-documentation.md). Pick it when you want reviews without maintaining a workflow file; pick the action workflow above when you need control over prompt, model, and triggers, or you're on another plan. In-session review on any plan is `/code-review` (optionally `/security-review`) before you open the PR — [Chapter 8](08-skills.md#bundled-skills--commands-built-into-claude-code).

### Headless mode (`claude -p`) for scripts and pipelines

```bash
# Recommended CI shape: bare mode + explicit permission baseline + bounds
claude --bare -p "Summarize README.md" --allowedTools "Read" --permission-mode dontAsk --max-turns 10 --max-budget-usd 2.50

# Simple lint-style usage
git diff origin/main...HEAD | claude --bare -p "Review this diff for bugs and security issues. Be concise."

# Structured output for scripts
claude -p "..." --output-format json
claude -p "..." --output-format json --json-schema '{"type":"object","properties":{"functions":{"type":"array","items":{"type":"string"}}},"required":["functions"]}'
claude -p "..." --output-format stream-json --verbose --include-partial-messages   # real-time events
```

| Format | Flag | Use Case |
|--------|------|----------|
| Text | `--output-format text` | Simple pipe output (default) |
| JSON | `--output-format json` | Structured result (`result`, `session_id`, `total_cost_usd`, per-model cost breakdown); add `--json-schema` for a validated `structured_output` field |
| Stream JSON | `--output-format stream-json` | Newline-delimited event stream (`system/init` carries loaded plugins/MCP servers and `plugin_errors` / `mcp_server_errors` — fail CI on them) |

Rules that matter in unattended runs (all official):

- **`--bare`** (recommended for CI and scripts; will become the `-p` default): skips auto-discovery of hooks, skills, custom commands, subagents, installed plugins, MCP servers, auto memory, and CLAUDE.md, so every machine produces the same run. Since 2.1.286 it also connects only MCP servers named on the command line (`--mcp-config`), sends no system reminders, and runs no background tasks. It **never reads OAuth credentials** — set `ANTHROPIC_API_KEY` (or `apiKeyHelper` via `--settings`); Bedrock/Agent Platform/Foundry credentials still work. Pass context explicitly: `--append-system-prompt`, `--settings`, `--mcp-config`, `--agents`, `--plugin-dir`. Without `--bare`, a `-p` run executes a project's `.claude/settings.json` hooks and `.mcp.json` servers with **no trust dialog**.
- **Always pass `--permission-mode`.** A `-p` run that sets no mode takes the built-in starting mode, which can be **`auto`** (2.1.285+ on third-party providers or with telemetry off; `default` where feature flags are fetched) — and auto mode drops a bare `Bash` entry in `--allowedTools` as a broad allow rule, evaluating each command itself. Baselines: `dontAsk` (denies anything that would prompt — locked-down CI), `acceptEdits` (file writes + common filesystem commands; other shell commands still need `--allowedTools` or `permissions.allow`), `auto` (classifier reviews each action).
- **`--permission-prompts none`** (2.1.259+): for jobs where nobody can answer — anything that would still prompt is denied, Claude is told not to retry, and `AskUserQuestion` is removed. Combine with the mode: `claude -p "…" --permission-mode auto --permission-prompts none`.
- **`--restricted`** (2.1.248+): for evaluation harnesses on shared machines — removes command/code-running tools and WebFetch (unless named in `--tools`), confines file tools to the working directories, loads only managed settings and `--settings`, refuses `bypassPermissions`.
- **Bounds:** `--max-turns N`, `--max-budget-usd X` (a client-side estimate; hitting it also stops background work). Piped stdin is capped at 10 MB — write larger inputs to a file and reference the path.
- `--allowedTools` uses permission-rule syntax (`Bash(git diff *)` — the space before `*` matters; see [Chapter 4](04-permissions.md)). `--setting-sources user,project,local` limits which settings files load (inherited by sessions this one spawns).

For deeper programmatic integration (custom agents, multi-agent systems), use the **Claude Agent SDK** — the same engine that powers the GitHub Action. See [Chapter 10](10-agent-teams-networks.md#the-claude-agent-sdk).

---

**Sources (official):**
- [GitHub Actions](https://code.claude.com/docs/en/github-actions) · [claude-code-action repository](https://github.com/anthropics/claude-code-action) · [GitLab CI/CD](https://code.claude.com/docs/en/gitlab-ci-cd)
- [Code Review](https://code.claude.com/docs/en/code-review) · [Customize Code Review (REVIEW.md)](https://code.claude.com/docs/en/code-review-customize)
- [Headless / print mode](https://code.claude.com/docs/en/headless) · [CLI reference](https://code.claude.com/docs/en/cli-reference) · [Permission modes — which mode a session starts in](https://code.claude.com/docs/en/permission-modes)
- [VS Code integration](https://code.claude.com/docs/en/vs-code) · [JetBrains integration](https://code.claude.com/docs/en/jetbrains) · [Remote Control](https://code.claude.com/docs/en/remote-control)

**Next:** [Chapter 14: Vercel Integration →](14-vercel.md)
