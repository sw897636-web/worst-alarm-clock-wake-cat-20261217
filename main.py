#!/usr/bin/env python3
"""World's worst alarm clock vs. an impossibly sleepy orange cat.

Pure standard library: a tiny scanline rasterizer (2x supersampled)
plus a hand-written PNG encoder (zlib + struct). No text anywhere.
"""
import math
import os
import struct
import zlib

S = 2                 # supersampling factor
W = H = 1024 * S
buf = bytearray(W * H * 3)

INK = (43, 32, 48)
CREAM = (255, 241, 214)
HALO = (255, 226, 165)
RED = (232, 57, 53)
RED_D = (178, 34, 38)
FACE = (255, 250, 235)
GOLD = (255, 183, 49)
ORANGE = (247, 140, 40)
ORANGE_D = (214, 102, 22)
BELLY = (255, 205, 140)
PINK = (255, 150, 160)
TEAL = (32, 164, 155)
TEAL_D = (18, 116, 112)
TEAL_L = (120, 216, 205)
BLUE = (90, 180, 240)
WHITE = (255, 255, 255)
YELLOW = (255, 205, 60)


def span(y, x0, x1, c):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W, int(x1))
    if x1 <= x0:
        return
    i = (y * W + x0) * 3
    buf[i:i + (x1 - x0) * 3] = bytes(c) * (x1 - x0)


def rect(x0, y0, x1, y1, c):
    for y in range(int(y0 * S), int(y1 * S)):
        span(y, x0 * S, x1 * S, c)


def ell(cx, cy, rx, ry, c, rot=0.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    if rot == 0.0:
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) >= 1.0:
                continue
            dx = rx * math.sqrt(1.0 - t * t)
            span(y, cx - dx, cx + dx, c)
        return
    a = math.radians(rot)
    ca, sa = math.cos(a), math.sin(a)
    ext = math.sqrt((rx * ca) ** 2 + (ry * sa) ** 2)
    exty = math.sqrt((rx * sa) ** 2 + (ry * ca) ** 2)
    for y in range(int(cy - exty), int(cy + exty) + 1):
        dy = y - cy
        # solve ((x*ca+dy*sa)/rx)^2 + ((-x*sa+dy*ca)/ry)^2 = 1 for x
        A = (ca / rx) ** 2 + (sa / ry) ** 2
        B = 2.0 * dy * sa * ca * (1.0 / rx ** 2 - 1.0 / ry ** 2)
        C = (dy * sa / rx) ** 2 + (dy * ca / ry) ** 2 - 1.0
        disc = B * B - 4.0 * A * C
        if disc < 0:
            continue
        sq = math.sqrt(disc)
        span(y, cx + (-B - sq) / (2.0 * A), cx + (-B + sq) / (2.0 * A), c)


def oell(cx, cy, rx, ry, c, o=7, rot=0.0):
    ell(cx, cy, rx + o, ry + o, INK, rot)
    ell(cx, cy, rx, ry, c, rot)


def poly(pts, c):
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(p)):
            x1, y1 = p[i]
            x2, y2 = p[(i + 1) % len(p)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            span(y, xs[i], xs[i + 1], c)


def opoly(pts, c, o=7):
    poly(pts, c)
    for i in range(len(pts)):
        line(pts[i], pts[(i + 1) % len(pts)], o * 1.6, INK)


def line(p, q, w, c):
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / n * w / 2.0, dx / n * w / 2.0
    poly([(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny),
          (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)], c)
    ell(p[0], p[1], w / 2.0, w / 2.0, c)
    ell(q[0], q[1], w / 2.0, w / 2.0, c)


def oline(p, q, w, c, o=6):
    line(p, q, w + o * 2, INK)
    line(p, q, w, c)


def curve(p, ctrl, q, w, c):
    steps = max(8, int(math.hypot(q[0] - p[0], q[1] - p[1]) / (w * 0.35)))
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p[0] + 2 * (1 - t) * t * ctrl[0] + t * t * q[0]
        y = (1 - t) ** 2 * p[1] + 2 * (1 - t) * t * ctrl[1] + t * t * q[1]
        ell(x, y, w / 2.0, w / 2.0, c)


def ocurve(p, ctrl, q, w, c, o=6):
    curve(p, ctrl, q, w + o * 2, INK)
    curve(p, ctrl, q, w, c)


def arc(cx, cy, rx, ry, a0, a1, w, c):
    steps = max(10, int(abs(a1 - a0) * max(rx, ry) / (w * 0.4)))
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        ell(cx + rx * math.cos(a), cy + ry * math.sin(a), w / 2.0, w / 2.0, c)


def drop(x, y, r, c=BLUE):
    poly([(x, y - r * 1.9), (x - r * 0.85, y + r * 0.3),
          (x + r * 0.85, y + r * 0.3)], c)
    ell(x, y + r * 0.25, r * 0.85, r * 0.8, c)


def star(x, y, r, c=YELLOW):
    pts = []
    for i in range(8):
        a = math.pi / 4 * i - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.38
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    poly(pts, c)


def draw():
    # ---- room: cream wall, halo, high sun, rug ----
    rect(0, 0, 1024, 1024, CREAM)
    ell(730, 520, 375, 375, HALO)
    for a in range(0, 360, 30):
        r = math.radians(a)
        line((905 + 78 * math.cos(r), 112 + 78 * math.sin(r)),
             (905 + 108 * math.cos(r), 112 + 108 * math.sin(r)), 11, GOLD)
    oell(905, 112, 62, 62, YELLOW, 6)
    ell(150, 105, 78, 34, WHITE)
    ell(205, 88, 58, 30, WHITE)
    ell(512, 888, 480, 88, TEAL_L)
    ell(512, 888, 398, 64, (165, 230, 220))

    # ---- bed the cat has melted into ----
    rect(452, 712, 988, 848, INK)
    rect(460, 720, 980, 840, TEAL)
    rect(460, 792, 980, 840, TEAL_D)
    oell(745, 712, 238, 54, WHITE, 6)

    # ---- cat tail curling up the right side ----
    ocurve((935, 770), (1005, 650), (962, 520), 52, ORANGE, 7)
    for t in (0.25, 0.5, 0.75):
        x = (1 - t) ** 2 * 935 + 2 * (1 - t) * t * 1005 + t * t * 962
        y = (1 - t) ** 2 * 770 + 2 * (1 - t) * t * 650 + t * t * 520
        line((x - 24, y + 8), (x + 24, y - 8), 13, ORANGE_D)

    # ---- cat body: a melted orange puddle ----
    oell(738, 678, 248, 168, ORANGE, 8)
    ell(765, 718, 152, 104, BELLY)
    arc(660, 640, 150, 105, math.radians(200), math.radians(320), 15, ORANGE_D)
    arc(838, 612, 120, 88, math.radians(215), math.radians(330), 15, ORANGE_D)
    # blanket tucked over the puddle: this cat is not getting up
    poly([(498, 806), (552, 742), (700, 766), (852, 738), (958, 788),
          (972, 848), (505, 848)], TEAL)
    curve((498, 806), (560, 736), (700, 764), 13, INK)
    curve((700, 764), (845, 732), (958, 788), 13, INK)
    for x in (600, 720, 840):
        star(x, 814, 17, TEAL_L)

    # ---- clock legs, mid-sprint ----
    oline((245, 630), (168, 788), 30, RED_D, 6)
    oline((362, 638), (448, 752), 30, RED_D, 6)
    oell(138, 806, 64, 30, INK, 5, rot=-8)
    oell(478, 768, 64, 30, INK, 5, rot=10)
    ell(120, 796, 34, 13, (90, 80, 105), rot=-8)

    # ---- clock left arm flailing up ----
    ocurve((140, 515), (72, 455), (66, 368), 30, RED, 6)
    for dx in (-24, 0, 24):
        line((64 + dx, 318), (56 + dx * 1.6, 274), 21, INK)
        line((64 + dx, 318), (56 + dx * 1.6, 274), 13, WHITE)
    oell(64, 342, 40, 44, WHITE, 6, rot=-14)

    # ---- clock body and face ----
    oell(298, 468, 182, 196, RED, 9)
    ell(298, 468, 146, 160, FACE)
    for k in range(12):
        a = math.radians(k * 30)
        ell(298 + 126 * math.cos(a), 468 + 141 * math.sin(a), 8, 8, INK)

    # bells + hammer, rattling apart
    oline((205, 330), (172, 282), 20, INK, 0)
    oline((392, 330), (428, 278), 20, INK, 0)
    line((298, 300), (298, 252), 15, INK)
    oell(298, 240, 24, 24, RED_D, 5)
    oell(158, 262, 82, 50, GOLD, 7, rot=-34)
    oell(442, 252, 82, 50, GOLD, 7, rot=34)
    ell(138, 244, 40, 18, (255, 215, 120), rot=-34)
    ell(422, 234, 40, 18, (255, 215, 120), rot=34)
    for cx, cy, base in ((158, 262, 0), (442, 252, 0)):
        for da in (-65, -35, 35, 65):
            a = math.radians(base + da - 90)
            line((cx + 105 * math.cos(a), cy + 92 * math.sin(a)),
                 (cx + 140 * math.cos(a), cy + 126 * math.sin(a)), 10, TEAL_D)

    # frantic face: bulging eyes locked on the cat, shouting mouth
    line((196, 352), (262, 378), 16, INK)
    line((398, 352), (334, 378), 16, INK)
    oell(243, 425, 36, 45, WHITE, 6)
    oell(350, 425, 36, 45, WHITE, 6)
    ell(262, 430, 14, 17, INK)
    ell(368, 430, 14, 17, INK)
    ell(267, 423, 5, 6, WHITE)
    ell(373, 423, 5, 6, WHITE)
    oell(298, 552, 54, 64, (120, 22, 30), 6)
    ell(298, 588, 36, 26, PINK)
    rect(262, 496, 334, 522, WHITE)
    line((298, 496), (298, 522), 6, INK)
    ell(298, 488, 11, 11, RED_D)
    # sweat flying off
    drop(96, 420, 17)
    drop(128, 330, 14)
    drop(492, 352, 15)
    drop(70, 545, 13)

    # ---- cat head: blissfully, defiantly asleep ----
    opoly([(570, 345), (588, 178), (688, 285)], ORANGE, 7)
    opoly([(782, 282), (884, 174), (898, 345)], ORANGE, 7)
    poly([(600, 312), (610, 220), (656, 285)], PINK)
    poly([(812, 280), (862, 218), (870, 312)], PINK)
    oell(728, 425, 192, 166, ORANGE, 8)
    for x in (678, 728, 778):
        line((x, 292), (x, 332), 14, ORANGE_D)
    ell(612, 512, 40, 24, (255, 178, 150))
    ell(848, 512, 40, 24, (255, 178, 150))
    # closed happy eyes, tiny nose, smug smile, drool
    arc(652, 448, 40, 34, math.radians(185), math.radians(355), 13, INK)
    arc(806, 448, 40, 34, math.radians(185), math.radians(355), 13, INK)
    arc(652, 392, 34, 24, math.radians(200), math.radians(340), 9, ORANGE_D)
    arc(806, 392, 34, 24, math.radians(200), math.radians(340), 9, ORANGE_D)
    opoly([(706, 482), (750, 482), (728, 508)], PINK, 4)
    arc(700, 512, 30, 24, math.radians(15), math.radians(150), 10, INK)
    arc(758, 512, 30, 24, math.radians(30), math.radians(165), 10, INK)
    drop(782, 556, 15, (150, 215, 250))
    for sx, sy, ex, ey in ((590, 492, 512, 472), (592, 522, 518, 530),
                           (868, 492, 946, 472), (866, 522, 940, 530)):
        line((sx, sy), (ex, ey), 7, INK)
    # earmuffs: the whole problem, worn proudly
    arc(728, 425, 204, 178, math.radians(178), math.radians(362), 26, TEAL_D)
    oell(534, 438, 44, 70, TEAL, 7)
    oell(922, 438, 44, 70, TEAL, 7)
    ell(534, 438, 24, 46, TEAL_L)
    ell(922, 438, 24, 46, TEAL_L)
    star(596, 300, 24)
    star(884, 318, 19)
    star(958, 428, 16)

    # ---- clock's other arm, desperately tugging the earmuff off ----
    ocurve((448, 540), (486, 478), (498, 424), 30, RED, 6)
    for dy in (-26, 0, 26):
        line((512, 402 + dy), (546, 398 + dy * 1.3), 20, INK)
        line((512, 402 + dy), (546, 398 + dy * 1.3), 12, WHITE)
    oell(498, 402, 36, 42, WHITE, 6, rot=16)

    # ---- cat paw calmly squashing the clock's face away ----
    ocurve((578, 648), (512, 578), (486, 508), 56, ORANGE, 7)
    oell(472, 486, 60, 44, ORANGE, 7, rot=-24)
    for dx in (-30, -4, 22):
        line((448 + dx, 462), (440 + dx, 492), 8, ORANGE_D)
    # other paw draped over the belly
    oell(852, 706, 66, 42, ORANGE, 7, rot=22)
    for dx in (-28, 0, 28):
        line((852 + dx, 724), (858 + dx, 694), 8, ORANGE_D)


def encode_png():
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        r0 = (2 * y) * W * 3
        r1 = r0 + W * 3
        row = bytearray(1024 * 3)
        for x in range(1024):
            i0 = r0 + x * 6
            i1 = r1 + x * 6
            j = x * 3
            row[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            row[j + 1] = (buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1] + buf[i1 + 4]) >> 2
            row[j + 2] = (buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2] + buf[i1 + 5]) >> 2
        raw += row

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(encode_png())


if __name__ == "__main__":
    main()
