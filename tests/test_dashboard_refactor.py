"""Regression tests for the modular dashboard generator and SVG audit tool."""

import ast
import datetime as dt
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET

from test_dashboard_motion import dashboard

SCRIPTS_DIR = Path(__file__).resolve().parents[1] / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import audit_svg  # noqa: E402
from dashboard_lib import github_data  # noqa: E402


class DashboardRefactorTests(unittest.TestCase):
    def test_python311_syntax_compatibility(self):
        targets = [SCRIPTS_DIR / "generate_dashboard.py", SCRIPTS_DIR / "audit_svg.py"]
        targets.extend(sorted((SCRIPTS_DIR / "dashboard_lib").glob("*.py")))
        self.assertGreaterEqual(len(targets), 8)
        for path in targets:
            with self.subTest(file=path.name):
                source = path.read_text(encoding="utf-8")
                ast.parse(source, filename=str(path), feature_version=(3, 11))

    def test_desktop_reduced_motion_restores_rule_and_legend_dots(self):
        data = dict(
            top_starred=[("tingfeng347/zst_agent", {"stars": 26})],
            since="2023",
            languages=[("Python", 64), ("TypeScript", 36)],
            contributions=100,
            commits=80,
            repos=10,
            prs=5,
            stars=26,
            weeks=[],
            active_days=20,
        )
        ns = {"s": dashboard.SVG_NS}
        for theme in dashboard.THEMES:
            with self.subTest(theme=theme):
                svg = dashboard.render(theme, data, "abc1234", dt.date(2026, 12, 25), [])
                root = ET.fromstring(svg)
                css = root.find("s:style", ns).text
                self.assertIsNotNone(root.find('.//s:line[@class="drule"]', ns))
                dots = root.findall('.//s:circle[@class="ddot"]', ns)
                self.assertEqual(len(dots), 2)
                reduced = css.split("@media (prefers-reduced-motion:reduce)", 1)[1]
                for cls in (".drule", ".ddot", ".pr", ".host", ".since", ".lg",
                            ".num", ".nl", ".badge", ".snake-panel", ".closing"):
                    self.assertIn(cls, reduced)
                for node in root.iter():
                    style_attr = node.get("style") or ""
                    self.assertIsNone(
                        re.search(r"(?:^|;)\s*opacity\s*:\s*0(?:\s*;|$)", style_attr),
                        f"Unexpected inline opacity:0 on <{node.tag}>: {style_attr!r}",
                    )

    def test_load_badges_preserves_order_and_fallback(self):
        sample_rows = [
            [("Python", "3776AB", "python", "white"), ("Rust", "000000", "rust", "white")],
            [("VS_Code", "007ACC", "vscode", "white")],
        ]
        responses = {
            "Python": ("data:image/svg+xml;base64,PHN2Zy8+", 64.0, 20.0),
            "Rust": None,
            "VS_Code": ("data:image/svg+xml;base64,PHN2Zy8+", 72.0, 20.0),
        }

        def fake_fetch(label, color, logo, logo_color):
            return responses[label]

        rows = github_data.load_badges(
            login="tester", badge_rows=sample_rows, fetcher=fake_fetch
        )
        self.assertEqual([len(r) for r in rows], [2, 1])
        self.assertEqual(rows[0][0], ("img", "data:image/svg+xml;base64,PHN2Zy8+", 64.0, 20.0, "3776AB"))
        self.assertEqual(rows[0][1][0], "chip")
        self.assertEqual(rows[0][1][1], "Rust")
        self.assertAlmostEqual(rows[0][1][2], 18 + len("Rust") * 7.4)
        self.assertEqual(rows[0][1][3], 20.0)
        self.assertEqual(rows[0][1][4], "000000")
        self.assertEqual(rows[1][0], ("img", "data:image/svg+xml;base64,PHN2Zy8+", 72.0, 20.0, "007ACC"))

    def test_svg_audit_runs_cleanly(self):
        report = audit_svg.audit_assets()
        self.assertTrue(report["ok"], f"Audit errors: {report}")
        self.assertEqual(report["error_count"], 0)
        proc = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "audit_svg.py"), "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        parsed = json.loads(proc.stdout)
        self.assertTrue(parsed["ok"])
        self.assertEqual(len(parsed["assets"]), len(audit_svg.DEFAULT_ASSETS))


if __name__ == "__main__":
    unittest.main()
