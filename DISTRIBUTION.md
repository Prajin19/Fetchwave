# Fetchwave Distribution Guide

This guide explains how to build and distribute Fetchwave to other users.

## Quick Summary

| Method | File | Users Need | Setup Complexity | Best For |
|--------|------|-----------|------------------|----------|
| **Portable EXE** | `Fetchwave.exe` | Nothing | None | Quick sharing, USB drives |
| **MSI Installer** | `Fetchwave.msi` | Windows | Low | Corporate/enterprise |
| **NSIS Installer** | `FetchwaveSetup.exe` | Windows | Low | Home users |
| **Python Source** | All `.py` files | Python 3.8+ | High | Developers |

---

## Step 1: Build the Executable

Always do this first:

```bash
install.bat
```

This creates `dist/Fetchwave.exe` with all dependencies bundled.

---

## Option A: Simple Portable EXE (Recommended for Most Users)

**What it is:** Single .exe file - no installation needed

**Pros:**
- ✅ Simplest to share (just 1 file)
- ✅ Works on any Windows machine
- ✅ No installation wizard
- ✅ Can run from USB drive
- ✅ No registry changes
- ✅ Easy to uninstall (delete the file)

**Cons:**
- ❌ No Start Menu shortcut
- ❌ No desktop shortcut (manual creation needed)
- ❌ No uninstaller

**Distribution:**
```bash
# After running install.bat
dist/Fetchwave.exe  → Share this file directly
```

**User Instructions:**
1. Download `Fetchwave.exe`
2. Double-click to run
3. Done!

---

## Option B: WiX MSI Installer (Professional)

**What it is:** Professional Windows Installer package (`.msi`)

**Requirements:**
- WiX Toolset installed: [wixtoolset.org](https://wixtoolset.org/releases/)

**Build Steps:**
```bash
install.bat        # Step 1: Build executable
build_msi.bat      # Step 2: Create MSI
```

**Output:** `dist/Fetchwave.msi` (~50-100 MB)

**Pros:**
- ✅ Professional installer with wizard
- ✅ Creates Start Menu folder
- ✅ Creates desktop shortcut
- ✅ Proper uninstaller (Add/Remove Programs)
- ✅ Registry integration
- ✅ Installation path customizable by user
- ✅ Widely used in corporate environments

**Cons:**
- ❌ Requires WiX Toolset installation
- ❌ Larger file size
- ❌ Slower than portable EXE

**Distribution:**
```bash
# After building MSI
dist/Fetchwave.msi   → Share this file
```

**User Instructions:**
1. Download and run `Fetchwave.msi`
2. Follow the installer wizard
3. App appears in Start Menu
4. To uninstall: Settings → Apps & Features → Fetchwave

---

## Option C: NSIS Installer (Simple Alternative)

**What it is:** Lightweight Windows installer (`.exe`)

**Requirements:**
- NSIS installed: [nsis.sourceforge.io](https://nsis.sourceforge.io/Download)

**Build Steps:**
```bash
install.bat          # Step 1: Build executable
build_msi_nsis.bat   # Step 2: Create NSIS installer
```

**Output:** `dist/FetchwaveSetup.exe` (~50-100 MB)

**Pros:**
- ✅ Simple lightweight installer
- ✅ Creates Start Menu folder
- ✅ Creates desktop shortcut
- ✅ Includes uninstaller
- ✅ Smaller than MSI
- ✅ Good for home users

**Cons:**
- ❌ Requires NSIS installation
- ❌ Less professional than MSI
- ❌ Fewer customization options

**Distribution:**
```bash
# After building NSIS
dist/FetchwaveSetup.exe   → Share this file
```

**User Instructions:**
1. Download and run `FetchwaveSetup.exe`
2. Click "Next" through wizard
3. App appears in Start Menu
4. To uninstall: Control Panel → Programs → Fetchwave

---

## Option D: Share Python Source Code

**What it is:** Complete project folder for developers

**Build Steps:**
None needed - just share the folder

**Pros:**
- ✅ Full source code transparency
- ✅ Users can modify and rebuild
- ✅ Smallest total size (before building EXE)

**Cons:**
- ❌ Users need Python 3.8+ installed
- ❌ Users need to run `install.bat`
- ❌ More complex for non-developers
- ❌ FFmpeg must be installed separately

**Distribution:**
```
Fetchwave/
├── Fetchwave.py
├── mp3.py
├── mp4.py
├── mp4cc.py
├── requirements.txt
├── install.bat
├── README.md
└── ... (other files)
```

**User Instructions:**
1. Download the entire folder
2. Run `install.bat`
3. Follow prompts
4. Run `run.bat` to launch

---

## Choosing the Right Option

### For Family/Friends:
→ **Use Portable EXE** (`Fetchwave.exe`)
- Simplest, just send the file
- No setup needed

### For Small Group/Company:
→ **Use MSI or NSIS** (`.msi` or `.exe`)
- More professional appearance
- Proper installation/uninstall
- Creates shortcuts automatically

### For Developers/Contributors:
→ **Use Python Source**
- Share the entire project
- Include `README.md` with setup instructions
- Let them customize and rebuild

### For Distribution Website:
→ **Offer All Options:**
```
Downloads:
- Fetchwave.exe (Portable - easiest)
- Fetchwave.msi (Installer - professional)
- FetchwaveSetup.exe (Alternative installer)
- Source Code (GitHub)
```

---

## File Sharing Tips

### USB Drive Distribution:
```
Fetchwave-USB/
├── Fetchwave.exe              # Easy portable version
├── FetchwaveSetup.exe         # Alternative installer
├── README.txt               # Quick start guide
└── ffmpeg-setup-guide.txt   # FFmpeg instructions
```

### GitHub Release:
Create a release with all three:
1. `Fetchwave.exe` (portable)
2. `Fetchwave.msi` (professional installer)
3. `FetchwaveSetup.exe` (alternative)
4. Source code (zip/tar)

### Website Download:
```html
<a href="Fetchwave.exe">Download Portable (Recommended)</a>
<a href="Fetchwave.msi">Download Installer (Professional)</a>
<a href="FetchwaveSetup.exe">Download Setup (Alternative)</a>
```

---

## Important: FFmpeg Requirement

All installations need FFmpeg for MP3 conversion. Users should install it:

**Windows:**
1. Download from [ffmpeg.org](https://ffmpeg.org/download.html)
2. Or use: [gyan.dev/ffmpeg/builds/](https://www.gyan.dev/ffmpeg/builds/)
3. Add to PATH

**macOS:**
```bash
brew install ffmpeg
```

**Linux:**
```bash
sudo apt install ffmpeg
```

You may want to include FFmpeg installation instructions with your distribution.

---

## Troubleshooting Distribution Issues

### "File is not digitally signed"
- This is normal for unsigned executables
- Users can click "More info" → "Run anyway" in Windows SmartScreen

### "yt-dlp is outdated" error
- Include note to users: `pip install yt-dlp --upgrade`
- Or rebuild the EXE with latest yt-dlp

### MSI Installation Fails
- Ensure user has administrator privileges
- Try NSIS alternative instead
- Check that `dist/Fetchwave.exe` exists before building MSI

### NSIS Installation Fails
- Ensure NSIS is properly installed
- Try WiX MSI instead
- Use portable EXE as fallback

---

## Summary Checklist

**To distribute to others:**

- [ ] Run `install.bat` to create executable
- [ ] Choose distribution method:
  - [ ] Portable EXE: Just share `dist/Fetchwave.exe`
  - [ ] MSI: Run `build_msi.bat`, share `dist/Fetchwave.msi`
  - [ ] NSIS: Run `build_msi_nsis.bat`, share `dist/FetchwaveSetup.exe`
- [ ] Include FFmpeg setup instructions
- [ ] Test on a clean Windows installation if possible
- [ ] Include README with installation steps

---

**Questions?** Check [README.md](README.md) or troubleshooting section above.
