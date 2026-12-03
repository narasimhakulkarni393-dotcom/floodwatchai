// Accessible district combobox (Karnataka districts only; free text never accepted).
import { t, lang, esc } from './core.js';

export function combo(input, list, districts, onPick) {
  let items = [], active = -1;
  const name = (d) => (lang === 'kn' ? d.name_kn : d.name_en);
  const close = () => { list.hidden = true; input.setAttribute('aria-expanded', 'false'); input.removeAttribute('aria-activedescendant'); };
  const render = () => {
    const q = input.value.trim().toLowerCase();
    items = districts.filter((d) => !q || d.name_en.toLowerCase().includes(q) || d.name_kn.includes(q) || d.slug.includes(q));
    active = -1;
    list.innerHTML = items.length ? items.map((d, i) => `<li role="option" id="${list.id}-${i}" aria-selected="false" data-i="${i}">${esc(name(d))} <span class="muted small">${esc(lang === 'kn' ? d.name_en : d.name_kn)}</span></li>`).join('')
      : `<li role="option" aria-disabled="true" class="muted">${t('onboard.no_match')}</li>`;
    list.hidden = false; input.setAttribute('aria-expanded', 'true');
  };
  const move = (n) => {
    if (!items.length) return;
    active = (active + n + items.length) % items.length;
    [...list.children].forEach((li, i) => li.setAttribute('aria-selected', i === active));
    input.setAttribute('aria-activedescendant', `${list.id}-${active}`);
    list.children[active].scrollIntoView({ block: 'nearest' });
  };
  const pick = (i) => { const d = items[i]; if (!d) return; input.value = name(d); close(); onPick(d); };
  input.addEventListener('input', render);
  input.addEventListener('focus', render);
  input.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowDown') { e.preventDefault(); list.hidden ? render() : move(1); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); move(-1); }
    else if (e.key === 'Enter' && active >= 0) { e.preventDefault(); pick(active); }
    else if (e.key === 'Escape') close();
  });
  list.addEventListener('mousedown', (e) => { const li = e.target.closest('[data-i]'); if (li) { e.preventDefault(); pick(+li.dataset.i); } });
  input.addEventListener('blur', () => setTimeout(close, 100));
}
