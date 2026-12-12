// Tableau de bord global.
import { request } from './api.js';
import { budgetBars, donut, stackedBar } from './charts.js';
import initShell, { handleError } from './layout.js';
import {
  emptyState, errorState, esc, fmtDate, fmtMoney, fmtNum, fmtPct, infoTip, loadingState,
  progressRow, qs, statusChip, toast, todayIso,
} from './ui.js';

const shell = await initShell({
  active: 'dashboard',
  title: 'Tableau de bord',
  subtitle: 'Vue consolidée des projets, du triangle coûts / délais / qualité et des décisions à prendre.',
  actions: [
    { label: 'Nouveau projet', icon: 'plus', variant: 'primary', href: '/projects?new=1' },
    { label: 'Actualiser', icon: 'refresh', variant: 'secondary', id: 'refresh-dashboard' },
  ],
});

let state = { data: null, status: '', query: '' };

async function load() {
  shell.main.innerHTML = loadingState(5);
  try {
    const data = await request(`/dashboard${state.status ? `?status=${encodeURIComponent(state.status)}` : ''}`);
    state.data = data;
    render();
  } catch (error) {
    if (handleError(error)) return;
    shell.main.innerHTML = errorState(error.message, 'retry-dashboard');
    qs('#retry-dashboard')?.addEventListener('click', load);
  }
}

function filteredProjects() {
  const term = state.query.trim().toLowerCase();
  const projects = state.data?.projects || [];
  if (!term) return projects;
  return projects.filter((item) => item.project.name.toLowerCase().includes(term)
    || (item.project.owner?.full_name || '').toLowerCase().includes(term));
}

function globalConsumption(cards) {
  let budget = 0;
  let actual = 0;
  let hasBudget = false;
  let hasActual = false;
  cards.forEach((card) => {
    if (card.budget) { budget += card.budget; hasBudget = true; }
    if (card.actual_total !== null && card.actual_total !== undefined) { actual += card.actual_total; hasActual = true; }
  });
  if (!hasBudget || !hasActual) return null;
  return Math.round((actual / budget) * 10000) / 100;
}

function render() {
  const { summary, projects, generated_at: generatedAt } = state.data;
  const consumption = globalConsumption(projects);
  const totalBudget = projects.reduce((sum, card) => sum + (card.budget || 0), 0);
  const totalActual = projects.reduce((sum, card) => sum + (card.actual_total || 0), 0);

  shell.main.innerHTML = `
    <div class="dashboard-grid page-section">
      <div class="card col-3">
        <div class="kpi">
          <div class="kpi-top">
            <div><div class="kpi-label">Projets suivis</div><div class="kpi-value">${fmtNum(summary.project_count)}</div></div>
            <span class="kpi-accent tone-primary">${'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/></svg>'}</span>
          </div>
          <div class="kpi-context"><strong>${fmtNum(summary.active_projects)}</strong> en cours · ${fmtNum(summary.alert_count)} alerte(s) ouverte(s)</div>
        </div>
      </div>
      <div class="card col-3">
        <div class="kpi">
          <div class="kpi-top">
            <div><div class="kpi-label">Avancement global ${infoTip('Moyenne pondérée de l’avancement des tâches par leur durée estimée (ou 1 jour à défaut). Données calculées depuis les tâches enregistrées.')}</div><div class="kpi-value">${summary.progress === null ? '—' : `${fmtNum(summary.progress, 1)}<small>%</small>`}</div></div>
            <span class="kpi-accent tone-accent">${'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/></svg>'}</span>
          </div>
          <div class="kpi-context"><strong>${fmtNum(summary.done_tasks)}</strong> tâches terminées sur <strong>${fmtNum(summary.task_count)}</strong></div>
        </div>
      </div>
      <div class="card col-3">
        <div class="kpi">
          <div class="kpi-top">
            <div><div class="kpi-label">Tâches en retard ${infoTip('Tâches non terminées dont la date de fin prévue est antérieure à la date du jour.')}</div><div class="kpi-value" style="${summary.late_tasks ? 'color:var(--danger)' : ''}">${fmtNum(summary.late_tasks)}</div></div>
            <span class="kpi-accent ${summary.late_tasks ? 'tone-danger' : 'tone-success'}">${'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="12" r="9"/><polyline points="12 7 12 12 15 14"/></svg>'}</span>
          </div>
          <div class="kpi-context"><strong>${fmtNum(summary.blocked_tasks)}</strong> tâche(s) bloquée(s) · échéance au ${esc(fmtDate(generatedAt))}</div>
        </div>
      </div>
      <div class="card col-3">
        <div class="kpi">
          <div class="kpi-top">
            <div><div class="kpi-label">Consommation budgétaire ${infoTip('Coût réel cumulé / budget cumulé × 100. Les montants inconnus sont exclus du calcul.')}</div><div class="kpi-value" style="${consumption !== null && consumption > 100 ? 'color:var(--danger)' : ''}">${fmtPct(consumption, 0, '—')}</div></div>
            <span class="kpi-accent ${consumption !== null && consumption > 100 ? 'tone-danger' : 'tone-warning'}">${'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="M19 7V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/><path d="M21 12a2 2 0 0 0-2-2h-4a2 2 0 0 0 0 4h4a2 2 0 0 0 2-2Z"/></svg>'}</span>
          </div>
          <div class="kpi-context">${esc(fmtMoney(totalActual, 'TND'))} réels sur ${esc(fmtMoney(totalBudget, 'TND'))}</div>
        </div>
      </div>
    </div>

    <div class="dashboard-grid page-section">
      <div class="col-8">
        <div class="card">
          <div class="card-head">
            <div>
              <h2>Portefeuille de projets</h2>
              <div class="card-sub">Cliquez sur un projet pour ouvrir son tableau de bord détaillé.</div>
            </div>
            <span class="spacer"></span>
            <div class="inline-form" style="flex:0 0 auto;align-items:center">
              <label class="visually-hidden" for="project-search">Rechercher un projet</label>
              <input class="input" id="project-search" type="search" placeholder="Rechercher un projet…" value="${esc(state.query)}" style="min-width:200px;height:36px">
              <label class="visually-hidden" for="status-filter">Filtrer par statut</label>
              <select class="select" id="status-filter" style="width:auto;height:36px;min-height:36px">
                <option value="">Tous les statuts</option>
                ${[['in_progress', 'En cours'], ['planned', 'Planifié'], ['on_hold', 'En pause'], ['completed', 'Terminé']].map(([value, text]) => `<option value="${value}" ${state.status === value ? 'selected' : ''}>${text}</option>`).join('')}
              </select>
            </div>
          </div>
          <div id="projects-list"></div>
        </div>
      </div>
      <div class="col-4">
        <div class="card" style="margin-bottom:16px">
          <div class="card-head">
            <div><h2>Décisions à prendre</h2><div class="card-sub">Alertes calculées, classées par criticité.</div></div>
          </div>
          <div class="card-body" id="decision-panel"></div>
        </div>
        <div class="card">
          <div class="card-head"><h2>Triangle du projet</h2></div>
          <div class="card-body">
            <div class="row" style="gap:14px;flex-wrap:wrap;justify-content:space-around">
              <div style="text-align:center">
                ${donut({ value: summary.progress, label: 'Délais', color: 'var(--accent)' })}
                <div class="small muted" style="margin-top:6px">Avancement</div>
              </div>
              <div style="text-align:center">
                ${donut({ value: consumption, label: 'Coûts', color: consumption > 100 ? 'var(--danger)' : 'var(--warning)' })}
                <div class="small muted" style="margin-top:6px">Budget consommé</div>
              </div>
              <div style="text-align:center">
                ${donut({ value: summary.quality_rate, label: 'Qualité', color: 'var(--success)' })}
                <div class="small muted" style="margin-top:6px">Contrôles réussis</div>
              </div>
            </div>
            <div class="callout" style="margin-top:16px">
              <strong>Lecture :</strong> un projet sain garde ces trois curseurs sous contrôle. Un écart durable sur l’un d’eux doit déclencher une décision corrective tracée.
            </div>
          </div>
        </div>
      </div>
    </div>`;

  renderProjects();
  renderDecisions();
  wireFilters();
}

function renderProjects() {
  const container = qs('#projects-list');
  const projects = filteredProjects();
  if (!projects.length) {
    container.innerHTML = emptyState({
      title: 'Aucun projet ne correspond',
      text: state.data.projects.length ? 'Modifiez la recherche ou le filtre de statut.' : 'Créez un premier projet pour commencer le suivi.',
      actionLabel: 'Créer un projet',
      actionId: 'empty-create-project',
    });
    qs('#empty-create-project')?.addEventListener('click', () => { window.location.href = '/projects?new=1'; });
    return;
  }
  container.innerHTML = projects.map(projectCard).join('');
}

function projectCard(card) {
  const project = card.project;
  const criticalAlerts = (card.alerts || []).filter((alert) => alert.level === 'danger');
  const warnings = (card.alerts || []).filter((alert) => alert.level === 'warning');
  const badge = criticalAlerts.length ? `<span class="count-badge" title="${criticalAlerts.length} alerte(s) critique(s)">${criticalAlerts.length}</span>` : '';
  return `<article class="card-body" style="border-bottom:1px solid var(--border)">
    <div class="row between wrap" style="align-items:flex-start;gap:14px">
      <div style="min-width:0">
        <div class="row" style="gap:8px;flex-wrap:wrap">
          <a href="/project?id=${esc(project.id)}" style="font-size:15.5px;font-weight:600;color:var(--primary-900);text-decoration:none">${esc(project.name)}</a>
          ${statusChip(project.status)}${badge}
        </div>
        <div class="small muted" style="margin-top:3px">
          ${esc(project.owner?.full_name || 'Responsable non renseigné')} · ${esc(fmtDate(project.start_date))} → ${esc(fmtDate(project.end_date))} · ${esc(fmtMoney(project.budget, project.currency))}
        </div>
      </div>
      <div style="min-width:190px;flex:0 0 auto">
        <div class="row between small" style="margin-bottom:5px"><span class="muted">Avancement</span><strong>${fmtPct(card.progress, 0, 'Non renseigné')}</strong></div>
        ${progressRow(card.progress, { tone: card.progress >= 100 ? 'success' : undefined })}
      </div>
    </div>
    <div class="row wrap" style="gap:18px;margin-top:14px;font-size:12.5px;color:var(--muted-strong)">
      <span>${fmtNum(card.done_tasks)}/${fmtNum(card.tasks)} tâches terminées</span>
      <span style="${card.late_tasks ? 'color:var(--danger);font-weight:600' : ''}">${fmtNum(card.late_tasks)} en retard</span>
      <span style="${card.blocked_tasks ? 'color:var(--danger);font-weight:600' : ''}">${fmtNum(card.blocked_tasks)} bloquée(s)</span>
      <span>Qualité : <strong>${fmtPct(card.quality_rate, 0, 'non renseignée')}</strong></span>
      <span>Budget : <strong>${fmtPct(card.budget_consumption, 0, 'non renseigné')}</strong></span>
      ${warnings.length ? `<span class="chip chip-high" style="font-size:11px"><span class="dot"></span>${warnings.length} point(s) de vigilance</span>` : ''}
    </div>
    <div style="margin-top:12px;max-width:520px">${stackedBar(card.status_counts)}</div>
  </article>`;
}

function renderDecisions() {
  const container = qs('#decision-panel');
  const items = [];
  state.data.projects.forEach((card) => {
    (card.alerts || []).forEach((alert) => {
      if (alert.level === 'danger' || alert.level === 'warning') items.push({ alert, project: card.project });
    });
  });
  const rank = { danger: 0, warning: 1 };
  items.sort((a, b) => rank[a.alert.level] - rank[b.alert.level]);
  if (!items.length) {
    container.innerHTML = `<div class="state" style="padding:24px 8px">
      <div class="state-icon" style="background:var(--success-soft);color:var(--success)">${'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="12" r="9"/><polyline points="8.5 12.5 11 15 15.5 9.5"/></svg>'}</div>
      <h3>Aucune alerte majeure</h3>
      <p>Les indicateurs disponibles ne signalent pas d’écart critique.</p>
    </div>`;
    return;
  }
  container.innerHTML = items.slice(0, 6).map(({ alert, project }) => `
    <div class="alert alert-${alert.level}" style="margin-bottom:10px">
      <div class="alert-icon">${alert.level === 'danger'
        ? '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>'
        : '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><circle cx="12" cy="12" r="9"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>'}</div>
      <div class="alert-body">
        <div class="alert-title">${esc(alert.title)} <span class="small muted" style="font-weight:400">${esc(project.name)}</span></div>
        <div class="alert-message">${esc(alert.message)}</div>
        <div class="alert-action"><strong>Décision recommandée :</strong> ${esc(alert.recommendation)}</div>
        <a class="small" href="/project?id=${esc(project.id)}" style="display:inline-block;margin-top:6px">Ouvrir le projet →</a>
      </div>
    </div>`).join('');
}

function wireFilters() {
  qs('#status-filter')?.addEventListener('change', (event) => {
    state.status = event.target.value;
    load();
  });
  const search = qs('#project-search');
  search?.addEventListener('input', (event) => {
    state.query = event.target.value;
    renderProjects();
  });
  qs('#refresh-dashboard')?.addEventListener('click', () => {
    toast('Actualisation des indicateurs…', 'warning');
    load();
  });
}

await load();
