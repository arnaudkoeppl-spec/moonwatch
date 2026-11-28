"""
main.py
Entry point — starts the display manager and Flask server.
Run with:  sudo python3 main.py
(sudo needed for GPIO access on the Pi)
"""

import logging
import threading
import sys

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
)
log = logging.getLogger(__name__)


def main():
    # ── Try to start the real display ──────────────────────────────────────
    display = None
    try:
        from display_manager import DisplayManager, HAS_HARDWARE
        if HAS_HARDWARE:
            display = DisplayManager()
            display.start()
            log.info("RGB matrix display started")
        else:
            log.warning("No RGB matrix hardware found — display disabled")
    except Exception as e:
        log.error("Display init failed: %s", e)

    # ── Start Flask in the main thread (blocks) ────────────────────────────
    try:
        from app import start_app
        log.info("Starting web server on port 80…")
        start_app(display_manager=display, host="0.0.0.0", port=80)
    except KeyboardInterrupt:
        log.info("Shutting down…")  
    finally:
        if display:
            display.stop()


if __name__ == "__main__":
    main()
