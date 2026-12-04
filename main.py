#!/usr/bin/env python3
"""news-image-20261204: draw one image summing up the world news of
Friday 4 December 2026, as a newspaper front page.

Pure standard library only (zlib + struct + binascii for the PNG).
No network, no randomness, no clock: running it twice writes the
same bytes.
"""

import binascii
import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (248, 244, 232)
INK = (17, 17, 17)
NAVY = (22, 35, 63)
GOLD = (201, 162, 39)
RED = (176, 30, 36)
GREY = (90, 90, 90)
LIGHT_GREY = (210, 205, 190)
WHITE = (255, 255, 255)
SKY = (135, 180, 220)
GREEN = (46, 125, 50)

# 5x7 bitmap font. Each glyph is 7 rows of 5 bits, "1" = ink.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    ":": ("00000", "01100", "00000", "01100", "00000", "01100", "00000"),
    ";": ("00000", "01100", "00000", "01100", "00100", "01000", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "10101", "01110", "11111", "01110", "10101", "00000"),
}


def text_width(s, scale):
    """Pixel width of s at the given scale (1px gap between glyphs)."""
    return len(s) * 6 * scale - scale if s else 0


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        for yy in range(max(y, 0), min(y + h, self.h)):
            base = (yy * self.w + max(x, 0)) * 3
            span = min(x + w, self.w) - max(x, 0)
            if span > 0:
                self.px[base:base + span * 3] = bytes(color) * span

    def hline(self, x, y, w, color):
        self.rect(x, y, w, 1, color)

    def vline(self, x, y, h, color):
        self.rect(x, y, 1, h, color)

    def line(self, x0, y0, x1, y1, color, width=1):
        """Bresenham line, with thickness by parallel offsets."""
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        x, y = x0, y0
        half = width // 2
        while True:
            for ox in range(-half, half + 1):
                for oy in range(-half, half + 1):
                    self.set(x + ox, y + oy, color)
            if x == x1 and y == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x += sx
            if e2 < dx:
                err += dx
                y += sy

    def polyline(self, points, color, width=1):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            self.line(x0, y0, x1, y1, color, width)

    def circle(self, cx, cy, r, color):
        for yy in range(cy - r, cy + r + 1):
            dx = int((r * r - (yy - cy) ** 2) ** 0.5)
            self.rect(cx - dx, yy, 2 * dx + 1, 1, color)

    def ring(self, cx, cy, r, color, width=2):
        for yy in range(cy - r - width, cy + r + width + 1):
            for xx in range(cx - r - width, cx + r + width + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - width < d <= r:
                    self.set(xx, yy, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        minx, maxx = min(x0, x1, x2), max(x0, x1, x2)
        miny, maxy = min(y0, y1, y2), max(y0, y1, y2)
        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if d == 0:
            return
        for yy in range(miny, maxy + 1):
            for xx in range(minx, maxx + 1):
                a = ((y1 - y2) * (xx - x2) + (x2 - x1) * (yy - y2)) / d
                b = ((y2 - y0) * (xx - x2) + (x0 - x2) * (yy - y2)) / d
                c = 1 - a - b
                if a >= 0 and b >= 0 and c >= 0:
                    self.set(xx, yy, color)

    def text(self, x, y, s, scale, color):
        # The bitmap font holds capitals only; render everything in caps.
        s = s.upper()
        for ci, ch in enumerate(s):
            glyph = FONT.get(ch, FONT["?"])
            ox = x + ci * 6 * scale
            for row, bits in enumerate(glyph):
                for col, bit in enumerate(bits):
                    if bit == "1":
                        self.rect(ox + col * scale, y + row * scale,
                                  scale, scale, color)

    def text_centered(self, y, s, scale, color):
        self.text((self.w - text_width(s, scale)) // 2, y, s, scale, color)


def wrap_text(s, max_chars):
    """Greedy word wrap into lines of at most max_chars characters."""
    lines, cur = [], ""
    for word in s.split(" "):
        if cur and len(cur) + 1 + len(word) > max_chars:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    if cur:
        lines.append(cur)
    return lines


def png_bytes(canvas):
    """Encode the canvas as a PNG (RGB, 8-bit, filter 0 each row)."""
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.px[y * stride:(y + 1) * stride]

    def chunk(kind, data):
        out = struct.pack(">I", len(data)) + kind + data
        out += struct.pack(">I", binascii.crc32(kind + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


# ---------------------------------------------------------------- icons

def icon_chart(c, x, y, s):
    """Rising line that falls sharply: the market on the news."""
    c.rect(x, y, s, s, WHITE)
    c.rect(x, y, s, 3, NAVY)
    c.rect(x, y, 3, s, NAVY)
    pts = [(x + 8, y + s - 14), (x + s // 3, y + s // 2),
           (x + 2 * s // 3, y + 16), (x + s - 10, y + s - 18)]
    c.polyline(pts, GREEN, 3)
    c.line(pts[2][0], pts[2][1], pts[3][0], pts[3][1], RED, 3)
    c.line(pts[3][0] - 12, pts[3][1] - 2, pts[3][0], pts[3][1], RED, 3)
    c.line(pts[3][0] - 2, pts[3][1] - 12, pts[3][0], pts[3][1], RED, 3)


def icon_camera(c, x, y, s):
    """Film camera: the cinema."""
    c.rect(x, y, s, s, WHITE)
    c.rect(x + 8, y + 10, s - 16, s - 26, INK)
    c.rect(x + 8, y + 10, s - 16, 8, NAVY)
    c.circle(x + s // 2, y + s // 2 + 6, 16, SKY)
    c.ring(x + s // 2, y + s // 2 + 6, 16, WHITE, 3)
    c.circle(x + s // 2, y + s // 2 + 6, 6, INK)
    c.rect(x + s - 14, y + 12, 6, 6, GOLD)
    c.rect(x + s - 14, y + 26, 6, 6, GOLD)


def icon_flags(c, x, y, s):
    """Two flags on poles: China and North Korea meet in Beijing."""
    c.rect(x, y, s, s, WHITE)
    c.vline(x + 14, y + 8, s - 16, INK)
    c.vline(x + s - 16, y + 8, s - 16, INK)
    # China: red flag, five small stars.
    c.rect(x + 16, y + 8, 24, 16, RED)
    c.circle(x + 21, y + 13, 2, GOLD)
    c.circle(x + 27, y + 11, 1, GOLD)
    c.circle(x + 30, y + 14, 1, GOLD)
    c.circle(x + 27, y + 17, 1, GOLD)
    c.circle(x + 23, y + 17, 1, GOLD)
    # North Korea: blue / white / red stripes.
    c.rect(x + s - 14, y + 8, 24, 16, (0, 74, 153))
    c.rect(x + s - 14, y + 12, 24, 8, WHITE)
    c.rect(x + s - 14, y + 14, 24, 4, RED)
    c.circle(x + s - 9, y + 16, 2, RED)


def icon_parliament(c, x, y, s):
    """A parliament building: columns under a pediment."""
    c.rect(x, y, s, s, WHITE)
    c.triangle(x + 8, y + 26, x + s - 8, y + 26, x + s // 2, y + 10, NAVY)
    c.rect(x + 12, y + 26, s - 24, 4, NAVY)
    for i in range(4):
        cx = x + 16 + i * (s - 32) // 3
        c.rect(cx, y + 32, 6, s - 44, NAVY)
    c.rect(x + 8, y + s - 12, s - 16, 4, NAVY)


def icon_building(c, x, y, s):
    """A city building under smoke: strikes on Kyiv."""
    c.rect(x, y, s, s, WHITE)
    c.circle(x + s // 2 - 8, y + 12, 8, GREY)
    c.circle(x + s // 2 + 10, y + 8, 10, GREY)
    c.circle(x + s // 2 + 2, y + 20, 7, LIGHT_GREY)
    c.rect(x + 12, y + 30, s - 24, s - 42, NAVY)
    for r in range(3):
        for col in range(4):
            c.rect(x + 20 + col * 12, y + 38 + r * 12, 6, 6, GOLD)
    c.triangle(x + s // 2 - 6, y + 30, x + s // 2 + 6, y + 30,
               x + s // 2, y + 18, RED)


def icon_fence(c, x, y, s):
    """A closed border fence."""
    c.rect(x, y, s, s, WHITE)
    for i in range(5):
        cx = x + 10 + i * (s - 20) // 4
        c.rect(cx, y + 12, 4, s - 24, INK)
    c.rect(x + 6, y + 22, s - 12, 4, RED)
    c.rect(x + 6, y + s - 26, s - 12, 4, RED)
    c.line(x + 8, y + s - 14, x + s - 8, y + 14, RED, 3)


def icon_storm(c, x, y, s):
    """Rain cloud over waves: the California storm."""
    c.rect(x, y, s, s, WHITE)
    c.circle(x + s // 2 - 12, y + 24, 14, NAVY)
    c.circle(x + s // 2 + 8, y + 20, 16, NAVY)
    c.circle(x + s // 2 + 2, y + 30, 16, NAVY)
    c.rect(x + s // 2 - 26, y + 30, 54, 10, NAVY)
    for i in range(3):
        rx = x + 16 + i * 18
        c.line(rx, y + 48, rx - 6, y + 62, SKY, 3)
    c.polyline([(x + 8, y + s - 12), (x + 20, y + s - 20),
                (x + 32, y + s - 12), (x + 44, y + s - 20),
                (x + 56, y + s - 12)], SKY, 3)


# ---------------------------------------------------------------- layout

def icon_plane(c, x, y, s):
    """A plane coming home: Gonzalez returns to Caracas."""
    c.rect(x, y, s, s, WHITE)
    # Sky and runway.
    c.rect(x, y, s, s - 14, SKY)
    c.rect(x, y + s - 14, s, 14, INK)
    c.rect(x, y + s - 14, s, 2, WHITE)
    # Fuselage, nose, tail, wings.
    c.rect(x + 8, y + 22, s - 20, 10, NAVY)
    c.triangle(x + s - 12, y + 22, x + s - 12, y + 32,
               x + s - 2, y + 27, NAVY)
    c.triangle(x + 14, y + 22, x + 20, y + 22, x + 14, y + 12, NAVY)
    c.triangle(x + 24, y + 32, x + 36, y + 32, x + 30, y + 44, NAVY)
    c.triangle(x + 30, y + 22, x + 44, y + 22, x + 37, y + 10, NAVY)
    for wx in (18, 28, 38):
        c.rect(x + wx, y + 24, 5, 5, SKY)


def icon_ship(c, x, y, s):
    """A tanker in the Gulf, with a sea mine below."""
    c.rect(x, y, s, s, WHITE)
    c.rect(x, y, s, s - 18, SKY)
    # Hull and bridge.
    c.triangle(x + 10, y + 34, x + s - 10, y + 34, x + s - 16, y + 46, NAVY)
    c.rect(x + 10, y + 34, s - 20, 12, NAVY)
    c.rect(x + s - 26, y + 22, 12, 12, NAVY)
    c.vline(x + 16, y + 18, 16, NAVY)
    # Waves.
    c.polyline([(x + 6, y + s - 14), (x + 18, y + s - 20),
                (x + 30, y + s - 14), (x + 42, y + s - 20),
                (x + 54, y + s - 14)], SKY, 3)
    # Sea mine: spiked circle.
    mx, my = x + s // 2, y + s - 8
    c.circle(mx, my, 5, INK)
    for dx, dy in ((-7, 0), (7, 0), (0, -7), (-5, -5), (5, -5)):
        c.line(mx, my, mx + dx, my + dy, INK, 2)


def icon_chip(c, x, y, s):
    """A computer chip: the Nvidia hearing."""
    c.rect(x, y, s, s, WHITE)
    c.rect(x + 12, y + 12, s - 24, s - 24, INK)
    c.rect(x + 20, y + 20, s - 40, s - 40, GREEN)
    c.text(x + 24, y + 24, "NV", 2, WHITE)
    for i in range(4):
        px = x + 16 + i * 10
        c.rect(px, y + 6, 4, 6, INK)
        c.rect(px, y + s - 12, 4, 6, INK)
        py = y + 16 + i * 10
        c.rect(x + 6, py, 6, 4, INK)
        c.rect(x + s - 12, py, 6, 4, INK)


def icon_helmet(c, x, y, s):
    """A blue peacekeeper helmet: the Gaza force."""
    c.rect(x, y, s, s, WHITE)
    c.circle(x + s // 2, y + 32, 18, (0, 90, 180))
    c.rect(x + s // 2 - 18, y + 32, 36, 8, (0, 90, 180))
    c.rect(x + 10, y + 40, s - 20, 5, (0, 90, 180))
    c.rect(x + s // 2 - 3, y + 12, 6, 8, (0, 90, 180))
    c.text(x + s // 2 - 6, y + 20, "UN", 2, WHITE)


def icon_ballot(c, x, y, s):
    """A ballot box: Serbia's boycotted vote."""
    c.rect(x, y, s, s, WHITE)
    c.rect(x + 10, y + 24, s - 20, s - 32, NAVY)
    c.rect(x + 6, y + 18, s - 12, 8, NAVY)
    c.rect(x + s // 2 - 8, y + 20, 16, 3, WHITE)
    c.rect(x + s // 2 - 5, y + 6, 10, 12, WHITE)
    c.rect(x + s // 2 - 5, y + 6, 10, 12, INK)
    c.rect(x + s // 2 - 5, y + 6, 10, 3, WHITE)
    c.text(x + 10, y + 34, "VOTE", 2, WHITE)


# ---------------------------------------------------------------- layout

STORIES = [
    ("GULF ON THE BRINK",
     "IRAN TAKES US BLOCKADE TO UN; TANKERS HIT MINES.",
     icon_ship),
    ("HUANG GRILLED",
     "NVIDIA CHIEF ADMITS CHIPS SMUGGLED TO CHINA.",
     icon_chip),
    ("KYIV MOURNS 13",
     "GERMAN EMBASSY HIT; BERLIN PLEDGES MISSILES.",
     icon_building),
    ("GAZA FORCE AGREED",
     "500 TROOPS TO DEPLOY WITHIN TWO MONTHS.",
     icon_helmet),
    ("SERBIA BOYCOTT",
     "VUCIC PARTY QUITS RACE; STUDENTS' MAN LEADS.",
     icon_ballot),
    ("INDIA HIKES RATES",
     "SURPRISE HALF-POINT RISE JOLTS MARKETS.",
     icon_chart),
]


def build_image():
    c = Canvas(W, H, PAPER)

    # Masthead: the paper's name and the day it sums up.
    c.rect(0, 0, W, 116, NAVY)
    c.text_centered(16, "THE WORLD TODAY", 6, WHITE)
    c.text_centered(78, "FRIDAY 4 DECEMBER 2026", 3, GOLD)
    c.rect(0, 116, W, 4, GOLD)

    # Lead story: Gonzalez returns to Venezuela.
    c.text(32, 140, "GONZALEZ", 8, INK)
    c.text(32, 212, "COMES HOME", 8, RED)
    lead = ("Exiled leader, 77, lands in Caracas "
            "after two years in Spain. Crowds chant "
            "'elections now' as Machado greets him.")
    for i, line in enumerate(wrap_text(lead, 31)):
        c.text(32, 292 + i * 24, line, 3, INK)

    # Lead art: the Venezuelan flag, flown again at home.
    c.rect(640, 140, 352, 240, WHITE)
    for k in range(3):
        c.rect(640, 140 + k, 352, 1, NAVY)
        c.rect(640 + k, 140, 1, 240, NAVY)
        c.rect(640, 377 - k, 352, 1, NAVY)
        c.rect(989 - k, 140, 1, 240, NAVY)
    # Yellow, blue, red stripes.
    c.rect(656, 154, 320, 56, (252, 195, 0))
    c.rect(656, 210, 320, 56, (0, 60, 180))
    c.rect(656, 266, 320, 56, (210, 0, 0))
    # Eight stars in an arc on the blue stripe.
    for i in range(8):
        sx = 700 + i * 36
        sy = 238 - abs(i - 3.5) * 4
        c.circle(int(sx), int(sy), 4, WHITE)
    c.text(656, 336, "THE FLAG FLIES AGAIN", 2, INK)
    c.text(656, 352, "ELECTIONS NEXT YEAR", 2, GREY)

    # Rule, then the day's other stories, one row each.
    c.rect(24, 404, W - 48, 3, INK)
    y = 424
    for headline, caption, icon in STORIES:
        icon(c, 32, y + 4, 64)
        c.text(116, y + 6, headline, 4, INK)
        c.text(116, y + 44, caption, 3, INK)
        y += 86
    # y is now 940; a hairline closes the list.
    c.rect(24, 936, W - 48, 2, LIGHT_GREY)

    # Footer strip: the rest of the day.
    c.rect(0, 952, W, 72, NAVY)
    c.text_centered(962, "ALSO: TRUMP SIGNS PERMITTING BILL - BITCOIN TUMBLES",
                    3, WHITE)
    c.text_centered(990, "EU CUTS RELOCATION PLEDGES - GAIA MAPS THE MILKY WAY",
                    3, GOLD)
    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(build_image())
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
