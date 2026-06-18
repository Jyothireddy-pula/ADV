import io
import uuid
import pytest
from app.models.job import Job

def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    # Note: DB and Redis might be disconnected in this mock environment, 
    # but the endpoint itself should return 200 with the statuses.
    data = response.json()
    assert "status" in data

def test_upload_invalid_csv(client):
    content = b"not a csv"
    response = client.post(
        "/jobs/upload",
        files={"file": ("test.txt", io.BytesIO(content), "text/plain")}
    )
    assert response.status_code == 400
    assert "Invalid file type" in response.json()["detail"]

def test_upload_malformed_csv(client):
    content = b"col1,col2\nval1,val2"
    response = client.post(
        "/jobs/upload",
        files={"file": ("test.csv", io.BytesIO(content), "text/csv")}
    )
    assert response.status_code == 400
    assert "Missing required columns" in response.json()["detail"]

def test_upload_valid_csv(client, mocker):
    # Mock celery task to not actually run
    mocker.patch("app.workers.tasks.process_csv_job.delay")
    
    csv_content = """txn_id,date,merchant,amount,currency,status,category,account_id,notes
1,2023-01-01,Merchant A,100,USD,completed,Food,ACC1,
2,2023-01-02,Merchant B,200,USD,completed,,ACC1,
"""
    response = client.post(
        "/jobs/upload",
        files={"file": ("test.csv", io.BytesIO(csv_content.encode('utf-8')), "text/csv")}
    )
    assert response.status_code == 200
    data = response.json()
    assert "job_id" in data
    assert data["status"] == "pending"

def test_get_job_status_not_found(client):
    fake_id = str(uuid.uuid4())
    response = client.get(f"/jobs/{fake_id}/status")
    assert response.status_code == 404

def test_get_job_status_success(client, db_session):
    job_id = uuid.uuid4()
    job = Job(id=job_id, filename="test.csv", status="processing", current_step="data_cleaning", progress_percentage=25)
    db_session.add(job)
    db_session.commit()

    response = client.get(f"/jobs/{job_id}/status")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "processing"
    assert data["current_step"] == "data_cleaning"
    assert data["progress_percentage"] == 25
