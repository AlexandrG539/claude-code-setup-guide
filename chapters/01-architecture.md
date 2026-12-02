---
description: "Claude Code extension layers, global vs project directory layout, loading order (including on-demand loading of nested CLAUDE.md and rules), and settings precedence. Read first — every other chapter builds on this file map."
read_when:
  - "always — core chapter, read before configuring anything"
topics: [architecture, file-layout, extension-layers, settings-precedence, context-costs]
verified: 2026-12-02
claude_code_version: "2.1.334"
---

# Chapter 1: Architecture Overview & File Layout

> Part of the [Claude Code Configuration Guide](../README.md) · **Next:** [Chapter 2: CLAUDE.md & Memory](02-claude-md-memory.md)

Claude Code has these extension layers that plug into different parts of the agentic loop:

| Layer | What It Does | When It Loads | Context Cost |
|-------|-------------|---------------|--------------|
| **CLAUDE.md** (or **AGENTS.md** when no `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` exists in cwd or above, 2.1.277+) | Persistent project context and instructions | Session start (always) | Every request |
| **Rules** | Modular guidelines, optionally path-scoped | Session start; path-scoped and nested rules when a matching file is read, written, or edited | Every request (path-scoped rules only when matched) |
| **Auto memory** | Notes Claude writes for itself per repository | Session start (first 200 lines / 25KB of MEMORY.md) | Every request |
| **Output styles** | Role, tone, and response format for a whole session (`/output-style`) | Session start and on switch | Every request (nothing for the Default style) |
| **Plugins** | Packaged bundles of skills, hooks, agents, MCP and LSP servers, output styles, mods | Session start | Varies (shown as "Context cost" in `/plugin` for official-marketplace plugins only) |
| **Skills** (merged with commands) | On-demand knowledge and invocable `/<name>` workflows | Description at start; full content when used | Low until invoked |
| **Code intelligence (LSP)** | Diagnostics after edits, symbol navigation, via a language plugin | After edits and on demand | Low; often replaces file reads |
| **Subagents** | Isolated workers with separate context windows | When spawned (background by default, except `web-fetch`; in interactive sessions Claude waits only with fork mode off, `CLAUDE_CODE_FORK_SUBAGENT=0`; in `claude -p`/SDK runs Claude may wait on its own judgment) | Zero (isolated) |
| **Agent teams** | Multiple coordinating Claude Code sessions (experimental) | When teammates are spawned | Zero in lead context, but each teammate is a full session |
| **Dynamic workflows** | Scripts that orchestrate dozens–hundreds of subagents | When triggered (`ultracode`, saved workflow) | Zero (results return as one report) |
| **Cross-session messaging** | One of your sessions sends a message to another (`SendMessage`/`ListAgents`) | When a message is sent | Zero until a message arrives |
| **Hooks** | Deterministic shell scripts (or prompt/agent/http/mcp_tool) on lifecycle events | On trigger | Zero (external) unless the hook returns output |
| **Mods** | JavaScript/TypeScript handlers inside a plugin that run *inside* Claude Code: draw panes, add commands, guard tool calls (2.1.287+) | On their events | Zero unless they inject context |
| **MCP Servers** | Connections to external services and tools | Session start, but tool definitions are **deferred by default** (tool search) | Low by default; higher with `alwaysLoad` or `ENABLE_TOOL_SEARCH=false` |
| **Artifacts** | Publish session output as a private, interactive web page on claude.ai | When Claude publishes one | — |
| **Code Mode** (experimental, opt-in, 2.1.323+) | Claude writes JavaScript that makes several tool calls in one step; changes how the auto-mode classifier and hooks see those calls | Only with `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=1` in the shell or user settings | — (see [Chapter 4](04-permissions.md#code-mode-experimental)) |

**Key principle:** CLAUDE.md, rules, and output styles are *always-on* context. Skills, subagents, and workflows are *on-demand*. Hooks and mods run *outside* the model loop. Design your setup to minimize always-on context and maximize on-demand loading.

**Commands and skills are merged.** A file at `.claude/commands/deploy.md` and a skill at `.claude/skills/deploy/SKILL.md` both create `/deploy` and work the same way. Command files accept the same frontmatter except `name` and `paths`; only skills can bundle supporting files, so prefer skills for new work. See [Chapter 8](08-skills.md).

**Name collisions resolve by scope:** skills — managed > user > project; subagents — managed > CLI flag > project > user > plugin; MCP servers — local > project > user. Hooks never override each other; every registered hook fires. Plugin skills are namespaced (`/plugin-name:skill`).

---

## File System Layout

### Global Configuration (all projects)

```
~/.claude/                    # or $CLAUDE_CONFIG_DIR
├── CLAUDE.md                 # Personal global preferences
├── settings.json             # Global hooks, permissions, env, model, sandbox, autoMode
├── commands/                 # Global slash commands (legacy location, still works)
├── skills/                   # Global skills
│   └── my-skill/
│       └── SKILL.md
├── agents/                   # Global subagents (scanned recursively)
├── rules/                    # Global rules (apply to all projects)
├── output-styles/            # Custom output styles
├── workflows/                # Saved dynamic workflows (personal)
├── plans/                    # Plan-mode plan files (configurable: plansDirectory)
├── jobs/<id>/                # Background-session state and scratch space
├── dev-mods/<session-id>/    # Mods Claude writes for you (session-only; swept after cleanupPeriodDays)
├── agent-memory/<agent>/     # Subagent memory with `memory: user`
├── projects/<project>/memory/  # Auto memory (per repository, machine-local)
└── teams/ , tasks/           # Agent-team runtime state (auto-managed)
~/.claude.json                # Written by Claude Code itself: sign-in, MCP servers, per-project trust state
```

### Project Configuration

```
your-project/
├── CLAUDE.md                 # Project instructions (committed to git)
├── AGENTS.md                 # Read instead when no CLAUDE.md, .claude/CLAUDE.md or CLAUDE.local.md exists (2.1.277+) — see Ch. 2
├── CLAUDE.local.md           # Personal local overrides (gitignored)
├── .claude/
│   ├── CLAUDE.md             # Alternative location for project instructions
│   ├── settings.json         # Project settings — hooks, permissions (committed)
│   ├── settings.local.json   # Local settings — kept at the git repo root (2.1.211+; not on Windows or outside a git repo), git-excluded when Claude Code writes it
│   ├── commands/             # Project slash commands (legacy location, still works)
│   ├── agents/               # Subagent definitions (scanned recursively)
│   ├── skills/               # Project skills
│   │   └── my-skill/
│   │       ├── SKILL.md
│   │       └── supporting-files...
│   ├── rules/                # Project rules, optionally path-scoped
│   ├── output-styles/        # Project output styles
│   ├── workflows/            # Saved dynamic workflows (shared with team)
│   ├── worktrees/            # Native worktrees from `claude -w` (add to .gitignore)
│   ├── scheduled_tasks.json  # Session-scheduled tasks kept across sessions (only when feature-flag fetching is off)
│   ├── agent-memory/<agent>/       # Subagent memory `memory: project` (committed)
│   └── agent-memory-local/<agent>/ # Subagent memory `memory: local` (gitignore it)
├── .mcp.json                 # Project-scoped MCP servers (committed)
├── .worktreeinclude          # Gitignored files (e.g. .env) to copy into each new worktree — see Ch. 12
```

Everything under `.claude/` — except `.claude/worktrees/`, the session's own plan files, a background session's `~/.claude/jobs/<id>/tmp/`, and Markdown files in the auto-memory and subagent-memory directories — (plus `.git`, `.vscode`, `.idea`, `.husky`, shell rc files, `.mcp.json`, `.claude.json`, …) is a **protected path**: writes there are never auto-approved by allow rules — see [Chapter 4](04-permissions.md#permission-modes).

### Monorepo Structure (hierarchical CLAUDE.md)

```
monorepo/
├── CLAUDE.md                 # Root: shared rules (always loaded)
├── .claude/                  # Shared config
├── apps/
│   ├── frontend/
│   │   └── CLAUDE.md         # Frontend-only rules (loads on demand in this dir)
│   └── backend/
│       └── CLAUDE.md         # Backend-only rules (loads on demand in this dir)
└── packages/
    └── shared/
        └── CLAUDE.md         # Shared package rules (loads on demand in this dir)
```

**How loading works:** Claude reads CLAUDE.md files by walking up the directory tree from the working directory (those load in full at launch, ordered root → cwd, so closer files are read last; within a directory `CLAUDE.local.md` follows `CLAUDE.md`). CLAUDE.md files in *subdirectories below* the working directory load on demand — the first time Claude **reads, writes, or edits** a file in that subdirectory, including a single-file `cat`/`head`/`sed -n`/`grep` in Bash (write/edit triggers since 2.1.288, Bash views since 2.1.293). This means backend rules never pollute frontend context and vice versa. See [Chapter 12](12-monorepo-parallel.md) for `claudeMdExcludes` and other monorepo tools.

### Loading Order and Precedence

Memory files are concatenated (broadest scope first, most specific last), not overridden:

| Scope | Location | Purpose |
|-------|----------|---------|
| Managed policy | `/etc/claude-code/CLAUDE.md` (Linux/WSL), `/Library/Application Support/ClaudeCode/CLAUDE.md` (macOS), `C:\Program Files\ClaudeCode\CLAUDE.md` (Windows) | Org-wide (admin; cannot be excluded) |
| User global | `~/.claude/CLAUDE.md` + `~/.claude/rules/*.md` | Personal defaults (all projects) |
| Project | `./CLAUDE.md` or `./.claude/CLAUDE.md` + `./.claude/rules/*.md`; or `./AGENTS.md` (or `./.claude/AGENTS.md`) when no `CLAUDE.md`, `.claude/CLAUDE.md`, or `CLAUDE.local.md` exists in cwd or above (default `claude-md-or-agents-md`, 2.1.277+) | Team-shared (committed) |
| Project local | `./CLAUDE.local.md` | Personal project overrides (gitignored) |

For **settings** (permissions, hooks, env), precedence is: managed settings → `--settings` CLI JSON → `.claude/settings.local.json` → `.claude/settings.json` → `~/.claude/settings.json`. List keys (`permissions.allow`, …) merge across levels; a deny rule at any level cannot be overridden by an allow at another level. A few security keys honor the *stricter* value from any level even over managed settings (`permissions.blockReadsOutsideWorkingDirectories: true`, `permissions.blockWritesOutsideWorkingDirectories: true` (2.1.314+), `permissions.denyInsteadOfPrompting: true` (2.1.319+) and `autoMode.classifyAllShell: true` — both only from user settings or `--settings` — `maxEffortLevel` caps, `disableClaudeAiConnectors: true`, `isolatePeerMachines: true`, `enableArtifact: false`, …), and some keys (`defaultMode: auto|bypassPermissions`, `autoMode.*`, `sandbox.filesystem.disabled`) are ignored in repository files — see [Chapter 4](04-permissions.md).

---

**Sources (official):**
- [Features overview](https://code.claude.com/docs/en/features-overview)
- [Explore the `.claude` directory](https://code.claude.com/docs/en/claude-directory) — every file Claude Code reads and where it lives
- [Memory](https://code.claude.com/docs/en/memory)
- [Settings](https://code.claude.com/docs/en/settings) — precedence and the stricter-value exceptions table
- [Permission modes — protected paths](https://code.claude.com/docs/en/permission-modes#protected-paths)
- [Mods overview](https://code.claude.com/docs/en/plugins/mods/overview) · [Code Mode](https://code.claude.com/docs/en/code-mode) · [Artifacts](https://code.claude.com/docs/en/artifacts)

**Next:** [Chapter 2: CLAUDE.md & Memory →](02-claude-md-memory.md)
