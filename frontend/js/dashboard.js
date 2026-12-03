import { ready, t, lang, api, auth, toast, badgeHTML, esc, ago, onLang } from './core.js';
import { drawMap } from './map.js';
import { bars } from './charts.js';
import { combo } from './combo.js';
import { showRisk, loadRisk, rainCharts, dname } from './shared.js';

const $ = (id) => document.getElementById(id);
await ready;
await (await auth()).requireUser();

let me, districts, mine = null;
const A = (path, opts = {}) => api(path, { ...opts, auth: true });

function why(r, d) {
  const f = (r && r.features) || {};
  const c = [];
  if (f.rainfall_24h_mm != null) c.push([f.rainfall_24h_mm / 30, t('dash.why_rain24', { v: f.rainfall_24h_mm.toFixed(0) })]);
  if (f.rainfall_72h_mm != null) c.push([f.rainfall_72h_mm / 75, t('dash.why_rain72', { v: f.rainfall_72h_mm.toFixed(0) })]);
  if (f.rainfall_intensity_max_mmh != null) c.push([f.rainfall_intensity_max_mmh / 10, t('dash.why_intensity', { v: f.rainfall_intensity_max_mmh.toFixed(1) })]);
  if (f.soil_moisture != null) c.push([f.soil_moisture / 0.35, t('dash.why_soil', { v: Math.round(f.soil_moisture * 100) })]);
  if (f.month >= 6 && f.month <= 10) c.push([1, t('dash.why_season')]);
  const top = c.filter((x) => x[0] >= 1).sort((a, b) => b[0] - a[0]).slice(0, 3).map((x) => x[1]);
  if (!r) return [t('unavailable')];
  if (!top.length) top.push(t('dash.why_dry'));
  if (top.length < 3) top.push(t('dash.why_zone', { z: t('zones.' + d.zone) }));
  return top;
}

async function alertsList() {
  try {
    const logs = (await A('/alerts')).slice(0, 5);
    const by = Object.fromEntries(districts.map((d) => [d.slug, d]));
    $('alert-list').innerHTML = logs.length ? `<ul class="list-plain">${logs.map((l) =>
      `<li style="display:flex;justify-content:space-between;gap:8px;padding:8px 0;border-bottom:1px solid var(--border)"><span>${esc(by[l.district_slug] ? dname(by[l.district_slug]) : l.district_slug)}<br><span class="xsmall muted">${ago(l.created_at)}</span></span>${badgeHTML(l.level)}</li>`).join('')}</ul>`
      : `<p class="muted small">${t('alerts.none')}</p>`;
  } catch (e) { $('alert-list').innerHTML = `<p class="state-error small">${t('error_load')}</p>`; }
}

async function render() {
  const primary = me.locations.find((l) => l.is_primary) || me.locations[0];
  $('nudge').hidden = !!primary;
  document.querySelectorAll('#quick-prefs [name=min_level]').forEach((i) => (i.checked = i.value === (me.preference?.min_level === 'High' ? 'High' : 'Medium')));
  const slugs = me.locations.map((l) => l.district_slug);
  const all = await api('/risk/karnataka').catch(() => []);
  drawMap($('ka-map'), all, { mine: slugs, tip: $('map-tip') });
  alertsList();
  if (!primary) { $('d-name').textContent = t('dash.no_district'); showRisk(null); $('why').innerHTML = ''; ['chart7', 'chart48', 'compare'].forEach((id) => ($(id).innerHTML = `<p class="state">${t('dash.no_district')}</p>`)); return; }
  mine = districts.find((d) => d.slug === primary.district_slug);
  $('d-name').textContent = dname(mine);
  const [r, hist] = await Promise.all([loadRisk(mine.slug), api(`/risk/${mine.slug}/history?limit=2`).catch(() => [])]);
  showRisk(r);
  if (hist.length > 1) {
    const diff = hist[0].probability - hist[1].probability, k = Math.abs(diff) < 0.01 ? 'flat' : diff > 0 ? 'up' : 'down';
    $('d-trend').innerHTML = `<svg class="icon icon-sm" aria-hidden="true"><use href="#i-${k}"/></svg>${t('dash.trend_' + k)}`;
  } else $('d-trend').textContent = '';
  $('why').innerHTML = why(r, mine).map((x) => `<li>${esc(x)}</li>`).join('');
  if (r && all.length) {
    const avg = all.reduce((a, x) => a + x.probability, 0) / all.length;
    bars($('compare'), [r.probability * 100, avg * 100], [t('dash.compare_mine'), t('dash.compare_avg')], { unit: '%', color: 'var(--primary)', head: [t('alerts.district'), t('dash.prob')], summary: `${t('dash.compare')}: ${Math.round(r.probability * 100)}% / ${Math.round(avg * 100)}%` });
  } else $('compare').innerHTML = `<p class="state">${t('unavailable')}</p>`;
  rainCharts(mine.lat, mine.lon, $('chart7'), $('chart48'));
}

// Onboarding: 3 steps, skippable; skip is remembered for this browser.
const dlg = $('onboard');
let step = 1, picked = null;
function go(n) {
  step = n;
  dlg.querySelectorAll('[data-step]').forEach((el) => (el.hidden = +el.dataset.step !== n));
  dlg.querySelectorAll('.progress-steps i').forEach((el, i) => el.classList.toggle('on', i < n));
  $('ob-step').textContent = t('onboard.step', { n });
  $('ob-back').hidden = n === 1;
  $('ob-next').textContent = t(n === 3 ? 'onboard.finish' : 'onboard.next');
  $('ob-next').disabled = n === 1 && !picked;
}
async function saveOnboarding() {
  const level = dlg.querySelector('[name=ob_level]:checked').value;
  await A('/me/location', { method: 'PUT', body: { district_slug: picked.slug, is_primary: true } });
  const p = me.preference || {};
  await A('/me/preferences', { method: 'PUT', body: { min_level: level, email_enabled: p.email_enabled ?? true, cooldown_hours: p.cooldown_hours ?? 6 } });
  me = await A('/me', { method: 'PUT', body: { language: $('ob-lang').value } });
}
$('ob-next').addEventListener('click', async () => {
  try {
    if (step === 2) { await saveOnboarding(); }
    if (step === 3) { dlg.close(); toast(t('toast.saved')); return render(); }
    go(step + 1);
  } catch (e) { toast(e.message || t('toast.error')); }
});
$('ob-back').addEventListener('click', () => go(step - 1));
$('ob-skip').addEventListener('click', () => { try { localStorage.setItem('fw_onboard_skip', '1'); } catch (e) {} dlg.close(); if (step === 3) render(); });
$('ob-test').addEventListener('click', async () => {
  const out = $('ob-test-msg');
  try {
    const r = await A('/alerts/test', { method: 'POST' });
    out.textContent = r.status === 'sent' ? t('onboard.test_sent', { email: me.email }) : t('onboard.test_failed', { msg: t('alerts.status_' + r.status) });
  } catch (e) { out.textContent = t('onboard.test_failed', { msg: e.message }); }
});
document.querySelectorAll('[data-open-onboard]').forEach((b) => b.addEventListener('click', () => { go(1); dlg.showModal(); }));

$('quick-prefs').addEventListener('submit', async (e) => {
  e.preventDefault();
  const p = me.preference || {};
  try {
    me.preference = await A('/me/preferences', { method: 'PUT', body: { min_level: e.target.min_level.value, email_enabled: p.email_enabled ?? true, cooldown_hours: p.cooldown_hours ?? 6 } });
    toast(t('toast.saved'));
  } catch (err) { toast(t('toast.error')); }
});
$('test-btn').addEventListener('click', async () => {
  try { const r = await A('/alerts/test', { method: 'POST' }); toast(r.status === 'sent' ? t('onboard.test_sent', { email: me.email }) : t('onboard.test_failed', { msg: t('alerts.status_' + r.status) })); alertsList(); }
  catch (e) { toast(t('onboard.test_failed', { msg: e.message })); }
});

try {
  [me, districts] = await Promise.all([A('/me'), api('/districts')]);
} catch (e) {
  $('d-name').textContent = t('error_load');
  throw e;
}
combo($('ob-search'), $('ob-list'), districts, (d) => { picked = d; $('ob-next').disabled = false; });
$('ob-lang').value = me.language || lang;
let skipped = false; try { skipped = localStorage.getItem('fw_onboard_skip') === '1'; } catch (e) {}
if (!me.locations.length && !skipped) { go(1); dlg.showModal(); }
render();
onLang(render);
