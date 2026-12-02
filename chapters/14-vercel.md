---
description: "Vercel integration: the official Vercel plugin from the Claude marketplace (vercel/vercel-plugin), the official remote MCP server, Vercel's agent-skills repository, and a custom deploy skill template. Read only when the project deploys to Vercel."
read_when:
  - "the project deploys to Vercel"
topics: [vercel, deployment, nextjs, mcp, plugins]
verified: 2026-12-02
claude_code_version: "2.1.334"
---

# Chapter 14: Vercel Integration — Plugin, MCP & Deployment

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Editors & CI/CD](13-editors-cicd.md) · **Next:** [Reference](15-reference.md)

Three complementary integrations. **Default:** install the official plugin (14.1) — it brings guidance, commands, and — through its bundled `.mcp.json` — the Vercel MCP server for live account data (deployments, logs, analytics). Add the MCP server by hand (14.2) only when the plugin is **not** installed; cherry-pick from the agent-skills repo (14.3) when you want only a few guideline skills without the whole plugin. Avoid installing overlapping deploy skills from two sources.

## 14.1: The Official Vercel Plugin

The `vercel` entry in the official Claude marketplace **is** Vercel's own [`vercel/vercel-plugin`](https://github.com/vercel/vercel-plugin) (pinned to a commit SHA by Anthropic's marketplace):

```
/plugin install vercel@claude-plugins-official
```

Vercel's own multi-tool installer is the alternative (`npx plugins add vercel/vercel-plugin`); it targets Claude Code, Codex, Cursor, Copilot, and others. Prerequisites: Node.js 18+ and Bun.

What it installs (per Vercel's docs, updated July 2026, and the plugin tree at the marketplace-pinned commit, checked December 2026):

| Component | Contents |
|-----------|----------|
| Skills | Vercel products and workflows (the set grows between releases; `/skills` lists what your install has): `deployments-cicd`, `env-vars`, `domains`, `vercel-cli`, `vercel-functions`, `cdn-caching`, `react-best-practices`, `ai-sdk`, `ai-gateway`, `workflow`, `vercel-storage`, … |
| 3 agents | `deployment-expert`, `performance-optimizer`, `ai-architect` |
| 4 commands | `/vercel:bootstrap`, `/vercel:deploy` (`prod` argument for production), `/vercel:env`, `/vercel:status` — the plugin manifest's name is `vercel`, and Claude Code namespaces components under the manifest name (Vercel's own docs still print `/vercel-plugin:…`) |
| MCP server | A root `.mcp.json` registers `vercel` → `https://mcp.vercel.com` (HTTP, OAuth). Claude Code loads a plugin's root `.mcp.json`, so installing the plugin adds the server — authenticate once with `/mcp` |
| Hooks | Session-start context injection + repo profiler, activated **only** in empty directories and detected Vercel, Next.js, or eve projects; skills are not auto-injected on every prompt. Also a `PostToolUse` hook on the Skill tool (telemetry) and a `SessionEnd` cleanup hook |

Notes: the plugin ships **no Next.js skills** — Next.js has its own version-matched agent docs, installable with `npx skills add vercel/next.js`. Telemetry (daily-active, first-use, version/harness, and skill-invoked events tied to a random installation ID; no prompt or tool-call content) is on unless `VERCEL_PLUGIN_TELEMETRY=off`. Do not run `npx vercel-plugin …`: the npm package of that name is an unrelated 0.0.1 placeholder, not the plugin's CLI.

## 14.2: Vercel MCP Server (Official)

Vercel's official remote MCP with OAuth, at `https://mcp.vercel.com` (Streamable HTTP; Claude Code is on Vercel's supported-clients list). **With the plugin from 14.1 installed the server is already registered** — run `/mcp` and authenticate; adding it again by hand is redundant (Claude Code matches a plugin server to a hand-added one by endpoint and connects once, using the hand-added entry). Without the plugin:

```bash
claude mcp add --transport http vercel https://mcp.vercel.com
# then inside the session:
/mcp     # authenticate via OAuth
```

Capabilities (per Vercel docs, September 2026): search Vercel documentation, **manage projects and deployments**, analyze deployment logs, and query Web Analytics (visitors, page views, custom events). The exact tool list depends on your OAuth grant and team permissions — `/mcp` shows what connected. It grants the agent **the same access as your Vercel user account**, so keep human confirmation on for deploy/change operations (a `permissions.ask` rule on the server's write tools — [Chapter 4](04-permissions.md)). `npx -y add-mcp https://mcp.vercel.com -g` (Vercel's quick-setup form) configures the server for every detected agent, globally (all projects).

## 14.3: Vercel Agent Skills (cherry-pick)

[`vercel-labs/agent-skills`](https://github.com/vercel-labs/agent-skills) (active as of December 2026) ships nine skill directories (the repo README lags behind the tree), installable with the standard skills CLI ([Chapter 8](08-skills.md#installing-community-skills)):

```bash
npx skills add vercel-labs/agent-skills --skill vercel-react-best-practices -a claude-code -y   # one skill
npx skills add vercel-labs/agent-skills --skill '*' -a claude-code -y                           # all nine
```

`--skill` matches the `name` in a skill's SKILL.md frontmatter, not its directory. Four directories carry a `vercel-` prefixed name — `vercel-react-best-practices`, `vercel-composition-patterns`, `vercel-react-view-transitions`, `vercel-react-native-skills` — and that is also the installed skill name; the other five match their directory.

| Skill (directory) | What it provides (from its SKILL.md) |
|-------------------|--------------------------------------|
| `react-best-practices` | React/Next.js performance rules from Vercel Engineering — 70 rules in 8 categories, used when writing, reviewing, or refactoring React code |
| `web-design-guidelines` | Reviews UI code against the Web Interface Guidelines ("review my UI", "check accessibility") |
| `composition-patterns` | React composition patterns: compound components, render props, context providers; React 19 API changes |
| `react-view-transitions` | React View Transition API for page/route/shared-element animations, incl. Next.js |
| `react-native-skills` | React Native / Expo performance, lists, animations, native modules |
| `deploy-to-vercel` | Deploys on request; **always a preview deployment unless production is explicitly asked for** |
| `vercel-cli-with-tokens` | Vercel CLI with token-based auth (no interactive `vercel login`) — CI and agent environments |
| `vercel-optimize` | Metrics-first cost/performance audit of a deployed project (Function invocations, caching, Core Web Vitals) |
| `writing-guidelines` | Reviews docs/prose against Vercel's writing guidelines |

Default for a Next.js app: `vercel-react-best-practices` + `web-design-guidelines`. `react-best-practices` also exists inside the plugin (14.1) — don't install both copies.

## 14.4: Custom Deploy Skill

If you prefer a project-specific gate over the plugin's `/vercel:deploy`, `.claude/skills/deploy/SKILL.md`:

```yaml
---
name: deploy
description: Build, verify, and deploy to Vercel
allowed-tools: Read, Grep, Glob, Bash
disable-model-invocation: true
---

Deploy the project to Vercel: $ARGUMENTS

1. Run the full build
2. Run type checker
3. Run linter
4. Run test suite
5. If ANY step fails, STOP. Do not deploy broken code.
6. Run `vercel --prod` for production or `vercel` for preview
7. Report deployment URL and status
```

`disable-model-invocation: true` matters here: you decide when to deploy, never Claude. (Requires the Vercel CLI authenticated on the machine; in CI use token auth — see the `vercel-cli-with-tokens` skill.)

---

**Sources:**
- [Vercel Plugin for AI coding agents (Vercel docs)](https://vercel.com/docs/agent-resources/vercel-plugin) · [vercel/vercel-plugin](https://github.com/vercel/vercel-plugin) · [anthropics/claude-plugins-official marketplace](https://github.com/anthropics/claude-plugins-official)
- [Vercel MCP (Vercel docs)](https://vercel.com/docs/agent-resources/vercel-mcp)
- [vercel-labs/agent-skills](https://github.com/vercel-labs/agent-skills)

**Next:** [Chapter 15: Reference →](15-reference.md)
