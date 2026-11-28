import os, json, urllib.request, pygame

URL = "http://localhost:5000/api/display"
SPRITES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "phases")

pygame.init()
pygame.mouse.set_visible(False)
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
W, H = screen.get_size()
box = int(min(W, H) * 0.92)
cache = {}


def sprite(key, bright):
    k = (key, bright // 5)
    if k not in cache:
        img = pygame.image.load(os.path.join(SPRITES, key + ".png")).convert_alpha()
        s = box / max(img.get_size())
        img = pygame.transform.smoothscale(
            img, (int(img.get_width() * s), int(img.get_height() * s)))
        v = int(255 * bright / 100)
        img.fill((v, v, v, 255), special_flags=pygame.BLEND_RGBA_MULT)
        cache[k] = img
    return cache[k]


def quit_requested():
    for e in pygame.event.get():
        if e.type == pygame.QUIT:
            return True
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            return True
    return False


state, last = None, None
running = True
while running:
    try:
        with urllib.request.urlopen(URL, timeout=3) as r:
            state = json.load(r)
    except Exception:
        pass

    if state and (state["phase_key"], state["brightness"]) != last:
        last = (state["phase_key"], state["brightness"])
        screen.fill((0, 0, 0))
        if state["brightness"] > 0:
            img = sprite(state["phase_key"], state["brightness"])
            screen.blit(img, img.get_rect(center=(W // 2, H // 2)))
        pygame.display.flip()

    for _ in range(50):
        pygame.time.wait(100)
        if quit_requested():
            running = False
            break

pygame.quit()