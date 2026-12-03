// Shared client runtime: theme, live language switch, header, reveal, toasts, API + auth helpers.
const d = document, root = d.documentElement;
export let lang = root.lang === 'kn' ? 'kn' : 'en';
let dict = null;

export async function loadDict(l = lang) {
  if (!dict || dict._l !== l) { dict = await (await fetch(`/i18n/${l}.json`)).json(); dict._l = l; }
  return dict;
}
const get = (o, k) => k.split('.').reduce((a, p) => (a == null ? a : a[p]), o);
export function t(key, vars = {}) {
  let v = dict && get(dict, key);
  if (typeof v !== 'string') return key;
  return v.replace(/\{(\w+)\}/g, (_, n) => (n in vars ? vars[n] : `{${n}}`));
}
const listeners = [];
export const onLang = (fn) => listeners.push(fn);

async function setLang(l) {
  await loadDict(l);
  lang = l; root.lang = l;
  d.cookie = `fw_lang=${l};path=/;max-age=31536000;samesite=lax`;
  d.querySelectorAll('[data-i18n]').forEach((el) => { const v = get(dict, el.dataset.i18n); if (typeof v === 'string') el.textContent = v; });
  d.querySelectorAll('[data-i18n-aria]').forEach((el) => el.setAttribute('aria-label', t(el.dataset.i18nAria)));
  d.querySelectorAll('[data-name-en]').forEach((el) => { el.textContent = l === 'kn' ? el.dataset.nameKn : el.dataset.nameEn; });
  const lb = d.getElementById('lang-btn'); if (lb) lb.lang = l === 'kn' ? 'en' : 'kn';
  const title = get(dict, `meta.${d.body.dataset.page}_title`); if (typeof title === 'string') d.title = title;
  const u = new URL(location.href); l === 'kn' ? u.searchParams.set('lang', 'kn') : u.searchParams.delete('lang');
  history.replaceState(null, '', u);
  listeners.forEach((fn) => fn(l));
}

// Theme (initial value set inline in <head> to avoid a flash)
const themeBtn = d.getElementById('theme-btn');
const syncTheme = () => themeBtn && themeBtn.setAttribute('aria-pressed', String(root.dataset.theme === 'dark'));
syncTheme();
themeBtn?.addEventListener('click', () => {
  const dark = root.dataset.theme !== 'dark';
  dark ? (root.dataset.theme = 'dark') : delete root.dataset.theme;
  try { localStorage.setItem('fw_theme', dark ? 'dark' : 'light'); } catch (e) {}
  syncTheme();
});
d.getElementById('lang-btn')?.addEventListener('click', () => setLang(lang === 'kn' ? 'en' : 'kn').catch(() => toast(t('toast.error'))));
const menuBtn = d.getElementById('menu-btn');
menuBtn?.addEventListener('click', () => {
  const open = d.getElementById('mobile-nav').classList.toggle('open');
  menuBtn.setAttribute('aria-expanded', String(open));
});

// Header shrink + reading progress (one rAF-throttled scroll handler)
const header = d.getElementById('header'), bar = d.getElementById('progress');
let ticking = false;
addEventListener('scroll', () => {
  if (ticking) return; ticking = true;
  requestAnimationFrame(() => {
    const y = scrollY, max = root.scrollHeight - innerHeight;
    header.classList.toggle('shrunk', y > 8);
    bar.style.transform = `scaleX(${max > 0 ? Math.min(1, y / max) : 0})`;
    ticking = false;
  });
}, { passive: true });

// Pause decorative animations while the tab is hidden
d.addEventListener('visibilitychange', () => d.body.classList.toggle('paused', d.hidden));
export const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;

// Reveal-on-scroll
const io = 'IntersectionObserver' in window ? new IntersectionObserver((es) => es.forEach((e) => {
  if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); }
}), { rootMargin: '0px 0px -10% 0px' }) : null;
export function reveal(scope = d) { scope.querySelectorAll('.reveal:not(.in), .spark:not(.in)').forEach((el) => (io ? io.observe(el) : el.classList.add('in'))); }
reveal();

export function countUp(el, to, fmt = (v) => Math.round(v).toLocaleString('en-IN')) {
  if (reduced || !to) { el.textContent = fmt(to); return; }
  const t0 = performance.now();
  const step = (now) => { const p = Math.min(1, (now - t0) / 900); el.textContent = fmt(to * (1 - (1 - p) ** 3)); if (p < 1) requestAnimationFrame(step); };
  requestAnimationFrame(step);
}

export function toast(msg) {
  const el = d.createElement('div'); el.className = 'toast'; el.textContent = msg;
  d.getElementById('toasts').append(el); setTimeout(() => el.remove(), 4000);
}

// Tabs (safety guide) with arrow-key support
d.querySelectorAll('[data-tabs]').forEach((box) => {
  const tabs = [...box.querySelectorAll('[role="tab"]')];
  const pick = (tab) => tabs.forEach((x) => {
    const on = x === tab; x.setAttribute('aria-selected', on); x.tabIndex = on ? 0 : -1;
    d.getElementById(x.getAttribute('aria-controls')).hidden = !on;
  });
  tabs.forEach((tab, i) => {
    tab.addEventListener('click', () => pick(tab));
    tab.addEventListener('keydown', (e) => {
      const n = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
      if (n) { const nx = tabs[(i + n + tabs.length) % tabs.length]; pick(nx); nx.focus(); }
    });
  });
});

// Time helpers. Server timestamps are UTC without suffix in some rows.
const parse = (s) => new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(s) ? s : s + 'Z');
export function ago(s) {
  const m = Math.max(0, Math.round((Date.now() - parse(s)) / 60000));
  if (m < 1) return t('just_now');
  if (m < 60) return t('min_ago', { n: m });
  if (m < 1440) return t('hr_ago', { n: Math.round(m / 60) });
  return t('day_ago', { n: Math.round(m / 1440) });
}
export function health(el, s) {
  if (!el) return;
  const m = s ? (Date.now() - parse(s)) / 60000 : Infinity;
  const k = m <= 45 ? 'live' : m <= 360 ? 'delayed' : 'down';
  el.className = `health health-${k}`;
  el.querySelector('[data-health-text]').textContent = `${t('health.label')}: ${t('health.' + k)}`;
}
export function badgeHTML(level, lg) {
  const k = level || 'none';
  const icon = { Low: 'i-check', Medium: 'i-alert', High: 'i-shield' }[level] || 'i-none';
  return `<span class="badge badge-${k}${lg ? ' badge-lg' : ''}"><svg class="icon icon-sm" aria-hidden="true"><use href="#${icon}"/></svg><span>${t('risk.' + k)}</span></span>`;
}
export const esc = (s) => String(s).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
export const pct = (p) => `${Math.round(p * 100)}%`;

// Auth: Firebase is only downloaded on pages that need it.
let authMod = null;
export async function auth() { return (authMod ||= await import('/js/auth.js')); }
export const signedInHint = () => { try { return localStorage.getItem('fw_signed_in') === '1'; } catch (e) { return false; } };

export async function api(path, opts = {}) {
  const headers = { ...(opts.body ? { 'Content-Type': 'application/json' } : {}), ...(opts.headers || {}) };
  if (opts.auth) headers.Authorization = `Bearer ${await (await auth()).idToken()}`;
  const res = await fetch(`/api/v1${path}`, { ...opts, headers, body: opts.body ? JSON.stringify(opts.body) : undefined });
  if (!res.ok) { const e = new Error((await res.json().catch(() => ({}))).detail || `HTTP ${res.status}`); e.status = res.status; throw e; }
  return res.status === 204 ? null : res.json();
}

function syncAuthUI() {
  const on = signedInHint();
  d.querySelectorAll('[data-auth="in"]').forEach((el) => (el.hidden = !on));
  d.querySelectorAll('[data-auth="out"]').forEach((el) => (el.hidden = on));
  if (on) d.querySelectorAll('[data-auth-href]').forEach((el) => (el.href = el.dataset.authHref));
}
syncAuthUI();
export const ready = loadDict();
