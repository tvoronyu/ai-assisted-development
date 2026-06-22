"""Pipeline orchestrator — drives validation, fraud detection, and reporting."""

import json
from pathlib import Path

from agents import base, fraud_detector, reporting_agent, transaction_validator


def setup_dirs(shared_root: Path) -> dict[str, Path]:
    """Set up pipeline directory structure.

    Args:
        shared_root: root directory for pipeline

    Returns:
        dict mapping 'input', 'processing', 'output', 'results' to their paths
    """
    shared_root = Path(shared_root)
    dirs = {
        "input": shared_root / "input",
        "processing": shared_root / "processing",
        "output": shared_root / "output",
        "results": shared_root / "results"
    }
    for directory in dirs.values():
        directory.mkdir(parents=True, exist_ok=True)
    return dirs


def clear_shared(shared_root: Path) -> None:
    """Clear all pipeline files (keep directories).

    Args:
        shared_root: root directory for pipeline
    """
    shared_root = Path(shared_root)
    for subdir in ["input", "processing", "output", "results"]:
        path = shared_root / subdir
        if path.exists():
            for file_path in path.glob("*.json"):
                file_path.unlink()


def run_pipeline(
    transactions_path: str | Path,
    shared_root: str | Path
) -> dict:
    """Execute the full pipeline: validation -> fraud detection -> reporting.

    Args:
        transactions_path: path to sample-transactions.json
        shared_root: root directory for shared pipeline files

    Returns:
        summary dict from reporting_agent
    """
    transactions_path = Path(transactions_path)
    shared_root = Path(shared_root)

    dirs = setup_dirs(shared_root)
    logger = base.get_audit_logger("integrator")

    with open(transactions_path) as f:
        transactions = json.load(f)

    base.audit(logger, "SYSTEM", f"loaded {len(transactions)} transactions")

    # Stage 0: integrator drops each transaction into shared/input/ as a standard envelope.
    for txn in transactions:
        msg = base.make_message("integrator", "transaction_validator", "transaction", txn)
        base.write_message(dirs["input"], msg)

    # Stage 1: validator consumes input/, moving each message through processing/.
    rejected_count = 0
    for msg in base.read_messages(dirs["input"]):
        result = transaction_validator.process_from_input(
            msg, dirs["input"], dirs["processing"], dirs["output"], dirs["results"], logger
        )
        if not result["valid"]:
            rejected_count += 1

    base.audit(logger, "SYSTEM", f"validation complete: {rejected_count} rejected")

    validated_messages = base.read_messages(dirs["output"])
    scored_count = 0

    for msg in validated_messages:
        fraud_detector.process(msg, dirs["output"], dirs["results"], logger)
        scored_count += 1

    base.audit(logger, "SYSTEM", f"fraud detection complete: {scored_count} scored")

    base.audit(logger, "SYSTEM", "pipeline complete")
    summary = reporting_agent.process(dirs["results"], logger)
    return summary


def main() -> None:
    """CLI entry point."""
    summary = run_pipeline("sample-transactions.json", "shared")
    print(reporting_agent.render_text(summary))
    results_dir = Path("shared") / "results"
    txn_files = sorted(results_dir.glob("*.json"))
    print(f"\nResults directory ({len(txn_files)} files):")
    for file_path in txn_files:
        print(f"  {file_path.name}")


if __name__ == "__main__":
    main()
