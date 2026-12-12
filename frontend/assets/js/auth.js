// Page de connexion.
import { getMe, login } from './api.js';
import { icon } from './icons.js';
import { esc, qs } from './ui.js';

const form = qs('#login-form');
const errorBox = qs('#login-error');
const submitButton = qs('#login-submit');

function showError(message) {
  errorBox.hidden = false;
  errorBox.innerHTML = `${icon('alert')}<span>${esc(message)}</span>`;
}

// Redirection immédiate si une session est déjà active.
getMe().then((user) => {
  if (user) window.location.replace('/dashboard');
}).catch(() => { /* la page reste utilisable hors ligne */ });

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  errorBox.hidden = true;
  const email = qs('#email').value.trim();
  const password = qs('#password').value;
  if (!email || !password) {
    showError('Renseignez votre adresse e-mail et votre mot de passe.');
    (!email ? qs('#email') : qs('#password')).focus();
    return;
  }
  submitButton.disabled = true;
  submitButton.classList.add('is-loading');
  try {
    await login(email, password);
    window.location.replace('/dashboard');
  } catch (error) {
    showError(error.status === 401
      ? 'Adresse e-mail ou mot de passe incorrect.'
      : error.message || 'Connexion impossible. Réessayez.');
    submitButton.disabled = false;
    submitButton.classList.remove('is-loading');
    qs('#password').focus();
    qs('#password').select();
  }
});
