// Page projet : coquille, synthèse, équipe et journal.
import { getEnums, request } from './api.js';
import { budgetBars, donut } from './charts.js';
import { icon } from './icons.js';
import initShell, { handleError } from './layout.js';
import {
  avatar, avatarStack, confirmDialog, downloadCsv, emptyState, errorState, esc, field,
  fmtDate, fmtDateTime, fmtMoney, fmtNum, fmtPct, infoTip, label, loadingState,
  openModal, progressRow, qs, readForm, skeletonTable, statusChip, taskChip, toast, todayIso,
} from './ui.js';
import { renderTasksTab, openPhaseModal, openTaskModal, openTaskDetail } from './tasks-view.js';
import { renderGanttTab, renderPertTab } from './planning-view.js';
import { renderCostsTab, renderQualityTab, renderRisksTab, renderDecisionsTab } from './tracking-view.js';

const projectId = new URLSearchParams(window.location.search).get('id');
if (!projectId) window.location.replace('/projects');

const shell = await initShell({
  active: 'projects',
  title: 'Projet',
  subtitle: 'Chargement…',
  breadcrumb: `<div class="breadcrumb"><a href="/projects">Projets</a>${icon('chevronRight')}<span>Détail</span></div>`,
  actions: [{ label: 'Retour aux projets', icon: 'folder', variant: 'secondary', href: '/projects' }],
});

const TABS = [
  { key: 'summary', label: 'Synthèse', icon: 'dashboard' },
  { key: 'tasks', label: 'Phases et tâches', icon: 'layers' },
  { key: 'team', label: 'Équipe', icon: 'users' },
  { key: 'gantt', label: 'Gantt', icon: 'calendar' },
  { key: 'pert', label: 'Réseau PERT', icon: 'network' },
  { key: 'costs', label: 'Coûts et qualité', icon: 'wallet' },
  { key: 'risks', label: 'Risques et décisions', icon: 'shield' },
  { key: 'journal', label: 'Journal', icon: 'activity' },
];

const ctx = {
  projectId,
  shell,
  user: shell.user,
  enums: null,
  project: null,
  metrics: null,
  gantt: null,
  pert: null,
  costs: [],
  quality: [],
  risks: [],
  decisions: [],
  activity: [],
  errors: {},
  tab: (window.location.hash || '#summary').slice(1),
  canManage: false,
  canContribute: false,
  lateTaskIds: new Set(),
  reload: null,
  setTab: null,
  openTaskDetail: null,
};

function currentTasks() {
  return (ctx.project?.phases || []).flatMap((phase) => phase.tasks.map((task) => ({ ...task, phase_name: phase.name })));
}

async function loadData() {
  const results = await Promise.allSettled([
    request(`/projects/${projectId}`),
    request(`/projects/${projectId}/dashboard`),
    request(`/projects/${projectId}/schedule/gantt`),
    request(`/projects/${projectId}/schedule/pert`),
    request(`/projects/${projectId}/costs`),
    request(`/projects/${projectId}/quality-checks`),
    request(`/projects/${projectId}/risks`),
    request(`/projects/${projectId}/decisions`),
    request(`/projects/${projectId}/activity`),
  ]);
  const keys = ['project', 'metrics', 'gantt', 'pert', 'costs', 'quality', 'risks', 'decisions', 'activity'];
  const arrayKeys = new Set(['costs', 'quality', 'risks', 'decisions', 'activity']);

  if (results[0].status === 'rejected') {
    const error = results[0].reason;
    if (error?.status === 401) { handleError(error); return false; }
    shell.main.innerHTML = errorState(error?.status === 404 ? 'Ce projet est introuvable ou vous n’y avez pas accès.' : error.message, 'retry-project');
    qs('#retry-project')?.addEventListener('click', async () => { await reload(); });
    return false;
  }

  results.forEach((result, index) => {
    const key = keys[index];
    if (index === 0) {
      ctx.project = result.value;
      return;
    }
    if (result.status === 'fulfilled') {
      const value = result.value;
      if (arrayKeys.has(key)) ctx[key] = value.data || [];
      else if (key === 'metrics') ctx.metrics = value.metrics;
      else ctx[key] = value;
      delete ctx.errors[key];
    } else {
      ctx.errors[key] = result.reason?.message || 'Erreur de chargement';
      if (arrayKeys.has(key)) ctx[key] = [];
    }
  });

  ctx.canManage = Boolean(ctx.project.permissions?.can_manage);
  ctx.canContribute = Boolean(ctx.project.permissions?.can_contribute);
  if (!ctx.enums) {
    try { ctx.enums = await getEnums(); } catch { ctx.enums = null; }
  }
  ctx.lateTaskIds = new Set((ctx.metrics?.late_tasks?.items || []).map((item) => item.id));
  shell.setTitle(ctx.project.name, `${label(ctx.project.methodology)} · ${fmtDate(ctx.project.start_date, 'début non renseigné')} → ${fmtDate(ctx.project.end_date, 'fin non renseignée')}`);
  document.title = `${ctx.project.name} — Tableau de bord DS2`;
  return true;
}

async function reload() {
  const ok = await loadData();
  if (ok) render();
}

function render() {
  if (!TABS.some((tab) => tab.key === ctx.tab)) ctx.tab = 'summary';
  shell.setActions([
    ...(ctx.canManage ? [{ label: 'Modifier le projet', icon: 'edit', variant: 'secondary', id: 'edit-project' }] : []),
    { label: 'Retour aux projets', icon: 'folder', variant: 'secondary', href: '/projects' },
  ]);
  qs('#edit-project')?.addEventListener('click', openProjectEdit);

  shell.main.innerHTML = `
    ${projectHeader()}
    <div class="card" style="margin-bottom:20px">
      <div class="tabs" role="tablist" aria-label="Sections du projet">
        ${TABS.map((tab) => `<button class="tab" role="tab" id="tab-${tab.key}" aria-selected="${ctx.tab === tab.key}" aria-controls="tab-panel" data-tab="${tab.key}">${icon(tab.icon)}<span>${tab.label}</span></button>`).join('')}
      </div>
    </div>
    <div id="tab-panel" role="tabpanel" aria-labelledby="tab-${ctx.tab}"></div>`;

  document.querySelectorAll('[data-tab]').forEach((button) => {
    button.addEventListener('click', () => setTab(button.dataset.tab));
  });
  renderPanel();
}

function setTab(key) {
  ctx.tab = key;
  history.replaceState(null, '', `#${key}`);
  document.querySelectorAll('[data-tab]').forEach((button) => {
    button.setAttribute('aria-selected', String(button.dataset.tab === key));
  });
  const panel = qs('#tab-panel');
  panel.setAttribute('aria-labelledby', `tab-${key}`);
  renderPanel();
}

function projectHeader() {
  const project = ctx.project;
  const metrics = ctx.metrics;
  const late = metrics?.late_tasks?.count ?? 0;
  const blocked = metrics?.blocked?.count ?? 0;
  return `<section class="card page-section" style="overflow:hidden">
    <div style="height:4px;background:linear-gradient(90deg,var(--primary-700),var(--accent))"></div>
    <div class="card-body">
      <div class="row between wrap" style="align-items:flex-start;gap:16px">
        <div style="min-width:0;max-width:760px">
          <div class="row wrap" style="gap:8px">
            ${statusChip(project.status)}
            <span class="chip chip-soft">${esc(label(project.methodology))}</span>
            ${late ? `<span class="chip chip-late"><span class="dot"></span>${late} retard(s)</span>` : ''}
            ${blocked ? `<span class="chip chip-blocked"><span class="dot"></span>${blocked} bloquée(s)</span>` : ''}
            ${project.archived_at ? '<span class="chip chip-archived"><span class="dot"></span>Archivé</span>' : ''}
          </div>
          <h2 style="font-size:20px;margin-top:8px">${esc(project.name)}</h2>
          <p class="muted" style="margin:4px 0 0;font-size:13.5px">${esc(project.description || 'Aucune description renseignée.')}</p>
          <div class="row wrap" style="gap:18px;margin-top:12px;font-size:12.5px;color:var(--muted-strong)">
            <span><strong>Responsable :</strong> ${esc(project.owner?.full_name || '—')}</span>
            <span><strong>Période :</strong> ${esc(fmtDate(project.start_date, '—'))} → ${esc(fmtDate(project.end_date, '—'))}</span>
            <span><strong>Budget :</strong> ${esc(fmtMoney(project.budget, project.currency))}</span>
            <span><strong>Équipe :</strong> ${project.members.length + 1} membre(s)</span>
          </div>
        </div>
        <div style="min-width:220px;flex:0 0 auto;display:flex;gap:16px;align-items:center">
          ${donut({ value: metrics?.progress?.value ?? null, label: 'Avancement', color: 'var(--accent)', size: 104 })}
          <div class="stack" style="gap:6px;font-size:12.5px">
            <span class="muted">Objectif de délai</span>
            <strong>${esc(fmtDate(project.end_date, 'Non renseigné'))}</strong>
            <span class="muted">Échéance la plus proche</span>
            <strong>${esc(nextDeadline(metrics))}</strong>
          </div>
        </div>
      </div>
    </div>
  </section>`;
}

function nextDeadline(metrics) {
  const items = metrics?.upcoming_tasks?.items || [];
  if (!items.length) return 'Aucune sous 7 jours';
  return `${fmtDate(items[0].planned_end)} — ${items[0].title}`;
}

function renderPanel() {
  const panel = qs('#tab-panel');
  if (!panel) return;
  const map = {
    summary: renderSummary,
    tasks: renderTasksTab,
    team: renderTeam,
    gantt: renderGanttTab,
    pert: renderPertTab,
    costs: renderCostsTab,
    risks: renderRisksTab,
    journal: renderJournal,
  };
  (map[ctx.tab] || renderSummary)(ctx, panel);
}

/* --------------------------------------------------------------- Synthèse */
function renderSummary(context, panel) {
  const { metrics } = context;
  if (!metrics) {
    panel.innerHTML = `<div class="card">${errorState(context.errors.metrics || 'Indicateurs indisponibles.', 'retry-metrics')}</div>`;
    qs('#retry-metrics')?.addEventListener('click', reload);
    return;
  }
  const budget = metrics.budget;
  const progressValue = metrics.progress.value;
  panel.innerHTML = `
    <div class="dashboard-grid page-section">
      <div class="card col-3"><div class="kpi">
        <div class="kpi-top"><div><div class="kpi-label">Avancement pondéré ${infoTip(metrics.progress.formula)}</div>
          <div class="kpi-value">${progressValue === null ? '—' : `${fmtNum(progressValue, 1)}<small>%</small>`}</div></div>
          <span class="kpi-accent tone-accent">${icon('activity')}</span></div>
        <div class="kpi-context"><strong>${fmtNum(metrics.progress.done_tasks)}</strong> / ${fmtNum(metrics.progress.total_tasks)} tâches terminées</div>
      </div></div>
      <div class="card col-3"><div class="kpi">
        <div class="kpi-top"><div><div class="kpi-label">Tâches en retard ${infoTip(metrics.late_tasks.formula)}</div>
          <div class="kpi-value" style="${metrics.late_tasks.count ? 'color:var(--danger)' : ''}">${fmtNum(metrics.late_tasks.count)}</div></div>
          <span class="kpi-accent ${metrics.late_tasks.count ? 'tone-danger' : 'tone-success'}">${icon('clock')}</span></div>
        <div class="kpi-context">${metrics.late_tasks.count ? `Retard maximal : <strong>${Math.max(...metrics.late_tasks.items.map((item) => item.days_late))} jour(s)</strong>` : 'Aucun retard constaté'}</div>
      </div></div>
      <div class="card col-3"><div class="kpi">
        <div class="kpi-top"><div><div class="kpi-label">Écart budgétaire ${infoTip(metrics.budget.formula_variance)}</div>
          <div class="kpi-value" style="${budget.variance !== null && budget.variance > 0 ? 'color:var(--danger)' : ''}">${budget.variance === null ? '—' : esc(fmtMoney(budget.variance, budget.currency))}</div></div>
          <span class="kpi-accent ${budget.variance !== null && budget.variance > 0 ? 'tone-danger' : 'tone-warning'}">${icon('wallet')}</span></div>
        <div class="kpi-context">Réel <strong>${budget.actual_total === null ? 'non renseigné' : esc(fmtMoney(budget.actual_total, budget.currency))}</strong> · prévu ${budget.planned_total === null ? 'non renseigné' : esc(fmtMoney(budget.planned_total, budget.currency))}</div>
      </div></div>
      <div class="card col-3"><div class="kpi">
        <div class="kpi-top"><div><div class="kpi-label">Qualité ${infoTip(metrics.quality.formula)}</div>
          <div class="kpi-value">${metrics.quality.rate === null ? '—' : `${fmtNum(metrics.quality.rate, 0)}<small>%</small>`}</div></div>
          <span class="kpi-accent tone-success">${icon('shield')}</span></div>
        <div class="kpi-context">${fmtNum(metrics.quality.passed)} réussis · ${fmtNum(metrics.quality.failed)} échoués · ${fmtNum(metrics.quality.pending)} en attente</div>
      </div></div>
    </div>

    <div class="dashboard-grid page-section">
      <div class="col-7">
        <div class="card">
          <div class="card-head"><div><h2>Aide à la décision par étape</h2><div class="card-sub">Décision proposée à partir de l’avancement, des retards et des blocages de chaque phase.</div></div></div>
          ${phaseDecisionTable(metrics)}
        </div>
      </div>
      <div class="col-5">
        <div class="card">
          <div class="card-head"><div><h2>Alertes et décisions recommandées</h2><div class="card-sub">Générées à partir des données persistées.</div></div></div>
          <div class="card-body">${alertsMarkup(metrics.alerts)}</div>
        </div>
      </div>
    </div>

    <div class="dashboard-grid page-section">
      <div class="col-5">
        <div class="card">
          <div class="card-head"><h2>Coûts</h2><span class="spacer"></span><span class="small muted">${esc(metrics.budget.currency)}</span></div>
          <div class="card-body">
            ${budgetBars(budget.budget, budget.planned_total, budget.actual_total, budget.currency)}
            <div class="divider"></div>
            <div class="row between small"><span class="muted">Consommation du budget</span><strong>${fmtPct(budget.consumption_percent, 1, 'non renseignée')}</strong></div>
            <div class="progress" style="margin-top:6px"><span style="width:${Math.min(100, budget.consumption_percent || 0)}%;background:${(budget.consumption_percent || 0) > 100 ? 'var(--danger)' : 'var(--warning)'}"></span></div>
            <div class="callout" style="margin-top:14px">${esc(metrics.budget.formula_consumption)}</div>
          </div>
        </div>
      </div>
      <div class="col-7">
        <div class="card">
          <div class="card-head"><h2>Dernières décisions</h2><span class="spacer"></span><a class="btn btn-ghost btn-sm" href="#risks" data-goto-risks>Gérer les décisions</a></div>
          ${(metrics.decisions.items || []).length ? `<div class="table-wrap"><table class="data">
            <thead><tr><th>Décision</th><th>Statut</th><th>Décideur</th><th>Date</th></tr></thead>
            <tbody>${metrics.decisions.items.map((decision) => `<tr>
              <td><span class="cell-title">${esc(decision.title)}</span><div class="cell-sub">${esc(decision.action_plan || decision.decision_text)}</div></td>
              <td>${statusChip(decision.status)}</td>
              <td>${esc(decision.decided_by_name || '—')}</td>
              <td class="small">${esc(fmtDateTime(decision.decided_at))}</td>
            </tr>`).join('')}</tbody></table></div>` : emptyState({ title: 'Aucune décision enregistrée', text: 'Les décisions prises seront tracées ici avec leur justification.', iconName: 'shield' })}
        </div>
      </div>
    </div>

    <div class="dashboard-grid page-section">
      <div class="col-7">
        <div class="card">
          <div class="card-head"><h2>Échéances proches</h2><div class="card-sub">Tâches non terminées dont la fin prévue est dans les 7 prochains jours.</div></div>
          ${(metrics.upcoming_tasks.items || []).length ? `<div class="table-wrap"><table class="data">
            <thead><tr><th>Tâche</th><th>Fin prévue</th><th class="num">Avancement</th><th>Statut</th></tr></thead>
            <tbody>${metrics.upcoming_tasks.items.map((task) => `<tr>
              <td class="cell-title">${esc(task.title)}</td>
              <td class="small">${esc(fmtDate(task.planned_end))}</td>
              <td class="num" style="min-width:120px">${progressRow(task.progress)}</td>
              <td>${statusChip(task.status)}</td>
            </tr>`).join('')}</tbody></table></div>` : emptyState({ title: 'Aucune échéance imminente', text: 'Aucune tâche non terminée ne se termine dans les 7 prochains jours.', iconName: 'calendar' })}
        </div>
      </div>
      <div class="col-5">
        <div class="card">
          <div class="card-head"><h2>Activité récente</h2></div>
          ${(context.activity || []).length ? `<ul class="list-plain" style="padding:0 18px">${context.activity.slice(0, 6).map((entry) => `<li>
            <div class="row" style="gap:8px"><span class="avatar-sm">${esc((entry.actor_name || 'S').split(' ').map((p) => p[0]).slice(0, 2).join(''))}</span>
              <div style="min-width:0"><div class="small" style="font-weight:550">${esc(actionLabel(entry.action))}</div>
              <div class="small muted">${esc(entry.actor_name || 'Système')} · ${esc(fmtDateTime(entry.created_at))}</div></div></div>
          </li>`).join('')}</ul>` : `<div class="card-body"><p class="muted small" style="margin:0">Aucune activité enregistrée.</p></div>`}
        </div>
      </div>
    </div>`;

  qs('[data-goto-risks]')?.addEventListener('click', (event) => { event.preventDefault(); setTab('risks'); });
}

function actionLabel(action) {
  const map = {
    'project.created': 'Projet créé',
    'project.updated': 'Projet modifié',
    'project.archived': 'Projet archivé',
    'project.member_added': 'Membre ajouté',
    'project.member_removed': 'Membre retiré',
    'phase.created': 'Phase créée',
    'phase.updated': 'Phase modifiée',
    'phase.deleted': 'Phase supprimée',
    'task.created': 'Tâche créée',
    'task.updated': 'Tâche modifiée',
    'task.deleted': 'Tâche supprimée',
    'task.progress_updated': 'Avancement mis à jour',
    'dependency.created': 'Dépendance ajoutée',
    'dependency.deleted': 'Dépendance retirée',
    'assignment.created': 'Membre affecté',
    'cost.created': 'Coût enregistré',
    'quality.created': 'Contrôle qualité créé',
    'quality.updated': 'Contrôle qualité mis à jour',
    'risk.created': 'Risque identifié',
    'decision.created': 'Décision enregistrée',
    'decision.updated': 'Décision mise à jour',
  };
  return map[action] || action;
}

function alertsMarkup(alerts) {
  return (alerts || []).map((alert) => `<div class="alert alert-${alert.level}" style="margin-bottom:10px">
    <div class="alert-icon">${icon(alert.level === 'danger' ? 'alert' : alert.level === 'warning' ? 'clock' : 'info')}</div>
    <div class="alert-body">
      <div class="alert-title">${esc(alert.title)}</div>
      <div class="alert-message">${esc(alert.message)}</div>
      <div class="alert-action"><strong>Action :</strong> ${esc(alert.recommendation)}</div>
    </div>
  </div>`).join('');
}

function phaseDecisionTable(metrics) {
  if (!metrics.phases?.length) return emptyState({ title: 'Aucune phase', text: 'Ajoutez des phases pour structurer le projet.', iconName: 'layers' });
  return `<div class="table-wrap"><table class="data">
    <thead><tr><th>Phase</th><th class="num">Avancement</th><th class="num">Retards</th><th class="num">Blocages</th><th>Décision recommandée</th></tr></thead>
    <tbody>${metrics.phases.map((phase) => {
      let recommendation = 'Poursuivre le suivi et vérifier les critères de sortie.';
      if (phase.blocked_count > 0) recommendation = 'Débloquer la phase : responsable, cause et échéance de résolution.';
      else if (phase.late_count > 0) recommendation = 'Replanifier les tâches en retard ou réaffecter des ressources.';
      else if (phase.progress >= 100) recommendation = 'Valider formellement les livrables et clôturer la phase.';
      else if (phase.progress === null) recommendation = 'Renseigner l’avancement des tâches pour piloter la phase.';
      return `<tr>
        <td><span class="cell-title">${esc(phase.name)}</span><div class="cell-sub">${esc(fmtDate(phase.start_date, '—'))} → ${esc(fmtDate(phase.end_date, '—'))}</div></td>
        <td class="num" style="min-width:120px">${progressRow(phase.progress)}</td>
        <td class="num" style="${phase.late_count ? 'color:var(--danger);font-weight:600' : ''}">${fmtNum(phase.late_count)}</td>
        <td class="num" style="${phase.blocked_count ? 'color:var(--danger);font-weight:600' : ''}">${fmtNum(phase.blocked_count)}</td>
        <td class="small" style="max-width:280px">${esc(recommendation)}</td>
      </tr>`;
    }).join('')}</tbody></table></div>`;
}

/* --------------------------------------------------------------- Équipe */
function renderTeam(context, panel) {
  const project = context.project;
  const tasks = currentTasks();
  const workload = new Map();
  project.members.forEach((member) => workload.set(member.user.id, { name: member.user.full_name, tasks: 0, allocation: 0, blocked: 0 }));
  tasks.forEach((task) => {
    (task.assignees || []).forEach((assignee) => {
      if (!workload.has(assignee.user_id)) workload.set(assignee.user_id, { name: assignee.full_name, tasks: 0, allocation: 0, blocked: 0 });
      const entry = workload.get(assignee.user_id);
      entry.tasks += 1;
      entry.allocation += Number(assignee.allocation_percent || 0);
      if (task.status === 'blocked') entry.blocked += 1;
    });
  });
  const members = [{ user: project.owner, project_role: 'manager', joined_at: project.created_at, owner: true },
    ...project.members.filter((member) => member.user.id !== project.owner_id)];

  panel.innerHTML = `
    <div class="dashboard-grid page-section">
      <div class="col-7">
        <div class="card">
          <div class="card-head">
            <div><h2>Membres du projet</h2><div class="card-sub">Un membre affecté doit être actif et appartenir au projet.</div></div>
            <span class="spacer"></span>
            ${context.canManage ? `<button class="btn btn-primary btn-sm" id="add-member">${icon('userPlus')} Ajouter un membre</button>` : ''}
          </div>
          <div class="table-wrap">
            <table class="data">
              <thead><tr><th>Membre</th><th>Rôle projet</th><th>Ajouté le</th><th class="actions">Action</th></tr></thead>
              <tbody>${members.map((member) => `<tr>
                <td><div class="row">${avatar(member.user.full_name)}<div><div class="cell-title">${esc(member.user.full_name)}</div><div class="cell-sub">${esc(member.user.email)}</div></div></div></td>
                <td>${statusChip(member.project_role, { kind: 'role' })}</td>
                <td class="small">${esc(fmtDate(member.joined_at?.slice(0, 10)))}</td>
                <td class="actions">${member.owner ? '<span class="small muted">Responsable</span>' : (context.canManage ? `<button class="btn btn-danger-ghost btn-sm" data-remove-member="${esc(member.id)}" data-name="${esc(member.user.full_name)}">Retirer</button>` : '')}</td>
              </tr>`).join('')}</tbody>
            </table>
          </div>
        </div>
      </div>
      <div class="col-5">
        <div class="card">
          <div class="card-head"><div><h2>Charge affectée</h2><div class="card-sub">Somme des pourcentages d’allocation des tâches, pas une capacité.</div></div></div>
          <div class="card-body">
            ${[...workload.values()].filter((entry) => entry.tasks > 0).length ? `<div class="stack" style="gap:14px">
              ${[...workload.values()].filter((entry) => entry.tasks > 0).map((entry) => `<div>
                <div class="row between" style="font-size:12.5px"><span class="row" style="gap:8px">${avatar(entry.name)}${esc(entry.name)}</span><strong>${entry.tasks} tâche(s) · ${fmtNum(entry.allocation)} %</strong></div>
                <div class="progress" style="margin-top:6px"><span style="width:${Math.min(100, entry.allocation)}%;background:${entry.blocked ? 'var(--danger)' : 'var(--accent)'}"></span></div>
              </div>`).join('')}
            </div>` : `<p class="muted small" style="margin:0">Aucune affectation enregistrée. Affectez des membres depuis l’onglet « Phases et tâches ».</p>`}
          </div>
        </div>
      </div>
    </div>`;

  qs('#add-member')?.addEventListener('click', () => openMemberModal(context));
  document.querySelectorAll('[data-remove-member]').forEach((button) => {
    button.addEventListener('click', async () => {
      const confirmed = await confirmDialog({
        title: 'Retirer ce membre ?',
        message: `${button.dataset.name} perdra l’accès au projet et ses affectations resteront visibles dans l’historique.`,
        confirmLabel: 'Retirer',
        danger: true,
      });
      if (!confirmed) return;
      try {
        await request(`/projects/${context.projectId}/members/${button.dataset.removeMember}`, { method: 'DELETE' });
        toast('Membre retiré du projet.');
        await reload();
      } catch (error) {
        handleError(error) || toast(error.message, 'danger');
      }
    });
  });
}

async function openMemberModal(context) {
  let users;
  try {
    users = (await request('/users?active=true&per_page=100')).data;
  } catch (error) {
    toast(error.message, 'danger');
    return;
  }
  const existing = new Set([context.project.owner_id, ...context.project.members.map((member) => member.user.id)]);
  const available = users.filter((user) => !existing.has(user.id));
  if (!available.length) {
    toast('Tous les utilisateurs actifs sont déjà membres du projet.', 'warning');
    return;
  }
  await openModal({
    title: 'Ajouter un membre',
    sub: 'Le membre doit être actif. Les affectations se font ensuite tâche par tâche.',
    body: `
      <div class="form-grid">
        ${field({ label: 'Utilisateur', name: 'user_id', type: 'select', required: true, options: available.map((user) => ({ value: user.id, label: `${user.full_name} — ${user.email}` })) })}
        ${field({ label: 'Rôle dans le projet', name: 'project_role', type: 'select', value: 'contributor', options: (context.enums?.project_roles || ['manager', 'contributor', 'viewer']).map((value) => ({ value, label: context.enums?.project_role_labels?.[value] || label(value) })) })}
      </div>`,
    submitLabel: 'Ajouter',
    async onSubmit(form, { setError }) {
      const data = readForm(form);
      try {
        await request(`/projects/${context.projectId}/members`, { method: 'POST', body: data });
      } catch (error) {
        applyServerError(error, setError);
        return false;
      }
      toast('Membre ajouté au projet.');
      await reload();
      return true;
    },
  });
}

function applyServerError(error, setError) {
  const details = error?.details || {};
  const first = Object.values(details)[0];
  setError(first || error.message || 'Une erreur est survenue.');
}

/* --------------------------------------------------------------- Journal */
function renderJournal(context, panel) {
  const entries = context.activity || [];
  panel.innerHTML = `<div class="card">
    <div class="card-head"><div><h2>Journal du projet</h2><div class="card-sub">25 derniers événements métier, sans donnée sensible.</div></div></div>
    ${entries.length ? `<div class="table-wrap"><table class="data">
      <thead><tr><th>Date</th><th>Acteur</th><th>Événement</th><th>Entité</th></tr></thead>
      <tbody>${entries.map((entry) => `<tr>
        <td class="small">${esc(fmtDateTime(entry.created_at))}</td>
        <td>${esc(entry.actor_name || 'Système')}</td>
        <td class="cell-title">${esc(actionLabel(entry.action))}</td>
        <td class="small muted">${esc(entry.entity_type)}</td>
      </tr>`).join('')}</tbody></table></div>` : emptyState({ title: 'Journal vide', text: 'Les actions structurantes apparaîtront ici.', iconName: 'activity' })}
  </div>`;
}

/* --------------------------------------------------------------- Édition projet */
async function openProjectEdit() {
  const project = ctx.project;
  ctx.enums = ctx.enums || { ...(await getEnums()) };
  const enums = ctx.enums;
  await openModal({
    title: 'Modifier le projet',
    sub: 'Les indicateurs sont recalculés après enregistrement.',
    size: 'modal-lg',
    body: `<div class="form-grid">
      ${field({ label: 'Nom du projet', name: 'name', value: project.name, required: true })}
      ${field({ label: 'Statut', name: 'status', type: 'select', value: project.status, options: enums.project_statuses.filter((s) => s !== 'archived').map((value) => ({ value, label: enums.project_status_labels[value] })) })}
      <div class="full">${field({ label: 'Description', name: 'description', type: 'textarea', rows: 2, value: project.description || '' })}</div>
      <div class="full">${field({ label: 'Objectifs', name: 'objective', type: 'textarea', rows: 2, value: project.objective || '' })}</div>
      <div class="full">${field({ label: 'Critères de réussite et de qualité', name: 'success_criteria', type: 'textarea', rows: 2, value: project.success_criteria || '' })}</div>
      ${field({ label: 'Méthodologie', name: 'methodology', type: 'select', value: project.methodology || '', options: [{ value: '', label: 'À définir' }, ...enums.methodologies.map((value) => ({ value, label: enums.methodology_labels[value] }))] })}
      ${field({ label: 'Devise', name: 'currency', value: project.currency })}
      ${field({ label: 'Date de début', name: 'start_date', type: 'date', value: project.start_date || '' })}
      ${field({ label: 'Date de fin', name: 'end_date', type: 'date', value: project.end_date || '' })}
      ${field({ label: 'Budget total', name: 'budget', type: 'number', step: '0.01', value: project.budget ?? '' })}
    </div>`,
    submitLabel: 'Enregistrer les modifications',
    async onSubmit(form, { setError }) {
      const data = readForm(form);
      ['description', 'objective', 'success_criteria'].forEach((key) => { if (!(key in data)) data[key] = ''; });
      try {
        await request(`/projects/${ctx.projectId}`, { method: 'PATCH', body: data });
      } catch (error) {
        applyServerError(error, setError);
        return false;
      }
      toast('Projet mis à jour.');
      await reload();
      return true;
    },
  });
}

ctx.reload = reload;
ctx.setTab = setTab;
ctx.openTaskDetail = (task) => openTaskDetail(ctx, task);
ctx.openTaskModal = (task, phaseId) => openTaskModal(ctx, task, phaseId);
ctx.openPhaseModal = (phase) => openPhaseModal(ctx, phase);
ctx.getTasks = currentTasks;

await reload();
