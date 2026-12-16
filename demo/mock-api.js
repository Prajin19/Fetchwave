/**
 * Fetchwave — Demo Mode mock backend.
 *
 * Loaded before static/js/app.js on the GitHub Pages demo. It intercepts the
 * app's calls to the Flask API and answers them with simulated data, so the
 * real interface can be tried in the browser without a server.
 *
 * Nothing is fetched from YouTube and no media is downloaded: the "file" you
 * get at the end is a small text receipt describing what the real app would
 * have produced.
 */
(function () {
  "use strict";

  const realFetch = window.fetch.bind(window);
  const jobs = {};

  const json = (body, status = 200) =>
    new Response(JSON.stringify(body), {
      status,
      headers: { "Content-Type": "application/json" },
    });

  const delay = (ms) => new Promise((r) => setTimeout(r, ms));

  // Deterministic pseudo-random from a string, so the same link gives the same preview.
  function hash(str) {
    let h = 2166136261;
    for (let i = 0; i < str.length; i++) {
      h ^= str.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return h >>> 0;
  }

  function videoId(url) {
    try {
      const u = new URL(url.startsWith("http") ? url : "https://" + url);
      if (u.hostname === "youtu.be") return u.pathname.slice(1) || "demo";
      if (u.pathname.startsWith("/shorts/")) return u.pathname.split("/")[2] || "demo";
      return u.searchParams.get("v") || u.searchParams.get("list") || "demo";
    } catch (e) {
      return "demo";
    }
  }

  // Generated thumbnail (SVG data URI) — no third-party images are loaded.
  function thumbnail(seed, title) {
    const hue = seed % 360;
    const hue2 = (hue + 60) % 360;
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="640" height="360" viewBox="0 0 640 360">
      <defs>
        <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" stop-color="hsl(${hue},70%,22%)"/>
          <stop offset="1" stop-color="hsl(${hue2},80%,45%)"/>
        </linearGradient>
      </defs>
      <rect width="640" height="360" fill="url(#g)"/>
      <circle cx="520" cy="80" r="140" fill="#fff" opacity=".06"/>
      <circle cx="90" cy="320" r="110" fill="#fff" opacity=".05"/>
      <g transform="translate(320 160)">
        <circle r="46" fill="#e50914"/>
        <path d="M-14 -22 L24 0 L-14 22 Z" fill="#fff"/>
      </g>
      <text x="320" y="262" text-anchor="middle" font-family="Segoe UI, sans-serif" font-size="24" font-weight="700" fill="#fff">${title}</text>
      <text x="320" y="294" text-anchor="middle" font-family="Segoe UI, sans-serif" font-size="14" fill="#fff" opacity=".7">DEMO PREVIEW</text>
    </svg>`;
    return "data:image/svg+xml;charset=utf-8," + encodeURIComponent(svg);
  }

  const TITLES = [
    "Midnight Drive — Synthwave Mix",
    "Building a Flask App in 10 Minutes",
    "Lo-Fi Beats to Code To",
    "Mountain Timelapse in 4K",
    "The Science of Sound Waves",
    "Acoustic Session — Live Take",
  ];
  const CHANNELS = ["Demo Studio", "Sample Channel", "Open Media Lab", "Creative Commons Hub"];

  function metadata(url) {
    const id = videoId(url);
    const seed = hash(id);
    const isMusic = /music\.youtube\.com/i.test(url);
    const title = TITLES[seed % TITLES.length];
    const seconds = 95 + (seed % 540);
    const mm = String(Math.floor(seconds / 60)).padStart(2, "0");
    const ss = String(seconds % 60).padStart(2, "0");
    const maxRes = [2160, 1440, 1080, 720][seed % 4];
    const allRes = [
      { id: "2160p", label: "2160p (4K Ultra HD)", h: 2160 },
      { id: "1440p", label: "1440p (2K QHD)", h: 1440 },
      { id: "1080p", label: "1080p (Full HD)", h: 1080 },
      { id: "720p", label: "720p (HD)", h: 720 },
      { id: "480p", label: "480p (SD)", h: 480 },
      { id: "360p", label: "360p", h: 360 },
    ];
    return {
      id,
      title,
      channel: CHANNELS[seed % CHANNELS.length],
      artist: CHANNELS[seed % CHANNELS.length],
      thumbnail: thumbnail(seed, title),
      duration: seconds,
      duration_formatted: `${mm}:${ss}`,
      view_count: 10000 + (seed % 9000000),
      is_music: isMusic,
      video_qualities: allRes.filter((r) => r.h <= maxRes).map(({ id, label }) => ({ id, label })),
      audio_qualities: [
        { id: "320", label: "320 kbps (Ultra High)" },
        { id: "256", label: "256 kbps (High Quality)" },
        { id: "192", label: "192 kbps (Standard)" },
        { id: "128", label: "128 kbps (Compact)" },
      ],
      _sizeMb: 4 + (seed % 120),
    };
  }

  function blobUrl(text, type = "text/plain") {
    return URL.createObjectURL(new Blob([text], { type }));
  }

  function safeName(s) {
    return s.replace(/[^\w\- ]+/g, "").replace(/\s+/g, " ").trim();
  }

  // Simulated job timeline, advanced on every status poll.
  function jobSnapshot(job) {
    const elapsed = (Date.now() - job.started) / 1000;
    const total = job.format === "mp3" ? 7 : 9; // seconds the fake job takes
    const t = Math.min(elapsed / total, 1);

    if (t < 0.1) {
      return { status: "running", stage: "init", progress: 3 + t * 40, stage_message: "Resolving streams & signatures..." };
    }
    if (t < 0.72) {
      const p = 8 + ((t - 0.1) / 0.62) * 80;
      const mbps = (6 + Math.sin(elapsed * 2.3) * 2.5 + (job.seed % 5)).toFixed(1);
      const left = Math.max(1, Math.round(total * (0.72 - t)));
      return {
        status: "running",
        stage: "downloading",
        progress: p,
        speed: `${mbps} MiB/s`,
        eta: `00:0${Math.min(left, 9)}`,
        stage_message: job.format === "mp3" ? "Downloading best audio stream..." : `Downloading ${job.quality} video + audio streams...`,
      };
    }
    if (t < 1) {
      return {
        status: "running",
        stage: "converting",
        progress: 88 + ((t - 0.72) / 0.28) * 11,
        speed: "--",
        eta: "--",
        stage_message:
          job.format === "mp3"
            ? `FFmpeg: encoding ${job.quality} kbps MP3 & embedding ID3 / album art...`
            : "FFmpeg: merging streams" + (job.subs ? " & muxing mov_text subtitles..." : "..."),
      };
    }
    return finishedJob(job);
  }

  function finishedJob(job) {
    if (job.final) return job.final;
    const m = job.meta;
    const ext = job.format;
    const filename = `${safeName(m.title)} [${m.id}].${ext}`;
    const size = job.format === "mp3" ? (m.duration * (Number(job.quality) || 320) / 8 / 1024).toFixed(1) : m._sizeMb.toFixed(1);

    const receipt = [
      "Fetchwave — Demo Mode receipt",
      "==========================",
      "",
      "This is a simulated download from the GitHub Pages demo.",
      "No media was fetched from YouTube and no file was converted.",
      "",
      `Requested URL : ${job.url}`,
      `Format        : ${ext.toUpperCase()}`,
      `Quality       : ${job.quality}${ext === "mp3" ? " kbps" : ""}`,
      `Would save as : ${filename} (~${size} MB)`,
      "",
      "Run Fetchwave locally (python app.py) to use the real downloader.",
      "Only download content you own or have permission to download.",
      "",
    ].join("\n");

    const final = {
      status: "ready",
      stage: "ready",
      progress: 100,
      speed: "--",
      eta: "00:00",
      stage_message: "Done",
      filename: filename.replace(/\.(mp3|mp4)$/, ".demo.txt"),
      file_size: `${size} MB (simulated)`,
      download_url: blobUrl(receipt),
      notice: "Demo Mode: you received a text receipt instead of a media file. Run the app locally for real downloads.",
    };

    if (ext === "mp4" && job.subs) {
      final.has_subtitles = true;
      final.subtitle_filename = `${safeName(m.title)}.${job.lang}.srt`;
      final.subtitle_url = blobUrl(
        "1\n00:00:00,000 --> 00:00:03,000\n[Demo subtitle] Welcome to the Fetchwave demo.\n\n" +
          "2\n00:00:03,000 --> 00:00:06,500\n[Demo subtitle] Real subtitles are embedded as mov_text.\n"
      );
    }
    if (ext === "mp3" && job.lyrics) {
      final.has_lyrics = true;
      final.lyrics_filename = `${safeName(m.title)}.lrc`;
      final.lyrics_url = blobUrl(
        "[ti:" + m.title + "]\n[ar:" + m.channel + "]\n[00:00.00]♪ (demo placeholder line one)\n[00:04.50]♪ (demo placeholder line two)\n"
      );
    }
    job.final = final;
    return final;
  }

  window.fetch = async function (input, init = {}) {
    const url = typeof input === "string" ? input : input.url;
    const method = (init.method || "GET").toUpperCase();

    // Blob "files" produced by the demo — answer the app's HEAD integrity check.
    if (url.startsWith("blob:") && method === "HEAD") {
      return new Response(null, { status: 200 });
    }

    let path;
    try {
      path = new URL(url, location.href).pathname;
    } catch (e) {
      return realFetch(input, init);
    }
    const body = init.body && typeof init.body === "string" ? JSON.parse(init.body) : {};

    if (path.endsWith("/api/info")) {
      await delay(650 + Math.random() * 500);
      if (!body.url) return json({ success: false, error: "Please provide a YouTube video URL." }, 400);
      return json({ success: true, data: metadata(body.url) });
    }

    if (path.endsWith("/api/download/start")) {
      await delay(300);
      const id = "demo_" + Math.random().toString(36).slice(2, 10);
      jobs[id] = {
        url: body.url,
        format: body.format,
        quality: body.quality,
        subs: !!body.download_subtitles,
        lang: body.subtitle_lang || "en",
        lyrics: !!body.download_lyrics,
        meta: metadata(body.url),
        seed: hash(body.url || ""),
        started: Date.now(),
      };
      return json({ success: true, job_id: id });
    }

    const statusMatch = path.match(/\/api\/download\/status\/([\w-]+)$/);
    if (statusMatch) {
      const job = jobs[statusMatch[1]];
      if (!job) return json({ success: false, error: "Job not found or expired." }, 404);
      return json({ success: true, job: jobSnapshot(job) });
    }

    if (/\/api\/(heartbeat|tab-opened|tab-closed|shutdown|health)$/.test(path)) {
      return json({ success: true, demo: true });
    }

    return realFetch(input, init);
  };

  // sendBeacon is used on tab close — keep it quiet in the demo.
  if (navigator.sendBeacon) {
    const realBeacon = navigator.sendBeacon.bind(navigator);
    navigator.sendBeacon = (u, d) => (/\/api\//.test(String(u)) ? true : realBeacon(u, d));
  }
})();
