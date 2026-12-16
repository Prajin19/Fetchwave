#!/usr/bin/env python
"""Setup script for Fetchwave application."""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="Fetchwave",
    version="1.0.0",
    author="Your Name",
    description="A YouTube downloader with GUI support for MP3 and MP4",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/Prajin19/Fetchwave",
    py_modules=["Fetchwave", "mp3", "mp4", "mp4cc"],
    python_requires=">=3.8",
    install_requires=[
        "customtkinter>=5.2.0",
        "yt-dlp>=2024.01.01",
        "requests>=2.31.0",
        "mutagen>=1.46.0",
        "Pillow>=10.0.0",
    ],
    entry_points={
        "console_scripts": [
            "fetchwave=Fetchwave:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
)
