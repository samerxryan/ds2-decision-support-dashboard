// Page Utilisateurs : gestion des comptes et des rôles (administrateur).
import { getEnums, request } from './api.js';
import { icon } from './icons.js';
import initShell, { handleError } from './layout.js';
import {
  avatar, confirmDialog, emptyState, errorState, esc, field, fmtDate, openModal, qs, qsa,
  roleLabel, skeletonTable, toast,
} from './ui.js';

const shell = await initShell({
  active: 'admin',
  title: 'Utilisateurs',
  subtitle: 'Créez les comptes, attribuez les rôles et activez ou désactivez les accès.',
});

const isAdmin = shell.user.roles?.includes('admin');
const state = { users: [], enums: null, query: '' };

async function load() {
  shell.main.innerHTML = `<div class="card"><div class="card-head"><h2>Chargement des comptes…</h2></div>${skeletonTable(4)}</div>`;
  try {
    const [usersResponse, enums] = await Promise.all([
      request('/users?per_page=100'),
      state.enums ? Promise.resolve(state.enums) : getEnums(),
    ]);
    state.enums = enums;
    state.users = usersResponse.data;
    render();
  } catch (error) {
    if (handleError(error)) return;
    shell.main.innerHTML = errorState(error.message, 'retry-users');
    qs('#retry-users')?.addEventListener('click', load);
  }
}

function roleChips(roles) {
  return (roles || []).map((role) => `<span class="chip chip-${esc(role === 'project_manager' ? 'medium' : role === 'team_member' ? 'contributor' : role)}">${esc(state.enums?.role_labels?.[role] || roleLabel([role]))}</span>`).join(' ');
}

function render() {
  if (!isAdmin) {
    shell.main.innerHTML = `<div class="card">${emptyState({
      title: 'Accès réservé à l’administrateur',
      text: 'Seul un compte administrateur peut gérer les utilisateurs.',
      iconName: 'lock',
    })}</div>`;
    return;
  }
  const term = state.query.trim().toLowerCase();
  const users = term
    ? state.users.filter((user) => `${user.full_name} ${user.email}`.toLowerCase().includes(term))
    : state.users;
  const activeCount = state.users.filter((user) => user.is_active).length;

  shell.main.innerHTML = `
    <div class="dashboard-grid page-section">
      <div class="card col-3"><div class="kpi">
        <div class="kpi-top"><div><div class="kpi-label">Comptes</div><div class="kpi-value">${state.users.length}</div></div><span class="kpi-accent tone-primary">${icon('users')}</span></div>
        <div class="kpi-context">${activeCount} actif(s) · ${state.users.length - activeCount} désactivé(s)</div>
      </div></div>
      <div class="card col-9">
        <div class="card-head">
          <div><h2>Comptes utilisateurs</h2><div class="card-sub">Un compte désactivé ne peut plus se connecter, mais ses données historiques restent visibles.</div></div>
          <span class="spacer"></span>
          <div class="inline-form" style="align-items:center">
            <label class="visually-hidden" for="user-search">Rechercher un utilisateur</label>
            <input class="input" type="search" id="user-search" placeholder="Nom ou e-mail…" value="${esc(state.query)}" style="min-width:220px;height:36px">
            <button class="btn btn-primary btn-sm" id="new-user" type="button">${icon('userPlus')} Nouveau compte</button>
          </div>
        </div>
        ${users.length ? `<div class="table-wrap"><table class="data">
          <thead><tr><th>Utilisateur</th><th>Rôles</th><th>Fonction</th><th>Statut</th><th>Créé le</th><th class="actions">Actions</th></tr></thead>
          <tbody>${users.map((user) => `<tr>
            <td><div class="row">${avatar(user.full_name)}<div style="min-width:0">
              <div class="cell-title">${esc(user.full_name)}${user.id === shell.user.id ? ' <span class="small muted">(vous)</span>' : ''}</div>
              <div class="cell-sub">${esc(user.email)}</div>
            </div></div></td>
            <td><div class="row wrap" style="gap:4px">${roleChips(user.roles) || '<span class="muted small">—</span>'}</div></td>
            <td class="small">${esc(user.job_title || '—')}</td>
            <td>${user.is_active ? '<span class="chip chip-passed"><span class="dot"></span>Actif</span>' : '<span class="chip chip-archived"><span class="dot"></span>Désactivé</span>'}</td>
            <td class="small">${esc(fmtDate((user.created_at || '').slice(0, 10), '—'))}</td>
            <td class="actions">
              <div class="row" style="gap:4px;justify-content:flex-end">
                <button class="btn btn-ghost btn-sm btn-icon" data-edit-user="${esc(user.id)}" title="Modifier le compte" aria-label="Modifier ${esc(user.full_name)}">${icon('edit')}</button>
                ${user.id === shell.user.id ? '' : `<button class="btn ${user.is_active ? 'btn-danger-ghost' : 'btn-secondary'} btn-sm" data-toggle-user="${esc(user.id)}" data-active="${user.is_active}" data-name="${esc(user.full_name)}">${user.is_active ? 'Désactiver' : 'Activer'}</button>`}
              </div>
            </td>
          </tr>`).join('')}</tbody>
        </table></div>` : emptyState({
          title: 'Aucun compte trouvé',
          text: state.query ? 'Aucun compte ne correspond à cette recherche.' : 'Créez le premier compte utilisateur.',
          iconName: 'users',
          actionLabel: 'Nouveau compte',
          actionId: 'empty-new-user',
        })}
      </div>
    </div>`;

  qs('#new-user')?.addEventListener('click', () => openUserModal());
  qs('#empty-new-user')?.addEventListener('click', () => openUserModal());
  let timer = null;
  qs('#user-search')?.addEventListener('input', (event) => {
    window.clearTimeout(timer);
    timer = window.setTimeout(() => { state.query = event.target.value; render(); }, 200);
  });
  qsa('[data-edit-user]').forEach((button) => {
    button.addEventListener('click', () => {
      const user = state.users.find((item) => item.id === button.dataset.editUser);
      if (user) openUserModal(user);
    });
  });
  qsa('[data-toggle-user]').forEach((button) => {
    button.addEventListener('click', async () => {
      const active = button.dataset.active === 'true';
      const confirmed = await confirmDialog({
        title: active ? 'Désactiver ce compte ?' : 'Activer ce compte ?',
        message: active
          ? `${button.dataset.name} ne pourra plus se connecter. Ses affectations et son historique sont conservés.`
          : `${button.dataset.name} pourra de nouveau se connecter.`,
        confirmLabel: active ? 'Désactiver' : 'Activer',
        danger: active,
      });
      if (!confirmed) return;
      try {
        await request(`/users/${button.dataset.toggleUser}/status`, { method: 'PATCH', body: { is_active: !active } });
        toast(active ? 'Compte désactivé.' : 'Compte activé.');
        await load();
      } catch (error) {
        if (!handleError(error)) toast(error.message, 'danger');
      }
    });
  });
}

function roleCheckboxes(user) {
  const roles = state.enums?.roles || ['admin', 'project_manager', 'team_member', 'viewer'];
  const selected = new Set(user?.roles || ['team_member']);
  return `<div class="stack" style="gap:8px">${roles.map((role) => `<label class="row small" style="gap:8px;cursor:pointer">
    <input type="checkbox" name="roles" value="${esc(role)}" ${selected.has(role) ? 'checked' : ''}> ${esc(state.enums?.role_labels?.[role] || roleLabel([role]))}
  </label>`).join('')}</div>`;
}

async function openUserModal(user = null) {
  const editing = Boolean(user);
  await openModal({
    title: editing ? 'Modifier le compte' : 'Nouveau compte',
    sub: editing ? 'Modifier les informations et les rôles du compte.' : 'Le mot de passe doit contenir au moins 8 caractères.',
    body: `<div class="form-grid">
      ${field({ label: 'Nom complet', name: 'full_name', required: true, value: user?.full_name || '' })}
      ${field({ label: 'Adresse e-mail', name: 'email', type: 'email', required: true, value: user?.email || '' })}
      ${editing ? '' : field({ label: 'Mot de passe provisoire', name: 'password', type: 'password', required: true, attrs: 'autocomplete="new-password" minlength="8"', hint: 'Communiquez-le à l’utilisateur par un canal sûr.' })}
      ${field({ label: 'Fonction', name: 'job_title', value: user?.job_title || '', placeholder: 'Ex. Chef de projet SI' })}
      <div class="full"><label style="display:block;margin-bottom:8px;font-size:12.5px;font-weight:600;color:var(--muted-strong)">Rôles <span class="req">*</span></label>${roleCheckboxes(user)}</div>
    </div>`,
    submitLabel: editing ? 'Enregistrer le compte' : 'Créer le compte',
    async onSubmit(form, { setError }) {
      const data = {};
      ['full_name', 'email', 'job_title', 'password'].forEach((name) => {
        const input = qs(`[name="${name}"]`, form);
        if (input && input.value.trim()) data[name] = input.value.trim();
      });
      const roles = qsa('input[name="roles"]:checked', form).map((input) => input.value);
      if (!data.full_name) { setError('Le nom complet est obligatoire.'); return false; }
      if (!data.email) { setError('L’adresse e-mail est obligatoire.'); return false; }
      if (!roles.length) { setError('Sélectionnez au moins un rôle.'); return false; }
      if (!editing && !data.password) { setError('Le mot de passe provisoire est obligatoire.'); return false; }
      data.roles = roles;
      try {
        if (editing) await request(`/users/${user.id}`, { method: 'PATCH', body: data });
        else await request('/users', { method: 'POST', body: data });
      } catch (error) {
        const first = Object.values(error?.details || {})[0];
        setError(first || error.message);
        return false;
      }
      toast(editing ? 'Compte mis à jour.' : 'Compte créé.');
      await load();
      return true;
    },
  });
}

await load();
