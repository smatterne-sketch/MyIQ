#!/usr/bin/env bash
# Eenmalig, op de HOST: sudo bash /opt/myiq/src/deploy/homeserver/agent-deploy-install.sh
# Geeft de Craft Agent de mogelijkheid om MyIQ te (her)deployen vanaf GitHub main, en de status te lezen. Niets anders.
set -euo pipefail
SRCMAP=""
for c in $(docker ps -q); do
  s=$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/srv/code"}}{{.Source}}{{end}}{{end}}' "$c")
  [ -n "$s" ] && SRCMAP=$s && break
done
[ -n "$SRCMAP" ] || { echo "Geen container met /srv/code gevonden (draait Craft Agent?)"; exit 1; }
Q="$SRCMAP/.deploy"; install -d -m 0777 "$Q"
install -d -m 0700 /opt/myiq/ssh
KEY=/opt/myiq/ssh/code_key
[ -f "$KEY" ] || ssh-keygen -q -t ed25519 -N "" -C "myiq-deploy@homeserver" -f "$KEY"
install -m 0755 -o root -g root <(sed "s#@QUEUE@#$Q#" /opt/myiq/src/deploy/homeserver/agent-deploy.sh) /usr/local/sbin/myiq-agent-deploy
cat >/etc/systemd/system/myiq-agent-deploy.path <<P
[Unit]
Description=MyIQ: deploy-aanvraag van de Craft Agent
[Path]
PathExists=$Q/myiq.request
[Install]
WantedBy=multi-user.target
P
cat >/etc/systemd/system/myiq-agent-deploy.service <<S
[Unit]
Description=MyIQ: deploy GitHub main (aanvraag van de Craft Agent)
[Service]
Type=oneshot
ExecStart=/usr/local/sbin/myiq-agent-deploy
S
systemctl daemon-reload && systemctl enable --now myiq-agent-deploy.path
echo "Klaar. Aanvragen komen in $Q."
echo "Voeg deze key toe aan GitHub-repo myiq > Settings > Deploy keys (ALLEEN lezen, geen write):"
cat "$KEY.pub"
