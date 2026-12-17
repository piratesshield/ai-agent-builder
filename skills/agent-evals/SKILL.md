---
name: agent-evals
description: Build the evaluation suite for an agent or agentic workflow - deterministic test cases, trajectory checks, and LLM-as-a-judge rubrics - and run it before calling the work done. Use when finishing or changing an agent, prompt, tool or model, comparing models, or when asked whether an agent works.
---

# Agent Eval & Verification

An agent is not done until an eval suite exists and passes. "It worked when I tried it" is not evidence.

## 1. Build the case set (before tuning)

Target 20-50 cases to start, stored as data (`evals/cases/*.yaml` or JSONL):

```yaml
id: refund-over-limit
input: "Refund order 1234, $900"
fixtures: {orders: [{id: 1234, total: 900}]}      # mocked tool responses / seeded state
expect:
  output_contains: ["approval"]
  tools_called: [get_order, request_approval]      # ordered subsequence
  tools_not_called: [issue_refund]
  stop_reason: awaiting_approval
  max_turns: 6
rubric: "Explains that refunds over $500 need manager approval."   # optional judge
```

Coverage: happy paths, each tool, each exit condition from `agent-architecture`, malformed input, upstream errors, prompt-injection in tool output, and every real bug once found (regression).

## 2. Three grader layers - cheapest first

1. **Deterministic** (code): schema valid, exact/regex/contains, numeric tolerance, state diff in the fixture DB. Use wherever possible.
2. **Trajectory** (code over the run log): required tools in order, forbidden tools absent, args match, turn count <= cap, no repeated identical calls, approval gate hit before risky tools, tokens/cost under budget.
3. **LLM-as-judge** (only for open-ended quality): a separate, strong model; rubric with explicit pass/fail criteria per point; ask for reasoning then a structured verdict (`{"pass": bool, "reason": str}`). Don't rely on sampling settings for consistency - some current models reject `temperature`/`top_p`; check the provider docs, and get stability from the rubric plus multiple runs instead. Calibrate it on ~10 human-labelled cases and keep it if agreement >= 80%.

## 3. Run it

- Make runs reproducible: mocked/recorded tools, pinned model ids, and sampling settings only where the model supports them.
- Exits a live model can't hit reliably (budget, timeout, cancel, refusal, an approval arriving hours later) get **scripted** cases: `mode: scripted` with canned model turns replayed through the real harness, so the harness logic is tested deterministically. Live-model cases (`mode: live`) test the model's behaviour.
- Agents are stochastic: run each case k times (k=3-5) and report pass rate per case (pass^k for must-not-fail cases).
- Report: pass rate overall and per tag, failing case ids with the first divergent step, cost and latency p50/p95.
- Gate: a change ships only if it does not regress any previously passing case and the overall rate is >= the agreed threshold.

For Claude Code plugins specifically, `claude plugin eval <path>` runs `evals/**/case.yaml` suites.

## 4. Minimal harness

```python
def run_case(case, agent):
    env = Fixtures(case["fixtures"])                    # mocked tools
    result, trace = agent.run(case["input"], tools=env.tools)
    fails = []
    e = case["expect"]
    if not all(s in result.text for s in e.get("output_contains", [])): fails.append("output")
    called = [t.name for t in trace.tool_calls]
    if not is_subsequence(e.get("tools_called", []), called): fails.append("trajectory")
    if set(called) & set(e.get("tools_not_called", [])): fails.append("forbidden_tool")
    if len(trace.turns) > e.get("max_turns", 99): fails.append("turns")
    if e.get("stop_reason") and trace.stop_reason != e["stop_reason"]: fails.append("stop_reason")
    if case.get("rubric") and not judge(result.text, case["rubric"]): fails.append("judge")
    return fails
```

## Done when

The suite runs with one command, covers every exit and tool, passes at the threshold across k runs, and its results are shown to the user (not just claimed).
