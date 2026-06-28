"""Tests for agents/transaction_validator.py."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from agents import transaction_validator
from agents.base import make_message, read_messages, write_message
from tests.conftest import make_txn


class TestValidateTransaction:
    """Test validate_transaction function."""

    def test_valid_transaction(self):
        """Valid transaction passes all checks."""
        txn = make_txn()
        result = transaction_validator.validate_transaction(txn)
        assert result["valid"] is True
        assert result["reason"] is None
        assert result["transaction_id"] == "TXN001"

    def test_amount_quantized(self):
        """Valid amount is quantized to 2 decimal places."""
        txn = make_txn(amount="1500.123")
        result = transaction_validator.validate_transaction(txn)
        assert result["valid"] is True
        assert result["amount"] == "1500.12"

    def test_currency_preserved(self):
        """Currency is preserved in result."""
        txn = make_txn(currency="EUR")
        result = transaction_validator.validate_transaction(txn)
        assert result["currency"] == "EUR"

    def test_missing_transaction_id(self):
        """Missing transaction_id rejected."""
        txn = make_txn()
        del txn["transaction_id"]
        result = transaction_validator.validate_transaction(txn)
        assert result["valid"] is False
        assert "missing field" in result["reason"]
        assert "transaction_id" in result["reason"]

    def test_missing_timestamp(self):
        """Missing timestamp rejected."""
        txn = make_txn()
        del txn["timestamp"]
        result = transaction_validator.validate_transaction(txn)
        assert result["valid"] is False
        assert "missing field" in result["reason"]

    def test_missing_source_account(self):
        """Missing source_account rejected."""
        txn = make_txn()
        del txn["source_account"]
        result = transaction_validator.validate_transaction(txn)
        assert result["valid"] is False
        assert "missing field" in result["reason"]

    def test_missing_destination_account(self):
        """Missing destination_account rejected."""
        txn = make_txn()
        del txn["destination_account"]
        result = transaction_validator.validate_transaction(txn)
        assert result["valid"] is False
        assert "missing field" in result["reason"]

    def test_missing_amount(self):
        """Missing amount rejected."""
        txn = make_txn()
        del txn["amount"]
        result = transaction_validator.validate_transaction(txn)
        assert result["valid"] is False
        assert "missing field" in result["reason"]

    def test_missing_currency(self):
        """Missing currency rejected."""
        txn = make_txn()
        del txn["currency"]
        result = transaction_validator.validate_transaction(txn)
        assert result["valid"] is False
        assert "missing field" in result["reason"]

    def test_missing_transaction_type(self):
        """Missing transaction_type rejected."""
        txn = make_txn()
        del txn["transaction_type"]
        result = transaction_validator.validate_transaction(txn)
        assert result["valid"] is False
        assert "missing field" in result["reason"]

    def test_empty_string_field(self):
        """Empty string field rejected."""
        txn = make_txn(source_account="")
        result = transaction_validator.validate_transaction(txn)
        assert result["valid"] is False
        assert "missing field" in result["reason"]

    def test_negative_amount(self):
        """Negative amount rejected."""
        txn = make_txn(amount="-100.00")
        result = transaction_validator.validate_transaction(txn)
        assert result["valid"] is False
        assert "invalid amount" in result["reason"]

    def test_zero_amount(self):
        """Zero amount rejected."""
        txn = make_txn(amount="0")
        result = transaction_validator.validate_transaction(txn)
        assert result["valid"] is False
        assert "invalid amount" in result["reason"]

    def test_non_numeric_amount(self):
        """Non-numeric amount rejected."""
        txn = make_txn(amount="abc")
        result = transaction_validator.validate_transaction(txn)
        assert result["valid"] is False
        assert "invalid amount" in result["reason"]

    def test_invalid_currency_code(self):
        """Invalid currency code rejected."""
        txn = make_txn(currency="XYZ")
        result = transaction_validator.validate_transaction(txn)
        assert result["valid"] is False
        assert "invalid currency" in result["reason"]

    def test_lowercase_currency(self):
        """Lowercase currency code rejected (case-sensitive)."""
        txn = make_txn(currency="usd")
        result = transaction_validator.validate_transaction(txn)
        assert result["valid"] is False
        assert "invalid currency" in result["reason"]

    def test_valid_currencies(self):
        """All valid currencies accepted."""
        valid_currencies = ["USD", "EUR", "GBP", "JPY", "CHF"]
        for cur in valid_currencies:
            txn = make_txn(currency=cur)
            result = transaction_validator.validate_transaction(txn)
            assert result["valid"] is True
            assert result["currency"] == cur

    def test_missing_txn_id_unknown(self):
        """Missing transaction_id returns UNKNOWN as txn_id."""
        txn = make_txn()
        del txn["transaction_id"]
        result = transaction_validator.validate_transaction(txn)
        assert result["transaction_id"] == "UNKNOWN"


class TestProcess:
    """Test process function."""

    def test_valid_transaction_writes_to_output(self, tmp_path):
        """Valid transaction writes message to output_dir."""
        output_dir = tmp_path / "output"
        results_dir = tmp_path / "results"
        txn = make_txn()
        result = transaction_validator.process(txn, output_dir, results_dir)
        assert result["valid"] is True
        messages = read_messages(output_dir)
        assert len(messages) == 1
        assert messages[0]["data"]["transaction_id"] == "TXN001"
        assert messages[0]["data"]["status"] == "validated"

    def test_valid_transaction_not_in_results(self, tmp_path):
        """Valid transaction doesn't write to results_dir."""
        output_dir = tmp_path / "output"
        results_dir = tmp_path / "results"
        txn = make_txn()
        transaction_validator.process(txn, output_dir, results_dir)
        messages = read_messages(results_dir)
        assert len(messages) == 0

    def test_invalid_transaction_writes_to_results(self, tmp_path):
        """Invalid transaction writes to results_dir."""
        output_dir = tmp_path / "output"
        results_dir = tmp_path / "results"
        txn = make_txn(currency="XYZ")
        result = transaction_validator.process(txn, output_dir, results_dir)
        assert result["valid"] is False
        messages = read_messages(results_dir)
        assert len(messages) == 1
        assert messages[0]["data"]["status"] == "rejected"

    def test_invalid_transaction_not_in_output(self, tmp_path):
        """Invalid transaction doesn't write to output_dir."""
        output_dir = tmp_path / "output"
        results_dir = tmp_path / "results"
        txn = make_txn(amount="abc")
        transaction_validator.process(txn, output_dir, results_dir)
        messages = read_messages(output_dir)
        assert len(messages) == 0

    def test_output_message_structure(self, tmp_path):
        """Output message has all required fields."""
        output_dir = tmp_path / "output"
        results_dir = tmp_path / "results"
        txn = make_txn(amount="999.99", currency="EUR")
        transaction_validator.process(txn, output_dir, results_dir)
        messages = read_messages(output_dir)
        msg = messages[0]
        assert "message_id" in msg
        assert "timestamp" in msg
        assert "source_agent" in msg
        assert "target_agent" in msg
        assert "message_type" in msg
        assert msg["source_agent"] == "transaction_validator"
        assert msg["target_agent"] == "fraud_detector"
        assert msg["message_type"] == "transaction"

    def test_result_message_structure(self, tmp_path):
        """Result message has all required fields."""
        output_dir = tmp_path / "output"
        results_dir = tmp_path / "results"
        txn = make_txn(currency="INVALID")
        transaction_validator.process(txn, output_dir, results_dir)
        messages = read_messages(results_dir)
        msg = messages[0]
        assert "message_id" in msg
        assert "timestamp" in msg
        assert "source_agent" in msg
        assert "target_agent" in msg
        assert msg["target_agent"] == "reporting_agent"
        assert msg["message_type"] == "rejected"


class TestMain:
    """Test main CLI function."""

    def test_main_without_args(self):
        """main() without arguments uses default sample-transactions.json."""
        project_root = Path(__file__).parent.parent
        sample_file = project_root / "sample-transactions.json"
        if not sample_file.exists():
            pytest.skip("sample-transactions.json not found")
        env = {**os.environ, "PYTHONPATH": str(project_root)}
        result = subprocess.run(
            [sys.executable, "-m", "agents.transaction_validator"],
            capture_output=True,
            text=True,
            cwd=str(project_root),
            env=env
        )
        assert result.returncode == 0
        assert "transaction_id" in result.stdout


class TestCLI:
    """Test CLI main function with --dry-run."""

    def test_dry_run_sample_file(self):
        """CLI dry-run on sample-transactions.json outputs expected summary."""
        project_root = Path(__file__).parent.parent
        sample_file = project_root / "sample-transactions.json"
        if not sample_file.exists():
            pytest.skip("sample-transactions.json not found")
        env = {**os.environ, "PYTHONPATH": str(project_root)}
        result = subprocess.run(
            [sys.executable, "-m", "agents.transaction_validator",
             "--dry-run", "--input", str(sample_file)],
            capture_output=True,
            text=True,
            cwd=str(project_root),
            env=env
        )
        assert result.returncode == 0
        assert "Total: 8" in result.stdout
        assert "Invalid: 2" in result.stdout

    def test_dry_run_output_format(self):
        """CLI output contains transaction summary."""
        project_root = Path(__file__).parent.parent
        sample_file = project_root / "sample-transactions.json"
        if not sample_file.exists():
            pytest.skip("sample-transactions.json not found")
        env = {**os.environ, "PYTHONPATH": str(project_root)}
        result = subprocess.run(
            [sys.executable, "-m", "agents.transaction_validator",
             "--dry-run"],
            capture_output=True,
            text=True,
            cwd=str(project_root),
            env=env
        )
        assert result.returncode == 0
        assert "transaction_id" in result.stdout
        assert "valid" in result.stdout or "OK" in result.stdout


class TestProcessFromInput:
    """Test process_from_input function."""

    def test_consumes_input_file(self, tmp_path):
        """Reads message from input, moves through processing, validates and outputs."""
        input_dir = tmp_path / "input"
        processing_dir = tmp_path / "processing"
        output_dir = tmp_path / "output"
        results_dir = tmp_path / "results"
        for d in [input_dir, processing_dir, output_dir, results_dir]:
            d.mkdir(parents=True, exist_ok=True)

        txn = make_txn()
        msg = make_message("integrator", "transaction_validator", "transaction", txn)
        write_message(input_dir, msg)

        result = transaction_validator.process_from_input(
            msg, input_dir, processing_dir, output_dir, results_dir
        )

        assert result["valid"] is True
        assert len(list(input_dir.glob("*.json"))) == 0
        assert len(list(processing_dir.glob("*.json"))) == 0
        output_messages = read_messages(output_dir)
        assert len(output_messages) == 1
        assert output_messages[0]["data"]["status"] == "validated"

    def test_rejected_goes_to_results(self, tmp_path):
        """Rejected transaction goes to results directory."""
        input_dir = tmp_path / "input"
        processing_dir = tmp_path / "processing"
        output_dir = tmp_path / "output"
        results_dir = tmp_path / "results"
        for d in [input_dir, processing_dir, output_dir, results_dir]:
            d.mkdir(parents=True, exist_ok=True)

        txn = make_txn(currency="XYZ")
        msg = make_message("integrator", "transaction_validator", "transaction", txn)
        write_message(input_dir, msg)

        result = transaction_validator.process_from_input(
            msg, input_dir, processing_dir, output_dir, results_dir
        )

        assert result["valid"] is False
        assert len(list(input_dir.glob("*.json"))) == 0
        assert len(list(processing_dir.glob("*.json"))) == 0
        assert len(list(output_dir.glob("*.json"))) == 0
        results_messages = read_messages(results_dir)
        assert len(results_messages) == 1
        assert results_messages[0]["data"]["status"] == "rejected"

    def test_works_without_input_file_on_disk(self, tmp_path):
        """Works even if message not on disk (fallback path via write_message)."""
        input_dir = tmp_path / "input"
        processing_dir = tmp_path / "processing"
        output_dir = tmp_path / "output"
        results_dir = tmp_path / "results"
        for d in [input_dir, processing_dir, output_dir, results_dir]:
            d.mkdir(parents=True, exist_ok=True)

        txn = make_txn()
        msg = make_message("integrator", "transaction_validator", "transaction", txn)

        result = transaction_validator.process_from_input(
            msg, input_dir, processing_dir, output_dir, results_dir
        )

        assert result["valid"] is True
        assert len(list(input_dir.glob("*.json"))) == 0
        assert len(list(processing_dir.glob("*.json"))) == 0
        output_messages = read_messages(output_dir)
        assert len(output_messages) == 1
        assert output_messages[0]["data"]["status"] == "validated"
