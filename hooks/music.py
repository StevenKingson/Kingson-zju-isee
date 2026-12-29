"""Enrich the published playlist from audio already copied into the build."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re

import mutagen
from PIL import Image


STAMP = re.compile(r"\[(\d{1,3}):([0-5]\d)(?:[.:](\d{1,3}))?\]")


def parse_lrc(text):
    """Return [milliseconds, text] pairs. An empty line ends a sung phrase."""
    offset = re.search(r"(?im)^\s*\[offset: *([+-]?\d+)\]", text)
    shift = int(offset[1]) if offset else 0
    cues = {}
    for raw in text.splitlines():
        line = raw.lstrip("\ufeff \t")
        starts = []
        # Only leading time tags count. Ignore credits, JSON and embedded links.
        while match := STAMP.match(line):
            minutes, seconds, fraction = match.groups()
            ms = (int(minutes) * 60 + int(seconds)) * 1000 + int((fraction or "").ljust(3, "0"))
            starts.append(max(0, ms - shift))
            line = line[match.end():].strip()
        for start in starts:
            parts = cues.setdefault(start, [])
            if line and line not in parts:
                parts.append(line)
    result = []
    for start, parts in sorted(cues.items()):
        if parts or (result and result[-1][1]):
            result.append([start, "\n".join(parts)])
    return result


def attach_lyrics(config, track):
    track.pop("lyrics", None)
    if not config.get("docs_dir"):
        return
    root = (Path(config["docs_dir"]).parent / "scripts/music-lyrics").resolve()
    source = (root / track["id"]).with_suffix(".lrc").resolve()
    if not source.is_relative_to(root) or not source.is_file():
        return
    try:
        cues = parse_lrc(source.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError):
        return
    # Some files time the title and credits as if they were the first verse.
    # Only skip that opening block, never a matching line later in the song.
    heading = f"{track.get('title')} - {track.get('artist')}"
    while cues and (not cues[0][1] or cues[0][1] == heading or
                    re.match(r"^(?:作?[词詞曲]|[编編]曲)\s*[:：]", cues[0][1])):
        cues.pop(0)
    if cues:
        translated = source.with_suffix(".zh.lrc")
        if translated.is_file():
            chinese = dict(parse_lrc(translated.read_text(encoding="utf-8-sig")))
            for cue in cues:
                if cue[1] and chinese.get(cue[0]):
                    cue.append(chinese[cue[0]])
        track["lyrics"] = cues


def artwork(audio):
    if getattr(audio, "pictures", None):
        return audio.pictures[0].data
    tags = audio.tags
    if hasattr(tags, "getall"):
        pictures = tags.getall("APIC")
        if pictures:
            return next((p for p in pictures if p.type == 3), pictures[0]).data
    if tags and tags.get("covr"):
        return tags["covr"][0]
    return None


def covers(data, folder):
    # Identical album art is shared, regardless of track or playlist.
    key = sha256(data).hexdigest()[:20]
    large = folder / f"{key}.webp"
    small = folder / f"{key}-small.webp"
    if not (large.exists() and small.exists()):
        with Image.open(BytesIO(data)) as image:
            if image.width * image.height > 25_000_000:
                return {}
            folder.mkdir(exist_ok=True)
            image.thumbnail((600, 600), Image.Resampling.LANCZOS)
            image.info.clear()
            image.save(large, quality=85)
            image.thumbnail((96, 96), Image.Resampling.LANCZOS)
            image.save(small, quality=81)
    return {"cover": "assets/music/covers/" + large.name, "thumb": "assets/music/covers/" + small.name}


def on_post_build(config, **kwargs):
    music = (Path(config["site_dir"]) / "assets/music").resolve()
    catalogue = music / "playlist.json"
    if not catalogue.is_file():
        return
    data = json.loads(catalogue.read_text(encoding="utf-8"))
    for playlist in data["playlists"]:
        for track in playlist["tracks"]:
            path = (music / track["id"]).resolve()
            if not path.is_relative_to(music) or not path.is_file():
                continue
            attach_lyrics(config, track)
            try:
                audio = mutagen.File(path)
                if audio is None:
                    continue
                if not track.get("duration") and getattr(audio.info, "length", 0) > 0:
                    track["duration"] = round(audio.info.length, 3)
                if playlist["id"] == "k-on" and not track.get("artist"):
                    band = str(audio.get("TPE1", "")).partition(" ・ ")[0]
                    if band in ("桜高軽音部", "放課後ティータイム"):
                        track["artist"] = band
                picture = artwork(audio)
                if picture:
                    track.update(covers(picture, music / "covers"))
            except (mutagen.MutagenError, OSError, ValueError, Image.DecompressionBombError):
                # A missing tag or unreadable picture must not prevent playback.
                continue
    data["tracks"] = data["playlists"][0]["tracks"]
    catalogue.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
