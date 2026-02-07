import re
import os
import json
from openai import OpenAI
from pydantic import BaseModel, Field
from database import get_setting
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# DeepSeek Configuration
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = "https://api.deepseek.com"

# Constants for Regex fallback
TICKER_PATTERN = r'\b[A-Z]{2,4}\b' 
PRICE_PATTERN = r'\d+([.,]\d{1,2})?'

def extract_with_llm(text):
    client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
    
    # Fetch prompt from settings or use default if logic fails
    try:
        prompt_template = get_setting('prompt')
    except:
        prompt_template = None
        
    if not prompt_template:
        prompt_template = """You are an expert financial analyst assistant. Your task is to analyze the following transcript from Alberto Iturralde.
    
    Identify every specific stock market prediction or recommendation he makes.
    For each prediction, extract the following fields using strict reasoning:
    - **company**: Name of the company.
    - **ticker**: Stock ticker symbol (e.g., TEF, SAN, AAPL). If not mentioned, infer it if the company is obvious.
    - **action**: One of "BUY", "SELL", "HOLD", "WATCH", or "AVOID".
    - **price_entry**: The recommended price to enter the trade. If not specified, return null.
    - **price_exit**: The target price or objective. If not specified, return null.
    - **stop_loss**: The stop loss price. If not specified, return null.
    - **time_horizon**: Short-term, Medium-term, or Long-term.
    - **confidence**: A value between 0.0 and 1.0 indicating how confident he sounds about this specific prediction.
    - **rationale**: A brief summary (1 sentence) of why he made this call.
    - **timestamp**: The approximate timestamp in the text (e.g., "beginning", "middle", "end" or specific text marker).

    Return the output as a valid JSON object with a key "predictions" containing a list of these objects."""

    prompt = f"""
    {prompt_template}

    Transcript:
    {text[:7000]} 
    """
    
    try:
        response = client.chat.completions.create(
            model="deepseek-chat", # or deepseek-coder, usually deepseek-chat is good for general
            messages=[
                {"role": "system", "content": "You are a helpful financial analyst looking for structured data in transcripts. Return only JSON."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"},
            temperature=0.1
        )
        content = response.choices[0].message.content
        return json.loads(content).get('predictions', [])
    except Exception as e:
        print(f"LLM Extraction failed: {e}")
        return []

def extract_with_regex(text):
    # Very basic heuristic for fallback
    predictions = []
    matches = re.finditer(r"(compra|venta|stop|objetivo)[\w\s]{1,20}(\d+[.,]\d+)", text, re.IGNORECASE)
    for match in matches:
        predictions.append({
            "company": "Unknown (Regex)",
            "ticker": "UNK",
            "action": match.group(1),
            "price_entry": None,
            "price_exit": parseFloat(match.group(2).replace(',', '.')),
            "confidence": 0.5,
            "timestamp": "00:00",
            "rationale": "Regex match"
        })
    return predictions

def parseFloat(s):
    try:
        return float(s)
    except:
        return 0.0

def process_transcript(text):
    # Always try LLM first if key is present (hardcoded now)
    if DEEPSEEK_API_KEY:
        try:
            return extract_with_llm(text)
        except Exception as e:
            print(f"DeepSeek failed, falling back to regex: {e}")
            return extract_with_regex(text)
    else:
        return extract_with_regex(text)
