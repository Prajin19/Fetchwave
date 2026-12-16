import re
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger("lyrics_service")

def clean_music_title(title: str) -> str:
    """
    Cleans noisy metadata and video qualifiers from YouTube titles
    to improve lyrics search accuracy.
    e.g. 'Coldplay - Yellow (Official Video)' -> 'Coldplay - Yellow'
    """
    if not title:
        return ""
    
    cleaned = title
    # Remove common video tags in brackets and parentheses
    patterns = [
        r"\((?:official\s*(?:video|audio|music\s*video|lyric\s*video|hd|4k|remastered)?|lyrics?|visualizer|audio)\)",
        r"\[(?:official\s*(?:video|audio|music\s*video|lyric\s*video|hd|4k|remastered)?|lyrics?|visualizer|audio)\]",
        r"\((?:feat|ft)\.?\s*[^)]+\)",
        r"\[(?:feat|ft)\.?\s*[^\]]+\]",
        r"\b(?:official\s*music\s*video|official\s*video|official\s*audio|lyric\s*video)\b",
        r"\b4K\b|\bHD\b|\bHQ\b"
    ]
    for p in patterns:
        cleaned = re.sub(p, "", cleaned, flags=re.IGNORECASE)
    
    # Clean extra whitespace or trailing dashes
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    cleaned = cleaned.rstrip("-").strip()
    return cleaned


def fetch_track_lyrics(video_id: str, title: str, artist: str = "") -> Optional[Dict[str, Any]]:
    """
    Retrieves track lyrics using a multi-tiered pipeline:
    Tier 1: YouTube Music API (ytmusicapi) via watch playlist lyrics
    Tier 2: LrcLib API (exact get & fuzzy search)
    """
    # ── Tier 1: YouTube Music API ──
    if video_id:
        try:
            from ytmusicapi import YTMusic
            ytm = YTMusic()
            watch = ytm.get_watch_playlist(videoId=video_id)
            if watch and isinstance(watch, dict):
                browse_id = watch.get("lyrics")
                if browse_id:
                    data = ytm.get_lyrics(browse_id)
                    lyrics_text = data.get("lyrics") if isinstance(data, dict) else None
                    if lyrics_text and len(lyrics_text.strip()) > 15:
                        logger.info(f"Retrieved lyrics for video {video_id} via YouTube Music")
                        return {
                            "plain": lyrics_text.strip(),
                            "synced": "",
                            "source": "YouTube Music"
                        }
        except Exception as e:
            logger.debug(f"ytmusicapi lyrics lookup skipped/failed: {e}")

    # ── Tier 2: LrcLib API ──
    try:
        import requests
        cleaned_title = clean_music_title(title)
        artist_name = artist or ""
        track_name = cleaned_title

        # If title is in format 'Artist - Title' and artist is generic
        if " - " in cleaned_title and (not artist_name or artist_name.lower() in ["youtube", "topic", "unknown"]):
            parts = cleaned_title.split(" - ", 1)
            artist_name = parts[0].strip()
            track_name = parts[1].strip()

        # Remove leading 'Artist - ' if track_name still has it
        if " - " in track_name:
            parts = track_name.split(" - ", 1)
            if not artist_name:
                artist_name = parts[0].strip()
            track_name = parts[1].strip()

        headers = {"User-Agent": "FetchwaveDownloader/2.0"}

        # Try exact lookup first
        params = {"track_name": track_name}
        if artist_name:
            params["artist_name"] = artist_name

        resp = requests.get("https://lrclib.net/api/get", params=params, headers=headers, timeout=6)
        if resp.status_code == 200:
            data = resp.json()
            plain = (data.get("plainLyrics") or "").strip()
            synced = (data.get("syncedLyrics") or "").strip()
            if plain or synced:
                logger.info(f"Retrieved lyrics for '{track_name}' via LrcLib (exact)")
                return {
                    "plain": plain or synced,
                    "synced": synced,
                    "source": "LrcLib"
                }

        # Fallback to search query
        query_str = f"{artist_name} {track_name}".strip()
        search_resp = requests.get("https://lrclib.net/api/search", params={"q": query_str}, headers=headers, timeout=6)
        if search_resp.status_code == 200:
            results = search_resp.json()
            if results and isinstance(results, list):
                best = results[0]
                plain = (best.get("plainLyrics") or "").strip()
                synced = (best.get("syncedLyrics") or "").strip()
                if plain or synced:
                    logger.info(f"Retrieved lyrics for '{query_str}' via LrcLib (search)")
                    return {
                        "plain": plain or synced,
                        "synced": synced,
                        "source": "LrcLib"
                    }

    except Exception as e:
        logger.debug(f"LrcLib lyrics lookup failed: {e}")

    return None
