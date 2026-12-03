import { ready, t, api, esc } from './core.js';

const box = document.getElementById('model-info');
await ready;
try {
  const m = await api('/risk/model/info');
  const row = (name, x) => `<tr><th scope="row">${esc(name)}</th>${['precision', 'recall', 'pr_auc', 'roc_auc', 'brier'].map((k) => `<td>${x[k].toFixed(3)}</td>`).join('')}</tr>`;
  box.innerHTML = `<div style="overflow-x:auto"><table><thead><tr><th></th>${['precision', 'recall', 'pr_auc', 'roc_auc', 'brier'].map((k) => `<th>${t('metric.' + k)}</th>`).join('')}</tr></thead><tbody>${row(t('method.model'), m.test_metrics)}${row(t('method.baseline'), m.logistic_baseline)}</tbody></table></div>` +
    `<dl class="facts"><dt>${t('method.trained_on')}</dt><dd>${esc(m.training_data)}</dd><dt>${t('method.version_h')}</dt><dd>${esc(m.model)}</dd><dt>${t('method.source')}</dt><dd><code>${esc(m.source_file)}</code></dd></dl>`;
} catch (e) { box.innerHTML = `<p class="muted">${t('unavailable')}</p>`; }
