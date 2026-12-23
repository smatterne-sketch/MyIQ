# MyIQ uitrollen op de homeserver (zoals Depot 79)

Resultaat: **https://myiq.tail479979.ts.net**, alleen bereikbaar op toestellen in je eigen tailnet
(iPad, Galaxy Z Flip5, laptop). Geen Funnel, geen open poort: de app heeft geen poort op de host,
alleen het Tailscale-toestel "myiq" bereikt hem.

## Eerste keer (vanaf de laptop, ±10 minuten)
1. Repo binnenhalen (eenmalig):
   `git clone git@github.com:smatterne-sketch/myiq.git C:\Dev\myiq`
   (of `git pull` als je hem al hebt), dan `cd C:\Dev\myiq`.
2. Installeren:
   `& "C:\Program Files\Git\bin\bash.exe" deploy/deploy.sh --install`
   Dit maakt `/opt/myiq/{data,ts-state}`, `app.env`, de dagelijkse back-up (03:30, laatste 14 in
   `/opt/myiq/data/backups`) en bouwt de container.
3. Tailscale-toestel koppelen (op de homeserver):
   `sudo bash /opt/myiq/src/deploy/homeserver/ts-login.sh start` → open de LOGIN-link en keur goed,
   daarna `sudo bash /opt/myiq/src/deploy/homeserver/ts-login.sh finish`.
4. **Open de app eerst zelf** (iPad of smartphone). De eerste Tailscale-gebruiker wordt eigenaar
   (alleen de eigenaar ziet het vraagbank-beheer met de antwoorden). Vastzetten kan in
   `/opt/myiq/app.env` met `MYIQ_EIGENAAR=jouw-tailscale-login`.

## Op het beginscherm zetten
- **iPad (Safari):** open de link → Deel-knop → *Zet op beginscherm*. Opent daarna als losse app.
- **Galaxy Z Flip5 (Chrome):** open de link → menu (⋮) → *Toevoegen aan startscherm* (of *App installeren*).

## Updates
`& "C:\Program Files\Git\bin\bash.exe" deploy/deploy.sh` (bouwt opnieuw; database en eigenaar blijven).

## Optioneel: laat de agent deployen (zoals bij Depot 79)
Eenmalig op de homeserver: `sudo bash /opt/myiq/src/deploy/homeserver/agent-deploy-install.sh`
en voeg de getoonde key toe aan GitHub-repo **myiq** → Settings → Deploy keys (**alleen lezen**).
Daarna kan de agent alleen **GitHub main** uitrollen (wat jij gemerged hebt) en de status lezen.

## Meerdere gebruikers (bv. Sven en Petra)
Elk profiel hoort bij één Tailscale-login: iedereen ziet alleen zijn eigen profielen en scores
(plus het fictieve demo-profiel). Alleen de eigenaar ziet het vraagbank-beheer.
1. Petra moet de app via Tailscale kunnen bereiken: in de Tailscale-admin het toestel **myiq**
   delen met haar account (Machines → myiq → Share), of haar uitnodigen in je tailnet.
2. Toegangslijst zetten (eerste login = eigenaar), vanaf de laptop:
   `ssh sven@100.111.114.97 "bash /opt/myiq/src/deploy/homeserver/gebruikers.sh 'jouw-login=Sven' 'login-petra=Petra'"`
   De adressen staan daarna alleen in `/opt/myiq/app.env` op de homeserver, niet in git.
3. Profielen die al bestonden zonder login (van vóór deze versie) worden automatisch van de eigenaar.

## Goed om te weten
- Data: `/opt/myiq/data/myiq.db` (SQLite) + back-ups. Nooit in git. Export per profiel kan in de app
  (CSV/JSON/Markdown).
