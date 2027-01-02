import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import generate_projects as projects


def link(owner, name, count):
    return (f'<a href="https://github.com/{owner}/{name}"><img align="middle" '
            f'src="./assets/project-{name}.svg" width="404" '
            f'alt="{name} · ★ {count}" /></a>')


class ProjectStarsTests(unittest.TestCase):
    def test_compact_counts(self):
        for count, expected in [(0, "0"), (999, "999"), (1000, "1k"), (1350, "1.4k"),
                                (41435, "41.4k"), (162410, "162k"), (999500, "1M"),
                                (1250000, "1.3M")]:
            self.assertEqual(projects.format_stars(count), expected)

    def test_fetch_uses_repository_metadata_and_token(self):
        with patch.object(projects, "urlopen", return_value=io.BytesIO(b'{"stargazers_count": 1234}')) as request:
            self.assertEqual(projects.fetch_stars("owner/alpha", "test-token"), 1234)
        sent = request.call_args.args[0]
        self.assertEqual(sent.full_url, "https://api.github.com/repos/owner/alpha")
        self.assertEqual(sent.get_header("Authorization"), "Bearer test-token")

    def make_fixture(self, root):
        # CRLF and an unrelated project image after the section must remain intact.
        text = ("# Profile\r\n\r\n## Open source contributions\r\n<p align=\"center\">\r\n"
                f'{link("owner", "alpha", "162k")}\r\n'
                f'{link("other", "beta", "2.3k")}\r\n'
                "</p>\r\n\r\n## Weekly Coding Activity\r\n"
                f'{link("other", "outside", "3k")}\r\n'
                "<!--END_SECTION:waka-->\r\n")
        (root / "README.md").write_bytes(text.encode("utf-8"))
        (root / "assets").mkdir()
        for name, stars in [("alpha", "162k"), ("beta", "2.3k"), ("outside", "3k")]:
            (root / "assets" / f"project-{name}.svg").write_bytes(
                projects.render(name, stars).encode("utf-8"))
        return text

    def test_refresh_preserves_order_links_and_unrelated_content(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            before = self.make_fixture(root)
            alpha = root / "assets/project-alpha.svg"
            outside = root / "assets/project-outside.svg"
            alpha_mtime = alpha.stat().st_mtime_ns
            outside_mtime = outside.stat().st_mtime_ns
            with patch.object(projects, "fetch_stars", side_effect=[162410, 999]) as fetch:
                projects.generate(root, "test-token")
            self.assertEqual([call.args[0] for call in fetch.call_args_list],
                             ["owner/alpha", "other/beta"])
            self.assertEqual((root / "README.md").read_bytes().decode("utf-8"),
                             before.replace("beta · ★ 2.3k", "beta · ★ 999"))
            self.assertEqual(alpha.stat().st_mtime_ns, alpha_mtime)
            self.assertEqual(outside.stat().st_mtime_ns, outside_mtime)
            self.assertEqual((root / "assets/project-beta.svg").read_text(encoding="utf-8"),
                             projects.render("beta", "999"))

    def test_failed_fetch_does_not_change_any_file(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.make_fixture(root)
            files = [root / "README.md", *sorted((root / "assets").iterdir())]
            before = [p.read_bytes() for p in files]
            with patch.object(projects, "fetch_stars", side_effect=[200000, OSError("unavailable")]):
                with self.assertRaises(OSError):
                    projects.generate(root, "test-token")
            self.assertEqual([p.read_bytes() for p in files], before)


if __name__ == "__main__":
    unittest.main()
