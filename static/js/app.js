/**
 * Fetchwave Production Web App Client
 * Handles real-time metadata preview, dynamic stream quality selection,
 * background job polling, and strict download integrity verification.
 */

document.addEventListener("DOMContentLoaded", () => {
  // DOM Elements
  const urlInput = document.getElementById("video-url");
  const pasteBtn = document.getElementById("paste-btn");
  const clearBtn = document.getElementById("clear-btn");
  const metaLoader = document.getElementById("meta-loader");
  
  const previewSection = document.getElementById("preview-section");
  const previewThumb = document.getElementById("preview-thumb");
  const previewDuration = document.getElementById("preview-duration");
  const previewTitle = document.getElementById("preview-title");
  const previewChannel = document.getElementById("preview-channel");
  const previewViews = document.getElementById("preview-views");

  const formatCards = document.querySelectorAll(".format-card");
  const qualitySelect = document.getElementById("quality-select");

  const mp4Extras = document.getElementById("mp4-extras");
  const mp3Extras = document.getElementById("mp3-extras");
  const subtitlesCheck = document.getElementById("subtitles-check");
  const subtitlesLang = document.getElementById("subtitles-lang");
  const subtitlesLangWrapper = document.getElementById("subtitles-lang-wrapper");
  const lyricsCheck = document.getElementById("lyrics-check");

  const progressSection = document.getElementById("progress-section");
  const progressBarFill = document.getElementById("progress-bar-fill");
  const stageStatusText = document.getElementById("stage-status-text");
  const stagePercentText = document.getElementById("stage-percent-text");
  const statSpeed = document.getElementById("stat-speed");
  const statEta = document.getElementById("stat-eta");
  const statState = document.getElementById("stat-state");

  const auxiliarySection = document.getElementById("auxiliary-section");
  const jobNoticeBanner = document.getElementById("job-notice-banner");
  const jobNoticeText = document.getElementById("job-notice-text");
  const btnSubtitlesDl = document.getElementById("btn-subtitles-dl");
  const btnLyricsDl = document.getElementById("btn-lyrics-dl");

  const stageInit = document.getElementById("stage-init");
  const stageDownload = document.getElementById("stage-download");
  const stageConvert = document.getElementById("stage-convert");
  const stageReady = document.getElementById("stage-ready");

  const downloadBtn = document.getElementById("download-btn");
  const alertBanner = document.getElementById("alert-banner");
  const alertTitle = document.getElementById("alert-title");
  const alertMessage = document.getElementById("alert-message");
  const alertClose = document.getElementById("alert-close");

  // State
  let currentFormat = "mp4";
  let currentMetadata = null;
  let activeJobId = null;
  let pollIntervalId = null;
  let debounceTimeout = null;

  // Standard Fallback Qualities
  const defaultVideoQualities = [
    { id: "1080p", label: "1080p (Full HD)" },
    { id: "720p", label: "720p (HD)" },
    { id: "480p", label: "480p (SD)" },
    { id: "360p", label: "360p" }
  ];

  const defaultAudioQualities = [
    { id: "320", label: "320 kbps (Ultra High)" },
    { id: "256", label: "256 kbps (High Quality)" },
    { id: "192", label: "192 kbps (Standard)" },
    { id: "128", label: "128 kbps (Compact)" }
  ];

  // ── Alert Helpers ──
  function showAlert(title, message, type = "error") {
    alertTitle.textContent = title;
    alertMessage.textContent = message;
    alertBanner.className = `alert-banner alert-${type}`;
    alertBanner.classList.remove("hidden");
  }

  function hideAlert() {
    alertBanner.classList.add("hidden");
  }

  alertClose.addEventListener("click", hideAlert);

  // ── URL Syntax & Music Check ──
  function isValidYouTubeUrl(url) {
    if (!url || typeof url !== "string") return false;
    const trimmed = url.trim();
    // Accept youtube.com, www.youtube.com, m.youtube.com, music.youtube.com, youtu.be
    const reg = /^(https?:\/\/)?((www\.|m\.|music\.)?youtube\.com\/(watch\?.*v=|shorts\/|playlist\?.*list=|embed\/)|youtu\.be\/[\w\-]+)/i;
    if (reg.test(trimmed)) return true;
    try {
      const u = new URL(trimmed.startsWith("http") ? trimmed : "https://" + trimmed);
      const host = u.hostname.toLowerCase();
      if (host.includes("youtube.com") || host.includes("youtu.be")) {
        if (host === "youtu.be" && u.pathname.length > 2) return true;
        if (u.pathname.startsWith("/watch") && u.searchParams.has("v")) return true;
        if (u.pathname.startsWith("/shorts/") && u.pathname.length > 8) return true;
        if (u.pathname.startsWith("/playlist") && u.searchParams.has("list")) return true;
      }
    } catch (e) {
      // ignore
    }
    return false;
  }

  function isYouTubeMusicUrl(url) {
    return Boolean(url && /music\.youtube\.com/i.test(url));
  }

  // ── Format Selector Helper ──
  function selectFormat(format) {
    if (format !== "mp4" && format !== "mp3") return;
    currentFormat = format;
    formatCards.forEach(card => {
      if (card.getAttribute("data-format") === format) {
        card.classList.add("active");
      } else {
        card.classList.remove("active");
      }
    });

    if (format === "mp4") {
      if (mp4Extras) mp4Extras.classList.remove("hidden");
      if (mp3Extras) mp3Extras.classList.add("hidden");
    } else {
      if (mp4Extras) mp4Extras.classList.add("hidden");
      if (mp3Extras) mp3Extras.classList.remove("hidden");
    }

    populateQualities();
  }

  // Toggle subtitle language selector when checkbox changes
  if (subtitlesCheck && subtitlesLangWrapper) {
    subtitlesCheck.addEventListener("change", () => {
      if (subtitlesCheck.checked) {
        subtitlesLangWrapper.style.opacity = "1";
        subtitlesLangWrapper.style.pointerEvents = "auto";
      } else {
        subtitlesLangWrapper.style.opacity = "0.4";
        subtitlesLangWrapper.style.pointerEvents = "none";
      }
    });
  }

  // ── Format Quality Population ──
  function populateQualities() {
    qualitySelect.innerHTML = "";
    let options = [];

    if (currentFormat === "mp4") {
      if (currentMetadata && currentMetadata.video_qualities && currentMetadata.video_qualities.length > 0) {
        options = currentMetadata.video_qualities;
      } else {
        options = defaultVideoQualities;
      }
    } else {
      if (currentMetadata && currentMetadata.audio_qualities && currentMetadata.audio_qualities.length > 0) {
        options = currentMetadata.audio_qualities;
      } else {
        options = defaultAudioQualities;
      }
    }

    options.forEach(opt => {
      const el = document.createElement("option");
      el.value = opt.id;
      el.textContent = opt.label;
      qualitySelect.appendChild(el);
    });

    // Default to 1080p or 720p if available for MP4, 320 for MP3
    if (currentFormat === "mp4") {
      const preferred = options.find(o => o.id === "1080p") || options.find(o => o.id === "720p") || options[0];
      if (preferred) qualitySelect.value = preferred.id;
    } else {
      qualitySelect.value = "320";
    }
  }

  // ── Format Toggle ──
  formatCards.forEach(card => {
    card.addEventListener("click", () => {
      selectFormat(card.getAttribute("data-format"));
    });
  });

  // ── Metadata Fetcher ──
  async function fetchMetadata(url) {
    if (!isValidYouTubeUrl(url)) return;

    hideAlert();
    metaLoader.classList.remove("hidden");
    previewSection.classList.add("hidden");

    try {
      const res = await fetch("/api/info", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: url.trim() })
      });

      const result = await res.json();
      if (!res.ok || !result.success) {
        throw new Error(result.error || "Failed to fetch video information.");
      }

      currentMetadata = result.data;

      // Automatically default to MP3 if this is a YouTube Music track/video
      if (currentMetadata.is_music) {
        selectFormat("mp3");
      }

      // Populate preview card
      previewThumb.src = currentMetadata.thumbnail || "";
      previewDuration.textContent = currentMetadata.duration_formatted || "00:00";
      previewTitle.textContent = currentMetadata.title || "YouTube Media";
      previewChannel.textContent = currentMetadata.channel || currentMetadata.artist || "Unknown Channel";
      
      const views = currentMetadata.view_count ? Number(currentMetadata.view_count).toLocaleString() : null;
      previewViews.textContent = views ? `${views} views` : "";

      previewSection.classList.remove("hidden");
      populateQualities();

    } catch (err) {
      console.error("Metadata fetch error:", err);
      showAlert("Metadata Error", err.message, "error");
    } finally {
      metaLoader.classList.add("hidden");
    }
  }

  // ── URL Input Events ──
  urlInput.addEventListener("input", (e) => {
    const val = e.target.value.trim();
    if (val) {
      clearBtn.classList.remove("hidden");
      if (isYouTubeMusicUrl(val)) {
        selectFormat("mp3");
      }
    } else {
      clearBtn.classList.add("hidden");
      previewSection.classList.add("hidden");
      currentMetadata = null;
    }

    clearTimeout(debounceTimeout);
    if (isValidYouTubeUrl(val)) {
      debounceTimeout = setTimeout(() => {
        fetchMetadata(val);
      }, 400);
    }
  });

  clearBtn.addEventListener("click", () => {
    urlInput.value = "";
    clearBtn.classList.add("hidden");
    previewSection.classList.add("hidden");
    currentMetadata = null;
    hideAlert();
    selectFormat("mp4");
  });

  pasteBtn.addEventListener("click", async () => {
    try {
      const text = await navigator.clipboard.readText();
      if (text) {
        urlInput.value = text.trim();
        clearBtn.classList.remove("hidden");
        if (isYouTubeMusicUrl(text)) {
          selectFormat("mp3");
        }
        if (isValidYouTubeUrl(text)) {
          fetchMetadata(text);
        } else {
          showAlert("Invalid Link", "Pasted text is not a valid YouTube link.", "warning");
        }
      }
    } catch (e) {
      // Fallback if clipboard API permission denied
      urlInput.focus();
    }
  });

  // ── Stage Tracker UI ──
  function updateStageUI(stage, percent) {
    [stageInit, stageDownload, stageConvert, stageReady].forEach(s => {
      s.classList.remove("active", "completed");
    });

    if (stage === "queued" || stage === "init") {
      stageInit.classList.add("active");
    } else if (stage === "downloading") {
      stageInit.classList.add("completed");
      stageDownload.classList.add("active");
    } else if (stage === "converting") {
      stageInit.classList.add("completed");
      stageDownload.classList.add("completed");
      stageConvert.classList.add("active");
    } else if (stage === "ready") {
      stageInit.classList.add("completed");
      stageDownload.classList.add("completed");
      stageConvert.classList.add("completed");
      stageReady.classList.add("completed");
    }

    progressBarFill.style.width = `${Math.min(Math.max(percent, 0), 100)}%`;
    stagePercentText.textContent = `${Math.round(percent)}%`;
  }

  // ── Poll Job Status ──
  function pollStatus(jobId) {
    if (pollIntervalId) clearInterval(pollIntervalId);

    pollIntervalId = setInterval(async () => {
      try {
        const res = await fetch(`/api/download/status/${jobId}`);
        if (!res.ok) {
          throw new Error(`Status check failed (${res.status})`);
        }

        const data = await res.json();
        if (!data.success) {
          throw new Error(data.error || "Unknown job error");
        }

        const job = data.job;

        // Update progress UI
        stageStatusText.textContent = job.stage_message || "Processing...";
        statSpeed.textContent = job.speed || "--";
        statEta.textContent = job.eta || "--";
        statState.textContent = job.stage || "Working";
        updateStageUI(job.stage, job.progress || 0);

        // Handle Completion
        if (job.status === "ready") {
          clearInterval(pollIntervalId);
          pollIntervalId = null;
          handleDownloadReady(job);
        } else if (job.status === "failed") {
          clearInterval(pollIntervalId);
          pollIntervalId = null;
          handleDownloadFailed(job.error || "The download operation failed.");
        }

      } catch (err) {
        console.warn("Polling warning:", err);
      }
    }, 750);
  }

  // ── Download Completion & Verification ──
  async function handleDownloadReady(job) {
    stageStatusText.textContent = "Verifying file & initiating download...";
    updateStageUI("ready", 100);

    try {
      // Step 1: Pre-verify file endpoint readiness with HEAD request
      const verifyRes = await fetch(job.download_url, { method: "HEAD" });
      if (!verifyRes.ok) {
        throw new Error(`Server returned HTTP ${verifyRes.status} when accessing target file.`);
      }

      // Step 2: Trigger verified browser stream/blob download
      const downloadLink = document.createElement("a");
      downloadLink.href = job.download_url;
      downloadLink.download = job.filename || "";
      document.body.appendChild(downloadLink);
      downloadLink.click();
      document.body.removeChild(downloadLink);

      // Step 3: Check for subtitles & lyrics auxiliary download pills and non-blocking notices
      let hasAux = false;

      if (job.notice) {
        if (jobNoticeText && jobNoticeBanner) {
          jobNoticeText.textContent = job.notice;
          jobNoticeBanner.classList.remove("hidden");
          hasAux = true;
        }
      } else if (jobNoticeBanner) {
        jobNoticeBanner.classList.add("hidden");
      }

      if (job.has_subtitles && job.subtitle_url && btnSubtitlesDl) {
        btnSubtitlesDl.href = job.subtitle_url;
        btnSubtitlesDl.download = job.subtitle_filename || "subtitles.srt";
        btnSubtitlesDl.classList.remove("hidden");
        hasAux = true;
      } else if (btnSubtitlesDl) {
        btnSubtitlesDl.classList.add("hidden");
      }

      if (job.has_lyrics && job.lyrics_url && btnLyricsDl) {
        btnLyricsDl.href = job.lyrics_url;
        btnLyricsDl.download = job.lyrics_filename || "lyrics.lrc";
        btnLyricsDl.classList.remove("hidden");
        hasAux = true;
      } else if (btnLyricsDl) {
        btnLyricsDl.classList.add("hidden");
      }

      if (hasAux && auxiliarySection) {
        auxiliarySection.classList.remove("hidden");
      }

      // Step 4: Success state updates
      stageStatusText.textContent = `Completed! Saved as "${job.filename}" (${job.file_size})`;
      downloadBtn.innerHTML = `<span class="btn-text">✓ Download Finished!</span>`;
      downloadBtn.classList.add("btn-success");
      showAlert("Download Ready", `Your file "${job.filename}" (${job.file_size}) is ready and downloading.`, "success");

      setTimeout(() => {
        downloadBtn.disabled = false;
        downloadBtn.classList.remove("btn-success");
        downloadBtn.innerHTML = `<span class="btn-text">Download Another</span><span class="btn-icon-right">⬇</span>`;
      }, 3500);

    } catch (err) {
      handleDownloadFailed(`File readiness verification failed: ${err.message}`);
    }
  }

  // ── Download Failed Handler ──
  function handleDownloadFailed(errorMessage) {
    progressSection.classList.add("hidden");
    if (auxiliarySection) auxiliarySection.classList.add("hidden");
    downloadBtn.disabled = false;
    downloadBtn.classList.remove("btn-success");
    downloadBtn.innerHTML = `<span class="btn-text">Start Download</span><span class="btn-icon-right">⬇</span>`;

    showAlert("Download Failed", errorMessage, "error");
  }

  // ── Start Download Action ──
  downloadBtn.addEventListener("click", async () => {
    const url = urlInput.value.trim();

    if (!url) {
      showAlert("Missing URL", "Please paste a YouTube video or Shorts link first.", "warning");
      urlInput.focus();
      return;
    }

    if (!isValidYouTubeUrl(url)) {
      showAlert("Invalid URL", "Please enter a valid YouTube video or Shorts URL.", "warning");
      return;
    }

    hideAlert();
    downloadBtn.disabled = true;
    downloadBtn.innerHTML = `<span class="btn-text">Starting Download...</span>`;

    // Reset auxiliary section
    if (auxiliarySection) auxiliarySection.classList.add("hidden");
    if (jobNoticeBanner) jobNoticeBanner.classList.add("hidden");
    if (btnSubtitlesDl) btnSubtitlesDl.classList.add("hidden");
    if (btnLyricsDl) btnLyricsDl.classList.add("hidden");

    // Reset and show progress section
    progressSection.classList.remove("hidden");
    updateStageUI("init", 2);
    stageStatusText.textContent = "Connecting to download worker...";
    statSpeed.textContent = "--";
    statEta.textContent = "--";
    statState.textContent = "Queued";

    const payload = {
      url: url,
      format: currentFormat,
      quality: qualitySelect.value,
      download_subtitles: subtitlesCheck ? subtitlesCheck.checked : true,
      include_captions: subtitlesCheck ? subtitlesCheck.checked : true,
      subtitle_lang: subtitlesLang ? subtitlesLang.value : "en",
      download_lyrics: lyricsCheck ? lyricsCheck.checked : true
    };

    try {
      const res = await fetch("/api/download/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });

      const result = await res.json();
      if (!res.ok || !result.success) {
        throw new Error(result.error || "Could not start download task.");
      }

      activeJobId = result.job_id;
      pollStatus(activeJobId);

    } catch (err) {
      console.error("Start download error:", err);
      handleDownloadFailed(err.message);
    }
  });

  // ── Automatic Lifecycle Management (Heartbeat & Tab-Close Shutdown) ──
  // Unique client ID per tab session to support multiple concurrent tabs
  let clientId = sessionStorage.getItem("media_downloader_client_id");
  if (!clientId) {
    clientId = "client_" + Math.random().toString(36).substring(2, 11) + "_" + Date.now();
    sessionStorage.setItem("media_downloader_client_id", clientId);
  }

  // Notify backend immediately that tab is open (cancels any pending grace shutdown)
  function notifyTabOpened() {
    fetch("/api/tab-opened", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ client_id: clientId })
    }).catch(() => {});
  }

  function sendHeartbeat() {
    fetch("/api/heartbeat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ client_id: clientId })
    }).catch(() => {});
  }

  // Register tab open immediately on load and when restored from bfcache
  notifyTabOpened();
  window.addEventListener("pageshow", notifyTabOpened);

  // Periodic heartbeat every 2 seconds while active
  sendHeartbeat();
  setInterval(sendHeartbeat, 2000);

  // Send tab-closed signal when navigating away or closing window
  function notifyTabClosed() {
    const payload = JSON.stringify({ client_id: clientId });
    if (navigator.sendBeacon) {
      const blob = new Blob([payload], { type: "application/json" });
      navigator.sendBeacon("/api/tab-closed", blob);
    } else {
      fetch("/api/tab-closed", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: payload,
        keepalive: true
      }).catch(() => {});
    }
  }

  window.addEventListener("pagehide", notifyTabClosed);
  window.addEventListener("beforeunload", notifyTabClosed);

  // ── Register PWA Service Worker (Optional Polish) ──
  if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("/static/sw.js").catch(() => {});
    });
  }

  // Initialize
  populateQualities();
});
