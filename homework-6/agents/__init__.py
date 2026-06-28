"""Multi-agent banking pipeline — agent package.

Agents:
    transaction_validator — field/amount/ISO-4217 validation
    fraud_detector        — risk scoring (high-value, off-hours, cross-border)
    reporting_agent       — aggregates outcomes into a pipeline summary
"""
