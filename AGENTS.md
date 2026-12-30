# Instructions for AI coding agents

Any agent (Claude Code, Codex or another) starts here.

1. Read `CLAUDE.md`. Despite its name, its rules apply to every agent.
2. Read `docs/HANDOFF.md` for the current state, then `docs/STEP_BY_STEP.md` for the next substep.
3. Do **one substep**, following the loop at the top of that file. Then stop and wait for "next".

Rules that must hold even if your tool doesn't load this repo's hooks:
- Never read, print, edit or commit `.env` files, or anything in `data/private/`.
- Never copy textbook text. Never commit company data.
- Ask before spending money, deploying, or changing a real database.
- Never claim something works without running it and showing the output.

Project skills are in `.claude/skills/*/SKILL.md` and reviewer roles in `.claude/agents/*.md`. If your
tool doesn't load them, read the relevant file and follow it as plain instructions.
