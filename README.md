# Moon Phase Watch

A 7inch moon phase display running on a Raspberry Pi Zero 2W,
controllable via a smartphone web app at **http://moonphase.local**.

---

## Hardware

| Part | Notes |
|------|-------|
| Raspberry Pi Zero 2W (with header) | Must be the 2W for WiFi | many changes (to be added)
Power via any USB-C → micro-USB cable + 5V/2A charger.

---

## SD card setup (on your laptop)

1. Download **Raspberry Pi OS Lite (64-bit)** from raspberrypi.com
2. Flash with **Raspberry Pi Imager**
3. In Imager's gear/settings menu, before writing:
   - Set hostname: `moonphase`
   - Enable SSH
   - Set your WiFi SSID + password
   - Set username `pi`, password of your choice
4. Flash the card, insert it into the Pi

---

## First boot

```bash
# SSH into the Pi (takes ~60s to boot)
ssh pi@moonphase.local

# Copy the project folder
scp -r moonphase/ pi@moonphase.local:/home/pi/

# Run setup (installs everything + creates systemd service)
ssh pi@moonphase.local
sudo bash /home/pi/moonphase/setup.sh

# Enable the RTC (do this once)
sudo bash /home/pi/moonphase/rtc_setup.sh
sudo reboot

# After reboot — sync RTC to internet time (once, while on WiFi)
ssh pi@moonphase.local
sudo hwclock -w
```

From now on the display starts automatically at every power-on.

---

## Smartphone control

Open **http://moonphase.local** in Safari or Chrome (same WiFi network).

- **Power toggle** — turn the display on/off
- **Brightness slider** — 0–100%
- **Auto-schedule** — set a dim time (e.g. 22:30 → 15%) and brighten time (e.g. 07:00 → 70%)

Settings survive reboots (stored in `config.json`).

--- 



```bash
pip3 install pillow ephem
python3 preview.py
```

**Preview controls:**
- Phase slider — scrub through the full 29.5-day lunar cycle
- Brightness slider — test night dimming
- Quick-jump buttons — snap to any named phase
- `S` — save current frame as PNG
- `G` — export all 8 phases as a grid PNG
- `Q` / `Escape` — quit

---

## File overview

```
moonphase/
├── main.py            Entry point (run on Pi)
├── moon_renderer.py   Phase calculation + pixel rendering
├── display_manager.py Matrix hardware driver + redraw loop
├── config.py          Persistent settings (config.json)
├── app.py             Flask web server + mobile UI
├── preview.py         Desktop preview tool (laptop only)
├── setup.sh           One-command Pi setup
├── rtc_setup.sh       Enable DS3231 RTC
└── requirements.txt   Python dependencies
```
