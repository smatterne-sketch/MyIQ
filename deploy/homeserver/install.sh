#!/usr/bin/env bash
# Eerste installatie (eenmalig): sudo bash /opt/myiq/src/deploy/homeserver/install.sh
set -euo pipefail
BASE=/opt/myiq
OWNER=${SUDO_USER:-sven}
install -d -m 0700 "$BASE/ts-state"
install -d -m 0700 -o 1000 -g 1000 "$BASE/data"          # container draait als uid 1000
if [ ! -f "$BASE/app.env" ]; then
  umask 077
  {
    echo "# MyIQ. Toegang alleen via Tailscale (eigen tailnet)."
    echo "# Eigenaar = wie het vraagbank-beheer (met de antwoorden) mag zien."
    echo "# Leeg = de eerste Tailscale-gebruiker die de app opent wordt eigenaar (opgeslagen in $BASE/data/eigenaar.txt)."
    echo "# Vastzetten kan met je Tailscale-login, bv. naam@gmail.com (meerdere met komma's)."
    echo "MYIQ_EIGENAAR="
    echo "# 0 = geen demo-profiel aanmaken"
    echo "MYIQ_DEMO=1"
  } >"$BASE/app.env"
  chown "$OWNER:$OWNER" "$BASE/app.env"
fi
# Dagelijkse back-up van de database (laatste 14 bewaard in $BASE/data/backups)
cp "$BASE/src/deploy/homeserver/myiq-backup.service" "$BASE/src/deploy/homeserver/myiq-backup.timer" /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now myiq-backup.timer
sudo -u "$OWNER" bash "$BASE/src/deploy/homeserver/build-app.sh"
echo
echo "Tailscale-node koppelen (eerste keer): sudo bash $BASE/src/deploy/homeserver/ts-login.sh start  (en daarna ... finish)"
