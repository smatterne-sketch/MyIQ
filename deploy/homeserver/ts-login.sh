#!/usr/bin/env bash
# Eenmalige aanmelding van de Tailscale-node "myiq" zonder auth key
# (zelfde aanpak als DigitalExaminator/WAPP).
#   sudo bash ts-login.sh start   -> toont een login-link
#   sudo bash ts-login.sh finish  -> controleert, ruimt op en start myiq-ts
set -euo pipefail
BASE=/opt/myiq
COMPOSE=$BASE/src/deploy/homeserver/docker-compose.yml
IMG=tailscale/tailscale:stable
sock=/tmp/tailscaled.sock
H=tslogin-myiq

logged_in() { docker exec "$H" tailscale --socket=$sock status --self --peers=false >/dev/null 2>&1; }

case "${1:-}" in
start)
  docker compose -f "$COMPOSE" stop myiq-ts >/dev/null 2>&1 || true
  docker rm -f "$H" >/dev/null 2>&1 || true
  docker run -d --name "$H" -v "$BASE/ts-state:/var/lib/tailscale" "$IMG" \
    tailscaled --tun=userspace-networking --statedir=/var/lib/tailscale --socket=$sock >/dev/null
  sleep 3
  if logged_in; then echo "Al aangemeld."; exit 0; fi
  docker exec -d "$H" sh -c "tailscale --socket=$sock up --hostname=myiq --accept-dns=false --timeout=0 > /tmp/up.log 2>&1"
  sleep 5
  docker exec "$H" sh -c 'grep -o "https://login.tailscale.com/a/[A-Za-z0-9]*" /tmp/up.log | tail -1' | sed 's/^/LOGIN: /'
  ;;
finish)
  if ! logged_in; then echo "Nog NIET aangemeld."; exit 1; fi
  docker exec "$H" tailscale --socket=$sock status --self --peers=false | head -1
  docker rm -f "$H" >/dev/null
  docker compose -f "$COMPOSE" up -d myiq-ts
  sleep 6
  docker exec myiq-ts tailscale serve status 2>&1 || true
  ;;
*) echo "gebruik: $0 start|finish"; exit 2 ;;
esac
