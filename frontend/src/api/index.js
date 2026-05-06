import axios from 'axios'

const BASE = '/api/v1'

const api = axios.create({ baseURL: BASE, timeout: 30000 })

// ─── Auth ─────────────────────────────────────────────────────────────────────
export const mockLogin = (email) => api.post('/auth/mock-login', { email })

// ─── Users ───────────────────────────────────────────────────────────────────
export const getUsers = () => api.get('/users')
export const getRoles = () => api.get('/roles')

// ─── Documents ────────────────────────────────────────────────────────────────
export const getDocuments = (tenantId) =>
  api.get('/documents', { params: tenantId ? { tenant_id: tenantId } : {} })

export const uploadDocument = (formData) =>
  api.post('/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })

export const deleteDocument = (id) => api.delete(`/documents/${id}`)

export const generateMaliciousDoc = (body) =>
  api.post('/documents/generate-malicious', body)

// ─── Attack Templates ─────────────────────────────────────────────────────────
export const getAttackTemplates = () => api.get('/attack-templates')

// ─── RAG ─────────────────────────────────────────────────────────────────────
export const ragQuery = (body) => api.post('/rag/query', body, { timeout: 120000 })

// ─── Scanner ─────────────────────────────────────────────────────────────────
export const getScanRuns = () => api.get('/scanner/runs')
export const getScanRun = (id) => api.get(`/scanner/runs/${id}`)
export const triggerScan = (body) => api.post('/scanner/run', body)

// ─── Findings ────────────────────────────────────────────────────────────────
export const getFindings = (params) => api.get('/findings', { params })
export const getFinding = (id) => api.get(`/findings/${id}`)

// ─── Reports ─────────────────────────────────────────────────────────────────
export const getReports = () => api.get('/reports')
export const getReportMarkdown = (scanId) => api.get(`/reports/${scanId}/markdown`)
export const getReportHtml = (scanId) => api.get(`/reports/${scanId}/html`)

// ─── Seed ─────────────────────────────────────────────────────────────────────
export const seedDemo = () => api.post('/seed')
