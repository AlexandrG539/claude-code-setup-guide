---
description: "Modular rule files in .claude/rules/: path-scoped rules, glob patterns, sharing across projects (user-level rules vs symlinks), and five ready-to-use rule files. Read when a project needs coding standards beyond a minimal CLAUDE.md."
read_when:
  - "team coding standards span multiple domains (style, testing, security, git)"
  - "CLAUDE.md is growing toward the official 200-line target and needs splitting"
  - "different rules should apply to different paths"
topics: [rules, path-scoped-rules, coding-standards, glob-patterns]
verified: 2026-12-02
claude_code_version: "2.1.334"
---

# Chapter 3: Rules — Modular Guidelines

> Part of the [Claude Code Configuration Guide](../README.md) · **Previous:** [CLAUDE.md & Memory](02-claude-md-memory.md) · **Next:** [Permissions](04-permissions.md)

Rules are markdown files in `.claude/rules/` that organize guidelines by topic. Rules **without** `paths` frontmatter load at launch with the same priority as `.claude/CLAUDE.md`. Rules **with** `paths` frontmatter load only when Claude works with matching files — this is the main tool for keeping always-on context small.

All `.md` files under `.claude/rules/` are discovered recursively, so you can organize into subdirectories like `frontend/` or `backend/`. Project rules are skipped when `project` is excluded from `--setting-sources` (before 2.1.211 path-scoped and nested rules still loaded).

## When to Use Rules vs CLAUDE.md vs Skills

| Use CLAUDE.md for | Use Rules for | Use Skills for |
|-------------------|---------------|----------------|
| What the project is, key commands | Topic-specific guidelines | Multi-step procedures |
| Facts needed every session (<200 lines) | Path-scoped conventions | Reference material needed occasionally |
| Gotchas and decisions that aren't in the repo | Team-agreed standards per domain | Workflows triggered with `/<name>` |

Don't describe architecture or file layout in any of the three — "Claude reads the repo itself. Only write down what isn't in there" (official best practices).

## Path-Scoped Rules

```markdown
---
paths:
  - "src/api/**/*.ts"
  - "src/routes/**/*.ts"
---

# API Development Rules

- All endpoints must validate input with schema validation
- Use consistent response format: { data, error, meta }
- Return proper HTTP status codes
```

A path-scoped rule loads when Claude uses the **Read, Write, or Edit** tool on a matching file, or views one with a single-file Bash command that counts as a read (`cat`, `nl`, `bat`, `batcat`, `head`, `tail`, `sed -n 'X,Yp'`, `grep`, `egrep`, `fgrep`, `rg`, each on one file with no pipes or redirects) — not on every tool use. Matching also works through a symlinked checkout path.

**What patterns are relative to:** for a project rule, the directory that contains the rule's `.claude` folder; for a user-level rule (`~/.claude/rules/`), the session's primary working directory. To have path-scoped rules load for files in a sibling git worktree, start Claude Code in that worktree or move the session there with `/cd`.

Glob patterns support brace expansion:

```yaml
paths:
  - "src/**/*.{ts,tsx}"
  - "tests/**/*.test.ts"
```

| Pattern | Matches |
|---------|---------|
| `**/*.ts` | All TypeScript files in any directory |
| `src/**/*` | All files under `src/` |
| `*.md` | `.md` files anywhere under the base directory |
| `/*.md` | `.md` files directly in the base directory, not in subfolders |

Frontmatter facts: `paths` is the **only** field Claude Code reads (a YAML list or a comma-separated string); any other field is ignored. If the YAML doesn't parse, the frontmatter is ignored and the rule loads as unscoped — check with `claude --debug`. A rule's whole `paths` list shares a budget of 1,000 expanded patterns / 4 MiB (brace groups multiply); a pattern with a `[` that can't be read as a bracket expression is invalid and matches nothing (the rule's other patterns keep working) — to match a literal `[`, escape it inside single quotes: `'photos \[2024/**'`.

**Size limit (2.1.309+):** a path-scoped rule, like any instruction file that loads on demand, is truncated past a per-file limit — 40,000 characters with a 200K context window; with a 1M window, 200,000 on Opus 4.6 and Sonnet 4.6 and 150,000 on later models. Claude receives only the start plus a note to read the rest, so keep each rule file well under it.

## Sharing Rules Across Projects

**Default — user-level rules.** Personal rules in `~/.claude/rules/` apply to every project on your machine and load before project rules. Neither set overrides the other: if a user rule and a project rule conflict, Claude may follow either one, so keep them consistent. For team-shared standards, commit the rule files. A [plugin](05-plugins.md) can't carry rule files — to distribute instructions through a plugin, write them as a skill.

**Escape hatch — symlinks.** `.claude/rules/` supports symlinks (circular links are handled), but a link whose target is **outside the working directory** is treated like an external import: the linked rules don't load until you approve external imports for the project (a one-time dialog at the start of an interactive session), and after approval **only rules without `paths` load** — path-scoped rules can't be shared this way. Links to network paths (`\\server\share`, `/net/...`) are never followed.

```bash
# Share a rules directory across projects (unscoped rules only, needs approval once per project)
ln -s ~/shared-claude-rules .claude/rules/shared

# Share a single rule file
ln -s ~/company-standards/security.md .claude/rules/security.md
```

`claudeMdExcludes` patterns match a symlinked rule by either its path under `.claude/rules/` or its link target (2.1.239+).

## Recommended Rule Files

### `.claude/rules/coding-style.md`

```markdown
# Coding Style

- Prefer immutability — use const/readonly/final where possible
- Early returns over nested conditionals
- Max function length: 50 lines — split if larger
- Max file length: 300 lines — split if larger
- No magic numbers — use named constants
- Group imports: stdlib > external > internal > types
- Named exports over default exports (easier to refactor/search)
```

### `.claude/rules/testing.md`

```markdown
# Testing Rules

- Test behavior, not implementation details
- Arrange-Act-Assert pattern for all tests
- Descriptive names: "should [expected] when [condition]"
- Mock at boundaries (network, database, filesystem) not internal modules
- Never test private/internal functions directly
- Use factories/fixtures for test data — not inline literals
- Colocate tests with source: `foo.ts` > `foo.test.ts`
- Every new feature/endpoint needs at least one test
- Run the specific test file, not the full suite
- Flaky tests: don't skip them, add sleeps, or retry until green — find the root cause, or delete the test and write down why
```

### `.claude/rules/security.md`

```markdown
# Security Rules

- Never log sensitive data (passwords, tokens, PII)
- Always validate and sanitize user input on the server
- Use parameterized queries — never string concatenation for SQL
- Store secrets in environment variables, never in code
- Never commit .env, credentials, or API keys
- Hash passwords with modern algorithms (argon2/bcrypt) — never MD5/SHA
- Rate limit all public endpoints
- CORS: whitelist specific origins, never wildcard in production
- Never expose stack traces or internal error details to clients
```

### `.claude/rules/git-workflow.md`

```markdown
# Git Workflow

- Conventional commits: `type(scope): description`
  - Types: feat, fix, docs, style, refactor, perf, test, chore, ci
- Imperative mood: "add feature" not "added feature"
- Keep commits atomic — one logical change per commit
- Never force-push to main/master
- Feature branches for all changes
```

### `.claude/rules/agent-delegation.md`

The `build-fixer` and `planner` agents named below are the [Chapter 9](09-subagents.md) templates — install them first, or delete those lines.

```markdown
# Agent Delegation Rules

When to delegate:
- Security-sensitive changes (auth, payments, secrets): run /security-review
  before the PR
- Completed features: run /code-review on the branch before pushing (it
  reports bugs and CLAUDE.md violations; /simplify is the cleanup pass)
- Build or type errors: delegate to the build-fixer agent
- Features touching 3+ files: plan first (plan mode or the planner agent)

When NOT to delegate:
- Simple single-file edits
- Typo fixes
- Configuration changes
```

Remember: rules shape behavior but don't enforce it. Pair a "never force-push" rule with a [hook](07-hooks.md) or a [permission deny rule](04-permissions.md) for actual enforcement — and note that the auto-mode classifier reads your CLAUDE.md too, so the same sentence steers both Claude and the classifier. Don't reach for `IMPORTANT` or capitals when a rule gets missed: current models follow a plainly worded line, and emphasis "mostly makes Claude over-apply the rule" (official best practices) — a rule that can't bend becomes a hook or a deny rule.

---

**Sources (official):**
- [Memory — organize rules with .claude/rules/, path-specific rules, per-file size limit](https://code.claude.com/docs/en/memory#organize-rules-with-claude%2Frules%2F)
- [Tools reference — Bash commands that count as a read](https://code.claude.com/docs/en/tools-reference)
- [Best practices — what you can stop doing](https://code.claude.com/docs/en/best-practices)

**Next:** [Chapter 4: Permissions →](04-permissions.md)
