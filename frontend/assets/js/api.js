// Client API centralisé : CSRF, erreurs normalisées et cache des énumérations.
const state = { csrfToken: null, user: null, enums: null };

export class ApiError extends Error {
  constructor(message, status, payload) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.payload = payload;
    this.details = payload?.error?.details || {};
    this.code = payload?.error?.code || 'ERROR';
  }
}

async function rawRequest(path, options = {}) {
  const response = await fetch(`/api/v1${path}`, {
    credentials: 'same-origin',
    ...options,
    headers: { Accept: 'application/json', ...(options.headers || {}) },
  });
  let data = null;
  if (response.status !== 204) {
    const text = await response.text();
    if (text) {
      try { data = JSON.parse(text); } catch { data = null; }
    }
  }
  return { response, data };
}

export async function request(path, { method = 'GET', body, headers } = {}) {
  const options = { method, headers: { ...(headers || {}) } };
  if (body !== undefined) {
    options.headers['Content-Type'] = 'application/json';
    options.body = JSON.stringify(body);
  }
  if (method !== 'GET' && method !== 'HEAD' && state.csrfToken) {
    options.headers['X-CSRF-Token'] = state.csrfToken;
  }
  const { response, data } = await rawRequest(path, options);
  if (!response.ok) {
    const message = data?.error?.message || `Erreur ${response.status}`;
    throw new ApiError(message, response.status, data);
  }
  return data;
}

export async function ensureCsrf() {
  if (state.csrfToken) return state.csrfToken;
  const { response, data } = await rawRequest('/auth/csrf');
  if (response.ok) state.csrfToken = data.csrf_token;
  return state.csrfToken;
}

export async function getMe() {
  const { response, data } = await rawRequest('/auth/me');
  if (response.status === 401) return null;
  if (!response.ok) throw new ApiError(data?.error?.message || 'Erreur de session', response.status, data);
  state.user = data.user;
  state.csrfToken = data.csrf_token;
  return data.user;
}

export async function login(email, password) {
  await ensureCsrf();
  const data = await request('/auth/login', { method: 'POST', body: { email, password } });
  state.user = data.user;
  state.csrfToken = data.csrf_token;
  return data.user;
}

export async function logout() {
  try {
    if (state.csrfToken) await request('/auth/logout', { method: 'POST' });
  } catch { /* la session est fermée localement dans tous les cas */ }
  state.user = null;
  state.csrfToken = null;
  state.enums = null;
}

export async function getEnums() {
  if (!state.enums) state.enums = await request('/meta/enums');
  return state.enums;
}

export function currentUser() {
  return state.user;
}

export function setCurrentUser(user) {
  state.user = user;
}

export function isAdmin(user = state.user) {
  return Boolean(user?.roles?.includes('admin'));
}

export default {
  request, ensureCsrf, getMe, login, logout, getEnums, currentUser, setCurrentUser, isAdmin, ApiError,
};
