import yt_dlp
import os
from youtube_transcript_api import YouTubeTranscriptApi
from database import save_video, save_transcript, save_prediction
from extractor import process_transcript

# Configuration
CHANNELS = [
    "https://www.youtube.com/@CapitalRadioB/videos",
    "https://www.youtube.com/@NegociosTV/videos", 
    # Add his personal channel here if found
]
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
        'extract_flat': True,
        'playlistend': limit, # Limit to recent videos for prototype speed
    }
    
    videos = []
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            info = ydl.extract_info(channel_url, download=False)
            if 'entries' in info:
                for entry in info['entries']:
                    title = entry.get('title', '')
                    # Filter by keywords
                    if any(keyword.lower() in title.lower() for keyword in KEYWORDS):
                        # Try to get date, if missing in flat extraction, we might need to fetch it later
                        date_str = entry.get('upload_date', 'Unknown')
                        
                        # Format date to YYYY-MM-DD if possible
                        if date_str != 'Unknown' and len(date_str) == 8:
                            formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
                        else:
                            formatted_date = 'Unknown'

                        videos.append({
                            'id': entry['id'],
                            'title': title,
                            'url': entry['url'],
                            'date': formatted_date, 
                            'channel': info.get('title', 'Unknown Channel')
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
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id, languages=['es'])
        full_text = " ".join([t['text'] for t in transcript_list])
        return full_text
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

if __name__ == "__main__":
    from database import init_db
    init_db()
    process_videos()
