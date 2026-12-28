"""Lossless Markdown blocks for the manager's native rich text control.

Keep untouched blocks verbatim, including link destinations, blank lines and
MkDocs components. Only render local images, never run imported HTML.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from html import escape, unescape
from itertools import groupby
import re
from urllib.parse import unquote, urlsplit

KINDS = {"正文": "", "大标题": "# ", "小标题": "## ", "三级标题": "### ", "四级标题": "#### ",
         "五级标题": "##### ", "六级标题": "###### ", "引用": "> ", "项目列表": "- ", "编号列表": "1. "}
BOLD, ITALIC, HREF, CODE, STRIKE = range(5)
PLAIN = (False, False, "", False, False)
MARKERS = {BOLD: "**", ITALIC: "*", STRIKE: "~~"}
PREFIX = re.compile(r"^([ \t]*(?:[-+*]|\d+\.)[ \t]+|#{1,6}[ \t]+|> ?)")
LINK = r"\[((?:\\.|[^\[\]]|\[[^\]]*\])+)\]\(((?:\\.|[^()\n]|\([^()\n]*\))+)\)"
# Keep literal tildes in code spans and leave single ~subscripts~ and fences alone.
DELETION = r"(?<![\\~])~~(?![~\s])((?:\x60[^\x60]+\x60|\\.|[^\\\x60~]|~(?!~))+?)(?<!\s)~~(?!~)"
INLINE = re.compile(r"\\([\\\x60*_[\]])|\x60([^\x60]+)\x60|" + LINK +
                    r"|\*\*\*(.+?)\*\*\*|\*\*(.+?)\*\*|(?<!\w)__(.+?)__(?!\w)|\*([^*\s](?:[^*]*?[^*\s])?)\*|" + DELETION)
HTML_TEXT = re.compile(r'(^\s*<(h[1-6]|p|a|button|span|strong|label)\b[^>]*>)((?:[^<>]|<br>)+?)(\s*(?:<span\b.*?</span>)?</\2>\s*)$')
IMAGE = re.compile(r"^!\[(.*?)\]\((.+?)\)\s*$")
HTML_IMAGE = re.compile(r'<img\b[^>]*?\bsrc=["\']([^"\']+)["\']', re.I)
FRONT = re.compile(r"\A---[ \t]*\n.*?\n(?:---|\.\.\.)[ \t]*(?:\n|\Z)", re.S)


def inline(value, style=PLAIN):
    """One format tuple per Unicode character, including non-BMP emoji."""
    pos, text, styles = 0, "", []
    for match in INLINE.finditer(value):
        gap = value[pos:match.start()]
        text += gap
        styles.extend([style] * len(gap))
        literal, code, title, href, both, bold, under, italic, deleted = match.groups()
        b, i, link, mono, strike = style
        if literal or code:
            content = literal or code
            text += content
            styles.extend([(b, i, link, bool(code), strike)] * len(content))
        else:
            nested = (b or bool(both or bold or under), i or bool(both or italic),
                      href or link, mono, strike or bool(deleted))
            display, marks = inline(title or both or bold or under or italic or deleted, nested)
            text += display
            styles.extend(marks)
        pos = match.end()
    text += value[pos:]
    styles.extend([style] * (len(value) - pos))
    return text, tuple(styles)


def encode(text, styles, order=(HREF, STRIKE, BOLD, ITALIC, CODE)):
    """Nest links around styled text, never put a marker around whitespace."""
    if not order:
        return text
    key, *rest = order
    result, start = [], 0
    for flag, group in groupby(styles, lambda s: s[key]):
        end = start + sum(1 for _ in group)
        piece = text[start:end]
        if flag and key == CODE:
            ticks = chr(96)
            piece = (ticks * 2 + " " + piece + " " + ticks * 2) if ticks in piece else ticks + piece + ticks
        else:
            piece = encode(piece, styles[start:end], rest)
            if flag and piece.strip():
                if key == HREF:
                    piece = "[" + piece + "](" + flag + ")"
                else:
                    mark = MARKERS[key]
                    piece = piece[:len(piece) - len(piece.lstrip())] + mark + piece.strip() + mark + piece[len(piece.rstrip()):]
        result.append(piece)
        start = end
    return "".join(result)


def kind_of(prefix):
    prefix = prefix.strip()
    if prefix.startswith("#"):
        return next(name for name, value in KINDS.items() if value.rstrip() == prefix)
    if prefix == ">":
        return "引用"
    return ("编号列表" if prefix[0].isdigit() else "项目列表") if prefix else "正文"


@dataclass(frozen=True)
class Block:
    text: str
    styles: tuple = ()
    prefix: str = ""
    gap: str = "\n\n"
    raw: str | None = None
    locked: str = ""
    image: str = ""
    html: tuple = ()

    @property
    def kind(self):
        return kind_of(self.prefix)

    def edit(self, **kwargs):
        return replace(self, raw=None, **kwargs)

    def markdown(self):
        if self.raw is not None:
            return self.raw
        if self.html:
            return self.html[0] + escape(self.text, quote=False).replace("\u2028", "<br>") + self.html[1]
        body = encode(self.text, self.styles)
        if not self.prefix and re.match(r"^(?:#{1,6}\s|[-+*]\s|>\s|<[/!a-zA-Z])", body):
            body = ("&lt;" + body[1:]) if body.startswith("<") else "\\" + body
        return self.prefix + body

    def next_prefix(self):
        if self.kind == "编号列表":
            return re.sub(r"\d+", lambda m: str(int(m[0]) + 1), self.prefix, count=1)
        return self.prefix if self.kind in ("项目列表", "引用") else ""


def protected(raw, gap, label, text="", image=""):
    desc = re.sub(r"\s+", " ", text).strip()
    return Block(desc or label, gap=gap, raw=raw, locked=label, image=image)


def table_rows(raw):
    """Return raw cells including padding so unedited cells remain byte-for-byte intact."""
    lines = raw.splitlines()
    if len(lines) < 2 or not re.fullmatch(r"[\s|:-]+", lines[1]) or "-" not in lines[1]:
        return []
    if not all(line.startswith("|") and line.rstrip().endswith("|") for line in lines):
        return []
    rows = [re.split(r"(?<!\\)\|", line.rstrip()[1:-1]) for line in lines]
    return rows if len({len(row) for row in rows}) == 1 else []


def cell_text(raw):
    text = raw.strip()
    if text.startswith("<"):
        return text[1:-1] if re.fullmatch(r"<https?://[^>]+>", text) else "网页组件"
    return inline(text.replace(r"\|", "|"))[0]


def cell_markdown(raw, text):
    """Keep a link or emphasis around a cell's entire label on simple edits."""
    if cell_text(raw) == text:
        return raw
    text = text.strip().replace("|", r"\|")
    if raw.strip().startswith("<"):
        if re.fullmatch(r"<https?://[^>]+>", raw.strip()) and valid_link(text):
            return " <" + text + "> "
        raise ValueError("该单元格需要填写完整的网址。")
    _, styles = inline(raw.strip())
    if len(set(styles)) > 1:
        raise ValueError("该单元格中有多种格式，请在源码中修改。")
    return " " + encode(text, (styles[0] if styles else PLAIN,) * len(text)) + " "


def parse(source):
    """Use one visual line per paragraph/item. Keep complex components atomic."""
    front = FRONT.match(source)
    header = front[0] if front else ""
    lines = source[len(header):].split("\n")
    blocks, pos, gap = [], 0, ""
    while pos < len(lines):
        value = lines[pos]
        pos += 1
        if not value.strip():
            gap += value + ("\n" if pos < len(lines) else "")
            continue
        match = re.match(r"^(\x60{3,}|~{3,}|\$\$|<details\b|<table\b|<!--|!!!\s|\?\?\?\s)", value)
        img = IMAGE.fullmatch(value)
        html_img = HTML_IMAGE.search(value)
        simple = HTML_TEXT.fullmatch(value)
        if match:
            tag = match[1]
            stop = {"<details": "</details>", "<table": "</table>", "<!--": "-->"}.get(tag, tag)
            end = pos
            if tag.startswith(("!!!", "???")):
                while end < len(lines) and (not lines[end] or lines[end].startswith(("    ", "\t"))):
                    end += 1
                while end > pos and not lines[end-1]:
                    end -= 1
            elif stop not in value[len(tag):]:
                while end < len(lines):
                    end += 1
                    if stop in lines[end-1]:
                        break
                if stop not in lines[end-1]:
                    end = pos
            raw = "\n".join(lines[pos-1:end])
            pos = end
            if tag == "<details":
                summary = re.search(r"<summary>(.*?)</summary>", raw)
                title = unescape(summary[1]) if summary else "折叠内容"
                block = protected(raw, gap, "PDF" if "report-pdf" in raw else "折叠栏", title)
            elif tag == "$$":
                block = protected(raw, gap, "公式", raw.strip("$ \n"))
            elif tag == "<table":
                block = protected(raw, gap, "表格", "HTML 表格")
            elif tag.startswith(("!!!", "???")):
                block = protected(raw, gap, "提示", raw[3:])
            elif tag == "<!--":
                block = protected(raw, gap, "页面设置")
            else:
                block = protected(raw, gap, "代码", value[len(tag):].strip() + f" · {max(0, raw.count(chr(10))-1)} 行")
        elif img or html_img:
            path = unescape(img[2] if img else html_img[1])
            title = (img[1] if img else "") or unquote(path.split("/")[-1])
            block = protected(value, gap, "图片", title, path)
        elif value.startswith("|") and pos < len(lines) and re.fullmatch(r"[\s|:-]+", lines[pos]) and "|" in lines[pos]:
            end = pos
            while end < len(lines) and lines[end].lstrip().startswith("|"):
                end += 1
            raw = "\n".join(lines[pos-1:end])
            cells = table_rows(raw)
            caption = "  ·  ".join(cell_text(p) for p in cells[0]) if cells else "复杂表格"
            block = protected(raw, gap, "表格", caption + f"   （{end-pos} 行）")
            pos = end
        elif simple and not simple[3].isspace():
            content = unescape(simple[3].replace("<br>", "\u2028"))
            prefix = "#" * int(simple[2][1]) + " " if simple[2].startswith("h") else ""
            block = Block(content, (PLAIN,) * len(content), prefix, gap, value, html=(simple[1], simple[4]))
        elif re.match(r"^\s*</?[a-zA-Z][^>]*>", value) or value.strip() in ("---", "***", "___"):
            if value.strip() in ("---", "***", "___"):
                block = protected(value, gap, "分隔线", "─" * 24)
            else:
                end = pos
                while end < len(lines) and re.fullmatch(r"\s*(?:</?[\w-]+[^>]*>\s*)+", lines[end]) and not re.search(
                        r"<(?:img|details|table)\b", lines[end]):
                    end += 1
                raw = "\n".join(lines[pos-1:end])
                label = unescape(re.sub(r"<[^>]+>", " ", raw)).strip()
                block = protected(raw, gap, "布局", label or ("区块结束" if value.lstrip().startswith("</") else "网页组件"))
                pos = end
        else:
            marker = PREFIX.match(value)
            prefix = marker[0] if marker else ""
            text, styles = inline(value[len(prefix):])
            block = Block(text, styles, prefix, gap, value)
        blocks.append(block)
        gap = "\n" if pos < len(lines) else ""
    if not blocks:
        blocks = [Block("", gap="")]
    return header, blocks, gap


def serialize(header, blocks, tail):
    return header + "".join(b.gap + b.markdown() for b in blocks) + tail


def valid_link(value):
    if not value or re.search(r"[\s<>\\\x00-\x1f]", value) or value.startswith("//"):
        return False
    try:
        url = urlsplit(value)
        return url.scheme in ("", "mailto") or (url.scheme in ("http", "https") and bool(url.hostname))
    except ValueError:
        return False
