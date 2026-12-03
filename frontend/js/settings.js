import { ready, t, lang, api, auth, toast, esc } from './core.js';
import { combo } from './combo.js';
import { dname } from './shared.js';

const $ = (id) => document.getElementById(id);
await ready;
const A_ = await auth();
await A_.requireUser();
const A = (path, opts = {}) => api(path, { ...opts, auth: true });

let me, districts;
try { [me, districts] = await Promise.all([A('/me'), api('/districts')]); }
catch (e) { $('settings-body').innerHTML = `<p class="state state-error">${t('error_load')}</p>`; throw e; }
const by = Object.fromEntries(districts.map((d) => [d.slug, d]));
$('settings-body').replaceChildren($('settings-tpl').content.cloneNode(true));
$('settings-body').removeAttribute('aria-busy');

const save = async (fn) => { try { me = (await fn()) || me; toast(t('toast.saved')); paint(); } catch (e) { toast(e.message || t('toast.error')); } };

function paint() {
  const primary = me.locations.find((l) => l.is_primary);
  $('primary-search').value = primary ? dname(by[primary.district_slug]) : '';
  const extras = me.locations.filter((l) => !l.is_primary);
  $('extra-list').innerHTML = extras.map((l) => `<li style="display:flex;justify-content:space-between;align-items:center;padding:8px 0;border-bottom:1px solid var(--border)">${esc(dname(by[l.district_slug]))}<button class="btn btn-ghost btn-sm" type="button" data-remove="${l.id}">${t('settings.remove')}</button></li>`).join('');
  $('extra-add').hidden = me.locations.length >= 5;
  const p = me.preference || {};
  document.querySelectorAll('#prefs-form [name=min_level]').forEach((i) => (i.checked = i.value === (p.min_level === 'High' ? 'High' : 'Medium')));
  $('pref-email').checked = !!p.email_enabled && !p.unsubscribed;
  $('pref-lang').value = me.language || lang;
  $('signed-in-as').textContent = t('settings.signed_in_as', { email: me.email });
}

combo($('primary-search'), $('primary-list'), districts, (d) => save(() => A('/me/location', { method: 'PUT', body: { district_slug: d.slug, is_primary: true } })));
combo($('extra-search'), $('extra-combo'), districts, (d) => {
  $('extra-search').value = '';
  if (me.locations.some((l) => l.district_slug === d.slug)) return;
  if (me.locations.length >= 5) return toast(t('settings.max'));
  save(() => A('/me/location', { method: 'PUT', body: { district_slug: d.slug, is_primary: false, label: d.name_en } }));
});
$('extra-list').addEventListener('click', (e) => { const id = e.target.dataset.remove; if (id) save(() => A(`/me/locations/${id}`, { method: 'DELETE' })); });
$('prefs-form').addEventListener('submit', (e) => {
  e.preventDefault();
  save(async () => {
    const p = me.preference || {};
    me.preference = await A('/me/preferences', { method: 'PUT', body: { min_level: e.target.min_level.value, email_enabled: $('pref-email').checked, cooldown_hours: p.cooldown_hours ?? 6 } });
    return A('/me', { method: 'PUT', body: { language: $('pref-lang').value } });
  });
});
$('signout-btn').addEventListener('click', async () => { await A_.signOut(); location.href = '/'; });
const dlg = $('delete-dialog');
$('delete-btn').addEventListener('click', () => dlg.showModal());
dlg.addEventListener('close', async () => {
  if (dlg.returnValue !== 'yes') return;
  try { await A('/me', { method: 'DELETE' }); await A_.signOut(); alert(t('settings.deleted')); location.href = '/'; }
  catch (e) { toast(t('toast.error')); }
});
paint();
