---
description: "Monorepos and local parallel work: hierarchical CLAUDE.md, claudeMdExcludes, native worktrees (claude -w, .worktreeinclude, baseRef), background sessions on this machine (claude --bg, /background, claude agents, attach/logs/stop), conversation branching, and tmux. Read when the project is a monorepo or when running parallel Claude sessions on one machine."
read_when:
  - "the project is a monorepo (multiple packages/apps in one repo)"
  - "running several Claude sessions in parallel on one machine"
topics: [monorepo, worktrees, parallel-sessions, background-sessions, claude-md-hierarchy, tmux]
verified: 2026-12-02
claude_code_version: "2.1.334"
---

# Chapter 12: Monorepos & Parallel Workflows

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Context Management](11-context-management.md) · **Next:** [Editors & CI/CD](13-editors-cicd.md)

This chapter covers parallelism **on your machine**: worktrees and background sessions. For cloud sessions, cloud scheduled tasks (formerly Routines), and cross-session messaging, see [Chapter 17](17-cloud-sessions-routines.md).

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
- **Nested `.claude/skills/`** — a package's `.claude/skills/` loads when Claude first works on a file in that package ([Chapter 8](08-skills.md)). With the Bash sandbox on, nested skills load only if you start Claude Code in that folder or `/cd` there (2.1.319+).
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

- **Isolation is enforced** for a session started with `--worktree` (or moved by `EnterWorktree`): Claude Code blocks edits to the main checkout and git commands redirected into it; subagents inherit the same checks. A `--worktree --tmux` session is **not** isolated this way — the docs define an isolated session as one started "with `--worktree` but not `--tmux`".
- **With the Bash sandbox on** (macOS/Linux, 2.1.323+): `git worktree add`, `move`, and `remove` fail read-only inside sandboxed commands, as do commits in a worktree the session wasn't started in or given — create worktrees with `claude -w` or from your own shell, not by asking a sandboxed session to run `git worktree add`.
- **Base branch:** worktrees branch from the remote default branch (`worktree.baseRef: "fresh"`, default). Set `"worktree": {"baseRef": "head"}` in settings to branch from your current local `HEAD` (unpushed work included).
- **Gitignored files** (`.env`, local config) are not in a fresh checkout. List them in a `.worktreeinclude` file (gitignore syntax) at the project root and Claude Code copies them into every worktree it creates.
- **Reusing a name** reopens the existing worktree. It is reset to the default branch only with the default `fresh` base, the sandbox not restricting file writes, no uncommitted or untracked files, the worktree still on the branch Claude Code created, and no commits of its own (or its work already merged); otherwise it reopens at its old tip. With the sandbox on, run `git fetch origin` and pass a new name to start from the latest default branch.
- **Exit cleanup:** on exit, a clean worktree of an unnamed session is removed automatically; a clean worktree of a *named* session prompts first; one with work (changed or untracked files, new commits) prompts you to keep or remove it. **Gitignored files such as `.env` don't count as work, so they are lost on removal** — copy them out first. Return to a kept worktree with `claude --worktree <name> --resume <session-id>` (the ID is printed on exit). `-p` runs never clean up their worktrees (`git worktree remove`, after `git worktree unlock` if needed). The `ExitWorktree` tool asks before removing a worktree that may hold unsaved work (2.1.327+).
- **Shared with the main checkout:** the `.git` directory, project-scope plugins, "don't ask again" approvals (saved at the main checkout's `.claude/settings.local.json`, 2.1.211+; on Windows the rule stays with the worktree), and — for each of `.claude/skills`, `.claude/agents`, and `.claude/commands` that the worktree lacks — the main checkout's copy (2.1.277+ for skills).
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
claude stop <id>         # stop a background session
claude respawn <id>      # restart it
claude rm <id>           # remove it from the list, if it's safe
```

From inside a session, `/background` (`/bg`) moves the current conversation to the background and frees the terminal (`←` on an empty prompt backgrounds it and opens agent view in one step); `/fork [prompt]` copies the conversation into a *new* background session while you keep working. Background sessions commit and push to preserve work, open a draft PR only when the task calls for one, and follow your CLAUDE.md git instructions (2.1.221+); a `/fork` copy is told to create a worktree of its own before editing (2.1.221+). `Notification` hooks fire with `agent_needs_input` / `agent_completed` matchers so you can route alerts to desktop or chat — but only while agent view (`claude agents`) is open in a terminal. `/tasks` lists everything running behind the current session in one place — subagents, scheduled tasks, `/loop` wakeups, the goal, and this conversation's forks (2.1.329+). A session running a `/ship` or `/steward` watch can't be backgrounded, and a watch doesn't start in a background session (2.1.331+; [Chapter 18](18-verification-shipping.md)).

For **coordinated** parallelism (agents that talk to each other), see [Agent Teams in Chapter 10](10-agent-teams-networks.md); for sessions that run in the cloud or on a schedule, see [Chapter 17](17-cloud-sessions-routines.md).

### Conversation branching

```
/branch [name]     # fork the conversation at this point in-session; original stays in /resume
/fork [prompt]     # copy the conversation into a NEW BACKGROUND SESSION (own row in claude agents)
/subtask <task>    # hand a side task to a forked subagent whose result returns here
```

(Before 2.1.212 the subagent hand-off was called `/fork`; the in-session fork has been `/branch` since 2.1.77.)

### Session persistence

```bash
claude --continue          # resume the most recent conversation (finished background sessions included, 2.1.257+)
claude --resume            # interactive picker (or pass an ID/name; IDs are found across all projects, 2.1.223+)
claude --resume abc --fork-session   # resume as a NEW session id
claude --resume <id>       # a still-running background session is attached instead (2.1.285+)
claude -n my-feature       # name the session at launch
claude --from-pr 123       # resume a session linked to that PR or MR, or pick from the filtered list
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
