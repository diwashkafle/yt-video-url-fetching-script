from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.proxies import WebshareProxyConfig
import yt_dlp
import os
import time
import random

def get_channel_transcripts(channel_url, output_dir="transcripts3"):
    os.makedirs(output_dir, exist_ok=True)
    
    ydl_opts = {
        'quiet': True,
        'extract_flat': True,
        'playlist_items': '1-150',
    }
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        result = ydl.extract_info(f"{channel_url}/videos", download=False)
        videos = result['entries']
    
    for video in videos:
        video_id = video['id']
        title = video['title'].replace('/', '-')
        
        try:
            ytt_api = YouTubeTranscriptApi()
            fetched = ytt_api.fetch(video_id)
            full_text = ' '.join([t.text for t in fetched])
            
            with open(f"{output_dir}/{title}.txt", 'w', encoding='utf-8') as f:
                f.write(f"TITLE: {title}\n\n")
                f.write(full_text)
                
            print(f"✅ {title}")
            
            # Random delay between requests — key fix
            time.sleep(random.uniform(3, 7))
            
        except Exception as e:
            print(f"❌ {title} — {e}")
            # Wait longer if blocked
            time.sleep(10)

get_channel_transcripts("https://www.youtube.com/@saasclub")