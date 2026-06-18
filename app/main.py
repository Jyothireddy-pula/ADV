from fastapi import FastAPI
from app.api import health, jobs
from app.core.logging import setup_logging

setup_logging()

app = FastAPI(
    title="AI-Powered Transaction Processing Pipeline",
    description="Backend for asynchronous processing of financial transactions.",
    version="1.0.0"
)

app.include_router(health.router, tags=["Health"])
app.include_router(jobs.router, prefix="/jobs", tags=["Jobs"])

@app.get("/")
def read_root():
    return {"message": "Welcome to the Transaction Processing API"}
