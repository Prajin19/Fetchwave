import os
import time
import glob
import logging
import threading

logger = logging.getLogger("cleanup")

def cleanup_expired_files(download_dir: str, max_age_seconds: int = 1800):
    """
    Scans download_dir and deletes files that are older than max_age_seconds.
    Also removes any stale .part or .ytdl files older than 10 minutes.
    """
    if not os.path.exists(download_dir):
        return

    now = time.time()
    deleted_count = 0
    reclaimed_bytes = 0

    try:
        for entry in os.scandir(download_dir):
            if not entry.is_file():
                continue

            filepath = entry.path
            filename = entry.name

            try:
                stat = entry.stat()
                file_age = now - stat.st_mtime
                file_size = stat.st_size

                # Temporary / part unmerged scraps are cleaned up faster (after 10 minutes)
                is_temp = any(filename.endswith(ext) for ext in [".part", ".ytdl", ".temp"])
                threshold = 600 if is_temp else max_age_seconds

                if file_age > threshold:
                    os.remove(filepath)
                    deleted_count += 1
                    reclaimed_bytes += file_size
                    logger.info(f"Cleaned up expired file: {filename} (age: {int(file_age)}s)")
            except Exception as e:
                logger.warning(f"Error checking/deleting file {filename}: {e}")

        if deleted_count > 0:
            mb = reclaimed_bytes / (1024 * 1024)
            logger.info(f"Cleanup run complete: Removed {deleted_count} files, reclaimed {mb:.2f} MB.")
    except Exception as e:
        logger.error(f"Error during download directory cleanup: {e}")


def start_cleanup_scheduler(download_dir: str, max_age_minutes: int = 30, interval_seconds: int = 300):
    """
    Starts a background daemon thread that periodically runs file cleanup.
    """
    max_age_seconds = max_age_minutes * 60

    def cleanup_loop():
        logger.info(f"Cleanup daemon started. Checking every {interval_seconds}s for files older than {max_age_minutes}m.")
        while True:
            time.sleep(interval_seconds)
            try:
                cleanup_expired_files(download_dir, max_age_seconds)
            except Exception as e:
                logger.error(f"Exception in cleanup loop: {e}")

    thread = threading.Thread(target=cleanup_loop, daemon=True, name="FileCleanupDaemon")
    thread.start()
    return thread
