"""Build the public course directory, reading editions and finder from editable pages."""
from collections import defaultdict
from html import escape
import json
from pathlib import Path
import re
from urllib.parse import urljoin, urlsplit

from mkdocs.utils import get_relative_url

MAIN = re.compile(r'course/year[1-4]/[^/]+/[^/]+/index\.md')
YEAR = re.compile(r'course/year[1-4]/index\.md')
ARCHIVE = re.compile(r'course/year[1-4]/(?:overview\.md|[^/]+/[^/]+/(?:reports|resources)/index\.md)')
ALIASES = {
    "electronics-training": "电工训 工训", "isee-introduction": "信电导",
    "circuit-design-1": "电设1 电设一 电设Ⅰ", "circuit-design-2": "电设2 电设二 电设Ⅱ",
    "physics-lab": "大物实验", "numerical-analysis": "数分 数值分析",
    "microeconomics": "微经 味精", "digital-systems-lab": "数电实验",
    "electronic-circuits": "电基", "probability-statistics": "概统 概率论",
    "calculus": "微甲 微积分1 微积分2", "linear-algebra": "线代", "engineering-drawing": "工图",
    "physics-1": "大物1 大物一", "physics-2": "大物2 大物二", "ode": "常微",
    "signals-systems": "信系 信号系统", "digital-systems": "数电", "artificial-intelligence": "AI 开卷",
    "biomedical-engineering": "生医工 智慧医疗 专题报告 期末论文", "marxism": "马原",
    "situation-policy": "形策", "english-test": "水测", "ic-introduction": "集导",
    "complex-analysis": "复变", "c-programming": "C程 C语言",
}


def nav_pages(items, crumbs=()):
    for item in items:
        if not isinstance(item, dict):
            continue
        for label, target in item.items():
            trail = (*crumbs, label)
            if isinstance(target, list):
                yield from nav_pages(target, trail)
            elif isinstance(target, str) and target.endswith('.md'):
                yield target, trail


def page_url(source):
    return source[:-8] if source.endswith('index.md') else source[:-3] + '/'


def build_catalogue(config):
    docs = Path(config['docs_dir'])
    navigation = list(nav_pages(config['nav']))
    courses = []
    for source, crumbs in navigation:
        file = docs / source
        if not MAIN.fullmatch(source) or not file.is_file():
            continue
        raw = file.read_text(encoding='utf-8')
        heading = re.search(r'^# +(.+)$', raw, re.MULTILINE)
        facts = re.findall(r'^> +\*\*.+?\*\* *· *(.+)$', raw, re.MULTILINE)
        terms = [m[1] for fact in facts
                 if (m := re.search(r'）(秋冬|春夏|[春夏秋冬]|短学期)(?:【|$)', fact.strip()))]
        folder = file.parent
        url = page_url(source)
        children = [
            {'title': trail[-1], 'url': page_url(path)}
            for path, trail in navigation
            if path.startswith(url) and path != source and not ARCHIVE.fullmatch(path)
        ]
        downloads = sum(1 for p in folder.rglob('*') if p.suffix.lower() in {
            '.pdf', '.docx', '.zip', '.pptx', '.xlsx', '.m', '.py', '.txt'})
        courses.append({
            'title': heading[1].strip() if heading else crumbs[-1], 'url': url,
            'year': crumbs[1], 'category': crumbs[2],
            'group': ' / '.join(crumbs[2:-2] if crumbs[-1] == '课程心得' else crumbs[2:-1]),
            'aliases': ALIASES.get(folder.name, ''), 'count': len(facts) or 1,
            'summary': ' + '.join(f.split('（')[0].strip() for f in facts),
            'term': ' / '.join(dict.fromkeys(terms)),
            'reports': url + 'reports/' if (folder / 'reports/index.md').is_file() else None,
            'resources': url + 'resources/' if (folder / 'resources/index.md').is_file() else None,
            'downloads': downloads, 'materials': children,
            'inline': 'class="report-pdf"' in raw,
        })
    return {'courses': courses}


def on_nav(nav, config, files, **kwargs):
    # Keep config.nav and nav.pages intact for the editor, search and old URLs.
    # Only the tree rendered by Material stops at a course.
    courses = build_catalogue(config)['courses']
    pages = {p.url: p for p in nav.pages}
    pages['course/'].tea_courses = courses
    for course in courses:
        main = pages[course['url']]
        main.tea_course = course
        for item in course['materials']:
            pages[item['url']].tea_parent = course

    def visible(section):
        for item in section.children:
            if item.is_section:
                main = next((p for p in item.children if p.is_page and MAIN.fullmatch(p.file.src_uri)
                             and p.title == '课程心得'), None)
                if main:
                    main.title = item.title
                    main.parent = section
                    yield main
                    continue
                item.children = list(visible(item))
            elif item.is_page:
                if ARCHIVE.fullmatch(item.file.src_uri):
                    continue
                if YEAR.fullmatch(item.file.src_uri):
                    item.title = section.title + '课程总结'
            yield item

    for section in nav:
        if section.is_section and section.title == '课程':
            section.children = list(visible(section))
    return nav


def course_link(course):
    url = escape(get_relative_url(course['url'], 'course/'))
    title = escape(course['title'])
    info = ' · '.join(filter(None, (course['term'], course['summary'])))
    meta = f'<small>{escape(info)}</small>' if info else ''
    extra = ''
    if course['materials'] or course['inline']:
        extra = (f'<a class="course-attachments" href="{url}#materials" '
                 f'aria-label="{title}的资料">资料</a>')
    return (f'<li><a class="course-name" href="{url}"><strong>{title}</strong>'
            f'{meta}</a>{extra}</li>')


def directory(courses):
    """Keep the in-page year links and section IDs. Material owns the course tree."""
    years = defaultdict(list)
    for course in courses:
        years[course['year']].append(course)
    tabs = []
    parts = ['<div class="course-directory" data-course-directory="">']
    for year, items in years.items():
        folder = items[0]['url'].split('/')[1]
        count = sum(c['count'] for c in items)
        tabs.append(f'<a class="index-year" href="#{folder}">{escape(year)}</a>')
        parts.append(f'<section class="course-year" id="{folder}"><h2><a href="{folder}/">{escape(year)}'
                     f'<small>{count} 门课</small><span>读学年总结 →</span></a></h2>')
        groups = defaultdict(list)
        used = defaultdict(int)
        for course in items:
            groups[course['group']].append(course)
        for group, rows in groups.items():
            # One directory may hold multiple subgroups (e.g. year2/personal).
            slug = escape(rows[0]['url'].split('/')[2])
            used[slug] += 1
            anchor = f'{folder}-{slug}' + (f'-{used[slug]}' if used[slug] > 1 else '')
            parts.append(f'<h3 id="{anchor}">{escape(group)}</h3><ul>')
            parts.extend(course_link(course) for course in rows)
            parts.append('</ul>')
        parts.append('</section>')
    shortcuts = ('<nav class="course-index" aria-label="学年跳转">' + ''.join(tabs) +
                 '<label for="__drawer" role="button" tabindex="0">课程目录</label></nav>')
    return shortcuts + ''.join(parts) + '</div>'


def material_list(course, label, anchor):
    items = course['materials']
    links = ''.join(f'<li><a href="{escape(get_relative_url(item["url"], course["url"]))}">'
                    f'{escape(item["title"])}</a></li>' for item in items)
    return (f'<details class="course-files" id="materials"><summary{anchor}>{label}'
            f'<small>{len(items)} 项</small></summary><ol>{links}</ol></details>')


def format_facts(html, course):
    """Only reflow the original introductory quote. Keep unusual grades verbatim."""
    pattern = r'<p><strong>([^<]+)</strong> · ([\d.]+)学分（([^<）]+)）([^<]*)</p>'

    def row(match):
        name, credits, teacher_grade, term = match.groups()
        teacher, _, grade = teacher_grade.rpartition(' ')
        parts = [credits + ' 学分', term, teacher.strip(), grade]
        title = f'<strong>{name}</strong>' if course['count'] > 1 else ''
        fields = ''.join(f'<span>{field}</span>' for field in parts if field)
        return f'<p class="course-facts">{title}{fields}</p>'

    return re.sub(pattern, row, html, count=course['count'])


def on_page_content(html, page, config, files, **kwargs):
    source = page.file.src_uri
    if not source.startswith('course/'):
        return html
    if source == 'course/index.md':
        intro, _, rest = html.partition('<!-- course-directory -->')
        intro = intro.replace('<h1 ', '<div class="course-heading"><h1 ', 1).replace('</h1>', '</h1></div>', 1)
        return ('<div class="course-layout"><div class="course-intro">' + intro + '</div>'
                + directory(page.tea_courses) + '</div>' + rest)
    if ARCHIVE.fullmatch(source):
        page.meta['search'] = {'exclude': True}
    # Opening a PDF separately keeps the current reading position and music.
    html = re.sub(r'<a href="(?![a-z]+:|//)([^"]+\.pdf)">',
                  r'<a href="\1" target="_blank" rel="noopener noreferrer">', html, flags=re.I)
    html = re.sub(r'<a href="(?![a-z]+:|//)([^"]+\.(?:zip|docx|xlsx|pptx))">',
                  r'<a href="\1" download>', html, flags=re.I)
    trail = [f'<a href="{get_relative_url("course/", page.url)}">课程笔记</a>']
    if YEAR.fullmatch(source):
        trail.append('<span>学年总结</span>')
    course = getattr(page, 'tea_course', None)
    parent = getattr(page, 'tea_parent', None)
    if course or parent:
        info = course or parent
        year_url = '/'.join(info['url'].split('/')[:2]) + '/'
        trail.append(f'<a href="{get_relative_url(year_url, page.url)}">{escape(info["year"])}</a>')
        if parent:
            # One return path to the course, with its materials open.
            url = get_relative_url(parent['url'], page.url)
            trail.append(f'<a href="{url}#materials">{escape(parent["title"])}</a>')
            html = re.sub(r'(?<=</h1>)\s*<p><a href="[^"]*">← [^\n]*?</p>', '', html, count=1)
        else:
            trail.append(f'<span>{escape(course["group"])}</span>')
            html = format_facts(html, course)
            html = re.sub(r'(?<=</h1>)\s*<p><a href="../../">大[一二三四]课程</a> / [^\n]*?</p>',
                          '', html, count=1)
            if ' / ' in course['group']:
                subgroup = escape(course['group'].split(' / ')[-1])
                html = html.replace(f'<p><strong>修读分类：{subgroup}</strong></p>', '', 1)
            if course['materials']:
                marker = r'(?:<h2( id="[^"]+")>([^<]+)</h2>\s*)?<!-- course-materials -->'
                match = re.search(marker, html)
                label = match[2] if match and match[2] else '课程资料'
                anchor = (match[1] or '') if match else ''
                drawer = material_list(course, label, anchor)
                if match:
                    html = html[:match.start()] + drawer + html[match.end():]
                else:
                    # The manager can add a first child to an existing or new course.
                    html = html.replace('</h1>', '</h1>' + drawer, 1)
            if course['inline']:
                html = html.replace('<details class="report-pdf"', '<span id="materials"></span>'
                                    '<details class="report-pdf"', 1)
    return ('<div class="course-heading"><nav class="course-trail" aria-label="课程路径">'
            + ''.join(trail) + '</nav></div>' + html)


def reading_copy(content, path):
    """Reuse rendered notes without duplicating controls, PDF viewers or IDs."""
    text = content.partition('</h1>')[2]
    text = re.sub(r'<details class="(?:course-files|report-pdf)".*?</details>', '', text, flags=re.S)
    text = re.sub(r'<h2[^>]*>(?:课程资料|课程心得)</h2>', '', text)
    text = re.sub(r' id="[^"]+"', '', text)

    def relative(match):
        url = match[2]
        if urlsplit(url).scheme or url.startswith('/'):
            return match[0]
        return f'{match[1]}="{urljoin(path, url)}"'

    return re.sub(r'\b(href|src)="([^"]+)"', relative, text)


def on_env(env, config, files, **kwargs):
    # All individual notes are rendered now. The editable year lists still own
    # their order and grouping. A closed entry needs neither JS nor a fetch.
    pages = {f.page.url: f.page for f in files.documentation_pages() if f.page}
    for page in pages.values():
        if not YEAR.fullmatch(page.file.src_uri):
            continue

        def entry(match):
            path = match[1]
            note = pages.get(urljoin(page.url, path))
            course = getattr(note, 'tea_course', None)
            if not course:
                return match[0]
            text = reading_copy(note.content, path)
            more = f'<a href="{path}">单独阅读 →</a>'
            if course['materials'] or course['inline']:
                more += f'<a href="{path}#materials">查看资料 →</a>'
            return (f'<li class="year-row"><details class="year-note"><summary>{match[2]}'
                    f'<small>{escape(course["summary"])}</small></summary>'
                    f'<div class="year-text">{text}<p class="year-more">{more}</p></div></details></li>')

        page.content = re.sub(r'<li><a href="([^"]+)">([^<]+)</a></li>', entry, page.content)
    return env


def on_post_build(config, **kwargs):
    target = Path(config['site_dir']) / 'assets/discovery.json'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(build_catalogue(config), ensure_ascii=False), encoding='utf-8')
