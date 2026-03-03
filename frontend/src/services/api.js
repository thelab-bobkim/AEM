import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  headers: { 'Content-Type': 'application/json' },
})

// 요청 인터셉터 - JWT 토큰 자동 첨부
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('aem_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

// 응답 인터셉터 - 401 시 로그인으로 리다이렉트
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('aem_token')
      localStorage.removeItem('aem_employee')
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

// ── 인증 ──────────────────────────────────────────
export const authAPI = {
  login: (employeeId, password) =>
    api.post('/auth/login', new URLSearchParams({ username: employeeId, password }), {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    }),
  initAdmin: (data) => api.post('/auth/init-admin', data),
  register: (data) => api.post('/auth/register', data),
}

// ── 카드 ──────────────────────────────────────────
export const cardAPI = {
  list: () => api.get('/cards/'),
  create: (data) => api.post('/cards/', data),
  update: (id, data) => api.put(`/cards/${id}`, data),
  delete: (id) => api.delete(`/cards/${id}`),
}

// ── 거래내역 ────────────────────────────────────────
export const transactionAPI = {
  list: (params) => api.get('/transactions/', { params }),
  get: (id) => api.get(`/transactions/${id}`),
  create: (data) => api.post('/transactions/', data),
  update: (id, data) => api.put(`/transactions/${id}`, data),
  uploadReceipt: (id, file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post(`/transactions/${id}/upload-receipt`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  submitSingle: (id) => api.post(`/transactions/submit/single/${id}`),
  submitBatch: (data) => api.post('/transactions/submit/batch', data),
}

// ── OCR ───────────────────────────────────────────
export const ocrAPI = {
  analyze: (file) => {
    const form = new FormData()
    form.append('file', file)
    return api.post('/ocr/analyze', form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
}

// ── 관리자 ──────────────────────────────────────────
export const adminAPI = {
  summary: () => api.get('/admin/summary'),
  pendingEmployees: () => api.get('/admin/pending-employees'),
  sendReminder: (employeeIds) =>
    api.post('/admin/send-reminder', null, { params: { employee_ids: employeeIds } }),
}

export default api
