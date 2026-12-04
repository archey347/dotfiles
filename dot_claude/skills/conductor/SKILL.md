---
name: conductor
description: How to run a conductor session (`claude --agent conductor`, a main session that only routes work to background subagents) and the allow file that widens what it may run. Use when the user asks to start or set up a conductor, or why the conductor refused a command. Setting up a project folder is the project-init skill.
---

# Conductor

A conductor is a Claude Code main session that routes and judges while background subagents
(`conductor-worker`) do the work. Its pieces:

- `~/.claude/agents/conductor.md`: the role, used as the main session's system prompt.
- `~/.claude/agents/conductor-worker.md`: the default worker.
- `guard` (beside this file): a PreToolUse hook. In a session started with `--agent conductor`
  only, it refuses edits and any Bash that isn't read-only or coordination. Subagents and other
  sessions are untouched. Both hooks are wired up in `~/.claude/settings.json` via `hooks.json`.
- `start-check`: a SessionStart hook, also only for `--agent conductor`. If neither the start
  folder nor a parent below `$HOME` has a CLAUDE.md or AGENTS.md, it warns the user and the model,
  names project subfolders nearby, and offers project-init.
- `test-guard`: fixture tests for the guard. Run it after changing `guard`.

## Starting one

```bash
claude --agent conductor                              # interactive
claude --agent conductor --permission-mode dontAsk    # unattended, e.g. a chat bot
```

Start it in the project folder, whose CLAUDE.md (written by the project-init skill) lists the
repos and conventions; the conductor and its workers both load it. The folder must be trusted.

## Letting a conductor do more

Some setups need the conductor to run a few more commands itself. A chat bot posting files is an
example. Put a `.claude/conductor-allow` file in the directory the conductor starts in, or any
parent of it:

```
# write: a path prefix the conductor may edit (relative to the folder holding .claude/)
write: notes/
# run: a command prefix it may run, after leading VAR=value words; `git -C <dir>` is ignored
run: curl -sS -T
```

Keep it short. Anything that's real work belongs to a worker.
