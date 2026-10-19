---
description: "Monorepos and local parallel work: hierarchical CLAUDE.md, claudeMdExcludes, native worktrees (claude -w, .worktreeinclude, baseRef), background sessions on this machine (claude --bg, /background, claude agents, attach/logs/stop), conversation branching, and tmux. Read when the project is a monorepo or when running parallel Claude sessions on one machine."
read_when:
  - "the project is a monorepo (multiple packages/apps in one repo)"
  - "running several Claude sessions in parallel on one machine"
topics: [monorepo, worktrees, parallel-sessions, background-sessions, claude-md-hierarchy, tmux]
verified: 2026-10-19
claude_code_version: "2.1.303"
---

# Chapter 12: Monorepos & Parallel Workflows

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Context Management](11-context-management.md) · **Next:** [Editors & CI/CD](13-editors-cicd.md)

This chapter covers parallelism **on your machine**: worktrees and background sessions. For cloud sessions, scheduled Routines, and cross-session messaging, see [Chapter 17](17-cloud-sessions-routines.md).

## Monorepo vs Separate Repos

### Recommendation: Monorepo

| Factor | Monorepo | Separate Repos |
|--------|----------|----------------|
| Claude context | Hierarchical CLAUDE.md — loads only relevant rules | Cross-repo duplication of instructions |
| Shared code | Single `packages/shared` — direct imports | Must publish packages or copy types |
| Integration | Claude sees both sides of your API | Must manually sync API contracts |
| Config | Auto-loads per directory | Needs `--add-dir` workaround |

### Monorepo Hierarchical CLAUDE.md

```
monorepo/
├── CLAUDE.md                 # Shared rules (always loaded, ~100 lines)
├── apps/
│   ├── web/CLAUDE.md         # Frontend rules (loads on demand in web/)
│   └── api/CLAUDE.md         # Backend rules (loads on demand in api/)
└── packages/
    └── shared/CLAUDE.md      # Shared package rules
```

Subdirectory CLAUDE.md files load when Claude reads, writes, or edits a file in that directory (2.1.288+ for writes and edits). To focus on one package, start Claude from that package's directory instead of maintaining exclusion lists.

### Monorepo tools (all verified)

- **`claudeMdExcludes`** — skip other teams' CLAUDE.md/rules by glob (matched against absolute paths, so start relative patterns with `**/`). Put it in `.claude/settings.local.json` to keep the exclusion personal:

  ```json
  {
    "claudeMdExcludes": [
      "**/packages/web/**",
      "/home/alex/monorepo/other-team/.claude/rules/**"
    ]
  }
  ```

  Arrays merge across settings layers; managed-policy CLAUDE.md files cannot be excluded (by design).
- **Nested `.claude/agents/`** — every `.claude/agents/` between cwd and the repo root is scanned; on a name collision the definition closest to cwd wins.
- **Nested `.claude/workflows/`** — saved workflows load from every `.claude/workflows/` along the path; closest wins. Saving a workflow writes to the closest existing `.claude/workflows/`.
- **`/cd <path>`** — relocate the session's primary working directory mid-session: the new directory's CLAUDE.md loads and `--resume` finds the session from there. `Cd` permission rules can restrict targets.
- **Path-scoped rules** (see [Chapter 3](03-rules.md)) — often better than per-directory CLAUDE.md for topic conventions.

### If You Must Use Separate Repos

```bash
# Option A: add the second repo to the workspace
cd ~/projects/frontend
claude --add-dir ~/projects/backend
```

What an added directory contributes depends on *how* you add it (official table): the `permissions.additionalDirectories` setting grants **file access only** — it never loads the directory's CLAUDE.md, rules, or skills. `--add-dir` / `/add-dir` additionally load the directory's skills, commands, and subagents, and load its CLAUDE.md and rules only when `CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD=1` is set.

```bash
# Option B: parent directory with both clones
mkdir ~/projects/fullstack && cd ~/projects/fullstack
git clone <frontend> web
git clone <backend> api
claude
```

## Parallel Workflows

### Built-in worktree support (recommended)

Claude Code manages git worktrees natively — no manual `git worktree add` needed:

```bash
# Start Claude in an isolated worktree at <repo>/.claude/worktrees/<name>, on branch worktree-<name>
claude --worktree feature-auth     # short: claude -w feature-auth

# Auto-generated name
claude -w

# Branch the worktree from a PR or GitLab MR (created at .claude/worktrees/pr-<number>)
claude -w "#123"                   # also accepts a GitHub PR URL or a GitLab MR URL (2.1.233+)
# Note: --from-pr is a *resume* flag (filters the session picker by PR), not a worktree flag

# One pane per worktree session (iTerm2 native panes when available; --tmux=classic for plain tmux)
claude -w feature-auth --tmux
```

Add `.claude/worktrees/` to `.gitignore`. Details that matter in practice:

- **Isolation is enforced:** inside a worktree session Claude Code blocks edits to the main checkout and git commands redirected into it; subagents inherit the same checks.
- **Base branch:** worktrees branch from the remote default branch (`worktree.baseRef: "fresh"`, default). Set `"worktree": {"baseRef": "head"}` in settings to branch from your current local `HEAD` (unpushed work included).
- **Gitignored files** (`.env`, local config) are not in a fresh checkout. List them in a `.worktreeinclude` file (gitignore syntax) at the project root and Claude Code copies them into every worktree it creates.
- **Reusing a name** reopens the existing worktree (reset to the default branch if it is clean and its PR was merged).
- **Exit cleanup:** on exit, a clean unnamed worktree is removed automatically; one with work prompts you to keep or remove it, and prints the `claude --worktree <name> --resume` command to return.
- **Shared with the main checkout:** the `.git` directory, project-scope plugins, "don't ask again" approvals (saved at the main checkout's `.claude/settings.local.json`, 2.1.211+), and — when the worktree has no `.claude/skills` of its own — the main checkout's untracked skills, agents, and commands (2.1.277+ for skills).
- All worktrees of one repo share the same auto-memory directory, so learnings carry across.

Manual worktrees still work fine for full control:

```bash
git worktree add ../project-feature-a -b feature-a
cd ../project-feature-a && claude
# later
git worktree remove ../project-feature-a
```

### Background sessions (`claude agents`)

Run many independent sessions on this machine and monitor them from one dashboard:

```bash
claude --bg "investigate the flaky SettingsChangeDetector test"   # dispatch and return immediately
claude --bg --agent code-reviewer "review the open PR"             # run a subagent definition as the main agent
claude agents            # open agent view (interactive terminal required)
claude agents --json     # script-friendly list; add --all for finished sessions
claude attach <id|name>  # take over a session in this terminal (← on an empty prompt detaches)
claude logs <id|name>    # recent output
claude stop <id> / claude respawn <id> / claude rm <id>
```

From inside a session, `/background` (`/bg`) or `←` on an empty prompt moves the current conversation to the background and frees the terminal; `/fork [prompt]` copies the conversation into a *new* background session while you keep working. Background sessions commit and push to preserve work, open a draft PR only when the task calls for one, and follow your CLAUDE.md git instructions (2.1.221+); a `/fork` copy is told to create a worktree of its own before editing (2.1.221+). `Notification` hooks fire with `agent_needs_input` / `agent_completed` matchers so you can route alerts to desktop or chat.

For **coordinated** parallelism (agents that talk to each other), see [Agent Teams in Chapter 10](10-agent-teams-networks.md); for sessions that run in the cloud or on a schedule, see [Chapter 17](17-cloud-sessions-routines.md).

### Conversation branching

```
/branch [name]     # fork the conversation at this point in-session; original stays in /resume
/fork [prompt]     # copy the conversation into a NEW BACKGROUND SESSION (own row in claude agents)
/subtask <task>    # hand a side task to a forked subagent whose result returns here
```

(Before 2.1.212 the subagent hand-off was called `/fork`; `/branch` has always been the in-session fork.)

### Session persistence

```bash
claude --continue          # resume the most recent conversation (finished background sessions included, 2.1.257+)
claude --resume            # interactive picker (or pass an ID/name; IDs are found across all projects, 2.1.223+)
claude --resume abc --fork-session   # resume as a NEW session id
claude --resume <id>       # a still-running background session is attached instead (2.1.285+)
claude -n my-feature       # name the session at launch
claude --from-pr 123       # picker filtered to sessions linked to a PR or MR
```

`/rename` names the current session for easier resumption; `/rewind` (or `Esc Esc`) restores code/conversation checkpoints.

### tmux for long sessions

```bash
tmux new -s claude-dev
# Detach: Ctrl+B, D — Reattach:
tmux attach -t claude-dev
```

---

**Sources (official):**
- [Monorepos & large codebases](https://code.claude.com/docs/en/large-codebases)
- [Worktrees](https://code.claude.com/docs/en/worktrees)
- [Agent view (background sessions)](https://code.claude.com/docs/en/agent-view)
- [Sessions](https://code.claude.com/docs/en/sessions)
- [Permissions — additional directories](https://code.claude.com/docs/en/permissions)
- [CLI reference](https://code.claude.com/docs/en/cli-reference)

**Next:** [Chapter 13: Editors & CI/CD →](13-editors-cicd.md)
