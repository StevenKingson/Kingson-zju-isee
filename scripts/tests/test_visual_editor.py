"""Real Markdown round trips and native Tk tests without editing owner files."""
from pathlib import Path
import shutil
import sys
import tempfile
import tkinter as tk
from tkinter import ttk
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from site_manager_data import SiteProject, decoded
from visual_markdown import cell_markdown, cell_text, parse, serialize, table_rows, valid_link


class Markdown(unittest.TestCase):
    def test_roundtrip_every_managed_page(self):
        project = SiteProject()
        for _, file in project.pages():
            if file in ("acg/diary/index.md", "changelog/index.md"):
                continue
            source = decoded(project.page(file))
            with self.subTest(file=file):
                self.assertEqual(serialize(*parse(source)), source)

    def test_links_and_table_cells(self):
        self.assertTrue(valid_link("../../index.md#选择"))
        self.assertFalse(valid_link("javascript:alert(1)"))
        self.assertFalse(valid_link("file:///private"))
        saved = cell_markdown(" [课程](../index.md) ", "第一 | 第二")
        self.assertEqual(saved, r" [第一 \| 第二](../index.md) ")
        rows = table_rows("| 科目 | 备注 |\n| --- | --- |\n|" + saved + "| 备注 |")
        self.assertEqual(len(rows[-1]), 2)
        self.assertEqual(cell_text(rows[-1][0]), "第一 | 第二")

    def test_components(self):
        body = '---\nhide:\n  - navigation\n---\n\n# 页面\n\n$$\na_1=b^2\n$$\n\n<details class="report-pdf">\n<summary>预览</summary>\n</details>\n\n' + chr(96)*3 + "py\nprint(1)\n" + chr(96)*3 + "\n"
        header, blocks, tail = parse(body)
        self.assertEqual([b.locked for b in blocks], ["", "公式", "PDF", "代码"])
        blocks[0] = blocks[0].edit(text="标题")
        self.assertEqual(serialize(header, blocks, tail), body.replace("页面", "标题"))


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


class Visual(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from visual_editor import RichEditor
            cls.root = tk.Tk()
        except (ImportError, tk.TclError) as exc:
            raise unittest.SkipTest(str(exc))
        cls.root.withdraw()
        cls.editor = RichEditor(cls.root, ROOT / "docs")
        cls.t = cls.editor.rich

    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()

    def test_styling_undo_paragraphs_and_unicode(self):
        e, t = self.editor, self.t
        e.load("甲🍵好喝\n\n下一段\n")
        t.tag_add("sel", e.index(0, 2), e.index(0, 4))
        e.mark(0)
        self.assertEqual(e.value(), "甲🍵**好喝**\n\n下一段\n")
        e.change_kind("小标题")
        self.assertEqual(e.value(), "## 甲🍵**好喝**\n\n下一段\n")
        e.travel(False)
        self.assertFalse(e.value().startswith("#"))
        e.travel(True)
        self.assertTrue(e.value().startswith("## "))
        e.move(0, 4)
        e.enter()
        t.insert("insert", "新段落")
        self.assertEqual(e.value(), "## 甲🍵**好喝**\n\n新段落\n\n下一段\n")
        e.move(1, 3)
        e.change_kind("编号列表")
        e.move(1, 3)
        e.enter()
        t.insert("insert", "下一条")
        self.assertIn("1. 新段落\n2. 下一条", e.value())
        e.move(2, 0)
        e.backspace()
        self.assertIn("\n\n下一条", e.value())

    def test_table_and_source_mode(self):
        e = self.editor
        e.load("| 名称 | 备注 |\n| --- | --- |\n| [例子](../index.md) | 内容 |\n\n正文")
        e.table()
        window = next(c for c in self.root.winfo_children() if isinstance(c, tk.Toplevel))
        inputs = [i for i in descendants(window) if isinstance(i, tk.Entry)]
        inputs[2].delete(0, "end")
        inputs[2].insert(0, "笔记")
        next(c for c in descendants(window) if isinstance(c, ttk.Button) and c.cget("text") == "应用到正文").invoke()
        self.assertIn("[笔记](../index.md)", e.value())
        e.travel(False)
        self.assertIn("[例子](../index.md)", e.value())
        e.move(1, 2)
        e.switch()
        self.assertEqual(e.source.index("insert"), "5.0")
        e.source.insert("end-1c", "新增")
        e.switch()
        self.assertTrue(e.value().endswith("正文新增"))
        e.load("")
        e.table()
        window = next(c for c in self.root.winfo_children() if isinstance(c, tk.Toplevel))
        for title in ("＋ 列", "＋ 行", "应用到正文"):
            next(c for c in descendants(window) if isinstance(c, ttk.Button) and c.cget("text") == title).invoke()
        self.assertEqual(len(table_rows(e.value())), 5)
        self.assertEqual(len(table_rows(e.value())[0]), 3)

    def test_link_and_selection(self):
        e, t = self.editor, self.t
        e.load("正文与链接")
        t.tag_add("sel", "1.3", "1.5")
        e.link()
        window = next(c for c in self.root.winfo_children() if isinstance(c, tk.Toplevel))
        addr = [c for c in descendants(window) if isinstance(c, ttk.Entry)][-1]
        addr.insert(0, "https://example.org/")
        next(c for c in descendants(window) if isinstance(c, ttk.Button) and c.cget("text") == "确定").invoke()
        self.assertEqual(e.value(), "正文与[链接](https://example.org/)")
        self.assertIn("url", t.tag_names("1.4"))
        e.load("标题\n\n> **原文**\n\n<details><summary>预览</summary></details>\n")
        t.delete("1.0", "end")
        self.assertIn("details", e.value())
        e.move(1, 2)
        e.enter()
        t.insert("insert", "下一句")
        self.assertIn("> **原文**\n\n> 下一句", e.value())

    def test_real_page_in_disposable_project(self):
        output = ROOT / "output"
        output.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output, prefix="visual-test-") as tmp:
            self.assertTrue(Path(tmp).resolve().is_relative_to(output.resolve()))
            file = "course/year1/general-electives/biomedical-engineering/index.md"
            target = Path(tmp) / "docs" / file
            target.parent.mkdir(parents=True)
            shutil.copyfile(ROOT / "docs" / file, target)
            p = SiteProject(tmp)
            before = p.page(file)
            self.editor.load(decoded(before), file)
            self.editor.move(3, 0)
            self.t.insert("insert", "新增心得。")
            p.save_page(file, self.editor.value(), before, [])
            after = decoded(p.page(file))
            self.assertEqual(after.replace("新增心得。", ""), decoded(before))
            self.assertEqual(after.count('class="report-pdf"'), 4)


if __name__ == "__main__":
    unittest.main()
