// Utilitaires d'interface : formatage, composants, modales, notifications.
import { icon } from './icons.js';

export const esc = (value) => String(value ?? '')
  .replaceAll('&', '&amp;')
  .replaceAll('<', '&lt;')
  .replaceAll('>', '&gt;')
  .replaceAll('"', '&quot;')
  .replaceAll("'", '&#39;');

export const qs = (selector, root = document) => root.querySelector(selector);
export const qsa = (selector, root = document) => Array.from(root.querySelectorAll(selector));

const dateFormatter = new Intl.DateTimeFormat('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric' });
const dateTimeFormatter = new Intl.DateTimeFormat('fr-FR', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' });
const longDateFormatter = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' });

export function fmtDate(value, fallback = 'Non renseigné') {
  if (!value) return fallback;
  const date = value instanceof Date ? value : new Date(`${value}T00:00:00`);
  return Number.isNaN(date.getTime()) ? fallback : dateFormatter.format(date);
}

export function fmtLongDate(value) {
  if (!value) return 'Non renseigné';
  const date = value instanceof Date ? value : new Date(`${value}T00:00:00`);
  return Number.isNaN(date.getTime()) ? 'Non renseigné' : longDateFormatter.format(date);
}

export function fmtDateTime(value) {
  if (!value) return '—';
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? '—' : dateTimeFormatter.format(date);
}

export function fmtNum(value, digits = 0) {
  if (value === null || value === undefined || value === '') return '—';
  const number = Number(value);
  if (!Number.isFinite(number)) return '—';
  return new Intl.NumberFormat('fr-FR', { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(number);
}

export function fmtMoney(value, currency = 'TND', digits = 0) {
  if (value === null || value === undefined) return 'Non renseigné';
  const number = Number(value);
  if (!Number.isFinite(number)) return 'Non renseigné';
  return new Intl.NumberFormat('fr-FR', {
    style: 'currency', currency, minimumFractionDigits: digits, maximumFractionDigits: digits,
  }).format(number);
}

export function fmtPct(value, digits = 1, empty = 'Non renseigné') {
  if (value === null || value === undefined) return empty;
  return `${fmtNum(value, digits)} %`;
}

export function initials(name) {
  return String(name || '?')
    .trim().split(/\s+/).slice(0, 2).map((part) => part[0]?.toUpperCase() || '').join('');
}

const LABELS = {
  planned: 'Planifié', in_progress: 'En cours', on_hold: 'En pause', completed: 'Terminé', archived: 'Archivé',
  todo: 'À faire', blocked: 'Bloquée', done: 'Terminée',
  low: 'Basse', medium: 'Moyenne', high: 'Haute', critical: 'Critique',
  passed: 'Réussi', failed: 'Échoué', pending: 'En attente',
  open: 'Ouvert', mitigated: 'Atténué', closed: 'Clôturé',
  proposed: 'Proposée', approved: 'Approuvée', rejected: 'Refusée', implemented: 'Mise en œuvre',
  manager: 'Responsable', contributor: 'Contributeur', viewer: 'Observateur',
  admin: 'Administrateur', project_manager: 'Chef de projet', team_member: "Membre d'équipe",
  sequential: 'Séquentielle', agile: 'Agile', hybrid: 'Hybride',
  FS: 'Fin → Début', SS: 'Début → Début', FF: 'Fin → Fin', SF: 'Début → Fin',
};

export function label(value) {
  return LABELS[value] || value || '—';
}

export function statusChip(value, { kind = 'status', text } = {}) {
  const safe = String(value || '').replace(/[^a-z_]/g, '');
  return `<span class="chip chip-${esc(safe || 'neutral')}"><span class="dot"></span>${esc(text || label(value))}</span>`;
}

export function taskChip(task) {
  if (task.status !== 'done' && task.planned_end) {
    const end = new Date(`${task.planned_end}T23:59:59`);
    if (end < new Date()) return `<span class="chip chip-late"><span class="dot"></span>En retard</span>`;
  }
  return statusChip(task.status);
}

export function progressBar(value, { tone } = {}) {
  const safe = value === null || value === undefined ? 0 : Math.max(0, Math.min(100, Number(value)));
  const cls = tone ? `is-${tone}` : (safe >= 100 ? 'is-success' : '');
  return `<div class="progress ${cls}" role="progressbar" aria-valuenow="${Math.round(safe)}" aria-valuemin="0" aria-valuemax="100"><span style="width:${safe}%"></span></div>`;
}

export function progressRow(value, { tone } = {}) {
  return `<div class="progress-row">${progressBar(value, { tone })}<span class="pct">${fmtPct(value, 0, '—')}</span></div>`;
}

export function infoTip(text, aria = 'Formule et source de l’indicateur') {
  return `<span class="info-tooltip"><button type="button" aria-label="${esc(aria)}">i</button><span class="tip">${esc(text)}</span></span>`;
}

export function avatar(name, cls = 'avatar-sm') {
  return `<span class="${cls}" aria-hidden="true">${esc(initials(name))}</span>`;
}

export function avatarStack(names) {
  const clean = (names || []).filter(Boolean);
  if (!clean.length) return '<span class="muted small">Non affecté</span>';
  return `<span class="avatar-stack" title="${esc(clean.join(', '))}">${clean.slice(0, 4).map((name) => avatar(name)).join('')}${clean.length > 4 ? `<span class="avatar-sm">+${clean.length - 4}</span>` : ''}</span>`;
}

export function toast(message, type = 'success') {
  let stack = qs('.toast-stack');
  if (!stack) {
    stack = document.createElement('div');
    stack.className = 'toast-stack';
    stack.setAttribute('role', 'status');
    stack.setAttribute('aria-live', 'polite');
    document.body.appendChild(stack);
  }
  const node = document.createElement('div');
  node.className = `toast toast-${type}`;
  node.innerHTML = `${icon(type === 'danger' ? 'xCircle' : type === 'warning' ? 'alert' : 'checkCircle')}<span>${esc(message)}</span>`;
  stack.appendChild(node);
  window.setTimeout(() => {
    node.style.opacity = '0';
    node.style.transform = 'translateY(6px)';
    node.style.transition = 'opacity .2s ease, transform .2s ease';
    window.setTimeout(() => node.remove(), 220);
  }, 4200);
}

/* ------------------------------------------------------------- Modales */
export function openModal({
  title, sub = '', body, submitLabel = 'Enregistrer', cancelLabel = 'Annuler',
  size = '', onSubmit, hideSubmit = false, footerExtra = '', submitVariant = 'primary', onMount = null,
}) {
  return new Promise((resolve) => {
    const previousFocus = document.activeElement;
    const backdrop = document.createElement('div');
    backdrop.className = 'modal-backdrop';
    backdrop.innerHTML = `
      <div class="modal ${esc(size)}" role="dialog" aria-modal="true" aria-labelledby="modal-title">
        <form novalidate>
          <div class="modal-head">
            <div style="flex:1;min-width:0">
              <h2 id="modal-title">${esc(title)}</h2>
              ${sub ? `<div class="modal-sub">${esc(sub)}</div>` : ''}
            </div>
            <button type="button" class="icon-btn dark" data-close aria-label="Fermer la fenêtre">${icon('x')}</button>
          </div>
          <div class="modal-body">
            <div class="login-error" data-error-summary hidden style="margin-bottom:16px"></div>
            ${body}
          </div>
          <div class="modal-foot">
            ${footerExtra}
            <button type="button" class="btn btn-secondary" data-cancel>${esc(cancelLabel)}</button>
            ${hideSubmit ? '' : `<button type="submit" class="btn btn-${submitVariant}">${esc(submitLabel)}</button>`}
          </div>
        </form>
      </div>`;

    const close = (result) => {
      document.removeEventListener('keydown', onKeydown);
      backdrop.remove();
      if (previousFocus && typeof previousFocus.focus === 'function') previousFocus.focus();
      resolve(result);
    };
    const onKeydown = (event) => {
      if (event.key === 'Escape') { event.preventDefault(); close(false); return; }
      if (event.key !== 'Tab') return;
      const focusables = qsa('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])', backdrop)
        .filter((el) => !el.disabled && el.offsetParent !== null);
      if (!focusables.length) return;
      const first = focusables[0];
      const last = focusables[focusables.length - 1];
      if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
      else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
    };

    qsa('[data-close], [data-cancel]', backdrop).forEach((button) => {
      button.addEventListener('click', () => close(false));
    });
    backdrop.addEventListener('mousedown', (event) => { if (event.target === backdrop) close(false); });
    document.addEventListener('keydown', onKeydown);

    const form = qs('form', backdrop);
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (!onSubmit) { close(true); return; }
      const submitButton = qs('button[type="submit"]', form);
      const summary = qs('[data-error-summary]', form);
      summary.hidden = true;
      clearFieldErrors(form);
      if (submitButton) { submitButton.disabled = true; submitButton.classList.add('is-loading'); }
      try {
        const result = await onSubmit(form, {
          setError(message) {
            summary.hidden = false;
            summary.textContent = message;
          },
        });
        if (result === false) return;
        close(true);
      } catch (error) {
        applyApiError(form, error);
      } finally {
        if (submitButton) { submitButton.disabled = false; submitButton.classList.remove('is-loading'); }
      }
    });

    document.body.appendChild(backdrop);
    if (onMount) onMount(form, backdrop);
    const firstField = qs('input:not([type="hidden"]), select, textarea', backdrop);
    (firstField || qs('button[type="submit"]', backdrop) || backdrop).focus();
  });
}

export function confirmDialog({ title, message, confirmLabel = 'Confirmer', danger = false, sub = '' }) {
  return new Promise((resolve) => {
    const previousFocus = document.activeElement;
    const backdrop = document.createElement('div');
    backdrop.className = 'modal-backdrop';
    backdrop.innerHTML = `
      <div class="modal modal-sm" role="alertdialog" aria-modal="true" aria-labelledby="confirm-title" aria-describedby="confirm-desc">
        <div class="modal-head">
          <div style="flex:1"><h2 id="confirm-title">${esc(title)}</h2>${sub ? `<div class="modal-sub">${esc(sub)}</div>` : ''}</div>
          <button class="icon-btn dark" data-close aria-label="Fermer">${icon('x')}</button>
        </div>
        <div class="modal-body"><p id="confirm-desc" style="margin:0;color:var(--muted-strong)">${esc(message)}</p></div>
        <div class="modal-foot">
          <button class="btn btn-secondary" data-close>Annuler</button>
          <button class="btn ${danger ? 'btn-danger' : 'btn-primary'}" data-confirm>${esc(confirmLabel)}</button>
        </div>
      </div>`;
    const finish = (value) => { backdrop.remove(); previousFocus?.focus?.(); resolve(value); };
    qsa('[data-close]', backdrop).forEach((el) => el.addEventListener('click', () => finish(false)));
    qs('[data-confirm]', backdrop).addEventListener('click', () => finish(true));
    backdrop.addEventListener('mousedown', (event) => { if (event.target === backdrop) finish(false); });
    document.addEventListener('keydown', function onKey(event) {
      if (event.key === 'Escape') { document.removeEventListener('keydown', onKey); finish(false); }
    });
    document.body.appendChild(backdrop);
    qs('[data-confirm]', backdrop).focus();
  });
}

/* ------------------------------------------------------------- États */
export function emptyState({ title, text = '', actionLabel = '', actionId = 'empty-action', iconName = 'folder' }) {
  return `<div class="state">
    <div class="state-icon">${icon(iconName)}</div>
    <h3>${esc(title)}</h3>
    ${text ? `<p>${esc(text)}</p>` : ''}
    ${actionLabel ? `<button class="btn btn-secondary btn-sm" id="${esc(actionId)}">${esc(actionLabel)}</button>` : ''}
  </div>`;
}

export function errorState(message, retryId = 'retry-button') {
  return `<div class="state" role="alert">
    <div class="state-icon" style="background:var(--danger-soft);color:var(--danger)">${icon('alert')}</div>
    <h3>Impossible de charger les données</h3>
    <p>${esc(message)}</p>
    <button class="btn btn-secondary btn-sm" id="${esc(retryId)}">${icon('refresh')} Réessayer</button>
  </div>`;
}

export function loadingState(lines = 3) {
  return `<div class="state" aria-busy="true" aria-label="Chargement en cours">
    ${Array.from({ length: lines }, () => '<div class="skeleton skeleton-line" style="width:72%"></div>').join('')}
  </div>`;
}

export function skeletonTable(rows = 4) {
  return `<div style="padding:18px">${Array.from({ length: rows }, () => '<div class="skeleton skeleton-line"></div>').join('')}</div>`;
}

/* ------------------------------------------------------------- Formulaires */
export function clearFieldErrors(form) {
  qsa('[data-field-error]', form).forEach((node) => node.remove());
  qsa('[aria-invalid="true"]', form).forEach((node) => node.removeAttribute('aria-invalid'));
}

export function applyApiError(form, error) {
  const summary = qs('[data-error-summary]', form);
  const details = error?.details || {};
  const entries = Object.entries(details);
  if (entries.length) {
    entries.forEach(([field, message]) => {
      const input = form.querySelector(`[name="${CSS.escape(field)}"]`);
      if (!input) return;
      input.setAttribute('aria-invalid', 'true');
      const wrapper = input.closest('.field');
      if (wrapper) {
        const note = document.createElement('span');
        note.className = 'field-error';
        note.dataset.fieldError = 'true';
        note.textContent = message;
        wrapper.appendChild(note);
      }
    });
    if (summary) {
      summary.hidden = false;
      summary.innerHTML = `${icon('alert')}<span><strong>Corrigez les champs suivants :</strong> ${esc(entries.map(([, message]) => message).join(' '))}</span>`;
      summary.style.display = 'flex';
    }
    const firstInvalid = qs('[aria-invalid="true"]', form);
    firstInvalid?.focus();
    return;
  }
  if (summary) {
    summary.hidden = false;
    summary.style.display = 'flex';
    summary.innerHTML = `${icon('alert')}<span>${esc(error?.message || 'Une erreur est survenue.')}</span>`;
  } else {
    toast(error?.message || 'Une erreur est survenue.', 'danger');
  }
}

export function readForm(form) {
  const data = {};
  new FormData(form).forEach((value, key) => {
    if (value === '') return;
    if (key in data) {
      data[key] = Array.isArray(data[key]) ? [...data[key], value] : [data[key], value];
    } else {
      data[key] = value;
    }
  });
  qsa('input[type="checkbox"]', form).forEach((input) => {
    if (!input.name) return;
    data[input.name] = input.checked;
  });
  return data;
}

export function field({ label: text, name, type = 'text', value = '', required = false, hint = '', options = null, rows = 3, placeholder = '', step = null, attrs = '' }) {
  const id = `f-${name}`;
  const req = required ? ' <span class="req" aria-hidden="true">*</span>' : '';
  const common = `id="${id}" name="${esc(name)}" ${required ? 'required' : ''} ${attrs}`;
  let control;
  if (type === 'textarea') {
    control = `<textarea class="textarea" ${common} rows="${rows}" placeholder="${esc(placeholder)}">${esc(value ?? '')}</textarea>`;
  } else if (type === 'select') {
    control = `<select class="select" ${common}>${(options || []).map((option) => {
      const optionValue = typeof option === 'object' ? option.value : option;
      const optionLabel = typeof option === 'object' ? option.label : label(option);
      return `<option value="${esc(optionValue)}" ${String(optionValue) === String(value ?? '') ? 'selected' : ''}>${esc(optionLabel)}</option>`;
    }).join('')}</select>`;
  } else {
    control = `<input class="input" type="${esc(type)}" ${common} value="${esc(value ?? '')}" placeholder="${esc(placeholder)}" ${step ? `step="${esc(step)}"` : ''}>`;
  }
  return `<div class="field">
    <label for="${id}">${esc(text)}${req}</label>
    ${control}
    ${hint ? `<span class="hint">${esc(hint)}</span>` : ''}
  </div>`;
}

export function downloadCsv(filename, headers, rows) {
  const escapeCell = (value) => `"${String(value ?? '').replaceAll('"', '""')}"`;
  const lines = [headers.map(escapeCell).join(';'), ...rows.map((row) => row.map(escapeCell).join(';'))];
  const blob = new Blob([`\uFEFF${lines.join('\r\n')}`], { type: 'text/csv;charset=utf-8' });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(link.href);
}

export function debounce(fn, delay = 250) {
  let timer = null;
  return (...args) => {
    window.clearTimeout(timer);
    timer = window.setTimeout(() => fn(...args), delay);
  };
}

export function daysBetween(start, end) {
  if (!start || !end) return 0;
  return Math.round((new Date(`${end}T00:00:00`) - new Date(`${start}T00:00:00`)) / 86400000);
}

export function todayIso() {
  const now = new Date();
  const offset = now.getTimezoneOffset();
  return new Date(now.getTime() - offset * 60000).toISOString().slice(0, 10);
}

export function roleLabel(roles) {
  if (!roles?.length) return '—';
  if (roles.includes('admin')) return 'Administrateur';
  if (roles.includes('project_manager')) return 'Chef de projet';
  if (roles.includes('team_member')) return "Membre d'équipe";
  return 'Lecteur / MOA';
}
