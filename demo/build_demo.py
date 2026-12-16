"""
Build the static GitHub Pages demo of Fetchwave.

It takes the real interface (templates/index.html + static/) and swaps the
Flask backend for demo/mock-api.js, which simulates the API in the browser.
No media is ever downloaded by the demo.

Usage:
    python demo/build_demo.py            # writes ./_site
    python demo/build_demo.py out_dir
"""

import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "_site"

BANNER = """
  <!-- Demo Mode banner (added by demo/build_demo.py) -->
  <style>
    .demo-ribbon{position:fixed;top:0;left:0;right:0;z-index:999;display:flex;gap:10px;align-items:center;justify-content:center;flex-wrap:wrap;
      padding:8px 14px;font:600 13px/1.4 var(--font-sans);color:#fff;
      background:linear-gradient(90deg,#e50914,#ff6a3d,#e50914);background-size:200% 100%;animation:demoShift 6s linear infinite;
      box-shadow:0 6px 24px rgba(229,9,20,.35)}
    .demo-ribbon a{color:#fff;text-decoration:underline;text-underline-offset:3px}
    .demo-chips{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
    .demo-chip{cursor:pointer;border:1px solid var(--border-color);background:var(--surface-2);color:var(--text-muted);
      border-radius:9999px;padding:5px 12px;font:500 12px var(--font-sans);transition:all .2s}
    .demo-chip:hover{color:#fff;border-color:var(--primary);background:var(--primary-subtle)}
    body{padding-top:56px}
    @keyframes demoShift{to{background-position:-200% 0}}
  </style>
  <div class="demo-ribbon">
    <span>🎭 DEMO MODE: the backend is simulated in your browser. Nothing is downloaded from YouTube.</span>
    <a href="https://github.com/Prajin19/Fetchwave#-quick-start" target="_blank" rel="noopener">Run it locally →</a>
  </div>
"""

CHIPS = """
        <div class="demo-chips" id="demo-chips">
          <button type="button" class="demo-chip" data-url="https://www.youtube.com/watch?v=demo4Kclip">🎬 Try a video</button>
          <button type="button" class="demo-chip" data-url="https://music.youtube.com/watch?v=demoTrack01">🎵 Try a music track</button>
          <button type="button" class="demo-chip" data-url="https://youtube.com/shorts/demoShort9">⚡ Try a Short</button>
        </div>
        <script>
          document.addEventListener("click", function (e) {
            var chip = e.target.closest(".demo-chip");
            if (!chip) return;
            var input = document.getElementById("video-url");
            input.value = chip.dataset.url;
            input.dispatchEvent(new Event("input", { bubbles: true }));
          });
        </script>
"""


def build() -> None:
    html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")

    # Resolve the only Jinja block: show a "Demo Mode" status pill.
    html = re.sub(
        r"\{% if ffmpeg_detected %\}.*?\{% endif %\}",
        '<div class="status-pill status-ready" title="Simulated backend"><span class="dot"></span> Demo Mode</div>',
        html,
        flags=re.S,
    )
    if "{%" in html or "{{" in html:
        raise SystemExit("Unhandled Jinja syntax in templates/index.html")

    # Absolute /static/ paths -> relative, so the site works under /<repo>/.
    html = html.replace('"/static/', '"static/')
    # The PWA manifest's start_url is "/", which is wrong on a project page.
    html = re.sub(r'\s*<link rel="manifest"[^>]*>', "", html)

    html = html.replace("<body>", "<body>" + BANNER, 1)
    html = html.replace(
        "Supports YouTube Music, Videos, Shorts & Playlists\n        </div>",
        "Supports YouTube Music, Videos, Shorts & Playlists\n        </div>" + CHIPS,
        1,
    )
    html = html.replace(
        '<script src="static/js/app.js"></script>',
        '<script src="mock-api.js"></script>\n  <script src="static/js/app.js"></script>',
        1,
    )
    if "mock-api.js" not in html:
        raise SystemExit("Could not inject mock-api.js")

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    shutil.copytree(ROOT / "static", OUT / "static", ignore=shutil.ignore_patterns("sw.js", "manifest.json"))
    shutil.copy2(ROOT / "demo" / "mock-api.js", OUT / "mock-api.js")
    (OUT / "index.html").write_text(html, encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    print(f"Demo built in {OUT}")


if __name__ == "__main__":
    build()
