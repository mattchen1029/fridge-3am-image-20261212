#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M. -- pure-stdlib edition.

Writes ONE 1024x1024 PNG to /output/entry.png (or $FRIDGE_OUT):
the fridge door has just opened at 3 a.m. and the food is frozen
mid-secret-meeting, staring straight at whoever caught them.

No third-party imports and no font files: a tiny raster canvas
(pixel buffer + filled rect/ellipse/polygon/thick-line), a built-in
5x7 bitmap font defined below, and a hand-rolled PNG encoder
(zlib + struct). Runs on a bare python3.
"""

import math
import os
import struct
import zlib

OUT = os.environ.get("FRIDGE_OUT", "/output/entry.png")
W = H = 1024
BUF = bytearray(W * H * 3)

INK = (22, 30, 52)
WHITE = (255, 255, 255)
CREAM = (255, 246, 224)
YELLOW = (255, 205, 66)
ORANGE = (244, 140, 52)
RED = (224, 66, 72)
PINK = (248, 150, 178)
GREEN = (74, 178, 96)
DARK_GREEN = (38, 120, 70)
TEAL = (36, 96, 116)
CYAN = (140, 226, 240)

# ---------------------------------------------------------------- canvas

def _span(y, x0, x1, col):
    """Fill one horizontal run with a solid colour (fast slice write)."""
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    BUF[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, col):
    for y in range(max(0, int(y0)), min(H - 1, int(y1)) + 1):
        _span(y, x0, x1, col)


def ellipse(cx, cy, rx, ry, col):
    rx = max(1.0, float(rx)); ry = max(1.0, float(ry))
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, cx - dx, cx + dx, col)


def circ(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)


def ell_o(cx, cy, rx, ry, fill, outline=INK, w=4):
    """Ellipse with an outline ring (outer ink, inner fill)."""
    if outline:
        ellipse(cx, cy, rx, ry, outline)
        if fill:
            ellipse(cx, cy, rx - w, ry - w, fill)
    elif fill:
        ellipse(cx, cy, rx, ry, fill)


def circ_o(cx, cy, r, fill, outline=INK, w=4):
    ell_o(cx, cy, r, r, fill, outline, w)


def rrect(x0, y0, x1, y1, r, col):
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    rect(x0 + r, y0, x1 - r, y1, col)
    rect(x0, y0 + r, x1, y1 - r, col)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circ(cx, cy, r, col)


def rrect_o(x0, y0, x1, y1, r, fill, outline=INK, w=4):
    if outline and fill:
        rrect(x0, y0, x1, y1, r, outline)
        rrect(x0 + w, y0 + w, x1 - w, y1 - w, max(1, r - w), fill)
    elif outline:
        # stroke only: edge lines + corner arcs, interior untouched
        h = w / 2
        line(x0 + r, y0 + h, x1 - r, y0 + h, outline, w)
        line(x0 + r, y1 - h, x1 - r, y1 - h, outline, w)
        line(x0 + h, y0 + r, x0 + h, y1 - r, outline, w)
        line(x1 - h, y0 + r, x1 - h, y1 - r, outline, w)
        arc(x0 + r, y0 + r, r - h, r - h, 180, 270, outline, w)
        arc(x1 - r, y0 + r, r - h, r - h, 270, 360, outline, w)
        arc(x1 - r, y1 - r, r - h, r - h, 0, 90, outline, w)
        arc(x0 + r, y1 - r, r - h, r - h, 90, 180, outline, w)
    elif fill:
        rrect(x0, y0, x1, y1, r, fill)


def poly(pts, col):
    """Filled polygon, scanline even-odd."""
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H - 1, int(max(ys))) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, xs[i], xs[i + 1], col)


def line(x1, y1, x2, y2, col=INK, w=6):
    """Thick line with round caps: stamp circles along the segment."""
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(1, int(dist / max(1.0, w * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        circ(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col)


def poly_o(pts, fill, outline=INK, w=5):
    if fill:
        poly(pts, fill)
    if outline:
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            line(x1, y1, x2, y2, outline, w)


def arc(cx, cy, rx, ry, a0, a1, col=INK, w=5):
    """Elliptical arc, angles in degrees (0 = east, clockwise)."""
    steps = max(8, int(abs(a1 - a0) / 4))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], col, w)
        prev = p


def blend_ellipse(cx, cy, rx, ry, col, alpha, clip=None):
    """Translucent ellipse (shadows, frost, glow) blended per pixel."""
    y_lo, y_hi, x_lo, x_hi = 0, H - 1, 0, W - 1
    if clip:
        x_lo, y_lo, x_hi, y_hi = clip
    for y in range(max(y_lo, int(cy - ry)), min(y_hi, int(cy + ry)) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        for x in range(max(x_lo, int(cx - dx)), min(x_hi, int(cx + dx)) + 1):
            i = (y * W + x) * 3
            BUF[i] = BUF[i] + (col[0] - BUF[i]) * alpha // 255
            BUF[i + 1] = BUF[i + 1] + (col[1] - BUF[i + 1]) * alpha // 255
            BUF[i + 2] = BUF[i + 2] + (col[2] - BUF[i + 2]) * alpha // 255


def blend_poly(pts, col, alpha):
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H - 1, int(max(ys))) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            for x in range(max(0, int(xs[i])), min(W - 1, int(xs[i + 1])) + 1):
                j = (y * W + x) * 3
                BUF[j] = BUF[j] + (col[0] - BUF[j]) * alpha // 255
                BUF[j + 1] = BUF[j + 1] + (col[1] - BUF[j + 1]) * alpha // 255
                BUF[j + 2] = BUF[j + 2] + (col[2] - BUF[j + 2]) * alpha // 255

# ------------------------------------------------------------------- font
# 5x7 bitmap glyphs, '#' = ink. Defined here; no font files needed.
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "B": ["####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "D": ["###..", "#..#.", "#...#", "#...#", "#...#", "#..#.", "###.."],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": [".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "M": ["#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "Q": [".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "X": ["#...#", ".#.#.", "..#..", "..#..", "..#..", ".#.#.", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    "Z": ["#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"],
    "0": [".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "2": [".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"],
    "3": ["#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."],
    "4": ["...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."],
    "5": ["#####", "#....", "####.", "....#", "....#", "#...#", ".###."],
    "6": [".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."],
    "7": ["#####", "....#", "...#.", "..#..", "..#..", "..#..", "..#.."],
    "8": [".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."],
    "9": [".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."],
    ":": [".....", "..#..", "..#..", ".....", "..#..", "..#..", "....."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    "!": ["..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."],
    "?": [".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."],
    "-": [".....", ".....", ".....", "#####", ".....", ".....", "....."],
    "'": ["..#..", "..#..", ".#...", ".....", ".....", ".....", "....."],
    " ": ["....."] * 7,
    # lowercase (x-height rows 2-6, ascenders where they belong)
    "a": [".....", ".....", ".###.", "....#", ".####", "#...#", ".###."],
    "c": [".....", ".....", ".####", "#....", "#....", "#....", ".####"],
    "l": [".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."],
    "n": [".....", ".....", "##.#.", "#..##", "#...#", "#...#", "#...#"],
    "r": [".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."],
    "t": ["..#..", "..#..", ".###.", "..#..", "..#..", "..#..", "...##"],
    "u": [".....", ".....", "#...#", "#...#", "#...#", "#..##", ".##.#"],
    "z": [".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"],
}


def text_w(s, scale):
    return len(s) * 6 * scale - scale


def text(cx, cy, s, scale, col=INK):
    """Bitmap text centred on (cx, cy); scale = pixels per font pixel."""
    x = cx - text_w(s, scale) // 2
    y = cy - 7 * scale // 2
    for ch in s:
        glyph = FONT.get(ch) or FONT.get(ch.upper()) or FONT["?"]
        for gy, row in enumerate(glyph):
            for gx, px in enumerate(row):
                if px == "#":
                    rect(x + gx * scale, y + gy * scale,
                         x + (gx + 1) * scale - 1, y + (gy + 1) * scale - 1,
                         col)
        x += 6 * scale

# ------------------------------------------------------------- characters

def face(cx, cy, s=1.0, mood="caught"):
    """Wide caught-in-the-act eyes looking at the viewer, plus a mouth."""
    if mood == "sleep":
        arc(cx - 17 * s, cy, 14 * s, 11 * s, 15, 165, INK, 4 * s)
        arc(cx + 17 * s, cy, 14 * s, 11 * s, 15, 165, INK, 4 * s)
        ell_o(cx, cy + 30 * s, 6 * s, 6 * s, (150, 90, 90), INK, 2.5 * s)
        return
    for dx in (-17, 17):
        ell_o(cx + dx * s, cy, 13 * s, 15 * s, WHITE, INK, 3.5 * s)
        circ(cx + dx * s, cy + 1 * s, 6.5 * s, INK)
        circ(cx + dx * s + 2.5 * s, cy - 2 * s, 2.2 * s, WHITE)
    if mood == "caught":      # small round 'o'
        ell_o(cx, cy + 31 * s, 8 * s, 9 * s, (120, 52, 52), INK, 3 * s)
    elif mood == "grin":      # guilty frozen grin with teeth
        rrect_o(cx - 24 * s, cy + 20 * s, cx + 24 * s, cy + 42 * s,
                9 * s, WHITE, INK, 3.5 * s)
        for dx in (-12, 0, 12):
            line(cx + dx * s, cy + 22 * s, cx + dx * s, cy + 40 * s,
                 INK, 2.2 * s)
        line(cx - 23 * s, cy + 31 * s, cx + 23 * s, cy + 31 * s, INK, 2.2 * s)
    elif mood == "stern":
        line(cx - 30 * s, cy - 26 * s, cx - 6 * s, cy - 17 * s, INK, 6 * s)
        line(cx + 30 * s, cy - 26 * s, cx + 6 * s, cy - 17 * s, INK, 6 * s)
        line(cx - 16 * s, cy + 34 * s, cx + 16 * s, cy + 34 * s, INK, 5 * s)


def sweat(x, y, s=1.0):
    poly_o([(x, y - 16 * s), (x + 10 * s, y + 6 * s), (x - 10 * s, y + 6 * s)],
           (140, 215, 250), INK, 3)
    circ_o(x, y + 6 * s, 10 * s, (140, 215, 250), INK, 3)


def shadow(cx, cy, rx, ry, alpha=70):
    blend_ellipse(cx, cy, rx, ry, (8, 18, 40), alpha)


def shelf(y):
    blend_poly([(104, y), (920, y), (920, y + 16), (104, y + 16)],
               (190, 235, 248), 165)
    line(112, y + 3, 912, y + 3, (245, 253, 255), 3)
    line(104, y + 16, 920, y + 16, (140, 195, 220), 3)

# ------------------------------------------------------------------ scene

def draw():
    # dark kitchen around the fridge (vertical gradient)
    for i in range(128):
        t = i / 128
        rect(0, i * 8, W - 1, i * 8 + 7,
             (int(7 + 16 * t), int(11 + 22 * t), int(30 + 34 * t)))
    for x, y, r in ((28, 120, 3), (994, 200, 3), (20, 520, 3), (1002, 640, 3)):
        circ(x, y, r, (200, 220, 255))

    # fridge body + icy interior (gradient clipped by hand to the cavity)
    rrect_o(52, 30, 972, 994, 42, (27, 74, 94), INK, 7)
    for i in range(110):
        t = i / 110
        y0 = 70 + i * 8
        inset = 26 if i in (0, 109) else (10 if i in (1, 108) else 0)
        rect(92 + inset, y0, 932 - inset, y0 + 7,
             (int(126 - 62 * t), int(178 - 76 * t), int(206 - 66 * t)))
    for cx, cy, rx, ry in ((180, 210, 90, 46), (850, 430, 80, 60),
                           (150, 760, 70, 90), (880, 150, 60, 34)):
        for k in (1.0, 0.72, 0.45):  # layered = soft frost edge
            blend_ellipse(cx, cy, rx * k, ry * k, (245, 253, 255), 16,
                          clip=(92, 70, 932, 954))
    for i in range(5):  # back vents
        line(452 + i * 30, 150, 452 + i * 30, 196, (120, 175, 200), 7)

    # bulb + warm cone over the meeting
    for i in range(16, 0, -1):  # concentric layers = soft bulb glow
        r = 20 * i
        blend_ellipse(512, 140, r, r * 0.8, (255, 224, 140), 8,
                      clip=(92, 70, 932, 954))
    blend_poly([(468, 140), (556, 140), (790, 660), (234, 660)],
               (255, 230, 150), 42)
    rrect_o(482, 70, 542, 104, 8, (90, 105, 130), INK, 4)
    circ_o(512, 132, 34, (255, 240, 170), INK, 5)
    circ(500, 120, 10, WHITE)
    for ang in (200, 235, 270, 305, 340):
        a = math.radians(ang)
        line(512 + 48 * math.cos(a), 132 + 48 * math.sin(a),
             512 + 66 * math.cos(a), 132 + 66 * math.sin(a), YELLOW, 6)

    # clock: 3:00 AM
    rrect_o(688, 92, 922, 172, 16, (16, 26, 48), INK, 5)
    text(805, 132, "3:00 AM", 5, (120, 240, 255))

    # sticky note
    shadow(196, 252, 84, 10, 60)
    rrect_o(112, 96, 282, 246, 8, (255, 226, 110), INK, 4)
    circ_o(197, 112, 7, RED, INK, 3)
    text(197, 150, "DO NOT", 4, INK)
    text(197, 202, "EAT!!", 5, RED)

    # ---- top shelf: sleepy eggs + jam + leftovers ----------------------
    shadow(250, 336, 130, 14)
    poly_o([(140, 286), (360, 286), (338, 338), (162, 338)],
           (214, 178, 140), INK, 5)
    for cx in (196, 252, 308):
        ell_o(cx, 257, 34, 43, CREAM, INK, 5)
    face(252, 256, 0.62, "sleep")
    text(332, 208, "z", 4, (70, 110, 160))
    text(362, 172, "Z", 6, (70, 110, 160))
    # jam jar, caught waving
    shadow(452, 336, 62, 11)
    line(498, 262, 538, 212, INK, 9)
    circ_o(542, 208, 12, RED, INK, 4)
    rrect_o(404, 238, 500, 338, 18, (206, 52, 84), INK, 5)
    rrect_o(398, 214, 506, 246, 10, (240, 240, 240), INK, 5)
    for x in range(416, 496, 18):
        line(x, 219, x, 241, RED, 7)
    face(452, 266, 0.55, "caught")
    rrect_o(420, 290, 484, 326, 8, CREAM, INK, 3)
    text(452, 308, "JAM", 3, RED)
    # leftover tub, lid ajar, one eye peeking
    shadow(612, 336, 86, 12)
    rrect_o(524, 252, 700, 338, 14, (250, 250, 246), INK, 5)
    rrect_o(516, 228, 708, 260, 12, (120, 200, 220), INK, 5)
    rrect_o(532, 286, 692, 324, 8, (255, 240, 200), INK, 3)
    text(612, 305, "LEFTOVERS", 3, (150, 96, 40))
    circ_o(612, 238, 15, WHITE, INK, 4)
    circ(612, 240, 6.5, INK)
    shelf(338)

    # ---- middle shelf: THE SECRET MEETING ------------------------------
    # agenda board: tonight's escape plan, a fridge door with an arrow out
    shadow(512, 566, 130, 12, 70)
    rrect_o(408, 356, 616, 512, 14, WHITE, INK, 6)
    rrect_o(408, 356, 616, 400, 14, RED, INK, 5)
    rect(414, 388, 610, 400, RED)
    text(512, 378, "TONIGHT", 4, WHITE)
    rrect_o(446, 416, 516, 496, 8, None, TEAL, 6)
    circ(502, 456, 5, TEAL)
    line(516, 456, 562, 456, ORANGE, 10)
    poly_o([(556, 438), (592, 456), (556, 474)], ORANGE, INK, 3)
    circ_o(578, 424, 13, (240, 246, 200), INK, 3)
    circ(585, 418, 11, WHITE)
    line(438, 512, 420, 560, INK, 8)
    line(586, 512, 604, 560, INK, 8)

    # pizza slice chairs the meeting, frozen mid-wave
    shadow(272, 650, 92, 14)
    line(204, 528, 148, 470, INK, 11)
    circ_o(144, 464, 14, YELLOW, INK, 4)
    line(330, 540, 392, 492, INK, 11)
    circ_o(396, 490, 13, YELLOW, INK, 4)
    poly_o([(176, 424), (368, 424), (272, 652)], (250, 196, 84), INK, 6)
    rrect_o(168, 392, 376, 438, 22, (214, 140, 70), INK, 5)  # crust
    for cx in (210, 272, 334):
        circ(cx, 415, 7, (238, 176, 104))
    for cx, cy, r in ((228, 470, 21), (318, 462, 19), (272, 552, 18)):
        circ_o(cx, cy, r, RED, INK, 4)
        circ(cx - 6, cy - 6, 5, (255, 150, 140))
    for cx, cy in ((262, 452), (210, 530), (330, 530)):
        ell_o(cx, cy, 13, 8, GREEN, INK, 3)
    face(272, 500, 0.95, "caught")
    sweat(358, 432, 0.9)
    ell_o(248, 648, 24, 10, RED, INK, 4)
    ell_o(302, 648, 24, 10, RED, INK, 4)

    # broccoli with a tiny tie, taking minutes
    shadow(668, 650, 70, 12)
    poly_o([(646, 540), (690, 540), (700, 646), (636, 646)],
           (150, 205, 130), INK, 5)
    for cx, cy, r in ((622, 486, 44), (668, 452, 52), (714, 486, 44),
                       (644, 512, 40), (694, 512, 40)):
        circ_o(cx, cy, r, DARK_GREEN, INK, 5)
    for cx, cy in ((640, 470), (690, 440), (716, 500)):
        circ(cx, cy, 8, GREEN)
    poly_o([(668, 548), (656, 574), (668, 616), (680, 574)], RED, INK, 3)
    face(668, 500, 0.8, "caught")
    line(696, 592, 730, 610, INK, 10)
    rrect_o(716, 568, 806, 640, 6, WHITE, INK, 4)
    text(761, 588, "MINUTES", 2, (90, 110, 150))
    for i in range(3):
        line(730, 608 + i * 11, 792, 608 + i * 11, (150, 170, 200), 4)

    # cheese wedge, hiding a pair of aces behind its back
    shadow(838, 650, 78, 13)
    for dx, dy in ((-34, 8), (30, 0)):  # the two aces, peeking out
        rrect_o(838 + dx - 30, 478 + dy, 838 + dx + 30, 568 + dy, 8,
                WHITE, INK, 4)
        text(838 + dx, 516 + dy, "A", 6, RED)
        circ(838 + dx - 16, 496 + dy, 5, RED)
    poly_o([(766, 646), (912, 646), (912, 520)], (255, 196, 56), INK, 6)
    for cx, cy, r in ((862, 602, 20), (820, 628, 13), (892, 556, 12)):
        circ_o(cx, cy, r, (238, 164, 40), INK, 3)
    face(856, 574, 0.72, "grin")
    sweat(918, 518, 0.8)

    # meeting table: upturned tub lid, pea counters, thimble mugs
    shadow(512, 654, 230, 15, 85)
    poly_o([(392, 612), (632, 612), (606, 652), (418, 652)],
           (96, 150, 180), INK, 5)
    ell_o(512, 595, 206, 29, (176, 116, 72), INK, 6)
    ellipse(512, 594, 182, 20, (204, 146, 94))
    for cx, cy in ((420, 592), (452, 600), (586, 592), (612, 602)):
        circ_o(cx, cy, 11, GREEN, INK, 3)
    for cx in (486, 540):
        poly_o([(cx - 16, 562), (cx + 16, 562), (cx + 12, 592),
                (cx - 12, 592)], (230, 236, 242), INK, 4)
        ell_o(cx, 561, 16, 7, (120, 72, 40), INK, 3)
    # drumstick attendee peeking over the table
    ell_o(392, 531, 40, 53, (196, 112, 62), INK, 6)
    ellipse(388, 516, 22, 24, (226, 152, 96))
    line(392, 580, 392, 616, CREAM, 16)
    circ_o(380, 624, 13, CREAM, INK, 4)
    circ_o(404, 624, 13, CREAM, INK, 4)
    face(392, 526, 0.72, "caught")
    shelf(652)

    # ---- bottom shelf: cake caught + milk guard ------------------------
    blend_poly([(690, 800), (452, 726), (452, 900)], (255, 238, 160), 95)
    # milk carton guard with flashlight, beam on the cake
    shadow(782, 946, 96, 15)
    line(716, 838, 664, 806, INK, 12)
    poly_o([(664, 786), (700, 796), (696, 824), (660, 814)],
           (70, 80, 100), INK, 4)
    ell_o(657, 803, 11, 15, (255, 244, 180), INK, 4)
    poly_o([(712, 730), (782, 682), (852, 730)], (90, 160, 230), INK, 6)
    rrect_o(712, 728, 852, 946, 14, WHITE, INK, 6)
    rrect_o(712, 728, 852, 800, 14, (90, 160, 230), INK, 5)
    rect(718, 788, 846, 800, (90, 160, 230))
    circ_o(782, 872, 34, (200, 232, 250), INK, 4)
    text(782, 872, "MILK", 4, (40, 100, 170))
    face(782, 764, 0.85, "stern")
    rrect_o(756, 668, 808, 692, 8, RED, INK, 4)  # guard cap brim
    ellipse(759, 956, 23, 10, INK)
    ellipse(811, 956, 23, 10, INK)

    # the cake: a slice is GONE, fork hidden behind its back, halo on
    shadow(322, 946, 210, 17, 85)
    line(470, 856, 528, 900, INK, 11)  # arm hiding the fork
    for i in range(4):
        line(528 + i * 9, 900, 528 + i * 9, 862, (190, 200, 214), 6)
    line(528, 900, 556, 900, (190, 200, 214), 8)
    ell_o(322, 932, 204, 26, (220, 232, 242), INK, 5)  # plate
    rrect_o(152, 792, 492, 922, 26, PINK, INK, 6)
    rrect_o(152, 856, 492, 922, 26, (240, 110, 150), INK, 5)
    ell_o(322, 789, 170, 41, (255, 214, 228), INK, 6)  # frosting top
    for cx, ln in ((196, 34), (262, 48), (330, 30), (398, 44), (458, 28)):
        ellipse(cx, 798 + ln / 2, 15, ln / 2, (255, 214, 228))  # drips
        arc(cx, 798 + ln - 15, 15, 15, 0, 180, INK, 3.5)
    # the missing wedge, cut faces showing sponge layers
    poly_o([(492, 800), (492, 922), (392, 922)], (255, 232, 190), INK, 5)
    line(478, 848, 420, 896, PINK, 12)
    line(470, 824, 402, 890, (255, 248, 230), 10)
    for cx, cy in ((212, 782), (300, 766), (392, 782)):
        circ_o(cx, cy, 17, RED, INK, 4)
        circ(cx - 5, cy - 5, 5, (255, 170, 170))
        arc(cx + 13, cy - 20, 13, 14, 200, 330, DARK_GREEN, 5)
    face(300, 862, 1.05, "grin")
    sweat(176, 824, 1.0)
    sweat(452, 758, 0.9)
    arc(302, 715, 64, 21, 0, 360, YELLOW, 9)  # innocent halo
    text(140, 726, "z", 4, (70, 110, 160))
    text(110, 692, "Z", 6, (70, 110, 160))

    # ketchup bottle peeking from the left edge, also caught
    shadow(150, 946, 44, 10)
    rrect_o(116, 812, 184, 946, 20, RED, INK, 5)
    poly_o([(132, 812), (168, 812), (158, 778), (142, 778)], RED, INK, 5)
    rrect_o(136, 762, 164, 782, 6, WHITE, INK, 4)
    face(150, 866, 0.55, "caught")

    # crisper carrots asleep at bottom right
    rrect_o(856, 852, 920, 946, 12, (170, 220, 238), INK, 4)
    for cx, tilt in ((878, -8), (900, 6)):
        poly_o([(cx - 13, 856), (cx + 13, 856), (cx + tilt, 936)],
               ORANGE, INK, 4)
        line(cx, 856, cx - 10, 824, GREEN, 7)
        line(cx, 856, cx + 12, 822, GREEN, 7)

    # door frame edge + pizza's whispered order + crumb evidence
    rrect_o(92, 70, 932, 954, 28, None, INK, 6)
    line(96, 512, 96, 950, (200, 240, 250), 5)
    poly_o([(238, 408), (286, 462), (196, 412)], WHITE, INK, 4)
    rrect_o(104, 340, 404, 416, 30, WHITE, INK, 5)
    line(204, 410, 274, 410, WHITE, 9)
    text(254, 378, "act natural.", 4, INK)
    for cx, cy, r in ((548, 932, 7), (584, 944, 5), (618, 930, 6),
                       (650, 944, 4)):
        circ_o(cx, cy, r, (255, 214, 228), INK, 2.5)

# ------------------------------------------------------------- PNG output

def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += BUF[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw()
    try:
        parent = os.path.dirname(OUT)
        if parent:
            os.makedirs(parent, exist_ok=True)
        n = write_png(OUT)
        print("wrote", OUT, n, "bytes")
    except OSError:
        fallback = os.path.join(os.getcwd(), "entry.png")
        n = write_png(fallback)
        print("wrote", fallback, n, "bytes")


if __name__ == "__main__":
    main()
