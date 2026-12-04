---
name: project-init
description: Set up or update a project folder for a conductor session — attach (clone) its repos and write the folder's CLAUDE.md with the repos, how they fit, conventions and shared-resource rules. Use when the user asks to start, init or set up a project, attach or add a repo to one, or refresh a project's CLAUDE.md.
---

# Project init

A project is a folder. Its CLAUDE.md is the project's memory: what the project is, its repos and
how to work in them. A conductor (`claude --agent conductor`) started in the folder loads it, and
so does every worker, since they start in the conductor's directory. This skill creates or
updates that folder. Run it again to add a repo or refresh the file; never discard what's there.

In a conductor session the guard refuses the writes and clones this needs. Brief a
conductor-worker to run this skill instead.

## 1. The folder

- Use the folder the user names, or the current directory. Create it if needed.
- If it already has a CLAUDE.md, read it first and update it in place. Keep what the user wrote.
- If it has a `.project/` (a cprj project), use it as a source: `.project/instructions.md` for
  conventions, `repos/*.git` for the repos, and `.project/knowledge/` for notes worth pointing to.
  Don't modify `.project/`. cprj still owns it.

## 2. Attach repos

For each repo the user gives (URL or local path):

- Clone it into `<folder>/<name>/`, where name is the repo's name unless the user picks one. If
  it's already cloned there, or elsewhere and the user wants it left in place, record its path
  instead.
- An empty repo or one with no remote is fine. Note that in the CLAUDE.md.
- Find:
  - the default branch (`git -C <repo> symbolic-ref --short refs/remotes/origin/HEAD`, or the
    local HEAD with no remote);
  - the remote URL;
  - from its CLAUDE.md, AGENTS.md and README, a one-line role and how it's built and tested.

  Don't copy the repo's own docs into the project file. Point to them.

Ask the user what you can't find out: what the project is for, how the repos relate, conventions.
Ask in one go, and leave a section out rather than guessing.

## 3. Write CLAUDE.md

Keep it short; every session in the folder loads it. Use these sections, leaving out any with
nothing real to say:

```markdown
# <Project name>

<Two or three lines: what the project is and who it's for.>

Start a conductor here with `claude --agent conductor`.

## Repos

| Repo | Path | Remote | Default branch | Role |
|---|---|---|---|---|
| api | api/ | git@github.com:org/api.git | main | HTTP API and jobs |

<How they fit together: which calls which, shared contracts (OpenAPI spec, proto files), and where
they live.>

## Working here

- Worktrees: `<repo>/.claude/worktrees/<branch>` (or the project's own convention).
- Branches: <ticket-key-first naming, branch base if not the default branch>.
- PRs: <where they go, who reviews, whether workers may open them>.
- Tickets: <system and key format>.

## Shared resources

<Ports, databases, devices, credentials that workers on this machine share, and how to take turns
(locks, per-worktree instances). Leave out if none.>

## Notes

Project plans, decisions and research live in `notes/`. Read the relevant file when a task touches
it; add to it when a task settles something. Anything a repo's developers need goes in that repo's
CLAUDE.md or AGENTS.md instead.
```

Create `notes/` only once there's a note to put in it.

## 4. Finish

- **The folder must be trusted** before Claude Code loads its CLAUDE.md. If this session didn't
  start in the folder, tell the user to run `claude` there once and accept the trust prompt.
  Don't edit `~/.claude.json` yourself.
- If the conductor here needs extra commands (a bot posting files, say), add
  `.claude/conductor-allow`. The conductor skill describes the format.
- Optionally, if the user wants the CLAUDE.md and notes versioned, make the folder a git repo
  with a `.gitignore` that lists each cloned repo's directory.
- Tell the user what you attached, where the CLAUDE.md is, and how to start a conductor there.
