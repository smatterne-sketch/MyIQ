#!/usr/bin/env bash
# Bouwt en (her)start MyIQ op de homeserver.
set -euo pipefail
SRC=/opt/myiq/src
COMPOSE="$SRC/deploy/homeserver/docker-compose.yml"
docker build --network host -t myiq-app:latest "$SRC"
docker compose -f "$COMPOSE" up -d --force-recreate myiq-app
docker compose -f "$COMPOSE" up -d
docker image prune -f >/dev/null
echo "MyIQ gebouwd en herstart -> https://myiq.tail479979.ts.net"
