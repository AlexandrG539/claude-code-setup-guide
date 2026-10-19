---
description: "Running Claude Code without a terminal in front of you: cloud sessions (claude --cloud, Projects, auto-fix PRs), what a cloud VM does and does not get from your setup, Routines and the other scheduling options (/loop, Desktop scheduled tasks), cross-session messaging between your own sessions, channels that push events into a session, and self-hosted environments. Read when work must run unattended, on a schedule, in the cloud, or across several coordinating sessions."
read_when:
  - "work must run unattended, on a schedule, or in the cloud (cloud sessions, Routines, scheduled tasks)"
  - "several Claude Code sessions must coordinate across machines (cross-session messaging, channels)"
  - "a self-hosted or cloud environment must be configured for Claude Code"
topics: [cloud-sessions, projects, routines, scheduled-tasks, cross-session-messaging, channels, self-hosted]
verified: 2026-10-19
claude_code_version: "2.1.303"
---

# Chapter 17: Cloud Sessions, Routines & Cross-Session Messaging

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Project Documentation](16-project-documentation.md) · **Back to:** [README](../README.md)

Everything in the earlier chapters assumes a session on your machine. This chapter covers the surfaces that run *without* your terminal — cloud sessions, Routines, scheduled tasks — and the ways sessions talk to each other. The configuration lesson is the same everywhere: **only what is committed to the repository reaches a cloud session**, so the project-level setup from Chapters 2–8 is what makes unattended runs work.

## Which to use

| Need | Use | Runs on | Notes |
|------|-----|---------|-------|
| Hand off a self-contained task and check back later | **Cloud session** (`claude --cloud`, claude.ai/code, mobile, Desktop) | Anthropic-managed VM (or your self-hosted environment) | Pro, Max, Team; Enterprise with premium / Chat + Claude Code seats |
| A stream of related tasks over days, many parallel threads | **Project** (claude.ai/code) | Cloud sessions as threads | Public beta on Pro and Max; not yet on Team/Enterprise |
| Recurring or event-driven unattended work | **Routine** (`/schedule`) | Cloud | Research preview; no permission prompts; min interval 1 h |
| Recurring local work with your files and tools | **Desktop scheduled task** | Your machine (app open, awake) | Per-task permission mode; min interval 1 min |
| Quick polling during a session | **`/loop`** | Your open session | Inherits session permissions; 7-day expiry |
| Steer a local session from your phone | **Remote Control** (`--remote-control`, `/rc`) | Your machine | claude.ai login; Owner toggle on Team/Enterprise |
| Pass a finding between sessions you run | **Cross-session messaging** | Any | On by default (2.1.224+) |
| Push CI/chat/webhook events into a running session | **Channels** (`--channels`) | Your machine | Research preview; plugin per platform |

Default for unattended work: a **Routine** when the job is repeatable and lives in GitHub; a **cloud session** for one-off hand-offs. Escape hatch when the job needs local files, local tools, or a non-GitHub repo: a Desktop scheduled task or `/loop` in a backgrounded local session.

## Cloud Sessions

A cloud session is a Claude Code session on infrastructure Anthropic manages (or on your organization's self-hosted environment). It keeps running after you close your laptop, counts toward your plan's usage, and has no separate VM charge. Start one from claude.ai/code, the Claude mobile app, the Desktop app (**Cloud** instead of **Local**), or the terminal:

```bash
claude --cloud "Fix the authentication bug in src/auth/login.ts"   # new cloud session for this repo
claude -p "run the tests too" --cloud <session-id-or-url>            # queue a follow-up and exit
claude --teleport [<session-id>]   # pull a cloud session (branch + conversation) into your terminal; /teleport or /tp in-session
```

- `--cloud` clones your **GitHub remote at the current branch**, not your local checkout — push first. With no remote (or no Claude GitHub App on the repo) Claude Code uploads a bundle of the local repository instead (repositories over 100 MB fall back to the current branch, then to a squashed working-tree snapshot; uncommitted edits to `.env`/key files are left out on macOS, Linux, and WSL). `--remote` is a deprecated alias.
- Each `--cloud` call is its own session, so several run in parallel. Hand-off from the CLI is one-way: you can't push an existing terminal session to the cloud (the Desktop app can).
- Requires a claude.ai sign-in; not available on Amazon Bedrock, Google Cloud's Agent Platform, Microsoft Foundry, or with an API key. Team/Enterprise Owners enable cloud sessions in admin settings; Zero Data Retention and HIPAA organizations can't use them.
- Teleport needs a clean working tree, the same repository, a pushed branch, and the same account. `--resume` never lists cloud sessions.
- GitHub access comes from the Claude GitHub App (browser onboarding) or `/web-setup` (sends your `gh` token). Auto-fix for PRs needs the App.

**Official pattern — plan locally, execute in the cloud:** `claude --permission-mode plan`, agree on the plan, commit it to the repo, push, then `claude --cloud "Execute the migration plan in docs/migration-plan.md"`.

**Inside a cloud session:** you pick the permission mode from the mode dropdown; `/compact` and `/context` work, `/clear` and terminal-only commands (`/plugin`, `/resume`) don't; subagents and `.claude/agents/` work as locally; agent teams need `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` in the environment's variables. `/autofix-pr` on a PR branch spawns a cloud session that watches the PR and pushes fixes for CI failures and review comments (replies are posted under your GitHub account, labeled as Claude Code).

### What a cloud VM gets from your setup

The session starts from a fresh clone. What reaches it:

| Available | Not available (lives only on your machine) |
|-----------|---------------------------------------------|
| Repo `CLAUDE.md`, `.claude/rules/`, `.claude/skills/`, `.claude/agents/`, `.claude/commands/` | `~/.claude/CLAUDE.md`, `~/.claude/skills|agents|commands/` |
| Repo `.claude/settings.json` hooks and permission rules (one-repo sessions) | Plugins enabled only in user settings — and plugins/marketplaces listed in the repo's settings are **not installed** either |
| Repo `.mcp.json` (one-repo sessions) — add servers with `claude mcp add --scope project` and commit | MCP servers added at local/user scope (`~/.claude.json`) |
| Server-managed organization settings | Interactive auth such as AWS SSO; transport variables like `NODE_EXTRA_CA_CERTS` |

So the self-configuration checklist for cloud readiness is: commit `CLAUDE.md`, `.claude/`, and `.mcp.json`; keep secrets out of them (use the environment's **network secrets** instead, which the proxy attaches to requests for listed hosts). For personal preferences without committing them, a setup script can write `~/.claude/CLAUDE.md` on the VM.

### Cloud environments

Every cloud session runs in a saved **cloud environment**: a network access level (**None**, **Trusted** = package registries, GitHub, cloud SDKs, **Full**, **Custom** allowlist), environment variables (visible to anyone using the environment — not for secrets), and a **setup script** that provisions toolchains and is cached only when it finishes in roughly five minutes. GitHub and MCP connector traffic bypass the allowlist through proxies. Team/Enterprise Owners can share environments org-wide.

Provisioning split (official): **setup script** for the VM itself (toolchains, CLIs); **`SessionStart` hook** in the repo's `.claude/settings.json` for project setup that should run everywhere, such as `npm install`. Hooks from `~/.claude/settings.json` never run in the cloud. A `command` hook is cancelled after 600 seconds unless it sets `timeout`. To scope a hook to cloud sessions, exit early unless `CLAUDE_CODE_REMOTE` is `true` (it is never `true` locally):

```bash
#!/bin/bash
[ "$CLAUDE_CODE_REMOTE" = "true" ] || exit 0
npm ci
```

### Projects (public beta)

A **project** is one ongoing conversation at claude.ai/code where Claude starts a cloud session ("thread") per task, gives each thread the project's instructions and memory, and shows which threads finished, which PRs are ready, and which thread is waiting on you. Use it when one goal outlasts a session and keeps producing tasks (a migration across repositories, the bug stream for one service). Threads need the Claude GitHub App installed on each repository they clone; a thread can run on your own computer through Remote Control when it needs local tools. Public beta on Pro and Max, rolling out gradually; not yet on Team/Enterprise.

## Routines and Other Schedules

### Routines (`/schedule`)

A **routine** is a saved prompt + repositories + connectors that runs as a cloud session when a trigger fires: a **schedule** (hourly to weekly, or once at a timestamp), an **API** endpoint (HTTP POST with a per-routine bearer token, optional `text` payload arriving as untrusted data the prompt must opt in to), or a **GitHub event** (pull request or release, with filters). Research preview on Pro, Max, Team, and Enterprise; Team/Enterprise Owners can disable it.

```text
/schedule daily PR review at 9am              # create conversationally (alias: /routines)
/schedule in 2 weeks, open a cleanup PR that removes the feature flag   # one-off
/schedule list | update | run                 # manage; `/schedule why did my nightly review do nothing?` reads run logs (2.1.227+)
```

Facts that shape how you write the prompt:

- Routines run **autonomously as full cloud sessions with no permission prompts** (the documented exception: some artifact-publishing actions still ask) — there is no permission-mode picker, and every included connector tool, including writes, runs without asking. Scope repositories, the environment's network level, and connectors to what the routine needs; remove connectors you don't need (all are included by default).
- The prompt must be self-contained and say what success looks like; Claude pushes to `claude/`-prefixed branches unless told otherwise, so protect branches with GitHub rules.
- Routines belong to your individual claude.ai account: commits, PRs, and connector actions appear as **you**.
- Connectors are the claude.ai integrations on your account. Servers added with `claude mcp add` live on your machine and are **not** available; for a one-repo routine, a committed `.mcp.json` works.
- Minimum interval one hour; set an exact cron via `/schedule update`. Schedules on the hour can start minutes late. API triggers are added on the web, not the CLI; GitHub triggers from either (CLI: 2.1.225+).
- `/schedule` is hidden with an API key, Bedrock, Agent Platform, Foundry, or inside a cloud session — manage routines at claude.ai/code/routines instead.
- Limits: 100 scheduled runs per hour per account; subscription usage applies (usage credits allow overage). A green run status means the session exited cleanly, not that the task succeeded — read the transcript.

Official use cases include **docs drift**: "A schedule trigger runs weekly. The routine scans merged PRs since the last run, flags documentation that references changed APIs, and opens update PRs." Pair it with the `/update-docs` skill from [Chapter 16](16-project-documentation.md).

### Desktop scheduled tasks and `/loop`

| | Cloud Routine | Desktop task | `/loop` |
|---|---|---|---|
| Requires machine on / open session | No / No | Yes / No | Yes / Yes |
| Access to local files | No (fresh clone) | Yes | Yes |
| Permission prompts | None (autonomous) | Per task | Inherits session |
| Minimum interval | 1 hour | 1 minute | 1 minute |

Official guidance: cloud tasks for work that should run reliably without your machine, Desktop tasks when you need local files and tools, `/loop` for quick polling during a session.

- **Desktop scheduled tasks** (Desktop app → **Routines** → **New routine** → **Local**): fire only while the app is open and the computer is awake (one catch-up run on wake); each task has its own permission mode, user allow rules apply, and "always allow" choices are saved per task. The prompt lives at `~/.claude/scheduled-tasks/<name>/SKILL.md`.
- **`/loop`** (bundled skill): `/loop 5m check the deploy` runs on a fixed cron; `/loop check the deploy` lets Claude pick each interval (1 min–1 h); bare `/loop` runs a maintenance prompt (finish unfinished work, tend the branch's PR, cleanup) or your `.claude/loop.md`. Tasks are session-scoped, expire after 7 days, max 50 per session, restored on `--resume` except self-paced loops; `Esc` stops a self-paced loop. Backgrounding the session carries loops over. Disable the scheduler with `CLAUDE_CODE_DISABLE_CRON=1`.

## Cross-Session Messaging

Claude can list your other Claude Code sessions and send them a plain-text message — a finding, a status, a decision — with `ListAgents` and `SendMessage` (you never call the tools yourself). It is **on with nothing to enable** (2.1.224+ on macOS/Linux/WSL 2, 2.1.234+ on native Windows; same-machine messaging on every provider since 2.1.248). Typical uses: warn another session about a breaking change, coordinate parallel worktrees, get status from long-running work.

```text
Let @api-worker know the schema migration finished        # @-mention a live session (2.1.232+)
Tell me when the migration session finishes what it's working on   # one idle notice (2.1.236+)
/list-agents                                               # what this session can reach (alias /peers)
```

Name sessions so they are addressable: `claude -n api-worker` or `/rename api-worker`.

- **Transport:** same machine → a per-session local socket, never through Anthropic servers; another of your machines or a cloud session → through Anthropic servers via Remote Control, which needs a claude.ai sign-in (not available with an API key or on Bedrock / Agent Platform / Foundry). A container and its host can't reach each other.
- **Safety model:** the receiving Claude is told the message came from another session, not from you. It can't approve a pending permission prompt, can't change permissions/CLAUDE.md/configuration, and commands in the text (`/compact`) arrive as plain text. The receiving session's own permission rules apply to anything the message asks for; Claude is instructed never to ask another session for an action its own session denied.
- **Inbound control:** `crossSessionInbound` = `accept` | `hold` (notice, delivered only on later approval) | `refuse`. With no value set: a receiver that prompts for permissions delivers every message except those from a sender that bypasses permission prompts (held for your approval); a receiver that itself bypasses prompts holds every message unless the sender also bypasses. A `-p` worker binds an inbox socket (`--bare` does not) and can take messages unattended with `crossSessionInbound: accept` in its `--settings`.
- **Stricter settings:** `"isolatePeerMachines": true` requires your approval before any message leaves the machine (a project file can turn it on, not off). Turn sending off with deny rules on `SendMessage` and `ListAgents` (this also removes messaging to subagents and teammates); organizations combine both in managed settings.
- **Limits:** plain text only; same-machine messages capped around a million characters; bursts refused at the sender; loops throttled (50 queued messages max).

Prefer [agent teams](10-agent-teams-networks.md) when workers must share a task list; prefer subagents when only the result matters. Messaging is for sessions *you* already run.

## Channels (research preview)

A **channel** is an MCP server, installed as a plugin, that pushes events into your *running* session — Telegram, Discord, and iMessage plugins are included; `fakechat` is a local demo. Events arrive only while the session is open, so always-on use means a backgrounded or persistent session.

```text
/plugin install telegram@claude-plugins-official
/telegram:configure <bot-token>
```
```bash
claude --channels plugin:telegram@claude-plugins-official   # opt the channel into this session (several allowed)
```

Then pair your account (`/telegram:access pair <code>`) and lock it down (`/telegram:access policy allowlist`). Rules: a server listed in `.mcp.json` alone pushes nothing — it must be named in `--channels`; every plugin keeps a sender allowlist; the plugins need Bun; the flags are hidden from `--help` during the preview; not available on Bedrock, Agent Platform, or Foundry. Team and Enterprise organizations are blocked until an Owner sets `channelsEnabled: true` (optionally `allowedChannelPlugins`); Console API-key users are allowed by default; Pro/Max skip the check. On the v2 MCP runtime a channel server that negotiates MCP protocol 2026-07-28 is not registered. For unattended replies note that anyone on the allowlist of a channel with permission relay can approve tool calls in your session.

## Remote Control and Self-Hosted Environments

**Remote Control** (`claude --remote-control`, `/remote-control` or `/rc`) keeps the session on your machine — filesystem, MCP servers, tools — and opens it to claude.ai/code and the Claude mobile app, syncing the conversation and subagent progress across devices. Pro, Max, Team, Enterprise; API keys unsupported; Team/Enterprise Owners enable it in admin settings. It is also what makes your local sessions reachable for cross-machine messaging.

**Self-hosted environments** (public beta, Team and Enterprise, off by default) run cloud sessions and routines on runners inside your network — the same idea as self-hosted CI runners: your organization creates an environment in admin settings, deploys runners, and sessions routed there clone the repo and run on your hosts. If your team doesn't use cloud sessions, there is nothing to configure. Setup, identity, and git configuration are in the [self-hosted environments docs](https://code.claude.com/docs/en/self-hosted-environments).

---

**Sources (official):**
- [Use Claude Code in the cloud](https://code.claude.com/docs/en/claude-code-on-the-web) · [Cloud environments](https://code.claude.com/docs/en/cloud-environments) · [Projects](https://code.claude.com/docs/en/claude-projects)
- [Routines](https://code.claude.com/docs/en/routines) · [Run prompts on a schedule (`/loop`)](https://code.claude.com/docs/en/scheduled-tasks) · [Desktop scheduled tasks](https://code.claude.com/docs/en/desktop-scheduled-tasks)
- [Cross-session messaging](https://code.claude.com/docs/en/cross-session-messaging) · [Channels](https://code.claude.com/docs/en/channels)
- [Remote Control](https://code.claude.com/docs/en/remote-control) · [Self-hosted environments](https://code.claude.com/docs/en/self-hosted-environments)
- [Run agents in parallel](https://code.claude.com/docs/en/agents) · [Environment variables (`CLAUDE_CODE_REMOTE`)](https://code.claude.com/docs/en/env-vars)

**Back to:** [README](../README.md)
