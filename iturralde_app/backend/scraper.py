import yt_dlp
import os
from youtube_transcript_api import YouTubeTranscriptApi
from database import save_video, save_transcript, save_prediction
from extractor import process_transcript
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configuration - Load from environment or use defaults
CHANNELS_ENV = os.getenv("YOUTUBE_CHANNELS", "https://www.youtube.com/@CapitalRadioB/videos,https://www.youtube.com/@NegociosTV/videos")
CHANNELS = [url.strip() for url in CHANNELS_ENV.split(",") if url.strip()]

KEYWORDS = ["Alberto Iturralde", "Iturralde", "Consultorio", "Bolsa", "Mercado"] # Widened keywords

def transcribe_with_whisper(video_url, video_id):
    try:
        import whisper
        # Download audio
        audio_file = f"temp_{video_id}.m4a"
        ydl_opts = {
            'format': 'm4a/bestaudio/best',
            'outtmpl': audio_file,
            'quiet': True
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([video_url])
            
        # Transcribe
        print("Loading Whisper model...")
        model = whisper.load_model("base")
        print("Transcribing audio...")
        result = model.transcribe(audio_file)
        
        # Cleanup
        if os.path.exists(audio_file):
            os.remove(audio_file)
            
        return result["text"]
    except Exception as e:
        print(f"Whisper transcription failed: {e}")
        return None

def get_channel_videos(channel_url, limit=30):
    ydl_opts = {
        'quiet': True,
        'extract_flat': 'in_playlist',  # Changed to get more metadata
        'playlistend': limit, # Limit to recent videos for prototype speed
    }
    
    videos = []
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            info = ydl.extract_info(channel_url, download=False)
            if 'entries' in info:
                for entry in info['entries']:
                    if not entry:
                        continue
                    title = entry.get('title', '')
                    # Filter by keywords
                    if any(keyword.lower() in title.lower() for keyword in KEYWORDS):
                        # Try to get date from upload_date
                        date_str = entry.get('upload_date') or entry.get('release_date')
                        
                        # Format date to YYYY-MM-DD if possible
                        if date_str and len(str(date_str)) == 8:
                            date_str = str(date_str)
                            formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
                        else:
                            # If still no date, try to enrich it
                            formatted_date = 'Unknown'

                        videos.append({
                            'id': entry['id'],
                            'title': title,
                            'url': entry.get('url') or f"https://www.youtube.com/watch?v={entry['id']}",
                            'date': formatted_date, 
                            'channel': info.get('title') or info.get('channel') or 'Unknown Channel'
                        })
        except Exception as e:
            print(f"Error fetching channel {channel_url}: {e}")
            
    return videos

def enrich_video_date(video_id):
    # Fallback to get date if missing
    try:
        url = f"https://www.youtube.com/watch?v={video_id}"
        with yt_dlp.YoutubeDL({'quiet': True}) as ydl:
            info = ydl.extract_info(url, download=False)
            date_str = info.get('upload_date')
            if date_str and len(date_str) == 8:
                return f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
    except:
        pass
    return 'Unknown'

def get_transcript(video_id):
    try:
        # Use object-oriented API as static method is gone in this version
        api = YouTubeTranscriptApi()
        transcript_list = api.fetch(video_id, languages=['es'])
        
        # Access .text attribute, handle if it returns objects or dicts (though current test shows objects)
        # We can support both just in case
        full_text = ""
        for t in transcript_list:
            if hasattr(t, 'text'):
                full_text += t.text + " "
            elif isinstance(t, dict) and 'text' in t:
                full_text += t['text'] + " "
            else:
                full_text += str(t) + " "
                
        return full_text.strip()
    except Exception as e:
        print(f"No transcript found for video {video_id}: {e}")
        return None

def process_videos():
    for channel in CHANNELS:
        print(f"Scanning channel: {channel}")
        videos = get_channel_videos(channel)
        for video in videos:
            # Check if date is unknown and enrich
            if video['date'] == 'Unknown':
                print(f"Enriching date for {video['title']}...")
                video['date'] = enrich_video_date(video['id'])
                
            print(f"Found video: {video['title']} ({video['date']})")
            save_video(video)
            
            # Check if transcript already exists (optimization)
            # For simplicity, we just try to get it if we haven't processed it
            # But here we are just saving metadata first.
            
            transcript = get_transcript(video['id'])
            if not transcript:
                print(f"No API transcript for {video['title']}, attempting Whisper...")
                transcript = transcribe_with_whisper(video['url'], video['id'])
            
            if transcript:
                print(f"Transcript obtained for {video['id']}")
                save_transcript(video['id'], transcript)
                
                # Extract predictions
                print(f"Extracting predictions for {video['id']}...")
                predictions = process_transcript(transcript)
                for pred in predictions:
                    # Enrich with video ID
                    pred['video_id'] = video['id']
                    if 'timestamp' not in pred:
                        pred['timestamp'] = "00:00"
                    save_prediction(pred)
                print(f"Saved {len(predictions)} predictions.")
            else:
                print(f"Could not transcribe video {video['id']}")


def get_raw_channel_videos(channel_url, limit=20):
    if not channel_url.endswith('/videos'):
        channel_url += '/videos'
    
    ydl_opts = {
        'playlistend': limit,
        'quiet': True,
        'ignoreerrors': True,
        'no_warnings': True,
        'extract_flat': False,  # Get full metadata to ensure we have dates
        'skip_download': True,
    }
    
    videos = []
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            print(f"Fetching videos from {channel_url}...")
            info = ydl.extract_info(channel_url, download=False)
            if 'entries' in info:
                for entry in info['entries']:
                    if not entry: continue
                    
                    # Extract and format the date
                    date_str = entry.get('upload_date') or entry.get('release_date')
                    if date_str and len(str(date_str)) == 8:
                        date_str = str(date_str)
                        formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
                    else:
                        formatted_date = 'Unknown'
                    
                    vid = {
                        'id': entry.get('id'),
                        'title': entry.get('title'),
                        'url': entry.get('url') or entry.get('webpage_url') or f"https://www.youtube.com/watch?v={entry.get('id')}",
                        'channel': entry.get('channel') or entry.get('uploader') or info.get('title') or "Unknown",
                        'date': formatted_date
                    }
                    videos.append(vid)
    except Exception as e:
        print(f"Error listing channel videos: {e}")
        
    return videos

if __name__ == "__main__":
    from database import init_db
    init_db()
    process_videos()
