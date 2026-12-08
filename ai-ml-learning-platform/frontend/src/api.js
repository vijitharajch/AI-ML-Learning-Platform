const BASE = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/+$/, '');

async function req(path, opts = {}) {
  const response = await fetch(BASE + path, {
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      ...(opts.headers || {}),
    },
    ...opts,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((d) => d.msg || JSON.stringify(d)).join(', ')
      : data.detail;
    throw new Error(detail || `API request failed (${response.status})`);
  }
  return data;
}

export const api = {
  health: () => req('/api/health'),
  topics: () => req('/api/topics'),
  register: (body) => req('/api/auth/register', { method: 'POST', body: JSON.stringify(body) }),
  login: (body) => req('/api/auth/login', { method: 'POST', body: JSON.stringify(body) }),
  me: () => req('/api/auth/me'),
  logout: () => req('/api/auth/logout', { method: 'POST' }),
  chat: (body) => req('/api/chat', { method: 'POST', body: JSON.stringify(body) }),
  code: (body) => req('/api/code', { method: 'POST', body: JSON.stringify(body) }),
  diagram: (body) => req('/api/diagram', { method: 'POST', body: JSON.stringify(body) }),
  audioScript: (body) => req('/api/audio-script', { method: 'POST', body: JSON.stringify(body) }),
  quiz: (body) => req('/api/quiz', { method: 'POST', body: JSON.stringify(body) }),
  evaluateQuiz: (body) => req('/api/quiz/evaluate', { method: 'POST', body: JSON.stringify(body) }),
  learningStyleAnalyze: (body) => req('/api/learning-style/analyze', { method: 'POST', body: JSON.stringify(body) }),
  roadmap: (body) => req('/api/roadmap', { method: 'POST', body: JSON.stringify(body) }),
  progress: () => req('/api/progress'),
  save: (body) => req('/api/progress', { method: 'POST', body: JSON.stringify(body) }),
  analysis: () => req('/api/analysis'),
  recommend: () => req('/api/recommendations'),
  feedback: (body) => req('/api/feedback', { method: 'POST', body: JSON.stringify(body) }),
  mlMetrics: () => req('/api/ml/metrics'),
  mlPredict: (body) => req('/api/ml/predict', { method: 'POST', body: JSON.stringify(body) }),
};
