import json
import logging
from typing import List, Dict, Any
from tenacity import retry, wait_exponential, stop_after_attempt, retry_if_exception_type, RetryError
import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold
from app.core.config import settings
from app.prompts.llm_prompts import get_classification_prompt, get_summary_prompt

logger = logging.getLogger(__name__)

# Configure Gemini
genai.configure(api_key=settings.GEMINI_API_KEY)

MODEL_NAME = "gemini-1.5-flash"
ALLOWED_CATEGORIES = [
    "Food", "Shopping", "Travel", "Transport",
    "Utilities", "Cash Withdrawal", "Entertainment", "Other"
]

def get_gemini_model():
    return genai.GenerativeModel(MODEL_NAME)

@retry(
    wait=wait_exponential(multiplier=1, min=1, max=4),
    stop=stop_after_attempt(3),
    retry=retry_if_exception_type(Exception),
    reraise=True
)
def call_gemini(prompt: str) -> str:
    model = get_gemini_model()
    response = model.generate_content(
        prompt,
        generation_config={"response_mime_type": "application/json"},
        safety_settings={
            HarmCategory.HARM_CATEGORY_HARASSMENT: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_HATE_SPEECH: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
            HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
        }
    )
    return response.text

def classify_transactions_batch(transactions: List[Dict[str, Any]]) -> Dict[str, str]:
    if not transactions:
        return {}

    prompt = get_classification_prompt(ALLOWED_CATEGORIES, transactions)
    try:
        response_text = call_gemini(prompt)
        result = json.loads(response_text)
        
        validated_result = {}
        for txn_id, cat in result.items():
            if cat in ALLOWED_CATEGORIES:
                validated_result[txn_id] = cat
            else:
                validated_result[txn_id] = "Other"
        return validated_result
    except RetryError:
        logger.error("All 3 retries failed for LLM classification.")
        return {"llm_status": "llm_failed"}
    except Exception as e:
        logger.error(f"Error in LLM classification: {str(e)}")
        return {"llm_status": "llm_failed"}

def generate_summary(transactions: List[Dict[str, Any]], anomaly_count: int) -> Dict[str, Any]:
    prompt = get_summary_prompt(anomaly_count, transactions)
    try:
        response_text = call_gemini(prompt)
        result = json.loads(response_text)
        return result
    except RetryError:
        logger.error("All 3 retries failed for LLM summary generation.")
        return {"llm_status": "llm_failed"}
    except Exception as e:
        logger.error(f"Error in LLM summary generation: {str(e)}")
        return {"llm_status": "llm_failed"}
