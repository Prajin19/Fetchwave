import os
import sys
import time
import json
import logging
import app as app_module
from app import app, JOBS, DOWNLOAD_DIR
from cleanup import cleanup_expired_files

# Disable actual process termination during tests
app_module.SHUTDOWN_CALLBACK = lambda reason: logging.getLogger("test_suite").info(f"[TEST SHUTDOWN HOOK]: {reason}")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test_suite")

def run_tests():
    client = app.test_client()

    print("\n==========================================")
    print("TEST 1: Healthcheck Endpoint (/api/health)")
    print("==========================================")
    res = client.get("/api/health")
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    health_data = res.get_json()
    print("Health response:", health_data)
    assert health_data["status"] == "healthy"
    assert health_data["ffmpeg_available"] is True, "FFmpeg should be detected!"
    print("PASS: Healthcheck verified.")

    print("\n==========================================")
    print("TEST 2: Error Handling on Invalid URL")
    print("==========================================")
    # Test completely invalid syntax
    res = client.post("/api/info", json={"url": "https://notyoutube.com/video/12345"})
    assert res.status_code == 400
    err_data = res.get_json()
    print("Invalid URL error response:", err_data)
    assert err_data["success"] is False
    assert "Invalid YouTube URL" in err_data["error"]

    # Test non-existent YouTube video ID
    res = client.post("/api/info", json={"url": "https://www.youtube.com/watch?v=nonexistent_999999"})
    assert res.status_code == 400
    err_data = res.get_json()
    print("Non-existent video response:", err_data)
    assert err_data["success"] is False
    print("PASS: Invalid URL handling verified.")

    print("\n==========================================")
    print("TEST 3: Video Metadata Preview Fetch")
    print("==========================================")
    # Classic YouTube video: "Me at the zoo" (19 seconds, public, stable)
    test_url = "https://www.youtube.com/watch?v=jNQXAC9IVRw"
    res = client.post("/api/info", json={"url": test_url})
    assert res.status_code == 200, f"Failed info fetch: {res.data}"
    info = res.get_json()["data"]
    print(f"Title: {info['title']}")
    print(f"Channel: {info['channel']}")
    print(f"Duration: {info['duration_formatted']}")
    print(f"Thumbnail URL: {info['thumbnail'][:60]}...")
    print(f"Available Video Qualities: {[q['label'] for q in info['video_qualities']]}")
    print(f"Available Audio Qualities: {[q['label'] for q in info['audio_qualities']]}")
    assert len(info["video_qualities"]) > 0
    assert len(info["audio_qualities"]) > 0
    print("PASS: Metadata preview verified.")

    print("\n==========================================")
    print("TEST 4: Download MP4 at chosen resolution (e.g. 720p / available)")
    print("==========================================")
    chosen_video_q = info["video_qualities"][0]["id"]  # e.g. 720p or whatever is available
    res = client.post("/api/download/start", json={
        "url": test_url,
        "format": "mp4",
        "quality": chosen_video_q,
        "download_lyrics": False
    })
    assert res.status_code == 200
    job_id = res.get_json()["job_id"]
    print(f"Started MP4 download job: {job_id} ({chosen_video_q})")

    # Poll status until ready or failed
    max_wait = 90
    start_t = time.time()
    mp4_job = None
    while time.time() - start_t < max_wait:
        res = client.get(f"/api/download/status/{job_id}")
        assert res.status_code == 200
        data = res.get_json()
        job = data["job"]
        print(f"  [Status: {job['stage']}] Progress: {job['progress']}% - {job['stage_message']} (Speed: {job['speed']}, ETA: {job['eta']})")
        if job["status"] in ["ready", "failed"]:
            mp4_job = job
            break
        time.sleep(2)

    assert mp4_job is not None, "Job timed out!"
    assert mp4_job["status"] == "ready", f"MP4 Download failed: {mp4_job.get('error')}"
    print(f"MP4 Ready! File: {mp4_job['filename']}, Size: {mp4_job['file_size']}")
    
    # Verify file stream endpoint
    file_res = client.get(mp4_job["download_url"])
    assert file_res.status_code == 200
    assert "video/mp4" in file_res.headers.get("Content-Type", "")
    assert len(file_res.data) > 1024, "File data should be non-empty"
    file_res.close()
    print(f"PASS: MP4 download verified ({len(file_res.data)} bytes served).")

    print("\n==========================================")
    print("TEST 5: Download MP3 at 192kbps with Tagging")
    print("==========================================")
    res = client.post("/api/download/start", json={
        "url": test_url,
        "format": "mp3",
        "quality": "192",
        "download_lyrics": True
    })
    assert res.status_code == 200
    job_id_mp3 = res.get_json()["job_id"]
    print(f"Started MP3 download job: {job_id_mp3} (192kbps)")

    start_t = time.time()
    mp3_job = None
    while time.time() - start_t < max_wait:
        res = client.get(f"/api/download/status/{job_id_mp3}")
        assert res.status_code == 200
        data = res.get_json()
        job = data["job"]
        print(f"  [Status: {job['stage']}] Progress: {job['progress']}% - {job['stage_message']}")
        if job["status"] in ["ready", "failed"]:
            mp3_job = job
            break
        time.sleep(2)

    assert mp3_job is not None, "Job timed out!"
    assert mp3_job["status"] == "ready", f"MP3 Download failed: {mp3_job.get('error')}"
    print(f"MP3 Ready! File: {mp3_job['filename']}, Size: {mp3_job['file_size']}")

    # Verify MP3 stream endpoint
    file_res = client.get(mp3_job["download_url"])
    assert file_res.status_code == 200
    assert "audio/mpeg" in file_res.headers.get("Content-Type", "")
    assert len(file_res.data) > 1024
    file_res.close()
    print(f"PASS: MP3 download verified ({len(file_res.data)} bytes served).")

    print("\n==========================================")
    print("TEST 6: YouTube Music URL Validation & Normalization")
    print("==========================================")
    from downloader import is_valid_youtube_url, normalize_youtube_url
    
    music_test_urls = [
        "https://music.youtube.com/watch?v=yKNxeF4KMsY",
        "https://music.youtube.com/watch?v=yKNxeF4KMsY&si=abc123xyz&list=RDAMVMyKNxeF4KMsY",
        "https://music.youtube.com/watch?si=abc123xyz&v=yKNxeF4KMsY",
        "music.youtube.com/watch?v=yKNxeF4KMsY",
        "https://music.youtube.com/playlist?list=PL12345678"
    ]
    for m_url in music_test_urls:
        assert is_valid_youtube_url(m_url) is True, f"Failed validation on {m_url}"
        norm = normalize_youtube_url(m_url)
        assert "youtube.com" in norm and ("v=" in norm or "list=" in norm)
        print(f"Validated & Normalized: {m_url} -> {norm}")
    print("PASS: YouTube Music URL validation & normalization verified.")

    print("\n==========================================")
    print("TEST 7: YouTube Music Metadata & MP3 Download (192kbps)")
    print("==========================================")
    music_url_with_query = "https://music.youtube.com/watch?si=random_token&v=jNQXAC9IVRw"
    res = client.post("/api/info", json={"url": music_url_with_query})
    assert res.status_code == 200, f"Music info fetch failed: {res.data}"
    music_info = res.get_json()["data"]
    print(f"Music Title: {music_info['title']}")
    print(f"Music Artist/Channel: {music_info['channel']}")
    print(f"Music Album: {music_info['album']}")
    print(f"Is Music Flag: {music_info['is_music']}")
    assert music_info["is_music"] is True, "Expected is_music to be True"
    assert len(music_info["audio_qualities"]) > 0

    # Start MP3 download for music track
    res = client.post("/api/download/start", json={
        "url": music_url_with_query,
        "format": "mp3",
        "quality": "192",
        "download_lyrics": False
    })
    assert res.status_code == 200
    music_job_id = res.get_json()["job_id"]
    print(f"Started YouTube Music MP3 job: {music_job_id}")

    start_t = time.time()
    music_job = None
    while time.time() - start_t < max_wait:
        res = client.get(f"/api/download/status/{music_job_id}")
        assert res.status_code == 200
        data = res.get_json()
        job = data["job"]
        print(f"  [Status: {job['stage']}] Progress: {job['progress']}% - {job['stage_message']}")
        if job["status"] in ["ready", "failed"]:
            music_job = job
            break
        time.sleep(2)

    assert music_job is not None, "Music job timed out!"
    assert music_job["status"] == "ready", f"Music download failed: {music_job.get('error')}"
    print(f"YouTube Music MP3 Ready! File: {music_job['filename']}, Size: {music_job['file_size']}")

    # Stream file verification
    file_res = client.get(music_job["download_url"])
    assert file_res.status_code == 200
    assert "audio/mpeg" in file_res.headers.get("Content-Type", "")
    assert len(file_res.data) > 1024
    file_res.close()
    print("PASS: YouTube Music MP3 verified.")

    print("\n==========================================")
    print("TEST 8: YouTube Music Lyrics Extraction & ID3 Embedding")
    print("==========================================")
    from mutagen.id3 import ID3
    yellow_url = "https://music.youtube.com/watch?v=yKNxeF4KMsY"
    res = client.post("/api/download/start", json={
        "url": yellow_url,
        "format": "mp3",
        "quality": "128",
        "download_lyrics": True
    })
    assert res.status_code == 200
    lyr_job_id = res.get_json()["job_id"]
    print(f"Started Coldplay - Yellow MP3 download with lyrics: {lyr_job_id}")

    start_t = time.time()
    lyr_job = None
    while time.time() - start_t < max_wait:
        res = client.get(f"/api/download/status/{lyr_job_id}")
        assert res.status_code == 200
        data = res.get_json()
        job = data["job"]
        print(f"  [Status: {job['stage']}] Progress: {job['progress']}% - {job['stage_message']}")
        if job["status"] in ["ready", "failed"]:
            lyr_job = job
            break
        time.sleep(2)

    assert lyr_job is not None, "Lyrics job timed out!"
    assert lyr_job["status"] == "ready", f"MP3 with lyrics failed: {lyr_job.get('error')}"
    print(f"MP3 with Lyrics Ready! Filename: {lyr_job['filename']}, Has Lyrics: {lyr_job.get('has_lyrics')}")
    assert lyr_job.get("has_lyrics") is True, "Expected has_lyrics to be True"
    assert lyr_job.get("lyrics_url") is not None, "Expected lyrics_url to be provided"

    # Verify /api/download/lyrics/<job_id>
    lyr_res = client.get(lyr_job["lyrics_url"])
    assert lyr_res.status_code == 200, f"Lyrics endpoint failed with {lyr_res.status_code}"
    lyrics_content = lyr_res.data.decode("utf-8", errors="ignore")
    print(f"Fetched lyrics snippet ({len(lyrics_content)} chars):\n{lyrics_content[:150]}...")
    assert "yellow" in lyrics_content.lower() or "stars" in lyrics_content.lower(), "Expected song lyrics in response"
    lyr_res.close()

    # Verify ID3 USLT tag in MP3 file on disk
    target_mp3 = JOBS[lyr_job_id]["file_path"]
    audio = ID3(target_mp3)
    uslt_frames = [f for k, f in audio.items() if k.startswith("USLT")]
    assert len(uslt_frames) > 0, "Expected USLT lyrics frame embedded in MP3 ID3 header"
    print(f"Embedded USLT Lyrics Tag verified: {uslt_frames[0].text[:60]}...")
    print("PASS: MP3 lyrics fetching, standalone serving, and ID3 embedding verified.")

    print("\n==========================================")
    print("TEST 9: Video Captions / Subtitles (MP4) & ffprobe mov_text Verification")
    print("==========================================")
    from downloader import check_has_mov_text_subtitle
    res = client.post("/api/download/start", json={
        "url": yellow_url,
        "format": "mp4",
        "quality": "360p",
        "include_captions": True,
        "subtitle_lang": "en"
    })
    assert res.status_code == 200
    sub_job_id = res.get_json()["job_id"]
    print(f"Started MP4 with Subtitles job (using include_captions): {sub_job_id}")

    start_t = time.time()
    sub_job = None
    while time.time() - start_t < max_wait:
        res = client.get(f"/api/download/status/{sub_job_id}")
        assert res.status_code == 200
        data = res.get_json()
        job = data["job"]
        print(f"  [Status: {job['stage']}] Progress: {job['progress']}% - {job['stage_message']}")
        if job["status"] in ["ready", "failed"]:
            sub_job = job
            break
        time.sleep(2)

    assert sub_job is not None, "Subtitle job timed out!"
    assert sub_job["status"] == "ready", f"MP4 with subtitles failed: {sub_job.get('error')}"
    print(f"MP4 with Subtitles Ready! Filename: {sub_job['filename']}, Has Subs: {sub_job.get('has_subtitles')}")
    assert sub_job.get("has_subtitles") is True, "Expected has_subtitles to be True"
    
    # 1. Verify ffprobe confirms mov_text stream is inside MP4 container
    target_mp4 = JOBS[sub_job_id]["file_path"]
    has_mov_text = check_has_mov_text_subtitle(target_mp4)
    assert has_mov_text is True, f"Expected mov_text subtitle stream inside {target_mp4}!"
    print(f"PASS: ffprobe confirmed mov_text subtitle stream embedded inside {target_mp4}.")

    # 2. Verify standalone sidecar .srt file matches base filename and can be downloaded
    sub_res = client.get(sub_job["subtitle_url"])
    assert sub_res.status_code == 200
    assert len(sub_res.data) > 20
    sub_res.close()
    print("Standalone .srt file successfully verified via /api/download/subtitle/<job_id>.")
    print("PASS: MP4 Captions/Subtitles pipeline verified.")

    print("\n==========================================")
    print("TEST 10: Non-blocking Notice when No Lyrics / Captions Available")
    print("==========================================")
    from unittest.mock import patch

    # 10A: MP4 request with unavailable subtitle language (xx)
    res = client.post("/api/download/start", json={
        "url": "https://www.youtube.com/watch?v=jNQXAC9IVRw",
        "format": "mp4",
        "quality": "240p",
        "download_subtitles": True,
        "subtitle_lang": "xx"
    })
    assert res.status_code == 200
    no_sub_job_id = res.get_json()["job_id"]
    print(f"Started MP4 download with unavailable subtitle lang (xx): {no_sub_job_id}")

    start_t = time.time()
    no_sub_job = None
    while time.time() - start_t < max_wait:
        res = client.get(f"/api/download/status/{no_sub_job_id}")
        assert res.status_code == 200
        data = res.get_json()
        job = data["job"]
        if job["status"] in ["ready", "failed"]:
            no_sub_job = job
            break
        time.sleep(2)

    assert no_sub_job is not None
    assert no_sub_job["status"] == "ready", "Download should succeed even if subtitles are missing"
    assert no_sub_job.get("has_subtitles") is False
    assert no_sub_job.get("notice") == "Downloaded successfully (no captions/subtitles available for this video)"
    print(f"Received expected subtitle notice: \"{no_sub_job.get('notice')}\"")

    # 10B: MP3 request on a track where no lyrics exist (simulated via patch)
    with patch("downloader.fetch_track_lyrics", return_value=None), \
         patch("downloader.extract_lyrics_from_vtt", return_value=""):
        res = client.post("/api/download/start", json={
            "url": "https://www.youtube.com/watch?v=jNQXAC9IVRw",
            "format": "mp3",
            "quality": "128",
            "download_lyrics": True
        })
        assert res.status_code == 200
        no_lyr_job_id = res.get_json()["job_id"]
        print(f"Started MP3 download with simulated missing lyrics: {no_lyr_job_id}")

        start_t = time.time()
        no_lyr_job = None
        while time.time() - start_t < max_wait:
            res = client.get(f"/api/download/status/{no_lyr_job_id}")
            assert res.status_code == 200
            data = res.get_json()
            job = data["job"]
            if job["status"] in ["ready", "failed"]:
                no_lyr_job = job
                break
            time.sleep(2)

        assert no_lyr_job is not None
        assert no_lyr_job["status"] == "ready", "Download should succeed even if lyrics are missing"
        assert no_lyr_job.get("has_lyrics") is False
        assert no_lyr_job.get("notice") == "Downloaded successfully (no lyrics available for this track)"
        print(f"Received expected lyrics notice: \"{no_lyr_job.get('notice')}\"")

    print("PASS: Non-blocking notices for missing captions and lyrics verified.")

    print("\n==========================================")
    print("TEST 11: Cleanup Mechanism")
    print("==========================================")
    time.sleep(1.0)
    # Test cleaning files older than 0 seconds (immediate cleanup test)
    cleanup_expired_files(DOWNLOAD_DIR, max_age_seconds=0)
    remaining_files = os.listdir(DOWNLOAD_DIR)
    print("Remaining files after aggressive cleanup test:", remaining_files)
    assert len(remaining_files) == 0, "Downloads directory should be cleaned up!"
    print("PASS: Cleanup mechanism verified.")

    print("\n==========================================")
    print("ALL TESTS PASSED SUCCESSFULLY! ✓")
    print("==========================================")

if __name__ == "__main__":
    run_tests()
