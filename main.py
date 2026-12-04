#!/usr/bin/env python3
"""news-image-20261204: one picture that sums up the world news of
Friday 4 December 2026, drawn as a newspaper front page.

Pure standard library only. No network, no randomness, no clock:
running it twice writes the same bytes to /output/entry.png.
"""

import binascii, os, struct, zlib

SIZE = 1024

# Palette as hex values; rgb() below splits them into channels.
PALETTE = {
    "paper": 0xF8F4E8, "ink": 0x111111, "navy": 0x16233F,
    "gold": 0xC9A227, "red": 0xB01E24, "grey": 0x5A5A5A,
    "pale": 0xD2CDBE, "white": 0xFFFFFF, "sky": 0x87B4DC,
    "green": 0x2E7D32, "flagblue": 0x003CB4, "flagyellow": 0xFCC300,
    "flagred": 0xD20000, "peace": 0x005AB4,
}


def rgb(name):
    v = PALETTE[name]
    return ((v >> 16) & 255, (v >> 8) & 255, v & 255)


# 5x7 capitals. Each glyph is seven rows; each row is five bits packed
# into an int, bit 4 on the left. Only capitals are drawn; text is
# upper-cased before it is rendered.
GLYPHS = {
    "A": (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "B": (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    "C": (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    "D": (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    "E": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    "F": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    "G": (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    "H": (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "I": (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "J": (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    "K": (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    "L": (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    "M": (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    "N": (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    "O": (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "P": (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    "Q": (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    "R": (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    "S": (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "T": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "U": (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "V": (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "W": (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    "X": (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    "Y": (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    "Z": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    "0": (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    "1": (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "2": (0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    "3": (0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E),
    "4": (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    "5": (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    "6": (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    "7": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    "8": (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    "9": (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    " ": (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00),
    ".": (0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C),
    ",": (0x00, 0x00, 0x00, 0x00, 0x0C, 0x04, 0x08),
    "-": (0x00, 0x00, 0x00, 0x0E, 0x00, 0x00, 0x00),
    "'": (0x04, 0x04, 0x08, 0x00, 0x00, 0x00, 0x00),
    "!": (0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04),
    "?": (0x0E, 0x11, 0x01, 0x06, 0x04, 0x00, 0x04),
    "(": (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ")": (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    "/": (0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10),
    "$": (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    "%": (0x19, 0x1A, 0x02, 0x04, 0x08, 0x0B, 0x13),
    "+": (0x00, 0x04, 0x04, 0x1F, 0x04, 0x04, 0x00),
    ":": (0x00, 0x0C, 0x00, 0x0C, 0x00, 0x0C, 0x00),
    ";": (0x00, 0x0C, 0x00, 0x0C, 0x04, 0x08, 0x00),
    "=": (0x00, 0x00, 0x1F, 0x00, 0x1F, 0x00, 0x00),
    "*": (0x00, 0x15, 0x0E, 0x1F, 0x0E, 0x15, 0x00),
}


def measure(text, scale):
    """Pixel width of text at the given scale."""
    return len(text) * 6 * scale - scale if text else 0


def fold(text, limit):
    """Greedy word wrap into lines of at most limit characters."""
    lines, current = [], ""
    for word in text.split(" "):
        if current and len(current) + 1 + len(word) > limit:
            lines.append(current)
            current = word
        else:
            current = (current + " " + word).strip()
    if current:
        lines.append(current)
    return lines


class Page:
    """A SIZE x SIZE RGB canvas backed by one flat bytearray."""

    def __init__(self, background):
        self.buf = bytearray(rgb(background) * (SIZE * SIZE))

    def dot(self, x, y, colour):
        if 0 <= x < SIZE and 0 <= y < SIZE:
            i = (y * SIZE + x) * 3
            self.buf[i:i + 3] = bytes(rgb(colour))

    def fill(self, x, y, w, h, colour):
        paint = bytes(rgb(colour))
        x0, x1 = max(x, 0), min(x + w, SIZE)
        if x1 <= x0:
            return
        span = x1 - x0
        for yy in range(max(y, 0), min(y + h, SIZE)):
            base = (yy * SIZE + x0) * 3
            self.buf[base:base + span * 3] = paint * span

    def hbar(self, x, y, w, colour):
        self.fill(x, y, w, 1, colour)

    def vbar(self, x, y, h, colour):
        self.fill(x, y, 1, h, colour)

    def seg(self, x0, y0, x1, y1, colour, thick=1):
        """Bresenham segment, thickened by square stamps."""
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err, x, y = dx - dy, x0, y0
        half = thick // 2
        while True:
            for ox in range(-half, half + 1):
                for oy in range(-half, half + 1):
                    self.dot(x + ox, y + oy, colour)
            if x == x1 and y == y1:
                return
            step = 2 * err
            if step > -dy:
                err -= dy
                x += sx
            if step < dx:
                err += dx
                y += sy

    def path(self, points, colour, thick=1):
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            self.seg(x0, y0, x1, y1, colour, thick)

    def disc(self, cx, cy, r, colour):
        for yy in range(cy - r, cy + r + 1):
            half = int((r * r - (yy - cy) ** 2) ** 0.5)
            self.fill(cx - half, yy, 2 * half + 1, 1, colour)

    def circ(self, cx, cy, r, colour, thick=2):
        for yy in range(cy - r - thick, cy + r + thick + 1):
            for xx in range(cx - r - thick, cx + r + thick + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if r - thick < d <= r:
                    self.dot(xx, yy, colour)

    def tri(self, x0, y0, x1, y1, x2, y2, colour):
        lo_x, hi_x = min(x0, x1, x2), max(x0, x1, x2)
        lo_y, hi_y = min(y0, y1, y2), max(y0, y1, y2)
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if den == 0:
            return
        for yy in range(lo_y, hi_y + 1):
            for xx in range(lo_x, hi_x + 1):
                a = ((y1 - y2) * (xx - x2) + (x2 - x1) * (yy - y2)) / den
                b = ((y2 - y0) * (xx - x2) + (x0 - x2) * (yy - y2)) / den
                if a >= 0 and b >= 0 and 1 - a - b >= 0:
                    self.dot(xx, yy, colour)

    def glyph(self, x, y, ch, scale, colour):
        rows = GLYPHS.get(ch, GLYPHS["?"])
        for row, bits in enumerate(rows):
            for col in range(5):
                if (bits >> (4 - col)) & 1:
                    self.fill(x + col * scale, y + row * scale,
                              scale, scale, colour)

    def word(self, x, y, text, scale, colour):
        for i, ch in enumerate(text.upper()):
            self.glyph(x + i * 6 * scale, y, ch, scale, colour)

    def centred(self, y, text, scale, colour):
        self.word((SIZE - measure(text, scale)) // 2, y, text, scale, colour)


def encode(page):
    """Serialise the page as a PNG (8-bit RGB, no filtering)."""
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += page.buf[y * stride:(y + 1) * stride]

    def block(tag, payload):
        head = struct.pack(">I", len(payload)) + tag + payload
        tail = struct.pack(">I", binascii.crc32(tag + payload) & 0xFFFFFFFF)
        return head + tail

    header = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + block(b"IHDR", header)
            + block(b"IDAT", zlib.compress(bytes(raw), 9))
            + block(b"IEND", b""))


# ---------------------------------------------------------------- icons
# Each icon draws inside a square of side s at (x, y) on a white card.

def pic_ship(p, x, y, s):
    """A tanker crossing the Gulf, a sea mine under the waves."""
    p.fill(x, y, s, s, "white")
    p.fill(x, y, s, s - 18, "sky")
    p.tri(x + 10, y + 34, x + s - 10, y + 34, x + s - 16, y + 46, "navy")
    p.fill(x + 10, y + 34, s - 20, 12, "navy")
    p.fill(x + s - 26, y + 22, 12, 12, "navy")
    p.vbar(x + 16, y + 18, 16, "navy")
    p.path([(x + 6, y + s - 14), (x + 18, y + s - 20),
            (x + 30, y + s - 14), (x + 42, y + s - 20),
            (x + 54, y + s - 14)], "sky", 3)
    mx, my = x + s // 2, y + s - 8
    p.disc(mx, my, 5, "ink")
    for dx, dy in ((-7, 0), (7, 0), (0, -7), (-5, -5), (5, -5)):
        p.seg(mx, my, mx + dx, my + dy, "ink", 2)


def pic_chip(p, x, y, s):
    """A processor: the Senate hearing on smuggled Nvidia chips."""
    p.fill(x, y, s, s, "white")
    p.fill(x + 12, y + 12, s - 24, s - 24, "ink")
    p.fill(x + 20, y + 20, s - 40, s - 40, "green")
    p.word(x + 24, y + 24, "NV", 2, "white")
    for i in range(4):
        px = x + 16 + i * 10
        p.fill(px, y + 6, 4, 6, "ink")
        p.fill(px, y + s - 12, 4, 6, "ink")
        py = y + 16 + i * 10
        p.fill(x + 6, py, 6, 4, "ink")
        p.fill(x + s - 12, py, 6, 4, "ink")


def pic_strike(p, x, y, s):
    """A tower block under smoke: the strikes on Kyiv."""
    p.fill(x, y, s, s, "white")
    p.disc(x + s // 2 - 8, y + 12, 8, "grey")
    p.disc(x + s // 2 + 10, y + 8, 10, "grey")
    p.disc(x + s // 2 + 2, y + 20, 7, "pale")
    p.fill(x + 12, y + 30, s - 24, s - 42, "navy")
    for r in range(3):
        for c in range(4):
            p.fill(x + 20 + c * 12, y + 38 + r * 12, 6, 6, "gold")
    p.tri(x + s // 2 - 6, y + 30, x + s // 2 + 6, y + 30,
          x + s // 2, y + 18, "red")


def pic_helmet(p, x, y, s):
    """A blue peacekeeper helmet: the Gaza stabilisation force."""
    p.fill(x, y, s, s, "white")
    p.disc(x + s // 2, y + 32, 18, "peace")
    p.fill(x + s // 2 - 18, y + 32, 36, 8, "peace")
    p.fill(x + 10, y + 40, s - 20, 5, "peace")
    p.fill(x + s // 2 - 3, y + 12, 6, 8, "peace")
    p.word(x + s // 2 - 6, y + 20, "UN", 2, "white")


def pic_ballot(p, x, y, s):
    """A ballot box: Serbia's boycotted presidential vote."""
    p.fill(x, y, s, s, "white")
    p.fill(x + 10, y + 24, s - 20, s - 32, "navy")
    p.fill(x + 6, y + 18, s - 12, 8, "navy")
    p.fill(x + s // 2 - 8, y + 20, 16, 3, "white")
    p.fill(x + s // 2 - 5, y + 6, 10, 12, "ink")
    p.fill(x + s // 2 - 5, y + 6, 10, 3, "white")
    p.word(x + 10, y + 34, "VOTE", 2, "white")


def pic_chart(p, x, y, s):
    """A market line that climbs, then falls hard: the rate shock."""
    p.fill(x, y, s, s, "white")
    p.fill(x, y, s, 3, "navy")
    p.fill(x, y, 3, s, "navy")
    pts = [(x + 8, y + s - 14), (x + s // 3, y + s // 2),
           (x + 2 * s // 3, y + 16), (x + s - 10, y + s - 18)]
    p.path(pts[:3], "green", 3)
    p.seg(pts[2][0], pts[2][1], pts[3][0], pts[3][1], "red", 3)
    p.seg(pts[3][0] - 12, pts[3][1] - 2, pts[3][0], pts[3][1], "red", 3)
    p.seg(pts[3][0] - 2, pts[3][1] - 12, pts[3][0], pts[3][1], "red", 3)


# ---------------------------------------------------------------- layout

ROWS = [
    ("GULF ON THE BRINK",
     "IRAN TAKES US BLOCKADE TO UN; TANKERS HIT MINES.",
     pic_ship),
    ("HUANG GRILLED",
     "NVIDIA CHIEF ADMITS CHIPS SMUGGLED TO CHINA.",
     pic_chip),
    ("KYIV MOURNS 13",
     "GERMAN EMBASSY HIT; BERLIN PLEDGES MISSILES.",
     pic_strike),
    ("GAZA FORCE AGREED",
     "500 TROOPS TO DEPLOY WITHIN TWO MONTHS.",
     pic_helmet),
    ("SERBIA BOYCOTT",
     "VUCIC PARTY QUITS RACE; STUDENTS' MAN LEADS.",
     pic_ballot),
    ("INDIA HIKES RATES",
     "SURPRISE HALF-POINT RISE JOLTS MARKETS.",
     pic_chart),
]


def compose():
    p = Page("paper")

    # Masthead: the paper's name and the day it sums up.
    p.fill(0, 0, SIZE, 116, "navy")
    p.centred(16, "THE WORLD TODAY", 6, "white")
    p.centred(78, "FRIDAY 4 DECEMBER 2026", 3, "gold")
    p.fill(0, 116, SIZE, 4, "gold")

    # Lead story: Gonzalez comes home to Venezuela.
    p.word(32, 140, "GONZALEZ", 8, "ink")
    p.word(32, 212, "COMES HOME", 8, "red")
    lead = ("Exiled leader, 77, lands in Caracas "
            "after two years in Spain. Crowds chant "
            "'elections now' as Machado greets him.")
    for i, line in enumerate(fold(lead, 31)):
        p.word(32, 292 + i * 24, line, 3, "ink")

    # Lead art: the Venezuelan flag, flown again at home.
    p.fill(640, 140, 352, 240, "white")
    for k in range(3):
        p.fill(640, 140 + k, 352, 1, "navy")
        p.fill(640 + k, 140, 1, 240, "navy")
        p.fill(640, 377 - k, 352, 1, "navy")
        p.fill(989 - k, 140, 1, 240, "navy")
    p.fill(656, 154, 320, 56, "flagyellow")
    p.fill(656, 210, 320, 56, "flagblue")
    p.fill(656, 266, 320, 56, "flagred")
    for i in range(8):
        sx = 700 + i * 36
        sy = 238 - abs(i - 3.5) * 4
        p.disc(int(sx), int(sy), 4, "white")
    p.word(656, 336, "THE FLAG FLIES AGAIN", 2, "ink")
    p.word(656, 352, "ELECTIONS NEXT YEAR", 2, "grey")

    # Rule, then the day's other stories, one row each.
    p.fill(24, 404, SIZE - 48, 3, "ink")
    y = 424
    for headline, caption, draw in ROWS:
        draw(p, 32, y + 4, 64)
        p.word(116, y + 6, headline, 4, "ink")
        p.word(116, y + 44, caption, 3, "ink")
        y += 86
    p.fill(24, 936, SIZE - 48, 2, "pale")

    # Footer strip: the rest of the day.
    p.fill(0, 952, SIZE, 72, "navy")
    p.centred(962, "ALSO: TRUMP SIGNS PERMITTING BILL - BITCOIN TUMBLES",
              3, "white")
    p.centred(990, "EU CUTS RELOCATION PLEDGES - GAIA MAPS THE MILKY WAY",
              3, "gold")
    return p


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = encode(compose())
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
