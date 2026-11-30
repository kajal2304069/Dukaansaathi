import React from 'react'
import { AlertTriangle, BellRing, BookOpen, ChevronRight, HandCoins, Mic, ShoppingBag, Volume2 } from 'lucide-react'
import { api } from '../api'
import { useApp, useData } from '../context'
import { EXAMPLES } from '../i18n'
import { cx, fmtDateTime, inr, num, prodName, unitLabel } from '../utils'
import { Empty, Spinner, TxRow } from '../components/ui'

function StatCard({ icon: Icon, tone, label, value, sub, onClick }) {
  const tones = {
    green: 'bg-emerald-100 text-emerald-700',
    rose: 'bg-rose-100 text-rose-700',
    sky: 'bg-sky-100 text-sky-700',
    amber: 'bg-amber-100 text-amber-700',
  }
  return (
    <button onClick={onClick} className="card p-4 text-left hover:shadow-md active:scale-[0.98] transition w-full">
      <div className={cx('w-11 h-11 rounded-2xl flex items-center justify-center mb-3', tones[tone])}><Icon className="w-6 h-6" /></div>
      <div className="text-stone-500 font-semibold text-[15px] leading-tight">{label}</div>
      <div className="text-[1.7rem] sm:text-3xl font-extrabold tracking-tight mt-0.5 leading-tight">{value}</div>
      <div className="text-sm text-stone-500 mt-1 min-h-[20px]">{sub}</div>
    </button>
  )
}

function Section({ title, action, onAction, children, className }) {
  return (
    <section className={cx('card p-4 sm:p-5', className)}>
      <div className="flex items-center justify-between mb-2">
        <h2 className="text-lg font-bold">{title}</h2>
        {action && (
          <button onClick={onAction} className="text-brand-700 font-semibold flex items-center min-h-[44px] pl-3">
            {action} <ChevronRight className="w-5 h-5" />
          </button>
        )}
      </div>
      {children}
    </section>
  )
}

const short = (v) => (v >= 100000 ? (v / 100000).toFixed(1) + 'L' : v >= 1000 ? (v / 1000).toFixed(v >= 10000 ? 0 : 1) + 'k' : String(Math.round(v)))

function WeekBars({ days }) {
  const max = Math.max(1, ...days.map((d) => d.sales))
  return (
    <div className="flex items-end gap-2 sm:gap-3 h-40 pt-4" role="img" aria-label="sales last 7 days">
      {days.map((d, i) => {
        const last = i === days.length - 1
        return (
          <div key={d.date} className="flex-1 flex flex-col items-center justify-end h-full min-w-0">
            <div className={cx('text-[11px] sm:text-xs font-bold mb-1', last ? 'text-brand-700' : 'text-stone-500')}>{d.sales ? short(d.sales) : ''}</div>
            <div className={cx('w-full rounded-t-xl', last ? 'bg-brand-500' : 'bg-brand-200')} style={{ height: `${Math.max(4, (d.sales / max) * 100)}%`, minHeight: 4 }} />
            <div className={cx('text-xs mt-1.5 font-semibold', last ? 'text-brand-700' : 'text-stone-500')}>{d.label}</div>
          </div>
        )
      })}
    </div>
  )
}

function dailyLine(d, lang) {
  const r = (v) => Math.round(v)
  if (lang === 'en')
    return `Today's sales are ${r(d.today.sales)} rupees. ${r(d.today.repayments)} rupees of credit came back. Expenses are ${r(d.today.expenses)} rupees. Total pending credit is ${r(d.pending_udhaar.total)} rupees.`
  return `आज की बिक्री ${r(d.today.sales)} रुपये हुई। ${r(d.today.repayments)} रुपये उधार वापस मिले। खर्चा ${r(d.today.expenses)} रुपये। कुल उधार बाकी ${r(d.pending_udhaar.total)} रुपये है।`
}

export default function Home({ nav }) {
  const { lang, t, openAssistant, speak } = useApp()
  const { data: d, loading, error } = useData(() => api.dashboard())
  const examples = EXAMPLES[lang] || EXAMPLES.hn

  const dateStr = new Date().toLocaleDateString(lang === 'en' ? 'en-IN' : 'en-IN', { weekday: 'long', day: 'numeric', month: 'long' })

  return (
    <div className="space-y-4 lg:space-y-5">
      {/* ------------------------------------------------ the big microphone */}
      <section className="rounded-[2rem] bg-gradient-to-br from-brand-500 via-brand-600 to-brand-700 text-white p-5 sm:p-7 shadow-lg relative overflow-hidden">
        <div className="absolute -right-10 -top-10 w-48 h-48 rounded-full bg-white/10" />
        <div className="absolute -left-12 -bottom-16 w-56 h-56 rounded-full bg-white/10" />
        <div className="relative flex flex-col sm:flex-row items-center gap-5 sm:gap-8 text-center sm:text-left">
          <button
            onClick={() => openAssistant()}
            aria-label={t('mic_label')}
            className="relative shrink-0 w-36 h-36 sm:w-40 sm:h-40 rounded-full bg-white text-brand-600 shadow-2xl flex items-center justify-center active:scale-95 transition focus:outline-none focus-visible:ring-8 focus-visible:ring-white/50"
          >
            <span className="absolute inset-0 rounded-full bg-white/50 animate-ripple" />
            <Mic className="relative w-16 h-16 sm:w-[72px] sm:h-[72px]" strokeWidth={2.2} />
          </button>
          <div className="min-w-0">
            <div className="text-white/80 font-semibold">{t('greeting')} · {dateStr}</div>
            <div className="text-[1.7rem] sm:text-4xl font-extrabold leading-tight mt-1">{t('mic_label')}</div>
            <div className="text-white/90 text-lg mt-1.5">{t('mic_hint')}</div>
          </div>
        </div>
      </section>

      {loading && !d && <div className="flex justify-center py-10 text-brand-600"><Spinner className="w-9 h-9" /></div>}
      {error && !d && <Empty>{t('net_error')}</Empty>}

      {d && (
        <>
          {/* ------------------------------------------------ the four numbers */}
          <div className="grid grid-cols-2 xl:grid-cols-4 gap-3 sm:gap-4">
            <StatCard icon={ShoppingBag} tone="green" label={t('stat_sales')} value={inr(d.today.sales)} sub={t('vs_yesterday', { v: inr(d.yesterday_sales) })} onClick={() => nav('books', { tab: 'summary' })} />
            <StatCard icon={BookOpen} tone="rose" label={t('stat_udhaar')} value={inr(d.pending_udhaar.total)} sub={t('people', { n: d.pending_udhaar.count })} onClick={() => nav('udhaar')} />
            <StatCard icon={HandCoins} tone="sky" label={t('stat_received')} value={inr(d.today.repayments)} sub={`${t('tx_sale')}: ${inr(d.today.cash_sales)}`} onClick={() => nav('books')} />
            <StatCard icon={AlertTriangle} tone="amber" label={t('stat_low')} value={d.low_stock.length} sub={d.low_stock.length ? t('items', { n: d.low_stock.length }) : t('all_good')} onClick={() => nav('stock', { filter: 'low' })} />
          </div>

          <div className="grid lg:grid-cols-5 gap-4 lg:gap-5 items-start">
            <div className="lg:col-span-3 space-y-4 lg:space-y-5">
              {/* examples to tap */}
              <section className="card p-4 sm:p-5">
                <h2 className="text-lg font-bold mb-3">{t('try_saying')}</h2>
                <div className="flex flex-wrap gap-2">
                  {examples.map((e) => (
                    <button key={e} onClick={() => openAssistant({ text: e, auto: true })} className="bg-brand-50 hover:bg-brand-100 text-brand-900 rounded-2xl px-3.5 py-2.5 text-[15px] font-medium text-left min-h-[44px]">
                      “{e}”
                    </button>
                  ))}
                </div>
              </section>

              <Section title={t('recent')} action={t('view_all')} onAction={() => nav('books')}>
                {d.recent.length === 0 ? <Empty>{t('no_tx')}</Empty> : (
                  <div className="divide-y divide-stone-100">{d.recent.slice(0, 6).map((x) => <TxRow key={x.id} tx={x} onClick={() => nav('books')} />)}</div>
                )}
              </Section>

              <Section title={t('last7')}><WeekBars days={d.week} /></Section>
            </div>

            <div className="lg:col-span-2 space-y-4 lg:space-y-5">
              {/* daily summary */}
              <Section title={`${t('tab_summary')} · ${t('today')}`}>
                <dl className="text-[17px]">
                  {[
                    [t('sum_sales'), inr(d.today.sales), 'text-stone-900'],
                    [t('sum_cash'), inr(d.today.cash_in), 'text-emerald-700'],
                    [t('sum_credit'), inr(d.today.credit_given), 'text-rose-700'],
                    [t('sum_expense'), inr(d.today.expenses), 'text-amber-700'],
                    [t('sum_net'), inr(d.today.net), 'text-stone-900'],
                  ].map(([k, v, c], i) => (
                    <div key={k} className={cx('flex justify-between py-2.5', i < 4 && 'border-b border-stone-100', i === 4 && 'font-extrabold text-xl')}>
                      <dt className="text-stone-600">{k}</dt>
                      <dd className={cx('font-bold', c)}>{v}</dd>
                    </div>
                  ))}
                </dl>
                <button className="btn btn-soft w-full mt-2" onClick={() => speak(dailyLine(d, lang))}>
                  <Volume2 className="w-5 h-5" /> {t('speak_summary')}
                </button>
              </Section>

              <Section title={t('top_udhaar')} action={t('view_all')} onAction={() => nav('udhaar')}>
                {d.top_udhaar.length === 0 ? <Empty>{t('no_udhaar')}</Empty> : (
                  <ul className="divide-y divide-stone-100">
                    {d.top_udhaar.map((c) => (
                      <li key={c.id}>
                        <button onClick={() => nav('udhaar', { customerId: c.id })} className="w-full flex items-center gap-3 py-3 text-left hover:bg-stone-50 rounded-2xl px-1 min-h-[56px]">
                          <span className="w-11 h-11 rounded-full bg-rose-100 text-rose-700 font-bold text-lg flex items-center justify-center shrink-0">{c.name[0]}</span>
                          <span className="flex-1 font-semibold truncate">{c.name}</span>
                          <span className="font-extrabold text-rose-700 text-lg">{inr(c.balance)}</span>
                        </button>
                      </li>
                    ))}
                  </ul>
                )}
              </Section>

              <Section title={t('running_low')} action={t('view_all')} onAction={() => nav('stock', { filter: 'low' })}>
                {d.low_stock.length === 0 ? <Empty>{t('all_good')}</Empty> : (
                  <ul className="divide-y divide-stone-100">
                    {d.low_stock.slice(0, 5).map((p) => (
                      <li key={p.id} className="flex items-center gap-3 py-3 min-h-[56px]">
                        <span className="w-11 h-11 rounded-2xl bg-amber-100 text-amber-700 flex items-center justify-center shrink-0"><AlertTriangle className="w-5 h-5" /></span>
                        <span className="flex-1 font-semibold truncate">{prodName(p, lang)}</span>
                        <span className="font-bold text-amber-700">{num(p.stock)} {unitLabel(p.unit, lang)}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </Section>

              {d.reminders.length > 0 && (
                <Section title={t('upcoming')} action={t('view_all')} onAction={() => nav('remind')}>
                  <ul className="divide-y divide-stone-100">
                    {d.reminders.map((r) => (
                      <li key={r.id} className="flex items-center gap-3 py-3 min-h-[56px]">
                        <span className="w-11 h-11 rounded-2xl bg-violet-100 text-violet-700 flex items-center justify-center shrink-0"><BellRing className="w-5 h-5" /></span>
                        <div className="min-w-0 flex-1">
                          <div className="font-semibold truncate">{r.text}</div>
                          {r.due_at && <div className="text-sm text-stone-500">{fmtDateTime(r.due_at)}</div>}
                        </div>
                      </li>
                    ))}
                  </ul>
                </Section>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  )
}
