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


def blackhole_frame(index):
    """Project a warped accretion disc and its lensed image around the event horizon."""
    phase = tau * index / 20
    angle = -.22 + .045*sin(phase)
    ca, sa = cos(angle), sin(angle)
    ramp = " .:;+*x%#@$"

    def shade(x, y):
        # A shallow viewing angle compresses the physical disc; lensing bends
        # the apparent far-side image around the circular dark silhouette.
        u, v = ca*x + sa*y, -sa*x + ca*y
        radius = sqrt(u*u + v*v)
        azimuth = atan2(v, u)
        disc_radius = sqrt(u*u + ((v-1)/.28)**2)
        luminance = 0.0
        if radius >= 21.4:
            if v < 0:
                lens_radius = sqrt((u/.98)**2 + ((v+1)/1.12)**2)
                if 22 < lens_radius < 34:
                    rings = .68+.26*cos((lens_radius-22)*1.65 + .16*sin(azimuth*4-phase))
                    taper = max(0, 1-(lens_radius-22)/12)**.7
                    texture = .79+.16*sin(azimuth*9 + lens_radius*.52-phase)
                    luminance = max(luminance, rings*taper*texture)
            # The innermost photon ring provides a sharp, asymmetric edge.
            photon = exp(-((radius-23.1)/1.75)**2)
            luminance = max(luminance, photon*(.86-.20*cos(azimuth+.45)))
        # Front of disc crosses the black silhouette, its far half is occluded.
        if 22 < disc_radius < 47 and (v >= 1 or radius > 23.2):
            drift = .28*sin(3*atan2((v-1)/.25, u)-phase)
            bands = .75 + .24*cos((disc_radius-22)*1.31 + drift)
            taper = max(0, 1-(disc_radius-22)/25)**.82
            texture = .88+.12*cos(11*atan2((v-1)/.25, u)+disc_radius*.40-phase)
            disc = bands*taper*texture*(1.1-.19*u/47)+.06
            if v >= 1:
                disc *= 1.23
            luminance = max(luminance, disc)
        return ramp[min(len(ramp)-1, int(max(0, luminance)*len(ramp)))]

    return ["".join(shade(i-49.5, 2*j-49) for i in range(COLS)) for j in range(ROWS)]


def blackhole():
    return strip(blackhole_frame, 20, 2.8)


def helix_frame(index):
    """Render a turning DNA double helix with three-dimensional depth shading."""
    phase = tau*index/40  # The two identical strands exchange places after half a turn.
    tilt = -.24 + .065*sin(2*phase)
    ca, sa = cos(tilt), sin(tilt)
    half_length, coil_radius = 36.0, 19.2
    depth = [-100.0]*(COLS*ROWS)
    cells = [' ']*len(depth)
    ramp = '.:;=+*x%#@$'

    def position(y, angle, radial=1.0):
        x = radial*coil_radius*cos(angle)
        z = radial*coil_radius*sin(angle)
        return ca*x-sa*y, sa*x+ca*y, z

    def bead(x, y, z, r, brightness=0.0):
        # Rasterize each projected sphere in the square coordinate domain.
        # A per-glyph z-buffer naturally hides the far rail and the rungs.
        cx, cy = x+COLS/2, (y+ROWS)/2
        for j in range(max(0,int(cy-r/2)), min(ROWS,int(cy+r/2)+2)):
            ny = 2*(j+.5-cy)
            d = r*r-ny*ny
            if d <= 0:
                continue
            for i in range(max(0,int(cx-r)), min(COLS,int(cx+r)+2)):
                nx = i+.5-cx
                zz = d-nx*nx
                if zz <= 0:
                    continue
                nz = sqrt(zz)
                k = j*COLS+i
                if z+nz <= depth[k]:
                    continue
                depth[k] = z+nz
                light = max(0, (-.43*nx-.58*ny+.69*nz)/r)
                rim = (1-nz/r)**2
                shade = .28+.59*light+.15*rim+.12*(z/coil_radius)+brightness
                cells[k] = ramp[max(1,min(10,int(10.8*shade)))]

    # The paired bases are thinner than the outside strands, and their small
    # collar in the middle makes the crossbars read as linked molecular pairs.
    for n in range(13):
        y = -half_length + 2*half_length*n/12
        a = phase + tau*1.6*(n/12-.5)
        for k in range(45):
            u = -1+2*k/44
            brightness = -.11 + (.10 if abs(u) < .15 else 0)
            r = 1.5 + .48*exp(-((abs(u)-.14)/.09)**2)
            bead(*position(y,a,u), r, brightness)

    # Two counterposed rails, each shaded as a genuinely rounded surface.
    for strand in (0, tau/2):
        for step in range(310):
            u = step/309
            y = -half_length + 2*half_length*u
            a = phase + strand + tau*1.6*(u-.5)
            r = 3.65 + .18*cos(tau*12*u)
            bead(*position(y,a), r, .055)
    return [''.join(cells[j:j+COLS]) for j in range(0, len(cells), COLS)]


def cube_frame(index):
    """Ray-cast a rotating nested cubic sculpture with open beams and a suspended core."""
    phase = tau * index / 20
    yaw = phase/4 + .48
    pitch = -.46 + .055*sin(phase)
    roll = -.10 + .045*cos(phase)
    cy,sy,cp,sp,cr,sr=cos(yaw),sin(yaw),cos(pitch),sin(pitch),cos(roll),sin(roll)
    size = 15
    scale = 3.55
    ramp = " .:;+*x%#@$"

    def occupied(cell):
        x,y,z=cell
        if min(cell)<0 or max(cell)>=size:
            return False
        # Outer scaffold and a smaller suspended solid cube.
        # The nested construction has genuine open space from every angle.
        outer = sum(v<2 or v>=size-2 for v in cell) >= 2
        core = min(cell)>=5 and max(cell)<=9
        return outer or core

    def to_world(x,y,z):
        x,y=x*cr+y*sr,y*cr-x*sr
        y,z=y*cp+z*sp,z*cp-y*sp
        return (x*cy-z*sy,y,z*cy+x*sy)

    def to_view(x,y,z):
        x,z=x*cy+z*sy,z*cy-x*sy
        y,z=y*cp-z*sp,z*cp+y*sp
        return (x*cr-y*sr,x*sr+y*cr,z)

    direction=to_world(0,0,-1)
    step=tuple(1 if d>0 else -1 for d in direction)
    inv=tuple(1/d if abs(d)>1e-8 else 1e8 for d in direction)
    delta=tuple(abs(v) for v in inv)
    normals=[]
    for axis in range(3):
        normal=[0.,0.,0.]
        normal[axis]=-step[axis]
        nx,ny,nz=to_view(*normal)
        diffuse=max(0.,-.56*nx-.52*ny+.64*nz)
        normals.append(.38+.57*diffuse)

    def ray(x,y):
        origin=tuple(v+size/2 for v in to_world(x/scale,y/scale,14.))
        intervals=[sorted((-origin[k]*inv[k],(size-origin[k])*inv[k])) for k in range(3)]
        axis=max(range(3),key=lambda k:intervals[k][0])
        enter=intervals[axis][0]
        leave=min(v[1] for v in intervals)
        if enter>=leave:
            return " "
        t=enter+1e-5
        pos=[origin[k]+direction[k]*t for k in range(3)]
        cell=[max(0,min(size-1,int(v))) for v in pos]
        border=[((cell[k]+(step[k]>0))-origin[k])*inv[k] for k in range(3)]
        while t < leave and 0<=min(cell) and max(cell)<size:
            if occupied(cell):
                face=normals[axis]
                # Surfaces behind the front envelope have deeper shadows.
                attenuation = .42+.58*exp(-.13*(t-enter))
                if min(cell)>=5 and max(cell)<=9:
                    attenuation = .95
                face *= attenuation
                hit=[origin[k]+direction[k]*t for k in range(3)]
                for other in range(3):
                    if other == axis:
                        continue
                    fraction=hit[other]-cell[other]
                    neighbor=cell.copy()
                    neighbor[other]+= -1 if fraction<.5 else 1
                    distance=min(fraction,1-fraction)
                    if distance < .16 and not occupied(neighbor):
                        # Exposed rims catch a narrow line of light.
                        face=max(face,(.78+.20*normals[axis])*attenuation)
                face+=.018*cos(.74*x+.27*y)
                tone=max(0,min(len(ramp)-1,int(face*len(ramp))))
                return ramp[tone]
            axis=min(range(3),key=lambda k:border[k])
            t=border[axis]
            if t>=leave:
                break
            cell[axis]+=step[axis]
            border[axis]+=delta[axis]
        return " "

    return ["".join(ray(i-49.5,2*j-49) for i in range(COLS)) for j in range(ROWS)]


SCENES = {
    "knot": lambda: strip(knot_frame, FRAMES, 3.6),
    "helix": lambda: strip(helix_frame, 20, 3.2),
    "blackhole": blackhole,
    "cube": lambda: strip(cube_frame, 20, 3.2),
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
    """Keep the glyph texture intact while a single horizontal reveal exposes it."""
    rng = Random(347)
    blocks = []
    for n, letter in enumerate("tingfeng347"):
        shapes, glyphs = [], []
        for j, bits in enumerate(FONT[letter]):
            if not bits:
                continue
            shapes.extend(f"M{i*9} {j*12}h9v12h-9z" for i in range(5) if bits & (16 >> i))
            for sub in range(2):
                line = "".join(rng.choice(("@@", "##", "$$", "%%", "#@")) if bits & (16 >> i)
                               else "  " for i in range(5))
                glyphs.append(f'<tspan x="0" y="{j*12+sub*6+5.6}">{line}</tspan>')
        offset = n*54 + (8 if n >= 8 else 0)
        color = "ink" if n < 8 else "blue"
        blocks.append(f'<g transform="translate({offset} 0)" fill="var(--{color})">'
                      f'<path opacity=".44" d="{"".join(shapes)}"/>'
                      f'<text>{"".join(glyphs)}</text></g>')
    return ('<g class="wordmark" clip-path="url(#wordmark-reveal)" xml:space="preserve" '
            'font-size="8.18" style="font-size-adjust:ch-width .55" font-weight="bold">'
            + "".join(blocks) + '</g>')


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
/* Keep the reels laid out during the dissolve, but skip painting fully
   transparent scenes until their next fade-in. */
.scene{{animation:scene {CYCLE:g}s ease-in-out calc(var(--opening) + var(--offset) - {CYCLE:g}s) infinite}}
@keyframes scene{{
  0%,{100*(SLOT-FADE)/CYCLE:.9f}%,100%{{opacity:1;visibility:visible}}
  {100*SLOT/CYCLE:.9f}%,{100-100*FADE/CYCLE:.9f}%{{opacity:0;visibility:hidden}}
}}
text{{font-family:{MONO};font-variant-ligatures:none;white-space:pre}}
@keyframes reel{{to{{transform:translateY(var(--end))}}}}
.track{{animation:rotate 20s steps(200,end) infinite}}
@keyframes rotate{{to{{transform:rotate(360deg)}}}}
.hero-greeting{{animation:hero-in .22s ease-out both}}
.hero-role{{animation:hero-in .28s cubic-bezier(.22,1,.36,1) .28s both}}
.wordmark-clip{{transform-origin:-2px -3px;animation:scan-in .80s linear .07s both}}
@keyframes hero-in{{from{{opacity:0;transform:translateY(4px)}}to{{opacity:1;transform:translateY(0)}}}}
@keyframes scan-in{{from{{transform:scaleX(0)}}to{{transform:scaleX(1)}}}}
@media(prefers-reduced-motion:reduce){{
 *{{animation:none!important}}.scene:not(#knot){{display:none}}
}}
</style>
<defs>
  <clipPath id="wordmark-reveal" clipPathUnits="userSpaceOnUse">
    <rect class="wordmark-clip" x="-2" y="-3" width="600" height="115"/>
  </clipPath>
  <linearGradient id="wind" gradientUnits="userSpaceOnUse" x1="95" y1="35" x2="345" y2="408">
    <stop stop-color="var(--crest)"/>
    <stop offset=".5" stop-color="var(--blue)"/>
    <stop offset="1" stop-color="var(--violet)"/>
  </linearGradient>
</defs>
  <g transform="translate({31 if mobile else 40} {mark_y})">
    <text class="hero-greeting" y="-33" font-size="26" fill="var(--ink)">Hi there 👋, I'm</text>
    {wordmark()}
    <text class="hero-role" y="157" font-size="25" fill="var(--ink)"><tspan fill="var(--blue)" font-weight="bold">&gt;_ </tspan>Full-stack &amp; AI agent developer</text>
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
