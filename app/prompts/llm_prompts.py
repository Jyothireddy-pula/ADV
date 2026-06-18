import json
from typing import List, Dict, Any

def get_classification_prompt(allowed_categories: List[str], transactions: List[Dict[str, Any]]) -> str:
    return f"""
You are a financial transaction classifier.
Classify the following transactions into one of these strict categories:
{', '.join(allowed_categories)}

Input data (JSON list of transactions):
{json.dumps(transactions)}

Return ONLY a JSON object where the keys are the `txn_id` and the values are the chosen category from the list above.
Ensure strictly valid JSON.
"""

def get_summary_prompt(anomaly_count: int, transactions: List[Dict[str, Any]]) -> str:
    return f"""
You are a financial analyst generating a summary report.
Analyze the following transaction data. Note that there are {anomaly_count} anomalies detected in this dataset.

Input data (JSON list of transactions):
{json.dumps(transactions, default=str)}

Return ONLY a strictly valid JSON object matching this schema:
{{
    "total_spend_by_currency": {{"USD": 100.0, "EUR": 50.0}},
    "top_3_merchants": ["Merchant A", "Merchant B", "Merchant C"],
    "anomaly_count": {anomaly_count},
    "spending_narrative": "A 2-3 sentence overview of spending habits.",
    "risk_level": "low" // must be one of "low", "medium", "high"
}}
"""
