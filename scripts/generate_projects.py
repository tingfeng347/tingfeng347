"""Render repository rows from the README and optionally refresh their star counts."""
import argparse
from html import escape
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
ROW = re.compile(r'<img align="middle" src="\./assets/project-([\w.-]+)\.svg" '
                 r'width="404" alt="([\w.-]+) · ★ (\d+(?:\.\d+)?[kKmM]?)"')
LINK_ROW = re.compile(r'<a href="https://github\.com/([\w.-]+/[\w.-]+)">' + ROW.pattern)
SECTION = re.compile(r'^## Open source contributions[ \t]*\r?\n(.*?)(?=^##[ \t]|\Z)',
                     re.M | re.S)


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


def format_stars(count):
    """Use compact counts, with at most one decimal and three significant digits."""
    if type(count) is not int or count < 0:
        raise ValueError(f"Invalid star count: {count!r}")
    if count < 1000:
        return str(count)
    unit, suffix = (1_000_000, "M") if count >= 999_500 else (1000, "k")
    precision = unit if count >= 100 * unit else unit // 10
    rounded = ((count + precision // 2) // precision) * precision
    whole, remainder = divmod(rounded, unit)
    decimal = f".{remainder * 10 // unit}" if remainder else ""
    return f"{whole}{decimal}{suffix}"


def fetch_stars(repository, token):
    request = Request(
        f"https://api.github.com/repos/{repository}",
        headers={"Authorization": f"Bearer {token}",
                 "Accept": "application/vnd.github+json",
                 "X-GitHub-Api-Version": "2022-11-28",
                 "User-Agent": "profile-star-refresh"},
    )
    with urlopen(request, timeout=30) as response:
        return json.load(response)["stargazers_count"]


def refresh_readme(readme, token):
    section = SECTION.search(readme)
    if section is None:
        raise ValueError("Open source contributions section is missing")
    table = section.group(1)
    links = list(LINK_ROW.finditer(table))
    if not links or len(links) != len(ROW.findall(table)):
        raise ValueError("Every project row must link to its GitHub repository")
    seen = set()
    for match in links:
        repository, slug, name, _ = match.groups()
        if slug != name or repository.split("/")[1].casefold() != name.casefold() or slug in seen:
            raise ValueError(f"Check project row for {name}")
        seen.add(slug)

    # Fetch every count before changing the README or writing any generated image.
    counts = {match[1]: format_stars(fetch_stars(match[1], token)) for match in links}

    def replace_count(match):
        start, end = match.span(4)
        return (match[0][:start - match.start()] + counts[match[1]] +
                match[0][end - match.start():])

    table = LINK_ROW.sub(replace_count, table)
    return readme[:section.start(1)] + table + readme[section.end(1):]


def write_if_changed(path, content):
    data = content.encode("utf-8")
    if not path.exists() or path.read_bytes().replace(b"\r\n", b"\n") != data.replace(b"\r\n", b"\n"):
        path.write_bytes(data)


def generate(root=ROOT, token=None):
    readme_path = root / "README.md"
    # Decode bytes directly so that any existing line endings stay untouched.
    readme = readme_path.read_bytes().decode("utf-8")
    updated = refresh_readme(readme, token) if token else readme
    rows = ROW.findall(SECTION.search(updated).group(1) if token else updated)
    if not rows:
        raise ValueError("No repository rows found")
    for slug, name, stars in rows:
        if slug != name:
            raise ValueError(f"Check project image name for {name}")
    if updated != readme:
        write_if_changed(readme_path, updated)
    for slug, name, stars in rows:
        write_if_changed(root / "assets" / f"project-{slug}.svg", render(name, stars))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Fetch live star counts from GitHub")
    args = parser.parse_args()
    token = os.environ.get("GITHUB_TOKEN") if args.refresh else None
    if args.refresh and not token:
        parser.error("GITHUB_TOKEN is required for --refresh")
    generate(token=token)
