---
description: "Installing plugins: the official marketplace, the 13 per-language LSP plugins, service-integration plugins, the claude-code-setup plugin, community marketplaces, plugin security and context budget. Read before writing custom skills or agents — plugins often bundle them."
read_when:
  - "the project's language has an LSP plugin (TypeScript, Python, Rust, Go, Java, ...)"
  - "the team uses services with official plugins (GitHub, Slack, Sentry, ...)"
topics: [plugins, lsp, marketplace, service-integrations]
verified: 2026-12-02
claude_code_version: "2.1.334"
---

# Chapter 5: Plugins — Packaged Extensions

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Permissions](04-permissions.md) · **Next:** [MCP Servers](06-mcp.md)

Plugins bundle skills, hooks, agents, MCP servers, LSP servers, and (since 2.1.287) **mods** — JavaScript that runs inside Claude Code — into installable packages. Some interface features now ship as **built-in plugins** you can turn off in `/plugin` (2.1.333+: the terminal progress bar, `/radio`, spinner tips, the tab title's busy mark). **Install plugins before creating custom skills, agents, or hooks** — plugins often provide these out of the box.

## Installation

Plugins are managed with `/plugin` inside a session (interactive UI with **Discover / Installed / Marketplaces / Errors** tabs, plus **Built-in** for built-in plugins since 2.1.333 (per the changelog; the docs CLI reference still points to the Installed tab) and **Stats** via `/plugin stats` where `/skill-doctor` is available) or with `claude plugin ...` from the shell:

```
/plugin                                         # interactive manager
/plugin install <plugin-name>@<marketplace>     # opens the details pane, then asks for a scope
/plugin install <plugin-name> --marketplace <owner/repo|url>   # add the marketplace on the fly (2.1.275+; shell form 2.1.292+)
/plugin list [--enabled|--disabled]             # list installed
/plugin enable|disable <name>@<marketplace>     # toggle without uninstalling
/plugin uninstall <name>@<marketplace>          # remove
/plugin marketplace add <owner/repo|url|path>   # add a catalog
/plugin marketplace update <name>               # refresh a catalog
```

Changes made in `/plugin` take effect when you close the panel (2.1.268+); `/reload-plugins` is still needed after a shell install into a running session, a background auto-update (`Plugin updated: <name> · Run /reload-plugins to apply`), a synced-plugin change, or on-disk edits to a plugin; use `/reload-plugins --force` when Claude Code postponed activation to protect the prompt cache.

Scopes: **user** (all your projects — default), **project** (the `enabledPlugins` entry is committed in `.claude/settings.json`; it *enables* the plugin for collaborators, each of whom still runs the install once on their machine), **local** (this repo, just you). Local overrides project overrides user.

Before installing, the details pane shows — for official-marketplace plugins only — the plugin's **Context cost** (two estimates: **Every turn** and **When invoked**) and **Last updated**, and for every plugin a **Will install** inventory of its commands/agents/skills/hooks/servers — review these; they're your budget controls. The estimates appear when you open the plugin by naming its marketplace or from the Marketplaces tab, not from the Discover list.

From the shell: `claude plugin install <name>@<marketplace> --scope project`, `claude plugin list --json`, `claude plugin validate <dir>` (structure, hooks, `.mcp.json` entries), `claude plugin configure <name>@<marketplace>` (the plugin's declared `userConfig` options; a bundled MCP server's own settings go through `plugin install --config` or `/plugin` → Configure), `claude plugin eval` (2.1.269+, scored eval suites). A plugin's `plugin.json` can declare the Claude Code versions it works on (`"engines": { "claude-code": "<semver range>" }`, 2.1.323+ — outside the range it is not installed, updated, or loaded) and `optionalDependencies` (2.1.331+), so a plugin that isn't installed, updated, or loaded may be outside its `engines` range — check `/plugin` → Errors. On a machine where no interactive session has run yet, the official marketplace isn't registered: scripts must run `claude plugin marketplace add anthropics/claude-plugins-official` first.

Plugins and skills enabled on your claude.ai account **sync into terminal sessions** signed in with that account (2.1.275+ per the changelog; the docs page says 2.1.273), appearing as `<name>@synced`; opt out with `syncClaudeAiPlugins: false` / `syncClaudeAiSkills: false`. The same account-level plugins are what a cloud session loads ([Ch. 17](17-cloud-sessions-routines.md)).

## Official Anthropic Marketplace

`claude-plugins-official` is **registered automatically** on your first interactive session — no marketplace add needed:

```
/plugin install <plugin-name>@claude-plugins-official
```

Browse at [claude.com/marketplace/plugins](https://claude.com/marketplace/plugins) (install counts, "Anthropic verified" badge) or `/plugin` → Discover. If a plugin reports "not found", run `/plugin marketplace update claude-plugins-official`.

### Code intelligence (LSP) — must-have

LSP plugins give Claude **automatic diagnostics after every edit** (it sees and fixes type errors in the same turn) and a read-only `LSP` tool for go-to-definition and find-references. The official marketplace lists 13 languages; use the exact plugin names in the table (some are named after the language, some after the server). Each requires the language-server binary on the `$PATH` of the shell you start `claude` from. Not available in cloud sessions.

| Language | Plugin | Binary required |
|----------|--------|-----------------|
| TypeScript / JavaScript | `typescript-lsp` | `typescript-language-server` (`npm install -g typescript-language-server typescript`) |
| Python | `pyright-lsp` | `pyright-langserver` |
| Rust | `rust-analyzer-lsp` | `rust-analyzer` |
| Go | `gopls-lsp` | `gopls` |
| C/C++ | `clangd-lsp` | `clangd` |
| Java | `jdtls-lsp` | `jdtls` |
| C# | `csharp-lsp` | `csharp-ls` |
| Kotlin | `kotlin-lsp` | `kotlin-lsp` |
| Lua | `lua-lsp` | `lua-language-server` |
| PHP | `php-lsp` | `intelephense` |
| Ruby | `ruby-lsp` | `ruby-lsp` |
| Swift | `swift-lsp` | `sourcekit-lsp` |
| Liquid (Shopify) | `liquid-lsp` (maintained by Shopify) | `shopify` CLI |

```
/plugin install typescript-lsp@claude-plugins-official
```

If the binary is already on your `PATH` and the plugin isn't installed, Claude Code offers it in an **LSP plugin recommendation** dialog after the first matching edit (once per session; "Never for this plugin" stops it for that plugin; "Disable all" or five ignored dialogs stop it for every plugin — reset via the `lspRecommendation*` keys in `~/.claude.json`). Confirm the server works by asking Claude to introduce and fix a type error: a `Found N new diagnostic issues` line should appear; otherwise `/plugin` → Errors shows `Executable not found in $PATH`.

For languages not covered, write a plugin with an `.lsp.json` (see [plugin components](https://code.claude.com/docs/en/plugins/components#lsp-servers)) or try the community marketplace [`boostvolt/claude-code-lsps`](https://github.com/boostvolt/claude-code-lsps) (third-party; repository live, last pushed October 2026):

```
/plugin marketplace add boostvolt/claude-code-lsps
/plugin install <lsp-name>@claude-code-lsps      # names are the server's, e.g. vtsls, pyright, intelephense
```

### Highly recommended official plugins

All names below verified against the live official marketplace (December 2026):

| Plugin | Purpose |
|--------|---------|
| **claude-code-setup** | Analyzes a codebase and recommends tailored hooks, skills, MCP servers, and subagents — Anthropic's own take on part of what this guide does. Run it first; use this guide for the permission policy, hook patterns, docs structure, and fresh-session verification it doesn't cover |
| **frontend-design** | "Create distinctive, production-grade frontend interfaces with high design quality"; avoids generic AI aesthetics |
| **feature-dev** | Feature development workflow with specialized agents for codebase exploration, architecture design, and quality review |
| **security-guidance** / **claude-security** | Reviews each change for common vulnerabilities (`security-guidance`); deep, effort-tiered vulnerability scanning with challenged findings and targeted patches (`claude-security`) |
| **commit-commands** | Git workflows: commit, push, PR creation (`/commit-commands:commit`) |
| **pr-review-toolkit** | Specialized agents for reviewing pull requests |
| **code-review** / **code-simplifier** | Review workflows (much of this is also bundled in Claude Code as `/code-review` / `/simplify`) |
| **mcp-server-dev** / **plugin-dev** / **agent-sdk-dev** / **skill-creator** / **hookify** | Toolkits for building your own MCP servers, plugins, SDK agents, skills, and hooks |
| **explanatory-output-style** / **learning-output-style** | Alternative response styles |
| **superpowers** | Third-party (obra) suite in the official marketplace, pinned to a commit: brainstorming, subagent-driven development with built-in code review, systematic debugging, red/green TDD. `/plugin install superpowers@claude-plugins-official` |
| **claude-md-management**, **code-modernization**, **ralph-loop**, **session-report** | Situational utilities — browse `/plugin` → Discover |

### Service integrations

The official marketplace also carries integration plugins that bundle pre-configured MCP servers — install these instead of hand-configuring MCP for these services:

- **Source control:** `github`, `gitlab`
- **Project management:** `atlassian` (Jira/Confluence), `asana`, `linear`, `notion`
- **Design:** `figma` · **Infra:** `vercel`, `firebase`, `supabase`, `terraform` · **Comms:** `slack`; `telegram` and `discord` are **channel** plugins (messaging bridges that push events into a session started with `--channels` — [Ch. 17](17-cloud-sessions-routines.md)) · **Monitoring:** `sentry`
- **Tooling servers:** `context7` (hosted docs lookup), `playwright` (browser automation), `serena` (semantic code analysis), `laravel-boost`

**Important:** after installing a service plugin, check `/mcp` before adding a separate MCP server for the same service — the plugin usually already provides it.

## Community Marketplaces

- **`anthropics/claude-plugins-community`** — third-party plugins their authors submitted to Anthropic, nearly all pinned to commit SHAs. Not registered until you add it: `/plugin marketplace add anthropics/claude-plugins-community`, then `install <name>@claude-community`.
- **`obra/superpowers-marketplace`** — the author's own marketplace for Superpowers and its companion plugins (`superpowers-chrome`, `episodic-memory`, `superpowers-lab`, …). Default: install `superpowers@claude-plugins-official` (table above). Escape hatch for the companions or the author's latest: `/plugin marketplace add obra/superpowers-marketplace` then `/plugin install <name>@superpowers-marketplace`. Active as of December 2026.
- **`affaan-m/ECC`** (formerly `everything-claude-code`; active as of December 2026) — self-described as "the agent harness performance optimization system": skills, instincts, memory, security. Powerful but heavyweight; cherry-pick rather than installing everything.

**Security note (official):** a plugin can execute arbitrary code with your user privileges — not only its hooks: **monitors** run as background shell commands, **mods** run JavaScript inside Claude Code and can change what tool calls do, each enabled plugin's `bin/` is added to the Bash tool's `PATH`, and hooks, monitors, MCP and LSP servers all run **outside the sandbox**. When auto-update is on for a marketplace, updates can change reviewed files on disk: it is on by default for Anthropic's official marketplaces (except `knowledge-work-plugins` and `first-party-plugins`, which default to off) and marketplaces added from claude.ai, off for every other marketplace, and set per marketplace by the toggle under `/plugin` → Marketplaces or `autoUpdate` on its `extraKnownMarketplaces` entry. Only install from sources you trust; check the "Will install" inventory first. Anthropic's security guide puts it this way: "MCP servers, plugins, skills, subagent definitions, and a repository's CLAUDE.md file are dependencies too, and they deserve the review you give a package" — they reach the agent as soon as they load. Orgs restrict sources via `strictKnownMarketplaces` / `blockedMarketplaces`, pre-install via `extraKnownMarketplaces` + `enabledPlugins`, and add a `pluginTrustMessage`. Admins: the 2.1.331 changelog announces that marketplaces in **managed** `extraKnownMarketplaces` will auto-update by default in a release on or after 2026-11-30 — set `"autoUpdate": false` on an entry to opt it out.

## Plugin Budget

- Every enabled plugin's skills/instructions cost context each turn — the **Context cost** figures in `/plugin` make this visible per plugin. Keep only what you use.
- `/plugin` → Installed shows a **"Not used recently"** group — audit it periodically; `/doctor` lists user-installed skills, MCP servers and plugins that went unused and recommends disabling them; `claude plugin details <name>` and `/skill-doctor` show context cost.
- Plugin MCP servers are cheap by default thanks to [tool search](06-mcp.md#tool-search--the-default); activating a plugin mid-session may invalidate the prompt cache (Claude Code warns and waits for `/reload-plugins --force`).

## Post-Installation Checklist

1. `/plugin list` — see what's installed and enabled
2. Note which skills are already covered (TDD, review, commits, …)
3. `/mcp` — note which MCP servers plugins already provide
4. Only create custom skills/agents ([Chapters 8](08-skills.md)–[9](09-subagents.md)) for the gaps

---

**Sources:**
- [Plugins overview](https://code.claude.com/docs/en/plugins/overview) · [Install and manage plugins](https://code.claude.com/docs/en/plugins/install) · [Anthropic marketplaces](https://code.claude.com/docs/en/plugins/anthropic-marketplaces) · [Code intelligence plugins](https://code.claude.com/docs/en/plugins/code-intelligence) · [Plugin security](https://code.claude.com/docs/en/plugins/security) · [Troubleshoot plugins](https://code.claude.com/docs/en/plugins/troubleshooting) (official)
- [How plugins load — synced plugins, when auto-update runs](https://code.claude.com/docs/en/plugins/loading) · [Manifest reference (`engines`)](https://code.claude.com/docs/en/plugins/manifest-reference) · [Plugin dependencies](https://code.claude.com/docs/en/plugins/dependencies) · [Changelog](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md) (2.1.331 managed auto-update notice, 2.1.333 Built-in tab) (official)
- Guidance (not behavior): [The enterprise guide to securing coding agents](https://claude.com/resources/articles/enterprise-guide-to-securing-coding-agents) (November 2026)
- [Official plugin catalog](https://claude.com/marketplace/plugins) · [anthropics/claude-plugins-official](https://github.com/anthropics/claude-plugins-official)
- [obra/superpowers-marketplace](https://github.com/obra/superpowers-marketplace) · [boostvolt/claude-code-lsps](https://github.com/boostvolt/claude-code-lsps) · [affaan-m/ECC](https://github.com/affaan-m/ECC)

**Next:** [Chapter 6: MCP Servers →](06-mcp.md)
