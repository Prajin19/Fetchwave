import sys
import os
import mp3
from mutagen.id3 import ID3

def test_download_and_lyrics():
    url = "https://www.youtube.com/watch?v=yKNxeF4KMsY"
    
    def progress(p):
        print(f"Progress: {p:.1f}%", end="\r")
        
    print("Testing MP3 Download with Lyrics...")
    mp3.download_youtube_full(url, progress_callback=progress, download_lyrics=True)
    
    # Check Downloads folder
    dl_dir = os.path.join(os.path.expanduser("~"), "Downloads")
    dl_files = [f for f in os.listdir(dl_dir) if "Coldplay" in f and f.endswith(".mp3")]
    
    if dl_files:
        filepath = os.path.join(dl_dir, dl_files[0])
        print(f"Found downloaded file: {filepath}")
        
        audio = ID3(filepath)
        uslt_frames = audio.getall("USLT")
        if uslt_frames:
            text = uslt_frames[0].text
            print("LYRICS FOUND! First 100 characters:")
            print(text[:100] + "...")
        else:
            print("NO LYRICS IN ID3!")
            
        print("Checking if VTT was cleaned up...")
        vtt_files = [f for f in os.listdir(dl_dir) if "Coldplay" in f and f.endswith(".vtt")]
        if not vtt_files:
            print("Clean up successful! No VTT remains.")
        else:
            print(f"WARNING! VTT file remained: {vtt_files[0]}")
    else:
        print("Download did not produce the expected MP3 file.")

if __name__ == "__main__":
    test_download_and_lyrics()
