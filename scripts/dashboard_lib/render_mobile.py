"""Mobile portrait column (620px wide) terminal dashboard SVG renderer."""

from __future__ import annotations

from .assets import closing_message
from .config import (
    BADGE_FADE,
    BADGE_STAGGER,
    BADGE_START,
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
    MONO,
    MW,
    MX0,
    THEMES,
    TYPE_LEAD,
)
from .motion import badge_reveal_end, esc, mobile_session, render_language_bar


def mobile_badges(badges, start):
    """Every badge, wrapped to the column width; each row is centred.

    The vignettes are drawn at 1.5x so their 11 px labels land near 8 px at
    the phone's real 308 px render. At that size a row only fits three to five
    of them, so the wrap is measured from the fetched widths instead of being
    hard-coded: shields can change a label's width without us noticing.
    """
    limit = MW - 2 * MX0
    wrapped, row, width = [], [], 0.0
    for source_row in badges:
        for badge in source_row:
            w = badge[2] * M_BADGE
            add = w if not row else w + M_BADGE_GAP
            if row and width + add > limit:
                wrapped.append((row, width))
                row, width, add = [], 0.0, w
            row.append((badge, w))
            width += add
    if row:
        wrapped.append((row, width))

    # Avoid stranding a single small badge on the last line.
    if len(wrapped) > 1 and len(wrapped[-1][0]) == 1:
        previous, prev_width = wrapped[-2]
        last, last_width = wrapped[-1]
        while len(previous) > len(last) + 1:
            add = previous[-1][1] + M_BADGE_GAP
            if last_width + add > limit:
                break
            last.insert(0, previous.pop())
            last_width += add
            prev_width -= add
        wrapped[-2:] = [(previous, prev_width), (last, last_width)]

    nodes, index = [], 0
    for r, (items, row_width) in enumerate(wrapped):
        x = (MW - row_width) / 2
        for (kind, payload, bw, bh, color), w in items:
            delay = start + index * BADGE_STAGGER
            index += 1
            h = bh * M_BADGE
            if kind == "img":
                inner = f'<image href="{payload}" width="{w:.0f}" height="{h:.0f}"/>'
            else:
                inner = (f'<rect width="{w:.0f}" height="{h:.0f}" rx="4" fill="#{color}"/>'
                         f'<text x="{w / 2:.0f}" y="{h * .68:.0f}" text-anchor="middle" '
                         f'font-size="16" font-family="{MONO}" fill="#fff">{esc(payload)}</text>')
            nodes.append(f'<g transform="translate({x:.1f},{M_BADGES_TOP + r * M_BADGE_STEP})">'
                         f'<g class="badge" style="animation-delay:{delay:.3f}s">{inner}</g></g>')
            x += w + M_BADGE_GAP
    return nodes, badge_reveal_end(start, index), len(wrapped)


def render_mobile(theme, d, sha, today, badges, login, out):
    c = THEMES[theme]
    badge_svg, t, rows = mobile_badges(badges, BADGE_START)
    shift = (rows - M_BADGES_ROWS) * M_BADGE_STEP
    defs, session, rules, out_time = mobile_session(c, t + 0.10 + TYPE_LEAD, login, 224 + shift)
    y_host, y_rule, y_top = 304 + shift, 320 + shift, 344 + shift
    y_bar, y_legend = 372 + shift, 406 + shift
    y_stat = 490 + shift
    height = MH + shift

    ranked = d["top_starred"] or [("—", {"stars": 0})]
    top = ranked[0]
    head = (
        f'<text class="host" x="{MX0}" y="{y_host}" style="animation-delay:{out_time:.2f}s">'
        f'{login}@github</text>'
        f'<text class="since" x="348" y="{y_host}" style="animation-delay:{out_time + 0.05:.2f}s">'
        f'since {d["since"]}</text>'
        f'<line class="mrule" x1="{MX0}" y1="{y_rule}" x2="{MW - MX0}" y2="{y_rule}" '
        f'stroke="{c["key"]}" stroke-opacity=".35" style="animation-delay:{out_time:.2f}s"/>'
        f'<text class="since" x="{MX0}" y="{y_top}" style="animation-delay:{out_time + 0.08:.2f}s">'
        f'top repo · {esc(top[0].split("/")[-1])} ★{top[1]["stars"]}</text>'
    )

    langs = d["languages"]
    total_lang = sum(v for _, v in langs) or 1
    bar_x, bar_y, bar_w, bar_h = MX0, y_bar, MW - 2 * MX0, 10
    bar_rects, bar_clip = render_language_bar(langs, bar_x, bar_y, bar_w, bar_h, "mbar", out_time)
    defs.append(bar_clip)

    legend, lx, ly = [], bar_x, y_legend
    for i, (name, count) in enumerate(langs):
        text = f"{name} {count / total_lang * 100:.0f}%"
        col = LANG_COLORS[i % len(LANG_COLORS)]
        item = 17 + len(text) * M_LEGEND * .6 + 26
        if lx + item > MW - MX0 and lx > bar_x:
            lx, ly = bar_x, ly + 24
        delay = out_time + 0.30 + i * 0.07
        legend.append(
            f'<circle class="mdot" cx="{lx + 5:.1f}" cy="{ly - 6}" r="4.5" fill="{col}" '
            f'style="animation-delay:{delay:.2f}s"/>'
            f'<text class="lg" x="{lx + 15:.1f}" y="{ly}" '
            f'style="animation-delay:{delay:.2f}s">{esc(name)} '
            f'<tspan fill="{c["muted"]}">{count / total_lang * 100:.0f}%</tspan></text>')
        lx += item

    # Four stats keep a clean 2x2; pull requests stay in the desktop plate.
    stats = [
        (f'{d["contributions"]:,}', "contributions / year"),
        (f'{d["commits"]:,}', "commits"),
        (f'{d["repos"]}', "public repos"),
        (f'{d["stars"]:,}', "stars"),
    ]
    num, lab = [], []
    delay = out_time + 0.42
    for i, (value, label) in enumerate(stats):
        sx = MX0 + (i % 2) * 292
        sy = y_stat + (i // 2) * 80
        delay = out_time + 0.42 + i * 0.08
        num.append(f'<text class="num" x="{sx}" y="{sy}" fill="{c["stat_colors"][i % 5]}" '
                   f'style="animation-delay:{delay:.2f}s">{esc(value)}</text>')
        lab.append(f'<text class="nl" x="{sx}" y="{sy + 22}" '
                   f'style="animation-delay:{delay + 0.05:.2f}s">{esc(label)}</text>')

    rules_css = "\n".join(rules)
    defs_svg = "".join(defs)
    badges_svg = "".join(badge_svg)
    legend_svg = "".join(legend)
    nums_svg = "".join(num)
    labs_svg = "".join(lab)
    closing = closing_message(theme, delay + .05, MW, height - 52, out)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {MW} {height}" width="{MW}" height="{height}" role="img" aria-labelledby="t">
<title id="t">{login} — terminal dashboard (phone)</title>
<style>
text{{font-family:{MONO}}}
.closing{{opacity:0;animation:fade .45s ease-out both}}
.pr{{font-size:{M_CMD}px;fill:{c["muted"]};opacity:0;animation:fade .2s cubic-bezier(.22,1,.36,1) both}}
.pr,.kc{{font-kerning:none;font-variant-ligatures:none}}
.kc{{font-size:{M_CMD}px;fill:{c["fg"]}}}
.cc{{transform:scaleX(0)}}
.typing-caret{{opacity:0}}
.blink{{opacity:0;animation:blink 1.1s steps(1,end) infinite}}
.badge{{animation:badge-in {BADGE_FADE:.3f}s cubic-bezier(.22,1,.36,1) both}}
.host{{font-size:{M_HOST}px;font-weight:700;fill:{c["accent"]};opacity:0;animation:rise .55s cubic-bezier(.16,1,.3,1) both}}
.since{{font-size:{M_META}px;fill:{c["muted"]};opacity:0;animation:fade .5s cubic-bezier(.22,1,.36,1) both}}
.mrule{{opacity:0;animation:fade .5s cubic-bezier(.22,1,.36,1) both}}
.mdot{{opacity:0;animation:fade .4s cubic-bezier(.22,1,.36,1) both}}
.lg{{font-size:{M_LEGEND}px;fill:{c["fg"]};opacity:0;animation:fade .5s cubic-bezier(.22,1,.36,1) both}}
.num{{font-size:{M_NUM}px;font-weight:700;letter-spacing:-.5px;opacity:0;animation:rise .6s cubic-bezier(.16,1,.3,1) both}}
.nl{{font-size:{M_LABEL}px;fill:{c["muted"]};opacity:0;animation:fade .5s cubic-bezier(.22,1,.36,1) both}}
{rules_css}
@keyframes badge-in{{from{{opacity:0;transform:translateY(5px)}}to{{opacity:1;transform:translateY(0)}}}}
@keyframes fade{{to{{opacity:1}}}}
@keyframes rise{{from{{opacity:0;transform:translateY(12px)}}to{{opacity:1;transform:translateY(0)}}}}
@keyframes reveal{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
@keyframes caret-presence{{0%{{opacity:0}}3%{{opacity:1}}99.5%{{opacity:1}}100%{{opacity:0}}}}
@keyframes blink{{0%{{opacity:1}}50%{{opacity:0}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}
.pr,.blink,.host,.since,.lg,.num,.nl,.badge,.mdot,.mrule,.closing{{opacity:1}}
.cc{{transform:none!important}}.typing-caret{{display:none}}}}
</style>
<defs>{defs_svg}</defs>
{badges_svg}
{session}
{head}
<g clip-path="url(#mbar)">{bar_rects}</g>
{legend_svg}
{nums_svg}
{labs_svg}
{closing}
</svg>
"""
