---
description: "Running Claude Code without a terminal in front of you: cloud sessions (claude --cloud, Projects, auto-fix PRs), what a cloud VM does and does not get from your setup, cloud scheduled tasks (formerly Routines) and the other scheduling options (/loop, Desktop scheduled tasks), cross-session messaging between your own sessions, channels that push events into a session, and self-hosted environments. Read when work must run unattended, on a schedule, in the cloud, or across several coordinating sessions."
read_when:
  - "work must run unattended, on a schedule, or in the cloud (cloud sessions, cloud scheduled tasks — formerly Routines, /loop)"
  - "several Claude Code sessions must coordinate across machines (cross-session messaging, channels)"
  - "a self-hosted or cloud environment must be configured for Claude Code"
topics: [cloud-sessions, projects, cloud-scheduled-tasks, routines, scheduled-tasks, loop, cross-session-messaging, channels, self-hosted]
verified: 2026-12-02
claude_code_version: "2.1.334"
---

# Chapter 17: Cloud Sessions, Scheduled Tasks & Cross-Session Messaging

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Project Documentation](16-project-documentation.md) · **Next:** [Verification & Shipping](18-verification-shipping.md) · **Back to:** [README](../README.md)

Everything in the earlier chapters assumes a session on your machine. This chapter covers the surfaces that run *without* your terminal — cloud sessions, cloud scheduled tasks (formerly Routines), local scheduled tasks — and the ways sessions talk to each other. The configuration lesson is the same everywhere: **only what is committed to the repository reaches a cloud session**, so the project-level setup from Chapters 2–8 is what makes unattended runs work.

## Which to use

| Need | Use | Runs on | Notes |
|------|-----|---------|-------|
| Hand off a self-contained task and check back later | **Cloud session** (`claude --cloud`, claude.ai/code, mobile, Desktop) | Anthropic-managed VM (or your self-hosted environment) | Pro, Max, Ultra, Team; Enterprise with premium / Chat + Claude Code seats |
| A stream of related tasks over days, many parallel threads | **Project** (claude.ai/code) | Cloud sessions as threads | Public beta on Pro, Max, Ultra, Team, Enterprise (an Owner turns it on for Team/Enterprise) |
| Recurring or event-driven unattended work | **Cloud scheduled task** (`/schedule`) | Cloud | Research preview; runs in auto mode; min interval 1 h |
| Recurring local work with your files and tools | **Desktop scheduled task** | Your machine (app open, awake) | Per-task permission mode; min interval 1 h in the forms, 1 min when Claude sets it |
| Quick polling during a session | **`/loop`** | Your open session | Inherits session permissions; 30-day expiry (2.1.330+) |
| Steer a local session from your phone | **Remote Control** (`--remote-control`, `/rc`) | Your machine | claude.ai login; Owner toggle on Team/Enterprise |
| Pass a finding between sessions you run | **Cross-session messaging** | Any | On by default (2.1.224+) |
| Push CI/chat/webhook events into a running session | **Channels** (`--channels`) | Your machine | Research preview; plugin per platform |

Default for unattended work: a **cloud scheduled task** when the job is repeatable and lives in GitHub; a **cloud session** for one-off hand-offs. Escape hatch when the job needs local files, local tools, or a non-GitHub repo: a Desktop scheduled task or `/loop` in a backgrounded local session.

## Cloud Sessions

A cloud session is a Claude Code session on infrastructure Anthropic manages (or on your organization's self-hosted environment). It keeps running after you close your laptop, counts toward your plan's usage, and has no separate VM charge. Start one from claude.ai/code, the Claude mobile app, the Desktop app (**Cloud** instead of **Local**), or the terminal:

```bash
claude --cloud "Fix the authentication bug in src/auth/login.ts"   # new cloud session for this repo
claude -p "run the tests too" --cloud <session-id-or-url>            # queue a follow-up and exit
claude --teleport [<session-id>]   # pull a cloud session (branch + conversation) into your terminal; /teleport or /tp in-session
```

- `--cloud` clones your **GitHub remote at the current branch**, not your local checkout — push first. With no remote (or no Claude GitHub App on the repo) Claude Code uploads a bundle of the local repository instead (repositories over 100 MB fall back to the current branch, then to a squashed working-tree snapshot; uncommitted edits to `.env`/key files are left out on macOS, Linux, and WSL). `--remote` is a deprecated alias.
- Each `--cloud` call is its own session, so several run in parallel. Hand-off from the CLI is one-way: you can't push an existing terminal session to the cloud (the Desktop app can).
- Requires a claude.ai sign-in; not available on Amazon Bedrock, Google Cloud's Agent Platform, Microsoft Foundry, or with an API key. Team/Enterprise Owners enable cloud sessions in admin settings; Zero Data Retention, HIPAA-configured, and customer-managed-encryption-key (CMEK) organizations can't use them.
- Teleport needs a clean working tree, the same repository, a pushed branch, and the same account. `--resume` never lists cloud sessions.
- GitHub access comes from the Claude GitHub App (browser onboarding) or `/web-setup` (sends your `gh` token). Auto-fix for PRs needs the App.

**Official pattern — plan locally, execute in the cloud:** `claude --permission-mode plan`, agree on the plan, commit it to the repo, push, then `claude --cloud "Execute the migration plan in docs/migration-plan.md"`.

**Inside a cloud session:** you pick the permission mode from the mode dropdown; `/compact`, `/context`, and `/clear` work (`/clear` starts a fresh conversation in the same cloud session); commands that only run in the terminal interface, such as `/resume`, don't; `/model`, `/effort`, `/color`, and `/rename` take their value as an argument (`/model sonnet`) instead of opening a picker; subagents and `.claude/agents/` work as locally; agent teams need `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` in the environment's variables. `/autofix-pr` on a PR branch spawns a cloud session that watches the PR and pushes fixes for CI failures and review comments (replies are posted under your GitHub account, labeled as Claude Code).

### What a cloud VM gets from your setup

The session starts from a fresh clone. What reaches it:

| Available | Not available (lives only on your machine) |
|-----------|---------------------------------------------|
| Repo `CLAUDE.md`, `.claude/rules/`, `.claude/skills/`, `.claude/agents/`, `.claude/commands/` | `~/.claude/CLAUDE.md`, `~/.claude/skills|agents|commands/` |
| Repo `.claude/settings.json` hooks and permission rules (one-repo sessions) | Plugins installed on your computer at user or local scope — and marketplaces the repo lists under `extraKnownMarketplaces` are **not added** either (Anthropic-hosted environments) |
| Repo `.mcp.json` (one-repo sessions) — add servers with `claude mcp add --scope project` and commit | MCP servers added at local/user scope (`~/.claude.json`) |
| Server-managed organization settings | Interactive auth such as AWS SSO. Transport variables such as `NODE_EXTRA_CA_CERTS` in the repo's settings `env` block are ignored (the hosting environment manages the API connection) |
| Skills and plugins on your **claude.ai account** (see below) | Settings deployed to your device through MDM or managed settings files |

So the self-configuration checklist for cloud readiness is: commit `CLAUDE.md`, `.claude/`, and `.mcp.json`; keep secrets out of them (use the environment's **network secrets** instead, which the proxy attaches to requests for listed hosts). The supported path for things that are *not* in the repo is your claude.ai account: cloud sessions load the skills you enable on claude.ai, and a plugin added at claude.ai/customize/plugins loads in sessions started afterwards (Team/Enterprise Owners control which are allowed; cloud scheduled-task runs load those plugins since 2.1.314). For personal preferences without committing them, a setup script can write `~/.claude/CLAUDE.md` on the VM.

### Cloud environments

Every cloud session runs in a saved **cloud environment**: a network access level — **None**, **Limited** (the default allowlist of package registries, GitHub, and cloud SDKs while **Allow package managers** is checked, plus any domains you list), or **Full**; environments saved under the older **Trusted** / **Custom** levels open as **Limited** — environment variables (visible to anyone using the environment — not for secrets), and a **setup script** that provisions toolchains and is cached only when it finishes in roughly five minutes. GitHub and MCP connector traffic bypass the allowlist through proxies. The **Default** environment is Limited with package managers allowed; a request to a blocked host fails with an error such as `403` or `ENOTFOUND`. Team/Enterprise Owners can share environments org-wide.

Provisioning split (official): **setup script** for the VM itself (toolchains, CLIs); **`SessionStart` hook** in the repo's `.claude/settings.json` for project setup that should run everywhere, such as `npm install`. Hooks from `~/.claude/settings.json` never run in the cloud. A `command` hook is cancelled after 600 seconds unless it sets `timeout`. To scope a hook to cloud sessions, exit early unless `CLAUDE_CODE_REMOTE` is `true` (it is never `true` locally):

```bash
#!/bin/bash
[ "$CLAUDE_CODE_REMOTE" = "true" ] || exit 0
npm ci
```

### Projects (public beta)

A **project** is one ongoing conversation at claude.ai/code where Claude starts a cloud session ("thread") per task, gives each thread the project's instructions and memory, and shows which threads finished, which PRs are ready, and which thread is waiting on you. Use it when one goal outlasts a session and keeps producing tasks (a migration across repositories, the bug stream for one service). Threads need the Claude GitHub App installed on each repository they clone; a thread can run on your own computer through Remote Control when it needs local tools. Public beta on Pro, Max, Ultra, Team, and Enterprise: rolling out gradually on Pro/Max/Ultra (waitlist), and on Team/Enterprise an Owner turns Projects on for the organization.

## Scheduled Tasks

### Cloud scheduled tasks (`/schedule`) — formerly Routines

A **cloud scheduled task** is a saved prompt + repositories + connectors that runs as a cloud session when a trigger fires: a **schedule** (hourly to weekly, a custom cron, or once at a timestamp), an **API** endpoint (HTTP POST with a per-task bearer token, optional `text` payload arriving as untrusted data the prompt must opt in to), or a **GitHub event** (pull request, release, or issue; pull requests can be filtered). Research preview on Pro, Max, Ultra, Team, and Enterprise; Team/Enterprise Owners can turn it off.

**Naming (2.1.332+):** the docs, `/schedule`, and permission prompts say "cloud scheduled task"; the earlier name *routine* survives in the `/routines` alias, the web address `claude.ai/code/routines`, the API (`/fire` endpoint, `<routine-fire-payload>` tag), the organization toggle, and some app labels.

```text
/schedule daily PR review at 9am              # create conversationally (alias: /routines)
/schedule in 2 weeks, open a cleanup PR that removes the feature flag   # one-off
/schedule list | update | run                 # manage; `/schedule why did my nightly review do nothing?` reads run logs
```

Facts that shape how you write the prompt:

- **Permissions:** you don't choose a permission mode. A run on Anthropic's cloud starts in **auto mode** (self-hosted runs follow the self-hosted permission settings) — a classifier allows or blocks actions that would otherwise wait for approval — and **can still stop and wait**: on an action that matches an `ask` rule, and once blocks reach auto mode's repeated-block thresholds (a prompt then appears in the run's session until someone answers it from the task's detail page). If auto mode is unavailable (turned off by the organization, or unsupported by the task's model) the run keeps the mode it launched in; a run that continues a project thread keeps that thread's mode. Derived consequence (the docs state the two rules, not this combination): a cloud session with one repository loads that repo's `.claude/settings.json` permission rules, so in a one-repository task the [Chapter 4](04-permissions.md) `permissions.ask` checkpoints on `git push` / `gh pr create` should **pause** an unattended run — keep them out of the committed settings of a repo whose scheduled tasks must push, or accept answering the prompt. Multi-repository tasks and runs that continue a project thread don't load the repo's permission rules.
- **Scope what it can reach:** repositories, the environment's network level, and connectors; remove connectors you don't need (all connected ones are included by default). In auto mode a run publishes an artifact without asking once the classifier allows it (an `ask` rule still asks).
- The prompt must be self-contained and say what success looks like (end state, how to check it, what must not change — see the condition anatomy below); Claude pushes to `claude/`-prefixed branches unless told otherwise, so protect branches with GitHub rules.
- Tasks belong to your individual claude.ai account and are not shared with teammates: commits, PRs, and connector actions appear as **you**.
- Connectors are the claude.ai integrations on your account. Servers added with `claude mcp add` live on your machine and are **not** available; for a one-repo task, a committed `.mcp.json` works (not for a task that runs as project threads — add a connector).
- Minimum interval one hour; set an exact cron via `/schedule update` or **Custom** in the web edit dialog (five-field expressions are in UTC). Schedules on the hour can start minutes late — pick `9:07`, not `9:00`. API triggers are added on the web, not the CLI; GitHub triggers from either.
- `/schedule` is unavailable (`Unknown command: /schedule`, or a message saying why) with an API key, Bedrock, Agent Platform, Foundry, inside a cloud session, or when cloud sessions or scheduled tasks are turned off for the organization — manage tasks at claude.ai/code/routines instead.
- Limits: 100 scheduled runs per hour per account; **Run now**, API fires, and re-arming a one-off share 30 per hour per task (and 100 per hour per account each for Run now and API fires); none of these hourly limits has overage. Subscription usage applies (usage credits allow overage there). If the GitHub connection is missing when a run is due, runs are skipped for up to 72 hours, then the task turns off. A **Succeeded** run means the session ended without a reported failure, not that the work was done — read the transcript.

Official use cases include **docs drift**: "A schedule trigger runs weekly. The scheduled task scans merged PRs since the last run, flags documentation that references changed APIs, and opens update PRs against the docs repository for an editor to review." Pair it with the `/update-docs` skill from [Chapter 16](16-project-documentation.md).

**Writing the condition for an unattended run** (official `/goal` guidance, equally useful as the last paragraph of a scheduled-task prompt): one measurable end state (a test result, a build exit code, an empty queue), a stated check ("`npm test` exits 0"), the constraints that must not change on the way ("no other test file is modified"), and a bound ("or stop after 20 turns"). The five pre-flight questions for unattended runs are in [Chapter 13](13-editors-cicd.md#headless-mode-claude--p-for-scripts-and-pipelines).

### Desktop scheduled tasks and `/loop`

| | Cloud scheduled task | Desktop task | `/loop` |
|---|---|---|---|
| Requires machine on / open session | No / No | Yes / No | Yes / Yes |
| Access to local files | No (fresh clone) | Yes | Yes |
| Permission prompts | Auto mode by default | Configurable per task | Inherits session |
| Minimum interval | 1 hour | 1 minute when Claude sets it, 1 hour in the forms | 1 minute |

Official guidance: cloud tasks for work that should run reliably without your machine, Desktop tasks when you need local files and tools, `/loop` for quick polling during a session.

- **Desktop scheduled tasks** (Desktop 1.1.5368+; Code tab → **Scheduled** in the sidebar or its **More** menu → **New task**; some accounts still show **Routines** → **New routine**): fire only while the app is open and the computer is awake (on start or wake, exactly one catch-up run for the most recent run missed in the last seven days); each task has its own permission mode, user allow rules apply, and "always allow" choices are saved per task. The prompt lives at `~/.claude/scheduled-tasks/<name>/SKILL.md`.
- **`/loop`** (bundled skill): `/loop 5m check the deploy` runs on a fixed cron; `/loop check the deploy` lets Claude pick each interval (1 min–1 h); bare `/loop` runs a maintenance prompt (finish unfinished work, tend the branch's PR, cleanup) or your `.claude/loop.md` (project) / `~/.claude/loop.md` (user; truncated past 25,000 bytes). Tasks are session-scoped, max 50 per session, and recurring ones **expire 30 days after creation** (2.1.330+; 7 days before, and tasks created on older versions keep 7). `--resume` / `--continue` restore unexpired tasks, but not a self-paced loop (rerun the `/loop` command) and not tasks you ended with **Exit and stop tasks**. `Esc` on an empty prompt stops a self-paced loop; a fixed-interval loop stops only when you ask Claude to cancel it. A self-paced loop also ends when a turn finishes without Claude scheduling the next wakeup (2.1.319+; `CLAUDE_CODE_LOOP_KEEPALIVE=1` adds one extra iteration about 20 minutes later). Backgrounding the session carries loops over; `/tasks` lists scheduled tasks and loop wakeups (2.1.329+). Disable the scheduler with `CLAUDE_CODE_DISABLE_CRON=1`.
- **Skills in scheduled runs need an allow rule (2.1.325+, changelog — the docs pages don't describe it yet):** scheduled tasks and `/loop` ask before running a skill that declares `allowed-tools` or hooks. For an unattended `/loop 1d /update-docs`, add `"Skill(update-docs)"` to `permissions.allow`.

## Cross-Session Messaging

Claude can list your other Claude Code sessions and send them a plain-text message — a finding, a status, a decision — with `ListAgents` and `SendMessage` (you never call the tools yourself). It is **on with nothing to enable** (2.1.224+ on macOS/Linux/WSL 2, 2.1.234+ on native Windows; same-machine messaging on every provider since 2.1.248). Typical uses: warn another session about a breaking change, coordinate parallel worktrees, get status from long-running work.

```text
Let @api-worker know the schema migration finished        # @-mention a live session (2.1.232+)
Tell me when the migration session finishes what it's working on   # one idle notice (2.1.236+)
/list-agents                                               # what this session can reach (alias /peers)
```

Name sessions so they are addressable: `claude -n api-worker` or `/rename api-worker`.

- **Transport:** same machine → a per-session local socket, never through Anthropic servers; another of your machines or a cloud session → through Anthropic servers via Remote Control, which needs a claude.ai sign-in (not available with an API key or on Bedrock / Agent Platform / Foundry). A container and its host can't reach each other.
- **Safety model:** the receiving Claude is told the message came from another session, not from you. It can't approve a pending permission prompt, and commands in the text (`/compact`) arrive as plain text. If acting on the message needs a permission the receiving session doesn't have, you see the same prompt as for any other work; Claude is instructed never to ask another session for an action its own session denied.
- **Inbound control:** `crossSessionInbound` = `accept` | `hold` (a notice per message; released when an `accept` later applies, and it doesn't expire) | `refuse`. With no value set: a receiver that prompts for permissions delivers every message except those from a sender that bypasses permission prompts (held for your approval); a receiver that itself bypasses prompts holds every message unless the sender also bypasses. When this default holds a message in an interactive terminal session an approval dialog opens; it also offers **Always deliver** (2.1.332+ per the changelog; the docs page doesn't describe that button yet). A `-p` worker binds an inbox socket (`--bare` does not) and can take messages unattended with `crossSessionInbound: accept` in its `--settings`.
- **Stricter settings:** `"isolatePeerMachines": true` requires your approval before any message leaves the machine (a project file can turn it on, not off). Turn sending off with deny rules on `SendMessage` and `ListAgents` (this also removes messaging to subagents and teammates); organizations turn both directions off in managed settings: the two deny rules plus `crossSessionInbound: refuse`.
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

Then pair your account (`/telegram:access pair <code>`) and lock it down (`/telegram:access policy allowlist`). Rules: a server listed in `.mcp.json` alone pushes nothing — it must be named in `--channels`; every plugin keeps a sender allowlist; the plugins need Bun; the flags are hidden from `--help` during the preview; not available on Bedrock, Agent Platform, or Foundry. Team and Enterprise organizations are blocked until an Owner sets `channelsEnabled: true` (optionally `allowedChannelPlugins`); Console API-key users are allowed unless the Console organization deploys managed settings (then blocked until `channelsEnabled` is set); Pro, Max, and Ultra users without an organization skip the check. On the v2 MCP runtime a channel server that negotiates MCP protocol 2026-07-28 is not registered. For unattended replies note that anyone on the allowlist of a channel with permission relay can approve tool calls in your session.

## Remote Control and Self-Hosted Environments

**Remote Control** (`claude --remote-control`, `/remote-control` or `/rc`) keeps the session on your machine — filesystem, MCP servers, tools — and opens it to claude.ai/code and the Claude mobile app, syncing the conversation and subagent progress across devices. Pro, Max, Ultra, Team, Enterprise; API keys unsupported; Team/Enterprise Owners enable it in admin settings. It is also what makes your local sessions reachable for cross-machine messaging.

**Self-hosted environments** (public beta, Team and Enterprise, off by default) run cloud sessions and cloud scheduled tasks on runners inside your network — the same idea as self-hosted CI runners: your organization creates an environment in admin settings, deploys runners, and sessions routed there clone the repo and run on your hosts. If your team doesn't use cloud sessions, there is nothing to configure. Setup, identity, and git configuration are in the [self-hosted environments docs](https://code.claude.com/docs/en/self-hosted-environments).

---

**Sources (official):**
- [Use Claude Code in the cloud](https://code.claude.com/docs/en/claude-code-on-the-web) · [Cloud environments](https://code.claude.com/docs/en/cloud-environments) · [Projects](https://code.claude.com/docs/en/claude-projects)
- [Cloud scheduled tasks (page slug `routines`)](https://code.claude.com/docs/en/routines) · [Run prompts on a schedule (`/loop`)](https://code.claude.com/docs/en/scheduled-tasks) · [Desktop scheduled tasks](https://code.claude.com/docs/en/desktop-scheduled-tasks)
- [Cross-session messaging](https://code.claude.com/docs/en/cross-session-messaging) · [Channels](https://code.claude.com/docs/en/channels)
- [Remote Control](https://code.claude.com/docs/en/remote-control) · [Self-hosted environments](https://code.claude.com/docs/en/self-hosted-environments)
- [Run agents in parallel](https://code.claude.com/docs/en/agents) · [Environment variables (`CLAUDE_CODE_REMOTE`)](https://code.claude.com/docs/en/env-vars) · [`/goal` (writing a condition)](https://code.claude.com/docs/en/goal) · [Install a plugin — cloud session tab](https://code.claude.com/docs/en/plugins/install)
- [Changelog](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md) for 2.1.319 (self-paced `/loop`), 2.1.325 (`Skill(name)` rule for scheduled runs), 2.1.332 (rename)

**Next:** [Chapter 18: Verification & Shipping →](18-verification-shipping.md)
