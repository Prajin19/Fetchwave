import yt_dlp
import os
import sys


def _get_ffmpeg_path() -> str:
    """
    Returns the directory that contains ffmpeg.exe.
    - When running as a PyInstaller bundle: uses the temp extraction folder (_MEIPASS)
    - When running as a plain .py script: uses the folder this file lives in
    """
    if hasattr(sys, '_MEIPASS'):
        return sys._MEIPASS
    return os.path.dirname(os.path.abspath(__file__))


DOWNLOAD_PATH = os.path.join(os.path.expanduser("~"), "Downloads")


def download_youtube_mp4(url, progress_callback=None, download_lyrics=True):
    os.makedirs(DOWNLOAD_PATH, exist_ok=True)

    ydl_opts = {
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best',
        'merge_output_format': 'mp4',
        'outtmpl': os.path.join(DOWNLOAD_PATH, '%(title)s.%(ext)s'),
        'ffmpeg_location': _get_ffmpeg_path(),   # ← bundled or local ffmpeg
        'quiet': False,
        'no_warnings': True,
        'postprocessors': [],
        'progress_hooks': [
            lambda d: progress_callback(
                (d['downloaded_bytes'] / d['total_bytes']) * 100
            )
            if progress_callback
            and d['status'] == 'downloading'
            and d.get('total_bytes')
            else None
        ],
    }

    if download_lyrics:
        ydl_opts['writesubtitles'] = True
        ydl_opts['writeautomaticsubtitles'] = True
        ydl_opts['subtitleslangs'] = ['en', 'orig', 'all']
        ydl_opts['postprocessors'].append({
            'key': 'FFmpegEmbedSubtitle',
        })

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])