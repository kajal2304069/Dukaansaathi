import React, { useEffect } from 'react'
import { BookOpen, CheckCircle2, HandCoins, Loader2, PackageMinus, PackagePlus, Receipt, ShoppingBag, X } from 'lucide-react'
import { useApp } from '../context'
import { cx, fmtDateTime, inr, itemName, num, unitLabel } from '../utils'

export const TYPE_META = {
  sale: { icon: ShoppingBag, bg: 'bg-emerald-100', fg: 'text-emerald-700', sign: '+', amount: 'text-emerald-700' },
  udhaar: { icon: BookOpen, bg: 'bg-rose-100', fg: 'text-rose-700', sign: '', amount: 'text-rose-700' },
  repayment: { icon: HandCoins, bg: 'bg-emerald-100', fg: 'text-emerald-700', sign: '+', amount: 'text-emerald-700' },
  expense: { icon: Receipt, bg: 'bg-amber-100', fg: 'text-amber-700', sign: '-', amount: 'text-amber-700' },
  stock_in: { icon: PackagePlus, bg: 'bg-sky-100', fg: 'text-sky-700', sign: '', amount: 'text-sky-700' },
  stock_out: { icon: PackageMinus, bg: 'bg-stone-200', fg: 'text-stone-700', sign: '', amount: 'text-stone-700' },
}

export function Spinner({ className }) {
  return <Loader2 className={cx('animate-spin', className || 'w-6 h-6')} />
}

export function Empty({ children }) {
  return <div className="text-center text-stone-500 py-10 px-4">{children}</div>
}

export function Modal({ open, onClose, title, children, wide }) {
  useEffect(() => {
    if (!open) return
    const onKey = (e) => e.key === 'Escape' && onClose()
    window.addEventListener('keydown', onKey)
    document.body.style.overflow = 'hidden'
    return () => {
      window.removeEventListener('keydown', onKey)
      document.body.style.overflow = ''
    }
  }, [open, onClose])
  if (!open) return null
  return (
    <div className="fixed inset-0 z-50 flex items-end sm:items-center justify-center">
      <div className="absolute inset-0 bg-stone-900/50" onClick={onClose} />
      <div className={cx('relative bg-white w-full rounded-t-3xl sm:rounded-3xl max-h-[92dvh] flex flex-col animate-rise safe-bottom shadow-xl', wide ? 'sm:max-w-2xl' : 'sm:max-w-lg')}>
        <div className="flex items-center justify-between px-5 pt-5 pb-3">
          <h2 className="text-xl font-bold">{title}</h2>
          <button onClick={onClose} className="w-11 h-11 rounded-full hover:bg-stone-100 flex items-center justify-center" aria-label="close">
            <X className="w-6 h-6" />
          </button>
        </div>
        <div className="px-5 pb-6 overflow-y-auto scroll-thin">{children}</div>
      </div>
    </div>
  )
}

export function Field({ label, children }) {
  return (
    <label className="block mb-4">
      <span className="label">{label}</span>
      {children}
    </label>
  )
}

export function Segmented({ value, onChange, options, className }) {
  return (
    <div className={cx('inline-flex bg-stone-200/70 rounded-2xl p-1', className)}>
      {options.map((o) => (
        <button
          key={o.id}
          onClick={() => onChange(o.id)}
          className={cx('px-4 min-h-[44px] rounded-xl font-semibold transition', value === o.id ? 'bg-white shadow text-brand-700' : 'text-stone-600 hover:text-stone-900')}
        >
          {o.label}
        </button>
      ))}
    </div>
  )
}

export function Toast() {
  const { toast } = useApp()
  if (!toast) return null
  return (
    <div className="fixed z-[70] left-1/2 -translate-x-1/2 bottom-28 lg:bottom-10 animate-rise" role="status">
      <div className={cx('flex items-center gap-2 px-5 py-3 rounded-2xl shadow-lg text-white font-semibold', toast.kind === 'err' ? 'bg-rose-600' : 'bg-stone-900')}>
        <CheckCircle2 className="w-5 h-5" /> {toast.msg}
      </div>
    </div>
  )
}

export function txTitle(tx, lang, t) {
  if (tx.type === 'udhaar' || tx.type === 'repayment') return tx.customer_name || t('tx_' + tx.type)
  if (tx.type === 'stock_in' || tx.type === 'stock_out') return itemName(tx, lang) || t('tx_' + tx.type)
  if (tx.type === 'expense') return tx.note || t('tx_expense')
  return tx.product_name ? itemName(tx, lang) : t('tx_sale')
}

export function TxRow({ tx, onClick }) {
  const { lang, t } = useApp()
  const m = TYPE_META[tx.type] || TYPE_META.sale
  const Icon = m.icon
  const isStock = tx.type === 'stock_in' || tx.type === 'stock_out'
  return (
    <button onClick={onClick} disabled={!onClick} className="w-full flex items-center gap-3 py-3 text-left rounded-2xl hover:bg-stone-50 disabled:hover:bg-transparent px-1">
      <div className={cx('w-12 h-12 rounded-2xl flex items-center justify-center shrink-0', m.bg, m.fg)}>
        <Icon className="w-6 h-6" />
      </div>
      <div className="min-w-0 flex-1">
        <div className="font-semibold truncate">{txTitle(tx, lang, t)}</div>
        <div className="text-sm text-stone-500 truncate">
          {t('tx_' + tx.type)}
          {tx.quantity && !isStock ? ` · ${num(tx.quantity)} ${unitLabel(tx.unit, lang)}` : ''}
          {' · '}
          {fmtDateTime(tx.created_at)}
          {tx.source === 'voice' ? ' · 🎙️' : ''}
        </div>
      </div>
      <div className={cx('font-bold text-lg shrink-0', m.amount)}>
        {isStock ? `${tx.type === 'stock_in' ? '+' : '-'}${num(tx.quantity)} ${unitLabel(tx.unit, lang)}` : `${m.sign}${inr(tx.amount)}`}
      </div>
    </button>
  )
}
