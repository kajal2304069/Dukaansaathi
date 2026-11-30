import React, { useMemo, useState } from 'react'
import { Plus, Search, Volume2 } from 'lucide-react'
import { api } from '../api'
import { useApp, useData } from '../context'
import { Empty, Segmented, Spinner, TxRow, txTitle } from '../components/ui'
import TxForm from '../components/TxForm'
import { cx, dayKey, dayLabel, inr, num, unitLabel, prodName } from '../utils'

const TYPES = ['all', 'sale', 'udhaar', 'repayment', 'expense', 'stock_in', 'stock_out']

function History() {
  const { lang, t } = useApp()
  const [type, setType] = useState('all')
  const [q, setQ] = useState('')
  const [form, setForm] = useState({ open: false, tx: undefined })
  const { data, loading, error } = useData(() => api.transactions({ limit: 300, type: type === 'all' ? undefined : type }), [type])

  const groups = useMemo(() => {
    const s = q.trim().toLowerCase()
    const rows = (data || []).filter((tx) => !s || `${tx.customer_name || ''} ${tx.product_name || ''} ${tx.product_name_hi || ''} ${tx.note || ''}`.toLowerCase().includes(s))
    const map = new Map()
    rows.forEach((tx) => {
      const k = dayKey(tx.created_at)
      if (!map.has(k)) map.set(k, { key: k, iso: tx.created_at, rows: [], sales: 0 })
      const g = map.get(k)
      g.rows.push(tx)
      if (tx.type === 'sale') g.sales += tx.amount || 0
    })
    return [...map.values()]
  }, [data, q])

  return (
    <div>
      <div className="flex gap-3 mb-3">
        <div className="relative flex-1">
          <Search className="w-5 h-5 absolute left-4 top-1/2 -translate-y-1/2 text-stone-400" />
          <input className="input !pl-12" placeholder={t('search_tx')} value={q} onChange={(e) => setQ(e.target.value)} />
        </div>
        <button className="hidden lg:inline-flex btn btn-primary" onClick={() => setForm({ open: true, tx: undefined })}><Plus className="w-5 h-5" /> {t('add_entry')}</button>
      </div>
      <div className="flex gap-2 overflow-x-auto scroll-thin pb-2 mb-2 -mx-1 px-1">
        {TYPES.map((k) => (
          <button key={k} onClick={() => setType(k)} className={cx('shrink-0 px-4 min-h-[44px] rounded-2xl font-semibold border-2', type === k ? 'bg-brand-600 border-brand-600 text-white' : 'bg-white border-stone-200 text-stone-700')}>
            {t('tx_' + k)}
          </button>
        ))}
      </div>

      {loading && !data ? (
        <div className="flex justify-center py-12 text-brand-600"><Spinner className="w-8 h-8" /></div>
      ) : error && !data ? (
        <Empty>{error.message}</Empty>
      ) : groups.length === 0 ? (
        <Empty>{t('no_tx')}</Empty>
      ) : (
        <div className="space-y-4">
          {groups.map((g) => (
            <section key={g.key} className="card overflow-visible">
              <div className="sticky top-0 z-10 flex items-center justify-between px-4 py-2.5 bg-stone-50/95 backdrop-blur rounded-t-3xl border-b border-stone-200">
                <div className="font-bold">{dayLabel(g.iso, lang)}</div>
                {g.sales > 0 && <div className="text-sm font-bold text-emerald-700">{t('day_sales', { v: inr(g.sales) })}</div>}
              </div>
              <div className="px-3 divide-y divide-stone-100">
                {g.rows.map((tx) => <TxRow key={tx.id} tx={tx} onClick={() => setForm({ open: true, tx })} />)}
              </div>
            </section>
          ))}
        </div>
      )}

      <button onClick={() => setForm({ open: true, tx: undefined })} aria-label={t('add_entry')} className="lg:hidden fixed bottom-24 right-4 z-30 w-16 h-16 rounded-full bg-brand-600 text-white shadow-lg flex items-center justify-center active:scale-95">
        <Plus className="w-8 h-8" />
      </button>
      <TxForm open={form.open} tx={form.tx} onClose={() => setForm((f) => ({ ...f, open: false }))} />
    </div>
  )
}

function Stat({ label, value, tone }) {
  const color = { green: 'text-emerald-700', rose: 'text-rose-700', amber: 'text-amber-700', brand: 'text-brand-700' }[tone] || 'text-stone-900'
  return (
    <div className="card p-4">
      <div className="text-sm font-semibold text-stone-500">{label}</div>
      <div className={cx('text-2xl sm:text-3xl font-extrabold mt-1', color)}>{inr(value)}</div>
    </div>
  )
}

function BarChart({ days }) {
  const { t } = useApp()
  const [sel, setSel] = useState(days.length - 1)
  const max = Math.max(...days.map((d) => d.sales), 1)
  const cur = days[Math.min(sel, days.length - 1)]
  return (
    <div className="card p-4" role="group" aria-label={t('by_day')}>
      <div className="flex items-baseline justify-between mb-3">
        <h3 className="font-bold text-lg">{t('by_day')}</h3>
        <div className="text-sm text-stone-500">{cur?.label}: <b className="text-emerald-700">{inr(cur?.sales)}</b></div>
      </div>
      <div className="flex items-end gap-2 h-44">
        {days.map((d, i) => {
          const on = i === sel
          return (
            <button key={d.date} onClick={() => setSel(i)} className="flex-1 h-full flex flex-col justify-end items-center min-w-0" aria-label={`${d.label} ${inr(d.sales)}`} aria-pressed={on}>
              <span className={cx('text-[11px] sm:text-xs font-bold mb-1 whitespace-nowrap', on ? 'text-emerald-700' : 'text-transparent')}>{inr(d.sales)}</span>
              <div className={cx('w-full rounded-t-xl transition-all', on ? 'bg-emerald-500' : 'bg-emerald-200')} style={{ height: `${Math.max((d.sales / max) * 85, d.sales > 0 ? 4 : 2)}%` }} />
            </button>
          )
        })}
      </div>
      <div className="flex gap-2 mt-2">
        {days.map((d, i) => <div key={d.date} className={cx('flex-1 text-center text-xs sm:text-sm', i === sel ? 'font-bold text-stone-900' : 'text-stone-500')}>{d.label}</div>)}
      </div>
    </div>
  )
}

function Summary() {
  const { lang, t, speak } = useApp()
  const [period, setPeriod] = useState('daily')
  const { data, loading, error } = useData(() => api.summary(period), [period])
  const tt = data?.totals

  const readOut = () => {
    if (!tt) return
    const r = (n) => Math.round(n)
    const who = period === 'daily'
    const s = {
      hi: `${who ? 'आज' : 'इस हफ़्ते'} की बिक्री ${r(tt.sales)} रुपये, खर्चा ${r(tt.expenses)} रुपये, और हाथ में ${r(tt.net)} रुपये बचे। कुल उधार बाकी ${r(data.pending_udhaar.total)} रुपये है।`,
      hn: `${who ? 'Aaj' : 'Is hafte'} ki bikri ${r(tt.sales)} rupaye, kharcha ${r(tt.expenses)} rupaye, aur haath mein ${r(tt.net)} rupaye bache. Kul udhaar baaki ${r(data.pending_udhaar.total)} rupaye hai.`,
      en: `${who ? "Today's" : "This week's"} sales are ${r(tt.sales)} rupees, expenses ${r(tt.expenses)} rupees, and ${r(tt.net)} rupees cash left. Total pending credit is ${r(data.pending_udhaar.total)} rupees.`,
    }[lang]
    speak(s)
  }

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <Segmented value={period} onChange={setPeriod} options={[{ id: 'daily', label: t('today') }, { id: 'weekly', label: t('week') }]} />
        <button className="btn btn-soft" onClick={readOut} disabled={!tt}><Volume2 className="w-5 h-5" /> {t('speak_summary')}</button>
      </div>
      {loading && !data ? (
        <div className="flex justify-center py-12 text-brand-600"><Spinner className="w-8 h-8" /></div>
      ) : error && !data ? (
        <Empty>{error.message}</Empty>
      ) : data ? (
        <div className="space-y-4">
          <div className="grid grid-cols-2 xl:grid-cols-3 gap-3">
            <Stat label={t('sum_sales')} value={tt.sales} tone="green" />
            <Stat label={t('sum_cash')} value={tt.cash_in} tone="green" />
            <Stat label={t('sum_credit')} value={tt.credit_given} tone="rose" />
            <Stat label={t('sum_repaid')} value={tt.repayments} tone="green" />
            <Stat label={t('sum_expense')} value={tt.expenses} tone="amber" />
            <Stat label={t('sum_net')} value={tt.net} tone="brand" />
          </div>
          {data.days?.length > 1 && <BarChart days={data.days} />}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="card p-4">
              <h3 className="font-bold text-lg mb-2">{t('top_udhaar')}</h3>
              {data.top_udhaar?.length ? data.top_udhaar.map((c) => (
                <div key={c.id} className="flex justify-between py-2.5 border-t border-stone-100 first:border-0">
                  <span className="font-semibold">{c.name}</span><span className="font-bold text-rose-600">{inr(c.balance)}</span>
                </div>
              )) : <Empty>{t('no_udhaar')}</Empty>}
            </div>
            <div className="card p-4">
              <h3 className="font-bold text-lg mb-2">{t('running_low')}</h3>
              {data.low_stock?.length ? data.low_stock.map((p) => (
                <div key={p.id} className="flex justify-between py-2.5 border-t border-stone-100 first:border-0">
                  <span className="font-semibold">{prodName(p, lang)}</span><span className="font-bold text-rose-600">{num(p.stock)} {unitLabel(p.unit, lang)}</span>
                </div>
              )) : <Empty>{t('all_good')}</Empty>}
            </div>
          </div>
        </div>
      ) : null}
    </div>
  )
}

export default function Page({ nav, params }) {
  const { t } = useApp()
  const [tab, setTab] = useState(params?.tab === 'summary' ? 'summary' : 'history')
  return (
    <div>
      <h1 className="text-2xl font-extrabold mb-4">{t('books_title')}</h1>
      <Segmented className="mb-4" value={tab} onChange={setTab} options={[{ id: 'history', label: t('tab_history') }, { id: 'summary', label: t('tab_summary') }]} />
      {tab === 'history' ? <History /> : <Summary />}
    </div>
  )
}
