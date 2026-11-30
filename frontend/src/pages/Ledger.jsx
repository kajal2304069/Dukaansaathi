import React, { useEffect, useMemo, useState } from 'react'
import { ArrowLeft, ChevronRight, MessageCircle, Phone, Plus, Search, UserPlus, Volume2 } from 'lucide-react'
import { api } from '../api'
import { useApp, useData } from '../context'
import { Empty, Field, Modal, Spinner, TxRow } from '../components/ui'
import TxForm from '../components/TxForm'
import { cx, fmtDateTime, inr } from '../utils'

const phone91 = (p) => {
  const d = String(p || '').replace(/\D/g, '')
  if (!d) return ''
  return d.length === 10 ? '91' + d : d
}

function Chip({ bal }) {
  const { t } = useApp()
  if (bal > 0.005) return <span className="px-3 py-1 rounded-full bg-rose-100 text-rose-700 font-bold text-sm whitespace-nowrap">{t('owes')} {inr(bal)}</span>
  if (bal < -0.005) return <span className="px-3 py-1 rounded-full bg-sky-100 text-sky-700 font-bold text-sm whitespace-nowrap">{t('advance')} {inr(-bal)}</span>
  return <span className="px-3 py-1 rounded-full bg-emerald-100 text-emerald-700 font-bold text-sm whitespace-nowrap">{t('settled')}</span>
}

function Detail({ id, onBack, onTx, onEdit }) {
  const { lang, t, speak } = useApp()
  const { data, loading, error } = useData(() => api.customer(id), [id])
  if (loading && !data) return <div className="flex justify-center py-16 text-brand-600"><Spinner className="w-8 h-8" /></div>
  if (!data) return <Empty>{error?.message || t('no_customers')}</Empty>
  const c = data
  const bal = c.balance || 0
  const ph = phone91(c.phone)
  const amt = inr(Math.abs(bal))
  const msg = {
    hi: `नमस्ते ${c.name} जी, आपका ${amt} उधार बाकी है। कृपया सुविधा से चुका दीजिए। धन्यवाद 🙏`,
    hn: `Namaste ${c.name} ji, aapka ${amt} udhaar baaki hai. Kripya suvidha se chuka dijiye. Dhanyavaad 🙏`,
    en: `Hello ${c.name}, a gentle reminder that ${amt} is pending on your account. Please pay when convenient. Thank you 🙏`,
  }[lang]
  const sentence = (() => {
    if (bal > 0.005) return { hi: `${c.name} का ${Math.round(bal)} रुपये उधार बाकी है।`, hn: `${c.name} ka ${Math.round(bal)} rupaye udhaar baaki hai.`, en: `${c.name} owes ${Math.round(bal)} rupees.` }[lang]
    if (bal < -0.005) return { hi: `${c.name} का ${Math.round(-bal)} रुपये एडवांस है।`, hn: `${c.name} ka ${Math.round(-bal)} rupaye advance hai.`, en: `${c.name} has ${Math.round(-bal)} rupees in advance.` }[lang]
    return { hi: `${c.name} का हिसाब साफ़ है।`, hn: `${c.name} ka hisaab saaf hai.`, en: `${c.name} is fully settled.` }[lang]
  })()

  return (
    <div>
      <button onClick={onBack} className="lg:hidden btn btn-ghost !min-h-[48px] mb-3"><ArrowLeft className="w-5 h-5" /> {t('back')}</button>
      <div className="card p-5 mb-4">
        <div className="flex items-center gap-3 mb-3">
          <div className="w-14 h-14 rounded-full bg-brand-100 text-brand-700 flex items-center justify-center text-2xl font-bold">{c.name?.[0]?.toUpperCase()}</div>
          <div className="min-w-0">
            <div className="text-2xl font-bold truncate">{c.name}</div>
            {c.phone && <div className="text-stone-500">{c.phone}</div>}
          </div>
        </div>
        <div className={cx('text-5xl font-extrabold', bal > 0.005 ? 'text-rose-600' : bal < -0.005 ? 'text-sky-600' : 'text-emerald-600')}>{inr(Math.abs(bal))}</div>
        <div className="mt-1 text-stone-500 font-semibold">{bal > 0.005 ? t('owes') : bal < -0.005 ? t('advance') : t('settled')}</div>
        <div className="grid grid-cols-2 gap-3 mt-5">
          <button className="btn btn-red text-lg !min-h-[60px]" onClick={() => onTx('udhaar', c.id)}><Plus className="w-6 h-6" /> {t('gave_credit')}</button>
          <button className="btn btn-green text-lg !min-h-[60px]" onClick={() => onTx('repayment', c.id)}><Plus className="w-6 h-6" /> {t('got_payment')}</button>
        </div>
        <div className="flex flex-wrap gap-3 mt-3">
          {c.phone && (
            <a className="btn btn-ghost flex-1" href={`tel:${c.phone}`}><Phone className="w-5 h-5" /> {t('call')}</a>
          )}
          {ph && bal > 0.005 && (
            <a className="btn btn-soft flex-1" target="_blank" rel="noreferrer" href={`https://wa.me/${ph}?text=${encodeURIComponent(msg)}`}><MessageCircle className="w-5 h-5" /> {t('whatsapp_remind')}</a>
          )}
          <button className="btn btn-ghost flex-1" onClick={() => speak(sentence)}><Volume2 className="w-5 h-5" /> {t('speak_balance')}</button>
        </div>
      </div>
      <div className="card p-4">
        <h3 className="font-bold text-lg mb-1">{t('history')}</h3>
        {c.ledger?.length ? (
          <div className="divide-y divide-stone-100">
            {c.ledger.map((tx) => (
              <div key={tx.id}>
                <TxRow tx={tx} onClick={() => onEdit(tx)} />
                <div className="text-xs text-stone-400 text-right -mt-2 pb-2 pr-1">{t('bal_now')}: {inr(tx.balance_after)}</div>
              </div>
            ))}
          </div>
        ) : (
          <Empty>{t('no_tx')}</Empty>
        )}
      </div>
    </div>
  )
}

export default function Page({ nav, params }) {
  const { t, refresh, showToast } = useApp()
  const { data: customers, loading, error } = useData(() => api.customers())
  const [q, setQ] = useState('')
  const [sel, setSel] = useState(params?.customerId ? Number(params.customerId) : null)
  const [adding, setAdding] = useState(false)
  const [name, setName] = useState('')
  const [phone, setPhone] = useState('')
  const [form, setForm] = useState({ open: false, tx: undefined, defaults: undefined })

  useEffect(() => {
    if (params?.customerId) setSel(Number(params.customerId))
  }, [params?.customerId])

  const list = useMemo(() => {
    const s = q.trim().toLowerCase()
    return (customers || []).filter((c) => !s || c.name.toLowerCase().includes(s) || (c.phone || '').includes(s))
  }, [customers, q])
  const owing = (customers || []).filter((c) => c.balance > 0.005)
  const total = owing.reduce((a, c) => a + c.balance, 0)

  const addCustomer = async () => {
    if (!name.trim()) return showToast(t('err_text'), 'err')
    try {
      const c = await api.addCustomer({ name: name.trim(), phone: phone.trim() || undefined })
      refresh()
      showToast(t('saved_ok'))
      setAdding(false)
      setName('')
      setPhone('')
      setSel(c.id)
    } catch (e) {
      showToast(e.message, 'err')
    }
  }

  const listPane = (
    <div className={cx(sel ? 'hidden lg:block' : 'block')}>
      <div className="card p-4 mb-4 flex items-center justify-between gap-3">
        <div>
          <div className="text-sm font-semibold text-stone-500">{t('total_pending')}</div>
          <div className="text-3xl font-extrabold text-rose-600">{inr(total)}</div>
        </div>
        <div className="text-stone-500 font-semibold">{t('people', { n: owing.length })}</div>
      </div>
      <div className="flex gap-3 mb-4">
        <div className="relative flex-1">
          <Search className="w-5 h-5 absolute left-4 top-1/2 -translate-y-1/2 text-stone-400" />
          <input className="input !pl-12" placeholder={t('search_customer')} value={q} onChange={(e) => setQ(e.target.value)} />
        </div>
        <button className="btn btn-primary" onClick={() => setAdding(true)} aria-label={t('add_customer')}>
          <UserPlus className="w-5 h-5" /> <span className="hidden sm:inline">{t('add_customer')}</span>
        </button>
      </div>
      {loading && !customers ? (
        <div className="flex justify-center py-12 text-brand-600"><Spinner className="w-8 h-8" /></div>
      ) : error && !customers ? (
        <Empty>{error.message}</Empty>
      ) : list.length === 0 ? (
        <Empty>{t('no_customers')}</Empty>
      ) : (
        <div className="space-y-2">
          {list.map((c) => (
            <button key={c.id} onClick={() => setSel(c.id)} className={cx('card w-full flex items-center gap-3 p-3 text-left min-h-[68px] hover:bg-stone-50', sel === c.id && '!border-brand-500 ring-2 ring-brand-200')}>
              <div className="w-12 h-12 rounded-full bg-brand-100 text-brand-700 flex items-center justify-center text-xl font-bold shrink-0">{c.name[0]?.toUpperCase()}</div>
              <div className="min-w-0 flex-1">
                <div className="font-bold text-lg truncate">{c.name}</div>
                <div className="text-sm text-stone-500">{c.last_activity ? fmtDateTime(c.last_activity) : '—'}</div>
              </div>
              <Chip bal={c.balance} />
              <ChevronRight className="w-5 h-5 text-stone-300 shrink-0" />
            </button>
          ))}
        </div>
      )}
    </div>
  )

  return (
    <div>
      <h1 className="text-2xl font-extrabold mb-4">{t('ledger_title')}</h1>
      <div className="lg:grid lg:grid-cols-5 lg:gap-6 items-start">
        <div className="lg:col-span-2">{listPane}</div>
        <div className={cx('lg:col-span-3', !sel && 'hidden lg:block')}>
          {sel ? (
            <Detail
              id={sel}
              onBack={() => setSel(null)}
              onTx={(type, cid) => setForm({ open: true, tx: undefined, defaults: { type, customer_id: cid } })}
              onEdit={(tx) => setForm({ open: true, tx, defaults: undefined })}
            />
          ) : (
            <div className="card p-10 text-center text-stone-400">{t('ledger_title')}</div>
          )}
        </div>
      </div>

      <Modal open={adding} onClose={() => setAdding(false)} title={t('add_customer')}>
        <Field label={t('f_name')}><input className="input" autoFocus value={name} onChange={(e) => setName(e.target.value)} /></Field>
        <Field label={t('f_phone')}><input className="input" type="tel" inputMode="numeric" maxLength={10} value={phone} onChange={(e) => setPhone(e.target.value.replace(/\D/g, ''))} /></Field>
        <button className="btn btn-primary w-full text-lg" onClick={addCustomer}>{t('save')}</button>
      </Modal>
      <TxForm open={form.open} tx={form.tx} defaults={form.defaults} onClose={() => setForm((f) => ({ ...f, open: false }))} />
    </div>
  )
}
