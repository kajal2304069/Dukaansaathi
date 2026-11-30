import React, { useEffect, useState } from 'react'
import { Trash2 } from 'lucide-react'
import { api } from '../api'
import { useApp } from '../context'
import { Modal, Field, TYPE_META } from './ui'
import { cx, prodName, toLocalInput, unitLabel } from '../utils'

const TYPES = ['sale', 'udhaar', 'repayment', 'expense', 'stock_in', 'stock_out']
const MONEY = ['sale', 'udhaar', 'repayment', 'expense']

export default function TxForm({ open, onClose, tx, defaults }) {
  const { lang, t, refresh, showToast } = useApp()
  const edit = !!tx
  const [type, setType] = useState('sale')
  const [amount, setAmount] = useState('')
  const [customerId, setCustomerId] = useState('')
  const [productId, setProductId] = useState('')
  const [qty, setQty] = useState('')
  const [note, setNote] = useState('')
  const [when, setWhen] = useState('')
  const [customers, setCustomers] = useState([])
  const [products, setProducts] = useState([])
  const [busy, setBusy] = useState(false)
  const [confirmDel, setConfirmDel] = useState(false)

  useEffect(() => {
    if (!open) return
    setConfirmDel(false)
    setBusy(false)
    if (tx) {
      setType(tx.type)
      setAmount(tx.amount ? String(tx.amount) : '')
      setCustomerId(tx.customer_id ? String(tx.customer_id) : '')
      setProductId(tx.product_id ? String(tx.product_id) : '')
      setQty(tx.quantity ? String(tx.quantity) : '')
      setNote(tx.note || '')
    } else {
      setType(defaults?.type || 'sale')
      setAmount('')
      setCustomerId(defaults?.customer_id ? String(defaults.customer_id) : '')
      setProductId('')
      setQty('')
      setNote('')
      setWhen(toLocalInput(new Date()))
    }
    api.customers().then(setCustomers).catch(() => {})
    api.products().then(setProducts).catch(() => {})
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open, tx])

  const isMoney = MONEY.includes(type)
  const isStock = type === 'stock_in' || type === 'stock_out'
  const needsCustomer = type === 'udhaar' || type === 'repayment'
  const showProduct = type === 'sale' || isStock
  const prod = products.find((p) => String(p.id) === productId)

  const submit = async () => {
    const amt = parseFloat(amount)
    const q = parseFloat(qty)
    if (isMoney && !(amt > 0)) return showToast(t('err_amount'), 'err')
    if (needsCustomer && !customerId) return showToast(t('err_customer'), 'err')
    if (isStock && (!productId || !(q > 0))) return showToast(t('err_item'), 'err')
    setBusy(true)
    try {
      if (edit) {
        await api.patchTx(tx.id, {
          amount: isMoney ? amt : undefined,
          note: note || null,
          customer_id: needsCustomer ? Number(customerId) : undefined,
          product_id: showProduct && productId ? Number(productId) : undefined,
          quantity: showProduct && q > 0 ? q : undefined,
        })
      } else {
        await api.addTx({
          type,
          amount: isMoney ? amt : 0,
          customer_id: needsCustomer ? Number(customerId) : undefined,
          product_id: showProduct && productId ? Number(productId) : undefined,
          quantity: showProduct && q > 0 ? q : undefined,
          note: note || undefined,
          created_at: when ? new Date(when).toISOString() : undefined,
        })
      }
      refresh()
      showToast(t('saved_ok'))
      onClose()
    } catch (e) {
      showToast(e.message, 'err')
      setBusy(false)
    }
  }

  const del = async () => {
    setBusy(true)
    try {
      await api.deleteTx(tx.id)
      refresh()
      showToast(t('deleted'))
      onClose()
    } catch (e) {
      showToast(e.message, 'err')
      setBusy(false)
    }
  }

  return (
    <Modal open={open} onClose={onClose} title={edit ? t('edit_tx') : t('add_entry')}>
      {!edit && (
        <div className="flex flex-wrap gap-2 mb-4">
          {TYPES.map((k) => {
            const m = TYPE_META[k]
            const Icon = m.icon
            const on = type === k
            return (
              <button
                key={k}
                type="button"
                onClick={() => setType(k)}
                className={cx('inline-flex items-center gap-2 px-3.5 min-h-[48px] rounded-2xl font-semibold border-2 transition', on ? `${m.bg} ${m.fg} border-current` : 'bg-white border-stone-200 text-stone-600')}
              >
                <Icon className="w-5 h-5" /> {t('tx_' + k)}
              </button>
            )
          })}
        </div>
      )}
      {edit && <div className="mb-4 font-semibold text-stone-600">{t('tx_' + type)}</div>}

      {needsCustomer && (
        <Field label={t('f_customer')}>
          <select className="input" value={customerId} onChange={(e) => setCustomerId(e.target.value)}>
            <option value="">{t('pick_customer')}</option>
            {customers.map((c) => (
              <option key={c.id} value={c.id}>{c.name}</option>
            ))}
          </select>
        </Field>
      )}

      {showProduct && (
        <div className="grid grid-cols-5 gap-3">
          <div className="col-span-3">
            <Field label={t('f_item')}>
              <select className="input" value={productId} onChange={(e) => setProductId(e.target.value)}>
                <option value="">{isStock ? t('pick_item_req') : t('pick_item')}</option>
                {products.map((p) => (
                  <option key={p.id} value={p.id}>{prodName(p, lang)}</option>
                ))}
              </select>
            </Field>
          </div>
          <div className="col-span-2">
            <Field label={t('f_qty') + (prod ? ` (${unitLabel(prod.unit, lang)})` : '')}>
              <input className="input" type="number" inputMode="decimal" min="0" step="any" value={qty} onChange={(e) => setQty(e.target.value)} />
            </Field>
          </div>
        </div>
      )}

      {isMoney && (
        <Field label={t('f_amount') + ' (₹)'}>
          <input className="input text-2xl font-bold" type="number" inputMode="decimal" min="0" step="any" autoFocus value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="0" />
        </Field>
      )}

      <Field label={t('f_note')}>
        <input className="input" value={note} onChange={(e) => setNote(e.target.value)} />
      </Field>

      {!edit && (
        <Field label={t('f_when')}>
          <input className="input" type="datetime-local" value={when} onChange={(e) => setWhen(e.target.value)} />
        </Field>
      )}

      <div className="flex gap-3 mt-2">
        <button type="button" className="btn btn-ghost flex-1" onClick={onClose}>{t('cancel')}</button>
        <button type="button" className="btn btn-primary flex-[2] text-lg" disabled={busy} onClick={submit}>{edit ? t('update') : t('save')}</button>
      </div>

      {edit && (
        <div className="mt-4">
          {!confirmDel ? (
            <button type="button" className="btn btn-ghost w-full !text-rose-600 !border-rose-200" onClick={() => setConfirmDel(true)}>
              <Trash2 className="w-5 h-5" /> {t('delete')}
            </button>
          ) : (
            <div className="rounded-2xl bg-rose-50 p-3">
              <div className="text-rose-800 font-semibold mb-3">{t('confirm_delete')}</div>
              <div className="flex gap-3">
                <button type="button" className="btn btn-ghost flex-1" onClick={() => setConfirmDel(false)}>{t('no_short')}</button>
                <button type="button" className="btn btn-red flex-[2]" disabled={busy} onClick={del}>{t('yes_delete')}</button>
              </div>
            </div>
          )}
        </div>
      )}
    </Modal>
  )
}
