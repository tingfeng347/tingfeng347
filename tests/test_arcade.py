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
            self.assert_single_footer_reveal(closing)
        footer = ET.parse(art.OUT / "typing-footer.svg").getroot()
        self.assertFalse(footer.findall(".//*[@class='panel']"))
        self.assertTrue(footer.findall(".//{*}animate"))
        self.assertIsNotNone(footer.find(".//*[@class='cursor']"))
        self.assert_single_footer_reveal(footer)

    def assert_single_footer_reveal(self, footer):
        for animation in footer.findall(".//{*}animate"):
            self.assertEqual(animation.get("repeatCount"), "1")
            self.assertEqual(animation.get("fill"), "freeze")
        self.assertNotIn("infinite", footer.find(".//{*}style").text)
        resolved = footer.find(".//*[@id='resolved-reveal']").find(".//{*}animate")
        self.assertEqual(resolved.get("values").split(";")[-1], "628")
        scramble = footer.find(".//*[@id='scramble-tail']")
        width = scramble.find(".//{*}animate[@attributeName='width']")
        self.assertEqual(width.get("values").split(";")[-1], "0")
        opacity = footer.find(".//*[@class='cursor']/{*}animate[@attributeName='opacity']")
        self.assertEqual(opacity.get("values").split(";")[-1], "0")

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

    def test_wordmark_reveals_horizontally_in_a_single_pass(self):
        root = ET.fromstring(art.render("light"))
        mark = root.find(".//*[@class='wordmark']")
        self.assertEqual(mark.get("clip-path"), "url(#wordmark-reveal)")
        letters = mark.findall("{*}g")
        self.assertEqual(len(letters), len("tingfeng347"))
        clip = root.find(".//*[@id='wordmark-reveal']")
        self.assertEqual(clip.get("clipPathUnits"), "userSpaceOnUse")
        rect = clip.find("{*}rect")
        self.assertGreater(float(rect.get("width")), 593)
        self.assertGreater(float(rect.get("height")), 108)
        for letter, name in zip(letters, "tingfeng347"):
            self.assertIsNotNone(letter.find("{*}path"))
            self.assertEqual(len(letter.findall("{*}text/{*}tspan")),
                             2 * sum(bool(bits) for bits in art.FONT[name]))
        css = root.find("{*}style").text
        self.assertIn("animation:scan-in .80s linear .07s both", css)
        self.assertIn("@keyframes scan-in{from{transform:scaleX(0)}to{transform:scaleX(1)}}", css)
        self.assertIsNotNone(root.find(".//*[@class='hero-greeting']"))
        self.assertIsNotNone(root.find(".//*[@class='hero-role']"))

    def test_four_curated_artworks(self):
        self.assertEqual(set(art.SCENES), {"knot", "helix", "blackhole", "cube"})
        self.assertEqual(art.CYCLE, art.SLOT * 4)
        self.assertEqual(art.FADE, 1.2)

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
        for draw, count in [(art.knot_frame, art.FRAMES), (art.helix_frame, 20),
                            (art.blackhole_frame, 20), (art.cube_frame, 20)]:
            a, b = draw(0), draw(count // 4)
            self.assertNotEqual(a, b)
            for frame in (a, b):
                self.assertEqual(len(frame), art.ROWS)
                self.assertTrue(all(len(row) == art.COLS for row in frame))
                self.assertFalse(frame[0].strip() or frame[-1].strip())
                self.assertTrue(all(row[0] == row[-1] == " " for row in frame))
