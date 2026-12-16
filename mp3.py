import yt_dlp
import os
import sys
import requests
import io
from mutagen.id3 import (
    ID3, ID3NoHeaderError,
    TIT2, TPE1, TALB, TCON, TPUB,
    TRCK, TLEN, TYER, TDRC,
    COMM, WOAR, APIC, USLT
)
import glob
import re
from PIL import Image


def _get_ffmpeg_path() -> str:
    """
    Returns the directory that contains ffmpeg.exe.
    - When running as a PyInstaller bundle: uses the temp extraction folder (_MEIPASS)
    - When running as a plain .py script: uses the folder this file lives in
    """
    if hasattr(sys, '_MEIPASS'):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


def extract_lyrics_from_vtt(vtt_path: str) -> str:
    if not os.path.exists(vtt_path):
        return ""
    with open(vtt_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    lyrics = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith("WEBVTT") or line.startswith("Kind:") or line.startswith("Language:"):
            continue
        if "-->" in line:
            continue
        line = line.replace("&nbsp;", " ").replace("<c>", "").replace("</c>", "")
        line = re.sub(r'<\d{2}:\d{2}:\d{2}\.\d{3}>', '', line)
        if not lyrics or lyrics[-1] != line:
            lyrics.append(line)
    return "\n".join(lyrics)


def download_youtube_full(url, progress_callback=None, output_path=None, download_lyrics=True):
    """Download YouTube video as MP3 with metadata"""
    
    # Use user's Downloads folder if no path specified
    if output_path is None:
        output_path = os.path.join(os.path.expanduser("~"), "Downloads")
    
    # Ensure output directory exists
    os.makedirs(output_path, exist_ok=True)
    
    try:
        # ─────────────────────────────
        # STEP 1 — Download Audio 320kbps
        # ─────────────────────────────
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': os.path.join(output_path, '%(title)s.%(ext)s'),
            'ffmpeg_location': _get_ffmpeg_path(),   # ← bundled or local ffmpeg
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '320',
            }],
            'progress_hooks': [lambda d: progress_callback((d['downloaded_bytes'] / d['total_bytes']) * 100) if progress_callback and d['status'] == 'downloading' and d.get('total_bytes') else None],
            'quiet': False,
            'no_warnings': True,
        }

        if download_lyrics:
            ydl_opts['writesubtitles'] = True
            ydl_opts['writeautomaticsubtitles'] = True
            ydl_opts['subtitleslangs'] = ['en', 'orig', 'all']

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            original_file = ydl.prepare_filename(info)
            mp3_path = os.path.splitext(original_file)[0] + ".mp3"

        print("Download complete. Building metadata...")

        # ─────────────────────────────
        # STEP 2 — Extract Metadata
        # ─────────────────────────────
        title = info.get("title", "")
        artist = info.get("artist") or info.get("uploader", "")
        album = info.get("album") or info.get("playlist_title", "YouTube")
        genre = info.get("genre", "YouTube")
        description = info.get("description", "")
        upload_date = info.get("upload_date", "")
        duration = str(info.get("duration", 0) * 1000)
        webpage_url = info.get("webpage_url", "")
        publisher = info.get("uploader", "")
        year = upload_date[:4] if upload_date else ""

        # ─────────────────────────────
        # STEP 3 — Get Highest Resolution Thumbnail
        # ─────────────────────────────
        thumbnails = info.get("thumbnails", [])

        if thumbnails:
            best_thumb = max(thumbnails, key=lambda x: x.get("width", 0))
            thumbnail_url = best_thumb["url"]
        else:
            thumbnail_url = info.get("thumbnail")

        if not thumbnail_url:
            raise Exception("Thumbnail not found.")

        response = requests.get(thumbnail_url)
        img = Image.open(io.BytesIO(response.content)).convert("RGB")

        # ─────────────────────────────
        # STEP 4 — Crop Center Square (NO RESIZE)
        # ─────────────────────────────
        width, height = img.size
        min_dim = min(width, height)

        left = (width - min_dim) // 2
        top = (height - min_dim) // 2
        right = left + min_dim
        bottom = top + min_dim

        img_cropped = img.crop((left, top, right, bottom))

        # Save highest quality JPEG
        jpeg_io = io.BytesIO()
        img_cropped.save(jpeg_io, format="JPEG", quality=100, subsampling=0)
        jpeg_data = jpeg_io.getvalue()

        # ─────────────────────────────
        # STEP 4.5 — Process Lyrics
        # ─────────────────────────────
        base_name = os.path.splitext(mp3_path)[0]
        vtt_files = glob.glob(base_name + "*.vtt")
        lyrics_text = ""
        for vtt_f in vtt_files:
            if lyrics_text == "":
                lyrics_text = extract_lyrics_from_vtt(vtt_f)
            try:
                os.remove(vtt_f)
            except:
                pass

        # ─────────────────────────────
        # STEP 5 — Embed Full Metadata
        # ─────────────────────────────
        try:
            audio = ID3(mp3_path)
        except ID3NoHeaderError:
            audio = ID3()

        audio.delete()

        audio.add(TIT2(encoding=3, text=title))
        audio.add(TPE1(encoding=3, text=artist))
        audio.add(TALB(encoding=3, text=album))
        audio.add(TCON(encoding=3, text=genre))
        audio.add(TPUB(encoding=3, text=publisher))
        audio.add(TRCK(encoding=3, text="1"))
        audio.add(TLEN(encoding=3, text=duration))

        if year:
            audio.add(TYER(encoding=3, text=year))
            audio.add(TDRC(encoding=3, text=year))

        audio.add(COMM(
            encoding=3,
            lang='eng',
            desc='YouTube Description',
            text=description
        ))

        if webpage_url:
            audio.add(WOAR(webpage_url))

        if lyrics_text:
            audio.add(USLT(
                encoding=3,
                lang='eng',
                desc='Lyrics',
                text=lyrics_text
            ))

        audio.add(APIC(
            encoding=3,
            mime='image/jpeg',
            type=3,
            desc='Cover',
            data=jpeg_data
        ))

        audio.save(mp3_path, v2_version=3)

        print("\n✅ SUCCESS!")
        print("MP3 created with: 320 kbps  Highest resolution square coverFull metadata embedded No thumbnail file saved separately")

    except Exception as e:
        print("❌ Error:", str(e))


