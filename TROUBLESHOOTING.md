# Fetchwave EXE Troubleshooting Guide

## ✅ If Download Works:
- Great! The exe is working correctly
- Files will be saved to `C:\Users\[YourUsername]\Downloads`
- You can distribute `dist/Fetchwave.exe` to others

---

## ❌ If Download Fails:

### Error: "FFmpeg Not Found"
**Solution:**
1. Download FFmpeg: https://ffmpeg.org/download.html
2. Install and add to PATH
3. Verify: Open Command Prompt and type `ffmpeg -version`
4. Restart Fetchwave.exe

**Alternative - Easy Install (Windows):**
```bash
choco install ffmpeg -y
```
Or use: https://www.gyan.dev/ffmpeg/builds/

---

### Error: "Invalid URL"
- Make sure you copy the FULL YouTube link
- Correct: `https://youtube.com/watch?v=XXXXXXXXXXX`
- Wrong: Just `youtube.com` or shortened links

---

### Error: "No Internet Connection"
- Check your internet connection
- Try accessing YouTube in your browser first
- Check if YouTube is blocked by firewall
- Disable VPN temporarily if using one

---

### Error: "yt-dlp Outdated"
YouTube changes their system frequently. Update yt-dlp:
```bash
pip install yt-dlp --upgrade
```

Then rebuild the exe:
```bash
.\install.bat
```

---

### Error: "Private Video" or "Age Restricted"
- These videos cannot be downloaded
- They require special authentication
- Try downloading a public video instead

---

### Error: "Video Unavailable" or "404"
- The video might have been deleted
- The video might be private or restricted
- Try a different video

---

### Error: Disk Full
- Not enough space on your drive
- Delete old files or move to another drive
- Try downloading to a different location

---

### Error: Download Starts but Stops Mid-way
**Causes:**
- Internet connection dropped
- YouTube blocked the download
- Not enough disk space
- yt-dlp outdated

**Solutions:**
1. Check your internet connection
2. Try a different video
3. Free up disk space
4. Update yt-dlp: `pip install yt-dlp --upgrade`

---

## 🔧 Advanced Troubleshooting:

### Run from Python (for debugging):
```bash
python Fetchwave.py
```

This will show detailed error messages in the console.

### Check if all dependencies installed:
```bash
pip list
```

Should show:
- customtkinter
- yt-dlp
- mutagen
- Pillow
- requests

### Reinstall dependencies:
```bash
pip install -r requirements.txt --upgrade
```

### Rebuild the executable:
```bash
.\install.bat
```

---

## 📋 Common Issues Summary:

| Issue | Cause | Fix |
|-------|-------|-----|
| FFmpeg Not Found | FFmpeg not installed | Install FFmpeg and add to PATH |
| yt-dlp Outdated | Old yt-dlp version | `pip install yt-dlp --upgrade` |
| No Internet | Connection issue | Check internet, try again |
| Invalid URL | Wrong URL format | Copy full YouTube link |
| Private Video | Video is private | Try public video |
| Disk Full | No space | Free up disk space |
| Download stops | Network issue | Check connection, try again |

---

## 🎬 For Content Creators:

If distributing to others, include this information:

**System Requirements:**
- Windows 10 or higher
- 500 MB free disk space
- Internet connection
- FFmpeg installed (for MP3 conversion)

**Quick Start for Users:**
1. Download `Fetchwave.exe`
2. Double-click to run
3. Paste YouTube URL
4. Click Download
5. Files saved to Downloads folder

---

## 📞 Still Having Issues?

1. **Check the README.md** - Full installation guide
2. **Try running from Python** - `python Fetchwave.py` shows detailed errors
3. **Rebuild the exe** - Run `.\install.bat` again
4. **Check FFmpeg** - Verify with `ffmpeg -version`
5. **Update everything** - Run `pip install -r requirements.txt --upgrade`

---

**Last Resort:**
If the exe still doesn't work:
1. Install Python 3.8+
2. Run `python Fetchwave.py` directly
3. This bypasses the exe packaging

The Python script version works more reliably for troubleshooting.
