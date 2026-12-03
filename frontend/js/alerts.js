import { ready, t, api, auth, badgeHTML, esc, onLang } from './core.js';
import { dname } from './shared.js';

const box = document.getElementById('alerts-body');
await ready;
await (await auth()).requireUser();
let logs, by;
try {
  const [l, ds] = await Promise.all([api('/alerts', { auth: true }), api('/districts')]);
  logs = l; by = Object.fromEntries(ds.map((d) => [d.slug, d]));
} catch (e) { box.innerHTML = `<p class="state state-error">${t('error_load')}</p>`; throw e; }
const fmt = (s) => new Date(/[zZ+]/.test(s.slice(19)) ? s : s + 'Z').toLocaleString(document.documentElement.lang === 'kn' ? 'kn-IN' : 'en-IN', { dateStyle: 'medium', timeStyle: 'short' });
function paint() {
  box.removeAttribute('aria-busy');
  box.innerHTML = logs.length
    ? `<table><thead><tr><th>${t('alerts.time')}</th><th>${t('alerts.district')}</th><th>${t('alerts.level')}</th><th>${t('alerts.status')}</th></tr></thead><tbody>${logs.map((l) =>
        `<tr><td>${fmt(l.created_at)}</td><td>${esc(by[l.district_slug] ? dname(by[l.district_slug]) : l.district_slug)}</td><td>${badgeHTML(l.level)}</td><td>${t('alerts.status_' + l.status) === 'alerts.status_' + l.status ? esc(l.status) : t('alerts.status_' + l.status)}</td></tr>`).join('')}</tbody></table>`
    : `<p class="state"><svg class="icon" aria-hidden="true"><use href="#i-bell"/></svg><br>${t('alerts.none')}</p>`;
}
paint(); onLang(paint);
