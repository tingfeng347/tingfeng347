"""Shared SVG helpers, typing timeline engine, and language bar renderer."""

from __future__ import annotations

import random

from .config import (
    ADV,
    BADGE_FADE,
    BADGE_STAGGER,
    COMMANDS,
    LANG_COLORS,
    M_CMD,
    MOBILE_COMMANDS,
    MX0,
    TYPE_BASE,
    TYPE_HOLD,
    TYPE_JITTER,
    TYPE_LEAD,
    TYPE_TAIL,
    WORD_BEAT,
    X0,
)


def esc(text):
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def wipe(cid, x, y, w, h, begin, dur):
    """Reveal a fixed-size clip with a transform; CSS can disable it accessibly."""
    return (f'<clipPath id="{cid}" clipPathUnits="userSpaceOnUse">'
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'style="transform-origin:{x:.1f}px {y:.1f}px;'
            f'animation:reveal {dur:.2f}s cubic-bezier(.25,1,.4,1) {begin:.2f}s both"/>'
            f'</clipPath>')


def badge_reveal_end(start, count):
    return start + (count - 1) * BADGE_STAGGER + BADGE_FADE if count else start


def keystroke_times(text, start, rng):
    """Build the terminal's lightly varied character landing times."""
    lands, at = [], start
    for k, ch in enumerate(text):
        if k:
            at += TYPE_BASE + rng.uniform(-TYPE_JITTER, TYPE_JITTER)
            if ch == " " or text[k - 1] == " ":
                at += WORD_BEAT
        lands.append(at)
    return lands


def typing_track(text, advances, start, key, rng):
    """Use the same keystrokes and word pauses for the reveal and caret."""
    lands = keystroke_times(text, start, rng)
    dur = max(lands[-1] - start, TYPE_HOLD)
    span = TYPE_LEAD + dur
    clip_dur = dur + TYPE_HOLD
    width = sum(advances)
    glide = ['0%{transform:translateX(0)}',
             f'{TYPE_LEAD * 0.55 / span * 100:.4f}%{{transform:translateX(0)}}']
    reveal, edge = [], 0.0
    for advance, when in zip(advances, lands):
        edge += advance
        glide.append(f'{(TYPE_LEAD + when - start) / span * 100:.4f}%'
                     f'{{transform:translateX({edge:.3f}px)}}')
        reveal.append(f'{(when - start) / clip_dur * 100:.4f}%'
                      f'{{transform:scaleX({edge / width:.8f});'
                      f'animation-timing-function:steps(1,end)}}')
    # Paint full width inside the active interval, not just at its endpoint:
    # embedded SVG images can otherwise retain the penultimate stepped frame.
    reveal.append('100%{transform:scaleX(1)}')
    rules = [f'@keyframes caret{key}{{{"".join(glide)}}}',
             f'@keyframes clip{key}{{{"".join(reveal)}}}']
    return rules, dur, lands[-1], lands


def render_typing_session(*, commands, login, color_fg, start, x0, top, adv,
                          clip_prefix, clip_dy, clip_h, caret_dy, caret_h):
    """Bake one timeline per command so glyphs, clip and caret cannot drift."""
    prompt = f"{login}@github ~ ❯ "
    prompt_w = len(prompt) * adv
    cmd_x = x0 + prompt_w
    clips, session, rules = [], [], []
    rng = random.Random(20261018)  # identical timing across themes and renders
    t = start
    for i, cmd in enumerate(commands):
        ly = top + i * 32
        n = len(cmd)
        width = n * adv
        p = t - TYPE_LEAD  # prompt and caret appear here, typing starts at t
        track_rules, dur, end, _ = typing_track(cmd, [adv] * n, t, i, rng)
        rules.extend(track_rules)
        span = TYPE_LEAD + dur  # caret timeline: prompt → last glyph lands
        clip_dur = dur + TYPE_HOLD

        clips.append(
            f'<clipPath id="{clip_prefix}{i}" clipPathUnits="userSpaceOnUse">'
            f'<rect class="cc" x="{cmd_x:.1f}" y="{ly - clip_dy}" width="{width:.1f}" height="{clip_h}" '
            f'style="transform-origin:{cmd_x:.1f}px {ly - clip_dy:.1f}px;'
            f'animation:clip{i} {clip_dur:.3f}s linear {t:.3f}s forwards"/></clipPath>')
        session.append(
            f'<text class="pr" x="{x0}" y="{ly}" xml:space="preserve" '
            f'textLength="{prompt_w:.1f}" lengthAdjust="spacingAndGlyphs" '
            f'style="animation-delay:{p:.3f}s">{esc(prompt)}</text>')
        session.append(
            f'<g clip-path="url(#{clip_prefix}{i})">'
            f'<text class="kc" x="{cmd_x:.1f}" y="{ly}" '
            f'textLength="{width:.1f}" lengthAdjust="spacingAndGlyphs">{esc(cmd)}</text></g>')
        # last caret hands over to the blinking one; earlier ones to the next prompt
        life = TYPE_LEAD + dur if i == len(commands) - 1 else dur + TYPE_TAIL
        session.append(
            f'<rect class="typing-caret" x="{cmd_x + 2:.1f}" y="{ly - caret_dy}" width="2" height="{caret_h}" '
            f'rx="1" fill="{color_fg}" style="animation:caret{i} {span:.3f}s linear {p:.3f}s forwards,'
            f'caret-presence {life:.3f}s linear {p:.3f}s forwards"/>')
        t = end + TYPE_TAIL

    typing_end = t - TYPE_TAIL
    last_y = top + (len(commands) - 1) * 32
    caret_x = cmd_x + len(commands[-1]) * adv + 2
    session.append(
        f'<rect class="blink" x="{caret_x:.1f}" y="{last_y - caret_dy}" width="2" height="{caret_h}" rx="1" '
        f'fill="{color_fg}" style="animation-delay:{typing_end:.3f}s"/>')
    return clips, "".join(session), rules, typing_end + 0.16


def typing_session(c, start, login):
    """Desktop four-command typing session."""
    return render_typing_session(
        commands=COMMANDS,
        login=login,
        color_fg=c["fg"],
        start=start,
        x0=X0,
        top=121,
        adv=ADV,
        clip_prefix="cc",
        clip_dy=16,
        clip_h=24,
        caret_dy=13,
        caret_h=17,
    )


def mobile_session(c, start, login, top=224):
    """A two-command session sized so the prompt and command share one line."""
    return render_typing_session(
        commands=MOBILE_COMMANDS,
        login=login,
        color_fg=c["fg"],
        start=start,
        x0=MX0,
        top=top,
        adv=M_CMD * .6,
        clip_prefix="mcc",
        clip_dy=24,
        clip_h=34,
        caret_dy=19,
        caret_h=25,
    )


def render_language_bar(langs, bar_x, bar_y, bar_w, bar_h, clip_id, out):
    """Render segmented language bar rects and its reveal clipPath."""
    total_lang = sum(v for _, v in langs) or 1
    bar, cursor_x = [], bar_x
    for i, (_name, count) in enumerate(langs):
        seg = max(3.0, count / total_lang * bar_w - 3)
        bar.append(f'<rect x="{cursor_x:.1f}" y="{bar_y}" width="{seg:.1f}" height="{bar_h}" '
                   f'rx="3" fill="{LANG_COLORS[i % len(LANG_COLORS)]}"/>')
        cursor_x += seg + 3
    return "".join(bar), wipe(clip_id, bar_x, bar_y, bar_w, bar_h, out + 0.16, 0.62)
