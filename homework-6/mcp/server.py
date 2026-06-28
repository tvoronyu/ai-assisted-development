"""FastMCP server exposing the banking pipeline results as MCP tools and a resource.

Tools:
    get_transaction_status(transaction_id) -> current outcome for one transaction
    list_pipeline_results()                -> summary of all processed transactions
Resource:
    pipeline://summary                     -> latest pipeline run summary as text
"""

import json
from pathlib import Path

from mcp.server.fastmcp import FastMCP

RESULTS_DIR = Path(__file__).resolve().parent.parent / "shared" / "results"
SUMMARY_FILE = RESULTS_DIR / "pipeline-summary.json"

mcp = FastMCP("pipeline-status")


def _load_json(path: Path) -> dict | None:
    """Load a JSON file, returning None if missing or unreadable."""
    if not path.exists():
        return None
    try:
        with open(path) as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


@mcp.tool()
def get_transaction_status(transaction_id: str) -> dict:
    """Return the current pipeline outcome for a single transaction.

    Reads shared/results/{transaction_id}.json produced by the pipeline.
    """
    outcome = _load_json(RESULTS_DIR / f"{transaction_id}.json")
    if outcome is None:
        return {"transaction_id": transaction_id, "found": False,
                "error": "no result found"}
    data = outcome.get("data", outcome)
    return {
        "transaction_id": transaction_id,
        "found": True,
        "status": data.get("status", "unknown"),
        "risk_score": data.get("risk_score"),
        "flagged": data.get("flagged"),
        "reasons": data.get("reasons", []),
        "reason": data.get("reason"),
        "amount": data.get("amount"),
        "currency": data.get("currency"),
    }


@mcp.tool()
def list_pipeline_results() -> dict:
    """Return a summary of all processed transactions from the latest run."""
    summary = _load_json(SUMMARY_FILE)
    if summary is None:
        return {"available": False, "error": "no pipeline summary found; run the pipeline first"}
    return {
        "available": True,
        "total": summary.get("total", 0),
        "validated": summary.get("validated", 0),
        "rejected": summary.get("rejected", 0),
        "flagged": summary.get("flagged", 0),
        "settled_by_currency": summary.get("settled_by_currency", {}),
        "transactions": summary.get("transactions", []),
    }


@mcp.resource("pipeline://summary")
def pipeline_summary() -> str:
    """Return the latest pipeline run summary as human-readable text."""
    summary = _load_json(SUMMARY_FILE)
    if summary is None:
        return "No pipeline summary available. Run the pipeline first."
    lines = [
        f"Generated: {summary.get('generated_at', 'N/A')}",
        f"Total: {summary.get('total', 0)}",
        f"Validated: {summary.get('validated', 0)}",
        f"Rejected: {summary.get('rejected', 0)}",
        f"Flagged: {summary.get('flagged', 0)}",
        "Settled by currency:",
    ]
    for cur, amount in sorted(summary.get("settled_by_currency", {}).items()):
        lines.append(f"  {cur}: {amount}")
    return "\n".join(lines)


if __name__ == "__main__":
    mcp.run()
