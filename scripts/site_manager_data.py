"""Read and edit the published site's source files for the desktop manager."""
from datetime import datetime, timedelta, timezone
from html import escape
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
from tempfile import TemporaryDirectory
from urllib.parse import quote, urlsplit

import yaml


ROOT = Path(__file__).resolve().parents[1]
WATCHLIST = "docs/assets/anime/watchlist.json"
ART_SOURCES = "scripts/anime-artwork-sources.md"
MUSIC = "docs/assets/music"
IMAGE_TYPES = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".avif"}
AUDIO_TYPES = {".mp3", ".ogg", ".wav", ".m4a", ".aac", ".flac"}
RESOURCE_TYPES = IMAGE_TYPES | {".pdf", ".zip", ".docx", ".pptx", ".xlsx", ".txt"}
YEARS = {"大一": "year1", "大二": "year2", "大三": "year3", "大四": "year4"}
SHELVES = {"正在追": "watching", "打算补": "planned", "疯狂推": "recommended"}
GROUP_SLUGS = {
    "通识必修课程": "general-required", "通识选修课程": "general-electives",
    "专业基础课程": "foundation", "专业必修课程": "major-required",
    "实验课合集": "labs", "体育类课程": "sports", "外语类课程": "languages",
    "思政军体类课程": "politics", "个性修读课程": "personal",
}
PRESETS = {
    "修改页面": "更新《{title}》。",
    "修改课程": "补充《{title}》的课程心得。",
    "新增课程": "新增《{title}》的课程心得。",
    "新增课程子页": "为《{course}》新增“{title}”。",
    "添加课程资料": "为《{title}》添加课程资料。",
    "新增番剧": "追番日记新增《{title}》。",
    "修改番剧": "更新《{title}》的追番记录。",
    "新增歌单": "BGM 新增「{title}」歌单。",
    "添加歌曲": "为「{title}」歌单补充歌曲。",
    "修改歌单": "更新「{title}」歌单。",
    "修改歌曲": "更新 BGM 歌曲《{title}》的信息。",
}
CHINA_TIME = timezone(timedelta(hours=8))


class EditError(ValueError):
    pass


def json_text(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def slug(text, fallback):
    name = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:55].rstrip("-") or fallback
    if re.fullmatch(r"con|prn|aux|nul|com[0-9]|lpt[0-9]", name):
        name = f"{fallback}-{name}"
    return name


def plain_name(value, label):
    value = value.strip()
    if not value or any(char in value for char in "\r\n"):
        raise EditError(f"请填写{label}。")
    return value


def md_label(value):
    return re.sub(r"([\\\[\]_*<>\x60])", r"\\\1", value)


def web_url(value, label, *, required=True):
    value = value.strip()
    if not value and not required:
        return ""
    try:
        url = urlsplit(value)
        if url.scheme in ("http", "https") and url.hostname and not any(c.isspace() for c in value):
            return value
    except ValueError:
        pass
    raise EditError(f"{label}需要填写完整的网址，例如 https://example.com/。")


def media_files(values, extensions):
    paths = [Path(value) for value in values]
    for path in paths:
        if not path.is_file() or path.suffix.lower() not in extensions:
            raise EditError(f"不支持或找不到文件：{path.name}")
        if path.stat().st_size > 100 * 1024 * 1024:
            raise EditError(f"单个文件不能超过 100 MiB：{path.name}")
    return list(dict.fromkeys(path.resolve() for path in paths))


def raw(path):
    try:
        return path.read_bytes()
    except FileNotFoundError:
        return None


def decoded(data):
    return data.decode("utf-8-sig").replace("\r\n", "\n") if data is not None else ""


class FileEdits:
    """Stage writes before applying them and restore originals if a write fails."""

    def __init__(self, root):
        self.root = root
        self.writes = {}

    def add(self, relative, content, before=None):
        path = (self.root / relative).resolve()
        if not path.is_relative_to(self.root) or path in self.writes:
            raise EditError(f"文件路径冲突：{relative}")
        self.writes[path] = (content, before)

    def apply(self):
        if not self.writes:
            return
        staging = self.root / "output"
        staging.mkdir(exist_ok=True)
        with TemporaryDirectory(prefix="manager-write-", dir=staging) as folder:
            staged = []
            for index, (target, (content, before)) in enumerate(self.writes.items()):
                draft = Path(folder) / str(index)
                if isinstance(content, Path):
                    shutil.copyfile(content, draft)
                else:
                    draft.write_bytes(content.encode("utf-8"))
                staged.append((target, draft, before))
            for target, _, before in staged:
                if (target.exists() if before is None else raw(target) != before):
                    raise EditError(f"文件在其他窗口中已改动，请先重新打开：{target.relative_to(self.root)}")
            applied = []
            try:
                for target, draft, before in staged:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    os.replace(draft, target)
                    applied.append((target, draft, before))
            except OSError:
                for target, draft, before in reversed(applied):
                    if before is None:
                        target.unlink()
                    else:
                        draft.write_bytes(before)
                        os.replace(draft, target)
                raise


def path_available(root, start, taken=()):
    path = PurePosixPath(start)
    existing = {name.casefold() for name in taken}
    index = 2
    while (root / path).exists() or path.as_posix().casefold() in existing:
        original = PurePosixPath(start)
        path = original.with_name(f"{original.stem}-{index}{original.suffix}")
        index += 1
    return path.as_posix()


def yaml_items(node):
    for item in node.value:
        if isinstance(item, yaml.MappingNode):
            for key, value in item.value:
                yield key.value, value


def find_key(node, name):
    return next((value for label, value in yaml_items(node) if label == name), None)


def navigation(source):
    try:
        root = yaml.compose(source, Loader=yaml.SafeLoader)
    except yaml.YAMLError as error:
        raise EditError(f"无法读取网站导航：{error}") from error
    if not isinstance(root, yaml.MappingNode):
        raise EditError("mkdocs.yml 的格式有误。")
    node = next((value for key, value in root.value if key.value == "nav"), None)
    if not isinstance(node, yaml.SequenceNode):
        raise EditError("mkdocs.yml 中缺少网站导航。")
    return node


def nav_pages(node, parents=()):
    for label, value in yaml_items(node):
        labels = parents + (label,)
        if isinstance(value, yaml.SequenceNode):
            yield from nav_pages(value, labels)
        elif isinstance(value, yaml.ScalarNode) and value.value.endswith(".md"):
            yield labels, value.value


def insert_nav(source, sequence, item):
    if not sequence.value or sequence.flow_style:
        raise EditError("请选择已有的分组。导航的列表格式需要是分行书写。")
    indent = " " * (sequence.value[0].start_mark.column - 2)
    block = yaml.safe_dump([item], allow_unicode=True, sort_keys=False, width=500)
    block = "".join(indent + line + "\n" for line in block.splitlines())
    last = sequence.value[-1].end_mark
    line = source.rfind("\n", 0, last.index) + 1
    if source[line:last.index].strip():
        end = source.find("\n", last.index)
        at = len(source) if end == -1 else end + 1
    else:
        # YAML collections can end at the first token of the following sibling.
        at = line
    return source[:at].rstrip("\n") + "\n" + block + source[at:]


def replace_nav_item(source, sequence, label, replacement):
    item = next(item for item in sequence.value if isinstance(item, yaml.MappingNode)
                and any(key.value == label for key, _ in item.value))
    start = source.rfind("\n", 0, item.start_mark.index) + 1
    # The original entry is a scalar. PyYAML ends its mapping at the next
    # entry, including that entry's indentation, so keep the next line intact.
    end = source.rfind("\n", 0, item.end_mark.index) + 1
    if source[end:item.end_mark.index].strip():
        newline = source.find("\n", item.end_mark.index)
        end = len(source) if newline == -1 else newline + 1
    indent = " " * (item.start_mark.column - 2)
    block = yaml.safe_dump([replacement], allow_unicode=True, sort_keys=False, width=500)
    return source[:start] + "".join(indent + line + "\n" for line in block.splitlines()) + source[end:]


def update_year_contents(source, trail, title, path):
    heading = "#" * (len(trail) + 1) + " " + trail[-1]
    link = f"- [{md_label(title)}]({path})"
    match = re.search(r"^" + re.escape(heading) + r"[ \t]*$", source, re.MULTILINE)
    if match:
        following = re.search(r"^#{1,6} ", source[match.end():], re.MULTILINE)
        end = match.end() + following.start() if following else len(source)
        prefix = source[:end].rstrip()
        separator = "\n" if prefix.splitlines()[-1].startswith("- ") else "\n\n"
        source = prefix + separator + link + "\n\n" + source[end:].lstrip("\n")
    else:
        sections = [("#" * (i + 2) + " " + name) for i, name in enumerate(trail)]
        before, marker, after = source.partition("\n## 写在最后\n")
        source = before.rstrip() + "\n\n" + "\n\n".join(sections + [link]) + "\n" + marker + after
    return re.sub(r"^(\d+)( 门课程[，。])", lambda m: str(int(m[1]) + 1) + m[2],
                  source, count=1, flags=re.MULTILINE).rstrip() + "\n"


def update_course_overview(source, year, folder):
    # The current layout is generated from the navigation. Older projects still
    # use a manually maintained overview.
    if "<!-- course-directory -->" in source:
        return source
    source = re.sub(r"(\*\*)(\d+)( 门课程心得\*\*)",
                    lambda m: m[1] + str(int(m[2]) + 1) + m[3], source, count=1)
    card = re.compile(r'(<a class="acg-card" href="' + re.escape(folder) + r'/"[^>]*>)(.*?)(</a>)', re.S)
    if card.search(source):
        return card.sub(lambda m: m[1] + re.sub(r"(\d+)( 门课程)",
                        lambda c: str(int(c[1]) + 1) + c[2], m[2], count=1) + m[3], source, count=1)
    card_text = (f'  <a class="acg-card" href="{folder}/">\n'
                 f'    <strong>{year}课程</strong>\n'
                 '    <span>1 门课程 · 课程心得和资料</span>\n'
                 '    <span class="acg-card-arrow">打开目录 →</span>\n'
                 '  </a>\n')
    marker = '<div class="acg-cards">'
    if marker in source:
        end = source.index("</div>", source.index(marker))
        source = source[:end] + card_text + source[end:]
    else:
        source = source.rstrip() + f"\n\n- [{year}课程]({folder}/index.md)\n"
    return source.replace("从大一到大二，记录", "按学年记录")


def season_name(value):
    match = re.fullmatch(r"\s*(20\d{2})\s*年\s*(1|4|7|10)\s*月\s*(新番)?\s*", value)
    if not match:
        raise EditError("季度请填写为“2026年10月新番”的格式，月份用 1、4、7 或 10。")
    return f"{match[1]}年{match[2]}月新番"


def watch_entries(data):
    for group in data["watching"]:
        for item in group["anime"]:
            yield "正在追", group["season"], item
    for shelf in ("打算补", "疯狂推"):
        for item in data[SHELVES[shelf]]:
            yield shelf, "", item


class SiteProject:
    def __init__(self, root=ROOT):
        self.root = Path(root).resolve()

    def apply(self, entries):
        edits = FileEdits(self.root)
        for path, content, before in entries:
            edits.add(path, content, before)
        edits.apply()

    def pages(self):
        return list(nav_pages(navigation(decoded(raw(self.root / "mkdocs.yml")))))

    def page(self, path):
        path = (self.root / "docs" / path).resolve()
        if not path.is_relative_to(self.root / "docs") or path.suffix != ".md":
            raise EditError("请选择网站中的页面。")
        return path.read_bytes()

    def categories(self, year, nav=None):
        if nav is None:
            nav = navigation(decoded(raw(self.root / "mkdocs.yml")))
        course_root = find_key(nav, "课程")
        node = find_key(course_root, year) if course_root else None
        if node is None:
            return []

        def groups(node, parents=()):
            for label, group in yaml_items(node):
                if not isinstance(group, yaml.SequenceNode):
                    continue
                trail = parents + (label,)
                yield trail
                yield from nested(group, trail)

        def nested(node, parents):
            for label, group in yaml_items(node):
                if not isinstance(group, yaml.SequenceNode):
                    continue
                has_main_page = isinstance(find_key(group, "课程心得"), yaml.ScalarNode)
                if not has_main_page:
                    trail = parents + (label,)
                    yield trail
                    yield from nested(group, trail)

        return list(groups(node))

    def new_course(self, title, year, category, body):
        title = plain_name(title, "课程名称")
        category = plain_name(category, "课程分类")
        if year not in YEARS or not body.strip():
            raise EditError("请选择学年并填写课程心得。")
        nav_before = raw(self.root / "mkdocs.yml")
        config = decoded(nav_before)
        nav = navigation(config)
        course = find_key(nav, "课程")
        if not isinstance(course, yaml.SequenceNode):
            raise EditError("网站导航中找不到课程目录。")
        year_node = find_key(course, year)
        known = {" / ".join(trail): trail for trail in self.categories(year, nav)}
        trail = known.get(category, (category,))
        section = year_node
        for part in trail:
            section = find_key(section, part) if section is not None else None
        if section is not None and not isinstance(section, yaml.SequenceNode):
            raise EditError("这个分类名已被一个页面使用，请换个名称。")
        if section is not None and find_key(section, title) is not None:
            raise EditError("这个分类已经有同名课程。")
        if section is not None:
            sample = next((path for _, path in nav_pages(section) if path.count("/") == 4), "")
            folder = sample.split("/")[2] if sample else GROUP_SLUGS.get(trail[0], slug(trail[0], "electives"))
        else:
            folder = GROUP_SLUGS.get(trail[0], slug(trail[0], "electives"))
            if year == "大一":
                folder = {"foundation": "hard", "major-required": "major"}.get(folder, folder)
        year_folder = YEARS[year]
        course_dir = path_available(self.root, f"docs/course/{year_folder}/{folder}/{slug(title, 'course')}")
        page = course_dir.removeprefix("docs/") + "/index.md"
        if year_node is None:
            item = {year: [{"学年总览": f"course/{year_folder}/index.md"}, {trail[0]: [{title: page}]}]}
            config = insert_nav(config, course, item)
        elif section is None:
            config = insert_nav(config, year_node, {trail[0]: [{title: page}]})
        else:
            config = insert_nav(config, section, {title: page})
        expected_nav = set(nav_pages(nav)) | {(("课程", year, *trail, title), page)}
        if year_node is None:
            expected_nav.add((("课程", year, "学年总览"), f"course/{year_folder}/index.md"))
        if set(nav_pages(navigation(config))) != expected_nav:
            raise EditError("新课程没有写入导航。")
        year_index = f"docs/course/{year_folder}/index.md"
        year_before = raw(self.root / year_index)
        year_source = decoded(year_before) or f"# {year}课程总结\n\n0 门课程。\n"
        overview = "docs/course/index.md"
        overview_before = raw(self.root / overview)
        summary = update_course_overview(decoded(overview_before), year, year_folder)
        text = f"# {title}\n\n[{year}课程](../../index.md) / {' / '.join(trail)}\n\n{body.strip()}\n"
        year_link = f"{folder}/{PurePosixPath(course_dir).name}/index.md"
        self.apply([
            ("docs/" + page, text, None),
            ("mkdocs.yml", config, nav_before),
            (year_index, update_year_contents(year_source, trail, title, year_link), year_before),
            (overview, summary, overview_before),
        ])
        return page

    def new_course_page(self, path, title, body):
        title = plain_name(title, "子页面标题")
        if not body.strip():
            raise EditError("请填写子页面的正文。")
        before = raw(self.root / "mkdocs.yml")
        config = decoded(before)
        nav = navigation(config)
        labels = next((names for names, file in nav_pages(nav) if file == path), ())
        if not re.fullmatch(r"course/year[1-4]/[^/]+/[^/]+/index\.md", path) or len(labels) < 4:
            raise EditError("请先选中这门课的课程心得主页面。")
        length = max((len(trail) for trail in self.categories(labels[1], nav)
                      if labels[2:2 + len(trail)] == trail), default=0)
        if not length:
            raise EditError("这门课的导航缺少分类。")
        course_index = 2 + length
        node = nav
        for name in labels[:course_index]:
            node = find_key(node, name)
        course_label = labels[course_index]
        target = find_key(node, course_label)
        folder = PurePosixPath(path).parent
        new_path = path_available(self.root, f"docs/{folder}/{slug(title, 'note')}.md").removeprefix("docs/")
        leaf = {title: new_path}
        if isinstance(target, yaml.SequenceNode):
            if find_key(target, title) is not None:
                raise EditError("这门课已有同名页面。")
            config = insert_nav(config, target, leaf)
        else:
            if title == "课程心得":
                raise EditError("请选择不同的子页面标题。")
            config = replace_nav_item(config, node, course_label, {course_label: [{"课程心得": path}, leaf]})
        original = set(nav_pages(nav))
        if isinstance(target, yaml.ScalarNode):
            original.remove((labels, path))
            original.add((labels + ("课程心得",), path))
        if set(nav_pages(navigation(config))) != original | {(labels[:course_index + 1] + (title,), new_path)}:
            raise EditError("新子页面没有写入导航。")
        self.apply([
            ("mkdocs.yml", config, before),
            ("docs/" + new_path, f"# {title}\n\n[← 返回课程心得](index.md)\n\n{body.strip()}\n", None),
        ])
        return new_path, course_label

    def attachment_plan(self, page, filenames, pending):
        parent = PurePosixPath(page).parent
        additions, markup = [], []
        used = [path for path, _ in pending]
        for source in media_files(filenames, RESOURCE_TYPES):
            filename = slug(source.stem, "material") + source.suffix.lower()
            dest = path_available(self.root, f"docs/{parent}/resources/{filename}", used)
            used.append(dest)
            additions.append((dest, source))
            relative = "resources/" + PurePosixPath(dest).name
            title = source.stem
            if source.suffix.lower() == ".pdf":
                published = relative if PurePosixPath(page).name == "index.md" else "../" + relative
                markup.append(f'<details class="report-pdf" data-pdf="{published}">\n'
                              f'<summary>{escape(title)} · 展开 PDF 预览</summary>\n'
                              f'<p><a href="{published}" download>下载 PDF</a></p>\n</details>')
            elif source.suffix.lower() in IMAGE_TYPES:
                markup.append(f"![{md_label(title)}]({relative})")
            else:
                markup.append(f"[下载 {md_label(title)}]({relative})")
        return additions, "\n\n".join(markup)

    def save_page(self, page, text, before, media):
        if page in ("changelog/index.md", "acg/diary/index.md"):
            raise EditError("请在专用标签页修改这部分内容。")
        writes = [("docs/" + page, text.rstrip() + "\n", before)]
        for path, source in media:
            if PurePosixPath(path).name not in text:
                raise EditError(f"正文中没有引用待添加的文件：{source.name}")
            writes.append((path, source, None))
        self.apply(writes)

    def watchlist(self):
        return json.loads(decoded(raw(self.root / WATCHLIST)))

    def save_anime(self, item_id, fields, cover, expected=None):
        before = raw(self.root / WATCHLIST)
        data = json.loads(decoded(before))
        old = next(((shelf, season, item) for shelf, season, item in watch_entries(data)
                    if item["id"] == item_id), None)
        if item_id and old != expected:
            raise EditError("这部番剧在其他窗口中已改动，请先重新打开。")
        title = plain_name(fields["title"], "番剧名称")
        shelf = fields["shelf"]
        status = fields["status"]
        if shelf not in SHELVES or status not in ("未看完", "已看完", "已弃坑"):
            raise EditError("请选择栏目和观看状态。")
        season = season_name(fields["season"]) if shelf == "正在追" else ""
        score_text = fields["score"].strip()
        try:
            score = float(score_text) if score_text else None
            if score is not None:
                if not 0 <= score <= 10:
                    raise ValueError()
                if score.is_integer():
                    score = int(score)
        except ValueError as error:
            raise EditError("评分请填写 0–10 之间的数字，空白表示暂未评分。") from error
        source = web_url(fields["source"], "官方作品页")
        original = web_url(fields["original"], "封面图片原网址", required=False)
        previous = old[2] if old else {}
        item = previous.copy()
        item_id = item_id or self.new_anime_id(title, data)
        writes = []
        if cover:
            selected = media_files([cover], IMAGE_TYPES)[0]
            relative = path_available(self.root, f"docs/assets/anime/{item_id}{selected.suffix.lower()}")
            item["cover"] = relative.removeprefix("docs/")
            item.pop("coverOverlay", None)
            writes.append((relative, selected, None))
        elif not item.get("cover"):
            raise EditError("请从电脑选择一张番剧封面。")
        item.update(id=item_id, title=title, status="已弃坑" if status == "已弃坑" else shelf,
                    completed=status == "已看完", review=fields["review"], score=score,
                    source=source, sourceName=title + " 官方作品页"
                    if not previous or source != previous.get("source") or title != previous["title"]
                    else previous.get("sourceName", "官方作品页"))
        if original:
            item["coverSource"] = original
        else:
            item.pop("coverSource", None)

        if old and old[:2] == (shelf, season):
            entries = self.anime_group(data, shelf, season)
            entries[entries.index(previous)] = item
        else:
            if old:
                self.anime_group(data, *old[:2]).remove(previous)
            self.anime_group(data, shelf, season).append(item)
            data["watching"] = [group for group in data["watching"] if group["anime"]]

        if not old or cover or any(item.get(key) != previous.get(key) for key in ("source", "coverSource")):
            credits_before = raw(self.root / ART_SOURCES)
            credit = f"- [{md_label(title)}](<{source}>) · 文件 {item['cover']}"
            if original:
                credit += f" · [图片原址](<{original}>)"
            credits = decoded(credits_before).rstrip()
            day = datetime.now(CHINA_TIME).date().isoformat()
            if credit not in credits.splitlines():
                credits += f"\n\n{day} 网站管理器添加的封面来源\n\n{credit}\n"
                writes.append((ART_SOURCES, credits.lstrip(), credits_before))
        if item != previous or not old or old[:2] != (shelf, season):
            writes.append((WATCHLIST, json_text(data), before))
        self.apply(writes)
        return shelf, season, item

    def new_anime_id(self, title, data):
        base = slug(title, "anime")
        used = {item["id"] for _, _, item in watch_entries(data)}
        item_id, number = base, 2
        while item_id in used:
            item_id = f"{base}-{number}"
            number += 1
        return item_id

    def anime_group(self, data, shelf, season):
        if shelf != "正在追":
            return data[SHELVES[shelf]]
        for group in data["watching"]:
            if group["season"] == season:
                return group["anime"]
        group = {"season": season, "anime": []}
        data["watching"].append(group)
        data["watching"].sort(key=lambda g: tuple(map(int, re.findall(r"\d+", g["season"]))),
                              reverse=True)
        return group["anime"]

    def playlist_folders(self):
        root = self.root / MUSIC
        return [""] + [p.name for p in sorted(root.iterdir(), key=lambda p: p.name.casefold())
                       if p.is_dir() and not p.name.startswith(".")]

    def playlist(self, folder):
        path = (self.root / MUSIC / folder).resolve()
        if not path.is_relative_to((self.root / MUSIC).resolve()) or not path.is_dir():
            raise EditError("无法打开这个歌单。")
        before = raw(path / "library.json")
        data = json.loads(decoded(before)) if before else {}
        data.setdefault("id", folder or "k-on")
        data.setdefault("title", folder or "轻音少女")
        tracks = data.setdefault("tracks", [])
        listed = {track["file"] for track in tracks}
        number = max((track["number"] for track in tracks), default=0)
        candidates = path.rglob("*") if folder else path.iterdir()
        for audio in sorted(candidates, key=lambda p: p.as_posix().casefold()):
            name = audio.relative_to(path).as_posix()
            if audio.is_file() and audio.suffix.lower() in AUDIO_TYPES and name not in listed:
                number += 1
                tracks.append({"file": name, "number": number, "title": audio.stem})
        return data, before

    def save_playlist(self, folder, title, songs=(), track=None, expected=None):
        title = plain_name(title, "歌单名称")
        songs = media_files(songs, AUDIO_TYPES)
        is_new = folder is None
        if is_new:
            if not songs:
                raise EditError("新歌单至少需要一首歌曲。")
            base = slug(title, "playlist")
            ids = {self.playlist(key)[0]["id"] for key in self.playlist_folders()}
            folder, number = base, 2
            while (self.root / MUSIC / folder).exists() or folder in ids:
                folder = f"{base}-{number}"
                number += 1
            data, before = {"id": folder, "title": title, "tracks": []}, None
        else:
            data, before = self.playlist(folder)
            if before != expected:
                raise EditError("歌单在其他窗口中已改动，请先重新打开。")
        data["title"] = title
        tracks = data["tracks"]
        if track:
            filename, name, artist = track
            entry = next((item for item in tracks if item["file"] == filename), None)
            if entry is None:
                raise EditError("选择的歌曲已经不在这个歌单里。")
            entry.update(title=plain_name(name, "歌曲名称"), artist=artist.strip())

        directory = f"{MUSIC}/{folder}" if folder else MUSIC
        writes, taken = [], []
        number = max((item["number"] for item in tracks), default=0)
        listed = {item["file"].casefold() for item in tracks}
        for song in songs:
            if song.name.casefold() in listed:
                raise EditError(f"歌单已经有同名文件：{song.name}")
            destination = path_available(self.root, f"{directory}/{song.name}", taken)
            filename = PurePosixPath(destination).name
            taken.append(destination)
            listed.add(filename.casefold())
            writes.append((destination, song, None))
            number += 1
            artist, separator, name = song.stem.partition(" - ")
            item = {"file": filename, "number": number, "title": name if separator else song.stem}
            if separator and artist:
                item["artist"] = artist
            tracks.append(item)
        writes.append((f"{directory}/library.json", json_text(data), before))
        self.apply(writes)
        return folder

def prepare_release_log(source, draft, batch, day):
    """Replace a previously prepared batch so an upload retry never duplicates it."""
    if not re.fullmatch(r"[a-f0-9]{32}", batch):
        raise EditError("更新日志草稿的编号有误。")
    start_marker = f"<!-- manager-log:{batch} -->"
    end_marker = f"<!-- /manager-log:{batch} -->"
    old = re.compile(r"^" + re.escape(start_marker) + r"\n.*?^" + re.escape(end_marker) + r"\n*",
                     re.MULTILINE | re.DOTALL)
    lines = [re.sub(r"^[-*] +", "", line.strip()) for line in draft.splitlines() if line.strip()]
    lines = list(dict.fromkeys(line for line in lines if line))
    if any("<!--" in line or "-->" in line for line in lines):
        raise EditError("更新日志请填写显示给读者的文字，每行一条。")
    block = start_marker + "\n\n" + "\n".join("- " + line for line in lines) + "\n\n" + end_marker + "\n\n"
    # The existing file wraps the dated entries in a Markdown-enabled div.
    entries_at = source.index("<!-- changelog:entries -->") if "<!-- changelog:entries -->" in source else 0
    end_at = source.rfind("</div>")
    end_at = end_at if end_at > entries_at else len(source)
    start, entries, end = source[:entries_at], source[entries_at:end_at], source[end_at:]
    already_prepared = old.search(entries)
    if already_prepared:
        if lines and already_prepared.group().strip() == block.strip():
            return source
        before = entries[:already_prepared.start()]
        after = entries[already_prepared.end():]
        # Remove an empty date heading left by this batch if it had no other entry.
        if re.match(r"^\s*(?:## \d{4}-\d{2}-\d{2}|\Z)", after):
            before = re.sub(r"^## \d{4}-\d{2}-\d{2}\n\s*\Z", "", before, flags=re.MULTILINE)
        entries = before + after

    if not lines:
        return start + entries + end
    headings = list(re.finditer(r"^## (\d{4}-\d{2}-\d{2})[ \t]*\n", entries, re.MULTILINE))
    today = next((heading for heading in headings if heading[1] == day), None)
    if today:
        at = today.end()
        entries = entries[:at] + "\n" + block + entries[at:].lstrip("\n")
    else:
        older = next((heading for heading in headings if heading[1] < day), None)
        at = older.start() if older else len(entries)
        entries = entries[:at].rstrip() + f"\n\n## {day}\n\n" + block + entries[at:]
    return start + entries + end
