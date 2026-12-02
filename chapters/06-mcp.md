---
description: "MCP servers: tool search (deferred loading), transports and the 2026-07-28 protocol, scopes, OAuth from the shell, timeouts, MCP tasks and skills served by MCP servers, and registry-verified server recommendations (prefer official plugins and CLI tools). Read when the project needs external services that plugins don't cover."
read_when:
  - "project needs external services: databases, browsers, issue trackers, documentation, deployment platforms"
  - "an MCP server misbehaves or its tools seem missing"
topics: [mcp, tool-search, transports, scopes, servers, mcp-tasks, mcp-skills]
verified: 2026-12-02
claude_code_version: "2.1.334"
---

# Chapter 6: MCP Servers — External Service Connections

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Plugins](05-plugins.md) · **Next:** [Hooks](07-hooks.md)

MCP (Model Context Protocol) connects Claude to external services — issue trackers, databases, deployment platforms, monitoring, documentation.

**Before adding MCP servers**, check two cheaper options:

1. **A CLI tool.** Official guidance: "Tools like `gh`, `aws`, `gcloud`, and `sentry-cli` are still more context-efficient than MCP servers because they don't add any per-tool listing", and for a CLI Claude hasn't seen before, "pointing it at `--help` is enough".
2. **An installed [plugin](05-plugins.md).** The official `github`, `linear`, `figma`, `vercel`, `supabase`, `sentry`, `slack`, `context7`, `playwright`, `serena`, … plugins bundle pre-configured MCP servers. Servers you added as claude.ai **connectors** are also available automatically when you are signed in with that account (`disableClaudeAiConnectors: true` turns that off).

## Tool Search — the default

Tool search is **enabled by default**: MCP tool definitions are *deferred* — only tool names and server instructions load at session start, and Claude discovers full tool schemas on demand. Adding more servers has minimal impact on your context window, and there is no fixed per-server tool cap.

Older advice like "context shrinks from 200K to 70K with too many MCPs" or "keep under 80 tools" is **obsolete** for default setups. The practical limit is your overall context budget (`/context`).

Configuration (env var `ENABLE_TOOL_SEARCH` or settings `env`):

| Value | Behavior |
|-------|----------|
| (unset) | All MCP tools deferred, loaded on demand (default). Falls back to upfront loading on models older than Opus 4 / Sonnet 4 (older than 4.5 on Google Cloud's Agent Platform — Agent Platform defers since 2.1.221) and on Microsoft Foundry deployments hosted on Azure |
| `true` | Same as unset, with the same fallbacks |
| `auto` / `auto:N` | Load upfront while definitions total under 10% (or N%) of the context window; at the threshold tool search turns on, and those tools can stay deferred even if the total later drops below it |
| `false` | Load everything upfront (old behavior) |

**Behind a gateway.** Tool search is also on by default when `ANTHROPIC_BASE_URL` points to a gateway (2.1.304+; before that it was off there unless `ENABLE_TOOL_SEARCH` was set). The gateway must forward `defer_loading` tool fields and `tool_reference` blocks; since 2.1.305 a `400` or `422` is retried without tool search and the tools load upfront instead. Set `ENABLE_TOOL_SEARCH=false` if the gateway can never forward them.

**Forced off:** `CLAUDE_CODE_DISABLE_EXPERIMENTAL_BETAS` keeps tool search off regardless of `ENABLE_TOOL_SEARCH` (an organization can keep it on through managed settings, 2.1.227+), and it is off in sessions that get the HIPAA configuration. Denying the `ToolSearch` tool (`permissions.deny`) also loads MCP tools upfront.

Tool search works on Opus 4, Sonnet 4, **Haiku 4.5** and all later models. Per-server knobs: `"alwaysLoad": true` for a server whose tools Claude needs every turn (startup then waits up to 5 s for it); `"alwaysLoad": false` (2.1.287+) keeps even author-marked tools deferred. Claude sees server instructions and upfront-loaded tool descriptions only up to 4,096 characters, and deferred tool descriptions up to 16,384 (split caps since 2.1.295; the shorter one was 2,048 before 2.1.296) — put the searchable words first; `CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH` replaces both limits (2.1.280+).

## Adding Servers

```bash
# HTTP transport (recommended for remote/hosted servers; supports OAuth)
claude mcp add --transport http <name> <url>
claude mcp add --transport http notion https://mcp.notion.com/mcp

# Local stdio server ( -- separates Claude's flags from the server command)
claude mcp add --transport stdio <name> -- npx -y <package>
claude mcp add --env AIRTABLE_API_KEY=YOUR_KEY --transport stdio airtable \
  -- npx -y airtable-mcp-server

# JSON form (for ws or copied configs; `streamable-http` is accepted as alias for `http`; `-` reads the JSON from stdin, 2.1.327+)
claude mcp add-json <name> '{"type":"http","url":"https://mcp.example.com/mcp"}'

# Manage
claude mcp list          # includes ⏸ Pending approval for unapproved project servers
claude mcp get <name>
claude mcp remove <name>
claude mcp login <name> [--no-browser]   # run a server's OAuth flow from the shell (needed before -p/SDK runs)
```

Inside a session: `/mcp` shows status, tool counts, and handles **OAuth authentication** (a remote server you have used before can show `cached … · connects on first use` — that is normal, not a failure); `/mcp enable|disable <server>|all` toggles connections; `/mcp reconnect <server>` or `/mcp reconnect all` (2.1.284+) fixes dropped or unauthenticated servers. Remote servers that drop mid-session are retried 5 times with exponential backoff from 1 s; after that an interactive session may keep retrying in the background "for up to about a day" (the notification says `still retrying`), and `-p`/SDK runs continue without the server's tools while retrying an HTTP or SSE server for about half an hour, or about a day for some servers; a first connection that fails with a transient HTTP/SSE error is retried 3 times (not auth errors, 404s, or WebSocket servers). A stdio server whose process exits is not auto-reconnected in an interactive session (it is marked failed — use `/mcp` → **Reconnect**); in `-p` and Agent SDK runs it is started again the next time Claude calls one of its tools. SSE transport is deprecated — prefer HTTP (an `http` entry falls back to a server that only speaks legacy HTTP+SSE, 2.1.265+). When a server fails to connect, `/mcp` and `claude mcp list` show the HTTP status and error text.

**Protocol version.** Claude Code negotiates MCP protocol revision **2026-07-28** by default (v2 client runtime; since 2.1.232 on installs that fetch feature flags, 2.1.274 on Bedrock/Vertex/Foundry/telemetry-off installs, 2.1.292 for stdio servers). Opt out per install with `MCP_PROTOCOL_NEGOTIATION=legacy`, which keeps every server on the earlier handshake. The old v1 client is removed: since 2.1.323 `MCP_SDK_GENERATION=v1` runs the v2 client in a compatibility mode (earlier handshake, relaxed OAuth sign-in checks) rather than a separate runtime (changelog; the docs page still describes two runtimes). The 2026-07-28 spec removes protocol-level sessions and the `initialize` handshake and deprecates Roots, Sampling, Logging, the HTTP+SSE transport, and OAuth Dynamic Client Registration (minimum twelve-month deprecation window) — relevant if you maintain your own server.

**Timeouts.** Per-server `"timeout"` (milliseconds, ≥1000; in `.mcp.json` or `--mcp-config`) is the wall-clock limit per tool call and overrides `MCP_TOOL_TIMEOUT`; `MCP_TIMEOUT` bounds server startup; `CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT` aborts calls that stay silent (default 5 min for remote, 30 min for stdio). Tool calls in the main conversation still running after 2 minutes move to a background task (`CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS`, 2.1.212+; not in `-p` runs unless `CLAUDE_AUTO_BACKGROUND_TASKS=1`). Tool output is capped at 25,000 tokens by default (`MAX_MCP_OUTPUT_TOKENS`). In `-p` runs, `CLAUDE_CODE_MCP_STARTUP_WAIT_MS` bounds how long the first turn waits for connecting servers (2.1.274+), and `--bare` connects **only** the servers named on the command line (2.1.286+).

**MCP tasks.** A server on the 2026-07-28 revision can answer a long call (a report export, a build) as a *task* it runs itself: Claude's call returns as soon as the server accepts the job, the footer shows a count such as `1 MCP task`, and Claude gets the result when the job ends (docs: 2.1.304+; terminal support is listed in the 2.1.319 changelog). A task on a remote server keeps running after you exit — resume the same session to follow it. `MCP_SDK_GENERATION=v1` or `MCP_PROTOCOL_NEGOTIATION=legacy` rules tasks out; `CLAUDE_CODE_DISABLE_MCP_TASKS=1` turns them off. In cloud sessions, servers from `.mcp.json` or a plugin get no tasks — add the server as a connector instead.

### Scopes

| Scope | Available in | Stored in | Shared? |
|-------|--------------|-----------|---------|
| `local` (default) | Current project only | `~/.claude.json` | No |
| `project` | Current project | `.mcp.json` in repo root | Yes — committed; teammates are prompted to approve after trusting the workspace (a cloned repo cannot approve its own servers). Approvals match the server's exact name (2.1.323+): an approval entry spelled differently asks again |
| `user` | All your projects | `~/.claude.json` | No |

```bash
claude mcp add --transport http notion --scope project https://mcp.notion.com/mcp
claude mcp reset-project-choices    # re-prompt for .mcp.json approvals
```

Precedence when the same server is defined in several places: local > project > user > plugin-provided > claude.ai connectors (in `claude -p`, Agent SDK, and VS Code sessions connectors rank above plugin-provided servers); an org-provided `managedMcpServers` entry outranks all of them. The three scopes are matched by name; plugins and connectors are matched by endpoint, so one pointing at the same URL or command as an enabled server counts as a duplicate.

### Skills from MCP servers (public beta)

A server can ship [skills](08-skills.md) alongside its tools (docs: 2.1.331+; listed in the 2.1.332 changelog). Anthropic's November 2026 post notes that such skills "update with the server, so developers can ship tools and guidance together and users have nothing separate to install" — this guide's recommendation, on that basis: where a service provides them, prefer them over hand-written usage notes in CLAUDE.md. They appear in the `/` menu and `/skills` as `<server>:<skill>` (`claude_ai_<Name>:…` for a connector, `plugin_<plugin>_<server>:…` for a plugin server). In auto mode the classifier decides whether a skill loads; in Manual or `acceptEdits` mode you are prompted (**Allow this version** holds until the server changes the skill's files). Requirements: a Fable model, or Opus 4.8, Sonnet 5, Haiku 5.5 or later, and a direct connection to Anthropic with feature-flag fetching on. Availability by login: on with `/login` on Pro, Max, or Ultra; off on Team and Enterprise until the organization turns them on; still rolling out (off for now) with an API key or a Console login. Not supported in cloud sessions, `claude -p`, GitHub Actions, or the Agent SDK, nor with cloud providers, a custom `ANTHROPIC_BASE_URL`, `apiKeyHelper`/`ANTHROPIC_AUTH_TOKEN`, or HIPAA / zero-data-retention organizations — so do not make a project workflow depend on them yet.

## Which Servers to Add (verified December 2026)

### Tier 1: broadly useful

| Need | Recommended | Install |
|------|-------------|---------|
| Current library docs (**Context7**, Upstash) | The official `context7` plugin — it connects to the hosted `https://mcp.context7.com/mcp` endpoint, no Node/npx needed; it works anonymously, and `CONTEXT7_API_KEY` raises the rate limits | `/plugin install context7@claude-plugins-official` — escape hatch: `claude mcp add --transport stdio context7 -- npx -y @upstash/context7-mcp` (npm 4.9.2, still published) |
| Browser automation / E2E (**Playwright**, Microsoft) | The official `playwright` plugin, which wraps `@playwright/mcp` | `/plugin install playwright@claude-plugins-official` — escape hatch: `claude mcp add --transport stdio playwright -- npx -y @playwright/mcp@latest` (npm 0.0.86) |

> The Playwright MCP package is **`@playwright/mcp`**; a package named `@anthropic/mcp-server-playwright` does not exist on npm (re-checked 2026-12-02).

### Tier 2: add when needed

| Server | Notes |
|--------|-------|
| **GitHub** | Install the `gh` CLI first — the official recommendation; the `github` **plugin** adds the MCP server when you need its tools (its server entry reads a token from `GITHUB_PERSONAL_ACCESS_TOKEN`) |
| **Fetch** | Usually unnecessary: Claude has a built-in WebFetch tool. The reference server is **Python-only**: `claude mcp add --transport stdio fetch -- uvx mcp-server-fetch` (PyPI, current). The npm package `@modelcontextprotocol/server-fetch` does not exist |
| **Databases** | The archived `@modelcontextprotocol/server-postgres` is unmaintained — don't use it. The docs' own example is DBHub with a **read-only** DSN: `claude mcp add --transport stdio db -- npx -y @bytebase/dbhub --dsn "postgresql://readonly:pass@host:5432/db"`. Vendor plugins (`supabase`, …) or your ORM/CLI are equally good |
| **Code analysis** | `serena` (official plugin): semantic navigation via language servers — overlaps with [LSP plugins](05-plugins.md); pick one |
| **Component libraries** | shadcn/ui, Magic UI, … — only if your project uses them; see each project's docs |

### Tier 3: platform servers

Most platforms ship official remote MCPs with OAuth (Vercel — see [Chapter 14](14-vercel.md), Netlify, Cloudflare, Sentry, Stripe, PayPal, Notion, Linear, Asana, HubSpot, …). Prefer the vendor's official Claude Code plugin, then its official HTTP endpoint, over community stdio wrappers. Browse reviewed connectors in the [Anthropic Directory](https://claude.ai/directory); connectors added there flow into Claude Code automatically.

## Context & Hygiene Rules

1. Tool search makes idle servers cheap, but **connected servers still cost something** (names + instructions) and add attack surface — remove servers you don't use: `claude mcp remove` or `/mcp disable`. `/doctor` lists servers and plugins that went unused and recommends disabling them.
2. Reject unneeded `.mcp.json` servers from repos you clone: the settings keys are `enabledMcpjsonServers` / `disabledMcpjsonServers` (`disabledMcpServers` in `~/.claude.json` is the `/mcp` toggle state, not a setting to edit).
3. Check real costs with `/mcp` (tool counts), `/context`, and `/usage` (its attribution list shows each MCP server's share of recent usage).
4. Prefer CLI tools and native tools (Glob, Grep, Read, `gh`, Explore subagent) when they cover the job — faster and cheaper than MCP round-trips.
5. Allow rules reach only the server they name (since 2.1.299 `mcp__a` no longer allows a server named `a__b` or `a_`): write `mcp__<server>__*` with the server's whole normalized name; plugin-bundled servers are `mcp__plugin_<plugin>_<server>__*`.
6. Security: MCP servers act with *your* credentials, and their descriptions and instructions enter the context as soon as they load — Anthropic's security guide says to give them "the review you give a package". Only connect servers you trust; watch for prompt-injection via tool results (pair risky servers with permission `ask` rules or the sandbox).

## Enterprise

Admins can deploy a fixed set via `managed-mcp.json`, provide remote servers to everyone with `managedMcpServers` (2.1.259+, same entry shape as `.mcp.json`), allowlist user-added servers with `allowedMcpServers` + `allowManagedMcpServersOnly`, and block servers with `deniedMcpServers`.

---

**Sources:**
- [MCP in Claude Code (official)](https://code.claude.com/docs/en/mcp) — tool search, runtimes, timeouts, OAuth, connectors
- [Managed MCP configuration (official)](https://code.claude.com/docs/en/managed-mcp)
- [Manage costs — reduce MCP server overhead, prefer CLI tools (official)](https://code.claude.com/docs/en/costs) · [Best practices (official)](https://code.claude.com/docs/en/best-practices)
- [Changelog](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md) (2.1.304/2.1.305 tool search behind a gateway, 2.1.323 v1 client removed and exact-name approvals)
- Guidance (not behavior): [MCP servers can now ship skills, run tasks, and more](https://claude.com/resources/articles/skills-over-mcp-tasks-and-more) · [The enterprise guide to securing coding agents](https://claude.com/resources/articles/enterprise-guide-to-securing-coding-agents) (November 2026)
- [MCP specification changelog 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/changelog)
- [@playwright/mcp on npm](https://www.npmjs.com/package/@playwright/mcp) · [mcp-server-fetch on PyPI](https://pypi.org/project/mcp-server-fetch/) · [Context7](https://github.com/upstash/context7) · [DBHub](https://github.com/bytebase/dbhub)

**Next:** [Chapter 7: Hooks →](07-hooks.md)
