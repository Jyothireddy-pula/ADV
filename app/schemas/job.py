from typing import Optional, List, Dict, Any
from uuid import UUID
from datetime import datetime, date
from pydantic import BaseModel, ConfigDict, Field

class JobCreateResponse(BaseModel):
    job_id: UUID = Field(..., description="The unique identifier for the created job")
    status: str = Field(..., description="Current status of the job")

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "job_id": "123e4567-e89b-12d3-a456-426614174000",
            "status": "pending"
        }
    })

class JobStatusResponse(BaseModel):
    job_id: UUID
    status: str
    current_step: str
    progress_percentage: int
    failure_reason: Optional[str] = None
    summary_json: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(json_schema_extra={
        "example": {
            "job_id": "123e4567-e89b-12d3-a456-426614174000",
            "status": "processing",
            "current_step": "data_cleaning",
            "progress_percentage": 25,
            "failure_reason": None,
            "summary_json": None
        }
    })

class TransactionSchema(BaseModel):
    id: int
    job_id: UUID
    txn_id: str
    date: date
    merchant: str
    amount: float
    currency: str
    status: str
    category: str
    account_id: str
    notes: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class AnomalySchema(BaseModel):
    id: int
    transaction_id: int
    anomaly_type: str
    reason: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class JobSchema(BaseModel):
    id: UUID
    filename: str
    status: str
    current_step: str
    progress_percentage: int
    row_count: int
    summary_json: Optional[Dict[str, Any]] = None
    failure_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class JobResultsResponse(BaseModel):
    job: JobSchema
    cleaned_transactions: List[TransactionSchema]
    anomalies: List[AnomalySchema]
    category_breakdown: Dict[str, int]
    summary: Dict[str, Any]
