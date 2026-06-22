# Research Notes — context7 MCP queries

> Documented per Task 2 / Task 4. context7 was used during code generation to look up
> framework/library patterns. The insights below are reflected in the committed code.
>
> The context7 query result is captured in `docs/screenshots/mcp-interaction-2.png`
> (FastMCP lookup). The technical insights are applied in `agents/base.py` and `mcp/server.py`.

---

## Query 1: Decimal / monetary arithmetic in Python

- **Search**: "Python decimal module — quantize and rounding for money"
- **context7 library ID**: `/python/cpython` (stdlib `decimal`)
- **Applied**:
  - Use `Decimal` constructed from **strings**, never `float`, to avoid binary FP error
    (`Decimal("0.1")` not `Decimal(0.1)`). See `base.to_decimal()`.
  - Quantize to 2 decimal places with `ROUND_HALF_UP` for consistent, auditable money values:
    `amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`. See `base.quantize_money()`.
  - Serialize `Decimal` to JSON as strings (`json.dump(..., default=str)`) to preserve precision
    across the file-based message protocol.

## Query 2: FastMCP server — tools and resources

- **Search**: "FastMCP Python server: define tools and resources, run over stdio"
- **context7 library ID**: `/prefecthq/fastmcp` (official FastMCP repo returned by context7;
  the same API is shipped in the `mcp` package as `mcp.server.fastmcp.FastMCP`)
- **Applied**:
  - Instantiate `FastMCP("pipeline-status")` and register tools with the `@mcp.tool()` decorator;
    type hints on parameters become the tool input schema (`get_transaction_status(transaction_id: str)`).
  - Register a readable resource with `@mcp.resource("pipeline://summary")` returning text.
  - Run the server over stdio with `mcp.run()` so it matches the `mcp.json` launch command
    (`python mcp/server.py`). See `mcp/server.py`.
