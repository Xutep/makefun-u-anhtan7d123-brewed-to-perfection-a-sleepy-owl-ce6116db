"""Brewed to Perfection: a sleepy owl barista's first latte art.

A deterministic, standard-library-only storybook illustration rendered
pixel by pixel: a tiny ruffled owl in a cafe apron, one eye half shut,
pouring steamed milk into an oversized mug whose foam heart came out
hilariously crooked. Writes /output/entry.png (1024x1024).
"""

import math
import os
import struct
import zlib

W = 1024
S = 2                      # supersample factor, box-downsampled at the end
DW = W * S
buf = bytearray(DW * DW * 3)


def blend(x, y, rgb, a=1.0):
    if 0 <= x < DW and 0 <= y < DW:
        i = (y * DW + x) * 3
        if a >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = rgb
        else:
            buf[i] = int(buf[i] * (1 - a) + rgb[0] * a)
            buf[i + 1] = int(buf[i + 1] * (1 - a) + rgb[1] * a)
            buf[i + 2] = int(buf[i + 2] * (1 - a) + rgb[2] * a)


def span(y, x0, x1, rgb, a=1.0):
    y = int(round(y * S))
    if not 0 <= y < DW:
        return
    x0 = max(0, int(round(x0 * S)))
    x1 = min(DW - 1, int(round(x1 * S)))
    if x1 < x0:
        return
    if a >= 1.0:
        row = bytes(rgb) * (x1 - x0 + 1)
        i = (y * DW + x0) * 3
        buf[i:i + len(row)] = row
    else:
        for x in range(x0, x1 + 1):
            blend(x, y, rgb, a)


def rect(x0, y0, x1, y1, rgb, a=1.0):
    y = y0
    while y <= y1:
        span(y, x0, x1, rgb, a)
        y += 1.0 / S


def ellipse(cx, cy, rx, ry, rgb, a=1.0):
    steps = int(ry * 2 * S) + 1
    for k in range(steps + 1):
        dy = -ry + 2 * ry * k / steps
        half = rx * math.sqrt(max(0.0, 1.0 - (dy / ry) ** 2))
        span(cy + dy, cx - half, cx + half, rgb, a)


def ring(cx, cy, rx, ry, thick, rgb, a=1.0, a0=0.0, a1=360.0):
    steps = max(24, int((a1 - a0) * 2))
    for k in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * k / steps)
        ellipse(cx + rx * math.cos(t), cy + ry * math.sin(t),
                thick, thick, rgb, a)


def polygon(pts, rgb, a=1.0):
    ys = [p[1] for p in pts]
    y = min(ys)
    while y <= max(ys):
        xs = []
        for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], rgb, a)
        y += 1.0 / S


def line(p, q, thick, rgb, a=1.0):
    dist = math.hypot(q[0] - p[0], q[1] - p[1])
    steps = max(1, int(dist * S))
    for k in range(steps + 1):
        t = k / steps
        ellipse(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t,
                thick, thick, rgb, a)


def polyline(pts, thick, rgb, a=1.0):
    for p, q in zip(pts, pts[1:]):
        line(p, q, thick, rgb, a)


def curve(p0, p1, p2, thick, rgb, a=1.0, taper=0.0):
    steps = 90
    for k in range(steps + 1):
        t = k / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        r = thick * (1 - taper * t)
        ellipse(x, y, r, r, rgb, a)


def heart(cx, cy, size, rgb, rot=0.0, squash=1.0, bend=0.0, a=1.0):
    """Parametric heart; bend drags the tip sideways for the crooked gag."""
    pts = []
    for k in range(140):
        t = 2 * math.pi * k / 140
        x = 16 * math.sin(t) ** 3
        y = (13 * math.cos(t) - 5 * math.cos(2 * t)
             - 2 * math.cos(3 * t) - math.cos(4 * t))
        x *= size / 16.0
        y *= -size / 16.0 * squash
        if y > 0:                       # below centre: pull the tip over
            x += bend * (y / size) ** 2
            x *= 1.0 - 0.18 * (y / size)
        c, s = math.cos(rot), math.sin(rot)
        pts.append((cx + x * c - y * s, cy + x * s + y * c))
    polygon(pts, rgb, a)


def sparkle(cx, cy, r, rgb, a=0.9):
    polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22),
             (cx + r, cy), (cx + r * 0.22, cy + r * 0.22),
             (cx, cy + r), (cx - r * 0.22, cy + r * 0.22),
             (cx - r, cy), (cx - r * 0.22, cy - r * 0.22)], rgb, a)


def zed(cx, cy, size, rgb, thick):
    polyline([(cx - size, cy - size), (cx + size, cy - size),
              (cx - size, cy + size), (cx + size, cy + size)],
             thick, rgb)


# ---------------------------------------------------------------- palette
CREAM = (252, 238, 214)
PEACH = (247, 205, 160)
WOOD = (146, 94, 58)
WOOD_D = (110, 66, 38)
BROWN = (138, 90, 59)
BROWN_D = (96, 58, 36)
FEATHER = (171, 118, 76)
FACE = (243, 214, 170)
BELLY = (250, 232, 196)
TEAL = (43, 128, 122)
TEAL_D = (30, 96, 92)
CORAL = (214, 84, 66)
CORAL_D = (172, 58, 46)
COFFEE = (84, 48, 28)
FOAM = (255, 248, 232)
MILK = (255, 252, 244)
STEEL = (196, 205, 212)
STEEL_D = (138, 152, 162)
INK = (58, 38, 28)
PINK = (244, 160, 140)
GOLD = (240, 178, 84)


def background():
    for y in range(0, W, 4):
        t = y / W
        c = tuple(int(CREAM[i] * (1 - t) + PEACH[i] * t) for i in range(3))
        rect(0, y, W - 1, y + 4, c)
    # polka-dot wallpaper, very soft
    for row in range(9):
        for col in range(11):
            x = 55 + col * 95 + (45 if row % 2 else 0)
            ellipse(x, 55 + row * 88, 7, 7, (238, 196, 150), 0.45)
    # arched sunrise window, left
    polygon([(70, 540), (70, 240), (110, 130), (190, 80), (280, 80),
             (350, 140), (375, 240), (375, 540)], WOOD_D)
    polygon([(92, 520), (92, 245), (128, 152), (198, 104), (272, 104),
             (332, 156), (353, 245), (353, 520)], (255, 196, 128))
    ellipse(222, 300, 74, 74, (255, 224, 150))
    ellipse(222, 300, 52, 52, (255, 240, 186))
    polygon([(92, 520), (92, 430), (190, 380), (280, 440), (353, 405),
             (353, 520)], (196, 128, 92))
    polygon([(92, 520), (92, 478), (210, 438), (353, 486), (353, 520)],
             (150, 104, 78))
    rect(216, 104, 230, 520, WOOD_D)
    rect(92, 306, 353, 320, WOOD_D)
    rect(52, 532, 395, 556, WOOD)
    # sleepy crescent moon still hanging in the dawn sky
    ellipse(150, 180, 30, 30, (255, 244, 205))
    ellipse(168, 168, 26, 26, (255, 196, 128))
    # shelf with jars and cups, right
    rect(648, 238, 972, 256, WOOD)
    rect(648, 238, 972, 246, WOOD_D)
    for x, c in ((680, TEAL), (742, CORAL), (804, GOLD)):
        rect(x, 182, x + 44, 238, c)
        rect(x - 3, 172, x + 47, 184, WOOD_D)
        ellipse(x + 22, 210, 11, 11, FOAM, 0.85)
    for x in (884, 928):
        polygon([(x, 200), (x + 34, 200), (x + 29, 238), (x + 5, 238)],
                FOAM)
        ring(x + 38, 218, 10, 12, 4, FOAM, 1.0, -80, 80)
    # hanging lamps
    for x in (512, 856):
        rect(x - 2, 0, x + 2, 96, INK)
        polygon([(x - 52, 150), (x + 52, 150), (x + 24, 96),
                 (x - 24, 96)], TEAL_D)
        ellipse(x, 158, 16, 12, (255, 226, 150))
        ellipse(x, 176, 62, 30, (255, 226, 150), 0.20)
    # bunting across the top
    cols = [CORAL, GOLD, TEAL, PINK]
    pts = [(30 + i * 32, 34 + 26 * math.sin(i / 30 * math.pi))
           for i in range(31)]
    polyline(pts, 2.5, WOOD_D)
    for i in range(1, 30, 2):
        x, y = pts[i]
        polygon([(x - 15, y), (x + 15, y), (x, y + 36)], cols[i % 4])
    # chalkboard menu with a very confident heart
    rect(668, 300, 842, 428, WOOD_D)
    rect(682, 314, 828, 414, (62, 84, 78))
    heart(722, 352, 26, FOAM, rot=-0.15)
    for i, wd in enumerate((58, 44, 64)):
        rect(762, 332 + i * 24, 762 + wd, 338 + i * 24, FOAM, 0.8)
    rect(700, 392, 790, 397, FOAM, 0.55)


def counter():
    rect(0, 768, W - 1, W - 1, WOOD)
    rect(0, 768, W - 1, 792, (172, 116, 72))
    for x in range(90, W, 128):
        rect(x, 800, x + 5, W - 1, WOOD_D, 0.55)
    rect(0, 800, W - 1, 806, WOOD_D, 0.5)
    for x in (56, 300, 544, 788):
        rect(x, 838, x + 180, 972, (132, 84, 50))
        rect(x + 12, 850, x + 168, 960, WOOD)
    ellipse(512, 782, 520, 26, (0, 0, 0), 0.10)


def owl():
    cx = 408
    # tail feathers peeking behind, ruffled
    for dx, dy in ((-190, 690), (-150, 730), (185, 700)):
        polygon([(cx + dx, dy), (cx + dx - 42, dy + 92),
                 (cx + dx + 34, dy + 78)], BROWN_D)
    # body
    ellipse(cx, 575, 212, 258, BROWN)
    ellipse(cx, 575, 212, 258, BROWN_D, 0.0)
    # ruffled feather spikes around the silhouette
    for k in range(26):
        t = math.radians(k * 360 / 26 + 7)
        if 40 < math.degrees(t) % 360 < 140:
            continue
        x = cx + 205 * math.cos(t)
        y = 520 + 245 * math.sin(t)
        tip = (cx + 238 * math.cos(t), 520 + 278 * math.sin(t))
        side = (-math.sin(t) * 20, math.cos(t) * 20)
        polygon([(x + side[0], y + side[1]), tip,
                 (x - side[0], y - side[1])], FEATHER)
    ellipse(cx, 545, 196, 240, BROWN)
    # belly with scalloped feather rows
    ellipse(cx, 655, 138, 172, BELLY)
    for row in range(5):
        for col in range(-2, 3):
            x = cx + col * 52 + (26 if row % 2 else 0)
            y = 585 + row * 46
            if (x - cx) ** 2 / 138 ** 2 + (y - 655) ** 2 / 172 ** 2 < 0.8:
                ring(x, y, 24, 15, 3.5, (226, 192, 148), 0.9, 15, 165)
    # face disc
    ellipse(cx, 392, 184, 162, FACE)
    ellipse(cx - 82, 400, 84, 96, (248, 226, 188))
    ellipse(cx + 82, 400, 84, 96, (248, 226, 188))
    # ear tufts, one flopped over with sleepiness
    polygon([(cx - 168, 300), (cx - 196, 168), (cx - 92, 238)], BROWN)
    polygon([(cx - 160, 292), (cx - 178, 202), (cx - 104, 242)], FEATHER)
    polygon([(cx + 150, 288), (cx + 228, 196), (cx + 196, 318)], BROWN)
    polygon([(cx + 152, 292), (cx + 206, 226), (cx + 184, 306)], FEATHER)
    # stray ruffled head feathers
    for dx, lean in ((-40, -26), (0, 4), (44, 30)):
        curve((cx + dx, 238), (cx + dx + lean, 196),
              (cx + dx + lean * 1.7, 210), 7, FEATHER)
    # drooping nightcap with a pompom
    polygon([(cx - 120, 252), (cx - 30, 150), (cx + 96, 176),
             (cx + 128, 252), (cx + 40, 214), (cx - 60, 220)], TEAL)
    curve((cx + 96, 176), (cx + 196, 150), (cx + 222, 226), 26, TEAL)
    ellipse(cx + 224, 238, 27, 27, FOAM)
    ring(cx, 248, 132, 34, 13, TEAL_D, 1.0, 8, 172)
    for dx in (-84, -28, 30, 86):
        sparkle(cx + dx, 206 + abs(dx) // 6, 11, GOLD)
    # worried raised brows
    curve((cx - 128, 322), (cx - 82, 296), (cx - 34, 314), 8, BROWN_D)
    curve((cx + 36, 308), (cx + 84, 284), (cx + 130, 306), 8, BROWN_D)
    # left eye: half shut, heavy lid, lashes drooping
    ellipse(cx - 82, 392, 54, 60, (255, 255, 255))
    ellipse(cx - 70, 414, 25, 27, INK)
    ellipse(cx - 62, 404, 8, 8, (255, 255, 255))
    polygon([(cx - 140, 392), (cx - 136, 332), (cx - 82, 318),
             (cx - 28, 334), (cx - 24, 392), (cx - 60, 372),
             (cx - 104, 374)], BROWN)
    curve((cx - 138, 390), (cx - 82, 366), (cx - 26, 390), 7, BROWN_D)
    for dx in (-118, -88, -56):
        line((cx + dx, 380), (cx + dx - 8, 402), 5, BROWN_D)
    # right eye: wide, staring down at the mug in concentration
    ellipse(cx + 84, 388, 56, 64, (255, 255, 255))
    ellipse(cx + 104, 410, 27, 30, INK)
    ellipse(cx + 114, 398, 9, 9, (255, 255, 255))
    ellipse(cx + 94, 424, 5, 5, (255, 255, 255), 0.8)
    ring(cx + 84, 388, 56, 64, 5, BROWN_D, 1.0, 180, 360)
    # tiny open beak, mid "oh no"
    polygon([(cx - 26, 452), (cx + 26, 452), (cx, 486)], (238, 150, 62))
    ellipse(cx, 470, 13, 10, (150, 70, 40))
    ellipse(cx, 476, 8, 5, PINK)
    # blush and a bead of nervous sweat
    ellipse(cx - 138, 456, 30, 17, PINK, 0.75)
    ellipse(cx + 140, 456, 30, 17, PINK, 0.75)
    polygon([(cx + 176, 330), (cx + 158, 376), (cx + 194, 376)],
            (150, 205, 235))
    ellipse(cx + 176, 378, 19, 17, (150, 205, 235))
    ellipse(cx + 169, 370, 6, 8, (255, 255, 255), 0.85)
    # apron over the belly
    polygon([(cx - 118, 540), (cx + 118, 540), (cx + 150, 800),
             (cx - 150, 800)], TEAL)
    polygon([(cx - 118, 540), (cx + 118, 540), (cx + 126, 620),
             (cx - 126, 620)], TEAL_D)
    line((cx - 104, 545), (cx - 58, 452), 13, TEAL_D)
    line((cx + 104, 545), (cx + 58, 452), 13, TEAL_D)
    ellipse(cx, 540, 17, 17, GOLD)
    heart(cx, 540, 10, CORAL)
    # pocket with a spoon and stitched edge
    polygon([(cx - 66, 690), (cx + 66, 690), (cx + 56, 782),
             (cx - 56, 782)], TEAL_D)
    for x in range(cx - 56, cx + 58, 18):
        rect(x, 700, x + 9, 704, FOAM, 0.85)
    line((cx + 34, 692), (cx + 52, 640), 7, STEEL_D)
    ellipse(cx + 55, 632, 11, 15, STEEL)
    heart(cx - 26, 738, 17, FOAM, rot=0.2, bend=6)
    # left wing clutching a towel, knuckles white with effort
    curve((cx - 178, 560), (cx - 262, 640), (cx - 232, 742), 44, BROWN)
    curve((cx - 178, 560), (cx - 252, 636), (cx - 226, 730), 30, FEATHER)
    polygon([(cx - 272, 648), (cx - 198, 634), (cx - 190, 762),
             (cx - 256, 776)], FOAM)
    rect(cx - 266, 676, cx - 196, 690, CORAL)
    rect(cx - 264, 706, cx - 194, 716, TEAL)
    for dx in (-242, -222, -202):
        ellipse(cx + dx, 648, 13, 16, FEATHER)
    # little feet planted on the counter edge
    for dx in (-92, 92):
        ellipse(cx + dx, 792, 42, 17, (238, 150, 62))
        for toe in (-24, 0, 24):
            ellipse(cx + dx + toe, 782, 13, 13, (238, 150, 62))


def pitcher_and_wing():
    # right wing stretched out, trembling slightly (motion ticks)
    curve((560, 580), (640, 520), (676, 468), 42, BROWN)
    curve((560, 580), (632, 524), (668, 474), 28, FEATHER)
    for p, q in (((588, 470), (566, 452)), ((596, 516), (570, 508))):
        line(p, q, 6, WOOD_D, 0.55)
    # steel milk pitcher, tipped toward the mug
    polygon([(640, 430), (756, 398), (742, 512), (664, 540)], STEEL)
    polygon([(640, 430), (690, 420), (688, 532), (664, 540)], STEEL_D)
    polygon([(742, 404), (806, 438), (748, 462)], STEEL)
    ellipse(698, 414, 60, 17, MILK)
    ellipse(698, 414, 60, 17, STEEL_D, 0.25)
    ring(652, 478, 34, 44, 11, STEEL_D, 1.0, 70, 290)
    line((676, 456), (688, 516), 6, (255, 255, 255), 0.65)
    # wing-tip feathers gripping the handle
    for dx, dy in ((636, 442), (624, 472), (634, 502)):
        ellipse(dx, dy, 17, 21, FEATHER)


def mug():
    cx, rim = 742, 636
    # saucer and shadow
    ellipse(cx, 884, 238, 40, (0, 0, 0), 0.16)
    ellipse(cx, 872, 232, 38, FOAM)
    ellipse(cx, 866, 190, 30, (232, 214, 188))
    # handle behind the body
    ring(cx + 196, 744, 62, 82, 30, CORAL_D, 1.0, -78, 78)
    ring(cx + 196, 744, 62, 82, 17, CORAL, 1.0, -78, 78)
    # body, slightly tapered, with a belly stripe
    polygon([(cx - 196, rim), (cx + 196, rim), (cx + 168, 856),
             (cx - 168, 856)], CORAL)
    ellipse(cx, 856, 168, 26, CORAL)
    polygon([(cx - 186, 742), (cx + 186, 742), (cx + 180, 792),
             (cx - 180, 792)], CORAL_D)
    for x in range(cx - 150, cx + 160, 42):
        ellipse(x, 767, 8, 8, FOAM, 0.9)
    curve((cx - 158, 668), (cx - 168, 760), (cx - 146, 838), 9,
          (255, 255, 255), 0.18)
    # a small printed heart on the mug, straighter than the foam one
    heart(cx - 96, 716, 15, FOAM, rot=0.08)
    # rim and coffee surface
    ellipse(cx, rim, 198, 86, FOAM)
    ellipse(cx, rim, 178, 74, COFFEE)
    ellipse(cx, rim - 4, 150, 60, (104, 62, 36))
    # THE crooked heart: one fat lobe, one shy lobe, and the tip
    # dragged far to the right like it slid while being poured
    ellipse(cx - 56, rim - 34, 52, 34, FOAM)
    ellipse(cx + 28, rim - 44, 30, 22, FOAM)
    polygon([(cx - 106, rim - 22), (cx - 22, rim - 52), (cx + 50, rim - 34),
             (cx + 96, rim + 6), (cx + 88, rim + 68), (cx, rim + 34),
             (cx - 66, rim + 30)], FOAM)
    # the notch between the lobes, cut back in coffee
    polygon([(cx - 32, rim - 66), (cx + 12, rim - 68), (cx - 8, rim - 22)],
            COFFEE)
    # foam splats where the pour missed its mark
    for dx, dy, r in ((118, 12, 17), (142, -2, 11), (-138, 16, 13),
                      (96, 26, 9), (-112, -14, 8)):
        ellipse(cx + dx, rim + dy, r, r * 0.45, FOAM)
    # a drip escaping over the rim and down the front
    curve((cx + 128, rim + 26), (cx + 142, rim + 84),
          (cx + 130, rim + 138), 13, FOAM)
    ellipse(cx + 130, rim + 146, 15, 19, FOAM)
    # steam curls, one shaped suspiciously like a question mark
    for dx, ph in ((-96, 0.0), (8, 2.1), (104, 4.0)):
        pts = []
        for k in range(41):
            t = k / 40
            pts.append((cx + dx + 26 * math.sin(ph + t * 5.2),
                        rim - 62 - t * 118))
        for p, q in zip(pts, pts[1:]):
            line(p, q, 7, (255, 255, 255), 0.38)


def pour():
    # wobbly milk stream from spout to coffee, with stray droplets
    pts = []
    for k in range(61):
        t = k / 60
        x = 792 - 24 * t + 13 * math.sin(t * 9.0) * (1 - t * 0.4)
        y = 446 + 168 * t
        pts.append((x, y))
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        line(p, q, 11 - 5 * i / len(pts), MILK)
    for x, y, r in ((756, 520, 8), (812, 556, 6), (724, 584, 7),
                    (786, 492, 5), (700, 540, 5)):
        ellipse(x, y, r, r * 1.35, MILK)
    # splash crown where it lands, off-centre of course
    for ang in (-52, -26, 0, 28, 54):
        t = math.radians(ang - 90)
        line((768, 618), (768 + 34 * math.cos(t), 618 + 30 * math.sin(t)),
             6, FOAM)
        ellipse(768 + 38 * math.cos(t), 618 + 34 * math.sin(t), 7, 7, FOAM)


def foreground():
    # croissant on a plate, left of the mug
    ellipse(150, 872, 118, 26, FOAM)
    ellipse(150, 866, 94, 20, (232, 214, 188))
    for dx, r in ((-58, 30), (-22, 40), (18, 42), (56, 30)):
        ellipse(150 + dx, 838 - r // 3, r, r * 0.72, (216, 150, 82))
    for dx in (-40, 0, 40):
        curve((150 + dx - 16, 812), (150 + dx, 838), (150 + dx + 16, 814),
              5, (176, 108, 54))
    # scattered coffee beans
    for x, y, rot in ((330, 896, 0.4), (392, 922, -0.3), (520, 900, 0.9),
                      (96, 936, 0.2), (618, 934, -0.6)):
        ellipse(x, y, 17, 12, COFFEE)
        curve((x - 12 * math.cos(rot), y - 12 * math.sin(rot)),
              (x, y + 4), (x + 12 * math.cos(rot), y + 12 * math.sin(rot)),
              3.5, (52, 30, 18))
    # sleepy Zzz drifting from the nightcap
    zed(212, 150, 17, TEAL_D, 7)
    zed(162, 108, 23, TEAL_D, 9)
    zed(104, 66, 29, TEAL_D, 11)
    for x, y, r in ((470, 120, 15), (620, 210, 12), (930, 520, 14),
                    (120, 620, 12), (540, 300, 10)):
        sparkle(x, y, r, GOLD, 0.8)


def render():
    background()
    owl()
    counter()
    # feet and apron hem sit on the counter: redraw their tips
    for dx in (-92, 92):
        ellipse(408 + dx, 792, 42, 17, (238, 150, 62))
        for toe in (-24, 0, 24):
            ellipse(408 + dx + toe, 782, 13, 13, (238, 150, 62))
    mug()
    pitcher_and_wing()
    pour()
    foreground()


def downsample():
    out = bytearray(W * W * 3)
    for y in range(W):
        for x in range(W):
            i = (y * W + x) * 3
            for c in range(3):
                total = 0
                for dy in range(S):
                    base = ((y * S + dy) * DW + x * S) * 3 + c
                    for dx in range(S):
                        total += buf[base + dx * 3]
                out[i + c] = total // (S * S)
    return bytes(out)


def write_png(path, pixels):
    raw = b"".join(b"\x00" + pixels[y * W * 3:(y + 1) * W * 3]
                   for y in range(W))

    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    render()
    pixels = downsample()
    try:
        os.makedirs("/output", exist_ok=True)
        path = "/output/entry.png"
        size = write_png(path, pixels)
    except OSError:
        path = "entry.png"
        size = write_png(path, pixels)
    print(f"wrote {path}: {W}x{W}, {size} bytes")


if __name__ == "__main__":
    main()
