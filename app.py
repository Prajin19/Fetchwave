import os
import sys
import uuid
import time
import json
import logging
import threading
import subprocess
from typing import Dict, Any, Optional, Tuple
from flask import Flask, request, jsonify, render_template, send_file, abort
from downloader import (
    fetch_video_metadata,
    execute_download,
    is_valid_youtube_url,
    get_ffmpeg_path,
    format_bytes
)
from cleanup import start_cleanup_scheduler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("app")

# Environment Configurations
PORT = int(os.environ.get("PORT", 5000))
HOST = os.environ.get("HOST", "0.0.0.0")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOAD_DIR = os.environ.get("DOWNLOAD_DIR", os.path.join(BASE_DIR, "downloads"))
MAX_FILE_AGE_MINUTES = int(os.environ.get("MAX_FILE_AGE_MINUTES", 30))
CLEANUP_INTERVAL_SECONDS = int(os.environ.get("CLEANUP_INTERVAL_SECONDS", 300))

# Lifecycle & Auto-Shutdown Configurations
SERVER_START_TIME = time.time()
LIFECYCLE_LOCK = threading.Lock()
HAS_CONNECTED = False
ACTIVE_TABS: set = set()               # Set of active open tab client_ids
TAB_CLOSED_AT: Optional[float] = None  # Timestamp when active_tabs dropped to 0
ACTIVE_CLIENTS: Dict[str, float] = {}  # client_id -> last_seen_time
IS_SHUTTING_DOWN = False
SHUTDOWN_CALLBACK = None  # Optional testing hook to intercept shutdown
ENABLE_WATCHDOG_IN_TESTS = False  # Set to True in tests specifically testing the watchdog loop

os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# Initialize Flask app
app = Flask(__name__, static_folder="static", template_folder="templates")
app.config['DOWNLOAD_DIR'] = DOWNLOAD_DIR
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16 MB request limit

# In-memory thread-safe Jobs registry
# job_id -> { status, progress, stage, stage_message, speed, eta, file_path, filename, error, ... }
JOBS_LOCK = threading.Lock()
JOBS: Dict[str, Dict[str, Any]] = {}

# Start background cleanup daemon
start_cleanup_scheduler(DOWNLOAD_DIR, max_age_minutes=MAX_FILE_AGE_MINUTES, interval_seconds=CLEANUP_INTERVAL_SECONDS)


def _extract_request_json() -> Dict[str, Any]:
    """Safely extracts JSON payload from request, supporting application/json and text/plain beacons"""
    try:
        data = request.get_json(silent=True)
        if data is not None and isinstance(data, dict):
            return data
    except Exception:
        pass
    try:
        raw = request.get_data(as_text=True)
        if raw:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return parsed
    except Exception:
        pass
    return {}


def _has_active_jobs() -> bool:
    """Checks if any download or conversion job is currently queued or in-flight"""
    with JOBS_LOCK:
        for job in JOBS.values():
            if job.get("status") in ("queued", "processing"):
                return True
    return False


def _terminate_process_tree():
    """Cleanly terminates the local server process natively with zero console window flash"""
    pid = os.getpid()
    logger.info(f"Terminating server process (PID: {pid})...")
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except Exception:
        pass
    os._exit(0)


def _execute_shutdown(reason: str = "Client disconnected"):
    """Executes server shutdown sequence if not already running"""
    global IS_SHUTTING_DOWN
    with LIFECYCLE_LOCK:
        if IS_SHUTTING_DOWN:
            return
        IS_SHUTTING_DOWN = True

    logger.info(f"Triggering server shutdown: {reason}")
    if SHUTDOWN_CALLBACK is not None:
        SHUTDOWN_CALLBACK(reason)
        return
    _terminate_process_tree()


def _evaluate_watchdog_state(now: float) -> Tuple[bool, str]:
    """
    Evaluates whether the server should shut down based on current lifecycle state.
    Returns (should_shutdown, shutdown_reason).
    """
    with LIFECYCLE_LOCK:
        if IS_SHUTTING_DOWN:
            return False, ""

        # Failsafe: No tab ever connected within 20 seconds of server boot
        if not HAS_CONNECTED:
            if (now - SERVER_START_TIME) > 20.0:
                return True, f"Boot failsafe: No tab connected within {now - SERVER_START_TIME:.1f}s of server start"
        else:
            # Tab close check: All tabs closed and 3-second grace timer elapsed (protects Ctrl+R / F5)
            if len(ACTIVE_TABS) == 0 and TAB_CLOSED_AT is not None and (now - TAB_CLOSED_AT) > 3.0:
                return True, f"All tabs closed: Inactive for {now - TAB_CLOSED_AT:.1f}s after close event"

    return False, ""


def _lifecycle_watchdog():
    """
    Background daemon thread monitoring tab lifecycle.
    Every 1 second, checks:
    1. Boot failsafe: If HAS_CONNECTED is False and (now - SERVER_START_TIME > 20s) -> shut down.
    2. Actual Tab Close: If HAS_CONNECTED is True and len(ACTIVE_TABS) == 0 and (now - TAB_CLOSED_AT > 3.0s) -> shut down.
    NOTE: Idle tabs NEVER trigger shutdown. The server stays alive indefinitely while tab/window is open.
    """
    logger.info("Lifecycle watchdog daemon started.")
    while True:
        try:
            time.sleep(1.0)
            now = time.time()

            if SHUTDOWN_CALLBACK is not None and not ENABLE_WATCHDOG_IN_TESTS:
                # Automated testing mode: do not terminate runner process unless explicitly testing watchdog
                continue

            should_shutdown, shutdown_reason = _evaluate_watchdog_state(now)

            if should_shutdown:
                if _has_active_jobs():
                    logger.info("Watchdog shutdown delayed: active download/conversion job is currently running.")
                    continue

                logger.info(f"Watchdog triggering server termination: {shutdown_reason}")
                _execute_shutdown(reason=shutdown_reason)
                return

        except Exception as e:
            logger.error(f"Error in lifecycle watchdog loop: {e}")


# Start background watchdog daemon
threading.Thread(target=_lifecycle_watchdog, daemon=True, name="LifecycleWatchdog").start()


@app.after_request
def add_cors_and_security_headers(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type, Authorization'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    return response


@app.route("/")
def index():
    """Serve the main web UI"""
    ffmpeg_detected = get_ffmpeg_path() is not None
    return render_template("index.html", ffmpeg_detected=ffmpeg_detected)


@app.route("/api/health")
def health():
    """Healthcheck endpoint for Render / Railway / Docker / VPS"""
    ffmpeg_path = get_ffmpeg_path()
    with LIFECYCLE_LOCK:
        active_count = len(ACTIVE_TABS)
        has_conn = HAS_CONNECTED
    return jsonify({
        "status": "healthy",
        "ffmpeg_available": ffmpeg_path is not None,
        "ffmpeg_path": ffmpeg_path,
        "download_dir": DOWNLOAD_DIR,
        "active_jobs": len(JOBS),
        "active_tabs": active_count,
        "active_clients": active_count,
        "has_connected": has_conn
    })


@app.route("/api/info", methods=["POST"])
def get_info():
    """
    Fetch and return video metadata and available stream formats.
    """
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()

    if not url:
        return jsonify({"success": False, "error": "Please provide a YouTube video URL."}), 400

    if not is_valid_youtube_url(url):
        return jsonify({
            "success": False,
            "error": "Invalid YouTube URL. Please provide a standard YouTube or YouTube Music link."
        }), 400

    try:
        metadata = fetch_video_metadata(url)
        return jsonify({"success": True, "data": metadata})
    except Exception as e:
        logger.error(f"Metadata fetch failed for {url}: {e}")
        return jsonify({"success": False, "error": str(e)}), 400


def _run_download_job(
    job_id: str,
    url: str,
    media_format: str,
    quality: str,
    download_lyrics: bool,
    download_subtitles: bool = True,
    subtitle_lang: str = "en"
):
    """Worker function executed in background thread"""
    def on_progress(p_data: Dict[str, Any]):
        with JOBS_LOCK:
            if job_id in JOBS:
                JOBS[job_id].update({
                    "stage": p_data.get("stage", "downloading"),
                    "stage_message": p_data.get("stage_message", "Downloading..."),
                    "progress": p_data.get("progress", 0.0),
                    "speed": p_data.get("speed", "--"),
                    "eta": p_data.get("eta", "--"),
                })

    try:
        with JOBS_LOCK:
            if job_id in JOBS:
                JOBS[job_id]["status"] = "processing"
                JOBS[job_id]["stage"] = "downloading"
                JOBS[job_id]["stage_message"] = f"Connecting to YouTube stream ({quality})..."

        download_result = execute_download(
            url=url,
            output_dir=DOWNLOAD_DIR,
            job_id=job_id,
            media_format=media_format,
            quality=quality,
            download_subtitles=download_subtitles,
            subtitle_lang=subtitle_lang,
            download_lyrics=download_lyrics,
            progress_callback=on_progress
        )

        final_file = download_result["final_file"]
        clean_filename = download_result["clean_filename"]
        file_size = download_result["file_size"]
        has_subtitles = download_result.get("has_subtitles", False)
        subtitle_file = download_result.get("subtitle_file")
        subtitle_filename = download_result.get("subtitle_filename")
        has_lyrics = download_result.get("has_lyrics", False)
        lyrics_file = download_result.get("lyrics_file")
        lyrics_filename = download_result.get("lyrics_filename")
        notice = download_result.get("notice")

        with JOBS_LOCK:
            if job_id in JOBS:
                JOBS[job_id].update({
                    "status": "ready",
                    "stage": "ready",
                    "stage_message": "Ready to download!",
                    "progress": 100.0,
                    "file_path": final_file,
                    "filename": clean_filename,
                    "file_size": file_size,
                    "file_size_formatted": format_bytes(file_size),
                    "download_url": f"/api/download/file/{job_id}",
                    "has_subtitles": has_subtitles,
                    "subtitle_file": subtitle_file,
                    "subtitle_filename": subtitle_filename,
                    "subtitle_url": f"/api/download/subtitle/{job_id}" if has_subtitles else None,
                    "has_lyrics": has_lyrics,
                    "lyrics_file": lyrics_file,
                    "lyrics_filename": lyrics_filename,
                    "lyrics_url": f"/api/download/lyrics/{job_id}" if has_lyrics else None,
                    "notice": notice
                })
        logger.info(f"Job {job_id} succeeded: {clean_filename} ({file_size} bytes)")

    except Exception as e:
        logger.error(f"Job {job_id} failed: {e}")
        with JOBS_LOCK:
            if job_id in JOBS:
                JOBS[job_id].update({
                    "status": "failed",
                    "stage": "failed",
                    "stage_message": "Download failed.",
                    "error": str(e),
                    "progress": 0.0
                })


@app.route("/api/download/start", methods=["POST"])
def start_download():
    """
    Initiates an asynchronous download job.
    """
    data = request.get_json(silent=True) or {}
    url = (data.get("url") or "").strip()
    media_format = (data.get("format") or "mp4").lower().strip()
    quality = (data.get("quality") or ("1080p" if media_format == "mp4" else "320")).strip()
    # Support both include_captions and download_subtitles parameter names
    sub_flag = data.get("include_captions")
    if sub_flag is None:
        sub_flag = data.get("download_subtitles")
    if sub_flag is None:
        sub_flag = True
    download_subtitles = bool(sub_flag)

    subtitle_lang = str(data.get("subtitle_lang") or data.get("subtitles_lang") or "en").strip() or "en"
    download_lyrics = bool(data.get("download_lyrics", True))

    if not url:
        return jsonify({"success": False, "error": "URL is required."}), 400

    if not is_valid_youtube_url(url):
        return jsonify({"success": False, "error": "Invalid YouTube URL format."}), 400

    if media_format not in ["mp4", "mp3"]:
        return jsonify({"success": False, "error": "Invalid format specified (must be mp4 or mp3)."}), 400

    job_id = uuid.uuid4().hex[:12]

    with JOBS_LOCK:
        JOBS[job_id] = {
            "id": job_id,
            "url": url,
            "format": media_format,
            "quality": quality,
            "download_subtitles": download_subtitles,
            "subtitle_lang": subtitle_lang,
            "download_lyrics": download_lyrics,
            "created_at": time.time(),
            "status": "queued",
            "stage": "queued",
            "stage_message": "Initializing download task...",
            "progress": 0.0,
            "speed": "--",
            "eta": "--",
            "file_path": None,
            "filename": None,
            "file_size": 0,
            "file_size_formatted": "0 MB",
            "error": None,
            "download_url": None,
            "has_subtitles": False,
            "subtitle_file": None,
            "subtitle_filename": None,
            "subtitle_url": None,
            "has_lyrics": False,
            "lyrics_file": None,
            "lyrics_filename": None,
            "lyrics_url": None,
            "notice": None,
        }

    # Spawn download worker
    worker_thread = threading.Thread(
        target=_run_download_job,
        args=(job_id, url, media_format, quality, download_lyrics, download_subtitles, subtitle_lang),
        daemon=True,
        name=f"DownloadWorker-{job_id}"
    )
    worker_thread.start()

    return jsonify({"success": True, "job_id": job_id})


@app.route("/api/download/status/<job_id>", methods=["GET"])
def get_job_status(job_id: str):
    """
    Returns real-time status of a download job.
    """
    with JOBS_LOCK:
        job = JOBS.get(job_id)

    if not job:
        return jsonify({"success": False, "error": "Job not found or expired."}), 404

    return jsonify({
        "success": True,
        "job": {
            "id": job["id"],
            "status": job["status"],
            "stage": job["stage"],
            "stage_message": job["stage_message"],
            "progress": job["progress"],
            "speed": job["speed"],
            "eta": job["eta"],
            "filename": job["filename"],
            "file_size": job["file_size_formatted"],
            "error": job["error"],
            "download_url": job["download_url"],
            "has_subtitles": job.get("has_subtitles", False),
            "subtitle_filename": job.get("subtitle_filename"),
            "subtitle_url": job.get("subtitle_url"),
            "has_lyrics": job.get("has_lyrics", False),
            "lyrics_filename": job.get("lyrics_filename"),
            "lyrics_url": job.get("lyrics_url"),
            "notice": job.get("notice"),
        }
    })


@app.route("/api/download/file/<job_id>", methods=["GET"])
def serve_download_file(job_id: str):
    """
    Streams the verified downloaded media file to the user's browser.
    """
    with JOBS_LOCK:
        job = JOBS.get(job_id)

    if not job:
        abort(404, description="Download session expired or not found.")

    if job["status"] != "ready" or not job["file_path"]:
        abort(400, description="File is not ready for download yet.")

    file_path = job["file_path"]

    # Verify physical file existence and non-zero size
    if not os.path.exists(file_path):
        abort(404, description="Target file not found on disk.")

    size = os.path.getsize(file_path)
    if size < 1024:
        abort(500, description="File verification failed (file size is 0 or corrupted).")

    media_format = job["format"]
    mimetype = "audio/mpeg" if media_format == "mp3" else "video/mp4"
    download_name = job["filename"] or f"download.{media_format}"

    try:
        return send_file(
            file_path,
            as_attachment=True,
            download_name=download_name,
            mimetype=mimetype
        )
    except Exception as e:
        logger.error(f"Error sending file {file_path}: {e}")
        abort(500, description="Failed to stream file.")


@app.route("/api/download/subtitle/<job_id>", methods=["GET"])
def serve_download_subtitle(job_id: str):
    """
    Streams the verified standalone .srt subtitles file.
    """
    with JOBS_LOCK:
        job = JOBS.get(job_id)

    if not job:
        abort(404, description="Download session expired or not found.")

    if not job.get("has_subtitles") or not job.get("subtitle_file"):
        abort(404, description="No subtitle file available for this download.")

    file_path = job["subtitle_file"]
    if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
        abort(404, description="Subtitle file not found or empty.")

    download_name = job.get("subtitle_filename") or "subtitles.srt"
    return send_file(
        file_path,
        as_attachment=True,
        download_name=download_name,
        mimetype="text/plain; charset=utf-8"
    )


@app.route("/api/download/lyrics/<job_id>", methods=["GET"])
def serve_download_lyrics(job_id: str):
    """
    Streams the verified standalone .lrc / .txt lyrics file.
    """
    with JOBS_LOCK:
        job = JOBS.get(job_id)

    if not job:
        abort(404, description="Download session expired or not found.")

    if not job.get("has_lyrics") or not job.get("lyrics_file"):
        abort(404, description="No lyrics file available for this download.")

    file_path = job["lyrics_file"]
    if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
        abort(404, description="Lyrics file not found or empty.")

    ext = os.path.splitext(file_path)[1] or ".lrc"
    download_name = job.get("lyrics_filename") or f"lyrics{ext}"
    return send_file(
        file_path,
        as_attachment=True,
        download_name=download_name,
        mimetype="text/plain; charset=utf-8"
    )


@app.route("/api/tab-opened", methods=["POST", "GET"])
def tab_opened():
    """
    Called immediately when a tab loads or is shown (DOMContentLoaded / pageshow).
    Adds client_id to ACTIVE_TABS, sets HAS_CONNECTED = True, and cancels any pending grace timer.
    """
    global HAS_CONNECTED, TAB_CLOSED_AT
    data = _extract_request_json()
    client_id = data.get("client_id") or request.args.get("client_id") or "default_tab"

    now = time.time()
    with LIFECYCLE_LOCK:
        HAS_CONNECTED = True
        ACTIVE_TABS.add(client_id)
        ACTIVE_CLIENTS[client_id] = now
        TAB_CLOSED_AT = None  # Cancel any pending shutdown grace timer from a refresh!
        active_count = len(ACTIVE_TABS)

    logger.info(f"Tab opened (client_id: {client_id}). Active open tabs: {active_count}")
    return jsonify({
        "success": True,
        "active_tabs": active_count,
        "client_id": client_id
    })


@app.route("/api/tab-closed", methods=["POST", "GET"])
def tab_closed():
    """
    Called via navigator.sendBeacon when a tab or browser window is closed.
    Decrements active tabs. If no active tabs remain, starts a 3-second grace timer
    to allow page refreshes (Ctrl+R / F5) to reconnect.
    """
    global TAB_CLOSED_AT
    data = _extract_request_json()
    client_id = data.get("client_id") or request.args.get("client_id")

    now = time.time()
    with LIFECYCLE_LOCK:
        if client_id:
            ACTIVE_TABS.discard(client_id)
            if client_id in ACTIVE_CLIENTS:
                del ACTIVE_CLIENTS[client_id]
        elif len(ACTIVE_TABS) > 0:
            ACTIVE_TABS.pop()

        active_count = len(ACTIVE_TABS)

        # If zero tabs remain open, start 3-second grace period for refresh or final close
        if active_count == 0:
            TAB_CLOSED_AT = now

    logger.info(f"Tab closed (client_id: {client_id}). Remaining open tabs: {active_count}. Grace timer started: {TAB_CLOSED_AT is not None}")
    return jsonify({
        "success": True,
        "active_tabs": active_count,
        "remaining_active": active_count
    })


@app.route("/api/heartbeat", methods=["POST", "GET"])
def heartbeat():
    """
    Periodic heartbeat ping from open tabs.
    Keeps client_id in ACTIVE_TABS and ACTIVE_CLIENTS, resets TAB_CLOSED_AT,
    and ensures HAS_CONNECTED is True. Does NOT trigger idle timeouts.
    """
    global HAS_CONNECTED, TAB_CLOSED_AT
    data = _extract_request_json()
    client_id = data.get("client_id") or request.args.get("client_id") or "default_tab"

    now = time.time()
    with LIFECYCLE_LOCK:
        HAS_CONNECTED = True
        ACTIVE_TABS.add(client_id)
        ACTIVE_CLIENTS[client_id] = now
        TAB_CLOSED_AT = None
        active_count = len(ACTIVE_TABS)

    return jsonify({
        "success": True,
        "active_tabs": active_count,
        "active_clients": active_count,
        "timestamp": now
    })


@app.route("/api/shutdown", methods=["POST", "GET"])
def shutdown():
    """Cleanly stops the local web server process and all child processes"""
    logger.info("Shutdown request received via /api/shutdown.")

    threading.Thread(
        target=lambda: (time.sleep(0.5), _execute_shutdown("Manual shutdown request")),
        daemon=True
    ).start()

    return jsonify({
        "success": True,
        "message": "Local server is shutting down. You can safely close this browser window."
    })


if __name__ == "__main__":
    # Rapid check if server is already running on this port
    import socket
    _sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        _sock.bind((HOST, PORT))
        _sock.close()
    except OSError:
        logger.info(f"Server is already active on {HOST}:{PORT}. Exiting duplicate instance gracefully.")
        sys.exit(0)

    logger.info(f"Starting Fetchwave Web Server on {HOST}:{PORT}")
    app.run(host=HOST, port=PORT, debug=False)
