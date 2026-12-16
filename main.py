import math
import os
import struct
import zlib

W = H = 1024
OUT = 7

buf = bytearray(W * H * 3)

# palette
WALL = (243, 214, 170)
DARK = (34, 22, 16)
COUNTER = (150, 86, 44)
COUNTER_TOP = (205, 138, 72)
COUNTER_DARK = (112, 61, 30)
WOOD_GRAIN = (176, 104, 54)
OVEN_BODY = (58, 42, 34)
OVEN_DARK = (30, 20, 14)
ROBOT = (239, 228, 210)
FLOUR = (255, 255, 255)
PALE = (224, 210, 188)
APRON = (178, 66, 42)
CREAM = (255, 241, 214)
LOAF = (198, 120, 58)
LOAF_LIGHT = (226, 154, 86)
LOAF_DARK = (140, 78, 34)
LOAF_TEXT = (72, 37, 16)
SMOKE = (238, 231, 219)
SMOKE_RING = (247, 242, 232)
SOOT = (104, 96, 84)
METAL = (120, 110, 98)
METAL_LIGHT = (170, 160, 146)


def fill_rect(x0, y0, x1, y1, c):
    if x0 > x1:
        x0, x1 = x1, x0
    if y0 > y1:
        y0, y1 = y1, y0
    x0 = max(0, int(x0))
    y0 = max(0, int(y0))
    x1 = min(W, int(x1))
    y1 = min(H, int(y1))
    r, g, b = c
    for y in range(y0, y1):
        base = y * W
        for x in range(x0, x1):
            i = (base + x) * 3
            buf[i] = r
            buf[i + 1] = g
            buf[i + 2] = b


def fill_ellipse(cx, cy, rx, ry, c):
    if rx <= 0 or ry <= 0:
        return
    r, g, b = c
    y0 = max(0, int(cy - ry))
    y1 = min(H, int(cy + ry) + 1)
    for y in range(y0, y1):
        dy = y - cy
        t = 1.0 - (dy * dy) / (ry * ry)
        if t < 0:
            continue
        dx = int(rx * math.sqrt(t))
        x0 = max(0, int(cx - dx))
        x1 = min(W, int(cx + dx) + 1)
        base = y * W
        for x in range(x0, x1):
            i = (base + x) * 3
            buf[i] = r
            buf[i + 1] = g
            buf[i + 2] = b


def blend_ellipse(cx, cy, rx, ry, c, a):
    if rx <= 0 or ry <= 0:
        return
    r, g, b = c
    y0 = max(0, int(cy - ry))
    y1 = min(H, int(cy + ry) + 1)
    ia = 1.0 - a
    for y in range(y0, y1):
        dy = y - cy
        t = 1.0 - (dy * dy) / (ry * ry)
        if t < 0:
            continue
        dx = int(rx * math.sqrt(t))
        x0 = max(0, int(cx - dx))
        x1 = min(W, int(cx + dx) + 1)
        base = y * W
        for x in range(x0, x1):
            i = (base + x) * 3
            buf[i] = int(buf[i] * ia + r * a)
            buf[i + 1] = int(buf[i + 1] * ia + g * a)
            buf[i + 2] = int(buf[i + 2] * ia + b * a)


def fill_round_rect(x0, y0, x1, y1, rad, c):
    if x0 > x1:
        x0, x1 = x1, x0
    if y0 > y1:
        y0, y1 = y1, y0
    fill_rect(x0 + rad, y0, x1 - rad, y1, c)
    fill_rect(x0, y0 + rad, x1, y1 - rad, c)
    fill_ellipse(x0 + rad, y0 + rad, rad, rad, c)
    fill_ellipse(x1 - rad, y0 + rad, rad, rad, c)
    fill_ellipse(x0 + rad, y1 - rad, rad, rad, c)
    fill_ellipse(x1 - rad, y1 - rad, rad, rad, c)


def fill_ellipse_rot(cx, cy, rx, ry, ang, c, mask=None):
    if rx <= 0 or ry <= 0:
        return
    ca = math.cos(ang)
    sa = math.sin(ang)
    ex = abs(rx * ca) + abs(ry * sa)
    ey = abs(rx * sa) + abs(ry * ca)
    r, g, b = c
    y0 = max(0, int(cy - ey))
    y1 = min(H, int(cy + ey) + 1)
    x0 = max(0, int(cx - ex))
    x1 = min(W, int(cx + ex) + 1)
    rr = rx * rx
    qq = ry * ry
    for y in range(y0, y1):
        dy = y - cy
        base = y * W
        for x in range(x0, x1):
            dx = x - cx
            u = dx * ca + dy * sa
            v = -dx * sa + dy * ca
            if (u * u) / rr + (v * v) / qq <= 1.0:
                if mask is None or mask(x, y):
                    i = (base + x) * 3
                    buf[i] = r
                    buf[i + 1] = g
                    buf[i + 2] = b


def thick_line(x0, y0, x1, y1, c, w, mask=None):
    r = w * 0.5
    x0 = float(x0)
    y0 = float(y0)
    x1 = float(x1)
    y1 = float(y1)
    vx = x1 - x0
    vy = y1 - y0
    l2 = vx * vx + vy * vy
    xa = max(0, int(math.floor(min(x0, x1) - r)))
    xb = min(W - 1, int(math.ceil(max(x0, x1) + r)))
    ya = max(0, int(math.floor(min(y0, y1) - r)))
    yb = min(H - 1, int(math.ceil(max(y0, y1) + r)))
    r2 = r * r
    cr, cg, cb = c
    for y in range(ya, yb + 1):
        base = y * W
        for x in range(xa, xb + 1):
            if l2 <= 1e-9:
                dx = x - x0
                dy = y - y0
            else:
                t = ((x - x0) * vx + (y - y0) * vy) / l2
                if t < 0.0:
                    t = 0.0
                elif t > 1.0:
                    t = 1.0
                dx = x - (x0 + t * vx)
                dy = y - (y0 + t * vy)
            if dx * dx + dy * dy <= r2:
                if mask is None or mask(x, y):
                    i = (base + x) * 3
                    buf[i] = cr
                    buf[i + 1] = cg
                    buf[i + 2] = cb


def fill_poly(points, c):
    if not points:
        return
    ys = [p[1] for p in points]
    y0 = max(0, int(min(ys)))
    y1 = min(H - 1, int(max(ys)))
    r, g, b = c
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            ax, ay = points[i]
            bx, by = points[(i + 1) % n]
            if (ay <= y < by) or (by <= y < ay):
                t = (y - ay) / (by - ay)
                xs.append(ax + t * (bx - ax))
        xs.sort()
        base = y * W
        for i in range(0, len(xs) - 1, 2):
            xa = max(0, int(math.ceil(xs[i])))
            xb = min(W - 1, int(math.floor(xs[i + 1])))
            for x in range(xa, xb + 1):
                j = (base + x) * 3
                buf[j] = r
                buf[j + 1] = g
                buf[j + 2] = b


def stroke_poly(points, c, w):
    n = len(points)
    for i in range(n):
        ax, ay = points[i]
        bx, by = points[(i + 1) % n]
        thick_line(ax, ay, bx, by, c, w)


def arc(cx, cy, rad, a0, a1, c, w):
    steps = max(8, int(abs(a1 - a0) / 4))
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rad * math.cos(a), cy + rad * math.sin(a))
        if prev is not None:
            thick_line(prev[0], prev[1], p[0], p[1], c, w)
        prev = p


def ellipse_mask(cx, cy, rx, ry, ang):
    ca = math.cos(ang)
    sa = math.sin(ang)
    rr = rx * rx
    qq = ry * ry

    def m(x, y):
        dx = x - cx
        dy = y - cy
        u = dx * ca + dy * sa
        v = -dx * sa + dy * ca
        return (u * u) / rr + (v * v) / qq <= 1.0

    return m


FONT = {
    "B": ["#####", "#...#", "#...#", "#####", "#...#", "#...#", "#####"],
    "A": ["..#..", ".#.#.", ".#.#.", ".#.#.", "#####", "#...#", "#...#"],
    "K": ["#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "n": [".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"],
    "o": [".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."],
    "1": ["..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    " ": [".....", ".....", ".....", ".....", ".....", ".....", "....."],
}


def draw_text(x, y, text, scale, c, spacing=1):
    cx = x
    for ch in text:
        glyph = FONT.get(ch)
        if glyph is None:
            glyph = FONT.get(ch.upper())
        if glyph is not None:
            for gy, row in enumerate(glyph):
                for gx, val in enumerate(row):
                    if val == "#":
                        fill_rect(cx + gx * scale, y + gy * scale,
                                  cx + (gx + 1) * scale, y + (gy + 1) * scale, c)
        cx += (5 + spacing) * scale


def text_width(text, scale, spacing=1):
    return len(text) * (5 + spacing) * scale - spacing * scale


def clump(x, y, rad):
    fill_ellipse(x, y, rad + 3, rad + 3, PALE)
    fill_ellipse(x, y, rad, rad, FLOUR)


def puff(cx, cy, s):
    circles = [(0, 0, 26), (-22, 8, 18), (22, 6, 20), (-8, -16, 15), (12, -15, 16)]
    for dx, dy, r in circles:
        fill_ellipse(cx + dx * s, cy + dy * s, (r + 4) * s, (r + 4) * s, PALE)
    for dx, dy, r in circles:
        fill_ellipse(cx + dx * s, cy + dy * s, r * s, r * s, FLOUR)


def draw_oven():
    blend_ellipse(275, 560, 255, 265, (255, 160, 70), 0.18)
    fill_round_rect(105 - OUT, 300 - OUT, 435 + OUT, 770 + OUT, 30 + OUT, DARK)
    fill_round_rect(105, 300, 435, 770, 30, OVEN_BODY)
    # door window glow
    fill_round_rect(160 - OUT, 430 - OUT, 390 + OUT, 690 + OUT, 20 + OUT, DARK)
    fill_round_rect(160, 430, 390, 690, 20, (194, 74, 18))
    fill_round_rect(176, 446, 374, 674, 16, (232, 106, 22))
    fill_round_rect(196, 466, 354, 654, 14, (255, 138, 36))
    fill_round_rect(222, 492, 328, 628, 12, (255, 180, 78))
    fill_round_rect(248, 520, 302, 600, 10, (255, 217, 138))
    # oven racks
    thick_line(172, 545, 378, 545, (126, 52, 14), 6)
    thick_line(172, 625, 378, 625, (126, 52, 14), 6)
    # handle
    thick_line(180, 402, 370, 402, DARK, 20)
    thick_line(184, 400, 366, 400, (112, 78, 60), 8)
    # knobs
    for kx in (175, 225):
        fill_ellipse(kx, 358, 17, 17, DARK)
        fill_ellipse(kx, 358, 10, 10, (150, 100, 72))
        fill_ellipse(kx, 355, 4, 4, (230, 200, 170))


def draw_counter():
    fill_rect(0, 760, W, H, COUNTER)
    fill_rect(0, 760, W, 818, COUNTER_TOP)
    fill_rect(0, 760, W, 771, DARK)
    fill_rect(0, 812, W, 820, COUNTER_DARK)
    for x in (150, 320, 490, 660, 830, 1000):
        fill_rect(x, 820, x + 5, H, COUNTER_DARK)
    for gx, gy, gw in ((60, 850, 40), (230, 890, 55), (410, 840, 35),
                       (600, 900, 50), (780, 855, 45), (940, 895, 38)):
        fill_rect(gx, gy, gx + gw, gy + 4, WOOD_GRAIN)


def draw_detector():
    fill_round_rect(786 - 4, -10, 870 + 4, 62 + 4, 14, DARK)
    fill_round_rect(786, -10, 870, 62, 14, METAL)
    fill_rect(804, 40, 852, 80, METAL_LIGHT)
    fill_ellipse(828, 122, 100 + OUT, 100 + OUT, DARK)
    fill_ellipse(828, 122, 100, 100, SMOKE)
    fill_ellipse(828, 122, 85, 85, SMOKE_RING)
    # soot smudges
    blend_ellipse(778, 180, 34, 20, SOOT, 0.55)
    blend_ellipse(876, 150, 26, 15, SOOT, 0.50)
    blend_ellipse(806, 202, 18, 11, SOOT, 0.55)
    blend_ellipse(858, 88, 20, 11, SOOT, 0.45)
    blend_ellipse(828, 210, 46, 13, SOOT, 0.35)
    blend_ellipse(740, 150, 16, 24, SOOT, 0.45)
    # alarmed brows
    thick_line(748, 78, 798, 64, DARK, 11)
    thick_line(858, 64, 908, 78, DARK, 11)
    # wide eyes
    for ex in (786, 870):
        fill_ellipse(ex, 124, 38 + OUT, 44 + OUT, DARK)
        fill_ellipse(ex, 124, 38, 44, (255, 255, 255))
    # pupils look down toward robot
    for px in (780, 864):
        fill_ellipse(px, 138, 13, 13, DARK)
        fill_ellipse(px - 5, 133, 5, 5, (255, 255, 255))
    # worried open mouth
    fill_ellipse(828, 184, 14 + 4, 19 + 4, DARK)
    fill_ellipse(828, 184, 14, 19, (90, 52, 46))
    # alarm light
    fill_ellipse(828, 54, 9, 9, DARK)
    fill_ellipse(828, 54, 5, 5, (226, 64, 40))


def draw_robot():
    # body
    fill_ellipse(512, 630, 172 + OUT, 172 + OUT, DARK)
    fill_ellipse(512, 630, 172, 172, ROBOT)
    # head
    fill_ellipse(512, 425, 152 + OUT, 152 + OUT, DARK)
    fill_ellipse(512, 425, 152, 152, ROBOT)

    # flour clumps
    for x, y, r in ((405, 330, 14), (618, 340, 12), (390, 540, 13),
                    (635, 545, 11), (455, 552, 8), (575, 545, 9)):
        clump(x, y, r)

    # flour speckles
    speckles = [
        (430, 330, 4), (470, 300, 3), (520, 300, 5), (565, 315, 3),
        (600, 345, 4), (385, 380, 3), (365, 430, 4), (390, 485, 3),
        (440, 520, 4), (500, 540, 3), (560, 530, 4), (620, 490, 3),
        (640, 440, 4), (620, 385, 3), (545, 365, 3), (480, 350, 4),
        (410, 405, 3), (600, 430, 3), (470, 470, 3), (555, 470, 4),
        (370, 600, 4), (400, 660, 3), (450, 700, 4), (500, 720, 3),
        (560, 710, 4), (610, 680, 3), (650, 630, 4), (665, 580, 3),
        (390, 620, 3), (630, 600, 3), (430, 760, 3), (590, 760, 3),
        (330, 520, 3), (700, 520, 3), (312, 478, 3), (732, 478, 3),
        (352, 402, 3), (672, 402, 3), (382, 342, 3), (645, 342, 3),
        (420, 690, 3), (604, 690, 3), (472, 590, 3), (552, 590, 3),
    ]
    for x, y, r in speckles:
        fill_ellipse(x, y, r, r, FLOUR)

    # face
    # proud squint eye (closed upward arc)
    arc(462, 450, 38, 200, 340, DARK, 17)
    arc(462, 450, 38, 246, 294, CREAM, 5)
    thick_line(424, 456, 412, 468, DARK, 9)
    # happy round eye
    fill_ellipse(570, 442, 27, 27, DARK)
    fill_ellipse(562, 434, 9, 9, (255, 255, 255))
    # small proud smile
    arc(512, 500, 44, 20, 160, DARK, 12)
    # blush
    blend_ellipse(428, 508, 28, 16, (226, 142, 104), 0.40)
    blend_ellipse(596, 508, 28, 16, (226, 142, 104), 0.40)


def draw_apron():
    pts = [(440, 575), (584, 575), (614, 742), (410, 742)]
    stroke_poly(pts, DARK, 2 * OUT)
    fill_poly(pts, APRON)
    # waist band
    fill_rect(420, 700, 604, 718, (140, 46, 28))
    # neck straps
    thick_line(452, 578, 436, 536, APRON, 12)
    thick_line(572, 578, 588, 536, APRON, 12)
    # BAKER text
    tw = text_width("BAKER", 6, 0)
    draw_text(512 - tw // 2, 628, "BAKER", 6, CREAM, 0)


def draw_arms():
    for seg in (((355, 585), (295, 470)), ((295, 470), (372, 362)),
                ((669, 585), (729, 470)), ((729, 470), (652, 362))):
        thick_line(seg[0][0], seg[0][1], seg[1][0], seg[1][1], DARK, 46)
    for seg in (((355, 585), (295, 470)), ((295, 470), (372, 362)),
                ((669, 585), (729, 470)), ((729, 470), (652, 362))):
        thick_line(seg[0][0], seg[0][1], seg[1][0], seg[1][1], ROBOT, 32)


def draw_loaf():
    cx, cy = 512, 275
    rx, ry = 215, 118
    ang = math.radians(-9)
    fill_ellipse_rot(cx, cy, rx + OUT, ry + OUT, ang, DARK)
    fill_ellipse_rot(cx, cy, rx, ry, ang, LOAF)
    # highlight sheen
    m = ellipse_mask(cx, cy, rx - 4, ry - 4, ang)
    thick_line(378, 252, 470, 205, LOAF_LIGHT, 16, m)
    thick_line(470, 205, 590, 215, LOAF_LIGHT, 16, m)
    # deeper golden-brown shading along the lower crust
    thick_line(410, 356, 512, 386, LOAF_DARK, 10, m)
    thick_line(512, 386, 614, 356, LOAF_DARK, 10, m)
    # scoring lines
    for x0, y0, x1, y1 in ((432, 205, 412, 300),
                           (507, 190, 497, 305),
                           (582, 200, 577, 305)):
        thick_line(x0, y0, x1, y1, LOAF_DARK, 10, m)
    # flour dust on loaf
    for x, y, r in ((432, 232, 5), (476, 214, 4), (540, 224, 5), (600, 250, 4)):
        fill_ellipse(x, y, r, r, FLOUR)
    # tiny loaf label
    tw = text_width("no. 1", 6, 0)
    tx = 512 - tw // 2
    ty = 312
    for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2),
                   (-2, -2), (2, -2), (-2, 2), (2, 2)):
        draw_text(tx + ox, ty + oy, "no. 1", 6, DARK, 0)
    draw_text(tx, ty, "no. 1", 6, LOAF_TEXT, 0)


def draw_hands():
    for hx, hy in ((372, 362), (652, 362)):
        fill_ellipse(hx, hy, 42 + OUT, 42 + OUT, DARK)
        fill_ellipse(hx, hy, 42, 42, ROBOT)
    # little grip fingers
    thick_line(350, 344, 372, 356, DARK, 5)
    thick_line(346, 364, 370, 368, DARK, 5)
    thick_line(674, 344, 652, 356, DARK, 5)
    thick_line(678, 364, 654, 368, DARK, 5)


def draw_foreground():
    puff(285, 320, 1.0)
    puff(725, 330, 0.9)
    puff(310, 520, 0.7)
    puff(715, 560, 0.75)
    # flour on the counter around the base
    for x, y, rx, ry in ((330, 792, 46, 14), (360, 788, 30, 10),
                         (690, 792, 46, 14), (660, 788, 30, 10),
                         (512, 800, 40, 10)):
        fill_ellipse(x, y, rx, ry, FLOUR)
    # subtle flour puff drifting near the robot's base
    blend_ellipse(458, 784, 22, 9, FLOUR, 0.32)
    blend_ellipse(476, 776, 13, 7, FLOUR, 0.24)
    # stray flour bits
    for x, y, r in ((250, 400, 4), (770, 430, 4), (330, 250, 3),
                    (700, 240, 3), (260, 600, 3), (760, 640, 3)):
        fill_ellipse(x, y, r, r, FLOUR)


def build():
    global buf
    buf = bytearray(bytes(WALL) * (W * H))
    draw_oven()
    draw_counter()
    blend_ellipse(512, 795, 210, 30, (62, 36, 20), 0.35)
    draw_detector()
    draw_robot()
    draw_apron()
    draw_arms()
    draw_loaf()
    draw_hands()
    draw_foreground()


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    build()
    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png")
    print("BUILD-DONE")


if __name__ == "__main__":
    main()
