---
description: Design and build an AI agent or multi-agent system end to end (topology, harness, tools, skills, evals)
argument-hint: <what the agent should do>
---

Build this agentic system: $ARGUMENTS

Follow the `ai-architect` workflow from the ai-agent-builder plugin: requirements -> topology (`orchestrator-worker`) -> harness (`agent-architecture`) -> tools (`mcp-builder`) -> sub-agent skills (`skill-creator`) -> evals (`agent-evals`). Load each skill when you reach its step. If the request is empty or too vague to pick a topology, ask up to 3 questions first. Finish only after the eval suite has run, and show its results.
