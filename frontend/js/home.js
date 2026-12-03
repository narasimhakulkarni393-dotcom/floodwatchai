import { ready, api, t, lang, onLang, countUp, ago, health, badgeHTML, esc, pct, reveal, reduced } from './core.js';
import { drawMap, keepFresh } from './map.js';
import { spark } from './charts.js';

const $ = (id) => document.getElementById(id);
const fail = (el) => (el.innerHTML = `<p class="state state-error">${t('error_load')}</p>`);
const unavailable = (el) => (el.textContent = t('unavailable'));
await ready;

// Hero water level tracks statewide mean risk: low risk = water sits low.
function setWater(risks) {
  if (!risks.length) return;
  const mean = risks.reduce((a, r) => a + r.probability, 0) / risks.length;
  $('water').style.setProperty('--water-shift', `${Math.round(120 - mean * 150)}px`);
}

async function stats() {
  try {
    const s = await api('/risk/stats/summary');
    countUp($('st-districts'), s.districts_monitored);
    countUp($('st-alerts'), s.alerts_sent_week);
    s.last_update ? ($('st-updated').textContent = ago(s.last_update)) : unavailable($('st-updated'));
    health($('health'), s.last_update);
  } catch (e) { ['st-updated', 'st-alerts'].forEach((id) => unavailable($(id))); health($('health'), null); }
}

function mapTable(risks) {
  $('map-table').innerHTML = `<table><thead><tr><th>${t('alerts.district')}</th><th>${t('risk.label')}</th><th>${t('dash.prob')}</th></tr></thead><tbody>` +
    risks.slice().sort((a, b) => b.probability - a.probability).map((r) =>
      `<tr><td><a href="/district/${r.district_slug}">${esc(lang === 'kn' ? r.district_name_kn : r.district_name_en)}</a></td><td>${t('risk.' + r.level)}</td><td>${pct(r.probability)}</td></tr>`).join('') + '</tbody></table>';
}

async function top5(risks) {
  const top = risks.slice().sort((a, b) => b.probability - a.probability).slice(0, 5);
  const hist = await Promise.all(top.map((r) => api(`/risk/${r.district_slug}/history?limit=24`).catch(() => [])));
  $('top5').innerHTML = top.map((r, i) =>
    `<div class="rank"><span class="muted num">${i + 1}</span><a href="/district/${r.district_slug}">${esc(lang === 'kn' ? r.district_name_kn : r.district_name_en)}</a>` +
    `${spark(hist[i].map((h) => h.probability).reverse())}${badgeHTML(r.level)}</div>`).join('');
  reveal($('top5'));
}

async function riskBlock() {
  let risks;
  try { risks = await api('/risk/karnataka'); } catch (e) { fail($('top5')); $('ka-map').innerHTML = ''; unavailable($('st-elevated')); return; }
  countUp($('st-elevated'), risks.filter((r) => r.level !== 'Low').length);
  setWater(risks);
  const opts = { tip: $('map-tip') };
  await drawMap($('ka-map'), risks, opts);
  keepFresh($('ka-map'), risks, opts);
  mapTable(risks);
  top5(risks);
  onLang(() => { mapTable(risks); top5(risks); });
}

async function metrics() {
  try {
    const m = (await api('/risk/model/info')).test_metrics;
    $('metrics').innerHTML = ['precision', 'recall', 'pr_auc', 'roc_auc', 'brier'].map((k) =>
      `<div class="metric"><b>${m[k].toFixed(2)}</b><span class="small muted" data-i18n="metric.${k}">${t('metric.' + k)}</span></div>`).join('');
  } catch (e) { $('metrics').innerHTML = `<p class="muted">${t('unavailable')}</p>`; }
}

// How-it-works connector fills as the section scrolls through the viewport.
const steps = $('steps'), line = steps.querySelector('.steps-line i');
if (!reduced) addEventListener('scroll', () => {
  const r = steps.getBoundingClientRect();
  line.style.setProperty('--p', Math.max(0, Math.min(1, (innerHeight * 0.8 - r.top) / r.height)).toFixed(3));
}, { passive: true });
else line.style.setProperty('--p', 1);

stats(); riskBlock(); metrics();
onLang(() => { stats(); metrics(); });
