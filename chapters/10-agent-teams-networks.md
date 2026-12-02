---
description: "Multi-agent options compared and configured: agent teams, dynamic workflows / ultracode, background sessions, the Agent SDK, and MCP/A2A interconnect. Read when a task needs multiple coordinated agents or sessions, or when integrating Claude agents into services. Cloud sessions, cloud scheduled tasks, and cross-session messaging live in Chapter 17."
read_when:
  - "task needs more agents than one conversation can coordinate (audits, migrations, multi-angle review)"
  - "building programmatic agents or CI bots with the Agent SDK"
  - "connecting agents across tools or vendors (MCP, A2A)"
topics: [agent-teams, workflows, ultracode, background-sessions, agent-sdk, a2a, orchestration]
verified: 2026-12-02
claude_code_version: "2.1.334"
---

# Chapter 10: Agent Teams, Workflows & Multi-Agent Networks

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Subagents](09-subagents.md) · **Next:** [Context Management](11-context-management.md)

Claude Code has five native ways to run work in parallel (official overview: subagents, agent view, agent teams, dynamic workflows, projects), plus supporting tools and external interconnect options. Pick by **who holds the plan** and **whether workers must talk to each other**:

| | [Subagents](09-subagents.md) | Background sessions (agent view) | Agent teams | Dynamic workflows | Cloud projects |
|---|---|---|---|---|---|
| What it is | Workers Claude spawns in-session | Independent sessions you dispatch (`claude agents`; research preview) | Peer sessions with a lead, shared tasks, messaging (experimental) | A script the runtime executes | One conversation at claude.ai/code or in the desktop app that starts "threads" (in the cloud, or on your computer through Remote Control); public beta on Pro, Max, Ultra, Team, and Enterprise |
| Who decides next step | Claude, turn by turn | You (dispatch) | The lead agent | The script | Claude, across threads |
| Workers talk to each other | Mostly no — results return to the caller; subagents Claude named can message each other with `SendMessage` | Via cross-session messaging ([Ch. 17](17-cloud-sessions-routines.md)) | **Yes** — mailbox + shared task list | No — results flow through script variables | Through the project conversation |
| Scale | A few per turn (3 nesting levels, at least 20 concurrent by default, no per-session total) | As many sessions as you dispatch | ~3–5 teammates typical | Dozens–hundreds of agents per run (up to 16 concurrent by default, 1,000/run) | Many threads per project |
| Token cost | Low (summaries return) | Per-session | High (each teammate is a full session) | High but bounded | Per-thread (cloud quota) |

Supporting tools: **worktrees** isolate each session's checkout ([Chapter 12](12-monorepo-parallel.md)); **cross-session messaging** lets sessions you run yourself pass findings ([Chapter 17](17-cloud-sessions-routines.md)); the bundled **`/batch`** skill splits one large change into 5–30 worktree-isolated subagents.

---

## Agent Teams (experimental)

Multiple Claude Code sessions coordinate: one **lead** assigns work, **teammates** work independently in their own context windows, communicate directly with each other, and share a task list with dependency tracking and file-locked claiming.

**Enable** (disabled by default; experimental; interactive sessions only — never in `-p`/SDK):

```json
{ "env": { "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1" } }
```

Side effect to know before enabling: while teams are on, any subagent Claude *names* launches as a teammate, so teams can form during ordinary delegation. Set the variable to `"0"` to get plain subagents back.

**Use** — just describe the team in natural language:

```text
Spawn three teammates to review PR #142:
- One focused on security implications
- One checking performance impact
- One validating test coverage
Have them each review and report findings.
```

There is no setup step: a session has one implicit team; teammates are spawned directly from your prompt (tutorials that use `TeamCreate`/`TeamDelete` predate 2.1.178, which removed them).

### What you can do

- **Talk to any teammate directly** — arrow keys in the agent panel → Enter opens its transcript; type to message it; `x` stops it. Default display is **in-process**; split panes need tmux or iTerm2 (`teammateMode` setting / `--teammate-mode in-process|auto|tmux|iterm2`, an experimental flag absent from `--help`).
- **Plan before implementing:** put the **lead** in plan mode first, then ask for the teammate — it works read-only until its plan is ready. Claude Code then approves the plan in the lead's session automatically (no review by you); the teammate's edits and commands still go through normal permission prompts.
- **Reuse subagent definitions as roles:** "Spawn a teammate using the security-reviewer agent type…" — the definition's `tools` and `model` always apply; `disallowedTools`, `effort`, and `autoCompactWindow` apply to in-process teammates only; the body is appended to an in-process teammate's prompt and replaces it in split-pane mode; `skills` never apply, and `mcpServers` only in split-pane mode.
- **Models:** the spawn prompt's model → the definition's `model` → `CLAUDE_CODE_SUBAGENT_MODEL` → the lead's model (`teammateDefaultModel` was removed in 2.1.234).
- **Quality gates via hooks:** `TeammateIdle` (exit 2 = send feedback, keep it working), `TaskCreated` / `TaskCompleted` (exit 2 = block) — see [Chapter 7](07-hooks.md).
- **Shut down gracefully:** "Ask the researcher teammate to shut down."

### When teams beat subagents

Research/review from multiple angles, debugging with **competing hypotheses** ("spawn 5 teammates, have them try to disprove each other's theories"), cross-layer features where each teammate owns separate files. For sequential work or same-file edits, a single session or subagents win — teams add coordination overhead and each teammate burns its own tokens.

### Practical rules (official best practices)

- 3–5 teammates for most workflows; ~5–6 tasks per teammate.
- Teammates load CLAUDE.md/MCP/skills but **not** the lead's conversation — put task context in the spawn prompt.
- Prevent file conflicts: each teammate owns different files (teams don't isolate teammates in worktrees).
- Permissions: teammates inherit the lead's mode at spawn (a `dontAsk` lead's teammates start in Manual mode; for split-pane teammates of a lead in Manual or `dontAsk` this needs 2.1.317+); their permission prompts bubble up to the lead. A teammate's message can't answer a permission prompt on your behalf. Split-pane teammates also start with the lead's `--disallowedTools` and `--tools` (2.1.309+) and refuse requests that don't come from their lead (2.1.323+; plan approvals must be re-sent after `/clear` or `/resume`). For runs nobody watches, `permissions.denyInsteadOfPrompting` applies to teammates too ([Chapter 4](04-permissions.md)).
- Known limits: no session resumption of in-process teammates, one team per session, no nested teams, lead is fixed, in-process teammates can't run background subagents.

---

## Dynamic Workflows

A **workflow** is a JavaScript script that orchestrates subagents at scale — Claude writes it for the task you describe, the runtime executes it in the background, and your context receives only the final report. Use it for codebase-wide audits, 100+-file migrations, fix-until-green loops, and cross-checked research. Available on all paid plans, the API, Bedrock, Agent Platform, and Foundry; **on Pro, turn them on from the Dynamic workflows row in `/config`**.

**Trigger:**

- Include the keyword `ultracode` in a prompt you type (or just say "use a workflow"). The keyword is ignored in `-p` prompts, SDK messages not stamped as human (`origin: {kind: "human"}`), scheduled tasks, and relayed webhook/PR text.
  ```text
  ultracode: audit every API endpoint under src/routes/ for missing auth checks
  ```
- `/effort ultracode` — a session **setting** (Tab toggles it in the `/effort` slider; `/effort ultracode off` turns it off) that makes Claude plan a workflow for *every* substantive task, at whatever effort level the session runs (2.1.284+; it no longer forces xhigh — `claude --effort ultracode` at launch still sets xhigh). The `ultracode` settings key makes it persistent.
- Run the bundled `/deep-research <question>` workflow — fan-out searches, source cross-checking with adversarial verification, cited report.

**Official pattern catalogue** (official guidance, blog, June 2026): *classify-and-act*, *fan-out-and-synthesize*, *adversarial verification*, *generate-and-filter*, *tournament*, and *loop until done* — name the pattern in your prompt when you want a specific shape.

**Monitor:** `/workflows` — phases, per-agent token counts, pause/resume (`p`), stop the selected agent or the whole run depending on focus (`x`), restart the selected running agent (`r`), filter agents by status (`f`), drill into any agent. Claude can also stop one running agent while the others continue (2.1.333+). Runs are resumable in-session (completed agents return cached results) and **pause at a usage limit and continue when it resets** (2.1.271+; only in an interactive session on a claude.ai subscription without usage-based billing, with `autoContinueAtUsageLimit` on — in `claude -p`, the Agent SDK, background, Remote Control, and teammate sessions the affected agents fail instead); a run that failed at a limit reruns with completed agents' saved results (2.1.318+).

**Save & reuse:** press `s` in `/workflows` to save the run's script to `.claude/workflows/` (team, committed) or `~/.claude/workflows/` (personal). It becomes a `/<name>` command that can take `args`; plugins can ship workflows too (`/<plugin>:<name>`). Load the `/workflow-authoring` bundled skill (2.1.248+) before editing a script by hand, then `/reload-skills`.

**Permissions and approval:** the first launch prompts you (auto mode: once, then remembered; manual/acceptEdits: every run unless you choose "don't ask again" for a named workflow). In `claude -p` and the SDK there is no prompt — allow the launch with a `Workflow` (or `Workflow(<name>)`) allow rule, auto mode, or a PreToolUse hook. Workflow subagents use your permission rules and the normal subagent permission-mode rules ([Chapter 9](09-subagents.md)) — pre-approve the tools they need before a long run.

**Caps and cost:** up to 16 concurrent agents by default — fewer when Claude Code has fewer CPUs available, including inside a CPU-limited container (`CLAUDE_CODE_WORKFLOW_MAX_CONCURRENT_AGENTS`, 1–256, 2.1.269+), 1,000 agents per run, 4,096 items per `parallel()`/`pipeline()`. A run that schedules more than 25 agents or projects over 1.5M tokens shows a `Large workflow` warning (advisory). Gauge spend on a small slice first. Pin workflow agents to one model with `CLAUDE_CODE_WORKFLOW_SUBAGENT_MODEL` (2.1.296+) and give them a default effort with `CLAUDE_CODE_SUBAGENT_EFFORT` (2.1.316+). Disable org-wide with `disableWorkflows`, or locally with `CLAUDE_CODE_DISABLE_WORKFLOWS=1`.

**Size guideline:** the **Dynamic workflow size** setting (`/config`, or the `workflowSizeGuideline` key in any settings file, which hides the `/config` row) tells Claude how many agents to aim for: `small` (<5), `medium` (<10, the default), `large` (<50), `unrestricted`. Since 2.1.271 Pro accounts default to `small`. It is advice, not a cap — an explicit prompt overrides it; the runtime caps above always apply. Changes take effect on the next prompt.

### Long unattended loops (official guidance, November 2026)

Before a long autonomous run — a workflow, a `/loop`, or a `/goal` — set three things up front:

- **Invariants:** "Before you start, write down your most important technical invariants and give them to Claude."
- **Approval points:** say which decisions need you. "For anything that's hard to undo, have Claude stop and give you a few options with a clear recommendation"; easy-to-undo changes proceed.
- **Legibility:** give Claude the telemetry and a reproducing harness (through a CLI or MCP server) so it can check each iteration itself, and ask for the outcome you want rather than the individual task.

At research scale (Anthropic's 1,000-agent run, November 2026) a separate Anthropic post adds: coordinate through shared state (Git plus a shared database), give each agent its own sandbox, and layer sandboxing with monitoring — "no single layer of defense is sufficient to contain a team of agents." Agents also "tend to give up on hard problems and misjudge their difficulty", so a human nudge to continue is sometimes the right intervention.

---

## Background Sessions (`claude agents`)

Agent view is a dashboard for many independent local sessions: dispatch tasks, monitor progress, attach when one needs you. A background session that changed code in a worktree **commits and pushes** before finishing, opens a **draft PR only when the task calls for one** (2.1.221+), never pushes `main`/`master`, force-pushes, or merges, and defers to your CLAUDE.md git instructions. It fires `Notification` hooks (`agent_needs_input` / `agent_completed`) only while agent view is open in a terminal. Commands, worktree settings, and `/background` are in [Chapter 12](12-monorepo-parallel.md); cloud sessions and Projects are in [Chapter 17](17-cloud-sessions-routines.md).

---

## The Claude Agent SDK

For programmatic multi-agent systems (services, CI bots, custom orchestrators), the **Claude Agent SDK** (TypeScript/Python) exposes the same engine Claude Code runs on: sessions, subagents (`agents` option), hooks, MCP connections, permission modes, and the Workflow tool. The GitHub Action ([Chapter 13](13-editors-cicd.md)) is built on it. Typical patterns:

- **Orchestrator-workers:** one SDK session spawns task-specific subagents with restricted tools (same frontmatter fields as file-based subagents, passed as JSON).
- **Pipelines:** chain `query()` calls, passing structured output between stages.
- **Custom harnesses:** define agents + hooks + MCP in code, deploy as a service.

If you would rather not host the loop yourself, **Managed Agents** on the Claude Platform run the agent loop in an Anthropic-managed (or self-hosted) sandbox, driven through the SDKs, the `ant` CLI, or REST. Docs: [Agent SDK overview](https://code.claude.com/docs/en/agent-sdk/overview).

---

## Connecting agents across tools and vendors

What to use when the agents aren't all Claude Code sessions:

### MCP as the interconnect

MCP connects an agent to **tools** — and since any agent can be wrapped *as* an MCP server, it's also the pragmatic way to let one agent call another today. Patterns in production use:

- **Agent-as-MCP-server:** expose a specialized agent (e.g. an SDK-built reviewer) as an MCP tool that Claude Code calls like any other tool. The official `mcp-server-dev` plugin scaffolds servers.
- **Channels (research preview):** an MCP server shipped as a plugin can push events *into* a running Claude Code session (Telegram/Discord/iMessage, webhooks), so external systems — including other agents — can wake and message your session. Setup and org controls: [Chapter 17](17-cloud-sessions-routines.md).
- **Shared external state:** multiple agents coordinating through an issue tracker, task queue, or database that all of them reach via the same MCP server — crude but robust, and the pattern behind most "agent swarm" products.

### A2A (Agent2Agent protocol)

For **cross-vendor** agent-to-agent communication, the **A2A protocol** (contributed by Google to the Linux Foundation; joined the Agentic AI Foundation in August 2026) is the emerging standard: latest release v1.0.1 (2026-05-28), backed by over 150 organizations (per the AAIF announcement), SDKs in Python, Go, JS, Java, .NET, and Rust (per the project README). The accepted framing: **MCP connects agents to tools; A2A connects agents to agents** — production stacks run both.

Anthropic has not (as of December 2026) shipped native A2A support in Claude Code — neither the docs nor the changelog mention it; its native answer is agent teams, cross-session messaging, and the Agent SDK. If you need Claude agents in an A2A mesh, wrap an Agent SDK service with an A2A server library.

### Community orchestrators

- **ruflo** (formerly `claude-flow`, [`ruvnet/ruflo`](https://github.com/ruvnet/ruflo); third-party, active as of December 2026) — "agent meta-harness" for swarm-style orchestration across Claude Code, Codex, and others. Powerful, but a large dependency — evaluate before adopting; prefer native teams/workflows when they suffice.
- **ECC** (formerly `everything-claude-code`, [`affaan-m/ECC`](https://github.com/affaan-m/ECC); third-party, active as of December 2026) — harness optimization system (skills, instincts, memory, security) spanning Claude Code/Codex/Cursor. Cherry-pick components.

### Decision guide

1. All-Claude, one machine, needs discussion between workers → **agent teams**.
2. All-Claude, big fan-out with a repeatable plan → **dynamic workflow**.
3. All-Claude, independent tasks → **background sessions + worktrees** (local) or **cloud sessions / Projects** ([Chapter 17](17-cloud-sessions-routines.md)).
4. Sessions you already run need to share a finding → **cross-session messaging** ([Chapter 17](17-cloud-sessions-routines.md)).
5. Programmatic/service integration → **Agent SDK** (optionally exposed via MCP), or Managed Agents.
6. Cross-vendor mesh → **A2A** for agent↔agent, **MCP** for agent↔tools.

---

**Sources:**
- [Run agents in parallel (official overview)](https://code.claude.com/docs/en/agents)
- [Agent teams (official)](https://code.claude.com/docs/en/agent-teams)
- [Dynamic workflows (official)](https://code.claude.com/docs/en/workflows)
- [Agent view / background sessions (official)](https://code.claude.com/docs/en/agent-view)
- [Claude Agent SDK (official)](https://code.claude.com/docs/en/agent-sdk/overview)
- [Channels (official)](https://code.claude.com/docs/en/channels)
- [A harness for every task — dynamic workflow patterns (Anthropic blog, June 2026)](https://claude.dev/blog/a-harness-for-every-task-dynamic-workflows-in-claude-code/)
- Official guidance (blog, November 2026): [Using a "chaos loop" to harden the Claude Docs launch](https://claude.dev/blog/chaos-loop-claude-docs-launch/) · [Safely scaling multi-agent teams with Claude Fable 5.2](https://claude.dev/blog/safely-scaling-multi-agent-teams-with-fable-5-2/)
- [Claude Code changelog](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md) (2.1.178–2.1.334)
- [A2A releases](https://github.com/a2aproject/A2A/releases) · [A2A joins the Agentic AI Foundation (Aug 2026)](https://aaif.io/blog/a2a-joins-aaif)

**Next:** [Chapter 11: Context Management →](11-context-management.md)
