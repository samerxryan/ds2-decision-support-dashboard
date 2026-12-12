// Redirection d'entrée selon l'état de session.
import { getMe } from './api.js';

try {
  const user = await getMe();
  window.location.replace(user ? '/dashboard' : '/login');
} catch (error) {
  document.getElementById('app').innerHTML = `<div class="state" style="min-height:100vh">
    <h3>Application indisponible</h3>
    <p>${error.message}</p>
    <a class="btn btn-secondary btn-sm" href="/login">Réessayer</a>
  </div>`;
}
