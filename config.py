"""
config.py
Persistent settings stored in config.json.
All other modules import load_config() / save_config().
"""

import json
import os

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")

DEFAULTS = {
    # ── Existing keys (unchanged) ──────────────────────────────
    "brightness":       70,        # 0-100
    "on":               True,
    "dim_at":           "22:30",   # kept for backwards compat
    "dim_brightness":   15,        # kept for backwards compat
    "brighten_at":      "07:00",   # kept for backwards compat
    "show_phase_name":  True,      # web UI overlay only
    "update_interval":  60,        # seconds between redraws

    # ── New keys ───────────────────────────────────────────────
    "night_start":      "22:30",   # alias of dim_at (used by new scheduler)
    "day_start":        "07:00",   # alias of brighten_at
    "night_brightness": 15,        # alias of dim_brightness
    "palette":          "warm_ivory",
    "display_mode":     "moon_sign",   # moon_sign | moon_only | moon_time
    "corner_sign":      True,          # show zodiac symbol on matrix corner
    "transition":       "fade",        # static | fade | pulse
    "show_astrology":   True,          # astrology cards in web app
    "timezone":         "Europe/Zurich",
}


def load_config() -> dict:
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH) as f:
                data = json.load(f)
            # Back-fill any missing keys from DEFAULTS
            changed = False
            for k, v in DEFAULTS.items():
                if k not in data:
                    data[k] = v
                    changed = True
            # Keep dim_at / brighten_at / dim_brightness in sync
            # with their new-name aliases so old and new code both work
            if changed or _aliases_out_of_sync(data):
                _sync_aliases(data)
                save_config(data)
            return data
        except (json.JSONDecodeError, IOError):
            pass
    save_config(DEFAULTS.copy())
    return DEFAULTS.copy()


def save_config(cfg: dict):
    _sync_aliases(cfg)
    with open(CONFIG_PATH, "w") as f:
        json.dump(cfg, f, indent=2)


# ── Internal helpers ───────────────────────────────────────────────────────

def _sync_aliases(cfg: dict):
    """Keep old and new key names in sync so every module reads correctly."""
    # new  → old
    cfg["dim_at"]          = cfg.get("night_start",      cfg.get("dim_at",        "22:30"))
    cfg["brighten_at"]     = cfg.get("day_start",        cfg.get("brighten_at",   "07:00"))
    cfg["dim_brightness"]  = cfg.get("night_brightness", cfg.get("dim_brightness", 15))
    # old  → new
    cfg["night_start"]     = cfg["dim_at"]
    cfg["day_start"]       = cfg["brighten_at"]
    cfg["night_brightness"]= cfg["dim_brightness"]


def _aliases_out_of_sync(cfg: dict) -> bool:
    return (
        cfg.get("night_start")      != cfg.get("dim_at") or
        cfg.get("day_start")        != cfg.get("brighten_at") or
        cfg.get("night_brightness") != cfg.get("dim_brightness")
    )
