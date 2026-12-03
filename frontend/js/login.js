import { ready, t, auth, signedInHint } from './core.js';

const btn = document.getElementById('google-btn'), err = document.getElementById('login-error');
const label = btn.querySelector('[data-label]');
const next = new URLSearchParams(location.search).get('next');
const dest = next && next.startsWith('/') && !next.startsWith('//') ? next : '/dashboard';
const CODES = {
  'auth/popup-blocked': 'err_popup_blocked',
  'auth/popup-closed-by-user': 'err_cancelled', 'auth/cancelled-popup-request': 'err_cancelled',
  'auth/network-request-failed': 'err_network', 'auth/unauthorized-domain': 'err_domain', 'app/server': 'err_server',
};
await ready;
if (signedInHint()) (await auth()).currentUser().then((u) => u && location.replace(dest));

btn.addEventListener('click', async () => {
  err.textContent = '';
  btn.disabled = true; btn.setAttribute('aria-busy', 'true');
  const icon = btn.firstElementChild; const spin = document.createElement('span'); spin.className = 'spinner';
  icon.replaceWith(spin); label.textContent = t('login.signing_in');
  try {
    await (await auth()).signInWithGoogle();
    location.replace(dest);
  } catch (e) {
    err.textContent = t('login.' + (CODES[e.code] || 'err_generic'));
    spin.replaceWith(icon); label.textContent = t('login.google');
    btn.disabled = false; btn.removeAttribute('aria-busy');
  }
});
