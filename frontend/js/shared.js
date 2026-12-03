// Pieces shared by the dashboard and district pages.
import { t, lang, api, ago, health, badgeHTML, pct } from './core.js';
import { bars, rainSeries } from './charts.js';

const $ = (id) => document.getElementById(id);
const fmt = { rain24: (f) => f.rainfall_24h_mm, rain72: (f) => f.rainfall_72h_mm, soil: (f) => f.soil_moisture, temp: (f) => f.temperature_c, humidity: (f) => f.humidity_pct };
const unit = { rain24: (v) => `${v.toFixed(1)} mm`, rain72: (v) => `${v.toFixed(1)} mm`, soil: (v) => `${Math.round(v * 100)}%`, temp: (v) => `${v.toFixed(1)} °C`, humidity: (v) => `${Math.round(v)}%` };

export function sensors(f) {
  document.querySelectorAll('[data-sensor]').forEach((el) => {
    const k = el.dataset.sensor, v = f && fmt[k] ? fmt[k](f) : null;
    el.textContent = v == null ? t('unavailable') : unit[k](v);
    el.classList.toggle('small', v == null);
  });
}

export function showRisk(r) {
  $('d-badge').innerHTML = r ? badgeHTML(r.level, true) : badgeHTML(null, true);
  $('d-prob').textContent = r ? `${t('dash.prob')}: ${pct(r.probability)}` : t('unavailable');
  $('d-updated').textContent = r ? t('updated_ago', { t: ago(r.created_at) }) : '';
  health($('health'), r && r.created_at);
  const g = $('gauge-val');
  if (g) { g.style.strokeDashoffset = r ? 100 - r.probability * 100 : 100; g.style.stroke = r ? `var(--risk-${r.level.toLowerCase()})` : 'var(--risk-none)'; }
  sensors(r && r.features);
}

export async function loadRisk(slug) { try { return await api(`/risk/${slug}`); } catch (e) { return null; } }

export async function rainCharts(lat, lon, el7, el48) {
  try {
    const s = await rainSeries(lat, lon);
    const sum = (a) => a.reduce((x, y) => x + y, 0).toFixed(1);
    if (el7) bars(el7, s.daily.values, s.daily.labels, { head: [t('dash.table_day'), t('dash.table_mm')], summary: `${t('dash.chart7')}: ${sum(s.daily.values)} mm` });
    if (el48) bars(el48, s.next48.values, s.next48.labels, { every: 6, color: 'var(--water)', head: [t('dash.table_hour'), t('dash.table_mm')], summary: `${t('dash.chart48')}: ${sum(s.next48.values)} mm` });
    return s;
  } catch (e) {
    [el7, el48].forEach((el) => el && (el.innerHTML = `<p class="state">${t('unavailable')}</p>`));
    return null;
  }
}

export const dname = (d) => (lang === 'kn' ? d.name_kn : d.name_en);
