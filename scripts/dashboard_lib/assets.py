"""SVG asset embedding: contribution snake, 3D contribution preview, and footer."""

from __future__ import annotations

import random
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

from .config import CONTRIBUTION_THEMES, SVG_NS, THEMES, W, X0


def refresh_snakes(login, out):
    """Refresh the daily snake assets published by the existing snake workflow."""
    for theme, suffix in (("light", ""), ("dark", "-dark")):
        cached = out / f"snake-{theme}.svg"
        url = (f"https://raw.githubusercontent.com/{login}/{login}/output/"
               f"github-contribution-grid-snake{suffix}.svg")
        try:
            req = urllib.request.Request(url, headers={"User-Agent": login})
            with urllib.request.urlopen(req, timeout=20) as response:
                svg = response.read().decode("utf-8")
            # Validate before replacing a working offline copy.
            embed_snake(svg, 0)
            cached.write_text(svg, encoding="utf-8")
        except (OSError, UnicodeError, ET.ParseError, ValueError) as exc:
            if not cached.exists():
                raise
            print(f"snake {theme}: using cached asset ({type(exc).__name__})", file=sys.stderr)


def embed_snake(svg, begin):
    """Inline Platane/snk artwork, namespacing its CSS and aligning playback.

    Nested remote images cannot be relied upon in a README image. Keep the
    original vector animation in this document instead. In particular snk's
    `.cc` cell class must never inherit our command clip's scaleX(0).
    """
    root = ET.fromstring(svg)
    if root.tag != f"{{{SVG_NS}}}svg":
        raise ValueError("Expected an SVG snake asset")
    style = root.find(f"{{{SVG_NS}}}style")
    if style is None or not style.text:
        raise ValueError("Snake asset has no animation stylesheet")
    # The generated artwork only needs vector shapes and CSS, never scripts,
    # external images, event handlers or embedded HTML.
    allowed = {"svg", "desc", "title", "style", "rect", "g", "path", "defs", "clipPath"}
    for node in root.iter():
        if node.tag.removeprefix(f"{{{SVG_NS}}}") not in allowed:
            raise ValueError("Unexpected element in snake asset")
        if any(key.lower().startswith("on") or key.endswith("href") for key in node.attrib):
            raise ValueError("Unexpected external reference in snake asset")

    css = style.text
    classes = {name for node in root.iter() for name in node.get("class", "").split()}
    names = re.findall(r"@keyframes\s+([\w-]+)", css)
    if not names or "s" not in classes:
        raise ValueError("Snake animation is missing")
    for node in root.iter():
        if "class" in node.attrib:
            node.set("class", " ".join(f"snk-{name}" for name in node.get("class").split()))
    selectors = "|".join(re.escape(name) for name in sorted(classes, key=len, reverse=True))
    css = re.sub(r"\.(" + selectors + r")(?![\w-])", lambda m: f".snk-{m[1]}", css)
    css = css.replace(":root", ".snake-art")
    css = re.sub(r"(@keyframes\s+|animation-name\s*:\s*)([\w-]+)",
                 lambda m: m[1] + (f"snk-{m[2]}" if m[2] in names else m[2]), css)
    css += (f".snake-art .snk-c,.snake-art .snk-s,.snake-art .snk-u"
            f"{{animation-delay:{begin:.3f}s;animation-fill-mode:backwards}}")
    style.text = css
    root.set("class", "snake-art")
    root.set("x", str(X0))
    root.set("y", "484")
    root.set("width", str(W - 2 * X0))
    root.set("height", "236")
    root.set("preserveAspectRatio", "xMidYMid meet")
    return (f'<g class="snake-panel" style="animation-delay:{begin:.3f}s">'
            f'{ET.tostring(root, encoding="unicode")}</g>')


def scope_contribution_css(css):
    """Prefix selectors while leaving the upstream SVG animation intact."""
    scoped, cursor = [], 0
    while cursor < len(css):
        opening = css.find("{", cursor)
        if opening < 0:
            scoped.append(css[cursor:])
            break
        header = css[cursor:opening]
        stripped = header.strip()
        if stripped.startswith("@"):
            # Preserve at-rules as a block. Contribution sources use this for
            # keyframes; their inner percentage selectors must stay untouched.
            depth, end = 1, opening + 1
            while end < len(css) and depth:
                if css[end] == "{":
                    depth += 1
                elif css[end] == "}":
                    depth -= 1
                end += 1
            scoped.append(css[cursor:end])
            cursor = end
            continue
        close = css.find("}", opening + 1)
        if close < 0:
            scoped.append(css[cursor:])
            break
        leading = header[:len(header) - len(header.lstrip())]
        selectors = header.strip()
        prefixed = ",".join(f".contrib-art {selector.strip()}"
                            for selector in selectors.split(","))
        scoped.append(f"{leading}{prefixed}{{{css[opening + 1:close + 1]}")
        cursor = close + 1
    return "".join(scoped)


def share_contribution_paints(chart):
    """Animate one solid paint per palette/phase, rather than every cube face.

    A one-stop gradient is a solid color. Sharing it preserves the upstream
    RGB interpolation and negative delays while avoiding hundreds of duplicate
    CSS animations inside the dashboard's SVG image.
    """
    style = chart.find(f"{{{SVG_NS}}}style")
    if style is None or not style.text:
        return
    tracks = re.compile(r"(@keyframes\s+(rb-[\w-]+)\s*\{)"
                        r"((?:[^{}]*\{[^{}]*\}\s*)+)\}")
    names = {match[2] for match in tracks.finditer(style.text)}
    faces = [node for node in chart.iter() if node.get("class") in names]
    if not faces:
        return
    style.text = tracks.sub(
        lambda m: m[1] + re.sub(r"\bfill\s*:", "stop-color:", m[3]) + "}",
        style.text,
    )
    defs = ET.SubElement(chart, f"{{{SVG_NS}}}defs")
    paints = {}
    for face in faces:
        key = (face.get("class"), face.get("style", ""))
        if key not in paints:
            paint_id = f"contrib-paint-{len(paints)}"
            paints[key] = paint_id
            gradient = ET.SubElement(defs, f"{{{SVG_NS}}}linearGradient", id=paint_id)
            ET.SubElement(gradient, f"{{{SVG_NS}}}stop", {
                "offset": "0", "class": key[0], "style": key[1],
            })
        face.set("fill", f"url(#{paints[key]})")
        del face.attrib["class"]
        face.attrib.pop("style", None)


def contribution_preview(theme, begin, out, filename=None):
    """Inline a scoped, single-play chart; nested SVG images can freeze SMIL."""
    filename = filename or random.choice(CONTRIBUTION_THEMES[theme])
    source = out.parent / "profile-3d-contrib" / filename
    chart = ET.fromstring(source.read_bytes())
    for child in list(chart):
        if child.tag == f"{{{SVG_NS}}}rect" and "fill-bg" in child.get("class", "").split():
            chart.remove(child)
    surface = "#0d1117" if theme == "dark" else "#ffffff"
    style = chart.find(f"{{{SVG_NS}}}style")
    # SVG styles share the outer document: scope regular selectors, but keep
    # keyframe names and percentage selectors at the top level. Prefixing an
    # entire stylesheet blindly turns `@keyframes foo { 0% { ... } }` into
    # invalid selectors, which makes every contribution cell fall back to the
    # renderer's default black fill.
    style.text = scope_contribution_css(style.text)
    style.text += f"\n.contrib-art .stroke-bg {{ stroke: {surface}; }}"
    share_contribution_paints(chart)
    chart.set("class", "contrib-art")
    for name, value in dict(x="688", y="0", width="424", height="281.56",
                            preserveAspectRatio="xMidYMid meet").items():
        chart.set(name, value)
    animated_tags = {f"{{{SVG_NS}}}animate", f"{{{SVG_NS}}}animateTransform"}
    for parent in chart.iter():
        for node in list(parent):
            if node.tag not in animated_tags:
                continue
            initial = node.get("values").split(';')[0]
            if node.get("type"):
                initial = f'{node.get("type")}({initial})'
            parent.set(node.get("attributeName"), initial)
            node.set("dur", "3s")
            node.set("begin", f"{begin + .43:.3f}s")
            node.set("repeatCount", "1")
            node.set("fill", "freeze")
    return (f'<g class="contrib-preview" data-contrib-theme="{filename}" '
            f'style="animation-delay:{begin:.3f}s">'
            f'{ET.tostring(chart, encoding="unicode")}</g>')


def closing_message(theme, begin, width, y, out):
    """Keep the reveal, scramble and cursor on the contribution panel's clock."""
    root = ET.parse(out / "typing-footer.svg").getroot()
    start = f"{begin:.3f}s"
    root.set("x", "0")
    root.set("y", str(y))
    root.set("width", str(width))
    root.set("height", f"{width * 56 / 760:.2f}")
    root.set("class", "closing")
    root.set("style", f"--start:{start};animation-delay:{start}")
    for node in root.iter(f"{{{SVG_NS}}}animate"):
        node.set("begin", start)
    # Match the selected README asset even when GitHub overrides the OS theme.
    style = root.find(f".//{{{SVG_NS}}}style")
    style.text = style.text.rstrip() + (
        f'\n.closing .final-message,.closing .cursor{{fill:{THEMES[theme]["fg"]}}}'
    )
    return ET.tostring(root, encoding="unicode")
