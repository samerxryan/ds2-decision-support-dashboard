// Coquille applicative : navigation, barre supérieure et session.
import { getMe, logout } from './api.js';
import { icon } from './icons.js';
import { esc, qs, roleLabel, toast } from './ui.js';

const NAV = [
  { key: 'dashboard', label: 'Tableau de bord', href: '/dashboard', icon: 'dashboard' },
  { key: 'projects', label: 'Projets', href: '/projects', icon: 'folder' },
];

export async function initShell({ active, title, subtitle = '', actions = [], breadcrumb = '' }) {
  let user;
  try {
    user = await getMe();
  } catch (error) {
    document.getElementById('app').innerHTML = `<div class="state" style="min-height:100vh"><div class="state-icon" style="background:var(--danger-soft);color:var(--danger)">${icon('alert')}</div><h3>Connexion au serveur impossible</h3><p>${esc(error.message)}</p><a class="btn btn-secondary btn-sm" href="/login">Revenir à la connexion</a></div>`;
    throw error;
  }
  if (!user) {
    window.location.replace('/login');
    throw new Error('Session expirée');
  }

  const admin = user.roles?.includes('admin');
  const navItems = admin ? [...NAV, { key: 'admin', label: 'Utilisateurs', href: '/admin', icon: 'users' }] : NAV;

  const root = document.getElementById('app');
  root.innerHTML = `
    <a class="skip-link" href="#main">Aller au contenu principal</a>
    <div class="app-shell" id="app-shell">
      <aside class="sidebar" aria-label="Navigation principale">
        <div class="sidebar-brand">
          <span class="brand-mark" aria-hidden="true">DS2</span>
          <div>
            <div class="brand-name">Conduite de projet</div>
            <div class="brand-sub">Aide à la décision</div>
          </div>
        </div>
        <nav class="sidebar-nav">
          <div class="nav-section">Pilotage</div>
          ${navItems.map((item) => `
            <a class="nav-link ${item.key === active || (active === 'project' && item.key === 'projects') ? 'is-active' : ''}"
               href="${item.href}" ${item.key === active ? 'aria-current="page"' : ''}>
              ${icon(item.icon)}<span>${esc(item.label)}</span>
            </a>`).join('')}
          <div class="nav-section" style="margin-top:auto">Session</div>
          <button class="nav-link" type="button" id="logout-button">
            ${icon('logout')}<span>Déconnexion</span>
          </button>
        </nav>
        <div class="sidebar-foot">
          <span class="avatar" aria-hidden="true">${esc(initialsOf(user.full_name))}</span>
          <div class="meta">
            <strong title="${esc(user.full_name)}">${esc(user.full_name)}</strong>
            <span>${esc(roleLabel(user.roles))}</span>
          </div>
        </div>
      </aside>
      <button type="button" class="nav-backdrop" aria-label="Fermer le menu de navigation"></button>
      <div class="main-wrap">
        <header class="topbar">
          <button type="button" class="icon-btn dark menu-toggle" id="menu-toggle" aria-label="Ouvrir le menu de navigation" aria-expanded="false">${icon('menu')}</button>
          <div class="topbar-titles">
            ${breadcrumb || ''}
            <h1 id="page-title">${esc(title)}</h1>
            <div class="sub" id="page-subtitle">${esc(subtitle)}</div>
          </div>
          <div class="topbar-actions" id="topbar-actions"></div>
        </header>
        <main class="main" id="main" tabindex="-1"></main>
      </div>
    </div>`;

  renderActions(actions);

  const shell = qs('#app-shell');
  const backdrop = qs('.nav-backdrop');
  const toggle = qs('#menu-toggle');
  const closeNav = () => {
    shell.classList.remove('nav-open');
    toggle.setAttribute('aria-expanded', 'false');
  };
  toggle.addEventListener('click', () => {
    const open = shell.classList.toggle('nav-open');
    toggle.setAttribute('aria-expanded', String(open));
  });
  backdrop.addEventListener('click', closeNav);
  qs('#logout-button').addEventListener('click', async () => {
    await logout();
    window.location.replace('/login');
  });

  return {
    user,
    main: qs('#main'),
    setTitle(nextTitle, nextSubtitle = '') {
      qs('#page-title').textContent = nextTitle;
      qs('#page-subtitle').textContent = nextSubtitle;
      document.title = `${nextTitle} — Tableau de bord DS2`;
    },
    setActions(nextActions) {
      renderActions(nextActions);
    },
  };
}

function renderActions(actions) {
  const container = qs('#topbar-actions');
  if (!container) return;
  container.innerHTML = '';
  (actions || []).forEach((action, index) => {
    const element = document.createElement(action.href ? 'a' : 'button');
    if (action.href) element.href = action.href;
    else element.type = 'button';
    element.className = `btn btn-${action.variant || 'secondary'} ${action.compact ? 'btn-sm' : ''}`;
    if (action.id) element.id = action.id;
    element.innerHTML = `${action.icon ? icon(action.icon) : ''}<span class="btn-label">${esc(action.label)}</span>`;
    if (action.title) element.title = action.title;
    if (action.onClick) element.addEventListener('click', action.onClick);
    container.appendChild(element);
  });
}

function initialsOf(name) {
  return String(name || '?').trim().split(/\s+/).slice(0, 2).map((part) => part[0]?.toUpperCase() || '').join('');
}

export function handleError(error) {
  if (error?.status === 401) {
    toast('Votre session a expiré. Reconnectez-vous.', 'warning');
    window.setTimeout(() => window.location.replace('/login'), 900);
    return true;
  }
  return false;
}

export default initShell;
