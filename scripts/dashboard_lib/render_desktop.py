"""Desktop 1160x800 terminal dashboard SVG renderer."""

from __future__ import annotations

from .assets import closing_message, contribution_preview, embed_snake
from .config import (
    BADGE_FADE,
    BADGE_STAGGER,
    BADGE_START,
    CONTRIB_START,
    H,
    LANG_COLORS,
    MONO,
    THEMES,
    TYPE_LEAD,
    W,
    X0,
)
from .motion import badge_reveal_end, esc, render_language_bar, typing_session


def render(theme, d, sha, today, badges, login, out):
    c = THEMES[theme]
    defs = []

    # Reveal every complete badge at its resting left-aligned position. The
    # 3D preview opens beside the stack while the remaining badges arrive.
    badge_svg = []
    badge_idx = 0
    for r, row in enumerate(badges):
        x = X0
        for kind, payload, bw, bh, color in row:
            delay = BADGE_START + badge_idx * BADGE_STAGGER
            badge_idx += 1
            if kind == "img":
                inner = f'<image href="{payload}" width="{bw:.0f}" height="{bh:.0f}"/>'
            else:
                inner = (f'<rect width="{bw:.0f}" height="{bh:.0f}" rx="3" fill="#{color}"/>'
                         f'<text x="{bw / 2:.0f}" y="13.5" text-anchor="middle" font-size="11" '
                         f'font-family="{MONO}" fill="#fff">{esc(payload)}</text>')
            badge_svg.append(f'<g transform="translate({x:.1f},{2 + r * 30})">'
                             f'<g class="badge" style="animation-delay:{delay:.3f}s">{inner}</g></g>')
            x += bw + 8
    preview = contribution_preview(theme, CONTRIB_START, out)

    # The first prompt enters once the last badge has finished its short fade.
    command_start = badge_reveal_end(BADGE_START, badge_idx) + 0.10 + TYPE_LEAD
    command_clips, session, caret_rules, out_time = typing_session(c, command_start, login)
    defs.extend(command_clips)

    # 4) neofetch header
    ranked = d["top_starred"] or [("—", {"stars": 0})]
    top = ranked[0]
    head = (
        f'<text class="host" x="{X0}" y="304" style="animation-delay:{out_time:.2f}s">{login}@github</text>'
        f'<text class="since" x="{X0 + 244}" y="304" style="animation-delay:{out_time + 0.05:.2f}s">since {d["since"]}</text>'
        f'<text class="since" x="{W - X0}" y="304" text-anchor="end" '
        f'style="animation-delay:{out_time + 0.05:.2f}s">top repo · {esc(top[0].split("/")[-1])} ★{top[1]["stars"]}</text>'
        f'<line class="drule" x1="{X0}" y1="318" x2="{W - X0}" y2="318" stroke="{c["key"]}" stroke-opacity=".35" '
        f'style="animation-delay:{out_time:.2f}s"/>'
    )

    # 5) Align the language legend with the five numbers below it.
    langs = d["languages"]
    total_lang = sum(v for _, v in langs) or 1
    bar_x, bar_y, bar_w, bar_h = X0, 346, W - 2 * X0, 12
    bar_rects, bar_clip = render_language_bar(langs, bar_x, bar_y, bar_w, bar_h, "bar", out_time)
    defs.append(bar_clip)
    legend = []
    for i, (name, count) in enumerate(langs):
        lx = bar_x + i * bar_w / max(len(langs), 1)
        col = LANG_COLORS[i % len(LANG_COLORS)]
        delay = out_time + 0.35 + i * 0.09
        legend.append(
            f'<circle class="ddot" cx="{lx + 5:.1f}" cy="{bar_y + 44}" r="4.5" fill="{col}" '
            f'style="animation-delay:{delay:.2f}s"/>'
            f'<text class="lg" x="{lx + 15:.1f}" y="{bar_y + 48}" '
            f'style="animation-delay:{delay:.2f}s">{esc(name)} '
            f'<tspan fill="{c["muted"]}">{count / total_lang * 100:.0f}%</tspan></text>'
        )
    langs_svg = f'<g clip-path="url(#bar)">{bar_rects}</g>' + "".join(legend)

    # 6) five headline numbers, each its own colour
    stats = [
        (f'{d["contributions"]:,}', "contributions / year"),
        (f'{d["commits"]:,}', "commits"),
        (f'{d["repos"]}', "public repos"),
        (f'{d["prs"]}', "pull requests"),
        (f'{d["stars"]:,}', "stars"),
    ]
    num, lab = [], []
    for i, (value, label) in enumerate(stats):
        sx = X0 + i * (W - 2 * X0) / 5
        delay = out_time + 0.42 + i * 0.08
        num.append(f'<text class="num" x="{sx}" y="444" fill="{c["stat_colors"][i % 5]}" '
                   f'style="animation-delay:{delay:.2f}s">{esc(value)}</text>')
        lab.append(f'<text class="nl" x="{sx}" y="468" style="animation-delay:{delay + 0.05:.2f}s">{esc(label)}</text>')

    # 7) Inline the existing snake animation; start it with the terminal output.
    grid_start = out_time + .5
    snake = embed_snake((out / f"snake-{theme}.svg").read_text(encoding="utf-8"), grid_start)
    closing = closing_message(theme, grid_start, W, 714, out)

    caret_css = "\n".join(caret_rules)
    defs_svg = "".join(defs)
    badges_svg = "".join(badge_svg)
    nums_svg = "".join(num)
    labs_svg = "".join(lab)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-labelledby="t">
<title id="t">{login} — terminal dashboard</title>
<style>
text{{font-family:{MONO}}}
.snake-panel,.closing{{opacity:0;animation:fade .45s ease-out both}}
.contrib-preview{{opacity:1;animation:contrib-enter .43s cubic-bezier(.22,1,.36,1) both}}
.badge{{animation:badge-in {BADGE_FADE:.3f}s cubic-bezier(.22,1,.36,1) both}}
.pr{{font-size:16px;fill:{c["muted"]};opacity:0;animation:fade .2s cubic-bezier(.22,1,.36,1) both}}
.pr,.kc{{font-kerning:none;font-variant-ligatures:none}}
.kc{{font-size:16px;fill:{c["fg"]}}}
.cc{{transform:scaleX(0)}}
.typing-caret{{opacity:0}}
.blink{{opacity:0;animation:blink 1.1s steps(1,end) infinite}}
.host{{font-size:20px;font-weight:700;fill:{c["accent"]};opacity:0;animation:rise .55s cubic-bezier(.16,1,.3,1) both}}
.since{{font-size:14px;fill:{c["muted"]};opacity:0;animation:fade .5s cubic-bezier(.22,1,.36,1) both}}
.drule,.ddot{{opacity:0;animation:fade .4s ease-out both}}
.lg{{font-size:15px;fill:{c["fg"]};opacity:0;animation:fade .5s cubic-bezier(.22,1,.36,1) both}}
.num{{font-size:30px;font-weight:700;letter-spacing:-.5px;opacity:0;animation:rise .6s cubic-bezier(.16,1,.3,1) both}}
.nl{{font-size:14px;fill:{c["muted"]};opacity:0;animation:fade .5s cubic-bezier(.22,1,.36,1) both}}
{caret_css}
@keyframes badge-in{{from{{opacity:0;transform:translateY(5px)}}to{{opacity:1;transform:translateY(0)}}}}
@keyframes contrib-enter{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:translateY(0)}}}}
@keyframes fade{{to{{opacity:1}}}}
@keyframes rise{{from{{opacity:0;transform:translateY(12px)}}to{{opacity:1;transform:translateY(0)}}}}
@keyframes reveal{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
@keyframes caret-presence{{0%{{opacity:0}}3%{{opacity:1}}99.5%{{opacity:1}}100%{{opacity:0}}}}
@keyframes blink{{0%{{opacity:1}}50%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}
.pr,.blink,.host,.since,.drule,.ddot,.lg,.num,.nl,.badge,.snake-panel,.closing{{opacity:1}}
.cc{{transform:none!important}}.typing-caret{{display:none}}
.snake-art .snk-s,.snake-art .snk-u{{display:none}}
}}
</style>
<defs>{defs_svg}</defs>
<g class="intro-layout">
{badges_svg}
</g>
{preview}
{session}
{head}
{langs_svg}
{nums_svg}
{labs_svg}
{snake}
{closing}
</svg>
"""
