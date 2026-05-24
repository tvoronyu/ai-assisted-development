"""Tests for export_to_file — covers Fix #3 + Round 2 (path traversal / is_relative_to)."""

import csv
from pathlib import Path

import pytest

from commands import add_expense, export_to_file

# ---------------------------------------------------------------------------
# Happy path
# ---------------------------------------------------------------------------


def test_export_creates_csv_file(tmp_path: Path, monkeypatch) -> None:
    """export_to_file creates a CSV at the given path within cwd."""
    db = tmp_path / "expenses.json"
    monkeypatch.chdir(tmp_path)
    add_expense("Coffee", 3.50, "drinks", db_path=db)

    out_path = export_to_file("output.csv", db_path=db)

    assert out_path.exists()
    assert out_path.suffix == ".csv"


def test_export_returns_correct_path(tmp_path: Path, monkeypatch) -> None:
    """export_to_file returns the resolved Path of the created file."""
    db = tmp_path / "expenses.json"
    monkeypatch.chdir(tmp_path)
    add_expense("Coffee", 3.50, db_path=db)

    out_path = export_to_file("result.csv", db_path=db)

    assert out_path == (tmp_path / "result.csv").resolve()


def test_export_csv_contains_header_and_data(tmp_path: Path, monkeypatch) -> None:
    """Exported CSV has the correct header row and one data row per expense."""
    db = tmp_path / "expenses.json"
    monkeypatch.chdir(tmp_path)
    add_expense("Coffee", 3.50, "drinks", db_path=db)
    add_expense("Lunch", 12.00, "food", db_path=db)

    out_path = export_to_file("expenses.csv", db_path=db)

    with open(out_path, newline="") as f:
        rows = list(csv.reader(f))

    assert rows[0] == ["id", "description", "amount", "category"]
    assert len(rows) == 3  # header + 2 data rows


def test_export_subdirectory_created_automatically(tmp_path: Path, monkeypatch) -> None:
    """export_to_file creates missing intermediate directories within cwd."""
    db = tmp_path / "expenses.json"
    monkeypatch.chdir(tmp_path)
    add_expense("Coffee", 3.50, db_path=db)

    out_path = export_to_file("subdir/nested/output.csv", db_path=db)

    assert out_path.exists()


def test_export_empty_db_creates_header_only_csv(tmp_path: Path, monkeypatch) -> None:
    """Exporting an empty DB creates a CSV with only the header row."""
    db = tmp_path / "expenses.json"
    monkeypatch.chdir(tmp_path)

    out_path = export_to_file("empty.csv", db_path=db)

    with open(out_path, newline="") as f:
        rows = list(csv.reader(f))

    assert rows == [["id", "description", "amount", "category"]]


# ---------------------------------------------------------------------------
# Security / edge cases
# ---------------------------------------------------------------------------


def test_export_rejects_dotdot_traversal(tmp_path: Path, monkeypatch) -> None:
    """export_to_file raises ValueError for a path that uses '..' to escape cwd."""
    db = tmp_path / "expenses.json"
    monkeypatch.chdir(tmp_path)
    add_expense("Coffee", 3.50, db_path=db)

    with pytest.raises(ValueError, match="outside the allowed directory"):
        export_to_file("../../etc/passwd", db_path=db)


def test_export_rejects_absolute_path_outside_cwd(tmp_path: Path, monkeypatch) -> None:
    """export_to_file raises ValueError for an absolute path outside cwd."""
    db = tmp_path / "expenses.json"
    monkeypatch.chdir(tmp_path)
    add_expense("Coffee", 3.50, db_path=db)

    with pytest.raises(ValueError, match="outside the allowed directory"):
        export_to_file("/tmp/evil.csv", db_path=db)


# ---------------------------------------------------------------------------
# Regression test — Fix #3: path traversal allowed without any validation
#
# Baseline behaviour (before fix):
#   export_to_file had no path validation at all.  Any filepath was accepted
#   and written via open(filepath, "w").  Passing "../../etc/cron.d/evil"
#   would resolve and write outside the application directory — arbitrary
#   file write vulnerability.
#   The test below would FAIL on the baseline because no ValueError was raised.
# ---------------------------------------------------------------------------


def test_export_traversal_regression(tmp_path: Path, monkeypatch) -> None:
    """Regression Fix #3: export_to_file must raise ValueError for traversal paths.

    On the baseline (no validation) code:
        output = Path(filepath)
        output.parent.mkdir(parents=True, exist_ok=True)
        open(output, "w")  → writes to arbitrary location, no exception raised

    After fix (is_relative_to guard):
        output = Path(filepath).resolve()
        if not output.is_relative_to(allowed_root):
            raise ValueError(...)
    """
    db = tmp_path / "expenses.json"
    monkeypatch.chdir(tmp_path)
    add_expense("Coffee", 3.50, db_path=db)

    # A ../ traversal must be rejected; baseline would have allowed it
    with pytest.raises(ValueError):
        export_to_file("../escaped.csv", db_path=db)


# ---------------------------------------------------------------------------
# Regression test — Round 2: prefix-collision bypass (str.startswith)
#
# Baseline behaviour (after Fix #3 but before Round-2 patch):
#   The initial fix used `str(output).startswith(str(allowed_root))`.
#   If cwd were /opt/app, a path resolving to /opt/app-evil/payload.csv
#   would pass the check because the string "/opt/app-evil/..." starts
#   with "/opt/app".
#   The test below would FAIL on the str.startswith version because the
#   sibling directory path would not raise ValueError.
#   After Round 2: Path.is_relative_to() is used, which compares path
#   components and correctly rejects the sibling.
# ---------------------------------------------------------------------------


def test_export_rejects_sibling_directory_prefix_collision_regression(
    tmp_path: Path, monkeypatch
) -> None:
    """Regression Round 2: sibling directory with shared name prefix must be rejected.

    Scenario:
        allowed_root = /some/base/dir
        attack path  = /some/base/dir-evil/payload.csv

    With str.startswith:
        "/some/base/dir-evil/payload.csv".startswith("/some/base/dir") → True  (BYPASS)

    With Path.is_relative_to:
        Path("/some/base/dir-evil/payload.csv").is_relative_to(
            Path("/some/base/dir")) → False  (CORRECT)

    We simulate this by creating a sibling directory whose name starts with
    tmp_path's name and verifying that an absolute path into it is rejected.
    """
    db = tmp_path / "expenses.json"
    monkeypatch.chdir(tmp_path)
    add_expense("Coffee", 3.50, db_path=db)

    # Construct a sibling path: tmp_path is e.g. /tmp/pytest-xxx/test_0/
    # sibling would be            /tmp/pytest-xxx/test_0-evil/
    sibling = tmp_path.parent / (tmp_path.name + "-evil")
    sibling_file = str(sibling / "payload.csv")

    with pytest.raises(ValueError, match="outside the allowed directory"):
        export_to_file(sibling_file, db_path=db)
