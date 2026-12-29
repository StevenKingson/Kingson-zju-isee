"""Reduce only the built Pages artifact. Keep source files and playlist URLs intact."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess

import imageio_ffmpeg
from mutagen.mp3 import MP3


def prepare(path):
    original = MP3(path).info
    if original.bitrate <= 161000:
        return
    temp = path.with_suffix(".web.mp3")
    subprocess.run([encoder, "-nostdin", "-loglevel", "error", "-y", "-i", str(path),
                    "-map", "0:a:0", "-map_metadata", "-1", "-b:a", "160k", str(temp)],
                   check=True)
    if abs(MP3(temp).info.length - original.length) > 0.15:
        raise ValueError(f"Duration changed: {path}")
    temp.replace(path)


if __name__ == "__main__":
    encoder = imageio_ffmpeg.get_ffmpeg_exe()
    folder = Path("site/assets/music")
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(prepare, list(folder.rglob("*.mp3"))))
