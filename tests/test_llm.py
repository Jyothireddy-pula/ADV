import json
from app.services.llm import classify_transactions_batch, generate_summary

def test_classify_transactions_batch_success(mocker):
    # Mock the call_gemini to return a valid JSON mapping
    mock_response = json.dumps({
        "1": "Food",
        "2": "Transport"
    })
    mocker.patch("app.services.llm.call_gemini", return_value=mock_response)
    
    transactions = [
        {"txn_id": "1", "merchant": "Burger King", "amount": 10.0, "currency": "USD", "notes": ""},
        {"txn_id": "2", "merchant": "Uber", "amount": 15.0, "currency": "USD", "notes": ""}
    ]
    
    result = classify_transactions_batch(transactions)
    
    assert result == {"1": "Food", "2": "Transport"}

def test_generate_summary_success(mocker):
    mock_response = json.dumps({
        "total_spend_by_currency": {"USD": 25.0},
        "top_3_merchants": ["Uber", "Burger King"],
        "anomaly_count": 0,
        "spending_narrative": "Typical spending.",
        "risk_level": "low"
    })
    mocker.patch("app.services.llm.call_gemini", return_value=mock_response)
    
    result = generate_summary([], 0)
    assert result["risk_level"] == "low"
    assert "total_spend_by_currency" in result
