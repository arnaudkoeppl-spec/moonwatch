"""kiosk.py - fullscreen pygame display for the HDMI screen. Polls the Flask server."""
import os, sys, json, math, time, threading, urllib.request

if sys.platform.startswith("linux") and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
    os.environ.setdefault("SDL_VIDEODRIVER", "kmsdrm")

import pygame

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = os.environ.get("MOONWATCH_PORT", "5000")
URL = f"http://127.0.0.1:{PORT}/api/display"
SPRITES = os.path.join(HERE, "static", "phases")
POLL_SECONDS = 2
FPS = 20

TEXT_FONTS = [
    os.path.join(HERE, "fonts", "display.ttf"),
    r"C:\Windows\Fonts\segoeuil.ttf",
    r"C:\Windows\Fonts\georgia.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]
SYM_FONTS = [
    r"C:\Windows\Fonts\seguisym.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
]


def load_font(paths, size):
    for p in paths:
        if os.path.exists(p):
            return pygame.font.Font(p, size)
    return pygame.font.Font(None, size)


pygame.init()
pygame.mouse.set_visible(False)
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
W, H = screen.get_size()
box = int(H * 0.84)
clock = pygame.time.Clock()

f_title = load_font(TEXT_FONTS, int(H * 0.085))
f_info = load_font(TEXT_FONTS, int(H * 0.038))
f_body = load_font(TEXT_FONTS, int(H * 0.036))
f_time = load_font(TEXT_FONTS, int(H * 0.15))
f_sign = load_font(TEXT_FONTS, int(H * 0.045))
f_glyph = load_font(SYM_FONTS, int(H * 0.065))

PANEL_X = int(W * 0.06)
PANEL_W = int(W * 0.36)
veil = pygame.Surface((W, H))
veil.fill((0, 0, 0))
base_cache = {}
state = None
_poll_ok = True


def poll():
    global state, _poll_ok
    while True:
        try:
            with urllib.request.urlopen(URL, timeout=3) as r:
                state = json.load(r)
            if not _poll_ok:
                print("server reachable again", flush=True)
            _poll_ok = True
        except Exception as e:
            if _poll_ok:
                print("poll failed:", e, flush=True)
            _poll_ok = False
        time.sleep(POLL_SECONDS)


threading.Thread(target=poll, daemon=True).start()


def base(key, tint):
    k = (key, tuple(tint))
    if k not in base_cache:
        if len(base_cache) > 16:
            base_cache.clear()
        img = pygame.image.load(os.path.join(SPRITES, key + ".png")).convert_alpha()
        s = box / max(img.get_size())
        img = pygame.transform.smoothscale(
            img, (int(img.get_width() * s), int(img.get_height() * s)))
        img.fill((*tint, 255), special_flags=pygame.BLEND_RGBA_MULT)
        base_cache[k] = img
    return base_cache[k]


def wrap(text, font, width, max_lines=99):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if font.size(t)[0] <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] = lines[-1].rstrip(".,;") + "…"
    return lines


def text_block(lines, font, colour, line_gap=4):
    surfs = [font.render(l, True, colour) for l in lines]
    h = sum(s.get_height() for s in surfs) + line_gap * (len(surfs) - 1)
    out = pygame.Surface((PANEL_W, max(h, 1)), pygame.SRCALPHA)
    y = 0
    for s in surfs:
        out.blit(s, (0, y))
        y += s.get_height() + line_gap
    return out


def build_panel(s, col, muted):
    items = []
    if s.get("show_phase_name", True):
        items.append((text_block(wrap(s.get("phase_name", ""), f_title, PANEL_W, 2), f_title, col), 0))
        rule = pygame.Surface((int(W * 0.05), 2))
        rule.fill(muted)
        items.append((rule, int(H * 0.025)))
        info = f'{s.get("illumination", 0)}% illuminated  ·  day {s.get("age_days", 0)}'
        items.append((text_block([info], f_info, muted), int(H * 0.025)))

    if s.get("corner_sign") and s.get("sign_label"):
        g = f_glyph.render(s.get("sign_symbol", ""), True, col)
        n = f_sign.render(f'{s["sign_label"]}  ·  {s.get("sign_element", "")}', True, col)
        row = pygame.Surface((PANEL_W, max(g.get_height(), n.get_height())), pygame.SRCALPHA)
        row.blit(g, (0, 0))
        row.blit(n, (g.get_width() + 14, (row.get_height() - n.get_height()) // 2))
        items.append((row, int(H * 0.045)))

    if s.get("show_astrology") and s.get("phase_meaning"):
        items.append((text_block(wrap(s["phase_meaning"], f_body, PANEL_W, 4), f_body, muted, 6),
                      int(H * 0.03)))

    if s.get("mode") == "moon_time":
        items.append((text_block([s.get("time", "")], f_time, col), int(H * 0.05)))
    return items


def draw_panel(items):
    total = sum(i[0].get_height() + i[1] for i in items)
    y = (H - total) // 2
    for surf, gap in items:
        y += gap
        screen.blit(surf, (PANEL_X, y))
        y += surf.get_height()


def quit_requested():
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            return True
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            return True
    return False


def render_frame(s):
    global cur_key, prev_key, cur_b, alpha, last_sig
    tint = tuple(s["tint"])
    target = float(s["brightness"])
    trans = s.get("transition", "fade")
    has_panel = s.get("mode") != "moon_only"

    if cur_key is None or trans == "static":
        cur_key, prev_key, alpha, cur_b = s["phase_key"], None, 255.0, target
    else:
        if s["phase_key"] != cur_key:
            prev_key, cur_key, alpha = cur_key, s["phase_key"], 0.0
        if alpha < 255:
            alpha = min(255.0, alpha + 255 / (FPS * 1.5))
            if alpha >= 255:
                prev_key = None
        d = target - cur_b
        cur_b = target if abs(d) < 0.5 else cur_b + d * 0.15

    shown_b = cur_b
    if trans == "pulse" and cur_b > 0:
        shown_b = max(0.0, min(100.0, cur_b * (1 + 0.08 * math.sin(2 * math.pi * (time.time() - t0) / 6))))

    sig = (cur_key, prev_key, int(alpha), int(shown_b), json.dumps(s, sort_keys=True))
    if sig == last_sig:
        return
    screen.fill((0, 0, 0))
    if shown_b > 0:
        cx = int(W * 0.70) if has_panel else W // 2
        cy = H // 2
        if prev_key:
            p = base(prev_key, tint)
            p.set_alpha(255)
            screen.blit(p, p.get_rect(center=(cx, cy)))
        img = base(cur_key, tint)
        img.set_alpha(int(alpha))
        screen.blit(img, img.get_rect(center=(cx, cy)))

        if has_panel:
            col = tuple(int(c * t / 255) for c, t in zip((240, 232, 210), tint))
            muted = tuple(int(c * 0.62) for c in col)
            draw_panel(build_panel(s, col, muted))

        veil.set_alpha(int(255 * (1 - shown_b / 100)))
        screen.blit(veil, (0, 0))
    pygame.display.flip()
    last_sig = sig


cur_key = prev_key = None
cur_b, alpha = 0.0, 255.0
last_sig = None
t0 = time.time()

while not quit_requested():
    s = state
    if s:
        try:
            render_frame(s)
        except Exception as e:
            print("render error:", repr(e), flush=True)
            last_sig = None
            time.sleep(1)
    elif last_sig != "wait":
        last_sig = "wait"
        screen.fill((0, 0, 0))
        screen.blit(f_info.render("waiting for server...", True, (200, 200, 200)), (40, 40))
        pygame.display.flip()
    clock.tick(FPS)

pygame.quit()   
