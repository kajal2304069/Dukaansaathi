export const inr = (n) => {
  const v = Number(n || 0)
  return '₹' + v.toLocaleString('en-IN', { maximumFractionDigits: 2 })
}

export const num = (n) => {
  const v = Math.round(Number(n || 0) * 1000) / 1000
  return v.toLocaleString('en-IN', { maximumFractionDigits: 3 })
}

const UNIT_HI = { kg: 'किलो', g: 'ग्राम', litre: 'लीटर', ml: 'मिली', packet: 'पैकेट', piece: 'पीस', dozen: 'दर्जन', bag: 'बोरी', box: 'डिब्बा', bottle: 'बोतल' }
export const unitLabel = (u, lang) => (lang === 'hi' ? UNIT_HI[u] || u : u) || ''
export const UNITS = ['kg', 'g', 'litre', 'ml', 'packet', 'piece', 'dozen', 'bag', 'box', 'bottle']

export const itemName = (o, lang, key = 'product_name') => (lang === 'hi' && o[key + '_hi'] ? o[key + '_hi'] : o[key] || o.name)
export const prodName = (p, lang) => (lang === 'hi' && p.name_hi ? p.name_hi : p.name)

const dtOpts = { day: '2-digit', month: 'short', hour: 'numeric', minute: '2-digit', hour12: true }
export const fmtDateTime = (iso) => (iso ? new Date(iso).toLocaleString('en-IN', dtOpts) : '')
export const fmtTime = (iso) => (iso ? new Date(iso).toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit', hour12: true }) : '')

export function dayKey(iso) {
  return new Date(iso).toLocaleDateString('en-CA') // yyyy-mm-dd in local tz
}
export function dayLabel(iso, lang) {
  const d = new Date(iso)
  const today = new Date()
  const diff = Math.round((new Date(today.toDateString()) - new Date(d.toDateString())) / 86400000)
  if (diff === 0) return lang === 'hi' ? 'आज' : lang === 'en' ? 'Today' : 'Aaj'
  if (diff === 1) return lang === 'hi' ? 'कल' : lang === 'en' ? 'Yesterday' : 'Kal'
  return d.toLocaleDateString('en-IN', { weekday: 'short', day: 'numeric', month: 'short' })
}

// value for <input type="datetime-local"> in local time
export function toLocalInput(d) {
  const p = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}T${p(d.getHours())}:${p(d.getMinutes())}`
}

export const cx = (...a) => a.filter(Boolean).join(' ')
