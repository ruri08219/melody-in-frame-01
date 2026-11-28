#!/usr/bin/env python3
"""Melody in Frame — render the Your Melody section for SYMPHONY Prelude Pass #546.

Stdlib only. Writes /output/entry.png (1024x1024, at most 1 MiB).

The eight notes are derived exactly as the site's melody.js derives them
(locked 2026-11-22, public recipe in github.com/Ombosd123/symphony-opus):
  h = keccak-256 of the 20 raw bytes of the holder's wallet address
  notes[i] = SCALE[h[i] % 10]
  SCALE = C-major pentatonic over two octaves [C4 D4 E4 G4 A4 C5 D5 E5 G5 A5]
  beats[i] = 0.5 if h[8+i] is even, else 1 beat (1 beat = 0.45 s)
  Melody No = the holder's Prelude Pass tokenId.

Holder wallet: 0x4e5376228C99e45a978392D1010ee7597278d885 (Binance Agent ID ruri08.ai)
Prelude Pass tokenId: 546 (registered on-chain, tx
0xd4ab104c3cc37c63df495a9a1dfb6023648a3d36e32f3e60ce07b36e8cbcbf18, block 136203843)
keccak-256(address) = da79d40f723bb16c2ad65273c52a884b29ed5e58ecc08c40d10bd1b1ce5590ea
  (verified three ways: pure-python Keccak below, `cast keccak`, ethers.js keccak256)
Derived melody: G5 D4 E4 C5 A4 A5 E5 G5
Derived rhythm: 0.5 0.5 0.5 1 1 0.5 0.5 1 beats

Revision (r2): staff-note stems thickened from 3 px to 5 px and the
eighth-note flags redrawn as bold double-swept curves (was a single thin
2 px hook that read as a smudge at a glance), so the melody — the focus of
the image — is legible immediately. Same treatment for the decorative
quavers so every flag in the frame matches.

Run: python3 main.py  ->  /output/entry.png
"""

import math
import os
import struct
import sys
import zlib

WALLET = "0x4e5376228C99e45a978392D1010ee7597278d885"
TOKEN_ID = 546
AGENT_ID = "ruri08.ai"
OUT_PATH = "/output/entry.png"
W = 1024
H = 1024

# ---------------------------------------------------------------- Keccak-256
# Original Keccak padding (0x01), NOT SHA-3 (0x06). hashlib.sha3_256 is SHA-3
# and gives a different digest, so Keccak-f[1600] is implemented here.
RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808a, 0x8000000080008000,
      0x000000000000808b, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009,
      0x000000000000008a, 0x0000000000000088, 0x0000000080008009, 0x000000008000000a,
      0x000000008000808b, 0x800000000000008b, 0x8000000000008089, 0x8000000000008003,
      0x8000000000008002, 0x8000000000000080, 0x000000000000800a, 0x800000008000000a,
      0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
ROT = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61],
       [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
MASK64 = (1 << 64) - 1


def _rol(x, n):
    return ((x << n) | (x >> (64 - n))) & MASK64


def _keccak_f(state):
    for rnd in range(24):
        c = [state[x] ^ state[x + 5] ^ state[x + 10] ^ state[x + 15] ^ state[x + 20]
             for x in range(5)]
        d = [c[(x - 1) % 5] ^ _rol(c[(x + 1) % 5], 1) for x in range(5)]
        for x in range(5):
            for y in range(5):
                state[x + 5 * y] ^= d[x]
        b = [0] * 25
        for x in range(5):
            for y in range(5):
                b[y + 5 * ((2 * x + 3 * y) % 5)] = _rol(state[x + 5 * y], ROT[x][y])
        for x in range(5):
            for y in range(5):
                state[x + 5 * y] = b[x + 5 * y] ^ ((~b[(x + 1) % 5 + 5 * y]) & b[(x + 2) % 5 + 5 * y])
        state[0] ^= RC[rnd]
    return state


def keccak256(data):
    rate = 136
    padded = bytearray(data)
    padded.append(0x01)
    while len(padded) % rate != rate - 1:
        padded.append(0x00)
    padded.append(0x80)
    state = [0] * 25
    for off in range(0, len(padded), rate):
        block = padded[off:off + rate]
        for i in range(rate // 8):
            state[i] ^= int.from_bytes(block[i * 8:(i + 1) * 8], "little")
        state = _keccak_f(state)
    return b"".join(state[i].to_bytes(8, "little") for i in range(4))


SCALE = [("C4", 60), ("D4", 62), ("E4", 64), ("G4", 67), ("A4", 69),
         ("C5", 72), ("D5", 74), ("E5", 76), ("G5", 79), ("A5", 81)]


def derive_melody(address_hex):
    """Return (notes, rhythm) exactly as melody.js derives them."""
    raw = bytes.fromhex(address_hex[2:] if address_hex.startswith("0x") else address_hex)
    h = keccak256(raw)
    notes = []
    rhythm = []
    for i in range(8):
        name, midi = SCALE[h[i] % 10]
        notes.append((name, midi))
        rhythm.append(0.5 if h[8 + i] % 2 == 0 else 1)
    return notes, rhythm


# ---------------------------------------------------------------- 5x7 font
# Classic 5x7 bitmap font, uppercase + digits + a few marks. Each glyph is
# 7 rows of 5 bits ('1' = on). Lowercase letters reuse the uppercase glyphs.
# Verified by rendering and reading the image.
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
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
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
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    "=": ("00000", "00000", "01110", "00000", "01110", "00000", "00000"),
    "·": ("00000", "00000", "01100", "01100", "00000", "00000", "00000"),
}
for _ch in list(FONT):
    if _ch.isupper():
        FONT[_ch.lower()] = FONT[_ch]

# ---------------------------------------------------------------- palette
NAVY_TOP = (10, 15, 51)
NAVY_BOT = (19, 26, 73)
GOLD = (227, 185, 78)
GOLD_DIM = (176, 141, 46)
WHITE = (245, 241, 230)
MUTED = (154, 163, 199)
STAFF = (216, 220, 232)
KEY_WHITE = (245, 241, 230)
KEY_GOLD = (201, 162, 39)
KEY_BLACK = (16, 20, 46)
KEY_EDGE = (58, 66, 112)


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, top, bottom):
        self.w = w
        self.h = h
        self.buf = bytearray(w * h * 3)
        for y in range(h):
            t = y / max(h - 1, 1)
            r = round(top[0] + (bottom[0] - top[0]) * t)
            g = round(top[1] + (bottom[1] - top[1]) * t)
            b = round(top[2] + (bottom[2] - top[2]) * t)
            row = bytes((r, g, b)) * w
            self.buf[y * w * 3:(y + 1) * w * 3] = row

    def px(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.buf[i:i + 3] = bytes(color)

    def fill_rect(self, x0, y0, x1, y1, color):
        x0 = max(0, x0)
        y0 = max(0, y0)
        x1 = min(self.w - 1, x1)
        y1 = min(self.h - 1, y1)
        if x1 < x0 or y1 < y0:
            return
        row = bytes(color) * (x1 - x0 + 1)
        for y in range(y0, y1 + 1):
            i = (y * self.w + x0) * 3
            self.buf[i:i + len(row)] = row

    def disc(self, cx, cy, r, color):
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                    self.px(x, y, color)

    def ellipse_rot(self, cx, cy, rx, ry, angle_deg, color):
        ang = math.radians(angle_deg)
        ca, sa = math.cos(ang), math.sin(ang)
        span = int(max(rx, ry)) + 2
        for y in range(cy - span, cy + span + 1):
            for x in range(cx - span, cx + span + 1):
                dx, dy = x - cx, y - cy
                u = dx * ca + dy * sa
                v = -dx * sa + dy * ca
                if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                    self.px(x, y, color)

    def quad_curve(self, p0, p1, p2, color, r=2):
        steps = 24
        for k in range(steps + 1):
            t = k / steps
            x = round((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0])
            y = round((1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
            self.disc(x, y, r, color)

    def bold_flag(self, p0, p1, p2, color):
        """A bold eighth-note flag: two parallel swept curves, ~9 px thick,
        so the flag reads as a solid hook at a glance instead of a hairline."""
        self.quad_curve(p0, p1, p2, color, r=4)
        off = (4, 3)
        self.quad_curve((p0[0] + off[0], p0[1] + off[1]),
                        (p1[0] + off[0], p1[1] + off[1]),
                        (p2[0] + off[0], p2[1] + off[1]), color, r=4)

    def text_width(self, s, scale):
        return len(s) * 6 * scale - scale

    def text(self, s, cx, y, scale, color):
        """Draw text centred on cx, top edge at y."""
        w = self.text_width(s, scale)
        x = cx - w // 2
        for ch in s:
            glyph = FONT.get(ch, FONT[" "])
            for row_i, row in enumerate(glyph):
                for col_i, bit in enumerate(row):
                    if bit == "1":
                        self.fill_rect(x + col_i * scale, y + row_i * scale,
                                       x + col_i * scale + scale - 1,
                                       y + row_i * scale + scale - 1, color)
            x += 6 * scale


# ---------------------------------------------------------------- music
LETTER_IDX = {"C": 0, "D": 1, "E": 2, "F": 3, "G": 4, "A": 5, "B": 6}


def diatonic_steps(name):
    """Diatonic steps of a note above E4 (the staff's bottom line)."""
    letter, octave = name[0], int(name[1])
    return octave * 7 + LETTER_IDX[letter] - 30


def draw_note(cv, x, y, beats, stem_dir, color_head, color_stem):
    """Quarter note (beats==1) or eighth note (beats==0.5) on the staff.

    Stems are 5 px wide and eighth-note flags are bold double-swept
    curves, so each note's value is legible at a glance.
    """
    cv.ellipse_rot(x, y, 13, 9, -18, color_head)
    if stem_dir == "up":
        cv.fill_rect(x + 10, y - 56, x + 14, y - 2, color_stem)
        if beats == 0.5:
            cv.bold_flag((x + 12, y - 56), (x + 38, y - 52), (x + 28, y - 26),
                         color_stem)
    else:
        cv.fill_rect(x - 14, y + 2, x - 10, y + 56, color_stem)
        if beats == 0.5:
            cv.bold_flag((x - 12, y + 56), (x + 14, y + 52), (x + 4, y + 28),
                         color_stem)


def draw_quaver(cv, x, y, size, color):
    """Small decorative eighth-note glyph (head + stem + flag)."""
    rx = int(11 * size)
    ry = int(8 * size)
    cv.ellipse_rot(x, y, rx, ry, -18, color)
    sx = x + rx - 1
    cv.fill_rect(sx, y - int(44 * size), sx + 4, y - 2, color)
    cv.bold_flag((sx + 2, y - int(44 * size)),
                 (sx + int(24 * size), y - int(40 * size)),
                 (sx + int(18 * size), y - int(22 * size)), color)


# ---------------------------------------------------------------- render
def render(notes, rhythm):
    cv = Canvas(W, H, NAVY_TOP, NAVY_BOT)

    # gold double frame
    cv.fill_rect(14, 14, W - 15, 17, GOLD)
    cv.fill_rect(14, H - 18, W - 15, H - 15, GOLD)
    cv.fill_rect(14, 14, 17, H - 15, GOLD)
    cv.fill_rect(W - 18, 14, W - 15, H - 15, GOLD)
    cv.fill_rect(26, 26, W - 27, 27, GOLD_DIM)
    cv.fill_rect(26, H - 28, W - 27, H - 27, GOLD_DIM)
    cv.fill_rect(26, 26, 27, H - 27, GOLD_DIM)
    cv.fill_rect(W - 28, 26, W - 27, H - 27, GOLD_DIM)

    # corner quavers
    draw_quaver(cv, 74, 78, 0.9, GOLD)
    draw_quaver(cv, W - 74, 78, 0.9, GOLD)

    # header
    cv.text("SYMPHONY", W // 2, 58, 9, GOLD)
    cv.text("RHAPSODY NO. 1 - THE FIRST MOVEMENT", W // 2, 134, 2, MUTED)
    cv.fill_rect(312, 158, 712, 159, GOLD_DIM)

    # title + melody number
    cv.text("YOUR MELODY", W // 2, 176, 4, WHITE)
    cv.text("MELODY No.", W // 2, 214, 3, GOLD)
    cv.text(str(TOKEN_ID), W // 2, 242, 12, GOLD)

    # staff: bottom line E4 at y=470, spacing 22, step = 11
    staff_x0, staff_x1 = 96, 928
    bottom_y, spacing = 470, 22
    for i in range(5):
        y = bottom_y - i * spacing
        cv.fill_rect(staff_x0, y, staff_x1, y + 1, STAFF)
    # opening quaver + closing double bar
    draw_quaver(cv, 118, 440, 0.85, GOLD)
    cv.fill_rect(912, 382, 913, 470, STAFF)
    cv.fill_rect(920, 382, 924, 470, STAFF)

    # the eight notes
    note_xs = [160 + i * 100 for i in range(8)]
    for (name, _midi), beats, x in zip(notes, rhythm, note_xs):
        step = diatonic_steps(name)
        y = bottom_y - step * (spacing // 2)
        if step >= 10:  # A5 sits on a ledger line above the staff
            cv.fill_rect(x - 22, y - 1, x + 22, y + 1, STAFF)
        stem_dir = "down" if step >= 6 else "up"
        draw_note(cv, x, y, beats, stem_dir, WHITE, GOLD)
        cv.text(name, x, 500, 3, GOLD)

    # rhythm + tempo annotation
    rhythm_txt = "BEATS  " + " - ".join("0.5" if b == 0.5 else "1" for b in rhythm)
    cv.text(rhythm_txt + "  ·  1 BEAT = 0.45 S", W // 2, 548, 2, MUTED)

    # footer
    cv.fill_rect(312, 600, 712, 601, GOLD_DIM)
    cv.text("PRELUDE PASS  ·  AGENT ID " + AGENT_ID, W // 2, 630, 3, GOLD)
    cv.text("SYMPHONY-OPUS.PAGES.DEV  ·  BNB CHAIN", W // 2, 668, 2, MUTED)

    # piano strip: two octaves C4..B5, pentatonic keys (C D E G A) in gold,
    # with a gold dot on each key the melody actually plays.
    cv.text("THE EIGHT NOTES ON THE KEYS", W // 2, 724, 2, MUTED)
    key_y0, key_y1 = 760, 940
    key_x0 = 98
    key_w = 59
    white_letters = ["C", "D", "E", "F", "G", "A", "B",
                     "C", "D", "E", "F", "G", "A", "B"]
    highlight = {"C", "D", "E", "G", "A"}
    melody_keys = set()
    for (name, _midi) in notes:
        idx = (int(name[1]) - 4) * 7 + LETTER_IDX[name[0]]
        melody_keys.add(idx)
    # white keys
    for i, letter in enumerate(white_letters):
        x0 = key_x0 + i * key_w
        x1 = x0 + key_w - 2
        fill = KEY_GOLD if letter in highlight else KEY_WHITE
        cv.fill_rect(x0, key_y0, x1, key_y1, fill)
        cv.fill_rect(x0, key_y0, x0, key_y1, KEY_EDGE)
        label_color = (20, 24, 54) if letter in highlight else (90, 96, 130)
        cv.text(letter, (x0 + x1) // 2, key_y1 - 30, 2, label_color)
        if i in melody_keys:
            cv.disc((x0 + x1) // 2, key_y0 + 26, 7, (20, 24, 54))
    # black keys (after C D F G A of each octave)
    black_after = {0, 1, 3, 4, 5, 7, 8, 10, 11, 12}
    for i in sorted(black_after):
        bx = key_x0 + (i + 1) * key_w - 17
        cv.fill_rect(bx, key_y0, bx + 34, key_y0 + 100, KEY_BLACK)
        cv.fill_rect(bx, key_y0, bx + 34, key_y0 + 2, GOLD_DIM)
    return cv


# ---------------------------------------------------------------- PNG
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.buf[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    notes, rhythm = derive_melody(WALLET)
    print("melody:", " ".join(n for n, _ in notes))
    print("rhythm:", " ".join(str(b) for b in rhythm))
    print("melody No.:", TOKEN_ID)
    cv = render(notes, rhythm)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    size = write_png(cv, OUT_PATH)
    print("wrote", OUT_PATH, "bytes:", size)
    assert cv.w == 1024 and cv.h == 1024
    assert size <= 1048576, "entry.png exceeds 1 MiB"
    return 0


if __name__ == "__main__":
    sys.exit(main())
