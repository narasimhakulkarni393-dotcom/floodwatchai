// Tiny SVG bar/line charts with a data-table fallback for screen readers.
import { t, esc } from './core.js';

const W = 560, H = 200, P = { l: 36, r: 8, t: 10, b: 26 };

function table(head, rows) {
  return `<details class="data-table"><summary>${t('dash.chart_table')}</summary><table><thead><tr><th>${esc(head[0])}</th><th>${esc(head[1])}</th></tr></thead><tbody>${rows.map(([a, b]) => `<tr><td>${esc(a)}</td><td>${esc(b)}</td></tr>`).join('')}</tbody></table></details>`;
}
const niceMax = (m) => { if (m <= 0) return 1; const p = 10 ** Math.floor(Math.log10(m)); return Math.ceil(m / p) * p; };
function axes(max, fmt) {
  let s = '';
  for (let i = 0; i <= 4; i++) {
    const y = P.t + ((H - P.t - P.b) * i) / 4;
    s += `<line class="gridline" x1="${P.l}" x2="${W - P.r}" y1="${y}" y2="${y}"/><text x="${P.l - 6}" y="${y + 4}" text-anchor="end">${fmt(max * (1 - i / 4))}</text>`;
  }
  return s;
}

export function bars(el, values, labels, { color = 'var(--accent)', every = 1, head, summary, unit = 'mm' }) {
  if (!values.length) { el.innerHTML = `<p class="state">${t('unavailable')}</p>`; return; }
  const max = niceMax(Math.max(...values)), iw = W - P.l - P.r, ih = H - P.t - P.b, bw = iw / values.length;
  let s = axes(max, (v) => (max < 5 ? v.toFixed(1) : Math.round(v)));
  values.forEach((v, i) => {
    const h = (v / max) * ih, x = P.l + i * bw;
    s += `<rect class="bar" x="${(x + bw * 0.15).toFixed(1)}" y="${(P.t + ih - h).toFixed(1)}" width="${(bw * 0.7).toFixed(1)}" height="${h.toFixed(1)}" rx="2" fill="${color}"/>`;
    if (i % every === 0) s += `<text x="${(x + bw / 2).toFixed(1)}" y="${H - 8}" text-anchor="middle">${esc(labels[i])}</text>`;
  });
  el.innerHTML = `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(summary)}">${s}</svg>` +
    table(head, values.map((v, i) => [labels[i], `${v.toFixed(1)} ${unit}`]));
}

export function lines(el, series, labels, { head, summary, fmt = (v) => `${Math.round(v * 100)}%`, max = 1 }) {
  const n = labels.length;
  if (!n) { el.innerHTML = `<p class="state">${t('unavailable')}</p>`; return; }
  const iw = W - P.l - P.r, ih = H - P.t - P.b;
  const X = (i) => P.l + (n === 1 ? iw / 2 : (iw * i) / (n - 1)), Y = (v) => P.t + ih - (v / max) * ih;
  let s = axes(max, fmt);
  series.forEach(({ values, color, dash }) => {
    s += `<path class="line" stroke="${color}"${dash ? ' stroke-dasharray="6 4"' : ''} d="${values.map((v, i) => `${i ? 'L' : 'M'}${X(i).toFixed(1)},${Y(v).toFixed(1)}`).join('')}"/>`;
  });
  const every = Math.max(1, Math.ceil(n / 6));
  labels.forEach((l, i) => { if (i % every === 0) s += `<text x="${X(i).toFixed(1)}" y="${H - 8}" text-anchor="middle">${esc(l)}</text>`; });
  const legend = series.map((x) => `<span><i class="swatch" style="background:${x.color}"></i>${esc(x.name)}</span>`).join('');
  el.innerHTML = `<svg class="chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(summary)}">${s}</svg><div class="legend">${legend}</div>` +
    table(head, labels.map((l, i) => [l, series.map((x) => fmt(x.values[i])).join(' / ')]));
}

export function spark(values) {
  if (values.length < 2) return '<svg class="spark" aria-hidden="true"></svg>';
  const max = Math.max(...values, 0.01), min = Math.min(...values);
  const span = max - min || 1;
  const d = values.map((v, i) => `${i ? 'L' : 'M'}${((80 * i) / (values.length - 1)).toFixed(1)},${(26 - ((v - min) / span) * 24).toFixed(1)}`).join('');
  return `<svg class="spark" viewBox="0 0 80 28" aria-hidden="true"><path d="${d}"/></svg>`;
}

// Open-Meteo hourly rainfall: past 7 days + next 48 h (public API, no key).
export async function rainSeries(lat, lon) {
  const u = `https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}&hourly=precipitation&past_days=7&forecast_days=3&timezone=Asia%2FKolkata`;
  const j = await (await fetch(u)).json();
  const times = j.hourly.time, pr = j.hourly.precipitation;
  const nowKey = new Intl.DateTimeFormat('sv-SE', { timeZone: 'Asia/Kolkata', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', hourCycle: 'h23' }).format(new Date()).replace(' ', 'T') + ':00';
  const idx = Math.max(0, times.indexOf(nowKey));
  const days = {};
  times.slice(0, idx + 1).forEach((tm, i) => { const k = tm.slice(0, 10); days[k] = (days[k] || 0) + (pr[i] || 0); });
  const dayKeys = Object.keys(days).slice(-7);
  return {
    daily: { labels: dayKeys.map((k) => k.slice(5)), values: dayKeys.map((k) => days[k]) },
    next48: { labels: times.slice(idx + 1, idx + 49).map((x) => x.slice(11, 13)), values: pr.slice(idx + 1, idx + 49).map((v) => v || 0) },
  };
}
