"""Desktop editor for KING桑の放课后茶会. Launch with 网站管理器.bat."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import datetime
import errno
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinter.scrolledtext import ScrolledText
import uuid
import webbrowser

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hooks"))
from diary_reviews import serve_handler
from manager_windows import TITLE, check_visible, place_dialog, restore_running
from visual_editor import RichEditor

from site_manager_data import (
    AUDIO_TYPES, CHINA_TIME, IMAGE_TYPES, PRESETS, RESOURCE_TYPES, ROOT, SHELVES, YEARS,
    EditError, SiteProject, decoded, json_text, prepare_release_log, raw, watch_entries,
)


BG, CARD, INK, MUTED = "#f6f2f5", "#ffffff", "#28202b", "#6b5f6c"
ACCENT, ACCENT_HOVER, LINE = "#8d3e68", "#742d54", "#e3d9e1"
FONT = ("Microsoft YaHei UI", 10)
ONLINE = "https://stevenkingson.github.io/Kingson-zju-isee/"
ACTIONS = "https://github.com/StevenKingson/Kingson-zju-isee/actions"
LOG = "docs/changelog/index.md"
COURSE_MAIN = re.compile(r"course/year[1-4]/[^/]+/[^/]+/index\.md")


def write_to(widget, value, readonly=False):
    widget.configure(state="normal")
    widget.delete("1.0", "end")
    widget.insert("1.0", value)
    widget.edit_modified(False)
    if readonly:
        widget.configure(state="disabled")


def contents(widget):
    return widget.get("1.0", "end-1c")


def editor(parent, height=8, font=FONT):
    return ScrolledText(parent, height=height, wrap="word", undo=True, bd=0,
                        background=CARD, foreground=INK, insertbackground=INK,
                        highlightthickness=1, highlightbackground=LINE,
                        highlightcolor=ACCENT, padx=12, pady=9, font=font)


def choose_files(parent, title, extensions):
    pattern = " ".join("*" + suffix for suffix in sorted(extensions))
    return filedialog.askopenfilenames(parent=parent, title=title, filetypes=[(title, pattern)])


class AlreadyRunning(EditError):
    def __init__(self, pid):
        super().__init__("网站管理器已经打开。请在原窗口继续编辑。")
        self.pid = pid


@contextmanager
def manager_lock(project):
    directory = project.root / "output"
    directory.mkdir(exist_ok=True)
    with (directory / "site-manager.lock").open("a+b") as stream:
        try:
            if os.name == "nt":
                import msvcrt
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as error:
            if error.errno not in (errno.EACCES, errno.EAGAIN, errno.EDEADLK):
                raise
            # Only byte zero is locked. Older versions left the file empty.
            stream.seek(1)
            owner = stream.read(16).strip()
            raise AlreadyRunning(int(owner) if owner.isdigit() else None) from error
        if os.name == "nt":
            if not stream.seek(0, 2):
                stream.write(b"0")
            stream.truncate(1)
            stream.write(str(os.getpid()).encode("ascii"))
            stream.flush()
        yield


def tm_window(parent, title, width, height):
    window = tk.Toplevel(parent, background=BG)
    window.title(title)
    place_dialog(window, parent, width, height)
    return window


def field(parent, row, label, variable, *, values=None, width=None, readonly=False):
    style = "Card.TLabel" if parent.cget("style") == "Card.TFrame" else "TLabel"
    ttk.Label(parent, text=label, style=style).grid(row=row, column=0, sticky="w", padx=(0, 10), pady=4)
    if values is None:
        widget = ttk.Entry(parent, textvariable=variable, width=width)
    else:
        widget = ttk.Combobox(parent, textvariable=variable, values=values, width=width,
                              state="readonly" if readonly else "normal")
    widget.grid(row=row, column=1, sticky="ew", pady=4)
    return widget


class SplitEditor(ttk.Frame):
    def __init__(self, parent, app, list_title, button_text=None, action=None):
        super().__init__(parent, padding=12)
        self.app = app
        self.selected = None
        self.rows = []
        self.visible = []
        self.query = tk.StringVar()
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        left = ttk.Frame(self, style="Card.TFrame", padding=12)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        left.rowconfigure(2, weight=1)
        ttk.Label(left, text=list_title, style="CardTitle.TLabel").grid(sticky="w")
        search = ttk.Entry(left, textvariable=self.query, width=27)
        search.grid(row=1, column=0, sticky="ew", pady=8)
        self.list = tk.Listbox(left, width=27, height=12, borderwidth=0, highlightthickness=0,
                               font=FONT, background=CARD, foreground=INK, activestyle="none",
                               selectbackground="#eddae5", selectforeground=INK, exportselection=False)
        self.list.grid(row=2, column=0, sticky="nsew")
        scroll = ttk.Scrollbar(left, orient="vertical", command=self.list.yview)
        scroll.grid(row=2, column=1, sticky="ns")
        self.list.configure(yscrollcommand=scroll.set)
        self.list.bind("<<ListboxSelect>>", self.on_select)
        self.query.trace_add("write", lambda *_: self.filter())
        if button_text:
            ttk.Button(left, text=button_text, command=action).grid(row=3, column=0, sticky="ew", pady=(10, 0))
        self.panel = ttk.Frame(self, style="Card.TFrame", padding=16)
        self.panel.grid(row=0, column=1, sticky="nsew")

    def dirty(self):
        return False

    def can_leave(self):
        if not self.dirty():
            return True
        return messagebox.askyesno("有未保存的内容", "放弃当前编辑，切换到其他条目？", parent=self.app.root)

    def filter(self):
        search = self.query.get().strip().casefold()
        self.visible = [(key, label) for key, label, keywords in self.rows
                        if all(term in keywords.casefold() for term in search.split())]
        self.list.delete(0, "end")
        for _, label in self.visible:
            self.list.insert("end", label)
        self.highlight()

    def highlight(self):
        self.list.selection_clear(0, "end")
        for index, (key, _) in enumerate(self.visible):
            if key == self.selected:
                self.list.selection_set(index)
                self.list.see(index)
                break

    def on_select(self, event=None):
        if not self.list.curselection():
            return
        key = self.visible[self.list.curselection()[0]][0]
        if key != self.selected:
            if self.can_leave():
                self.app.perform(partial(self.load, key))
            self.highlight()

    def activate(self, key):
        self.query.set("")
        self.load(key)
        self.highlight()


class PageEditor(SplitEditor):
    def __init__(self, parent, app):
        super().__init__(parent, app, "搜索课程或页面", "＋ 新增课程", lambda: app.perform(self.add_course))
        self.expected = None
        self.assets = []
        self.heading = tk.StringVar(value="页面与课程")
        toolbar = ttk.Frame(self.panel, style="Card.TFrame")
        toolbar.pack(fill="x", pady=(0, 2))
        ttk.Label(toolbar, textvariable=self.heading, style="CardTitle.TLabel", wraplength=390).pack(side="left")
        self.location = ttk.Label(self.panel, text="", style="CardMuted.TLabel", wraplength=620)
        self.location.pack(anchor="w", pady=(0, 6))
        for label, action in [
            ("新增子页", self.add_course_page),
            ("添加资料", self.attach),
            ("导入文本", self.import_text),
        ]:
            ttk.Button(toolbar, text=label, width=0, style="Tool.TButton",
                       command=lambda fn=action: app.perform(fn)).pack(side="right", padx=(5, 0))
        bottom = ttk.Frame(self.panel, style="Card.TFrame")
        bottom.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Button(bottom, text="保存页面", style="Accent.TButton", command=lambda: app.perform(self.save)).pack(side="right")
        ttk.Button(bottom, text="重新读取", command=lambda: app.perform(self.reload)).pack(side="right", padx=6)
        self.attach_info = ttk.Label(bottom, style="CardMuted.TLabel")
        self.attach_info.pack(side="left")
        self.body = RichEditor(self.panel, app.project.root / "docs")
        self.body.pack(fill="both", expand=True)
        self.refresh()
        if self.rows:
            self.activate(next((path for path in self.pages if COURSE_MAIN.fullmatch(path)), self.rows[0][0]))

    def refresh(self):
        self.pages = {path: labels for labels, path in self.app.project.pages()
                      if path not in (LOG.removeprefix("docs/"), "acg/diary/index.md")}
        self.rows = []
        for path, labels in self.pages.items():
            label = labels[-1]
            if len(labels) > 1 and label == "课程心得":
                label = labels[-2]
            elif len(labels) == 3 and labels[1] in YEARS:
                label = f"{labels[1]} · {label}"
            elif path.startswith("course/") and len(labels) >= 5 and not COURSE_MAIN.fullmatch(path):
                label = f"{label} · {labels[-2]}"
            self.rows.append((path, label, " ".join(labels) + " " + path))
        self.filter()

    def load(self, key):
        before = self.app.project.page(key)
        self.selected, self.expected = key, before
        self.assets = []
        self.attach_info.configure(text="Ctrl + S  保存到本机")
        labels = self.pages[key]
        self.heading.set(labels[-2] if len(labels) > 1 and labels[-1] == "课程心得" else labels[-1])
        self.location.configure(text="  /  ".join(labels[:-1]) or "本站页面")
        self.body.load(decoded(before), key)

    def dirty(self):
        return bool(self.selected and (self.assets or self.body.value().rstrip() != decoded(self.expected).rstrip()))

    def reload(self):
        if self.selected and self.can_leave():
            self.load(self.selected)

    def save(self):
        if not self.selected or not self.dirty():
            self.app.status.set("当前页面没有待保存的改动。")
            return
        title = self.heading.get()
        kind = "添加课程资料" if self.assets and self.selected.startswith("course/") else (
               "修改课程" if self.selected.startswith("course/") else "修改页面")
        media_count = len(self.assets)
        self.app.project.save_page(self.selected, self.body.value(), self.expected, self.assets)
        self.expected = self.app.project.page(self.selected)
        self.assets.clear()
        self.body.pending.clear()
        self.attach_info.configure(text="已保存到本机")
        self.app.note(kind, title, count=media_count)

    def import_text(self):
        path = filedialog.askopenfilename(parent=self.app.root, title="导入 Markdown 或文本",
                                           filetypes=[("Markdown 或文本", "*.md *.txt"), ("所有文件", "*.*")])
        if path and self.selected and messagebox.askyesno("导入正文", "用这个文件替换编辑框的正文？", parent=self.app.root):
            self.body.load(decoded(Path(path).read_bytes()), self.selected)
            self.assets.clear()
            self.attach_info.configure(text="已导入，保存后生效")

    def attach(self):
        if not self.selected:
            return
        filenames = choose_files(self.app.root, "选择资料", RESOURCE_TYPES)
        if not filenames:
            return
        additions, markup = self.app.project.attachment_plan(self.selected, filenames, self.assets)
        value = self.body.value().rstrip()
        addition = ""
        if not self.assets:
            main_title = "课程资料" if self.selected.startswith("course/") else "附件"
            addition = "\n\n## " + (main_title if f"## {main_title}" not in value else "补充资料")
        self.assets.extend(additions)
        pending = {(self.app.project.root / path).resolve(): source for path, source in self.assets}
        self.body.load(value + addition + "\n\n" + markup + "\n", self.selected, pending)
        (self.body.source if self.body.source_mode else self.body.rich).see("end")
        self.attach_info.configure(text=f"{len(self.assets)} 个附件随页面保存")

    def add_course(self):
        if not self.can_leave():
            return
        window = tm_window(self.app.root, "新增课程", 780, 610)
        frame = ttk.Frame(window, padding=18)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(5, weight=1)
        title, year, category = tk.StringVar(), tk.StringVar(value="大一"), tk.StringVar()
        first = field(frame, 0, "课程名", title)
        years = field(frame, 1, "学年", year, values=list(YEARS), readonly=True)
        categories = field(frame, 2, "分类", category, values=[])
        ttk.Label(frame, text="可从下拉框选分类，也可以直接输入新分类。", style="Muted.TLabel").grid(row=3, column=1, sticky="w")
        ttk.Label(frame, text="课程心得").grid(row=4, columnspan=2, sticky="w", pady=(14, 6))
        body = RichEditor(frame)
        body.grid(row=5, columnspan=2, sticky="nsew")

        def import_note():
            selected = filedialog.askopenfilename(parent=window, title="导入课程心得",
                                                    filetypes=[("Markdown 或文本", "*.md *.txt")])
            if selected:
                body.load(decoded(Path(selected).read_bytes()))

        def load_categories():
            choices = [" / ".join(t) for t in self.app.project.categories(year.get())]
            categories.configure(values=choices)
            category.set(choices[0] if choices else "")

        def create():
            text = body.value()
            start = text.lstrip()
            if start.startswith("# "):
                text = start.partition("\n")[2].lstrip("\n")
            path = self.app.project.new_course(title.get(), year.get(), category.get(), text)
            self.refresh()
            self.activate(path)
            self.app.note("新增课程", title.get().strip(), year=year.get(), category=category.get())
            window.destroy()

        actions = ttk.Frame(frame)
        actions.grid(row=6, columnspan=2, sticky="ew", pady=(10, 0))
        ttk.Button(actions, text="导入文本", command=lambda: self.app.perform(import_note, window)).pack(side="left")
        ttk.Button(actions, text="创建课程", style="Accent.TButton",
                   command=lambda: self.app.perform(create, window)).pack(side="right")
        years.bind("<<ComboboxSelected>>", lambda _: self.app.perform(load_categories, window))
        load_categories()
        first.focus_set()

    def add_course_page(self):
        if not self.selected or not COURSE_MAIN.fullmatch(self.selected):
            raise EditError("请先选中这门课的课程心得主页面。")
        if not self.can_leave():
            return
        dialog = tm_window(self.app.root, "新增课程子页", 780, 540)
        frame = ttk.Frame(dialog, padding=18)
        frame.pack(fill="both", expand=True)
        top = ttk.Frame(frame)
        top.pack(fill="x", pady=(0, 10))
        top.columnconfigure(1, weight=1)
        title = tk.StringVar()
        first = field(top, 0, "页面标题", title)
        body = RichEditor(frame)
        body.pack(fill="both", expand=True)

        def save():
            path, course = self.app.project.new_course_page(self.selected, title.get(), body.value())
            self.refresh()
            self.activate(path)
            self.app.note("新增课程子页", title.get().strip(), course=course)
            dialog.destroy()

        ttk.Button(frame, text="创建子页", style="Accent.TButton",
                   command=lambda: self.app.perform(save, dialog)).pack(anchor="e", pady=(10, 0))
        first.focus_set()


class AnimeEditor(SplitEditor):
    def __init__(self, parent, app):
        super().__init__(parent, app, "搜索番剧", "＋ 新增番剧", lambda: app.perform(self.new))
        self.current = None
        self.cover = None
        self.variables = {key: tk.StringVar() for key in (
            "title", "shelf", "season", "status", "score", "source", "original")}
        self.heading = tk.StringVar(value="追番日记")
        self.cover_label = tk.StringVar()
        ttk.Label(self.panel, textvariable=self.heading, style="CardTitle.TLabel", wraplength=620).pack(anchor="w", pady=(0, 8))
        form = ttk.Frame(self.panel, style="Card.TFrame")
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)
        field(form, 0, "番剧名称", self.variables["title"])
        shelf = field(form, 1, "栏目", self.variables["shelf"], values=list(SHELVES), readonly=True)
        self.season = field(form, 2, "季度", self.variables["season"], values=[])
        compact = ttk.Frame(form, style="Card.TFrame")
        compact.grid(row=3, columnspan=2, sticky="ew")
        compact.columnconfigure(1, weight=1)
        field(compact, 0, "观看状态", self.variables["status"],
              values=["未看完", "已看完", "已弃坑"], readonly=True)
        ttk.Label(compact, text="评分 / 10", style="Card.TLabel").grid(row=0, column=2, padx=(16, 6))
        ttk.Entry(compact, textvariable=self.variables["score"], width=8).grid(row=0, column=3)
        field(form, 4, "官方作品页", self.variables["source"])
        field(form, 5, "图片原网址（选填）", self.variables["original"])
        cover_row = ttk.Frame(self.panel, style="Card.TFrame")
        cover_row.pack(fill="x", pady=(6, 10))
        ttk.Button(cover_row, text="选择封面…", command=lambda: app.perform(self.choose_cover)).pack(side="left")
        self.show_cover = ttk.Button(cover_row, text="查看封面", command=lambda: app.perform(self.open_cover))
        self.show_cover.pack(side="left", padx=5)
        ttk.Label(cover_row, textvariable=self.cover_label, style="CardMuted.TLabel", wraplength=345).pack(side="left", padx=7)
        ttk.Label(self.panel, text="我的评价", style="CardMuted.TLabel").pack(anchor="w", pady=(0, 6))
        actions = ttk.Frame(self.panel, style="Card.TFrame")
        actions.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Button(actions, text="保存番剧", style="Accent.TButton",
                   command=lambda: app.perform(self.save)).pack(side="right")
        ttk.Button(actions, text="重新读取", command=lambda: app.perform(self.reload)).pack(side="right", padx=6)
        self.review = editor(self.panel)
        self.review.pack(fill="both", expand=True)
        shelf.bind("<<ComboboxSelected>>", lambda _: self.update_season())
        self.refresh()
        if self.rows:
            self.activate(self.rows[0][0])
        else:
            self.load(None)

    def refresh(self):
        data = self.app.project.watchlist()
        self.records = {item["id"]: (shelf, season, item) for shelf, season, item in watch_entries(data)}
        self.seasons = [group["season"] for group in data["watching"]]
        self.season.configure(values=self.seasons)
        self.rows = [(key, item["title"], f"{item['title']} {season} {shelf}")
                     for key, (shelf, season, item) in self.records.items()]
        self.filter()

    def update_season(self):
        self.season.configure(state="normal" if self.variables["shelf"].get() == "正在追" else "disabled")

    def load(self, key):
        self.selected = key
        self.current = self.records.get(key)
        shelf, season, item = self.current or ("正在追", self.seasons[0] if self.seasons else "", {})
        fields = {
            "title": item.get("title", ""), "shelf": shelf, "season": season,
            "status": "已看完" if item.get("completed") else ("已弃坑" if item.get("status") == "已弃坑" else "未看完"),
            "score": str(item["score"]) if item.get("score") is not None else "",
            "source": item.get("source", ""), "original": item.get("coverSource", ""),
        }
        for field_name, value in fields.items():
            self.variables[field_name].set(value)
        self.heading.set(item["title"] if item else "新增番剧")
        self.cover = None
        self.cover_label.set(Path(item["cover"]).name if "cover" in item else "请选择电脑上的图片")
        self.show_cover.configure(state="normal" if item else "disabled")
        write_to(self.review, item.get("review", ""))
        self.review.edit_reset()
        self.update_season()
        self.baseline = self.fields()

    def new(self):
        if self.can_leave():
            self.load(None)
            self.highlight()

    def reload(self):
        if self.can_leave():
            self.refresh()
            self.load(self.selected if self.selected in self.records else None)
            self.highlight()

    def fields(self):
        return {name: value.get() for name, value in self.variables.items()} | {"review": contents(self.review)}

    def dirty(self):
        return bool(self.cover or self.baseline != self.fields())

    def choose_cover(self):
        path = filedialog.askopenfilename(parent=self.app.root, title="选择番剧封面",
            filetypes=[("封面图片", " ".join("*" + ext for ext in sorted(IMAGE_TYPES)))])
        if path:
            self.cover = Path(path)
            self.cover_label.set(f"{self.cover.name}（待保存）")
            self.show_cover.configure(state="normal")

    def open_cover(self):
        target = self.cover or self.app.project.root / "docs" / self.current[2]["cover"]
        os.startfile(target)

    def save(self):
        if self.selected and not self.dirty():
            self.app.status.set("当前番剧没有待保存的改动。")
            return
        kind = "修改番剧" if self.selected else "新增番剧"
        shelf, season, item = self.app.project.save_anime(self.selected, self.fields(), self.cover, self.current)
        self.refresh()
        self.activate(item["id"])
        self.app.note(kind, item["title"], shelf=shelf, season=season)


class MusicEditor(SplitEditor):
    def __init__(self, parent, app):
        super().__init__(parent, app, "搜索歌单", "＋ 新增歌单", lambda: app.perform(self.new))
        self.title, self.track_title, self.artist = tk.StringVar(), tk.StringVar(), tk.StringVar()
        self.metadata = None
        self.track = None
        top = ttk.Frame(self.panel, style="Card.TFrame")
        top.pack(fill="x")
        top.columnconfigure(1, weight=1)
        field(top, 0, "歌单名称", self.title)
        ttk.Button(top, text="保存歌单名", command=lambda: app.perform(self.save_playlist_name)).grid(row=0, column=2, padx=(8, 0))
        group = ttk.Frame(self.panel, style="Card.TFrame")
        group.pack(side="bottom", fill="x", pady=(12, 0))
        group.columnconfigure(1, weight=1)
        field(group, 0, "歌曲名称", self.track_title)
        field(group, 1, "歌手", self.artist)
        ttk.Button(group, text="保存歌曲信息", style="Accent.TButton",
                   command=lambda: app.perform(self.save_track)).grid(row=2, column=1, sticky="e", pady=(8, 0))
        toolbar = ttk.Frame(self.panel, style="Card.TFrame")
        toolbar.pack(fill="x", pady=8)
        ttk.Button(toolbar, text="＋ 添加本机歌曲…", command=lambda: app.perform(self.add_songs)).pack(side="left")
        ttk.Button(toolbar, text="重新读取", command=lambda: app.perform(self.reload)).pack(side="left", padx=6)
        self.summary = ttk.Label(toolbar, style="CardMuted.TLabel")
        self.summary.pack(side="right")
        table = ttk.Frame(self.panel, style="Card.TFrame")
        table.pack(fill="both", expand=True)
        self.music_list = ttk.Treeview(table, columns=("name", "artist"), show="headings", height=9,
                                       selectmode="browse")
        self.music_list.heading("name", text="歌曲")
        self.music_list.heading("artist", text="歌手")
        self.music_list.column("name", width=320)
        self.music_list.column("artist", width=170)
        self.music_list.bind("<<TreeviewSelect>>", self.select_track)
        self.music_list.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(table, orient="vertical", command=self.music_list.yview)
        scroll.pack(side="right", fill="y")
        self.music_list.configure(yscrollcommand=scroll.set)
        self.refresh()
        self.activate(self.rows[0][0])

    def refresh(self):
        self.rows = [(folder, data["title"], f"{data['title']} {folder}")
                     for folder in self.app.project.playlist_folders()
                     for data, _ in [self.app.project.playlist(folder)]]
        self.filter()

    def reload(self):
        if self.can_leave():
            folder = self.selected
            self.refresh()
            self.load(folder if any(key == folder for key, _, _ in self.rows) else "")
            self.highlight()

    def load(self, key):
        self.metadata, self.expected = self.app.project.playlist(key)
        self.selected = key
        self.title.set(self.metadata["title"])
        self.summary.configure(text=f"{len(self.metadata['tracks'])} 首歌曲")
        self.set_track(None)
        self.music_list.delete(*self.music_list.get_children())
        for index, track in enumerate(self.metadata["tracks"]):
            self.music_list.insert("", "end", iid=str(index), values=(track.get("title", Path(track["file"]).stem), track.get("artist", "")))

    def set_track(self, index):
        self.track = index
        item = self.metadata["tracks"][index] if index is not None else {}
        self.track_title.set(item.get("title", Path(item.get("file", "")).stem))
        self.artist.set(item.get("artist", ""))
        self.track_baseline = self.track_title.get(), self.artist.get()

    def track_dirty(self):
        return self.track is not None and self.track_baseline != (self.track_title.get(), self.artist.get())

    def select_track(self, event=None):
        rows = self.music_list.selection()
        if not rows or self.track == int(rows[0]):
            return
        if self.track_dirty() and not messagebox.askyesno("有未保存的歌曲信息",
                "放弃当前歌曲的编辑？", parent=self.app.root):
            self.music_list.selection_set(str(self.track))
        else:
            self.set_track(int(rows[0]))

    def dirty(self):
        return bool(self.metadata and (self.title.get() != self.metadata["title"] or self.track_dirty()))

    def save_playlist_name(self):
        if self.track_dirty():
            raise EditError("请先点击“保存歌曲信息”。")
        if self.metadata["title"] == self.title.get():
            self.app.status.set("歌单名称没有变化。")
            return
        folder = self.app.project.save_playlist(self.selected, self.title.get(), expected=self.expected)
        self.refresh()
        self.activate(folder)
        self.app.note("修改歌单", self.title.get())

    def save_track(self):
        if not self.track_dirty():
            self.app.status.set("请选择并修改一首歌曲。")
            return
        item = self.metadata["tracks"][self.track]
        track = item["file"], self.track_title.get(), self.artist.get()
        draft_title = self.title.get()
        index = self.track
        folder = self.app.project.save_playlist(self.selected, self.metadata["title"], track=track, expected=self.expected)
        self.refresh()
        self.activate(folder)
        self.title.set(draft_title)
        self.music_list.selection_set(str(index))
        self.set_track(index)
        self.app.note("修改歌曲", self.track_title.get())

    def add_songs(self):
        if self.dirty():
            raise EditError("请先保存正在编辑的歌单或歌曲。")
        files = choose_files(self.app.root, "选择本机歌曲", AUDIO_TYPES)
        if files:
            folder = self.app.project.save_playlist(self.selected, self.title.get(), files, expected=self.expected)
            self.refresh()
            self.activate(folder)
            self.app.note("添加歌曲", self.title.get(), count=len(files))

    def new(self):
        if not self.can_leave():
            return
        dialog = tm_window(self.app.root, "新增 BGM 歌单", 550, 300)
        frame = ttk.Frame(dialog, padding=18)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)
        title, info = tk.StringVar(), tk.StringVar(value="请从电脑选至少一首歌曲")
        first = field(frame, 0, "歌单名称", title)
        songs = []

        def pick():
            picked = choose_files(dialog, "选择本机歌曲", AUDIO_TYPES)
            if picked:
                songs[:] = picked
                info.set(f"已选 {len(songs)} 首 · " + "、".join(Path(s).name for s in songs[:3]))

        def save():
            folder = self.app.project.save_playlist(None, title.get(), songs)
            self.refresh()
            self.activate(folder)
            self.app.note("新增歌单", self.title.get(), count=len(songs))
            dialog.destroy()

        ttk.Button(frame, text="选择歌曲…", command=pick).grid(row=1, columnspan=2, sticky="w", pady=(10, 0))
        ttk.Label(frame, textvariable=info, wraplength=480, style="Muted.TLabel").grid(row=2, columnspan=2, sticky="w", pady=10)
        ttk.Button(frame, text="创建歌单", style="Accent.TButton",
                   command=lambda: self.app.perform(save, dialog)).grid(row=3, column=1, sticky="e")
        first.focus_set()


class ReleaseEditor(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=12)
        self.app = app
        self.columnconfigure(0, weight=3)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(0, weight=1)
        draft_panel = ttk.Frame(self, style="Card.TFrame", padding=16)
        draft_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        ttk.Label(draft_panel, text="本次更新日志", style="CardTitle.TLabel").pack(anchor="w")
        ttk.Label(draft_panel, text="保存内容会带入预设。每行一条，可以增删或改写。",
                  style="CardMuted.TLabel", wraplength=430).pack(anchor="w", pady=(4, 10))
        self.draft = editor(draft_panel, height=10)
        write_to(self.draft, app.state["draft"])
        self.draft.pack(fill="both", expand=True)
        draft_actions = ttk.Frame(draft_panel, style="Card.TFrame")
        draft_actions.pack(fill="x", pady=(10, 0))
        ttk.Button(draft_actions, text="保存日志草稿", command=lambda: app.perform(self.save_draft)).pack(side="left")
        ttk.Button(draft_actions, text="查看已有日志", command=lambda: app.perform(self.history)).pack(side="left", padx=6)
        ttk.Button(draft_actions, text="一键上传 GitHub", style="Accent.TButton",
                   command=lambda: app.perform(app.review_upload)).pack(side="right")
        preset_panel = ttk.Frame(self, style="Card.TFrame", padding=16)
        preset_panel.grid(row=0, column=1, sticky="nsew")
        ttk.Label(preset_panel, text="日志预设", style="CardTitle.TLabel").pack(anchor="w")
        self.kind = tk.StringVar(value=next(iter(PRESETS)))
        choices = ttk.Combobox(preset_panel, textvariable=self.kind, values=list(PRESETS), state="readonly")
        choices.pack(fill="x", pady=(10, 6))
        choices.bind("<<ComboboxSelected>>", lambda _: self.switch_preset())
        ttk.Label(preset_panel, text="用 {title} 代入名称。可用的其他字段见下方。",
                  style="CardMuted.TLabel", wraplength=290).pack(anchor="w", pady=(3, 7))
        self.hint = ttk.Label(preset_panel, style="CardMuted.TLabel", wraplength=290)
        self.hint.pack(anchor="w", pady=(0, 8))
        self.preset = editor(preset_panel, height=5)
        self.preset.pack(fill="x")
        self.current_kind = None
        ttk.Button(preset_panel, text="保存当前预设", command=lambda: app.perform(self.save_preset)).pack(anchor="e", pady=(8, 20))
        self.switch_preset()

    def save_draft(self):
        self.app.state["draft"] = contents(self.draft)
        self.app.save_state()
        self.app.status.set("更新日志草稿已保存在本机。")

    def switch_preset(self):
        kind = self.kind.get()
        if self.unsaved_preset() and not messagebox.askyesno("日志预设",
                "放弃还没保存的预设文字？", parent=self.app.root):
            self.kind.set(self.current_kind)
            return
        self.current_kind = kind
        write_to(self.preset, self.app.state["presets"][kind])
        extra = {
            "新增课程": "{year} 学年 · {category} 分类",
            "新增课程子页": "{course} 课程名",
            "新增番剧": "{shelf} 栏目 · {season} 季度",
            "修改番剧": "{shelf} 栏目 · {season} 季度",
            "添加课程资料": "{count} 文件数",
            "新增歌单": "{count} 歌曲数",
            "添加歌曲": "{count} 歌曲数",
        }.get(kind)
        self.hint.configure(text=extra or "")

    def unsaved_preset(self):
        return self.current_kind is not None and contents(self.preset).strip() != self.app.state["presets"][self.current_kind]

    def save_preset(self):
        kind = self.kind.get()
        value = contents(self.preset).strip()
        if not value:
            raise EditError("请填写预设文字。")
        self.app.state["presets"][kind] = value
        self.save_draft()
        self.app.status.set(f"“{kind}”预设已保存，下次同类改动会套用它。")

    def history(self):
        window = tm_window(self.app.root, "已有更新日志", 780, 560)
        body = editor(window, height=16)
        body.pack(fill="both", expand=True, padx=14, pady=14)
        source = decoded(raw(self.app.project.root / LOG))
        entries = source.partition("<!-- changelog:entries -->")[-1]
        visible = "\n".join(line for line in entries.splitlines() if not line.lstrip().startswith(("<!", "<div", "</div")))
        write_to(body, visible.strip(), readonly=True)


class PreviewHandler(SimpleHTTPRequestHandler):
    def handle(self):
        # Switching shelves can cancel in-flight poster downloads.
        try:
            super().handle()
        except (ConnectionResetError, BrokenPipeError, ConnectionAbortedError):
            pass

    def do_GET(self):
        if not serve_handler(self, self.server.project_root):
            super().do_GET()

    def do_POST(self):
        if not serve_handler(self, self.server.project_root):
            self.send_error(404)

    def log_message(self, format, *args):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


class Manager:
    def __init__(self, root, project):
        self.root = root
        self.project = project
        self.output = project.root / "output"
        self.state_path = self.output / "site-manager.json"
        self.state = self.load_state()
        self.busy = False
        self.job_tab = None
        self.close_after_job = tk.BooleanVar(value=False)
        self.preview = None
        self.status = tk.StringVar(value="选中一个条目即可编辑。")
        self.style()
        root.title(TITLE)
        root.configure(background=BG)
        root.geometry(f"1100x{max(660, min(860, root.winfo_screenheight() - 110))}")
        root.minsize(990, 660)
        root.protocol("WM_DELETE_WINDOW", self.close)

        header = ttk.Frame(root, style="Header.TFrame", padding=(20, 10))
        header.pack(fill="x")
        titles = ttk.Frame(header, style="Header.TFrame")
        titles.pack(side="left")
        ttk.Label(titles, text="茶会网站管理器", style="HeaderTitle.TLabel").pack(side="left")
        ttk.Label(titles, text="KING桑の放课后茶会", style="HeaderSub.TLabel").pack(side="left", padx=16)
        for label, action, style in [
                ("一键上传 GitHub", self.review_upload, "Accent.TButton"),
                ("本机预览", self.show_preview, "TButton"),
                ("打开网站", lambda: webbrowser.open(ONLINE), "TButton")]:
            ttk.Button(header, text=label, style=style,
                       command=lambda fn=action: self.perform(fn)).pack(side="right", padx=(7, 0))

        footer = ttk.Frame(root, padding=(20, 6))
        footer.pack(side="bottom", fill="x")
        ttk.Label(footer, textvariable=self.status, style="Muted.TLabel").pack(side="left")
        ttk.Button(footer, text="操作指南", command=lambda: os.startfile(self.project.root / "网站操作指南.html")).pack(side="right")

        self.tabs = ttk.Notebook(root)
        self.tabs.pack(fill="both", expand=True, padx=8, pady=(8, 3))
        self.pages = PageEditor(self.tabs, self)
        self.anime = AnimeEditor(self.tabs, self)
        self.music = MusicEditor(self.tabs, self)
        self.release = ReleaseEditor(self.tabs, self)
        for tab, label in [(self.pages, "页面与课程"), (self.anime, "追番日记"),
                           (self.music, "BGM 歌单"), (self.release, "更新日志")]:
            self.tabs.add(tab, text=label)
        root.bind("<Control-s>", self.shortcut_save)
        root.bind("<Escape>", self.dismiss_job)
        self.visibility_check = None
        if sys.platform == "win32":
            root.bind("<Map>", self.on_restore, add=True)
            root.bind("<FocusIn>", self.on_restore, add=True)
            root.bind("<Configure>", self.on_restore, add=True)

    def on_restore(self, event):
        if event.widget is not self.root and event.type != tk.EventType.FocusIn:
            return
        if self.visibility_check:
            self.root.after_cancel(self.visibility_check)
        self.visibility_check = self.root.after(220, self.check_windows)

    def check_windows(self):
        self.visibility_check = None
        check_visible(self.root)

    def style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", background=BG, foreground=INK, font=FONT)
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG)
        style.configure("Muted.TLabel", foreground=MUTED)
        style.configure("Header.TFrame", background="#362632")
        style.configure("HeaderTitle.TLabel", background="#362632", foreground="#fff8fb",
                        font=("Microsoft YaHei UI", 20, "bold"))
        style.configure("HeaderSub.TLabel", background="#362632", foreground="#e3c9da")
        style.configure("Card.TFrame", background=CARD)
        style.configure("Card.TLabel", background=CARD)
        style.configure("CardTitle.TLabel", background=CARD, font=("Microsoft YaHei UI", 13, "bold"))
        style.configure("CardMuted.TLabel", background=CARD, foreground=MUTED)
        style.configure("TButton", background=CARD, bordercolor=LINE, padding=(10, 6))
        style.map("TButton", background=[("active", "#f4e8f0")])
        style.configure("Tool.TButton", padding=(9, 4), background="#fcfafc", bordercolor=LINE)
        style.configure("Pressed.Tool.TButton", background="#edd5e4", foreground=ACCENT)
        style.configure("Accent.TButton", background=ACCENT, foreground="#ffffff", bordercolor=ACCENT, padding=(12, 6))
        style.map("Accent.TButton", background=[("active", ACCENT_HOVER)])
        style.configure("TEntry", fieldbackground=CARD, padding=4, bordercolor=LINE)
        style.configure("TCombobox", fieldbackground=CARD, padding=4, bordercolor=LINE)
        style.map("TCombobox", fieldbackground=[("readonly", CARD)],
                  selectbackground=[("readonly", CARD)], selectforeground=[("readonly", INK)])
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", background="#eee6ec", padding=(18, 9))
        style.map("TNotebook.Tab", background=[("selected", CARD)], foreground=[("selected", ACCENT)])
        style.configure("Treeview", background=CARD, fieldbackground=CARD, rowheight=28)
        style.map("Treeview", background=[("selected", "#eddae5")], foreground=[("selected", INK)])

    def load_state(self):
        values = raw(self.state_path)
        state = json.loads(decoded(values)) if values else {}
        presets = PRESETS | state.get("presets", {})
        return {"presets": presets, "draft": state.get("draft", ""), "batch": state.get("batch", "")}

    def save_state(self):
        self.project.apply([("output/site-manager.json", json_text(self.state), raw(self.state_path))])

    def note(self, kind, title, **fields):
        values = {"title": title} | fields
        line = self.state["presets"][kind]
        for key, value in values.items():
            line = line.replace("{" + key + "}", str(value))
        draft = contents(self.release.draft).strip()
        if line not in draft.splitlines():
            write_to(self.release.draft, "\n".join(filter(None, (draft, line))))
        self.state["draft"] = contents(self.release.draft)
        self.save_state()
        self.status.set(f"已保存《{title}》，日志草稿已更新。")

    def perform(self, action, parent=None):
        try:
            action()
        except (ValueError, OSError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
            text = str(error).strip() or "这项操作未完成，请查看本机文件。"
            messagebox.showerror("网站管理器", text, parent=parent or self.root)

    def shortcut_save(self, event=None):
        if self.busy:
            return "break"
        current = self.tabs.select()
        if current == str(self.pages):
            self.perform(self.pages.save)
        elif current == str(self.anime):
            self.perform(self.anime.save)
        elif current == str(self.music):
            self.perform(self.music.save_track if self.music.track_dirty() else self.music.save_playlist_name)
        elif current == str(self.release):
            self.perform(self.release.save_draft)
        return "break"

    def git(self, *args):
        process = subprocess.run(["git", *args], cwd=self.project.root, capture_output=True,
                                 creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if process.returncode:
            raise EditError(process.stderr.decode("utf-8", "replace").strip() or "Git 检查失败。")
        return process.stdout.decode("utf-8", "replace")

    def changed_files(self):
        arguments = [
            ("diff", "--no-renames", "--name-only", "-z", "HEAD"),
            ("diff", "--cached", "--no-renames", "--name-only", "-z"),
            ("ls-files", "--others", "--exclude-standard", "-z"),
        ]
        return sorted(set("".join(self.git(*args) for args in arguments).split("\0")) - {""})

    def saved_editors(self):
        for editor_panel in (self.pages, self.anime, self.music):
            if editor_panel.dirty():
                self.tabs.select(editor_panel)
                self.status.set("这个页面有未保存的内容。")
                messagebox.showinfo("先保存内容", "请先保存编辑框的改动，再预览或上传。", parent=self.root)
                return False
        return True

    def review_upload(self):
        if self.busy:
            self.tabs.select(self.job_tab)
            return
        if not self.saved_editors():
            return
        self.tabs.select(self.release)
        self.release.save_draft()
        day = datetime.now(CHINA_TIME).date().isoformat()
        before = raw(self.project.root / LOG)
        batch = self.state["batch"] or uuid.uuid4().hex
        draft = contents(self.release.draft)
        log = prepare_release_log(decoded(before), draft, batch, day)
        log_changed = log != decoded(before)
        head = self.git("rev-parse", "HEAD").strip()
        paths = set(self.changed_files())
        if log_changed:
            paths.add(LOG)
        dialog = tm_window(self.root, "上传前审阅", 710, 560)
        frame = ttk.Frame(dialog, padding=16)
        frame.pack(fill="both", expand=True)
        now = f"{day} · {len(paths)} 个本机改动文件"
        ttk.Label(frame, text=now, font=("Microsoft YaHei UI", 13, "bold")).pack(anchor="w")
        ttk.Label(frame, text="清单包含本机尚未提交的文件。确认后推送至本站仓库，由 GitHub Pages 自动部署。",
                  style="Muted.TLabel").pack(anchor="w", pady=(4, 12))
        bottom = ttk.Frame(frame)
        bottom.pack(side="bottom", fill="x", pady=(10, 0))
        files = editor(frame, height=10, font=("Consolas", 10))
        files.pack(fill="both", expand=True)
        text = "\n".join(sorted(paths)) if paths else "没有新的文件改动。可以重试上一次未推送的提交。"
        pending = self.git("log", "--oneline", "origin/main..HEAD").strip()
        if pending:
            text += "\n\n已保存、尚待推送的提交\n\n" + pending
        write_to(files, "将随本次提交上传的文件\n\n" + text + "\n\n本次日志\n\n"
                 + (draft.strip() or "没有手写日志时，上传脚本会尝试根据文件改动补充摘要。"), readonly=True)

        def start():
            if log_changed:
                self.project.apply([(LOG, log, before)])
            self.state["batch"] = batch
            self.save_state()
            manifest = "output/manager-upload.json"
            # The uploader checks both the starting revision and the reviewed list.
            self.project.apply([(manifest, json_text({"head": head, "paths": sorted(paths)}),
                                 raw(self.project.root / manifest))])
            dialog.destroy()
            self.run_job("GitHub 上传", ["--reviewed-files", manifest], self.upload_complete)

        ttk.Button(bottom, text="返回编辑", command=dialog.destroy).pack(side="left")
        ttk.Button(bottom, text="确认上传", style="Accent.TButton",
                   command=lambda: self.perform(start, dialog)).pack(side="right")

    def upload_complete(self):
        write_to(self.release.draft, "")
        self.state["draft"] = self.state["batch"] = ""
        self.save_state()
        self.status.set("GitHub 上传流程已完成。可在 GitHub Actions 查看部署。")

    def show_preview(self):
        if self.busy:
            self.tabs.select(self.job_tab)
            return
        if not self.saved_editors():
            return
        if self.preview is None:
            handler = partial(PreviewHandler, directory=str(self.output / "manager-preview"))
            self.preview = ThreadingHTTPServer(("127.0.0.1", 0), handler)
            self.preview.project_root = self.project.root
            address = self.preview.server_port
            threading.Thread(target=self.preview.serve_forever, daemon=True).start()
        else:
            address = self.preview.server_port
        self.run_job("本机预览", ["--preview-port", str(address)], self.preview_complete)

    def preview_complete(self):
        if self.close_after_job.get():
            return
        port = self.preview.server_port
        webbrowser.open(f"http://127.0.0.1:{port}/")
        self.status.set(f"本机预览已打开。端口 {port}，再次点击可刷新内容。")

    def dismiss_job(self, event=None):
        if self.job_tab is not None and not self.busy and self.tabs.select() == str(self.job_tab):
            self.tabs.select(self.previous_tab)
            self.job_tab.destroy()
            self.job_tab = None
            return "break"

    def run_job(self, title, arguments, on_success):
        # Keep all progress inside the main window. A transient window with a Tk
        # grab can disappear during a display change and block the entire editor.
        if self.busy:
            return
        if self.job_tab is not None:
            if self.tabs.select() == str(self.job_tab):
                self.tabs.select(self.previous_tab)
            self.job_tab.destroy()
        self.previous_tab = self.tabs.select()
        frame = self.job_tab = ttk.Frame(self.tabs, padding=14)
        self.tabs.add(frame, text="任务进度")
        self.tabs.select(frame)
        editing_tabs = [self.pages, self.anime, self.music, self.release]
        for tab in editing_tabs:
            self.tabs.tab(tab, state="disabled")
        heading = ttk.Label(frame, text=f"{title}进行中…", font=("Microsoft YaHei UI", 15, "bold"))
        heading.pack(anchor="w", pady=(0, 8))
        output = editor(frame, height=14, font=("Consolas", 10))
        output.pack(fill="both", expand=True)
        output.configure(state="disabled")
        controls = ttk.Frame(frame)
        controls.pack(fill="x", pady=(10, 0))
        progress = ttk.Progressbar(controls, mode="indeterminate", length=190)
        progress.pack(side="left")
        progress.start(14)
        if title == "GitHub 上传":
            ttk.Button(controls, text="查看 GitHub Actions", command=lambda: webbrowser.open(ACTIONS)).pack(side="left", padx=8)
        self.close_after_job.set(False)
        exit_option = ttk.Checkbutton(controls, text="任务结束后退出管理器", variable=self.close_after_job)
        exit_option.pack(side="right")
        self.busy = True
        self.status.set(f"{title}进行中。任务结束后可继续编辑。")
        messages = queue.Queue()

        def work():
            code = 1
            try:
                env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
                python = Path(sys.executable)
                if python.name.lower() == "pythonw.exe":
                    python = python.with_name("python.exe")
                with subprocess.Popen([str(python), "scripts/upload-github.py", *arguments],
                        cwd=self.project.root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                        encoding="utf-8", errors="replace",
                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as process:
                    for line in process.stdout:
                        messages.put(line)
                    code = process.wait()
            except Exception as error:
                messages.put(str(error) + "\n")
            finally:
                messages.put(code)

        def finish(code):
            self.busy = False
            for tab in editing_tabs:
                self.tabs.tab(tab, state="normal")
            progress.stop()
            progress.destroy()
            exit_option.destroy()
            heading.configure(text=title + ("已完成" if code == 0 else "未完成"))
            ttk.Button(controls, text="返回编辑", command=self.dismiss_job).pack(side="right")
            if code == 0:
                self.perform(on_success)
            else:
                self.status.set(f"{title}未完成。保存的内容仍在本机，请查看窗口里的报错。")
            if self.close_after_job.get():
                self.root.after_idle(self.close)

        def drain():
            batch = []
            for _ in range(250):
                try:
                    message = messages.get_nowait()
                except queue.Empty:
                    break
                if isinstance(message, int):
                    self.append_output(output, "".join(batch))
                    finish(message)
                    return
                batch.append(message)
            self.append_output(output, "".join(batch))
            self.root.after(100, drain)

        try:
            threading.Thread(target=work, daemon=True).start()
        except RuntimeError:
            finish(1)
            raise
        self.root.after(100, drain)

    @staticmethod
    def append_output(box, text):
        if text:
            box.configure(state="normal")
            box.insert("end", text)
            box.see("end")
            box.configure(state="disabled")

    def close(self):
        if self.busy:
            self.tabs.select(self.job_tab)
            self.close_after_job.set(True)
            self.status.set("任务结束后将退出管理器。取消勾选可继续使用。")
            return
        if any(p.dirty() for p in (self.pages, self.anime, self.music)) or self.release.unsaved_preset():
            if not messagebox.askyesno("有未保存的内容", "退出并放弃编辑框内还没保存的内容？", parent=self.root):
                return
        self.state["draft"] = contents(self.release.draft)
        self.save_state()
        if self.visibility_check:
            self.root.after_cancel(self.visibility_check)
        if self.preview:
            self.preview.shutdown()
            self.preview.server_close()
        self.root.destroy()


def main():
    parser = argparse.ArgumentParser(description="茶会网站管理器")
    parser.add_argument("--project", type=Path, default=ROOT,
                        help="使用另一份同结构的网站目录（用于本机演练）")
    parser.add_argument("--restore-secondary", action="store_true",
                        help="仅将已打开的管理器移回副屏，不切换前台应用")
    args = parser.parse_args()
    project = SiteProject(args.project)
    root = None
    try:
        with manager_lock(project):
            if args.restore_secondary:
                print("没有已打开的管理器。")
                return 1
            root = tk.Tk()
            root.withdraw()
            app = Manager(root, project)
            root.report_callback_exception = lambda cls, error, trace: messagebox.showerror(
                "网站管理器", str(error), parent=app.root)
            root.deiconify()
            root.lift()
            root.mainloop()
    except AlreadyRunning as running:
        try:
            if running.pid is None and project.root != ROOT:
                raise RuntimeError(str(running))
            count = restore_running(running.pid, secondary=args.restore_secondary)
            if args.restore_secondary:
                print(f"已找回管理器和 {count} 个弹窗。")
            return 0
        except (OSError, RuntimeError) as error:
            if args.restore_secondary:
                print(str(error))
            else:
                messagebox.showwarning("网站管理器已打开", str(error))
            return 1
    except (OSError, ValueError, KeyError, tk.TclError) as error:
        if args.restore_secondary:
            print(str(error))
            return 1
        messagebox.showerror("网站管理器无法打开", str(error), parent=root)
        if root is not None:
            root.destroy()
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
