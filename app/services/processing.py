import re
from typing import List, Dict, Any, Tuple
from datetime import datetime
from collections import defaultdict
import statistics
import uuid

def clean_transactions(raw_transactions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    cleaned = []
    seen = set()

    for row in raw_transactions:
        # 1. Remove exact duplicate rows
        # We can create a frozenset of items to check for duplicates
        row_tuple = tuple(sorted(row.items()))
        if row_tuple in seen:
            continue
        seen.add(row_tuple)

        # 2. Handle missing txn_id safely
        txn_id = row.get("txn_id", "").strip()
        if not txn_id:
            txn_id = str(uuid.uuid4())

        # 3. Normalize dates to YYYY-MM-DD
        # Handle DD-MM-YYYY, YYYY/MM/DD
        raw_date = row.get("date", "").strip()
        parsed_date = None
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
            try:
                parsed_date = datetime.strptime(raw_date, fmt).date()
                break
            except ValueError:
                pass
        
        if not parsed_date:
            # Fallback or skip? Assignment doesn't specify failing, let's use a default or keep as is.
            # Assuming format is valid or we use today's date for invalid dates to avoid breaking.
            try:
                # If dateutil was used we could parse flexibly, but let's stick to assignment requirements
                from dateutil import parser
                parsed_date = parser.parse(raw_date).date()
            except Exception:
                parsed_date = datetime.now().date()
        
        formatted_date = parsed_date.strftime("%Y-%m-%d")

        # 4. Strip currency symbols and convert amount to float
        raw_amount = row.get("amount", "0").strip()
        # Remove anything that isn't a digit, period, or minus sign
        clean_amount_str = re.sub(r'[^\d\.-]', '', raw_amount)
        try:
            amount = float(clean_amount_str)
        except ValueError:
            amount = 0.0

        # 5. Uppercase currency
        currency = row.get("currency", "").strip().upper()

        # 6. Uppercase status
        status = row.get("status", "").strip().upper()

        # 7. Fill missing categories
        category = row.get("category", "").strip()
        if not category:
            category = "Uncategorised"

        account_id = row.get("account_id", "").strip()
        merchant = row.get("merchant", "").strip()
        notes = row.get("notes", "").strip()

        cleaned.append({
            "txn_id": txn_id,
            "date": formatted_date,
            "merchant": merchant,
            "amount": amount,
            "currency": currency,
            "status": status,
            "category": category,
            "account_id": account_id,
            "notes": notes
        })

    return cleaned

def detect_anomalies(transactions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    anomalies = []
    
    # Rule 1: For each account_id, calculate median amount. Flag amount > 3 × median.
    account_amounts = defaultdict(list)
    for txn in transactions:
        account_amounts[txn["account_id"]].append(txn["amount"])
    
    account_medians = {}
    for acc_id, amounts in account_amounts.items():
        if amounts:
            account_medians[acc_id] = statistics.median(amounts)
        else:
            account_medians[acc_id] = 0.0

    target_merchants = {"SWIGGY", "OLA", "IRCTC"}

    for i, txn in enumerate(transactions):
        txn_index = i # We'll use index to correlate back to the transaction if needed, or txn_id
        
        # Check Rule 1
        acc_id = txn["account_id"]
        median = account_medians.get(acc_id, 0.0)
        if txn["amount"] > 3 * median and median > 0:
            anomalies.append({
                "transaction_index": i, # Temporary reference
                "txn_id": txn["txn_id"],
                "anomaly_type": "High Amount",
                "reason": f"Amount {txn['amount']} is > 3x median ({median}) for account {acc_id}"
            })
            
        # Check Rule 2: Flag merchant IN (Swiggy, Ola, IRCTC) AND currency = USD
        merchant_upper = txn["merchant"].upper()
        if merchant_upper in target_merchants and txn["currency"] == "USD":
            anomalies.append({
                "transaction_index": i,
                "txn_id": txn["txn_id"],
                "anomaly_type": "Suspicious Foreign Transaction",
                "reason": f"Merchant {txn['merchant']} charged in USD"
            })

    return anomalies
