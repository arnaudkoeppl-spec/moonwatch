"""app.py - Flask server for Moonwatch (HDMI kiosk version)."""
import json, os, re, time, datetime, threading, logging
from functools import lru_cache
from zoneinfo import ZoneInfo

from flask import Flask, request, jsonify, render_template

from config import load_config, update_config
from moon_renderer import get_phase_data, moon_sign_key

log = logging.getLogger(__name__)
app = Flask(__name__)

BASE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(BASE, "data", "astrology.json"), encoding="utf-8") as f:
    ASTRO = json.load(f)

PALETTES = {
    "warm_ivory":  (255, 244, 214),
    "soft_amber":  (255, 200, 130),
    "cool_silver": (214, 228, 255),
    "rose_dusk":   (255, 205, 205),
}
MODES = {"moon_sign", "moon_only", "moon_time"}
TRANSITIONS = {"static", "fade", "pulse"}
HHMM = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")

_cache = {"t": 0.0, "phase": None, "sign": None}
_plock = threading.Lock()


@lru_cache(maxsize=8)
def _tz(name):
    try:
        return ZoneInfo(name)
    except Exception:
        log.warning("invalid timezone %r, using Europe/Zurich", name)
        return ZoneInfo("Europe/Zurich")


def _refresh():
    """Recompute phase + sign at most once per 60 s; keep old values on error."""
    with _plock:
        if _cache["phase"] is None or time.time() - _cache["t"] > 60:
            try:
                _cache["phase"] = get_phase_data()
                _cache["sign"] = moon_sign_key()
                _cache["t"] = time.time()
            except Exception:
                log.exception("moon calculation failed")
                if _cache["phase"] is None:
                    raise
        return _cache["phase"], _cache["sign"]


def cached_phase():
    return _refresh()[0]


def current_sign():
    return ASTRO["zodiac_signs"].get(_refresh()[1], {})


def _minutes(hhmm, default):
    m = HHMM.match(str(hhmm))
    if not m:
        return default
    h, mi = str(hhmm).split(":")
    return int(h) * 60 + int(mi)


def effective_brightness(cfg) -> int:
    if not cfg["on"]:
        return 0
    now = datetime.datetime.now(_tz(cfg["timezone"]))
    cur = now.hour * 60 + now.minute
    n = _minutes(cfg["night_start"], 22 * 60 + 30)
    d = _minutes(cfg["day_start"], 7 * 60)
    if n == d:
        night = False
    elif n > d:
        night = cur >= n or cur < d
    else:
        night = n <= cur < d
    return cfg["night_brightness"] if night else cfg["brightness"]


def _body():
    return request.get_json(silent=True) or {}


def _clamp(v, default):
    try:
        return max(0, min(100, int(v)))
    except (TypeError, ValueError):
        return default


@app.after_request
def _no_cache(resp):
    if request.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


# -- API ---------------------------------------------------
@app.route("/api/health")
def api_health():
    return jsonify(ok=True)



@app.route("/api/status")
def api_status():
    cfg, phase = load_config(), cached_phase()
    return jsonify({**cfg, "phase": phase,
                    "phase_content": ASTRO["moon_phases"].get(phase["phase_key"], {}),
                    "effective_brightness": effective_brightness(cfg),
                    "tint": PALETTES.get(cfg["palette"], PALETTES["warm_ivory"])})


@app.route("/api/display")
def api_display():
    cfg, phase = load_config(), cached_phase()
    now = datetime.datetime.now(_tz(cfg["timezone"]))
    sign = current_sign()
    mp = ASTRO["moon_phases"].get(phase["phase_key"], {})
    return jsonify({
        "phase_key":       phase["phase_key"],
        "phase_name":      phase["phase_name"],
        "illumination":    round(phase["illumination"] * 100),
        "age_days":        round(phase["age_days"], 1),
        "phase_tone":      mp.get("tone", ""),
        "phase_meaning":   mp.get("meaning_short", ""),
        "brightness":      effective_brightness(cfg),
        "tint":            PALETTES.get(cfg["palette"], PALETTES["warm_ivory"]),
        "mode":            cfg["display_mode"],
        "corner_sign":     cfg["corner_sign"],
        "show_astrology":  cfg["show_astrology"],
        "show_phase_name": cfg["show_phase_name"],
        "sign_symbol":     (sign.get("symbol") or "").replace("\ufe0f", ""),
        "sign_label":      sign.get("label", ""),
        "sign_element":    sign.get("element", ""),
        "transition":      cfg["transition"],
        "time":            now.strftime("%H:%M"),
    })


@app.route("/api/zodiac")
def api_zodiac():
    phase = cached_phase()
    return jsonify({"moon_phase": ASTRO["moon_phases"].get(phase["phase_key"], {}),
                    "zodiac": current_sign()})


@app.route("/api/brightness", methods=["POST"])
def api_brightness():
    return jsonify(update_config(brightness=_clamp(_body().get("value"), 70)))


@app.route("/api/power", methods=["POST"])
def api_power():
    return jsonify(update_config(on=bool(_body().get("on", True))))


@app.route("/api/schedule", methods=["POST"])
def api_schedule():
    d = _body()
    ch = {}
    for k in ("night_start", "day_start"):
        if k in d:
            if not HHMM.match(str(d[k])):
                return jsonify(error=f"{k} must be HH:MM"), 400
            ch[k] = str(d[k])
    if "night_brightness" in d:
        ch["night_brightness"] = _clamp(d["night_brightness"], 15)
    return jsonify(update_config(**ch))


@app.route("/api/palette", methods=["POST"])
def api_palette():
    p = _body().get("palette", "warm_ivory")
    return jsonify(update_config(palette=p if p in PALETTES else "warm_ivory"))


@app.route("/api/display-mode", methods=["POST"])
def api_display_mode():
    m = _body().get("mode", "moon_sign")
    return jsonify(update_config(display_mode=m if m in MODES else "moon_sign"))


@app.route("/api/corner-sign", methods=["POST"])
def api_corner_sign():
    return jsonify(update_config(corner_sign=bool(_body().get("enabled", True))))


@app.route("/api/transition", methods=["POST"])
def api_transition():
    s = _body().get("style", "fade")
    return jsonify(update_config(transition=s if s in TRANSITIONS else "fade"))


@app.route("/api/astrology", methods=["POST"])
def api_astrology():
    return jsonify(update_config(show_astrology=bool(_body().get("enabled", True))))


# -- Pages -------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/display")
def display():
    return render_template("display.html")


def start_app(host="0.0.0.0", port=5000):
    app.run(host=host, port=port, debug=False, use_reloader=False, threaded=True)