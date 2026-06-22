---
description: Run the multi-agent banking pipeline end-to-end and summarize results
---

# /run-pipeline

Run the multi-agent banking pipeline end-to-end.

Steps:
1. Check that `sample-transactions.json` exists; abort with a clear message if missing.
2. Clear the `shared/` directories (remove old `*.json` from input/processing/output/results,
   keep the `.gitkeep` files).
3. Run the pipeline: `python integrator.py` (use `.venv` if present:
   `source .venv/bin/activate && python integrator.py`).
4. Show a summary of results from `shared/results/pipeline-summary.json`
   (total, validated, rejected, flagged, settled-by-currency).
5. Report any transactions that were rejected and why (read each `shared/results/TXN*.json`
   with `status == "rejected"` and print its `reason`).
