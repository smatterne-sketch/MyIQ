// MyIQ — webapp (vanilla JS, geen externe afhankelijkheden)
// Kernregel in de UI: een score wordt ALLEEN getoond via fmtScore()/scoreHtml(),
// die altijd het 95%-interval meenemen. (tests/test_backend.py controleert dit.)
"use strict";

const $app = () => document.getElementById("app");
const DOMEIN_KORT = { vloeibaar: "Vloeibaar", verbaal: "Verbaal", ruimtelijk: "Ruimtelijk", kwantitatief: "Kwantitatief", werkgeheugen: "Werkgeheugen", snelheid: "Snelheid" };
const DAGEN = ["maandag", "dinsdag", "woensdag", "donderdag", "vrijdag", "zaterdag", "zondag"];
const state = { profielen: [], profielId: null, info: null, timer: null, sessieKlok: null };

// ---------------------------------------------------------------- hulpjes
function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
async function api(method, path, body) {
  const res = await fetch(path, { method, headers: body ? { "Content-Type": "application/json" } : {}, body: body ? JSON.stringify(body) : undefined });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) { const e = new Error(data.fout || `Fout ${res.status}`); e.code = data.code; e.status = res.status; throw e; }
  return data;
}
function fmtScore(sb) {
  if (!sb) return "—";
  return `${sb.iq} (95%: ${sb.onder}–${sb.boven})`; // INTERVAL-OK
}
function scoreHtml(sb, opts = {}) {
  if (!sb) return `<span class="muted">nog geen schatting</span>`;
  return `<span class="score ${opts.groot ? "groot" : ""}"><span class="score-mid">${sb.iq}</span>` + // INTERVAL-OK (volgende regel)
    `<span class="score-int">95%-interval <b>${sb.onder}–${sb.boven}</b></span>` +
    (opts.groot ? `<span class="score-meet">meetmarge ±${sb.meet_marge} · normering geschat (±${sb.normering_sd_iq} punten onzeker)</span>` : "") + `</span>`;
}
function fmtMeet(sb) { // alleen meetfout: voor vergelijken van je eigen weken
  if (!sb) return "—";
  return `${sb.iq} (meetmarge ${sb.meet_onder}–${sb.meet_boven})`; // INTERVAL-OK
}
function datum(iso) {
  const d = new Date(iso);
  return d.toLocaleDateString("nl-BE", { day: "numeric", month: "short", year: "numeric" });
}
function clearTimers() {
  if (state.timer) { clearInterval(state.timer); state.timer = null; }
  if (state.sessieKlok) { clearTimeout(state.sessieKlok); state.sessieKlok = null; }
}
function melding(tekst, soort = "info") {
  return `<div class="melding ${soort}">${tekst}</div>`;
}
function huidigProfiel() { return state.profielen.find((p) => p.id === state.profielId); }

// ---------------------------------------------------------------- shell
async function laadProfielen() {
  const r = await api("GET", "/api/profielen");
  state.profielen = r.profielen;
  const bewaard = Number(localStorage.getItem("myiq.profiel"));
  if (!state.profielen.some((p) => p.id === bewaard)) {
    const eigen = state.profielen.find((p) => !p.is_demo);
    const ingelogd = state.info && state.info.gebruiker && state.info.gebruiker.login;
    // ingelogd zonder eigen profiel -> welkomscherm (niet stilletjes het demo-profiel)
    state.profielId = eigen ? eigen.id : (ingelogd ? null : (state.profielen[0] || {}).id || null);
  } else state.profielId = bewaard;
  if (state.profielId) localStorage.setItem("myiq.profiel", state.profielId);
}

function kop() {
  const opts = state.profielen.map((p) => `<option value="${p.id}" ${p.id === state.profielId ? "selected" : ""}>${esc(p.naam)}${p.is_demo ? " (demo)" : ""}</option>`).join("");
  const h = location.hash || "#/";
  const nav = [["#/", "Overzicht"], ["#/historiek", "Historiek"], ["#/uitleg", "Uitleg"], ["#/instellingen", "Instellingen"]];
  if (state.info && state.info.beheer_toegestaan) nav.push(["#/beheer", "Vraagbank"]);
  document.getElementById("kop").innerHTML = `
    <div class="kop-rij">
      <a href="#/" class="logo">My<b>IQ</b></a>
      ${state.info && state.info.gebruiker && state.info.gebruiker.login ? `<span class="wie" title="${esc(state.info.gebruiker.login)}">${esc(state.info.gebruiker.naam || state.info.gebruiker.login.split("@")[0])}</span>` : ""}
      <label class="profielkeuze">Profiel <select id="profielSelect">${state.profielId ? "" : '<option value="" selected disabled>— geen profiel —</option>'}${opts}<option value="nieuw">+ nieuw profiel…</option></select></label>
    </div>
    <nav>${nav.map(([href, t]) => `<a href="${href}" class="${h === href || (href !== "#/" && h.startsWith(href)) ? "actief" : ""}">${t}</a>`).join("")}</nav>`;
  document.getElementById("profielSelect").onchange = (e) => {
    if (e.target.value === "nieuw") { location.hash = "#/instellingen/nieuw"; return; }
    state.profielId = Number(e.target.value);
    localStorage.setItem("myiq.profiel", state.profielId);
    route();
  };
}

async function route() {
  clearTimers();
  const h = location.hash || "#/";
  kop();
  const m = (re) => h.match(re);
  try {
    if (!state.profielId && !h.startsWith("#/instellingen")) return toonWelkom();
    if (h === "#/" || h === "") return await toonDashboard();
    let r;
    if ((r = m(/^#\/context\/(week|oefening)$/))) return toonContext(r[1]);
    if ((r = m(/^#\/sessie\/(\d+)$/))) return await toonSessie(Number(r[1]));
    if ((r = m(/^#\/resultaat\/(\d+)$/))) return await toonResultaat(Number(r[1]));
    if (h === "#/historiek") return await toonHistoriek();
    if (h === "#/uitleg") return toonUitleg();
    if (h.startsWith("#/instellingen")) return await toonInstellingen(h.endsWith("/nieuw"));
    if (h === "#/beheer") return await toonBeheer();
    location.hash = "#/";
  } catch (e) {
    $app().innerHTML = melding(`Er ging iets mis: ${esc(e.message)}`, "fout") + `<p><a href="#/">Terug naar overzicht</a></p>`;
  }
}

function toonWelkom() {
  const naam = state.info && state.info.gebruiker && state.info.gebruiker.naam;
  $app().innerHTML = `<section class="kaart"><h1>Welkom${naam ? ` ${esc(naam)}` : ""} bij MyIQ</h1>
    <p>Maak eerst je eigen profiel aan. Je resultaten zijn alleen zichtbaar voor jou (je Tailscale-login).</p>
    <a class="knop" href="#/instellingen/nieuw">Profiel aanmaken</a></section>`;
}

// ---------------------------------------------------------------- dashboard
function inloopUitleg() {
  return `<div class="uitleg-blok inloop"><b>Inloopfase (sessie 1–3).</b> Je eerste scores stijgen deels door vertrouwdheid met het format.
    Dat is normaal en geen IQ-stijging. Uit onderzoek (Hausknecht e.a. 2007; Scharfen e.a. 2018) weten we dat de tweede en derde
    afname gemiddeld ±4 punten hoger uitvallen. Daarom tellen deze sessies minder zwaar mee in je gemiddelde.</div>`;
}

function eerlijkheidsblok() {
  return `<section class="kaart eerlijk"><h2>Wat dit getal wel en niet betekent</h2>
    <ul>
      <li><b>Een schatting, geen officieel getal.</b> Dit is geen officiële IQ-test: daarvoor is een normering op duizenden representatieve personen nodig.</li>
      <li><b>Het interval telt meer dan het middelste getal.</b> Het 95%-interval houdt rekening met de meetfout én met een realistische onzekerheid over de geschatte vraagmoeilijkheid. Die onzekerheid is zelf een onderbouwde aanname (zie Uitleg).</li>
      <li><b>Moeilijkheid is geschat, niet gekalibreerd</b> op een normgroep. Daarom zijn er twee marges: het <b>95%-interval</b> bovenaan bevat ook de onzekerheid over waar de schaal precies ligt (±5 punten, 1 SD). De kleinere <b>meetmarge</b> geldt voor vergelijken van je eigen weken: een systematische afwijking valt daar weg. Je trend is dus betrouwbaarder dan het absolute getal.</li>
      <li><b>Geen diagnose.</b> Niet gebruiken voor beslissingen over gezondheid, school of werk.</li>
      <li>Gemeten wordt redeneren, taal, ruimtelijk inzicht, rekenen, werkgeheugen en snelheid — niet creativiteit, doorzetting of sociale intelligentie.</li>
    </ul><a href="#/uitleg">Meer uitleg over de berekening →</a></section>`;
}

function trendTekst(tr, n) {
  if (!n) return "";
  if (tr.reden === "te_weinig_sessies") return "Trend: pas vanaf 4 weeksessies te beoordelen.";
  if (!tr.significant) return "Trend: <b>stabiel binnen de meetfout</b>.";
  const r = tr.helling_iq_per_maand;
  return `Trend: <b>${r > 0 ? "stijgend" : "dalend"}</b>, ${r > 0 ? "+" : ""}${r.toFixed(1)} punten per maand (95%-marge ±${tr.marge_iq_per_maand.toFixed(1)}). Statistisch verdedigbaar, maar kijk ook naar de context.`;
}

async function toonDashboard() {
  const d = await api("GET", `/api/profiel/${state.profielId}/dashboard`);
  const p = d.profiel;
  let html = "";
  if (p.is_demo) html += melding("<b>Demo-profiel met fictieve gegevens</b> (specificatie, sectie 14). Maak een eigen profiel aan voor echte sessies.", "demo");
  if (p.leeftijd_waarschuwing) html += melding("Let op: de vragen en uitleg zijn bedoeld voor volwassenen. Voor kinderen en jongeren zijn aparte normen nodig; lees de uitkomst niet als hun niveau.", "waarschuwing");
  if (d.herinnering) html += melding(`Je weeksessie van deze week staat nog open (herinnering op ${DAGEN[p.herinnering_dag]}).`, "info");
  if (d.lopende_sessie) html += melding(`Er loopt nog een sessie. <a class="knop klein" href="#/sessie/${d.lopende_sessie}">Hervatten</a> <button class="knop klein licht" id="stopLopend">Stoppen</button>`, "info");

  const t = d.totaal;
  html += `<section class="kaart hoofd">
    <div class="label">Geschatte IQ-bandbreedte · ${esc(p.naam)}</div>
    ${scoreHtml(t, { groot: true })}
    <div class="sub">${d.aantal_sessies ? `Gewogen over ${d.aantal_sessies} weeksessie${d.aantal_sessies === 1 ? "" : "s"}. ${trendTekst(d.trend, d.aantal_sessies)}` : "Doe je eerste weeksessie om een schatting te krijgen."}</div>
    ${t && t.boven - t.onder > 25 ? `<div class="sub waarsch">Het interval is nog breed: de test kon je niveau nog niet nauwkeurig bepalen.</div>` : ""}
    <div class="acties" id="startActies"></div>
  </section>`;
  if (d.aantal_sessies <= 3) html += inloopUitleg();
  html += `<section class="kaart"><h2>Verloop</h2>${grafiek(d.sessies)}<p class="legende-tekst"><span class="lg-punt"></span> weeksessie met 95%-meetmarge · <span class="lg-open"></span> inloopfase · <span class="lg-lijn"></span> gewogen gemiddelde. De grafiek toont alleen de meetfout: zo zie je echte verandering tussen je eigen weken. Het absolute niveau is onzekerder (zie bovenaan).</p></section>`;
  html += domeinKaart(d.domeinprofiel, d.snelheid, "Domeinprofiel (alle weeksessies samen)");
  html += bankKaart(d.bank);
  html += eerlijkheidsblok();
  $app().innerHTML = html;

  const acties = document.getElementById("startActies");
  if (d.lopende_sessie) acties.innerHTML = "";
  else if (!d.bank.genoeg_voor_sessie) acties.innerHTML = melding("Geen nieuwe sessie mogelijk: alle vragen van de vraagbank zijn voor dit profiel al gebruikt (vragen worden nooit herhaald).", "waarschuwing");
  else if (d.week_gedaan) acties.innerHTML = `<button class="knop" disabled>Weeksessie deze week gedaan ✓</button>
      <a class="knop licht" href="#/context/oefening">Oefensessie</a><p class="klein muted">Een oefensessie telt niet mee in je gemiddelde en gebruikt nieuwe vragen, die daarna als ‘gezien’ gelden.</p>`;
  else acties.innerHTML = `<a class="knop" href="#/context/week">Start weeksessie</a><span class="klein muted">±${Math.round(p.sessielengte * 0.55)} min · ${p.sessielengte} vragen</span>`;
  const stop = document.getElementById("stopLopend");
  if (stop) stop.onclick = async () => { if (confirm("Sessie stoppen? Ze telt dan niet mee; de getoonde vragen blijven ‘gezien’.")) { await api("POST", `/api/sessie/${d.lopende_sessie}/afbreken`); route(); } };
}

function bankKaart(b) {
  const rows = Object.entries(b.ongezien_per_domein).map(([k, v]) => `<span class="chip">${DOMEIN_KORT[k]}: ${v}</span>`).join(" ");
  return `<details class="kaart klein"><summary>Vraagbank voor dit profiel: ${b.ongezien_totaal} ongeziene vragen</summary>
    <p>${rows}</p><p class="muted klein">Vraagbank v1: 30 handgemaakte vragen plus gegenereerde vragen (elk automatisch gecontroleerd op één juist antwoord; verbale vragen blind nagekeken door een tweede AI). Met 6 vragen per domein per week is de kleinste voorraad (verbaal) goed voor ongeveer ${Math.floor(Math.min(...Object.values(b.ongezien_per_domein)) / 6)} weken.</p></details>`;
}

// Domeinen: horizontale intervalbalken op een IQ-as
function domeinKaart(dp, snelheid, titel) {
  const doms = dp.domeinen || {};
  const keys = Object.keys(doms);
  if (!keys.length) return `<section class="kaart"><h2>${titel}</h2><p class="muted">Nog geen domeinscores.</p></section>`;
  const lo = 55, hi = 145, sx = (v) => ((Math.min(Math.max(v, lo), hi) - lo) / (hi - lo)) * 100;
  let rows = "";
  for (const k of keys) {
    const v = doms[k], s = v.score;
    if (!s) continue;
    const cmp = v.vergelijking;
    const oordeel = v.apart ? "apart: snelheid is geen intelligentie" : !cmp ? "" : cmp.betekenisvol ? `duidelijk ${cmp.richting} dan je totaal` : "geen betekenisvol verschil met je totaal";
    rows += `<div class="dom-rij ${v.apart ? "apart" : ""}">
      <div class="dom-naam">${esc(v.label)}${k === "verbaal" ? ' <span class="tag" title="Taal- en opleidingsgebonden">taalgebonden</span>' : ""}</div>
      <div class="dom-balk"><div class="dom-int" style="left:${sx(s.onder)}%;width:${sx(s.boven) - sx(s.onder)}%"></div><div class="dom-punt" style="left:${sx(s.iq)}%"></div><div class="dom-100" style="left:${sx(100)}%"></div></div> <!-- INTERVAL-OK: intervalbalk dom-int op dezelfde regel -->
      <div class="dom-score">${fmtScore(s)}</div>
      <div class="dom-oordeel ${cmp && cmp.betekenisvol ? "sig" : ""}">${oordeel}</div></div>`;
  }
  const samen = dp.alle_binnen_meetfout
    ? "De verschillen tussen domeinen vallen binnen de onzekerheid (meetfout plus geschatte moeilijkheid per domein): daar mag je (nog) geen sterke of zwakke kant uit afleiden."
    : "Minstens één domein wijkt meer af dan de onzekerheid. Domeinscores blijven wel minder betrouwbaar dan de totaalscore.";
  return `<section class="kaart"><h2>${titel}</h2><div class="dom-as"><span>${lo}</span><span>100</span><span>${hi}</span></div>${rows}
    <p class="klein muted">${samen} Domeinintervallen zijn breder omdat er per domein minder vragen zijn. Verwerkingssnelheid telt niet mee in je totaal.</p></section>`;
}

// Grafiek: per sessie punt + intervalbalk, lijn = lopend gewogen gemiddelde met band
function grafiek(sessies) {
  if (!sessies.length) return `<p class="muted">Nog geen weeksessies.</p>`;
  const W = 640, H = 260, L = 40, R = 12, T = 14, B = 30;
  const vals = sessies.flatMap((s) => [s.score.meet_onder, s.score.meet_boven, s.lopend_gemiddelde.meet_onder, s.lopend_gemiddelde.meet_boven]); // INTERVAL-OK
  let lo = Math.floor((Math.min(...vals) - 3) / 5) * 5, hi = Math.ceil((Math.max(...vals) + 3) / 5) * 5;
  const n = sessies.length;
  const x = (i) => L + (n === 1 ? (W - L - R) / 2 : (i * (W - L - R)) / (n - 1));
  const y = (v) => T + ((hi - v) / (hi - lo)) * (H - T - B);
  let g = `<svg viewBox="0 0 ${W} ${H}" class="grafiek" role="img" aria-label="Verloop van de schattingen met 95%-intervallen">`;
  for (let v = lo; v <= hi; v += 5) g += `<line x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}" class="raster"/><text x="${L - 6}" y="${y(v) + 4}" class="as" text-anchor="end">${v}</text>`;
  // band + lijn lopend gemiddelde
  const band = sessies.map((s, i) => `${x(i)},${y(s.lopend_gemiddelde.meet_boven)}`).concat(sessies.slice().reverse().map((s, j) => `${x(n - 1 - j)},${y(s.lopend_gemiddelde.meet_onder)}`)); // INTERVAL-OK
  if (n > 1) g += `<polygon points="${band.join(" ")}" class="band"/>`;
  g += `<polyline points="${sessies.map((s, i) => `${x(i)},${y(s.lopend_gemiddelde.iq)}`).join(" ")}" class="lijn"/>`; // INTERVAL-OK (band hierboven)
  sessies.forEach((s, i) => {
    const sc = s.score;
    g += `<line x1="${x(i)}" x2="${x(i)}" y1="${y(sc.meet_onder)}" y2="${y(sc.meet_boven)}" class="ibalk"/>`;
    g += `<line x1="${x(i) - 6}" x2="${x(i) + 6}" y1="${y(sc.meet_onder)}" y2="${y(sc.meet_onder)}" class="ibalk"/><line x1="${x(i) - 6}" x2="${x(i) + 6}" y1="${y(sc.meet_boven)}" y2="${y(sc.meet_boven)}" class="ibalk"/>`;
    g += `<circle cx="${x(i)}" cy="${y(sc.iq)}" r="6" class="${s.inloopfase ? "punt open" : "punt"}"><title>Sessie ${s.volgnummer}: ${fmtMeet(sc)}</title></circle>`; // INTERVAL-OK
    g += `<text x="${x(i)}" y="${H - 10}" class="as" text-anchor="middle">${s.volgnummer}${s.inloopfase ? "ᴵ" : ""}</text>`;
  });
  return g + "</svg>";
}

// ---------------------------------------------------------------- context
function toonContext(type) {
  const schaal = (naam, label, links, rechts) => `<fieldset class="schaal"><legend>${label}</legend><div class="schaal-rij"><span class="klein muted">${links}</span>
    ${[1, 2, 3, 4, 5].map((v) => `<label><input type="radio" name="${naam}" value="${v}"><span>${v}</span></label>`).join("")}<span class="klein muted">${rechts}</span></div></fieldset>`;
  $app().innerHTML = `<section class="kaart"><h1>${type === "week" ? "Weeksessie" : "Oefensessie"} — korte context</h1>
    <p class="muted">30 seconden. Dit wordt bij je score getoond om ze te kunnen interpreteren. Het verandert de score <b>nooit</b>.</p>
    ${type === "oefening" ? melding("Een oefensessie telt niet mee in je gemiddelde. De vragen gelden daarna wel als ‘gezien’.", "info") : ""}
    <form id="ctx">
      <label class="veld">Slaap afgelopen nacht (uren) <input type="number" name="slaap_uren" min="0" max="24" step="0.5" inputmode="decimal"></label>
      ${schaal("slaap_kwaliteit", "Slaapkwaliteit", "slecht", "goed")}
      ${schaal("vermoeidheid", "Vermoeidheid nu", "fris", "uitgeput")}
      ${schaal("stress", "Stress nu", "rustig", "veel")}
      <label class="check"><input type="checkbox" name="storingen"> Ik verwacht storingen (kinderen, telefoon, lawaai)</label>
      <div class="twee"><label class="veld">Cafeïne vandaag (optioneel) <input name="cafeine" maxlength="40" placeholder="bv. 2 koffie"></label>
      <label class="veld">Alcohol (optioneel) <input name="alcohol" maxlength="40" placeholder="bv. geen"></label></div>
      <label class="veld">Notitie (optioneel) <input name="notities" maxlength="200"></label>
      <p class="klein muted">Tijdens de sessie: één vraag per scherm, geen terugknop, geen hints. Na elke ronde mag je pauzeren.</p>
      <div class="acties"><button class="knop" type="submit">Start sessie</button><button class="knop licht" type="button" id="skip">Overslaan en starten</button><a href="#/">Annuleren</a></div>
    </form></section>`;
  const start = async (ctx) => {
    try {
      const r = await api("POST", `/api/profiel/${state.profielId}/sessies`, { type, context: ctx });
      sessionStorage.removeItem(`myiq.intro.${r.sessie_id}`);
      location.hash = `#/sessie/${r.sessie_id}`;
    } catch (e) { document.querySelector(".kaart").insertAdjacentHTML("afterbegin", melding(esc(e.message), "fout")); }
  };
  document.getElementById("skip").onclick = () => start({ overgeslagen: true });
  document.getElementById("ctx").onsubmit = (e) => {
    e.preventDefault();
    const f = new FormData(e.target), ctx = {};
    for (const [k, v] of f.entries()) if (v !== "") ctx[k] = v;
    ctx.storingen = f.get("storingen") === "on";
    start(ctx);
  };
}

// ---------------------------------------------------------------- sessie
const INTRO = {
  werkgeheugen: {
    titel: "Werkgeheugen",
    tekst: "Je krijgt tekens één voor één te zien. Daarna verdwijnen ze en typ je ze in volgens de opdracht (gewoon, omgekeerd of gesorteerd). Lees de opdracht goed: ze staat bij elke vraag.",
    voorbeeld: { reeks: ["4", "1", "7"], antwoord: "417", opdracht: "Voorbeeld: typ de cijfers in dezelfde volgorde." },
  },
  snelheid: {
    titel: "Verwerkingssnelheid",
    tekst: "Bovenaan staat een legende: elk symbool hoort bij een cijfer. Zet de symbolen in de gele rij zo snel mogelijk om naar hun cijfers. De tijd is kort; snelheid wordt apart gerapporteerd en telt niet mee in je totaal.",
    voorbeeld: { codering: true, reeks: ["cirkel", "ster", "kruis"], antwoord: "146", opdracht: "Voorbeeld: zet om naar cijfers." },
  },
};
const LEGENDE = [["cirkel", "1"], ["driehoek", "2"], ["vierkant", "3"], ["ster", "4"], ["ruit", "5"], ["kruis", "6"]].map(([v, cijfer]) => ({ v, cijfer }));

async function toonSessie(sid) {
  const q = await api("GET", `/api/sessie/${sid}/volgende`);
  if (q.klaar) { location.hash = q.status === "klaar" ? `#/resultaat/${sid}` : "#/"; return; }
  toonVraag(q);
}

function sessieKop(q, extra = "") {
  const pct = Math.min(100, ((q.volgnummer - 1) / q.doel_vragen) * 100);
  return `<div class="sessiekop">
    <div class="voortgang"><div style="width:${pct}%"></div></div>
    <div class="sessiekop-rij"><span class="chip dom-${q.vraag.domein}">${esc(q.domein_label)}</span>
    <span class="muted klein">Vraag ${q.volgnummer} van ${q.doel_vragen} · ronde ${q.ronde}${q.type === "oefening" ? " · oefensessie" : q.inloopfase ? " · inloopfase" : ""}</span></div>${extra}</div>`;
}

function timerHtml() { return `<div class="timer"><div id="timerBalk"></div></div><div class="klein muted rechts" id="timerTekst"></div>`; }

function startTimer(ms, onTimeout) {
  const t0 = performance.now(), totaal = ms;
  const tick = () => {
    const rest = Math.max(0, totaal - (performance.now() - t0));
    const b = document.getElementById("timerBalk"), tt = document.getElementById("timerTekst");
    if (b) { b.style.width = `${(rest / totaal) * 100}%`; b.classList.toggle("laag", rest < 10000); }
    if (tt) tt.textContent = `${Math.ceil(rest / 1000)} s`;
    if (rest <= 0) { clearInterval(state.timer); state.timer = null; onTimeout(); }
  };
  tick();
  state.timer = setInterval(tick, 200);
  return t0;
}

function keypad(id, tekst = false) {
  if (tekst) return `<input id="${id}" class="invoer" autocomplete="off" autocapitalize="characters" spellcheck="false" maxlength="20" inputmode="text" placeholder="typ hier">`;
  const keys = ["1", "2", "3", "4", "5", "6", "7", "8", "9", ",", "0", "⌫"];
  return `<div class="invoer-vak" id="${id}" data-waarde=""></div><div class="keypad">${keys.map((k) => `<button type="button" data-k="${k}">${k}</button>`).join("")}</div>`;
}
function bindKeypad(id) {
  const el = document.getElementById(id);
  if (!el || el.tagName === "INPUT") return;
  document.querySelectorAll(".keypad button").forEach((b) => b.onclick = () => {
    let v = el.dataset.waarde;
    const k = b.dataset.k;
    if (k === "⌫") v = v.slice(0, -1);
    else if (v.length < 12) v += k;
    el.dataset.waarde = v; el.textContent = v;
  });
}
function leesInvoer(id) {
  const el = document.getElementById(id);
  return el.tagName === "INPUT" ? el.value.trim() : el.dataset.waarde;
}

async function presenteerReeks(p, doel) {
  doel.innerHTML = `<div class="reeks-groot" id="rg">Let op…</div>`;
  const rg = document.getElementById("rg");
  for (const c of ["3", "2", "1"]) { rg.textContent = c; rg.classList.add("aftel"); await wacht(1000); }
  rg.classList.remove("aftel");
  for (const t of p.reeks) {
    rg.textContent = t; await wacht(p.ms_per_teken);
    rg.textContent = ""; await wacht(p.pauze_ms || 0);
  }
}
const wacht = (ms) => new Promise((r) => { state.sessieKlok = setTimeout(r, ms); });

function vraagInhoud(v) {
  const inh = v.inhoud;
  let html = "";
  if (inh.vraag) html += `<p class="vraagtekst">${esc(inh.vraag)}</p>`;
  if (inh.figuur && !inh.presentatie) html += `<div class="figuur ${inh.figuur.soort}">${Figuren.figuurSvg(inh.figuur)}</div>`;
  return html;
}

function antwoordHtml(v) {
  const inh = v.inhoud;
  if (inh.antwoordvorm === "keuze") {
    const fig = inh.opties_zijn_figuren;
    return `<div class="opties ${fig ? "figuren" : ""}">${inh.opties.map((o, i) =>
      `<button type="button" class="optie" data-i="${i}">${fig ? `<span class="optie-letter">${"ABCDEFGH"[i]}</span>${Figuren.optieSvg(o)}` : esc(o)}</button>`).join("")}</div>`;
  }
  return `${keypad("antw", inh.antwoordvorm === "tekst")}<div class="acties"><button class="knop" id="bevestig">Bevestig</button></div>`;
}

async function toonVraag(q) {
  const v = q.vraag, inh = v.inhoud;
  let verzonden = false, t0 = performance.now();
  const verstuur = async (antwoord, timeout = false) => {
    if (verzonden) return;
    verzonden = true; clearTimers();
    try {
      const r = await api("POST", `/api/sessie/${q.sessie_id}/antwoord`, { vraag_id: v.id, antwoord, responstijd_ms: Math.round(performance.now() - t0), timeout });
      naAntwoord(q, r, timeout || r.timeout);
    } catch (e) { $app().innerHTML = melding(esc(e.message), "fout") + `<a class="knop" href="#/sessie/${q.sessie_id}">Verder</a>`; }
  };

  $app().innerHTML = `<section class="kaart sessie">${sessieKop(q)}<div id="vraagZone"></div></section>`;
  const zone = document.getElementById("vraagZone");
  if (inh.presentatie && !q.hervat) {
    zone.innerHTML = `<p class="vraagtekst">${esc(inh.vraag)}</p><div id="pres"></div>`;
    await presenteerReeks(inh.presentatie, document.getElementById("pres"));
    zone.innerHTML = `<p class="vraagtekst">${esc(inh.vraag)}</p>${timerHtml()}${antwoordHtml(v)}`;
  } else {
    zone.innerHTML = `${vraagInhoud(v)}${timerHtml()}${antwoordHtml(v)}`;
  }
  bindKeypad("antw");
  const tekstveld = document.querySelector("input#antw");
  if (tekstveld) { tekstveld.focus(); tekstveld.onkeydown = (e) => { if (e.key === "Enter") verstuur(tekstveld.value.trim()); }; }
  const limiet = inh.presentatie && !q.hervat ? v.tijdslimiet_s * 1000 : Math.min(q.resterend_ms, v.tijdslimiet_s * 1000);
  t0 = startTimer(limiet, () => verstuur(inh.antwoordvorm === "keuze" ? null : leesInvoer("antw") || null, true));
  document.querySelectorAll(".optie").forEach((b) => b.onclick = () => { b.classList.add("gekozen"); verstuur(Number(b.dataset.i)); });
  const bev = document.getElementById("bevestig");
  if (bev) bev.onclick = () => { const w = leesInvoer("antw"); if (w) verstuur(w); };
}

function naAntwoord(q, r, timeout) {
  const verder = () => {
    if (r.sessie_klaar) { location.hash = `#/sessie/${q.sessie_id}`; route(); return; }
    const sleutel = `myiq.intro.${q.sessie_id}.${r.volgend_domein}`;
    if (r.volgend_domein_nieuw && INTRO[r.volgend_domein] && !sessionStorage.getItem(sleutel)) {
      sessionStorage.setItem(sleutel, "1");
      return toonIntro(r.volgend_domein, () => toonSessie(q.sessie_id));
    }
    toonSessie(q.sessie_id);
  };
  if (timeout) {
    $app().innerHTML = `<section class="kaart sessie">${sessieKop(q)}${melding("De tijd voor deze vraag is om. Ze telt als fout en wordt apart als ‘tijd op’ geregistreerd.", "info")}<button class="knop" id="ok">Verder</button></section>`;
    document.getElementById("ok").onclick = (e) => { e.target.disabled = true; r.einde_ronde ? toonPauze(q, verder) : verder(); };
    return;
  }
  if (r.einde_ronde && !r.sessie_klaar) return toonPauze(q, verder);
  verder();
}

function toonPauze(q, verder) {
  const ronde = Math.ceil(q.volgnummer / 6);
  $app().innerHTML = `<section class="kaart sessie pauze"><h2>Ronde ${ronde} klaar</h2>
    <p>Neem gerust even pauze. Er loopt nu geen timer.</p>
    <div class="acties"><button class="knop" id="verder">Verder met ronde ${ronde + 1}</button>
    <button class="knop licht" id="stop">Sessie stoppen</button></div>
    <p class="klein muted">Stoppen = de sessie telt niet mee. Getoonde vragen blijven ‘gezien’ en komen nooit terug.</p></section>`;
  document.getElementById("verder").onclick = (e) => { e.target.disabled = true; verder(); };
  document.getElementById("stop").onclick = async () => {
    if (!confirm("Sessie echt stoppen? Ze telt dan niet mee.")) return;
    await api("POST", `/api/sessie/${q.sessie_id}/afbreken`);
    location.hash = "#/";
  };
}

function toonIntro(domein, verder) {
  const I = INTRO[domein], vb = I.voorbeeld;
  $app().innerHTML = `<section class="kaart sessie"><h2>Nieuw onderdeel: ${I.titel}</h2><p>${I.tekst}</p>
    <div class="oefen"><div class="label">Oefenvoorbeeld — telt niet mee</div><p>${vb.opdracht}</p><div id="vbZone"></div></div></section>`;
  const zone = document.getElementById("vbZone");
  const toonInvoer = () => {
    zone.innerHTML += `${keypad("vb")}<div class="acties"><button class="knop" id="vbOk">Controleer</button></div><div id="vbFb"></div>`;
    bindKeypad("vb");
    document.getElementById("vbOk").onclick = () => {
      const goed = leesInvoer("vb") === vb.antwoord;
      document.getElementById("vbFb").innerHTML = melding(goed ? "Juist! Zo werkt het." : `Het juiste antwoord was ${vb.antwoord}.`, goed ? "ok" : "info") +
        `<div class="acties"><button class="knop" id="start">Begin met de echte vragen</button></div>`;
      document.getElementById("start").onclick = (e) => { e.target.disabled = true; verder(); };
    };
  };
  if (vb.codering) {
    zone.innerHTML = `<div class="figuur codering">${Figuren.figuurSvg({ soort: "codering", legende: LEGENDE, reeks: vb.reeks })}</div>`;
    toonInvoer();
  } else {
    zone.innerHTML = `<button class="knop" id="toon">Toon voorbeeldreeks</button>`;
    document.getElementById("toon").onclick = async () => {
      await presenteerReeks({ reeks: vb.reeks, ms_per_teken: 1000, pauze_ms: 250 }, zone);
      zone.innerHTML = ""; toonInvoer();
    };
  }
}

// ---------------------------------------------------------------- resultaat
const STOP = { doellengte: "", bank_uitgeput: "De sessie eindigde vroeger omdat er geen ongeziene vragen meer waren. Daardoor is het interval breder." };

async function toonResultaat(sid) {
  const r = await api("GET", `/api/sessie/${sid}/resultaat`);
  const s = r.sessie, sc = s.score;
  let html = `<section class="kaart hoofd"><div class="label">${s.type === "oefening" ? "Oefensessie — telt niet mee" : `Weeksessie ${s.volgnummer ?? ""}`} · ${datum(s.start)}</div>
    ${scoreHtml(sc, { groot: true })}
    <div class="sub">${r.aantal_juist} van ${r.antwoorden.length} vragen juist. Het 95%-interval ${sc.onder}–${sc.boven} bevat meetfout plus onzekerheid over de normering; de meetmarge voor vergelijking met je andere weken is ${sc.meet_onder}–${sc.meet_boven}.</div>`; // INTERVAL-OK
  if (s.vlaggen.includes("plafond") || s.vlaggen.includes("bodem"))
    html += melding(`Je had alles ${s.vlaggen.includes("plafond") ? "juist" : "fout"}. De test kon je niveau daardoor niet goed bepalen: de schatting is begrensd en het interval is breed.`, "waarschuwing");
  if (STOP[s.stopreden]) html += melding(STOP[s.stopreden], "info");
  if (s.vlaggen.includes("bevat_afgekeurde_vraag")) html += melding("Deze sessie bevatte een vraag die later is afgekeurd. Die vraag telt niet mee; de score is herberekend.", "info");
  if (s.type === "week" && r.lopend_gemiddelde) html += `<div class="vergelijk"><span class="muted">Gewogen gemiddelde na ${r.aantal_weeksessies} weeksessie${r.aantal_weeksessies === 1 ? "" : "s"}:</span> <b>${fmtScore(r.lopend_gemiddelde)}</b></div>`;
  html += `<div class="acties"><a class="knop" href="#/">Naar overzicht</a></div></section>`;
  if (s.inloopfase) html += inloopUitleg();
  if (s.context_onbekend) html += `<p class="muted klein">Context: onbekend (overgeslagen).</p>`;
  else html += `<p class="muted klein">Context: ${contextTekst(s.context)}. Context wordt enkel getoond en verandert de score niet.</p>`;
  html += domeinKaart(r.domeinen, null, "Per domein (deze sessie)");
  html += `<section class="kaart"><h2>Antwoordenoverzicht</h2>
    <p class="klein muted">Bij gegenereerde vragen zie je het juiste antwoord en de uitleg: die vragen zijn uniek en komen nooit terug. Bij handgemaakte vragen tonen we alleen juist/fout, zodat de vraagbank haar waarde houdt (spec 6.4). <span class="muted">De juiste antwoorden tonen we niet voor handvragen.</span></p>
    <ol class="antwoorden">${r.antwoorden.map((a) => `<li class="${a.correct ? "ok" : "nok"}"><span>${a.correct ? "✓" : "✗"}</span> ${esc(a.domein)} <span class="muted">· ${a.responstijd_s} s${a.timeout ? " · tijd op" : ""}${a.afgekeurd ? " · afgekeurd" : ""}</span>${a.uitleg ? `<details class="uitleg-vraag"><summary>uitleg</summary>${a.vraag ? `<div class="klein">${esc(a.vraag)}</div>` : ""}<div class="klein">Juist: <b>${esc(a.juist_antwoord)}</b>. ${esc(a.uitleg)}</div></details>` : ""}</li>`).join("")}</ol></section>`;
  $app().innerHTML = html;
}

function contextTekst(c) {
  if (!c) return "onbekend";
  const d = [];
  if (c.slaap_uren != null) d.push(`slaap ${c.slaap_uren} u`);
  if (c.slaap_kwaliteit) d.push(`slaapkwaliteit ${c.slaap_kwaliteit}/5`);
  if (c.vermoeidheid) d.push(`vermoeidheid ${c.vermoeidheid}/5`);
  if (c.stress) d.push(`stress ${c.stress}/5`);
  if (c.storingen) d.push("storingen");
  if (c.cafeine) d.push(`cafeïne: ${esc(c.cafeine)}`);
  if (c.alcohol) d.push(`alcohol: ${esc(c.alcohol)}`);
  if (c.notities) d.push(`“${esc(c.notities)}”`);
  return d.join(", ") || "onbekend";
}

// ---------------------------------------------------------------- historiek
async function toonHistoriek() {
  const d = await api("GET", `/api/profiel/${state.profielId}/dashboard`);
  const rij = (s) => `<tr><td>${datum(s.start)}</td><td>${s.type === "week" ? `week ${s.volgnummer}${s.inloopfase ? " <span class='tag'>inloop</span>" : ""}` : "oefening"}</td>
    <td><a href="#/resultaat/${s.id}">${fmtScore(s.score)}</a></td><td class="klein">${s.context_onbekend ? "<span class='muted'>onbekend</span>" : contextTekst(s.context)}</td><td>${s.aantal_vragen ?? (s.is_demo ? "demo" : "")}</td></tr>`;
  const alle = [...d.sessies, ...d.oefensessies].sort((a, b) => a.start.localeCompare(b.start));
  const base = `/api/profiel/${state.profielId}/export?formaat=`;
  $app().innerHTML = `<section class="kaart"><h1>Historiek</h1>
    ${alle.length ? `<div class="tabelwrap"><table><thead><tr><th>Datum</th><th>Type</th><th>Schatting (95%-interval)</th><th>Context</th><th>Vragen</th></tr></thead><tbody>${alle.map(rij).join("")}</tbody></table></div>` : `<p class="muted">Nog geen sessies.</p>`}
    <h2>Exporteren</h2><p class="klein muted">Je data is van jou. Markdown past rechtstreeks in je Obsidian-vault.</p>
    <div class="acties"><a class="knop licht" href="${base}csv" download>CSV</a><a class="knop licht" href="${base}json" download>JSON</a><a class="knop licht" href="${base}md" download>Markdown</a></div></section>`;
}

// ---------------------------------------------------------------- uitleg
function toonUitleg() {
  const i = state.info || {};
  $app().innerHTML = `<section class="kaart tekst"><h1>Hoe MyIQ rekent — eerlijk uitgelegd</h1>
  <h2>1. Elke score is een schatting met foutmarge</h2>
  <p>IQ is geschaald met gemiddelde 100 en standaardafwijking 15. Ook professionele tests geven een interval, geen exact punt. MyIQ toont daarom altijd een 95%-interval.</p>
  <h2>2. Adaptief testen (IRT)</h2>
  <p>Elke vraag heeft een moeilijkheid (b) en een onderscheidend vermogen (a). De kans op een juist antwoord volgt het 2PL-model, met bij meerkeuzevragen een vaste gokkans (1 gedeeld door het aantal opties). Na elk antwoord wordt je niveau opnieuw geschat en kiest de app de vraag die op dat niveau het meeste informatie geeft. Elke sessie heeft een vaste lengte en evenveel vragen per domein, zodat sessies vergelijkbaar blijven.</p>
  <h2>3. Waar komt de moeilijkheid vandaan?</h2>
  <p>De moeilijkheid van de vragen is <b>geschat</b> (door de maker, een AI of de regels van een generator), niet gemeten bij een normgroep. Onderzoek naar het voorspellen van vraagmoeilijkheid zonder testdata vindt correlaties van ongeveer 0,3 tot 0,8 met de echte moeilijkheid. MyIQ rekent die onzekerheid mee, op twee manieren:</p>
  <ul><li><b>Per vraag</b> (de ene te zwaar, de andere te licht geschat): elke vraag telt met een ‘vervaagde’ kanscurve (verwachte responsfunctie, Mislevy e.a. 1994). Een onzekere vraag levert daardoor minder informatie en het interval wordt eerlijk breder. Deze fout middelt uit over vragen en weken.</li>
  <li><b>Voor de hele schaal</b> (alle vragen samen te makkelijk of te moeilijk): dat verschuift je hele niveau en middelt niet uit, ook niet na veel weken. Daarom bevat het 95%-interval bovenaan een vaste extra onzekerheid van ±5 punten (1 SD). Voor je trend en weekvergelijking speelt die verschuiving geen rol.</li></ul>
  <p>Echt kalibreren kan pas met antwoorden van honderden mensen per vraag. Met één of enkele gebruikers blijft het absolute niveau dus een geschatte bandbreedte.</p>
  <h2>4. Van sessies naar één gemiddelde</h2>
  <p>Je lopende resultaat is een precisie-gewogen gemiddelde: preciezere sessies wegen zwaarder. Oudere sessies wegen iets minder (ruimte voor echte verandering, ${i.drift_sd_per_jaar ?? 0.15} SD per jaar).</p>
  <h2>5. Oefeneffect en inloopfase</h2>
  <p>Wie een test herhaalt, scoort de tweede en derde keer gemiddeld hoger, ook met nieuwe vragen (±4 punten). Die winst is vertrouwdheid met het format, geen echte IQ-stijging. De eerste drie sessies krijgen daarom extra onzekerheid en wegen minder. We trekken niets af van je score: we tonen het effect en wegen het lager. Na de inloopfase meet MyIQ dus je <i>geoefende</i> niveau; een eerste afname van een klassieke test valt gemiddeld enkele punten lager uit.</p>
  <h2>6. Trend</h2>
  <p>Een stijging of daling wordt pas getoond als ze groter is dan wat toeval kan verklaren (95%), en pas vanaf 4 weeksessies. Anders: ‘stabiel binnen de meetfout’.</p>
  <h2>7. Domeinen</h2>
  <p>Per domein zijn er maar enkele vragen per sessie, dus domeinscores zijn veel minder precies dan je totaal. Verschillen binnen de meetfout tonen we als ‘geen betekenisvol verschil’. Verbaal begrip is taal- en opleidingsgebonden. Verwerkingssnelheid wordt apart getoond en telt niet mee in je totaal.</p>
  <h2>8. Context</h2>
  <p>Slaap, vermoeidheid en stress beïnvloeden je prestatie. Je context wordt bij elke sessie bewaard en getoond, maar verandert de berekening nooit.</p>
  <h2>9. Nooit dezelfde vraag</h2>
  <p>Een vraag die je één keer zag (ook in een oefensessie of afgebroken sessie), krijg je nooit meer. Zo meet de app redeneren en niet geheugen.</p>
  <h2>10. Privacy</h2>
  <p>Alle gegevens staan in een lokale database op je eigen server. Geen cloud, geen tracking, geen advertenties. Exporteren en volledig verwijderen kan altijd via Instellingen.</p>
  <p class="klein muted">Meer detail en simulatiecijfers: docs/meetmodel.md en docs/simulatie-checkpoint2.md in de code.</p></section>`;
}

// ---------------------------------------------------------------- instellingen
async function toonInstellingen(nieuw) {
  const p = huidigProfiel();
  const nieuwForm = `<section class="kaart"><h2>Nieuw profiel</h2><form id="nieuwProfiel">
    <label class="veld">Naam <input name="naam" required maxlength="60" value="${esc((state.info && state.info.gebruiker && state.info.gebruiker.naam) || "")}"></label>
    <label class="veld">Geboortejaar (voor latere leeftijdsnormering) <input name="geboortejaar" type="number" min="1900" max="2026" inputmode="numeric"></label>
    <p class="klein muted">Bedoeld voor volwassenen. Voor kinderen zijn aparte normen nodig (buiten v1).</p>
    <button class="knop">Aanmaken</button></form></section>`;
  if (nieuw || !p) {
    $app().innerHTML = nieuwForm;
  } else {
    $app().innerHTML = `<section class="kaart"><h1>Instellingen — ${esc(p.naam)}</h1>${p.is_demo ? melding("Dit is het demo-profiel.", "demo") : ""}
      <form id="inst">
        <label class="veld">Naam <input name="naam" value="${esc(p.naam)}" maxlength="60"></label>
        <label class="veld">Geboortejaar <input name="geboortejaar" type="number" value="${p.geboortejaar ?? ""}" min="1900" max="2026"></label>
        <label class="veld">Sessielengte <select name="sessielengte">${[[24, "24 vragen (±15 min)"], [36, "36 vragen (±20 min, aanbevolen)"], [48, "48 vragen (±25 min)"]].map(([v, t]) => `<option value="${v}" ${p.sessielengte === v ? "selected" : ""}>${t}</option>`).join("")}</select></label>
        <p class="klein muted">Langere sessies geven een smaller interval maar gebruiken de vraagbank sneller op. Wijzig dit liefst niet tussen weken door.</p>
        <label class="veld">Wekelijkse herinnering in de app vanaf <select name="herinnering_dag"><option value="">geen</option>${DAGEN.map((d, i) => `<option value="${i}" ${p.herinnering_dag === i ? "selected" : ""}>${d}</option>`).join("")}</select></label>
        <label class="veld">Taal <select disabled><option>Nederlands</option></select></label>
        <button class="knop">Opslaan</button> <span id="opgeslagen" class="muted"></span>
      </form></section>
      <section class="kaart"><h2>Privacy</h2><p>Exporteer al je gegevens of verwijder dit profiel volledig (sessies, antwoorden, gezien-lijst en scores).</p>
        <div class="acties"><a class="knop licht" href="#/historiek">Exporteren</a></div>
        <details><summary class="gevaar">Profiel volledig verwijderen…</summary>
        <p>Typ <b>VERWIJDER</b> om ${esc(p.naam)} en alle bijhorende gegevens definitief te wissen. Dit kan niet ongedaan worden.</p>
        <input id="bevestig" autocomplete="off"> <button class="knop gevaar" id="wis">Definitief verwijderen</button><div id="wisFb"></div></details></section>
      ${nieuwForm}`;
    document.getElementById("inst").onsubmit = async (e) => {
      e.preventDefault();
      const f = new FormData(e.target);
      await api("PATCH", `/api/profiel/${p.id}`, { naam: f.get("naam"), geboortejaar: f.get("geboortejaar") || null, sessielengte: Number(f.get("sessielengte")), herinnering_dag: f.get("herinnering_dag") === "" ? null : Number(f.get("herinnering_dag")) });
      await laadProfielen(); kop();
      document.getElementById("opgeslagen").textContent = "Opgeslagen.";
    };
    document.getElementById("wis").onclick = async () => {
      try {
        const r = await api("DELETE", `/api/profiel/${p.id}`, { bevestig: document.getElementById("bevestig").value.trim() });
        localStorage.removeItem("myiq.profiel");
        await laadProfielen();
        $app().innerHTML = melding(`Profiel verwijderd (${r.sessies} sessies, ${r.antwoorden} antwoorden).`, "ok") + `<a class="knop" href="#/">Verder</a>`;
        kop();
      } catch (err) { document.getElementById("wisFb").innerHTML = melding(esc(err.message), "fout"); }
    };
  }
  document.getElementById("nieuwProfiel").onsubmit = async (e) => {
    e.preventDefault();
    const f = new FormData(e.target);
    try {
      const np = await api("POST", "/api/profielen", { naam: f.get("naam"), geboortejaar: f.get("geboortejaar") || null });
      state.profielId = np.id; localStorage.setItem("myiq.profiel", np.id);
      await laadProfielen(); location.hash = "#/";
    } catch (err) { e.target.insertAdjacentHTML("afterbegin", melding(esc(err.message), "fout")); }
  };
}

// ---------------------------------------------------------------- beheer
const beheerState = { domein: "", status: "", bron: "", pagina: 0, zoek: "" };
async function toonBeheer() {
  const r = await api("GET", "/api/beheer/vragen");
  const f = beheerState;
  const gefilterd = r.vragen.filter((q) => (!f.domein || q.domein === f.domein) && (!f.status || q.status === f.status) &&
    (!f.bron || q.bron.soort === f.bron) && (!f.zoek || q.id.toLowerCase().includes(f.zoek.toLowerCase()) || (q.vraag || "").toLowerCase().includes(f.zoek.toLowerCase())));
  const PER = 50, n = gefilterd.length, pag = Math.min(f.pagina, Math.max(0, Math.ceil(n / PER) - 1));
  const zicht = gefilterd.slice(pag * PER, pag * PER + PER);
  const tel = {};
  for (const q of r.vragen) { const k = `${q.domein}|${q.status}`; tel[k] = (tel[k] || 0) + 1; }
  const telRij = Object.keys(DOMEIN_KORT).map((d) => `<span class="chip">${DOMEIN_KORT[d]}: ${tel[`${d}|actief`] || 0} actief${tel[`${d}|afgekeurd`] ? `, ${tel[`${d}|afgekeurd`]} afgekeurd` : ""}</span>`).join(" ");
  const rows = zicht.map((q) => `<tr class="st-${q.status}"><td><b>${esc(q.id)}</b><br><span class="klein muted">${esc(q.type)}</span></td>
    <td>${DOMEIN_KORT[q.domein]}${q.taalgebonden ? " <span class='tag'>taal</span>" : ""}</td><td>${q.a.toFixed(2)}</td><td>${q.b.toFixed(2)}</td><td>${q.c ? q.c.toFixed(2) : "0"}</td>
    <td>${q.getoond}</td><td>${q.p_waarde ?? "—"}</td>
    <td><select data-id="${esc(q.id)}">${["actief", "gepauzeerd", "afgekeurd"].map((s) => `<option ${q.status === s ? "selected" : ""}>${s}</option>`).join("")}</select></td>
    <td><details data-preview="${esc(q.id)}"><summary>bekijk</summary><div class="beheer-preview"></div></details></td></tr>`).join("");
  const sel = (naam, opts) => `<select data-filter="${naam}"><option value="">alle</option>${opts.map(([v, t]) => `<option value="${v}" ${f[naam] === v ? "selected" : ""}>${t}</option>`).join("")}</select>`;
  $app().innerHTML = `<section class="kaart"><h1>Vraagbank (${r.vragen.length})</h1>
    ${melding("Alleen voor de eigenaar: hier zijn de juiste antwoorden zichtbaar. Doe dit niet vlak voor een eigen sessie. a- en b-waarden zijn aannames, niet gekalibreerd.", "waarschuwing")}
    <p>${telRij}</p>
    <p class="klein muted">Afkeuren = de vraag telt niet meer mee; sessies waarin ze voorkwam worden gemarkeerd en herberekend. Pauzeren = niet meer kiezen, bestaande scores blijven.</p>
    <div class="filters">Domein ${sel("domein", Object.entries(DOMEIN_KORT))} Status ${sel("status", [["actief", "actief"], ["gepauzeerd", "gepauzeerd"], ["afgekeurd", "afgekeurd"]])}
      Bron ${sel("bron", [["handmatig", "handmatig"], ["generator", "generator"]])} <input id="zoek" placeholder="zoek id of tekst" value="${esc(f.zoek)}"></div>
    <p class="klein muted">${n} vragen · pagina ${pag + 1} van ${Math.max(1, Math.ceil(n / PER))}
      <button class="knop klein licht" id="vorige" ${pag === 0 ? "disabled" : ""}>‹</button> <button class="knop klein licht" id="volgende" ${(pag + 1) * PER >= n ? "disabled" : ""}>›</button></p>
    <div class="tabelwrap"><table class="beheer"><thead><tr><th>ID</th><th>Domein</th><th>a</th><th>b</th><th>c</th><th>getoond</th><th>p juist</th><th>status</th><th></th></tr></thead><tbody>${rows}</tbody></table></div></section>`;
  const byId = Object.fromEntries(r.vragen.map((q) => [q.id, q]));
  document.querySelectorAll("details[data-preview]").forEach((d) => d.addEventListener("toggle", () => {
    const box = d.querySelector(".beheer-preview");
    if (!d.open || box.innerHTML) return;
    const q = byId[d.dataset.preview];
    box.innerHTML = `${vraagInhoud({ inhoud: q.inhoud })}${q.inhoud.opties ? `<ol type="A">${q.inhoud.opties.map((o, i) => `<li class="${i === q.sleutel.juist ? "juist" : ""}">${q.inhoud.opties_zijn_figuren ? Figuren.optieSvg(o) : esc(o)}</li>`).join("")}</ol>` : `<p>Antwoord: <b>${esc(q.sleutel.juist)}</b></p>`}
      ${q.inhoud.presentatie ? `<p>Reeks: ${q.inhoud.presentatie.reeks.map(esc).join(" ")}</p>` : ""}<p class="klein">${esc(q.uitleg || "")}</p>
      <p class="klein muted">Bron: ${esc(q.bron.soort)}${q.bron.generator ? ` — ${esc(q.bron.generator)}` : ""}${q.bron.validatie ? ` · validatie: ${esc(q.bron.validatie.methode)}` : ""}</p>`;
  }));
  document.querySelectorAll("select[data-filter]").forEach((s) => s.onchange = () => { f[s.dataset.filter] = s.value; f.pagina = 0; toonBeheer(); });
  document.getElementById("zoek").onchange = (e) => { f.zoek = e.target.value.trim(); f.pagina = 0; toonBeheer(); };
  document.getElementById("vorige").onclick = () => { f.pagina = pag - 1; toonBeheer(); };
  document.getElementById("volgende").onclick = () => { f.pagina = pag + 1; toonBeheer(); };
  document.querySelectorAll("select[data-id]").forEach((s) => s.onchange = async () => {
    const res = await api("POST", `/api/beheer/vraag/${s.dataset.id}/status`, { status: s.value });
    if (res.herberekende_sessies.length) alert(`${res.herberekende_sessies.length} sessie(s) herberekend.`);
    toonBeheer();
  });
}

// ---------------------------------------------------------------- start
window.addEventListener("hashchange", route);
(async () => {
  try {
    state.info = await api("GET", "/api/info");
    await laadProfielen();
  } catch (e) { $app().innerHTML = melding(e.status === 403 ? esc(e.message) : "Kan de server niet bereiken.", "fout"); return; }
  route();
})();
