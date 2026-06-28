"""Integration tests for integrator.py and the full pipeline."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

import integrator


class TestSetupDirs:
    """Test setup_dirs function."""

    def test_creates_four_dirs(self, tmp_path):
        """setup_dirs creates input, processing, output, results directories."""
        dirs = integrator.setup_dirs(tmp_path)
        assert "input" in dirs
        assert "processing" in dirs
        assert "output" in dirs
        assert "results" in dirs
        for d in dirs.values():
            assert d.exists()

    def test_returns_path_dict(self, tmp_path):
        """Returns dict mapping dir names to Path objects."""
        dirs = integrator.setup_dirs(tmp_path)
        for key, value in dirs.items():
            assert isinstance(key, str)
            assert isinstance(value, Path)

    def test_idempotent(self, tmp_path):
        """Calling setup_dirs multiple times is safe."""
        dirs1 = integrator.setup_dirs(tmp_path)
        dirs2 = integrator.setup_dirs(tmp_path)
        assert dirs1 == dirs2


class TestClearShared:
    """Test clear_shared function."""

    def test_removes_json_files(self, tmp_path):
        """Clears all JSON files from subdirectories."""
        dirs = integrator.setup_dirs(tmp_path)
        json_file = dirs["output"] / "test.json"
        json_file.write_text("{}")
        integrator.clear_shared(tmp_path)
        assert not json_file.exists()

    def test_keeps_directories(self, tmp_path):
        """Keeps the directory structure."""
        dirs = integrator.setup_dirs(tmp_path)
        integrator.clear_shared(tmp_path)
        assert all(d.exists() for d in dirs.values())

    def test_safe_on_missing_dirs(self, tmp_path):
        """Safely handles missing subdirectories."""
        integrator.clear_shared(tmp_path)
        assert tmp_path.exists()


class TestRunPipeline:
    """Test run_pipeline function."""

    def test_full_pipeline_execution(self, tmp_path):
        """Full pipeline processes sample transactions correctly."""
        project_root = Path(__file__).parent.parent
        sample_file = project_root / "sample-transactions.json"
        if not sample_file.exists():
            pytest.skip("sample-transactions.json not found")
        summary = integrator.run_pipeline(sample_file, tmp_path)
        assert summary["total"] == 8
        assert summary["validated"] == 6
        assert summary["rejected"] == 2
        assert summary["flagged"] == 2

    def test_settlement_by_currency(self, tmp_path):
        """Pipeline produces correct per-currency settlement."""
        project_root = Path(__file__).parent.parent
        sample_file = project_root / "sample-transactions.json"
        if not sample_file.exists():
            pytest.skip("sample-transactions.json not found")
        summary = integrator.run_pipeline(sample_file, tmp_path)
        settled = summary["settled_by_currency"]
        assert "USD" in settled
        assert "EUR" in settled
        assert settled["USD"] == "114699.99"
        assert settled["EUR"] == "500.00"

    def test_creates_result_files_for_all_transactions(self, tmp_path):
        """Each transaction has a file in results directory."""
        project_root = Path(__file__).parent.parent
        sample_file = project_root / "sample-transactions.json"
        if not sample_file.exists():
            pytest.skip("sample-transactions.json not found")
        integrator.run_pipeline(sample_file, tmp_path)
        results_dir = tmp_path / "results"
        result_files = sorted(results_dir.glob("*.json"))
        txn_files = [f for f in result_files if f.name != "pipeline-summary.json"]
        assert len(txn_files) == 8

    def test_rejected_transactions_are_txn006_and_txn007(self, tmp_path):
        """TXN006 (invalid currency) and TXN007 (negative amount) are rejected."""
        project_root = Path(__file__).parent.parent
        sample_file = project_root / "sample-transactions.json"
        if not sample_file.exists():
            pytest.skip("sample-transactions.json not found")
        summary = integrator.run_pipeline(sample_file, tmp_path)
        rejected_ids = [
            t["transaction_id"] for t in summary["transactions"]
            if t["status"] == "rejected"
        ]
        assert "TXN006" in rejected_ids
        assert "TXN007" in rejected_ids

    def test_flagged_transactions_are_txn002_and_txn005(self, tmp_path):
        """TXN002 (25000 USD) and TXN005 (75000 USD) are flagged."""
        project_root = Path(__file__).parent.parent
        sample_file = project_root / "sample-transactions.json"
        if not sample_file.exists():
            pytest.skip("sample-transactions.json not found")
        summary = integrator.run_pipeline(sample_file, tmp_path)
        flagged_ids = [
            t["transaction_id"] for t in summary["transactions"]
            if t.get("status") == "flagged"
        ]
        assert "TXN002" in flagged_ids
        assert "TXN005" in flagged_ids

    def test_returns_summary_dict(self, tmp_path):
        """run_pipeline returns a summary dict."""
        project_root = Path(__file__).parent.parent
        sample_file = project_root / "sample-transactions.json"
        if not sample_file.exists():
            pytest.skip("sample-transactions.json not found")
        summary = integrator.run_pipeline(sample_file, tmp_path)
        assert isinstance(summary, dict)
        assert "total" in summary
        assert "validated" in summary
        assert "rejected" in summary

    def test_pipeline_summary_json_created(self, tmp_path):
        """pipeline-summary.json is written to results directory."""
        project_root = Path(__file__).parent.parent
        sample_file = project_root / "sample-transactions.json"
        if not sample_file.exists():
            pytest.skip("sample-transactions.json not found")
        integrator.run_pipeline(sample_file, tmp_path)
        summary_file = tmp_path / "results" / "pipeline-summary.json"
        assert summary_file.exists()
        with open(summary_file) as f:
            summary = json.load(f)
        assert summary["total"] == 8

    def test_all_transaction_ids_have_results(self, tmp_path):
        """Every transaction_id from sample file has a result file."""
        project_root = Path(__file__).parent.parent
        sample_file = project_root / "sample-transactions.json"
        if not sample_file.exists():
            pytest.skip("sample-transactions.json not found")
        integrator.run_pipeline(sample_file, tmp_path)
        results_dir = tmp_path / "results"
        result_files = [f.stem for f in results_dir.glob("*.json")
                       if f.name != "pipeline-summary.json"]
        expected_ids = [f"TXN{i:03d}" for i in range(1, 9)]
        for txn_id in expected_ids:
            assert txn_id in result_files

    def test_txn004_not_flagged(self, tmp_path):
        """TXN004 (EUR, off_hours, cross_border) is not flagged."""
        project_root = Path(__file__).parent.parent
        sample_file = project_root / "sample-transactions.json"
        if not sample_file.exists():
            pytest.skip("sample-transactions.json not found")
        summary = integrator.run_pipeline(sample_file, tmp_path)
        txn004 = [t for t in summary["transactions"] if t["transaction_id"] == "TXN004"][0]
        assert txn004.get("status") != "flagged"

    def test_txn003_not_flagged(self, tmp_path):
        """TXN003 (9999.99 USD) is not flagged (below threshold)."""
        project_root = Path(__file__).parent.parent
        sample_file = project_root / "sample-transactions.json"
        if not sample_file.exists():
            pytest.skip("sample-transactions.json not found")
        summary = integrator.run_pipeline(sample_file, tmp_path)
        txn003 = [t for t in summary["transactions"] if t["transaction_id"] == "TXN003"][0]
        assert txn003.get("status") != "flagged"

    def test_idempotent_on_same_shared_root(self, tmp_path):
        """Running pipeline twice on cleared shared produces same results."""
        project_root = Path(__file__).parent.parent
        sample_file = project_root / "sample-transactions.json"
        if not sample_file.exists():
            pytest.skip("sample-transactions.json not found")
        summary1 = integrator.run_pipeline(sample_file, tmp_path)
        integrator.clear_shared(tmp_path)
        summary2 = integrator.run_pipeline(sample_file, tmp_path)
        assert summary1["total"] == summary2["total"]
        assert summary1["validated"] == summary2["validated"]
        assert summary1["flagged"] == summary2["flagged"]

    def test_input_and_processing_consumed(self, tmp_path):
        """Integrator writes to input/; all messages consumed and cleared."""
        project_root = Path(__file__).parent.parent
        sample_file = project_root / "sample-transactions.json"
        if not sample_file.exists():
            pytest.skip("sample-transactions.json not found")
        integrator.run_pipeline(sample_file, tmp_path)
        assert len(list((tmp_path / "input").glob("*.json"))) == 0
        assert len(list((tmp_path / "processing").glob("*.json"))) == 0


class TestIntegratorMain:
    """Test main() CLI entry point."""

    def test_main_executes_pipeline(self):
        """main() runs the full pipeline and prints output."""
        project_root = Path(__file__).parent.parent
        sample_file = project_root / "sample-transactions.json"
        if not sample_file.exists():
            pytest.skip("sample-transactions.json not found")
        env = {**os.environ, "PYTHONPATH": str(project_root)}
        result = subprocess.run(
            [sys.executable, str(project_root / "integrator.py")],
            capture_output=True,
            text=True,
            cwd=str(project_root),
            env=env
        )
        assert result.returncode == 0
        assert "PIPELINE SUMMARY" in result.stdout or "Results directory" in result.stdout
