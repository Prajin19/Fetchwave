import os
import re
import json
import glob
import time
import shutil
import logging
from typing import Dict, Any, Optional, List
from urllib.parse import urlparse, parse_qs
import sys
import subprocess

# Define Windows creation flags to suppress console windows on any subprocess
SUBPROCESS_FLAGS = {"creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)} if sys.platform == "win32" else {}

logger = logging.getLogger("downloader")


def fetch_track_lyrics(*args, **kwargs):
    """Wrapper for lyrics_service.fetch_track_lyrics allowing mock patching"""
    from lyrics_service import fetch_track_lyrics as _ftl
    return _ftl(*args, **kwargs)

def get_ffmpeg_path() -> Optional[str]:
    """
    Locates ffmpeg executable:
    1. System PATH
    2. Local workspace folder (ffmpeg.exe on Windows)
    3. FFMPEG_PATH environment variable if set
    """
    env_path = os.environ.get("FFMPEG_PATH")
    if env_path and os.path.exists(env_path):
        return env_path

    # Check system PATH
    system_ffmpeg = shutil.which("ffmpeg")
    if system_ffmpeg:
        return system_ffmpeg

    # Check local workspace folder
    current_dir = os.path.dirname(os.path.abspath(__file__))
    local_ffmpeg_win = os.path.join(current_dir, "ffmpeg.exe")
    if os.path.exists(local_ffmpeg_win):
        return local_ffmpeg_win

    local_ffmpeg_nix = os.path.join(current_dir, "ffmpeg")
    if os.path.exists(local_ffmpeg_nix):
        return local_ffmpeg_nix

    return None


def get_ffprobe_path() -> Optional[str]:
    """
    Locates ffprobe executable:
    1. System PATH
    2. Local workspace folder (ffprobe.exe on Windows)
    3. FFPROBE_PATH environment variable if set
    """
    env_path = os.environ.get("FFPROBE_PATH")
    if env_path and os.path.exists(env_path):
        return env_path

    system_ffprobe = shutil.which("ffprobe")
    if system_ffprobe:
        return system_ffprobe

    current_dir = os.path.dirname(os.path.abspath(__file__))
    local_ffprobe_win = os.path.join(current_dir, "ffprobe.exe")
    if os.path.exists(local_ffprobe_win):
        return local_ffprobe_win

    local_ffprobe_nix = os.path.join(current_dir, "ffprobe")
    if os.path.exists(local_ffprobe_nix):
        return local_ffprobe_nix

    return None


def check_has_mov_text_subtitle(mp4_path: str) -> bool:
    """Uses ffprobe to verify whether the MP4 container has an embedded mov_text subtitle stream"""
    ffprobe = get_ffprobe_path()
    if not ffprobe or not os.path.exists(mp4_path):
        return False
    try:
        cmd = [
            ffprobe, "-v", "error",
            "-select_streams", "s",
            "-show_entries", "stream=index,codec_name",
            "-of", "json", mp4_path
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=10, **SUBPROCESS_FLAGS)
        if proc.returncode == 0 and proc.stdout.strip():
            data = json.loads(proc.stdout)
            streams = data.get("streams", [])
            for s in streams:
                if s.get("codec_name") == "mov_text":
                    return True
            return len(streams) > 0
    except Exception as e:
        logger.warning(f"Error checking subtitle stream in {mp4_path}: {e}")
    return False


def convert_vtt_to_srt(vtt_path: str, srt_path: str) -> bool:
    """Converts a WebVTT file to SubRip SRT using FFmpeg"""
    ffmpeg = get_ffmpeg_path()
    if not ffmpeg or not os.path.exists(vtt_path):
        return False
    try:
        cmd = [ffmpeg, "-y", "-i", vtt_path, srt_path]
        proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15, **SUBPROCESS_FLAGS)
        return proc.returncode == 0 and os.path.exists(srt_path) and os.path.getsize(srt_path) > 10
    except Exception as e:
        logger.warning(f"Could not convert {vtt_path} to srt: {e}")
        return False


def embed_subtitles_into_mp4(mp4_path: str, srt_path: str, lang: str = "en") -> bool:
    """Embeds an SRT subtitle track into MP4 container as mov_text (tx3g) using FFmpeg"""
    ffmpeg = get_ffmpeg_path()
    if not ffmpeg or not os.path.exists(mp4_path) or not os.path.exists(srt_path):
        return False

    lang_code = lang if len(lang) == 3 else ("eng" if lang.startswith("en") else lang[:3])
    temp_out = mp4_path + ".embed_temp.mp4"
    try:
        cmd = [
            ffmpeg, "-y",
            "-i", mp4_path,
            "-i", srt_path,
            "-c:v", "copy",
            "-c:a", "copy",
            "-c:s", "mov_text",
            "-metadata:s:s:0", f"language={lang_code}",
            "-disposition:s:0", "default",
            temp_out
        ]
        proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=60, **SUBPROCESS_FLAGS)
        if proc.returncode == 0 and os.path.exists(temp_out) and os.path.getsize(temp_out) > 1024:
            os.replace(temp_out, mp4_path)
            logger.info(f"Successfully embedded subtitles ({lang_code}) into {mp4_path} with FFmpeg")
            return True
        else:
            logger.warning(f"FFmpeg subtitle embedding failed: {proc.stderr[:200] if proc.stderr else 'unknown error'}")
            if os.path.exists(temp_out):
                try: os.remove(temp_out)
                except Exception: pass
    except Exception as e:
        logger.error(f"Exception during FFmpeg subtitle embedding: {e}")
        if os.path.exists(temp_out):
            try: os.remove(temp_out)
            except Exception: pass
    return False


def is_valid_youtube_url(url: str) -> bool:
    """Validate YouTube & YouTube Music URL syntax across all formats"""
    if not url or not isinstance(url, str):
        return False
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    try:
        parsed = urlparse(url)
        hostname = (parsed.hostname or "").lower()
        if not any(hostname == h or hostname.endswith("." + h) for h in ("youtube.com", "youtu.be")):
            return False

        path = parsed.path
        if hostname == "youtu.be" or hostname.endswith(".youtu.be"):
            video_id = path.lstrip("/")
            return bool(re.match(r"^[\w\-]{6,}", video_id))

        qs = parse_qs(parsed.query)
        if path.startswith("/watch"):
            return "v" in qs and bool(qs["v"][0])
        elif path.startswith("/shorts/"):
            short_id = path.replace("/shorts/", "").split("/")[0].split("?")[0]
            return bool(re.match(r"^[\w\-]{6,}", short_id))
        elif path.startswith("/playlist"):
            return "list" in qs and bool(qs["list"][0])
        elif path.startswith(("/embed/", "/v/")):
            parts = [p for p in path.split("/") if p]
            return len(parts) >= 2 and bool(re.match(r"^[\w\-]{6,}", parts[1]))

        return False
    except Exception:
        return False


def normalize_youtube_url(url: str) -> str:
    """
    Normalizes a YouTube / YouTube Music URL.
    Converts music.youtube.com/watch?v=XYZ... to standard www.youtube.com/watch?v=XYZ while preserving video ID and playlist.
    """
    if not url or not isinstance(url, str):
        return url
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    try:
        parsed = urlparse(url)
        hostname = (parsed.hostname or "").lower()
        if "music.youtube.com" in hostname:
            qs = parse_qs(parsed.query)
            if "v" in qs and qs["v"]:
                video_id = qs["v"][0]
                new_query = f"v={video_id}"
                if "list" in qs and qs["list"]:
                    new_query += f"&list={qs['list'][0]}"
                return f"https://www.youtube.com/watch?{new_query}"
            elif parsed.path.startswith("/playlist") and "list" in qs and qs["list"]:
                return f"https://www.youtube.com/playlist?list={qs['list'][0]}"
    except Exception:
        pass
    return url


def classify_download_error(exc: Exception) -> Dict[str, str]:
    """
    Classifies raw yt-dlp or system exceptions into clean, user-friendly error messages.
    """
    msg = str(exc).lower()

    if any(k in msg for k in ("urlopen error", "network is unreachable", "failed to resolve",
                               "connection refused", "connection reset", "errno 11001",
                               "timed out", "temporary failure in name resolution")):
        return {
            "title": "Network Error",
            "message": "Could not reach YouTube. Please check network connectivity and try again."
        }

    if any(k in msg for k in ("is not a valid url", "unsupported url", "no video formats",
                               "unable to extract", "video unavailable", "video is unavailable",
                               "this video is unavailable", "video does not exist")):
        return {
            "title": "Video Unavailable",
            "message": "The video URL is invalid, or the video has been deleted or made unavailable."
        }

    if any(k in msg for k in ("private video", "this video is private", "members-only", "sign in to view")):
        return {
            "title": "Private or Restricted Video",
            "message": "This video is private or restricted to members only and cannot be accessed."
        }

    if any(k in msg for k in ("age-restricted", "age restricted", "confirm your age", "age_verification")):
        return {
            "title": "Age-Restricted Video",
            "message": "This video is age-restricted by YouTube and requires account authentication."
        }

    if any(k in msg for k in ("ffmpeg", "ffprobe", "postprocessing", "merger")):
        return {
            "title": "Conversion Engine Error",
            "message": "FFmpeg audio/video processing failed. Please verify FFmpeg is installed and accessible."
        }

    if any(k in msg for k in ("no space left", "disk full", "not enough space", "errno 28")):
        return {
            "title": "Disk Full",
            "message": "The server storage has run out of disk space to complete this download."
        }

    if any(k in msg for k in ("http error 403", "nsig extraction failed", "unable to decrypt", "bot detection")):
        return {
            "title": "YouTube Extraction Blocked",
            "message": "YouTube temporarily throttled or changed stream decryption tokens for this video."
        }

    return {
        "title": "Download Failed",
        "message": f"An unexpected error occurred during processing: {str(exc)}"
    }


def format_duration(seconds: Optional[int]) -> str:
    """Format duration in seconds to hh:mm:ss or mm:ss"""
    if not seconds:
        return "00:00"
    seconds = int(seconds)
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def format_bytes(num_bytes: Optional[int]) -> str:
    """Format bytes to human readable string"""
    if not num_bytes:
        return "0 MB"
    for unit in ['B', 'KB', 'MB', 'GB']:
        if abs(num_bytes) < 1024.0:
            return f"{num_bytes:.1f} {unit}"
        num_bytes /= 1024.0
    return f"{num_bytes:.1f} TB"


def fetch_video_metadata(url: str) -> Dict[str, Any]:
    """
    Extracts video/music information and available formats without downloading the media.
    Seamlessly handles music.youtube.com URLs with domain fallback.
    """
    import yt_dlp

    if not is_valid_youtube_url(url):
        raise ValueError("Invalid YouTube URL. Please enter a valid YouTube or YouTube Music link.")

    ffmpeg_path = get_ffmpeg_path()
    ydl_opts: Dict[str, Any] = {
        'quiet': True,
        'no_warnings': True,
        'extract_flat': False,
        'skip_download': True,
    }
    if ffmpeg_path:
        ydl_opts['ffmpeg_location'] = ffmpeg_path

    is_music = "music.youtube.com" in url.lower()
    target_url = url
    info = None

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        try:
            info = ydl.extract_info(target_url, download=False)
        except Exception as e:
            if is_music:
                fallback_url = normalize_youtube_url(url)
                if fallback_url != target_url:
                    try:
                        logger.info(f"Retrying metadata extraction with normalized URL: {fallback_url}")
                        info = ydl.extract_info(fallback_url, download=False)
                    except Exception as e2:
                        classified = classify_download_error(e2)
                        raise RuntimeError(f"{classified['title']}: {classified['message']}")
                else:
                    classified = classify_download_error(e)
                    raise RuntimeError(f"{classified['title']}: {classified['message']}")
            else:
                classified = classify_download_error(e)
                raise RuntimeError(f"{classified['title']}: {classified['message']}")

    if not info:
        raise RuntimeError("Could not retrieve video metadata from YouTube.")

    # Process formats to find available video resolutions
    available_resolutions = set()
    raw_formats = info.get("formats", [])
    for f in raw_formats:
        # Check video streams (either standalone or video-only)
        vcodec = f.get("vcodec", "none")
        height = f.get("height")
        if vcodec != "none" and height and isinstance(height, int) and height >= 144:
            available_resolutions.add(height)

    # Standard resolution brackets sorted descending
    standard_heights = [2160, 1440, 1080, 720, 480, 360, 240, 144]
    matched_video_qualities = []
    
    # If resolutions were found, map them
    found_heights = sorted(list(available_resolutions), reverse=True)
    if not found_heights:
        # Fallback to standard presets (e.g. for audio tracks when user wants MP4 video)
        found_heights = [1080, 720, 480, 360]

    for h in found_heights:
        if h >= 2160:
            matched_video_qualities.append({"id": f"{h}p", "label": f"{h}p (4K UHD)", "height": h})
        elif h >= 1440:
            matched_video_qualities.append({"id": f"{h}p", "label": f"{h}p (2K QHD)", "height": h})
        elif h >= 1080:
            matched_video_qualities.append({"id": f"{h}p", "label": f"{h}p (Full HD)", "height": h})
        elif h >= 720:
            matched_video_qualities.append({"id": f"{h}p", "label": f"{h}p (HD)", "height": h})
        elif h >= 480:
            matched_video_qualities.append({"id": f"{h}p", "label": f"{h}p (SD)", "height": h})
        elif h >= 360:
            matched_video_qualities.append({"id": f"{h}p", "label": f"{h}p", "height": h})
        else:
            matched_video_qualities.append({"id": f"{h}p", "label": f"{h}p (Low)", "height": h})

    # Pick best thumbnail: prefer square artwork if available on YouTube Music
    thumbnails = info.get("thumbnails", [])
    thumbnail_url = info.get("thumbnail", "")
    if thumbnails:
        if is_music:
            square_thumbs = [t for t in thumbnails if t.get("width") and t.get("height") and t.get("width") == t.get("height")]
            if square_thumbs:
                best_thumb = max(square_thumbs, key=lambda x: x.get("width") or 0)
                thumbnail_url = best_thumb.get("url") or thumbnail_url
            else:
                best_thumb = max(thumbnails, key=lambda x: x.get("width") or 0)
                thumbnail_url = best_thumb.get("url") or thumbnail_url
        else:
            best_thumb = max(thumbnails, key=lambda x: x.get("width") or 0)
            thumbnail_url = best_thumb.get("url") or thumbnail_url

    # Standard MP3 audio qualities
    audio_qualities = [
        {"id": "320", "label": "320 kbps (Ultra High)", "bitrate": 320},
        {"id": "256", "label": "256 kbps (High Quality)", "bitrate": 256},
        {"id": "192", "label": "192 kbps (Standard)", "bitrate": 192},
        {"id": "128", "label": "128 kbps (Compact)", "bitrate": 128},
    ]

    # Clean artist & channel name for YouTube Music / Videos
    artist = info.get("artist") or info.get("creator") or info.get("uploader") or info.get("channel") or "Unknown Artist"
    album = info.get("album") or info.get("playlist_title") or ("YouTube Music" if is_music else "YouTube")

    return {
        "id": info.get("id"),
        "title": info.get("title") or "YouTube Media",
        "channel": artist,
        "artist": artist,
        "album": album,
        "is_music": is_music,
        "duration": info.get("duration", 0),
        "duration_formatted": format_duration(info.get("duration")),
        "view_count": info.get("view_count", 0),
        "thumbnail": thumbnail_url,
        "video_qualities": matched_video_qualities,
        "audio_qualities": audio_qualities,
        "webpage_url": info.get("webpage_url") or url,
    }


def extract_lyrics_from_vtt(vtt_path: str) -> str:
    """Extract and clean plain text lyrics from a WebVTT file"""
    if not os.path.exists(vtt_path):
        return ""
    try:
        with open(vtt_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        lyrics: List[str] = []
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
    except Exception as e:
        logger.warning(f"Failed to parse lyrics VTT: {e}")
        return ""


def clean_temp_files(base_path_without_ext: str, keep_files: Optional[List[str]] = None):
    """Clean up partial, subtitle, or temp files related to this base path, excluding keep_files"""
    keep_set = set(os.path.abspath(f) for f in (keep_files or []) if f)
    patterns = [
        f"{base_path_without_ext}*.part",
        f"{base_path_without_ext}*.ytdl",
        f"{base_path_without_ext}*.temp",
    ]
    for pattern in patterns:
        for f in glob.glob(pattern):
            abs_f = os.path.abspath(f)
            if abs_f not in keep_set:
                try:
                    if os.path.exists(f):
                        os.remove(f)
                except Exception as e:
                    logger.warning(f"Could not remove temp file {f}: {e}")


def execute_download(
    url: str,
    output_dir: str,
    job_id: str,
    media_format: str = "mp4",
    quality: str = "1080p",
    download_subtitles: bool = True,
    subtitle_lang: str = "en",
    download_lyrics: bool = True,
    progress_callback=None,
    include_captions: Optional[bool] = None
) -> Dict[str, Any]:
    import yt_dlp
    """
    Executes yt-dlp download with strict validation, real-time progress, and postprocessing.
    Returns metadata dictionary including verified paths to media, subtitles, and lyrics.
    Throws Exception on failure.
    """
    if include_captions is not None:
        download_subtitles = bool(include_captions)

    os.makedirs(output_dir, exist_ok=True)
    ffmpeg_path = get_ffmpeg_path()
    
    # Safe output template using job_id to prevent collision
    file_prefix = f"{job_id}_%(title).100B"
    out_tmpl = os.path.join(output_dir, f"{file_prefix}.%(ext)s")
    base_check_prefix = os.path.join(output_dir, job_id)

    def ytdl_progress_hook(d):
        if not progress_callback:
            return
        status = d.get('status')
        if status == 'downloading':
            total = d.get('total_bytes') or d.get('total_bytes_estimate') or 0
            downloaded = d.get('downloaded_bytes', 0)
            speed = d.get('speed') or 0
            eta = d.get('eta') or 0
            pct = 0.0
            if total > 0:
                pct = round((downloaded / total) * 100, 1)

            speed_str = f"{format_bytes(speed)}/s" if speed else "Calculating..."
            eta_str = f"{eta}s" if eta else "--"

            progress_callback({
                "stage": "downloading",
                "stage_message": f"Downloading stream ({quality})...",
                "progress": min(pct, 95.0),  # Reserve 95-100% for postprocessing/verification
                "downloaded_bytes": downloaded,
                "total_bytes": total,
                "speed": speed_str,
                "eta": eta_str
            })
        elif status == 'finished':
            progress_callback({
                "stage": "converting",
                "stage_message": "Merging and converting media with FFmpeg...",
                "progress": 95.0,
                "speed": "--",
                "eta": "--"
            })

    ydl_opts: Dict[str, Any] = {
        'outtmpl': out_tmpl,
        'progress_hooks': [ytdl_progress_hook],
        'quiet': True,
        'no_warnings': True,
        'noplaylist': True,
    }

    if ffmpeg_path:
        ydl_opts['ffmpeg_location'] = ffmpeg_path

    if media_format == "mp3":
        # Extract audio at chosen bitrate
        bitrate = quality.replace("kbps", "").strip() if quality else "320"
        if not bitrate.isdigit():
            bitrate = "320"

        ydl_opts['format'] = 'bestaudio/best'
        ydl_opts['postprocessors'] = [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': bitrate,
        }]

        if download_lyrics:
            ydl_opts['writesubtitles'] = True
            ydl_opts['subtitleslangs'] = ['en', 'orig', 'all']

    else:
        # MP4 video
        # Parse height from quality string (e.g., '1080p' -> 1080)
        height = None
        match = re.search(r'(\d+)', quality)
        if match:
            height = int(match.group(1))

        if height:
            ydl_opts['format'] = f'bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/bestvideo[height<={height}]+bestaudio/best[height<={height}]/best'
        else:
            ydl_opts['format'] = 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best'

        ydl_opts['merge_output_format'] = 'mp4'
        ydl_opts['postprocessors'] = []

        if download_subtitles:
            ydl_opts['writesubtitles'] = True
            ydl_opts['writeautomaticsub'] = True
            ydl_opts['writeautomaticsubtitles'] = True
            ydl_opts['embedsubtitles'] = True
            if subtitle_lang == "all":
                ydl_opts['subtitleslangs'] = ['all']
            else:
                ydl_opts['subtitleslangs'] = [
                    subtitle_lang,
                    f"{subtitle_lang}-orig",
                    f"{subtitle_lang}-auto",
                    f"{subtitle_lang}-US",
                    f"{subtitle_lang}-GB",
                    f"{subtitle_lang}-CA",
                    f"{subtitle_lang}-AU",
                    f"{subtitle_lang}-ES",
                    f"{subtitle_lang}-419",
                    f"{subtitle_lang}-FR",
                    f"{subtitle_lang}-DE",
                    f"{subtitle_lang}-IN",
                ]
            ydl_opts['subtitlesformat'] = 'srt'
            ydl_opts['ignoreerrors'] = True
            ydl_opts['postprocessors'].append({
                'key': 'FFmpegSubtitlesConvertor',
                'format': 'srt',
            })
            ydl_opts['postprocessors'].append({
                'key': 'FFmpegEmbedSubtitle',
                'already_have_subtitle': False,
            })

    # Execute yt-dlp
    info = None
    target_url = url
    is_music = "music.youtube.com" in url.lower()
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(target_url, download=True)
            if not info:
                raise RuntimeError("yt-dlp returned empty info object after download.")
    except Exception as exc:
        if is_music:
            fallback_url = normalize_youtube_url(url)
            if fallback_url != target_url:
                try:
                    logger.info(f"Retrying download with normalized URL: {fallback_url}")
                    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                        info = ydl.extract_info(fallback_url, download=True)
                except Exception as exc2:
                    clean_temp_files(base_check_prefix)
                    classified = classify_download_error(exc2)
                    raise RuntimeError(f"{classified['title']}: {classified['message']}")
            else:
                clean_temp_files(base_check_prefix)
                classified = classify_download_error(exc)
                raise RuntimeError(f"{classified['title']}: {classified['message']}")
        else:
            clean_temp_files(base_check_prefix)
            classified = classify_download_error(exc)
            raise RuntimeError(f"{classified['title']}: {classified['message']}")

    # ── Post-Processing & Strict Verification ──
    # Locate the created target file
    expected_ext = "mp3" if media_format == "mp3" else "mp4"
    matching_files = glob.glob(os.path.join(output_dir, f"{job_id}*.{expected_ext}"))
    
    if not matching_files:
        clean_temp_files(base_check_prefix)
        raise RuntimeError(f"Target {expected_ext.upper()} file was not generated by downloader.")

    final_file = matching_files[0]

    # Verify file existence and non-zero size
    if not os.path.exists(final_file):
        clean_temp_files(base_check_prefix)
        raise RuntimeError("Verification failed: Target file does not exist on disk.")

    file_size = os.path.getsize(final_file)
    if file_size < 1024:
        clean_temp_files(base_check_prefix)
        try:
            os.remove(final_file)
        except Exception:
            pass
        raise RuntimeError(f"Verification failed: Output file is empty or corrupted ({file_size} bytes).")

    raw_basename = os.path.basename(final_file)
    if raw_basename.startswith(f"{job_id}_"):
        clean_filename = raw_basename[len(job_id) + 1:]
    else:
        clean_filename = raw_basename

    has_subtitles = False
    subtitle_file_path = None
    has_lyrics = False
    lyrics_file_path = None

    # ── Handle Subtitles for MP4 ──
    if media_format == "mp4" and download_subtitles:
        safe_base = os.path.splitext(clean_filename)[0]
        # Match the base filename of final_file exactly so VLC automatically loads it
        dest_srt = os.path.splitext(final_file)[0] + ".srt"

        # 1. Search for any subtitle files generated during download
        found_subs = glob.glob(f"{base_check_prefix}*.srt") + glob.glob(f"{base_check_prefix}*.vtt")
        for sub_candidate in found_subs:
            if not os.path.exists(dest_srt) or os.path.getsize(dest_srt) < 20:
                if sub_candidate.endswith(".srt") and os.path.abspath(sub_candidate) != os.path.abspath(dest_srt):
                    try:
                        shutil.copy2(sub_candidate, dest_srt)
                    except Exception as e:
                        logger.warning(f"Could not copy downloaded subtitle: {e}")
                elif sub_candidate.endswith(".vtt"):
                    convert_vtt_to_srt(sub_candidate, dest_srt)

        # 2. Check if final_file already has a mov_text subtitle stream embedded
        has_embedded = check_has_mov_text_subtitle(final_file)

        # 3. If NOT embedded in MP4, but we have a valid dest_srt sidecar, embed it with FFmpeg
        if not has_embedded and os.path.exists(dest_srt) and os.path.getsize(dest_srt) > 20:
            logger.info("Subtitle not yet embedded in MP4 container. Embedding with FFmpeg...")
            if embed_subtitles_into_mp4(final_file, dest_srt, subtitle_lang):
                has_embedded = True

        # 4. If embedded in MP4, but dest_srt sidecar is missing/small, extract a pristine sidecar .srt
        if has_embedded and (not os.path.exists(dest_srt) or os.path.getsize(dest_srt) < 20) and ffmpeg_path:
            try:
                cmd = [
                    ffmpeg_path, "-y", "-i", final_file,
                    "-map", "0:s:0", "-c:s", "srt", dest_srt
                ]
                proc = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15, **SUBPROCESS_FLAGS)
                if proc.returncode == 0 and os.path.exists(dest_srt) and os.path.getsize(dest_srt) > 20:
                    logger.info(f"Extracted sidecar .srt from embedded MP4: {dest_srt}")
            except Exception as e:
                logger.warning(f"FFmpeg subtitle extraction warning: {e}")

        if has_embedded or (os.path.exists(dest_srt) and os.path.getsize(dest_srt) > 20):
            has_subtitles = True
            subtitle_file_path = dest_srt if (os.path.exists(dest_srt) and os.path.getsize(dest_srt) > 20) else None

    # ── Handle Lyrics & ID3 for MP3 ──
    if media_format == "mp3":
        if progress_callback:
            progress_callback({
                "stage": "converting",
                "stage_message": "Embedding ID3 metadata & cover artwork...",
                "progress": 97.0,
                "speed": "--",
                "eta": "--"
            })
        try:
            safe_base = os.path.splitext(clean_filename)[0]
            lyrics_file_path = _embed_mp3_metadata(
                final_file, info, download_lyrics, base_check_prefix,
                output_dir, job_id, safe_base
            )
            if lyrics_file_path and os.path.exists(lyrics_file_path) and os.path.getsize(lyrics_file_path) > 10:
                has_lyrics = True
        except Exception as e:
            logger.warning(f"Metadata/lyrics embedding had non-fatal warning: {e}")

    # Clean up intermediate unmerged files, keeping final media and lyrics/subs
    clean_temp_files(base_check_prefix, keep_files=[final_file, subtitle_file_path, lyrics_file_path])
    for scrap in glob.glob(f"{base_check_prefix}*.vtt"):
        if scrap not in [final_file, subtitle_file_path, lyrics_file_path]:
            try:
                os.remove(scrap)
            except Exception:
                pass

    if progress_callback:
        progress_callback({
            "stage": "ready",
            "stage_message": "Download verified and ready!",
            "progress": 100.0,
            "speed": "--",
            "eta": "0s"
        })

    # Build non-blocking notice if user asked for subs/lyrics but none were available
    notice = None
    if media_format == "mp4" and download_subtitles and not has_subtitles:
        notice = "Downloaded successfully (no captions/subtitles available for this video)"
    elif media_format == "mp3" and download_lyrics and not has_lyrics:
        notice = "Downloaded successfully (no lyrics available for this track)"

    sub_filename = None
    if subtitle_file_path:
        raw_sub = os.path.basename(subtitle_file_path)
        sub_filename = raw_sub[len(job_id)+1:] if raw_sub.startswith(f"{job_id}_") else raw_sub

    lyr_filename = None
    if lyrics_file_path:
        raw_lyr = os.path.basename(lyrics_file_path)
        lyr_filename = raw_lyr[len(job_id)+1:] if raw_lyr.startswith(f"{job_id}_") else raw_lyr

    return {
        "final_file": final_file,
        "clean_filename": clean_filename,
        "file_size": file_size,
        "has_subtitles": has_subtitles,
        "subtitle_file": subtitle_file_path,
        "subtitle_filename": sub_filename,
        "has_lyrics": has_lyrics,
        "lyrics_file": lyrics_file_path,
        "lyrics_filename": lyr_filename,
        "captions_status": "embedded" if has_subtitles else ("unavailable" if download_subtitles else "skipped"),
        "lyrics_status": "embedded" if has_lyrics else ("unavailable" if download_lyrics else "skipped"),
        "notice": notice
    }


def _embed_mp3_metadata(
    mp3_path: str,
    info: Dict[str, Any],
    download_lyrics: bool,
    base_check_prefix: str,
    output_dir: str,
    job_id: str,
    clean_title: str
) -> Optional[str]:
    """Embed ID3 tags, square cropped cover art, and lyrics into MP3 file"""
    import io
    import requests
    from PIL import Image
    from mutagen.id3 import (
        ID3, ID3NoHeaderError,
        TIT2, TPE1, TALB, TCON, TPUB,
        TRCK, TLEN, TYER, TDRC,
        COMM, WOAR, APIC, USLT
    )

    title = info.get("title", "")
    artist = info.get("artist") or info.get("creator") or info.get("uploader") or info.get("channel") or ""
    album = info.get("album") or info.get("playlist_title") or "YouTube Music"
    genre = info.get("genre", "Music")
    description = info.get("description", "")
    upload_date = info.get("upload_date", "")
    duration = str(int(info.get("duration", 0)) * 1000)
    webpage_url = info.get("webpage_url", "")
    publisher = artist or info.get("uploader", "")
    year = upload_date[:4] if upload_date else ""

    # Thumbnail processing
    jpeg_data = None
    thumbnails = info.get("thumbnails", [])
    thumbnail_url = None
    if thumbnails:
        square_thumbs = [t for t in thumbnails if t.get("width") and t.get("height") and t.get("width") == t.get("height")]
        if square_thumbs:
            best_thumb = max(square_thumbs, key=lambda x: x.get("width") or 0)
        else:
            best_thumb = max(thumbnails, key=lambda x: x.get("width") or 0)
        thumbnail_url = best_thumb.get("url")
    if not thumbnail_url:
        thumbnail_url = info.get("thumbnail")

    if thumbnail_url:
        try:
            resp = requests.get(thumbnail_url, timeout=10)
            if resp.status_code == 200:
                img = Image.open(io.BytesIO(resp.content)).convert("RGB")
                width, height = img.size
                min_dim = min(width, height)
                left = (width - min_dim) // 2
                top = (height - min_dim) // 2
                right = left + min_dim
                bottom = top + min_dim
                img_cropped = img.crop((left, top, right, bottom))
                jpeg_io = io.BytesIO()
                img_cropped.save(jpeg_io, format="JPEG", quality=95)
                jpeg_data = jpeg_io.getvalue()
        except Exception as e:
            logger.warning(f"Could not fetch or crop thumbnail: {e}")

    # Lyrics extraction & file generation
    lyrics_text = ""
    synced_lyrics = ""
    lyrics_file_path = None

    if download_lyrics:
        video_id = info.get("id") or ""
        # 1. Try lyrics service (ytmusicapi + LrcLib)
        try:
            lyrics_res = fetch_track_lyrics(video_id, title, artist)
            if lyrics_res:
                lyrics_text = (lyrics_res.get("plain") or "").strip()
                synced_lyrics = (lyrics_res.get("synced") or "").strip()
        except Exception as e:
            logger.warning(f"Lyrics lookup error: {e}")

        # 2. Fallback to downloaded VTT subtitles if API didn't find lyrics
        if not lyrics_text:
            vtt_files = glob.glob(f"{base_check_prefix}*.vtt") + glob.glob(f"{base_check_prefix}*.srt")
            for vtt_f in vtt_files:
                if not lyrics_text:
                    lyrics_text = extract_lyrics_from_vtt(vtt_f)

        # 3. If lyrics found, save standalone .lrc or .txt file
        if lyrics_text or synced_lyrics:
            safe_name = re.sub(r'[\\/*?:"<>|]', "", clean_title)[:60]
            if synced_lyrics:
                lyrics_file_path = os.path.join(output_dir, f"{job_id}_{safe_name}.lrc")
                try:
                    with open(lyrics_file_path, "w", encoding="utf-8") as lf:
                        lf.write(synced_lyrics)
                except Exception as e:
                    logger.warning(f"Could not write .lrc file: {e}")
            elif lyrics_text:
                lyrics_file_path = os.path.join(output_dir, f"{job_id}_{safe_name}.txt")
                try:
                    with open(lyrics_file_path, "w", encoding="utf-8") as lf:
                        lf.write(lyrics_text)
                except Exception as e:
                    logger.warning(f"Could not write .txt file: {e}")

    # ID3 embedding
    try:
        try:
            audio = ID3(mp3_path)
        except ID3NoHeaderError:
            audio = ID3()

        audio.delete()
        if title:
            audio.add(TIT2(encoding=3, text=title))
        if artist:
            audio.add(TPE1(encoding=3, text=artist))
        if album:
            audio.add(TALB(encoding=3, text=album))
        if genre:
            audio.add(TCON(encoding=3, text=genre))
        if publisher:
            audio.add(TPUB(encoding=3, text=publisher))
        if duration:
            audio.add(TLEN(encoding=3, text=duration))
        if year:
            audio.add(TYER(encoding=3, text=year))
            audio.add(TDRC(encoding=3, text=year))
        if description:
            audio.add(COMM(encoding=3, lang='eng', desc='Description', text=description[:1000]))
        if webpage_url:
            audio.add(WOAR(webpage_url))
        if lyrics_text:
            audio.add(USLT(encoding=3, lang='eng', desc='Lyrics', text=lyrics_text))
        if jpeg_data:
            audio.add(APIC(encoding=3, mime='image/jpeg', type=3, desc='Cover', data=jpeg_data))

        audio.save(mp3_path, v2_version=3)
    except Exception as e:
        logger.warning(f"ID3 save error: {e}")

    return lyrics_file_path
