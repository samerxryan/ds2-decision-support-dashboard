// Onglets Gantt et réseau PERT.
import { request } from './api.js';
import { icon } from './icons.js';
import {
  downloadCsv, emptyState, errorState, esc, fmtDate, fmtNum, fmtPct, infoTip,
  qs, statusChip, taskChip, todayIso,
} from './ui.js';

const DAY = 86400000;

function parseDate(value) {
  return value ? new Date(`${value}T00:00:00`) : null;
}

function dayIndex(date, origin) {
  return Math.round((date - origin) / DAY);
}

function iso(date) {
  const copy = new Date(date);
  copy.setHours(12, 0, 0, 0);
  const offset = copy.getTimezoneOffset();
  return new Date(copy.getTime() - offset * 60000).toISOString().slice(0, 10);
}

/* ================================================================ GANTT */
export function renderGanttTab(ctx, panel) {
  if (!ctx.gantt) {
    panel.innerHTML = `<div class="card">${errorState(ctx.errors.gantt || 'Planning indisponible.', 'retry-gantt')}</div>`;
    qs('#retry-gantt')?.addEventListener('click', () => retry(ctx, panel, renderGanttTab));
    return;
  }
  const gantt = ctx.gantt;
  const rows = gantt.rows || [];
  const dated = rows.filter((row) => row.start && row.end);
  if (!dated.length) {
    panel.innerHTML = `<div class="card">${emptyState({
      title: 'Planning non calculable',
      text: 'Renseignez les dates prévues ou les durées estimées des tâches pour afficher le Gantt.',
      iconName: 'calendar',
    })}</div>`;
    return;
  }

  const origin = parseDate(gantt.range_start);
  const end = parseDate(gantt.range_end);
  const totalDays = Math.max(1, dayIndex(end, origin) + 1);
  const dayWidth = totalDays > 160 ? 10 : totalDays > 90 ? 16 : 26;
  const width = totalDays * dayWidth;
  const rowHeight = 38;
  const today = todayIso();
  const todayIdx = dayIndex(parseDate(today), origin);

  // Regroupement par phase en conservant l'ordre fourni par l'API.
  const groups = [];
  rows.forEach((row) => {
    let group = groups.find((item) => item.id === row.phase_id);
    if (!group) {
      group = { id: row.phase_id, name: row.phase_name || 'Phase', rows: [] };
      groups.push(group);
    }
    group.rows.push(row);
  });

  let y = 0;
  const labelParts = [];
  const bandParts = [];
  const barParts = [];
  const positions = new Map();
  groups.forEach((group) => {
    labelParts.push(`<div class="gantt-phase-row"><span>${icon('layers')}</span>${esc(group.name)}</div>`);
    bandParts.push(`<div class="gantt-phase-band"></div>`);
    y += 30;
    group.rows.forEach((row) => {
      const startDate = parseDate(row.start);
      const endDate = parseDate(row.end);
      const startIdx = dayIndex(startDate, origin);
      const endIdx = dayIndex(endDate, origin);
      const barLeft = startIdx * dayWidth;
      const barWidth = Math.max(3, (endIdx - startIdx + 1) * dayWidth - 2);
      const isLate = row.status !== 'done' && row.planned_end && row.planned_end < today;
      positions.set(row.id, { y: y + 19, startIdx, endIdx, startDate, endDate });
      labelParts.push(`<div class="gantt-task-row" title="${esc(row.title)}">
        <span class="t">${esc(row.title)}</span>
        <span class="s">${esc(fmtDate(row.start, '—'))} → ${esc(fmtDate(row.end, '—'))}${row.critical ? ' · critique' : ''}</span>
      </div>`);
      barParts.push(`<div class="gantt-row">
        <button type="button" class="gantt-bar ${row.critical ? 'is-critical' : ''} ${isLate ? 'is-late' : ''} ${row.derived_dates ? 'is-derived' : ''}"
          style="left:${barLeft}px;width:${barWidth}px"
          data-task-id="${esc(row.id)}"
          title="${esc(row.title)} — ${esc(fmtDate(row.start))} → ${esc(fmtDate(row.end))} (${fmtNum(row.progress, 0)} %)"
          aria-label="Tâche ${esc(row.title)}, du ${esc(fmtDate(row.start))} au ${esc(fmtDate(row.end))}, avancement ${fmtNum(row.progress, 0)} pour cent">
          <span class="fill" style="width:${row.progress}%"></span>
          ${barWidth > 70 ? `<span class="label">${esc(row.title)}</span>` : ''}
        </button>
      </div>`);
      y += rowHeight;
    });
  });

  const weeks = [];
  for (let index = 0; index < totalDays; index += 1) {
    const date = new Date(origin.getTime() + index * DAY);
    weeks.push({ index, date, weekend: [0, 6].includes(date.getDay()) });
  }
  const months = [];
  weeks.forEach((week) => {
    const key = `${week.date.getFullYear()}-${week.date.getMonth()}`;
    let group = months.find((item) => item.key === key);
    if (!group) {
      group = { key, label: week.date.toLocaleDateString('fr-FR', { month: 'long', year: 'numeric' }), count: 0, index: week.index };
      months.push(group);
    }
    group.count += 1;
  });

  const dependencyPaths = [];
  (gantt.dependencies || []).forEach((dep) => {
    const from = positions.get(dep.predecessor_task_id);
    const to = positions.get(dep.successor_task_id);
    if (!from || !to) return;
    const x1 = (from.endIdx + 1) * dayWidth - 2;
    const y1 = from.y;
    const x2 = to.startIdx * dayWidth + 2;
    const y2 = to.y;
    const isCritical = (gantt.critical_task_ids || []).includes(dep.predecessor_task_id)
      && (gantt.critical_task_ids || []).includes(dep.successor_task_id);
    const path = x2 > x1 + 26
      ? `M ${x1} ${y1} H ${x1 + 12} V ${y2} H ${x2}`
      : `M ${x1} ${y1} C ${x1 + 46} ${y1}, ${x2 - 46} ${y2}, ${x2} ${y2}`;
    dependencyPaths.push(`<path d="${path}" fill="none" stroke="${isCritical ? 'var(--danger)' : '#9eb3c4'}" stroke-width="${isCritical ? 2 : 1.3}" marker-end="url(#gantt-arrow)" ${isCritical ? '' : 'stroke-dasharray="4 3"'}/>`);
  });

  panel.innerHTML = `
    <div class="card page-section">
      <div class="card-head">
        <div>
          <h2>Diagramme de Gantt</h2>
          <div class="card-sub">${esc(fmtDate(gantt.range_start))} → ${esc(fmtDate(gantt.range_end))} · ${rows.length} tâche(s) · ${(gantt.critical_task_ids || []).length} tâche(s) critique(s)</div>
        </div>
        <span class="spacer"></span>
        <button class="btn btn-secondary btn-sm" id="gantt-export">${icon('download')} Exporter en CSV</button>
      </div>
      <div class="gantt-legend">
        <span><span style="display:inline-block;width:18px;height:10px;border-radius:3px;background:#b9cfe0;border:1px solid #9db8cd;vertical-align:middle;margin-right:6px"></span>Tâche planifiée</span>
        <span><span style="display:inline-block;width:18px;height:10px;border-radius:3px;background:var(--accent);vertical-align:middle;margin-right:6px"></span>Avancement</span>
        <span><span style="display:inline-block;width:18px;height:10px;border-radius:3px;border:2px solid var(--danger);vertical-align:middle;margin-right:6px"></span>Retard / chemin critique</span>
        <span><span style="display:inline-block;width:18px;height:10px;border-radius:3px;background:repeating-linear-gradient(45deg,#b9cfe0 0 3px,#e6eef4 3px 6px);vertical-align:middle;margin-right:6px"></span>Dates calculées</span>
        <span><span style="display:inline-block;width:2px;height:14px;background:var(--warning);vertical-align:middle;margin-right:6px"></span>Aujourd’hui</span>
      </div>
      <div class="gantt-scroll">
        <div class="gantt-grid" style="width:${300 + width}px">
          <div class="gantt-labels">
            <div class="gantt-label-head">Tâche</div>
            ${labelParts.join('')}
          </div>
          <div class="gantt-timeline" style="width:${width}px">
            <div class="gantt-header">
              <div class="gantt-months">${months.map((month) => `<div class="gantt-month" style="width:${month.count * dayWidth}px">${esc(month.label)}</div>`).join('')}</div>
              <div class="gantt-days">${weeks.map((week) => `<div class="gantt-day ${week.weekend ? 'is-weekend' : ''} ${iso(week.date) === today ? 'is-today' : ''}" style="width:${dayWidth}px">${dayWidth >= 20 || week.date.getDay() === 1 ? week.date.getDate() : ''}</div>`).join('')}</div>
            </div>
            <div class="gantt-body" style="height:${y}px">
              ${bandParts.join('')}
              ${weeks.filter((week) => week.weekend).map((week) => `<div class="gantt-weekend" style="left:${week.index * dayWidth}px;width:${dayWidth}px"></div>`).join('')}
              ${todayIdx >= 0 && todayIdx < totalDays ? `<div class="gantt-today" style="left:${todayIdx * dayWidth + dayWidth / 2}px"></div>` : ''}
              ${barParts.join('')}
              <svg class="gantt-deps" width="${width}" height="${y}" viewBox="0 0 ${width} ${y}" aria-hidden="true">
                <defs><marker id="gantt-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="#8fa8bc"/></marker></defs>
                ${dependencyPaths.join('')}
              </svg>
            </div>
          </div>
        </div>
      </div>
      <div class="card-foot">
        ${esc((gantt.assumptions || []).join(' '))}
        ${(gantt.warnings || []).length ? `<div style="margin-top:6px;color:var(--warning)">${esc(gantt.warnings.join(' '))}</div>` : ''}
      </div>
    </div>

    <details class="card page-section">
      <summary class="card-head" style="cursor:pointer;list-style:none"><h2 style="font-size:15px">Lecture tabulaire du planning</h2><span class="spacer"></span>${icon('chevronDown')}</summary>
      <div class="table-wrap"><table class="data">
        <thead><tr><th>Tâche</th><th>Phase</th><th>Début</th><th>Fin</th><th>Fin prévue</th><th class="num">Avancement</th><th>Statut</th><th>Critique</th></tr></thead>
        <tbody>${rows.map((row) => `<tr>
          <td class="cell-title">${esc(row.title)}</td>
          <td class="small">${esc(row.phase_name || '—')}</td>
          <td class="small">${esc(fmtDate(row.start, '—'))}</td>
          <td class="small">${esc(fmtDate(row.end, '—'))}</td>
          <td class="small">${esc(fmtDate(row.planned_end, '—'))}</td>
          <td class="num">${fmtPct(row.progress, 0, '—')}</td>
          <td>${statusChip(row.status)}</td>
          <td>${row.critical ? '<span class="chip chip-critical"><span class="dot"></span>Oui</span>' : '<span class="muted small">Non</span>'}</td>
        </tr>`).join('')}</tbody>
      </table></div>
    </details>`;

  qs('#gantt-export')?.addEventListener('click', () => {
    downloadCsv(
      `gantt-${ctx.project.name.toLowerCase().replace(/[^a-z0-9]+/g, '-')}.csv`,
      ['Phase', 'Tâche', 'Début', 'Fin', 'Fin prévue', 'Avancement (%)', 'Statut', 'Critique', 'Dates calculées'],
      rows.map((row) => [row.phase_name || '', row.title, row.start || '', row.end || '', row.planned_end || '', row.progress, row.status, row.critical ? 'Oui' : 'Non', row.derived_dates ? 'Oui' : 'Non']),
    );
  });

  panel.querySelectorAll('.gantt-bar').forEach((bar) => {
    bar.addEventListener('click', () => {
      const task = (ctx.getTasks?.() || []).find((item) => item.id === bar.dataset.taskId);
      if (task) ctx.openTaskDetail(task);
    });
  });
}

/* ================================================================ PERT */
export function renderPertTab(ctx, panel) {
  if (!ctx.pert) {
    panel.innerHTML = `<div class="card">${errorState(ctx.errors.pert || 'Réseau PERT indisponible.', 'retry-pert')}</div>`;
    qs('#retry-pert')?.addEventListener('click', () => retry(ctx, panel, renderPertTab));
    return;
  }
  const pert = ctx.pert;
  const nodes = pert.nodes || [];
  if (!nodes.length) {
    panel.innerHTML = `<div class="card">${emptyState({ title: 'Aucune tâche', text: 'Ajoutez des tâches avec une durée estimée pour construire le réseau PERT.', iconName: 'network' })}</div>`;
    return;
  }
  if (!pert.computable) {
    panel.innerHTML = `
      <div class="card page-section">
        <div class="card-head"><div><h2>Réseau PERT</h2><div class="card-sub">Calcul incomplet : les données nécessaires ne sont pas toutes renseignées.</div></div></div>
        <div class="card-body">
          <div class="alert alert-warning">
            <div class="alert-icon">${icon('alert')}</div>
            <div class="alert-body">
              <div class="alert-title">Résultat non calculable</div>
              <div class="alert-message">${esc((pert.warnings || []).join(' '))}</div>
              <div class="alert-action">Renseignez la durée estimée des tâches suivantes, puis relancez le calcul :</div>
            </div>
          </div>
          ${(pert.missing_durations || []).length ? `<ul class="list-plain" style="margin-top:12px">${pert.missing_durations.map((task) => `<li class="small"><strong>${esc(task.title)}</strong></li>`).join('')}</ul>` : ''}
          <button class="btn btn-secondary btn-sm" style="margin-top:14px" id="pert-retry">${icon('refresh')} Recalculer</button>
        </div>
      </div>`;
    qs('#pert-retry')?.addEventListener('click', () => retry(ctx, panel, renderPertTab));
    return;
  }

  const schedulable = nodes.filter((node) => node.schedulable);
  const nodeById = new Map(schedulable.map((node) => [node.id, node]));
  const edges = (pert.edges || []).filter((edge) => nodeById.has(edge.predecessor_task_id) && nodeById.has(edge.successor_task_id));
  const incoming = new Map(schedulable.map((node) => [node.id, []]));
  edges.forEach((edge) => incoming.get(edge.successor_task_id)?.push(edge.predecessor_task_id));

  // Niveau = plus long chemin depuis le début, pour disposer le graphe de gauche à droite.
  const levels = new Map();
  const computing = new Set();
  const levelOf = (id) => {
    if (levels.has(id)) return levels.get(id);
    if (computing.has(id)) return 0;
    computing.add(id);
    const preds = incoming.get(id) || [];
    const level = preds.length ? Math.max(...preds.map((pred) => levelOf(pred) + 1)) : 0;
    computing.delete(id);
    levels.set(id, level);
    return level;
  };
  schedulable.forEach((node) => levelOf(node.id));
  const columns = [];
  schedulable.forEach((node) => {
    const level = levels.get(node.id) || 0;
    columns[level] = columns[level] || [];
    columns[level].push(node);
  });
  columns.forEach((column) => column?.sort((a, b) => (a.es - b.es) || a.title.localeCompare(b.title, 'fr')));

  const nodeWidth = 172;
  const nodeHeight = 86;
  const gapX = 78;
  const gapY = 24;
  const padding = 26;
  const columnWidths = columns.map((column) => nodeWidth + gapX);
  const positions = new Map();
  const maxRows = Math.max(...columns.map((column) => (column ? column.length : 0)));
  const height = padding * 2 + maxRows * (nodeHeight + gapY);
  let cursorX = padding;
  columns.forEach((column, level) => {
    if (!column) { cursorX += nodeWidth + gapX; return; }
    column.forEach((node, index) => {
      positions.set(node.id, { x: cursorX, y: padding + index * (nodeHeight + gapY) });
    });
    cursorX += nodeWidth + gapX;
  });
  const width = Math.max(880, cursorX + padding);

  const criticalIds = new Set(pert.critical_task_ids || []);
  const edgePaths = edges.map((edge) => {
    const from = positions.get(edge.predecessor_task_id);
    const to = positions.get(edge.successor_task_id);
    if (!from || !to) return '';
    const x1 = from.x + nodeWidth;
    const y1 = from.y + nodeHeight / 2;
    const x2 = to.x;
    const y2 = to.y + nodeHeight / 2;
    const middle = (x1 + x2) / 2;
    const path = `M ${x1} ${y1} C ${middle} ${y1}, ${middle} ${y2}, ${x2 - 2} ${y2}`;
    const critical = criticalIds.has(edge.predecessor_task_id) && criticalIds.has(edge.successor_task_id);
    const color = critical ? 'var(--danger)' : '#8fa8bc';
    return `<path class="pert-edge ${critical ? 'is-critical' : ''}" d="${path}" marker-end="url(#pert-arrow${critical ? '-critical' : ''})"/>`;
  }).join('');

  const nodeMarkup = schedulable.map((node) => {
    const position = positions.get(node.id);
    const critical = criticalIds.has(node.id) || node.critical;
    const shortTitle = node.title.length > 24 ? `${node.title.slice(0, 23)}…` : node.title;
    return `<g class="pert-node ${critical ? 'is-critical' : ''}" transform="translate(${position.x} ${position.y})" data-pert-task="${esc(node.id)}" tabindex="0" role="button" aria-label="Tâche ${esc(node.title)}, durée ${node.duration} jours, marge ${node.total_float} jours">
      <title>${esc(node.title)} — durée ${node.duration} j — ES ${node.es} / EF ${node.ef} — LS ${node.ls} / LF ${node.lf} — marge ${node.total_float} j</title>
      <rect class="box" x="0" y="0" width="${nodeWidth}" height="${nodeHeight}" rx="8"/>
      <text class="title" x="10" y="18">${esc(shortTitle)}</text>
      <text class="meta" x="10" y="34">Durée : ${node.duration} j · ${critical ? 'critique' : `marge ${node.total_float} j`}</text>
      <line x1="10" y1="42" x2="${nodeWidth - 10}" y2="42" stroke="#e2e9ef"/>
      <text class="meta" x="10" y="56">Début tôt : ${node.es} · Fin tôt : ${node.ef}</text>
      <text class="meta" x="10" y="70">Début tard : ${node.ls} · Fin tard : ${node.lf}</text>
    </g>`;
  }).join('');

  const criticalPathTitles = (pert.critical_path || []).map((id) => nodeById.get(id)?.title).filter(Boolean);
  const totalFloat = schedulable.reduce((sum, node) => sum + Math.max(0, node.total_float), 0);

  panel.innerHTML = `
    <div class="card page-section">
      <div class="card-head">
        <div>
          <h2>Réseau PERT et chemin critique</h2>
          <div class="card-sub">Durée totale : ${pert.project_duration_days} jours · ${pert.critical_task_ids.length} tâche(s) critique(s) · ${edges.length} dépendance(s)</div>
        </div>
        <span class="spacer"></span>
        <button class="btn btn-secondary btn-sm" id="pert-export">${icon('download')} Exporter les marges</button>
      </div>
      <div class="pert-legend">
        <span><span class="legend-box"></span>Tâche avec marge</span>
        <span><span class="legend-box critical"></span>Tâche critique (marge nulle)</span>
        <span><span class="legend-swatch"></span>Dépendance</span>
        <span><span class="legend-swatch critical"></span>Lien critique</span>
      </div>
      <div class="pert-scroll">
        <svg class="pert-svg" width="${width}" height="${Math.max(height, 220)}" viewBox="0 0 ${width} ${Math.max(height, 220)}" role="img" aria-label="Réseau PERT du projet, chemin critique en rouge">
          <defs>
            <marker id="pert-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill="#8fa8bc"/></marker>
            <marker id="pert-arrow-critical" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M 0 0 L 10 5 L 0 10 z" fill="#c2413a"/></marker>
          </defs>
          ${edgePaths}
          ${nodeMarkup}
        </svg>
      </div>
      <div class="card-foot">
        Chemins calculés en jours calendaires à partir de ${esc(fmtDate(pert.anchor_date, 'une date non renseignée'))} (${esc(pert.anchor_source === 'project_start_date' ? 'date de début du projet' : pert.anchor_source === 'earliest_planned_start' ? 'première date prévue' : 'aucune date d’ancrage')}).
        Marge totale cumulée : ${fmtNum(totalFloat)} jours.
      </div>
    </div>

    <div class="dashboard-grid page-section">
      <div class="col-7">
        <div class="card">
          <div class="card-head"><div><h2>Chemin critique</h2><div class="card-sub">Toute tâche critique en retard décale la fin du projet.</div></div></div>
          <div class="card-body">
            ${criticalPathTitles.length ? `<div class="row wrap" style="gap:6px;align-items:center">${criticalPathTitles.map((title, index) => `<span class="chip chip-critical">${index + 1}. ${esc(title)}</span>${index < criticalPathTitles.length - 1 ? icon('arrowRight') : ''}`).join('')}</div>` : '<p class="muted small" style="margin:0">Aucun chemin critique calculable.</p>'}
            <div class="divider"></div>
            <div class="row between small"><span class="muted">Durée calculée du projet</span><strong>${pert.project_duration_days} jours</strong></div>
            <div class="row between small" style="margin-top:6px"><span class="muted">Fin au plus tôt</span><strong>${esc(fmtDate(pert.project_end_date, '—'))}</strong></div>
          </div>
        </div>
      </div>
      <div class="col-5">
        <div class="card">
          <div class="card-head"><h2>Méthode de calcul</h2></div>
          <div class="card-body">
            <ul class="list-plain small" style="padding:0">
              <li><strong>ES / EF :</strong> dates au plus tôt (forward pass).</li>
              <li><strong>LS / LF :</strong> dates au plus tard (backward pass).</li>
              <li><strong>Marge totale :</strong> LS − ES. Une marge nulle indique une tâche critique.</li>
              <li><strong>Dépendances :</strong> FS, SS, FF, SF avec décalage en jours.</li>
              <li><strong>Limite :</strong> jours calendaires, hors jours ouvrés et hors ressources.</li>
            </ul>
          </div>
        </div>
      </div>
    </div>

    <div class="card page-section">
      <div class="card-head"><h2>Marges par tâche</h2></div>
      <div class="table-wrap"><table class="data">
        <thead><tr><th>Tâche</th><th class="num">Durée</th><th class="num">ES</th><th class="num">EF</th><th class="num">LS</th><th class="num">LF</th><th class="num">Marge</th><th>Critique</th></tr></thead>
        <tbody>${schedulable.map((node) => `<tr>
          <td class="cell-title">${esc(node.title)}</td>
          <td class="num">${node.duration} j</td>
          <td class="num">${node.es}</td>
          <td class="num">${node.ef}</td>
          <td class="num">${node.ls}</td>
          <td class="num">${node.lf}</td>
          <td class="num" style="${node.total_float <= 0 ? 'color:var(--danger);font-weight:600' : ''}">${node.total_float}</td>
          <td>${node.critical ? '<span class="chip chip-critical"><span class="dot"></span>Oui</span>' : '<span class="muted small">Non</span>'}</td>
        </tr>`).join('')}</tbody>
      </table></div>
    </div>`;

  qs('#pert-export')?.addEventListener('click', () => {
    downloadCsv(
      `pert-${ctx.project.name.toLowerCase().replace(/[^a-z0-9]+/g, '-')}.csv`,
      ['Tâche', 'Durée (j)', 'ES', 'EF', 'LS', 'LF', 'Marge totale', 'Critique'],
      schedulable.map((node) => [node.title, node.duration, node.es, node.ef, node.ls, node.lf, node.total_float, node.critical ? 'Oui' : 'Non']),
    );
  });

  panel.querySelectorAll('[data-pert-task]').forEach((node) => {
    const open = () => {
      const task = (ctx.getTasks?.() || []).find((item) => item.id === node.dataset.pertTask);
      if (task) ctx.openTaskDetail(task);
    };
    node.addEventListener('click', open);
    node.addEventListener('keydown', (event) => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); open(); } });
  });
}

async function retry(ctx, panel, renderFn) {
  try {
    const endpoint = renderFn === renderGanttTab ? 'schedule/gantt' : 'schedule/pert';
    const data = await request(`/projects/${ctx.projectId}/${endpoint}`);
    if (renderFn === renderGanttTab) ctx.gantt = data;
    else ctx.pert = data;
    delete ctx.errors[endpoint.endsWith('gantt') ? 'gantt' : 'pert'];
    renderFn(ctx, panel);
  } catch (error) {
    ctx.errors[renderFn === renderGanttTab ? 'gantt' : 'pert'] = error.message;
    renderFn(ctx, panel);
  }
}
