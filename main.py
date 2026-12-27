#!/usr/bin/env python3
"""Hamster vs. croissant: a tiny hamster drags a giant croissant home.

Pure standard library. Draws a 1024x1024 wordless PNG programmatically
and writes it to $OUTPUT_DIR/entry.png (default /output/entry.png).
No speech, captions or lettering appear anywhere in the picture.
"""
import math
import os
import struct
import zlib

W = H = 1024


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * w * h)

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def blend(self, x, y, color, alpha):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            for k in range(3):
                self.px[i + k] = int(self.px[i + k] * (1 - alpha) + color[k] * alpha)

    def rect(self, x0, y0, x1, y1, color):
        x0, x1 = max(0, x0), min(self.w, x1)
        if x1 <= x0:
            return
        seg = bytes(color) * (x1 - x0)
        for y in range(max(0, y0), min(self.h, y1)):
            start = (y * self.w + x0) * 3
            self.px[start:start + len(seg)] = seg

    def vgrad(self, y0, y1, top, bottom):
        for y in range(y0, y1):
            t = (y - y0) / max(1, y1 - y0)
            c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
            self.rect(0, y, self.w, y + 1, c)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            if not 0 <= y < self.h:
                continue
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            for x in range(int(cx - dx), int(cx + dx) + 1):
                if alpha >= 1.0:
                    self.set(x, y, color)
                else:
                    self.blend(x, y, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def ring(self, cx, cy, rx, ry, thick, color):
        for i in range(360):
            a = 2 * math.pi * i / 360
            self.circle(cx + rx * math.cos(a), cy + ry * math.sin(a), thick, color)

    def polygon(self, pts, color, alpha=1.0):
        ys = [p[1] for p in pts]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                    if alpha >= 1.0:
                        self.set(x, y, color)
                    else:
                        self.blend(x, y, color, alpha)

    def line(self, x1, y1, x2, y2, thick, color, alpha=1.0):
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, thick, color, alpha)

    def curve(self, pts, thick, color, alpha=1.0):
        ext = [pts[0]] + list(pts) + [pts[-1]]
        for s in range(len(ext) - 3):
            p0, p1, p2, p3 = ext[s:s + 4]
            for i in range(41):
                t = i / 40
                x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t +
                           (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t * t +
                           (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t ** 3)
                y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t +
                           (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t * t +
                           (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t ** 3)
                self.circle(x, y, thick, color, alpha)

    def save_png(self, path):
        raw = bytearray()
        stride = self.w * 3
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]

        def chunk(kind, data):
            body = kind + data
            return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body))

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", struct.pack(">IIBBBBB", self.w, self.h, 8, 2, 0, 0, 0))
        png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        png += chunk(b"IEND", b"")
        with open(path, "wb") as fh:
            fh.write(png)
        os.chmod(path, 0o644)


def croissant(c, cx, cy):
    """A giant crescent croissant: plump overlapping rolled segments."""
    # shadow first
    c.ellipse(cx, cy + 168, 320, 42, (120, 76, 48), alpha=0.35)
    segments = [  # (dx, dy, rx, ry) along the crescent, fat in the middle
        (-292, 96, 62, 48), (-238, 44, 88, 70), (-164, 2, 112, 96),
        (-74, -26, 128, 118), (28, -34, 136, 126), (130, -22, 122, 110),
        (216, 14, 100, 86), (282, 62, 74, 60), (322, 118, 48, 38),
    ]
    crust = (196, 116, 44)
    for dx, dy, rx, ry in segments:
        c.ellipse(cx + dx, cy + dy + 8, rx, ry, (150, 82, 32))
    for dx, dy, rx, ry in segments:
        c.ellipse(cx + dx, cy + dy, rx, ry, (222, 148, 66))
        c.ellipse(cx + dx - rx * 0.18, cy + dy - ry * 0.34, rx * 0.66, ry * 0.52,
                  (240, 178, 96))
        c.ellipse(cx + dx - rx * 0.3, cy + dy - ry * 0.48, rx * 0.34, ry * 0.26,
                  (252, 206, 132))
    # flaky layer seams between segments
    for dx, dy, rx, ry in segments[1:-1]:
        c.curve([(cx + dx - rx * 0.82, cy + dy - ry * 0.62),
                 (cx + dx - rx * 0.98, cy + dy),
                 (cx + dx - rx * 0.8, cy + dy + ry * 0.66)], 7, crust)
    # toasted speckles and a dusting of flour
    for i in range(46):
        sx = cx - 300 + (i * 137) % 640
        sy = cy - 120 + (i * 89) % 230
        c.circle(sx, sy, 4 + i % 4, (176, 100, 40))
    for i in range(26):
        sx = cx - 260 + (i * 173) % 560
        sy = cy - 130 + (i * 67) % 170
        c.circle(sx, sy, 5, (255, 246, 226), alpha=0.8)


def hamster(c, hx, hy):
    """Tiny determined hamster leaning back, hauling on a rope."""
    fur = (238, 178, 110)
    fur_d = (206, 140, 78)
    cream = (252, 238, 214)
    c.ellipse(hx + 6, hy + 128, 108, 24, (120, 76, 48), alpha=0.35)  # shadow
    # back foot braced, front foot skidding with motion lines
    c.ellipse(hx - 78, hy + 118, 40, 18, fur_d)
    c.ellipse(hx + 66, hy + 124, 42, 17, fur_d)
    for i in range(3):
        c.line(hx + 118, hy + 104 + i * 16, hx + 168, hy + 104 + i * 16, 5,
               (190, 150, 110))
    # round body tilted away from the croissant
    c.ellipse(hx, hy + 30, 96, 104, fur_d)
    c.ellipse(hx - 6, hy + 22, 92, 100, fur)
    c.ellipse(hx - 16, hy + 58, 58, 66, cream)            # belly
    c.ellipse(hx - 44, hy - 30, 40, 58, (248, 200, 140))  # back sheen
    # head with stuffed cheek pouches
    c.circle(hx + 18, hy - 78, 66, fur)
    c.circle(hx - 34, hy - 52, 34, cream)
    c.circle(hx + 62, hy - 48, 36, cream)
    c.ellipse(hx + 20, hy - 40, 34, 26, cream)             # muzzle
    # ears, flattened with effort
    c.circle(hx - 30, hy - 132, 26, fur_d)
    c.circle(hx - 30, hy - 132, 14, (248, 190, 178))
    c.circle(hx + 62, hy - 130, 26, fur_d)
    c.circle(hx + 62, hy - 130, 14, (248, 190, 178))
    # squeezed-shut determined eyes, gritted teeth, pink nose
    c.curve([(hx - 26, hy - 84), (hx - 8, hy - 74), (hx + 8, hy - 84)], 7, (70, 48, 36))
    c.curve([(hx + 34, hy - 84), (hx + 52, hy - 74), (hx + 68, hy - 84)], 7, (70, 48, 36))
    c.line(hx - 30, hy - 104, hx + 4, hy - 94, 8, fur_d)   # brows
    c.line(hx + 40, hy - 94, hx + 72, hy - 104, 8, fur_d)
    c.ellipse(hx + 22, hy - 52, 11, 8, (238, 130, 140))
    c.rect(hx + 8, hy - 34, hx + 38, hy - 16, (255, 255, 250))
    c.line(hx + 23, hy - 34, hx + 23, hy - 16, 3, (200, 190, 180))
    c.line(hx + 8, hy - 25, hx + 38, hy - 25, 3, (200, 190, 180))
    c.circle(hx - 44, hy - 34, 15, (250, 178, 150), alpha=0.85)  # cheeks
    c.circle(hx + 84, hy - 34, 15, (250, 178, 150), alpha=0.85)
    # stubby tail
    c.circle(hx - 96, hy + 78, 20, cream)
    # both paws gripping the rope, arms stretched toward the croissant
    c.curve([(hx + 66, hy + 6), (hx + 118, hy - 6), (hx + 158, hy - 26)], 17, fur)
    c.curve([(hx + 58, hy + 44), (hx + 112, hy + 36), (hx + 152, hy + 8)], 17, fur)
    c.circle(hx + 160, hy - 28, 17, cream)
    c.circle(hx + 154, hy + 6, 17, cream)
    # sweat drops flying
    for dx, dy in ((-84, -118), (-104, -70), (96, -118)):
        c.polygon([(hx + dx, hy + dy - 18), (hx + dx + 11, hy + dy + 8),
                   (hx + dx - 11, hy + dy + 8)], (120, 200, 235))
        c.circle(hx + dx, hy + dy + 8, 11, (120, 200, 235))


def draw():
    c = Canvas(W, H, (250, 230, 198))
    # cozy kitchen wall, morning window
    c.vgrad(0, 700, (252, 236, 208), (246, 214, 172))
    c.rect(716, 64, 968, 356, (150, 104, 66))
    c.rect(734, 82, 950, 338, (206, 234, 240))
    c.circle(886, 150, 40, (252, 210, 96))
    c.ellipse(800, 150, 52, 24, (255, 255, 255))
    c.ellipse(842, 138, 40, 20, (255, 255, 255))
    c.polygon([(734, 338), (820, 248), (884, 338)], (150, 196, 150))
    c.polygon([(830, 338), (908, 266), (950, 338)], (122, 176, 130))
    c.rect(834, 82, 850, 338, (150, 104, 66))
    c.rect(734, 202, 950, 218, (150, 104, 66))
    c.rect(700, 356, 984, 376, (170, 122, 78))
    c.polygon([(758, 356), (770, 306), (812, 306), (824, 356)], (206, 110, 84))
    for dx, dy in ((-24, -52), (0, -66), (26, -50)):
        c.ellipse(791 + dx, 306 + dy, 22, 13, (96, 172, 104))
    # hanging utensils and a shelf of jars, left
    c.rect(40, 150, 420, 168, (150, 104, 66))
    for jx, col, hgt in ((96, (226, 110, 92), 92), (176, (120, 186, 170), 76),
                         (248, (250, 206, 110), 100), (330, (150, 170, 220), 70)):
        c.rect(jx - 30, 150 - hgt, jx + 30, 150, col)
        c.rect(jx - 34, 138 - hgt, jx + 34, 152 - hgt, (120, 82, 52))
        c.circle(jx, 150 - hgt // 2, 13, (255, 250, 238))
    for ux, kind in ((110, "spoon"), (196, "whisk"), (282, "spatula"), (368, "ladle")):
        c.line(ux, 168, ux, 236, 7, (140, 96, 60))
        if kind == "spoon":
            c.ellipse(ux, 268, 24, 34, (196, 170, 140))
        elif kind == "whisk":
            for dx in (-20, -7, 7, 20):
                c.curve([(ux, 236), (ux + dx, 282), (ux, 322)], 4, (170, 176, 186))
        elif kind == "spatula":
            c.rect(ux - 26, 236, ux + 26, 306, (226, 110, 92))
        else:
            c.circle(ux, 272, 30, (170, 176, 186))
            c.circle(ux, 272, 20, (196, 202, 212))
    # checked tea towel on a rail
    c.rect(452, 210, 640, 226, (150, 104, 66))
    c.rect(470, 226, 622, 420, (252, 248, 238))
    for x in range(470, 623, 38):
        c.rect(x, 226, x + 14, 420, (226, 120, 110))
    for y in range(226, 421, 38):
        c.rect(470, y, 622, y + 14, (226, 120, 110))

    # counter top with wood grain
    c.vgrad(700, H, (222, 170, 116), (196, 140, 88))
    c.rect(0, 700, W, 716, (238, 196, 142))
    for y in (760, 836, 920):
        c.curve([(0, y), (340, y - 8), (700, y + 6), (W, y - 4)], 3, (176, 126, 76))
    # tipped plate the croissant escaped from, jam jar, mug
    c.ellipse(872, 724, 104, 30, (120, 76, 48), alpha=0.3)
    c.ellipse(872, 712, 104, 32, (240, 244, 248))
    c.ring(872, 712, 104, 32, 6, (120, 170, 210))
    c.ellipse(872, 712, 66, 19, (222, 234, 244))
    c.rect(64, 596, 148, 700, (214, 70, 84))
    c.rect(64, 596, 88, 700, (232, 104, 116))
    c.rect(58, 574, 154, 600, (250, 214, 110))
    c.circle(106, 648, 24, (255, 244, 230))
    c.circle(106, 648, 13, (214, 70, 84))
    c.rect(196, 622, 272, 700, (110, 180, 200))
    c.ring(282, 662, 24, 28, 9, (110, 180, 200))
    c.ellipse(234, 622, 38, 11, (140, 92, 56))
    c.curve([(220, 606), (208, 574), (224, 544)], 7, (255, 252, 244), alpha=0.7)
    c.curve([(248, 606), (260, 574), (246, 544)], 7, (255, 252, 244), alpha=0.7)

    # the giant croissant, then the rope, then the hamster hauling it
    croissant(c, 640, 560)
    # rope looped around the croissant's near tip, taut to the paws
    c.ring(356, 640, 34, 44, 9, (176, 140, 92))
    c.line(356, 618, 392, 612, 9, (176, 140, 92))
    c.line(356, 662, 390, 646, 9, (160, 126, 80))
    for i in range(6):  # rope twist marks
        c.line(356 + i * 7, 612 + i * 2, 350 + i * 7, 626 + i * 2, 3, (140, 108, 66))
    hamster(c, 232, 640)
    # redraw the taut rope over both paws and the croissant tip so the
    # hauling action reads at a glance, with strain ticks along it
    c.line(392, 612, 436, 606, 10, (176, 140, 92))
    c.line(390, 646, 434, 640, 10, (160, 126, 80))
    c.ring(442, 622, 26, 40, 9, (176, 140, 92))
    for i in range(4):
        c.line(398 + i * 10, 600, 392 + i * 10, 616, 3, (140, 108, 66))
    # crumb trail marking the epic journey across the counter
    for i in range(16):
        gx = 420 + (i * 61) % 520
        gy = 772 + (i * 47) % 130
        c.circle(gx, gy, 5 + i % 5, (214, 150, 78))
        c.circle(gx + 16, gy + 10, 3, (196, 128, 62))
    # sparkle of triumph near the croissant
    for sx, sy in ((430, 392), (880, 420), (640, 330)):
        c.line(sx - 20, sy, sx + 20, sy, 6, (250, 196, 80))
        c.line(sx, sy - 20, sx, sy + 20, 6, (250, 196, 80))
        c.circle(sx, sy, 7, (255, 224, 130))
    return c


def main():
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    draw().save_png(path)
    size = os.path.getsize(path)
    assert 0 < size <= 1024 * 1024, f"entry.png must be at most 1 MiB, got {size}"
    with open(path, "rb") as fh:
        header = fh.read(24)
    assert header[:8] == b"\x89PNG\r\n\x1a\n", "output is not a PNG"
    assert struct.unpack(">II", header[16:24]) == (W, H), "output is not 1024x1024"
    print(f"wrote {path} ({size} bytes, {W}x{H})")


if __name__ == "__main__":
    main()
