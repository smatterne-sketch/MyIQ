#!/usr/bin/env bash
# Zet MyIQ van de laptop over naar de homeserver en (her)bouwt de app.
#   bash deploy/deploy.sh            (update)
#   bash deploy/deploy.sh --install  (eerste installatie)
# Windows: & "C:\Program Files\Git\bin\bash.exe" deploy/deploy.sh --install
set -euo pipefail
HOST=${MYIQ_HOST_SSH:-sven@100.111.114.97}
cd "$(dirname "$0")/.."
ssh "$HOST" 'sudo install -d -o sven -g sven /opt/myiq/src'
git archive HEAD | ssh "$HOST" 'rm -rf /opt/myiq/src/* && tar -xf - -C /opt/myiq/src'
if [ "${1:-}" = "--install" ]; then
  ssh -t "$HOST" 'sudo bash /opt/myiq/src/deploy/homeserver/install.sh'
else
  ssh "$HOST" 'bash /opt/myiq/src/deploy/homeserver/build-app.sh'
fi
