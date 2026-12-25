"""Shared layout, theme, motion, and badge configuration for the dashboard."""

from __future__ import annotations

from pathlib import Path
import xml.etree.ElementTree as ET

DEFAULT_LOGIN = "tingfeng347"
DEFAULT_OUT = Path(__file__).resolve().parents[2] / "assets"

W, H = 1160, 800
X0 = 40
ADV = 9.6  # monospace cell at 16px
PLAYBACK_SPEED = 2.0  # double all typing and handover speeds together
TYPE_BASE = 0.045 / PLAYBACK_SPEED  # steady pace between keystrokes
TYPE_JITTER = 0.008 / PLAYBACK_SPEED  # small human variation
WORD_BEAT = 0.04 / PLAYBACK_SPEED  # a breath after every space
TYPE_LEAD = 0.16 / PLAYBACK_SPEED  # caret lead-in before the first keystroke
TYPE_TAIL = 0.30 / PLAYBACK_SPEED  # beat between commands
TYPE_HOLD = 0.08  # paint the last glyph before an embedded SVG's animation ends
BADGE_START = 0.38
BADGE_STAGGER = 0.055
BADGE_FADE = 0.22
CONTRIB_START = BADGE_START + 0.18
SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)
MONO = "ui-monospace,'SFMono-Regular','JetBrains Mono',Menlo,Consolas,'DejaVu Sans Mono',monospace"

THEMES = {
    "dark": dict(
        fg="#e6edf3", muted="#8b949e",
        accent="#72caff", accent2="#58a6ff", warn="#d29922", key="#39c5cf",
        stat_colors=["#3fb950", "#58a6ff", "#a371f7", "#f0883e", "#d29922"],
        heat=["#21262d", "#0e4429", "#006d32", "#26a641", "#39d353"],
    ),
    "light": dict(
        fg="#1f2328", muted="#656d76",
        accent="#204bef", accent2="#0969da", warn="#9a6700", key="#1b7c83",
        stat_colors=["#1a7f37", "#0969da", "#8250df", "#bc4c00", "#9a6700"],
        heat=["#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"],
    ),
}

LANG_COLORS = ["#3b82f6", "#f97316", "#22c55e", "#eab308", "#a855f7", "#ec4899"]

# tech-stack badges: (url_label, hex, logo, logoColor)
BADGE_ROWS = [
    [("Python", "3776AB", "python", "white"), ("Java", "F89820", "openjdk", "white"),
     ("Go", "00ADD8", "go", "white"), ("Rust", "000000", "rust", "white"),
     ("TypeScript", "3178C6", "typescript", "white"), ("Node.js", "339933", "nodedotjs", "white")],
    [("FastAPI", "009688", "fastapi", "white"), ("Vue.js", "4FC08D", "vuedotjs", "white"),
     ("React", "61DAFB", "react", "black"), ("LangGraph", "2C3E50", "langchain", "white"),
     ("LlamaIndex", "6A0DAD", "openai", "white"), ("PyTorch", "EE4C2C", "pytorch", "white")],
    [("vLLM", "000000", "nvidia", "white"), ("Git", "F05032", "git", "white"),
     ("Neo4j", "4581C3", "neo4j", "white"), ("MySQL", "4479A1", "mysql", "white"),
     ("Docker", "2496ED", "docker", "white"), ("Linux", "FCC624", "linux", "black"),
     ("VS_Code", "007ACC", "visualstudiocode", "white"), ("Agent", "6C5CE7", "robotframework", "white")],
]

COMMANDS = [
    "vim agent.py",
    "python3 -m pytest -q",
    'git commit -am "feat: profile"',
    "neofetch",
]

CONTRIBUTION_THEMES = {
    "dark": ("profile-night-green.svg", "profile-night-rainbow.svg", "profile-night-view.svg"),
    # Gitblock's tiled textures stall Chromium when the terminal repaints on Windows.
    "light": ("profile-green-animate.svg", "profile-season-animate.svg",
              "profile-south-season-animate.svg"),
}

# Mobile portrait plate configuration (620 units wide, served below 640px).
MW, MH = 620, 662  # MH is the four-row badge baseline; extra rows shift it
MX0 = 28
M_CMD = 24
M_HOST, M_META, M_LEGEND = 26, 19, 18
M_NUM, M_LABEL = 36, 19
M_BADGE = 1.5  # badge vignettes grow so their 11 px labels survive the shrink
M_BADGE_GAP = 14
M_BADGE_STEP = 46
M_BADGES_TOP = 4
M_BADGES_ROWS = 4  # rows the baseline layout was measured for

MOBILE_COMMANDS = ["vim agent.py", "neofetch"]
