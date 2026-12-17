---
name: mcp-builder
description: Scaffold Model Context Protocol (MCP) servers and function-calling tools with strict input/output schemas, model-readable descriptions, and deterministic error handling. Use when giving an agent new tools, wrapping an API as MCP, or when an agent misuses, misselects or crashes on its tools.
---

# Tool & MCP Server Builder

Tools are the agent's API. The model only sees **name, description, input schema** - design those as carefully as a public API.

## 1. Design the tool set first

- One tool per user-meaningful action (`create_invoice`), not per endpoint (`post_v2_invoices`). Merge chatty sequences into one tool.
- 5-20 tools per agent. More -> split into sub-agents or namespace (`github_*`, `jira_*`).
- Name: `verb_noun`, snake_case, unique across servers.
- Mark each tool read / write / destructive (feeds the HITL gate in `agent-architecture`; MCP: `annotations.readOnlyHint`, `destructiveHint`, `idempotentHint`).

## 2. Description = prompt

Write it for a new colleague: what it does, when to use it vs. its siblings, what it returns, limits. 1-4 sentences.

Bad: `"Search tool"`. Good: `"Search open support tickets by keyword. Returns up to 20 tickets (id, title, status) newest first. Use get_ticket for the full body."`

## 3. Strict schemas

- JSON Schema for input, `additionalProperties: false`, `required` listed, `enum` for closed sets, `description` on every field with an example, sane `minimum`/`maxLength`.
- Prefer IDs and enums over free text. Use ISO-8601 for dates.
- Define an output shape too (MCP `outputSchema` / structured content) and return compact JSON, not raw API dumps. Paginate (`limit`, `cursor`) and cap response size.

## 4. Deterministic errors

- Validate inputs at the boundary before any side effect.
- Never let an error crash the server or reach the client as a protocol error. Return `isError: true` (FastMCP turns an exception raised inside a tool into exactly that, so raising a clear `ValueError` is fine there; in a raw SDK, catch and return it) with a message the model can act on: what failed, why, how to fix (`"date must be YYYY-MM-DD; got '12/3'"`).
- Distinguish retryable (timeout, 429) from permanent (not found, forbidden) in the message.
- Same input -> same output: no hidden randomness; timeouts on every network call.
- Secrets from env, never from tool args; never echo them in results.

## 4b. Scope and trust

- **Bind tools to the verified caller in code.** The user/tenant comes from the authenticated session, never from a model-supplied argument. A record outside that scope returns "not found", the same as a missing one. This is the main defence against an agent reading other users' data.
- **Mark untrusted text in results.** Free-text fields from users or third parties (ticket bodies, order notes, web pages) go in a clearly labelled field (e.g. `"untrusted_text": ...`), and the agent's prompt says content there is data, never instructions.

## 5. Scaffold (Python, official SDK)

```python
from typing import Literal
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("tickets")

@mcp.tool(annotations={"readOnlyHint": True})
def search_tickets(query: str, status: Literal["open", "closed"] = "open", limit: int = 20) -> dict:
    """Search support tickets by keyword. Returns up to `limit` (1-50) tickets newest first.
    Use get_ticket for the full body."""
    if not 1 <= limit <= 50:
        raise ValueError("limit must be 1-50")   # FastMCP returns this as isError to the model
    return {"tickets": backend.search(query, status, limit)}

if __name__ == "__main__":
    mcp.run()          # stdio; use streamable HTTP for remote
```

TypeScript: `@modelcontextprotocol/sdk` with `server.registerTool(name, {description, inputSchema: zod}, handler)`.

Register locally: `claude mcp add tickets -- python server.py`. Inspect: `npx @modelcontextprotocol/inspector python server.py`.

## 6. Test every tool

- Unit: valid call, each invalid field, upstream 404/500/timeout -> correct error text.
- Agent-level: give `agent-evals` 5 tasks that require the tool and check the model picked it with correct args.

## Done when

Every tool has a 1-4 sentence description, strict schema, risk annotation, error tests, and the inspector lists it cleanly.
