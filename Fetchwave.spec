# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller spec file for Fetchwave application.
Run: pyinstaller Fetchwave.spec
"""

import sys
import os

block_cipher = None

a = Analysis(
    ['Fetchwave.py'],
    pathex=[],
    binaries=[('ffmpeg.exe', '.'), ('ffprobe.exe', '.')],
    datas=[('logo.png', '.')],  # Include logo image
    hiddenimports=[
        # Local modules
        'mp3',
        'mp4', 
        'mp4cc',
        
        # GUI
        'customtkinter',
        'tkinter',
        
        # YouTube downloader and dependencies
        'yt_dlp',
        'yt_dlp.extractor',
        'yt_dlp.utils',
        'yt_dlp.postprocessor',
        'yt_dlp.downloader',
        
        # Audio metadata
        'mutagen',
        'mutagen.id3',
        'mutagen.mp3',
        'mutagen.easyid3',
        
        # Image processing
        'PIL',
        'PIL.Image',
        'PIL.PngImagePlugin',
        
        # HTTP requests
        'requests',
        'urllib3',
        'certifi',
        'chardet',
        'idna',
        
        # Encoding/decoding
        'encodings',
        'encodings.utf_8',
        
        # Standard library modules that might be missed
        'json',
        'urllib',
        'urllib.parse',
        'urllib.request',
        'ssl',
        'socket',
        'threading',
        'queue',
        're',
        'html',
        'html.parser',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='Fetchwave',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # No console window for GUI app
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='logo.ico',  # Set to 'logo.ico' for branding
)
