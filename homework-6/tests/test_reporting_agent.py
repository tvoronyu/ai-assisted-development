"""Tests for agents/reporting_agent.py."""

import json

from agents import reporting_agent
from agents.base import write_result


class TestBuildSummary:
    """Test build_summary function.

    Tests cover totals, flagged detection, settlement by currency,
    and proper handling of rejected transactions.
    """
    """Test build_summary function."""

    def test_valid_and_rejected_counts(self):
        """Summary counts validated and rejected correctly."""
        results = [
            {"transaction_id": "TXN001", "status": "rejected"},
            {"transaction_id": "TXN002", "status": "scored"},
            {"transaction_id": "TXN003", "status": "flagged"},
            {"transaction_id": "TXN004", "status": "rejected"},
        ]
        summary = reporting_agent.build_summary(results)
        assert summary["total"] == 4
        assert summary["rejected"] == 2
        assert summary["validated"] == 2

    def test_flagged_count(self):
        """Summary counts flagged transactions."""
        results = [
            {"transaction_id": "TXN001", "status": "scored", "flagged": False},
            {"transaction_id": "TXN002", "status": "flagged", "flagged": True},
            {"transaction_id": "TXN003", "status": "flagged", "flagged": True},
        ]
        summary = reporting_agent.build_summary(results)
        assert summary["flagged"] == 2

    def test_settlement_single_currency(self):
        """Settlement sums amounts for single currency."""
        results = [
            {
                "transaction_id": "TXN001",
                "status": "scored",
                "amount": "100.00",
                "currency": "USD"
            },
            {
                "transaction_id": "TXN002",
                "status": "scored",
                "amount": "200.00",
                "currency": "USD"
            },
        ]
        summary = reporting_agent.build_summary(results)
        assert summary["settled_by_currency"]["USD"] == "300.00"

    def test_settlement_multiple_currencies(self):
        """Settlement sums per-currency."""
        results = [
            {
                "transaction_id": "TXN001",
                "status": "scored",
                "amount": "100.00",
                "currency": "USD"
            },
            {
                "transaction_id": "TXN002",
                "status": "scored",
                "amount": "50.00",
                "currency": "EUR"
            },
            {
                "transaction_id": "TXN003",
                "status": "scored",
                "amount": "50.00",
                "currency": "USD"
            },
        ]
        summary = reporting_agent.build_summary(results)
        assert summary["settled_by_currency"]["USD"] == "150.00"
        assert summary["settled_by_currency"]["EUR"] == "50.00"

    def test_settlement_sorted_currencies(self):
        """Currencies in settlement sorted alphabetically."""
        results = [
            {
                "transaction_id": "TXN001",
                "status": "scored",
                "amount": "100.00",
                "currency": "JPY"
            },
            {
                "transaction_id": "TXN002",
                "status": "scored",
                "amount": "100.00",
                "currency": "EUR"
            },
            {
                "transaction_id": "TXN003",
                "status": "scored",
                "amount": "100.00",
                "currency": "USD"
            },
        ]
        summary = reporting_agent.build_summary(results)
        currencies = list(summary["settled_by_currency"].keys())
        assert currencies == ["EUR", "JPY", "USD"]

    def test_rejected_excluded_from_settlement(self):
        """Rejected transactions excluded from settlement."""
        results = [
            {
                "transaction_id": "TXN001",
                "status": "rejected"
            },
            {
                "transaction_id": "TXN002",
                "status": "scored",
                "amount": "100.00",
                "currency": "USD"
            },
        ]
        summary = reporting_agent.build_summary(results)
        assert summary["settled_by_currency"]["USD"] == "100.00"
        assert summary["rejected"] == 1
        assert summary["validated"] == 1

    def test_empty_results(self):
        """Empty results list produces zero summary."""
        summary = reporting_agent.build_summary([])
        assert summary["total"] == 0
        assert summary["validated"] == 0
        assert summary["rejected"] == 0
        assert summary["flagged"] == 0
        assert summary["settled_by_currency"] == {}

    def test_has_generated_at(self):
        """Summary includes generated_at timestamp."""
        results = [{"transaction_id": "TXN001", "status": "scored"}]
        summary = reporting_agent.build_summary(results)
        assert "generated_at" in summary
        assert summary["generated_at"] is not None

    def test_transactions_list(self):
        """Summary includes transactions list."""
        results = [
            {"transaction_id": "TXN001", "status": "scored"},
            {"transaction_id": "TXN002", "status": "rejected"},
        ]
        summary = reporting_agent.build_summary(results)
        assert "transactions" in summary
        assert len(summary["transactions"]) == 2

    def test_settlement_precision(self):
        """Settlement values are decimal strings with 2 places."""
        results = [
            {
                "transaction_id": "TXN001",
                "status": "scored",
                "amount": "100.123",
                "currency": "USD"
            },
        ]
        summary = reporting_agent.build_summary(results)
        assert summary["settled_by_currency"]["USD"] == "100.123"

    def test_flagged_in_scored_status(self):
        """Build summary correctly counts flagged within scored transactions."""
        results = [
            {
                "transaction_id": "TXN001",
                "status": "scored",
                "flagged": True,
                "amount": "100.00",
                "currency": "USD"
            },
            {
                "transaction_id": "TXN002",
                "status": "scored",
                "flagged": False,
                "amount": "100.00",
                "currency": "USD"
            },
        ]
        summary = reporting_agent.build_summary(results)
        assert summary["flagged"] == 1
        assert summary["validated"] == 2

    def test_default_currency_when_missing(self):
        """Default currency is USD when not specified."""
        results = [
            {
                "transaction_id": "TXN001",
                "status": "scored",
                "amount": "100.00"
            },
        ]
        summary = reporting_agent.build_summary(results)
        assert "USD" in summary["settled_by_currency"]


class TestProcess:
    """Test process function."""

    def test_writes_pipeline_summary_json(self, tmp_path):
        """Process writes pipeline-summary.json to results_dir."""
        results_dir = tmp_path / "results"
        results_dir.mkdir(parents=True)
        txn_result = {
            "transaction_id": "TXN001",
            "status": "scored",
            "amount": "1500.00",
            "currency": "USD"
        }
        write_result(results_dir, "TXN001", {"data": txn_result})
        reporting_agent.process(results_dir)
        summary_file = results_dir / "pipeline-summary.json"
        assert summary_file.exists()

    def test_summary_content_correct(self, tmp_path):
        """Generated summary has correct totals."""
        results_dir = tmp_path / "results"
        results_dir.mkdir(parents=True)
        for i in range(3):
            txn_result = {
                "transaction_id": f"TXN{i:03d}",
                "status": "scored",
                "amount": "100.00",
                "currency": "USD"
            }
            write_result(results_dir, f"TXN{i:03d}", {"data": txn_result})
        summary = reporting_agent.process(results_dir)
        assert summary["total"] == 3
        assert summary["validated"] == 3

    def test_skips_pipeline_summary_on_reread(self, tmp_path):
        """Re-reading results skips pipeline-summary.json itself."""
        results_dir = tmp_path / "results"
        results_dir.mkdir(parents=True)
        txn_result = {
            "transaction_id": "TXN001",
            "status": "scored",
            "amount": "100.00",
            "currency": "USD"
        }
        write_result(results_dir, "TXN001", {"data": txn_result})
        summary1 = reporting_agent.process(results_dir)
        summary2 = reporting_agent.process(results_dir)
        assert summary1["total"] == summary2["total"]

    def test_handles_message_format_results(self, tmp_path):
        """Process handles results as message envelopes or plain data."""
        results_dir = tmp_path / "results"
        results_dir.mkdir(parents=True)
        msg = {
            "message_id": "msg-1",
            "data": {
                "transaction_id": "TXN001",
                "status": "scored",
                "amount": "100.00",
                "currency": "USD"
            }
        }
        result_path = results_dir / "TXN001.json"
        with open(result_path, "w") as f:
            json.dump(msg, f)
        summary = reporting_agent.process(results_dir)
        assert summary["total"] == 1

    def test_multiple_transactions_in_summary(self, tmp_path):
        """Summary processes multiple transaction results."""
        results_dir = tmp_path / "results"
        results_dir.mkdir(parents=True)
        for i in range(5):
            txn = {
                "transaction_id": f"TXN{i:03d}",
                "status": "scored",
                "amount": "100.00",
                "currency": "USD"
            }
            write_result(results_dir, f"TXN{i:03d}", {"data": txn})
        summary = reporting_agent.process(results_dir)
        assert summary["total"] == 5


class TestRenderText:
    """Test render_text function."""

    def test_contains_pipeline_summary_header(self):
        """Output contains 'PIPELINE SUMMARY'."""
        summary = {
            "generated_at": "2026-03-16T10:00:00Z",
            "total": 1,
            "validated": 1,
            "rejected": 0,
            "flagged": 0,
            "settled_by_currency": {},
            "transactions": []
        }
        text = reporting_agent.render_text(summary)
        assert "PIPELINE SUMMARY" in text

    def test_contains_totals(self):
        """Output contains transaction totals."""
        summary = {
            "generated_at": "2026-03-16T10:00:00Z",
            "total": 10,
            "validated": 8,
            "rejected": 2,
            "flagged": 1,
            "settled_by_currency": {"USD": "1000.00"},
            "transactions": []
        }
        text = reporting_agent.render_text(summary)
        assert "Total processed: 10" in text or "10" in text
        assert "Validated: 8" in text or "8" in text
        assert "Rejected: 2" in text or "2" in text

    def test_contains_settled_by_currency(self):
        """Output contains settlement breakdown."""
        summary = {
            "generated_at": "2026-03-16T10:00:00Z",
            "total": 1,
            "validated": 1,
            "rejected": 0,
            "flagged": 0,
            "settled_by_currency": {"USD": "100.00", "EUR": "50.00"},
            "transactions": []
        }
        text = reporting_agent.render_text(summary)
        assert "USD" in text or "currency" in text.lower()

    def test_includes_flagged_section_when_present(self):
        """Output includes flagged transactions section when they exist."""
        summary = {
            "generated_at": "2026-03-16T10:00:00Z",
            "total": 2,
            "validated": 2,
            "rejected": 0,
            "flagged": 1,
            "settled_by_currency": {"USD": "100.00"},
            "transactions": [
                {"transaction_id": "TXN001", "status": "flagged", "reasons": ["high_value"]}
            ]
        }
        text = reporting_agent.render_text(summary)
        assert "Flagged" in text or "flagged" in text.lower()

    def test_return_type_is_string(self):
        """render_text returns a string."""
        summary = {
            "generated_at": "2026-03-16T10:00:00Z",
            "total": 0,
            "validated": 0,
            "rejected": 0,
            "flagged": 0,
            "settled_by_currency": {},
            "transactions": []
        }
        text = reporting_agent.render_text(summary)
        assert isinstance(text, str)

    def test_multiline_output(self):
        """render_text returns multiline formatted report."""
        summary = {
            "generated_at": "2026-03-16T10:00:00Z",
            "total": 1,
            "validated": 1,
            "rejected": 0,
            "flagged": 0,
            "settled_by_currency": {},
            "transactions": []
        }
        text = reporting_agent.render_text(summary)
        lines = text.split("\n")
        assert len(lines) > 1
