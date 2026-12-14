#!/usr/bin/env python3
"""Build BulbRays.ttf - MDI bulb + six left-to-right rays + a shrinking fill.

The bulb body, its hollow interior and the base are the real `md-lightbulb_on_outline`
outlines from Symbols Nerd Font, scaled from that font's 2048-unit em down to
1000 units so the icon matches the other Waybar icons.

Each glyph adds one lit ray (left to right) and a larger inner light fill:

    U+100101  0 rays, no fill    0 %
    U+100102  1 ray              1-10 %
    U+100103  2 rays             11-30 %
    U+100104  3 rays             31-50 %
    U+100105  4 rays             51-70 %
    U+100106  5 rays             71-80 %
    U+100107  6 rays, full fill  81-100 %

Dependencies: fonttools

Usage:
    /tmp/opencode/fontenv/bin/python make_bulb_rays.py [OUTPUT.ttf]
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

SOURCE_FONT = "/usr/share/fonts/TTF/SymbolsNerdFont-Regular.ttf"
SOURCE_CODEPOINT = 0xF06E9        # md-lightbulb_on_outline
SOURCE_UPEM = 2048

UPEM = 1000
SCALE = UPEM / SOURCE_UPEM
ASCENT = 800
DESCENT = -200
ADVANCE = 920

FIRST_CODEPOINT = 0x100101
LEVELS = 7                        # 0 .. 6 rays lit

# Contours in md-lightbulb_on_outline: 5 = body, 6 = base, 7 = inner hole.
BODY_CONTOUR = 5
BASE_CONTOUR = 6
HOLE_CONTOUR = 7

FILL_SCALES = (0.0, 0.25, 0.40, 0.55, 0.68, 0.80, 0.92)

RAY_ANGLES = (180.0, 144.0, 108.0, 72.0, 36.0, 0.0)  # left -> right
RAY_INNER = 335.0
RAY_OUTER = 430.0
RAY_HALF_WIDTH = 44.0
CIRCLE_STEPS = 32


# ------------------------------------------------------------------- pens ----


def scaled_source_contours():
    font = TTFont(SOURCE_FONT)
    glyph_name = font.getBestCmap()[SOURCE_CODEPOINT]
    pen = RecordingPen()
    font.getGlyphSet()[glyph_name].draw(pen)

    contours, current = [], []
    for op, args in pen.value:
        if op == "closePath":
            current.append((op, args))
            contours.append(current)
            current = []
        else:
            current.append((op, args))
    if current:
        contours.append(current)

    scaled = []
    for contour in contours:
        out = []
        for op, args in contour:
            pts = tuple(
                tuple(v * SCALE for v in p) if isinstance(p, tuple) else p
                for p in args
            )
            out.append((op, pts))
        scaled.append(out)
    return scaled


def contour_center(contour):
    pts = [p for op, args in contour for p in args if isinstance(p, tuple)]
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs) + max(xs)) / 2.0, (min(ys) + max(ys)) / 2.0


def scaled_about(contour, center, factor):
    cx, cy = center
    out = []
    for op, args in contour:
        pts = tuple(
            (cx + (p[0] - cx) * factor, cy + (p[1] - cy) * factor)
            if isinstance(p, tuple) else p
            for p in args
        )
        out.append((op, pts))
    return out


def circle(pen, cx, cy, r, steps=CIRCLE_STEPS):
    pen.moveTo((cx + r, cy))
    for i in range(1, steps + 1):
        a = 2.0 * math.pi * i / steps
        pen.lineTo((cx + r * math.cos(a), cy + r * math.sin(a)))
    pen.closePath()


def capsule(pen, p0, p1, half_width):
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
    circle(pen, x0, y0, half_width)
    circle(pen, x1, y1, half_width)


def draw_contour(pen, contour):
    for op, args in contour:
        getattr(pen, op)(*args)


def build_glyph(contours, center, level: int):
    pen = TTGlyphPen(None)

    # Scaled MDI bulb outline, base and hollow interior.
    draw_contour(pen, contours[BODY_CONTOUR])
    draw_contour(pen, contours[BASE_CONTOUR])
    draw_contour(pen, contours[HOLE_CONTOUR])

    # Inner light fill grows with the percentage (and shrinks as it drops).
    factor = FILL_SCALES[level]
    if factor > 0:
        draw_contour(pen, scaled_about(contours[BODY_CONTOUR], center, factor))

    # Lit rays, left to right.
    cx, cy = center
    for angle in RAY_ANGLES[:level]:
        a = math.radians(angle)
        p0 = (cx + RAY_INNER * math.cos(a), cy + RAY_INNER * math.sin(a))
        p1 = (cx + RAY_OUTER * math.cos(a), cy + RAY_OUTER * math.sin(a))
        capsule(pen, p0, p1, RAY_HALF_WIDTH)

    return pen.glyph()


# ------------------------------------------------------------------- font ----


def main(out_path: Path) -> None:
    contours = scaled_source_contours()
    assert len(contours) == 8, f"unexpected contour count: {len(contours)}"
    center = contour_center(contours[BODY_CONTOUR])

    glyph_names = [f"uni{FIRST_CODEPOINT + i:06X}" for i in range(LEVELS)]
    fb = FontBuilder(UPEM, isTTF=True)
    fb.setupGlyphOrder([".notdef"] + glyph_names)

    glyphs = {".notdef": TTGlyphPen(None).glyph()}
    for i, name in enumerate(glyph_names):
        glyphs[name] = build_glyph(contours, center, i)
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
            "familyName": "BulbRays",
            "styleName": "Regular",
            "uniqueFontIdentifier": "BulbRays Regular 1.000",
            "fullName": "BulbRays Regular",
            "version": "Version 1.000",
            "psName": "BulbRays-Regular",
            "typographicFamily": "BulbRays",
            "typographicSubfamily": "Regular",
            "licenseDescription": "Derived from MDI glyphs in Symbols Nerd Font.",
            "sampleText": "".join(chr(FIRST_CODEPOINT + i) for i in range(LEVELS)),
        }
    )

    fb.setupOS2(
        version=4,
        usWeightClass=400,
        usWidthClass=5,
        fsType=0,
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
    fb.setupPost()
    fb.setupMaxp()

    fb.save(out_path)
    print(f"wrote {out_path}")


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name(
        "BulbRays.ttf"
    )
    main(out)
