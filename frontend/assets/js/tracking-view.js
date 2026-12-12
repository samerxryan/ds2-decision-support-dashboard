// Onglets Coûts / Qualité et Risques / Décisions.
import { request } from './api.js';
import { budgetBars } from './charts.js';
import { icon } from './icons.js';
import {
  downloadCsv, emptyState, esc, field, fmtDate, fmtDateTime, fmtMoney, fmtNum,
  fmtPct, infoTip, label, openModal, qs, readForm, statusChip, toast, todayIso,
} from './ui.js';

/* =============================================================== Coûts */
export function renderCostsTab(ctx, panel) {
  panel.innerHTML = `${costsSection(ctx)}${qualitySection(ctx)}`;
  bindCosts(ctx, panel);
  bindQuality(ctx, panel);
}

export function renderQualityTab(ctx, panel) {
  panel.innerHTML = qualitySection(ctx);
  bindQuality(ctx, panel);
}

function projectTasks(ctx) {
  return (ctx.project?.phases || []).flatMap((phase) => phase.tasks.map((task) => ({ ...task, phase_name: phase.name })));
}

function taskOptions(ctx, selected) {
  return [{ value: '', label: 'Aucune tâche liée' }, ...projectTasks(ctx).map((task) => ({ value: task.id, label: `${task.phase_name} — ${task.title}` }))]
    .map((option) => ({ ...option, selected: option.value === (selected || '') }));
}

function costsSection(ctx) {
  const budget = ctx.metrics?.budget || {};
  const entries = ctx.costs || [];
  const currency = ctx.project.currency || 'TND';
  const categories = [...entries.reduce((map, entry) => {
    const key = entry.category || 'Non catégorisé';
    map.set(key, (map.get(key) || 0) + Number(entry.amount || 0));
    return map;
  }, new Map()).entries()].sort((a, b) => b[1] - a[1]);
  const maxCategory = Math.max(1, ...categories.map(([, value]) => value));

  return `<section class="page-section">
    <div class="dashboard-grid">
      <div class="card col-3"><div class="kpi">
        <div class="kpi-top"><div><div class="kpi-label">Budget total</div><div class="kpi-value" style="font-size:20px">${esc(fmtMoney(budget.budget, currency))}</div></div>
        <span class="kpi-accent tone-accent">${icon('wallet')}</span></div>
        <div class="kpi-context">Enveloppe validée du projet</div>
      </div></div>
      <div class="card col-3"><div class="kpi">
        <div class="kpi-top"><div><div class="kpi-label">Coûts prévus ${infoTip(budget.formula_planned || 'Somme des coûts prévus des tâches.')}</div>
          <div class="kpi-value" style="font-size:20px">${esc(fmtMoney(budget.planned_total, currency))}</div></div>
        <span class="kpi-accent tone-primary">${icon('list')}</span></div>
        <div class="kpi-context">Cumul des estimations par tâche</div>
      </div></div>
      <div class="card col-3"><div class="kpi">
        <div class="kpi-top"><div><div class="kpi-label">Coûts réels ${infoTip(budget.formula_actual || 'Somme des écritures de coûts, sinon somme des coûts réels des tâches.')}</div>
          <div class="kpi-value" style="font-size:20px">${esc(fmtMoney(budget.actual_total, currency))}</div></div>
        <span class="kpi-accent tone-warning">${icon('activity')}</span></div>
        <div class="kpi-context">${entries.length} écriture(s) de coût enregistrée(s)</div>
      </div></div>
      <div class="card col-3"><div class="kpi">
        <div class="kpi-top"><div><div class="kpi-label">Écart budgétaire ${infoTip(budget.formula_variance || 'Coûts réels − coûts prévus. Un écart positif signale un dépassement.')}</div>
          <div class="kpi-value" style="font-size:20px;${budget.variance > 0 ? 'color:var(--danger)' : ''}">${esc(fmtMoney(budget.variance, currency))}</div></div>
        <span class="kpi-accent ${budget.variance > 0 ? 'tone-danger' : 'tone-success'}">${icon('barChart')}</span></div>
        <div class="kpi-context">Consommation : <strong>${esc(fmtPct(budget.consumption_percent, 1, 'non renseignée'))}</strong></div>
      </div></div>
    </div>

    <div class="dashboard-grid" style="margin-top:18px">
      <div class="col-8">
        <div class="card">
          <div class="card-head">
            <div><h2>Écritures de coûts</h2><div class="card-sub">Les écritures alimentent le coût réel et l’écart budgétaire.</div></div>
            <span class="spacer"></span>
            <button class="btn btn-ghost btn-sm" id="cost-csv" type="button">${icon('download')} CSV</button>
            ${ctx.canManage ? `<button class="btn btn-primary btn-sm" id="add-cost" type="button">${icon('plus')} Ajouter un coût</button>` : ''}
          </div>
          ${entries.length ? `<div class="table-wrap"><table class="data">
            <thead><tr><th>Date</th><th>Libellé</th><th>Catégorie</th><th>Tâche</th><th class="num">Montant</th><th>Saisi par</th></tr></thead>
            <tbody>${entries.map((entry) => `<tr>
              <td class="small" style="white-space:nowrap">${esc(fmtDate(entry.entry_date))}</td>
              <td><span class="cell-title">${esc(entry.label)}</span></td>
              <td class="small">${esc(entry.category || '—')}</td>
              <td class="small">${esc(entry.task_title || '—')}</td>
              <td class="num"><strong>${esc(fmtMoney(entry.amount, currency))}</strong></td>
              <td class="small muted">${esc(entry.created_by_name || '—')}</td>
            </tr>`).join('')}</tbody>
          </table></div>` : emptyState({
            title: 'Aucune écriture de coût',
            text: 'Enregistrez les dépenses réelles pour suivre l’écart budgétaire du projet.',
            iconName: 'wallet',
            actionLabel: ctx.canManage ? 'Ajouter un coût' : '',
            actionId: 'empty-add-cost',
          })}
        </div>
      </div>
      <div class="col-4">
        <div class="card">
          <div class="card-head"><div><h2>Répartition</h2><div class="card-sub">Par catégorie d’écriture.</div></div></div>
          <div class="card-body">
            ${budgetBars(budget.budget, budget.planned_total, budget.actual_total, currency)}
            ${categories.length ? `<div class="divider"></div><div class="stack" style="gap:12px">
              ${categories.map(([name, value]) => `<div>
                <div class="row between small"><span>${esc(name)}</span><strong>${esc(fmtMoney(value, currency))}</strong></div>
                <div class="progress" style="margin-top:5px"><span style="width:${Math.round((value / maxCategory) * 100)}%"></span></div>
              </div>`).join('')}
            </div>` : '<p class="small muted" style="margin:12px 0 0">Aucune catégorie renseignée.</p>'}
          </div>
        </div>
      </div>
    </div>
  </section>`;
}

function bindCosts(ctx, panel) {
  qs('#add-cost', panel)?.addEventListener('click', () => openCostModal(ctx));
  qs('#empty-add-cost', panel)?.addEventListener('click', () => openCostModal(ctx));
  qs('#cost-csv', panel)?.addEventListener('click', () => {
    const currency = ctx.project.currency || 'TND';
    downloadCsv(`couts-${ctx.project.code || ctx.projectId}.csv`,
      ['Date', 'Libellé', 'Catégorie', 'Tâche', 'Montant', 'Devise', 'Saisi par'],
      (ctx.costs || []).map((entry) => [fmtDate(entry.entry_date), entry.label, entry.category || '', entry.task_title || '', fmtNum(entry.amount, 2), currency, entry.created_by_name || '']));
  });
}

async function openCostModal(ctx) {
  const currency = ctx.project.currency || 'TND';
  await openModal({
    title: 'Ajouter un coût',
    sub: `Le montant est exprimé en ${currency}.`,
    body: `<div class="form-grid">
      ${field({ label: 'Libellé', name: 'label', required: true, placeholder: 'Ex. Prestation de développement' })}
      ${field({ label: 'Montant', name: 'amount', type: 'number', required: true, attrs: 'min="0" step="0.01"' })}
      ${field({ label: 'Date', name: 'entry_date', type: 'date', required: true, value: todayIso() })}
      ${field({ label: 'Catégorie', name: 'category', placeholder: 'Ex. Main-d’œuvre, logiciel, déplacement' })}
      <div class="full">${field({ label: 'Tâche associée', name: 'task_id', type: 'select', options: taskOptions(ctx) })}</div>
    </div>`,
    submitLabel: 'Enregistrer le coût',
    async onSubmit(form, { setError }) {
      const data = readForm(form);
      if (!data.label) { setError('Le libellé est obligatoire.'); return false; }
      if (!data.amount) { setError('Le montant est obligatoire.'); return false; }
      data.task_id = qs('[name="task_id"]', form).value || null;
      try {
        await request(`/projects/${ctx.projectId}/costs`, { method: 'POST', body: data });
      } catch (error) {
        setError(firstMessage(error));
        return false;
      }
      toast('Coût enregistré.');
      await ctx.reload();
      return true;
    },
  });
}

/* =============================================================== Qualité */
function qualitySection(ctx) {
  const metrics = ctx.metrics?.quality || {};
  const checks = ctx.quality || [];
  const canEdit = ctx.canContribute || ctx.canManage;
  return `<section class="page-section" style="margin-top:${(ctx.costs || []).length ? '18px' : '0'}">
    <div class="dashboard-grid">
      <div class="card col-3"><div class="kpi">
        <div class="kpi-top"><div><div class="kpi-label">Taux de réussite ${infoTip(metrics.formula || 'Contrôles réussis ÷ contrôles évalués (hors en attente).')}</div>
          <div class="kpi-value">${metrics.rate === null || metrics.rate === undefined ? '—' : `${fmtNum(metrics.rate, 0)}<small>%</small>`}</div></div>
        <span class="kpi-accent tone-success">${icon('shield')}</span></div>
        <div class="kpi-context">${fmtNum(metrics.passed)} réussis · ${fmtNum(metrics.failed)} échoués · ${fmtNum(metrics.pending)} en attente</div>
      </div></div>
      <div class="card col-9">
        <div class="card-head">
          <div><h2>Contrôles qualité</h2><div class="card-sub">Chaque contrôle évalue des critères de qualité et documente les écarts.</div></div>
          <span class="spacer"></span>
          <button class="btn btn-ghost btn-sm" id="quality-csv" type="button">${icon('download')} CSV</button>
          ${canEdit ? `<button class="btn btn-secondary btn-sm" id="add-quality" type="button">${icon('plus')} Nouveau contrôle</button>` : ''}
        </div>
        ${checks.length ? `<div class="table-wrap"><table class="data">
          <thead><tr><th>Contrôle</th><th>Critères</th><th>Tâche</th><th>Résultat</th><th>Évalué le</th><th class="actions">Action</th></tr></thead>
          <tbody>${checks.map((check) => `<tr>
            <td><span class="cell-title">${esc(check.title)}</span>${check.notes ? `<div class="cell-sub">${esc(check.notes)}</div>` : ''}</td>
            <td class="small" style="max-width:280px">${esc(check.criteria || '—')}</td>
            <td class="small">${esc(check.task_title || '—')}</td>
            <td>${statusChip(check.result)}</td>
            <td class="small">${esc(check.checked_at ? fmtDateTime(check.checked_at) : '—')}${check.checked_by_name ? `<div class="cell-sub">${esc(check.checked_by_name)}</div>` : ''}</td>
            <td class="actions">${canEdit ? `<button class="btn btn-ghost btn-sm btn-icon" data-edit-quality="${esc(check.id)}" title="Mettre à jour le contrôle" aria-label="Mettre à jour ${esc(check.title)}">${icon('edit')}</button>` : ''}</td>
          </tr>`).join('')}</tbody>
        </table></div>` : emptyState({
          title: 'Aucun contrôle qualité',
          text: 'Définissez les critères de qualité et suivez les résultats des contrôles.',
          iconName: 'shield',
          actionLabel: canEdit ? 'Nouveau contrôle' : '',
          actionId: 'empty-add-quality',
        })}
      </div>
    </div>
  </section>`;
}

function bindQuality(ctx, panel) {
  qs('#add-quality', panel)?.addEventListener('click', () => openQualityModal(ctx));
  qs('#empty-add-quality', panel)?.addEventListener('click', () => openQualityModal(ctx));
  qs('#quality-csv', panel)?.addEventListener('click', () => {
    downloadCsv(`qualite-${ctx.project.code || ctx.projectId}.csv`,
      ['Contrôle', 'Critères', 'Tâche', 'Résultat', 'Évalué le', 'Évaluateur', 'Notes'],
      (ctx.quality || []).map((check) => [check.title, check.criteria || '', check.task_title || '', label(check.result), check.checked_at ? fmtDateTime(check.checked_at) : '', check.checked_by_name || '', check.notes || '']));
  });
  panel.querySelectorAll('[data-edit-quality]').forEach((button) => {
    button.addEventListener('click', () => {
      const check = (ctx.quality || []).find((item) => item.id === button.dataset.editQuality);
      if (check) openQualityModal(ctx, check);
    });
  });
}

async function openQualityModal(ctx, check = null) {
  const editing = Boolean(check);
  const results = (ctx.enums?.quality_results || ['passed', 'failed', 'pending'])
    .map((value) => ({ value, label: ctx.enums?.quality_result_labels?.[value] || label(value) }));
  await openModal({
    title: editing ? 'Mettre à jour le contrôle' : 'Nouveau contrôle qualité',
    sub: 'Un contrôle en attente n’entre pas dans le taux de réussite.',
    body: `<div class="form-grid">
      ${field({ label: 'Intitulé du contrôle', name: 'title', required: true, value: check?.title || '', placeholder: 'Ex. Revue de conformité du cahier des charges' })}
      ${field({ label: 'Résultat', name: 'result', type: 'select', value: check?.result || 'pending', options: results })}
      ${field({ label: 'Date du contrôle', name: 'checked_at', type: 'date', value: check?.checked_at ? check.checked_at.slice(0, 10) : '' })}
      <div class="full">${field({ label: 'Tâche associée', name: 'task_id', type: 'select', value: check?.task_id || '', options: taskOptions(ctx, check?.task_id) })}</div>
      <div class="full">${field({ label: 'Critères évalués', name: 'criteria', type: 'textarea', rows: 2, value: check?.criteria || '', hint: 'Critères mesurables et référentiel utilisé.' })}</div>
      <div class="full">${field({ label: 'Notes et écarts constatés', name: 'notes', type: 'textarea', rows: 2, value: check?.notes || '' })}</div>
    </div>`,
    submitLabel: editing ? 'Enregistrer le contrôle' : 'Créer le contrôle',
    async onSubmit(form, { setError }) {
      const data = readForm(form);
      if (!data.title) { setError('L’intitulé du contrôle est obligatoire.'); return false; }
      data.task_id = qs('[name="task_id"]', form).value || null;
      try {
        if (editing) await request(`/quality-checks/${check.id}`, { method: 'PATCH', body: data });
        else await request(`/projects/${ctx.projectId}/quality-checks`, { method: 'POST', body: data });
      } catch (error) {
        setError(firstMessage(error));
        return false;
      }
      toast(editing ? 'Contrôle mis à jour.' : 'Contrôle créé.');
      await ctx.reload();
      return true;
    },
  });
}

/* =============================================================== Risques */
export function renderRisksTab(ctx, panel) {
  panel.innerHTML = `${risksSection(ctx)}${decisionsSection(ctx)}`;
  bindRisks(ctx, panel);
  bindDecisions(ctx, panel);
}

export function renderDecisionsTab(ctx, panel) {
  panel.innerHTML = decisionsSection(ctx);
  bindDecisions(ctx, panel);
}

function severityChip(severity) {
  if (severity === null || severity === undefined) return '<span class="chip chip-soft">Non évaluée</span>';
  const tone = severity >= 15 ? 'critical' : severity >= 8 ? 'high' : 'low';
  const text = severity >= 15 ? 'Élevée' : severity >= 8 ? 'Modérée' : 'Faible';
  return `<span class="chip chip-${tone}"><span class="dot"></span>${text} · ${severity}/25</span>`;
}

function risksSection(ctx) {
  const risks = ctx.risks || [];
  const open = risks.filter((risk) => risk.status === 'open').length;
  const severe = risks.filter((risk) => (risk.severity || 0) >= 15 && risk.status !== 'closed').length;
  const mitigated = risks.filter((risk) => risk.status === 'mitigated').length;
  const closed = risks.filter((risk) => risk.status === 'closed').length;
  return `<section class="page-section">
    <div class="dashboard-grid">
      <div class="card col-3"><div class="kpi">
        <div class="kpi-top"><div><div class="kpi-label">Risques ouverts</div><div class="kpi-value">${fmtNum(open)}</div></div><span class="kpi-accent ${open ? 'tone-warning' : 'tone-success'}">${icon('alert')}</span></div>
        <div class="kpi-context">Risques à surveiller activement</div>
      </div></div>
      <div class="card col-3"><div class="kpi">
        <div class="kpi-top"><div><div class="kpi-label">Risques critiques ${infoTip('Probabilité × impact ≥ 15 sur une échelle de 1 à 5.')}</div><div class="kpi-value" style="${severe ? 'color:var(--danger)' : ''}">${fmtNum(severe)}</div></div><span class="kpi-accent ${severe ? 'tone-danger' : 'tone-success'}">${icon('shield')}</span></div>
        <div class="kpi-context">Nécessitent un plan d’action prioritaire</div>
      </div></div>
      <div class="card col-3"><div class="kpi">
        <div class="kpi-top"><div><div class="kpi-label">Atténués</div><div class="kpi-value">${fmtNum(mitigated)}</div></div><span class="kpi-accent tone-primary">${icon('checkCircle')}</span></div>
        <div class="kpi-context">Plans de mitigation engagés</div>
      </div></div>
      <div class="card col-3"><div class="kpi">
        <div class="kpi-top"><div><div class="kpi-label">Clôturés</div><div class="kpi-value">${fmtNum(closed)}</div></div><span class="kpi-accent tone-success">${icon('check')}</span></div>
        <div class="kpi-context">Risques maîtrisés ou sans objet</div>
      </div></div>
    </div>

    <div class="card" style="margin-top:18px">
      <div class="card-head">
        <div><h2>Registre des risques</h2><div class="card-sub">Probabilité et impact notés de 1 à 5. La sévérité est leur produit.</div></div>
        <span class="spacer"></span>
        <button class="btn btn-ghost btn-sm" id="risk-csv" type="button">${icon('download')} CSV</button>
        ${(ctx.canContribute || ctx.canManage) ? `<button class="btn btn-primary btn-sm" id="add-risk" type="button">${icon('plus')} Identifier un risque</button>` : ''}
      </div>
      ${risks.length ? `<div class="table-wrap"><table class="data">
        <thead><tr><th>Risque</th><th class="num">P</th><th class="num">I</th><th>Sévérité</th><th>Statut</th><th>Responsable</th><th>Plan de mitigation</th><th class="actions">Action</th></tr></thead>
        <tbody>${risks.map((risk) => `<tr>
          <td><span class="cell-title">${esc(risk.title)}</span>${risk.description ? `<div class="cell-sub">${esc(risk.description)}</div>` : ''}</td>
          <td class="num">${fmtNum(risk.probability)}</td>
          <td class="num">${fmtNum(risk.impact)}</td>
          <td>${severityChip(risk.severity)}</td>
          <td>${statusChip(risk.status)}</td>
          <td class="small">${esc(risk.owner_name || '—')}</td>
          <td class="small" style="max-width:260px">${esc(risk.mitigation_plan || '—')}</td>
          <td class="actions">${ctx.canManage ? `<button class="btn btn-ghost btn-sm btn-icon" data-edit-risk="${esc(risk.id)}" title="Mettre à jour le risque" aria-label="Mettre à jour ${esc(risk.title)}">${icon('edit')}</button>` : ''}</td>
        </tr>`).join('')}</tbody>
      </table></div>` : emptyState({
        title: 'Aucun risque identifié',
        text: 'Consignez les risques du projet avec leur probabilité, leur impact et leur plan de mitigation.',
        iconName: 'shield',
        actionLabel: (ctx.canContribute || ctx.canManage) ? 'Identifier un risque' : '',
        actionId: 'empty-add-risk',
      })}
    </div>
  </section>`;
}

function bindRisks(ctx, panel) {
  qs('#add-risk', panel)?.addEventListener('click', () => openRiskModal(ctx));
  qs('#empty-add-risk', panel)?.addEventListener('click', () => openRiskModal(ctx));
  qs('#risk-csv', panel)?.addEventListener('click', () => {
    downloadCsv(`risques-${ctx.project.code || ctx.projectId}.csv`,
      ['Risque', 'Description', 'Probabilité', 'Impact', 'Sévérité', 'Statut', 'Responsable', 'Mitigation'],
      (ctx.risks || []).map((risk) => [risk.title, risk.description || '', risk.probability ?? '', risk.impact ?? '', risk.severity ?? '', label(risk.status), risk.owner_name || '', risk.mitigation_plan || '']));
  });
  panel.querySelectorAll('[data-edit-risk]').forEach((button) => {
    button.addEventListener('click', () => {
      const risk = (ctx.risks || []).find((item) => item.id === button.dataset.editRisk);
      if (risk) openRiskModal(ctx, risk);
    });
  });
}

function memberOptions(ctx, selectedId) {
  const members = [{ user: ctx.project.owner }, ...(ctx.project.members || [])]
    .map((member) => member.user)
    .filter(Boolean);
  const unique = [...new Map(members.map((user) => [user.id, user])).values()];
  return [{ value: '', label: 'Non affecté' }, ...unique.map((user) => ({ value: user.id, label: user.full_name }))]
    .map((option) => ({ ...option, selected: option.value === (selectedId || '') }));
}

async function openRiskModal(ctx, risk = null) {
  const editing = Boolean(risk);
  const statuses = (ctx.enums?.risk_statuses || ['open', 'mitigated', 'closed'])
    .map((value) => ({ value, label: ctx.enums?.risk_status_labels?.[value] || label(value) }));
  await openModal({
    title: editing ? 'Mettre à jour le risque' : 'Identifier un risque',
    sub: 'La sévérité est calculée automatiquement : probabilité × impact.',
    body: `<div class="form-grid">
      ${field({ label: 'Intitulé du risque', name: 'title', required: true, value: risk?.title || '', placeholder: 'Ex. Indisponibilité de la ressource clé' })}
      ${field({ label: 'Statut', name: 'status', type: 'select', value: risk?.status || 'open', options: statuses })}
      ${field({ label: 'Probabilité (1 à 5)', name: 'probability', type: 'number', value: risk?.probability ?? 3, attrs: 'min="1" max="5" step="1"' })}
      ${field({ label: 'Impact (1 à 5)', name: 'impact', type: 'number', value: risk?.impact ?? 3, attrs: 'min="1" max="5" step="1"' })}
      <div class="full">${field({ label: 'Responsable du risque', name: 'owner_id', type: 'select', value: risk?.owner_id || '', options: memberOptions(ctx, risk?.owner_id) })}</div>
      <div class="full">${field({ label: 'Description', name: 'description', type: 'textarea', rows: 2, value: risk?.description || '', hint: 'Cause, événement redouté et conséquence.' })}</div>
      <div class="full">${field({ label: 'Plan de mitigation', name: 'mitigation_plan', type: 'textarea', rows: 2, value: risk?.mitigation_plan || '', hint: 'Actions de prévention, de réduction ou de repli.' })}</div>
    </div>`,
    submitLabel: editing ? 'Enregistrer le risque' : 'Créer le risque',
    async onSubmit(form, { setError }) {
      const data = readForm(form);
      if (!data.title) { setError('L’intitulé du risque est obligatoire.'); return false; }
      data.owner_id = qs('[name="owner_id"]', form).value || null;
      try {
        if (editing) await request(`/risks/${risk.id}`, { method: 'PATCH', body: data });
        else await request(`/projects/${ctx.projectId}/risks`, { method: 'POST', body: data });
      } catch (error) {
        setError(firstMessage(error));
        return false;
      }
      toast(editing ? 'Risque mis à jour.' : 'Risque enregistré.');
      await ctx.reload();
      return true;
    },
  });
}

/* =============================================================== Décisions */
function decisionsSection(ctx) {
  const decisions = ctx.decisions || [];
  const counts = decisions.reduce((map, decision) => {
    map[decision.status] = (map[decision.status] || 0) + 1;
    return map;
  }, {});
  const pending = (counts.proposed || 0) + (counts.approved || 0);
  return `<section class="page-section" style="margin-top:18px">
    <div class="card">
      <div class="card-head">
        <div><h2>Journal des décisions</h2><div class="card-sub">Chaque décision trace son contexte, sa justification et son plan d’action.</div></div>
        <span class="spacer"></span>
        <span class="chip chip-soft">${fmtNum(decisions.length)} décision(s)</span>
        <span class="chip chip-proposed">${fmtNum(pending)} à suivre</span>
        <button class="btn btn-ghost btn-sm" id="decision-csv" type="button">${icon('download')} CSV</button>
        ${ctx.canManage ? `<button class="btn btn-primary btn-sm" id="add-decision" type="button">${icon('plus')} Consigner une décision</button>` : ''}
      </div>
      ${decisions.length ? `<div class="table-wrap"><table class="data">
        <thead><tr><th>Décision</th><th>Contexte</th><th>Statut</th><th>Décideur</th><th>Date</th><th class="actions">Action</th></tr></thead>
        <tbody>${decisions.map((decision) => `<tr>
          <td style="min-width:220px"><span class="cell-title">${esc(decision.title)}</span><div class="cell-sub">${esc(decision.decision_text)}</div></td>
          <td class="small" style="max-width:260px">${esc(decision.context || '—')}${decision.related_task_title ? `<div class="cell-sub">Tâche : ${esc(decision.related_task_title)}</div>` : ''}</td>
          <td>${statusChip(decision.status)}</td>
          <td class="small">${esc(decision.decided_by_name || '—')}</td>
          <td class="small" style="white-space:nowrap">${esc(fmtDateTime(decision.decided_at))}</td>
          <td class="actions">${ctx.canManage ? `<button class="btn btn-ghost btn-sm btn-icon" data-edit-decision="${esc(decision.id)}" title="Mettre à jour la décision" aria-label="Mettre à jour ${esc(decision.title)}">${icon('edit')}</button>` : ''}</td>
        </tr>`).join('')}</tbody>
      </table></div>` : emptyState({
        title: 'Aucune décision consignée',
        text: 'Tracez les arbitrages du projet pour garder la mémoire des choix et de leurs justifications.',
        iconName: 'shield',
        actionLabel: ctx.canManage ? 'Consigner une décision' : '',
        actionId: 'empty-add-decision',
      })}
    </div>
  </section>`;
}

function bindDecisions(ctx, panel) {
  qs('#add-decision', panel)?.addEventListener('click', () => openDecisionModal(ctx));
  qs('#empty-add-decision', panel)?.addEventListener('click', () => openDecisionModal(ctx));
  qs('#decision-csv', panel)?.addEventListener('click', () => {
    downloadCsv(`decisions-${ctx.project.code || ctx.projectId}.csv`,
      ['Décision', 'Contexte', 'Texte', 'Justification', 'Plan d’action', 'Statut', 'Décideur', 'Date'],
      (ctx.decisions || []).map((decision) => [decision.title, decision.context || '', decision.decision_text, decision.rationale || '', decision.action_plan || '', label(decision.status), decision.decided_by_name || '', fmtDateTime(decision.decided_at)]));
  });
  panel.querySelectorAll('[data-edit-decision]').forEach((button) => {
    button.addEventListener('click', () => {
      const decision = (ctx.decisions || []).find((item) => item.id === button.dataset.editDecision);
      if (decision) openDecisionModal(ctx, decision);
    });
  });
}

async function openDecisionModal(ctx, decision = null) {
  const editing = Boolean(decision);
  const statuses = (ctx.enums?.decision_statuses || ['proposed', 'approved', 'rejected', 'implemented'])
    .map((value) => ({ value, label: ctx.enums?.decision_status_labels?.[value] || label(value) }));
  await openModal({
    title: editing ? 'Mettre à jour la décision' : 'Consigner une décision',
    sub: 'Une décision documentée précise le contexte, l’alternative retenue et ses conséquences.',
    size: 'modal-lg',
    body: `<div class="form-grid">
      ${field({ label: 'Intitulé de la décision', name: 'title', required: true, value: decision?.title || '', placeholder: 'Ex. Reprioriser le lot 2' })}
      ${field({ label: 'Statut', name: 'status', type: 'select', value: decision?.status || 'approved', options: statuses })}
      ${field({ label: 'Date de décision', name: 'decided_at', type: 'date', value: decision?.decided_at ? decision.decided_at.slice(0, 10) : todayIso() })}
      ${field({ label: 'Tâche concernée', name: 'related_task_id', type: 'select', value: decision?.related_task_id || '', options: taskOptions(ctx, decision?.related_task_id) })}
      <div class="full">${field({ label: 'Contexte', name: 'context', type: 'textarea', rows: 2, value: decision?.context || '', hint: 'Situation, contraintes et options examinées.' })}</div>
      <div class="full">${field({ label: 'Décision retenue', name: 'decision_text', type: 'textarea', rows: 2, value: decision?.decision_text || '', required: true })}</div>
      <div class="full">${field({ label: 'Justification', name: 'rationale', type: 'textarea', rows: 2, value: decision?.rationale || '', hint: 'Critères de choix et arbitrages.' })}</div>
      <div class="full">${field({ label: 'Plan d’action', name: 'action_plan', type: 'textarea', rows: 2, value: decision?.action_plan || '', hint: 'Qui fait quoi, pour quand, avec quels effets attendus.' })}</div>
    </div>`,
    submitLabel: editing ? 'Enregistrer la décision' : 'Créer la décision',
    async onSubmit(form, { setError }) {
      const data = readForm(form);
      if (!data.title) { setError('L’intitulé est obligatoire.'); return false; }
      if (!data.decision_text) { setError('Le texte de la décision est obligatoire.'); return false; }
      data.related_task_id = qs('[name="related_task_id"]', form).value || null;
      try {
        if (editing) await request(`/decisions/${decision.id}`, { method: 'PATCH', body: data });
        else await request(`/projects/${ctx.projectId}/decisions`, { method: 'POST', body: data });
      } catch (error) {
        setError(firstMessage(error));
        return false;
      }
      toast(editing ? 'Décision mise à jour.' : 'Décision enregistrée.');
      await ctx.reload();
      return true;
    },
  });
}

function firstMessage(error) {
  return Object.values(error?.details || {})[0] || error?.message || 'Une erreur est survenue.';
}
