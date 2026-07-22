/**
 * Sales Club Intelligence — API Service Layer
 * Handles all HTTP communication with the FastAPI backend.
 */

import axios from 'axios'

const API_BASE = import.meta.env.VITE_API_URL || '/api'

const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
})

// Attach JWT token to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('sc_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Handle 401 → redirect to login
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('sc_token')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// ── Auth ────────────────────────────────────────────────────
export const authAPI = {
  login: (email, password) => api.post('/auth/login', { email, password }),
  me: () => api.get('/auth/me'),
}

// ── Clients ─────────────────────────────────────────────────
export const clientsAPI = {
  list: (activeOnly = false) => api.get('/clients/', { params: { active_only: activeOnly } }),
  get: (id) => api.get(`/clients/${id}`),
  create: (data) => api.post('/clients/', data),
  update: (id, data) => api.put(`/clients/${id}`, data),
  delete: (id) => api.delete(`/clients/${id}`),

  // Recipients
  addRecipient: (clientId, data) => api.post(`/clients/${clientId}/recipients`, data),
  removeRecipient: (clientId, recipientId) => api.delete(`/clients/${clientId}/recipients/${recipientId}`),

  // Competitors
  addCompetitor: (clientId, data) => api.post(`/clients/${clientId}/competitors`, data),
  removeCompetitor: (clientId, competitorId) => api.delete(`/clients/${clientId}/competitors/${competitorId}`),
}

// ── Reports ─────────────────────────────────────────────────
export const reportsAPI = {
  list: (clientId = null, limit = 50) => api.get('/reports/', { params: { client_id: clientId, limit } }),
  get: (id) => api.get(`/reports/${id}`),
  generate: (clientId, sendImmediately = false) =>
    api.post('/reports/generate', { client_id: clientId, send_immediately: sendImmediately }),
  generateSizing: (clientId, sendImmediately = false) =>
    api.post('/reports/generate-sizing', { client_id: clientId, send_immediately: sendImmediately }),
  generateTrends: (clientId, sendImmediately = false) =>
    api.post('/reports/generate-trends', { client_id: clientId, send_immediately: sendImmediately }),
  send: (reportId) => api.post(`/reports/${reportId}/send`),
  downloadUrl: (reportId) => {
    const token = localStorage.getItem('sc_token')
    return `${API_BASE}/reports/${reportId}/pdf?token=${encodeURIComponent(token)}`
  },
}

// ── Users ──────────────────────────────────────────────────
export const usersAPI = {
  list: () => api.get('/users/'),
  create: (data) => api.post('/users/', data),
  update: (id, data) => api.put(`/users/${id}`, data),
  delete: (id) => api.delete(`/users/${id}`),
}

// ── Dashboard ───────────────────────────────────────────────
export const dashboardAPI = {
  stats: () => api.get('/dashboard/stats'),
}

export default api
