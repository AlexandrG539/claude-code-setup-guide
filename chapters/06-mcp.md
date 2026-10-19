---
description: "MCP servers: tool search (deferred loading), transports and the 2026-07-28 protocol, scopes, OAuth from the shell, timeouts, and registry-verified server recommendations (prefer official plugins and CLI tools). Read when the project needs external services that plugins don't cover."
read_when:
  - "project needs external services: databases, browsers, issue trackers, documentation, deployment platforms"
  - "an MCP server misbehaves or its tools seem missing"
topics: [mcp, tool-search, transports, scopes, servers]
verified: 2026-10-19
claude_code_version: "2.1.303"
---

# Chapter 6: MCP Servers — External Service Connections

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Plugins](05-plugins.md) · **Next:** [Hooks](07-hooks.md)

MCP (Model Context Protocol) connects Claude to external services — issue trackers, databases, deployment platforms, monitoring, documentation.

**Before adding MCP servers**, check two cheaper options:

1. **A CLI tool.** Official best practice: tell Claude to use `gh`, `aws`, `gcloud`, `sentry-cli`, and similar — "CLI tools are the most context-efficient way to interact with external services", and Claude learns unknown CLIs from `--help`.
2. **An installed [plugin](05-plugins.md).** The official `github`, `linear`, `figma`, `vercel`, `supabase`, `sentry`, `slack`, `context7`, `playwright`, `serena`, … plugins bundle pre-configured MCP servers. Servers you added as claude.ai **connectors** are also available automatically when you are signed in with that account (`disableClaudeAiConnectors: true` turns that off).

## Tool Search — the default

Tool search is **enabled by default**: MCP tool definitions are *deferred* — only tool names and server instructions load at session start, and Claude discovers full tool schemas on demand. Adding more servers has minimal impact on your context window, and there is no fixed per-server tool cap.

Older advice like "context shrinks from 200K to 70K with too many MCPs" or "keep under 80 tools" is **obsolete** for default setups. The practical limit is your overall context budget (`/context`).

Configuration (env var `ENABLE_TOOL_SEARCH` or settings `env`):

| Value | Behavior |
|-------|----------|
| (unset) | All MCP tools deferred, loaded on demand (default). Falls back to upfront loading on models older than Opus 4 / Sonnet 4 (older than 4.5 on Google Cloud's Agent Platform — Agent Platform defers since 2.1.221), on a non-first-party `ANTHROPIC_BASE_URL`, and on Microsoft Foundry hosted on Azure |
| `true` | Keep deferring even through a non-first-party `ANTHROPIC_BASE_URL` (the proxy must forward `tool_reference` blocks) |
| `auto` / `auto:N` | Load upfront while definitions fit within 10% (or N%) of the context window; defer everything once they exceed it |
| `false` | Load everything upfront (old behavior) |

Tool search works on Opus 4, Sonnet 4, **Haiku 4.5** and all later models. Per-server knobs: `"alwaysLoad": true` for a server whose tools Claude needs every turn (startup then waits up to 5 s for it); `"alwaysLoad": false` (2.1.287+) keeps even author-marked tools deferred. Claude sees server instructions and upfront-loaded tool descriptions only up to 4,096 characters, and deferred tool descriptions up to 16,384 (split caps since 2.1.295; the shorter one was 2,048 before 2.1.296) — put the searchable words first; `CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH` replaces both limits (2.1.280+).

## Adding Servers

```bash
# HTTP transport (recommended for remote/hosted servers; supports OAuth)
claude mcp add --transport http <name> <url>
claude mcp add --transport http notion https://mcp.notion.com/mcp

# Local stdio server ( -- separates Claude's flags from the server command)
claude mcp add --transport stdio <name> -- npx -y <package>
claude mcp add --env API_KEY=your-key --transport stdio airtable -- npx -y airtable-mcp-server

# JSON form (for ws or copied configs; `streamable-http` is accepted as alias for `http`)
claude mcp add-json <name> '{"type":"http","url":"https://mcp.example.com/mcp"}'

# Manage
claude mcp list          # includes ⏸ Pending approval for unapproved project servers
claude mcp get <name>
claude mcp remove <name>
claude mcp login <name> [--no-browser]   # run a server's OAuth flow from the shell (needed before -p/SDK runs)
```

Inside a session: `/mcp` shows status, tool counts, and handles **OAuth authentication**; `/mcp enable|disable <server>|all` toggles connections; `/mcp reconnect <server>` or `/mcp reconnect all` (2.1.284+) fixes dropped or unauthenticated servers. Remote servers that drop mid-session are retried 5 times with exponential backoff from 1 s (headless runs keep retrying for ~30 min); a first connection that fails with a transient HTTP/SSE error is retried 3 times (not auth errors, 404s, or WebSocket servers); stdio servers are not reconnected. SSE transport is deprecated — prefer HTTP (an `http` entry falls back to a server that only speaks legacy HTTP+SSE, 2.1.265+). When a server fails to connect, `/mcp` and `claude mcp list` show the HTTP status and error text.

**Protocol version.** Claude Code negotiates MCP protocol revision **2026-07-28** by default (v2 client runtime; since 2.1.232 on installs that fetch feature flags, 2.1.274 on Bedrock/Vertex/Foundry/telemetry-off installs, 2.1.292 for stdio servers). Opt out per install with `MCP_PROTOCOL_NEGOTIATION=legacy` or `MCP_SDK_GENERATION=v1`. The 2026-07-28 spec removes protocol-level sessions and the `initialize` handshake and deprecates Roots, Sampling, Logging, the HTTP+SSE transport, and OAuth Dynamic Client Registration (12-month window) — relevant if you maintain your own server.

**Timeouts.** Per-server `"timeout"` (milliseconds, ≥1000; in `.mcp.json` or `--mcp-config`) is the wall-clock limit per tool call and overrides `MCP_TOOL_TIMEOUT`; `MCP_TIMEOUT` bounds server startup; `CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT` aborts calls that stay silent (default 5 min for remote, 30 min for stdio). Tool calls still running after 2 minutes move to a background task (`CLAUDE_CODE_MCP_AUTO_BACKGROUND_MS`, 2.1.212+). Tool output is capped at 25,000 tokens by default (`MAX_MCP_OUTPUT_TOKENS`). In `-p` runs, `CLAUDE_CODE_MCP_STARTUP_WAIT_MS` bounds how long the first turn waits for connecting servers (2.1.274+), and `--bare` connects **only** the servers named on the command line (2.1.286+).

### Scopes

| Scope | Available in | Stored in | Shared? |
|-------|--------------|-----------|---------|
| `local` (default) | Current project only | `~/.claude.json` | No |
| `project` | Current project | `.mcp.json` in repo root | Yes — committed; teammates are prompted to approve after trusting the workspace (a cloned repo cannot approve its own servers) |
| `user` | All your projects | `~/.claude.json` | No |

```bash
claude mcp add --transport http paypal --scope project https://mcp.paypal.com/mcp
claude mcp reset-project-choices    # re-prompt for .mcp.json approvals
```

Precedence when names collide: local > project > user > plugin-provided > claude.ai connectors; an org-provided `managedMcpServers` entry outranks all of them.

## Which Servers to Add (verified October 2026)

### Tier 1: broadly useful

| Need | Recommended | Install |
|------|-------------|---------|
| Current library docs (**Context7**, Upstash) | The official `context7` plugin — it connects to the hosted `https://mcp.context7.com/mcp` endpoint, no Node/npx needed; an API key from context7.com is recommended for rate limits | `/plugin install context7@claude-plugins-official` — escape hatch: `claude mcp add --transport stdio context7 -- npx -y @upstash/context7-mcp` (npm 4.4.3, still published) |
| Browser automation / E2E (**Playwright**, Microsoft) | The official `playwright` plugin, which wraps `@playwright/mcp` | `/plugin install playwright@claude-plugins-official` — escape hatch: `claude mcp add --transport stdio playwright -- npx -y @playwright/mcp@latest` (npm 0.0.83) |

> The Playwright MCP package is **`@playwright/mcp`**; a package named `@anthropic/mcp-server-playwright` does not exist on npm (re-checked 2026-10-19).

### Tier 2: add when needed

| Server | Notes |
|--------|-------|
| **GitHub** | Install the `gh` CLI first — the official recommendation; the `github` **plugin** adds the MCP server when you need its tools |
| **Fetch** | Usually unnecessary: Claude has a built-in WebFetch tool. The reference server is **Python-only**: `claude mcp add --transport stdio fetch -- uvx mcp-server-fetch` (PyPI, current). The npm package `@modelcontextprotocol/server-fetch` does not exist |
| **Databases** | The archived `@modelcontextprotocol/server-postgres` is unmaintained — don't use it. The docs' own example is DBHub with a **read-only** DSN: `claude mcp add --transport stdio db -- npx -y @bytebase/dbhub --dsn "postgresql://readonly:pass@host:5432/db"`. Vendor plugins (`supabase`, …) or your ORM/CLI are equally good |
| **Code analysis** | `serena` (official plugin): semantic navigation via language servers — overlaps with [LSP plugins](05-plugins.md); pick one |
| **Component libraries** | shadcn/ui, Magic UI, … — only if your project uses them; see each project's docs |

### Tier 3: platform servers

Most platforms ship official remote MCPs with OAuth (Vercel — see [Chapter 14](14-vercel.md), Netlify, Cloudflare, Sentry, Stripe, PayPal, Notion, Linear, Asana, HubSpot, …). Prefer the vendor's official Claude Code plugin, then its official HTTP endpoint, over community stdio wrappers. Browse reviewed connectors in the [Anthropic Directory](https://claude.ai/directory); connectors added there flow into Claude Code automatically.

## Context & Hygiene Rules

1. Tool search makes idle servers cheap, but **connected servers still cost something** (names + instructions) and add attack surface — remove servers you don't use: `claude mcp remove` or `/mcp disable`. `/doctor` lists servers and plugins that went unused and recommends disabling them.
2. Reject unneeded `.mcp.json` servers from repos you clone: the settings keys are `enabledMcpjsonServers` / `disabledMcpjsonServers` (`disabledMcpServers` in `~/.claude.json` is the `/mcp` toggle state, not a setting to edit).
3. Check real costs with `/mcp` (tool counts) and `/usage` (each server's share of usage).
4. Prefer CLI tools and native tools (Glob, Grep, Read, `gh`, Explore subagent) when they cover the job — faster and cheaper than MCP round-trips.
5. Permission rules name a server exactly: `mcp__<server>__*` (since 2.1.299 `mcp__a` no longer also matches a server `a__b`); plugin-bundled servers are `mcp__plugin_<plugin>_<server>__*`.
6. Security: MCP servers act with *your* credentials. Only connect servers you trust; watch for prompt-injection via tool results (pair risky servers with permission `ask` rules or the sandbox).

## Enterprise

Admins can deploy a fixed set via `managed-mcp.json`, provide remote servers to everyone with `managedMcpServers` (2.1.259+, same entry shape as `.mcp.json`), allowlist user-added servers with `allowedMcpServers` + `allowManagedMcpServersOnly`, and block servers with `deniedMcpServers`.

---

**Sources:**
- [MCP in Claude Code (official)](https://code.claude.com/docs/en/mcp) — tool search, runtimes, timeouts, OAuth, connectors
- [Managed MCP configuration (official)](https://code.claude.com/docs/en/managed-mcp)
- [Best practices — use CLI tools (official)](https://code.claude.com/docs/en/best-practices)
- [MCP specification changelog 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28/changelog)
- [@playwright/mcp on npm](https://www.npmjs.com/package/@playwright/mcp) · [mcp-server-fetch on PyPI](https://pypi.org/project/mcp-server-fetch/) · [Context7](https://github.com/upstash/context7) · [DBHub](https://github.com/bytebase/dbhub)

**Next:** [Chapter 7: Hooks →](07-hooks.md)
