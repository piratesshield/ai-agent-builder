---
name: agent-architecture
description: Design the harness and control loop of an AI agent - exit conditions, max-turn and budget limits, retry/backoff, context compaction, state, and human-in-the-loop approval gates. Use when building or reviewing any agent loop, or when an agent loops forever, stalls, overruns tokens, or takes risky actions unchecked.
---

# Agent Harness & Loop Design

An agent is `while not done: think -> act (tool) -> observe`. Almost every production failure is in the harness, not the prompt. Every loop you build must answer the six questions below **in code**, not in the prompt.

## 1. Exit conditions (all required)

| Exit | Mechanism |
|------|-----------|
| Success | Pick ONE: a `finish(result)` tool, or a turn with no tool call. Validate the result against an output schema. If you use a `finish` tool and the model ends without calling it, nudge once ("call finish with your result"), then fail the run - some models can't be forced to call a tool |
| Turn cap | `max_turns` (start 10-25; raise only with eval evidence) |
| Budget cap | Token and/or $ ceiling and wall-clock timeout, checked every turn |
| No progress | Same tool + same args 3x, or N turns with no new state -> stop |
| Unrecoverable error | Non-retryable tool error / auth failure -> stop and report |
| Human stop | A cancel flag checked between turns |

Return *why* it stopped (`stop_reason`) with every result.

## 2. Retry and backoff

- Retry only transient errors: 429, 5xx, timeouts, connection resets. Never retry 4xx validation errors - feed them back to the model instead.
- Exponential backoff with jitter: `delay = min(cap, base * 2**attempt) * random(0.5, 1)`, honour `Retry-After`, max 3-5 attempts.
- Tool errors go back to the model as a tool result (`is_error: true` + a message that says how to fix the call), not as an exception that kills the loop.
- Make side-effecting tools idempotent (idempotency key) so a retry cannot double-act.

## 3. Context management

- Compaction is only needed when the context window, not your budget cap, is the binding limit. If the budget cap trips first (short runs, large windows), skip compaction and say so in the design.
- Track tokens per turn. At ~70-80% of the window, compact: summarize old turns into a state note (goals, facts learned, open items, decisions) and keep the last few turns verbatim.
- Truncate large tool outputs at the tool layer (head + tail + "N lines omitted"); store the full output by reference.
- Keep durable state (plan, findings, todo list) in a structured object outside the transcript; re-inject it each turn.
- Never let untrusted tool output (web pages, files, emails) act as instructions: wrap it and say so in the system prompt.

## 4. Human-in-the-loop gates

Classify each tool by risk at registration time:

| Risk | Examples | Gate |
|------|----------|------|
| read | search, read file, GET | auto |
| write-reversible | create draft, write to scratch | auto + log |
| write-irreversible / external | send, pay, delete, deploy, POST to prod | **pause for approval** |

Three gate patterns, strongest last:

1. **Inline pause** - the harness intercepts the call, shows the exact action + args, waits for approve / edit / reject, then resumes. Rejections go back to the model as a tool result. Only for a human who answers in seconds or minutes (interactive apps).
2. **Propose and stop** - the model's tool only *creates a pending request* (e.g. `propose_refund`); the run ends with `stop_reason: awaiting_approval`. When a human approves later (hours), a separate job executes it, or starts a new run with the decision. No worker blocks while waiting.
3. **Out of reach** - the risky tool isn't in the agent's process at all, and its credentials live only in the approval service. Even a prompt-injected agent or a harness bug can't execute it. Use for money, deletion and production changes.

## 5. State and observability

- Log every turn: turn #, tool, args (redacted), latency, tokens, error. This is your trajectory for `agent-evals`.
- Checkpoint state so a crashed run can resume.

## 6. Reference loop

```python
for turn in range(MAX_TURNS):
    if cancelled() or over_budget(): return stop("budget_or_cancel")
    resp = call_model_with_retry(messages, tools)          # backoff inside
    if not resp.tool_calls: return finish(validate(resp.text))
    for call in resp.tool_calls:
        if repeated(call, times=3): return stop("no_progress")
        if needs_approval(call) and not human_approves(call):
            messages.append(tool_result(call, "rejected by user", error=True)); continue
        messages.append(tool_result(call, run_tool_safely(call)))   # errors -> result, not raise
    if tokens(messages) > COMPACT_AT: messages = compact(messages, state)
return stop("max_turns")
```

## Done when

All six exits exist in code, every tool has a risk class, and `agent-evals` has a test that hits each exit at least once.
