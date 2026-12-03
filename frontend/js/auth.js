// Firebase Web SDK (v10 CDN) + custom FloodWatch Karnataka auth flow
import { initializeApp } from 'https://www.gstatic.com/firebasejs/10.14.1/firebase-app.js';
import {
  getAuth,
  GoogleAuthProvider,
  signInWithPopup,
  signInWithEmailAndPassword,
  createUserWithEmailAndPassword,
  sendEmailVerification,
  sendPasswordResetEmail,
} from 'https://www.gstatic.com/firebasejs/10.14.1/firebase-auth.js';

const firebaseConfig = {
  apiKey: 'AIzaSyBQwJ4VgYqW7NtumOusPFbXBqyPps9u3KQ',
  authDomain: 'floodwatch-007.firebaseapp.com',
  projectId: 'floodwatch-007',
  storageBucket: 'floodwatch-007.firebasestorage.app',
  messagingSenderId: '381987731909',
  appId: '1:381987731909:web:f2d2a46fdc7e4910aef3ac',
  measurementId: 'G-7NY9DQXHFM',
};

const app = initializeApp(firebaseConfig);
const auth = getAuth(app);
const googleProvider = new GoogleAuthProvider();

async function syncBackendSession(user) {
  const token = await user.getIdToken();
  localStorage.setItem('fw_id_token', token);
  const res = await fetch('/api/v1/auth/session', {
    method: 'POST',
    headers: { Authorization: `Bearer ${token}` },
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || 'Failed to initialize session');
  }
  window.location.href = '/dashboard';
}

function showError(msg) {
  const el = document.getElementById('auth-error');
  if (el) el.textContent = msg;
}

document.addEventListener('DOMContentLoaded', () => {
  const togglePwd = document.getElementById('toggle-password');
  const pwdInput = document.getElementById('password');
  const emailInput = document.getElementById('email');
  const form = document.getElementById('auth-form');
  const registerBtn = document.getElementById('register-btn');
  const googleBtn = document.getElementById('google-signin-btn');
  const forgotLink = document.getElementById('forgot-password-link');

  if (togglePwd && pwdInput) {
    togglePwd.addEventListener('click', () => {
      const isPwd = pwdInput.type === 'password';
      pwdInput.type = isPwd ? 'text' : 'password';
      togglePwd.textContent = isPwd ? 'Hide' : 'Show';
    });
  }

  if (googleBtn) {
    googleBtn.addEventListener('click', async () => {
      showError('');
      try {
        const cred = await signInWithPopup(auth, googleProvider);
        await syncBackendSession(cred.user);
      } catch (err) {
        showError(err.message);
      }
    });
  }

  if (form) {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      showError('');
      try {
        const cred = await signInWithEmailAndPassword(auth, emailInput.value.trim(), pwdInput.value);
        await syncBackendSession(cred.user);
      } catch (err) {
        showError(err.message);
      }
    });
  }

  if (registerBtn) {
    registerBtn.addEventListener('click', async () => {
      showError('');
      try {
        const cred = await createUserWithEmailAndPassword(auth, emailInput.value.trim(), pwdInput.value);
        await sendEmailVerification(cred.user);
        await syncBackendSession(cred.user);
      } catch (err) {
        showError(err.message);
      }
    });
  }

  if (forgotLink) {
    forgotLink.addEventListener('click', async (e) => {
      e.preventDefault();
      showError('');
      const email = emailInput?.value?.trim();
      if (!email) {
        showError('Enter your email address first.');
        return;
      }
      try {
        await sendPasswordResetEmail(auth, email);
        showError('Password reset email sent. Check your inbox.');
      } catch (err) {
        showError(err.message);
      }
    });
  }
});
