"""Native WYSIWYG editing for course notes, using Tk's Chinese IME and selection."""
from __future__ import annotations

from dataclasses import replace
from itertools import groupby
from pathlib import Path
from time import monotonic
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText
from urllib.parse import unquote

from PIL import Image, ImageOps, ImageTk

from manager_windows import place_dialog
from visual_markdown import BOLD, HREF, ITALIC, STRIKE, Block, KINDS, PLAIN, parse, serialize, table_rows, valid_link
from visual_table import edit_table

ACCENT, INK, BORDER = "#903f6a", "#342933", "#e4dae1"
FONT = "Microsoft YaHei UI"
BULLETS = ("项目列表", "编号列表")
FORMATS = (("加粗", BOLD, "<Control-b>"), ("斜体", ITALIC, "<Control-i>"), ("删除线", STRIKE, "<Control-Shift-X>"))


class RichEditor(ttk.Frame):
    def __init__(self, parent, docs=None):
        super().__init__(parent, style="Card.TFrame")
        self.docs = Path(docs).resolve() if docs else None
        self.page, self.pending = "", {}
        self.photos, self.font_tags = {}, {}
        self.source_mode = False
        self.typing = None
        self.undo, self.redo = [], []
        self.rowconfigure(1, weight=1)
        self.columnconfigure(0, weight=1)
        bar = ttk.Frame(self, style="Card.TFrame")
        bar.grid(row=0, sticky="ew", pady=(0, 7))
        bar.columnconfigure(1, weight=1)
        inline = ttk.Frame(bar, style="Card.TFrame")
        inline.grid(row=0, column=0, sticky="w")
        actions = ttk.Frame(bar, style="Card.TFrame")
        actions.grid(row=0, column=1, sticky="ew")

        def fit_toolbar(event):
            # Keep the source switch reachable in narrow windows and at high DPI.
            wrap = event.width < inline.winfo_reqwidth() + actions.winfo_reqwidth()
            actions.grid_configure(row=int(wrap), column=0 if wrap else 1,
                                   columnspan=2 if wrap else 1, pady=(4 if wrap else 0, 0))

        bar.bind("<Configure>", fit_toolbar)
        self.kind = tk.StringVar(value="正文")
        self.menu = ttk.Combobox(inline, textvariable=self.kind, width=8, values=list(KINDS), state="readonly")
        self.menu.bind("<<ComboboxSelected>>", lambda _: self.change_kind(self.kind.get()))
        self.menu.pack(side="left", padx=(0, 5))
        self.buttons = []

        def tool(parent, title, fn):
            btn = ttk.Button(parent, text=title, width=0, padding=(7, 4), command=fn,
                             style="Tool.TButton", takefocus=False)
            btn.pack(side="left", padx=(0, 2))
            self.buttons.append(btn)

        for title, key, _ in FORMATS:
            tool(inline, title, lambda k=key: self.mark(k))
        tool(inline, "链接", self.link)
        tool(actions, "列表", lambda: self.change_kind("项目列表", True))
        tool(actions, "引用", lambda: self.change_kind("引用", True))
        tool(actions, "表格", self.table)
        tool(actions, "撤销", lambda: self.travel(False))
        tool(actions, "重做", lambda: self.travel(True))
        self.toggle = ttk.Button(actions, text="查看源码", command=self.switch, style="Tool.TButton", width=9)
        self.toggle.pack(side="right")
        common = dict(height=6, width=25, wrap="char", bd=0, background="white", foreground=INK,
                      insertbackground=ACCENT, highlightthickness=1, highlightbackground=BORDER,
                      selectbackground="#efd6e5", selectforeground=INK, inactiveselectbackground="#ecd8e2",
                      highlightcolor="#b67396", exportselection=False, padx=18, pady=14, spacing2=5)
        self.source = ScrolledText(self, **common, font=("Consolas", 11), undo=True)
        self.rich = t = ScrolledText(self, **common, font=(FONT, 11), undo=False,
                                     spacing1=5, spacing3=6, insertwidth=2)
        self.source.grid(row=1, column=0, sticky="nsew")
        self.source.grid_remove()
        t.grid(row=1, column=0, sticky="nsew")
        t.tag_configure("quote", background="#f9f3f7", foreground="#755668", lmargin1=8, lmargin2=26)
        t.tag_configure("list", lmargin1=6, lmargin2=30, spacing1=2, spacing3=2)
        t.tag_configure("marker", foreground=ACCENT, font=(FONT, 11, "bold"))
        t.tag_configure("locked", background="#f5f3f7", foreground="#716478", font=(FONT, 10),
                        lmargin1=7, lmargin2=7, spacing1=6, spacing3=6)
        t.tag_configure("component", foreground="#95567c", font=(FONT, 9, "bold"))
        t.tag_configure("url", foreground="#9a426f", underline=1)
        t.tag_configure("strike", overstrike=True)
        t.tag_configure("mono", foreground="#79552e", background="#fff6eb")
        t.tag_configure("heading", spacing1=12, spacing3=9, foreground="#372837")
        self.hint = tk.StringVar()
        ttk.Label(self, textvariable=self.hint, style="CardMuted.TLabel", width=1).grid(
            row=2, sticky="ew", pady=(5, 0))
        # Intercept the Text operations rather than KeyPress: this also covers
        # IME composition, clipboard, context menus and non-ASCII keystrokes.
        self.original = t._w + "_native"
        t.tk.call("rename", t._w, self.original)
        t.tk.createcommand(t._w, self._proxy)
        t.bind("<Destroy>", lambda _: t.tk.deletecommand(t._w), add=True)
        for _, key, sequence in FORMATS:
            t.bind(sequence, lambda _, k=key: (self.mark(k), "break")[1])
        for sequence, fn in [("<Control-k>", self.link), ("<Control-z>", lambda: self.travel(False)),
                             ("<Control-y>", lambda: self.travel(True)), ("<Control-Shift-Z>", lambda: self.travel(True)),
                             ("<<Paste>>", self.paste), ("<Return>", self.enter), ("<KP_Enter>", self.enter),
                             ("<BackSpace>", self.backspace)]:
            t.bind(sequence, lambda _, action=fn: (action(), "break")[1])
        for event in ("<ButtonRelease-1>", "<KeyRelease>", "<FocusIn>"):
            t.bind(event, self.sync, add=True)
        t.bind("<Button-1>", self.reset_typing, add=True)
        t.bind("<Double-Button-1>", self.open_link, add=True)
        self.load("")

    def native(self, *args):
        return self.rich.tk.call(self.original, *args)

    def _proxy(self, operation, *args):
        if operation in ("insert", "delete", "replace"):
            if not args:
                return ""
            start = self.position(args[0])
            if operation == "insert":
                end, value = start, args[1]
            else:
                end = self.position(args[1] if len(args) > 1 else self.rich.index(args[0]) + "+1c")
                value = args[2] if operation == "replace" else ""
            self.replace(start, end, value)
            return ""
        return self.native(operation, *args)

    def load(self, value, page="", pending=None):
        self.page, self.pending = page, pending or {}
        self.photos.clear()
        self.undo.clear()
        self.redo.clear()
        self.typing = None
        self.header, self.blocks, self.tail = parse(value)
        if self.source_mode:
            self.set_source(value)
        self.draw()
        self.rich.yview_moveto(0)
        self.move(0, 0, see=False)

    def set_source(self, value):
        self.source.delete("1.0", "end")
        self.source.insert("1.0", value)
        self.source.mark_set("insert", "1.0")
        self.source.edit_reset()
        self.source.yview_moveto(0)

    def value(self):
        if self.source_mode:
            return self.source.get("1.0", "end-1c")
        return serialize(self.header, self.blocks, self.tail)

    def switch(self):
        value = self.value()
        if self.source_mode:
            self.source_mode = False
            self.toggle.configure(text="查看源码")
            self.menu.configure(state="readonly")
            self.source.grid_remove()
            self.rich.grid()
            for btn in self.buttons:
                btn.configure(state="normal")
            if value != serialize(self.header, self.blocks, self.tail):
                self.record()
                self.header, self.blocks, self.tail = parse(value)
                self.draw()
                self.move(0, 0)
            self.rich.focus_set()
            self.sync()
        else:
            self.source_mode = True
            self.rich.grid_remove()
            self.source.grid()
            self.set_source(value)
            self.toggle.configure(text="可视化编辑")
            self.menu.configure(state="disabled")
            for btn in self.buttons[:-2]:
                btn.configure(state="disabled")
            for btn in self.buttons[-2:]:
                btn.configure(state="normal")
            row, _ = self.position("insert")
            start = serialize(self.header, self.blocks[:row], self.blocks[row].gap).count("\n") + 1
            self.source.mark_set("insert", f"{start}.0")
            self.source.see("insert")
            self.hint.set("源码模式  ·  可编辑公式、HTML 和表格，切回可视化后查看正文。")
            self.source.focus_set()

    @staticmethod
    def marker(block):
        if block.locked:
            return "  " + block.locked + "    "
        if block.kind == "项目列表":
            return "•   "
        if block.kind == "编号列表":
            return block.prefix.strip() + "   "
        return "▏ " if block.kind == "引用" else ""

    def position(self, index):
        t = self.rich
        idx = t.index(index)
        if t.compare(idx, ">", "end-1c"):
            idx = t.index("end-1c")
        row = min(int(idx.split(".")[0]) - 1, len(self.blocks) - 1)
        block = self.blocks[row]
        col = len(t.get(f"{row+1}.0", idx)) - len(self.marker(block))
        return row, max(0, min(col, len(block.text)))

    def index(self, row, col):
        # Tk 8.6 columns use UTF-16 units, while +Nc moves by characters.
        length = col + len(self.marker(self.blocks[row]))
        return self.rich.index(f"{row+1}.0 +{length}c")

    def move(self, row, col, see=True):
        self.rich.mark_set("insert", self.index(row, col))
        if see:
            self.rich.see("insert")
        self.sync()

    def image(self, src):
        if src in self.photos:
            return self.photos[src]
        if not self.docs or not src or ":" in src or src.startswith(("/", "\\")):
            return None
        try:
            file = (self.docs / self.page).parent / unquote(src)
            file = file.resolve()
            if not file.is_relative_to(self.docs):
                return None
            with Image.open(self.pending.get(file, file)) as im:
                im.thumbnail((380, 170))
                photo = ImageTk.PhotoImage(ImageOps.exif_transpose(im), master=self.rich)
            self.photos[src] = photo
            return photo
        except (OSError, ValueError, Image.DecompressionBombError, tk.TclError):
            return None

    def tags(self, block, style):
        bold, italic, link, code, strike = style
        level = block.prefix.count("#")
        size = (11, 19, 16, 14, 13, 12, 11)[level]
        bold = bold or bool(level) or (block.html and "<strong" in block.html[0]) or False
        link = link or (block.html and "<a " in block.html[0])
        font = f"font{size}_{int(bold)}{int(italic)}{int(code)}"
        if font not in self.font_tags:
            attrs = ("bold " if bold else "") + ("italic" if italic else "")
            self.rich.tag_configure(font, font=("Consolas" if code else FONT, size, attrs.strip()))
            self.font_tags[font] = True
        tags = [font]
        if level:
            tags.append("heading")
        if block.kind in BULLETS:
            tags.append("list")
        if block.kind == "引用":
            tags.append("quote")
        if link:
            tags.append("url")
        if strike:
            tags.append("strike")
        if code:
            tags.append("mono")
        return tuple(tags)

    def paint(self, row):
        block = self.blocks[row]
        marker = self.marker(block)
        end = f"{row+1}.end"
        if block.locked:
            self.native("insert", end, marker, ("locked", "component"))
            if block.locked == "表格" and table_rows(block.raw):
                self.native("insert", end, "双击编辑    ", ("locked", "url"))
            self.native("insert", end, block.text[:135] + ("…" if len(block.text) > 135 else ""), ("locked",))
            photo = self.image(block.image)
            if photo:
                self.rich.image_create(end, image=photo, padx=8, pady=6, align="center")
            return
        if marker:
            self.native("insert", end, marker, ("marker", "quote" if block.kind == "引用" else "list"))
        start = 0
        for style, group in groupby(block.styles):
            stop = start + sum(1 for _ in group)
            self.native("insert", end, block.text[start:stop], self.tags(block, style))
            start = stop
        if not block.text:
            for tag in self.tags(block, PLAIN):
                self.rich.tag_add(tag, end, end + "+1c")

    def draw(self):
        self.native("delete", "1.0", "end")
        if len(self.blocks) > 1:
            self.native("insert", "1.0", "\n" * (len(self.blocks) - 1))
        for i in range(len(self.blocks)):
            self.paint(i)
        self.rich.tag_raise("sel")

    def update_rows(self, first, last, new):
        # Only repaint affected paragraphs. Typing in large reports stays fast.
        t = self.rich
        a, b = f"{first+1}.0", f"{last+1}.end"
        t.tag_remove("sel", "1.0", "end")
        self.native("delete", a, b)
        if len(new) > 1:
            self.native("insert", a, "\n" * (len(new) - 1), ())
        self.blocks[first:last+1] = new
        for i in range(first, first + len(new)):
            self.paint(i)
        t.tag_raise("sel")

    def selection(self):
        sel = self.rich.tag_ranges("sel")
        if sel:
            return self.position(sel[0]), self.position(sel[1])
        point = self.position("insert")
        return point, point

    def snapshot(self):
        return self.header, self.blocks[:], self.tail, self.position("insert"), self.rich.yview()[0]

    def record(self, typing=False):
        now = monotonic()
        if not typing or not self.undo or now > self.merge_until or self.position("insert") != self.merge_at:
            self.undo.append(self.snapshot())
            del self.undo[:-90]
        self.redo.clear()
        self.merge_until = now + .8 if typing else 0
        self.merge_at = None

    def travel(self, forward):
        if self.source_mode:
            try:
                self.source.edit_redo() if forward else self.source.edit_undo()
            except tk.TclError:
                pass
            return
        stack, dest = (self.redo, self.undo) if forward else (self.undo, self.redo)
        if stack:
            dest.append(self.snapshot())
            self.header, self.blocks, self.tail, point, view = stack.pop()
            self.typing = self.merge_at = None
            self.merge_until = 0
            self.draw()
            self.rich.yview_moveto(view)
            self.move(*point)
        self.rich.focus_set()

    def style_at(self, row, col):
        styles = self.blocks[row].styles
        if not styles:
            return PLAIN
        left = styles[max(0, col-1)]
        if col and (col == len(styles) or left != styles[col]):
            right = styles[col] if col < len(styles) else PLAIN
            return tuple(x if x == y else z for x, y, z in zip(left, right, PLAIN))
        return left

    def reset_typing(self, event=None):
        self.typing = None

    def sync(self, event=None):
        if self.source_mode:
            return
        if event and getattr(event, "keysym", "") in ("Left", "Right", "Up", "Down", "Home", "End"):
            self.reset_typing()
        row, col = self.position("insert")
        block = self.blocks[row]
        a, b = self.selection()
        focus = self.blocks[a[0]]
        style = (focus.styles[a[1]] if a != b and a[1] < len(focus.styles) else
                 self.typing or self.style_at(row, col))
        self.kind.set(block.kind)
        for button, (_, key, _) in zip(self.buttons, FORMATS):
            button.configure(style="Pressed.Tool.TButton" if style[key] else "Tool.TButton")
        self.buttons[-2].configure(state="normal" if self.undo else "disabled")
        self.buttons[-1].configure(state="normal" if self.redo else "disabled")
        if block.locked == "表格" and table_rows(block.raw):
            self.hint.set("双击表格修改单元格，或点「表格」打开编辑窗口。")
        elif block.locked:
            self.hint.set(f"{block.locked}已保护  ·  回车在下方另起一段，点「查看源码」可修改此区块。")
        elif block.html:
            self.hint.set("网页组件  ·  可直接修改文字，原有布局会保留。")
        elif style[HREF]:
            self.hint.set("链接  ·  " + style[HREF][:66] + "    双击可修改")
        else:
            self.hint.set("可视化编辑   ·   选中文字设置格式，回车另起一段。灰色区块保留原稿。")

    def editable(self, first, last, formatting=False):
        blocked = any(b.locked or (b.html and (first != last or formatting)) for b in self.blocks[first:last+1])
        if blocked:
            self.hint.set("选区包含保护的网页组件，请单独编辑正文，或点「查看源码」。")
        return not blocked

    def replace(self, start, end, value, inline_styles=None):
        r, a = start
        s, b = end
        if start > end or (start == end and not value):
            return
        if not self.editable(r, s):
            return
        left, right = self.blocks[r], self.blocks[s]
        if left.html and "\n" in value:
            self.hint.set("网页组件内请逐行修改文字。")
            return
        parts = value.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        merge = len(value) == 1 and start == end and len(parts) == 1 and inline_styles is None
        self.record(merge)
        if inline_styles is None:
            inline_styles = (self.typing or self.style_at(r, a),) * len(parts[0])
        new = []
        for i, piece in enumerate(parts):
            block = left if i == 0 else Block("", prefix=new[-1].next_prefix())
            if i and block.kind in BULLETS:
                block = block.edit(gap="\n")
            text = (left.text[:a] if not i else "") + piece
            styles = left.styles[:a] + inline_styles if not i else (PLAIN,) * len(piece)
            col = len(text)
            if i == len(parts) - 1:
                text += right.text[b:]
                styles += right.styles[b:]
            new.append(block.edit(text=text, styles=styles))
        self.update_rows(r, s, new)
        if len(parts) > 1:
            self.typing = None
        self.move(r + len(parts) - 1, col)
        self.merge_at = self.position("insert")

    def enter(self):
        start, end = self.selection()
        r = start[0]
        block = self.blocks[r]
        if start == end and (block.locked or block.html):
            self.record()
            self.update_rows(r, r, [block, Block("")])
            self.move(r + 1, 0)
        elif start == end and not block.text and block.prefix:
            self.change_kind("正文")
        else:
            self.replace(start, end, "\n")

    def backspace(self):
        start, end = self.selection()
        r, col = start
        if start == end:
            if not col and self.blocks[r].prefix and not self.blocks[r].html:
                self.change_kind("正文")
                return
            if col:
                start = (r, col - 1)
            elif r:
                start = (r - 1, len(self.blocks[r-1].text))
        self.replace(start, end, "")

    def paste(self):
        try:
            value = self.clipboard_get()
        except tk.TclError:
            return
        self.replace(*self.selection(), value)

    def mark(self, key):
        (r, a), (s, b) = self.selection()
        if not self.editable(r, s, True):
            return
        self.rich.focus_set()
        if (r, a) == (s, b):
            style = list(self.typing or self.style_at(r, a))
            style[key] = not style[key]
            self.typing = tuple(style)
            self.sync()
            return
        self.record()
        rows = self.blocks[r:s+1]
        selected = [(i, j) for i, row in enumerate(rows)
                    for j in range(a if not i else 0, b if i == s-r else len(row.styles))]
        flag = not all(rows[i].styles[j][key] for i, j in selected)
        marks = [list(row.styles) for row in rows]
        for i, j in selected:
            old = marks[i][j]
            marks[i][j] = old[:key] + (flag,) + old[key+1:]
        self.update_rows(r, s, [row.edit(styles=tuple(fmt)) for row, fmt in zip(rows, marks)])
        self.typing = None
        self.rich.tag_add("sel", self.index(r, a), self.index(s, b))
        self.move(s, b)

    def change_kind(self, kind, toggle=False):
        (r, a), (s, b) = self.selection()
        if s > r and b == 0:
            s -= 1
        self.rich.focus_set()
        if not self.editable(r, s, True):
            self.kind.set(self.blocks[r].kind)
            return
        if toggle and self.blocks[r].kind == kind:
            kind = "正文"
        self.record()
        rows = []
        for n, block in enumerate(self.blocks[r:s+1]):
            prefix = f"{n+1}. " if kind == "编号列表" else KINDS[kind]
            gap = block.gap
            if kind in BULLETS and n:
                gap = "\n"
            elif r+n and gap == "\n" and kind not in BULLETS:
                gap = "\n\n"
            rows.append(block.edit(prefix=prefix, gap=gap))
        self.update_rows(r, s, rows)
        self.typing = None
        self.move(r, a)

    def open_link(self, event):
        row, col = self.position(f"@{event.x},{event.y}")
        block = self.blocks[row]
        if block.locked == "表格" and table_rows(block.raw):
            self.move(row, 0)
            self.table()
            return "break"
        if col < len(block.styles) and block.styles[col][HREF]:
            self.rich.tag_remove("sel", "1.0", "end")
            self.move(row, col)
            self.link()
            return "break"

    def table(self):
        row, _ = self.position("insert")
        block = self.blocks[row]
        editing = block.locked == "表格" and bool(table_rows(block.raw))

        def apply(raw):
            if editing and raw == block.raw:
                return
            self.record()
            table = parse(raw)[1][0]
            if editing or not (block.text or block.locked or block.html):
                self.update_rows(row, row, [replace(table, gap=block.gap)])
                self.move(row, 0)
            else:
                self.update_rows(row, row, [block, replace(table, gap="\n\n")])
                self.move(row+1, 0)
            self.rich.focus_set()

        edit_table(self.winfo_toplevel(), block.raw if editing else "", apply)

    def link(self):
        (r, a), (s, b) = self.selection()
        if not self.editable(r, s, True) or r != s:
            self.hint.set("请在同一段正文内选择要添加链接的文字。")
            return
        block = self.blocks[r]
        fmt = block.styles[min(a, len(block.styles)-1)] if block.styles else PLAIN
        href = fmt[HREF]
        if a == b and href:
            while a > 0 and block.styles[a-1][HREF] == href:
                a -= 1
            while b < len(block.text) and block.styles[b][HREF] == href:
                b += 1
        parent = self.winfo_toplevel()
        dialog = tk.Toplevel(parent)
        dialog.title("编辑链接" if href else "插入链接")
        place_dialog(dialog, parent, 465, 220)
        frame = ttk.Frame(dialog, padding=16)
        frame.pack(fill="both", expand=True)
        title = tk.StringVar(value=block.text[a:b])
        url = tk.StringVar(value=href)
        for label, variable in (("显示文字", title), ("网址或站内地址", url)):
            ttk.Label(frame, text=label).pack(anchor="w")
            box = ttk.Entry(frame, textvariable=variable)
            box.pack(fill="x", pady=(3, 9))
            if (variable == title and not title.get()) or (variable == url and title.get()):
                box.focus_set()

        def close():
            dialog.destroy()
            if parent.master is not None:
                parent.grab_set()
            self.rich.focus_set()

        def apply(remove=False):
            path = "" if remove else url.get().strip()
            label = title.get().strip()
            if not label or "\n" in label or "\r" in label or (not remove and not valid_link(path)):
                messagebox.showinfo("链接", "请填写显示文字和网址，例如 https://www.cc98.org/。", parent=dialog)
                return
            # Editing just the URL must keep any formatting on portions of the label.
            original = block.styles[a:b] if label == block.text[a:b] else (fmt,) * len(label)
            linked = tuple(style[:HREF] + (path,) + style[HREF+1:] for style in original)
            self.replace((r, a), (r, b), label, linked)
            self.typing = None
            close()

        dialog.protocol("WM_DELETE_WINDOW", close)
        dialog.bind("<Escape>", lambda _: close())
        dialog.bind("<Return>", lambda _: apply())
        ttk.Button(frame, text="确定", style="Accent.TButton", command=apply).pack(side="right")
        ttk.Button(frame, text="取消", command=close).pack(side="right", padx=8)
        if href:
            ttk.Button(frame, text="去掉链接", command=lambda: apply(True)).pack(side="left")
