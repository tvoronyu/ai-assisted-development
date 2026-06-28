"""Pytest configuration and shared fixtures."""


import pytest


@pytest.fixture
def shared_root(tmp_path):
    """Create and return isolated temporary shared directories."""
    dirs = {
        "input": tmp_path / "input",
        "processing": tmp_path / "processing",
        "output": tmp_path / "output",
        "results": tmp_path / "results"
    }
    for directory in dirs.values():
        directory.mkdir(parents=True, exist_ok=True)
    return tmp_path


@pytest.fixture
def sample_txn():
    """Return a single valid transaction dict."""
    return {
        "transaction_id": "TXN001",
        "timestamp": "2026-03-16T09:00:00Z",
        "source_account": "ACC-1001",
        "destination_account": "ACC-2001",
        "amount": "1500.00",
        "currency": "USD",
        "transaction_type": "transfer",
        "description": "Monthly rent payment",
        "metadata": {
            "channel": "online",
            "country": "US"
        }
    }


def make_txn(**overrides):
    """Helper to build a transaction dict with overrides.

    Returns a valid transaction with optional field overrides.
    """
    base = {
        "transaction_id": "TXN001",
        "timestamp": "2026-03-16T09:00:00Z",
        "source_account": "ACC-1001",
        "destination_account": "ACC-2001",
        "amount": "1500.00",
        "currency": "USD",
        "transaction_type": "transfer",
        "description": "Test payment",
        "metadata": {
            "channel": "online",
            "country": "US"
        }
    }
    base.update(overrides)
    return base
