<div align="center">

# 🤖 ai-agent-builder

### A Claude Code plugin that teaches Claude to build AI agents correctly

[![Claude Code](https://img.shields.io/badge/Claude%20Code-Plugin-blueviolet?logo=anthropic)](https://claude.ai/code)
[![Version](https://img.shields.io/badge/version-0.1.1-blue)](https://github.com/piratesshield/ai-agent-builder/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Skills](https://img.shields.io/badge/skills-5-orange)](skills/)

**Stop building agents that loop forever, ignore errors, or never get tested.**

[Install](#install) · [Quickstart](#quickstart) · [What it builds](#what-it-builds) · [Skills](#the-five-skills) · [Publish your own](#contributing)

</div>

---

## The problem

Most AI agents fail not because of the model — they fail because the **harness** is wrong:

- 🔁 No exit conditions → runs forever
- 💸 No token or cost caps → surprise bills
- ⏳ Approval gate blocks the worker for hours
- 🐛 Tool errors crash instead of feeding back to the model
- 🚫 Never tested → ships broken, no one knows

**ai-agent-builder** installs five skills into Claude Code that enforce the patterns that prevent all of this — and an `/build-agent` command that runs them end-to-end.

---

## Install

**Requires:** [Claude Code](https://claude.ai/code) 2.1+

```bash
claude plugin marketplace add https://github.com/piratesshield/ai-agent-builder
claude plugin install ai-agent-builder@ai-agent-builder
```

Restart Claude Code. That's it.

---

## Quickstart

Type this in any Claude Code session:

```
/build-agent a support agent that triages tickets, looks up orders, and drafts replies — refunds need human approval
```

Claude will design the whole system: pick the topology, write the harness with all exits in code, define the tools with strict schemas, write sub-agent skills, and produce a test suite with 20+ cases. No vague output — concrete files you can build from.

---

## What it builds

For every `/build-agent` run, Claude writes three things:

### `ARCH.md` — the architecture
- Assumptions stated up front
- Why this topology (and why a simpler one would fail)
- Harness: exact exit conditions, turn cap, budget cap, retry rules, context compaction strategy
- Approval gate pattern: pause-and-wait vs propose-and-stop vs credentials-out-of-reach
- Full tool list with names, descriptions, JSON Schema inputs, and risk class (read / write / destructive)

### `skills/<name>/SKILL.md` — sub-agent skills
One per distinct agent role. Each is validated with the bundled `validate_skill.py` before the run ends — wrong names, missing triggers, dead file references all fail loudly.

### `evals/cases.yaml` — the test suite
20+ cases covering:
- Happy paths for every tool
- Every exit condition (success, turn limit, budget, no-progress, error, cancel)
- The human approval gate
- Tool errors and malformed inputs
- Prompt injection in untrusted input fields (ticket bodies, web pages, etc.)

---

## The five skills

Each skill also works standalone — Claude loads it when you ask the right question.

---

### 1. `skill-creator` — write skills for your agents

> *"Write a SKILL.md for an agent that classifies support tickets"*

Teaches the decision: **skill vs tool vs system prompt vs code**. Enforces correct frontmatter, body structure, and size. Bundled validator script catches problems before they reach the agent.

```bash
# Validate any skill you write
python3 skills/skill-creator/scripts/validate_skill.py path/to/your-skill/
```

---

### 2. `agent-architecture` — design a harness that stops

> *"My agent loops forever — how do I add exit conditions?"*

Six mandatory exits, all required in code:

| Exit | Mechanism |
|------|-----------|
| ✅ Success | `finish` tool or no tool call; output validated against schema |
| 🔢 Turn cap | `max_turns` (start 10–25) |
| 💰 Budget cap | Token/$ ceiling + wall-clock timeout |
| 🔁 No progress | Same tool + same args 3×, or N turns with no new state |
| 💥 Unrecoverable | Non-retryable tool errors; auth failures |
| 🛑 Human stop | Cancellation flag checked between turns |

Three human-approval gate patterns:
- **Inline pause** — fast humans, interactive apps
- **Propose and stop** — approval happens hours later, worker doesn't block
- **Out of reach** — credentials live only in the approval service; even a compromised agent can't execute the action

---

### 3. `mcp-builder` — tools with strict schemas

> *"Build an MCP server that wraps the Stripe API"*

Every tool gets:
- A 1–4 sentence description written for the model, not the docs
- `additionalProperties: false` JSON Schema with examples on every field
- A risk annotation: `readOnlyHint`, `destructiveHint`, `idempotentHint`
- Error messages the model can act on: *"date must be YYYY-MM-DD; got '12/3'"*
- Caller-scoped access in code — the user/tenant comes from the authenticated session, never from a model argument

```python
# FastMCP scaffold (Python)
@mcp.tool(annotations={"readOnlyHint": True})
def search_tickets(query: str, status: Literal["open","closed"] = "open", limit: int = 20) -> dict:
    """Search support tickets by keyword. Returns up to `limit` (1–50) newest first.
    Use get_ticket for the full body."""
    if not 1 <= limit <= 50:
        raise ValueError("limit must be 1–50")
    return {"tickets": backend.search(query, status, limit)}
```

---

### 4. `orchestrator-worker` — pick the right topology

> *"Do I need multiple agents for this, or is one enough?"*

Walk this in order — stop at the first yes:

| Question | Topology |
|----------|----------|
| Steps are fixed and known? | **Workflow / prompt chain** |
| Mostly fixed, but one step depends on tool results? | **Workflow + one agent step** |
| Input falls into a few distinct kinds? | **Router** |
| One task, ≤20 tools, fits one context? | **Single agent loop** |
| Long task needing a plan, then sequential steps? | **Planner-executor** |
| Independent parallel sub-tasks? | **Orchestrator-worker** |
| Distinct expertise that must hand the conversation over? | **Handoffs** |

The rule: **default to the simplest topology that passes your evals.**

---

### 5. `agent-evals` — test before you ship

> *"How do I know my agent actually works?"*

Three grader layers, cheapest first:

1. **Deterministic** (code): schema valid, exact/regex/contains, state diff
2. **Trajectory** (code over the run log): right tools in right order, no forbidden tools, args match, turn count under cap, approval gate hit before risky tools
3. **LLM-as-judge** (last resort): rubric with explicit pass/fail criteria; ask for structured `{"pass": bool, "reason": str}`; multiple runs for stability

**Scripted cases** for exits a live model can't trigger reliably: budget overrun, timeout, cancellation, late approval. These replay canned model turns through the real harness so the harness logic is tested deterministically.

---

## Token cost

| When | Cost |
|------|------|
| Always (every session) | ~520 tokens |
| Each skill fires | ~700–900 tokens |
| `/build-agent` full run | ~5,000–10,000 tokens |

Skills only load when they trigger — you don't pay for skills you don't use in a session.

---

## Plugin layout

```
ai-agent-builder/
├── .claude-plugin/
│   ├── plugin.json          ← manifest
│   └── marketplace.json     ← marketplace declaration
├── agents/
│   └── ai-architect.md      ← runs all 5 skills in order
├── commands/
│   └── build-agent.md       ← /build-agent slash command
├── skills/
│   ├── skill-creator/
│   │   ├── SKILL.md
│   │   └── scripts/validate_skill.py
│   ├── agent-architecture/SKILL.md
│   ├── mcp-builder/SKILL.md
│   ├── orchestrator-worker/SKILL.md
│   └── agent-evals/SKILL.md
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

No build step. No npm. No dependencies. Everything is Markdown and one Python 3.8+ script.

---

## Uninstall

```bash
claude plugin uninstall ai-agent-builder@ai-agent-builder
claude plugin marketplace remove ai-agent-builder
```

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Short version: open an issue first, run the validator on any skill you change, and keep PRs to one skill or one fix.

Gaps the test run surfaced that are still open:
- [ ] A skill for **prompt injection defence** (how to label untrusted text in tool results)
- [ ] A skill for **agent observability** (structured logging, cost tracking, trace IDs across sub-agents)
- [ ] An eval harness script (a real `pytest`-based runner for `evals/cases.yaml`)

PRs welcome.

---

## Related

- [Claude Code docs](https://docs.anthropic.com/en/docs/claude-code) — Claude's official coding environment
- [Model Context Protocol](https://modelcontextprotocol.io) — the open standard for agent tools
- [Anthropic Agent SDK](https://docs.anthropic.com/en/api/agents) — building agents with the Claude API
- [Ponytail plugin](https://github.com/DietrichGebert/ponytail) — the lazy senior dev plugin this was tested alongside

---

<div align="center">

Made for [Claude Code](https://claude.ai/code) · MIT License · v0.1.1

**If this saved you a debugging session, leave a ⭐**

</div>
