"""
moon_renderer.py
Calculates the current moon phase using ephem and renders it
onto a 64x64 pixel canvas (list-of-lists or rgbmatrix canvas).
"""

import ephem
import math
import datetime
import os

# ── Tuneable visuals ────────────────────────────────────────────────────────
MOON_LIT    = (210, 200, 170)
MOON_DARK   = ( 12,  10,  22)
CRATER_LIT  = (170, 162, 132)
CRATER_DARK = ( 20,  18,  32)
LIMB_FADE   = 6

CRATERS = [
    (-0.35, -0.20, 0.07),
    ( 0.15,  0.30, 0.06),
    ( 0.40, -0.10, 0.05),
    (-0.10,  0.50, 0.04),
    ( 0.25, -0.45, 0.05),
    (-0.55,  0.30, 0.04),
    ( 0.05, -0.10, 0.03),
    (-0.20,  0.10, 0.03),
]

SIZE = 64

SPRITE_DIR = os.path.join(os.path.dirname(__file__), "assets", "phases")

# ── Moon phase calculation ──────────────────────────────────────────────────

def get_phase_data(when: datetime.datetime | None = None) -> dict:
    """
    Returns a dict with:
      illumination  – float 0-1
      phase_angle   – degrees: negative = waxing, positive = waning
      phase_name    – human-readable string
      phase_key     – JSON/filename key e.g. "waxing_gibbous"
      age_days      – days since last new moon
    """
    target = ephem.Date(when) if when else ephem.now()

    moon = ephem.Moon()
    moon.compute(target)
    illumination = moon.phase / 100.0

    prev_new = ephem.previous_new_moon(target)
    age_days = float(target - prev_new)
    waxing   = age_days < 14.765

    sun = ephem.Sun()
    sun.compute(target)
    elongation_deg = math.degrees(float(ephem.separation(moon, sun)))
    phase_angle    = -elongation_deg if waxing else elongation_deg

    phase_name, phase_key = _phase_info(illumination, phase_angle)

    return {
        "illumination": illumination,
        "phase_angle":  phase_angle,
        "phase_name":   phase_name,
        "phase_key":    phase_key,     # ← NEW: used by astrology.json lookup
        "age_days":     age_days,
    }


def _phase_info(illum: float, angle: float) -> tuple[str, str]:
    """Returns (human name, json/sprite key)."""
    waxing = angle < 0
    if illum < 0.03:
        return "New Moon",        "new_moon"
    elif illum < 0.47:
        return ("Waxing Crescent", "waxing_crescent") if waxing else ("Waning Crescent", "waning_crescent")
    elif illum < 0.53:
        return ("First Quarter",  "first_quarter")   if waxing else ("Third Quarter",   "third_quarter")
    elif illum < 0.97:
        return ("Waxing Gibbous", "waxing_gibbous")  if waxing else ("Waning Gibbous",  "waning_gibbous")
    else:
        return "Full Moon",       "full_moon"


# ── Sprite loader (used when pixel art assets exist) ───────────────────────

def _sprite_exists(phase_key: str) -> bool:
    path = os.path.join(SPRITE_DIR, f"{phase_key}.png")
    return os.path.exists(path)


def _load_sprite(phase_key: str, brightness: float = 1.0):
    """
    Load a hand-drawn PNG sprite and return pixels[y][x] = (r,g,b).
    Falls back to mathematical renderer if sprite is missing.
    """
    from PIL import Image
    path = os.path.join(SPRITE_DIR, f"{phase_key}.png")
    img  = Image.open(path).convert("RGB").resize((SIZE, SIZE), Image.NEAREST)
    pixels = [[(0,0,0)] * SIZE for _ in range(SIZE)]
    for y in range(SIZE):
        for x in range(SIZE):
            r, g, b = img.getpixel((x, y))
            pixels[y][x] = (int(r*brightness), int(g*brightness), int(b*brightness))
    return pixels


# ── Pixel rendering (mathematical fallback) ────────────────────────────────

def _lerp_color(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


def _in_crater(nx, ny, r):
    for cx, cy, cr in CRATERS:
        if (nx - cx) ** 2 + (ny - cy) ** 2 <= cr ** 2:
            return True
    return False


def render_moon(phase_data: dict, brightness: float = 1.0, size: int = SIZE):
    """
    Returns pixels[y][x] = (r, g, b).
    Uses hand-drawn sprite if available in assets/phases/, 
    otherwise falls back to mathematical terminator renderer.
    """
    phase_key = phase_data.get("phase_key", "full_moon")

    # ── Sprite path ────────────────────────────────────────
    if _sprite_exists(phase_key):
        return _load_sprite(phase_key, brightness)

    # ── Mathematical fallback ──────────────────────────────
    cx = cy = size / 2
    r  = size / 2 - 2

    illumination = phase_data["illumination"]
    phase_angle  = phase_data["phase_angle"]
    term_cos     = math.cos(math.radians(phase_angle))
    waxing       = phase_angle < 0

    pixels = [[(0, 0, 0)] * size for _ in range(size)]

    for py in range(size):
        for px in range(size):
            dx   = px - cx
            dy   = py - cy
            dist = math.sqrt(dx * dx + dy * dy)
            if dist > r:
                continue

            nx = dx / r
            ny = dy / r

            lat_scale  = math.sqrt(max(0, 1 - ny * ny))
            term_x_lat = term_cos * lat_scale

            if waxing:
                lit = nx > -term_x_lat
            else:
                lit = nx < term_x_lat

            if illumination > 0.98:
                lit = True
            elif illumination < 0.02:
                lit = False

            edge_dist = r - dist
            limb_t    = min(1.0, edge_dist / LIMB_FADE)

            in_crat = _in_crater(nx, ny, r)
            if lit:
                base  = CRATER_LIT if in_crat else MOON_LIT
                dark  = _lerp_color(base, (40, 35, 28), 1 - limb_t)
                color = _lerp_color(dark, base, limb_t)
            else:
                base  = CRATER_DARK if in_crat else MOON_DARK
                color = _lerp_color(base, (5, 4, 10), 1 - limb_t)

            color = tuple(int(c * brightness) for c in color)
            pixels[py][px] = color

    return pixels


def draw_to_matrix(canvas, phase_data: dict, brightness: float = 1.0):
    """
    Draw the moon onto an rpi-rgb-led-matrix canvas.
    Called from display_manager.py on the Pi.
    """
    pixels = render_moon(phase_data, brightness)
    for y, row in enumerate(pixels):
        for x, (r, g, b) in enumerate(row):
            canvas.SetPixel(x, y, r, g, b)
