/**
 * SchemeSarthi — API Client
 * Communicates with the FastAPI backend for profiling, matching, and assistance.
 */

// In dev, Vite proxies /api -> http://localhost:8000.
// In prod (or when serving via a different host), set VITE_API_BASE in .env.
const API_BASE = (import.meta.env.VITE_API_BASE ?? '/api').replace(/\/$/, '')

async function fetchJSON(url, options = {}) {
  const res = await fetch(url, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
  })
  if (!res.ok) {
    const errorText = await res.text().catch(() => 'Unknown error')
    throw new Error(`API ${res.status}: ${errorText}`)
  }
  return res.json()
}

export const api = {
  /** Health check */
  healthCheck: () => fetchJSON(`${API_BASE}/health`),

  /** Get profiling question by step */
  getQuestion: (step, language = 'en') =>
    fetchJSON(`${API_BASE}/profile/question/${step}?language=${language}`),

  /** Validate a profiling answer */
  validateAnswer: (step, answer) =>
    fetchJSON(`${API_BASE}/profile/validate`, {
      method: 'POST',
      body: JSON.stringify({ step, answer }),
    }),

  /** Get total profiling steps */
  getTotalSteps: () => fetchJSON(`${API_BASE}/profile/total-steps`),

  /** Match eligible schemes for a user profile */
  matchSchemes: (profile) =>
    fetchJSON(`${API_BASE}/schemes/match`, {
      method: 'POST',
      body: JSON.stringify(profile),
    }),

  /** Get detailed info about a specific scheme */
  getSchemeDetails: (schemeId, profile) =>
    fetchJSON(`${API_BASE}/schemes/${schemeId}/details`, {
      method: 'POST',
      body: JSON.stringify(profile),
    }),

  /** Get document checklist for a scheme */
  getChecklist: (schemeId, profile) =>
    fetchJSON(`${API_BASE}/schemes/${schemeId}/checklist`, {
      method: 'POST',
      body: JSON.stringify(profile),
    }),

  /** Get form-filling assistance for a scheme */
  getFormAssist: (schemeId, profile) =>
    fetchJSON(`${API_BASE}/schemes/${schemeId}/form-assist`, {
      method: 'POST',
      body: JSON.stringify(profile),
    }),

  /** Conversational chat */
  chat: (message, profile = null, language = 'en', context = {}, history = []) =>
    fetchJSON(`${API_BASE}/chat`, {
      method: 'POST',
      body: JSON.stringify({ message, profile, language, context, history }),
    }),

  /** Ask the Agent about any scheme/subsidy */
  askAgent: (question, profile = null, language = 'en', history = []) =>
    fetchJSON(`${API_BASE}/ask`, {
      method: 'POST',
      body: JSON.stringify({ question, profile, language, history }),
    }),

  /** Search schemes by query */
  searchSchemes: (query, limit = 10) =>
    fetchJSON(
      `${API_BASE}/schemes/search?query=${encodeURIComponent(query)}&limit=${limit}`
    ),

  /** Get all schemes */
  getAllSchemes: () => fetchJSON(`${API_BASE}/schemes/all`),
}
