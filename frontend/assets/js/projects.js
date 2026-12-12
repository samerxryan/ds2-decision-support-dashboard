// Liste des projets, création et archivage.
import { getEnums, request } from './api.js';
import initShell, { handleError } from './layout.js';
import {
  confirmDialog, debounce, emptyState, errorState, esc, field, fmtDate, fmtMoney,
  loadingState, openModal, progressRow, qs, readForm, skeletonTable, statusChip, toast,
} from './ui.js';

const shell = await initShell({
  active: 'projects',
  title: 'Projets',
  subtitle: 'Créez, consultez et archivez les projets dont vous êtes responsable ou membre.',
  actions: [
    { label: 'Nouveau projet', icon: 'plus', variant: 'primary', id: 'new-project' },
  ],
});

const canCreate = shell.user.roles?.includes('admin') || shell.user.roles?.includes('project_manager');
const state = { projects: [], dashboard: new Map(), query: '', status: '', archived: false, loading: false };
let enums = null;

function canManage(project) {
  return shell.user.roles?.includes('admin') || project.owner_id === shell.user.id;
}

async function load() {
  state.loading = true;
  shell.main.innerHTML = `<div class="card"><div class="card-head"><h2>Chargement des projets…</h2></div>${skeletonTable(5)}</div>`;
  try {
    const params = new URLSearchParams({ per_page: '50' });
    if (state.query) params.set('q', state.query);
    if (state.status) params.set('status', state.status);
    if (state.archived) params.set('include_archived', 'true');
    const [projectsResponse, dashboard] = await Promise.all([
      request(`/projects?${params.toString()}`),
      request('/dashboard').catch(() => null),
    ]);
    state.projects = projectsResponse.data;
    state.dashboard = new Map((dashboard?.projects || []).map((card) => [card.project.id, card]));
    render();
  } catch (error) {
    if (handleError(error)) return;
    shell.main.innerHTML = errorState(error.message, 'retry-projects');
    qs('#retry-projects')?.addEventListener('click', load);
  } finally {
    state.loading = false;
  }
}

function render() {
  const projects = state.projects;
  shell.main.innerHTML = `
    <div class="card page-section">
      <div class="card-head">
        <div>
          <h2>Tous les projets</h2>
          <div class="card-sub">${state.projects.length} projet(s) affiché(s)</div>
        </div>
        <span class="spacer"></span>
        <div class="inline-form" style="align-items:center">
          <label class="visually-hidden" for="project-search">Rechercher</label>
          <input class="input" type="search" id="project-search" placeholder="Rechercher un projet…" value="${esc(state.query)}" style="min-width:220px;height:36px">
          <label class="visually-hidden" for="project-status">Statut</label>
          <select class="select" id="project-status" style="width:auto;height:36px;min-height:36px">
            <option value="">Tous les statuts</option>
            ${[['planned', 'Planifié'], ['in_progress', 'En cours'], ['on_hold', 'En pause'], ['completed', 'Terminé'], ['archived', 'Archivé']]
              .map(([value, text]) => `<option value="${value}" ${state.status === value ? 'selected' : ''}>${text}</option>`).join('')}
          </select>
          <label class="row small" style="gap:6px;white-space:nowrap;cursor:pointer">
            <input type="checkbox" id="include-archived" ${state.archived ? 'checked' : ''}> Inclure les archivés
          </label>
        </div>
      </div>
      ${projects.length ? `
        <div class="table-wrap">
          <table class="data">
            <thead><tr>
              <th scope="col">Projet</th>
              <th scope="col">Statut</th>
              <th scope="col">Responsable</th>
              <th scope="col">Échéance</th>
              <th scope="col" class="num">Avancement</th>
              <th scope="col" class="num">Budget</th>
              <th scope="col">Alertes</th>
              <th scope="col" class="actions">Actions</th>
            </tr></thead>
            <tbody>
              ${projects.map((project) => {
                const card = state.dashboard.get(project.id);
                const alerts = (card?.alerts || []).filter((alert) => alert.level === 'danger' || alert.level === 'warning');
                return `<tr>
                  <td>
                    <a class="cell-title" href="/project?id=${esc(project.id)}" style="text-decoration:none">${esc(project.name)}</a>
                    <div class="cell-sub">${esc(project.description || 'Aucune description')}</div>
                  </td>
                  <td>${statusChip(project.status)}</td>
                  <td>${esc(project.owner?.full_name || '—')}</td>
                  <td class="small">${esc(fmtDate(project.end_date, 'Non renseignée'))}</td>
                  <td class="num" style="min-width:130px">${card ? progressRow(card.progress) : '<span class="muted small">—</span>'}</td>
                  <td class="num">${esc(fmtMoney(project.budget, project.currency))}<div class="cell-sub">${card ? `${card.actual_total === null ? '—' : fmtMoney(card.actual_total, project.currency)} réel` : ''}</div></td>
                  <td>${alerts.length ? `<span class="chip chip-${alerts.some((a) => a.level === 'danger') ? 'critical' : 'high'}"><span class="dot"></span>${alerts.length} alerte(s)</span>` : '<span class="chip chip-done"><span class="dot"></span>Aucune</span>'}</td>
                  <td class="actions">
                    <a class="btn btn-secondary btn-sm" href="/project?id=${esc(project.id)}">Ouvrir</a>
                    ${canManage(project) && !project.archived_at ? `<button class="btn btn-danger-ghost btn-sm" data-archive="${esc(project.id)}" data-name="${esc(project.name)}">Archiver</button>` : ''}
                  </td>
                </tr>`;
              }).join('')}
            </tbody>
          </table>
        </div>` : emptyState({
          title: 'Aucun projet trouvé',
          text: state.query || state.status ? 'Aucun projet ne correspond à ces critères.' : 'Créez votre premier projet pour structurer les phases, les tâches et le suivi.',
          actionLabel: canCreate ? 'Créer un projet' : '',
          actionId: 'empty-create',
        })}
    </div>`;

  qs('#project-search')?.addEventListener('input', debounce((event) => {
    state.query = event.target.value;
    load();
  }, 300));
  qs('#project-status')?.addEventListener('change', (event) => {
    state.status = event.target.value;
    load();
  });
  qs('#include-archived')?.addEventListener('change', (event) => {
    state.archived = event.target.checked;
    load();
  });
  qs('#empty-create')?.addEventListener('click', openCreateProject);
  document.querySelectorAll('[data-archive]').forEach((button) => {
    button.addEventListener('click', () => archiveProject(button.dataset.archive, button.dataset.name));
  });
}

async function archiveProject(id, name) {
  const confirmed = await confirmDialog({
    title: 'Archiver ce projet ?',
    message: `Le projet « ${name} » sera archivé. Il restera consultable en activant « Inclure les archivés », mais ne sera plus modifiable comme un projet actif.`,
    confirmLabel: 'Archiver',
    danger: true,
  });
  if (!confirmed) return;
  try {
    await request(`/projects/${id}`, { method: 'DELETE' });
    toast('Le projet a été archivé.');
    load();
  } catch (error) {
    handleError(error) || toast(error.message, 'danger');
  }
}

async function openCreateProject() {
  if (!canCreate) {
    toast("Seul un chef de projet ou un administrateur peut créer un projet.", 'warning');
    return;
  }
  enums = enums || await getEnums();
  const body = `
    <div class="form-grid">
      ${field({ label: 'Nom du projet', name: 'name', required: true, placeholder: 'Ex. Portail de suivi des demandes' })}
      ${field({ label: 'Méthodologie', name: 'methodology', type: 'select', options: [{ value: '', label: 'À définir' }, ...enums.methodologies.map((value) => ({ value, label: enums.methodology_labels[value] }))] })}
      <div class="full">${field({ label: 'Description', name: 'description', type: 'textarea', rows: 2, placeholder: 'Objet et périmètre du projet' })}</div>
      <div class="full">${field({ label: 'Objectifs', name: 'objective', type: 'textarea', rows: 2, placeholder: 'Résultats attendus et bénéfices' })}</div>
      <div class="full">${field({ label: 'Critères de réussite et de qualité', name: 'success_criteria', type: 'textarea', rows: 2, placeholder: 'Ex. délai moyen < 5 jours, zéro demande perdue' })}</div>
      ${field({ label: 'Statut initial', name: 'status', type: 'select', value: 'planned', options: enums.project_statuses.filter((s) => s !== 'archived').map((value) => ({ value, label: enums.project_status_labels[value] })) })}
      ${field({ label: 'Devise', name: 'currency', value: 'TND', hint: 'Code ISO sur 3 lettres (TND, EUR, USD).' })}
      ${field({ label: 'Date de début', name: 'start_date', type: 'date' })}
      ${field({ label: 'Date de fin', name: 'end_date', type: 'date' })}
      ${field({ label: 'Budget total', name: 'budget', type: 'number', step: '0.01', hint: 'Laissez vide si le budget n’est pas encore connu.' })}
    </div>`;
  const created = await openModal({
    title: 'Créer un projet',
    sub: 'Définissez le cadre du projet. Les phases et tâches s’ajoutent ensuite depuis le projet.',
    body,
    submitLabel: 'Créer le projet',
    size: 'modal-lg',
    async onSubmit(form, { setError }) {
      const data = readForm(form);
      if (!data.name) { setError('Le nom du projet est obligatoire.'); return false; }
      if (data.start_date && data.end_date && data.end_date < data.start_date) {
        setError('La date de fin doit être postérieure à la date de début.');
        return false;
      }
      const project = await request('/projects', { method: 'POST', body: data });
      toast('Projet créé.');
      window.location.href = `/project?id=${project.id}`;
      return true;
    },
  });
  return created;
}

qs('#new-project')?.addEventListener('click', openCreateProject);
if (!canCreate) {
  const button = qs('#new-project');
  if (button) button.hidden = true;
}

const params = new URLSearchParams(window.location.search);
await load();
if (params.get('new') === '1' && canCreate) openCreateProject();
