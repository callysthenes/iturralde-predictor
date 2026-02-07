import sqlite3
import yt_dlp
from database import DB_NAME

def update_video_dates():
    """Update video dates in the database by fetching metadata from YouTube"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    
    # Get all videos with Unknown dates
    cursor.execute("SELECT id FROM videos WHERE date = 'Unknown'")
    video_ids = [row[0] for row in cursor.fetchall()]
    
    print(f"Found {len(video_ids)} videos with Unknown dates. Updating...")
    
    updated = 0
    for video_id in video_ids:
        try:
            url = f"https://www.youtube.com/watch?v={video_id}"
            ydl_opts = {'quiet': True, 'no_warnings': True}
            
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)
                date_str = info.get('upload_date')
                
                if date_str and len(str(date_str)) == 8:
                    date_str = str(date_str)
                    formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
                    
                    cursor.execute("UPDATE videos SET date = ? WHERE id = ?", (formatted_date, video_id))
                    conn.commit()
                    updated += 1
                    print(f"✓ Updated {video_id}: {formatted_date}")
                else:
                    print(f"✗ Could not fetch date for {video_id}")
        except Exception as e:
            print(f"✗ Error updating {video_id}: {e}")
    
    conn.close()
    print(f"\n✅ Successfully updated {updated} out of {len(video_ids)} videos")

if __name__ == "__main__":
    update_video_dates()
