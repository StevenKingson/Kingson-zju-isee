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
