import React, { useEffect, useState } from 'react'
import { AlertTriangle, ArrowRight, Check, Pencil, X } from 'lucide-react'
import { api } from '../api'
import { useApp } from '../context'
import { cx, inr, num, toLocalInput, unitLabel } from '../utils'
import { Field } from './ui'

const TITLE_STYLE = {
  udhaar: 'bg-rose-50 border-rose-200 text-rose-800',
  repayment: 'bg-emerald-50 border-emerald-200 text-emerald-800',
  sale: 'bg-emerald-50 border-emerald-200 text-emerald-800',
  expense: 'bg-amber-50 border-amber-200 text-amber-800',
  stock_add: 'bg-sky-50 border-sky-200 text-sky-800',
  stock_remove: 'bg-stone-100 border-stone-300 text-stone-800',
  reminder: 'bg-violet-50 border-violet-200 text-violet-800',
}
const TYPE_KEY = { udhaar: 'tx_udhaar', repayment: 'tx_repayment', sale: 'tx_sale', expense: 'tx_expense', stock_add: 'tx_stock_in', stock_remove: 'tx_stock_out', reminder: 'f_reminder' }

function Row({ label, children, big }) {
  return (
    <div className="flex items-start justify-between gap-3 py-2.5 border-b border-stone-100 last:border-0">
      <div className="text-stone-500 font-medium pt-0.5">{label}</div>
      <div className={cx('text-right font-bold break-words min-w-0', big ? 'text-2xl' : 'text-lg')}>{children}</div>
    </div>
  )
}

function Edit({ card, onSubmit, onClose }) {
  const { t, lang } = useApp()
  const e0 = card.entities
  const [f, setF] = useState({
    customer_name: e0.customer_name || '',
    amount: e0.amount ?? '',
    product_name: e0.product_name || '',
    quantity: e0.quantity ?? '',
    note: e0.note || '',
    text: e0.text || '',
    due: e0.due_at ? toLocalInput(new Date(e0.due_at)) : '',
  })
  const [customers, setCustomers] = useState([])
  const [products, setProducts] = useState([])
  useEffect(() => {
    api.customers().then(setCustomers).catch(() => {})
    api.products().then(setProducts).catch(() => {})
  }, [])
  const intent = card.intent
  const set = (k) => (ev) => setF((s) => ({ ...s, [k]: ev.target.value }))

  const submit = (ev) => {
    ev.preventDefault()
    const e = { ...e0 }
    if (['udhaar', 'repayment'].includes(intent)) {
      if (f.customer_name.trim() !== (e0.customer_name || '')) delete e.customer_id
      e.customer_name = f.customer_name.trim()
    }
    if (['udhaar', 'repayment', 'sale', 'expense'].includes(intent)) e.amount = f.amount === '' ? null : Number(f.amount)
    if (intent === 'expense') e.note = f.note
    if (['stock_add', 'stock_remove'].includes(intent)) {
      if (f.product_name.trim() !== (e0.product_name || '')) {
        delete e.product_id
        delete e.new_product
      }
      e.product_name = f.product_name.trim()
      e.quantity = f.quantity === '' ? null : Number(f.quantity)
    }
    if (intent === 'reminder') {
      e.text = f.text.trim()
      if (f.due) e.due_at = new Date(f.due).toISOString().replace('Z', '+00:00')
    }
    onSubmit(e)
  }

  return (
    <form onSubmit={submit} className="p-4">
      {['udhaar', 'repayment'].includes(intent) && (
        <Field label={t('f_customer')}>
          <input className="input" list="dl-customers" value={f.customer_name} onChange={set('customer_name')} />
          <datalist id="dl-customers">{customers.map((c) => <option key={c.id} value={c.name} />)}</datalist>
        </Field>
      )}
      {['udhaar', 'repayment', 'sale', 'expense'].includes(intent) && (
        <Field label={t('f_amount') + ' (₹)'}>
          <input className="input text-2xl font-bold" type="number" inputMode="decimal" min="0" step="any" value={f.amount} onChange={set('amount')} autoFocus />
        </Field>
      )}
      {intent === 'expense' && (
        <Field label={t('f_note')}>
          <input className="input" value={f.note} onChange={set('note')} />
        </Field>
      )}
      {['stock_add', 'stock_remove'].includes(intent) && (
        <>
          <Field label={t('f_item')}>
            <input className="input" list="dl-products" value={f.product_name} onChange={set('product_name')} />
            <datalist id="dl-products">{products.map((p) => <option key={p.id} value={p.name} />)}</datalist>
          </Field>
          <Field label={`${t('f_qty')} (${unitLabel(card.preview.unit, lang)})`}>
            <input className="input text-2xl font-bold" type="number" inputMode="decimal" min="0" step="any" value={f.quantity} onChange={set('quantity')} autoFocus />
          </Field>
        </>
      )}
      {intent === 'reminder' && (
        <>
          <Field label={t('reminder_text')}>
            <input className="input" value={f.text} onChange={set('text')} />
          </Field>
          <Field label={t('f_when')}>
            <input className="input" type="datetime-local" value={f.due} onChange={set('due')} />
          </Field>
        </>
      )}
      <div className="flex gap-3 mt-2">
        <button type="button" className="btn btn-ghost flex-1" onClick={onClose}>{t('cancel')}</button>
        <button type="submit" className="btn btn-primary flex-1">{t('update')}</button>
      </div>
    </form>
  )
}

export default function ConfirmCard({ card, busy, onYes, onNo, onCorrect }) {
  const { t, lang } = useApp()
  const [editing, setEditing] = useState(false)
  const p = card.preview
  const intent = card.intent
  useEffect(() => setEditing(false), [card])

  return (
    <div className="card overflow-hidden animate-rise border-2 border-brand-300">
      <div className={cx('px-4 py-3 border-b font-bold flex items-center justify-between', TITLE_STYLE[intent])}>
        <span>{t(TYPE_KEY[intent])}</span>
        <span className="text-sm font-medium opacity-80">{t('confirm_title')}</span>
      </div>

      {editing ? (
        <Edit card={card} onClose={() => setEditing(false)} onSubmit={(e) => { setEditing(false); onCorrect(e) }} />
      ) : (
        <>
          <div className="px-4 pt-1">
            {p.customer_name && (
              <Row label={t('f_customer')}>
                {p.customer_name} {p.new_customer && <span className="ml-1 text-xs align-middle bg-brand-100 text-brand-800 rounded-full px-2 py-0.5">{t('new_badge')}</span>}
              </Row>
            )}
            {p.product_name && (
              <Row label={t('f_item')}>
                {p.product_name} {p.new_product && <span className="ml-1 text-xs align-middle bg-brand-100 text-brand-800 rounded-full px-2 py-0.5">{t('new_badge')}</span>}
              </Row>
            )}
            {p.amount != null && <Row label={t('f_amount')} big>{inr(p.amount)}</Row>}
            {p.quantity != null && <Row label={t('f_qty')} big={!p.amount}>{num(p.quantity)} {unitLabel(p.unit, lang)}</Row>}
            {intent === 'expense' && p.note && <Row label={t('f_note')}>{p.note}</Row>}
            {intent === 'reminder' && (
              <>
                <Row label={t('f_reminder')}>{p.text}</Row>
                <Row label={t('f_when')}>{p.when_label}</Row>
              </>
            )}
            {p.balance_before != null && (
              <Row label={t('bal_now') + ' → ' + t('bal_after')}>
                <span className="inline-flex items-center gap-2 flex-wrap justify-end">
                  <span className="text-stone-500">{inr(p.balance_before)}</span>
                  <ArrowRight className="w-4 h-4 text-stone-400" />
                  <span>{inr(p.balance_after)}</span>
                </span>
              </Row>
            )}
            {p.stock_before != null && (
              <Row label={t('stock_now') + ' → ' + t('stock_after')}>
                <span className="inline-flex items-center gap-2 flex-wrap justify-end">
                  <span className="text-stone-500">{num(p.stock_before)}</span>
                  <ArrowRight className="w-4 h-4 text-stone-400" />
                  <span>{num(p.stock_after)} {unitLabel(p.unit, lang)}</span>
                </span>
              </Row>
            )}
          </div>

          {p.warnings?.length > 0 && (
            <div className="mx-4 mb-2 mt-1 rounded-2xl bg-amber-50 border border-amber-200 text-amber-900 px-3 py-2 text-[15px] flex gap-2">
              <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" />
              <div>{p.warnings.map((w, i) => <div key={i}>{w}</div>)}</div>
            </div>
          )}

          <div className="p-4 pt-2">
            <button className="btn btn-green w-full text-lg min-h-[60px]" disabled={busy} onClick={onYes}>
              <Check className="w-6 h-6" /> {t('confirm_yes')}
            </button>
            <div className="flex gap-3 mt-3">
              <button className="btn btn-ghost flex-1" disabled={busy} onClick={() => setEditing(true)}>
                <Pencil className="w-5 h-5" /> {t('correct_it')}
              </button>
              <button className="btn btn-ghost flex-1 !text-rose-700 !border-rose-200" disabled={busy} onClick={onNo}>
                <X className="w-5 h-5" /> {t('confirm_no')}
              </button>
            </div>
            <div className="text-center text-sm text-stone-500 mt-3">{t('or_say')}</div>
          </div>
        </>
      )}
    </div>
  )
}
