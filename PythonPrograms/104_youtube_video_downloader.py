#!/usr/bin/env python3
"""
YouTube Video Downloader using pytube
Download videos, audio, or entire playlists. Pick quality.
Usage: python yt_downloader.py
"""

import os
import sys
import argparse
from pytube import YouTube, Playlist
from pytube.exceptions import RegexMatchError, VideoUnavailable

# === CONFIG ===
SAVE_FOLDER = "downloads"
DEFAULT_RES = "720p" # 720p, 1080p, 480p, highest, lowest
# === END CONFIG ===

def setup_folder():
    if not os.path.exists(SAVE_FOLDER):
        os.makedirs(SAVE_FOLDER)
        print(f"Created folder: {SAVE_FOLDER}")

def sanitize_filename(name):
    """Remove invalid filename characters"""
    invalid = '<>:"/\\|?*'
    for char in invalid:
        name = name.replace(char, "")
    return name[:150] # YouTube titles can be crazy long

def download_video(url, res=DEFAULT_RES, audio_only=False, output_path=SAVE_FOLDER):
    try:
        yt = YouTube(url, on_progress_callback=on_progress)

        print(f"\nTitle: {yt.title}")
        print(f"Channel: {yt.author}")
        print(f"Length: {yt.length // 60}m {yt.length % 60}s")
        print(f"Views: {yt.views:,}")

        if audio_only:
            stream = yt.streams.get_audio_only()
            if not stream:
                print("No audio stream found")
                return False
            print(f"Downloading audio: {stream.abr} {stream.mime_type}")
            filename = sanitize_filename(yt.title) + ".mp3"
        else:
            # Get video stream
            if res == "highest":
                stream = yt.streams.get_highest_resolution()
            elif res == "lowest":
                stream = yt.streams.get_lowest_resolution()
            else:
                stream = yt.streams.filter(progressive=True, file_extension="mp4", res=res).first()
                if not stream: # Fallback if exact res not found
                    print(f"{res} not available. Getting highest progressive...")
                    stream = yt.streams.filter(progressive=True, file_extension="mp4").order_by("resolution").desc().first()

            if not stream:
                print("No suitable video stream found")
                return False

            print(f"Downloading video: {stream.resolution} {stream.fps}fps {stream.mime_type}")
            filename = sanitize_filename(yt.title) + ".mp4"

        filepath = os.path.join(output_path, filename)
        stream.download(output_path=output_path, filename=filename)
        size_mb = os.path.getsize(filepath) / 1024 / 1024
        print(f"Saved: {filename} ({size_mb:.1f} MB)")
        return True

    except VideoUnavailable:
        print(f"ERROR: Video unavailable or private")
    except RegexMatchError:
        print(f"ERROR: Invalid YouTube URL")
    except Exception as e:
        print(f"ERROR: {e}")
    return False

def download_playlist(url, res=DEFAULT_RES, audio_only=False):
    try:
        pl = Playlist(url)
        print(f"\nPlaylist: {pl.title}")
        print(f"Videos: {len(pl.video_urls)}")
        print(f"Owner: {pl.owner}\n")

        folder_name = sanitize_filename(pl.title)
        playlist_path = os.path.join(SAVE_FOLDER, folder_name)
        if not os.path.exists(playlist_path):
            os.makedirs(playlist_path)

        success = 0
        for i, video_url in enumerate(pl.video_urls, 1):
            print(f"[{i}/{len(pl.video_urls)}]")
            if download_video(video_url, res, audio_only, playlist_path):
                success += 1
            print("-" * 50)

        print(f"\nPlaylist done: {success}/{len(pl.video_urls)} downloaded")

    except Exception as e:
        print(f"Playlist ERROR: {e}")

def on_progress(stream, chunk, bytes_remaining):
    """Progress bar callback"""
    total = stream.filesize
    downloaded = total - bytes_remaining
    percent = downloaded / total * 100
    bar_len = 30
    filled = int(bar_len * downloaded // total)
    bar = "█" * filled + "-" * (bar_len - filled)
    sys.stdout.write(f"\r|{bar}| {percent:.1f}% ")
    sys.stdout.flush()

def list_streams(url):
    """Show all available streams for a video"""
    try:
        yt = YouTube(url)
        print(f"\nAvailable streams for: {yt.title}\n")
        print(f"{'itag':<6} {'res':<10} {'fps':<5} {'type':<12} {'size':<10} {'progressive'}")
        print("-" * 70)
        for s in yt.streams.filter(file_extension="mp4").order_by("resolution").desc():
            size = f"{s.filesize / 1024 / 1024:.1f}MB" if s.filesize else "N/A"
            prog = "Yes" if s.is_progressive else "No"
            fps = s.fps if s.fps else "-"
            print(f"{s.itag:<6} {s.resolution or s.abr:<10} {fps:<5} {s.type:<12} {size:<10} {prog}")
    except Exception as e:
        print(f"ERROR: {e}")

def main():
    parser = argparse.ArgumentParser(description="YouTube Downloader")
    parser.add_argument("url", nargs="?", help="YouTube video or playlist URL")
    parser.add_argument("-r", "--res", default=DEFAULT_RES, help="Resolution: 1080p,720p,480p,highest,lowest")
    parser.add_argument("-a", "--audio", action="store_true", help="Audio only")
    parser.add_argument("-p", "--playlist", action="store_true", help="Force playlist mode")
    parser.add_argument("-l", "--list", action="store_true", help="List available streams and exit")
    parser.add_argument("-o", "--output", default=SAVE_FOLDER, help="Output folder")
    args = parser.parse_args()

    setup_folder()

    if not args.url:
        url = input("Enter YouTube URL: ").strip()
    else:
        url = args.url

    if not url:
        print("No URL provided")
        return

    if args.list:
        list_streams(url)
        return

    if args.playlist or "playlist" in url or "list=" in url:
        download_playlist(url, args.res, args.audio)
    else:
        download_video(url, args.res, args.audio, args.output)

if __name__ == "__main__":
    main()