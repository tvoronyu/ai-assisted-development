"""Reporting agent — aggregates transaction outcomes into summary."""

import json
import logging
from decimal import Decimal
from pathlib import Path

from agents.base import audit, get_audit_logger, now_iso, to_decimal


def build_summary(results: list[dict]) -> dict:
    """Build aggregate summary from transaction outcomes.

    Args:
        results: list of outcome dicts (rejected or scored)

    Returns:
        summary dict with totals, per-currency settlement, and transactions list
    """
    total_count = len(results)
    rejected_count = 0
    flagged_count = 0
    settled_by_currency: dict[str, Decimal] = {}

    transactions = []

    for result in results:
        status = result.get("status", "")
        txn_id = result.get("transaction_id", "UNKNOWN")

        if status == "rejected":
            rejected_count += 1
            transactions.append({
                "transaction_id": txn_id,
                "status": "rejected"
            })
        else:
            risk_score = result.get("risk_score", 0)
            flagged = result.get("flagged", False)
            reasons = result.get("reasons", [])
            amount_str = result.get("amount", "0")
            currency = result.get("currency", "USD")

            if flagged:
                flagged_count += 1

            amount = to_decimal(amount_str)
            if currency not in settled_by_currency:
                settled_by_currency[currency] = Decimal("0")
            settled_by_currency[currency] += amount

            transactions.append({
                "transaction_id": txn_id,
                "status": status,
                "risk_score": risk_score,
                "reasons": reasons
            })

    validated_count = total_count - rejected_count

    settled_by_currency_str = {
        cur: str(settled_by_currency[cur])
        for cur in sorted(settled_by_currency.keys())
    }

    summary = {
        "generated_at": now_iso(),
        "total": total_count,
        "validated": validated_count,
        "rejected": rejected_count,
        "flagged": flagged_count,
        "settled_by_currency": settled_by_currency_str,
        "transactions": transactions
    }

    return summary


def process(results_dir: Path, logger: logging.Logger | None = None) -> dict:
    """Process results directory and build pipeline summary.

    Args:
        results_dir: directory containing outcome JSON files (rejected and scored)
        logger: optional logger

    Returns:
        summary dict
    """
    if logger is None:
        logger = get_audit_logger("reporting_agent")

    results = []

    outcome_files = sorted(results_dir.glob("*.json"))
    for file_path in outcome_files:
        if file_path.name == "pipeline-summary.json":
            continue
        with open(file_path) as f:
            msg = json.load(f)
            data = msg.get("data", msg)
            results.append(data)

    summary = build_summary(results)

    summary_path = results_dir / "pipeline-summary.json"
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2, default=str)

    audit(logger, "SYSTEM", "summary written")
    return summary


def render_text(summary: dict) -> str:
    """Render summary as human-readable text report.

    Args:
        summary: summary dict

    Returns:
        formatted text report
    """
    lines = [
        "=" * 60,
        "PIPELINE SUMMARY REPORT",
        "=" * 60,
        f"Generated: {summary.get('generated_at', 'N/A')}",
        "",
        f"Total processed: {summary.get('total', 0)}",
        f"Validated: {summary.get('validated', 0)}",
        f"Rejected: {summary.get('rejected', 0)}",
        f"Flagged for review: {summary.get('flagged', 0)}",
        "",
        "Settled by currency:",
    ]

    settled = summary.get("settled_by_currency", {})
    if settled:
        for currency in sorted(settled.keys()):
            amount = settled[currency]
            lines.append(f"  {currency}: {amount}")
    else:
        lines.append("  (none)")

    flagged_txns = [
        t for t in summary.get("transactions", [])
        if t.get("flagged") or t.get("status") == "flagged"
    ]

    if flagged_txns:
        lines.append("")
        lines.append("Flagged transactions:")
        for txn in flagged_txns:
            txn_id = txn.get("transaction_id", "UNKNOWN")
            reasons = txn.get("reasons", [])
            reason_str = ", ".join(reasons) if reasons else "N/A"
            lines.append(f"  {txn_id}: {reason_str}")

    lines.append("=" * 60)
    return "\n".join(lines)
