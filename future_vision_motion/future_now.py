#!/usr/bin/env python3
"""FUTURE//NOW — cinematic countdown & focus dashboard (pygame).

Keys:  SPACE focus / pause   1 2 3 duration   N quote   S settings   F11 fullscreen
"""

import array
import json
import math
import random
import sys
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

import pygame
import pygame.freetype

pygame.init()
pygame.freetype.init()

# ───────────────────────── constants ─────────────────────────
REF_W, REF_H = 1280, 800          # layout is designed here and scaled to fit

INK    = (238, 243, 253)
MUTED  = (136, 150, 176)
DIM    = (78, 90, 112)
RED    = (255, 82, 112)
GREEN  = (52, 240, 168)
CYAN   = (96, 226, 255)
GOLD   = (255, 211, 110)
VIOLET = (160, 132, 255)

DATA_DIR  = Path.home() / ".local/share/future-now"
DATA_FILE = DATA_DIR / "settings.json"

QUOTES = [
    ("Aaj ka discipline, kal ki aazadi.",          "ONE DAY AT A TIME"),
    ("Motivation fades. Systems stay.",            "SHOW UP AGAIN"),
    ("Aaj ka ek PYQ, kal ka aatmavishwas.",        "PRACTICE OVER EXCUSES"),
    ("Thoda sahi, lekin roz.",                     "CONSISTENCY WINS"),
    ("GATE first. UPSC next. Keep moving.",        "THE MISSION"),
    ("Nobody is coming to save you.",              "SAVE YOURSELF"),
    ("Do it tired. Do it bored.",                  "NO ZERO DAYS"),
    ("Jis din man na kare, usi din shuru.",        "DO IT ANYWAY"),
    ("Tumhein perfect nahi, lagataar banna hai.",  "NO ZERO DAYS"),
    ("Ek aur sawaal. Bas ek aur.",                 "ONE MORE QUESTION"),
    ("The version of you that passed is watching.", "THE LONG GAME"),
]

# ───────────────────────── small helpers ─────────────────────────
def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v

def lerp(a, b, t):
    return a + (b - a) * t

def mix(c1, c2, t):
    t = clamp(t)
    return (int(lerp(c1[0], c2[0], t)), int(lerp(c1[1], c2[1], t)), int(lerp(c1[2], c2[2], t)))

def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3

def ease_io(t):
    t = clamp(t)
    return 3 * t * t - 2 * t * t * t

def fmt_min(m):
    h, mm = divmod(int(m), 60)
    return f"{h}h {mm:02d}m" if h else f"{mm}m"


# ───────────────────────── view / scaling ─────────────────────────
ALPHA = 1.0     # global alpha used by every draw helper (for fades)
OFF_Y = 0       # global y offset in pixels (for slide-in)

class View:
    w = h = 0
    s = 1.0
    ox = oy = 0.0
    def resize(self, w, h):
        self.w, self.h = w, h
        self.s = max(0.3, min(w / REF_W, h / REF_H))
        self.ox = (w - REF_W * self.s) / 2
        self.oy = (h - REF_H * self.s) / 2
    def x(self, v): return int(self.ox + v * self.s)
    def y(self, v): return int(self.oy + v * self.s + OFF_Y)
    def u(self, v): return max(1, int(round(v * self.s)))
    def to_ref(self, pos): return ((pos[0] - self.ox) / self.s, (pos[1] - self.oy) / self.s)

V = View()

@contextmanager
def group(alpha=1.0, slide=0):
    """Fade + slide an element group in."""
    global ALPHA, OFF_Y
    pa, po = ALPHA, OFF_Y
    ALPHA = pa * alpha
    OFF_Y = po + int((1 - alpha) * slide * V.s)
    try:
        yield
    finally:
        ALPHA, OFF_Y = pa, po

@contextmanager
def fade(alpha):
    global ALPHA
    pa = ALPHA
    ALPHA = pa * alpha
    try:
        yield
    finally:
        ALPHA = pa


# ───────────────────────── caches / fonts ─────────────────────────
_cache = {}
def cached(key, fn):
    v = _cache.get(key)
    if v is None:
        if len(_cache) > 2500:
            _cache.clear()
        v = _cache[key] = fn()
    return v

# Pick the best available UI font (exact-name match; match_font() fuzzy-falls back).
_AVAILABLE = set(pygame.font.get_fonts())
_PREFERRED = ["inter", "sfprodisplay", "poppins", "montserrat", "segoeui", "helveticaneue",
              "ubuntu", "notosans", "opensans", "roboto", "carlito", "liberationsans",
              "dejavusans", "freesans"]
def _pick(bold):
    for n in _PREFERRED:
        if n in _AVAILABLE:
            return pygame.font.match_font(n, bold=bold)
    return None
FONT_PATH = {False: _pick(False), True: _pick(True)}

_fonts = {}
def font(px, bold=False):
    key = (px, bold)
    f = _fonts.get(key)
    if f is None:
        p = FONT_PATH[bold]
        f = pygame.freetype.Font(p, px) if p else pygame.freetype.Font(None, px)
        if bold and FONT_PATH[True] == FONT_PATH[False]:
            f.strong = True
        f.kerning = True
        _fonts[key] = f
    return f

def text_surf(txt, px, color, bold=False, track=0.0):
    """Cached text surface with optional letter-spacing (tracking)."""
    def make():
        f = font(px, bold)
        if not track:
            return f.render(txt, color)[0]
        asc = int(f.get_sized_ascender())
        desc = int(-f.get_sized_descender())
        advs = []
        for ch in txt:
            m = f.get_metrics(ch)
            advs.append(m[0][4] if m and m[0] else px * 0.5)
        w = int(sum(advs) + track * (len(txt) - 1)) + 4
        surf = pygame.Surface((w, asc + desc + 2), pygame.SRCALPHA)
        x = 0.0
        for ch, a in zip(txt, advs):
            if ch != " ":
                g, r = f.render(ch, color)
                surf.blit(g, (int(x) + r.x, asc - r.y))
            x += a + track
        return surf
    return cached(("t", txt, px, color, bold, int(track * 10)), make)

def glyph(ch, px, color, bold):
    return cached(("g", ch, px, color, bold), lambda: font(px, bold).render(ch, color))


# ───────────────────────── drawing primitives ─────────────────────────
def smooth_up(surf, size):
    """Upscale in 2x steps so the result is genuinely smooth, never blocky."""
    tw, th = size
    while surf.get_width() * 2 < tw or surf.get_height() * 2 < th:
        surf = pygame.transform.smoothscale(surf, (min(tw, surf.get_width() * 2), min(th, surf.get_height() * 2)))
    return pygame.transform.smoothscale(surf, size)

def blit_a(dst, img, pos, a=1.0):
    a = int(255 * clamp(a * ALPHA))
    if a <= 0:
        return
    if a < 255:
        img.set_alpha(a)
        dst.blit(img, pos)
        img.set_alpha(255)
    else:
        dst.blit(img, pos)

def T(dst, txt, x, y, size, color, bold=False, anchor="topleft", alpha=1.0, track=0):
    """Draw text at reference coordinates. Returns reference width."""
    px = V.u(size)
    s = text_surf(txt, px, color, bold, track * V.s)
    r = s.get_rect()
    setattr(r, anchor, (V.x(x), V.y(y)))
    blit_a(dst, s, r, alpha)
    return s.get_width() / V.s

def text_w(txt, size, bold=False, track=0):
    return text_surf(txt, V.u(size), INK, bold, track * V.s).get_width() / V.s

def _make_rr(w, h, r, fill, border, bw, ss=3):
    base = (fill or border or (0, 0, 0, 0))[:3]
    big = pygame.Surface((w * ss, h * ss), pygame.SRCALPHA)
    big.fill((*base, 0))
    rect = big.get_rect()
    if fill:
        pygame.draw.rect(big, fill, rect, border_radius=r * ss)
    if border:
        pygame.draw.rect(big, border, rect, width=max(1, bw * ss), border_radius=r * ss)
    return pygame.transform.smoothscale(big, (w, h))

def RR(dst, x, y, w, h, r, fill=None, border=None, bw=1, alpha=1.0):
    """Anti-aliased rounded rectangle (supersampled + cached)."""
    sw, sh, sr = V.u(w), V.u(h), V.u(r)
    img = cached(("rr", sw, sh, sr, fill, border, bw), lambda: _make_rr(sw, sh, sr, fill, border, bw))
    blit_a(dst, img, (V.x(x), V.y(y)), alpha)

def dot(dst, cx, cy, r, color, alpha=1.0):
    d = V.u(r * 2)
    img = cached(("dot", d, color), lambda: _make_rr(d, d, d // 2, (*color, 255), None, 1))
    blit_a(dst, img, (V.x(cx) - d // 2, V.y(cy) - d // 2), alpha)

def ring_dot(dst, cx, cy, r, color, bw=2, alpha=1.0):
    d = V.u(r * 2)
    img = cached(("rdot", d, color, bw), lambda: _make_rr(d, d, d // 2, None, (*color, 255), bw))
    blit_a(dst, img, (V.x(cx) - d // 2, V.y(cy) - d // 2), alpha)

def hline(dst, x1, x2, y, color, alpha=1.0):
    w = V.u(x2 - x1)
    img = cached(("hl", w, color), lambda: _fade_line(w, color))
    blit_a(dst, img, (V.x(x1), V.y(y)), alpha)

def _fade_line(w, color):
    s = pygame.Surface((w, 1), pygame.SRCALPHA)
    for i in range(w):
        t = i / max(1, w - 1)
        s.set_at((i, 0), (*color, int(255 * math.sin(t * math.pi) ** 0.8)))
    return s

def glow_sprite(r, color, k):
    def make():
        n = 64
        s = pygame.Surface((n, n), 0, 32)
        c = n // 2
        for i in range(c, 0, -1):
            f = ((1 - i / c) ** 2.2) * k
            pygame.draw.circle(s, (min(255, int(color[0] * f)), min(255, int(color[1] * f)),
                                   min(255, int(color[2] * f))), (c, c), i)
        return smooth_up(s, (2 * r, 2 * r))
    return cached(("glow", r, color, int(round(k * 20))), make)

def glow(dst, cx, cy, r_ref, color, k):
    """Additive radial glow — the thing that makes it look lit rather than flat."""
    k = round(clamp(k * ALPHA, 0, 2) * 20) / 20
    if k < 0.05:
        return
    r = V.u(r_ref)
    dst.blit(glow_sprite(r, color, k), (V.x(cx) - r, V.y(cy) - r), special_flags=pygame.BLEND_RGB_ADD)

def blit_c(dst, img, cx, cy, alpha=1.0):
    blit_a(dst, img, (V.x(cx) - img.get_width() // 2, V.y(cy) - img.get_height() // 2), alpha)


# ───────────────────────── rings ─────────────────────────
def ring_base(R, th):
    def make():
        ss = 2
        pad = th + 22
        size = (R + pad) * 2
        c = size * ss // 2
        big = pygame.Surface((size * ss, size * ss), pygame.SRCALPHA)
        big.fill((60, 90, 130, 0))
        pygame.draw.circle(big, (26, 38, 60, 255), (c, c), (R + th // 2) * ss, width=th * ss)
        for i in range(72):
            a = math.tau * i / 72
            major = i % 6 == 0
            r0 = R + th // 2 + 8
            r1 = r0 + (9 if major else 4)
            col = (120, 150, 190, 150) if major else (90, 110, 145, 80)
            pygame.draw.line(big, col,
                             (c + math.cos(a) * r0 * ss, c + math.sin(a) * r0 * ss),
                             (c + math.cos(a) * r1 * ss, c + math.sin(a) * r1 * ss),
                             width=(2 if major else 1) * ss)
        return pygame.transform.smoothscale(big, (size, size))
    return cached(("ringbase", R, th), make)

def ring_thin(R):
    def make():
        ss = 2
        size = (R + 6) * 2
        c = size * ss // 2
        big = pygame.Surface((size * ss, size * ss), pygame.SRCALPHA)
        big.fill((120, 150, 200, 0))
        pygame.draw.circle(big, (120, 150, 200, 46), (c, c), R * ss, width=ss)
        return pygame.transform.smoothscale(big, (size, size))
    return cached(("ringthin", R), make)

def arc_surf(R, th, q, c0, c1):
    """Anti-aliased gradient arc with round caps, from 12 o'clock clockwise.
    q is quantised to 1/720 so the cache stays small."""
    def make():
        ss = 2
        pad = th + 22
        size = (R + pad) * 2
        c = size * ss // 2
        big = pygame.Surface((size * ss, size * ss), pygame.SRCALPHA)
        big.fill((*c0, 0))
        frac = q / 720
        n = max(2, int(frac * 360))
        ro, ri = (R + th / 2) * ss, (R - th / 2) * ss
        a0 = -math.pi / 2
        for i in range(n):
            t0, t1 = i / n, (i + 1) / n
            a, b = a0 + frac * math.tau * t0, a0 + frac * math.tau * (t1 + 0.004)
            col = mix(c0, c1, (t0 + t1) / 2)
            pygame.draw.polygon(big, (*col, 255), [
                (c + math.cos(a) * ro, c + math.sin(a) * ro), (c + math.cos(b) * ro, c + math.sin(b) * ro),
                (c + math.cos(b) * ri, c + math.sin(b) * ri), (c + math.cos(a) * ri, c + math.sin(a) * ri)])
        for t, col in ((0.0, c0), (1.0, c1)):
            a = a0 + frac * math.tau * t
            pygame.draw.circle(big, (*col, 255),
                               (c + math.cos(a) * R * ss, c + math.sin(a) * R * ss), th * ss // 2)
        return pygame.transform.smoothscale(big, (size, size))
    return cached(("arc", R, th, q, c0, c1), make)


# ───────────────────────── tabular, rolling digits ─────────────────────────
class Roll:
    """Tracks a changing string so changed characters can slide."""
    def __init__(self):
        self.cur = self.prev = ""
        self.t0 = -9.0
    def feed(self, txt, now):
        if txt != self.cur:
            self.prev, self.cur, self.t0 = self.cur, txt, now
    def p(self, now):
        return clamp((now - self.t0) / 0.38)

def draw_digits(dst, txt, cx, cy, size, color, bold=True, roll=None, now=0.0):
    px = V.u(size)
    f = font(px, bold)
    cell = max(f.get_metrics(str(d))[0][4] for d in range(10))
    colw = f.get_metrics(":")[0][4]
    widths = [cell if ch.isdigit() else colw for ch in txt]
    x = V.x(cx) - sum(widths) / 2
    r0 = glyph("0", px, color, bold)[1]
    base = V.y(cy) + r0.y // 2
    anim = roll is not None and len(roll.prev) == len(txt) and roll.p(now) < 1
    p = ease_out(roll.p(now)) if anim else 1
    dy = px * 0.32
    for i, ch in enumerate(txt):
        w = widths[i]
        if anim and roll.prev[i] != ch:
            og, orc = glyph(roll.prev[i], px, color, bold)
            blit_a(dst, og, (int(x + (w - og.get_width()) / 2 + orc.x), int(base - orc.y - p * dy)), 1 - p)
            ng, nrc = glyph(ch, px, color, bold)
            blit_a(dst, ng, (int(x + (w - ng.get_width()) / 2 + nrc.x), int(base - nrc.y + (1 - p) * dy)), p)
        else:
            g, rc = glyph(ch, px, color, bold)
            blit_a(dst, g, (int(x + (w - g.get_width()) / 2 + rc.x), int(base - rc.y)))
        x += w


# ───────────────────────── persistence ─────────────────────────
def default_state():
    return {"label": "GATE 2027", "target": "2027-02-06", "start": date.today().isoformat(),
            "goal_h": 8.0, "dur": 25, "quote": 0, "log": {}, "legacy_min": 0}

def load_state():
    st = default_state()
    try:
        raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except Exception:
        return st
    st.update({k: v for k, v in raw.items() if k in st})
    if "log" not in raw:                       # migrate the old format
        streak, last = int(raw.get("streak", 0) or 0), raw.get("last_day", "")
        st["log"] = {}
        try:
            d0 = datetime.strptime(last, "%Y-%m-%d").date()
            for i in range(streak):
                st["log"][(d0 - timedelta(days=i)).isoformat()] = 1
        except ValueError:
            streak = 0
        st["legacy_min"] = max(0, int(raw.get("total_min", 0)) - streak)
    return st

def save_state(st):
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        DATA_FILE.write_text(json.dumps(st, indent=2), encoding="utf-8")
    except Exception:
        pass


# ───────────────────────── sound ─────────────────────────
def make_chime():
    sr, dur = 22050, 1.6
    n = int(sr * dur)
    buf = array.array("h")
    for i in range(n):
        t = i / sr
        v = (math.sin(math.tau * 660 * t) + 0.5 * math.sin(math.tau * 990 * t)
             + 0.25 * math.sin(math.tau * 1320 * t)) * math.exp(-3.2 * t)
        buf.append(int(9000 * v * min(1, i / 200)))
    return buf


# ───────────────────────── the app ─────────────────────────
class App:
    def __init__(self):
        info = pygame.display.Info()
        iw = info.current_w if info.current_w > 0 else REF_W + 80
        ih = info.current_h if info.current_h > 0 else REF_H + 120
        self.screen = pygame.display.set_mode((min(REF_W, iw - 60), min(REF_H, ih - 100)),
                                              pygame.RESIZABLE)
        pygame.display.set_caption("FUTURE//NOW")
        self.clock = pygame.time.Clock()
        self.running = True
        self.t = 0.0

        self.state = load_state()
        self.q_idx = int(self.state.get("quote", 0)) % len(QUOTES)
        self.q_trans = None
        self.q_timer = 0.0

        self.focus = None
        self.focus_ghost = None
        self.focus_amt = 0.0
        self.confetti = []

        self.settings_open = False
        self.settings_amt = 0.0
        self.form = {}
        self.form_idx = 0
        self.form_err = set()

        self.hits = {}
        self.hov = {}
        self.prs = {}
        self.hot = None
        self._hand = False
        self.seg_x = {15: 0, 25: 1, 50: 2}.get(self.state["dur"], 1)
        self.toast = None
        self.roll_main = Roll()
        self.roll_focus = Roll()
        self.today_smooth = 0.0

        self.stars = [{"x": random.random(), "y": random.random(), "z": random.uniform(0.15, 1.0),
                       "ph": random.uniform(0, math.tau)} for _ in range(170)]
        self.dust = [{"x": random.random(), "y": random.random(),
                      "vy": random.uniform(0.004, 0.013), "r": random.uniform(7, 15),
                      "ph": random.uniform(0, math.tau),
                      "col": random.choice([CYAN, GREEN, VIOLET, GOLD])} for _ in range(22)]
        self.meteor = None
        self.next_meteor = 4.0

        try:
            pygame.mixer.init(22050, -16, 1)
            self.chime = pygame.mixer.Sound(buffer=make_chime())
        except Exception:
            self.chime = None

        self._size = (0, 0)
        self.rebuild()

    # ── resize-dependent caches ──
    def rebuild(self):
        w, h = self.screen.get_size()
        self._size = (w, h)
        V.resize(w, h)
        _cache.clear()

        # base: vertical gradient + vignette, built once
        strip = pygame.Surface((1, h))
        for y in range(h):
            strip.set_at((0, y), mix((6, 8, 17), (9, 13, 26), y / max(1, h - 1)))
        self.bg = pygame.transform.scale(strip, (w, h))
        vw, vh = 128, 80
        vig = pygame.Surface((vw, vh), pygame.SRCALPHA)
        for yy in range(vh):
            for xx in range(vw):
                d = math.hypot((xx / (vw - 1) - 0.5) * 2 * 0.85, (yy / (vh - 1) - 0.5) * 2)
                vig.set_at((xx, yy), (0, 0, 0, int(clamp((d - 0.5) / 0.9) ** 1.5 * 185)))
        self.bg.blit(smooth_up(vig, (w, h)), (0, 0))

        m = max(w, h)
        self.blobs = [  # colour, cx, cy, drift x/y, speed, radius, strength
            (VIOLET, 0.22, 0.30, 0.06, 0.05, 0.16, 0.31, 0.34),
            (CYAN,   0.80, 0.24, 0.05, 0.06, 0.20, 0.28, 0.24),
            (GREEN,  0.52, 1.00, 0.08, 0.03, 0.14, 0.30, 0.17),
            (RED,    0.10, 0.92, 0.04, 0.04, 0.18, 0.20, 0.12),
        ]
        self.blob_sprites = [glow_sprite(int(b[6] * m), b[0], b[7]) for b in self.blobs]
        # fixed dither layer: breaks up 8-bit banding in the dark gradients
        tile = pygame.Surface((128, 128))
        for ty in range(128):
            for tx in range(128):
                v = random.choice((0, 0, 1, 1, 2, 3))
                tile.set_at((tx, ty), (v, v, v))
        self.noise = pygame.Surface((w, h))
        for ny in range(0, h, 128):
            for nx in range(0, w, 128):
                self.noise.blit(tile, (nx, ny))
        self.dim = pygame.Surface((w, h))
        self.dim.fill((2, 4, 9))
        self.star_sprites = []
        for r in (1, 2, 3):
            s = pygame.Surface((r * 4 + 2, r * 4 + 2), pygame.SRCALPHA)
            c = r * 2 + 1
            for i in range(r * 2, 0, -1):
                pygame.draw.circle(s, (205, 226, 255, int(255 * (1 - i / (r * 2 + 1)) ** 1.5)), (c, c), i)
            self.star_sprites.append(s)

    # ── data ──
    def mins_on(self, d):
        return int(self.state["log"].get(d.isoformat(), 0))

    def streak(self):
        d = date.today()
        if self.mins_on(d) < 1:
            d -= timedelta(days=1)
        n = 0
        while self.mins_on(d) >= 1:
            n += 1
            d -= timedelta(days=1)
        return n

    def total_min(self):
        return int(self.state["legacy_min"]) + sum(int(v) for v in self.state["log"].values())

    def goal_min(self):
        return max(30, int(float(self.state["goal_h"]) * 60))

    def log_minutes(self, m):
        if m <= 0:
            return
        k = date.today().isoformat()
        self.state["log"][k] = int(self.state["log"].get(k, 0)) + m
        save_state(self.state)

    def say(self, text, color=CYAN):
        self.toast = {"text": text, "color": color, "t0": self.t}

    # ── focus ──
    def start_focus(self):
        total = int(self.state["dur"]) * 60
        self.focus = {"total": total, "elapsed": 0.0, "running": True, "done": False, "logged": 0}
        self.focus_ghost = None
        self.confetti = []

    def end_focus(self):
        f = self.focus
        if not f:
            return
        if not f["done"]:
            m = int(f["elapsed"] // 60)
            if m >= 1:
                self.log_minutes(m)
                self.say(f"Logged {m} min", GREEN)
        self.focus_ghost, self.focus = f, None

    def finish_focus(self):
        f = self.focus
        f.update(done=True, running=False, elapsed=f["total"])
        m = f["total"] // 60
        self.log_minutes(m)
        f["logged"] = m
        if self.chime:
            self.chime.play()
        for _ in range(170):
            a = random.uniform(0, math.tau)
            sp = random.uniform(160, 620)
            self.confetti.append({"x": 640, "y": 400, "vx": math.cos(a) * sp, "vy": math.sin(a) * sp - 120,
                                  "life": 1.0, "col": random.choice([GREEN, CYAN, GOLD, VIOLET, INK])})

    def set_dur(self, d):
        self.state["dur"] = d
        save_state(self.state)

    # ── quotes ──
    def new_quote(self):
        if self.q_trans is None:
            self.q_trans = {"t": 0.0, "to": (self.q_idx + random.randint(1, len(QUOTES) - 1)) % len(QUOTES)}
        self.q_timer = 0.0

    # ── settings form ──
    FIELDS = [("label", "LABEL", 18), ("target", "TARGET DATE  ·  YYYY-MM-DD", 10),
              ("start", "START DATE  ·  YYYY-MM-DD", 10), ("goal_h", "DAILY GOAL  ·  HOURS", 5)]

    def open_settings(self):
        self.settings_open = True
        self.form = {k: str(self.state[k]) for k, _, _ in self.FIELDS}
        self.form_idx, self.form_err = 0, set()
        pygame.key.set_repeat(350, 35)

    def close_settings(self):
        self.settings_open = False
        pygame.key.set_repeat()

    def apply_settings(self):
        f, bad = self.form, set()
        for k in ("target", "start"):
            try:
                datetime.strptime(f[k], "%Y-%m-%d")
            except ValueError:
                bad.add(k)
        try:
            if not 0.5 <= float(f["goal_h"]) <= 16:
                bad.add("goal_h")
        except ValueError:
            bad.add("goal_h")
        if not bad and f["start"] >= f["target"]:
            bad |= {"start", "target"}
        self.form_err = bad
        if bad:
            self.say("Check the highlighted fields", RED)
            return
        self.state.update(label=f["label"].strip().upper() or "TARGET", target=f["target"],
                          start=f["start"], goal_h=float(f["goal_h"]))
        save_state(self.state)
        self.close_settings()
        self.say("Saved", GREEN)

    # ── input ──
    def handle_key(self, e):
        if self.settings_open:
            key = self.FIELDS[self.form_idx][0]
            if e.key == pygame.K_ESCAPE:
                self.close_settings()
            elif e.key == pygame.K_RETURN:
                self.apply_settings()
            elif e.key in (pygame.K_TAB, pygame.K_DOWN):
                self.form_idx = (self.form_idx + (-1 if e.mod & pygame.KMOD_SHIFT else 1)) % len(self.FIELDS)
            elif e.key == pygame.K_UP:
                self.form_idx = (self.form_idx - 1) % len(self.FIELDS)
            elif e.key == pygame.K_BACKSPACE:
                self.form[key] = self.form[key][:-1]
            elif e.unicode and e.unicode.isprintable():
                ch, mx = e.unicode, self.FIELDS[self.form_idx][2]
                ok = (ch in "0123456789-" if key in ("target", "start")
                      else ch in "0123456789." if key == "goal_h" else True)
                if ok and len(self.form[key]) < mx:
                    self.form[key] += ch
                    self.form_err.discard(key)
            return

        if self.focus:
            f = self.focus
            if e.key == pygame.K_ESCAPE:
                self.end_focus()
            elif e.key in (pygame.K_SPACE, pygame.K_p) and not f["done"]:
                f["running"] = not f["running"]
            elif e.key == pygame.K_RETURN and f["done"]:
                self.end_focus()
            return

        if e.key == pygame.K_ESCAPE:
            self.running = False
        elif e.key == pygame.K_F11:
            pygame.display.toggle_fullscreen()
        elif e.key in (pygame.K_SPACE, pygame.K_RETURN):
            self.start_focus()
        elif e.key == pygame.K_n:
            self.new_quote()
        elif e.key == pygame.K_s:
            self.open_settings()
        elif e.key in (pygame.K_1, pygame.K_2, pygame.K_3):
            self.set_dur((15, 25, 50)[e.key - pygame.K_1])

    def handle_click(self, pos):
        rx, ry = V.to_ref(pos)
        for name, (x, y, w, h) in self.hits.items():
            if x <= rx <= x + w and y <= ry <= y + h:
                self.prs[name] = 1.0
                self.on_hit(name)
                return

    def on_hit(self, name):
        if name == "focus":
            self.start_focus()
        elif name == "quote":
            self.new_quote()
        elif name == "settings":
            self.open_settings()
        elif name.startswith("dur"):
            self.set_dur(int(name[3:]))
        elif name == "pause" and self.focus:
            self.focus["running"] = not self.focus["running"]
        elif name == "end":
            self.end_focus()
        elif name.startswith("field"):
            self.form_idx = int(name[5:])
        elif name == "save":
            self.apply_settings()
        elif name == "cancel":
            self.close_settings()

    # ── update ──
    def update(self, dt):
        self.t += dt
        k = min(1.0, dt * 7)
        self.focus_amt += ((1.0 if self.focus else 0.0) - self.focus_amt) * k
        self.settings_amt += ((1.0 if self.settings_open else 0.0) - self.settings_amt) * k
        if self.focus_amt < 0.01 and not self.focus:
            self.focus_ghost, self.focus_amt = None, 0.0

        # hover / press easing
        mouse = V.to_ref(pygame.mouse.get_pos())
        self.hot = None
        for name, (x, y, w, h) in self.hits.items():
            if x <= mouse[0] <= x + w and y <= mouse[1] <= y + h:
                self.hot = name
        for name in set(self.hits) | set(self.hov):
            self.hov[name] = lerp(self.hov.get(name, 0.0), 1.0 if name == self.hot else 0.0, min(1, dt * 14))
        for name in list(self.prs):
            self.prs[name] = max(0.0, self.prs[name] - dt * 5)
        want_hand = self.hot is not None
        if want_hand != self._hand:
            self._hand = want_hand
            try:
                pygame.mouse.set_cursor(pygame.SYSTEM_CURSOR_HAND if want_hand else pygame.SYSTEM_CURSOR_ARROW)
            except pygame.error:
                pass

        target_seg = {15: 0, 25: 1, 50: 2}.get(self.state["dur"], 1)
        self.seg_x = lerp(self.seg_x, target_seg, min(1, dt * 14))

        goal = self.goal_min()
        self.today_smooth = lerp(self.today_smooth, clamp(self.mins_on(date.today()) / goal), min(1, dt * 4))

        # focus timer
        f = self.focus
        if f and f["running"]:
            f["elapsed"] += dt
            if f["elapsed"] >= f["total"]:
                self.finish_focus()

        # confetti
        for p in self.confetti:
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["vy"] += 900 * dt
            p["vx"] *= 1 - 0.8 * dt
            p["life"] -= dt / 2.4
        self.confetti = [p for p in self.confetti if p["life"] > 0]

        # quotes
        if self.q_trans:
            self.q_trans["t"] += dt / 1.1
            if self.q_trans["t"] >= 1:
                self.q_idx = self.q_trans["to"]
                self.q_trans = None
                self.state["quote"] = self.q_idx
                save_state(self.state)
        elif not self.focus:
            self.q_timer += dt
            if self.q_timer > 24:
                self.new_quote()

    # ── background ──
    def draw_background(self, dt):
        scr = self.screen
        w, h = scr.get_size()
        scr.blit(self.bg, (0, 0))
        m = max(w, h)

        for (col, cx, cy, ax, ay, sp, rad, k), spr in zip(self.blobs, self.blob_sprites):
            x = w * (cx + ax * math.sin(self.t * sp * 2.0 + cx * 9))
            y = h * (cy + ay * math.cos(self.t * sp * 2.6 + cy * 7))
            scr.blit(spr, (int(x - spr.get_width() / 2), int(y - spr.get_height() / 2)),
                     special_flags=pygame.BLEND_RGB_ADD)

        for s in self.stars:
            s["x"] = (s["x"] - 0.0006 * s["z"] * dt) % 1.0
            tw = 0.5 + 0.5 * math.sin(self.t * (0.8 + s["z"] * 1.6) + s["ph"])
            a = int(clamp(0.12 + 0.88 * tw * s["z"]) * 255)
            spr = self.star_sprites[0 if s["z"] < 0.45 else 1 if s["z"] < 0.85 else 2]
            spr.set_alpha(a)
            scr.blit(spr, (int(s["x"] * w) - spr.get_width() // 2, int(s["y"] * h) - spr.get_height() // 2))

        for d in self.dust:
            d["y"] -= d["vy"] * dt
            if d["y"] < -0.05:
                d["y"], d["x"] = 1.05, random.random()
            x = (d["x"] + 0.015 * math.sin(self.t * 0.4 + d["ph"])) * w
            k = 0.16 + 0.12 * math.sin(self.t * 0.9 + d["ph"])
            r = int(d["r"] * V.s)
            scr.blit(glow_sprite(r, d["col"], round(k * 20) / 20), (int(x) - r, int(d["y"] * h) - r),
                     special_flags=pygame.BLEND_RGB_ADD)

        scr.blit(self.noise, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        # occasional shooting star
        if self.meteor is None and self.t > self.next_meteor:
            self.meteor = {"x": random.uniform(0.45, 0.95) * w, "y": random.uniform(0.03, 0.22) * h,
                           "vx": -random.uniform(650, 900) * V.s, "vy": random.uniform(230, 340) * V.s, "t": 0.0}
        if self.meteor:
            mt = self.meteor
            mt["t"] += dt / 0.9
            mt["x"] += mt["vx"] * dt
            mt["y"] += mt["vy"] * dt
            life = math.sin(clamp(mt["t"]) * math.pi)
            for i in range(14):
                k = (1 - i / 14) * life
                p0 = (mt["x"] - mt["vx"] * 0.010 * i, mt["y"] - mt["vy"] * 0.010 * i)
                p1 = (mt["x"] - mt["vx"] * 0.010 * (i + 1), mt["y"] - mt["vy"] * 0.010 * (i + 1))
                pygame.draw.line(scr, (int(200 * k), int(225 * k), int(255 * k)), p0, p1, 2 if i < 5 else 1)
            if mt["t"] >= 1:
                self.meteor, self.next_meteor = None, self.t + random.uniform(7, 15)

    # ── main screen ──
    def intro(self, i):
        return ease_out((self.t - 0.12 - 0.11 * i) / 0.85)

    def button(self, scr, name, x, y, w, h, label, primary=False, size=13, reg=True):
        if reg:
            self.hits[name] = (x, y, w, h)
        hv = self.hov.get(name, 0.0)
        pr = self.prs.get(name, 0.0)
        step = round(hv * 6) / 6
        y += pr * 2
        if primary:
            if hv > 0.02:
                glow(scr, x + w / 2, y + h / 2, w * 0.62, GREEN, 0.20 + 0.45 * hv)
            RR(scr, x, y, w, h, h / 2, fill=(*mix((10, 48, 38), (20, 100, 74), step), 245),
               border=(*mix((40, 150, 112), GREEN, step), 255))
            T(scr, label, x + w / 2, y + h / 2, size, mix(GREEN, (235, 255, 248), step), True, "center", track=4)
        else:
            RR(scr, x, y, w, h, h / 2, fill=(255, 255, 255, int(8 + 22 * step)),
               border=(255, 255, 255, int(38 + 70 * step)))
            T(scr, label, x + w / 2, y + h / 2, size, mix(MUTED, INK, step), True, "center", track=2.5)

    def draw_header(self, scr):
        pulse = 0.5 + 0.5 * math.sin(self.t * 2.4)
        glow(scr, 72, 42, 18, GREEN, 0.5 + 0.4 * pulse)
        dot(scr, 72, 42, 3.5, GREEN)
        x = 92
        for txt, col in (("FUTURE", INK), (" // ", CYAN), ("NOW", INK)):
            x += T(scr, txt, x, 42, 15, col, True, "midleft", track=5) + 2
        now = datetime.now()
        T(scr, now.strftime("%I:%M %p").lstrip("0"), 1208, 32, 23, INK, True, "topright", track=1)
        T(scr, now.strftime("%A, %d %B %Y").upper(), 1208, 62, 11, MUTED, False, "topright", track=2.5)
        hline(scr, 64, 1216, 94, (110, 140, 190), 0.55)

    def draw_hero(self, scr, p):
        cx, cy, R, th = 640, 328, 158, 9
        now = datetime.now()
        try:
            target = datetime.strptime(self.state["target"], "%Y-%m-%d").replace(hour=9)
            start = datetime.strptime(self.state["start"], "%Y-%m-%d")
        except ValueError:
            target, start = now + timedelta(days=365), now
        delta = target - now
        left = delta.total_seconds() > 0
        frac = clamp((now - start).total_seconds() / max(1, (target - start).total_seconds())) if left else 1.0

        glow(scr, cx, cy, R * 1.6, CYAN, 0.40 + 0.07 * math.sin(self.t * 1.1))
        glow(scr, cx, cy, R * 1.05, VIOLET, 0.16)
        Rp, thp = V.u(R), V.u(th)
        blit_c(scr, ring_base(Rp, thp), cx, cy)
        blit_c(scr, ring_thin(V.u(R + 40)), cx, cy)

        shown = frac * p
        q = int(shown * 720)
        if q >= 2:
            blit_c(scr, arc_surf(Rp, thp, q, CYAN, VIOLET), cx, cy)
            a = -math.pi / 2 + (q / 720) * math.tau
            hx, hy = cx + math.cos(a) * R, cy + math.sin(a) * R
            glow(scr, hx, hy, 26, VIOLET, 0.9)
            dot(scr, hx, hy, 4.2, (255, 255, 255))

        # comet orbiting the outer ring
        ang = self.t * 0.55
        for i in range(16):
            a = ang - i * 0.045
            glow(scr, cx + math.cos(a) * (R + 40), cy + math.sin(a) * (R + 40), 8 - i * 0.3, CYAN, 0.8 * (1 - i / 16))

        if left:
            hms = f"{delta.seconds // 3600:02d}:{delta.seconds % 3600 // 60:02d}:{delta.seconds % 60:02d}"
            days = str(delta.days)
        else:
            hms, days = "00:00:00", "0"
        self.roll_main.feed(hms, self.t)
        T(scr, "T - MINUS" if left else "THE DAY IS HERE", cx, cy - 92, 11, MUTED, True, "center", track=5)
        T(scr, days, cx, cy - 22, 104 if len(days) < 4 else 84, INK, True, "center")
        T(scr, "DAYS", cx, cy + 46, 13, CYAN, True, "center", track=8)
        draw_digits(scr, hms, cx, cy + 92, 27, mix(MUTED, INK, 0.55), True, self.roll_main, self.t)

        label = f"{self.state['label']}  ·  {target.strftime('%a %d %b %Y').upper()}"
        T(scr, label, cx, 530, 12, MUTED, False, "center", track=3.5)

    def draw_today_card(self, scr, p):
        x, y, w, h = 64, 168, 322, 318
        RR(scr, x, y, w, h, 20, fill=(13, 19, 33, 178), border=(255, 255, 255, 30))
        RR(scr, x + 24, y, 34, 3, 1.5, fill=(*GREEN, 255))
        goal = self.goal_min()
        today = self.mins_on(date.today())
        T(scr, "TODAY", x + 24, y + 28, 12, MUTED, True, track=4)
        T(scr, f"GOAL {self.state['goal_h']:g}H", x + w - 24, y + 28, 11, DIM, True, "topright", track=3)
        T(scr, fmt_min(today), x + 24, y + 56, 44, INK, True)

        by, bw = y + 128, w - 48
        RR(scr, x + 24, by, bw, 8, 4, fill=(26, 38, 60, 255))
        fw = bw * self.today_smooth * p
        if fw > 8:
            glow(scr, x + 24 + fw, by + 4, 22, GREEN, 0.55)
            RR(scr, x + 24, by, fw, 8, 4, fill=(*GREEN, 255))
        T(scr, f"{int(clamp(today / goal) * 100)}% of daily goal", x + 24, by + 22, 12, MUTED)

        T(scr, "LAST 7 DAYS", x + 24, y + 196, 12, MUTED, True, track=4)
        days = [date.today() - timedelta(days=6 - i) for i in range(7)]
        mins = [self.mins_on(d) for d in days]
        top = max(goal, max(mins))
        base, ch = y + 292, 58
        for i, (d, mn) in enumerate(zip(days, mins)):
            bx = x + 24 + i * 41
            hh = max(3, ch * (mn / top)) * p
            is_today = i == 6
            col = GREEN if mn >= goal else CYAN if mn > 0 else (34, 46, 68)
            RR(scr, bx, base - 18 - hh, 26, hh, 5, fill=(*col, 255 if (mn or is_today) else 200))
            T(scr, d.strftime("%a")[0], bx + 13, base, 11, INK if is_today else DIM, True, "midbottom")
        gy = base - 18 - ch * (goal / top)
        hline(scr, x + 20, x + w - 20, gy, (*GREEN,), 0.35)

    def draw_stats_card(self, scr, p):
        x, y, w, h = 894, 168, 322, 318
        RR(scr, x, y, w, h, 20, fill=(13, 19, 33, 178), border=(255, 255, 255, 30))
        RR(scr, x + 24, y, 34, 3, 1.5, fill=(*GOLD, 255))
        st = self.streak()
        done_today = self.mins_on(date.today()) >= 1
        T(scr, "STREAK", x + 24, y + 28, 12, MUTED, True, track=4)
        glow(scr, x + 60, y + 88, 54, GOLD, 0.22 + (0.1 if done_today else 0))
        nw = T(scr, str(st), x + 24, y + 54, 58, GOLD, True)
        T(scr, "days", x + 34 + nw, y + 103, 16, MUTED, False, "bottomleft")
        msg = ("Locked in for today" if done_today else
               "Focus today to keep it alive" if st else "Start your streak today")
        T(scr, msg, x + 24, y + 122, 12, GREEN if done_today else MUTED)

        days = [date.today() - timedelta(days=13 - i) for i in range(14)]
        for i, d in enumerate(days):
            dx, dy = x + 31 + i * 20.5, y + 160
            ok = self.mins_on(d) >= 1
            if ok:
                glow(scr, dx, dy, 11, GOLD, 0.35)
                dot(scr, dx, dy, 5, GOLD, p)
            elif i == 13:
                ring_dot(scr, dx, dy, 5, GOLD, 2, p)
            else:
                dot(scr, dx, dy, 3.5, (40, 52, 74), p)
        T(scr, "LAST 14 DAYS", x + 24, y + 178, 11, DIM, True, track=3)

        hline(scr, x + 24, x + w - 24, y + 214, (110, 140, 190), 0.5)
        T(scr, "TOTAL FOCUS", x + 24, y + 230, 12, MUTED, True, track=4)
        T(scr, fmt_min(self.total_min()), x + 24, y + 252, 32, VIOLET, True)
        best = max([int(v) for v in self.state["log"].values()] or [0])
        T(scr, f"BEST DAY  {fmt_min(best)}", x + 24, y + 296, 11.5, DIM, True, "midleft", track=2.5)

    def draw_quote(self, scr):
        idx, a, dy = self.q_idx, 1.0, 0.0
        if self.q_trans:
            t = self.q_trans["t"]
            if t < 0.5:
                e = ease_io(t * 2)
                a, dy = 1 - e, -10 * e
            else:
                idx = self.q_trans["to"]
                e = ease_io((t - 0.5) * 2)
                a, dy = e, 10 * (1 - e)
        line, tag = QUOTES[idx]
        hline(scr, 596, 684, 568, GOLD, 0.8)
        size = 25
        while text_w(f"“{line}”", size) > 940 and size > 14:
            size -= 1
        T(scr, f"“{line}”", 640, 604 + dy, size, INK, False, "center", alpha=a)
        T(scr, tag, 640, 640 + dy, 11, GOLD, True, "center", alpha=a * 0.9, track=6)

    def draw_controls(self, scr):
        y = 680
        # segmented duration picker
        sx, sw, sh = 396, 186, 54
        RR(scr, sx, y, sw, sh, sh / 2, fill=(13, 19, 33, 190), border=(255, 255, 255, 32))
        seg = (sw - 10) / 3
        px = sx + 5 + self.seg_x * seg
        RR(scr, px, y + 5, seg, sh - 10, (sh - 10) / 2, fill=(*CYAN, 34), border=(*CYAN, 150))
        for i, d in enumerate((15, 25, 50)):
            name = f"dur{d}"
            self.hits[name] = (sx + 5 + i * seg, y, seg, sh)
            sel = abs(self.seg_x - i) < 0.5
            T(scr, f"{d}m", sx + 5 + i * seg + seg / 2, y + sh / 2, 15, mix(MUTED, CYAN if sel else INK, 1 if sel else self.hov.get(name, 0)),
              True, "center", track=1)
        self.button(scr, "focus", 600, y, 284, sh, "BEGIN FOCUS", primary=True, size=15)
        self.button(scr, "settings", 64, y + 7, 140, 40, "SETTINGS")
        self.button(scr, "quote", 1076, y + 7, 140, 40, "NEW QUOTE")
        T(scr, "SPACE focus     1 2 3 duration     N quote     S settings     F11 fullscreen",
          640, 772, 11.5, DIM, False, "center", track=1.2)

    def draw_main(self, scr):
        self.hits = {}
        with group(self.intro(0), 10): self.draw_header(scr)
        with group(self.intro(1), 18): self.draw_hero(scr, self.intro(1))
        with group(self.intro(2), 24): self.draw_today_card(scr, self.intro(2))
        with group(self.intro(3), 24): self.draw_stats_card(scr, self.intro(3))
        with group(self.intro(4), 12): self.draw_quote(scr)
        with group(self.intro(5), 14): self.draw_controls(scr)

    # ── focus overlay ──
    def draw_focus(self, scr):
        f = self.focus or self.focus_ghost
        if not f:
            return
        self.hits = {}
        amt = self.focus_amt
        self.dim.set_alpha(int(222 * amt))
        scr.blit(self.dim, (0, 0))
        with fade(amt):
            cx, cy, R, th = 640, 392, 206, 12
            frac = f["elapsed"] / f["total"]
            breathe = 0.5 + 0.5 * math.sin(self.t * 1.5)
            k = (0.30 + 0.16 * breathe) if f["running"] else 0.14
            col = GOLD if f["done"] else GREEN
            glow(scr, cx, cy, R * 1.55, col, k * 1.4)

            Rp, thp = V.u(R), V.u(th)
            blit_c(scr, ring_base(Rp, thp), cx, cy)
            q = int(frac * 720)
            if q >= 2:
                blit_c(scr, arc_surf(Rp, thp, q, GREEN, CYAN) if not f["done"] else arc_surf(Rp, thp, 720, GOLD, GREEN), cx, cy)
            a = -math.pi / 2 + frac * math.tau
            hx, hy = cx + math.cos(a) * R, cy + math.sin(a) * R
            if not f["done"]:
                glow(scr, hx, hy, 34, CYAN, 0.8 + 0.2 * breathe)
                dot(scr, hx, hy, 5, (255, 255, 255))

            left = max(0, math.ceil(f["total"] - f["elapsed"]))
            txt = f"{left // 60:02d}:{left % 60:02d}"
            self.roll_focus.feed(txt, self.t)
            paused = not f["running"] and not f["done"]
            blink = 1.0 if not paused else 0.45 + 0.55 * (0.5 + 0.5 * math.sin(self.t * 4))
            with fade(blink):
                draw_digits(scr, txt, cx, cy - 6, 112, INK if not f["done"] else GOLD, True, self.roll_focus, self.t)
            sub = ("SESSION COMPLETE" if f["done"] else "PAUSED" if paused else f"{f['total'] // 60} MIN SPRINT")
            T(scr, sub, cx, cy + 84, 12, col if f["done"] else MUTED, True, "center", track=6)

            title = "WELL EARNED" if f["done"] else "DEEP FOCUS"
            T(scr, title, cx, 98, 13, col, True, "center", track=9)
            T(scr, (f"+{f['logged']} min added to today" if f["done"] else "ONE THING.  NO TABS.  NO PHONE."),
              cx, 128, 12, MUTED, False, "center", track=3.5)

            try:
                days = (datetime.strptime(self.state["target"], "%Y-%m-%d") - datetime.now()).days
                T(scr, f"{max(0, days)} DAYS TO {self.state['label']}", cx, 668, 11, DIM, True, "center", track=4)
            except ValueError:
                pass

            if f["done"]:
                self.button(scr, "end", 540, 700, 200, 44, "CLOSE", primary=True, size=13)
            else:
                self.button(scr, "pause", 456, 700, 170, 44, "RESUME" if paused else "PAUSE", size=13)
                self.button(scr, "end", 654, 700, 170, 44, "END", size=13)
                T(scr, "SPACE pause     ESC end", cx, 764, 11.5, DIM, False, "center", track=1.2)

        for p in self.confetti:
            k = clamp(p["life"] * 1.6)
            c = mix((6, 9, 18), p["col"], k)
            x0, y0 = V.x(p["x"]), V.y(p["y"])
            pygame.draw.line(scr, c, (x0, y0), (x0 - p["vx"] * 0.03 * V.s, y0 - p["vy"] * 0.03 * V.s), 2)

    # ── settings dialog ──
    def draw_settings(self, scr):
        amt = self.settings_amt
        self.hits = {}
        self.dim.set_alpha(int(214 * amt))
        scr.blit(self.dim, (0, 0))
        with fade(amt), group(1.0):
            bx, by, bw, bh = 360, 112 + (1 - amt) * 14, 560, 580
            RR(scr, bx, by, bw, bh, 22, fill=(14, 21, 36, 252), border=(*CYAN, 90))
            T(scr, "MISSION SETTINGS", 640, by + 42, 16, CYAN, True, "center", track=6)
            T(scr, "Tab / click to switch   ·   Enter to save   ·   Esc to cancel",
              640, by + 72, 11, MUTED, False, "center", track=1)
            for i, (key, label, mx) in enumerate(self.FIELDS):
                fy = by + 112 + i * 92
                sel = i == self.form_idx
                T(scr, label, bx + 40, fy, 11, CYAN if sel else MUTED, True, track=3)
                name = f"field{i}"
                self.hits[name] = (bx + 40, fy + 22, bw - 80, 48)
                bad = key in self.form_err
                RR(scr, bx + 40, fy + 22, bw - 80, 48, 12, fill=(8, 13, 24, 255),
                   border=(*(RED if bad else CYAN if sel else (255, 255, 255)), 200 if (sel or bad) else 34),
                   bw=2 if (sel or bad) else 1)
                tw = T(scr, self.form[key], bx + 58, fy + 46, 17, INK, False, "midleft")
                if sel and int(self.t * 2) % 2 == 0:
                    RR(scr, bx + 60 + tw, fy + 34, 2, 24, 1, fill=(*CYAN, 255))
            self.button(scr, "cancel", bx + 40, by + bh - 72, 150, 44, "CANCEL", size=12)
            self.button(scr, "save", bx + bw - 190, by + bh - 72, 150, 44, "SAVE", primary=True, size=12)

    def draw_toast(self, scr):
        t = self.toast
        if not t:
            return
        age = self.t - t["t0"]
        if age > 2.4:
            self.toast = None
            return
        a = clamp(min(age / 0.2, (2.4 - age) / 0.5))
        w = text_w(t["text"], 13, True, 2) + 52
        with group(a, 12):
            RR(scr, 640 - w / 2, 112, w, 38, 19, fill=(14, 21, 36, 245), border=(*t["color"], 170))
            T(scr, t["text"], 640, 131, 13, t["color"], True, "center", track=2)

    # ── frame ──
    def step(self, dt):
        self.update(dt)
        scr = self.screen
        self.draw_background(dt)
        if self.focus_amt < 0.97 and self.settings_amt < 0.97:
            self.draw_main(scr)
        if self.focus_amt > 0.01:
            self.draw_focus(scr)
        if self.settings_amt > 0.01:
            self.draw_settings(scr)
        self.draw_toast(scr)
        pygame.display.flip()

    def run(self):
        while self.running:
            dt = min(self.clock.tick(60) / 1000, 0.05)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.running = False
                elif e.type == pygame.KEYDOWN:
                    self.handle_key(e)
                elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                    self.handle_click(e.pos)
            surf = pygame.display.get_surface()
            if surf is not self.screen or surf.get_size() != self._size:
                self.screen = surf
                self.rebuild()
            self.step(dt)
        pygame.quit()


def main():
    app = App()
    if "--settings" in sys.argv[1:]:
        app.open_settings()
    app.run()


if __name__ == "__main__":
    main()
