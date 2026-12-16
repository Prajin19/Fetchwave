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
- Clear errors: private, age-restricted, geo-blocked, network, FFmpeg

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

## 🔄 How a download flows

<div align="center">
  <img src="assets/pipeline.svg" alt="Init → Download → Process → Ready" width="100%"/>
</div>

```mermaid
sequenceDiagram
    participant UI as Browser UI
    participant API as Flask API
    participant W as Worker thread
    participant Y as yt-dlp
    participant F as FFmpeg
    UI->>API: POST /api/info
    API->>Y: extract metadata
    API-->>UI: title, thumbnail, qualities
    UI->>API: POST /api/download/start
    API->>W: spawn job
    W->>Y: download streams
    W->>F: merge / encode / embed
    loop every 750 ms
        UI->>API: GET /api/download/status/:id
    end
    W-->>API: verified file ready
    UI->>API: GET /api/download/file/:id
```

## 🧰 Tech stack

| Layer | Tools |
|---|---|
| Backend | Python 3, Flask, `yt-dlp`, `mutagen`, `Pillow`, `requests`, `ytmusicapi` |
| Processing | FFmpeg / FFprobe |
| Frontend | Vanilla HTML5, CSS3 (glassmorphic dark theme), ES6 JavaScript |
| Serving | Waitress (Windows) · Gunicorn (Linux / Docker) |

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

- The server stops on its own about 5 s after the last tab closes.
- Page refreshes are safe thanks to a grace period and heartbeat.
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
