---
description: "Editor and CI integration: VS Code/Cursor/JetBrains extensions, GitHub Actions via claude-code-action@v1 (verbatim official workflows), the Code Review product, GitLab CI/CD, and headless claude -p with --bare, permission baselines, and output formats. Read when the project has CI or when IDE integration is wanted."
read_when:
  - "the project has CI (GitHub Actions, GitLab CI/CD, or similar)"
  - "setting up IDE integration (VS Code, Cursor, JetBrains)"
  - "scripting Claude Code non-interactively (claude -p) or in unattended jobs"
topics: [ide, vscode, jetbrains, github-actions, gitlab-ci, code-review, ci-cd, headless, bare-mode]
verified: 2026-12-02
claude_code_version: "2.1.334"
---

# Chapter 13: Editor Integration & CI/CD

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Monorepos & Parallel Workflows](12-monorepo-parallel.md) · **Next:** [Vercel Integration](14-vercel.md)

## Editor & Surface Integration

Claude Code runs as: a terminal CLI, a **desktop app** (`claude --desktop` opens it on the current directory, 2.1.285+), **cloud sessions** (`claude --cloud "<task>"`; see [Chapter 17](17-cloud-sessions-routines.md)), and **IDE extensions**.

### VS Code / Cursor

- Install the official **Claude Code VS Code extension** for the chat panel, or install the extension and run the CLI in the integrated terminal (it connects automatically; from an external terminal, connect with `/ide`). The extension bundles a private copy of the CLI for its panel and **does not put `claude` on your PATH** — the standalone CLI install is still required for terminal use and for commands like `claude mcp add`. The reverse also holds since 2.1.318: starting `claude` in the integrated terminal **no longer installs or updates the extension** — install it from the Extensions view, or run `/ide` from an *external* terminal, which installs it into a running VS Code or Cursor unless `autoInstallIdeExtension` is off. Until the extension is there, `/ide` reports "No available IDEs detected".
- When connected, Claude sees your current editor selection and the path of the active file on each prompt (the transcript shows `⧉ Selected N lines from <file>`). A `Read` deny rule for a sensitive file (e.g. `.env`) keeps both its selected text and its open-file notice away from Claude.
- Diagnostics: the CLI reads VS Code's Problems panel through `mcp__ide__getDiagnostics`; the chat panel uses a separate built-in server, `mcp__claude-vscode__getDiagnostics` (2.1.285+). Name both in hooks or permission rules that should cover diagnostics everywhere.

### JetBrains IDEs

The official plugin runs the `claude` command in the IDE's integrated terminal and connects to it — it does not bundle the CLI, so `claude` must be on your PATH (or set the plugin's **Claude command** path setting). Install the plugin from the JetBrains Marketplace yourself; from an external terminal, `/ide` connects to a running IDE that has it. Claude reads IDE inspection diagnostics only when it calls `getDiagnostics`; it doesn't request them on its own after edits.

### Terminal + editor split (any editor)

**Left:** terminal with Claude Code. **Right:** editor showing files. Claude edits files, the editor auto-reloads, you review in real time. `Ctrl+G` (or `Ctrl+X Ctrl+E`) opens your current *prompt* in your default text editor (useful for long prompts — not for opening project files).

### Cloud ↔ terminal

`/teleport` (alias `/tp`) pulls a cloud session into your terminal (fetches branch + conversation); `/remote-control` (alias `/rc`) lets you continue a local session from another device. Both need a claude.ai subscription (Pro, Max, Ultra, Team, Enterprise); API keys are not supported, and on Team/Enterprise an Owner must first enable Remote Control in admin settings (that toggle governs `/remote-control`, not `/teleport` — but an organization can turn cloud sessions off, which blocks teleport). Details in [Chapter 17](17-cloud-sessions-routines.md).

## CI/CD Integration

### GitHub Actions — the official path

Use the official **`anthropics/claude-code-action@v1`** (workflows still on `@beta` should be migrated: change `@beta` to `@v1`, drop the `mode` input, rename `direct_prompt` to `prompt`, move `max_turns`/`model` into `claude_args`; `custom_instructions` becomes `--append-system-prompt`). The fastest setup is interactive:

```
/install-github-app
```

What it does (requires repo admin and an authenticated `gh` CLI): installs the Claude GitHub App, saves a credential as a repository secret — `ANTHROPIC_API_KEY` for an API key, or `CLAUDE_CODE_OAUTH_TOKEN` for a subscription token created with `claude setup-token` — then lists the planned changes for you to confirm (2.1.327+), pushes a branch with the workflow files you select, and opens GitHub with a pull request ready for you to create and merge. It works only with github.com remotes; in a GitLab repo it prints a notice and exits (see [GitLab CI/CD](https://code.claude.com/docs/en/gitlab-ci-cd), a GitLab-maintained beta integration). The generated review workflow posts findings as inline PR comments since 2.1.229; to update a review workflow made before that, edit the file by hand — add `--comment` to the `prompt` line and the `claude_args` line shown in the review sample below. If the repository already has a `claude.yml`, the command shows an update prompt instead of the workflow list; choose **Skip workflow update (configure secrets only)** to keep your file. Bedrock / Google Agent Platform / Foundry users: see [GitHub Actions with cloud providers](https://code.claude.com/docs/en/github-actions-cloud-providers).

The action runs in one of two modes: **interactive** (no `prompt` input — Claude waits for the trigger phrase, `@claude` by default, in an issue or PR comment, a PR review, or the body or title of a newly opened issue) or **automation** (a `prompt` input — Claude runs on the event without a mention). In both, the triggering user must have write access and must be human (bots need `allowed_bots`); events no user authors, such as `schedule`, skip the write-access check but not the bot check.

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

**Automated PR review on every PR** (official sample — installs the `code-review` plugin from the official marketplace and runs its skill; the `plugins` value is `plugin@marketplace-name`, where the name comes from the marketplace's own manifest, not its URL):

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
          plugin_marketplaces: "https://github.com/anthropics/claude-plugins-official.git"
          plugins: "code-review@claude-plugins-official"
          prompt: "/code-review:code-review --comment ${{ github.repository }}/pull/${{ github.event.pull_request.number }}"
          claude_args: '--allowedTools "mcp__github_inline_comment__create_inline_comment"'
```

Two lines decide where the review goes: without `--comment` Claude posts nothing (findings only appear in the run log), and the `claude_args` allowlist is what makes the action start the MCP server that posts inline comments — keep it even though the skill's own `allowed-tools` names the same tool. Claude skips drafts, closed PRs, trivial/automated PRs, and PRs it already commented on.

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

Key action inputs (each is a `with:` key): `prompt` (plain text or a `/skill` invocation; for a repo skill run `actions/checkout` first, for a plugin skill use `plugins` + `plugin_marketplaces` and the namespaced `/plugin:skill`), `claude_args` (any CLI flags: `--max-turns`, `--model`, `--allowedTools`, `--mcp-config`, …), `anthropic_api_key` / `claude_code_oauth_token`, `github_token` (omit to act as the Claude GitHub App — GitHub doesn't trigger workflows on commits made with the default `GITHUB_TOKEN`, so passing it stops CI from running on Claude's commits), `settings` (JSON string or path), `trigger_phrase`, `use_bedrock` / `use_vertex` / `use_foundry`.

Best practices (official): keep secrets in repository secrets; grant the workflow only the permissions it needs and review Claude's changes before merging; keep CLAUDE.md concise — the action reads it on every run; bound cost with `--max-turns`, workflow-level timeouts, and GitHub concurrency controls.

### Code Review (the managed product) vs. the action

**Code Review** is a separate Team/Enterprise product: an Owner turns it on, Claude reviews pull requests in the chosen GitHub repositories on Anthropic infrastructure (find → verify → rank → post inline comments + a check run) — per repository once after PR creation, after every push, or only on request; automatic reviews skip drafts and fork PRs. It never approves or blocks a merge, and can be re-run with an `@claude review` comment (a new top-level PR comment from someone with write access; `@claude review always` subscribes the PR to push-triggered reviews; `@claude review stop`, `off`, or `pause` ends that subscription). An Owner picks a **review level** — Quick, Standard (the default), or Deep — for the organization and can override it per repository; deeper levels cost more. It reads review guidance from a `REVIEW.md` on the base or default branch (never from the PR's own changes) — see [Chapter 16](16-project-documentation.md). Pick it when you want reviews without maintaining a workflow file; pick the action workflow above when you need control over prompt, model, and triggers, or you're on another plan. In-session review on any plan is `/code-review` (optionally `/security-review`) before you open the PR — [Chapter 8](08-skills.md#bundled-skills--commands-built-into-claude-code).

**After the PR is open:** `/ship` (commit, push, open the PR, review, then watch it) and `/steward` (watch an open PR and push fixes for CI failures and review comments), the managed **PR Steward** agent, and **Claude Approvals** (a policy file, `.claude/approvals.yml`, that lets Claude's review count as an approval) are covered in [Chapter 18](18-verification-shipping.md). This chapter stays with the workflow files and the headless CLI.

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

- **`--bare`** (recommended for CI and scripts; will become the `-p` default): skips auto-discovery of hooks, skills, custom commands, subagents, installed plugins, MCP servers, auto memory, and CLAUDE.md, so every machine produces the same run. Only MCP servers named on the command line (`--mcp-config`) connect; since 2.1.286 it also sends no system reminders and runs no background tasks (and the MCP limit applies to interactive `--bare` sessions too). It **never reads OAuth credentials** — set `ANTHROPIC_API_KEY` (or `apiKeyHelper` via `--settings`); Bedrock/Agent Platform/Foundry credentials still work. Pass context explicitly: `--append-system-prompt`, `--settings`, `--mcp-config`, `--agents`, `--plugin-dir`. **Hooks never run under `--bare`**, even when passed with `--settings` or from a `--plugin-dir` plugin — skip `--bare` for a run that depends on a hook (such as a `Stop` hook self-check). Without `--bare`, a `-p` run executes a project's `.claude/settings.json` hooks and `.mcp.json` servers with **no trust dialog**.
- **Always pass `--permission-mode`.** A `-p` or Agent SDK run that sets no mode starts in **Manual mode** (`default`, 2.1.302+): a call that needs approval is **denied** — nobody is there to answer — unless an allow rule, a `PermissionRequest` hook, a `canUseTool` callback, or `--permission-prompt-tool` approves it. A run that fails with denied tool calls needs either `--allowedTools` entries or `--permission-mode auto`. Under `auto`, a bare `Bash` entry in `--allowedTools` is dropped as a broad allow rule and the classifier evaluates each command itself. Baselines: `dontAsk` (denies anything that would prompt — locked-down CI), `acceptEdits` (file writes + common filesystem commands; other shell commands still need `--allowedTools` or `permissions.allow`), `auto` (classifier reviews each action).
- **`--permission-prompts none`** (2.1.259+): for jobs where nobody can answer — anything that would still prompt is denied, Claude is told not to retry, and `AskUserQuestion` is removed. Combine with the mode: `claude -p "…" --permission-mode auto --permission-prompts none`.
- **`--restricted`** (2.1.248+): for evaluation harnesses on shared machines — removes command/code-running tools and WebFetch (unless named in `--tools`), confines file tools to the working directories, loads only managed settings and `--settings`, refuses `bypassPermissions`.
- **Bounds:** `--max-turns N`, `--max-budget-usd X` (a client-side estimate; hitting it also stops background work). Piped stdin is capped at 10 MB — write larger inputs to a file and reference the path.
- `--allowedTools` uses permission-rule syntax (`Bash(git diff *)` — the space before `*` matters; see [Chapter 4](04-permissions.md)). Put the whole list in **one** comma-separated value, as every sample here does (`--allowedTools "Read,Edit,Write"`): since 2.1.333 some lists passed as several separate values stop the launch. `--setting-sources user,project,local` limits which settings files load (inherited by sessions this one spawns).

**Before a run goes unattended** — the official five questions, answered for that specific task:

1. Does it know what done looks like? A goal condition, a spec file, or a failing test it has to turn green.
2. Can it check its own work? The test suite, a `Stop` hook (not under `--bare`, where hooks don't run), a review step.
3. What is it allowed to touch? Permission rules, `dontAsk`, the sandbox, a worktree, the one branch it may push to.
4. What stops it? `--max-turns`, `--max-budget-usd`, a spend limit.
5. Where does the result go, and who signs off? A PR, a comment, or a summary — then a person approves the merge, the deploy, or anything else you can't take back.

**Cost pattern for batch jobs with an automatic outcome check** (Anthropic guidance, November 2026): run every task at a low effort level and re-run only the failures at a high one — in Anthropic's measurement this passed more tasks for less money than running everything at high. `--effort low` on the first pass, `--effort high` on the retry list.

For deeper programmatic integration (custom agents, multi-agent systems), use the **Claude Agent SDK** — the same engine that powers the GitHub Action. See [Chapter 10](10-agent-teams-networks.md#the-claude-agent-sdk).

---

**Sources (official):**
- [GitHub Actions](https://code.claude.com/docs/en/github-actions) · [claude-code-action repository](https://github.com/anthropics/claude-code-action) · [GitLab CI/CD](https://code.claude.com/docs/en/gitlab-ci-cd)
- [GitHub Actions with cloud providers](https://code.claude.com/docs/en/github-actions-cloud-providers) · [Code Review](https://code.claude.com/docs/en/code-review) · [Code Review on pull requests (comment commands)](https://code.claude.com/docs/en/code-review-pull-requests) · [Customize Code Review (REVIEW.md)](https://code.claude.com/docs/en/code-review-customize)
- [Headless / print mode](https://code.claude.com/docs/en/headless) · [CLI reference](https://code.claude.com/docs/en/cli-reference) · [Permission modes — which mode a session starts in](https://code.claude.com/docs/en/permission-modes)
- [Best practices — before a run goes unattended](https://code.claude.com/docs/en/best-practices) · Guidance post: [Which Claude model should you build with?](https://claude.dev/blog/which-claude-model-should-you-build-with/) (November 2026)
- [VS Code integration](https://code.claude.com/docs/en/vs-code) · [JetBrains integration](https://code.claude.com/docs/en/jetbrains) · [Remote Control](https://code.claude.com/docs/en/remote-control)

**Next:** [Chapter 14: Vercel Integration →](14-vercel.md)
