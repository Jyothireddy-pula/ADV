import csv
import io
import os
import logging
from uuid import UUID
from datetime import datetime
from sqlalchemy.orm import Session
from app.workers.celery_app import celery
from app.db.session import SessionLocal
from app.models.job import Job
from app.models.transaction import Transaction
from app.models.anomaly import Anomaly
from app.repositories.crud import job_repo, transaction_repo, anomaly_repo
from app.services.processing import clean_transactions, detect_anomalies
from app.services.llm import classify_transactions_batch, generate_summary

logger = logging.getLogger("transaction_pipeline.tasks")

@celery.task(name="process_csv_job", bind=True, max_retries=3)
def process_csv_job(self, job_id_str: str):
    job_id = UUID(job_id_str)
    db = SessionLocal()
    
    logger.info(f"Job Started: {job_id}")
    try:
        job = job_repo.get(db, id=job_id)
        if not job:
            logger.error(f"Job not found: {job_id}")
            return
        
        file_path = os.path.join("uploads", job.filename)
        if not os.path.exists(file_path):
            raise Exception(f"File not found: {job.filename}")

        # --- STEP 1: DATA CLEANING ---
        logger.info(f"Data Cleaning Started: {job_id}")
        job_repo.update_job_status(db, job_id, "data_cleaning", 25)
        
        with open(file_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            raw_transactions = list(reader)
            
        cleaned_data = clean_transactions(raw_transactions)
        
        # Save to DB
        db_transactions = []
        for row in cleaned_data:
            txn = Transaction(
                job_id=job_id,
                txn_id=row["txn_id"],
                date=datetime.strptime(row["date"], "%Y-%m-%d").date(),
                merchant=row["merchant"],
                amount=row["amount"],
                currency=row["currency"],
                status=row["status"],
                category=row["category"],
                account_id=row["account_id"],
                notes=row.get("notes")
            )
            db_transactions.append(txn)
            
        transaction_repo.bulk_create(db, db_transactions)
        logger.info(f"Data Cleaning Completed: {job_id}")

        # --- STEP 2: ANOMALY DETECTION ---
        logger.info(f"Anomaly Detection Started: {job_id}")
        job_repo.update_job_status(db, job_id, "anomaly_detection", 50)
        
        saved_transactions = transaction_repo.get_by_job_id(db, job_id)
        
        anomalies_data = detect_anomalies(cleaned_data)
        
        db_anomalies = []
        for anomaly in anomalies_data:
            idx = anomaly["transaction_index"]
            saved_txn = saved_transactions[idx]
            db_anomaly = Anomaly(
                transaction_id=saved_txn.id,
                anomaly_type=anomaly["anomaly_type"],
                reason=anomaly["reason"]
            )
            db_anomalies.append(db_anomaly)
            
        anomaly_repo.bulk_create(db, db_anomalies)
        logger.info(f"Anomaly Detection Completed: {job_id}")

        # --- STEP 3: LLM CLASSIFICATION ---
        logger.info(f"LLM Classification Started: {job_id}")
        job_repo.update_job_status(db, job_id, "llm_classification", 75)
        
        uncategorized_txns = transaction_repo.get_uncategorized_by_job_id(db, job_id)
        
        if uncategorized_txns:
            batch_data = [
                {
                    "txn_id": t.txn_id,
                    "merchant": t.merchant,
                    "amount": t.amount,
                    "currency": t.currency,
                    "notes": t.notes
                }
                for t in uncategorized_txns
            ]
            
            classified_categories = classify_transactions_batch(batch_data)
            
            if classified_categories.get("llm_status") != "llm_failed":
                for txn in uncategorized_txns:
                    new_cat = classified_categories.get(txn.txn_id)
                    if new_cat:
                        txn.category = new_cat
                db.commit()
                
        logger.info(f"LLM Classification Completed: {job_id}")

        # --- STEP 4: LLM SUMMARY ---
        logger.info(f"Summary Generation Started: {job_id}")
        job_repo.update_job_status(db, job_id, "llm_summary", 90)
        
        all_txns = transaction_repo.get_by_job_id(db, job_id)
        anomaly_count = anomaly_repo.count_by_job_id(db, job_id)
        
        summary_input = [
            {
                "txn_id": t.txn_id,
                "merchant": t.merchant,
                "amount": t.amount,
                "currency": t.currency,
                "category": t.category
            }
            for t in all_txns
        ]
        
        summary_result = generate_summary(summary_input, anomaly_count)
        
        logger.info(f"Summary Generation Completed: {job_id}")

        # --- STEP 5: COMPLETION ---
        job_repo.update_job_status(db, job_id, "completed", 100, status="completed", summary_json=summary_result)
        logger.info(f"Job Completed: {job_id}")

    except Exception as e:
        logger.error(f"Job Failed: {job_id}")
        job_repo.update_job_status(db, job_id, "failed", 0, status="failed", failure_reason=str(e))
    finally:
        db.close()
