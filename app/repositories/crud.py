from typing import Any, Dict, Generic, List, Optional, Type, TypeVar, Union
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.models.base import Base
from app.models.job import Job
from app.models.transaction import Transaction
from app.models.anomaly import Anomaly

ModelType = TypeVar("ModelType", bound=Base)

class CRUDBase(Generic[ModelType]):
    def __init__(self, model: Type[ModelType]):
        self.model = model

    def get(self, db: Session, id: Any) -> Optional[ModelType]:
        return db.query(self.model).filter(self.model.id == id).first()

    def get_multi(self, db: Session, *, skip: int = 0, limit: int = 100) -> List[ModelType]:
        return db.query(self.model).offset(skip).limit(limit).all()

    def create(self, db: Session, *, obj_in: Dict[str, Any]) -> ModelType:
        db_obj = self.model(**obj_in)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

class CRUDJob(CRUDBase[Job]):
    def update_job_status(
        self, db: Session, job_id: UUID, current_step: str, progress: int, 
        status: str = "processing", failure_reason: str = None, summary_json: dict = None
    ) -> Optional[Job]:
        job = self.get(db, id=job_id)
        if job:
            job.current_step = current_step
            job.progress_percentage = progress
            job.status = status
            if failure_reason:
                job.failure_reason = failure_reason
            if summary_json:
                job.summary_json = summary_json
            db.commit()
            db.refresh(job)
        return job

    def get_jobs_by_status(self, db: Session, status: str, skip: int = 0, limit: int = 10) -> List[Job]:
        return db.query(self.model).filter(self.model.status == status).order_by(self.model.created_at.desc()).offset(skip).limit(limit).all()
        
    def get_jobs_paginated(self, db: Session, skip: int = 0, limit: int = 10) -> List[Job]:
        return db.query(self.model).order_by(self.model.created_at.desc()).offset(skip).limit(limit).all()

class CRUDTransaction(CRUDBase[Transaction]):
    def bulk_create(self, db: Session, transactions: List[Transaction]):
        db.bulk_save_objects(transactions)
        db.commit()

    def get_by_job_id(self, db: Session, job_id: UUID) -> List[Transaction]:
        return db.query(self.model).filter(self.model.job_id == job_id).order_by(self.model.id).all()

    def get_uncategorized_by_job_id(self, db: Session, job_id: UUID) -> List[Transaction]:
        return db.query(self.model).filter(self.model.job_id == job_id, self.model.category == "Uncategorised").all()

class CRUDAnomaly(CRUDBase[Anomaly]):
    def bulk_create(self, db: Session, anomalies: List[Anomaly]):
        db.bulk_save_objects(anomalies)
        db.commit()

    def get_by_job_id(self, db: Session, job_id: UUID) -> List[Anomaly]:
        return db.query(self.model).join(Transaction).filter(Transaction.job_id == job_id).all()

    def count_by_job_id(self, db: Session, job_id: UUID) -> int:
        return db.query(self.model).join(Transaction).filter(Transaction.job_id == job_id).count()

job_repo = CRUDJob(Job)
transaction_repo = CRUDTransaction(Transaction)
anomaly_repo = CRUDAnomaly(Anomaly)
