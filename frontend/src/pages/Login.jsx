import React, { useState } from 'react'
import { Eye, EyeOff, Mic, ShieldCheck, Store } from 'lucide-react'
import { api } from '../api'
import { useApp } from '../context'
import { LANGS } from '../i18n'
import { cx } from '../utils'
import { Field, Spinner } from '../components/ui'

export default function Login() {
  const { t, lang, setLang, signIn, showToast, health } = useApp()
  const [mode, setMode] = useState('login') // login | signup
  const [f, setF] = useState({ shop_name: '', owner_name: '', login_id: '', password: '', sample_data: false })
  const [showPw, setShowPw] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const set = (k) => (e) => setF({ ...f, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })

  async function go(e, body) {
    e && e.preventDefault()
    const data = body || f
    setError('')
    if (!body) {
      if (!data.login_id.trim() || !data.password) return setError(t(mode === 'login' ? 'err_login_fields' : 'err_shop_fields'))
      if (mode === 'signup' && !data.shop_name.trim()) return setError(t('err_shop_fields'))
    }
    setBusy(true)
    try {
      const res = body || mode === 'login' ? await api.login({ login_id: data.login_id, password: data.password }) : await api.signup(data)
      signIn(res)
      showToast(t('welcome_shop', { n: res.shop.name }))
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="min-h-full flex flex-col lg:flex-row bg-stone-50">
      {/* brand panel */}
      <section className="lg:w-1/2 bg-gradient-to-br from-brand-500 via-brand-600 to-brand-700 text-white px-6 pt-8 pb-10 lg:p-14 flex flex-col justify-center relative overflow-hidden">
        <div className="absolute -right-16 -top-16 w-64 h-64 rounded-full bg-white/10" />
        <div className="absolute -left-20 -bottom-24 w-72 h-72 rounded-full bg-white/10" />
        <div className="relative max-w-md mx-auto lg:mx-0 text-center lg:text-left">
          <div className="inline-flex w-20 h-20 lg:w-24 lg:h-24 rounded-full bg-white text-brand-600 items-center justify-center shadow-2xl">
            <Mic className="w-10 h-10 lg:w-12 lg:h-12" strokeWidth={2.2} />
          </div>
          <h1 className="text-4xl lg:text-5xl font-extrabold mt-5 tracking-tight">DukaanSaathi</h1>
          <p className="text-xl lg:text-2xl mt-2 text-white/90 font-medium">{t('login_tag')}</p>
          <p className="mt-5 hidden lg:flex items-start gap-2 text-white/80"><ShieldCheck className="w-5 h-5 shrink-0 mt-0.5" /> {t('shops_private')}</p>
        </div>
      </section>

      {/* form */}
      <section className="lg:w-1/2 flex items-start lg:items-center justify-center px-4 py-6 lg:p-12 -mt-6 lg:mt-0 relative">
        <div className="w-full max-w-md">
          <div className="flex justify-end mb-3">
            <div className="inline-flex bg-stone-200/70 rounded-2xl p-1" role="group" aria-label="language">
              {LANGS.map((l) => (
                <button key={l.id} onClick={() => setLang(l.id)} aria-pressed={lang === l.id}
                  className={cx('px-3 min-h-[40px] rounded-xl text-sm font-bold', lang === l.id ? 'bg-white shadow text-brand-700' : 'text-stone-600')}>{l.label}</button>
              ))}
            </div>
          </div>

          <div className="card p-5 sm:p-7">
            <div className="grid grid-cols-2 gap-1 bg-stone-100 rounded-2xl p-1 mb-5">
              {['login', 'signup'].map((m) => (
                <button key={m} onClick={() => { setMode(m); setError('') }}
                  className={cx('min-h-[48px] rounded-xl font-bold text-lg', mode === m ? 'bg-white shadow text-brand-700' : 'text-stone-500')}>
                  {t(m === 'login' ? 'tab_login' : 'tab_signup')}
                </button>
              ))}
            </div>

            <h2 className="text-2xl font-extrabold mb-4 flex items-center gap-2"><Store className="w-6 h-6 text-brand-600" /> {t(mode === 'login' ? 'login_title' : 'signup_title')}</h2>

            <form onSubmit={go} className="space-y-4">
              {mode === 'signup' && (
                <>
                  <Field label={t('f_shop_name')}><input className="input" value={f.shop_name} onChange={set('shop_name')} autoComplete="organization" placeholder="Sharma Kirana Store" /></Field>
                  <Field label={t('f_owner')}><input className="input" value={f.owner_name} onChange={set('owner_name')} autoComplete="name" /></Field>
                </>
              )}
              <Field label={t('f_login_id')}><input className="input" value={f.login_id} onChange={set('login_id')} autoComplete="username" inputMode="text" autoCapitalize="none" placeholder="98XXXXXXXX" /></Field>
              <Field label={t('f_password')}>
                <div className="relative">
                  <input className="input pr-14" type={showPw ? 'text' : 'password'} value={f.password} onChange={set('password')} autoComplete={mode === 'login' ? 'current-password' : 'new-password'} placeholder={mode === 'signup' ? t('pw_hint') : ''} />
                  <button type="button" onClick={() => setShowPw(!showPw)} className="absolute right-1 top-1/2 -translate-y-1/2 w-12 h-12 flex items-center justify-center text-stone-500" aria-label={showPw ? t('hide_pw') : t('show_pw')}>
                    {showPw ? <EyeOff className="w-6 h-6" /> : <Eye className="w-6 h-6" />}
                  </button>
                </div>
              </Field>
              {mode === 'signup' && (
                <label className="flex items-start gap-3 text-[17px] cursor-pointer min-h-[48px]">
                  <input type="checkbox" className="w-6 h-6 mt-0.5 accent-orange-600" checked={f.sample_data} onChange={set('sample_data')} /> {t('sample_data')}
                </label>
              )}
              {error && <div role="alert" className="bg-rose-50 text-rose-700 border border-rose-200 rounded-2xl px-4 py-3 font-semibold">{error}</div>}
              <button type="submit" className="btn btn-primary w-full !min-h-[60px] text-lg" disabled={busy}>
                {busy && <Spinner className="w-5 h-5" />} {t(mode === 'login' ? 'btn_login' : 'btn_signup')}
              </button>
            </form>

            {health?.demo && mode === 'login' && (
              <button type="button" className="btn btn-soft w-full mt-3" disabled={busy} onClick={() => go(null, { login_id: 'demo', password: 'demo123' })}>
                {t('try_demo')}
              </button>
            )}
          </div>
          <p className="lg:hidden mt-4 text-center text-sm text-stone-500 flex items-center justify-center gap-1.5"><ShieldCheck className="w-4 h-4" /> {t('shops_private')}</p>
        </div>
      </section>
    </div>
  )
}
