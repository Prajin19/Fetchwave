import yt_dlp
import sys
import os

# 🔹 Download location
DOWNLOAD_PATH = r"C:\Users\admin\Downloads"

def download_youtube_mp4(url):
    try:
        os.makedirs(DOWNLOAD_PATH, exist_ok=True)

        ydl_opts = {
            # 🎥 Best video + best audio
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/bestvideo+bestaudio/best',

            # 📦 Force MP4 container
            'merge_output_format': 'mp4',

            # 📁 Save location
            'outtmpl': os.path.join(DOWNLOAD_PATH, '%(title)s.%(ext)s'),

            # 📝 Subtitles
            'writesubtitles': True,
            'writeautomaticsub': True,
            'subtitleslangs': ['en'],   # change to ['all'] for all languages
            'embedsubtitles': True,     # embed inside mp4

            # 🧹 Clean filename
            'restrictfilenames': False,

            # Console output
            'quiet': False,
            'no_warnings': True,
        }

        print(f"\nDownloading MP4 video...")
        print(f"Saving to: {DOWNLOAD_PATH}\n")

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        print("\n✅ Download complete!")

    except Exception as e:
        print("\n❌ Error:", str(e))
        print("Check:")
        print("- URL is valid")
        print("- yt-dlp updated: pip install yt-dlp --upgrade")
        print("- FFmpeg installed & added to PATH")


if __name__ == "__main__":
    if len(sys.argv) >= 2:
        url = sys.argv[1]
    else:
        url = input("Enter YouTube URL: ").strip()

    download_youtube_mp4(url)
