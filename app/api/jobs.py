import os
import shutil
import uuid
from typing import List, Optional
from collections import Counter
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.crud import job_repo, transaction_repo, anomaly_repo
from app.schemas.job import JobCreateResponse, JobStatusResponse, JobResultsResponse, JobSchema
from app.utils.csv_parser import validate_and_parse_csv
from app.workers.tasks import process_csv_job
from app.core.logging import logger

router = APIRouter()

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/upload", response_model=JobCreateResponse)
async def upload_jobs(file: UploadFile = File(...), db: Session = Depends(get_db)):
    rows = await validate_and_parse_csv(file)
    row_count = len(rows)

    await file.seek(0)
    
    file_ext = file.filename.split('.')[-1] if '.' in file.filename else 'csv'
    unique_filename = f"{uuid.uuid4()}.{file_ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    job_id = uuid.uuid4()
    new_job = job_repo.create(db, obj_in={
        "id": job_id,
        "filename": unique_filename,
        "status": "pending",
        "current_step": "queued",
        "progress_percentage": 0,
        "row_count": row_count
    })

    logger.info(f"Job Created: {job_id}")
    logger.info(f"Job Queued: {job_id}")

    process_csv_job.delay(str(job_id))

    return {
        "job_id": new_job.id,
        "status": new_job.status
    }

@router.get("/{job_id}/status", response_model=JobStatusResponse)
def get_job_status(job_id: uuid.UUID, db: Session = Depends(get_db)):
    job = job_repo.get(db, id=job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    return {
        "job_id": job.id,
        "status": job.status,
        "current_step": job.current_step,
        "progress_percentage": job.progress_percentage,
        "failure_reason": job.failure_reason,
        "summary_json": job.summary_json
    }

@router.get("/{job_id}/results", response_model=JobResultsResponse)
def get_job_results(job_id: uuid.UUID, db: Session = Depends(get_db)):
    job = job_repo.get(db, id=job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    transactions = transaction_repo.get_by_job_id(db, job_id=job_id)
    anomalies = anomaly_repo.get_by_job_id(db, job_id=job_id)

    category_breakdown = dict(Counter(t.category for t in transactions))

    summary = job.summary_json or {}

    return {
        "job": job,
        "cleaned_transactions": transactions,
        "anomalies": anomalies,
        "category_breakdown": category_breakdown,
        "summary": summary
    }

@router.get("", response_model=List[JobSchema])
def list_jobs(
    status: Optional[str] = Query(None, description="Filter by job status (pending, processing, completed, failed)"),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db)
):
    if status:
        jobs = job_repo.get_jobs_by_status(db, status=status, skip=skip, limit=limit)
    else:
        jobs = job_repo.get_jobs_paginated(db, skip=skip, limit=limit)
    return jobs
