"""Shared utilities for all agents in the banking pipeline."""

import json
import logging
import uuid
from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path

ISO_4217 = frozenset({
    "USD", "EUR", "GBP", "JPY", "CHF", "CAD", "AUD", "CNY", "SEK", "NZD"
})


def mask_account(account: str) -> str:
    """Mask account number, showing last 4 chars only.

    Args:
        account: account number or identifier

    Returns:
        masked account in form ACC-****1001 or equivalent
    """
    if len(account) <= 4:
        return account
    masked = "*" * (len(account) - 4) + account[-4:]
    return masked


def now_iso() -> str:
    """Current UTC time as ISO 8601 string with Z suffix.

    Returns:
        ISO 8601 timestamp, e.g., '2026-03-16T10:00:00Z'
    """
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def make_message(
    source_agent: str,
    target_agent: str,
    message_type: str,
    data: dict
) -> dict:
    """Create a standard message envelope.

    Args:
        source_agent: name of sending agent
        target_agent: name of receiving agent
        message_type: type of message (e.g., 'transaction', 'scored')
        data: payload dict

    Returns:
        Message dict with message_id, timestamp, source/target agents, type, data
    """
    return {
        "message_id": str(uuid.uuid4()),
        "timestamp": now_iso(),
        "source_agent": source_agent,
        "target_agent": target_agent,
        "message_type": message_type,
        "data": data
    }


def to_decimal(value) -> Decimal:
    """Parse a value to Decimal.

    Args:
        value: str, int, or Decimal

    Returns:
        Decimal value

    Raises:
        ValueError: if value cannot be parsed to Decimal
    """
    try:
        if isinstance(value, Decimal):
            return value
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as e:
        raise ValueError(f"Cannot parse to Decimal: {value}") from e


def quantize_money(amount: Decimal) -> Decimal:
    """Quantize amount to 2 decimal places with ROUND_HALF_UP.

    Args:
        amount: Decimal amount

    Returns:
        Quantized Decimal with 2 decimal places
    """
    return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def write_message(directory: Path, message: dict) -> Path:
    """Write message as JSON to directory.

    Args:
        directory: target directory (created if missing)
        message: message dict to write

    Returns:
        Path to written file
    """
    directory.mkdir(parents=True, exist_ok=True)
    message_id = message["message_id"]
    file_path = directory / f"{message_id}.json"
    with open(file_path, "w") as f:
        json.dump(message, f, indent=2, default=str)
    return file_path


def write_result(directory: Path, name: str, message: dict) -> Path:
    """Write a final outcome message named by transaction id.

    Args:
        directory: target directory (created if missing)
        name: file stem, typically the transaction_id
        message: message dict to write

    Returns:
        Path to written file (directory/{name}.json)
    """
    directory.mkdir(parents=True, exist_ok=True)
    file_path = directory / f"{name}.json"
    with open(file_path, "w") as f:
        json.dump(message, f, indent=2, default=str)
    return file_path


def read_messages(directory: Path) -> list[dict]:
    """Read all JSON message files from directory.

    Args:
        directory: directory containing JSON files

    Returns:
        List of parsed message dicts, sorted by filename
    """
    if not directory.exists():
        return []
    files = sorted(directory.glob("*.json"))
    messages = []
    for file_path in files:
        with open(file_path) as f:
            messages.append(json.load(f))
    return messages


def get_audit_logger(agent_name: str) -> logging.Logger:
    """Get or create audit logger for an agent.

    Args:
        agent_name: name of the agent

    Returns:
        Logger instance with formatted handler
    """
    logger = logging.getLogger(agent_name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    handler = logging.StreamHandler()
    formatter = logging.Formatter(f"%(asctime)s | {agent_name} | %(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger


def audit(logger: logging.Logger, transaction_id: str, outcome: str) -> None:
    """Log an audit event.

    Args:
        logger: logger instance
        transaction_id: transaction identifier
        outcome: outcome description
    """
    logger.info(f"{transaction_id} | {outcome}")
