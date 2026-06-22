"""Tests for agents/base.py utilities."""

import json
import logging
import re
import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from agents.base import (
    audit,
    get_audit_logger,
    make_message,
    mask_account,
    now_iso,
    quantize_money,
    read_messages,
    to_decimal,
    write_message,
    write_result,
)


class TestMaskAccount:
    """Test mask_account function."""

    def test_mask_long_account(self):
        """Long account numbers mask all but last 4."""
        result = mask_account("ACC-1234567890")
        assert result.endswith("7890")
        assert len(result) == len("ACC-1234567890")

    def test_mask_exactly_5_chars(self):
        """Account with 5 chars masks first 1."""
        result = mask_account("12345")
        assert result == "*4567" or result == "*2345"
        assert len(result) == 5

    def test_no_mask_4_chars(self):
        """Account with exactly 4 chars not masked."""
        result = mask_account("1234")
        assert result == "1234"

    def test_no_mask_shorter(self):
        """Account shorter than 4 chars not masked."""
        result = mask_account("12")
        assert result == "12"

    def test_empty_string(self):
        """Empty string returns empty."""
        result = mask_account("")
        assert result == ""

    def test_mask_realistic_iban(self):
        """Realistic IBAN-like number."""
        iban = "DE89370400440532013000"
        result = mask_account(iban)
        assert result.endswith("3000")
        assert result[0] == "*"


class TestNowIso:
    """Test now_iso function."""

    def test_format(self):
        """Returns valid ISO 8601 format with Z suffix."""
        result = now_iso()
        pattern = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"
        assert re.match(pattern, result)

    def test_parseable(self):
        """Returned string can be parsed back as datetime."""
        iso_str = now_iso()
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        assert dt.tzinfo is not None

    def test_reasonably_current(self):
        """Returned time is recent (within last minute)."""
        iso_str = now_iso()
        dt = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        now = datetime.now(UTC)
        diff = (now - dt).total_seconds()
        assert 0 <= diff < 60


class TestMakeMessage:
    """Test make_message function."""

    def test_all_envelope_keys(self):
        """Message contains all 6 envelope keys."""
        data = {"test": "value"}
        msg = make_message("agent_a", "agent_b", "transaction", data)
        keys = {"message_id", "timestamp", "source_agent", "target_agent",
                "message_type", "data"}
        assert set(msg.keys()) == keys

    def test_message_id_is_uuid(self):
        """message_id is a valid UUID string."""
        msg = make_message("a", "b", "type", {})
        uuid.UUID(msg["message_id"])

    def test_timestamp_iso(self):
        """timestamp matches ISO 8601 format."""
        msg = make_message("a", "b", "type", {})
        pattern = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$"
        assert re.match(pattern, msg["timestamp"])

    def test_agents_and_type(self):
        """source_agent, target_agent, message_type preserved."""
        msg = make_message("validator", "detector", "scored", {})
        assert msg["source_agent"] == "validator"
        assert msg["target_agent"] == "detector"
        assert msg["message_type"] == "scored"

    def test_data_preserved(self):
        """Payload data dict preserved in message."""
        payload = {"key": "value", "nested": {"deep": 42}}
        msg = make_message("a", "b", "type", payload)
        assert msg["data"] == payload

    def test_unique_message_ids(self):
        """Multiple calls generate unique message_ids."""
        msg1 = make_message("a", "b", "type", {})
        msg2 = make_message("a", "b", "type", {})
        assert msg1["message_id"] != msg2["message_id"]


class TestToDecimal:
    """Test to_decimal function."""

    def test_decimal_input(self):
        """Decimal input returned as-is."""
        d = Decimal("100.50")
        result = to_decimal(d)
        assert result == d
        assert isinstance(result, Decimal)

    def test_string_input(self):
        """String parsed to Decimal."""
        result = to_decimal("1234.56")
        assert result == Decimal("1234.56")

    def test_int_input(self):
        """Integer parsed to Decimal."""
        result = to_decimal(42)
        assert result == Decimal("42")

    def test_float_string(self):
        """Float string parsed correctly."""
        result = to_decimal("3.14159")
        assert result == Decimal("3.14159")

    def test_zero(self):
        """Zero is valid."""
        result = to_decimal("0")
        assert result == Decimal("0")

    def test_negative(self):
        """Negative values parsed."""
        result = to_decimal("-100.00")
        assert result == Decimal("-100.00")

    def test_invalid_string_raises(self):
        """Non-numeric string raises ValueError."""
        with pytest.raises(ValueError, match="Cannot parse to Decimal"):
            to_decimal("abc")

    def test_none_raises(self):
        """None raises ValueError."""
        with pytest.raises(ValueError, match="Cannot parse to Decimal"):
            to_decimal(None)

    def test_empty_string_raises(self):
        """Empty string raises ValueError."""
        with pytest.raises(ValueError, match="Cannot parse to Decimal"):
            to_decimal("")


class TestQuantizeMoney:
    """Test quantize_money function."""

    def test_round_half_up(self):
        """1.005 rounds to 1.01 using ROUND_HALF_UP."""
        result = quantize_money(Decimal("1.005"))
        assert result == Decimal("1.01")

    def test_two_decimal_places(self):
        """Result always has 2 decimal places."""
        result = quantize_money(Decimal("100"))
        assert result == Decimal("100.00")

    def test_truncate_extra_decimals(self):
        """Extra decimals are handled (rounded)."""
        result = quantize_money(Decimal("10.12345"))
        assert result == Decimal("10.12")

    def test_negative_amount(self):
        """Negative amounts quantized correctly."""
        result = quantize_money(Decimal("-50.125"))
        assert result == Decimal("-50.12") or result == Decimal("-50.13")

    def test_zero(self):
        """Zero quantized to 0.00."""
        result = quantize_money(Decimal("0"))
        assert result == Decimal("0.00")

    def test_large_amount(self):
        """Large amounts quantized."""
        result = quantize_money(Decimal("999999.999"))
        assert result == Decimal("1000000.00")


class TestWriteMessage:
    """Test write_message function."""

    def test_writes_json_file(self, tmp_path):
        """Message written as JSON to directory."""
        msg = {"test": "data", "value": 42}
        msg_with_id = {**msg, "message_id": "test-id"}
        result = write_message(tmp_path, msg_with_id)
        assert result.exists()
        assert result.suffix == ".json"

    def test_creates_directory(self, tmp_path):
        """Creates directory if missing."""
        subdir = tmp_path / "nonexistent"
        assert not subdir.exists()
        msg = {"message_id": "id-123"}
        write_message(subdir, msg)
        assert subdir.exists()

    def test_file_named_by_message_id(self, tmp_path):
        """File named {message_id}.json."""
        msg = {"message_id": "abc-123-def"}
        write_message(tmp_path, msg)
        expected = tmp_path / "abc-123-def.json"
        assert expected.exists()

    def test_content_valid_json(self, tmp_path):
        """File content is valid JSON and matches message."""
        msg = {
            "message_id": "test",
            "timestamp": "2026-03-16T10:00:00Z",
            "data": {"amount": "100.00"}
        }
        result = write_message(tmp_path, msg)
        with open(result) as f:
            loaded = json.load(f)
        assert loaded["message_id"] == msg["message_id"]
        assert loaded["data"] == msg["data"]

    def test_overwrites_existing(self, tmp_path):
        """Writing same message_id overwrites."""
        msg1 = {"message_id": "same-id", "value": 1}
        msg2 = {"message_id": "same-id", "value": 2}
        write_message(tmp_path, msg1)
        write_message(tmp_path, msg2)
        with open(tmp_path / "same-id.json") as f:
            loaded = json.load(f)
        assert loaded["value"] == 2


class TestWriteResult:
    """Test write_result function."""

    def test_writes_named_file(self, tmp_path):
        """Result written as {name}.json."""
        msg = {"data": "test"}
        result = write_result(tmp_path, "TXN001", msg)
        assert result == tmp_path / "TXN001.json"
        assert result.exists()

    def test_creates_directory(self, tmp_path):
        """Creates directory if missing."""
        subdir = tmp_path / "missing"
        assert not subdir.exists()
        write_result(subdir, "TXN001", {})
        assert subdir.exists()

    def test_content_valid_json(self, tmp_path):
        """File content is valid JSON."""
        msg = {"status": "rejected", "reason": "invalid"}
        write_result(tmp_path, "TXN001", msg)
        with open(tmp_path / "TXN001.json") as f:
            loaded = json.load(f)
        assert loaded == msg


class TestReadMessages:
    """Test read_messages function."""

    def test_reads_all_json_files(self, tmp_path):
        """Reads all JSON files from directory."""
        msg1 = {"id": "msg1"}
        msg2 = {"id": "msg2"}
        write_message(tmp_path, {**msg1, "message_id": "id1"})
        write_message(tmp_path, {**msg2, "message_id": "id2"})
        messages = read_messages(tmp_path)
        assert len(messages) == 2
        assert any(m.get("id") == "msg1" for m in messages)
        assert any(m.get("id") == "msg2" for m in messages)

    def test_sorted_by_filename(self, tmp_path):
        """Returns messages sorted by filename."""
        for i in range(5):
            write_message(tmp_path, {"message_id": f"id-{i:02d}"})
        messages = read_messages(tmp_path)
        ids = [m["message_id"] for m in messages]
        assert ids == sorted(ids)

    def test_missing_directory(self, tmp_path):
        """Missing directory returns empty list."""
        missing = tmp_path / "no_such_dir"
        result = read_messages(missing)
        assert result == []

    def test_empty_directory(self, tmp_path):
        """Empty directory returns empty list."""
        result = read_messages(tmp_path)
        assert result == []

    def test_skips_non_json(self, tmp_path):
        """Only JSON files read."""
        write_message(tmp_path, {"message_id": "json-file"})
        (tmp_path / "other.txt").write_text("text")
        messages = read_messages(tmp_path)
        assert len(messages) == 1
        assert messages[0]["message_id"] == "json-file"


class TestGetAuditLogger:
    """Test get_audit_logger function."""

    def test_returns_logger(self):
        """Returns a logging.Logger instance."""
        logger = get_audit_logger("test_agent")
        assert isinstance(logger, logging.Logger)

    def test_logger_name(self):
        """Logger name matches agent_name."""
        logger = get_audit_logger("my_agent")
        assert logger.name == "my_agent"

    def test_idempotent(self):
        """Calling twice doesn't add duplicate handlers."""
        logger1 = get_audit_logger("unique_agent")
        handler_count_1 = len(logger1.handlers)
        logger2 = get_audit_logger("unique_agent")
        handler_count_2 = len(logger2.handlers)
        assert handler_count_1 == handler_count_2

    def test_handler_configured(self):
        """Logger has handlers with formatter."""
        logger = get_audit_logger("agent_with_handler")
        logger.handlers.clear()
        logger = get_audit_logger("agent_with_handler")
        assert len(logger.handlers) > 0
        handler = logger.handlers[0]
        assert handler.formatter is not None


class TestAudit:
    """Test audit function."""

    def test_logs_without_error(self, caplog):
        """audit() logs without raising."""
        logger = get_audit_logger("test_audit")
        with caplog.at_level(logging.INFO):
            audit(logger, "TXN001", "validated")
        assert "TXN001" in caplog.text
        assert "validated" in caplog.text

    def test_log_format(self, caplog):
        """Log entry contains transaction_id and outcome."""
        logger = get_audit_logger("audit_format_test")
        with caplog.at_level(logging.INFO):
            audit(logger, "TXN123", "flagged risk=50")
        assert "TXN123" in caplog.text
        assert "flagged risk=50" in caplog.text
