---
description: Validate all transactions without running the full pipeline (dry-run)
---

# /validate-transactions

Validate all transactions in `sample-transactions.json` without processing them.

Steps:
1. Run the validator in dry-run mode:
   `python agents/transaction_validator.py --dry-run`
   (use `.venv` if present: `source .venv/bin/activate && python agents/transaction_validator.py --dry-run`).
2. Report: total count, valid count, invalid count, and the reason for each rejection.
3. Show the results as a table (`transaction_id | valid | reason`).

No files are moved and `shared/` is not touched — this is a read-only validation pass.
