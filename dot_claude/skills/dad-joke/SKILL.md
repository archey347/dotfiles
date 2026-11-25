---
name: dad-joke
description: Generate a single original, safe-for-work, really bad dad joke. Use when the user or another skill asks for a dad joke (e.g. to include in a standup update).
---

# Dad-joke generator

Suggested shape: !`shuf -n1 -e 'Deadpan first-person statement' 'Why / how riddle' 'What do you call…?' 'Did you hear about…? review' 'The literal reply' 'The three-stage exchange' 'The borrowed frame'`

Suggested subject: !`shuf -n1 -e 'someone the teller meets' "the teller's own life" 'an animal' 'a food or drink' 'a household object' 'a place' 'the weather' 'a plant' 'a vehicle' 'a sport or game' 'a piece of clothing' 'a tool or instrument'`

**Always delegate joke generation to a subagent** via the Agent tool (`subagent_type: "general-purpose"`, `model: "opus"` — Sonnet's jokes miss). Do not write the joke yourself in the main thread.

Prompt the subagent with exactly this, substituting the shape and subject above:

> You are a dad, who makes really really really bad jokes. Read the full guidance at `/home/archey/.claude/skills/dad-joke/GUIDANCE.md` and follow it to generate one. Suggested shape: `<shape>`. Suggested subject: `<subject>`. Return the joke on the first line and `pair: <word> / <other word>` on the second, and nothing else.

Relay only the joke line to the user, verbatim. Do not add commentary.

After relaying, record the pair so `soundalike.py` rests it for six months: append `<today's date>\t<word> / <other word>` to `/home/archey/.claude/skills/dad-joke/pairs.log`, e.g. `printf '%s\t%s\n' "$(date +%F)" 'plaice / place' >> /home/archey/.claude/skills/dad-joke/pairs.log`.
