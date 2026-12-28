"""Exercise source edits in a disposable project, without touching live site content."""
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from site_manager_data import ART_SOURCES, WATCHLIST, EditError, SiteProject, decoded, prepare_release_log


class ManagerEdits(unittest.TestCase):
    def setUp(self):
        output = (ROOT / "output").resolve()
        output.mkdir(exist_ok=True)
        temp = tempfile.TemporaryDirectory(prefix="manager-test-", dir=output)
        self.root = Path(temp.name).resolve()
        assert self.root.is_relative_to(output) and self.root != output
        self.addCleanup(temp.cleanup)
        self.project = SiteProject(self.root)

    def copy_from_site(self, *paths):
        for pathname in paths:
            target = self.root / pathname
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / pathname, target)

    def test_new_courses_and_subpages_preserve_navigation_and_add_year_links(self):
        self.copy_from_site("mkdocs.yml", "docs/course/index.md", "docs/course/year1/index.md",
                            "docs/course/year2/index.md")
        original = dict((path, labels) for labels, path in self.project.pages())
        overview = (self.root / "docs/course/index.md").read_text(encoding="utf-8")
        page = self.project.new_course("低功耗设计", "大二", "个性修读课程 / 本专业进阶模块", "这一门课。")
        child, parent = self.project.new_course_page(page, "期末: 复习笔记", "正文")
        self.assertEqual(parent, "低功耗设计")
        self.project.new_course_page(page, "错题", "正文")
        third = self.project.new_course("信号处理", "大三", "专业必修课程", "正文")
        self.project.new_course("另一门课", "大三", "专业必修课程", "正文")
        after = dict((path, labels) for labels, path in self.project.pages())
        for path, labels in original.items():
            self.assertEqual(after[path], labels)
        self.assertEqual(after[child], ("课程", "大二", "个性修读课程", "本专业进阶模块", parent, "期末: 复习笔记"))
        self.assertEqual(after[page][-1], "课程心得")
        self.assertIn("year3/major-required/", third)
        self.assertIn("2 门课程", (self.root / "docs/course/year3/index.md").read_text(encoding="utf-8"))
        self.assertIn("personal/course/index.md", (self.root / "docs/course/year2/index.md").read_text(encoding="utf-8"))
        self.assertEqual((self.root / "docs/course/index.md").read_text(encoding="utf-8"), overview)
        self.project.new_course("新选修", "大二", "新的分类", "正文")
        summary = (self.root / "docs/course/year2/index.md").read_text(encoding="utf-8")
        self.assertLess(summary.index("## 新的分类"), summary.index("## 写在最后"))

    def test_attachments_stay_with_the_page_and_use_its_public_relative_path(self):
        page = "course/year1/example/notes/review.md"
        self.project.apply([("docs/" + page, "# 复习\n", None)])
        before = self.project.page(page)
        fixture = self.root / "资料.pdf"
        fixture.write_bytes(b"fixture")
        files, markup = self.project.attachment_plan(page, [fixture], [])
        self.assertIn('data-pdf="../resources/material.pdf"', markup)
        self.project.save_page(page, decoded(before) + "\n" + markup, before, files)
        self.assertEqual((self.root / files[0][0]).read_bytes(), b"fixture")
        with self.assertRaisesRegex(EditError, "其他窗口"):
            self.project.save_page(page, "stale", before, [])

    def test_anime_keeps_existing_fields_and_records_new_cover_credits(self):
        self.copy_from_site(WATCHLIST, ART_SOURCES)
        picture = ROOT / "docs/assets/anime/jojo-sbr.jpg"
        watching = self.project.watchlist()["watching"]
        existing = {group["season"] for group in watching}
        candidates = (f"{year}年1月新番" for year in range(2099, 1999, -1))
        season = next(name for name in candidates if name not in existing)
        values = dict(title="测试番剧", shelf="正在追", season=season,
                      status="未看完", score="", source="https://example.org/show",
                      original="https://example.org/cover.jpg", review="  保留格式\n")
        created = self.project.save_anime(None, values, picture)
        self.assertIn({"season": season, "anime": [created[2]]}, self.project.watchlist()["watching"])
        values.update(shelf="疯狂推", status="已看完", score="8.5")
        edited = self.project.save_anime(created[2]["id"], values, None, created)
        self.assertEqual(edited[2]["score"], 8.5)
        self.assertEqual(edited[2]["review"], "  保留格式\n")
        self.assertTrue((self.root / "docs" / edited[2]["cover"]).is_file())
        self.assertIn("https://example.org/cover.jpg", (self.root / ART_SOURCES).read_text(encoding="utf-8"))
        self.assertEqual(self.project.watchlist()["watching"], watching)
        with self.assertRaisesRegex(EditError, "其他窗口"):
            self.project.save_anime(created[2]["id"], values, None, created)

    def test_playlists_use_unique_ids_and_retain_track_metadata(self):
        purpose = self.root / "docs/assets/music"
        purpose.mkdir(parents=True)
        first = self.root / "歌手 - 第 1 首.mp3"
        second = self.root / "第 2 首.ogg"
        for file in (first, second):
            file.write_bytes(b"audio fixture")
        folder = self.project.save_playlist(None, "学习歌单", [first])
        other = self.project.save_playlist(None, "晚安歌单", [first])
        self.assertNotEqual(folder, other)
        data, before = self.project.playlist(folder)
        self.project.save_playlist(folder, "学习", [second], (first.name, "新曲名", "歌手"), expected=before)
        data, before = self.project.playlist(folder)
        self.assertEqual([track["number"] for track in data["tracks"]], [1, 2])
        self.assertEqual(data["tracks"][0]["title"], "新曲名")
        with self.assertRaisesRegex(EditError, "同名"):
            self.project.save_playlist(folder, "学习", [second], expected=before)

    def test_log_is_dated_once_and_can_be_edited_before_retry(self):
        batch = "a" * 32
        source = '<div markdown="1">\n\n## 2026-12-10\n\n- 原日志。\n\n</div>\n'
        prepared = prepare_release_log(source, "新增动画。", batch, "2026-12-11")
        self.assertEqual(prepare_release_log(prepared, "新增动画。", batch, "2026-12-11"), prepared)
        revised = prepare_release_log(prepared, "编辑过的更新。\n另一项。", batch, "2026-12-12")
        self.assertNotIn("新增动画。", revised)
        self.assertEqual(revised.count("## 2026-12-12"), 1)
        self.assertNotIn("## 2026-12-11", revised)
        self.assertIn("- 原日志。", revised)
        same_day = prepare_release_log(revised, "同日补充。", "b" * 32, "2026-12-12")
        self.assertEqual(same_day.count("## 2026-12-12"), 1)
        self.assertIn("- 编辑过的更新。", same_day)


if __name__ == "__main__":
    unittest.main()
