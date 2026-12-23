#!/usr/bin/env bash
set -e
APP=/home/pi/moonwatch
sudo apt-get update -y
sudo apt-get install -y python3-flask python3-pygame python3-ephem git curl fonts-dejavu-core avahi-daemon

if [ ! -d $APP/.git ]; then git clone https://github.com/arnaudkoeppl-spec/moonwatch.git $APP; fi
cd $APP && git pull
sudo usermod -aG video,input,render pi

sudo tee /etc/systemd/system/moonwatch-server.service >/dev/null <<EOF
[Unit]
Description=Moonwatch Flask server
After=network.target
[Service]
User=pi
WorkingDirectory=$APP
ExecStart=/usr/bin/python3 $APP/main.py
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
EOF

sudo tee /etc/systemd/system/moonwatch-kiosk.service >/dev/null <<EOF
[Unit]
Description=Moonwatch kiosk display
After=moonwatch-server.service
Requires=moonwatch-server.service
[Service]
User=pi
WorkingDirectory=$APP
Environment=SDL_VIDEODRIVER=kmsdrm
ExecStartPre=/bin/sh -c 'until curl -sf http://localhost:5000/api/display >/dev/null; do sleep 1; done'
ExecStart=/usr/bin/python3 $APP/kiosk.py
Restart=always
RestartSec=3
[Install]
WantedBy=multi-user.target
EOF

sudo timedatectl set-timezone Europe/Zurich
sudo systemctl daemon-reload
sudo systemctl enable --now moonwatch-server moonwatch-kioskgit rm setup.sh