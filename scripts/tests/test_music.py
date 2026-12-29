import importlib.util
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("music", ROOT / "hooks/music.py")
music = importlib.util.module_from_spec(spec)
spec.loader.exec_module(music)


class LyricTests(unittest.TestCase):
    def test_ignores_metadata_and_preserves_repeated_times_and_rests(self):
        cues = music.parse_lrc(
            '{"t":0,"c":[{"tx":"credit","li":"https://example.invalid/"}]}\n'
            "[ar:artist]\n[00:00.000]\n[00:04.03][00:01.002]第一句\n"
            "[00:01.002]translation\n[00:01.002]translation\n"
            "[00:02.3]\n[00:02.5]\n[01:05]最后一句\n[01:09.80]"
        )
        self.assertEqual(cues, [[1002, "第一句\ntranslation"], [2300, ""], [4030, "第一句"],
                                [65000, "最后一句"], [69800, ""]])
        self.assertEqual(music.parse_lrc("[ar:artist]\n[00:00.5]\nplain text"), [])

    def test_offset_is_in_milliseconds(self):
        self.assertEqual(music.parse_lrc("[offset:+150]\n[00:00.100]A\n[00:01.99]B"),
                         [[0, "A"], [1840, "B"]])
        self.assertEqual(music.parse_lrc("[offset:-150]\n[00:01.071]A"), [[1221, "A"]])

    def test_translations_follow_only_matching_original_lines_after_credits(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory) / "scripts/music-lyrics"
            folder.mkdir(parents=True)
            config = {"docs_dir": str(Path(directory) / "docs"), "site_url": "http://localhost:8000/"}
            track = {"id": "A.mp3", "title": "Song", "artist": "Band"}
            (folder / "A.zh.lrc").write_text("[00:04.234]译文", encoding="utf-8")
            music.attach_lyrics(config, track)
            self.assertNotIn("lyrics", track)
            (folder / "A.zh.lrc").unlink()
            (folder / "A.lrc").write_text(
                "[00:00]Song - Band\n[00:01]词：Band\n[00:02]曲：Band\n[00:03]\n"
                "[00:04.234]A\n[00:05]\n[00:06]Song - Band", encoding="utf-8")
            music.attach_lyrics(config, track)
            self.assertEqual(track["lyrics"], [[4234, "A"], [5000, ""], [6000, "Song - Band"]])
            (folder / "A.zh.lrc").write_text(
                "[00:04.234]译文\n[00:05]空白处\n[00:06.001]错位", encoding="utf-8")
            music.attach_lyrics(config, track)
            self.assertEqual(track["lyrics"], [[4234, "A", "译文"], [5000, ""], [6000, "Song - Band"]])

    def test_published_tracks_match_by_path_and_ignore_private_preview(self):
        with TemporaryDirectory() as directory:
            folder = Path(directory) / "scripts/music-lyrics/sample"
            folder.mkdir(parents=True)
            (folder / "A.lrc").write_text("[00:01.002]hello", encoding="utf-8-sig")
            private = Path(directory) / "output/music-lyrics"
            private.mkdir(parents=True)
            (private / "A.lrc").write_text("[00:01]private", encoding="utf-8")
            config = {"docs_dir": str(Path(directory) / "docs"), "site_url": "https://example.org/"}
            track = {"id": "sample/A.mp3"}
            music.attach_lyrics(config, track)
            self.assertEqual(track["lyrics"], [[1002, "hello"]])
            for name in ["A.mp3", "../../output/music-lyrics/A.mp3"]:
                track = {"id": name}
                music.attach_lyrics(config, track)
                self.assertNotIn("lyrics", track)


class MusicBuildTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.site = Path(temp.name)
        self.folder = self.site / "assets/music"
        self.folder.mkdir(parents=True)
        self.catalogue = self.folder / "playlist.json"

    def build(self, tracks):
        data = {"playlists": [{"id": "k-on", "tracks": tracks}], "tracks": []}
        self.catalogue.write_text(json.dumps(data), encoding="utf-8")
        music.on_post_build({"site_dir": self.site})
        data = json.loads(self.catalogue.read_text(encoding="utf-8"))
        self.assertEqual(data["tracks"], data["playlists"][0]["tracks"])
        return data["tracks"]

    def test_embedded_art_is_shared_and_original_values_win(self):
        name = "04-fuwa-fuwa-time-mio.mp3"
        source = ROOT / "docs/assets/music" / name
        shutil.copyfile(source, self.folder / name)
        shutil.copyfile(source, self.folder / "copy.mp3")
        first, second = self.build([{"id": name}, {"id": "copy.mp3", "artist": "自定义", "duration": 99}])
        self.assertGreater(first["duration"], 200)
        self.assertEqual(second["artist"], "自定义")
        self.assertEqual(second["duration"], 99)
        self.assertEqual((self.folder / name).read_bytes(), source.read_bytes())
        for field, size in [("cover", 600), ("thumb", 96)]:
            self.assertEqual(first[field], second[field])
            with Image.open(self.site / first[field]) as image:
                self.assertEqual(image.format, "WEBP")
                self.assertLessEqual(max(image.size), size)
                self.assertFalse(image.getexif())
        self.assertEqual(len(list((self.folder / "covers").iterdir())), 2)

    def test_missing_invalid_or_out_of_folder_audio_is_skipped(self):
        (self.folder / "bad.mp3").write_bytes(b"not a song")
        (self.site / "assets/private.mp3").touch()
        tracks = [{"id": name} for name in ["missing.mp3", "bad.mp3", "../private.mp3"]]
        with patch.object(music.mutagen, "File", wraps=music.mutagen.File) as read:
            self.assertEqual(self.build(tracks), tracks)
            read.assert_called_once_with((self.folder / "bad.mp3").resolve())
        self.assertFalse((self.folder / "covers").exists())
