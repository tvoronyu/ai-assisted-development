"""Fraud detector agent — scores transactions for fraud risk."""

import logging
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from agents.base import (
    audit,
    get_audit_logger,
    make_message,
    to_decimal,
    write_message,
    write_result,
)

HIGH_VALUE_THRESHOLD = Decimal("10000")


def score_transaction(data: dict) -> dict:
    """Score a validated transaction for fraud risk.

    Args:
        data: validated message data dict with transaction_id, amount, currency,
              timestamp, optional metadata

    Returns:
        dict with transaction_id, risk_score (int), flagged (bool), reasons (list),
        amount, currency
    """
    txn_id = data.get("transaction_id", "UNKNOWN")
    amount_str = data.get("amount", "0")
    currency = data.get("currency", "")
    timestamp_iso = data.get("timestamp", "")
    metadata = data.get("metadata", {})

    amount = to_decimal(amount_str)
    risk_score = 0
    reasons = []

    if amount > HIGH_VALUE_THRESHOLD:
        risk_score += 50
        reasons.append("high_value")

    try:
        dt = datetime.fromisoformat(timestamp_iso.replace("Z", "+00:00"))
        hour = dt.astimezone(UTC).hour
        if 0 <= hour <= 5:
            risk_score += 20
            reasons.append("off_hours")
    except (ValueError, AttributeError):
        pass

    country = metadata.get("country", "")
    if country and country != "US":
        risk_score += 15
        reasons.append("cross_border")

    flagged = bool(amount > HIGH_VALUE_THRESHOLD or risk_score >= 50)

    return {
        "transaction_id": txn_id,
        "risk_score": risk_score,
        "flagged": flagged,
        "reasons": reasons,
        "amount": amount_str,
        "currency": currency
    }


def process(
    message: dict,
    output_dir: Path,
    results_dir: Path | None = None,
    logger: logging.Logger | None = None
) -> dict:
    """Score a validated transaction and write result message.

    Args:
        message: validated message from transaction_validator
        output_dir: directory for intermediate scored messages
        results_dir: optional directory for final scored outcomes
        logger: optional logger

    Returns:
        score result dict
    """
    data = message.get("data", {})
    result = score_transaction(data)
    txn_id = result["transaction_id"]

    if logger is None:
        logger = get_audit_logger("fraud_detector")

    status = "flagged" if result["flagged"] else "scored"
    msg = make_message(
        "fraud_detector",
        "reporting_agent",
        "scored",
        {
            "transaction_id": txn_id,
            "risk_score": result["risk_score"],
            "flagged": result["flagged"],
            "reasons": result["reasons"],
            "amount": result["amount"],
            "currency": result["currency"],
            "status": status
        }
    )
    write_message(output_dir, msg)

    if results_dir:
        write_result(results_dir, txn_id, msg)

    audit(logger, txn_id, f"scored risk={result['risk_score']} flagged={result['flagged']}")

    return result
