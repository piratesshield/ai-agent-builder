---
name: skill-creator
description: Author, split and validate SKILL.md files for the sub-agents of an agentic system you are building. Use when a new agent needs a skill, an existing skill is too long or triggers wrongly, or you must decide what goes in a skill versus a tool, a prompt or code.
---

# Skill Creator (meta-skill)

A skill is a folder the agent loads on demand: `SKILL.md` (frontmatter + instructions) plus optional `scripts/`, `references/`, `assets/`. Only the frontmatter `description` is always in context; the body loads when the skill triggers; bundled files load only when the body points to them. Design for that.

## 1. Decide it should be a skill

| Need | Put it in |
|------|-----------|
| Deterministic, repeatable operation (parse, call API, transform) | A **tool** or a `scripts/` file the skill runs |
| Procedure, judgment, house style, checklist | A **skill** |
| Always-on rule (safety, identity, output format) | The agent's **system prompt** |
| Large lookup data (schemas, API docs, tables) | `references/*.md`, linked from the skill |

If the same 5+ lines of code would be rewritten each run, ship them as a script.

## 2. Write the frontmatter

```yaml
---
name: kebab-case-name          # matches the folder; <= 64 chars
description: <what it does>. Use when <concrete triggers: user phrases, file types, situations>.
---
```

The description is the trigger. Rules:
- Say **what** and **when**, third person, <= 1024 chars.
- Name the nouns a user would actually type ("PDF", "invoice", "MCP server").
- Add "Do not use for X" when a sibling skill overlaps.

## 3. Write the body

- Lead with the workflow as numbered steps; imperative voice ("Run", "Check").
- Explain *why* behind any hard rule, in one line, so the model can generalize.
- Give one concrete input -> output example per non-obvious step.
- Keep `SKILL.md` under ~500 lines; move detail to `references/` and say exactly when to read each file.
- State the exit: what "done" looks like and what to return.
- No secrets, no absolute paths from your machine, no time-sensitive facts without a date.

## 4. Modularize across sub-agents

- One skill = one job. If the description needs "and" twice, split it.
- Shared conventions (output schema, logging, error format) go in one shared conventions reference file that each skill links, not copied into each.
- Give each sub-agent only the skills its role needs; fewer descriptions = better triggering.

## 5. Validate

Run the bundled checker on each skill folder:

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/skills/skill-creator/scripts/validate_skill.py" path/to/skill-folder
```

Then test triggering - **only if the runtime picks skills by description** (Claude Code, Agent SDK, skill-enabled API): write 3 prompts that should fire the skill and 2 near-misses that should not, run them, and fix the description until all 5 behave. Hand those prompts to `agent-evals` as regression cases.

If your own harness loads skills **by role** (the code injects them into each sub-agent's prompt), skip the triggering test; instead test that each role's agent follows the skill on 2-3 tasks.

## Done when

- Validator passes, triggering (or role) test passes, and every bundled file is referenced from `SKILL.md`.
