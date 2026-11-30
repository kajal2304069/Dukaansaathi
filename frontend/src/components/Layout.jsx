import React from 'react'
import { BookOpen, BookText, Home, LogOut, Mic, Package, Bell, Store, Volume2, VolumeX, ShieldCheck, WifiOff } from 'lucide-react'
import { api } from '../api'
import { useApp, useData } from '../context'
import { LANGS } from '../i18n'
import { cx } from '../utils'

const NAV = [
  { id: 'home', icon: Home, key: 'nav_home' },
  { id: 'udhaar', icon: BookOpen, key: 'nav_udhaar' },
  { id: 'stock', icon: Package, key: 'nav_stock' },
  { id: 'books', icon: BookText, key: 'nav_books' },
  { id: 'remind', icon: Bell, key: 'nav_remind' },
]

const SHORT = { hi: 'हिं', hn: 'Hn', en: 'En' }
function LangSwitch({ className, compact }) {
  const { lang, setLang } = useApp()
  return (
    <div className={cx('inline-flex bg-stone-200/70 rounded-2xl p-1', className)} role="group" aria-label="language">
      {LANGS.map((l) => (
        <button
          key={l.id}
          onClick={() => setLang(l.id)}
          aria-pressed={lang === l.id}
          className={cx('px-3 min-h-[40px] rounded-xl text-sm font-bold transition', lang === l.id ? 'bg-white shadow text-brand-700' : 'text-stone-600 hover:text-stone-900')}
        >
          {compact ? SHORT[l.id] : l.label}
        </button>
      ))}
    </div>
  )
}

export default function Layout({ page, nav, children }) {
  const { t, shop: me, signOut, openAssistant, voiceOn, setVoiceOn, health } = useApp()
  const askLogout = () => window.confirm(t('logout_q')) && signOut()
  const { data: reminders } = useData(() => api.reminders())
  const soon = Date.now() + 24 * 3600 * 1000
  const dueCount = (reminders || []).filter((r) => !r.done && r.due_at && new Date(r.due_at).getTime() <= soon).length
  const shop = me?.name || 'DukaanSaathi'
  const mobileNav = NAV.filter((n) => n.id !== 'remind')

  return (
    <div className="min-h-full">
      {/* ------------------------------------------------ desktop / laptop sidebar */}
      <aside className="hidden lg:flex fixed inset-y-0 left-0 w-72 flex-col bg-white border-r border-stone-200 p-5 z-30">
        <button onClick={() => nav('home')} className="flex items-center gap-3 text-left mb-6">
          <div className="w-12 h-12 rounded-2xl bg-brand-600 text-white flex items-center justify-center shadow"><Store className="w-6 h-6" /></div>
          <div className="min-w-0">
            <div className="font-extrabold text-xl leading-tight">DukaanSaathi</div>
            <div className="text-sm text-stone-500 truncate">{shop}</div>
          </div>
        </button>
        <nav className="space-y-1.5" aria-label="main">
          {NAV.map((n) => {
            const Icon = n.icon
            const on = page === n.id
            return (
              <button key={n.id} onClick={() => nav(n.id)} aria-current={on ? 'page' : undefined}
                className={cx('w-full flex items-center gap-3 px-4 min-h-[56px] rounded-2xl text-lg font-semibold transition', on ? 'bg-brand-600 text-white shadow' : 'text-stone-700 hover:bg-stone-100')}>
                <Icon className="w-6 h-6" /> {t(n.key)}
                {n.id === 'remind' && dueCount > 0 && <span className={cx('ml-auto text-sm rounded-full px-2.5 py-0.5 font-bold', on ? 'bg-white text-brand-700' : 'bg-rose-600 text-white')}>{dueCount}</span>}
              </button>
            )
          })}
        </nav>
        <button onClick={() => openAssistant()} className="btn btn-primary mt-5 !min-h-[68px] text-lg !justify-start !px-5 shadow-lg">
          <span className="w-11 h-11 rounded-full bg-white/20 flex items-center justify-center"><Mic className="w-6 h-6" /></span>
          <span className="text-left leading-snug">{t('mic_label')}</span>
        </button>
        <div className="mt-auto space-y-3">
          <LangSwitch className="w-full [&>button]:flex-1" />
          <button onClick={() => setVoiceOn(!voiceOn)} className="btn btn-ghost w-full">
            {voiceOn ? <Volume2 className="w-5 h-5 text-brand-700" /> : <VolumeX className="w-5 h-5 text-stone-400" />} {voiceOn ? t('voice_on') : t('voice_off')}
          </button>
          <button onClick={askLogout} className="btn btn-ghost w-full text-rose-700"><LogOut className="w-5 h-5" /> {t('logout')}</button>
          <div className="flex items-start gap-2 text-xs text-stone-500"><ShieldCheck className="w-4 h-4 shrink-0 mt-0.5" /> {t('records_only')}</div>
        </div>
      </aside>

      {/* ------------------------------------------------ top bar (phone + tablet) */}
      <header className="lg:hidden sticky top-0 z-30 bg-white/95 backdrop-blur border-b border-stone-200">
        <div className="flex items-center gap-2 px-4 py-2.5 max-w-3xl mx-auto">
          <button onClick={() => nav('home')} className="flex items-center gap-2 min-w-0 flex-1 text-left">
            <div className="w-10 h-10 rounded-xl bg-brand-600 text-white flex items-center justify-center shrink-0"><Store className="w-5 h-5" /></div>
            <div className="min-w-0">
              <div className="font-extrabold leading-tight truncate hidden min-[520px]:block">DukaanSaathi</div>
              <div className="text-base min-[520px]:text-xs font-bold min-[520px]:font-normal text-stone-800 min-[520px]:text-stone-500 truncate leading-tight">{shop}</div>
            </div>
          </button>
          <LangSwitch className="ml-auto" compact />
          <button onClick={() => nav('remind')} className="relative w-11 h-11 rounded-full hover:bg-stone-100 flex items-center justify-center" aria-label={t('nav_remind')}>
            <Bell className={cx('w-6 h-6', page === 'remind' ? 'text-brand-600' : 'text-stone-700')} />
            {dueCount > 0 && <span className="absolute top-1 right-1 min-w-[18px] h-[18px] px-1 rounded-full bg-rose-600 text-white text-[11px] font-bold flex items-center justify-center">{dueCount}</span>}
          </button>
          <button onClick={askLogout} className="w-11 h-11 rounded-full hover:bg-stone-100 flex items-center justify-center" aria-label={t('logout')} title={t('logout')}>
            <LogOut className="w-6 h-6 text-stone-600" />
          </button>
        </div>
      </header>

      {/* ------------------------------------------------ content */}
      <main className="lg:pl-72">
        {health && health.ok === false && (
          <div className="bg-rose-600 text-white px-4 py-2 text-center font-semibold flex items-center justify-center gap-2"><WifiOff className="w-5 h-5" /> {t('net_error')}</div>
        )}
        <div className="max-w-3xl lg:max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 pt-4 pb-32 lg:pb-10">{children}</div>
      </main>

      {/* ------------------------------------------------ bottom bar (phone + tablet) with the big mic in the middle */}
      <nav className="lg:hidden fixed bottom-0 inset-x-0 z-40 bg-white border-t border-stone-200 safe-bottom" aria-label="main">
        <div className="max-w-3xl mx-auto grid grid-cols-5 items-end px-2">
          {[mobileNav[0], mobileNav[1], 'mic', mobileNav[2], mobileNav[3]].map((n) => {
            if (n === 'mic')
              return (
                <div key="mic" className="flex justify-center">
                  <button onClick={() => openAssistant()} aria-label={t('mic_label')}
                    className="-mt-7 w-[72px] h-[72px] rounded-full bg-brand-600 text-white shadow-xl ring-4 ring-white flex items-center justify-center active:scale-95 transition focus:outline-none focus-visible:ring-brand-300">
                    <Mic className="w-9 h-9" />
                  </button>
                </div>
              )
            const Icon = n.icon
            const on = page === n.id
            return (
              <button key={n.id} onClick={() => nav(n.id)} aria-current={on ? 'page' : undefined}
                className={cx('flex flex-col items-center justify-center gap-0.5 min-h-[64px] pt-1 text-[13px] font-bold', on ? 'text-brand-700' : 'text-stone-500')}>
                <span className={cx('px-4 py-1 rounded-full', on && 'bg-brand-100')}><Icon className="w-6 h-6" /></span>
                {t(n.key)}
              </button>
            )
          })}
        </div>
      </nav>
    </div>
  )
}
