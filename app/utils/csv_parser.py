import csv
import io
from typing import List, Dict, Any
from fastapi import HTTPException, UploadFile

REQUIRED_COLUMNS = {
    "txn_id", "date", "merchant", "amount", "currency",
    "status", "category", "account_id", "notes"
}

async def validate_and_parse_csv(file: UploadFile) -> List[Dict[str, Any]]:
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Invalid file type. Only CSV files are accepted.")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Empty file uploaded.")

    try:
        text = content.decode('utf-8')
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Malformed CSV: Unable to decode file as UTF-8.")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(status_code=400, detail="Malformed CSV: No header row found.")

    headers = set(reader.fieldnames)
    missing_columns = REQUIRED_COLUMNS - headers
    if missing_columns:
        raise HTTPException(status_code=400, detail=f"Missing required columns: {', '.join(missing_columns)}")

    rows = []
    for row_num, row in enumerate(reader, start=2):
        if not any(row.values()): # Skip empty rows
            continue
        rows.append(row)

    if not rows:
        raise HTTPException(status_code=400, detail="CSV file contains no data rows.")

    return rows
