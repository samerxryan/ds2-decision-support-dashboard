// Graphiques SVG légers (aucune dépendance externe).
import { esc, fmtNum, fmtPct } from './ui.js';

export function donut({ value, size = 118, stroke = 10, color = 'var(--accent)', label = '' }) {
  const safe = value === null || value === undefined ? 0 : Math.max(0, Math.min(100, Number(value)));
  const radius = (size - stroke) / 2;
  const circumference = 2 * Math.PI * radius;
  const filled = (safe / 100) * circumference;
  const strokeColor = value === null || value === undefined ? '#d6dee6' : color;
  return `<div style="position:relative;width:${size}px;height:${size}px;flex:none" role="img" aria-label="${esc(label || 'Indicateur')} : ${value === null || value === undefined ? 'non renseigné' : `${fmtNum(safe, 0)} pour cent`}">
    <svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}">
      <circle cx="${size / 2}" cy="${size / 2}" r="${radius}" fill="none" stroke="#e9eef3" stroke-width="${stroke}"/>
      <circle cx="${size / 2}" cy="${size / 2}" r="${radius}" fill="none" stroke="${strokeColor}" stroke-width="${stroke}"
        stroke-linecap="round" stroke-dasharray="${filled} ${circumference - filled}"
        transform="rotate(-90 ${size / 2} ${size / 2})"/>
    </svg>
    <div style="position:absolute;inset:0;display:grid;place-items:center;text-align:center">
      <div>
        <div style="font-size:${size > 100 ? 22 : 17}px;font-weight:650;color:var(--primary-900);font-variant-numeric:tabular-nums">${value === null || value === undefined ? '—' : `${fmtNum(safe, 0)}<small style="font-size:11px">%</small>`}</div>
        ${label ? `<div style="font-size:10.5px;color:var(--muted);margin-top:-2px">${esc(label)}</div>` : ''}
      </div>
    </div>
  </div>`;
}

export function stackedBar(counts, { height = 10 } = {}) {
  const total = Object.values(counts).reduce((sum, value) => sum + Number(value || 0), 0);
  const segments = [
    { key: 'done', color: 'var(--success)', label: 'Terminées' },
    { key: 'in_progress', color: 'var(--accent)', label: 'En cours' },
    { key: 'blocked', color: 'var(--danger)', label: 'Bloquées' },
    { key: 'todo', color: '#c3cfda', label: 'À faire' },
  ];
  if (!total) return `<div class="muted small">Aucune tâche</div>`;
  return `<div>
    <div style="display:flex;height:${height}px;border-radius:999px;overflow:hidden;background:#eef2f6" role="img" aria-label="${segments.map((s) => `${s.label} : ${counts[s.key] || 0}`).join(', ')}">
      ${segments.filter((segment) => counts[segment.key]).map((segment) => `<span style="width:${(counts[segment.key] / total) * 100}%;background:${segment.color}" title="${segment.label} : ${counts[segment.key]}"></span>`).join('')}
    </div>
    <div style="display:flex;gap:12px;flex-wrap:wrap;margin-top:7px;font-size:11px;color:var(--muted)">
      ${segments.map((segment) => `<span style="display:inline-flex;align-items:center;gap:5px"><span style="width:7px;height:7px;border-radius:50%;background:${segment.color}"></span>${segment.label} ${counts[segment.key] || 0}</span>`).join('')}
    </div>
  </div>`;
}

export function budgetBars(budget, planned, actual, currency = 'TND') {
  const max = Math.max(budget || 0, planned || 0, actual || 0, 1);
  const rows = [
    { label: 'Budget', value: budget, color: 'var(--primary-700)' },
    { label: 'Coût prévu', value: planned, color: 'var(--info)' },
    { label: 'Coût réel', value: actual, color: actual !== null && planned !== null && actual > planned ? 'var(--danger)' : 'var(--accent)' },
  ];
  return `<div class="stack" style="gap:14px">
    ${rows.map((row) => `<div>
      <div class="row between" style="font-size:12.5px;margin-bottom:5px">
        <span class="muted">${row.label}</span>
        <strong style="font-variant-numeric:tabular-nums">${row.value === null || row.value === undefined ? 'Non renseigné' : `${fmtNum(row.value, 0)} ${esc(currency)}`}</strong>
      </div>
      <div class="progress" style="height:9px"><span style="width:${row.value ? Math.max(2, (row.value / max) * 100) : 0}%;background:${row.color}"></span></div>
    </div>`).join('')}
  </div>`;
}

export function miniBars(values, labels, { color = 'var(--primary-700)' } = {}) {
  const max = Math.max(...values, 1);
  return `<div style="display:flex;align-items:flex-end;gap:8px;height:84px">
    ${values.map((value, index) => `<div style="flex:1;display:flex;flex-direction:column;align-items:center;gap:5px">
      <div style="width:100%;max-width:34px;height:${Math.max(3, (value / max) * 62)}px;background:${color};border-radius:4px 4px 0 0;opacity:${0.45 + (index / Math.max(values.length - 1, 1)) * 0.55}" title="${esc(labels[index])} : ${value}"></div>
      <span style="font-size:10px;color:var(--muted);white-space:nowrap">${esc(labels[index])}</span>
    </div>`).join('')}
  </div>`;
}

export function formulaNote(text) {
  return `<div class="card-foot" style="border-radius:0;background:transparent;padding:10px 18px">${esc(text)}</div>`;
}

export function qualitySplit(passed, failed, pending) {
  const total = passed + failed + pending;
  return `<div style="display:flex;gap:8px;align-items:center" role="img" aria-label="Réussis ${passed}, échoués ${failed}, en attente ${pending}">
    <div style="display:flex;height:10px;border-radius:999px;overflow:hidden;background:#eef2f6;flex:1">
      ${total ? `<span style="width:${(passed / total) * 100}%;background:var(--success)"></span>
      <span style="width:${(failed / total) * 100}%;background:var(--danger)"></span>
      <span style="width:${(pending / total) * 100}%;background:#c3cfda"></span>` : ''}
    </div>
    <span class="small muted">${fmtPct(total ? (passed / (passed + failed)) * 100 || 0 : null, 0, '—')}</span>
  </div>`;
}
