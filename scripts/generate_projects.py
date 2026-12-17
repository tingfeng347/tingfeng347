"""Render the linked repository rows. Source data stays in README link alt text."""
from html import escape
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
ROW = re.compile(r'<img align="middle" src="./assets/project-([\w.-]+)\.svg" width="404" alt="([\w.-]+) · ★ ([\d.]+k)"')


def render(name, stars):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="404" height="46" viewBox="0 0 404 46">
<title>{escape(name)} · ★ {stars}</title>
<style>
text{{font:600 16px -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif;fill:#1559ae}}
.count{{font:15px Consolas,monospace;fill:#384963}}
.grid{{stroke:#d8e0e9}}
.repo{{stroke:#687c97}}.star{{fill:#c58414}}
@media(prefers-color-scheme:dark){{
 .grid{{stroke:#303b49}}
 text{{fill:#84bcff}}.count{{fill:#cedaeb}}.repo{{stroke:#8ca2be}}.star{{fill:#edbd60}}
}}
</style>
<path class="grid" fill="none" d="M6 45.5H398M302.5 0V46" vector-effect="non-scaling-stroke"/>
<g transform="translate(12 13)" class="repo" fill="none" stroke-width="1.5" stroke-linejoin="round">
  <path d="M2 16V4Q2 2 4 2H16V15H4Q2 15 2 17T4 19H6M16 15V19H13"/>
  <path d="M6 2V12M8 15V21L10 19L12 21V15"/>
</g>
<text x="40" y="29">{escape(name)}</text>
<path class="star" transform="translate(317 14)" d="M9 0L11.7 5.8 18 6.6 13.4 11 14.6 17.5 9 14.4 3.4 17.5 4.6 11 0 6.6 6.3 5.8Z"/>
<text class="count" x="386" y="28" text-anchor="end">{stars}</text>
</svg>
"""


if __name__ == "__main__":
    rows = ROW.findall((ROOT / "README.md").read_text(encoding="utf-8"))
    if not rows:
        raise ValueError("No repository rows found")
    for slug, name, stars in rows:
        if slug != name:
            raise ValueError(f"Check project image name for {name}")
        (ROOT / "assets" / f"project-{slug}.svg").write_text(
            render(name, stars), encoding="utf-8", newline="\n")
