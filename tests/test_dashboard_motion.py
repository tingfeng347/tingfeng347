"""Regression checks for pauses in the actual generated typing animations."""

import datetime as dt
import importlib.util
from pathlib import Path
import re
import sys
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET


generator = Path(__file__).resolve().parents[1] / "scripts" / "generate_dashboard.py"
spec = importlib.util.spec_from_file_location("dashboard", generator)
dashboard = importlib.util.module_from_spec(spec)
with patch.object(sys, "argv", [str(generator)]):
    spec.loader.exec_module(dashboard)


class TypingMotionTests(unittest.TestCase):
    def test_commands_reveal_complete_glyphs_and_caret_stays_aligned(self):
        data = dict(top_starred=[], since="2023", languages=[], contributions=0,
                    commits=0, repos=0, prs=0, stars=0, weeks=[], active_days=0)
        ns = {"s": dashboard.SVG_NS}
        for theme in dashboard.THEMES:
            sources = [dashboard.render(theme, data, "test", dt.date(2026, 10, 18), []),
                       (dashboard.OUT / f"terminal-{theme}.svg").read_text(encoding="utf-8")]
            for source in sources:
                root = ET.fromstring(source)
                css = root.find("s:style", ns).text
                for index in range(len(dashboard.COMMANDS)):
                    with self.subTest(theme=theme, line=index):
                        clip = root.find(f'.//s:clipPath[@id="cc{index}"]/s:rect', ns)
                        text = root.findall('.//s:text[@class="kc"]', ns)[index]
                        self.assertEqual(text.text, dashboard.COMMANDS[index])
                        clip_rule = next(line for line in css.splitlines()
                                         if line.startswith(f"@keyframes clip{index}{{"))
                        caret_rule = next(line for line in css.splitlines()
                                          if line.startswith(f"@keyframes caret{index}{{"))
                        edge = float(text.get("textLength"))
                        edges = [(i+1)*dashboard.ADV for i in range(len(text.text))]
                        frames = re.findall(r"([\d.]+)%\{transform:scaleX\(([\d.]+)\)([^}]*)", clip_rule)
                        self.assertEqual(len(frames), len(edges) + 1)
                        for (_, scale, timing), expected in zip(frames, edges):
                            self.assertIn("steps(1,end)", timing)
                            self.assertAlmostEqual(float(scale) * edge, expected, places=4)
                        duration = float(re.search(r"animation:\w+ ([\d.]+)s", clip.get("style"))[1])
                        finish = float(frames[-2][0]) / 100
                        self.assertAlmostEqual(duration * (1 - finish), dashboard.TYPE_HOLD, delta=.001)
                        caret_edges = re.findall(r"translateX\(([\d.]+)px\)", caret_rule)
                        self.assertEqual(len(caret_edges), len(edges))
                        for actual, expected in zip(caret_edges, edges):
                            self.assertAlmostEqual(float(actual), expected, places=3)

    def test_rendered_words_do_not_inherit_another_sentences_pauses(self):
        data = dict(top_starred=[], since="2023", languages=[], contributions=0,
                    commits=0, repos=0, prs=0, stars=0, weeks=[], active_days=0)
        ns = {"s": "http://www.w3.org/2000/svg"}
        for theme in dashboard.THEMES:
            svg = dashboard.render(theme, data, "test", dt.date(2026, 10, 18), [])
            root = ET.fromstring(svg)
            css = root.find("s:style", ns).text
            for index, text in enumerate(dashboard.COMMANDS):
                with self.subTest(theme=theme, line=index):
                    clip = root.find(f'.//s:clipPath[@id="cc{index}"]/s:rect', ns)
                    animation = re.search(r"animation:(\w+) ([\d.]+)s", clip.get("style"))
                    name, duration = animation[1], float(animation[2])
                    rule = next(line for line in css.splitlines()
                                if line.startswith(f"@keyframes {name}" + "{"))
                    offsets = [float(n) / 100 for n in re.findall(r"([\d.]+)%\{", rule)]
                    self.assertGreaterEqual(len(offsets), len(text))
                    for k in range(1, len(text)):
                        if " " in text[k - 1:k + 1]:
                            continue
                        gap = (offsets[k] - offsets[k - 1]) * duration
                        # Allow serialized-duration rounding, but not a word beat.
                        self.assertLessEqual(
                            gap, dashboard.TYPE_BASE + dashboard.TYPE_JITTER + .001,
                            f"Unexpected pause inside {text[max(0, k - 4):k + 4]!r}: {gap:.4f}s",
                        )


if __name__ == "__main__":
    unittest.main()
