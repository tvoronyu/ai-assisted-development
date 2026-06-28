"""Tests for agents/fraud_detector.py."""


from agents import fraud_detector
from agents.base import make_message, read_messages


class TestScoreTransaction:
    """Test score_transaction function."""

    def test_high_value_threshold_exceeded(self):
        """Amount > 10000 triggers high_value reason and risk 50."""
        data = {
            "transaction_id": "TXN002",
            "amount": "25000.00",
            "currency": "USD",
            "timestamp": "2026-03-16T09:15:00Z",
            "metadata": {"country": "US"}
        }
        result = fraud_detector.score_transaction(data)
        assert result["flagged"] is True
        assert result["risk_score"] == 50
        assert "high_value" in result["reasons"]

    def test_high_value_boundary(self):
        """Amount exactly 10000 is NOT high_value (uses > strictly)."""
        data = {
            "transaction_id": "TXN003",
            "amount": "10000.00",
            "currency": "USD",
            "timestamp": "2026-03-16T09:30:00Z",
            "metadata": {"country": "US"}
        }
        result = fraud_detector.score_transaction(data)
        assert result["risk_score"] == 0
        assert result["flagged"] is False
        assert "high_value" not in result["reasons"]

    def test_off_hours_detection(self):
        """Hour 0-5 triggers off_hours reason and risk 20."""
        data = {
            "transaction_id": "TXN004",
            "amount": "500.00",
            "currency": "EUR",
            "timestamp": "2026-03-16T02:47:00Z",
            "metadata": {"country": "DE"}
        }
        result = fraud_detector.score_transaction(data)
        assert "off_hours" in result["reasons"]
        assert result["risk_score"] >= 20

    def test_cross_border_detection(self):
        """Non-US country triggers cross_border reason and risk 15."""
        data = {
            "transaction_id": "TXN004",
            "amount": "500.00",
            "currency": "EUR",
            "timestamp": "2026-03-16T02:47:00Z",
            "metadata": {"country": "DE"}
        }
        result = fraud_detector.score_transaction(data)
        assert "cross_border" in result["reasons"]
        assert result["risk_score"] >= 15

    def test_combined_risks(self):
        """Multiple risk factors combine (off_hours + cross_border)."""
        data = {
            "transaction_id": "TXN004",
            "amount": "500.00",
            "currency": "EUR",
            "timestamp": "2026-03-16T02:47:00Z",
            "metadata": {"country": "DE"}
        }
        result = fraud_detector.score_transaction(data)
        assert "off_hours" in result["reasons"]
        assert "cross_border" in result["reasons"]
        risk_score = result["risk_score"]
        assert risk_score >= 35

    def test_normal_transaction(self):
        """Small US daytime transaction has no risk."""
        data = {
            "transaction_id": "TXN001",
            "amount": "100.00",
            "currency": "USD",
            "timestamp": "2026-03-16T09:00:00Z",
            "metadata": {"country": "US"}
        }
        result = fraud_detector.score_transaction(data)
        assert result["risk_score"] == 0
        assert result["flagged"] is False
        assert result["reasons"] == []

    def test_bad_timestamp_no_crash(self):
        """Bad timestamp doesn't crash, just skips off_hours check."""
        data = {
            "transaction_id": "TXN_BAD",
            "amount": "500.00",
            "currency": "USD",
            "timestamp": "invalid-date",
            "metadata": {"country": "US"}
        }
        result = fraud_detector.score_transaction(data)
        assert "off_hours" not in result["reasons"]
        assert isinstance(result["risk_score"], int)

    def test_empty_timestamp_no_crash(self):
        """Empty timestamp doesn't crash."""
        data = {
            "transaction_id": "TXN_EMPTY",
            "amount": "500.00",
            "currency": "USD",
            "timestamp": "",
            "metadata": {"country": "US"}
        }
        result = fraud_detector.score_transaction(data)
        assert result["risk_score"] == 0

    def test_result_structure(self):
        """Result has all required fields."""
        data = {
            "transaction_id": "TXN001",
            "amount": "1500.00",
            "currency": "USD",
            "timestamp": "2026-03-16T09:00:00Z",
            "metadata": {}
        }
        result = fraud_detector.score_transaction(data)
        assert result["transaction_id"] == "TXN001"
        assert isinstance(result["risk_score"], int)
        assert isinstance(result["flagged"], bool)
        assert isinstance(result["reasons"], list)
        assert result["amount"] == "1500.00"
        assert result["currency"] == "USD"

    def test_flagged_when_high_value(self):
        """Flagged is True for high_value."""
        data = {
            "transaction_id": "TXN",
            "amount": "50000.00",
            "currency": "USD",
            "timestamp": "2026-03-16T10:00:00Z",
            "metadata": {"country": "US"}
        }
        result = fraud_detector.score_transaction(data)
        assert result["flagged"] is True

    def test_flagged_when_risk_score_50_or_more(self):
        """Flagged is True when risk_score >= 50."""
        data = {
            "transaction_id": "TXN",
            "amount": "25000.00",
            "currency": "USD",
            "timestamp": "2026-03-16T10:00:00Z",
            "metadata": {"country": "US"}
        }
        result = fraud_detector.score_transaction(data)
        assert result["risk_score"] == 50
        assert result["flagged"] is True

    def test_missing_metadata(self):
        """Missing metadata doesn't crash."""
        data = {
            "transaction_id": "TXN",
            "amount": "100.00",
            "currency": "USD",
            "timestamp": "2026-03-16T10:00:00Z"
        }
        result = fraud_detector.score_transaction(data)
        assert result["risk_score"] == 0

    def test_boundary_hour_5(self):
        """Hour 5:59 is off_hours, hour 6 is not."""
        data = {
            "transaction_id": "TXN",
            "amount": "100.00",
            "currency": "USD",
            "timestamp": "2026-03-16T05:59:59Z",
            "metadata": {"country": "US"}
        }
        result = fraud_detector.score_transaction(data)
        assert "off_hours" in result["reasons"]

    def test_boundary_hour_6(self):
        """Hour 6 is not off_hours."""
        data = {
            "transaction_id": "TXN",
            "amount": "100.00",
            "currency": "USD",
            "timestamp": "2026-03-16T06:00:00Z",
            "metadata": {"country": "US"}
        }
        result = fraud_detector.score_transaction(data)
        assert "off_hours" not in result["reasons"]

    def test_all_risk_factors_combined(self):
        """Transaction with all three risk factors."""
        data = {
            "transaction_id": "TXN",
            "amount": "50000.00",
            "currency": "USD",
            "timestamp": "2026-03-16T02:00:00Z",
            "metadata": {"country": "JP"}
        }
        result = fraud_detector.score_transaction(data)
        assert "high_value" in result["reasons"]
        assert "off_hours" in result["reasons"]
        assert "cross_border" in result["reasons"]
        assert result["risk_score"] == 85
        assert result["flagged"] is True


class TestProcess:
    """Test process function."""

    def test_wraps_data_in_message(self, tmp_path):
        """Wraps data dict in message envelope."""
        output_dir = tmp_path / "output"
        data = {
            "transaction_id": "TXN001",
            "amount": "1500.00",
            "currency": "USD",
            "timestamp": "2026-03-16T09:00:00Z",
            "metadata": {"country": "US"}
        }
        message = make_message("validator", "detector", "transaction", data)
        fraud_detector.process(message, output_dir)
        messages = read_messages(output_dir)
        assert len(messages) == 1
        assert messages[0]["data"]["transaction_id"] == "TXN001"

    def test_writes_scored_message(self, tmp_path):
        """Writes scored message to output_dir."""
        output_dir = tmp_path / "output"
        data = {
            "transaction_id": "TXN001",
            "amount": "1500.00",
            "currency": "USD",
            "timestamp": "2026-03-16T09:00:00Z",
            "metadata": {"country": "US"}
        }
        message = make_message("validator", "detector", "transaction", data)
        result = fraud_detector.process(message, output_dir)
        assert result["transaction_id"] == "TXN001"
        messages = read_messages(output_dir)
        assert messages[0]["message_type"] == "scored"
        assert messages[0]["data"]["status"] in ["scored", "flagged"]

    def test_with_results_dir(self, tmp_path):
        """Writes to results_dir when provided."""
        output_dir = tmp_path / "output"
        results_dir = tmp_path / "results"
        data = {
            "transaction_id": "TXN001",
            "amount": "1500.00",
            "currency": "USD",
            "timestamp": "2026-03-16T09:00:00Z",
            "metadata": {"country": "US"}
        }
        message = make_message("validator", "detector", "transaction", data)
        fraud_detector.process(message, output_dir, results_dir)
        results = read_messages(results_dir)
        assert len(results) == 1

    def test_flagged_transaction_status(self, tmp_path):
        """Flagged transaction has status 'flagged'."""
        output_dir = tmp_path / "output"
        results_dir = tmp_path / "results"
        data = {
            "transaction_id": "TXN",
            "amount": "25000.00",
            "currency": "USD",
            "timestamp": "2026-03-16T09:00:00Z",
            "metadata": {"country": "US"}
        }
        message = make_message("validator", "detector", "transaction", data)
        fraud_detector.process(message, output_dir, results_dir)
        messages = read_messages(output_dir)
        assert messages[0]["data"]["status"] == "flagged"

    def test_normal_transaction_status(self, tmp_path):
        """Normal transaction has status 'scored'."""
        output_dir = tmp_path / "output"
        data = {
            "transaction_id": "TXN",
            "amount": "100.00",
            "currency": "USD",
            "timestamp": "2026-03-16T10:00:00Z",
            "metadata": {"country": "US"}
        }
        message = make_message("validator", "detector", "transaction", data)
        fraud_detector.process(message, output_dir)
        messages = read_messages(output_dir)
        assert messages[0]["data"]["status"] == "scored"

    def test_message_fields_preserved(self, tmp_path):
        """Message has all required envelope fields."""
        output_dir = tmp_path / "output"
        data = {
            "transaction_id": "TXN001",
            "amount": "1500.00",
            "currency": "USD",
            "timestamp": "2026-03-16T09:00:00Z",
            "metadata": {}
        }
        message = make_message("validator", "detector", "transaction", data)
        fraud_detector.process(message, output_dir)
        messages = read_messages(output_dir)
        msg = messages[0]
        assert msg["source_agent"] == "fraud_detector"
        assert msg["target_agent"] == "reporting_agent"
        assert "message_id" in msg
        assert "timestamp" in msg
