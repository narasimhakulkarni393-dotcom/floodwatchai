// Hand-rolled SVG choropleth of Karnataka's 31 districts (no map library, no tiles).
import { t, lang, esc, pct, ago, badgeHTML, onLang, reveal } from './core.js';

const W = 460, H = 700, LON0 = 74.05, LAT1 = 18.5, K = Math.cos((15 * Math.PI) / 180), S = 98;
const px = ([lon, lat]) => [(W - 4.57 * K * S) / 2 + (lon - LON0) * K * S, 8 + (LAT1 - lat) * S];
// Where a town's label would collide with a neighbour's: [dx, dy, anchor]. Default is centred below the dot.
const LABEL = {
  vijayanagara: [7, 4, 'start'], tumakuru: [-7, 3, 'end'], chikkaballapura: [0, -8, 'middle'], 'bengaluru-rural': [7, 4, 'start'],
};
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
  const town = (p) => (lang === 'kn' ? p.town_kn : p.town_en);
  let outline = '', paths = '', dots = '', labels = '';
  for (const f of g.features) {
    const p = f.properties, r = by[p.slug];
    const d = rings(f.geometry).map((ring) => 'M' + ring.map((c) => px(c).map((v) => v.toFixed(1)).join(',')).join('L') + 'Z').join('');
    const [x, y] = px([p.lon, p.lat]).map((v) => +v.toFixed(1));
    const [dx, dy, anchor] = LABEL[p.slug] || [0, 13, 'middle'];
    outline += d;
    paths += `<path class="district${mine.includes(p.slug) ? ' mine' : ''}" d="${d}" data-slug="${p.slug}" tabindex="0" role="link" aria-label="${esc(label(p))}" fill="${r ? FILL[r.level] : 'var(--risk-none)'}"/>`;
    if (r && r.level === 'High') dots += `<circle class="pulse" cx="${x}" cy="${y}" r="6"/>`;
    dots += `<circle class="town" cx="${x}" cy="${y}" r="3.5" data-slug="${p.slug}"/>`;
    labels += `<text class="label" x="${x + dx}" y="${y + dy}" text-anchor="${anchor}">${esc(town(p))}</text>`;
  }
  svg.innerHTML = `<path class="state" d="${outline}"/><path class="land" d="${outline}"/>` + paths + dots + labels;

  const wrap = svg.parentElement;
  const row = (k, v) => `<dt>${t(k)}</dt><dd>${v}</dd>`;
  const hide = () => { svg.querySelectorAll('.on').forEach((e) => e.classList.remove('on')); if (tip) tip.style.display = 'none'; };
  const show = (s) => {
    hide();
    svg.querySelectorAll(`[data-slug="${s}"]`).forEach((e) => e.classList.add('on'));
    if (!tip) return;
    const r = by[s], p = g.features.find((f) => f.properties.slug === s).properties, x = r?.features || {};
    const mm = (v) => `${v.toFixed(1)} mm`;
    tip.innerHTML = `<div class="map-tip-head"><strong>${esc(town(p))}</strong>${badgeHTML(r?.level)}</div>` +
      `<p class="xsmall muted">${town(p) === name(p) ? '' : esc(name(p)) + ' · '}${t('zones.' + p.zone)}</p>` +
      (r ? '<dl>' + row('dash.prob', pct(r.probability)) +
        (x.rainfall_24h_mm != null ? row('dash.rain24', mm(x.rainfall_24h_mm)) : '') +
        (x.rainfall_72h_mm != null ? row('dash.rain72', mm(x.rainfall_72h_mm)) : '') +
        (x.soil_moisture != null ? row('dash.soil', pct(x.soil_moisture)) : '') +
        (x.temperature_c != null ? row('dash.temp', `${x.temperature_c.toFixed(1)} °C`) : '') +
        (x.humidity_pct != null ? row('dash.humidity', `${Math.round(x.humidity_pct)}%`) : '') +
        row('updated', ago(r.created_at)) + '</dl>' : `<p>${t('unavailable')}</p>`) +
      `<p class="xsmall muted">${t('home.map_open')} ↵</p>`;
    tip.style.display = 'block';
    // Beside the town's dot, kept inside the card.
    const b = wrap.getBoundingClientRect(), c = svg.querySelector(`.town[data-slug="${s}"]`).getBoundingClientRect();
    const cx = c.left + c.width / 2 - b.left, cy = c.top + c.height / 2 - b.top, tw = tip.offsetWidth, th = tip.offsetHeight;
    const above = cy - th - 14;
    tip.style.left = Math.max(8, Math.min(cx - tw / 2, b.width - tw - 8)) + 'px';
    tip.style.top = (above >= 8 ? above : cy + 22) + 'px';
  };
  const slugOf = (e) => e.target.dataset.slug;
  svg.onmouseover = (e) => (slugOf(e) ? show(slugOf(e)) : hide());
  svg.onmouseleave = hide;
  svg.onfocusin = (e) => slugOf(e) && show(slugOf(e));
  svg.onfocusout = hide;
  const go = (s) => (location.href = `/district/${s}${lang === 'kn' ? '?lang=kn' : ''}`);
  svg.onclick = (e) => {
    const s = slugOf(e);
    if (!s) return;
    // Touch: first tap shows the details, second tap opens the page.
    if (matchMedia('(hover: none)').matches && svg.dataset.armed !== s) { svg.dataset.armed = s; show(s); return; }
    go(s);
  };
  svg.onkeydown = (e) => { if (e.key === 'Enter' && slugOf(e)) go(slugOf(e)); };
  return { by, features: g.features };
}

// Re-render labels' aria text when language changes.
export function keepFresh(svg, risks, opts) { onLang(() => drawMap(svg, risks, opts).then(() => reveal())); }
