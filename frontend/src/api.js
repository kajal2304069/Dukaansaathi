const BASE = import.meta.env.VITE_API_URL || ''   // empty = same server
const TOKEN_KEY = 'ds_token'
export const getToken = () => {
  try { return localStorage.getItem(TOKEN_KEY) } catch { return null }
}
export const setToken = (t) => {
  try { localStorage.setItem(TOKEN_KEY, t) } catch {}
}
export const clearToken = () => {
  try { localStorage.removeItem(TOKEN_KEY) } catch {}
}

async function req(method, url, body) {
  const headers = {}
  if (body && !(body instanceof FormData)) headers['Content-Type'] = 'application/json'
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  const res = await fetch(BASE + url, {
    method,
    headers,
    body: body ? (body instanceof FormData ? body : JSON.stringify(body)) : undefined,
  })
  if (!res.ok) {
    let msg = res.statusText
    try {
      const j = await res.json()
      msg = j.detail || msg
    } catch {}
    const err = new Error(typeof msg === 'string' ? msg : JSON.stringify(msg))
    err.status = res.status
    // token expired / shop removed -> back to the login page (but not for a wrong password on the login form itself)
    if (res.status === 401 && !url.startsWith('/api/auth/login') && !url.startsWith('/api/auth/signup')) {
      clearToken()
      window.dispatchEvent(new Event('ds:logout'))
    }
    throw err
  }
  return res.json()
}

const qs = (o) => {
  const p = new URLSearchParams()
  Object.entries(o || {}).forEach(([k, v]) => v !== undefined && v !== null && v !== '' && p.set(k, v))
  const s = p.toString()
  return s ? `?${s}` : ''
}

export const api = {
  login: (b) => req('POST', '/api/auth/login', b),
  signup: (b) => req('POST', '/api/auth/signup', b),
  me: () => req('GET', '/api/auth/me'),
  health: () => req('GET', '/api/health'),
  dashboard: () => req('GET', '/api/dashboard'),
  summary: (period) => req('GET', `/api/summary${qs({ period })}`),
  customers: () => req('GET', '/api/customers'),
  customer: (id) => req('GET', `/api/customers/${id}`),
  addCustomer: (b) => req('POST', '/api/customers', b),
  products: () => req('GET', '/api/products'),
  addProduct: (b) => req('POST', '/api/products', b),
  patchProduct: (id, b) => req('PATCH', `/api/products/${id}`, b),
  adjustProduct: (id, b) => req('POST', `/api/products/${id}/adjust`, b),
  deleteProduct: (id) => req('DELETE', `/api/products/${id}`),
  transactions: (o) => req('GET', `/api/transactions${qs(o)}`),
  addTx: (b) => req('POST', '/api/transactions', b),
  patchTx: (id, b) => req('PATCH', `/api/transactions/${id}`, b),
  deleteTx: (id) => req('DELETE', `/api/transactions/${id}`),
  reminders: () => req('GET', '/api/reminders'),
  addReminder: (b) => req('POST', '/api/reminders', b),
  patchReminder: (id, b) => req('PATCH', `/api/reminders/${id}`, b),
  deleteReminder: (id) => req('DELETE', `/api/reminders/${id}`),
  interpret: (b) => req('POST', '/api/interpret', b),
  preview: (b) => req('POST', '/api/preview', b),
  execute: (b) => req('POST', '/api/execute', b),
  stt: (blob, lang) => {
    const fd = new FormData()
    const ext = blob.type.includes('mp4') ? 'mp4' : 'webm'
    fd.append('audio', blob, `speech.${ext}`)
    fd.append('lang', lang)
    return req('POST', '/api/stt', fd)
  },
}
