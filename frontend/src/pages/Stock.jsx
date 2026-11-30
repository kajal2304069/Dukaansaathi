import React, { useMemo, useState } from 'react'
import { AlertTriangle, Minus, Pencil, Plus, Search, SlidersHorizontal, Trash2 } from 'lucide-react'
import { api } from '../api'
import { useApp, useData } from '../context'
import { Empty, Field, Modal, Spinner } from '../components/ui'
import { UNITS, cx, inr, num, prodName, unitLabel } from '../utils'

const blank = { name: '', name_hi: '', unit: 'kg', price: '', low_stock_threshold: '5', stock: '' }

export default function Page({ nav, params }) {
  const { lang, t, refresh, showToast } = useApp()
  const { data: items, loading, error } = useData(() => api.products())
  const [q, setQ] = useState('')
  const [filter, setFilter] = useState(params?.filter === 'low' ? 'low' : 'all')
  const [adjust, setAdjust] = useState(null)
  const [delta, setDelta] = useState('')
  const [form, setForm] = useState(null) // {id?, ...fields}
  const [confirmDel, setConfirmDel] = useState(false)

  const lowCount = (items || []).filter((p) => p.is_low).length
  const list = useMemo(() => {
    const s = q.trim().toLowerCase()
    return (items || []).filter((p) => (filter === 'all' || p.is_low) && (!s || `${p.name} ${p.name_hi || ''} ${p.aliases || ''}`.toLowerCase().includes(s)))
  }, [items, q, filter])

  const call = async (fn, msg) => {
    try {
      await fn()
      refresh()
      showToast(msg || t('saved_ok'))
      return true
    } catch (e) {
      showToast(e.message, 'err')
      return false
    }
  }

  const quick = (p, d) => call(() => api.adjustProduct(p.id, { delta: d, note: 'Quick adjust' }))

  const doAdjust = async () => {
    const d = parseFloat(delta)
    if (!d) return showToast(t('err_amount'), 'err')
    if (await call(() => api.adjustProduct(adjust.id, { delta: d, note: 'Manual adjust' }))) {
      setAdjust(null)
      setDelta('')
    }
  }

  const openEdit = (p) => {
    setConfirmDel(false)
    setForm({ id: p.id, name: p.name, name_hi: p.name_hi || '', unit: p.unit, price: p.price ?? '', low_stock_threshold: p.low_stock_threshold ?? '', stock: p.stock })
  }

  const saveForm = async () => {
    if (!form.name.trim()) return showToast(t('err_text'), 'err')
    const body = {
      name: form.name.trim(),
      name_hi: form.name_hi.trim() || null,
      unit: form.unit,
      price: parseFloat(form.price) || 0,
      low_stock_threshold: parseFloat(form.low_stock_threshold) || 0,
      stock: parseFloat(form.stock) || 0,
    }
    const ok = form.id
      ? await call(() => api.patchProduct(form.id, body))
      : await call(() => api.addProduct({ ...body, aliases: body.name.toLowerCase() }))
    if (ok) setForm(null)
  }

  const del = async () => {
    if (await call(() => api.deleteProduct(form.id), t('deleted'))) setForm(null)
  }

  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }))

  return (
    <div>
      <div className="flex items-center justify-between gap-3 mb-4">
        <h1 className="text-2xl font-extrabold">{t('stock_title')}</h1>
        <button className="btn btn-primary" onClick={() => { setConfirmDel(false); setForm({ ...blank }) }}><Plus className="w-5 h-5" /> {t('add_item')}</button>
      </div>

      {lowCount > 0 && (
        <button onClick={() => setFilter('low')} className="w-full flex items-center gap-3 rounded-3xl bg-rose-50 border border-rose-200 text-rose-800 p-4 mb-4 text-left font-bold">
          <AlertTriangle className="w-7 h-7 shrink-0" /> {t('low_banner', { n: lowCount })}
        </button>
      )}

      <div className="flex flex-col sm:flex-row gap-3 mb-4">
        <div className="relative flex-1">
          <Search className="w-5 h-5 absolute left-4 top-1/2 -translate-y-1/2 text-stone-400" />
          <input className="input !pl-12" placeholder={t('search_item')} value={q} onChange={(e) => setQ(e.target.value)} />
        </div>
        <div className="flex gap-2">
          {[['all', t('tx_all')], ['low', t('low_only')]].map(([id, label]) => (
            <button key={id} onClick={() => setFilter(id)} className={cx('px-5 min-h-[48px] rounded-2xl font-semibold border-2', filter === id ? 'bg-brand-600 border-brand-600 text-white' : 'bg-white border-stone-200 text-stone-700')}>{label}</button>
          ))}
        </div>
      </div>

      {loading && !items ? (
        <div className="flex justify-center py-12 text-brand-600"><Spinner className="w-8 h-8" /></div>
      ) : error && !items ? (
        <Empty>{error.message}</Empty>
      ) : list.length === 0 ? (
        <Empty>{t('no_items')}</Empty>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {list.map((p) => {
            const max = Math.max((p.low_stock_threshold || 1) * 3, p.stock, 1)
            const pct = Math.max(0, Math.min(100, (p.stock / max) * 100))
            return (
              <div key={p.id} className={cx('card p-4', p.is_low && '!border-rose-300')}>
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="font-bold text-lg truncate">{prodName(p, lang)}</div>
                    <div className="text-sm text-stone-500">{p.price ? `${inr(p.price)} / ${unitLabel(p.unit, lang)}` : '—'}</div>
                  </div>
                  <div className="flex items-center gap-1 shrink-0">
                    {p.is_low && <span className="px-2.5 py-1 rounded-full bg-rose-100 text-rose-700 text-sm font-bold">{t('low_badge')}</span>}
                    <button className="w-11 h-11 rounded-full hover:bg-stone-100 flex items-center justify-center" onClick={() => openEdit(p)} aria-label={t('edit')}><Pencil className="w-5 h-5 text-stone-500" /></button>
                  </div>
                </div>
                <div className="mt-3 text-3xl font-extrabold">
                  <span className={p.is_low ? 'text-rose-600' : 'text-stone-900'}>{num(p.stock)}</span>{' '}
                  <span className="text-lg font-semibold text-stone-500">{unitLabel(p.unit, lang)}</span>
                </div>
                <div className="h-3 rounded-full bg-stone-100 mt-2 overflow-hidden" role="progressbar" aria-valuenow={Math.round(pct)} aria-valuemin={0} aria-valuemax={100}>
                  <div className={cx('h-full rounded-full', p.is_low ? 'bg-rose-500' : 'bg-emerald-500')} style={{ width: `${pct}%` }} />
                </div>
                <div className="flex gap-2 mt-4">
                  <button className="btn btn-ghost !px-0 w-14" onClick={() => quick(p, -1)} aria-label="-1"><Minus className="w-6 h-6" /></button>
                  <button className="btn btn-ghost !px-0 w-14" onClick={() => quick(p, 1)} aria-label="+1"><Plus className="w-6 h-6" /></button>
                  <button className="btn btn-soft flex-1" onClick={() => { setAdjust(p); setDelta('') }}><SlidersHorizontal className="w-5 h-5" /> {t('adjust_stock')}</button>
                </div>
              </div>
            )
          })}
        </div>
      )}

      <Modal open={!!adjust} onClose={() => setAdjust(null)} title={t('adjust_stock')}>
        {adjust && (
          <>
            <div className="mb-3 font-semibold">{prodName(adjust, lang)} · {t('stock_now')}: {num(adjust.stock)} {unitLabel(adjust.unit, lang)}</div>
            <Field label={t('change_by')}>
              <input className="input text-2xl font-bold" type="number" inputMode="decimal" step="any" autoFocus value={delta} onChange={(e) => setDelta(e.target.value)} placeholder="+10 / -2" />
            </Field>
            <button className="btn btn-primary w-full text-lg" onClick={doAdjust}>{t('save')}</button>
          </>
        )}
      </Modal>

      <Modal open={!!form} onClose={() => setForm(null)} title={form?.id ? t('edit') : t('add_item')}>
        {form && (
          <>
            <Field label={t('f_name')}><input className="input" autoFocus value={form.name} onChange={set('name')} /></Field>
            <Field label={t('f_name_hi')}><input className="input" value={form.name_hi} onChange={set('name_hi')} /></Field>
            <div className="grid grid-cols-2 gap-3">
              <Field label={t('f_unit')}>
                <select className="input" value={form.unit} onChange={set('unit')}>
                  {UNITS.map((u) => <option key={u} value={u}>{unitLabel(u, lang)}</option>)}
                </select>
              </Field>
              <Field label={t('f_price') + ' (₹)'}><input className="input" type="number" inputMode="decimal" step="any" value={form.price} onChange={set('price')} /></Field>
              <Field label={t('f_threshold')}><input className="input" type="number" inputMode="decimal" step="any" value={form.low_stock_threshold} onChange={set('low_stock_threshold')} /></Field>
              <Field label={t('f_opening')}><input className="input" type="number" inputMode="decimal" step="any" value={form.stock} onChange={set('stock')} /></Field>
            </div>
            <button className="btn btn-primary w-full text-lg" onClick={saveForm}>{t('save')}</button>
            {form.id && (
              <div className="mt-4">
                {!confirmDel ? (
                  <button className="btn btn-ghost w-full !text-rose-600 !border-rose-200" onClick={() => setConfirmDel(true)}><Trash2 className="w-5 h-5" /> {t('delete')}</button>
                ) : (
                  <div className="rounded-2xl bg-rose-50 p-3">
                    <div className="text-rose-800 font-semibold mb-3">{t('delete')}?</div>
                    <div className="flex gap-3">
                      <button className="btn btn-ghost flex-1" onClick={() => setConfirmDel(false)}>{t('no_short')}</button>
                      <button className="btn btn-red flex-[2]" onClick={del}>{t('yes_delete')}</button>
                    </div>
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </Modal>
    </div>
  )
}
