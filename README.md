<div align="center">

<img src="assets/banner.svg" alt="Fetchwave — high-fidelity video & audio downloader" width="100%"/>

<a href="https://prajin19.github.io/Fetchwave/">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=20&duration=2800&pause=900&color=E50914&center=true&vCenter=true&width=640&lines=Paste+a+link.+Pick+a+format.+Done.;4K+MP4+with+embedded+subtitles;320+kbps+MP3+with+lyrics+%2B+album+art;Live+progress%2C+speed+and+ETA;Zero+false+%22Download+finished%22+banners" alt="Typing animation"/>
</a>

<br/>

<a href="https://prajin19.github.io/Fetchwave/"><img src="https://img.shields.io/badge/▶_Try_the_live_demo-e50914?style=for-the-badge&logoColor=white" alt="Try the live demo"/></a>

<br/><br/>

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.x-000000?style=flat-square&logo=flask&logoColor=white)
![yt-dlp](https://img.shields.io/badge/yt--dlp-engine-e50914?style=flat-square)
![FFmpeg](https://img.shields.io/badge/FFmpeg-processing-007808?style=flat-square&logo=ffmpeg&logoColor=white)
![Vanilla JS](https://img.shields.io/badge/Vanilla_JS-no_framework-F7DF1E?style=flat-square&logo=javascript&logoColor=black)
![PWA](https://img.shields.io/badge/PWA-installable-5A0FC8?style=flat-square&logo=pwa&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-10b981?style=flat-square)

</div>

---

## ✨ What is Fetchwave?

**Fetchwave** is a self-hosted web app that turns a YouTube link into a clean, verified media file: a high-resolution **MP4** with embedded subtitles, or a high-bitrate **MP3** with lyrics, ID3 tags and square album art. It wraps `yt-dlp` and `FFmpeg` in a glassmorphic dark interface with real-time progress, and refuses to say "done" until the file is really on disk.

<div align="center">
  <a href="https://prajin19.github.io/Fetchwave/"><img src="assets/demo-screenshot.jpg" alt="Fetchwave interface downloading an MP3" width="720"/></a>
  <br/><sub><i>The real interface, running in the browser demo</i></sub>
</div>

## 🎭 Live demo

> **[prajin19.github.io/Fetchwave](https://prajin19.github.io/Fetchwave/)**

The demo is the **actual front end** of this repo, built from `templates/` and `static/` on every push. Its Flask backend is replaced by [`demo/mock-api.js`](demo/mock-api.js), a small in-browser simulation, so you can click through the whole flow: paste a link (or press one of the sample chips), watch the metadata preview, switch formats and qualities, and follow the four-stage progress tracker.

**Nothing is downloaded from YouTube in the demo.** Previews are generated artwork and the "file" you receive is a short text receipt describing what the real app would have produced. For real downloads, [run it locally](#-quick-start).

## 🚀 Features

<table>
<tr>
<td width="50%" valign="top">

### 🎬 Video (MP4)
- Resolutions read from the real stream list: **360p → 4K**
- Subtitles **embedded** in the MP4 (`mov_text`)
- Standalone `.srt` download
- 9 subtitle languages, or all available

</td>
<td width="50%" valign="top">

### 🎵 Audio (MP3)
- **128 / 192 / 256 / 320 kbps**
- ID3 tags + square **album art**
- Lyrics via YouTube Music → LrcLib → captions fallback
- Lyrics embedded (`USLT`) + `.lrc` / `.txt` file

</td>
</tr>
<tr>
<td valign="top">

### 🛡️ Strict integrity
- Checks exit codes, file presence and size (> 1 KB)
- Cleans `.part` / unmerged temp files on failure
- Clear errors: private, age-restricted, unavailable, network, FFmpeg, disk full

</td>
<td valign="top">

### ⚡ Desktop-grade UX
- Instant preview on paste (thumbnail, channel, views)
- One-click silent launcher for Windows, installable PWA
- Server shuts itself down when you close the tab
- Background cleanup of files older than 30 min

</td>
</tr>
</table>

## ⚙️ How it works

Fetchwave is a small web server that runs on your own computer. Your browser shows the interface; the server does the heavy lifting (talking to YouTube, downloading, converting) and hands back a finished file.

### Architecture

```mermaid
flowchart LR
    subgraph Browser["🖥️ Browser"]
        UI["index.html + app.js<br/>(UI, polling, heartbeat)"]
    end
    subgraph Server["🐍 Flask server (app.py)"]
        API["REST API"]
        JOBS[("In-memory job registry<br/>(thread-safe dict)")]
        WORKER["Download worker<br/>(one thread per job)"]
        WATCH["Lifecycle watchdog<br/>(daemon thread)"]
        CLEAN["Cleanup daemon<br/>(daemon thread)"]
    end
    subgraph Engines["🔧 Engines"]
        YTDLP["yt-dlp"]
        FF["FFmpeg / FFprobe"]
        MUT["mutagen + Pillow"]
        LYR["ytmusicapi / LrcLib"]
    end
    DISK[("downloads/")]

    UI <-->|JSON over HTTP| API
    API --> JOBS
    API -->|spawn| WORKER
    WORKER -->|progress| JOBS
    WORKER --> YTDLP --> FF
    WORKER --> MUT
    WORKER --> LYR
    FF --> DISK
    MUT --> DISK
    CLEAN -->|purge old files| DISK
    WATCH -->|stop when tabs close| Server
```

### The journey of one download

<div align="center">
  <img src="assets/pipeline.svg" alt="Init → Download → Process → Ready" width="100%"/>
</div>

1. **Paste & validate.** As you type, `app.js` checks the link against YouTube, YouTube Music, Shorts and playlist patterns (debounced by 400 ms). A `music.youtube.com` link switches the format to MP3 automatically. The server validates the URL again before doing anything.
2. **Preview.** `POST /api/info` asks yt-dlp for the video's metadata without downloading it (`skip_download`). The server returns the title, channel, views, duration, thumbnail and the list of resolutions that **actually exist** for that video, so the quality menu never offers a 4K option a video doesn't have.
3. **Start a job.** `POST /api/download/start` creates a job with a random 12-character id, stores it in an in-memory registry guarded by a lock, starts a background worker thread and returns the id at once. The HTTP request never waits for the download.
4. **Download.** The worker runs yt-dlp with a format rule built from your choice: for MP4, the best video stream up to the chosen height plus the best audio (MP4/M4A preferred); for MP3, the best audio stream. A yt-dlp progress hook writes percentage, speed and ETA into the job, and the browser polls `GET /api/download/status/<id>` every 750 ms to draw the progress bar and stage tracker. If a link fails, it retries once with a normalised URL.
5. **Process.**
   - **MP4:** FFmpeg merges video and audio into one MP4. Subtitles (manual or auto-generated, in your language) are converted to SRT and embedded as a `mov_text` track. FFprobe then checks the track is really there, and if not, FFmpeg embeds the SRT sidecar. A standalone `.srt` is kept for download.
   - **MP3:** FFmpeg extracts and encodes audio at the chosen bitrate. mutagen writes ID3 tags (title, artist, album, genre, publisher, year, duration, description and source link). Pillow downloads the thumbnail, crops it to a centred square and embeds it as album art. Lyrics are looked up in three tiers, **YouTube Music → LrcLib → the video's own captions**, embedded as a `USLT` frame and saved as `.lrc` / `.txt`.
6. **Verify.** A job is only marked *ready* if the output file exists and is larger than 1 KB. Leftover `.part`, `.ytdl` and unmerged stream files are deleted. If something failed, the error is translated into a clear message: network error, video unavailable, private, age-restricted, extraction blocked, conversion error or disk full.
7. **Deliver.** The browser sends a `HEAD` request to confirm the file is reachable, then downloads it through `GET /api/download/file/<id>`, which checks the file on disk once more before streaming it. Subtitle and lyrics buttons appear if those files exist; if you asked for them but none were available, a non-blocking notice says so.
8. **Clean up.** A daemon thread scans `downloads/` every 5 minutes (`CLEANUP_INTERVAL_SECONDS`) and deletes finished files older than 30 minutes (`MAX_FILE_AGE_MINUTES`) and temporary files older than 10 minutes, so the disk never fills up.

### The self-stopping local server

When started from the desktop shortcut, Fetchwave behaves like a desktop app rather than a server you have to remember to stop:

- The shortcut runs `launch_silent.vbs`, which opens a loading page and starts `app.py` with `pythonw`, so no console window appears. If a server is already running on the port, the new copy exits quietly and you simply get another tab.
- Each tab gets an id and calls `/api/tab-opened`, sends `/api/heartbeat` every 2 s, and fires `/api/tab-closed` (via `sendBeacon`) when it closes.
- A watchdog thread checks once a second. When the last tab has been gone for **3 seconds**, the server exits. The delay absorbs page refreshes, since a refreshed tab re-registers before it ends.
- Shutdown is **postponed while any download is still running**, and the server also exits if no tab ever connects within 20 s of starting.

## 🧰 Tech stack: what each part does and why

| Technology | What it does here | Why we chose it |
|---|---|---|
| **Python 3.10+** | Language for the whole backend | yt-dlp, mutagen and Pillow are Python libraries, so using Python means no glue between languages. It is quick to write and easy to read. |
| **Flask** | Serves the page and the JSON API, streams finished files with `send_file` | Tiny and unopinionated: the app needs about ten routes, not a full framework. Its threaded server pairs naturally with background worker threads. |
| **yt-dlp** | Reads metadata, lists available streams, downloads video/audio/subtitles, reports progress | The most actively maintained YouTube extractor. It keeps up with YouTube's frequent changes, supports format selection rules and progress hooks, and is used as a library, not a shell command. |
| **FFmpeg / FFprobe** | Merges separate video and audio streams, encodes MP3, converts VTT → SRT, embeds `mov_text` subtitles; FFprobe inspects the result | YouTube serves high resolutions as separate video and audio streams, which have to be merged, and FFmpeg is the industry standard for that. FFprobe lets us *check* the output instead of trusting it. |
| **mutagen** | Writes ID3 tags, embedded lyrics (`USLT`) and cover art (`APIC`) into MP3s | Pure Python, no compiled parts, and full control over individual ID3 frames. |
| **Pillow** | Crops YouTube's 16:9 thumbnail to a centred square JPEG for album art | Music players expect square cover art; Pillow does the crop and re-encode in a few lines. |
| **ytmusicapi** | First source for lyrics, using YouTube Music's own lyrics data | Gives the most accurate lyrics for tracks that exist on YouTube Music, with no API key. |
| **LrcLib** (via `requests`) | Second lyrics source, including time-synced `.lrc` lyrics | Free, open and keyless, with good coverage of synced lyrics. `requests` also downloads thumbnails. |
| **Vanilla HTML / CSS / JavaScript** | The whole interface: preview card, format cards, progress tracker, alerts | One page with a few interactions doesn't justify a framework. Without one there's no build step, nothing to bundle, and a fast first load. |
| **Service worker + manifest (PWA)** | Caches the page's static files and lets Chrome/Edge install it as an app | Gives a standalone app window with no Electron or installer. |
| **Python threads** | One worker thread per download, plus cleanup and watchdog daemons | The work is mostly waiting on the network and on FFmpeg, so threads are enough. No Redis or Celery to install for a single-user app. |
| **In-memory job registry** | Stores every job's status, progress and file paths | Jobs only matter while the server runs and files are purged after 30 minutes anyway, so a database would add setup with no benefit. |
| **Docker + Gunicorn** | Packages Python, FFmpeg and the app into one image served by Gunicorn (2 workers × 4 threads) | One command for self-hosting on Linux, and FFmpeg is always present. |
| **Flask's built-in server** | Runs the app locally (`python app.py` and the desktop launcher) | Enough for one user on one machine, with zero extra setup. |
| **PyInstaller, WiX, NSIS** | Build scripts for a portable `.exe`, an `.msi` and a setup installer of the older desktop version (`Fetchwave.py`) | Let it run on Windows PCs without Python installed. |
| **GitHub Actions + Pages** | Builds and publishes the [simulated demo](#-live-demo) on every push | Free static hosting; the demo can't do real downloads, so a static site is all it needs. |

## 🏁 Quick start

**Requirements:** Python 3.10+ and FFmpeg (on your `PATH`, or `ffmpeg.exe` + `ffprobe.exe` placed in the project root; they are not committed because of their size).

```bash
git clone https://github.com/Prajin19/Fetchwave.git
cd Fetchwave
pip install -r requirements.txt
python app.py
```

Then open **http://localhost:5000**.

<details>
<summary><b>🪟 One-click silent launcher (Windows)</b></summary>

<br/>

```powershell
powershell -ExecutionPolicy Bypass -File create_shortcut.ps1
```

This adds a **Media Downloader** shortcut to your Desktop and Start Menu. Double-clicking it starts the server in the background with no terminal window and opens your browser. Clicking it again just opens a new tab.

- The server stops on its own about 3 s after the last tab closes.
- Page refreshes are safe: a refreshed tab re-registers within that grace period.
- Shutdown waits for any download in progress.
- The whole process tree (`pythonw`, FFmpeg, yt-dlp) is cleaned up.

In Chrome or Edge, use **Install app** in the address bar to run it in its own window.

</details>

<details>
<summary><b>🐳 Docker</b></summary>

<br/>

```bash
docker build -t fetchwave:latest .
docker run -d -p 5000:5000 --name fetchwave fetchwave:latest
```

The image ships FFmpeg, a health check on `/api/health`, and automatic file cleanup.

</details>

<details>
<summary><b>⚙️ Configuration</b></summary>

<br/>

Copy `.env.example` to `.env` and adjust:

| Variable | Default | Purpose |
|---|---|---|
| `PORT` | `5000` | HTTP port |
| `HOST` | `0.0.0.0` | Bind address |
| `DOWNLOAD_DIR` | `downloads` | Temporary storage |
| `MAX_FILE_AGE_MINUTES` | `30` | Age before files are purged |
| `CLEANUP_INTERVAL_SECONDS` | `300` | Cleanup scan interval |
| `FFMPEG_PATH` | – | Custom FFmpeg binary |

</details>

<details>
<summary><b>🔌 API reference</b></summary>

<br/>

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/` | Web interface |
| `GET` | `/api/health` | Service and FFmpeg health |
| `POST` | `/api/info` | Metadata and available qualities `{ "url": "..." }` |
| `POST` | `/api/download/start` | Start a job `{ url, format, quality, download_subtitles, subtitle_lang, download_lyrics }` |
| `GET` | `/api/download/status/<job_id>` | Status, stage, speed, ETA, extra files |
| `GET` | `/api/download/file/<job_id>` | Stream the verified file |
| `GET` | `/api/download/subtitle/<job_id>` | `.srt` subtitles |
| `GET` | `/api/download/lyrics/<job_id>` | `.lrc` / `.txt` lyrics |
| `POST` | `/api/heartbeat` · `/api/tab-opened` · `/api/tab-closed` | Tab lifecycle |
| `POST` | `/api/shutdown` | Stop the local server |

</details>

<details>
<summary><b>🛠️ Rebuild the demo locally</b></summary>

<br/>

```bash
python demo/build_demo.py      # writes ./_site
python -m http.server -d _site 8000
```

GitHub Actions runs the same script and publishes `_site` to Pages ([workflow](.github/workflows/pages.yml)).

</details>

## 📁 Project structure

```
Fetchwave/
├── app.py              # Flask app, routes, job lifecycle, auto-shutdown
├── downloader.py       # yt-dlp + FFmpeg pipeline, verification, error mapping
├── lyrics_service.py   # YouTube Music / LrcLib / caption lyrics
├── cleanup.py          # background garbage collector
├── templates/          # index.html
├── static/             # CSS, JS, PWA manifest, service worker
├── demo/               # mock backend + static demo builder
├── assets/             # README artwork
└── Dockerfile
```

More help: [TROUBLESHOOTING.md](TROUBLESHOOTING.md) · [DISTRIBUTION.md](DISTRIBUTION.md)

## ⚖️ Responsible use

Fetchwave is a personal and educational project. Only download content you own, content that is in the public domain or under a licence that allows it, or content you have permission to save. Downloading may breach YouTube's Terms of Service, so respect creators and the law where you live. This is also why the app is meant to run **on your own machine** and why the public demo is a simulation.

## 📜 License

[MIT](LICENSE) © 2026 Fetchwave Team

<div align="center">
<br/>
<sub>Built with Flask, yt-dlp and FFmpeg · If you like it, leave a ⭐</sub>
</div>
