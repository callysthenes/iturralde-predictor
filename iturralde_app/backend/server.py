from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from contextlib import asynccontextmanager
from contextlib import asynccontextmanager
from database import init_db, get_all_predictions, get_pending_videos, get_setting, set_setting
from scraper import process_videos, get_channel_videos
from extractor import process_transcript
from typing import List
from pydantic import BaseModel
import yfinance as yf
from datetime import datetime, timedelta
import requests
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

ALPHA_VANTAGE_KEY = os.getenv("ALPHA_VANTAGE_API_KEY", "")


app = FastAPI()

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"status": "ok", "message": "Iturralde Predictor API is running"}

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield

app.router.lifespan_context = lifespan

class PredictionOut(BaseModel):
    id: int
    video_id: str
    company: str
    ticker: str | None
    action: str
    price_entry: float | None
    price_exit: float | None
    stop_loss: float | None
    time_horizon: str | None
    confidence: float | None
    rationale: str | None
    timestamp_in_video: str | None
    video_title: str
    prediction_date: str
    current_price: float | None
    
@app.get("/predictions", response_model=List[PredictionOut])
async def read_predictions():
    raw_predictions = get_all_predictions()
    # Format for frontend
    predictions = []
    
    # Batch fetch tickers for efficiency (mock implementation for prototype speed: fetch one by one or skip)
    # Using simple loop with cache would be better, but for now direct content.
    
    for row in raw_predictions:
        ticker = row[3]
        current_price = None
        # Try to fetch price if ticker looks valid
        if ticker and len(ticker) < 6 and ticker.isalpha():
            try:
                # Use a lightweight check or cache. For prototype, we just try-except
                # ticker_obj = yf.Ticker(ticker)
                # history = ticker_obj.history(period="1d")
                # if not history.empty:
                #    current_price = history['Close'].iloc[-1]
                pass # Commenting out to avoid slow API response during demo if invalid tickers
            except:
                pass
                
        predictions.append({
            "id": row[0],
            "video_id": row[1],
            "company": row[2],
            "ticker": row[3],
            "action": row[4],
            "price_entry": row[5],
            "price_exit": row[6],
            "stop_loss": row[7],
            "time_horizon": row[8],
            "confidence": row[9],
            "rationale": row[10],
            "timestamp_in_video": row[11],
            "prediction_date": row[12],
            "video_title": row[13],
            "current_price": current_price 
        })
    return predictions

@app.post("/scan")
async def scan_videos(background_tasks: BackgroundTasks):
    from fastapi import BackgroundTasks
    # Trigger scan logic in background
    background_tasks.add_task(process_videos)
    return {"status": "scan initiated"}

@app.get("/history/{ticker}")
async def get_history(ticker: str, start_date: str = None):
    try:
        if not start_date or start_date == 'Unknown':
            # Default to 3 months ago if no valid date
            start_date = (datetime.now() - timedelta(days=90)).strftime('%Y-%m-%d')
            
        # Add some buffer before the video date for context
        try:
            start_dt = datetime.strptime(start_date, '%Y-%m-%d')
            start_date = (start_dt - timedelta(days=5)).strftime('%Y-%m-%d')
        except:
             pass # Use provided date blindly if parse fails
             
        data = yf.download(ticker, start=start_date, progress=False, interval="1d")
        
        history = []
        if not data.empty:
            # yfinance returns MultiIndex columns sometimes, flatten or extract 'Close'
            # For simple download, 'Close' is usually a Series or DataFrame
            try:
                closes = data['Close']
                # Reset index to get Date column
                closes = closes.reset_index()
                
                for _, row in closes.iterrows():
                    date_val = row['Date']
                    # Handle different date formats/types
                    if hasattr(date_val, 'strftime'):
                        date_str = date_val.strftime('%Y-%m-%d')
                    else:
                        date_str = str(date_val).split(' ')[0]
                        
                    # Handle potential multi-index or single column
                    if hasattr(row['Close'], 'item'):
                         val = row['Close'].item()
                    else:
                         val = row['Close']
                         
                    history.append({
                        "date": date_str,
                        "close": float(val)
                    })
            except Exception as parsing_err:
                 print(f"Error parsing dataframe: {parsing_err}")
                 # Fallback attempt
                 return []

        return history
    except Exception as e:
        print(f"Error fetching history: {e}")
        return []

@app.get("/status")
async def check_status():
    pending = get_pending_videos()
    return {"pending_videos": len(pending)}

class PromptSetting(BaseModel):
    value: str

@app.get("/settings/prompt")
async def read_prompt_setting():
    try:
        val = get_setting('prompt')
        return {"value": val or ""}
    except Exception as e:
        print(f"Error reading prompt: {e}")
        return {"value": ""}

@app.post("/settings/prompt")
async def update_prompt_setting(setting: PromptSetting):
    try:
        set_setting('prompt', setting.value)
        return {"status": "updated", "value": setting.value}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
        
@app.get("/channels/videos")
async def list_channel_videos():
    # Fetch recent videos from channels for manual selection
    # Limit to e.g. 50 videos per channel
    all_videos = []
    # Hardcoded channel list from scraper
    CHANNELS = [
        "https://www.youtube.com/@CapitalRadioB/videos",
        "https://www.youtube.com/@NegociosTV/videos" 
    ]
    
    # We use get_raw_channel_videos to get ALL videos (unfiltered)
    try:
        from scraper import get_raw_channel_videos
        for channel in CHANNELS:
            vids = get_raw_channel_videos(channel, limit=20)
            all_videos.extend(vids)
    except Exception as e:
        print(f"Error fetching channel videos: {e}")
        
    return all_videos

    return all_videos

@app.get("/alphavantage/{ticker}")
async def get_alpha_vantage_data(ticker: str):
    # Fetch from Alpha Vantage
    # Use TIME_SERIES_DAILY
    url = f"https://www.alphavantage.co/query?function=TIME_SERIES_DAILY&symbol={ticker}&apikey={ALPHA_VANTAGE_KEY}"
    try:
        r = requests.get(url)
        data = r.json()
        
        if "Time Series (Daily)" not in data:
            return {"error": "No data found or API limit reached", "details": data}
            
        # Parse data for frontend
        series = data["Time Series (Daily)"]
        history = []
        for date_str, values in series.items():
            history.append({
                "date": date_str,
                "close": float(values["4. close"]),
                "open": float(values["1. open"]),
                "high": float(values["2. high"]),
                "low": float(values["3. low"]),
                "volume": int(values["5. volume"])
            })
        
        # Sort by date ascending
        history.sort(key=lambda x: x["date"])
        # Return last 100 days
        return history[-100:]
        
    except Exception as e:
        print(f"Alpha Vantage error: {e}")
        return []

class VideoProcessRequest(BaseModel):
    video_id: str
    video_url: str
    title: str

@app.post("/video/process")
async def process_single_video(request: VideoProcessRequest, background_tasks: BackgroundTasks):
    from scraper import save_video, get_transcript, transcribe_with_whisper, enrich_video_date
    from database import save_transcript, save_prediction
    
    # We define a background task internal function or import one
    # Re-using logic from process_videos but for single item is tricky due to loop structure
    # Let's define a tiny helper here or just inline the task
    
    def task(video_data):
         # 1. Save metadata
         video_data['date'] = video_data.get('date', 'Unknown')
         if video_data['date'] == 'Unknown':
             video_data['date'] = enrich_video_date(video_data['id'])
         save_video(video_data)
         
         # 2. Transcribe
         transcript = get_transcript(video_data['id'])
         if not transcript:
              print(f"Manual process: Whisper fallback for {video_data['id']}")
              transcript = transcribe_with_whisper(video_data['url'], video_data['id'])
              
         if transcript:
             save_transcript(video_data['id'], transcript)
             preds = process_transcript(transcript)
             for p in preds:
                 p['video_id'] = video_data['id']
                 if 'timestamp' not in p: p['timestamp'] = "00:00"
                 save_prediction(p)
         else:
             print("Failed to transcribe manually selected video")

    background_tasks.add_task(task, request.dict())
    return {"status": "queued", "video": request.title}
