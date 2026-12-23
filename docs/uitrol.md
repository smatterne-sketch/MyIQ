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

## Goed om te weten
- Iedereen in je tailnet kan de app openen en alle profielen zien (scores van gezinsleden dus ook).
  Alleen het vraagbank-beheer is afgeschermd. Profielen per Tailscale-login afschermen kan later.
- Data: `/opt/myiq/data/myiq.db` (SQLite) + back-ups. Nooit in git. Export per profiel kan in de app
  (CSV/JSON/Markdown).
