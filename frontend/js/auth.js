// Google-only Firebase auth. Loaded on demand by core.auth().
import { initializeApp } from 'https://www.gstatic.com/firebasejs/10.14.1/firebase-app.js';
import { getAuth, GoogleAuthProvider, signInWithPopup, onAuthStateChanged, signOut as fbSignOut } from 'https://www.gstatic.com/firebasejs/10.14.1/firebase-auth.js';

// Public web config (not a secret: Firebase web API keys identify the project only).
const app = initializeApp({
  apiKey: 'AIzaSyBQwJ4VgYqW7NtumOusPFbXBqyPps9u3KQ',
  authDomain: 'floodwatch-007.firebaseapp.com',
  projectId: 'floodwatch-007',
  appId: '1:381987731909:web:f2d2a46fdc7e4910aef3ac',
});
const fbAuth = getAuth(app);
const firstState = new Promise((res) => { const off = onAuthStateChanged(fbAuth, (u) => { off(); res(u); }); });
const hint = (on) => { try { on ? localStorage.setItem('fw_signed_in', '1') : localStorage.removeItem('fw_signed_in'); } catch (e) {} };

export async function currentUser() { const u = await firstState; hint(!!(fbAuth.currentUser || u)); return fbAuth.currentUser || u; }

export async function idToken() {
  const u = await currentUser();
  if (!u) { const e = new Error('signed out'); e.status = 401; throw e; }
  return u.getIdToken();
}

export async function signInWithGoogle() {
  const cred = await signInWithPopup(fbAuth, new GoogleAuthProvider());
  const res = await fetch('/api/v1/auth/session', { method: 'POST', headers: { Authorization: `Bearer ${await cred.user.getIdToken()}` } });
  if (!res.ok) { const e = new Error('server'); e.code = 'app/server'; throw e; }
  hint(true);
  return res.json();
}

export async function signOut() { hint(false); await fbSignOut(fbAuth); }

// Redirect to /login when a private page is opened while signed out.
export async function requireUser() {
  const u = await currentUser();
  if (!u) { location.replace('/login?next=' + encodeURIComponent(location.pathname)); return new Promise(() => {}); }
  return u;
}
