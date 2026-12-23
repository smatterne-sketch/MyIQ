#!/usr/bin/env bash
# Draait als root op de HOST (systemd), getriggerd door een aanvraagbestand van de Craft Agent.
# Deployt ALLEEN GitHub main van smatterne-sketch/myiq (= wat Sven gemerged heeft). Geen andere rechten voor de agent.
#   aanvraag: <code>/.deploy/myiq.request  met inhoud "deploy" of "status"
#   resultaat: <code>/.deploy/myiq.result  (laatste run, leesbaar voor de agent)
set -uo pipefail
Q=@QUEUE@
REQ="$Q/myiq.request"; RES="$Q/myiq.result"
[ -f "$REQ" ] || exit 0
ACTIE=$(head -c 20 "$REQ" | tr -cd 'a-z'); rm -f "$REQ"
exec >"$RES.tmp" 2>&1
echo "== $(date -Is) actie: ${ACTIE:-?}"
REPO=/opt/myiq/repo
export GIT_SSH_COMMAND="ssh -i /opt/myiq/ssh/code_key -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"
case "$ACTIE" in
  deploy)
    if [ ! -d "$REPO/.git" ]; then git clone -q git@github.com:smatterne-sketch/myiq.git "$REPO" || { echo "FOUT: clone mislukt (deploy key code_key op GitHub?)"; }; fi
    git -C "$REPO" fetch -q origin main && git -C "$REPO" reset -q --hard origin/main && echo "main = $(git -C "$REPO" log -1 --format='%h %s')" &&
    rm -rf /opt/myiq/src/* && git -C "$REPO" archive origin/main | tar -xf - -C /opt/myiq/src && chown -R sven:sven /opt/myiq/src &&
    sudo -u sven bash /opt/myiq/src/deploy/homeserver/build-app.sh && echo "RESULTAAT: OK" || echo "RESULTAAT: FOUT"
    ;;
  status) ;;
  *) echo "Onbekende actie" ;;
esac
echo; echo "== containers"; docker ps --filter name=myiq --format '{{.Names}}  {{.Status}}'
echo; echo "== laatste app-log"; docker logs --tail 30 myiq-app 2>&1 | sed 's/tskey[^ ]*/tskey-***/g'
echo; echo "== back-up"; systemctl status myiq-backup.service --no-pager -n 3 2>&1 | tail -4; ls -1 /opt/myiq/data/backups 2>/dev/null | tail -3
mv "$RES.tmp" "$RES"; chmod 644 "$RES"
