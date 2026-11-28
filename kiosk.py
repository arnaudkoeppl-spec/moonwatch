import os, json, math, time, threading, urllib.request, pygame

URL = "http://localhost:5000/api/display"
SPRITES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "phases")
POLL_SECONDS = 5
FPS = 20
FONTS = "dejavusans,segoeuisymbol,symbola,arial"

pygame.init()
pygame.mouse.set_visible(False)
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
W, H = screen.get_size()
box = int(min(W, H) * 0.84)
clock = pygame.time.Clock()
sign_font = pygame.font.SysFont(FONTS, int(H * 0.09))
time_font = pygame.font.SysFont(FONTS, int(H * 0.06))
veil = pygame.Surface((W, H))
veil.fill((0, 0, 0))
base_cache = {}
state = None


def poll():
    global state
    while True:
        try:
            with urllib.request.urlopen(URL, timeout=3) as r:
                state = json.load(r)
        except Exception:
            pass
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


def quit_requested():
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            return True
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            return True
    return False


cur_key = prev_key = None
cur_b, alpha = 0.0, 255.0
last_sig = None
t0 = time.time()

while not quit_requested():
    s = state
    if s:
        tint = tuple(s["tint"])
        target = float(s["brightness"])
        trans = s["transition"]
        show_time = s["mode"] == "moon_time"
        show_sign = bool(s["corner_sign"]) and s["mode"] in ("moon_sign", "moon_time") and s["sign_symbol"]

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

        sig = (cur_key, prev_key, int(alpha), int(shown_b), tint, show_sign,
               s["sign_symbol"], show_time, s["time"])
        if sig != last_sig:
            last_sig = sig
            screen.fill((0, 0, 0))
            if shown_b > 0:
                cy = H // 2 - (int(H * 0.03) if show_time else 0)
                if prev_key:
                    p = base(prev_key, tint)
                    p.set_alpha(255)
                    screen.blit(p, p.get_rect(center=(W // 2, cy)))
                img = base(cur_key, tint)
                img.set_alpha(int(alpha))
                screen.blit(img, img.get_rect(center=(W // 2, cy)))
                col = tuple(int(c * t / 255) for c, t in zip((235, 225, 195), tint))
                if show_sign:
                    g = sign_font.render(s["sign_symbol"], True, col)
                    screen.blit(g, g.get_rect(topright=(W - int(W * 0.03), int(H * 0.04))))
                if show_time:
                    t = time_font.render(s["time"], True, col)
                    screen.blit(t, t.get_rect(midbottom=(W // 2, H - int(H * 0.025))))
                veil.set_alpha(int(255 * (1 - shown_b / 100)))
                screen.blit(veil, (0, 0))
            pygame.display.flip()
    clock.tick(FPS)

pygame.quit()