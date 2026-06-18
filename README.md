# AI-Powered Transaction Processing Pipeline

This is a complete backend solution for processing financial transaction CSV files asynchronously.

## Features
1. **CSV Upload & Validation**: Fast and robust validation.
2. **Background Processing**: Uses Celery and Redis to process files without blocking the API.
3. **Data Cleaning**: Normalizes dates, amounts, and statuses.
4. **Anomaly Detection**: Flags transactions > 3x the account median and suspicious foreign transactions.
5. **AI Classification**: Uses Google Gemini 1.5 Flash to intelligently classify unmapped categories.
6. **AI Summary**: Generates a natural language narrative of spending habits.
7. **PostgreSQL Storage**: Full schema tracked via Alembic migrations.

## Getting Started

1. Set your Gemini API key in `.env`:
   ```bash
   cp .env.example .env
   # Edit .env and set GEMINI_API_KEY
   ```

2. Start the entire pipeline with Docker Compose:
   ```bash
   docker compose up --build
   ```

3. Access the API documentation (Swagger UI):
   Open your browser to `http://localhost:8000/docs`

## Running Tests

To run tests locally within the Docker container:
```bash
docker compose exec api pytest
```

## Architecture
- **FastAPI**: Main web server.
- **PostgreSQL**: Relational database for Jobs, Transactions, and Anomalies.
- **Redis**: Message broker and Celery backend.
- **Celery**: Background task workers.
- **Google Gemini**: Large Language Model for classification and summary generation.