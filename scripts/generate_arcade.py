"""Generate transparent ASCII covers using only the Python standard library."""
from functools import lru_cache
from math import atan2, cos, exp, sin, sqrt, tau
from pathlib import Path
from random import Random

OUT = Path(__file__).resolve().parents[1] / "assets"
# Ink, blue, crest, violet, line
PALETTES = {
    "dark": ("#eff7ff", "#6598ff", "#6fffea", "#ab8aff", "#4666a4"),
    "light": ("#10214e", "#204bef", "#007d92", "#7141d9", "#7796cd"),
}

FRAMES = 36
COLS, ROWS = 100, 50
MONO = "Consolas,'Liberation Mono',monospace"
# Each row is five bits. The last two rows carry the descenders.
FONT = {
    't': [0, 8, 30, 8, 8, 9, 6],
    'i': [4, 0, 12, 4, 4, 4, 14],
    'n': [0, 0, 30, 17, 17, 17, 17],
    'g': [0, 0, 15, 17, 17, 17, 15, 1, 14],
    'f': [6, 9, 28, 8, 8, 8, 8],
    'e': [0, 0, 14, 17, 31, 16, 15],
    '3': [30, 1, 1, 14, 1, 1, 30],
    '4': [2, 6, 10, 18, 31, 2, 2],
    '7': [31, 1, 2, 4, 8, 8, 8],
}


def knot_frame(index):
    """Rasterize a tube along a threefold curve, using a depth buffer per glyph."""
    phase = tau * index / FRAMES
    # One third turn closes the loop. Tilt and tube radius breathe independently.
    tilt = .34 * sin(phase)
    ct, st = cos(tilt), sin(tilt)
    depth = [-100.0] * (ROWS * COLS)
    result = [" "] * len(depth)
    ramp = ".:;=+*x%#@$$"
    ca, sa = cos(phase/3), sin(phase/3)
    for step in range(400):
        t = tau * step / 400
        u, v = 1.21*sin(t) + 2*sin(2*t), 1.21*cos(t) - 2*cos(2*t)
        x, y, z = ca*u - sa*v, sa*u + ca*v, -.98*sin(3*t)
        y, z = y*ct - z*st, y*st + z*ct
        r = .49 + .045*cos(6*t - phase)
        # Sample a swept sphere at the centres of the non-square terminal cells.
        cx, cy = COLS/2 + 12.3*x, ROWS/2 + 6.15*y
        for j in range(max(0, int(cy-5)), min(ROWS, int(cy+6))):
            ny = (j+.5-cy)/6.15
            d = r*r - ny*ny
            if d <= 0:
                continue
            for i in range(max(0, int(cx-10)), min(COLS, int(cx+11))):
                nx = (i+.5-cx)/12.3
                zz = d - nx*nx
                if zz <= 0:
                    continue
                nz = sqrt(zz)
                k = j*COLS+i
                if z+nz <= depth[k]:
                    continue
                depth[k] = z+nz
                diffuse = max(0, (-.46*nx - .65*ny + .61*nz)/r)
                rim = (1-nz/r)**3
                light = .16 + .67*diffuse + .56*rim + .20*depth[k]
                result[k] = ramp[max(0, min(len(ramp)-1, int(light*len(ramp))))]
    return ["".join(result[j:j+COLS]) for j in range(0, len(result), COLS)]


def planet(rings=False):
    """Shade a tilted gas giant; the back half of the ring passes behind it."""
    rows = []
    for j in range(ROWS):
        row = []
        for i in range(COLS):
            x, y = (i-49.5)/26, (j-24.5)/13
            u, v = x*.92-y*.392, x*.392+y*.92
            radius = sqrt(u*u+(v/.24)**2)
            z2 = 1 - x*x - y*y
            char = " "
            if z2 >= 0 and not rings:
                z = sqrt(z2)
                light = max(0, -.6*x-.54*y+.52*z)
                bands = .12*sin(v*27 + z*3) + .06*cos(v*54-u*2)
                shade = .14+.72*light + bands + .25*(1-z)**4
                char = ".:;+x%#@$$"[max(0, min(9, int(shade*10)))]
            if z2 < 0 or v > 0:
                if 1.13 < radius < 1.8:
                    char = " .+x=+##@#x+=  +*."[int((radius-1.13)*26)] if rings else " "
            row.append(char)
        rows.append("".join(row))
    return rows


def crane_frame(index):
    """Rasterize folded triangular paper facets, far wing first."""
    phase = tau*index/16
    lift = sin(phase)
    rows = [[" "]*COLS for _ in range(ROWS)]

    def fold(a, b, c, char):
        def side(p, q, x, y):
            return (x-p[0])*(q[1]-p[1]) - (y-p[1])*(q[0]-p[0])
        for j, row in enumerate(rows):
            y = j*2 - lift*2
            for x in range(COLS):
                edges = side(a, b, x, y), side(b, c, x, y), side(c, a, x, y)
                if min(edges) >= 0 or max(edges) <= 0:
                    row[x] = char

    # Beak faces right. The two tips trace separate ellipses in projection.
    shoulder, hip = (60, 52), (34, 55)
    far = (43 + 9*cos(phase), 23 - 17*lift)
    near = (16 + 7*cos(phase), 47 - 33*lift)
    fold(hip, far, shoulder, "+")
    fold((48, 47), far, shoulder, "%")
    fold((6, 37), (49, 64), (50, 55), "x")
    fold((6, 37), (39, 59), (33, 55), "#")
    fold(hip, (50, 65), (69, 49), "$")
    fold(hip, (50, 45), (69, 49), "%")
    fold((55, 60), (78, 24), (69, 49), "@")
    fold((65, 52), (78, 24), (82, 27), "+")
    fold((78, 24), (94, 38), (76, 32), "#")
    fold((38, 57), near, (60, 54), "@")
    fold((38, 57), near, (46, 56), "x")
    fold((46, 56), near, (51, 56), "+")
    return ["".join(row) for row in rows]


def glyph_rows(lines):
    spans = []
    for row, line in enumerate(lines):
        if line.strip():
            x = (len(line)-len(line.lstrip()))*4.4
            # ch-width fixes the monospace advance once, avoiding a separate
            # textLength layout pass for every row of every animation frame.
            spans.append(f'<tspan x="{x:g}" y="{row*8.8+7:g}">{line.strip()}</tspan>')
    return "".join(spans)


@lru_cache
def strip(draw, count, period):
    # Each reel has one stepped transform. The viewport clips all but one frame.
    frames = [f'<text transform="translate(0 {440*i})">{glyph_rows(draw(i))}</text>'
              for i in range(count)]
    return ('<svg width="440" height="440" overflow="hidden">'
            f'<g style="animation:reel {period}s steps({count},end) infinite;--end:-{count*440}px">'
            + "\n".join(frames) + '</g></svg>')


def field(sample, motion=""):
    """Sample a shape on a square coordinate plane, with two columns per row."""
    lines = ["".join(sample(x-49.5, y*2-49) for x in range(COLS)) for y in range(ROWS)]
    return f'<text class="{motion}">{glyph_rows(lines)}</text>'


def jellyfish():
    def bell(x, y):
        dy = y+11
        r = (x/30)**2 + (dy/28)**2
        if abs(x) > 30 or r > 1 or dy > 3+2*sin(.54*x):
            return " "
        if dy > -1+2*sin(.54*x):
            return "@"
        if r > .86 or abs(sin(x*.21/(1.09+dy/54))) < .2:
            return "#"
        return " .:+x%@"[int(2+2*(1-r)+1.6*cos(.32*x+dy*.12))]

    def tendrils(x, y):
        for n in range(-4, 5):
            t = y+10
            if 0 < t < 51-4*abs(n)-6*(n%2):
                delta = abs(x-n*5.7-3*sin(.17*t+n)-.08*t)
                if delta < 2.1-t*.029:
                    return ["+", "@", "%"][n%3] if delta < 1 else ":"
        return " "

    return field(tendrils, "drift") + field(bell, "pulse")


def butterfly():
    def wing(x, y):
        x = abs(x)
        if x < 2 and -12 <= y < 17:
            return "@"
        if y < -10 and y > -24 and abs(x+.65*(y+11)) < 1.1:
            return "+"
        a, b = x-22, y+14
        upper = ((a-.66*b)/24)**2 + ((b+.66*a)/13)**2
        lower = ((x-17)/13)**2 + ((y-15)/17)**2
        r = min(upper, lower)
        if r > 1 or x < 2.5:
            return " "
        spot = min(((x-31)/5)**2+((y+21)/4)**2, ((x-19)/6)**2+((y-19)/6)**2)
        if spot < 1:
            return "@" if spot < .34 else " "
        if r > .76:
            return "@" if sin(x+y) > -.65 else "+"
        if abs(sin(atan2(y, x)*14 + .05*x)) < .24:
            return " "
        return "#%*+"[int((x+y)/6)%4]

    return field(wing, "flutter")


def koi():
    def fish(x, y):
        # Follow a circular centreline from the round nose to a forked tail.
        t = (atan2(y, x)+1.42) % tau
        radius = sqrt(x*x+y*y)
        v = radius - 25 - 3*sin(3*t)
        if t > 2.04:
            u = (t-2.04)/.78
            if u < 1 and abs(v) < 1+11*u and abs(v) > 17*(u-.5):
                return "%" if abs(v) < 7 else "+"
            return " "
        if .43 < t < 1.04 and abs(v) < 10+7*sin((t-.43)*5) and abs(v) > 9:
            return "+" if t < .94 else ":"
        width = 11*min(1, sqrt(t*4.4)) * (1-.88*(t/2.04)**1.65)
        if abs(v) > width:
            return " "
        if abs(t-.22) < .074 and 3 < abs(v) < 8:
            return " "
        if abs(v) > width-1.4:
            return "*"
        if sin(t*11+.44*v)+cos(.52*v) > .71:
            return ":"
        return "@%#"[round(t*28+v*.4)%3]

    body = field(fish)
    return (f'<g class="swim">{body}<g transform="rotate(180 220 220)" '
            f'>{body}</g></g>')


def galaxy():
    rng = Random(347)

    def spiral(x, y):
        r = sqrt(x*x+y*y)
        if r > 45:
            return " "
        theta = atan2(y, x)
        arms = (.5+.5*cos(3*theta-r*.32))**3
        core = 1.5*exp(-r*r/98)
        density = core + arms*(1-r/49)**.63
        if rng.random() < .045:
            return rng.choice(".*+:")
        brightness = density*(.65+rng.random()*.65)
        return "  .:;+*x%@#"[min(10, int(12*brightness))]

    return field(spiral, "spiral")


def sailboat():
    def boat(x, y):
        if 18 <= y < 28 and abs(x) < 33-(y-18)*1.5:
            if y == 21 and abs(x) < 22 and int(x+25)%7 < 3:
                return " "
            return "@" if y < 24 else "%"
        if abs(x+3) < 1 and -39 < y < 20:
            return "@"
        if -39 <= y < -32 and 0 < x+2 < 15-abs(y+36)*4:
            return "#"
        if -31 <= y < 15:
            u = (y+31)/46
            if -6-27*u < x < -6:
                return "+" if x < -4-25*u else "#"
            if 0 < x < 30*u+6*sin(u*3.14):
                return "@" if x < 20*u else "%"
        return " "

    def sea(x, y):
        if 28 < y < 42 and abs(x) < 36-(y-28)*1.54:
            return "~" if sin(.31*x+1.35*y) > -.35 else " "
        if -22 < y < -9 and x > 18 and abs(y+15+abs(x-28)*.56) < 1.1:
            return "+"
        return " "

    return field(boat, "sail") + field(sea, "tide")


def saturn():
    return f"""<g class="tilt"><text>{glyph_rows(planet())}</text>
      <text>{glyph_rows(planet(True))}</text></g>
      <g transform="translate(220 220)">
        <g class="moon"><text x="-17" y="-175" font-size="18" fill="var(--crest)">(@)</text>
        <path d="M-94 -153A180 180 0 0 1 -24 -178" fill="none" stroke="var(--blue)" stroke-dasharray="2 5"/></g>
      </g>"""


SCENES = {
    "knot": lambda: strip(knot_frame, FRAMES, 3.6),
    "butterfly": butterfly,
    "planet": saturn,
    "koi": koi,
    "crane": lambda: strip(crane_frame, 16, 1.6),
    "jellyfish": jellyfish,
    "galaxy": galaxy,
    "sailboat": sailboat,
}
SLOT, FADE = 7.2, 1.2
CYCLE = SLOT * len(SCENES)


@lru_cache
def sculptures():
    groups = []
    for i, (name, draw) in enumerate(SCENES.items()):
        groups.append(f'<g id="{name}" class="scene" fill="url(#wind)" '
                      f'style="--offset:{i*SLOT:g}s">{draw()}</g>')
    return ('<g font-size="8" style="font-size-adjust:ch-width .55" '
            'font-weight="bold" xml:space="preserve">' + "\n".join(groups) + '</g>')


def wordmark():
    """Resolve the handle once, leaving it legible throughout the loop."""
    rng = Random(347)
    blocks = []
    for n, letter in enumerate("tingfeng347"):
        rows = FONT[letter]
        glyphs, noise, shapes = [], [], []
        for j, row in enumerate(rows):
            for i in range(5):
                x, y = i*9, j*12
                if row & (16 >> i):
                    shapes.append(f"M{x} {y}h9v12h-9z")
            for sub in range(2):
                line = "".join(rng.choice(("@@", "##", "$$", "%%", "#@")) if row & (16 >> i)
                               else "  " for i in range(5))
                if line.strip():
                    glyphs.append(f'<tspan x="0" y="{j*12+sub*6+5.6}">{line}</tspan>')
                dust = "".join(rng.choice("    /.-+010*") for _ in range(10))
                noise.append(f'<tspan x="0" y="{j*12+sub*6+5.6}">{dust}</tspan>')
        offset = n*54 + (8 if n >= 8 else 0)
        delay = n*.055
        color = "ink" if n < 8 else "blue"
        blocks.append(f'<g transform="translate({offset} 0)" style="--delay:{delay:.3f}s">'
                      f'<text class="dust" fill="var(--line)">{"".join(noise)}</text>'
                      f'<g class="letter" fill="var(--{color})">'
                      f'<path opacity=".44" d="{"".join(shapes)}"/>'
                      f'<text>{"".join(glyphs)}</text></g></g>')
    return '<g xml:space="preserve" font-size="8.18" style="font-size-adjust:ch-width .55" font-weight="bold">' + "".join(blocks) + '</g>'


def orbit():
    ticks = []
    for i in range(60):
        length = 9 if i % 10 == 0 else 4 if i % 5 == 0 else 2
        ticks.append(f'<path transform="rotate({i*6})" d="M0 -215v{length}"/>')
    return f"""<g transform="translate(220 220)" fill="none" stroke="var(--line)">
      <g opacity=".52">{''.join(ticks)}
        <circle r="202" stroke-dasharray="1 6"/>
        <path d="M-230 0h40m380 0h40M0 -230v40m0 380v40"/>
      </g>
      <g class="track">
        <circle r="215" stroke="var(--blue)" stroke-dasharray="90 585.44"/>
        <circle cx="215" r="4" fill="var(--crest)" stroke="none"/>
        <circle cx="-215" r="4" fill="var(--violet)" stroke="none"/>
      </g>
    </g>"""


def render(theme, mobile=False):
    width, height = (676, 638) if mobile else (1160, 282)
    colors = ";".join(f"--{key}:{value}" for key, value in zip(
        "ink blue crest violet line".split(), PALETTES[theme]))
    pos = "translate(151 260) scale(.85)" if mobile else "translate(768 9) scale(.60)"
    mark_y = 77 if mobile else 102
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}"
        viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">
<title id="title">tingfeng347 — Full-stack &amp; AI agent developer. Animated ASCII art: {", ".join(SCENES)}.</title>
<style>
svg{{{colors};--opening:0s}}
@supports (animation-delay:random(0s,1s)){{
 svg{{--opening:random(--art, -{CYCLE-SLOT:g}s, 0s, {SLOT:g}s)}}
}}
/* Each 7.2 s slot ends with a 1.2 s dissolve. Keep both reels laid out
   through the handoff so the first frame never triggers a layout rebuild. */
.scene{{animation:scene {CYCLE:g}s ease-in-out calc(var(--opening) + var(--offset) - {CYCLE:g}s) infinite}}
@keyframes scene{{
  0%,{100*(SLOT-FADE)/CYCLE:.9f}%,100%{{opacity:1}}
  {100*SLOT/CYCLE:.9f}%,{100-100*FADE/CYCLE:.9f}%{{opacity:0}}
}}
.flutter,.swim,.spiral,.pulse,.sail,.drift{{transform-origin:220px 220px}}
.flutter{{animation:flap .92s steps(15) infinite alternate}}
@keyframes flap{{from{{transform:scaleX(.62) translateY(11px)}}to{{transform:scaleX(1.05) translateY(-13px)}}}}
.swim{{animation:rotate 12s steps(144) infinite reverse}}
.spiral{{animation:rotate 16s steps(192) infinite}}
.pulse{{animation:pulse 1.8s steps(24) infinite alternate}}
@keyframes pulse{{from{{transform:scale(1.08,.93)}}to{{transform:scale(.86,1.1) translateY(-7px)}}}}
.drift{{animation:drift 1.8s steps(24) infinite alternate}}
@keyframes drift{{from{{transform:skewX(-6deg)}}to{{transform:skewX(6deg) scale(.9,.94)}}}}
.sail{{animation:sail 2.4s steps(32) infinite alternate}}
@keyframes sail{{from{{transform:rotate(-5deg) translateY(5px)}}to{{transform:rotate(6deg) translateY(-6px)}}}}
.tide{{animation:tide 2.4s steps(32) infinite alternate}}
@keyframes tide{{from{{transform:translateX(-12px)}}to{{transform:translateX(12px)}}}}
.tilt{{transform-origin:220px 220px;animation:tilt 3.6s steps(36) infinite alternate}}
@keyframes tilt{{from{{transform:rotate(-12deg)}}to{{transform:rotate(12deg)}}}}
.moon{{animation:rotate 7.2s steps(72) infinite}}
text{{font-family:{MONO};font-variant-ligatures:none;white-space:pre}}
@keyframes reel{{to{{transform:translateY(var(--end))}}}}
.track{{animation:rotate 20s steps(200,end) infinite}}
@keyframes rotate{{to{{transform:rotate(360deg)}}}}
.letter{{animation:decode 1.65s var(--delay) both}}
.dust{{animation:noise 1.65s var(--delay) both}}
@keyframes decode{{0%,1%{{opacity:.5;transform:translateY(6px)}}18%,100%{{opacity:1;transform:none}}}}
@keyframes noise{{0%,20%,100%{{opacity:0}}8%{{opacity:.85}}}}
@media(prefers-reduced-motion:reduce){{
 *{{animation:none!important}}.dust,.scene:not(#knot){{display:none}}
}}
</style>
<defs>
  <linearGradient id="wind" gradientUnits="userSpaceOnUse" x1="95" y1="35" x2="345" y2="408">
    <stop stop-color="var(--crest)"/>
    <stop offset=".5" stop-color="var(--blue)"/>
    <stop offset="1" stop-color="var(--violet)"/>
  </linearGradient>
</defs>
  <g transform="translate({31 if mobile else 40} {mark_y})">
    <text y="-33" font-size="26" fill="var(--ink)">Hi there 👋, I'm</text>
    {wordmark()}
    <text y="157" font-size="25" fill="var(--ink)"><tspan fill="var(--blue)" font-weight="bold">&gt;_ </tspan>Full-stack &amp; AI agent developer</text>
  </g>
  <g transform="{pos}">{orbit()}
    {sculptures()}</g>
</svg>
"""


if __name__ == "__main__":
    for theme in PALETTES:
        for mobile in (False, True):
            name = f"arcade-{theme}{'-mobile' if mobile else ''}.svg"
            (OUT / name).write_text(render(theme, mobile), encoding="utf-8", newline="\n")
