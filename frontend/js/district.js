import { ready, onLang } from './core.js';
import { showRisk, loadRisk, rainCharts } from './shared.js';
import { bars } from './charts.js';

const el = document.getElementById('district'), chart = document.getElementById('chart-rain');
await ready;
const r = await loadRisk(el.dataset.slug);
showRisk(r);
onLang(() => showRisk(r));
// One chart: past 7 daily totals followed by the next 48 h in 6-hour blocks.
const s = await rainCharts(+el.dataset.lat, +el.dataset.lon, chart, null);
if (s) {
  const blocks = [];
  for (let i = 0; i < s.next48.values.length; i += 6) blocks.push(s.next48.values.slice(i, i + 6).reduce((a, b) => a + b, 0));
  const vals = [...s.daily.values, ...blocks], labels = [...s.daily.labels, ...blocks.map((_, i) => `+${(i + 1) * 6}h`)];
  bars(chart, vals, labels, { every: 2, head: ['', 'mm'], summary: chart.querySelector('svg')?.getAttribute('aria-label') || '' });
}
