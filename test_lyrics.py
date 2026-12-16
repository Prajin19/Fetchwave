import urllib.request
import urllib.parse
import json

def get_lyrics(track_name, artist_name):
    query = f"track_name={urllib.parse.quote(track_name)}&artist_name={urllib.parse.quote(artist_name)}"
    url = f"https://lrclib.net/api/get?{query}"
    
    req = urllib.request.Request(url, headers={'User-Agent': 'FetchwaveDownloader/1.0'})
    try:
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode())
            print(data.get('syncedLyrics') or data.get('plainLyrics') or "No lyrics found")
    except Exception as e:
        print("Error:", e)

get_lyrics("Yellow", "Coldplay")
