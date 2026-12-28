"""Check discovery against the real website and its navigation."""
import importlib.util
from pathlib import Path
import re
from types import SimpleNamespace
import unittest
from xml.etree import ElementTree
from mkdocs.config import load_config
from mkdocs.structure.files import get_files
from mkdocs.structure.nav import get_navigation

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('discovery', ROOT / 'hooks/discovery.py')
discovery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(discovery)


class DiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config = load_config(str(ROOT / 'mkdocs.yml'))
        cls.data = discovery.build_catalogue(cls.config)

    def test_every_course_is_present_once(self):
        courses = self.data['courses']
        expected = {}
        for source, trail in discovery.nav_pages(self.config['nav']):
            parts = Path(source).parts
            if (len(parts) == 5 and parts[0] == 'course' and parts[1] in
                    ('year1', 'year2', 'year3', 'year4') and parts[-1] == 'index.md'):
                expected[discovery.page_url(source)] = trail[1]
        self.assertEqual({course['url']: course['year'] for course in courses}, expected)
        self.assertEqual(len(courses), len(expected))

    def test_all_course_and_resource_links_exist(self):
        for course in self.data['courses']:
            for key in ['url', 'reports', 'resources']:
                if course[key]:
                    self.assertTrue((ROOT / 'docs' / course[key] / 'index.md').is_file(), course[key])

    def test_new_materials_and_aliases_are_available(self):
        course = next(c for c in self.data['courses'] if 'electronics-training/' in c['url'])
        self.assertIn('电工训', course['aliases'])
        self.assertGreaterEqual(course['downloads'], 8)
        self.assertTrue(course['reports'])
        numerical = next(c for c in self.data['courses'] if 'numerical-analysis/' in c['url'])
        self.assertTrue(numerical['resources'])

    def test_catalogue_only_contains_courses(self):
        # Public updates have one home: the manually maintained changelog.
        self.assertEqual(set(self.data), {'courses'})

    def test_course_sidebar_links_to_each_note_once(self):
        config = load_config(str(ROOT / 'mkdocs.yml'))
        files = get_files(config)
        nav = discovery.on_nav(get_navigation(files, config), config, files)
        section = next(item for item in nav if item.title == '课程')

        def visible_pages(node):
            for child in node.children:
                if child.is_section:
                    yield from visible_pages(child)
                elif child.is_page:
                    yield child.file.src_uri

        paths = list(visible_pages(section))
        self.assertIn('course/index.md', paths)
        self.assertFalse(any('/reports/' in p or '/resources/' in p or p.endswith('overview.md')
                             for p in paths))
        notes = [discovery.page_url(p) for p in paths if discovery.MAIN.fullmatch(p)]
        self.assertEqual(notes, [c['url'] for c in self.data['courses']])

    def test_directory_keeps_year_and_group_anchors_and_one_row_per_note(self):
        courses = self.data['courses']
        tree = ElementTree.fromstring('<div>' + discovery.directory(courses) + '</div>')
        ids = [el.get('id') for el in tree.iter() if 'id' in el.attrib]
        self.assertEqual(len(ids), len(set(ids)))
        jumps = [a.get('href') for a in tree.findall('.//a[@class="index-year"]')]
        self.assertEqual(jumps, ['#' + section.get('id') for section in tree.iter('section')])
        self.assertEqual(len(list(tree.iter('h3'))), len({(c['year'], c['group']) for c in courses}))
        self.assertIn('year2-labs', ids)
        rows = tree.findall('.//a[@class="course-name"]')
        self.assertEqual([a.get('href') for a in rows], [c['url'].removeprefix('course/') for c in courses])
        files = tree.findall('.//a[@class="course-attachments"]')
        self.assertEqual([a.get('href') for a in files],
                         [c['url'].removeprefix('course/') + '#materials' for c in courses
                          if c['materials'] or c['inline']])

    def test_directory_keeps_combined_terms_and_skips_unspecified_terms(self):
        by_folder = {c['url'].split('/')[-2]: c for c in self.data['courses']}
        self.assertEqual(by_folder['calculus']['term'], '秋冬 / 春夏')
        self.assertEqual(by_folder['military-training']['term'], '')
        self.assertEqual(by_folder['table-tennis']['term'], '秋冬')

    def test_all_child_pages_appear_once_without_legacy_directories(self):
        paths = [p for p, _ in discovery.nav_pages(self.config['nav'])]
        for course in self.data['courses']:
            wanted = [discovery.page_url(p) for p in paths if p.startswith(course['url'])
                      and p != course['url'] + 'index.md' and not discovery.ARCHIVE.fullmatch(p)]
            found = [item['url'] for item in course['materials']]
            self.assertEqual(found, wanted)
            self.assertEqual(len(set(found)), len(found))
        self.assertIn('本专业进阶模块', next(c['group'] for c in self.data['courses']
                                           if 'numerical-analysis/' in c['url']))

    def test_course_and_year_sources_agree(self):
        pages = self.data['courses']
        for year in {course['url'].split('/')[1] for course in pages}:
            source = (ROOT / 'docs/course' / year / 'index.md').read_text(encoding='utf8')
            listed = re.findall(r'^- \[.+?\]\(([^)]+/index\.md)\)', source, re.M)
            expected = [c['url'].split('/', 2)[2] + 'index.md' for c in pages
                        if c['url'].startswith('course/' + year + '/')]
            self.assertCountEqual(listed, expected)

    def test_new_child_is_reachable_without_a_handwritten_list(self):
        course = {'title': '示例', 'year': '大三', 'url': 'course/year3/labs/test/',
                  'count': 1, 'group': '实验课', 'inline': False,
                  'materials': [{'title': '复习 <1>', 'url': 'course/year3/labs/test/review/'}]}
        page = SimpleNamespace(file=SimpleNamespace(src_uri=course['url'] + 'index.md'),
                               url=course['url'], tea_course=course)
        content = discovery.on_page_content('<h1>示例</h1><p>心得</p>', page, self.config, None)
        self.assertIn('<a href="review/">复习 &lt;1&gt;</a>', content)
        self.assertEqual(content.count('id="materials"'), 1)
        self.assertIn('<p>心得</p>', content)

    def test_year_copy_resolves_images_and_skips_duplicate_controls(self):
        note = ('<h1>课名</h1><details class="course-files" id="materials">作业</details>'
                '<img src="a/pic.jpg"><a href="https://example.org/">站外</a>'
                '<h2 id="_2">笔记</h2><details class="report-pdf" data-pdf="a.pdf"></details>')
        text = discovery.reading_copy(note, 'labs/example/')
        self.assertIn('src="labs/example/a/pic.jpg"', text)
        self.assertIn('href="https://example.org/"', text)
        self.assertIn('<h2>笔记</h2>', text)
        self.assertNotIn('<details', text)
        self.assertNotIn(' id=', text)


if __name__ == '__main__':
    unittest.main()
