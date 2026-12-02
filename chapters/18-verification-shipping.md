---
description: "Closing the loop on a change: the project verify skill and evidence rules, /code-review before push, /ship and /steward (local pull request watch), the Claude Ship agents (Code Review, PR Steward, Claude Approvals and .claude/approvals.yml), and rolling out new gates in observe mode. Read when Claude opens or maintains pull requests or the project needs review and merge gates."
read_when:
  - "Claude opens or maintains pull requests (/ship, /steward, PR Steward)"
  - "the project needs review or merge gates (REVIEW.md, Code Review, Claude Approvals)"
  - "setting up how Claude verifies its own work before committing (verify skill)"
topics: [verification, verify-skill, code-review, ship, steward, pr-steward, approvals, review-md]
verified: 2026-12-02
claude_code_version: "2.1.334"
---

# Chapter 18: Verification & Shipping

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [Cloud Sessions & Scheduled Tasks](17-cloud-sessions-routines.md) · **Back to:** [README](../README.md)

Earlier chapters configure what Claude knows and may do. This chapter configures how a change is **proved** and **carried to merge**: a project `verify` skill, a local review before push, `/ship` and `/steward` for your own pull requests, and the team agents (Code Review, PR Steward, Claude Approvals). Behavior below is quoted from the official docs and changelog; working practices are attributed to Anthropic's November 2026 posts and are guidance, not harness behavior.

## Which to use

| Need | Use | Runs | Requires |
|------|-----|------|----------|
| Claude proves a change works before committing | Project skill `.claude/skills/verify/SKILL.md` | Your session | Any plan; the pre-commit instruction needs 2.1.286+ |
| Find bugs before anyone else looks | `/code-review` | Your session (background subagent) | Any plan |
| Commit, push, open the PR, review, then keep fixing checks and comments | `/ship` | Your session, as you | 2.1.330+ (2.1.331+ recommended), terminal CLI in a local clone, `gh` 2.63+, git 2.38+ |
| Look after a PR you already opened (no review first) | `/steward` | Your session, as you | Same as `/ship` |
| Fixes as feedback arrives, from a cloud session | Auto-fix / `/autofix-pr` | Anthropic's cloud | [Chapter 17](17-cloud-sessions-routines.md) |
| Every PR in a repo reviewed automatically | **Code Review** (generally available) | Anthropic's cloud | Team/Enterprise, set up by an Owner ([Chapter 13](13-editors-cicd.md)) |
| Checks, conflicts and review comments fixed on the team's PRs | **PR Steward** (public beta) | Anthropic's cloud | Team/Enterprise, Owner |
| A policy for who must approve which paths, and where Claude may approve | **Claude Approvals** (public beta) | PR check on github.com | Team/Enterprise; a policy file on the default branch turns it on |

**Default for a solo developer or a team without admin involvement:** `verify` skill → `/code-review` before push → `/ship`. The three team agents are billed to the organization's usage credits, separately from plan usage; they are unavailable with Zero Data Retention, the HIPAA configuration, or customer-managed encryption keys.

## Verification: the `verify` skill

Create a project skill **named `verify`** that boots and exercises the real app. Two behaviors make the name matter:

- When a session starts with a skill named `verify` (or `simplify`) in an enterprise, personal, or project location, Claude Code's commit instructions tell Claude to run it right before each commit, except for changes to docs or tests (2.1.286+). The instruction is **not** given if Claude can't invoke the skill (`disable-model-invocation: true`) or if `includeGitInstructions` is off.
- The bundled `/verify` builds and runs the app without setup, and when it has to work out the launch itself it writes what worked to `.claude/skills/verify/SKILL.md` at the repo root (or the touched package directory in a monorepo). At the repo root, that recorded skill replaces the bundled `/verify`. `/run-skill-generator` records the launch recipe once as `.claude/skills/run-<name>/`.

So either let `/verify` record the skill, or write it by hand. This is the guide's only `verify` template, and it applies to every project that has something runnable, whether or not the rest of this chapter does (adapt the commands; keep the frontmatter free of `disable-model-invocation`; if the project has no start command — a library, say — drop steps 1–2 and exercise the change through its tests or a small script; if nothing is runnable, create no skill and remove the `verify` line from CLAUDE.md):

```markdown
---
name: verify
description: Run the app and exercise a change end to end. Use before committing.
---

1. Start the app the way a developer would: `<start command>`.
2. Wait until it is ready: `<health check command>` succeeds.
3. Exercise the changed behavior through the real interface (HTTP request, CLI call, or browser flow), not only through unit tests.
4. Run the cheap checks: `<test command>`, `<build command>`, `<lint command>`.
5. Report evidence: each command you ran and its output, or a screenshot. Don't report success without it.
6. If a check fails, fix the cause and rerun. If the same check still fails after three rounds, stop and report what you tried.
7. Never skip a failing test, add a sleep, or retry until it passes.
```

In a monorepo, put additional `verify` skills next to the code they exercise ([Chapter 8](08-skills.md) covers SKILL.md format and nested skill loading).

**Rules to encode** (guidance from "How the Claude Code team thinks about verification", 2026-11-16, and the official best-practices page):

| Rule | Source wording |
|------|----------------|
| Prefer end-to-end checks; run the change | "If you have to focus on one test type, pick end-to-end." · "Running the app end to end matters more than tests." Property tests and differential tests (old system as oracle) are the next two worth adding for rewrites and migrations |
| Ask for evidence | Best practices: "ask Claude for *evidence*: the command it ran and its output, or the screenshot" |
| Three rounds, then a human | "If a check is still failing after three rounds, Claude stops and brings in a human." |
| Cheap checks before the PR | "Claude runs the tests, build, and linter before opening a pull request. You can enforce this with a hook that runs the tests when Claude finishes, or a /goal of a passing test suite." (Stop-hook mechanics: [Chapter 7](07-hooks.md)) |
| Flaky tests | "Claude can't skip them, add sleeps or retry until they pass. If it can't find the root cause, it deletes the test and writes down why." |
| A change must not modify its own judge | "If a change can modify the check that judges it, the check is broken." Code Review reads `REVIEW.md` from the pull request's base branch or the default branch, never from the pull request's own changes — keep it on a protected default branch ([Chapter 16](16-project-documentation.md)) |

A `/goal` condition that enforces the same thing needs one measurable end state, a stated check (for example "`npm test` exits 0"), and a bound such as `or stop after 20 turns`.

## Before you push: `/code-review`

"If you only do one thing from this post, review your branch before you push it" (shipping guide, 2026-11-24). `/review` is an alias. What the local review does as of 2.1.334:

| Aspect | Behavior |
|--------|----------|
| Scope with no target | The whole branch against the default branch, plus uncommitted changes, on most models (changelog 2.1.329; the docs page still describes "commits ahead of its upstream branch"). Targets: PR number, branch, path, or revision range |
| What it reports | On most models only bugs and CLAUDE.md violations; run `/simplify` for reuse, simplification and efficiency cleanups (changelog 2.1.328) |
| Labels | Each finding is marked Important, Pre-existing or Nit on most models (changelog 2.1.328) |
| Instructions it follows | Your `CLAUDE.md`. Since 2.1.333 also the root `REVIEW.md` on the default branch, and since 2.1.334 `REVIEW.md` files in folders above a committed change (changelog; the docs page and the November post still say it doesn't read `REVIEW.md`) |
| Effort | `/code-review low` reports only the findings it is most confident in; `medium`–`max` broaden coverage. The last level you typed is reused |
| `--fix` | Applies findings to the working tree through your permission mode. A background review's `--fix` edits fall outside the session's checkpoints: `/rewind` then restores only files Claude had already edited in the conversation, and the review's edits to other files stay (revert them with git) — **commit first** |
| `--comment` | Posts findings on a GitHub PR as inline comments (GitLab: one note via `glab`) |

## `/ship` and `/steward`

`/ship [level] [pr] [+bot]` runs four steps on a finished change: commit, push and open the pull request as you → review with `/code-review` (default effort `high`) → **watch** → you merge. `/steward [pr] [+bot]` skips the first two and starts the watch on your own open PR. Both run in your session and count against your usage.

| Argument | Effect |
|----------|--------|
| `low` … `max` (`/ship` only, first) | Review effort; default `high` |
| `41` or a PR URL | Work on that pull request (for a watch: your own, branch checked out) |
| `+botname` | Also read that bot's comments |
| `stop` | End the watch (`/ship stop` or `/steward stop`) |
| `terms` | Show what Claude may do during a watch and what limits it |

**Requirements.** Claude Code 2.1.330+ for the commands, 2.1.331+ in practice (the background-session, plan-mode and old-`gh` behavior below is from 2.1.331); GitHub CLI 2.63+ signed in with `gh auth login`; git 2.38+; the terminal CLI in your local clone. **Auto mode** for unattended work — in Manual and `acceptEdits` mode Claude waits at each prompt, in `bypassPermissions` mode no watch starts, and `/ship` doesn't start in plan mode (2.1.331+). No watch starts on native Windows, in a background session (2.1.331+; earlier one could start there), or with `gh` older than 2.63 (2.1.331+; earlier a watch started and Claude couldn't push fixes). Keep the session open, the computer awake and the PR branch checked out; start your next change in a second clone or worktree ([Chapter 12](12-monorepo-parallel.md)).

**What `/ship` commits.** It can commit all uncommitted changes, new files included (the November post: "It behaves as if you had run git add -A") — run `git status` first. A line ending `Esc to cancel` appears before the commit and again before the push. `/ship` leaves the commit to you when:

- the repository is public ("For a public repository /ship doesn't commit anything for you");
- a changed file's name suggests a secret, such as `.env` (it checks names only — look inside files yourself);
- you changed "a file that configures git, CI, or a coding agent, such as `.gitignore`, `CLAUDE.md`, or anything under `.github/`" — so commit configuration produced by this guide by hand.

Open the pull request yourself first if you want a draft, another base branch, the repository's PR template, or GitHub Enterprise / a fork.

**During a watch** (up to seven days; ends when the PR is merged or closed, on `Esc`/`Ctrl+C`, branch switch, `/clear`, `/resume`, `/branch`, or session end) Claude works on review findings, failing checks, conflicts and review comments, and pushes commits under your name. When Claude acts without a message from you, Claude Code blocks `gh` and `git` commands that merge the pull request, approve it, turn on auto-merge, or force-push. `/tasks` lists a running watch as a scheduled task whose name starts with `/steward --tend`.

### Trust and enforcement caveats

- **Only where you trust the collaborators.** "Run a watch only where you trust everyone who can merge to the base branch or push to your branch. Any of them can run programs on your computer with your credentials." The watch merges the base branch and runs your tests.
- **Git hooks don't run for the watch's commits and pushes** — Claude writes them as `git -c core.hooksPath=/dev/null push`. Checks that must hold belong in CI and branch rules.
- **The Ch. 4 `ask` checkpoint doesn't cover `/ship`.** For `/ship`'s own commit and push, an ask rule on `Bash(git push *)` isn't consulted; during a watch it doesn't match the command form. A **deny** rule such as `Bash(git push *)` makes `/ship` leave those steps to you, and no watch starts. An ask rule on `Bash(git *)` makes the watch wait at each prompt, even in auto mode.
- **A project Bash hook blocks the watch.** A watch "doesn't start where a project's hook could approve commands" — the docs' example is a `PreToolUse` or `PermissionRequest` hook on shell commands in the checkout's `.claude/settings.json`, which is what the [Chapter 7](07-hooks.md) branch-protection hook is. If the watch can't start, Claude explains why and still reviews the PR.
- **Auto-merge.** With auto-merge on, a fix pushed by the watch can be what lets the host merge. Turn it off with `gh pr merge --disable-auto <number>`.
- **Reserved names.** Your own skill or command named `ship`, `ship-local` or `steward` isn't loaded where `/ship` is available. Rename it, or set `CLAUDE_CODE_DISABLE_SHIP=1` (2.1.331+) to turn off both built-ins. Organizations turn them off with `skillOverrides` (`"ship-local": "off"`, `"steward": "off"`) in managed settings.

**Recommended default:** keep the Chapter 7 branch-protection hook and use `/ship` for commit → PR → review; let CI, branch rules and (on Team/Enterprise) PR Steward handle follow-up. **Escape hatch:** if you want the local watch, enforce branch protection in GitHub branch rules instead, and change the project's `.claude/settings.json` as the refusal message says (it names the file and what to change; for this guide's setup that means dropping the Bash-matcher `PreToolUse` hook from the project file) — do not keep both half-working.

### House rules: `.claude/skills/steward/SKILL.md`

The local watch reads this file from your checkout; PR Steward reads it from the default branch, so one file serves both. This file is the one exception to the reserved name. Template (adapted from the docs example and the 2026-11-24 shipping guide):

```markdown
---
name: steward
description: House rules for looking after pull requests in this repository
user-invocable: false
disable-model-invocation: true
---

- Work on failing checks, merge conflicts, and Important findings from Code Review.
- Leave comments about API design to the author.
- Regenerate the lockfile with `<install command>`. Don't edit it directly.
- Run `<test command>` and `<lint command>` before pushing a fix.
- The `<flaky check name>` check is flaky. Re-run it once before you look for a cause.
```

Anyone who can merge to the repository can write this file — review changes to it like CI changes. Editing it while a watch runs ends the watch.

**Where repeated feedback goes** (shipping guide, 2026-11-24):

| What keeps repeating | Put it in |
|----------------------|-----------|
| A convention that code should follow | `CLAUDE.md` ([Chapter 2](02-claude-md-memory.md)) |
| A rule about how PRs get reviewed | `REVIEW.md` ([Chapter 16](16-project-documentation.md)) |
| How to start and exercise the app | `.claude/skills/verify/SKILL.md` |
| How PRs here should be looked after | `.claude/skills/steward/SKILL.md` |

## Team agents: Claude Ship

Claude Ship is three agents for an organization's GitHub pull requests, on Team and Enterprise plans, configured by an Owner under **Organization settings > Claude Ship**. The docs' order: "Turn on one agent at a time in one repository" — Code Review, then PR Steward, then Approvals.

| Agent | Status | What it does | Start with |
|-------|--------|--------------|------------|
| Code Review | Generally available | Inline findings ranked by severity; tuned with `REVIEW.md` | Setup and triggers: [Chapter 13](13-editors-cicd.md) |
| PR Steward | Public beta | Pushes fixes for failing checks, conflicts and review comments from a cloud session; designed not to approve or merge | **Manual (@claude steward)**; stop with `@claude stop`. It has no spend limit of its own until you set one |
| Claude Approvals | Public beta | A **Claude Approvals** check that reports who still has to approve, per a policy file | `mode: observe` |

Use branch protection to require the approvals you want: PR Steward doesn't approve, and the Approvals check blocks a merge only where it is made a required check in GitHub.

### A first `.claude/approvals.yml`

Anyone who can merge a policy file into the default branch turns Approvals on, so clear it with an Owner first. Starter policy (the 2026-11-24 shipping guide's first policy: the docs' "Keep two people on each change" starter with a wider review-rules path list):

```yaml
# .claude/approvals.yml
version: 1
mode: observe
rules:
  - purpose: "A change takes two people."
    paths: ["**"]
    verdict: { claude: comments, seats: 2 }
    advisory: [claude/code_review]
  - purpose: "A change to the review rules takes two people."
    paths: ["**/.claude/**", "**/REVIEW.md", "**/CLAUDE.md", "**/CODEOWNERS", ".github/**"]
    nested: inherit
    verdict: { claude: comments, seats: 2 }
```

- `seats: 2` asks for two people, one of whom can be the author. `claude: comments` means Claude doesn't approve.
- **Keep the `advisory` line.** Once the file is on the default branch — in observe mode too — automatic Code Reviews normally stop where no matching rule names `claude/code_review`.
- **Observe mode is billed** for the Code Reviews and classifier runs a policy starts. In observe mode the check ends neutral, which GitHub counts as passing, with a title that starts **(observe mode)**.
- A file with **no `mode` line is enforced** (`enforce` is the default).
- `/claude-approvals` (2.1.331+) edits or explains a policy file from a session; it needs feature-flag fetching, so it can be missing on third-party providers or with telemetry off.

> **Policy edits can let changes merge unreviewed.** "An edit to the policy file can lower the number of people that they need." Claude's approving review can satisfy a GitHub rule that requires one approval; with `seats: 1` the author alone fills the seat; with auto-merge or a merge queue "a change can merge without anyone acting". Read the policy and the branch rules together. An agent may draft this file but should not merge it: present it to the user (`/ship` won't commit files under `.claude/` either).

For paths that must always get a person who isn't the author (auth, billing, CI), add a rule with no `override`:

```yaml
  - purpose: "Auth, billing and CI take a person who isn't an author."
    paths: ["src/auth/**", "src/billing/**", ".github/**"]
    nested: inherit
    verdict:
      claude: comments
      seats: [{ count: 1, from: [humans, "!pr/authors"] }]
```

Built-in protected files (every policy file, `.claude/classifiers/`, root `REVIEW.md`, `CODEOWNERS`, some git files) normally need a person, but the docs say "Don't rely on other files being protected" — write rules for `.github`, `CLAUDE.md`, `AGENTS.md`, `.mcp.json` and the rest of `.claude`.

**Going to enforcement** (after the observe-mode titles match what your reviewers decide): delete the `mode: observe` line and merge → about five minutes later comment `@claude approvals rerun` on open PRs → have a repository admin make **Claude Approvals** a required check with the Claude app as its source.

## Rolling out a new gate

Applies to any new hook, required check or policy (guidance from the 2026-11-16 verification post):

1. **Observe first.** The Claude Code team's commit gate has "off, observe, and enforce modes. Observe mode will log what would have been blocked, so that we can review any false positives". Give enforce mode an exit: there, a commit can carry an explanation, and after two blocks in a session the next commit is allowed through "so Claude doesn't get stuck". For a hook, observe mode means exit 0 plus a log line; switch to exit 2 after reviewing the log ([Chapter 7](07-hooks.md)).
2. **Tune one reviewer instead of stacking.** "Adding a second, more expensive, reviewer on top of the primary one is often a worse approach than tuning the primary." Put what the reviewer should watch for in `REVIEW.md`.
3. **Promote a miss to a rule only when it repeats.** Candidate rules "must occur in at least two PRs and be identifiable from a diff"; a human approves the PR that adds the rule.
4. **Prune.** "Test suites, verification steps and .md files only grow if you let them, so we tidy them up on a routine."

## Checklist for the configuring agent

- [ ] `.claude/skills/verify/SKILL.md` exists, is named `verify`, has no `disable-model-invocation`, and its commands run from a clean checkout. Run it once when dependencies are installed and the app has an entrypoint, and fix flakiness before relying on it; otherwise report that the first run is still owed.
- [ ] CLAUDE.md states how done is proved (evidence = command + output) and the three-round stop ([Chapter 2](02-claude-md-memory.md)).
- [ ] `claude --version` ≥ 2.1.331 (2.1.330 is the minimum for the command itself), `gh --version` ≥ 2.63, `git --version` ≥ 2.38 before recommending `/ship`.
- [ ] No project skill or command is named `ship`, `ship-local` or `steward` (other than the house-rules file at `.claude/skills/steward/SKILL.md`).
- [ ] The watch-versus-Bash-hook decision above is made and recorded as one line in CLAUDE.md (under `## Git`); required checks live in CI and branch rules, not only in git hooks.
- [ ] Configuration files (`CLAUDE.md`, `.claude/`, `.github/`, `REVIEW.md`) are committed by hand — `/ship` won't commit them.
- [ ] If `.claude/approvals.yml` is added: it parses, starts with `mode: observe`, keeps `advisory: [claude/code_review]`, an Owner and the budget owner agreed, and the user — not the agent — merges it.

---

**Sources (official):**
- [/ship and /steward](https://code.claude.com/docs/en/ship-command) · [Troubleshoot /ship and /steward](https://code.claude.com/docs/en/ship-command-troubleshooting) · [Review locally with /code-review](https://code.claude.com/docs/en/code-review-local)
- [Claude Ship](https://code.claude.com/docs/en/claude-ship) · [Code Review](https://code.claude.com/docs/en/code-review) · [Customize Code Review (REVIEW.md)](https://code.claude.com/docs/en/code-review-customize) · [PR Steward](https://code.claude.com/docs/en/pr-steward) · [PR Steward on your pull requests](https://code.claude.com/docs/en/pr-steward-pull-requests)
- [Claude Approvals](https://code.claude.com/docs/en/approvals) · [Set up Claude Approvals](https://code.claude.com/docs/en/approvals-setup) · [Policy file reference](https://code.claude.com/docs/en/approvals-policy) · [Approvals and your GitHub rules](https://code.claude.com/docs/en/approvals-github-rules)
- [Skills — run and verify your app](https://code.claude.com/docs/en/skills) · [Best practices](https://code.claude.com/docs/en/best-practices) · [/goal](https://code.claude.com/docs/en/goal)
- [Changelog](https://github.com/anthropics/claude-code/blob/main/CHANGELOG.md) (2.1.328–2.1.334 for `/code-review` scope, labels and `REVIEW.md`)
- Guidance posts: [How the Claude Code team thinks about verification](https://claude.dev/blog/how-the-claude-code-team-thinks-about-verification/) (2026-11-16) · [A practical guide to shipping with Claude Code](https://claude.dev/blog/the-work-after-you-open-a-pr/) (2026-11-24) · [Introducing Claude Ship](https://claude.com/resources/articles/introducing-claude-ship) (2026-11-23)

**Back to:** [README](../README.md)
