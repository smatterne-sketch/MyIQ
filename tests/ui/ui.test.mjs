// UI-test (headless Chrome): demo-dashboard + volledige sessie doorklikken + eerlijkheidscontrole.
// Gebruik: CHROME=/pad/naar/chrome node ui.test.mjs   (standaard /tmp/chrome.sh)
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import puppeteer from "puppeteer-core";

const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "../..");
const OUT = process.env.UI_OUT || path.join(ROOT, "tests/ui/out");
fs.mkdirSync(OUT, { recursive: true });
const PORT = 8000 + Math.floor(Math.random() * 900);
const DB = path.join(fs.mkdtempSync(path.join(os.tmpdir(), "myiq-ui-")), "ui.db");
const BASE = `http://127.0.0.1:${PORT}`;
let failures = 0, passes = 0;
const ok = (cond, msg) => { if (cond) { passes++; console.log("  ✓", msg); } else { failures++; console.log("  ✗", msg); } };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const srv = spawn("python3", ["-m", "iqmeter.server"], { cwd: ROOT, env: { ...process.env, MYIQ_DB: DB, MYIQ_PORT: String(PORT) }, stdio: ["ignore", "inherit", "inherit"] });
for (let i = 0; i < 150; i++) { try { await fetch(`${BASE}/gezond`); break; } catch { await sleep(200); } }

const browser = await puppeteer.launch({ executablePath: process.env.CHROME || "/tmp/chrome.sh", headless: true, args: ["--no-sandbox"] });
const page = await browser.newPage();
// zoals in productie: alles via Tailscale, eerste gebruiker = eigenaar
await page.setExtraHTTPHeaders({ "Tailscale-User-Login": "sven@example.com" });
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });

async function auditText(label) {
  const r = await page.evaluate(() => {
    const txt = document.body.innerText;
    const claims = [...txt.matchAll(/offici[eë]+le?\s+IQ[^\n]{0,0}/gi)].map((m) => txt.slice(Math.max(0, m.index - 30), m.index + 15));
    const badClaims = claims.filter((c) => !/(geen|niet|nooit)[^.]{0,25}offici/i.test(c));
    const scores = [...document.querySelectorAll(".score")];
    const naked = scores.filter((s) => !s.querySelector(".score-int") && !s.textContent.includes("nog geen"));
    return { badClaims, naked: naked.length, scores: scores.length };
  });
  ok(r.badClaims.length === 0, `${label}: geen 'officieel IQ'-claim ${r.badClaims.join(" | ")}`);
  ok(r.naked === 0, `${label}: elke score heeft een interval (${r.scores} scores)`);
}

try {
  // ---------- 1. demo-dashboard op drie toestellen
  for (const [naam, vp] of [["smartphone", { width: 390, height: 844, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }], ["ipad", { width: 820, height: 1180, isMobile: true, hasTouch: true }], ["laptop", { width: 1366, height: 900 }]]) {
    await page.setViewport(vp);
    await page.goto(BASE + "/#/", { waitUntil: "networkidle0" });
    if (naam === "smartphone") {
      // nieuwe gebruiker zonder eigen profiel: welkomscherm; demo kiezen in de profielkeuze
      await page.waitForFunction(() => /Welkom/.test(document.body.innerText), { timeout: 10000 });
      ok(true, "nieuwe gebruiker krijgt welkomscherm");
      const demoId = await page.$$eval("#profielSelect option", (os) => (os.find((o) => /demo/.test(o.textContent)) || {}).value);
      await page.select("#profielSelect", demoId);
    }
    await page.waitForSelector(".kaart.hoofd");
    const t = await page.$eval(".kaart.hoofd", (e) => e.innerText);
    if (naam === "smartphone") {
      console.log("Demo-dashboard");
      ok(/114/.test(t) && /103–125/.test(t) && /meetmarge ±5/.test(t), "demo: 114, 95%-interval 103–125, meetmarge ±5");
      ok(/4 weeksessies/.test(t) && /stabiel binnen de meetfout/.test(t), "demo: 4 sessies, trend stabiel binnen de meetfout");
      ok((await page.$$(".grafiek circle.punt")).length === 4 && (await page.$$(".grafiek circle.punt.open")).length === 3, "grafiek: 4 punten, 3 als inloopfase");
      ok((await page.$$(".grafiek .ibalk")).length >= 4, "grafiek: intervalbalken aanwezig");
      const dom = await page.$eval(".dom-rij", (e) => e.innerText);
      ok(/118/.test(dom) && /geen betekenisvol verschil/.test(dom), "domeinprofiel: vloeibaar 118, binnen meetfout");
      ok(await page.$eval("body", (b) => /verschillen tussen domeinen vallen binnen de onzekerheid/i.test(b.innerText)), "domeinprofiel: eerlijke samenvatting");
      ok(await page.$eval("body", (b) => /Demo-profiel met fictieve gegevens/.test(b.innerText)), "demo-label zichtbaar");
      await auditText("dashboard");
    }
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
    ok(!overflow, `${naam}: geen horizontale overloop`);
    await page.screenshot({ path: path.join(OUT, `dashboard-demo-${naam}.png`), fullPage: true });
  }

  // ---------- 2. eigen profiel + volledige weeksessie op smartphone
  console.log("Weeksessie doorklikken (smartphone)");
  await page.setViewport({ width: 390, height: 844, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
  await page.goto(BASE + "/#/instellingen/nieuw", { waitUntil: "networkidle0" });
  await page.type("#nieuwProfiel input[name=naam]", "Testpersoon");
  await page.type("#nieuwProfiel input[name=geboortejaar]", "1979");
  await page.click("#nieuwProfiel button");
  await page.waitForSelector("#startActies a.knop");
  await page.click("#startActies a.knop");
  await page.waitForSelector("#ctx");
  await page.type("input[name=slaap_uren]", "7");
  await page.click("input[name=vermoeidheid][value='2'] + span");
  await page.screenshot({ path: path.join(OUT, "context-smartphone.png"), fullPage: true });
  await page.click("#ctx button[type=submit]");

  const vraagNrs = new Set();
  let beantwoord = 0, pauzes = 0, intros = 0, shots = new Set(), maxSteps = 400;
  while (maxSteps-- > 0) {
   try {
    await sleep(120);
    const h = await page.evaluate(() => location.hash);
    if (h.startsWith("#/resultaat")) break;
    if (await page.$("#verder:not([disabled])")) {
      pauzes++; if (pauzes === 1) await page.screenshot({ path: path.join(OUT, "pauze-smartphone.png") });
      await page.click("#verder").catch(() => {}); await page.waitForFunction(() => !document.querySelector("#verder"), { timeout: 10000 }).catch(() => {}); continue;
    }
    if (await page.$(".oefen")) {
      intros++;
      if (await page.$("#toon")) { await page.click("#toon"); await page.waitForSelector("#vbOk", { timeout: 15000 }); }
      for (const d of (await page.$eval(".oefen p", (e) => e.innerText)).includes("cijfers in dezelfde") ? "417" : "146") await page.click(`.keypad button[data-k="${d}"]`);
      await page.click("#vbOk"); await page.waitForSelector("#start"); await page.click("#start");
      await page.waitForFunction(() => !document.querySelector(".oefen"), { timeout: 10000 }); continue;
    }
    if (await page.$("#ok:not([disabled])")) { await page.click("#ok").catch(() => {}); await sleep(300); continue; }
    const opt = await page.$$(".optie");
    const kp = await page.$(".keypad");
    const txt = await page.$("input#antw");
    const dom = await page.$eval(".sessiekop .chip", (e) => e.textContent).catch(() => null);
    const nr = await page.$eval(".sessiekop-rij .muted", (e) => (e.textContent.match(/Vraag (\d+)/) || [])[1]).catch(() => null);
    if (nr && (opt.length || kp || txt)) vraagNrs.add(nr);
    if (dom && (opt.length || kp || txt) && !shots.has(dom)) { shots.add(dom); await page.screenshot({ path: path.join(OUT, `vraag-${dom.replace(/\W+/g, "_")}.png`), fullPage: true }); }
    if (opt.length) { await opt[beantwoord % opt.length].click(); beantwoord++; await page.waitForFunction(() => !document.querySelector(".optie.gekozen") || location.hash.startsWith("#/resultaat"), { timeout: 10000 }).catch(() => {}); continue; }
    if (txt) { await txt.type("13ABC"); await page.keyboard.press("Enter"); beantwoord++; await sleep(300); continue; }
    if (kp) { await page.click('.keypad button[data-k="1"]'); await page.click('.keypad button[data-k="0"]'); await page.click("#bevestig"); beantwoord++; await sleep(300); continue; }
    await sleep(400); // presentatie werkgeheugen loopt
   } catch (e) {
    // schermovergang tijdens een klik (element vervangen): gewoon opnieuw kijken
    if (/detached|not clickable|No element found|Execution context/.test(e.message)) { await sleep(300); continue; }
    throw e;
   }
  }
  ok(vraagNrs.size === 36, `36 verschillende vragen beantwoord via de UI (${vraagNrs.size})`);
  ok(pauzes >= 5, `pauzescherm na elke ronde (${pauzes})`);
  ok(intros === 2, `instructie + oefenvoorbeeld voor werkgeheugen en snelheid (${intros})`);

  await page.waitForSelector(".kaart.hoofd");
  const res = await page.$eval("main", (e) => e.innerText);
  ok(/95%-interval/.test(res), "resultaat: 95%-interval getoond");
  ok(/Inloopfase/.test(res), "resultaat: inloopfase uitgelegd");
  ok(!/geen ongeziene vragen meer/.test(res), "resultaat: volledige sessie (bank niet op)");
  ok((await page.$$(".antwoorden li")).length === 36, "antwoordenoverzicht: 36 regels");
  ok((await page.$$(".uitleg-vraag")).length >= 20, `uitleg bij gegenereerde vragen (${(await page.$$(".uitleg-vraag")).length})`);
  ok(/De juiste antwoorden tonen we niet voor handvragen/.test(res), "resultaat: uitleg waarom handvragen geen antwoord tonen");
  ok(/Context: slaap 7 u, vermoeidheid 2\/5/.test(res), "resultaat: context getoond");
  await auditText("resultaat");
  await page.screenshot({ path: path.join(OUT, "resultaat-smartphone.png"), fullPage: true });

  // ---------- 3. geen herhaling: geen tweede sessie mogelijk
  await page.evaluate(() => { location.hash = "#/"; });
  await page.waitForFunction(() => /Geschatte IQ-bandbreedte/i.test(document.body.innerText), { timeout: 10000 });
  const dash = await page.$eval("main", (e) => e.innerText);
  ok(/deze week gedaan/.test(dash), "dashboard: weeksessie gedaan, oefensessie aangeboden");
  ok(/1 weeksessie/.test(dash), "dashboard: 1 weeksessie in het gemiddelde");
  await auditText("dashboard eigen profiel");
  await page.screenshot({ path: path.join(OUT, "dashboard-na-sessie-smartphone.png"), fullPage: true });

  // ---------- 4. historiek + export, uitleg, beheer
  await page.goto(BASE + "/#/historiek", { waitUntil: "networkidle0" });
  await page.waitForSelector("table");
  const links = await page.$$eval(".acties a[download]", (as) => as.map((a) => a.href));
  for (const l of links) { const r = await fetch(l); ok(r.status === 200 && (await r.text()).length > 50, `export ${l.split("=").pop()} werkt`); }
  await page.goto(BASE + "/#/uitleg", { waitUntil: "networkidle0" }); await auditText("uitleg");
  await page.goto(BASE + "/#/beheer", { waitUntil: "networkidle0" }); await page.waitForSelector("table.beheer");
  ok((await page.$$("table.beheer tbody tr")).length === 50, "beheer: gepagineerd (50 per pagina)");
  ok(Number(((await page.$eval("h1", (e) => e.textContent)).match(/\((\d+)\)/) || [])[1]) > 3000, "beheer: vraagbank v1.1 > 3000 vragen");
  await page.click("details[data-preview] summary"); await sleep(200);
  ok((await page.$eval(".beheer-preview", (e) => e.innerHTML.length)) > 50, "beheer: voorbeeld laadt bij openen");
  await page.setViewport({ width: 1366, height: 900 });
  await page.screenshot({ path: path.join(OUT, "beheer-laptop.png"), fullPage: false });
  // ---------- 5. tweede gebruiker (Tailscale-login): ziet niets van de eerste
  console.log("Tweede gebruiker");
  await page.setExtraHTTPHeaders({ "Tailscale-User-Login": "petra@example.com" });
  await page.evaluate(() => localStorage.clear());
  await page.goto(BASE + "/?herlaad=petra#/", { waitUntil: "networkidle0" });
  await page.waitForFunction(() => /Welkom/.test(document.body.innerText), { timeout: 10000 });
  const opties = await page.$$eval("#profielSelect option", (os) => os.map((o) => o.textContent));
  ok(!opties.some((o) => /Testpersoon/.test(o)), `tweede gebruiker ziet het profiel van de eerste niet (${opties.join(", ")})`);
  ok(/Je resultaten zijn alleen zichtbaar voor jou/.test(await page.$eval("main", (e) => e.innerText)), "welkomscherm legt privacy uit");
  ok((await page.$$("a[href='#/beheer']")).length === 0, "tweede gebruiker heeft geen vraagbank-beheer");
  await page.screenshot({ path: path.join(OUT, "welkom-tweede-gebruiker.png") });
  ok(errors.length === 0, `geen JS-fouten in de console ${errors.join(" | ")}`);
} catch (e) {
  failures++; console.error("TEST AFGEBROKEN:", e);
  await page.screenshot({ path: path.join(OUT, "fout.png"), fullPage: true }).catch(() => {});
} finally {
  await browser.close(); srv.kill();
}
console.log(`\n${passes} geslaagd, ${failures} gefaald. Screenshots: ${OUT}`);
process.exit(failures ? 1 : 0);
