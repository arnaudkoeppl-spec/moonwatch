"""
app.py — Flask web server for Moonwatch.
Serves mobile web UI at http://moonphase.local and provides REST API.
"""

from flask import Flask, request, jsonify, render_template, send_from_directory
from apscheduler.schedulers.background import BackgroundScheduler
import logging, json, os

from config import load_config, save_config
from moon_renderer import get_phase_data

log = logging.getLogger(__name__)
app = Flask(__name__)

_display_manager = None
_scheduler = BackgroundScheduler(timezone="Europe/Zurich")

ASTROLOGY_FILE = os.path.join(os.path.dirname(__file__), "data", "astrology.json")

def _load_astrology():
    with open(ASTROLOGY_FILE, encoding="utf-8") as f:
        return json.load(f)

# ── Schedule helpers ───────────────────────────────────────────────────────

def _apply_schedule(cfg):
    _scheduler.remove_all_jobs()
    dim_at      = cfg.get("night_start", "")
    brighten_at = cfg.get("day_start", "")
    dim_val     = cfg.get("night_brightness", 20)
    bright_val  = cfg.get("brightness", 72)

    if dim_at:
        h, m = map(int, dim_at.split(":"))
        _scheduler.add_job(_do_dim, "cron", hour=h, minute=m,
                           args=[dim_val], id="dim", replace_existing=True)
    if brighten_at:
        h, m = map(int, brighten_at.split(":"))
        _scheduler.add_job(_do_brighten, "cron", hour=h, minute=m,
                           args=[bright_val], id="brighten", replace_existing=True)

def _do_dim(val):
    if _display_manager:
        _display_manager.set_brightness(val)

def _do_brighten(val):
    if _display_manager:
        _display_manager.set_brightness(val)

# ── REST API ───────────────────────────────────────────────────────────────

@app.route("/api/status")
def api_status():
    cfg   = load_config()
    phase = get_phase_data()
    astro = _load_astrology()
    # Map phase name to astrology content key
    phase_key = phase.get("phase_key", "full_moon")
    phase_content = astro["moon_phases"].get(phase_key, {})
    return jsonify({**cfg, "phase": phase, "phase_content": phase_content})

@app.route("/api/brightness", methods=["POST"])
def api_brightness():
    val = int(request.json.get("value", 72))
    cfg = load_config()
    cfg["brightness"] = max(0, min(100, val))
    save_config(cfg)
    if _display_manager:
        _display_manager.set_brightness(cfg["brightness"])
    return jsonify(cfg)

@app.route("/api/power", methods=["POST"])
def api_power():
    on = bool(request.json.get("on", True))
    cfg = load_config()
    cfg["on"] = on
    save_config(cfg)
    if _display_manager:
        _display_manager.set_power(on)
    return jsonify(cfg)

@app.route("/api/schedule", methods=["POST"])
def api_schedule():
    data = request.json
    cfg  = load_config()
    for key in ("night_start", "day_start", "night_brightness"):
        if key in data:
            cfg[key] = data[key]
    save_config(cfg)
    _apply_schedule(cfg)
    return jsonify(cfg)

@app.route("/api/palette", methods=["POST"])
def api_palette():
    cfg = load_config()
    cfg["palette"] = request.json.get("palette", "warm_ivory")
    save_config(cfg)
    if _display_manager:
        _display_manager.set_palette(cfg["palette"])
    return jsonify(cfg)

@app.route("/api/display-mode", methods=["POST"])
def api_display_mode():
    cfg = load_config()
    cfg["display_mode"] = request.json.get("mode", "moon_sign")
    save_config(cfg)
    if _display_manager:
        _display_manager.set_display_mode(cfg["display_mode"])
    return jsonify(cfg)

@app.route("/api/corner-sign", methods=["POST"])
def api_corner_sign():
    cfg = load_config()
    cfg["corner_sign"] = bool(request.json.get("enabled", True))
    save_config(cfg)
    if _display_manager:
        _display_manager.set_corner_sign(cfg["corner_sign"])
    return jsonify(cfg)

@app.route("/api/transition", methods=["POST"])
def api_transition():
    cfg = load_config()
    cfg["transition"] = request.json.get("style", "fade")
    save_config(cfg)
    return jsonify(cfg)

@app.route("/api/zodiac")
def api_zodiac():
    """Return full astrology content for current date."""
    astro = _load_astrology()
    phase = get_phase_data()
    phase_key = phase.get("phase_key", "full_moon")
    # Zodiac sign by date — simple lookup via ephem or date range
    sign_key  = _get_current_zodiac_key()
    return jsonify({
        "moon_phase": astro["moon_phases"].get(phase_key, {}),
        "zodiac":     astro["zodiac_signs"].get(sign_key, {}),
    })

def _get_current_zodiac_key():
    """Return current zodiac sign key based on today's date."""
    import datetime
    today = datetime.date.today()
    m, d  = today.month, today.day
    signs = [
        ((3,21),(4,19),"aries"),((4,20),(5,20),"taurus"),((5,21),(6,20),"gemini"),
        ((6,21),(7,22),"cancer"),((7,23),(8,22),"leo"),((8,23),(9,22),"virgo"),
        ((9,23),(10,22),"libra"),((10,23),(11,21),"scorpio"),((11,22),(12,21),"sagittarius"),
        ((12,22),(1,19),"capricorn"),((1,20),(2,18),"aquarius"),((2,19),(3,20),"pisces"),
    ]
    for (sm,sd),(em,ed),key in signs:
        if (m == sm and d >= sd) or (m == em and d <= ed):
            return key
    return "capricorn"

# ── Web UI ─────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")

# ── Startup ────────────────────────────────────────────────────────────────

def start_app(display_manager=None, host="0.0.0.0", port=80):
    global _display_manager
    _display_manager = display_manager
    _apply_schedule(load_config())
    if not _scheduler.running:
        _scheduler.start()
    app.run(host=host, port=port, debug=False, use_reloader=False)
