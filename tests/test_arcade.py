"""Guard the published covers, including the no-motion fallback."""
import unittest
from scripts import generate_projects as projects
import xml.etree.ElementTree as ET

from scripts import generate_arcade as art


class CoverTests(unittest.TestCase):
    def test_no_paragraph_gap_before_badges(self):
        readme = (art.OUT.parent / "README.md").read_text(encoding="utf-8")
        self.assertIn("</picture><picture>", readme)
        self.assertNotIn("Merged contribution", readme)
        table = readme.split("## Open source contributions")[1].split("## Weekly Coding Activity")[0]
        self.assertNotIn("Repository stars as of", readme)
        self.assertEqual(table.count('href="https://github.com/'), 8)
        self.assertNotIn("<details", readme)
        rows = projects.ROW.findall(table)
        self.assertEqual(len(rows), 8)
        for slug, name, stars in rows:
            self.assertEqual(slug, name)
            image = (art.OUT / f"project-{slug}.svg").read_text(encoding="utf-8")
            self.assertEqual(image, projects.render(name, stars))
            root = ET.fromstring(image)
            self.assertIsNotNone(root.find(".//*[@class='star']"))
            self.assertIsNotNone(root.find(".//*[@class='grid']"))

    def test_footer_keeps_the_animation_without_a_panel_or_divider(self):
        readme = (art.OUT.parent / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("section-divider.svg", readme)
        self.assertNotIn("typing-footer.svg", readme)
        for path in art.OUT.glob("terminal-*.svg"):
            root = ET.parse(path)
            self.assertFalse(root.findall(".//*[@class='cap']"))
            self.assertFalse(root.findall(".//*[@class='ft']"))
            closing = root.find(".//*[@class='closing']")
            start = closing.get("style").split("animation-delay:")[1]
            if "mobile" in path.name:
                trigger = root.findall(".//*[@class='nl']")[-1]
            else:
                trigger = root.find(".//*[@class='snake-panel']")
            self.assertAlmostEqual(float(start[:-1]), float(trigger.get("style").split(":")[1][:-1]), delta=.006)
            self.assertEqual({node.get("begin") for node in closing.findall(".//{*}animate")}, {start})
        footer = ET.parse(art.OUT / "typing-footer.svg").getroot()
        self.assertFalse(footer.findall(".//*[@class='panel']"))
        self.assertTrue(footer.findall(".//{*}animate"))
        self.assertIsNotNone(footer.find(".//*[@class='cursor']"))

    def test_all_designs_share_the_original_wind_gradient(self):
        for theme in art.PALETTES:
            root = ET.fromstring(art.render(theme))
            gradient = root.find(".//*[@id='wind']")
            self.assertEqual([stop.get("stop-color") for stop in gradient],
                             ["var(--crest)", "var(--blue)", "var(--violet)"])
            for scene in root.findall(".//*[@class='scene']"):
                self.assertEqual(scene.get("fill"), "url(#wind)")
                for node in scene.iter():
                    self.assertIn(node.get("fill"), (None, "url(#wind)", "var(--crest)", "none"))

    def test_committed_covers_follow_the_generator(self):
        readme = (art.OUT.parent / "README.md").read_text(encoding="utf-8")
        for theme in art.PALETTES:
            for mobile in (False, True):
                name = f"arcade-{theme}{'-mobile' if mobile else ''}.svg"
                with self.subTest(name=name):
                    self.assertIn(f"./assets/{name}", readme)
                    source = (art.OUT / name).read_text(encoding="utf-8")
                    self.assertEqual(source, art.render(theme, mobile))
                    root = ET.fromstring(source)
                    self.assertEqual([node.get("id") for node in root.findall(".//*[@class='scene']")],
                                     list(art.SCENES))
                    self.assertFalse(root.findall(".//{*}script"))
                    self.assertFalse(root.findall(".//{*}image"))
                    self.assertFalse(root.findall("./{*}rect"), "Keep the canvas transparent")
                    css = root.find("{*}style").text
                    transition = css.split("@keyframes scene{")[1].split("}}")[0]
                    self.assertNotIn("display:", transition)
                    self.assertIn("opacity:1", transition)
                    self.assertIn("opacity:0", transition)
                    self.assertIn(f"scene {art.CYCLE:g}s ease-in-out", css)
                    reduced = css.split("prefers-reduced-motion:reduce")[1]
                    self.assertIn("animation:none!important", reduced)
                    self.assertIn(".scene:not(#knot)", reduced)

    def test_frames_are_distinct_and_fit_the_terminal_grid(self):
        for draw, count in [(art.knot_frame, art.FRAMES), (art.crane_frame, 16)]:
            a, b = draw(0), draw(count // 4)
            self.assertNotEqual(a, b)
            for frame in (a, b):
                self.assertEqual(len(frame), art.ROWS)
                self.assertTrue(all(len(row) == art.COLS for row in frame))
                self.assertFalse(frame[0].strip() or frame[-1].strip())
                self.assertTrue(all(row[0] == row[-1] == " " for row in frame))
