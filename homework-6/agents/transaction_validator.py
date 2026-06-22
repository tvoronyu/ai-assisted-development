"""Transaction validator agent — validates field presence, amount, and currency."""

import argparse
import json
import logging
from pathlib import Path

from agents.base import (
    ISO_4217,
    audit,
    get_audit_logger,
    make_message,
    now_iso,
    quantize_money,
    to_decimal,
    write_message,
    write_result,
)

__all__ = ["validate_transaction", "process", "process_from_input"]

REQUIRED_FIELDS = [
    "transaction_id",
    "timestamp",
    "source_account",
    "destination_account",
    "amount",
    "currency",
    "transaction_type"
]


def validate_transaction(txn: dict) -> dict:
    """Validate a transaction dict.

    Args:
        txn: transaction dict

    Returns:
        dict with keys: transaction_id, valid, reason, amount, currency
    """
    txn_id = txn.get("transaction_id", "UNKNOWN")

    for field in REQUIRED_FIELDS:
        if field not in txn or txn[field] == "":
            return {
                "transaction_id": txn_id,
                "valid": False,
                "reason": f"missing field: {field}",
                "amount": None,
                "currency": None
            }

    try:
        amount_decimal = to_decimal(txn["amount"])
    except ValueError:
        return {
            "transaction_id": txn_id,
            "valid": False,
            "reason": f"invalid amount: {txn['amount']}",
            "amount": None,
            "currency": None
        }

    if amount_decimal <= 0:
        return {
            "transaction_id": txn_id,
            "valid": False,
            "reason": f"invalid amount: {txn['amount']}",
            "amount": None,
            "currency": None
        }

    currency = txn.get("currency", "")
    if currency not in ISO_4217:
        return {
            "transaction_id": txn_id,
            "valid": False,
            "reason": f"invalid currency: {currency}",
            "amount": None,
            "currency": None
        }

    quantized = quantize_money(amount_decimal)
    return {
        "transaction_id": txn_id,
        "valid": True,
        "reason": None,
        "amount": str(quantized),
        "currency": currency
    }


def process(
    txn: dict,
    output_dir: Path,
    results_dir: Path,
    logger: logging.Logger | None = None
) -> dict:
    """Validate a transaction and write result/message files.

    Args:
        txn: transaction dict
        output_dir: directory for validated messages (to fraud_detector)
        results_dir: directory for rejected outcomes
        logger: optional logger

    Returns:
        validation result dict
    """
    result = validate_transaction(txn)
    txn_id = result["transaction_id"]

    if logger is None:
        logger = get_audit_logger("transaction_validator")

    if result["valid"]:
        msg = make_message(
            "transaction_validator",
            "fraud_detector",
            "transaction",
            {
                "transaction_id": txn_id,
                "amount": result["amount"],
                "currency": result["currency"],
                "status": "validated",
                "timestamp": txn.get("timestamp", now_iso()),
                "metadata": txn.get("metadata", {})
            }
        )
        write_message(output_dir, msg)
        audit(logger, txn_id, "validated")
    else:
        msg = make_message(
            "transaction_validator",
            "reporting_agent",
            "rejected",
            {
                "transaction_id": txn_id,
                "status": "rejected",
                "reason": result["reason"],
                "agent": "transaction_validator"
            }
        )
        write_result(results_dir, txn_id, msg)
        audit(logger, txn_id, f"rejected: {result['reason']}")

    return result


def process_from_input(
    message: dict,
    input_dir: Path,
    processing_dir: Path,
    output_dir: Path,
    results_dir: Path,
    logger: logging.Logger | None = None,
) -> dict:
    """Consume one envelope from input/, move it through processing/ while working,
    then validate and route it (valid -> output/, rejected -> results/).

    The integrator writes each transaction as a standard envelope into input/.
    This function moves that file into processing/ (work-in-progress), extracts the
    raw transaction from message['data'], delegates to process(), and clears the
    processing file when done.

    Args:
        message: message envelope dict with message_id and data
        input_dir: source directory containing the input file
        processing_dir: work-in-progress directory
        output_dir: directory for validated messages (to fraud_detector)
        results_dir: directory for rejected outcomes
        logger: optional logger

    Returns:
        validation result dict
    """
    msg_id = message.get("message_id")
    processing_dir.mkdir(parents=True, exist_ok=True)

    src = input_dir / f"{msg_id}.json"
    working = processing_dir / f"{msg_id}.json"

    if src.exists():
        src.rename(working)
    else:
        write_message(processing_dir, message)

    txn = message.get("data", message)
    result = process(txn, output_dir, results_dir, logger)
    working.unlink(missing_ok=True)

    return result


def main() -> None:
    """CLI entry point with --dry-run flag."""
    parser = argparse.ArgumentParser(description="Transaction Validator")
    parser.add_argument("--dry-run", action="store_true",
                        help="Validate sample without moving files")
    parser.add_argument("--input", default="sample-transactions.json",
                        help="Input JSON file path")
    args = parser.parse_args()

    with open(args.input) as f:
        transactions = json.load(f)

    results = [validate_transaction(txn) for txn in transactions]

    print(f"\n{'transaction_id':<12} | {'valid':<5} | reason")
    print("-" * 60)
    for r in results:
        valid_str = "OK" if r["valid"] else "FAIL"
        reason = r["reason"] or "-"
        print(f"{r['transaction_id']:<12} | {valid_str:<5} | {reason}")

    valid_count = sum(1 for r in results if r["valid"])
    invalid_count = sum(1 for r in results if not r["valid"])
    print("-" * 60)
    print(f"Total: {len(results)} | Valid: {valid_count} | Invalid: {invalid_count}")


if __name__ == "__main__":
    main()
