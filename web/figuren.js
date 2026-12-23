// Tekent vraagfiguren als inline SVG (matrices, blokfiguren, codering). Geen externe bronnen.
(function () {
  const FILL = { zwart: "#1d1d1f", grijs: "#9a9aa0", wit: "#ffffff" };
  const STROKE = "#1d1d1f";

  function poly(points) { return points.map((p) => p.map((x) => x.toFixed(2)).join(",")).join(" "); }

  function star(cx, cy, r) {
    const pts = [];
    for (let i = 0; i < 10; i++) {
      const rr = i % 2 === 0 ? r : r * 0.45;
      const a = -Math.PI / 2 + (i * Math.PI) / 5;
      pts.push([cx + rr * Math.cos(a), cy + rr * Math.sin(a)]);
    }
    return pts;
  }

  // Eén vorm, gecentreerd op (cx, cy) met "straal" r
  function shape(v, vul, rot, cx, cy, r) {
    const fill = FILL[vul] || FILL.zwart;
    const common = `fill="${fill}" stroke="${STROKE}" stroke-width="${Math.max(1.5, r * 0.08).toFixed(2)}" stroke-linejoin="round"`;
    const tr = rot ? ` transform="rotate(${rot} ${cx.toFixed(2)} ${cy.toFixed(2)})"` : "";
    switch (v) {
      case "cirkel": return `<circle cx="${cx}" cy="${cy}" r="${(r * 0.85).toFixed(2)}" ${common}/>`;
      case "vierkant": { const s = r * 1.5; return `<rect x="${(cx - s / 2).toFixed(2)}" y="${(cy - s / 2).toFixed(2)}" width="${s.toFixed(2)}" height="${s.toFixed(2)}" ${common}${tr}/>`; }
      case "driehoek": return `<polygon points="${poly([[cx, cy - r], [cx + r * 0.95, cy + r * 0.75], [cx - r * 0.95, cy + r * 0.75]])}" ${common}${tr}/>`;
      case "ruit": return `<polygon points="${poly([[cx, cy - r], [cx + r * 0.75, cy], [cx, cy + r], [cx - r * 0.75, cy]])}" ${common}${tr}/>`;
      case "ster": return `<polygon points="${poly(star(cx, cy, r))}" ${common}${tr}/>`;
      case "kruis": { const w = r * 0.38; return `<polygon points="${poly([[cx - w, cy - r], [cx + w, cy - r], [cx + w, cy - w], [cx + r, cy - w], [cx + r, cy + w], [cx + w, cy + w], [cx + w, cy + r], [cx - w, cy + r], [cx - w, cy + w], [cx - r, cy + w], [cx - r, cy - w], [cx - w, cy - w]])}" ${common}${tr}/>`; }
      case "pijl": { // wijst omhoog bij rot 0
        const pts = [[cx, cy - r], [cx + r * 0.8, cy - r * 0.1], [cx + r * 0.3, cy - r * 0.1], [cx + r * 0.3, cy + r], [cx - r * 0.3, cy + r], [cx - r * 0.3, cy - r * 0.1], [cx - r * 0.8, cy - r * 0.1]];
        return `<polygon points="${poly(pts)}" ${common}${tr}/>`;
      }
      default: return `<circle cx="${cx}" cy="${cy}" r="${r * 0.3}" fill="red"/>`;
    }
  }

  // Inhoud van één matrixvak in een vak van size x size op (x, y)
  function cellContent(cel, x, y, size) {
    if (!cel) return `<text x="${x + size / 2}" y="${y + size / 2}" font-size="${size * 0.5}" text-anchor="middle" dominant-baseline="central" fill="#6b6b70" font-family="sans-serif">?</text>`;
    let out = "";
    for (const f of cel.vormen) {
      const n = f.n || 1;
      const pos = [];
      if (n === 1) pos.push([0.5, 0.5]);
      else if (n === 2) pos.push([0.3, 0.5], [0.7, 0.5]);
      else if (n === 3) pos.push([0.5, 0.3], [0.28, 0.7], [0.72, 0.7]);
      else for (let i = 0; i < n; i++) pos.push([0.3 + 0.4 * (i % 2), 0.3 + 0.4 * Math.floor(i / 2)]);
      const r = size * (n === 1 ? 0.3 : n === 2 ? 0.17 : 0.15);
      for (const [px, py] of pos) out += shape(f.v, f.vul, f.rot || 0, x + px * size, y + py * size, r);
    }
    return out;
  }

  function cellSvg(cel, size = 90) {
    return `<svg viewBox="0 0 ${size} ${size}" width="100%" role="img" aria-label="figuur" class="fig">${cellContent(cel, 0, 0, size)}</svg>`;
  }

  function matrixSvg(fig) {
    const s = 90, g = 6, W = s * 3 + g * 4;
    let out = `<svg viewBox="0 0 ${W} ${W}" class="fig fig-matrix" role="img" aria-label="3 bij 3 patroon met één ontbrekend vak">`;
    out += `<rect x="0" y="0" width="${W}" height="${W}" rx="8" fill="#f4f4f6"/>`;
    fig.cellen.forEach((c, i) => {
      const x = g + (i % 3) * (s + g), y = g + Math.floor(i / 3) * (s + g);
      out += `<rect x="${x}" y="${y}" width="${s}" height="${s}" rx="6" fill="#fff" stroke="${c ? "#d0d0d5" : "#1d1d1f"}" stroke-width="${c ? 1 : 2}" ${c ? "" : 'stroke-dasharray="6 4"'}/>`;
      out += cellContent(c, x, y, s);
    });
    return out + "</svg>";
  }

  // Vaste rastergrootte (min. 4) zodat alle opties op dezelfde schaal staan: geen visuele hint via grootte.
  function blokkenSvg(fig, maxCell = 26) {
    const cells = fig.blokken;
    const rows = Math.max(...cells.map((c) => c[0])) + 1, cols = Math.max(...cells.map((c) => c[1])) + 1;
    const n = Math.max(rows, cols, 4), cs = maxCell, pad = 6;
    const W = n * cs + pad * 2;
    const ox = pad + ((n - cols) * cs) / 2, oy = pad + ((n - rows) * cs) / 2;
    let out = `<svg viewBox="0 0 ${W} ${W}" class="fig fig-blok" role="img" aria-label="blokfiguur">`;
    for (const [r, c] of cells) out += `<rect x="${ox + c * cs}" y="${oy + r * cs}" width="${cs}" height="${cs}" fill="#2b5cab" stroke="#fff" stroke-width="2"/>`;
    return out + "</svg>";
  }

  function coderingSvg(fig) {
    const n = fig.legende.length, w = 54;
    let leg = `<svg viewBox="0 0 ${n * w} 82" class="fig fig-legende" role="img" aria-label="legende symbool naar cijfer">`;
    fig.legende.forEach((l, i) => {
      leg += `<rect x="${i * w + 2}" y="2" width="${w - 4}" height="78" rx="6" fill="#fff" stroke="#c9c9cf"/>`;
      leg += shape(l.v, "zwart", 0, i * w + w / 2, 26, 15);
      leg += `<text x="${i * w + w / 2}" y="66" font-size="22" text-anchor="middle" font-family="sans-serif" font-weight="700" fill="#1d1d1f">${l.cijfer}</text>`;
    });
    leg += "</svg>";
    const m = fig.reeks.length, w2 = 48;
    let seq = `<svg viewBox="0 0 ${m * w2} 56" class="fig fig-reeks" role="img" aria-label="reeks symbolen">`;
    fig.reeks.forEach((v, i) => { seq += `<rect x="${i * w2 + 2}" y="2" width="${w2 - 4}" height="52" rx="6" fill="#fff8e6" stroke="#e0c070"/>` + shape(v, "zwart", 0, i * w2 + w2 / 2, 28, 15); });
    seq += "</svg>";
    return `<div class="codering"><div class="legende">${leg}</div><div class="reeks">${seq}</div></div>`;
  }

  function figuurSvg(fig) {
    if (!fig) return "";
    if (fig.soort === "matrix") return matrixSvg(fig);
    if (fig.soort === "blokken") return blokkenSvg(fig, 30);
    if (fig.soort === "codering") return coderingSvg(fig);
    if (fig.vormen) return cellSvg(fig);
    return "";
  }

  function optieSvg(opt) {
    if (opt && opt.soort === "blokken") return blokkenSvg(opt, 22);
    if (opt && opt.vormen) return cellSvg(opt);
    return "";
  }

  window.Figuren = { figuurSvg, optieSvg, shape };
})();
