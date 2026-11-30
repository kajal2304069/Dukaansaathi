import React, { useEffect, useRef, useState } from 'react'
import { ArrowRight, Mic, Pencil, Send, ShieldCheck, Square, Volume2, VolumeX, X } from 'lucide-react'
import { api } from '../api'
import { useApp } from '../context'
import { EXAMPLES, LANGS } from '../i18n'
import { listen, voiceSupport } from '../voice'
import { cx } from '../utils'
import ConfirmCard from './ConfirmCard'
import { Spinner } from './ui'

const uid = () => (window.crypto?.randomUUID ? window.crypto.randomUUID() : `${Date.now()}-${Math.random().toString(16).slice(2)}`)
const VIEW = { ledger: ['udhaar'], stock: ['stock'], summary: ['books', { tab: 'summary' }], reminders: ['remind'] }
const AFTER_SAVE = { udhaar: 'udhaar', repayment: 'udhaar', sale: 'books', expense: 'books', stock_add: 'stock', stock_remove: 'stock', reminder: 'remind' }

export default function Assistant({ nav }) {
  const { lang, setLang, t, assistant, closeAssistant, speak, stopSpeaking, voiceOn, setVoiceOn, health, refresh, showToast } = useApp()
  const [msgs, setMsgs] = useState([])
  const [phase, setPhase] = useState('idle') // idle | listening | transcribing | thinking
  const [level, setLevel] = useState(0)
  const [interim, setInterim] = useState('')
  const [card, setCardState] = useState(null) // the confirmation card that is waiting for yes / no
  const [review, setReview] = useState(null) // low-confidence sentence the user can fix before it is processed
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)

  const ctl = useRef(null)
  const endRef = useRef(null)
  const inputRef = useRef(null)
  const seq = useRef(0)
  // refs so async callbacks (speech ended, server replied) always see the latest values
  const live = useRef({})
  const pendingRef = useRef(null)
  const cardRef = useRef(null)
  const busyRef = useRef(false)
  const setCard = (c) => { cardRef.current = c; setCardState(c) }
  live.current = { lang, voiceOn, health, open: assistant.open }

  const push = (m) => setMsgs((a) => [...a, { id: ++seq.current, ...m }])
  const say = (text, extra = {}) => push({ role: 'bot', text, ...extra })

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' })
  }, [msgs, card, review, phase])

  // ------------------------------------------------------------------ open / close
  useEffect(() => {
    if (!assistant.open) {
      ctl.current?.cancel()
      ctl.current = null
      setPhase('idle')
      setInterim('')
      return
    }
    if (msgs.length === 0) push({ role: 'bot', text: t('welcome_msg'), chips: true })
    if (assistant.mode === 'text') {
      setInput(assistant.text || '')
      if (assistant.auto && assistant.text) submit(assistant.text)
      else setTimeout(() => inputRef.current?.focus(), 80)
    } else startListening()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [assistant.n, assistant.open])

  useEffect(() => {
    if (!assistant.open) return
    const onKey = (e) => e.key === 'Escape' && closeAssistant()
    window.addEventListener('keydown', onKey)
    document.body.style.overflow = 'hidden'
    return () => {
      window.removeEventListener('keydown', onKey)
      document.body.style.overflow = ''
    }
  }, [assistant.open, closeAssistant])

  // ------------------------------------------------------------------ listening
  async function startListening() {
    stopSpeaking()
    ctl.current?.cancel()
    const { lang: L, health: H } = live.current
    const sup = voiceSupport(H)
    if (!sup.any) {
      say(t('mic_unsupported'))
      setTimeout(() => inputRef.current?.focus(), 50)
      return
    }
    setReview(null)
    setInterim('')
    setPhase('listening')
    const c = listen({ lang: L, health: H, onLevel: setLevel, onInterim: setInterim, onPhase: setPhase })
    ctl.current = c
    try {
      const r = await c.done
      if (ctl.current !== c) return // a newer recording replaced this one
      ctl.current = null
      setPhase('idle')
      setInterim('')
      if (r.cancelled) return
      handleHeard(r)
    } catch (e) {
      if (ctl.current !== c) return
      ctl.current = null
      setPhase('idle')
      setInterim('')
      say(e.code === 'denied' ? t('mic_blocked') : e.code === 'unsupported' ? t('mic_unsupported') : t('stt_failed'))
      setTimeout(() => inputRef.current?.focus(), 50)
    }
  }

  function stopListening() {
    ctl.current?.stop()
  }

  function handleHeard(r) {
    const text = (r.text || '').trim()
    if (!text || r.noSpeech) {
      const m = t('no_speech')
      say(m)
      speak(m)
      return
    }
    // Noisy shop? Whisper returns how sure it is. If it is unsure, show the sentence first and let the person fix it.
    const unsure = r.confidence != null && r.confidence < (r.engine === 'whisper' ? 0.45 : 0.5)
    if (unsure || text.length < 3) {
      setReview({ text })
      speak(t('unsure_q'))
      return
    }
    submit(text, { voice: true })
  }

  // ------------------------------------------------------------------ talking to the server
  async function submit(raw, opts = {}) {
    const text = (raw || '').trim()
    if (!text) return
    setReview(null)
    setInput('')
    stopSpeaking()
    push({ role: 'user', text })
    setPhase('thinking')
    try {
      const res = await api.interpret({ text, lang: live.current.lang, pending: pendingRef.current })
      handleResponse(res, text, opts.voice)
    } catch (e) {
      say(t('net_error'))
      showToast(e.message, 'err')
    } finally {
      setPhase((p) => (p === 'thinking' ? 'idle' : p))
    }
  }

  function talkThenListen(res, voice) {
    // read the question aloud, then open the microphone again so the shopkeeper can just say "haan"
    speak(res.speech || res.reply, () => {
      if (voice && live.current.voiceOn && live.current.open) startListening()
    })
  }

  function handleResponse(res, text, voice) {
    switch (res.kind) {
      case 'yes':
        if (cardRef.current) execute(cardRef.current, text)
        break
      case 'cancelled':
        setCard(null)
        pendingRef.current = null
        say(res.reply, { speech: res.speech })
        speak(res.speech || res.reply)
        break
      case 'confirm': {
        const c = { ...res, client_id: uid() }
        setCard(c)
        pendingRef.current = res.pending
        say(res.reply, { speech: res.speech })
        talkThenListen(res, voice)
        break
      }
      case 'clarify':
        setCard(null)
        pendingRef.current = res.pending
        say(res.reply, { speech: res.speech, options: res.options })
        talkThenListen(res, voice)
        break
      case 'answer': {
        setCard(null)
        pendingRef.current = null
        const v = VIEW[res.view]
        const params = res.view === 'ledger' && res.data?.customer_id ? { customerId: res.data.customer_id } : v?.[1]
        say(res.reply, { speech: res.speech, go: v ? [v[0], params] : null })
        speak(res.speech || res.reply)
        break
      }
      default: // unknown – keep any half-finished question alive so they can simply answer again
        say(res.reply, { speech: res.speech, chips: !pendingRef.current })
        talkThenListen(res, voice && !!pendingRef.current)
    }
  }

  async function execute(c, rawText) {
    if (busyRef.current) return
    busyRef.current = true
    setBusy(true)
    stopSpeaking()
    try {
      const res = await api.execute({ intent: c.intent, entities: c.entities, lang: live.current.lang, raw_text: rawText || c.transcript, client_id: c.client_id })
      setCard(null)
      pendingRef.current = null
      const page = AFTER_SAVE[c.intent]
      const params = page === 'udhaar' && res.transaction?.customer_id ? { customerId: res.transaction.customer_id } : undefined
      say(res.reply, { speech: res.speech, saved: true, go: page ? [page, params] : null })
      speak(res.speech || res.reply)
      refresh()
      showToast(t('saved_ok'))
    } catch (e) {
      showToast(e.message, 'err')
      say(e.message)
    } finally {
      busyRef.current = false
      setBusy(false)
    }
  }

  function cancelCard() {
    setCard(null)
    pendingRef.current = null
    const m = t('cancelled_msg')
    say(m)
    speak(m)
  }

  async function correct(entities) {
    setBusy(true)
    try {
      const res = await api.preview({ intent: cardRef.current.intent, entities, lang: live.current.lang })
      handleResponse({ ...res, kind: res.kind }, null, false)
    } catch (e) {
      showToast(e.message, 'err')
    } finally {
      setBusy(false)
    }
  }

  // ------------------------------------------------------------------ render
  if (!assistant.open) return null
  const sup = voiceSupport(health)
  const listening = phase === 'listening'
  const working = phase === 'transcribing' || phase === 'thinking'
  const status = listening
    ? lang === 'hn' ? 'Listening... · Sun raha hoon' : t('listening')
    : phase === 'transcribing' ? t('transcribing') : phase === 'thinking' ? t('thinking') : t('tap_speak')
  const engineLabel = sup.engine === 'whisper' ? 'Whisper' : sup.engine === 'browser' ? 'Browser mic' : 'Text only'

  return (
    <div className="fixed inset-0 z-[60] flex items-end lg:items-stretch justify-center lg:justify-end" role="dialog" aria-modal="true" aria-label={t('assistant')}>
      <div className="absolute inset-0 bg-stone-900/50" onClick={closeAssistant} />
      <section className="relative bg-stone-50 w-full sm:max-w-xl lg:max-w-[470px] h-[94dvh] sm:h-[90dvh] lg:h-full rounded-t-3xl sm:rounded-3xl sm:mb-5 lg:mb-0 lg:rounded-none lg:rounded-l-3xl flex flex-col shadow-2xl animate-rise overflow-hidden">
        {/* header */}
        <header className="flex items-center gap-2 px-4 py-3 bg-white border-b border-stone-200">
          <div className="w-10 h-10 rounded-2xl bg-brand-600 text-white flex items-center justify-center shrink-0">
            <Mic className="w-5 h-5" />
          </div>
          <div className="min-w-0 flex-1">
            <div className="font-bold leading-tight truncate">{t('assistant')}</div>
            <div className="text-xs text-stone-500">{engineLabel}</div>
          </div>
          <div className="hidden min-[400px]:inline-flex bg-stone-100 rounded-xl p-0.5">
            {LANGS.map((l) => (
              <button key={l.id} onClick={() => setLang(l.id)} className={cx('px-2.5 min-h-[36px] rounded-lg text-sm font-semibold', lang === l.id ? 'bg-white shadow text-brand-700' : 'text-stone-500')}>
                {l.id === 'hn' ? 'Hn' : l.id === 'hi' ? 'हिं' : 'En'}
              </button>
            ))}
          </div>
          <button onClick={() => setVoiceOn(!voiceOn)} className="w-11 h-11 rounded-full hover:bg-stone-100 flex items-center justify-center" aria-label={voiceOn ? t('voice_off') : t('voice_on')} title={voiceOn ? t('voice_on') : t('voice_off')}>
            {voiceOn ? <Volume2 className="w-6 h-6 text-brand-700" /> : <VolumeX className="w-6 h-6 text-stone-400" />}
          </button>
          <button onClick={closeAssistant} className="w-11 h-11 rounded-full hover:bg-stone-100 flex items-center justify-center" aria-label={t('close')}>
            <X className="w-6 h-6" />
          </button>
        </header>

        {/* conversation */}
        <div className="flex-1 overflow-y-auto scroll-thin px-4 py-4 space-y-3" aria-live="polite">
          {msgs.map((m) => (
            <Bubble key={m.id} m={m} t={t}
              onEdit={() => { setInput(m.text); setTimeout(() => inputRef.current?.focus(), 30) }}
              onReplay={() => speak(m.speech || m.text)}
              onPick={(v) => submit(v)}
              onGo={(g) => { closeAssistant(); nav(g[0], g[1]) }}
              examples={EXAMPLES[lang] || EXAMPLES.hn}
            />
          ))}

          {review && (
            <div className="card p-4 border-2 border-amber-300 bg-amber-50 animate-rise">
              <div className="font-semibold text-amber-900 mb-2">{t('unsure_q')}</div>
              <input className="input text-lg font-semibold" value={review.text} onChange={(e) => setReview({ text: e.target.value })} aria-label={t('you_said')} />
              <div className="flex gap-2 mt-3">
                <button className="btn btn-green flex-1" onClick={() => submit(review.text, { voice: true })}>{t('yes_correct')}</button>
                <button className="btn btn-ghost flex-1" onClick={startListening}>{t('say_again')}</button>
              </div>
            </div>
          )}

          {card && <ConfirmCard card={card} busy={busy} onYes={() => execute(card)} onNo={cancelCard} onCorrect={correct} />}

          {working && (
            <div className="flex items-center gap-2 text-stone-500 pl-1"><Spinner className="w-5 h-5" /> {status}</div>
          )}
          <div ref={endRef} />
        </div>

        {/* microphone + text fallback */}
        <footer className="bg-white border-t border-stone-200 px-4 pt-3 pb-3 safe-bottom">
          <div className="flex flex-col items-center">
            <button
              onClick={listening ? stopListening : startListening}
              disabled={working}
              aria-label={listening ? t('tap_stop') : t('tap_speak')}
              className={cx(
                'relative rounded-full text-white flex items-center justify-center shadow-lg transition active:scale-95 disabled:opacity-60 focus:outline-none focus-visible:ring-4 focus-visible:ring-brand-300',
                card ? 'w-16 h-16' : 'w-24 h-24',
                listening ? 'bg-rose-600' : 'bg-brand-600',
              )}
            >
              {listening && (
                <>
                  <span className="absolute inset-0 rounded-full bg-rose-500/40 animate-ripple" />
                  <span className="absolute inset-0 rounded-full bg-rose-400/40" style={{ transform: `scale(${1 + level * 0.8})`, transition: 'transform 90ms linear' }} />
                </>
              )}
              <span className="relative">{listening ? <Square className={card ? 'w-6 h-6' : 'w-9 h-9'} fill="currentColor" /> : working ? <Spinner className="w-8 h-8" /> : <Mic className={card ? 'w-8 h-8' : 'w-11 h-11'} />}</span>
            </button>
            <div className="mt-2 font-semibold text-stone-700 text-center min-h-[24px]">{status}</div>
            {listening && <div className="text-sm text-stone-500">{t('tap_stop')}</div>}
            {interim && <div className="text-stone-600 italic text-center mt-1 max-w-full truncate px-2">“{interim}”</div>}
            {!sup.any && <div className="text-sm text-amber-700 bg-amber-50 rounded-xl px-3 py-2 mt-2 text-center">{t('mic_unsupported')}</div>}
          </div>

          <form className="mt-3 flex gap-2" onSubmit={(e) => { e.preventDefault(); submit(input) }}>
            <input ref={inputRef} className="input flex-1" value={input} onChange={(e) => setInput(e.target.value)} placeholder={t('type_placeholder')} enterKeyHint="send" autoComplete="off" />
            <button type="submit" className="btn btn-primary !px-4" disabled={!input.trim() || working} aria-label={t('send')}>
              <Send className="w-5 h-5" />
            </button>
          </form>
          <div className="flex items-center justify-center gap-1.5 text-xs text-stone-400 mt-2">
            <ShieldCheck className="w-4 h-4" /> {t('records_only')}
          </div>
        </footer>
      </section>
    </div>
  )
}

function Bubble({ m, t, onEdit, onReplay, onPick, onGo, examples }) {
  if (m.role === 'user') {
    return (
      <div className="flex justify-end animate-rise">
        <div className="max-w-[88%]">
          <div className="text-xs text-stone-500 text-right mb-1">{t('you_said')}</div>
          <div className="bg-brand-600 text-white rounded-3xl rounded-tr-lg px-4 py-3 text-lg font-medium break-words flex items-start gap-2">
            <span className="flex-1">{m.text}</span>
            <button onClick={onEdit} className="shrink-0 w-9 h-9 -mr-2 -mt-1 rounded-full hover:bg-white/20 flex items-center justify-center" aria-label={t('edit_text')} title={t('edit_text')}>
              <Pencil className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>
    )
  }
  return (
    <div className="flex justify-start animate-rise">
      <div className="max-w-[92%]">
        <div className={cx('rounded-3xl rounded-tl-lg px-4 py-3 text-lg break-words border', m.saved ? 'bg-emerald-50 border-emerald-200 text-emerald-900 font-semibold' : 'bg-white border-stone-200')}>
          <div className="flex items-start gap-2">
            <span className="flex-1 whitespace-pre-line">{m.text}</span>
            <button onClick={onReplay} className="shrink-0 w-9 h-9 -mr-2 -mt-1 rounded-full hover:bg-stone-100 flex items-center justify-center text-stone-500" aria-label="replay">
              <Volume2 className="w-4 h-4" />
            </button>
          </div>
          {m.options?.length > 0 && (
            <div className="flex flex-wrap gap-2 mt-3">
              {m.options.map((o) => (
                <button key={o} onClick={() => onPick(o)} className="btn btn-soft !min-h-[44px] !px-4">{o}</button>
              ))}
            </div>
          )}
          {m.go && (
            <button onClick={() => onGo(m.go)} className="mt-3 inline-flex items-center gap-1.5 text-brand-700 font-semibold text-base">
              {t('open_details')} <ArrowRight className="w-4 h-4" />
            </button>
          )}
        </div>
        {m.chips && (
          <div className="mt-2">
            <div className="text-sm text-stone-500 mb-1.5 pl-1">{t('try_saying')}</div>
            <div className="flex flex-wrap gap-2">
              {examples.map((e) => (
                <button key={e} onClick={() => onPick(e)} className="bg-white border-2 border-stone-200 hover:border-brand-400 rounded-2xl px-3.5 py-2 text-[15px] text-left">{e}</button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
