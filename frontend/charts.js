/* Tiny dependency-free chart helpers (SVG/HTML strings). Colours come from the design tokens in style.css. */
const C = { blue: "#2563EB", ink: "#111827", last: "#C3CAD5", line: "#E5E7EB", mute: "#6B7280", bad: "#DC2626" };
const num = (v, d = 0) => v == null ? "–" : (+v).toFixed(d).replace(/\.0+$/, "");

/** Change badge. v = difference vs previous period. invert: lower is better (not used for rank: pass +places moved up). */
function delta(v, { unit = "", digits = 1, invert = false } = {}) {
  if (v == null || Number.isNaN(v)) return `<span class="delta flat" title="No data for the previous week">new</span>`;
  const r = +(+v).toFixed(digits);
  if (r === 0) return `<span class="delta flat">● 0${unit}</span>`;
  const good = invert ? r < 0 : r > 0;
  return `<span class="delta ${good ? "up" : "down"}">${r > 0 ? "▲" : "▼"} ${Math.abs(r)}${unit}</span>`;
}

/** Progress ring. After inserting into the DOM call animateCharts() so the arc sweeps in. */
function ring(v, { size = 132, stroke = 12, color = C.blue, big = null, small = "" } = {}) {
  const r = (size - stroke) / 2, c = 2 * Math.PI * r, val = Math.max(0, Math.min(100, v || 0));
  return `<div style="position:relative;width:${size}px;height:${size}px;flex:none"><svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" role="img" aria-label="Score ${num(v)} percent">
    <circle class="ring-bg" cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke-width="${stroke}"/>
    <circle class="ring-fg" cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="${color}" stroke-width="${stroke}" stroke-linecap="round"
      transform="rotate(-90 ${size / 2} ${size / 2})" style="stroke-dasharray:${c};stroke-dashoffset:${c}" data-ro="${c * (1 - val / 100)}"/></svg>
    <div style="position:absolute;inset:0;display:grid;place-content:center;text-align:center"><div style="font-size:${size * .27}px;font-weight:780;letter-spacing:-.04em;line-height:1" data-count="${v == null ? "" : v}">${big ?? num(v)}</div><div class="xs" style="opacity:.7;margin-top:2px">${small}</div></div></div>`;
}

/** Grouped bars: two series per label (default this week = blue, last week = gray). */
function groupedBars(data, { a = "this", b = "last", h = 210, fmt = v => num(v, 0), max: forced } = {}) {
  const W = 560, pl = 30, pr = 6, pt = 18, pb = 28, pw = W - pl - pr, ph = h - pt - pb, n = data.length || 1;
  let mx = forced ?? Math.max(1, ...data.flatMap(d => [d[a] || 0, d[b] || 0]));
  const step = mx <= 5 ? 1 : mx <= 10 ? 2 : mx <= 30 ? 5 : mx <= 60 ? 10 : 20; mx = Math.ceil(mx / step) * step;
  const y = v => pt + ph - (v / mx) * ph, gw = pw / n, bw = Math.min(26, gw * .3);
  let g = "";
  for (let v = 0; v <= mx; v += step) g += `<line x1="${pl}" x2="${W - pr}" y1="${y(v)}" y2="${y(v)}" stroke="${C.line}" ${v ? 'stroke-dasharray="3 4"' : ""}/><text x="${pl - 8}" y="${y(v) + 4}" text-anchor="end" font-size="10.5" fill="${C.mute}">${v}</text>`;
  data.forEach((d, i) => {
    const cx = pl + gw * i + gw / 2, vb = d[b] || 0, va = d[a] || 0;
    const rect = (x, v, col, k) => v == null ? "" : `<rect class="bar-rect" x="${x}" y="${y(v)}" width="${bw}" height="${Math.max(0, pt + ph - y(v))}" rx="5" fill="${col}" style="animation-delay:${i * 50 + k * 40}ms"/>`;
    g += rect(cx - bw - 2, vb, C.last, 0) + rect(cx + 2, va, C.blue, 1);
    if (va) g += `<text x="${cx + 2 + bw / 2}" y="${y(va) - 6}" text-anchor="middle" font-size="10.5" font-weight="700" fill="${C.ink}">${fmt(va)}</text>`;
    g += `<text x="${cx}" y="${h - 8}" text-anchor="middle" font-size="11" fill="${C.mute}">${d.label}</text>`;
  });
  return `<svg class="chart" viewBox="0 0 ${W} ${h}" role="img">${g}</svg>`;
}

/** Line chart with optional inverted axis (rank: 1 at the top). series: [{name,color,values,dash}] */
function lineChart(labels, series, { h = 190, min, max, invert = false, fmt = v => num(v, 0), ints = false } = {}) {
  const W = 560, pl = 34, pr = 18, pt = 16, pb = 28, pw = W - pl - pr, ph = h - pt - pb, n = labels.length;
  const all = series.flatMap(s => s.values).filter(v => v != null);
  if (!all.length) return `<div class="empty small">Not enough data yet</div>`;
  let lo = min ?? Math.min(...all), hi = max ?? Math.max(...all);
  if (ints) { lo = Math.floor(lo - 0.5); hi = Math.ceil(hi + 0.5); lo = Math.max(1, lo); }
  else { const pad = (hi - lo || 10) * .15; lo = min ?? Math.max(0, Math.floor(lo - pad)); hi = max ?? Math.ceil(hi + pad); }
  if (hi === lo) hi = lo + 1;
  const x = i => pl + (n === 1 ? pw / 2 : pw * i / (n - 1)), y = v => invert ? pt + ph * (v - lo) / (hi - lo) : pt + ph - ph * (v - lo) / (hi - lo);
  let g = "";
  const ticks = ints ? Array.from({ length: hi - lo + 1 }, (_, i) => lo + i).filter((_, i, a) => a.length <= 8 || i % 2 === 0) : [0, 1, 2, 3].map(k => lo + (hi - lo) * k / 3);
  ticks.forEach(v => g += `<line x1="${pl}" x2="${W - pr}" y1="${y(v)}" y2="${y(v)}" stroke="${C.line}" stroke-dasharray="3 4"/><text x="${pl - 8}" y="${y(v) + 4}" text-anchor="end" font-size="10.5" fill="${C.mute}">${ints ? v : Math.round(v)}</text>`);
  labels.forEach((l, i) => g += `<text x="${x(i)}" y="${h - 8}" text-anchor="middle" font-size="11" fill="${C.mute}">${l}</text>`);
  series.forEach(s => {
    let d = "", pen = false;
    s.values.forEach((v, i) => { if (v == null) { pen = false; return; } d += `${pen ? "L" : "M"}${x(i)},${y(v)} `; pen = true; });
    if (!s.dash && s.area) { const pts = s.values.map((v, i) => v == null ? null : [x(i), y(v)]).filter(Boolean); if (pts.length > 1) g += `<path d="${pts.map((p, i) => (i ? "L" : "M") + p[0] + "," + p[1]).join(" ")} L${pts.at(-1)[0]},${pt + ph} L${pts[0][0]},${pt + ph}Z" fill="${s.color}" opacity=".08"/>`; }
    g += `<path class="draw" pathLength="1000" style="--len:1000" d="${d}" fill="none" stroke="${s.color}" stroke-width="${s.dash ? 2 : 3}" stroke-linecap="round" stroke-linejoin="round" ${s.dash ? 'stroke-dasharray="5 5"' : ""}/>`;
    if (!s.dash) s.values.forEach((v, i) => { if (v != null) g += `<circle cx="${x(i)}" cy="${y(v)}" r="${i === n - 1 ? 5.5 : 4}" fill="#fff" stroke="${s.color}" stroke-width="2.5"/><text x="${x(i)}" y="${y(v) - 11}" text-anchor="middle" font-size="10.5" font-weight="700" fill="${C.ink}">${fmt(v)}</text>`; });
  });
  return `<svg class="chart" viewBox="0 0 ${W} ${h}" role="img">${g}</svg>`;
}

function sparkline(values, { w = 110, h = 34, color = C.blue } = {}) {
  const v = values.filter(x => x != null); if (v.length < 2) return "";
  const lo = Math.min(...v), hi = Math.max(...v), rng = hi - lo || 1, n = values.length;
  const pts = values.map((val, i) => val == null ? null : [2 + (w - 4) * i / (n - 1), h - 4 - (h - 8) * (val - lo) / rng]).filter(Boolean);
  const d = pts.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + "," + p[1].toFixed(1)).join(" "), l = pts.at(-1);
  return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true"><path d="${d} L${l[0]},${h} L${pts[0][0]},${h}Z" fill="${color}" opacity=".1"/><path d="${d}" fill="none" stroke="${color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/><circle cx="${l[0]}" cy="${l[1]}" r="3.4" fill="${color}"/></svg>`;
}

/** Topic bar: fill = mastery now, gray tick = last week, diamond = class average (anonymous aggregate). */
function meter(t, i = 0) {
  const lvl = t.level, cls = lvl === "weak" ? "weak" : lvl === "strength" ? "strong" : "";
  const chipc = lvl === "weak" ? "bad" : lvl === "strength" ? "dark" : "";
  return `<div style="margin:0 0 16px"><div class="row sb"><div class="row" style="gap:8px"><b class="small">${esc(t.topic)}</b><span class="chip ${chipc}">${lvl === "strength" ? "Strength" : lvl === "weak" ? "Needs work" : "Developing"}</span></div>
    <div class="row" style="gap:8px"><b class="mono">${t.mastery ?? t.now}%</b>${delta(t.delta, { digits: 0 })}</div></div>
    <div class="tm"><i class="${cls}" style="width:${t.mastery ?? t.now}%;animation-delay:${i * 70}ms"></i>${t.prev != null ? `<b title="Last week ${t.prev}%" style="left:calc(${t.prev}% - 1px)"></b>` : ""}${t.class_avg != null ? `<em title="Class average ${t.class_avg}%" style="left:${t.class_avg}%"></em>` : ""}</div></div>`;
}

/** How the overall score is built: stacked bar of points contributed by each component. */
function contribBar(contrib) {
  return `<div class="stacked" role="img" aria-label="Score composition">${contrib.filter(c => c.points).map((c, i) => `<i class="seg-${i}" title="${c.label}: ${c.points} pts" style="width:${c.points}%;animation-delay:${i * 90}ms"></i>`).join("")}</div>`;
}
const SEG = ["seg-0", "seg-1", "seg-2", "seg-3", "seg-4"];

/** Run after inserting charts: sweeps rings and counts numbers up. */
function animateCharts(root = document) {
  requestAnimationFrame(() => requestAnimationFrame(() => root.querySelectorAll("[data-ro]").forEach(el => { el.style.strokeDashoffset = el.dataset.ro; })));
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  root.querySelectorAll("[data-count]").forEach(el => {
    const to = parseFloat(el.dataset.count); if (Number.isNaN(to)) return;
    const dec = String(el.dataset.count).includes(".") ? 1 : 0, t0 = performance.now();
    const tick = now => { const k = Math.min(1, (now - t0) / 800), e = 1 - Math.pow(1 - k, 3); el.textContent = (to * e).toFixed(dec).replace(/\.0$/, ""); if (k < 1) requestAnimationFrame(tick); else el.textContent = num(to, dec); };
    requestAnimationFrame(tick);
  });
}
