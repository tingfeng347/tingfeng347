#!/usr/bin/env python3
"""Audit generated SVG assets for size breakdown, animation cost, and hygiene.

Stdlib-only and Python 3.11+ compatible.
Usage:
    python scripts/audit_svg.py
    python scripts/audit_svg.py --json
    python scripts/audit_svg.py assets/terminal-dark.svg assets/terminal-light.svg
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ASSETS_DIR = ROOT / "assets"
DEFAULT_ASSETS = [
    "terminal-dark.svg",
    "terminal-light.svg",
    "terminal-dark-mobile.svg",
    "terminal-light-mobile.svg",
    "arcade-dark.svg",
    "arcade-light.svg",
    "snake-dark.svg",
    "snake-light.svg",
]

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_HREF = "{http://www.w3.org/1999/xlink}href"
BASE64_IMAGE_RE = re.compile(r"data:image/svg\+xml;base64,[A-Za-z0-9+/=]+")
KEYFRAMES_RE = re.compile(r"@keyframes\s+[\w-]+")
REDUCED_MOTION_RE = re.compile(r"@media\s*\(\s*prefers-reduced-motion\s*:\s*reduce\s*\)")
INLINE_OPACITY_ZERO_RE = re.compile(r"(?:^|;)\s*opacity\s*:\s*0(?:\s*;|$)")


def _local_tag(tag: str) -> str:
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def _section_key(child: ET.Element) -> str:
    tag = _local_tag(child.tag)
    cls = (child.get("class") or "").strip()
    if tag == "style":
        return "style"
    if tag == "defs":
        return "defs"
    if cls in {"intro-layout", "contrib-preview", "snake-panel", "closing"}:
        return cls
    if cls == "badge" or any(_local_tag(sub.tag) == "g" and sub.get("class") == "badge" for sub in child):
        return "badges"
    return tag


def audit_file(path: Path) -> dict:
    raw_bytes = path.read_bytes()
    raw_text = raw_bytes.decode("utf-8")
    root = ET.fromstring(raw_bytes)
    name = path.name
    is_terminal = name.startswith("terminal-")
    is_desktop_terminal = is_terminal and not name.endswith("-mobile.svg")

    sections: dict[str, int] = {}
    for child in root:
        key = _section_key(child)
        size = len(ET.tostring(child, encoding="utf-8"))
        sections[key] = sections.get(key, 0) + size

    counts = {
        "rect": 0,
        "animate": 0,
        "animateTransform": 0,
        "image": 0,
        "keyframes": 0,
    }
    errors: list[str] = []
    warnings: list[str] = []
    unshared_rainbow_rects = 0
    external_image_refs: list[str] = []
    inline_opacity_zero = 0
    contrib_themes: list[str] = []

    for node in root.iter():
        tag = _local_tag(node.tag)
        if tag in counts:
            counts[tag] += 1
        if tag == "style" and node.text:
            counts["keyframes"] += len(KEYFRAMES_RE.findall(node.text))
        if tag == "rect" and is_terminal:
            cls = node.get("class") or ""
            if cls.startswith("rb-"):
                unshared_rainbow_rects += 1
        if tag == "image":
            for attr in ("href", XLINK_HREF):
                href = node.get(attr)
                if href and href.startswith(("http://", "https://")):
                    external_image_refs.append(href)
        contrib_theme = node.get("data-contrib-theme")
        if contrib_theme:
            contrib_themes.append(contrib_theme)
        style_attr = node.get("style") or ""
        if style_attr and INLINE_OPACITY_ZERO_RE.search(style_attr):
            inline_opacity_zero += 1

    badge_matches = BASE64_IMAGE_RE.findall(raw_text)
    badge_payload_bytes = sum(len(match) for match in badge_matches)
    has_reduced_motion = bool(REDUCED_MOTION_RE.search(raw_text))

    if unshared_rainbow_rects:
        errors.append(
            f"{unshared_rainbow_rects} unshared rb-* animated <rect> face(s) found"
        )
    if "profile-gitblock.svg" in contrib_themes:
        errors.append("profile-gitblock.svg is embedded in data-contrib-theme")
    if external_image_refs:
        errors.append(
            f"{len(external_image_refs)} external <image href> reference(s) found"
        )

    if is_terminal and not has_reduced_motion:
        warnings.append("Missing @media (prefers-reduced-motion:reduce) rule")
    if is_desktop_terminal and inline_opacity_zero:
        warnings.append(
            f"{inline_opacity_zero} element(s) use inline opacity:0 "
            "(will clear on next CI dashboard refresh)"
        )

    top_sections = dict(
        sorted(sections.items(), key=lambda item: (-item[1], item[0]))[:6]
    )

    return {
        "file": str(path),
        "name": name,
        "bytes": len(raw_bytes),
        "kb": round(len(raw_bytes) / 1024, 1),
        "sections": top_sections,
        "elements": counts,
        "badge_images": len(badge_matches),
        "badge_payload_bytes": badge_payload_bytes,
        "has_reduced_motion": has_reduced_motion,
        "inline_opacity_zero": inline_opacity_zero,
        "contrib_themes": contrib_themes,
        "errors": errors,
        "warnings": warnings,
    }


def audit_assets(paths: list[Path] | None = None) -> dict:
    targets = paths if paths else [ASSETS_DIR / name for name in DEFAULT_ASSETS]
    results = []
    error_count = 0
    warning_count = 0
    for path in targets:
        if not path.is_file():
            results.append({
                "file": str(path),
                "name": path.name,
                "errors": [f"Missing file: {path}"],
                "warnings": [],
            })
            error_count += 1
            continue
        item = audit_file(path)
        error_count += len(item["errors"])
        warning_count += len(item["warnings"])
        results.append(item)
    return {
        "assets": results,
        "error_count": error_count,
        "warning_count": warning_count,
        "ok": error_count == 0,
    }


def _format_sections(sections: dict[str, int]) -> str:
    return ", ".join(f"{k}={v / 1024:.1f}KB" for k, v in sections.items())


def print_report(report: dict) -> None:
    print("SVG Asset Audit")
    print("=" * 72)
    for item in report["assets"]:
        if "bytes" not in item:
            print(f"[FAIL] {item['name']}: {'; '.join(item['errors'])}")
            continue
        el = item["elements"]
        status = "FAIL" if item["errors"] else ("WARN" if item["warnings"] else "OK")
        print(
            f"[{status}] {item['name']:26s} {item['kb']:6.1f} KB | "
            f"rect={el['rect']} anim={el['animate']} animT={el['animateTransform']} "
            f"img={el['image']} kf={el['keyframes']}"
        )
        if item["badge_payload_bytes"]:
            print(
                f"       badges: {item['badge_images']} embedded "
                f"({item['badge_payload_bytes'] / 1024:.1f} KB base64)"
            )
        print(f"       sections: {_format_sections(item['sections'])}")
        for note in item["errors"]:
            print(f"       ERROR: {note}")
        for note in item["warnings"]:
            print(f"       WARN:  {note}")
    print("=" * 72)
    print(
        f"Summary: {len(report['assets'])} assets, "
        f"{report['error_count']} error(s), {report['warning_count']} warning(s)"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path, help="Optional SVG paths to audit")
    parser.add_argument("--json", action="store_true", help="Emit JSON report")
    args = parser.parse_args(argv)

    paths = args.paths if args.paths else None
    report = audit_assets(paths)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print_report(report)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
