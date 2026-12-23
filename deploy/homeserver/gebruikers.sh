#!/usr/bin/env bash
# Zet wie MyIQ mag gebruiken (Tailscale-logins) en herstart de app. De eerste is de eigenaar (vraagbank-beheer).
#   bash /opt/myiq/src/deploy/homeserver/gebruikers.sh "jij@example.com=Sven" "partner@example.com=Petra"
# De adressen komen alleen in /opt/myiq/app.env op de homeserver, nooit in git.
set -euo pipefail
ENV=/opt/myiq/app.env
COMPOSE=/opt/myiq/src/deploy/homeserver/docker-compose.yml
[ $# -ge 1 ] || { echo "gebruik: $0 \"login=Naam\" [\"login2=Naam2\" ...]"; exit 2; }
LIJST=$(IFS=,; echo "$*")
EIGENAAR=${1%%=*}
touch "$ENV"
grep -v -e '^MYIQ_GEBRUIKERS=' -e '^MYIQ_EIGENAAR=' "$ENV" > "$ENV.nieuw" || true
{ echo "MYIQ_EIGENAAR=$EIGENAAR"; echo "MYIQ_GEBRUIKERS=$LIJST"; } >> "$ENV.nieuw"
chmod 600 "$ENV.nieuw" && mv "$ENV.nieuw" "$ENV"
docker compose -f "$COMPOSE" up -d --force-recreate myiq-app >/dev/null
echo "Ingesteld: eigenaar $EIGENAAR; toegang voor: $LIJST"
