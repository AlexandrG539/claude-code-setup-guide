# Claude Code: Complete Configuration Guide (October 2026)

> A comprehensive, tech-stack-agnostic guide for configuring Claude Code from scratch — written to be **executed by a Claude agent** as well as read by humans (see [For Agents](#for-agents-self-configuration-procedure)).
> Verified against official Anthropic documentation, the official changelog, and live package registries on **2026-10-19** (Claude Code **2.1.303**; default model is **Claude Opus 5.5** on every plan and provider except Microsoft Foundry (Sonnet 4.5); **auto mode** is the built-in starting permission mode since 2.1.283).

The guide is split into chapters. Each chapter's YAML frontmatter states what it covers, when to read it, and the version it was verified against. Machine-readable index: [`llms.txt`](llms.txt).

## Table of Contents

**Phase 1: Foundation (Universal — Every Project)**

| # | Chapter | What it covers | Read when |
|---|---------|----------------|-----------|
| 1 | [Architecture Overview & File Layout](chapters/01-architecture.md) | Extension layers, context costs, directory structure, loading precedence | **Always** — read first |
| 2 | [CLAUDE.md & Memory](chapters/02-claude-md-memory.md) | Content rules, 2026-style templates, imports, native AGENTS.md support, auto memory, `/init`, `/doctor prompt-audit` | **Always** |
| 3 | [Rules](chapters/03-rules.md) | Modular guidelines, path-scoped rules, symlink sharing, recommended rule files | Standards span several domains, or CLAUDE.md outgrows ~60 lines |
| 4 | [Permissions, Modes & Sandboxing](chapters/04-permissions.md) | Which mode a session starts in (**auto** by default), rule syntax and limits, `ask` checkpoints, plan mode, auto-mode classifier config, headless flags, workspace trust, sandbox | **Always** — before installing anything |

**Phase 2: Core Tooling**

| # | Chapter | What it covers | Read when |
|---|---------|----------------|-----------|
| 5 | [Plugins](chapters/05-plugins.md) | Official marketplace, 13 LSP plugins, service integrations, `claude-code-setup`, community marketplaces, security, budget | Language has an LSP plugin, or team services have official plugins |
| 6 | [MCP Servers](chapters/06-mcp.md) | Tool search (deferred loading), transports and the 2026-07-28 protocol, scopes, OAuth from the shell, timeouts, verified server recommendations | External services needed beyond plugins (DBs, browsers, trackers) |
| 7 | [Hooks](chapters/07-hooks.md) | All 33 lifecycle events, 5 hook types, handler fields (`if`, `timeout`, `onFailure`, `async`), tested ready-to-use configuration | **Always** — must-hold rules belong in hooks |

**Phase 3: Project-Specific Configuration**

| # | Chapter | What it covers | Read when |
|---|---------|----------------|-----------|
| 8 | [Skills & Slash Commands](chapters/08-skills.md) | SKILL.md format, invocation control, arguments, bundled skills, community skills | Repeated procedures exist worth encoding as commands |
| 9 | [Subagents](chapters/09-subagents.md) | Frontmatter reference, nesting and concurrency limits, model selection order, forks (`/subtask`), memory, worktree isolation, recommended agents | Delegatable roles fit (review, planning, build fixing) |
| 10 | [Agent Teams, Workflows & Multi-Agent Networks](chapters/10-agent-teams-networks.md) | Agent teams, dynamic workflows / ultracode, background sessions, Agent SDK, MCP & A2A interconnect | Multi-agent coordination or Agent SDK integration needed |

**Phase 4: Advanced Workflows**

| # | Chapter | What it covers | Read when |
|---|---------|----------------|-----------|
| 11 | [Context Management](chapters/11-context-management.md) | Budgets, what survives compaction, `/compact`, `/autocompact`, idle compaction, `/btw`, `/branch`, checkpoints | Long sessions, context pressure, or large codebases |
| 12 | [Monorepos & Parallel Workflows](chapters/12-monorepo-parallel.md) | Hierarchical CLAUDE.md, `claudeMdExcludes`, native worktrees (`claude -w`), background sessions on this machine (`claude --bg`, `claude agents`) | Repo is a monorepo, or several sessions run in parallel on one machine |
| 13 | [Editors & CI/CD](chapters/13-editors-cicd.md) | IDE integrations, `claude-code-action@v1` (official workflows), the Code Review product, GitLab CI/CD, headless `claude -p --bare` | Project has CI (GitHub Actions, GitLab), IDE integration is wanted, or Claude runs unattended in scripts |
| 14 | [Vercel Integration](chapters/14-vercel.md) | Official Vercel plugin, official MCP server, Vercel agent skills, deploy skill | Project deploys to Vercel |
| 16 | [Project Documentation for Agents](chapters/16-project-documentation.md) | Layered docs structure, router index + read-when navigation, change→doc trigger map, `REVIEW.md`, maintenance automation (validator/drift/commit-gate hooks, `/update-docs` skill, Routine doc-sync) | Project knowledge outgrows CLAUDE.md, or docs drift from the code |
| 17 | [Cloud Sessions, Routines & Cross-Session Messaging](chapters/17-cloud-sessions-routines.md) | Cloud sessions (`claude --cloud`, Projects, auto-fix PRs), what a cloud VM gets from your setup, Routines and other schedules, cross-session messaging, channels, self-hosted environments | Work must run unattended, on a schedule, or in the cloud; or sessions must coordinate across machines |

**Reference**

| # | Chapter | What it covers | Read when |
|---|---------|----------------|-----------|
| 15 | [Reference](chapters/15-reference.md) | Keyboard shortcuts, built-in commands, CLI flags, model aliases and defaults, effort and fast mode, troubleshooting | Looking up a command/flag/shortcut/model, or troubleshooting |

---

## For Agents: Self-Configuration Procedure

This guide is written to be executed by a Claude agent configuring a project. Machine-readable index: [`llms.txt`](llms.txt). Each chapter's YAML frontmatter carries `description`, `read_when`, `verified`, and `claude_code_version`. Outside a clone, fetch raw files from `https://raw.githubusercontent.com/AlexandrG539/claude-code-setup-guide/main/<path>` (e.g. `chapters/04-permissions.md`).

**One-command setup:** install the [`self-configure` skill](templates/self-configure/SKILL.md) to `~/.claude/skills/self-configure/SKILL.md` once, and `/self-configure` runs this procedure in any project:

```bash
mkdir -p ~/.claude/skills/self-configure && curl -s https://raw.githubusercontent.com/AlexandrG539/claude-code-setup-guide/main/templates/self-configure/SKILL.md -o ~/.claude/skills/self-configure/SKILL.md
```

**Procedure** (standing instructions for the whole configuration task):

1. Inspect the project first: languages, package manager, frameworks, repo shape (single package or monorepo), existing `.claude/` and `CLAUDE.md`, CI provider, deploy target. Route by facts found, not by assumptions.
2. Read the core chapters in order: [1](chapters/01-architecture.md), [2](chapters/02-claude-md-memory.md), [4](chapters/04-permissions.md), [7](chapters/07-hooks.md). Read the others only when their **Read when** condition (TOC above, or chapter frontmatter) matches the project.
3. Apply configuration in chapter order: CLAUDE.md → permissions → plugins/MCP → hooks → skills/subagents. Use the chapter templates verbatim; adapt only project-specific values (commands, paths, branch names), and omit template sections that don't apply to the project type (a docs-only repo has no test or typecheck commands).
4. Rules that must always hold (formatting, protected files, protected branches) go into hooks, not CLAUDE.md prose — hooks are enforced, prose is advisory.
5. Verify what is checkable immediately: settings files parse as valid JSON, hook commands exit correctly when fed sample stdin (test both the pass and the block path), referenced scripts exist, templates landed where intended. Then ask the user to confirm in a **fresh session** — `/context` (Memory files section lists the CLAUDE.md and rules actually loaded; nothing oversized), `/permissions` (rules registered, correct source file), `/hooks` (hooks registered) — because these commands reflect config loaded at session start, so the configuring session cannot observe its own output with them. `/doctor` (and `/doctor prompt-audit`, 2.1.283+) reviews the result for derivable content and outdated prompting patterns.
6. Expect harness guardrails: sessions start in **auto mode** by default (2.1.283+), where a classifier **blocks** risky actions instead of prompting — writing settings files that grant `allow` rules, and pushing to protected branches, are typically blocked for user review. This is expected — present the proposed content to the user and continue after approval; do not retry the blocked call unchanged.

**Overlap with the official `claude-code-setup` plugin:** it analyzes a codebase and recommends hooks, skills, MCP servers, and subagents ([Ch. 5](chapters/05-plugins.md)). Running it first is a fine baseline; this guide additionally covers permission policy, CLAUDE.md content rules, documentation structure, and fresh-session verification.

**Boundaries:**

| Always | Ask the user first | Never |
|--------|--------------------|-------|
| Compare each chapter's `claude_code_version` to the installed `claude --version`; if the CLI is newer, re-verify changed behavior against the [official docs](https://code.claude.com/docs) before applying | Overwriting an existing CLAUDE.md, settings file, or hook | Put secrets or credentials in CLAUDE.md, settings files, or committed MCP configs |
| Keep CLAUDE.md lean — only facts Claude can't infer from the code (Ch. 2 rubric) | Installing plugins or MCP servers | Enable `bypassPermissions` or weaken existing deny rules |
| Prefer each chapter's single recommended default; deviate only for a stated project-specific reason | Adding `allow` rules broader than the Ch. 4 template | Delete existing project configuration |

---

## Why This Order?

1. **Foundation first** — CLAUDE.md, rules, and permissions define *what Claude always knows* and *what it can never do*. They cost nothing to set up, apply universally, and prevent mistakes from the start.
2. **Core tooling second** — plugins, MCP servers, and hooks are *infrastructure*. Install plugins before writing custom skills or agents, because plugins often bundle those. Hooks enforce automation that Claude cannot "forget."
3. **Project-specific third** — custom skills, subagents, and multi-agent setups fill gaps not covered by plugins.
4. **Advanced workflows last** — context management, parallel work, and CI/CD are refinements on a solid foundation.

## Quick-Start Checklist (15 minutes)

1. `claude` in your repo → `/init` (or `CLAUDE_CODE_NEW_INIT=1 claude` for the interactive flow) → [Ch. 2](chapters/02-claude-md-memory.md)
2. Set permissions in `.claude/settings.json`; run `/fewer-permission-prompts` after a few sessions → [Ch. 4](chapters/04-permissions.md)
3. Install your language's LSP plugin: `/plugin install typescript-lsp@claude-plugins-official` → [Ch. 5](chapters/05-plugins.md)
4. Add the auto-format + branch-protection hooks → [Ch. 7](chapters/07-hooks.md)
5. Learn four habits: **give Claude a way to verify its work** (a check in the prompt, a `/goal` condition, or a Stop hook — the official best-practices page opens with this), **plan mode** (`Shift+Tab`) when the change spans files or the approach is unclear ("if you could describe the diff in one sentence, skip the plan"), `/code-review` before PRs, `/rewind` instead of fighting a broken state → [Ch. 4](chapters/04-permissions.md), [Ch. 7](chapters/07-hooks.md), [Ch. 8](chapters/08-skills.md), [Ch. 11](chapters/11-context-management.md)

## What's New in the October 19, 2026 Update (2.1.221–2.1.303)

Re-verified every chapter against the official docs, the changelog (70 releases), live registries, and Anthropic's 2026 guidance posts. Five defaults that a self-configuring agent acts on had flipped since July; four shipped samples were broken. The meaningful changes:

| Area | Change | See |
|------|--------|-----|
| **Claude 5.5 family** | `opus` → **Opus 5.5** (2.1.280), `sonnet` → Sonnet 5.5 (2.1.284), `haiku` → Haiku 5.5 (2.1.293), `fable`/`best` → Fable 5.1 (2.1.257), all with 1M context; **Opus 5.5 is the default on every plan and provider** except Microsoft Foundry (Sonnet 4.5). Effort defaults to `medium` on 5.5 models; `ultracode` is now an on/off toggle | [Ch. 15](chapters/15-reference.md#model-configuration) |
| **Auto mode is the starting mode** | On every plan and provider since 2.1.283 (Pro/Max/Team since 2.1.228). Broad allow rules (`Bash(*)`, `Agent`, package-manager `run`) are suspended in auto mode; the official human checkpoint is `permissions.ask` on `git push` / `gh pr create` — added to the template. New `--permission-prompts none`, `--restricted`, `blockReadsOutsideWorkingDirectories`, server-side classifier | [Ch. 4](chapters/04-permissions.md) |
| **AGENTS.md read natively** | With no CLAUDE.md, Claude Code reads AGENTS.md (2.1.277; all providers 2.1.281); modes via `/config` → Project instructions. Import/symlink workarounds are now fallbacks only | [Ch. 2](chapters/02-claude-md-memory.md) |
| **CLAUDE.md guidance** | Templates rewritten per Anthropic's 2026 posts: lightweight, gotchas over exhaustive rules, define "done" and when to stop, reference a verification skill, no "think hard" lines; `/doctor prompt-audit` (2.1.283) audits instructions for old-model patterns | [Ch. 2](chapters/02-claude-md-memory.md) |
| **Rules load on write/edit** | Path-scoped rules and nested CLAUDE.md now load on Read, Write, Edit, and Bash single-file views (2.1.288/2.1.293); out-of-tree symlinked rules need approval and path-scoped ones never load that way | [Ch. 3](chapters/03-rules.md), [Ch. 1](chapters/01-architecture.md) |
| **Hooks** | 33 events (`PreModelSwitch`/`PostModelSwitch`, 2.1.251); handler fields `if`, `timeout`, `onFailure: "block"` (2.1.295), `async`, exec form; branch-protection sample now reads the stdin `cwd` (the old one blocked commits on feature branches inside worktrees); prompt/agent samples use the real `{ok, reason}` schema; chat webhooks via `command`, not `http` | [Ch. 7](chapters/07-hooks.md) |
| **Subagents** | Model order is per-spawn → frontmatter → `CLAUDE_CODE_SUBAGENT_MODEL` (a default since 2.1.251; `_FORCE=1` to override); the 200-per-session cap is gone (2.1.224); forks on by default everywhere (2.1.302); `omitClaudeMd`, `autoCompactWindow`, `effort` | [Ch. 9](chapters/09-subagents.md) |
| **MCP** | Protocol 2026-07-28 / v2 runtime by default; per-server `timeout` (not `request_timeout_ms`); `claude mcp login`; `mcp__<server>__*` exact matching (2.1.299); Haiku 4.5+ supports tool search; prefer official `context7`/`playwright` plugins and CLI tools over hand-added servers | [Ch. 6](chapters/06-mcp.md) |
| **Plugins** | 13 LSP plugins (`liquid-lsp`), corrected binaries; `/reload-plugins` mostly unnecessary; new official `claude-code-setup`, `claude-security`; claude.ai skill/plugin sync; mods (2.1.287) widen the security note | [Ch. 5](chapters/05-plugins.md) |
| **Skills** | `/review` is an alias of `/code-review` (2.1.223); `/verify` now runs the app and a project skill named `verify` auto-runs before commits (2.1.286); new frontmatter fields; `/skill-doctor`, `/skills`; Agent Skills portability note | [Ch. 8](chapters/08-skills.md) |
| **Workflows & teams** | Size guideline `medium` = <10 agents, Pro defaults to `small` (2.1.271); workflow subagents follow normal permission rules; A2A v1.0.1 under the Agentic AI Foundation, still no native support | [Ch. 10](chapters/10-agent-teams-networks.md) |
| **New Ch. 17** | Cloud sessions (`claude --cloud`, Projects, `/autofix-pr`), what a cloud VM gets from your repo, Routines (`/schedule`) and Desktop scheduled tasks, cross-session messaging (on by default, 2.1.224+), channels | [Ch. 17](chapters/17-cloud-sessions-routines.md) |
| **Context** | Idle compaction (2.1.299), `/autocompact`, what survives compaction (plan file, invoked skill bodies, auto memory), `/rewind` summarize options | [Ch. 11](chapters/11-context-management.md) |
| **CI** | GitHub Actions samples replaced with the official workflows (`permissions:`, `--comment` + inline-comment tool allowlist); `-p` may start in auto mode (2.1.285); `--bare` reads no OAuth credentials (2.1.286); Code Review product vs. the action | [Ch. 13](chapters/13-editors-cicd.md) |
| **Vercel** | The marketplace `vercel` plugin is `vercel/vercel-plugin` (33 skills, `/vercel-plugin:*`); agent-skills directory names corrected | [Ch. 14](chapters/14-vercel.md) |
| **Dropped as unverifiable** | VS Code multi-root note, `rm -rf ~/.claude/plugins/cache` recipe, `/clear` aliases, `add-skill` deprecation, Vercel "docs tools work without auth", third-party star counts (replaced by "active as of October 2026") | — |

Process change: every edit in this revision is backed by a verbatim quote from a dated docs snapshot or the changelog, hook samples are executed against pass/block fixtures, and GitHub Actions samples are checked against `action.yml` — see the [`verify-guide` skill](.claude/skills/verify-guide/SKILL.md).

### Earlier revisions (July 2026 and before)

July 3–28, 2026 (2.1.201–2.1.220): chapter split, tool search made MCP budgets obsolete, `/fork`/`/branch`/`/subtask` naming settled, auto mode GA on all providers, dynamic workflows and `ultracode`, `claude -w` worktrees, `claude-code-action@v1`. Corrections made then and still in force: `@playwright/mcp` (not `@anthropic/mcp-server-playwright`), `uvx mcp-server-fetch` (no npm fetch server), `@modelcontextprotocol/server-postgres` archived, settings key `disabledMcpjsonServers`, renamed repos `affaan-m/ECC` and `ruvnet/ruflo`, and the blocking-hook shell pattern (`exit 2` at top level, never inside a piped group). Full history: `git log`.

## Sources

Every chapter ends with links to the official documentation pages it was verified against. Primary sources:

- [Claude Code documentation](https://code.claude.com/docs) (start at [best practices](https://code.claude.com/docs/en/best-practices) and the [features overview](https://code.claude.com/docs/en/features-overview))
- [Official changelog](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md)
- [Official plugin catalog](https://claude.com/marketplace/plugins) · [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official) · [anthropics/skills](https://github.com/anthropics/skills)
- [Claude Agent SDK](https://code.claude.com/docs/en/agent-sdk/overview) · [claude-code-action](https://github.com/anthropics/claude-code-action)

Third-party claims (packages, marketplaces, community repos) were checked against live npm/PyPI/GitHub state on 2026-10-19; each carries its source link in place. Anthropic's 2026 guidance posts (claude.dev/blog) are cited as guidance, never as behavior. When this guide and the official docs disagree, trust the docs — and please file an issue here.
