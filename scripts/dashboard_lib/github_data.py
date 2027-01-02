"""GitHub GraphQL data fetching, git commit hash, and concurrent badge loading."""

from __future__ import annotations

import base64
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

from .config import BADGE_ROWS, DEFAULT_LOGIN

META = """query($login:String!){user(login:$login){
  login name createdAt followers{totalCount} repositories(privacy:PUBLIC){totalCount}
  starRepos: repositories(privacy:PUBLIC, ownerAffiliations:OWNER, isFork:false, first:100){
    nodes{stargazerCount}}
  contributionsCollection{totalCommitContributions totalIssueContributions
    totalPullRequestContributions totalPullRequestReviewContributions
    contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""

BY_REPO = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
  contributionsCollection(from:$from,to:$to){commitContributionsByRepository(maxRepositories:100){
    repository{nameWithOwner stargazerCount primaryLanguage{name}}
    contributions(first:100){nodes{occurredAt commitCount}}}}}}"""


def graphql(token, query, variables, login=DEFAULT_LOGIN):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "User-Agent": login},
    )
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = json.load(resp)
            break
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 + attempt * 3)
    if "errors" in body:
        sys.exit(f"GraphQL error: {body['errors']}")
    return body["data"]


def fetch(token, login=DEFAULT_LOGIN):
    user = graphql(token, META, {"login": login}, login=login)["user"]
    cc = user["contributionsCollection"]
    weeks = [[(d["date"], d["contributionCount"]) for d in w["contributionDays"]]
             for w in cc["contributionCalendar"]["weeks"]]

    start = dt.date.fromisoformat(weeks[0][0][0])
    end = dt.date.fromisoformat(weeks[-1][-1][0]) + dt.timedelta(days=1)

    languages: dict[str, int] = {}
    repos: dict[str, dict] = {}
    cursor = start
    while cursor < end:
        upto = min(cursor + dt.timedelta(days=91), end)
        span = {"login": login, "from": f"{cursor}T00:00:00Z", "to": f"{upto}T00:00:00Z"}
        data = graphql(token, BY_REPO, span, login=login)["user"]["contributionsCollection"]
        for entry in data["commitContributionsByRepository"]:
            repo = entry["repository"]
            name = repo["nameWithOwner"]
            lang = (repo.get("primaryLanguage") or {}).get("name")
            total = sum(n["commitCount"] for n in entry["contributions"]["nodes"])
            if not total:
                continue
            repos.setdefault(name, {"commits": 0, "stars": repo.get("stargazerCount", 0)})
            repos[name]["commits"] += total
            if lang:
                languages[lang] = languages.get(lang, 0) + total
        cursor = upto

    active = sorted(dt.date.fromisoformat(d) for d, n in
                    ((day, n) for week in weeks for day, n in week) if n > 0)

    own = {k: v for k, v in repos.items() if k.lower().startswith(login.lower() + "/")}
    return dict(
        login=user["login"], since=user["createdAt"][:4],
        followers=user["followers"]["totalCount"],
        repos=user["repositories"]["totalCount"],
        stars=sum(n["stargazerCount"] for n in user["starRepos"]["nodes"]),
        commits=cc["totalCommitContributions"],
        issues=cc["totalIssueContributions"],
        prs=cc["totalPullRequestContributions"],
        weeks=weeks,
        contributions=sum(n for week in weeks for _, n in week),
        active_days=len(active),
        languages=sorted(languages.items(), key=lambda kv: -kv[1])[:5],
        top_starred=sorted((own or repos).items(),
                           key=lambda kv: (-kv[1]["stars"], -kv[1]["commits"]))[:1],
    )


def head_hash(repo_root):
    sha = os.environ.get("GITHUB_SHA")
    if not sha:
        try:
            sha = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                                 text=True, cwd=repo_root).stdout.strip()
        except OSError:
            sha = ""
    return (sha or "-------")[:7]


def fetch_badge(label, color, logo, logo_color, login=DEFAULT_LOGIN):
    """Return (data_uri, width, height) for a shields.io flat-square badge, or None."""
    url = (f"https://img.shields.io/badge/{label}-{color}"
           f"?style=flat-square&logo={logo}&logoColor={logo_color}")
    req = urllib.request.Request(url, headers={"User-Agent": login})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                svg = resp.read()
            w = re.search(rb'width="([0-9.]+)"', svg)
            h = re.search(rb'height="([0-9.]+)"', svg)
            if not w:
                return None
            return ("data:image/svg+xml;base64," + base64.b64encode(svg).decode(),
                    float(w.group(1)), float(h.group(1)) if h else 20.0)
        except OSError:
            if attempt == 0:
                time.sleep(1)
    return None


def _build_badge(spec, login, fetcher):
    label, color, logo, logo_color = spec
    got = fetcher(label, color, logo, logo_color) if fetcher else fetch_badge(
        label, color, logo, logo_color, login=login
    )
    if got:
        return ("img", got[0], got[1], got[2], color)
    # flat-chip fallback: keep the shape if shields is unreachable
    text = label.replace("_", " ")
    return ("chip", text, 18 + len(text) * 7.4, 20.0, color)


def load_badges(login=DEFAULT_LOGIN, badge_rows=BADGE_ROWS, fetcher=None):
    """Fetch badges concurrently while preserving exact row and column order."""
    flat = [spec for row in badge_rows for spec in row]
    if not flat:
        return [[] for _ in badge_rows]
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda spec: _build_badge(spec, login, fetcher), flat))
    rows = []
    offset = 0
    for row in badge_rows:
        end = offset + len(row)
        rows.append(results[offset:end])
        offset = end
    return rows
