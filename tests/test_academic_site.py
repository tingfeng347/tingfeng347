"""Checks for the academic profile HTML, scripts, fonts, and Pages deploy workflow."""

from collections import Counter
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
ACADEMIC_DIR = ROOT / "academic"
INDEX_HTML = ACADEMIC_DIR / "index.html"
DEPLOY_YML = ROOT / ".github" / "workflows" / "deploy-academic.yml"


class PageInspector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.tags = []
        self.meta_props = {}
        self.meta_names = {}
        self.links = []
        self.scripts = []
        self._current_script = None
        self._current_style = None
        self.styles = []

    def handle_starttag(self, tag, attrs):
        attr_map = dict(attrs)
        self.tags.append((tag, attr_map))
        if "id" in attr_map:
            self.ids.append(attr_map["id"])
        if tag == "meta":
            if "property" in attr_map:
                self.meta_props[attr_map["property"]] = attr_map.get("content", "")
            if "name" in attr_map:
                self.meta_names[attr_map["name"]] = attr_map.get("content", "")
        elif tag == "link":
            self.links.append(attr_map)
        elif tag == "script":
            self._current_script = (attr_map, [])
        elif tag == "style":
            self._current_style = []

    def handle_data(self, data):
        if self._current_script is not None:
            self._current_script[1].append(data)
        if self._current_style is not None:
            self._current_style.append(data)

    def handle_endtag(self, tag):
        if tag == "script" and self._current_script is not None:
            attr_map, parts = self._current_script
            self.scripts.append((attr_map, "".join(parts)))
            self._current_script = None
        elif tag == "style" and self._current_style is not None:
            self.styles.append("".join(self._current_style))
            self._current_style = None


class AcademicSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = INDEX_HTML.read_text(encoding="utf-8")
        cls.page = PageInspector()
        cls.page.feed(cls.html)

    def test_no_duplicate_ids_and_required_elements_exist(self):
        counts = Counter(self.page.ids)
        dupes = {k: v for k, v in counts.items() if v > 1}
        self.assertEqual(dupes, {}, f"Duplicate IDs found: {dupes}")
        for required_id in ("theme-toggle", "print-cv", "main-content", "previous-notes"):
            self.assertIn(required_id, counts)
        skip_links = [
            attrs for tag, attrs in self.page.tags
            if tag == "a" and "skip-link" in attrs.get("class", "").split()
        ]
        self.assertTrue(skip_links)
        self.assertEqual(skip_links[0].get("href"), "#main-content")

    def test_metadata_favicon_and_json_ld(self):
        for prop in ("og:title", "og:description", "og:image", "og:url"):
            self.assertTrue(self.page.meta_props.get(prop), f"Missing {prop}")
        self.assertTrue(self.page.meta_names.get("twitter:card"))
        rels = {link.get("rel") for link in self.page.links}
        self.assertIn("canonical", rels)
        self.assertIn("icon", rels)
        json_ld = [
            body for attrs, body in self.page.scripts
            if attrs.get("type") == "application/ld+json"
        ]
        self.assertEqual(len(json_ld), 1)
        data = json.loads(json_ld[0])
        self.assertEqual(data["@type"], "Person")
        self.assertEqual(data["alternateName"], "tingfeng347")

    def test_css_supports_themes_print_focus_and_reduced_motion(self):
        css = "\n".join(self.page.styles)
        for token in (
            ':root[data-theme="dark"]',
            ':root[data-theme="light"]',
            "@media print",
            ":focus-visible",
            "prefers-reduced-motion",
        ):
            self.assertIn(token, css)

    def test_local_font_files_exist(self):
        css = "\n".join(self.page.styles)
        font_urls = re.findall(r'url\("(assets/fonts/[^"]+\.woff2)"\)', css)
        self.assertGreaterEqual(len(font_urls), 4)
        for rel in font_urls:
            self.assertTrue((ACADEMIC_DIR / rel).is_file(), f"Missing font file: {rel}")

    def test_inline_scripts_have_valid_javascript_syntax(self):
        js_blocks = [
            body for attrs, body in self.page.scripts
            if not attrs.get("src") and attrs.get("type") != "application/ld+json"
        ]
        self.assertGreaterEqual(len(js_blocks), 2)
        for idx, code in enumerate(js_blocks):
            with self.subTest(script_index=idx):
                proc = subprocess.run(
                    ["node", "-e", "new Function(process.argv[1]);", code],
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_deploy_workflow_stages_academic_only(self):
        yml = DEPLOY_YML.read_text(encoding="utf-8")
        self.assertIn("_site/academic", yml)
        self.assertIn("_site/.nojekyll", yml)
        self.assertIn("_site/index.html", yml)
        self.assertIn("path: _site", yml)
        self.assertIsNone(re.search(r"^\s*path:\s*\.\s*$", yml, re.M))


if __name__ == "__main__":
    unittest.main()
