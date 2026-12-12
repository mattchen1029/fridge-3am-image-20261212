#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A program that writes ONE 1024x1024 PNG to /output/entry.png:
the fridge door has just opened at 3 a.m. and the food is frozen
mid-secret-meeting, staring straight at whoever caught them.
Stdlib + Pillow only, drawn at 2x and downscaled for smooth edges.
"""

import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT = os.environ.get("FRIDGE_OUT", "/output/entry.png")
SIZE = 1024
SS = 2
W = SIZE * SS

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


def font(size):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    ):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size * SS)
            except Exception:
                pass
    try:
        return ImageFont.load_default(size=size * SS)
    except Exception:
        return ImageFont.load_default()


def b(*coords):
    return [c * SS for c in coords]


def rr(d, box, radius, fill=None, outline=None, width=4):
    d.rounded_rectangle(b(*box), radius=radius * SS, fill=fill,
                        outline=outline, width=max(1, int(width * SS)))


def ell(d, box, fill=None, outline=None, width=4):
    d.ellipse(b(*box), fill=fill, outline=outline,
              width=max(1, int(width * SS)))


def circ(d, cx, cy, r, fill=None, outline=None, width=4):
    ell(d, (cx - r, cy - r, cx + r, cy + r), fill, outline, width)


def poly(d, pts, fill=None, outline=None, width=4):
    flat = [(x * SS, y * SS) for x, y in pts]
    d.polygon(flat, fill=fill)
    if outline:
        d.line(flat + [flat[0]], fill=outline, width=int(width * SS),
               joint="curve")


def line(d, pts, fill=INK, width=6):
    d.line([(x * SS, y * SS) for x, y in pts], fill=fill,
           width=int(width * SS), joint="curve")
    for x, y in (pts[0], pts[-1]):  # round caps
        circ(d, x, y, width / 2, fill=fill)


def arc(d, box, start, end, fill=INK, width=5):
    d.arc(b(*box), start, end, fill=fill, width=int(width * SS))


def text(d, cx, cy, s, size, fill=INK, anchor="mm"):
    d.text((cx * SS, cy * SS), s, font=font(size), fill=fill, anchor=anchor)


def shadow(img, cx, cy, rx, ry, alpha=70):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.ellipse(b(cx - rx, cy - ry, cx + rx, cy + ry), fill=(8, 18, 40, alpha))
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(6 * SS)))


def glow(img, cx, cy, r, color=(255, 224, 140)):
    for i in range(14, 0, -1):
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer)
        rad = r * i / 14
        ld.ellipse(b(cx - rad, cy - rad * 0.82, cx + rad, cy + rad * 0.82),
                   fill=color + (13,))
        img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(10 * SS)))


def face(d, cx, cy, s=1.0, mood="caught", look=(0, 0)):
    """Wide caught-in-the-act eyes looking at the viewer, plus a mouth."""
    if mood == "sleep":
        arc(d, (cx - 30 * s, cy - 8 * s, cx - 4 * s, cy + 12 * s), 15, 165, INK, 4 * s)
        arc(d, (cx + 4 * s, cy - 8 * s, cx + 30 * s, cy + 12 * s), 15, 165, INK, 4 * s)
        ell(d, (cx - 6 * s, cy + 24 * s, cx + 6 * s, cy + 36 * s),
            (150, 90, 90), INK, 2.5 * s)
        return
    for dx in (-17, 17):
        ell(d, (cx + (dx - 13) * s, cy - 15 * s, cx + (dx + 13) * s,
                cy + 15 * s), WHITE, INK, 3.5 * s)
        circ(d, cx + dx * s + look[0] * s, cy + 1 * s + look[1] * s,
             6.5 * s, INK)
        circ(d, cx + dx * s + 2.5 * s + look[0] * s, cy - 2 * s + look[1] * s,
             2.2 * s, WHITE)
    if mood == "caught":      # small round 'o'
        ell(d, (cx - 8 * s, cy + 22 * s, cx + 8 * s, cy + 40 * s),
            (120, 52, 52), INK, 3 * s)
    elif mood == "grin":      # guilty frozen grin with teeth
        rr(d, (cx - 24 * s, cy + 20 * s, cx + 24 * s, cy + 42 * s),
           9 * s, WHITE, INK, 3.5 * s)
        for dx in (-12, 0, 12):
            line(d, [(cx + dx * s, cy + 22 * s), (cx + dx * s, cy + 40 * s)],
                 INK, 2.2 * s)
        line(d, [(cx - 23 * s, cy + 31 * s), (cx + 23 * s, cy + 31 * s)],
             INK, 2.2 * s)
    elif mood == "stern":
        line(d, [(cx - 30 * s, cy - 26 * s), (cx - 6 * s, cy - 17 * s)], INK, 6 * s)
        line(d, [(cx + 30 * s, cy - 26 * s), (cx + 6 * s, cy - 17 * s)], INK, 6 * s)
        line(d, [(cx - 16 * s, cy + 34 * s), (cx + 16 * s, cy + 34 * s)], INK, 5 * s)
    elif mood == "sleep":
        arc(d, (cx - 30 * s, cy - 8 * s, cx - 4 * s, cy + 12 * s), 15, 165, INK, 4 * s)
        arc(d, (cx + 4 * s, cy - 8 * s, cx + 30 * s, cy + 12 * s), 15, 165, INK, 4 * s)
        ell(d, (cx - 6 * s, cy + 24 * s, cx + 6 * s, cy + 36 * s),
            (150, 90, 90), INK, 2.5 * s)


def sweat(d, x, y, s=1.0):
    poly(d, [(x, y - 16 * s), (x + 10 * s, y + 6 * s), (x - 10 * s, y + 6 * s)],
         (140, 215, 250), INK, 3)
    circ(d, x, y + 6 * s, 10 * s, (140, 215, 250), INK, 3)


def shelf(d, img, y):
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    ld.rounded_rectangle(b(104, y, 920, y + 16), radius=8 * SS,
                         fill=(190, 235, 248, 165), outline=(240, 252, 255, 220),
                         width=3 * SS)
    img.alpha_composite(layer)
    d = ImageDraw.Draw(img)
    line(d, [(112, y + 4), (912, y + 4)], (245, 253, 255), 3)
    return d


def main():
    img = Image.new("RGBA", (W, W), (9, 14, 34, 255))
    d = ImageDraw.Draw(img)

    # ---- dark kitchen around the fridge ----------------------------------
    for i in range(160):
        t = i / 160
        col = (int(7 + 16 * t), int(11 + 22 * t), int(30 + 34 * t))
        d.rectangle([0, i * W // 160, W, (i + 1) * W // 160], fill=col)
    for x, y, r in ((28, 120, 3), (994, 200, 3), (20, 520, 2.5), (1002, 640, 2.5)):
        circ(d, x, y, r, (200, 220, 255))

    # ---- fridge body + icy interior --------------------------------------
    rr(d, (52, 30, 972, 994), 42, (27, 74, 94), INK, 7)
    rr(d, (62, 40, 962, 984), 36, None, (110, 190, 205), 3)
    inner = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    idr = ImageDraw.Draw(inner)
    for i in range(200):
        t = i / 200
        col = (int(126 - 62 * t), int(178 - 76 * t), int(206 - 66 * t), 255)
        idr.rectangle(b(92, 70 + i * 884 / 200, 932, 70 + (i + 1) * 884 / 200),
                      fill=col)
    mask = Image.new("L", (W, W), 0)
    ImageDraw.Draw(mask).rounded_rectangle(b(92, 70, 932, 954),
                                           radius=28 * SS, fill=255)
    img.paste(inner, (0, 0), mask)
    d = ImageDraw.Draw(img)
    # frost patches + back vents
    for cx, cy, rx, ry in ((180, 210, 90, 46), (850, 430, 80, 60),
                           (150, 760, 70, 90), (880, 150, 60, 34)):
        layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(layer).ellipse(b(cx - rx, cy - ry, cx + rx, cy + ry),
                                      fill=(245, 253, 255, 60))
        img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(14 * SS)))
    d = ImageDraw.Draw(img)
    for i in range(5):
        line(d, [(452 + i * 30, 150), (452 + i * 30, 196)], (120, 175, 200), 7)

    # ---- bulb + its warm cone over the meeting ---------------------------
    glow(img, 512, 128, 330)
    d = ImageDraw.Draw(img)
    cone = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(cone).polygon(
        [(x * SS, y * SS) for x, y in ((468, 140), (556, 140), (790, 660),
                                       (234, 660))], fill=(255, 230, 150, 42))
    img.alpha_composite(cone.filter(ImageFilter.GaussianBlur(16 * SS)))
    d = ImageDraw.Draw(img)
    rr(d, (482, 70, 542, 104), 8, (90, 105, 130), INK, 4)
    circ(d, 512, 132, 34, (255, 240, 170), INK, 5)
    circ(d, 500, 120, 10, WHITE)
    for ang in (200, 235, 270, 305, 340):
        x1 = 512 + 48 * math.cos(math.radians(ang))
        y1 = 132 + 48 * math.sin(math.radians(ang))
        x2 = 512 + 66 * math.cos(math.radians(ang))
        y2 = 132 + 66 * math.sin(math.radians(ang))
        line(d, [(x1, y1), (x2, y2)], YELLOW, 6)

    # ---- clock: 3:00 AM ---------------------------------------------------
    rr(d, (706, 92, 900, 172), 16, (16, 26, 48), INK, 5)
    circ(d, 742, 132, 17, (240, 246, 200), INK, 3)
    circ(d, 752, 124, 14, (16, 26, 48))
    text(d, 816, 130, "3:00", 50, (120, 240, 255))
    text(d, 876, 158, "AM", 18, (120, 240, 255))

    # sticky note
    note = Image.new("RGBA", (170 * SS, 150 * SS), (0, 0, 0, 0))
    nd = ImageDraw.Draw(note)
    nd.rounded_rectangle([4 * SS, 4 * SS, 166 * SS, 146 * SS], radius=8 * SS,
                         fill=(255, 226, 110, 255), outline=INK, width=4 * SS)
    nd.text((85 * SS, 48 * SS), "DO NOT", font=font(30), fill=INK, anchor="mm")
    nd.text((85 * SS, 92 * SS), "EAT!!", font=font(34), fill=RED, anchor="mm")
    img.alpha_composite(note.rotate(7, resample=Image.BICUBIC, expand=True),
                        (108 * SS, 88 * SS))
    d = ImageDraw.Draw(img)

    # ================= top shelf: sleepy eggs + jam =======================
    shadow(img, 250, 336, 130, 16)
    d = ImageDraw.Draw(img)
    poly(d, [(140, 286), (360, 286), (338, 338), (162, 338)],
         (214, 178, 140), INK, 5)
    for cx in (196, 252, 308):
        ell(d, (cx - 34, 214, cx + 34, 300), CREAM, INK, 5)
    face(d, 252, 256, 0.62, "sleep")
    text(d, 330, 206, "z", 34, (70, 110, 160))
    text(d, 356, 176, "Z", 46, (70, 110, 160))
    # jam jar, caught waving
    shadow(img, 452, 336, 62, 12)
    d = ImageDraw.Draw(img)
    line(d, [(492, 292), (534, 244)], INK, 9)
    circ(d, 538, 240, 12, RED, INK, 4)
    rr(d, (404, 238, 500, 338), 18, (206, 52, 84), INK, 5)
    rr(d, (398, 214, 506, 246), 10, (240, 240, 240), INK, 5)
    for x in range(416, 496, 18):
        line(d, [(x, 218), (x, 242)], RED, 7)
    rr(d, (420, 282, 484, 322), 8, CREAM, INK, 3)
    text(d, 452, 303, "JAM", 24, RED)
    face(d, 452, 264, 0.55, "caught")
    # leftover tub, lid ajar, one eye peeking
    shadow(img, 612, 336, 86, 13)
    d = ImageDraw.Draw(img)
    rr(d, (532, 252, 692, 338), 14, (250, 250, 246), INK, 5)
    rr(d, (524, 228, 700, 260), 12, (120, 200, 220), INK, 5)
    rr(d, (560, 282, 664, 322), 8, (255, 240, 200), INK, 3)
    text(d, 612, 303, "LEFTOVERS", 21, (150, 96, 40))
    circ(d, 612, 238, 15, WHITE, INK, 4)
    circ(d, 612, 240, 6.5, INK)
    d = shelf(d, img, 338)

    # ================= middle shelf: THE SECRET MEETING ===================
    # agenda board: their escape plan, a fridge door with an arrow out
    shadow(img, 512, 652, 300, 20, 80)
    d = ImageDraw.Draw(img)
    rr(d, (408, 356, 616, 512), 14, WHITE, INK, 6)
    rr(d, (408, 356, 616, 398), 14, RED, INK, 5)
    text(d, 512, 378, "TONIGHT", 30, WHITE)
    rr(d, (446, 416, 516, 496), 8, None, TEAL, 6)
    line(d, [(516, 456), (566, 456)], ORANGE, 10)
    poly(d, [(560, 438), (592, 456), (560, 474)], ORANGE, INK, 3)
    circ(d, 578, 424, 13, (240, 246, 200), INK, 3)
    circ(d, 585, 418, 11, WHITE)
    line(d, [(438, 512), (420, 560)], INK, 8)
    line(d, [(586, 512), (604, 560)], INK, 8)

    # pizza slice chairs the meeting, gavel frozen mid-bang
    shadow(img, 272, 650, 92, 15)
    d = ImageDraw.Draw(img)
    line(d, [(204, 528), (148, 470)], INK, 11)          # frozen mid-wave
    circ(d, 144, 464, 14, YELLOW, INK, 4)
    line(d, [(330, 540), (392, 492)], INK, 11)          # pointing at board
    circ(d, 396, 490, 13, YELLOW, INK, 4)
    poly(d, [(176, 424), (368, 424), (272, 652)], (250, 196, 84), INK, 6)
    rr(d, (168, 392, 376, 438), 22, (214, 140, 70), INK, 5)  # crust
    for cx in (210, 272, 334):
        circ(d, cx, 415, 7, (238, 176, 104))
    for cx, cy, r in ((228, 470, 21), (318, 462, 19), (272, 548, 18)):
        circ(d, cx, cy, r, RED, INK, 4)
        circ(d, cx - 6, cy - 6, 5, (255, 150, 140))
    for cx, cy in ((262, 452), (210, 530), (330, 530)):
        ell(d, (cx - 13, cy - 8, cx + 13, cy + 8), GREEN, INK, 3)
    face(d, 272, 500, 0.95, "caught")
    sweat(d, 356, 430, 0.9)
    # little feet
    ell(d, (224, 638, 272, 658), RED, INK, 4)
    ell(d, (278, 638, 326, 658), RED, INK, 4)

    # broccoli with a tiny tie, taking minutes
    shadow(img, 668, 650, 70, 13)
    d = ImageDraw.Draw(img)
    poly(d, [(646, 540), (690, 540), (700, 646), (636, 646)],
         (150, 205, 130), INK, 5)
    for cx, cy, r in ((622, 486, 44), (668, 452, 52), (714, 486, 44),
                       (644, 512, 40), (694, 512, 40)):
        circ(d, cx, cy, r, DARK_GREEN, INK, 5)
    for cx, cy in ((640, 470), (690, 440), (716, 500)):
        circ(d, cx, cy, 8, GREEN)
    poly(d, [(668, 548), (656, 574), (668, 616), (680, 574)], RED, INK, 3)
    face(d, 668, 500, 0.8, "caught")
    line(d, [(700, 580), (752, 606)], INK, 10)
    rr(d, (724, 566, 788, 626), 6, WHITE, INK, 4)
    for i in range(3):
        line(d, [(736, 584 + i * 14), (776, 584 + i * 14)], (150, 170, 200), 4)

    # cheese wedge, holding playing cards behind its back
    shadow(img, 838, 650, 78, 14)
    d = ImageDraw.Draw(img)
    for ang, col in ((-18, WHITE), (0, WHITE), (18, WHITE)):
        card = Image.new("RGBA", (64 * SS, 92 * SS), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle([3 * SS, 3 * SS, 61 * SS, 89 * SS], radius=8 * SS,
                             fill=col + (255,), outline=INK, width=4 * SS)
        cd.text((32 * SS, 46 * SS), "A", font=font(40), fill=RED, anchor="mm")
        img.alpha_composite(
            card.rotate(ang, resample=Image.BICUBIC, expand=True),
            (int((838 - 42 + ang * 1.6) * SS), int(470 * SS)))
    d = ImageDraw.Draw(img)
    poly(d, [(766, 646), (912, 646), (912, 520)], (255, 196, 56), INK, 6)
    for cx, cy, r in ((862, 600, 20), (820, 628, 13), (892, 556, 12)):
        circ(d, cx, cy, r, (238, 164, 40), INK, 3)
    face(d, 856, 574, 0.72, "grin")
    sweat(d, 916, 520, 0.8)

    # meeting table: an upturned tub lid, pea counters, thimble mugs
    shadow(img, 512, 654, 230, 16, 90)
    d = ImageDraw.Draw(img)
    poly(d, [(392, 612), (632, 612), (606, 652), (418, 652)],
         (96, 150, 180), INK, 5)
    ell(d, (306, 566, 718, 624), (176, 116, 72), INK, 6)
    ell(d, (330, 574, 694, 614), (204, 146, 94))
    for cx, cy in ((420, 592), (452, 600), (586, 592), (612, 602)):
        circ(d, cx, cy, 11, GREEN, INK, 3)
    for cx in (486, 540):
        poly(d, [(cx - 16, 562), (cx + 16, 562), (cx + 12, 592), (cx - 12, 592)],
             (230, 236, 242), INK, 4)
        ell(d, (cx - 16, 554, cx + 16, 568), (120, 72, 40), INK, 3)
    # drumstick attendee peeking over the table
    ell(d, (352, 478, 432, 584), (196, 112, 62), INK, 6)
    ell(d, (366, 492, 410, 540), (226, 152, 96))
    line(d, [(392, 580), (392, 618)], CREAM, 16)
    circ(d, 380, 624, 13, CREAM, INK, 4)
    circ(d, 404, 624, 13, CREAM, INK, 4)
    face(d, 392, 526, 0.72, "caught")
    d = shelf(d, img, 652)

    # ================= bottom shelf: cake caught + milk guard =============
    # milk carton guard with flashlight, beam on the cake
    beam = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(beam).polygon(
        [(x * SS, y * SS) for x, y in ((690, 800), (452, 726), (452, 900))],
        fill=(255, 238, 160, 105))
    img.alpha_composite(beam.filter(ImageFilter.GaussianBlur(10 * SS)))
    d = ImageDraw.Draw(img)
    shadow(img, 782, 946, 96, 16)
    d = ImageDraw.Draw(img)
    line(d, [(716, 838), (664, 806)], INK, 12)          # flashlight arm
    poly(d, [(664, 786), (700, 796), (696, 824), (660, 814)], (70, 80, 100), INK, 4)
    ell(d, (646, 788, 668, 818), (255, 244, 180), INK, 4)
    poly(d, [(712, 730), (782, 682), (852, 730)], (90, 160, 230), INK, 6)
    rr(d, (712, 728, 852, 946), 14, WHITE, INK, 6)
    rr(d, (712, 728, 852, 800), 14, (90, 160, 230), INK, 5)
    circ(d, 782, 872, 34, (200, 232, 250), INK, 4)
    text(d, 782, 874, "MILK", 30, (40, 100, 170))
    face(d, 782, 764, 0.85, "stern")
    rr(d, (756, 668, 808, 692), 8, RED, INK, 4)         # guard cap brim
    ell(d, (736, 946, 782, 966), INK)
    ell(d, (788, 946, 834, 966), INK)

    # the cake: a slice is GONE, fork hidden behind its back, halo on
    shadow(img, 322, 946, 210, 18, 90)
    d = ImageDraw.Draw(img)
    line(d, [(470, 856), (528, 900)], INK, 11)          # arm hiding the fork
    for i in range(4):
        line(d, [(528 + i * 9, 900), (528 + i * 9, 862)], (190, 200, 214), 6)
    line(d, [(528, 900), (556, 900)], (190, 200, 214), 8)
    ell(d, (118, 906, 526, 958), (220, 232, 242), INK, 5)   # plate
    rr(d, (152, 792, 492, 922), 26, (248, 150, 178), INK, 6)
    rr(d, (152, 856, 492, 922), 26, (240, 110, 150), INK, 5)
    ell(d, (152, 748, 492, 830), (255, 214, 228), INK, 6)   # frosting top
    for cx, ln in ((196, 34), (262, 48), (330, 30), (398, 44), (458, 28)):
        ell(d, (cx - 15, 798, cx + 15, 798 + ln), (255, 214, 228))  # drips
        arc(d, (cx - 15, 798 + ln - 30, cx + 15, 798 + ln), 0, 180, INK, 3.5)
    # the missing wedge, cut faces showing sponge layers
    poly(d, [(492, 800), (492, 922), (392, 922)], (255, 232, 190), INK, 5)
    line(d, [(478, 848), (420, 896)], PINK, 12)
    line(d, [(470, 824), (402, 890)], (255, 248, 230), 10)
    for cx, cy in ((212, 782), (300, 766), (392, 782)):
        circ(d, cx, cy, 17, RED, INK, 4)
        circ(d, cx - 5, cy - 5, 5, (255, 170, 170))
        arc(d, (cx, cy - 34, cx + 26, cy - 6), 200, 330, DARK_GREEN, 5)
    face(d, 300, 862, 1.05, "grin")
    sweat(d, 176, 824, 1.0)
    sweat(d, 452, 760, 0.9)
    arc(d, (238, 694, 366, 736), 0, 360, YELLOW, 9)     # innocent halo
    text(d, 140, 726, "z", 32, (70, 110, 160))
    text(d, 112, 696, "Z", 44, (70, 110, 160))

    # ketchup bottle peeking from the left edge, also caught
    shadow(img, 150, 946, 44, 10)
    d = ImageDraw.Draw(img)
    rr(d, (116, 812, 184, 946), 20, RED, INK, 5)
    poly(d, [(132, 812), (168, 812), (158, 778), (142, 778)], RED, INK, 5)
    rr(d, (136, 762, 164, 782), 6, WHITE, INK, 4)
    face(d, 150, 866, 0.55, "caught")

    # crisper carrots asleep at bottom right
    rr(d, (856, 852, 920, 946), 12, (170, 220, 238), INK, 4)
    for cx, tilt in ((878, -8), (900, 6)):
        poly(d, [(cx - 13, 856), (cx + 13, 856), (cx + tilt, 936)],
             ORANGE, INK, 4)
        line(d, [(cx, 856), (cx - 10, 824)], GREEN, 7)
        line(d, [(cx, 856), (cx + 12, 822)], GREEN, 7)

    # ---- door frame edge + speech bubble ---------------------------------
    rr(d, (92, 70, 932, 954), 28, None, INK, 6)
    line(d, [(92, 512), (92, 954)], (200, 240, 250), 5)
    # pizza whispers the plan
    poly(d, [(238, 408), (286, 462), (196, 412)], WHITE, INK, 4)
    rr(d, (118, 344, 390, 416), 30, WHITE, INK, 5)
    line(d, [(204, 410), (274, 410)], WHITE, 9)
    text(d, 254, 381, "act natural.", 40, INK)
    # crumbs trailing away from the cake: the evidence
    for cx, cy, r in ((548, 932, 7), (584, 944, 5), (618, 930, 6), (650, 944, 4)):
        circ(d, cx, cy, r, (255, 214, 228), INK, 2.5)

    out = img.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
    try:
        os.makedirs(os.path.dirname(OUT) or ".", exist_ok=True)
        out.save(OUT, "PNG", optimize=True)
        print("wrote", OUT)
    except OSError:
        fallback = os.path.join(os.getcwd(), "entry.png")
        out.save(fallback, "PNG", optimize=True)
        print("wrote", fallback)


if __name__ == "__main__":
    main()
