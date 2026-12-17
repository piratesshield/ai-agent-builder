---
name: orchestrator-worker
description: Choose and implement the topology of an agentic system - single-agent loop, workflow chain, router, planner-executor, orchestrator-worker, or peer handoffs - and how agents share state. Use when one agent is not enough, when deciding whether to add sub-agents, or when designing multi-agent routing, delegation and handoffs.
---

# Multi-Agent Orchestration

Default to the **simplest** topology that passes evals. Each extra agent adds latency, cost (multi-agent runs often use several times the tokens), and failure points.

## 1. Pick the topology

Walk this in order; stop at the first yes.

| Question | Topology |
|----------|----------|
| Steps are fixed and known? | **Workflow / prompt chain** (code calls the model per step; no agent loop) |
| Mostly fixed steps, but one step depends on what tools return? | **Workflow with one agent step** (code runs the fixed steps; a bounded agent loop handles the open-ended one) |
| Input falls into a few distinct kinds, each with its own handling? | **Router** -> specialised handler per kind |
| One task, <= ~20 tools, fits one context? | **Single agent loop** (see `agent-architecture`) |
| Long task that needs a plan, then mostly sequential steps? | **Planner-executor** (plan once, execute, re-plan on failure) |
| Work splits into independent parallel sub-tasks (research, many files, many targets)? | **Orchestrator-worker** |
| Distinct expertise that must hand the *conversation* over (triage -> billing)? | **Handoff / peer agents** |

## 2. Orchestrator-worker contract

- Orchestrator: decomposes, dispatches, merges. It does not do worker-level work.
- Each worker task brief must contain: objective, inputs, constraints (tools, budget, max turns), **output schema**, and done-criteria. Vague briefs cause duplicated or missed work.
- Workers get only the tools and skills their role needs, and a fresh context.
- Workers return structured results (JSON matching the schema) + a short summary, never their whole transcript.
- Run independent workers in parallel; cap concurrency; time out stragglers and proceed with partial results flagged.
- Orchestrator validates each result, retries a failed worker once with the error, then reports gaps.

## 3. Planner-executor contract

- Plan = ordered list of steps with expected output each. Store it as state, not prose.
- Executor runs one step at a time; on failure the planner re-plans from current state (cap re-plans at 2-3).

## 4. Shared state vs. handoffs

| Pattern | Use when | Rule |
|---------|----------|------|
| Shared blackboard (DB/file/state object) | Workers produce facts others read | Single writer per key or append-only log; record which agent wrote what |
| Message passing (return values) | Tree-shaped delegation | Parent owns the merge |
| Handoff | Control of the user conversation moves | Pass a compact summary + state, not the raw transcript; the receiver's prompt states it was handed off |

## 5. Guardrails across agents

- Global budget and turn caps at the orchestrator, not just per worker.
- No unbounded recursion: workers cannot spawn workers unless depth < N.
- Approval gates apply to every agent that holds a risky tool.
- Log a trace id across all agents so `agent-evals` can replay the whole trajectory.

## Done when

You can state in one sentence why a simpler topology fails this task, every worker has a brief template with an output schema, and the global caps exist in code.
