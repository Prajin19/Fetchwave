import requests

def get_lyrics(track_name, artist_name):
    url = "https://lrclib.net/api/get"
    params = {"track_name": track_name, "artist_name": artist_name}
    headers = {"User-Agent": "FetchwaveDownloader/1.0"}
    try:
        response = requests.get(url, params=params, headers=headers, timeout=5)
        response.raise_for_status()
        data = response.json()
        print(data.get('syncedLyrics') or data.get('plainLyrics') or "No lyrics found")
    except Exception as e:
        print("Error:", e)

get_lyrics("Yellow", "Coldplay")
