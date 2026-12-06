#!/usr/bin/env python3
"""One-day world news mosaic: Saturday 5 December 2026.

Draws a 1024x1024 PNG that sums up the day's world news as a mosaic of
story tiles: a dark masthead, one lead story, six picture tiles, an
"also" strip and a markets strip. Pure Python standard library, no
network, no clock, no randomness: every run writes identical bytes.

Run:  python3 main.py
Writes entry.png to $MAKEFUN_OUTPUT_DIR, or /output when unset.
"""

import math
import os
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
NAVY = (14, 27, 46)
NAVY2 = (24, 44, 72)
PAPER = (246, 241, 230)
INK = (18, 22, 30)
RED = (198, 40, 40)
AMBER = (232, 164, 32)
TEAL = (15, 125, 120)
GREEN = (46, 125, 50)
SKY = (41, 98, 168)
ORANGE = (230, 110, 20)
GREY = (120, 124, 132)
WHITE = (255, 255, 255)
CREAM = (250, 246, 236)
LINE = (200, 192, 172)

# ------------------------------------------------------- 5x7 bitmap font
# Each glyph is 7 rows of 5 bits, top row first, bit 4 is the left column.
FONT = {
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
    "W": (0x11, 0x11, 0x11, 0x15, 0x15, 0x15, 0x0A),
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
    ":": (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x00),
    "%": (0x19, 0x1A, 0x02, 0x04, 0x08, 0x0B, 0x13),
    "$": (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    "/": (0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10),
    "'": (0x04, 0x04, 0x08, 0x00, 0x00, 0x00, 0x00),
    "(": (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ")": (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    "&": (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    "!": (0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04),
    "?": (0x0E, 0x11, 0x01, 0x06, 0x04, 0x00, 0x04),
    "+": (0x00, 0x04, 0x04, 0x0E, 0x04, 0x04, 0x00),
    "=": (0x00, 0x00, 0x1F, 0x00, 0x1F, 0x00, 0x00),
    "|": (0x04, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
}


class Canvas:
    """A plain RGB pixel buffer with tiny shape and text helpers."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)
        self.fill(0, 0, w, h, bg)

    def _idx(self, x, y):
        return (y * self.w + x) * 3

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = self._idx(x, y)
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def fill(self, x, y, w, h, color):
        x0, y0 = max(x, 0), max(y, 0)
        x1, y1 = min(x + w, self.w), min(y + h, self.h)
        r, g, b = color
        for yy in range(y0, y1):
            base = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                i = base + (xx - x0) * 3
                self.px[i], self.px[i + 1], self.px[i + 2] = r, g, b

    def frame(self, x, y, w, h, color, t=2):
        self.fill(x, y, w, t, color)
        self.fill(x, y + h - t, w, t, color)
        self.fill(x, y, t, h, color)
        self.fill(x + w - t, y, t, h, color)

    def disc(self, cx, cy, r, color):
        for dy in range(-r, r + 1):
            half = int((r * r - dy * dy) ** 0.5)
            self.fill(cx - half, cy + dy, half * 2 + 1, 1, color)

    def line(self, x0, y0, x1, y1, color, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.fill(x0 - t // 2, y0 - t // 2, t, t, color)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def triangle(self, ax, ay, bx, by, cx, cy, color):
        """Filled triangle, scanline walk between the three edges."""
        pts = sorted(((ax, ay), (bx, by), (cx, cy)), key=lambda p: p[1])
        (x0, y0), (x1, y1), (x2, y2) = pts
        if y0 == y2:
            return
        for y in range(y0, y2 + 1):
            xs = []
            for (px0, py0, px1, py1) in (
                (x0, y0, x1, y1),
                (x1, y1, x2, y2),
                (x0, y0, x2, y2),
            ):
                if py0 == py1:
                    continue
                lo, hi = (py0, py1) if py0 < py1 else (py1, py0)
                if lo <= y <= hi:
                    t = (y - py0) / (py1 - py0)
                    xs.append(px0 + t * (px1 - px0))
            if len(xs) >= 2:
                xa, xb = int(min(xs)), int(max(xs))
                self.fill(xa, y, xb - xa + 1, 1, color)

    def text_width(self, s, scale):
        return len(s) * 6 * scale - scale

    def text(self, x, y, s, scale, color, align="left"):
        s = s.upper()
        w = self.text_width(s, scale)
        if align == "center":
            x -= w // 2
        elif align == "right":
            x -= w
        for ci, ch in enumerate(s):
            glyph = FONT.get(ch, FONT["?"])
            ox = x + ci * 6 * scale
            for row in range(7):
                bits = glyph[row]
                for col in range(5):
                    if bits & (1 << (4 - col)):
                        self.fill(ox + col * scale, y + row * scale,
                                  scale, scale, color)
        return w

    def wrapped(self, x, y, s, scale, max_w, color, gap=4):
        """Word-wrap s into lines of at most max_w pixels; returns lines used."""
        words = s.upper().split(" ")
        lines, cur = [], ""
        for wd in words:
            trial = (cur + " " + wd).strip()
            if self.text_width(trial, scale) <= max_w or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        for i, ln in enumerate(lines):
            self.text(x, y + i * (7 * scale + gap), ln, scale, color)
        return len(lines)


# ------------------------------------------------------------- pictograms
def icon_flame(cv, cx, cy, r):
    cv.disc(cx, cy, r, NAVY2)
    cv.triangle(cx - r // 2, cy + r // 2, cx, cy - r, cx + r // 2, cy + r // 2,
                ORANGE)
    cv.triangle(cx - r // 4, cy + r // 2, cx, cy - r // 3,
                cx + r // 4, cy + r // 2, AMBER)
    cv.fill(cx - r, cy + r // 2, r * 2, r // 5, INK)


def icon_jet(cv, cx, cy, r):
    cv.disc(cx, cy, r, SKY)
    cv.triangle(cx - r // 2, cy + r // 4, cx + r // 2, cy - r // 6,
                cx + r // 2, cy + r // 3, WHITE)
    cv.triangle(cx - r // 5, cy, cx + r // 3, cy - r // 2,
                cx + r // 3, cy + r // 6, WHITE)
    cv.triangle(cx - r // 5, cy + r // 5, cx + r // 3, cy + r // 2,
                cx + r // 3, cy + r // 6, WHITE)
    cv.fill(cx + r // 2, cy - r // 8, r // 2, r // 8, AMBER)


def icon_blast(cv, cx, cy, r):
    cv.disc(cx, cy, r, NAVY2)
    for k in range(8):
        ang = k * math.pi / 4
        ex = int(cx + (r * 0.8) * math.cos(ang))
        ey = int(cy + (r * 0.8) * math.sin(ang))
        cv.line(cx, cy, ex, ey, AMBER, 4)
    cv.disc(cx, cy, r // 3, RED)
    cv.disc(cx, cy, r // 6, WHITE)


def icon_mine(cv, cx, cy, r):
    cv.disc(cx, cy, r, TEAL)
    cv.triangle(cx - r // 2, cy + r // 2, cx, cy - r // 2,
                cx + r // 2, cy + r // 2, INK)
    cv.triangle(cx - r // 6, cy + r // 2, cx, cy + r // 6,
                cx + r // 6, cy + r // 2, AMBER)
    cv.text(cx, cy - r // 2 - 4, "30", 2, WHITE, align="center")


def icon_rock(cv, cx, cy, r):
    cv.disc(cx, cy, r, NAVY2)
    cv.disc(cx - r // 5, cy - r // 6, int(r * 0.55), GREY)
    cv.disc(cx - r // 3, cy - r // 4, r // 6, (90, 92, 98))
    cv.disc(cx + r // 8, cy + r // 8, r // 7, (90, 92, 98))
    cv.line(cx + r // 2, cy - r // 2, cx + r, cy - r, WHITE, 3)
    cv.triangle(cx + int(r * 0.85), cy - r, cx + r, cy - r - 6,
                cx + r + 4, cy - r + 8, AMBER)


def icon_cross(cv, cx, cy, r):
    cv.disc(cx, cy, r, GREEN)
    cv.fill(cx - r // 6, cy - r // 2, r // 3, r, WHITE)
    cv.fill(cx - r // 2, cy - r // 6, r, r // 3, WHITE)


def icon_lectern(cv, cx, cy, r):
    cv.disc(cx, cy, r, NAVY2)
    cv.triangle(cx - r // 2, cy + r // 2, cx - r // 5, cy - r // 6,
                cx + r // 5, cy - r // 6, WHITE)
    cv.fill(cx - r // 5, cy - r // 6, r * 2 // 5, r // 3, WHITE)
    cv.line(cx, cy - r // 6, cx, cy - r // 2, WHITE, 3)
    cv.disc(cx, cy - r // 2, r // 8, RED)


# ------------------------------------------------------------------ tiles
def tile(cv, x, y, w, h, kicker, accent, icon, headline, caption):
    cv.fill(x, y, w, h, CREAM)
    cv.frame(x, y, w, h, LINE, 2)
    cv.fill(x, y, w, 30, accent)
    cv.text(x + 12, y + 8, kicker, 2, WHITE)
    icon(cv, x + 56, y + 76, 40)
    cv.wrapped(x + 14, y + 126, headline, 3, w - 28, INK)
    cv.wrapped(x + 14, y + 126 + 2 * (7 * 3 + 4) + 6, caption, 2, w - 28,
               GREY)


def build():
    cv = Canvas(W, H, NAVY)
    cv.frame(8, 8, W - 16, H - 16, AMBER, 3)

    # Masthead.
    cv.text(512, 34, "THE WORLD TODAY", 6, WHITE, align="center")
    cv.fill(92, 108, 840, 3, RED)
    cv.text(512, 122, "SATURDAY 5 DECEMBER 2026  |  ONE DAY IN ONE IMAGE",
            3, AMBER, align="center")

    # Lead story: Fujian tunnel fire.
    lx, ly, lw, lh = 24, 164, 976, 216
    cv.fill(lx, ly, lw, lh, PAPER)
    cv.frame(lx, ly, lw, lh, LINE, 2)
    cv.fill(lx, ly, lw, 34, RED)
    cv.text(lx + 16, ly + 9, "LEAD STORY  |  CHINA", 2, WHITE)
    icon_flame(cv, lx + 110, ly + 120, 62)
    cv.wrapped(lx + 220, ly + 52, "TUNNEL FIRE KILLS 26 IN CHINA", 4,
               lw - 220 - 24, INK)
    cv.wrapped(lx + 220, ly + 52 + 2 * (7 * 4 + 4) + 12,
               "A TRUCK BLAZE IN A FUJIAN HIGHWAY TUNNEL", 2,
               lw - 220 - 24, GREY)

    # Six tiles, 3 across x 2 down.
    tiles = [
        ("MIDDLE EAST", SKY, icon_jet,
         "F-16 DOWN NEAR HORMUZ",
         "US JET CRASHES, PILOT RESCUED OFF OMAN"),
        ("UKRAINE", RED, icon_blast,
         "MISSILE HITS KYIV MALL",
         "AT LEAST 4 KILLED, 12 WOUNDED"),
        ("PAKISTAN", TEAL, icon_mine,
         "30 HOSTAGES AT COPPER MINE",
         "GUNMEN SEIZE REKO DIQ SITE"),
        ("SPACE", NAVY2, icon_rock,
         "CHINA SAMPLES ASTEROID",
         "TIANWEN-2 TOUCHES KAMO'OALEWA"),
        ("HEALTH", GREEN, icon_cross,
         "HIV SHOT REACHES ZAMBIA",
         "NEAR 100% PROTECTION, $40 A YEAR"),
        ("WASHINGTON", AMBER, icon_lectern,
         "WALTZ TO BE PRESS SECRETARY",
         "TRUMP NAMES EX-ENVOY FROM JAN 1"),
    ]
    tw, th, gx, gy = 320, 218, 8, 10
    x0, y0 = 24, 392
    for i, (kick, accent, icon, head, cap) in enumerate(tiles):
        tx = x0 + (i % 3) * (tw + gx)
        ty = y0 + (i // 3) * (th + gy)
        tile(cv, tx, ty, tw, th, kick, accent, icon, head, cap)

    # Also strip.
    ay = 848
    cv.fill(24, ay, 976, 56, NAVY2)
    cv.text(40, ay + 10, "ALSO:", 3, AMBER)
    cv.wrapped(40 + cv.text_width("ALSO: ", 3) + 8, ay + 10,
               "BOLTON JAILED 6 MONTHS - RALPH SIEGEL DIES AT 81 - "
               "SAUDI ARABIA VOWS HOUTHI RESPONSE - BLAST AT RUSSIAN "
               "NUCLEAR CENTRE KILLS 5", 2, 976 - 40 - 130, WHITE)

    # Markets strip.
    my = 914
    cv.fill(24, my, 976, 44, PAPER)
    cv.frame(24, my, 976, 44, LINE, 2)
    cv.text(512, my + 12,
            "S&P 500 7297 -1.5%   NASDAQ -2.4%   NIKKEI -2.7%   "
            "GOLD +0.3%   BRENT -1.4%",
            2, INK, align="center")

    # Footer.
    cv.text(512, 972, "5 DECEMBER 2026 - THE DAY IN ONE IMAGE", 2, GREY,
            align="center")
    return cv


def png_bytes(cv):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp) + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(build())
    with open(os.path.join(out_dir, "entry.png"), "wb") as f:
        f.write(data)


if __name__ == "__main__":
    main()
