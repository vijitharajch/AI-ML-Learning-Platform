const BASE = import.meta.env.VITE_API_URL || '';

let csrfTokenMemory = '';
let unauthorizedHandler = null;

export function setCsrfToken(token) {
  csrfTokenMemory = token || '';
}

export function setUnauthorizedHandler(fn) {
  unauthorizedHandler = fn;
}

function readCsrfCookie() {
  if (typeof document === 'undefined') return '';
  const match = document.cookie.match(/(?:^|;\s*)learnml_csrf=([^;]+)/);
  return match ? decodeURIComponent(match[1]) : '';
}

function formatErrorDetail(detail) {
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((item) => item?.msg || JSON.stringify(item)).join(' ');
  }
  return 'API request failed';
}

async function req(path, opts = {}, { skipAuthRedirect = false } = {}) {
  const method = (opts.method || 'GET').toUpperCase();
  const headers = {
    'Content-Type': 'application/json',
    ...(opts.headers || {})
  };

  if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    const csrf = csrfTokenMemory || readCsrfCookie();
    if (csrf) headers['X-CSRF-Token'] = csrf;
  }

  const r = await fetch(BASE + path, {
    ...opts,
    method,
    headers,
    credentials: 'include'
  });

  const d = await r.json().catch(() => ({}));

  if (r.status === 401 && !skipAuthRedirect && unauthorizedHandler) {
    setCsrfToken('');
    unauthorizedHandler(d.detail || 'Session expired. Please log in again.');
  }

  if (!r.ok) {
    const err = new Error(formatErrorDetail(d.detail));
    err.status = r.status;
    throw err;
  }
  return d;
}

export const api = {
  health: () => req('/api/health', {}, { skipAuthRedirect: true }),
  register: async (b) => {
    const d = await req('/api/auth/register', { method: 'POST', body: JSON.stringify(b) }, { skipAuthRedirect: true });
    setCsrfToken(d.csrf_token);
    return d;
  },
  login: async (b) => {
    const d = await req('/api/auth/login', { method: 'POST', body: JSON.stringify(b) }, { skipAuthRedirect: true });
    setCsrfToken(d.csrf_token);
    return d;
  },
  me: async () => {
    const d = await req('/api/auth/me', {}, { skipAuthRedirect: true });
    setCsrfToken(d.csrf_token);
    return d;
  },
  logout: async () => {
    try {
      return await req('/api/auth/logout', { method: 'POST' }, { skipAuthRedirect: true });
    } finally {
      setCsrfToken('');
    }
  },
  updateProfile: (b) => req('/api/auth/profile', { method: 'PATCH', body: JSON.stringify(b) }),
  forgotPassword: (b) =>
    req('/api/auth/forgot-password', { method: 'POST', body: JSON.stringify(b) }, { skipAuthRedirect: true }),
  chat: (b) => req('/api/chat', { method: 'POST', body: JSON.stringify(b) }),
  quiz: (b) => req('/api/quiz', { method: 'POST', body: JSON.stringify(b) }),
  progress: () => req('/api/progress'),
  save: (b) => req('/api/progress', { method: 'POST', body: JSON.stringify(b) }),
  recommend: () => req('/api/recommendations'),
  feedback: (b) => req('/api/feedback', { method: 'POST', body: JSON.stringify(b) })
};
