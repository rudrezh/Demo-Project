import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor
api.interceptors.request.use(
  (config) => config,
  (error) => Promise.reject(error)
)

// Response interceptor with meaningful errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.code === 'ECONNABORTED') {
      error.userMessage = 'Request timed out. Backend may be overloaded.'
    } else if (!error.response) {
      error.userMessage = 'Cannot reach backend. Is the server running?'
    } else {
      const status = error.response.status
      if (status === 503) {
        error.userMessage = 'Service unavailable. Monitoring service not initialized.'
      } else if (status === 404) {
        error.userMessage = 'Resource not found.'
      } else if (status >= 500) {
        error.userMessage = `Server error (${status}). Check backend logs.`
      } else {
        error.userMessage = error.response.data?.detail || `Request failed (${status})`
      }
    }
    return Promise.reject(error)
  }
)

// ─────────────────────────────────────────
// API Methods
// ─────────────────────────────────────────

export const healthApi = {
  check: () => api.get('/health'),
}

export const monitoringApi = {
  start: () => api.post('/api/v1/start-monitoring'),
  stop: () => api.post('/api/v1/stop-monitoring'),
  getState: () => api.get('/api/v1/monitoring-state'),
}

export const podsApi = {
  getAll: () => api.get('/api/v1/pods'),
  getDetail: (namespace, podName) =>
    api.get(`/api/v1/pod/${namespace}/${podName}`),
  getSummary: () => api.get('/api/v1/pods/summary'),
}

export default api
