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


def stamp_rect(x0, y0, x1, y1, color):
    if x0 > x1:
        x0, x1 = x1, x0
    if y0 > y1:
        y0, y1 = y1, y0
    x0 = max(0, int(x0))
    y0 = max(0, int(y0))
    x1 = min(W, int(x1))
    y1 = min(H, int(y1))
    r, g, b = color
    for y in range(y0, y1):
        row_start = y * W
        for x in range(x0, x1):
            offset = (row_start + x) * 3
            buf[offset] = r
            buf[offset + 1] = g
            buf[offset + 2] = b


def stamp_oval(cx, cy, rx, ry, color):
    if rx <= 0 or ry <= 0:
        return
    r, g, b = color
    y_start = max(0, int(cy - ry))
    y_end = min(H, int(cy + ry) + 1)
    for y in range(y_start, y_end):
        dy = y - cy
        span = 1.0 - (dy * dy) / (ry * ry)
        if span < 0:
            continue
        half = int(rx * math.sqrt(span))
        x_start = max(0, int(cx - half))
        x_end = min(W, int(cx + half) + 1)
        row_start = y * W
        for x in range(x_start, x_end):
            offset = (row_start + x) * 3
            buf[offset] = r
            buf[offset + 1] = g
            buf[offset + 2] = b


def glaze_oval(cx, cy, rx, ry, color, alpha):
    if rx <= 0 or ry <= 0:
        return
    r, g, b = color
    y_start = max(0, int(cy - ry))
    y_end = min(H, int(cy + ry) + 1)
    keep = 1.0 - alpha
    for y in range(y_start, y_end):
        dy = y - cy
        span = 1.0 - (dy * dy) / (ry * ry)
        if span < 0:
            continue
        half = int(rx * math.sqrt(span))
        x_start = max(0, int(cx - half))
        x_end = min(W, int(cx + half) + 1)
        row_start = y * W
        for x in range(x_start, x_end):
            offset = (row_start + x) * 3
            buf[offset] = int(buf[offset] * keep + r * alpha)
            buf[offset + 1] = int(buf[offset + 1] * keep + g * alpha)
            buf[offset + 2] = int(buf[offset + 2] * keep + b * alpha)


def stamp_rounded_box(x0, y0, x1, y1, radius, color):
    if x0 > x1:
        x0, x1 = x1, x0
    if y0 > y1:
        y0, y1 = y1, y0
    stamp_rect(x0 + radius, y0, x1 - radius, y1, color)
    stamp_rect(x0, y0 + radius, x1, y1 - radius, color)
    stamp_oval(x0 + radius, y0 + radius, radius, radius, color)
    stamp_oval(x1 - radius, y0 + radius, radius, radius, color)
    stamp_oval(x0 + radius, y1 - radius, radius, radius, color)
    stamp_oval(x1 - radius, y1 - radius, radius, radius, color)


def stamp_tilted_oval(cx, cy, rx, ry, angle, color, mask=None):
    if rx <= 0 or ry <= 0:
        return
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    bound_x = abs(rx * cos_a) + abs(ry * sin_a)
    bound_y = abs(rx * sin_a) + abs(ry * cos_a)
    r, g, b = color
    y_start = max(0, int(cy - bound_y))
    y_end = min(H, int(cy + bound_y) + 1)
    x_start = max(0, int(cx - bound_x))
    x_end = min(W, int(cx + bound_x) + 1)
    rx2 = rx * rx
    ry2 = ry * ry
    for y in range(y_start, y_end):
        dy = y - cy
        row_start = y * W
        for x in range(x_start, x_end):
            dx = x - cx
            u = dx * cos_a + dy * sin_a
            v = -dx * sin_a + dy * cos_a
            if (u * u) / rx2 + (v * v) / ry2 <= 1.0:
                if mask is None or mask(x, y):
                    offset = (row_start + x) * 3
                    buf[offset] = r
                    buf[offset + 1] = g
                    buf[offset + 2] = b


def stroke_span(x0, y0, x1, y1, color, width, mask=None):
    radius = width * 0.5
    x0 = float(x0)
    y0 = float(y0)
    x1 = float(x1)
    y1 = float(y1)
    vx = x1 - x0
    vy = y1 - y0
    length2 = vx * vx + vy * vy
    x_start = max(0, int(math.floor(min(x0, x1) - radius)))
    x_end = min(W - 1, int(math.ceil(max(x0, x1) + radius)))
    y_start = max(0, int(math.floor(min(y0, y1) - radius)))
    y_end = min(H - 1, int(math.ceil(max(y0, y1) + radius)))
    radius2 = radius * radius
    cr, cg, cb = color
    for y in range(y_start, y_end + 1):
        row_start = y * W
        for x in range(x_start, x_end + 1):
            if length2 <= 1e-9:
                dx = x - x0
                dy = y - y0
            else:
                t = ((x - x0) * vx + (y - y0) * vy) / length2
                if t < 0.0:
                    t = 0.0
                elif t > 1.0:
                    t = 1.0
                dx = x - (x0 + t * vx)
                dy = y - (y0 + t * vy)
            if dx * dx + dy * dy <= radius2:
                if mask is None or mask(x, y):
                    offset = (row_start + x) * 3
                    buf[offset] = cr
                    buf[offset + 1] = cg
                    buf[offset + 2] = cb


def stamp_polygon(points, color):
    if not points:
        return
    ys = [p[1] for p in points]
    y_start = max(0, int(min(ys)))
    y_end = min(H - 1, int(max(ys)))
    r, g, b = color
    count = len(points)
    for y in range(y_start, y_end + 1):
        crossings = []
        for i in range(count):
            ax, ay = points[i]
            bx, by = points[(i + 1) % count]
            if (ay <= y < by) or (by <= y < ay):
                t = (y - ay) / (by - ay)
                crossings.append(ax + t * (bx - ax))
        crossings.sort()
        row_start = y * W
        for i in range(0, len(crossings) - 1, 2):
            x_start = max(0, int(math.ceil(crossings[i])))
            x_end = min(W - 1, int(math.floor(crossings[i + 1])))
            for x in range(x_start, x_end + 1):
                offset = (row_start + x) * 3
                buf[offset] = r
                buf[offset + 1] = g
                buf[offset + 2] = b


def outline_polygon(points, color, width):
    count = len(points)
    for i in range(count):
        ax, ay = points[i]
        bx, by = points[(i + 1) % count]
        stroke_span(ax, ay, bx, by, color, width)


def sweep_curve(cx, cy, radius, angle0, angle1, color, width):
    steps = max(8, int(abs(angle1 - angle0) / 4))
    previous = None
    for i in range(steps + 1):
        angle = math.radians(angle0 + (angle1 - angle0) * i / steps)
        point = (cx + radius * math.cos(angle),
                 cy + radius * math.sin(angle))
        if previous is not None:
            stroke_span(previous[0], previous[1], point[0], point[1],
                        color, width)
        previous = point


def oval_mask(cx, cy, rx, ry, angle):
    cos_a = math.cos(angle)
    sin_a = math.sin(angle)
    rx2 = rx * rx
    ry2 = ry * ry

    def contains(x, y):
        dx = x - cx
        dy = y - cy
        u = dx * cos_a + dy * sin_a
        v = -dx * sin_a + dy * cos_a
        return (u * u) / rx2 + (v * v) / ry2 <= 1.0

    return contains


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
                        stamp_rect(cx + gx * scale, y + gy * scale,
                                  cx + (gx + 1) * scale, y + (gy + 1) * scale, c)
        cx += (5 + spacing) * scale


def text_width(text, scale, spacing=1):
    return len(text) * (5 + spacing) * scale - spacing * scale


def clump(x, y, rad):
    stamp_oval(x, y, rad + 3, rad + 3, PALE)
    stamp_oval(x, y, rad, rad, FLOUR)


def puff(cx, cy, s):
    circles = [(0, 0, 26), (-22, 8, 18), (22, 6, 20), (-8, -16, 15), (12, -15, 16)]
    for dx, dy, r in circles:
        stamp_oval(cx + dx * s, cy + dy * s, (r + 4) * s, (r + 4) * s, PALE)
    for dx, dy, r in circles:
        stamp_oval(cx + dx * s, cy + dy * s, r * s, r * s, FLOUR)


def draw_oven():
    glaze_oval(275, 560, 255, 265, (255, 160, 70), 0.18)
    stamp_rounded_box(105 - OUT, 300 - OUT, 435 + OUT, 770 + OUT, 30 + OUT, DARK)
    stamp_rounded_box(105, 300, 435, 770, 30, OVEN_BODY)
    # door window glow
    stamp_rounded_box(160 - OUT, 430 - OUT, 390 + OUT, 690 + OUT, 20 + OUT, DARK)
    stamp_rounded_box(160, 430, 390, 690, 20, (194, 74, 18))
    stamp_rounded_box(176, 446, 374, 674, 16, (232, 106, 22))
    stamp_rounded_box(196, 466, 354, 654, 14, (255, 138, 36))
    stamp_rounded_box(222, 492, 328, 628, 12, (255, 180, 78))
    stamp_rounded_box(248, 520, 302, 600, 10, (255, 217, 138))
    # oven racks
    stroke_span(172, 545, 378, 545, (126, 52, 14), 6)
    stroke_span(172, 625, 378, 625, (126, 52, 14), 6)
    # handle
    stroke_span(180, 402, 370, 402, DARK, 20)
    stroke_span(184, 400, 366, 400, (112, 78, 60), 8)
    # knobs
    for kx in (175, 225):
        stamp_oval(kx, 358, 17, 17, DARK)
        stamp_oval(kx, 358, 10, 10, (150, 100, 72))
        stamp_oval(kx, 355, 4, 4, (230, 200, 170))


def draw_counter():
    stamp_rect(0, 760, W, H, COUNTER)
    stamp_rect(0, 760, W, 818, COUNTER_TOP)
    stamp_rect(0, 760, W, 771, DARK)
    stamp_rect(0, 812, W, 820, COUNTER_DARK)
    for x in (150, 320, 490, 660, 830, 1000):
        stamp_rect(x, 820, x + 5, H, COUNTER_DARK)
    for gx, gy, gw in ((60, 850, 40), (230, 890, 55), (410, 840, 35),
                       (600, 900, 50), (780, 855, 45), (940, 895, 38)):
        stamp_rect(gx, gy, gx + gw, gy + 4, WOOD_GRAIN)


def draw_detector():
    stamp_rounded_box(786 - 4, -10, 870 + 4, 62 + 4, 14, DARK)
    stamp_rounded_box(786, -10, 870, 62, 14, METAL)
    stamp_rect(804, 40, 852, 80, METAL_LIGHT)
    stamp_oval(828, 122, 100 + OUT, 100 + OUT, DARK)
    stamp_oval(828, 122, 100, 100, SMOKE)
    stamp_oval(828, 122, 85, 85, SMOKE_RING)
    # soot smudges
    glaze_oval(778, 180, 34, 20, SOOT, 0.55)
    glaze_oval(876, 150, 26, 15, SOOT, 0.50)
    glaze_oval(806, 202, 18, 11, SOOT, 0.55)
    glaze_oval(858, 88, 20, 11, SOOT, 0.45)
    glaze_oval(828, 210, 46, 13, SOOT, 0.35)
    glaze_oval(740, 150, 16, 24, SOOT, 0.45)
    # alarmed brows
    stroke_span(748, 78, 798, 64, DARK, 11)
    stroke_span(858, 64, 908, 78, DARK, 11)
    # wide eyes
    for ex in (786, 870):
        stamp_oval(ex, 124, 38 + OUT, 44 + OUT, DARK)
        stamp_oval(ex, 124, 38, 44, (255, 255, 255))
    # pupils look down toward robot
    for px in (780, 864):
        stamp_oval(px, 138, 13, 13, DARK)
        stamp_oval(px - 5, 133, 5, 5, (255, 255, 255))
    # worried open mouth
    stamp_oval(828, 184, 14 + 4, 19 + 4, DARK)
    stamp_oval(828, 184, 14, 19, (90, 52, 46))
    # alarm light
    stamp_oval(828, 54, 9, 9, DARK)
    stamp_oval(828, 54, 5, 5, (226, 64, 40))


def draw_robot():
    # body
    stamp_oval(512, 630, 172 + OUT, 172 + OUT, DARK)
    stamp_oval(512, 630, 172, 172, ROBOT)
    # head
    stamp_oval(512, 425, 152 + OUT, 152 + OUT, DARK)
    stamp_oval(512, 425, 152, 152, ROBOT)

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
        stamp_oval(x, y, r, r, FLOUR)

    # face
    # proud squint eye (closed upward arc)
    sweep_curve(462, 450, 38, 200, 340, DARK, 17)
    sweep_curve(462, 450, 38, 246, 294, CREAM, 5)
    stroke_span(424, 456, 412, 468, DARK, 9)
    # happy round eye
    stamp_oval(570, 442, 27, 27, DARK)
    stamp_oval(562, 434, 9, 9, (255, 255, 255))
    # small proud smile
    sweep_curve(512, 500, 44, 20, 160, DARK, 12)
    # blush
    glaze_oval(428, 508, 28, 16, (226, 142, 104), 0.40)
    glaze_oval(596, 508, 28, 16, (226, 142, 104), 0.40)


def draw_apron():
    pts = [(440, 575), (584, 575), (614, 742), (410, 742)]
    outline_polygon(pts, DARK, 2 * OUT)
    stamp_polygon(pts, APRON)
    # waist band
    stamp_rect(420, 700, 604, 718, (140, 46, 28))
    # neck straps
    stroke_span(452, 578, 436, 536, APRON, 12)
    stroke_span(572, 578, 588, 536, APRON, 12)
    # BAKER text
    tw = text_width("BAKER", 6, 0)
    draw_text(512 - tw // 2, 628, "BAKER", 6, CREAM, 0)


def draw_arms():
    for seg in (((355, 585), (295, 470)), ((295, 470), (372, 362)),
                ((669, 585), (729, 470)), ((729, 470), (652, 362))):
        stroke_span(seg[0][0], seg[0][1], seg[1][0], seg[1][1], DARK, 46)
    for seg in (((355, 585), (295, 470)), ((295, 470), (372, 362)),
                ((669, 585), (729, 470)), ((729, 470), (652, 362))):
        stroke_span(seg[0][0], seg[0][1], seg[1][0], seg[1][1], ROBOT, 32)


def draw_loaf():
    cx, cy = 512, 275
    rx, ry = 215, 118
    ang = math.radians(-9)
    stamp_tilted_oval(cx, cy, rx + OUT, ry + OUT, ang, DARK)
    stamp_tilted_oval(cx, cy, rx, ry, ang, LOAF)
    # highlight sheen
    m = oval_mask(cx, cy, rx - 4, ry - 4, ang)
    stroke_span(378, 252, 470, 205, LOAF_LIGHT, 16, m)
    stroke_span(470, 205, 590, 215, LOAF_LIGHT, 16, m)
    # deeper golden-brown shading along the lower crust
    stroke_span(410, 356, 512, 386, LOAF_DARK, 10, m)
    stroke_span(512, 386, 614, 356, LOAF_DARK, 10, m)
    # scoring lines
    for x0, y0, x1, y1 in ((432, 205, 412, 300),
                           (507, 190, 497, 305),
                           (582, 200, 577, 305)):
        stroke_span(x0, y0, x1, y1, LOAF_DARK, 10, m)
    # flour dust on loaf
    for x, y, r in ((432, 232, 5), (476, 214, 4), (540, 224, 5), (600, 250, 4)):
        stamp_oval(x, y, r, r, FLOUR)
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
        stamp_oval(hx, hy, 42 + OUT, 42 + OUT, DARK)
        stamp_oval(hx, hy, 42, 42, ROBOT)
    # little grip fingers
    stroke_span(350, 344, 372, 356, DARK, 5)
    stroke_span(346, 364, 370, 368, DARK, 5)
    stroke_span(674, 344, 652, 356, DARK, 5)
    stroke_span(678, 364, 654, 368, DARK, 5)


def draw_foreground():
    puff(285, 320, 1.0)
    puff(725, 330, 0.9)
    puff(310, 520, 0.7)
    puff(715, 560, 0.75)
    # flour on the counter around the base
    for x, y, rx, ry in ((330, 792, 46, 14), (360, 788, 30, 10),
                         (690, 792, 46, 14), (660, 788, 30, 10),
                         (512, 800, 40, 10)):
        stamp_oval(x, y, rx, ry, FLOUR)
    # subtle flour puff drifting near the robot's base
    glaze_oval(458, 784, 22, 9, FLOUR, 0.32)
    glaze_oval(476, 776, 13, 7, FLOUR, 0.24)
    # stray flour bits
    for x, y, r in ((250, 400, 4), (770, 430, 4), (330, 250, 3),
                    (700, 240, 3), (260, 600, 3), (760, 640, 3)):
        stamp_oval(x, y, r, r, FLOUR)


def build():
    global buf
    buf = bytearray(bytes(WALL) * (W * H))
    draw_oven()
    draw_counter()
    glaze_oval(512, 795, 210, 30, (62, 36, 20), 0.35)
    draw_detector()
    draw_robot()
    draw_apron()
    draw_arms()
    draw_loaf()
    draw_hands()
    draw_foreground()


def save_png(path):
    scanlines = bytearray()
    stride = W * 3
    for row in range(H):
        scanlines.append(0)
        scanlines.extend(buf[row * stride:(row + 1) * stride])
    compressed = zlib.compress(bytes(scanlines), 9)

    def encode_chunk(kind, payload):
        body = kind + payload
        return (struct.pack(">I", len(payload)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    header = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    blocks = (encode_chunk(b"IHDR", header),
              encode_chunk(b"IDAT", compressed),
              encode_chunk(b"IEND", b""))
    with open(path, "wb") as handle:
        handle.write(b"\x89PNG\r\n\x1a\n")
        for block in blocks:
            handle.write(block)


def main():
    build()
    os.makedirs("/output", exist_ok=True)
    save_png("/output/entry.png")
    print("BUILD-DONE")


if __name__ == "__main__":
    main()
