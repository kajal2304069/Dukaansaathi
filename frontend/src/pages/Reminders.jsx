import React, { useState } from 'react'
import { BellRing, Check, Mic, Plus, Trash2 } from 'lucide-react'
import { api } from '../api'
import { useApp, useData } from '../context'
import { Empty, Field, Modal, Spinner } from '../components/ui'
import { EXAMPLES } from '../i18n'
import { cx, fmtDateTime, toLocalInput } from '../utils'

const at = (days, h) => {
  const d = new Date()
  d.setDate(d.getDate() + days)
  d.setHours(h, 0, 0, 0)
  return toLocalInput(d)
}

export default function Page({ nav, params }) {
  const { lang, t, refresh, showToast, openAssistant } = useApp()
  const { data, loading, error } = useData(() => api.reminders())
  const [open, setOpen] = useState(false)
  const [text, setText] = useState('')
  const [due, setDue] = useState('')

  const run = async (fn, msg) => {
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

  const create = async () => {
    if (!text.trim()) return showToast(t('err_text'), 'err')
    if (await run(() => api.addReminder({ text: text.trim(), due_at: due ? new Date(due).toISOString() : null }))) {
      setOpen(false)
      setText('')
      setDue('')
    }
  }

  const pending = (data || []).filter((r) => !r.done)
  const done = (data || []).filter((r) => r.done)

  const Row = ({ r }) => {
    const over = !r.done && r.due_at && new Date(r.due_at) < new Date()
    return (
      <div className="flex items-center gap-3 py-3">
        <button onClick={() => run(() => api.patchReminder(r.id, { done: !r.done }))} aria-label={r.done ? t('pending') : t('done')} aria-pressed={r.done}
          className={cx('w-12 h-12 rounded-full border-2 flex items-center justify-center shrink-0 transition', r.done ? 'bg-emerald-500 border-emerald-500 text-white' : 'border-stone-300 text-transparent hover:border-emerald-500 hover:text-emerald-500')}>
          <Check className="w-7 h-7" />
        </button>
        <div className="min-w-0 flex-1">
          <div className={cx('font-semibold text-lg', r.done && 'line-through text-stone-400')}>{r.text}</div>
          {r.due_at && (
            <div className={cx('text-sm', over ? 'text-rose-600 font-bold' : 'text-stone-500')}>
              {over && `${t('overdue')} · `}{fmtDateTime(r.due_at)}
            </div>
          )}
        </div>
        <button onClick={() => run(() => api.deleteReminder(r.id), t('deleted'))} className="w-12 h-12 rounded-full hover:bg-rose-50 flex items-center justify-center shrink-0" aria-label={t('delete')}>
          <Trash2 className="w-5 h-5 text-stone-400" />
        </button>
      </div>
    )
  }

  return (
    <div>
      <div className="flex items-center justify-between gap-3 mb-4">
        <h1 className="text-2xl font-extrabold">{t('remind_title')}</h1>
        <div className="flex gap-2">
          <button className="btn btn-soft" onClick={() => openAssistant({ text: EXAMPLES[lang][4] })} aria-label={t('speak_reminder')}><Mic className="w-5 h-5" /> <span className="hidden sm:inline">{t('speak_reminder')}</span></button>
          <button className="btn btn-primary" onClick={() => setOpen(true)}><Plus className="w-5 h-5" /> {t('new_reminder')}</button>
        </div>
      </div>

      {loading && !data ? (
        <div className="flex justify-center py-12 text-brand-600"><Spinner className="w-8 h-8" /></div>
      ) : error && !data ? (
        <Empty>{error.message}</Empty>
      ) : !data?.length ? (
        <Empty><BellRing className="w-10 h-10 mx-auto mb-2 text-stone-300" />{t('no_reminders')}</Empty>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4 items-start">
          <div className="card p-4">
            <h2 className="font-bold text-lg">{t('pending')} ({pending.length})</h2>
            <div className="divide-y divide-stone-100">{pending.map((r) => <Row key={r.id} r={r} />)}</div>
            {!pending.length && <Empty>{t('no_data')}</Empty>}
          </div>
          <div className="card p-4">
            <h2 className="font-bold text-lg">{t('done')} ({done.length})</h2>
            <div className="divide-y divide-stone-100">{done.map((r) => <Row key={r.id} r={r} />)}</div>
            {!done.length && <Empty>{t('no_data')}</Empty>}
          </div>
        </div>
      )}

      <Modal open={open} onClose={() => setOpen(false)} title={t('new_reminder')}>
        <Field label={t('reminder_text')}><input className="input" autoFocus value={text} onChange={(e) => setText(e.target.value)} /></Field>
        <Field label={t('f_due')}><input className="input" type="datetime-local" value={due} onChange={(e) => setDue(e.target.value)} /></Field>
        <div className="flex flex-wrap gap-2 mb-5">
          {[['q_tonight', () => at(0, 18)], ['q_tomorrow', () => at(1, 9)], ['q_dayafter', () => at(2, 9)]].map(([k, f]) => (
            <button key={k} className="px-4 min-h-[48px] rounded-2xl bg-brand-50 text-brand-800 font-semibold hover:bg-brand-100" onClick={() => setDue(f())}>{t(k)}</button>
          ))}
        </div>
        <button className="btn btn-primary w-full text-lg" onClick={create}>{t('save')}</button>
      </Modal>
    </div>
  )
}
