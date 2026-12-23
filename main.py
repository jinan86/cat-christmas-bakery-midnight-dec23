#!/usr/bin/env python3
"""Caught at Midnight: a cat secretly running a Christmas bakery.

Stdlib-only procedural illustration. Renders at 2x and box-downsamples
to a deterministic 1024x1024 PNG at /output/entry.png
(honouring MAKEFUN_OUTPUT_DIR when set).
"""
import math
import os
import struct
import zlib
from pathlib import Path

W = H = 1024
SS = 2                      # supersample factor for smooth edges
CW, CH = W * SS, H * SS

# ---- palette: warm seasonal storybook -------------------------------------
INK    = (62, 34, 24)       # warm dark brown outline
WALL_T = (31, 74, 70)       # deep teal night wall, top
WALL_B = (52, 96, 84)       # ... warming toward the counter
GLOW   = (86, 118, 92)      # lamplight wash on the wall
FLOOR  = (110, 66, 38)
FLOOR2 = (92, 53, 30)
WOOD   = (146, 90, 48)
WOOD_D = (104, 60, 32)
CREAM  = (250, 238, 214)
PAPER  = (255, 248, 230)
RED    = (178, 44, 44)
RED_D  = (138, 30, 34)
GREEN  = (46, 112, 62)
GREEN_D= (32, 84, 48)
GOLD   = (240, 178, 74)
BRICK  = (150, 76, 54)
BRICK_D= (122, 58, 42)
FIRE   = (246, 128, 36)
FIRE_Y = (255, 205, 92)
NIGHT  = (24, 42, 74)
SNOW   = (238, 246, 252)
CAT    = (232, 138, 58)     # ginger tabby
CAT_D  = (196, 102, 38)
CAT_C  = (252, 226, 188)    # cream muzzle / belly
PINK   = (240, 140, 140)
DOUGH  = (238, 204, 150)
CRUST  = (196, 124, 58)
CHOCO  = (96, 52, 30)

canvas = [bytearray(CW * 3) for _ in range(CH)]


def _px(x, y, c):
    if 0 <= x < CW and 0 <= y < CH:
        row = canvas[y]
        i = x * 3
        row[i], row[i + 1], row[i + 2] = c


def rect(x, y, w, h, c):
    x0, y0 = int(x * SS), int(y * SS)
    x1, y1 = int((x + w) * SS), int((y + h) * SS)
    seg = bytes(c) * max(0, x1 - x0)
    for yy in range(max(0, y0), min(CH, y1)):
        canvas[yy][x0 * 3:x1 * 3] = seg


def ellipse(cx, cy, rx, ry, c):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(max(0, int(cy - ry)), min(CH, int(cy + ry) + 1)):
        t = (yy - cy) / ry
        if abs(t) >= 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        x0, x1 = max(0, int(cx - dx)), min(CW, int(cx + dx))
        canvas[yy][x0 * 3:x1 * 3] = bytes(c) * (x1 - x0)


def circle(cx, cy, r, c):
    ellipse(cx, cy, r, r, c)


def ring(cx, cy, r, thick, c, a0=0.0, a1=360.0):
    steps = max(24, int(r * SS * 2))
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        circle(cx + r * math.cos(a), cy + r * math.sin(a), thick / 2, c)


def poly(points, c):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(max(0, int(min(ys))), min(CH, int(max(ys)) + 1)):
        nodes = []
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                nodes.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            x0, x1 = max(0, int(nodes[i])), min(CW, int(nodes[i + 1]))
            if x1 > x0:
                canvas[yy][x0 * 3:x1 * 3] = bytes(c) * (x1 - x0)


def line(x0, y0, x1, y1, thick, c):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(2, int(dist * SS))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, thick / 2, c)


def curve(p0, p1, p2, thick, c):
    steps = 90
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        circle(x, y, thick / 2, c)


def rrect(x, y, w, h, r, c):
    rect(x + r, y, w - 2 * r, h, c)
    rect(x, y + r, w, h - 2 * r, c)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, c)


# ---- tiny 5x7 bitmap font for the signs ------------------------------------
FONT = {
    "A": "01110 10001 10001 11111 10001 10001 10001",
    "B": "11110 10001 10001 11110 10001 10001 11110",
    "C": "01110 10001 10000 10000 10000 10001 01110",
    "D": "11100 10010 10001 10001 10001 10010 11100",
    "E": "11111 10000 10000 11110 10000 10000 11111",
    "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01110 10001 10000 10111 10001 10001 01111",
    "H": "10001 10001 10001 11111 10001 10001 10001",
    "I": "01110 00100 00100 00100 00100 00100 01110",
    "K": "10001 10010 10100 11000 10100 10010 10001",
    "L": "10000 10000 10000 10000 10000 10000 11111",
    "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 10101 10011 10001 10001 10001",
    "O": "01110 10001 10001 10001 10001 10001 01110",
    "P": "11110 10001 10001 11110 10000 10000 10000",
    "R": "11110 10001 10001 11110 10100 10010 10001",
    "S": "01111 10000 10000 01110 00001 00001 11110",
    "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110",
    "W": "10001 10001 10001 10101 10101 11011 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100",
    ":": "00000 00100 00100 00000 00100 00100 00000",
    "!": "00100 00100 00100 00100 00100 00000 00100",
    " ": "00000 00000 00000 00000 00000 00000 00000",
}


def text(cx, y, s, scale, c):
    w = len(s) * 6 * scale - scale
    x = cx - w / 2
    for ch in s:
        rows = FONT[ch].split()
        for r, row in enumerate(rows):
            for col, bit in enumerate(row):
                if bit == "1":
                    rect(x + col * scale, y + r * scale, scale, scale, c)
        x += 6 * scale


def pie(cx, cy, r):
    ellipse(cx, cy, r, r * 0.42, INK)
    ellipse(cx, cy - 2, r - 3, r * 0.42 - 3, CRUST)
    ellipse(cx, cy - 4, r * 0.55, r * 0.22, DOUGH)
    circle(cx, cy - 6, 4, RED)


def gingerbread_man(cx, cy, s):
    circle(cx, cy - 34 * s, 17 * s, CHOCO)
    rrect(cx - 15 * s, cy - 20 * s, 30 * s, 46 * s, 13 * s, CHOCO)
    line(cx - 13 * s, cy - 8 * s, cx - 36 * s, cy + 8 * s, 15 * s, CHOCO)
    line(cx + 13 * s, cy - 8 * s, cx + 36 * s, cy + 8 * s, 15 * s, CHOCO)
    line(cx - 7 * s, cy + 22 * s, cx - 16 * s, cy + 48 * s, 16 * s, CHOCO)
    line(cx + 7 * s, cy + 22 * s, cx + 16 * s, cy + 48 * s, 16 * s, CHOCO)
    circle(cx - 6 * s, cy - 38 * s, 2.6 * s, PAPER)
    circle(cx + 6 * s, cy - 38 * s, 2.6 * s, PAPER)
    ring(cx, cy - 30 * s, 7 * s, 2.4 * s, PAPER, 20, 160)
    for i, c in enumerate((RED, GREEN, GOLD)):
        circle(cx, cy - 8 * s + i * 13 * s, 3.4 * s, c)


def draw():
    # wall with a warm vertical falloff + lamplight wash
    for y in range(0, 780):
        t = y / 780
        c = tuple(int(WALL_T[i] + (WALL_B[i] - WALL_T[i]) * t) for i in range(3))
        rect(0, y, W, 1, c)
    ellipse(512, 430, 470, 360, GLOW)
    ellipse(512, 440, 360, 280, (98, 130, 98))
    # floor boards
    rect(0, 780, W, 244, FLOOR)
    for i in range(7):
        rect(0, 780 + i * 36, W, 4, FLOOR2)
    for x in range(60, W, 190):
        rect(x, 780, 4, 244, FLOOR2)
    ellipse(512, 905, 430, 90, (126, 78, 44))          # rug glow
    ellipse(512, 905, 400, 78, RED_D)
    ellipse(512, 905, 368, 64, (158, 52, 48))

    # ---- snowy window, left -------------------------------------------
    rrect(52, 96, 292, 404, 26, INK)
    rrect(64, 108, 268, 380, 20, WOOD_D)
    rrect(80, 124, 236, 348, 14, NIGHT)
    circle(262, 188, 34, (250, 240, 200))               # moon
    circle(248, 178, 30, NIGHT)
    for i in range(46):                                  # deterministic snow
        x = 92 + (i * 67) % 212
        y = 138 + (i * 89) % 300
        circle(x, y, 2.5 + (i % 3), SNOW)
    poly([(80, 430), (170, 372), (250, 416), (316, 384), (316, 472), (80, 472)], SNOW)
    poly([(80, 452), (200, 408), (316, 444), (316, 472), (80, 472)], (214, 232, 244))
    rect(192, 124, 12, 348, WOOD_D)                      # muntins
    rect(80, 288, 236, 12, WOOD_D)
    rrect(44, 492, 308, 22, 8, WOOD)                     # sill + snow cap
    rrect(52, 484, 292, 16, 8, SNOW)
    # CLOSED sign hanging in the window: the humans think it is shut
    line(150, 300, 198, 340, 4, INK)
    line(246, 300, 198, 340, 4, INK)
    rrect(118, 338, 160, 62, 10, INK)
    rrect(124, 344, 148, 50, 8, PAPER)
    text(198, 356, "CLOSED", 3.4, RED_D)

    # ---- brick oven, right, fire going --------------------------------
    rrect(688, 268, 308, 512, 22, INK)
    rrect(698, 278, 288, 492, 18, BRICK)
    for row in range(12):
        y = 300 + row * 40
        rect(698, y, 288, 4, BRICK_D)
        for col in range(4):
            rect(720 + col * 72 + (36 if row % 2 else 0), y - 36, 4, 36, BRICK_D)
    rrect(668, 238, 348, 44, 14, INK)                    # mantel
    rrect(676, 246, 332, 30, 10, WOOD)
    rect(872, 150, 64, 96, BRICK)                        # chimney
    rect(864, 138, 80, 18, BRICK_D)
    for i, (x, y, r) in enumerate(((904, 118, 15), (926, 92, 20), (956, 62, 26))):
        circle(x, y, r, (196, 208, 216))                 # smoke puffs
    ellipse(842, 532, 118, 132, INK)                     # oven mouth
    ellipse(842, 532, 106, 120, (58, 26, 18))
    ellipse(842, 576, 88, 72, FIRE)                      # fire glow
    ellipse(842, 596, 62, 50, FIRE_Y)
    for x, h, c in ((792, 96, FIRE), (842, 128, FIRE_Y), (892, 92, FIRE)):
        poly([(x - 26, 638), (x, 638 - h), (x + 26, 638)], c)
    rect(762, 626, 160, 18, CHOCO)                       # logs
    rect(782, 610, 120, 16, (74, 42, 24))
    rrect(724, 656, 236, 20, 8, WOOD_D)                  # hearth shelf
    pie(776, 652, 34)
    pie(848, 652, 34)
    pie(916, 652, 30)
    # stockings on the mantel
    for x, c in ((724, RED), (790, GREEN)):
        rrect(x, 276, 30, 52, 8, c)
        ellipse(x + 26, 330, 22, 13, c)
        rect(x - 3, 270, 36, 14, PAPER)

    # ---- wall clock at midnight ---------------------------------------
    circle(668, 162, 58, INK)
    circle(668, 162, 50, PAPER)
    for a in range(0, 360, 30):
        r = math.radians(a)
        circle(668 + 41 * math.sin(r), 162 - 41 * math.cos(r), 3.4, INK)
    line(668, 162, 668, 126, 7, INK)                     # both hands on 12
    line(668, 162, 682, 134, 5, RED)
    circle(668, 162, 6, RED)

    # ---- shelf with jars, centre-left ---------------------------------
    for x, c, h in ((112, GOLD, 44), (160, RED, 54), (282, GREEN, 46)):
        rrect(x - 17, 492 - h, 34, h, 8, c)
        rect(x - 19, 492 - h - 9, 38, 11, WOOD_D)
        ellipse(x, 492 - h / 2, 10, 13, PAPER)

    # ---- string lights across the top ---------------------------------
    bulbs = (RED, GOLD, GREEN, (110, 180, 240), (240, 140, 190))
    for j, (x0, x1, sag) in enumerate(((0, 360, 96), (340, 700, 110), (680, 1024, 92))):
        curve((x0, 26), ((x0 + x1) / 2, sag), (x1, 26), 4, INK)
        for i in range(9):
            t = (i + 0.5) / 9
            x = (1 - t) ** 2 * x0 + 2 * (1 - t) * t * ((x0 + x1) / 2) + t * t * x1
            y = (1 - t) ** 2 * 26 + 2 * (1 - t) * t * sag + t * t * 26
            c = bulbs[(i + j) % len(bulbs)]
            circle(x, y + 16, 17, tuple(min(255, v + 90) for v in c))   # halo
            line(x, y, x, y + 10, 5, INK)
            circle(x, y + 19, 10, c)
            circle(x - 3, y + 15, 3, PAPER)

    # ---- wreath on the wall -------------------------------------------
    ring(842, 356, 44, 26, GREEN_D)
    ring(842, 356, 44, 17, GREEN)
    for a in range(0, 360, 36):
        r = math.radians(a)
        circle(842 + 44 * math.cos(r), 356 + 44 * math.sin(r), 5.5, RED)
    poly([(842, 400), (820, 424), (842, 418), (864, 424)], RED)   # bow
    circle(842, 402, 7, RED_D)

    # ================= THE CAT, caught in charge ========================
    # tail curling out from behind the counter, striped, bell on the tip
    curve((640, 712), (792, 700), (742, 512), 46, INK)
    curve((640, 712), (792, 700), (742, 512), 36, CAT)
    line(726, 566, 762, 556, 13, CAT_D)                  # tail stripes
    line(722, 606, 760, 598, 13, CAT_D)
    circle(742, 508, 15, GOLD)                           # jingle bell
    circle(742, 513, 4, INK)
    circle(736, 502, 4.5, PAPER)

    # body + apron (counter will cover the bottom)
    ellipse(500, 648, 178, 196, INK)
    ellipse(500, 642, 166, 186, CAT)
    ellipse(500, 690, 104, 128, CAT_C)                   # cream belly
    poly([(412, 560), (588, 560), (622, 820), (378, 820)], PAPER)   # apron
    poly([(412, 560), (588, 560), (596, 620), (404, 620)], (244, 228, 200))
    line(412, 560, 588, 560, 8, RED)
    line(404, 676, 596, 676, 6, RED)
    rrect(458, 596, 84, 66, 10, (244, 228, 200))         # apron pocket
    line(458, 596, 542, 596, 5, RED)
    line(440, 560, 462, 486, 12, PAPER)                  # apron straps
    line(560, 560, 538, 486, 12, PAPER)

    # left arm down to the rolling pin; right arm raised, paw to mouth
    curve((372, 596), (300, 660), (318, 726), 62, INK)
    curve((372, 596), (300, 660), (318, 726), 50, CAT)
    curve((624, 590), (700, 540), (606, 478), 62, INK)
    curve((624, 590), (700, 540), (606, 478), 50, CAT)
    for x, y in ((330, 664), (668, 552)):                # arm stripes
        circle(x, y, 24, CAT_D)

    # ears (one flopped under the chef hat, one up and listening)
    poly([(384, 330), (356, 176), (478, 258)], INK)
    poly([(392, 316), (372, 200), (462, 262)], CAT)
    poly([(398, 292), (388, 226), (440, 264)], PINK)
    poly([(616, 330), (652, 190), (524, 256)], INK)
    poly([(608, 316), (636, 212), (540, 262)], CAT)
    poly([(602, 292), (620, 234), (562, 264)], PINK)

    # head
    ellipse(500, 392, 172, 150, INK)
    ellipse(500, 386, 160, 140, CAT)
    for x in (452, 500, 548):                            # forehead stripes
        line(x, 262, x, 306, 15, CAT_D)
    ellipse(500, 452, 96, 66, CAT_C)                     # muzzle
    ellipse(392, 438, 34, 22, (244, 170, 120))           # cheeks
    ellipse(608, 438, 34, 22, (244, 170, 120))
    # wide caught-in-the-act eyes, staring straight at the viewer
    for x in (436, 564):
        ellipse(x, 386, 40, 46, INK)
        ellipse(x, 386, 34, 40, PAPER)
        ellipse(x, 392, 17, 26, (52, 110, 66))
        ellipse(x, 392, 8, 19, INK)
        circle(x - 8, 376, 7, PAPER)
        curve((x - 42, 330), (x, 306), (x + 42, 330), 9, INK)   # raised brows
    poly([(482, 436), (518, 436), (500, 456)], RED)      # nose
    ellipse(500, 482, 17, 21, INK)                       # little "o" of surprise
    ellipse(500, 484, 11, 15, (120, 44, 44))
    circle(500, 430, 9, PAPER)                           # flour on the nose
    circle(486, 424, 6, PAPER)
    for s in (-1, 1):                                    # whiskers
        for dy in (-14, 2, 18):
            line(500 + s * 62, 448 + dy // 2, 500 + s * 168, 438 + dy, 4, PAPER)

    # chef hat, slightly askew, holly sprig tucked in the band
    ellipse(486, 238, 128, 34, INK)
    for x, y, r in ((408, 196, 56), (486, 168, 72), (564, 196, 56)):
        circle(x, y, r + 6, INK)
        circle(x, y, r, PAPER)
    rrect(392, 214, 188, 52, 16, PAPER)
    rect(392, 252, 188, 12, (232, 218, 192))
    circle(566, 240, 11, GREEN)
    circle(584, 230, 11, GREEN)
    circle(575, 246, 7, RED)

    # shushing paw pressed beside the mouth: "shhh, nobody knows"
    ellipse(606, 478, 44, 52, INK)
    ellipse(606, 474, 36, 45, CAT)
    for dx in (-18, 0, 18):
        line(606 + dx, 440, 606 + dx, 466, 5, CAT_D)
    ellipse(606, 496, 22, 18, CAT_C)                     # paw pad
    circle(606, 452, 10, PAPER)                          # floury paw

    # ---- counter -------------------------------------------------------
    rrect(70, 716, 884, 196, 16, INK)
    rrect(80, 726, 864, 176, 12, RED_D)
    for i in range(5):                                   # panelled front
        x = 112 + i * 168
        rrect(x, 756, 136, 116, 10, (122, 36, 40))
        rrect(x + 12, 768, 112, 92, 8, RED_D)
    for gx in (196, 512, 828):                           # holly garland swags
        curve((gx - 130, 738), (gx, 792), (gx + 130, 738), 17, GREEN_D)
        curve((gx - 130, 738), (gx, 792), (gx + 130, 738), 10, GREEN)
        for i in range(7):
            t = i / 6
            x = (1 - t) ** 2 * (gx - 130) + 2 * (1 - t) * t * gx + t * t * (gx + 130)
            y = (1 - t) ** 2 * 738 + 2 * (1 - t) * t * 792 + t * t * 738
            circle(x, y, 6, RED if i % 2 else GOLD)
    rrect(52, 684, 920, 44, 14, INK)                     # counter top
    rrect(60, 690, 904, 32, 12, WOOD)
    ellipse(430, 706, 300, 15, (250, 244, 228))          # flour dusting
    ellipse(210, 712, 120, 11, (250, 244, 228))
    ellipse(790, 710, 130, 11, (250, 244, 228))
    for x, y in ((250, 706), (300, 714), (660, 708), (712, 716)):   # paw prints
        ellipse(x, y, 13, 9, (226, 210, 184))
        for dx in (-12, 0, 12):
            circle(x + dx, y - 11, 5, (226, 210, 184))

    # left paw on the rolling pin, mid-roll on a sheet of dough
    ellipse(338, 700, 118, 20, DOUGH)
    rrect(246, 664, 190, 34, 17, INK)
    rrect(252, 668, 178, 26, 13, (214, 164, 104))
    rrect(216, 674, 40, 15, 7, WOOD_D)
    rrect(426, 674, 40, 15, 7, WOOD_D)
    ellipse(322, 668, 42, 34, INK)
    ellipse(322, 664, 35, 28, CAT)
    for dx in (-16, 0, 16):
        line(322 + dx, 642, 322 + dx, 662, 5, CAT_D)
    circle(306, 650, 9, PAPER)                           # floury paw

    # gingerbread house on the counter, left
    rrect(96, 592, 150, 104, 8, INK)
    rrect(103, 599, 136, 90, 6, CHOCO)
    poly([(86, 600), (171, 522), (256, 600)], INK)
    poly([(96, 598), (171, 534), (246, 598)], (122, 70, 38))
    poly([(96, 598), (171, 534), (246, 598), (232, 598), (171, 548), (110, 598)], PAPER)
    rrect(150, 634, 42, 55, 16, (74, 42, 24))            # door
    circle(184, 664, 4, GOLD)
    for x in (122, 220):
        rrect(x - 15, 620, 30, 30, 6, GOLD)
        rect(x - 2, 620, 4, 30, CHOCO)
        rect(x - 15, 633, 30, 4, CHOCO)
    for i, x in enumerate(range(112, 236, 24)):          # icing dots + sweets
        circle(x, 606, 6, (RED, GREEN, GOLD, PINK)[i % 4])

    # cake stand with mince pies, right of the cat
    line(806, 694, 806, 640, 12, GOLD)
    ellipse(806, 698, 52, 10, GOLD)
    ellipse(806, 634, 104, 20, INK)
    ellipse(806, 630, 98, 17, PAPER)
    pie(748, 622, 38)
    pie(820, 616, 42)
    pie(884, 624, 34)
    gingerbread_man(492, 640, 0.78)                       # a finished gingerbread man

    # mixing bowl + whisk, front centre-right
    poly([(540, 668), (646, 668), (622, 716), (564, 716)], INK)
    poly([(548, 672), (638, 672), (618, 710), (568, 710)], (70, 120, 150))
    ellipse(593, 670, 45, 11, DOUGH)
    line(624, 668, 664, 612, 8, WOOD_D)
    ellipse(668, 604, 15, 20, (190, 196, 200))
    ellipse(668, 604, 9, 14, (214, 220, 224))

    # flour sack on the floor + spilled flour + a mouse accomplice
    rrect(96, 836, 118, 118, 20, INK)
    rrect(104, 844, 102, 102, 16, (232, 216, 184))
    ellipse(155, 848, 46, 14, PAPER)
    text(155, 892, "FLOUR", 3.2, CHOCO)
    ellipse(262, 950, 58, 13, (250, 244, 228))
    ellipse(316, 960, 36, 10, (250, 244, 228))
    ellipse(226, 962, 30, 9, (250, 244, 228))
    ellipse(856, 956, 40, 26, INK)                       # mouse body
    ellipse(856, 952, 34, 21, (168, 164, 170))
    circle(822, 940, 17, (168, 164, 170))                # mouse head
    circle(816, 922, 11, (168, 164, 170))                # ear
    circle(816, 922, 6, PINK)
    circle(814, 938, 4, INK)
    curve((892, 962), (940, 980), (956, 940), 6, PINK)   # tail
    ellipse(856, 926, 20, 10, PAPER)                     # tiny mouse chef hat
    rrect(840, 926, 32, 12, 5, PAPER)

    # hanging sign over the counter, the secret in plain sight
    # small chalkboard low on the counter front
    rrect(392, 800, 240, 84, 10, INK)
    rrect(400, 808, 224, 68, 8, (40, 66, 60))
    text(512, 818, "SHHH!", 3.6, GOLD)
    text(512, 850, "MIDNIGHT BAKERY", 2.6, PAPER)


def render_png() -> bytes:
    draw()
    # box-downsample SSxSS -> 1024x1024
    raw = bytearray()
    for y in range(H):
        raw.append(0)                                    # filter: none
        rows = canvas[y * SS:(y + 1) * SS]
        for x in range(W):
            i = x * SS * 3
            for ch in range(3):
                s = 0
                for r in rows:
                    s += r[i + ch] + r[i + 3 + ch]
                raw.append(s // (SS * SS))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def validate(data: bytes) -> bool:
    """Gate check: whole PNG, <=1 MiB, <=1024x1024, intact chunks."""
    if not (0 < len(data) <= 1024 * 1024):
        return False
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return False
    pos, seen_ihdr, seen_iend = 8, False, False
    while pos + 12 <= len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        tag = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        if len(body) != length:
            return False
        (crc,) = struct.unpack(">I", data[pos + 8 + length:pos + 12 + length])
        if crc != zlib.crc32(tag + body) & 0xFFFFFFFF:
            return False
        if tag == b"IHDR":
            w, h = struct.unpack(">II", body[:8])
            if not (0 < w <= 1024 and 0 < h <= 1024):
                return False
            seen_ihdr = True
        if tag == b"IEND":
            seen_iend = True
            pos += 12 + length
            break
        pos += 12 + length
    return seen_ihdr and seen_iend and pos == len(data)


def main() -> int:
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    data = render_png()
    if not validate(data):
        raise SystemExit("rendered image failed the gate check")
    (out_dir / "entry.png").write_bytes(data)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
