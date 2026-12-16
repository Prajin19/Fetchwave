import customtkinter as ctk
from tkinter import messagebox
import threading
import shutil
import socket
import re
import mp3
import mp4
import os
import sys

def resource_path(relative_path):
    """ Get absolute path to resource, works for dev and for PyInstaller """
    if hasattr(sys, '_MEIPASS'):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.abspath("."), relative_path)

# ── Theme ─────────────────────────────────────────────────────────────────────
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

# ── Palette ───────────────────────────────────────────────────────────────────
C = {
    "bg":        "#0d0d14",
    "surface":   "#16161f",
    "surface2":  "#1e1e2a",
    "border":    "#2a2a3d",
    "accent":    "#B80505",
    "accent_dk": "#B80505",
    "accent_lo": "#2d1219",
    "text":      "#eeeef5",
    "muted":     "#6b6b8a",
    "green":     "#009de0",
    "warn":      "#f5a623",
}


# ── Error classifier ──────────────────────────────────────────────────────────

def classify_error(exc: Exception) -> tuple[str, str]:
    """
    Returns (title, message) for a user-friendly error dialog.
    Inspects the exception type and message to identify the exact failure.
    """
    msg = str(exc).lower()

    # ── No internet ───────────────────────────────────────────────────────────
    if isinstance(exc, (socket.gaierror, socket.timeout, OSError)) and any(
        k in msg for k in ("network", "getaddrinfo", "nodename", "timed out", "connection")
    ):
        return (
            "No Internet Connection",
            "Could not reach YouTube.\n\nCheck your network connection and try again."
        )

    # Catch yt-dlp network errors too
    if any(k in msg for k in ("urlopen error", "network is unreachable", "failed to resolve",
                               "connection refused", "connection reset", "errno 11001",
                               "errno -2", "errno -3")):
        return (
            "No Internet Connection",
            "Could not reach YouTube.\n\nCheck your network connection and try again."
        )

    # ── Invalid / unsupported URL ─────────────────────────────────────────────
    if any(k in msg for k in ("is not a valid url", "unsupported url", "no video formats",
                               "unable to extract", "video unavailable")):
        return (
            "Invalid URL",
            "That doesn't look like a valid YouTube URL.\n\n"
            "Make sure you copied the full link, e.g.:\n"
            "https://youtube.com/watch?v=XXXXXXXXXXX"
        )

    # ── Private video ─────────────────────────────────────────────────────────
    if any(k in msg for k in ("private video", "this video is private",
                               "sign in", "members-only")):
        return (
            "Private Video",
            "This video is private and cannot be downloaded.\n\n"
            "Only the video owner can access it."
        )

    # ── Age restricted ────────────────────────────────────────────────────────
    if any(k in msg for k in ("age-restricted", "age restricted", "confirm your age",
                               "inappropriate for some users", "age_verification")):
        return (
            "Age-Restricted Video",
            "This video is age-restricted.\n\n"
            "yt-dlp cannot download it without authentication.\n"
            "Try adding cookies via yt-dlp's --cookies option."
        )

    # ── FFmpeg missing ────────────────────────────────────────────────────────
    if any(k in msg for k in ("ffmpeg", "ffprobe", "postprocessing", "merger")):
        return (
            "FFmpeg Not Found",
            "FFmpeg is required but wasn't found on your system.\n\n"
            "Install it and make sure it's added to PATH:\n"
            "https://ffmpeg.org/download.html"
        )

    # ── Disk full ─────────────────────────────────────────────────────────────
    if any(k in msg for k in ("no space left", "disk full", "not enough space",
                               "errno 28", "oserror: [errno 28")):
        return (
            "Disk Full",
            "Your drive has run out of space.\n\n"
            "Free up some disk space and try again."
        )

    # ── yt-dlp outdated ───────────────────────────────────────────────────────
    if any(k in msg for k in ("update", "outdated", "youtube has blocked",
                               "http error 403", "sign in to confirm",
                               "this content isn't available", "nsig extraction failed",
                               "unable to decrypt")):
        return (
            "yt-dlp Outdated",
            "YouTube has changed its format and your yt-dlp version is out of date.\n\n"
            "Run this command to fix it:\n\n"
            "pip install yt-dlp --upgrade"
        )

    # ── Fallback ──────────────────────────────────────────────────────────────
    return (
        "Download Failed",
        f"An unexpected error occurred:\n\n{str(exc)}"
    )


# ── Pre-flight checks ─────────────────────────────────────────────────────────

def check_internet() -> bool:
    try:
        socket.setdefaulttimeout(5)
        socket.getaddrinfo("youtube.com", 443)
        return True
    except Exception:
        return False


def check_ffmpeg() -> bool:
    if hasattr(sys, '_MEIPASS'):
        if os.path.exists(os.path.join(sys._MEIPASS, "ffmpeg.exe")):
            return True
    return shutil.which("ffmpeg") is not None


def is_valid_youtube_url(url: str) -> bool:
    pattern = re.compile(
        r"(https?://)?(www\.)?"
        r"(youtube\.com/(watch\?v=|shorts/|playlist\?list=)|youtu\.be/)"
        r"[\w\-]+"
    )
    return bool(pattern.search(url))


# ─────────────────────────────────────────────────────────────────────────────
# APP
# ─────────────────────────────────────────────────────────────────────────────

class FetchwaveApp(ctk.CTk):

    def __init__(self):
        super().__init__()
        self.title("Fetchwave")
        self.geometry("480x560")
        self.resizable(False, False)
        self.configure(fg_color=C["bg"])
        self._build_ui()
        self.bind("<FocusIn>", self._auto_paste_url)

    # ── BUILD UI ──────────────────────────────────────────────────────────────

    def _build_ui(self):

        # ── Header ────────────────────────────────────────────────────────────
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=32, pady=(30, 0))

        try:
            from PIL import Image
            raw = Image.open(resource_path("logo.png")).convert("RGBA")
            logo_ctk = ctk.CTkImage(light_image=raw, dark_image=raw, size=(44, 44))
            ctk.CTkLabel(header, image=logo_ctk, text="").pack(side="left")
        except Exception:
            pill = ctk.CTkFrame(header, fg_color=C["accent"], corner_radius=8, width=44, height=44)
            pill.pack(side="left")
            pill.pack_propagate(False)
            ctk.CTkLabel(pill, text="▶", font=ctk.CTkFont("Segoe UI", 20, "bold"), text_color="white").place(relx=0.5, rely=0.5, anchor="center")

        title_block = ctk.CTkFrame(header, fg_color="transparent")
        title_block.pack(side="left", padx=(12, 0))
        ctk.CTkLabel(title_block, text="Fetchwave", font=ctk.CTkFont("Segoe UI", 22, "bold"), text_color=C["text"], anchor="w").pack(anchor="w")
        ctk.CTkLabel(title_block, text="YouTube Downloader", font=ctk.CTkFont("Segoe UI", 11), text_color=C["muted"], anchor="w").pack(anchor="w")

        # ── Divider ───────────────────────────────────────────────────────────
        ctk.CTkFrame(self, fg_color=C["border"], height=1, corner_radius=0).pack(fill="x", padx=32, pady=(20, 0))

        # ── Card ──────────────────────────────────────────────────────────────
        card = ctk.CTkFrame(self, fg_color=C["surface"], corner_radius=16, border_width=1, border_color=C["border"])
        card.pack(fill="both", padx=32, pady=20)

        inner = ctk.CTkFrame(card, fg_color="transparent")
        inner.pack(fill="both", padx=24, pady=24)

        # URL label row
        url_label_row = ctk.CTkFrame(inner, fg_color="transparent")
        url_label_row.pack(fill="x")
        ctk.CTkLabel(url_label_row, text="PASTE URL", font=ctk.CTkFont("Segoe UI", 9, "bold"), text_color=C["muted"], anchor="w").pack(side="left")
        self.clip_hint = ctk.CTkLabel(url_label_row, text="", font=ctk.CTkFont("Segoe UI", 9), text_color=C["accent"], anchor="e")
        self.clip_hint.pack(side="right")

        # URL entry
        self.url_entry = ctk.CTkEntry(
            inner,
            placeholder_text="https://youtube.com/watch?v=...",
            font=ctk.CTkFont("Segoe UI", 12),
            fg_color=C["surface2"],
            border_color=C["border"],
            border_width=1,
            text_color=C["text"],
            placeholder_text_color=C["muted"],
            corner_radius=10,
            height=44,
        )
        self.url_entry.pack(fill="x", pady=(6, 20))
        self.url_entry.bind("<FocusIn>",    lambda e: self.url_entry.configure(border_color=C["accent"]))
        self.url_entry.bind("<FocusOut>",   lambda e: self.url_entry.configure(border_color=C["border"]))
        self.url_entry.bind("<Control-z>",  lambda e: self._clear_url())

        # Format label
        ctk.CTkLabel(inner, text="FORMAT", font=ctk.CTkFont("Segoe UI", 9, "bold"), text_color=C["muted"], anchor="w").pack(anchor="w")

        # Format toggle
        fmt_row = ctk.CTkFrame(inner, fg_color="transparent")
        fmt_row.pack(fill="x", pady=(6, 0))
        self.mode = ctk.StringVar(value="mp4")
        self._fmt_btns = {}

        for col, (value, icon, label, sub) in enumerate([
            ("mp4", "▶", "MP4 Video",  "H.264 · Best quality"),
            ("mp3", "♪", "MP3 Audio",  "320 kbps · AAC"),
        ]):
            fmt_row.columnconfigure(col, weight=1)
            btn = ctk.CTkButton(
                fmt_row,
                text=f" {icon}  {label}\n{sub}",
                font=ctk.CTkFont("Segoe UI", 11, "bold"),
                corner_radius=10,
                height=60,
                cursor="hand2",
                command=lambda v=value: self._select_format(v),
            )
            btn.grid(row=0, column=col, padx=(0, 8) if col == 0 else (0, 0), sticky="ew")
            self._fmt_btns[value] = btn

        self._select_format("mp4")

        self.lyrics_var = ctk.BooleanVar(value=True)
        self.lyrics_chk = ctk.CTkCheckBox(
            inner,
            text="Download Lyrics / Subtitles (if available)",
            variable=self.lyrics_var,
            font=ctk.CTkFont("Segoe UI", 11),
            text_color=C["text"],
            fg_color=C["accent"],
            hover_color=C["accent_dk"],
            border_color=C["border"],
        )
        self.lyrics_chk.pack(anchor="w", pady=(12, 0), padx=4)

        # ── Progress section (hidden until download starts) ────────────────────
        self.progress_frame = ctk.CTkFrame(inner, fg_color="transparent")

        status_row = ctk.CTkFrame(self.progress_frame, fg_color="transparent")
        status_row.pack(fill="x", pady=(18, 4))

        self.status_label = ctk.CTkLabel(
            status_row, text="",
            font=ctk.CTkFont("Segoe UI", 10),
            text_color=C["muted"], anchor="w",
        )
        self.status_label.pack(side="left")

        self.pct_label = ctk.CTkLabel(
            status_row, text="",
            font=ctk.CTkFont("Segoe UI", 10, "bold"),
            text_color=C["accent"], anchor="e",
        )
        self.pct_label.pack(side="right")

        self.progress_bar = ctk.CTkProgressBar(
            self.progress_frame,
            mode="determinate",
            corner_radius=4,
            height=8,
            fg_color=C["surface2"],
            progress_color=C["accent"],
        )
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x")

        # ── Download button ────────────────────────────────────────────────────
        self.download_btn = ctk.CTkButton(
            inner,
            text="Download",
            font=ctk.CTkFont("Segoe UI", 13, "bold"),
            fg_color=C["accent"],
            hover_color=C["accent_dk"],
            text_color="white",
            corner_radius=10,
            height=48,
            cursor="hand2",
            command=self.start_download,
        )
        self.download_btn.pack(fill="x", pady=(20, 0))

        # ── Footer ────────────────────────────────────────────────────────────
        ctk.CTkLabel(
            self,
            text="For personal use only  ·  Respect copyright laws",
            font=ctk.CTkFont("Segoe UI", 9),
            text_color=C["muted"],
        ).pack(pady=(0, 16))

    # ── URL HELPERS ───────────────────────────────────────────────────────────

    def _clear_url(self):
        self.url_entry.delete(0, "end")

    def _auto_paste_url(self, event=None):
        if event and event.widget is not self:
            return
        try:
            clip = self.clipboard_get().strip()
        except Exception:
            return
        if any(k in clip for k in ("youtube.com/watch", "youtu.be/", "youtube.com/shorts")):
            if not self.url_entry.get().strip():
                self.url_entry.insert(0, clip)
                self.clip_hint.configure(text="⟵ pasted from clipboard")
                self.after(3000, lambda: self.clip_hint.configure(text=""))

    # ── FORMAT TOGGLE ─────────────────────────────────────────────────────────

    def _select_format(self, value):
        self.mode.set(value)
        for v, btn in self._fmt_btns.items():
            if v == value:
                btn.configure(fg_color=C["accent_lo"], hover_color=C["accent_lo"],
                              border_width=1, border_color=C["accent"], text_color=C["accent"])
            else:
                btn.configure(fg_color=C["surface2"], hover_color=C["border"],
                              border_width=1, border_color=C["border"], text_color=C["muted"])

    # ── PROGRESS ──────────────────────────────────────────────────────────────

    def _show_progress(self, msg="Preparing…"):
        self.progress_bar.set(0)
        self.status_label.configure(text=msg)
        self.pct_label.configure(text="")
        self.progress_frame.pack(fill="x")
        self.geometry("480x630")

    def _hide_progress(self):
        self.progress_frame.pack_forget()
        self.geometry("480x560")

    def _on_progress(self, percent: float):
        self.after(0, lambda p=percent: self._apply_progress(p))

    def _apply_progress(self, percent: float):
        self.progress_bar.set(percent / 100)
        self.status_label.configure(text="Downloading…")
        self.pct_label.configure(text=f"{percent:.1f}%")

    # ── DOWNLOAD FLOW ─────────────────────────────────────────────────────────

    def start_download(self):
        url = self.url_entry.get().strip()

        # ── Pre-flight checks (instant, on main thread) ────────────────────────
        if not url:
            messagebox.showerror("Missing URL", "Please paste a YouTube URL first.")
            return

        if not is_valid_youtube_url(url):
            messagebox.showerror(
                "Invalid URL",
                "That doesn't look like a valid YouTube URL.\n\n"
                "Make sure you copied the full link, e.g.:\n"
                "https://youtube.com/watch?v=XXXXXXXXXXX"
            )
            return

        if not check_internet():
            messagebox.showerror(
                "No Internet Connection",
                "Could not reach YouTube.\n\nCheck your network connection and try again."
            )
            return

        if not check_ffmpeg():
            messagebox.showerror(
                "FFmpeg Not Found",
                "FFmpeg is required but wasn't found on your system.\n\n"
                "Install it and make sure it's added to PATH:\n"
                "https://ffmpeg.org/download.html"
            )
            return

        self.download_btn.configure(state="disabled", text="Downloading…")
        self._show_progress("Starting download…")

        self.after(
            120,
            lambda: threading.Thread(
                target=self._run_download, args=(url,), daemon=True
            ).start(),
        )

    def _run_download(self, url):
        try:
            dl_lyrics = self.lyrics_var.get()
            if self.mode.get() == "mp4":
                mp4.download_youtube_mp4(url, progress_callback=self._on_progress, download_lyrics=dl_lyrics)
            else:
                mp3.download_youtube_full(url, progress_callback=self._on_progress, download_lyrics=dl_lyrics)

            self.after(0, self._on_success)

        except Exception as e:
            title, message = classify_error(e)
            self.after(0, lambda t=title, m=message: self._on_error(t, m))

    def _on_success(self):
        self._hide_progress()
        self._clear_url()
        self.download_btn.configure(
            state="normal",
            fg_color=C["green"],
            hover_color=C["green"],
            text="✓  Done!",
        )
        self.after(2200, lambda: self.download_btn.configure(
            fg_color=C["accent"], hover_color=C["accent_dk"], text="Download"
        ))
        messagebox.showinfo("Done", "Download completed successfully!")

    def _on_error(self, title: str, message: str):
        self._hide_progress()
        self.download_btn.configure(state="normal", text="Download")
        messagebox.showerror(title, message)


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = FetchwaveApp()
    app.mainloop()