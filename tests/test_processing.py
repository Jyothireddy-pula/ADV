import pytest
from app.services.processing import clean_transactions, detect_anomalies

def test_clean_transactions():
    raw = [
        {
            "txn_id": "1",
            "date": "01-12-2023", # DD-MM-YYYY
            "merchant": " Starbucks ",
            "amount": "$15.50",
            "currency": "usd",
            "status": "pending",
            "category": "",
            "account_id": "ACC1",
            "notes": ""
        },
        { # Duplicate
            "txn_id": "1",
            "date": "01-12-2023",
            "merchant": " Starbucks ",
            "amount": "$15.50",
            "currency": "usd",
            "status": "pending",
            "category": "",
            "account_id": "ACC1",
            "notes": ""
        }
    ]
    
    cleaned = clean_transactions(raw)
    
    assert len(cleaned) == 1
    txn = cleaned[0]
    assert txn["date"] == "2023-12-01"
    assert txn["merchant"] == "Starbucks"
    assert txn["amount"] == 15.50
    assert txn["currency"] == "USD"
    assert txn["status"] == "PENDING"
    assert txn["category"] == "Uncategorised"

def test_detect_anomalies():
    transactions = [
        {"transaction_index": 0, "txn_id": "1", "account_id": "A1", "amount": 10.0, "merchant": "Cafe", "currency": "USD"},
        {"transaction_index": 1, "txn_id": "2", "account_id": "A1", "amount": 12.0, "merchant": "Cafe", "currency": "USD"},
        {"transaction_index": 2, "txn_id": "3", "account_id": "A1", "amount": 100.0, "merchant": "TV Store", "currency": "USD"}, # > 3x median (12.0)
        {"transaction_index": 3, "txn_id": "4", "account_id": "A2", "amount": 5.0, "merchant": "Ola", "currency": "USD"}, # Flagged merchant in USD
    ]
    
    anomalies = detect_anomalies(transactions)
    
    assert len(anomalies) == 2
    # Check rule 1
    high_amount_anomaly = next(a for a in anomalies if a["txn_id"] == "3")
    assert high_amount_anomaly["anomaly_type"] == "High Amount"
    
    # Check rule 2
    merchant_anomaly = next(a for a in anomalies if a["txn_id"] == "4")
    assert merchant_anomaly["anomaly_type"] == "Suspicious Foreign Transaction"
