"""World's worst alarm clock vs. an impossibly sleepy orange cat.

Pure standard library: a tiny scanline rasterizer draws the scene at
twice the final size, box-downsamples it for anti-aliasing, and writes
a hand-encoded 1024x1024 PNG. No text appears anywhere in the picture.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SS = 2
S = SIZE * SS
BUF = bytearray(S * S * 3)

INK = (43, 32, 48)
CREAM_BG = (253, 240, 208)
HALO = (251, 226, 160)
CLOUD = (255, 255, 255)
SUN = (255, 205, 54)
SUN_RAY = (245, 166, 35)
FLOOR = (127, 216, 207)
FLOOR_IN = (168, 232, 224)
RED = (232, 57, 53)
RED_DARK = (178, 34, 38)
FACE = (255, 248, 231)
BELL = (255, 183, 40)
BELL_HI = (255, 219, 120)
WHITE = (255, 255, 255)
MOUTH = (122, 26, 34)
TONGUE = (247, 140, 160)
TEAL = (14, 149, 148)
TEAL_DARK = (10, 110, 112)
TEAL_LIGHT = (110, 219, 211)
ORANGE = (247, 143, 45)
ORANGE_DARK = (214, 104, 28)
BELLY = (255, 220, 165)
PINK = (249, 168, 168)
NOSE = (244, 114, 140)
BLUE = (84, 172, 235)
STAR = (255, 214, 84)


def span(y, x0, x1, color):
    if y < 0 or y >= S:
        return
    x0 = max(0, int(round(x0)))
    x1 = min(S - 1, int(round(x1)))
    if x1 < x0:
        return
    start = (y * S + x0) * 3
    BUF[start:start + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def fill_all(color):
    BUF[:] = bytes(color) * (S * S)


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if -1.0 <= t <= 1.0:
            dx = rx * math.sqrt(1.0 - t * t)
            span(y, cx - dx, cx + dx, color)


def ellipse_o(cx, cy, rx, ry, color, ow=7):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, color)


def polygon(points, color):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        hits = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                hits.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        hits.sort()
        for i in range(0, len(hits) - 1, 2):
            span(y, hits[i], hits[i + 1], color)


def capsule_points(x1, y1, x2, y2, width):
    ang = math.atan2(y2 - y1, x2 - x1)
    r = width / 2.0
    pts = []
    for i in range(9):
        a = ang - math.pi / 2 + i * math.pi / 8
        pts.append((x2 + r * math.cos(a), y2 + r * math.sin(a)))
    for i in range(9):
        a = ang + math.pi / 2 + i * math.pi / 8
        pts.append((x1 + r * math.cos(a), y1 + r * math.sin(a)))
    return pts


def capsule(x1, y1, x2, y2, width, color):
    polygon(capsule_points(x1, y1, x2, y2, width), color)


def capsule_o(x1, y1, x2, y2, width, color, ow=6):
    capsule(x1, y1, x2, y2, width + 2 * ow, INK)
    capsule(x1, y1, x2, y2, width, color)


def rot_ellipse(cx, cy, rx, ry, deg, color):
    a = math.radians(deg)
    pts = []
    for i in range(56):
        t = 2 * math.pi * i / 56
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * math.cos(a) - ey * math.sin(a),
                    cy + ex * math.sin(a) + ey * math.cos(a)))
    polygon(pts, color)


def rot_ellipse_o(cx, cy, rx, ry, deg, color, ow=7):
    rot_ellipse(cx, cy, rx + ow, ry + ow, deg, INK)
    rot_ellipse(cx, cy, rx, ry, deg, color)


def polygon_o(points, color, ow=6):
    for i in range(len(points)):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % len(points)]
        capsule(x1, y1, x2, y2, 2 * ow, INK)
    polygon(points, color)


def arc(cx, cy, rx, ry, start_deg, end_deg, width, color):
    steps = 28
    prev = None
    for i in range(steps + 1):
        t = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        p = (cx + rx * math.cos(t), cy + ry * math.sin(t))
        if prev is not None:
            capsule(prev[0], prev[1], p[0], p[1], width, color)
        prev = p


def drop(cx, cy, r, color):
    pts = []
    for i in range(25):
        t = 2 * math.pi * i / 24
        wob = 1.0 - 0.55 * max(0.0, -math.sin(t)) ** 2
        pts.append((cx + r * wob * math.cos(t),
                    cy + r * 1.35 * math.sin(t) - r * 0.35 * max(0.0, -math.sin(t))))
    polygon_o(pts, color, ow=3)


def sparkle(cx, cy, r, color):
    pts = []
    for i in range(8):
        a = math.pi / 4 * i - math.pi / 2
        rad = r if i % 2 == 0 else r * 0.32
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    polygon(pts, color)


def draw():
    fill_all(CREAM_BG)
    ellipse(705, 480, 365, 365, HALO)

    # the sun: it is plainly morning already
    for i in range(12):
        a = 2 * math.pi * i / 12
        capsule(885 + 82 * math.cos(a), 118 + 82 * math.sin(a),
                885 + 112 * math.cos(a), 118 + 112 * math.sin(a),
                13, SUN_RAY)
    ellipse_o(885, 118, 64, 64, SUN, ow=6)
    # the sun has watched this for hours and is enjoying it
    arc(862, 112, 13, 10, 185, 355, 7, INK)
    arc(908, 112, 13, 10, 185, 355, 7, INK)
    arc(885, 128, 20, 14, 20, 160, 7, INK)

    # floor rug
    ellipse(512, 912, 478, 98, FLOOR)
    ellipse(512, 905, 405, 72, FLOOR_IN)

    # bed frame behind the cat
    polygon_o([(452, 748), (972, 748), (972, 888), (452, 888)], TEAL_DARK, ow=6)

    # ---- the clock, already mid-meltdown (legs and waving arm first)
    capsule_o(212, 622, 148, 788, 42, RED_DARK)
    rot_ellipse_o(138, 818, 80, 37, -4, INK, ow=5)
    ellipse(112, 806, 34, 14, (92, 78, 104))
    # one foot kicked clean off the ground: the shove is winning
    capsule_o(368, 618, 432, 702, 42, RED_DARK)
    rot_ellipse_o(448, 726, 72, 34, -24, INK, ow=5)

    capsule_o(138, 528, 72, 392, 40, RED)
    for fx, fy in ((30, 292), (58, 282), (86, 296)):
        capsule_o(62, 348, fx, fy, 19, WHITE, ow=4)
    ellipse_o(62, 362, 43, 49, WHITE)
    capsule_o(428, 438, 488, 364, 36, RED)
    ellipse_o(496, 348, 37, 37, WHITE)

    # bells, hammer, and the noise made visible
    capsule_o(212, 330, 172, 282, 20, INK, ow=2)
    capsule_o(358, 330, 398, 282, 20, INK, ow=2)
    # pale echoes: the bells are shaking faster than eyesight
    rot_ellipse(140, 238, 98, 63, -38, (252, 214, 130))
    rot_ellipse(432, 228, 98, 63, 38, (252, 214, 130))
    rot_ellipse_o(162, 262, 98, 63, -27, BELL, ow=8)
    rot_ellipse(150, 250, 52, 28, -27, BELL_HI)
    rot_ellipse_o(410, 252, 98, 63, 27, BELL, ow=8)
    rot_ellipse(398, 240, 52, 28, 27, BELL_HI)
    capsule(285, 308, 285, 240, 15, INK)
    ellipse_o(285, 228, 29, 29, RED_DARK, ow=6)
    for x1, y1, x2, y2 in ((52, 196, 82, 228), (128, 150, 146, 190),
                           (238, 142, 248, 184), (336, 142, 330, 184),
                           (452, 158, 430, 196), (516, 226, 480, 246),
                           (30, 300, 66, 312)):
        capsule(x1, y1, x2, y2, 13, TEAL_DARK)

    # clock body and face (dot ticks only, never numerals)
    ellipse_o(285, 475, 188, 188, RED, ow=9)
    ellipse(285, 475, 158, 158, INK)
    ellipse(285, 475, 151, 151, FACE)
    for i in range(12):
        a = 2 * math.pi * i / 12
        ellipse(285 + 128 * math.cos(a), 475 + 128 * math.sin(a), 9, 9, INK)
    capsule(178, 384, 256, 416, 19, INK)
    capsule(392, 384, 314, 416, 19, INK)
    ellipse_o(226, 458, 43, 53, WHITE, ow=6)
    ellipse_o(346, 458, 43, 53, WHITE, ow=6)
    ellipse(244, 466, 16, 21, INK)
    ellipse(364, 466, 16, 21, INK)
    ellipse(250, 458, 6, 8, WHITE)
    ellipse(370, 458, 6, 8, WHITE)
    ellipse_o(285, 578, 59, 69, MOUTH, ow=6)
    polygon([(250, 522), (320, 522), (320, 552), (250, 552)], WHITE)
    capsule(285, 522, 285, 552, 6, INK)
    ellipse(285, 618, 37, 26, TONGUE)
    ellipse_o(285, 506, 13, 13, RED, ow=4)

    # ---- the cat: a warm orange landslide of sleep
    capsule_o(918, 716, 958, 566, 56, ORANGE)
    capsule(934, 640, 962, 632, 12, ORANGE_DARK)
    capsule(946, 588, 970, 582, 12, ORANGE_DARK)
    ellipse_o(705, 668, 262, 216, ORANGE, ow=8)
    ellipse(722, 742, 152, 104, BELLY)

    polygon_o([(548, 312), (578, 148), (664, 258)], ORANGE, ow=7)
    polygon([(578, 272), (592, 196), (632, 252)], PINK)
    polygon_o([(752, 258), (852, 148), (874, 314)], ORANGE, ow=7)
    polygon([(792, 252), (840, 196), (848, 274)], PINK)
    ellipse_o(705, 442, 216, 196, ORANGE, ow=8)
    for sx in (655, 705, 755):
        capsule(sx, 282, sx, 330, 17, ORANGE_DARK)
    arc(618, 408, 40, 26, 200, 340, 11, ORANGE_DARK)
    arc(796, 408, 40, 26, 200, 340, 11, ORANGE_DARK)

    # earmuffs: the whole strategy, worn proudly
    arc(705, 452, 228, 218, 178, 362, 40, INK)
    arc(705, 452, 228, 218, 178, 362, 27, TEAL)
    ellipse_o(498, 472, 49, 74, TEAL, ow=7)
    ellipse(498, 472, 27, 48, TEAL_LIGHT)
    ellipse_o(912, 472, 49, 74, TEAL, ow=7)
    ellipse(912, 472, 27, 48, TEAL_LIGHT)
    # blissful face
    arc(620, 462, 43, 34, 185, 355, 13, INK)
    arc(794, 462, 43, 34, 185, 355, 13, INK)
    ellipse(576, 542, 43, 24, PINK)
    ellipse(838, 542, 43, 24, PINK)
    polygon_o([(688, 514), (726, 514), (707, 539)], NOSE, ow=4)
    arc(683, 538, 25, 20, 15, 165, 9, INK)
    arc(731, 538, 25, 20, 15, 165, 9, INK)
    drop(752, 582, 13, BLUE)
    for x1, y1, x2, y2 in ((824, 520, 884, 508), (826, 546, 888, 546),
                           (820, 570, 876, 584)):
        capsule(x1, y1, x2, y2, 6, INK)
    # sound waves ricochet off the earmuff, unheard
    arc(438, 372, 26, 40, -60, 60, 9, TEAL_DARK)

    # blanket tucked to the chin of the problem
    blanket = [(462, 800), (560, 772), (680, 792), (800, 770),
               (900, 788), (962, 802), (962, 888), (462, 888)]
    polygon_o(blanket, TEAL, ow=6)
    for sx, sy in ((560, 838), (712, 848), (856, 838)):
        sparkle(sx, sy, 17, TEAL_LIGHT)
    rot_ellipse_o(848, 762, 80, 53, -18, ORANGE, ow=7)
    for tx in (822, 850, 878):
        capsule(tx, 742, tx - 8, 768, 9, ORANGE_DARK)
    ellipse_o(606, 806, 58, 40, ORANGE, ow=6)

    # one soft paw, pushing the whole emergency away
    capsule_o(592, 652, 462, 548, 80, ORANGE, ow=7)
    rot_ellipse_o(446, 538, 60, 49, -24, ORANGE, ow=7)
    for tx, ty in ((420, 516), (446, 508), (472, 514)):
        capsule(tx, ty, tx - 6, ty + 24, 9, ORANGE_DARK)

    # stress ticks where the paw dents the rim, and the clock
    # sliding backwards under a push it cannot answer
    for x1, y1, x2, y2 in ((398, 478, 420, 500), (402, 600, 424, 580)):
        capsule(x1, y1, x2, y2, 9, INK)
    for x1, y1, x2, y2 in ((18, 470, 74, 470), (8, 540, 70, 540),
                           (24, 612, 80, 612)):
        capsule(x1, y1, x2, y2, 11, TEAL_DARK)

    # sweat flying off the clock; none off the cat
    drop(96, 438, 16, BLUE)
    drop(62, 566, 14, BLUE)
    drop(492, 288, 13, BLUE)
    drop(150, 668, 13, BLUE)


def downsample():
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        r0 = (2 * y) * S * 3
        r1 = r0 + S * 3
        o = y * SIZE * 3
        for x in range(SIZE):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = o + 3 * x
            out[j] = (BUF[i0] + BUF[i0 + 3] + BUF[i1] + BUF[i1 + 3]) >> 2
            out[j + 1] = (BUF[i0 + 1] + BUF[i0 + 4] + BUF[i1 + 1] + BUF[i1 + 4]) >> 2
            out[j + 2] = (BUF[i0 + 2] + BUF[i0 + 5] + BUF[i1 + 2] + BUF[i1 + 5]) >> 2
    return bytes(out)


def chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))


def write_png(path, rgb):
    stride = SIZE * 3
    raw = b"".join(b"\x00" + rgb[y * stride:(y + 1) * stride]
                   for y in range(SIZE))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
