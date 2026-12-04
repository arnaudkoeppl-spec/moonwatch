#!/usr/bin/env bash
# rtc_setup.sh - enable a DS3231 RTC. Run once: sudo bash rtc_setup.sh
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Run with sudo"; exit 1; }

if [ -f /boot/firmware/config.txt ]; then CFG=/boot/firmware/config.txt; else CFG=/boot/config.txt; fi
echo "Using $CFG"

grep -q '^dtparam=i2c_arm=on' "$CFG" || printf '\n[all]\ndtparam=i2c_arm=on\n' >> "$CFG"
grep -q '^dtoverlay=i2c-rtc,ds3231' "$CFG" || printf '\n[all]\ndtoverlay=i2c-rtc,ds3231\n' >> "$CFG"

apt-get remove -y fake-hwclock || true
systemctl disable fake-hwclock 2>/dev/null || true
update-rc.d -f fake-hwclock remove 2>/dev/null || true

if [ -f /lib/udev/hwclock-set ]; then
    sed -i '/if \[ -e \/run\/systemd\/system \]/,/fi/s/^\([^#]\)/#\1/' /lib/udev/hwclock-set
fi

echo "RTC enabled. Reboot, then once while online: sudo hwclock -w"