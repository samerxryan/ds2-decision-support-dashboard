// Onglet Phases et tâches : tableaux, fiches de tâche et modales associées.
import { request } from './api.js';
import { icon } from './icons.js';
import {
  avatarStack, clearFieldErrors, confirmDialog, emptyState, esc, field, fmtDate, fmtDateTime,
  fmtMoney, fmtNum, infoTip, label, openModal, progressRow, qs, readForm, statusChip,
  taskChip, toast,
} from './ui.js';

const PRIORITY_LABELS = { low: 'Basse', medium: 'Moyenne', high: 'Haute', critical: 'Critique' };

function taskStatuses(ctx) {
  return (ctx.enums?.task_statuses || ['todo', 'in_progress', 'blocked', 'done'])
    .map((value) => ({ value, label: ctx.enums?.task_status_labels?.[value] || label(value) }));
}

function phaseStatuses(ctx) {
  return (ctx.enums?.project_statuses || ['planned', 'in_progress', 'on_hold', 'completed', 'archived'])
    .map((value) => ({ value, label: ctx.enums?.project_status_labels?.[value] || label(value) }));
}

function priorities(ctx) {
  return (ctx.enums?.priorities || ['low', 'medium', 'high', 'critical'])
    .map((value) => ({ value, label: ctx.enums?.priority_labels?.[value] || label(value) }));
}

export function renderTasksTab(ctx, panel) {
  const phases = ctx.project?.phases || [];
  const tasks = phases.flatMap((phase) => phase.tasks);
  panel.innerHTML = `
    <div class="card page-section">
      <div class="card-head">
        <div><h2>Structure du projet</h2><div class="card-sub">${phases.length} phase(s) · ${tasks.length} tâche(s) · entrées, activités, responsabilités et livrables documentés par tâche.</div></div>
        <span class="spacer"></span>
        ${ctx.canManage ? `<button class="btn btn-primary btn-sm" id="add-phase">${icon('plus')} Ajouter une phase</button>` : ''}
      </div>
      <div class="card-body" id="phases-container">
        ${phases.length ? phases.map((phase) => phaseCardHtml(ctx, phase)).join('') : emptyState({
          title: 'Aucune phase',
          text: 'Commencez par créer les phases du projet, puis ajoutez les tâches de chaque étape.',
          actionLabel: ctx.canManage ? 'Ajouter une phase' : '',
          actionId: 'empty-add-phase',
          iconName: 'layers',
        })}
      </div>
    </div>`;

  qs('#add-phase')?.addEventListener('click', () => ctx.openPhaseModal(null));
  qs('#empty-add-phase')?.addEventListener('click', () => ctx.openPhaseModal(null));

  panel.addEventListener('click', (event) => {
    const button = event.target.closest('[data-action]');
    if (!button) return;
    const action = button.dataset.action;
    const taskId = button.dataset.taskId;
    const task = tasks.find((item) => item.id === taskId);
    if (action === 'detail') ctx.openTaskDetail(task);
    if (action === 'edit') ctx.openTaskModal(task, task.phase_id);
    if (action === 'progress') openProgressModal(ctx, task);
    if (action === 'dependencies') openDependenciesModal(ctx, task);
    if (action === 'assignments') openAssignmentsModal(ctx, task);
    if (action === 'delete-task') deleteTask(ctx, task);
    if (action === 'add-task') ctx.openTaskModal(null, button.dataset.phaseId);
    if (action === 'edit-phase') ctx.openPhaseModal(phases.find((phase) => phase.id === button.dataset.phaseId));
    if (action === 'delete-phase') deletePhase(ctx, phases.find((phase) => phase.id === button.dataset.phaseId));
  });
}

function phaseCardHtml(ctx, phase) {
  const progress = weightedProgress(phase.tasks);
  const done = phase.tasks.filter((task) => task.status === 'done').length;
  const canEdit = ctx.canManage;
  return `<details class="card phase-card" style="margin-bottom:14px;box-shadow:none" open>
    <summary class="card-head" style="cursor:pointer;list-style:none;border-radius:var(--radius)">
      <span class="chip chip-neutral" style="min-width:28px;justify-content:center">${phase.sequence_order}</span>
      <div style="min-width:0;flex:1">
        <div class="row" style="gap:8px;flex-wrap:wrap"><h3 style="font-size:14.5px">${esc(phase.name)}</h3>${statusChip(phase.status)}</div>
        <div class="card-sub">${esc(fmtDate(phase.start_date, '—'))} → ${esc(fmtDate(phase.end_date, '—'))} · ${phase.tasks.length} tâche(s) · ${done} terminée(s)</div>
      </div>
      <div style="width:150px;flex:0 0 auto">${progressRow(progress)}</div>
      ${canEdit ? `<div class="row" style="gap:2px;flex:0 0 auto">
        <button class="btn btn-ghost btn-sm btn-icon" data-action="edit-phase" data-phase-id="${esc(phase.id)}" aria-label="Modifier la phase ${esc(phase.name)}" title="Modifier la phase">${icon('edit')}</button>
        <button class="btn btn-danger-ghost btn-sm btn-icon" data-action="delete-phase" data-phase-id="${esc(phase.id)}" aria-label="Supprimer la phase ${esc(phase.name)}" title="Supprimer la phase">${icon('trash')}</button>
      </div>` : ''}
      ${icon('chevronDown', 'phase-chevron')}
    </summary>
    <div class="table-wrap table-actions-sticky" style="border-top:1px solid var(--border)">
      ${phase.tasks.length ? `<table class="data">
        <thead><tr><th scope="col">Tâche</th><th scope="col">Statut</th><th scope="col">Priorité</th><th scope="col">Affectés</th><th scope="col">Planification</th><th scope="col" class="num">Avancement</th><th scope="col" class="actions">Actions</th></tr></thead>
        <tbody>${phase.tasks.map((task) => taskRowHtml(ctx, task)).join('')}</tbody>
      </table>` : emptyState({ title: 'Aucune tâche dans cette phase', text: 'Ajoutez les tâches, leurs entrées, activités, responsabilités et sorties.', iconName: 'list' })}
      ${canEdit ? `<div style="padding:12px 14px"><button class="btn btn-secondary btn-sm" data-action="add-task" data-phase-id="${esc(phase.id)}">${icon('plus')} Ajouter une tâche</button></div>` : ''}
    </div>
  </details>`;
}

function taskRowHtml(ctx, task) {
  const canEdit = ctx.canManage;
  const canProgress = canEdit || (ctx.canContribute && task.assignees.some((a) => a.user_id === ctx.user.id));
  const assigneeNames = task.assignees.map((a) => a.full_name);
  return `<tr>
    <td style="min-width:220px">
      <button class="cell-title" data-action="detail" data-task-id="${esc(task.id)}" style="background:none;border:0;padding:0;cursor:pointer;text-align:left;font:inherit;font-weight:550;color:var(--primary-900)">${esc(task.title)}</button>
      <div class="cell-sub">${esc(task.outputs || task.description || 'Livrable non renseigné')}</div>
    </td>
    <td>${taskChip(task)}</td>
    <td>${statusChip(task.priority, { kind: 'priority' })}</td>
    <td>${avatarStack(assigneeNames)}</td>
    <td class="small" style="white-space:nowrap">${esc(fmtDate(task.planned_start, '—'))} → ${esc(fmtDate(task.planned_end, '—'))}${task.estimated_duration_days !== null ? `<div class="cell-sub">${task.estimated_duration_days} j estimés</div>` : '<div class="cell-sub" style="color:var(--warning)">durée non renseignée</div>'}</td>
    <td class="num" style="min-width:120px">${progressRow(task.progress)}</td>
    <td class="actions">
      <div class="row" style="gap:2px;justify-content:flex-end">
        <button class="btn btn-ghost btn-sm btn-icon" data-action="detail" data-task-id="${esc(task.id)}" aria-label="Consulter la tâche ${esc(task.title)}" title="Consulter le détail">${icon('list')}</button>
        ${canProgress ? `<button class="btn btn-ghost btn-sm btn-icon" data-action="progress" data-task-id="${esc(task.id)}" aria-label="Mettre à jour l’avancement de ${esc(task.title)}" title="Mettre à jour l’avancement">${icon('activity')}</button>` : ''}
        ${canEdit ? `<div class="row" style="gap:2px;justify-content:flex-end">
          <button class="btn btn-ghost btn-sm btn-icon" data-action="dependencies" data-task-id="${esc(task.id)}" aria-label="Gérer les dépendances de ${esc(task.title)}" title="Dépendances">${icon('branch')}</button>
          <button class="btn btn-ghost btn-sm btn-icon" data-action="assignments" data-task-id="${esc(task.id)}" aria-label="Gérer les affectations de ${esc(task.title)}" title="Affectations">${icon('users')}</button>
          <button class="btn btn-ghost btn-sm btn-icon" data-action="edit" data-task-id="${esc(task.id)}" aria-label="Modifier ${esc(task.title)}" title="Modifier">${icon('edit')}</button>
          <button class="btn btn-danger-ghost btn-sm btn-icon" data-action="delete-task" data-task-id="${esc(task.id)}" aria-label="Supprimer ${esc(task.title)}" title="Supprimer">${icon('trash')}</button>
        </div>` : ''}
      </div>
    </td>
  </tr>`;
}

function weightedProgress(tasks) {
  if (!tasks.length) return null;
  const total = tasks.reduce((sum, task) => sum + (task.estimated_duration_days || 1), 0);
  const value = tasks.reduce((sum, task) => sum + Number(task.progress || 0) * (task.estimated_duration_days || 1), 0);
  return total ? Math.round((value / total) * 100) / 100 : null;
}

/* ------------------------------------------------------------- Phase */
export async function openPhaseModal(ctx, phase) {
  const editing = Boolean(phase);
  await openModal({
    title: editing ? 'Modifier la phase' : 'Ajouter une phase',
    sub: 'Une phase regroupe les étapes du projet dans l’ordre de réalisation.',
    body: `<div class="form-grid">
      ${field({ label: 'Nom de la phase', name: 'name', required: true, value: phase?.name || '', placeholder: 'Ex. Conception' })}
      ${field({ label: 'Ordre', name: 'sequence_order', type: 'number', value: phase?.sequence_order ?? '', hint: 'Laisser vide pour ajouter à la fin.', attrs: 'min="1" step="1"' })}
      ${field({ label: 'Date de début', name: 'start_date', type: 'date', value: phase?.start_date || '' })}
      ${field({ label: 'Date de fin', name: 'end_date', type: 'date', value: phase?.end_date || '' })}
      ${field({ label: 'Statut', name: 'status', type: 'select', value: phase?.status || 'planned', options: phaseStatuses(ctx) })}
      <div class="full">${field({ label: 'Description', name: 'description', type: 'textarea', rows: 3, value: phase?.description || '', placeholder: 'Objectif de la phase et livrables attendus' })}</div>
    </div>`,
    submitLabel: editing ? 'Enregistrer la phase' : 'Créer la phase',
    async onSubmit(form, { setError }) {
      const data = readForm(form);
      if (!data.name) { setError('Le nom de la phase est obligatoire.'); return false; }
      if (data.start_date && data.end_date && data.end_date < data.start_date) {
        setError('La date de fin doit être postérieure à la date de début.');
        return false;
      }
      try {
        if (editing) await request(`/phases/${phase.id}`, { method: 'PATCH', body: data });
        else await request(`/projects/${ctx.projectId}/phases`, { method: 'POST', body: data });
      } catch (error) {
        firstError(error, setError);
        return false;
      }
      toast(editing ? 'Phase mise à jour.' : 'Phase créée.');
      await ctx.reload();
      return true;
    },
  });
}

async function deletePhase(ctx, phase) {
  const confirmed = await confirmDialog({
    title: 'Supprimer cette phase ?',
    message: `La phase « ${phase.name} » et ses ${phase.tasks.length} tâche(s) seront supprimées définitivement. Les dépendances liées seront également supprimées.`,
    confirmLabel: 'Supprimer la phase',
    danger: true,
  });
  if (!confirmed) return;
  try {
    await request(`/phases/${phase.id}`, { method: 'DELETE' });
    toast('Phase supprimée.');
    await ctx.reload();
  } catch (error) {
    handleOrToast(error);
  }
}

/* ------------------------------------------------------------- Tâche */
export async function openTaskModal(ctx, task, phaseId) {
  const editing = Boolean(task);
  const body = `<div class="form-grid">
    ${field({ label: 'Titre de la tâche', name: 'title', required: true, value: task?.title || '', placeholder: 'Ex. Analyse des besoins' })}
    ${field({ label: 'Statut', name: 'status', type: 'select', value: task?.status || 'todo', options: taskStatuses(ctx) })}
    ${field({ label: 'Priorité', name: 'priority', type: 'select', value: task?.priority || 'medium', options: priorities(ctx) })}
    ${field({ label: 'Avancement (%)', name: 'progress', type: 'number', value: task?.progress ?? 0, attrs: 'min="0" max="100" step="1"' })}
    ${field({ label: 'Début prévu', name: 'planned_start', type: 'date', value: task?.planned_start || '' })}
    ${field({ label: 'Fin prévue', name: 'planned_end', type: 'date', value: task?.planned_end || '' })}
    ${field({ label: 'Début réel', name: 'actual_start', type: 'date', value: task?.actual_start || '' })}
    ${field({ label: 'Fin réelle', name: 'actual_end', type: 'date', value: task?.actual_end || '' })}
    ${field({ label: 'Durée estimée (jours)', name: 'estimated_duration_days', type: 'number', value: task?.estimated_duration_days ?? '', hint: 'Nécessaire au calcul PERT. Déduite des dates prévues si laissée vide.', attrs: 'min="0" max="3650" step="1"' })}
    ${field({ label: 'Coût prévu', name: 'planned_cost', type: 'number', value: task?.planned_cost ?? '', attrs: 'min="0" step="0.01"' })}
    ${field({ label: 'Coût réel', name: 'actual_cost', type: 'number', value: task?.actual_cost ?? '', attrs: 'min="0" step="0.01"' })}
    <div></div>
    <div class="full">${field({ label: 'Description', name: 'description', type: 'textarea', rows: 2, value: task?.description || '' })}</div>
    <div class="full">${field({ label: 'Entrées / critères d’entrée', name: 'entry_criteria', type: 'textarea', rows: 2, value: task?.entry_criteria || '', hint: 'Documents, validations ou conditions nécessaires avant de commencer.' })}</div>
    <div class="full">${field({ label: 'Activités', name: 'activities', type: 'textarea', rows: 2, value: task?.activities || '', hint: 'Travaux réalisés et acteurs mobilisés.' })}</div>
    <div class="full">${field({ label: 'Sorties / livrables', name: 'outputs', type: 'textarea', rows: 2, value: task?.outputs || '', hint: 'Produits attendus en fin de tâche.' })}</div>
    <div class="full">${field({ label: 'Responsabilités', name: 'responsibility_notes', type: 'textarea', rows: 2, value: task?.responsibility_notes || '', hint: 'Qui décide, qui réalise, qui valide.' })}</div>
  </div>`;

  await openModal({
    title: editing ? 'Modifier la tâche' : 'Ajouter une tâche',
    sub: 'Chaque étape documente ses entrées, activités, responsabilités et sorties.',
    size: 'modal-lg',
    body,
    submitLabel: editing ? 'Enregistrer la tâche' : 'Créer la tâche',
    async onSubmit(form, { setError }) {
      const data = readForm(form);
      if (!data.title) { setError('Le titre de la tâche est obligatoire.'); return false; }
      if (data.planned_start && data.planned_end && data.planned_end < data.planned_start) {
        setError('La fin prévue doit être postérieure au début prévu.');
        return false;
      }
      try {
        if (editing) await request(`/tasks/${task.id}`, { method: 'PATCH', body: data });
        else await request(`/phases/${phaseId}/tasks`, { method: 'POST', body: data });
      } catch (error) {
        firstError(error, setError);
        return false;
      }
      toast(editing ? 'Tâche mise à jour.' : 'Tâche créée.');
      await ctx.reload();
      return true;
    },
  });
}

/* ------------------------------------------------------------- Détail */
export async function openTaskDetail(ctx, task) {
  const canManage = ctx.canManage;
  const canProgress = canManage || (ctx.canContribute && task.assignees.some((a) => a.user_id === ctx.user.id));
  await openModal({
    title: task.title,
    sub: `${task.phase_name || 'Phase'} · ${task.outputs || 'livrable non renseigné'}`,
    size: 'modal-lg',
    hideSubmit: true,
    footerExtra: `<span class="spacer"></span>
      ${canProgress ? '<button type="button" class="btn btn-secondary" data-detail-progress>Mettre à jour l’avancement</button>' : ''}
      ${canManage ? '<button type="button" class="btn btn-primary" data-detail-edit>Modifier la tâche</button>' : ''}`,
    body: `
      <div class="row wrap" style="gap:8px;margin-bottom:14px">${statusChip(task.status)}${statusChip(task.priority, { kind: 'priority' })}
        ${task.estimated_duration_days !== null ? `<span class="chip chip-soft">${task.estimated_duration_days} jours estimés</span>` : '<span class="chip chip-high"><span class="dot"></span>Durée non renseignée</span>'}
      </div>
      <div class="dashboard-grid">
        <div class="col-6"><div class="callout"><strong>Entrées</strong><br>${esc(task.entry_criteria || 'Non renseignées')}</div></div>
        <div class="col-6"><div class="callout"><strong>Sorties / livrables</strong><br>${esc(task.outputs || 'Non renseignées')}</div></div>
        <div class="col-6"><div class="callout"><strong>Activités</strong><br>${esc(task.activities || 'Non renseignées')}</div></div>
        <div class="col-6"><div class="callout"><strong>Responsabilités</strong><br>${esc(task.responsibility_notes || 'Non renseignées')}</div></div>
      </div>
      <div class="divider"></div>
      <div class="row between wrap" style="gap:10px">
        <div><div class="small muted">Avancement</div>${progressRow(task.progress)}</div>
        <div><div class="small muted">Période prévue</div><strong class="small">${esc(fmtDate(task.planned_start, '—'))} → ${esc(fmtDate(task.planned_end, '—'))}</strong></div>
        <div><div class="small muted">Période réelle</div><strong class="small">${esc(fmtDate(task.actual_start, '—'))} → ${esc(fmtDate(task.actual_end, '—'))}</strong></div>
        <div><div class="small muted">Coût prévu / réel</div><strong class="small">${esc(fmtMoney(task.planned_cost, ctx.project.currency))} / ${esc(fmtMoney(task.actual_cost, ctx.project.currency))}</strong></div>
      </div>
      <div class="divider"></div>
      <h3 style="font-size:13.5px;margin-bottom:8px">Affectations</h3>
      ${task.assignees.length ? `<div class="row wrap" style="gap:8px">${task.assignees.map((assignee) => `<span class="chip chip-soft">${esc(assignee.full_name)} · ${fmtNum(assignee.allocation_percent)} %</span>`).join('')}</div>` : '<p class="small muted" style="margin:0">Aucun membre affecté.</p>'}
      ${task.blocked_reason ? `<div class="alert alert-danger" style="margin-top:14px"><div class="alert-icon">${icon('alert')}</div><div class="alert-body"><div class="alert-title">Blocage signalé</div><div class="alert-message">${esc(task.blocked_reason)}</div></div></div>` : ''}
      ${task.description ? `<div class="divider"></div><h3 style="font-size:13.5px;margin-bottom:6px">Description</h3><p class="small" style="margin:0">${esc(task.description)}</p>` : ''}`,
    onMount(form, backdrop) {
      const footer = backdrop.querySelector('.modal-foot');
      footer?.querySelector('[data-detail-progress]')?.addEventListener('click', () => openProgressModal(ctx, task));
      footer?.querySelector('[data-detail-edit]')?.addEventListener('click', () => openTaskModal(ctx, task, task.phase_id));
    },
  });
}

/* ------------------------------------------------------------- Avancement */
export async function openProgressModal(ctx, task) {
  await openModal({
    title: 'Mettre à jour l’avancement',
    sub: task.title,
    body: `<div class="form-grid">
      ${field({ label: 'Avancement (%)', name: 'progress', type: 'number', value: task.progress ?? 0, attrs: 'min="0" max="100" step="1"', hint: 'Un avancement de 100 % passe automatiquement la tâche en « Terminée ».' })}
      ${field({ label: 'Statut', name: 'status', type: 'select', value: task.status, options: taskStatuses(ctx) })}
      <div class="full">${field({ label: 'Motif du blocage', name: 'blocked_reason', type: 'textarea', rows: 2, value: task.blocked_reason || '', hint: 'Obligatoire lorsque le statut est « Bloquée ».' })}</div>
    </div>`,
    submitLabel: 'Enregistrer l’avancement',
    async onSubmit(form, { setError }) {
      const data = readForm(form);
      if (data.status === 'blocked' && !data.blocked_reason) {
        setError('Précisez le motif du blocage.');
        return false;
      }
      try {
        await request(`/tasks/${task.id}/progress`, { method: 'PATCH', body: data });
      } catch (error) {
        firstError(error, setError);
        return false;
      }
      toast('Avancement enregistré.');
      await ctx.reload();
      return true;
    },
  });
}

/* ------------------------------------------------------------- Dépendances */
export async function openDependenciesModal(ctx, task) {
  let detail;
  try {
    detail = await request(`/tasks/${task.id}`);
  } catch (error) {
    handleOrToast(error);
    return;
  }
  const dependencies = detail.dependencies || [];
  const incoming = dependencies.filter((dep) => dep.successor_task_id === task.id);
  const outgoing = dependencies.filter((dep) => dep.predecessor_task_id === task.id);
  const tasksById = new Map((ctx.getTasks?.() || []).map((item) => [item.id, item]));
  const titleOf = (id) => tasksById.get(id)?.title || 'Tâche';
  const existingPredecessors = new Set(incoming.map((dep) => dep.predecessor_task_id));
  const candidates = (detail.available_predecessors || []).filter((item) => !existingPredecessors.has(item.id));

  const list = (items, renderText) => items.length
    ? `<ul class="list-plain">${items.map((dep) => `<li class="row between wrap">
        <div style="min-width:0"><div class="small" style="font-weight:550">${esc(renderText(dep))}</div>
        <div class="small muted">${esc(label(dep.dependency_type))}${dep.lag_days ? ` · décalage ${dep.lag_days} j` : ''}</div></div>
        <button type="button" class="btn btn-danger-ghost btn-sm" data-delete-dep="${esc(dep.id)}">Retirer</button>
      </li>`).join('')}</ul>`
    : '<p class="small muted" style="margin:4px 0 0">Aucune.</p>';

  await openModal({
    title: 'Dépendances de la tâche',
    sub: task.title,
    size: 'modal-lg',
    hideSubmit: true,
    body: `
      <div class="callout" style="margin-bottom:16px">
        Une dépendance <strong>Fin → Début</strong> signifie que la tâche successeur ne peut démarrer qu’après la fin de la tâche prédécesseur. Le serveur refuse les cycles et les tâches d’un autre projet.
      </div>
      <div class="dashboard-grid">
        <div class="col-6"><h3 style="font-size:13.5px;margin-bottom:6px">Prédécesseurs</h3>${list(incoming, (dep) => titleOf(dep.predecessor_task_id))}</div>
        <div class="col-6"><h3 style="font-size:13.5px;margin-bottom:6px">Successeurs</h3>${list(outgoing, (dep) => titleOf(dep.successor_task_id))}</div>
      </div>
      <div class="divider"></div>
      <h3 style="font-size:13.5px;margin-bottom:10px">Ajouter un prédécesseur</h3>
      <div id="dep-error" class="login-error" hidden style="margin-bottom:12px"></div>
      <div class="form-grid" id="dep-form">
        ${field({ label: 'Tâche prédécesseur', name: 'predecessor_task_id', type: 'select', options: candidates.length ? candidates.map((item) => ({ value: item.id, label: `${item.phase_name} — ${item.title}` })) : [{ value: '', label: 'Aucune tâche disponible' }] })}
        ${field({ label: 'Type', name: 'dependency_type', type: 'select', value: 'FS', options: (ctx.enums?.dependency_types || ['FS', 'SS', 'FF', 'SF']).map((value) => ({ value, label: `${value} · ${ctx.enums?.dependency_labels?.[value] || label(value)}` })) })}
        ${field({ label: 'Décalage (jours)', name: 'lag_days', type: 'number', value: 0, attrs: 'min="-365" max="365" step="1"' })}
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:12px"><button type="button" class="btn btn-primary btn-sm" data-add-dep>Ajouter la dépendance</button></div>`,
    onMount(form, backdrop) {
      backdrop.querySelectorAll('[data-delete-dep]').forEach((button) => {
        button.addEventListener('click', async () => {
          try {
            await request(`/tasks/${task.id}/dependencies/${button.dataset.deleteDep}`, { method: 'DELETE' });
            toast('Dépendance retirée.');
            backdrop.remove();
            await ctx.reload();
          } catch (error) {
            handleOrToast(error);
          }
        });
      });
      backdrop.querySelector('[data-add-dep]')?.addEventListener('click', async () => {
        const depForm = backdrop.querySelector('#dep-form');
        const data = {};
        depForm.querySelectorAll('input,select,textarea').forEach((input) => { if (input.name) data[input.name] = input.value; });
        const errorBox = backdrop.querySelector('#dep-error');
        errorBox.hidden = true;
        if (!data.predecessor_task_id) {
          errorBox.hidden = false;
          errorBox.textContent = 'Sélectionnez une tâche prédécesseur.';
          return;
        }
        try {
          await request(`/tasks/${task.id}/dependencies`, { method: 'POST', body: data });
          toast('Dépendance ajoutée.');
          backdrop.remove();
          await ctx.reload();
        } catch (error) {
          errorBox.hidden = false;
          errorBox.textContent = error.message;
        }
      });
    },
  });
}

/* ------------------------------------------------------------- Affectations */
export async function openAssignmentsModal(ctx, task) {
  const members = [{ user: ctx.project.owner, project_role: 'manager' }, ...ctx.project.members].filter((member) => member.user);
  const assigned = new Set(task.assignees.map((assignee) => assignee.user_id));
  const available = members.filter((member) => !assigned.has(member.user.id));

  await openModal({
    title: 'Affectations de la tâche',
    sub: task.title,
    size: 'modal-lg',
    hideSubmit: true,
    body: `
      <h3 style="font-size:13.5px;margin-bottom:8px">Membres affectés</h3>
      ${task.assignees.length ? `<div class="table-wrap"><table class="data"><thead><tr><th>Membre</th><th class="num">Allocation</th><th class="actions">Action</th></tr></thead>
        <tbody>${task.assignees.map((assignee) => `<tr>
          <td>${esc(assignee.full_name)}</td>
          <td class="num">${fmtNum(assignee.allocation_percent)} %</td>
          <td class="actions"><button class="btn btn-danger-ghost btn-sm" data-remove-assignment="${esc(assignee.assignment_id)}">Retirer</button></td>
        </tr>`).join('')}</tbody></table></div>` : '<p class="small muted" style="margin:0">Aucun membre affecté.</p>'}
      <div class="divider"></div>
      <h3 style="font-size:13.5px;margin-bottom:10px">Affecter un membre du projet</h3>
      <div id="assign-error" class="login-error" hidden style="margin-bottom:12px"></div>
      ${available.length ? `<div class="form-grid" id="assign-form">
        ${field({ label: 'Membre', name: 'user_id', type: 'select', options: available.map((member) => ({ value: member.user.id, label: `${member.user.full_name} — ${label(member.project_role)}` })) })}
        ${field({ label: 'Allocation (%)', name: 'allocation_percent', type: 'number', value: 100, attrs: 'min="0" max="100" step="1"' })}
      </div>
      <div class="row" style="justify-content:flex-end;margin-top:12px"><button type="button" class="btn btn-primary btn-sm" data-add-assignment>Affecter</button></div>`
        : '<p class="small muted" style="margin:0">Tous les membres du projet sont déjà affectés à cette tâche.</p>'}`,
    onMount(form, backdrop) {
      backdrop.querySelectorAll('[data-remove-assignment]').forEach((button) => {
        button.addEventListener('click', async () => {
          try {
            await request(`/tasks/${task.id}/assignments/${button.dataset.removeAssignment}`, { method: 'DELETE' });
            toast('Affectation retirée.');
            backdrop.remove();
            await ctx.reload();
          } catch (error) {
            handleOrToast(error);
          }
        });
      });
      backdrop.querySelector('[data-add-assignment]')?.addEventListener('click', async () => {
        const data = {};
        backdrop.querySelectorAll('#assign-form input, #assign-form select').forEach((input) => { data[input.name] = input.value; });
        const errorBox = backdrop.querySelector('#assign-error');
        errorBox.hidden = true;
        try {
          await request(`/tasks/${task.id}/assignments`, { method: 'POST', body: data });
          toast('Membre affecté.');
          backdrop.remove();
          await ctx.reload();
        } catch (error) {
          errorBox.hidden = false;
          errorBox.textContent = error.message;
        }
      });
    },
  });
}

async function deleteTask(ctx, task) {
  const confirmed = await confirmDialog({
    title: 'Supprimer cette tâche ?',
    message: `La tâche « ${task.title} » sera supprimée. Si elle est référencée par des dépendances, la suppression sera refusée.`,
    confirmLabel: 'Supprimer',
    danger: true,
  });
  if (!confirmed) return;
  try {
    await request(`/tasks/${task.id}`, { method: 'DELETE' });
    toast('Tâche supprimée.');
    await ctx.reload();
  } catch (error) {
    handleOrToast(error);
  }
}

function firstError(error, setError) {
  const first = Object.values(error?.details || {})[0];
  setError(first || error?.message || 'Une erreur est survenue.');
}

function handleOrToast(error) {
  if (error?.status === 401) { window.location.replace('/login'); return; }
  toast(error.message || 'Une erreur est survenue.', 'danger');
}
