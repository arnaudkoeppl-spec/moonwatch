#!/usr/bin/env bash
# setup.sh - run from the cloned repo on the Pi:  sudo bash setup.sh
set -euo pipefail

[ "$(id -u)" -eq 0 ] || { echo "Run with sudo: sudo bash setup.sh"; exit 1; }

APP_USER="${SUDO_USER:-pi}"
APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT=80

echo "== Moonwatch setup: user=$APP_USER dir=$APP_DIR port=$PORT =="

apt-get update -y
apt-get install -y python3-flask python3-ephem python3-pygame \
    fonts-dejavu-core avahi-daemon libnss-mdns git

hostnamectl set-hostname moonphase
if grep -q '^127\.0\.1\.1' /etc/hosts; then
    sed -i 's/^127\.0\.1\.1.*/127.0.1.1\tmoonphase/' /etc/hosts
else
    echo -e "127.0.1.1\tmoonphase" >> /etc/hosts
fi
systemctl enable --now avahi-daemon

usermod -aG video,render,input "$APP_USER"
chown -R "$APP_USER":"$APP_USER" "$APP_DIR"

cat > /etc/systemd/system/moonwatch-web.service <<EOF
[Unit]
Description=Moonwatch web server
After=network-online.target
Wants=network-online.target

[Service]
User=$APP_USER
WorkingDirectory=$APP_DIR
Environment=MOONWATCH_PORT=$PORT
Environment=PYTHONUNBUFFERED=1
AmbientCapabilities=CAP_NET_BIND_SERVICE
ExecStart=/usr/bin/python3 $APP_DIR/main.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

cat > /etc/systemd/system/moonwatch-kiosk.service <<EOF
[Unit]
Description=Moonwatch HDMI kiosk
After=moonwatch-web.service
Wants=moonwatch-web.service

[Service]
User=root
WorkingDirectory=$APP_DIR
Environment=MOONWATCH_PORT=$PORT
Environment=SDL_VIDEODRIVER=kmsdrm
Environment=PYTHONUNBUFFERED=1
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart=/usr/bin/python3 $APP_DIR/kiosk.py
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable --now moonwatch-web moonwatch-kiosk

echo
echo "Done. Phone: http://moonphase.local  (same WiFi)"
echo "Logs: journalctl -u moonwatch-web -f   |   journalctl -u moonwatch-kiosk -f"