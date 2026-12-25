#!/usr/bin/env python3
"""Render tingfeng347's profile as an animated, frameless terminal.

The ASCII cover handles the greeting. Badges appear in their final position
above the terminal as the 3D contribution preview fades in, followed by a short self-typing coding
session (ending on `neofetch`), then the neofetch output — a
language bar, five headline numbers and an animated contribution snake — all
driven by real GitHub data.

Motion is choreographed on one timeline: the commands share the
same per-character typing engine. Complete glyphs appear at each keystroke
(lightly jittered, with a beat after every space) while the caret glides
from cell to cell instead of snapping, handing over to the next prompt at the
exact moment that prompt appears. The snake starts when its terminal output
appears and loops independently. Reduced-motion readers see a static grid.

One self-contained SVG per colour scheme. shields.io badges are fetched once and
inlined as data URIs (with a flat-chip fallback). Snake SVGs are refreshed from
the existing output branch and inlined with isolated CSS; committed copies
provide an offline fallback. No external resources are needed at render time.
The 3D chart animates once inline with scoped styles and a randomly selected theme.
A static copy provides the reduced-motion view on the same transparent surface.

Usage: GITHUB_TOKEN=... python scripts/generate_dashboard.py [login]
Only the standard library is used, so the workflow needs no install step.
"""

from __future__ import annotations

import datetime as dt
import os
from pathlib import Path
import random
import sys
import urllib.request

_SCRIPTS_DIR = str(Path(__file__).resolve().parent)
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

from dashboard_lib import assets as _assets  # noqa: E402
from dashboard_lib import github_data as _github_data  # noqa: E402
from dashboard_lib import motion as _motion  # noqa: E402
from dashboard_lib import render_desktop as _desktop  # noqa: E402
from dashboard_lib import render_mobile as _mobile  # noqa: E402
from dashboard_lib.config import (  # noqa: E402, F401
    ADV,
    BADGE_FADE,
    BADGE_ROWS,
    BADGE_STAGGER,
    BADGE_START,
    COMMANDS,
    CONTRIB_START,
    CONTRIBUTION_THEMES,
    DEFAULT_LOGIN,
    DEFAULT_OUT,
    H,
    LANG_COLORS,
    M_BADGE,
    M_BADGE_GAP,
    M_BADGE_STEP,
    M_BADGES_ROWS,
    M_BADGES_TOP,
    M_CMD,
    M_HOST,
    M_LABEL,
    M_LEGEND,
    M_META,
    M_NUM,
    MH,
    MOBILE_COMMANDS,
    MONO,
    MW,
    MX0,
    PLAYBACK_SPEED,
    SVG_NS,
    THEMES,
    TYPE_BASE,
    TYPE_HOLD,
    TYPE_JITTER,
    TYPE_LEAD,
    TYPE_TAIL,
    W,
    WORD_BEAT,
    X0,
)

LOGIN = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_LOGIN
OUT = DEFAULT_OUT

# Re-exported module references kept for tests patching dashboard.random / urllib.request.
BY_REPO = _github_data.BY_REPO
META = _github_data.META
badge_reveal_end = _motion.badge_reveal_end
embed_snake = _assets.embed_snake
esc = _motion.esc
keystroke_times = _motion.keystroke_times
mobile_badges = _mobile.mobile_badges
scope_contribution_css = _assets.scope_contribution_css
share_contribution_paints = _assets.share_contribution_paints
typing_track = _motion.typing_track
wipe = _motion.wipe


def graphql(token, query, variables):
    return _github_data.graphql(token, query, variables, login=LOGIN)


def fetch(token):
    return _github_data.fetch(token, login=LOGIN)


def head_hash():
    return _github_data.head_hash(OUT.parent)


def fetch_badge(label, color, logo, logo_color):
    return _github_data.fetch_badge(label, color, logo, logo_color, login=LOGIN)


def load_badges():
    return _github_data.load_badges(login=LOGIN, badge_rows=BADGE_ROWS)


def refresh_snakes():
    return _assets.refresh_snakes(LOGIN, OUT)


def contribution_preview(theme, begin, filename=None):
    return _assets.contribution_preview(theme, begin, OUT, filename=filename)


def closing_message(theme, begin, width, y):
    return _assets.closing_message(theme, begin, width, y, OUT)


def typing_session(c, start):
    return _motion.typing_session(c, start, LOGIN)


def mobile_session(c, start, top=224):
    return _motion.mobile_session(c, start, LOGIN, top=top)


def render(theme, d, sha, today, badges):
    return _desktop.render(theme, d, sha, today, badges, LOGIN, OUT)


def render_mobile(theme, d, sha, today, badges):
    return _mobile.render_mobile(theme, d, sha, today, badges, LOGIN, OUT)


def main():
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    d = fetch(token)
    badges = load_badges()
    OUT.mkdir(exist_ok=True)
    refresh_snakes()
    n_img = sum(1 for row in badges for b in row if b[0] == "img")
    today = dt.date.fromisoformat(d["weeks"][-1][-1][0])
    sha = head_hash()
    for theme in THEMES:
        (OUT / f"terminal-{theme}.svg").write_text(
            render(theme, d, sha, today, badges), encoding="utf-8")
        (OUT / f"terminal-{theme}-mobile.svg").write_text(
            render_mobile(theme, d, sha, today, badges), encoding="utf-8")
    print(f"contributions={d['contributions']} repos={d['repos']} stars={d['stars']} "
          f"badges={n_img}/{sum(len(r) for r in badges)}")


if __name__ == "__main__":
    main()
