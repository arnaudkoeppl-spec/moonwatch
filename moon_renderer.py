"""moon_renderer.py - moon phase and moon sign calculation (ephem)."""
from __future__ import annotations

import math
import datetime
import ephem

SIGN_KEYS = ["aries", "taurus", "gemini", "cancer", "leo", "virgo",
             "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces"]


def _to_ephem(when: datetime.datetime | None):
    if when is None:
        return ephem.now()
    if when.tzinfo is not None:
        when = when.astimezone(datetime.timezone.utc).replace(tzinfo=None)
    return ephem.Date(when)


def get_phase_data(when: datetime.datetime | None = None) -> dict:
    target = _to_ephem(when)

    moon = ephem.Moon()
    moon.compute(target)
    illumination = moon.phase / 100.0

    prev_new = ephem.previous_new_moon(target)
    age_days = float(target - prev_new)
    waxing = age_days < 14.765

    sun = ephem.Sun()
    sun.compute(target)
    elongation = math.degrees(float(ephem.separation(moon, sun)))
    phase_angle = -elongation if waxing else elongation

    phase_name, phase_key = _phase_info(illumination, phase_angle)
    return {
        "illumination": illumination,
        "phase_angle": phase_angle,
        "phase_name": phase_name,
        "phase_key": phase_key,
        "age_days": age_days,
    }


def moon_sign_key(when: datetime.datetime | None = None) -> str:
    target = _to_ephem(when)
    moon = ephem.Moon()
    moon.compute(target, epoch=target)
    lon = math.degrees(float(ephem.Ecliptic(moon, epoch=target).lon)) % 360
    return SIGN_KEYS[int(lon // 30) % 12]


def _phase_info(illum: float, angle: float) -> tuple[str, str]:
    waxing = angle < 0
    if illum < 0.03:
        return "New Moon", "new_moon"
    if illum < 0.47:
        return ("Waxing Crescent", "waxing_crescent") if waxing else ("Waning Crescent", "waning_crescent")
    if illum < 0.53:
        return ("First Quarter", "first_quarter") if waxing else ("Third Quarter", "third_quarter")
    if illum < 0.97:
        return ("Waxing Gibbous", "waxing_gibbous") if waxing else ("Waning Gibbous", "waning_gibbous")
    return "Full Moon", "full_moon"