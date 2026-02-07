import sqlite3
from datetime import datetime

DB_NAME = "iturralde_data.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Videos table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS videos (
        id TEXT PRIMARY KEY,
        title TEXT,
        url TEXT,
        date TEXT,
        channel TEXT,
        transcript TEXT,
        status TEXT DEFAULT 'pending' 
    )
    ''')
    
    # Predictions table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS predictions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        video_id TEXT,
        company TEXT,
        ticker TEXT,
        action TEXT,
        price_entry REAL,
        price_exit REAL,
        stop_loss REAL,
        time_horizon TEXT,
        confidence REAL,
        rationale TEXT,
        timestamp_in_video TEXT,
        FOREIGN KEY(video_id) REFERENCES videos(id)
    )
    ''')
    
    conn.commit()
    
    # Settings table
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    ''')
    # Seed default prompt if not exists
    cursor.execute("SELECT value FROM settings WHERE key='prompt'")
    if not cursor.fetchone():
        default_prompt = """You are an expert financial analyst assistant. Your task is to analyze the following transcript from Alberto Iturralde.
    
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
        cursor.execute("INSERT INTO settings (key, value) VALUES (?, ?)", ('prompt', default_prompt))
    
    conn.commit()
    conn.close()

def save_video(video_data):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute('''
        INSERT OR IGNORE INTO videos (id, title, url, date, channel) VALUES (?, ?, ?, ?, ?)
        ''', (video_data['id'], video_data['title'], video_data['url'], video_data['date'], video_data['channel']))
        conn.commit()
    except Exception as e:
        print(f"Error saving video: {e}")
    finally:
        conn.close()

def save_transcript(video_id, transcript):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE videos SET transcript = ?, status = 'transcribed' WHERE id = ?", (transcript, video_id))
    conn.commit()
    conn.close()

def get_pending_videos():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM videos WHERE status = 'pending'")
    rows = cursor.fetchall()
    conn.close()
    return rows

def save_prediction(prediction):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
    INSERT INTO predictions (video_id, company, ticker, action, price_entry, price_exit, stop_loss, time_horizon, confidence, rationale, timestamp_in_video)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (
        prediction['video_id'], 
        prediction['company'], 
        prediction['ticker'], 
        prediction['action'], 
        prediction.get('price_entry'), 
        prediction.get('price_exit'),
        prediction.get('stop_loss'),
        prediction.get('time_horizon'),
        prediction.get('confidence'),
        prediction.get('rationale'),
        prediction.get('timestamp')
    ))
    conn.commit()
    conn.close()

def get_all_predictions():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
    SELECT p.*, v.date, v.title FROM predictions p JOIN videos v ON p.video_id = v.id
    ORDER BY v.date DESC
    ''')
    rows = cursor.fetchall()
    conn.close()
    return rows
    return rows

def get_setting(key):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None

def set_setting(key, value):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)", (key, value))
    conn.commit()
    conn.close()
