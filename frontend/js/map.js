// Hand-rolled SVG choropleth of Karnataka's 31 districts (no map library, no tiles).
import { t, lang, esc, pct, onLang, reveal } from './core.js';

const W = 600, H = 700, LON0 = 74, LAT1 = 18.5, K = Math.cos((15 * Math.PI) / 180);
const S = Math.min((W - 40) / (4.6 * K), (H - 40) / 7);
const OX = (W - 4.6 * K * S) / 2;
const px = ([lon, lat]) => [OX + (lon - LON0) * K * S, 20 + (LAT1 - lat) * S];
const rings = (g) => (g.type === 'Polygon' ? g.coordinates : g.coordinates.flat());
const FILL = { Low: 'var(--risk-low)', Medium: 'var(--risk-medium)', High: 'var(--risk-high)' };

let geo = null;
export async function geojson() { return (geo ||= await (await fetch('/api/v1/districts/geojson')).json()); }

export async function drawMap(svg, risks, { mine = [], tip } = {}) {
  const g = await geojson();
  const by = Object.fromEntries((risks || []).map((r) => [r.district_slug, r]));
  const name = (p) => (lang === 'kn' ? p.name_kn : p.name_en);
  const label = (p) => {
    const r = by[p.slug];
    return r ? `${name(p)}: ${t('risk.' + r.level)}, ${pct(r.probability)}` : `${name(p)}: ${t('unavailable')}`;
  };
  let paths = '', labels = '', pulses = '';
  for (const f of g.features) {
    const p = f.properties, r = by[p.slug];
    const rs = rings(f.geometry);
    const dStr = rs.map((ring) => 'M' + ring.map((c) => px(c).map((v) => v.toFixed(1)).join(',')).join('L') + 'Z').join('');
    const pts = rs[0]; let cx = 0, cy = 0;
    pts.forEach((c) => { const [x, y] = px(c); cx += x; cy += y; }); cx /= pts.length; cy /= pts.length;
    paths += `<path class="district${mine.includes(p.slug) ? ' mine' : ''}" d="${dStr}" data-slug="${p.slug}" tabindex="0" role="link" aria-label="${esc(label(p))}" fill="${r ? FILL[r.level] : 'var(--risk-none)'}"${r ? '' : ' fill-opacity=".45"'}/>`;
    labels += `<text class="label" x="${cx.toFixed(0)}" y="${cy.toFixed(0)}" text-anchor="middle" data-name-en="${esc(p.name_en)}" data-name-kn="${esc(p.name_kn)}">${esc(name(p))}</text>`;
    if (r && r.level === 'High') pulses += `<circle class="pulse" cx="${cx.toFixed(0)}" cy="${cy.toFixed(0)}" r="6"/>`;
  }
  svg.innerHTML = paths + pulses + labels;

  const wrap = svg.parentElement;
  const show = (el, x, y) => {
    if (!tip) return;
    const s = el.dataset.slug, r = by[s], p = g.features.find((f) => f.properties.slug === s).properties;
    const rain = r?.features?.rainfall_24h_mm;
    tip.innerHTML = `<strong>${esc(name(p))}</strong><br>${r ? `${t('risk.' + r.level)} · ${pct(r.probability)}` : t('unavailable')}` +
      (rain != null ? `<br>${t('home.map_rain24')}: ${rain.toFixed(1)} mm` : '') + `<br><span class="xsmall muted">${t('home.map_open')} ↵</span>`;
    const b = wrap.getBoundingClientRect();
    tip.style.display = 'block';
    tip.style.left = Math.min(x - b.left + 12, b.width - tip.offsetWidth - 8) + 'px';
    tip.style.top = Math.max(8, y - b.top - tip.offsetHeight - 12) + 'px';
  };
  const hide = () => tip && (tip.style.display = 'none');
  svg.onmousemove = (e) => e.target.dataset.slug ? show(e.target, e.clientX, e.clientY) : hide();
  svg.onmouseleave = hide;
  svg.onfocusin = (e) => { if (e.target.dataset.slug) { const r = e.target.getBoundingClientRect(); show(e.target, r.left + r.width / 2, r.top + r.height / 2); } };
  svg.onfocusout = hide;
  const go = (el) => (location.href = `/district/${el.dataset.slug}${lang === 'kn' ? '?lang=kn' : ''}`);
  svg.onclick = (e) => {
    if (!e.target.dataset.slug) return;
    // Touch: first tap shows the tooltip, second tap opens the page.
    if (matchMedia('(hover: none)').matches && svg.dataset.armed !== e.target.dataset.slug) { svg.dataset.armed = e.target.dataset.slug; show(e.target, e.clientX, e.clientY); return; }
    go(e.target);
  };
  svg.onkeydown = (e) => { if (e.key === 'Enter' && e.target.dataset.slug) go(e.target); };
  return { by, features: g.features };
}

// Re-render labels' aria text when language changes.
export function keepFresh(svg, risks, opts) { onLang(() => drawMap(svg, risks, opts).then(() => reveal())); }
