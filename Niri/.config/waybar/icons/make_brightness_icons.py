#!/usr/bin/env python3
"""Build BrightnessIcons.ttf - a 9-glyph brightness-level icon font.

The glyphs live at U+100001 .. U+100009 (Plane 16 Private Use Area) so they
match the "format-icons" codepoints used by the Waybar backlight module.

Design: a sun with 8 rays. The disc inside the ring fills clockwise from the
top in 1/8 steps (U+100001 = 0 %, U+100009 = 100 %).

Dependencies: fonttools (pip install fonttools)

Usage:
    python3 make_brightness_icons.py [OUTPUT.ttf]

Then:
    mkdir -p ~/.local/share/fonts
    cp BrightnessIcons.ttf ~/.local/share/fonts/
    fc-cache -f
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen

# ---------------------------------------------------------------- geometry ---

UPEM = 1000
ASCENT = 800
DESCENT = -200

ADVANCE = 800
CX, CY = 400.0, 400.0

RING_OUTER = 205.0
RING_INNER = 125.0
PIE_RADIUS = 123.0

RAY_COUNT = 8
RAY_START = 296.0          # distance from centre to inner end of the shaft
RAY_END = 362.0            # distance from centre to outer end of the shaft
RAY_HALF_WIDTH = 30.0      # round cap radius

LEVELS = 9                 # 0/8 .. 8/8
FIRST_CODEPOINT = 0x100001

CIRCLE_STEPS = 96


def circle(pen, cx, cy, r, clockwise=False, steps=CIRCLE_STEPS):
    sign = -1.0 if clockwise else 1.0
    pen.moveTo((cx + r, cy))
    for i in range(1, steps + 1):
        a = sign * 2.0 * math.pi * i / steps
        pen.lineTo((cx + r * math.cos(a), cy + r * math.sin(a)))
    pen.closePath()


def disc(pen, cx, cy, r, steps=CIRCLE_STEPS):
    circle(pen, cx, cy, r, clockwise=False, steps=steps)


def capsule(pen, p0, p1, half_width, steps=48):
    """A line segment with round caps, wound counter-clockwise."""
    x0, y0 = p0
    x1, y1 = p1
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    nx, ny = -dy / length * half_width, dx / length * half_width

    pen.moveTo((x0 - nx, y0 - ny))
    pen.lineTo((x1 - nx, y1 - ny))
    pen.lineTo((x1 + nx, y1 + ny))
    pen.lineTo((x0 + nx, y0 + ny))
    pen.closePath()

    disc(pen, x0, y0, half_width, steps=steps)
    disc(pen, x1, y1, half_width, steps=steps)


def wedge(pen, cx, cy, r, fraction, steps=72):
    """Pie slice starting at 12 o'clock, opening clockwise."""
    start = math.pi / 2.0
    sweep = 2.0 * math.pi * fraction
    n = max(1, int(steps * fraction))
    pen.moveTo((cx, cy))
    pen.lineTo((cx + r * math.cos(start), cy + r * math.sin(start)))
    for i in range(1, n + 1):
        a = start - sweep * i / n
        pen.lineTo((cx + r * math.cos(a), cy + r * math.sin(a)))
    pen.closePath()


def build_glyph(level: int):
    """level 0..8 -> glyph outline."""
    pen = TTGlyphPen(None)

    # Outer ring with a hole (opposite winding = hole under non-zero fill).
    circle(pen, CX, CY, RING_OUTER, clockwise=False)
    circle(pen, CX, CY, RING_INNER, clockwise=True)

    # 8 sun rays.
    for i in range(RAY_COUNT):
        a = math.radians(90.0 + i * 360.0 / RAY_COUNT)
        ca, sa = math.cos(a), math.sin(a)
        p0 = (CX + RAY_START * ca, CY + RAY_START * sa)
        p1 = (CX + RAY_END * ca, CY + RAY_END * sa)
        capsule(pen, p0, p1, RAY_HALF_WIDTH)

    # Brightness fill.
    fraction = level / (LEVELS - 1)
    if fraction >= 1.0:
        disc(pen, CX, CY, PIE_RADIUS)
    elif fraction > 0.0:
        wedge(pen, CX, CY, PIE_RADIUS, fraction)

    return pen.glyph()


# ---------------------------------------------------------------- font ------


def main(out_path: Path) -> None:
    glyph_names = [f"uni{FIRST_CODEPOINT + i:06X}" for i in range(LEVELS)]
    glyph_order = [".notdef"] + glyph_names

    fb = FontBuilder(UPEM, isTTF=True)
    fb.setupGlyphOrder(glyph_order)

    glyphs = {".notdef": TTGlyphPen(None).glyph()}
    for i, name in enumerate(glyph_names):
        glyphs[name] = build_glyph(i)
    fb.setupGlyf(glyphs)

    fb.setupCharacterMap(
        {FIRST_CODEPOINT + i: glyph_names[i] for i in range(LEVELS)}
    )

    metrics = {name: (ADVANCE, 12) for name in glyph_names}
    metrics[".notdef"] = (500, 0)
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=ASCENT, descent=DESCENT, lineGap=0)

    fb.setupNameTable(
        {
            "familyName": "BrightnessIcons",
            # The rest of the Waybar CSS uses font-weight 800; exposing the
            # only face as ExtraBold keeps renderers from synthesising bold.
            "styleName": "ExtraBold",
            "uniqueFontIdentifier": "BrightnessIcons ExtraBold 1.000",
            "fullName": "BrightnessIcons ExtraBold",
            "version": "Version 1.000",
            "psName": "BrightnessIcons-ExtraBold",
            "typographicFamily": "BrightnessIcons",
            "typographicSubfamily": "ExtraBold",
            "licenseDescription": "Public domain. Generated outlines, use freely.",
            "sampleText": "\U00100001\U00100002\U00100003\U00100004\U00100005"
            "\U00100006\U00100007\U00100008\U00100009",
        }
    )

    fb.setupOS2(
        version=4,
        usWeightClass=800,
        usWidthClass=5,
        fsType=0,                # installable embedding
        fsSelection=0x20,        # BOLD
        sTypoAscender=ASCENT,
        sTypoDescender=DESCENT,
        sTypoLineGap=0,
        usWinAscent=ASCENT,
        usWinDescent=-DESCENT,
        sxHeight=500,
        sCapHeight=700,
        usFirstCharIndex=0xFFFF,
        usLastCharIndex=0xFFFF,
        achVendID="AVNS",
    )
    fb.updateHead(macStyle=0x01)  # bold, matches OS/2 fsSelection
    fb.setupPost()
    fb.setupMaxp()

    fb.save(out_path)
    print(f"wrote {out_path}")


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name(
        "BrightnessIcons.ttf"
    )
    main(out)
