#!/usr/bin/env python3
"""Draws boat.swf, a short Flash 6 film: a wee boat hopping over fence posts. Every byte is written here, no Flash needed.
    python3 make.py"""
import math, pathlib, zlib
W, H, FPS, N = 640, 360, 24, 240; T = 20  # twips in a pixel
class Bits:
    def __init__(s): s.b = ""
    def u(s, v, n): s.b += format(v & (1 << n) - 1, f"0{n}b") if n else ""; return s
    def done(s): s.b += "0" * (-len(s.b) % 8); return int(s.b or "0", 2).to_bytes(len(s.b) // 8, "big")
need = lambda *v: max([x.bit_length() if x >= 0 else (~x).bit_length() for x in v]) + 1
def rect(x0, x1, y0, y1): n = need(x0, x1, y0, y1); b = Bits().u(n, 5); [b.u(v, n) for v in (x0, x1, y0, y1)]; return b.done()
def tag(code, body): return ((code << 6 | len(body)).to_bytes(2, "little") if len(body) < 63 else (code << 6 | 63).to_bytes(2, "little") + len(body).to_bytes(4, "little")) + body
def shape(i, parts):
    """parts: [(colour, [(x, y), ...]), ...] in pixels, drawn in order."""
    pts = [[(round(x * T), round(y * T)) for x, y in p] for _, p in parts]; al = [q for p in pts for q in p]; xs, ys = zip(*al)
    fb = need(len(parts)); b = Bits().u(fb, 4).u(0, 4)
    for k, p in enumerate(pts, 1):
        n = need(*p[0]); b.u(0, 1).u(0b00101, 5).u(n, 5).u(p[0][0], n).u(p[0][1], n).u(k, fb)
        for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1]):
            dx, dy = x1 - x0, y1 - y0
            if dx or dy: m = max(need(dx, dy), 2); b.u(3, 2).u(m - 2, 4).u(1, 1).u(dx, m).u(dy, m)
    b.u(0, 6); fills = bytes([len(parts)]) + b"".join(b"\0" + bytes.fromhex(c) for c, _ in parts) + b"\0"
    return tag(2, i.to_bytes(2, "little") + rect(min(xs), max(xs), min(ys), max(ys)) + fills + b.done())
def place(depth, x, y, rot=0., char=None):
    b = Bits().u(0, 1); r = round(math.sin(rot) * 65536); c = round(math.cos(rot) * 65536)
    if rot: n = need(c); b = Bits().u(1, 1).u(n, 5).u(c, n).u(c, n); n = need(r, -r); b.u(1, 1).u(n, 5).u(r, n).u(-r, n)
    else: b.u(0, 1)
    X, Y = round(x * T), round(y * T); n = need(X, Y); b.u(n, 5).u(X, n).u(Y, n)
    return tag(26, bytes([4 | (2 if char else 1)]) + depth.to_bytes(2, "little") + (char.to_bytes(2, "little") if char else b"") + b.done())
circle = lambda r, x=0, y=0, n=40: [(x + r * math.cos(6.2832 * i / n), y + r * math.sin(6.2832 * i / n)) for i in range(n)]
WAVE = 160; swell = lambda x, a: a * math.sin(x / WAVE * 6.2832)
sea = lambda c, a, h: (c, [(x, swell(x, a)) for x in range(-WAVE, W + 2 * WAVE, 8)] + [(W + 2 * WAVE, h), (-WAVE, h)])
out = tag(9, bytes.fromhex("8fd0f5"))
out += shape(1, [("ffe98a", circle(46)), ("ffd84d", circle(36))]) + shape(2, [("ffffff", circle(26, -30, 4)), ("ffffff", circle(34, 6, -6)), ("ffffff", circle(24, 40, 5)), ("ffffff", [(-50, 4), (60, 4), (56, 28), (-46, 28)])])
out += shape(3, [("5f8f6a", [(0, 90), (90, 20), (170, 62), (270, 0), (380, 70), (460, 30), (560, 84), (680, 24), (700, 120), (0, 120)])]) + shape(4, [sea("3f8fd6", 9, 160)]) + shape(5, [sea("1f6fbd", 11, 140), ("2f82cf", [(x, swell(x, 11)) for x in range(-WAVE, W + 2 * WAVE, 8)] + [(x, swell(x, 11) + 7) for x in range(W + 2 * WAVE - 8, -WAVE - 8, -8)])])
out += shape(6, [("5a3d26", [(-13, -34), (13, -34), (13, 60), (-13, 60)]), ("7b5637", [(-13, -34), (4, -34), (4, 60), (-13, 60)])]) + shape(7, [("8a4b22", [(-3, -92), (3, -92), (3, 0), (-3, 0)]), ("ffffff", [(7, -88), (52, -16), (7, -10)]), ("f3d9df", [(-7, -74), (-38, -14), (-7, -10)]), ("e0483e", [(-58, -4), (62, -4), (40, 26), (-40, 26)]), ("ffd84d", [(-55, 3), (57, 3), (53, 9), (-51, 9)])])
POSTS, SP = 4, 210; f = 0; first = True
for f in range(N):
    t = f / FPS; s = b""; go = lambda d, x, y, ch, r=0.: place(d, x, y, r, ch if first else None); v = SP * POSTS * 2 / (N / FPS)  # both loops meet at the end
    s += go(1, 540, 70, 1); s += go(2, (120 - t * 12) % 760 - 60 if False else 150 - 60 * math.sin(6.2832 * f / N), 70, 2); s += go(3, -30, 168, 3)
    s += go(4, -((t * 64) % WAVE), 246, 4)
    front = (t * 128) % WAVE; y = lambda x: 268 + swell(x + front, 11)
    for k in range(POSTS): x = (k * SP - t * v) % (SP * POSTS) - 70; s += go(10 + k, x, 268, 6)
    gap = min(((k * SP - t * v) % (SP * POSTS) - 70 - 190 for k in range(POSTS)), key=abs); u = max(0, 1 - (gap / 92) ** 2)
    slope = math.atan(11 * 6.2832 / WAVE * math.cos((190 + front) / WAVE * 6.2832)) * .7
    s += go(20, 190, y(190) - 16 - 84 * u, 7, (slope if u == 0 else -.0035 * -gap * .9) or .0001); s += go(30, -front, 268, 5)
    out += s + tag(1, b""); first = False
body = rect(0, W * T, 0, H * T) + (FPS << 8).to_bytes(2, "little") + N.to_bytes(2, "little") + out + tag(0, b"")
pathlib.Path(__file__).with_name("boat.swf").write_bytes(b"CWS\6" + (8 + len(body)).to_bytes(4, "little") + zlib.compress(body, 9)); print("boat.swf", len(body), "bytes unpacked")
