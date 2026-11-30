import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react'
import { api, clearToken, getToken, setToken } from './api'
import { t as translate } from './i18n'

const Ctx = createContext(null)
export const useApp = () => useContext(Ctx)

const load = (k, d) => {
  try {
    return localStorage.getItem(k) ?? d
  } catch {
    return d
  }
}
const save = (k, v) => {
  try {
    localStorage.setItem(k, v)
  } catch {}
}

export function AppProvider({ children }) {
  const [lang, setLangState] = useState(load('ds_lang', 'hn'))
  const [voiceOn, setVoiceOnState] = useState(load('ds_voice', '1') === '1')
  const [version, setVersion] = useState(0) // bump -> every page reloads its data
  const [health, setHealth] = useState(null)
  const [toast, setToast] = useState(null)
  const [assistant, setAssistant] = useState({ open: false, n: 0, mode: 'listen', text: '' })
  const [voices, setVoices] = useState([])
  const speakingEnd = useRef(null)
  const [shop, setShop] = useState(null) // the logged-in kirana store
  const [authReady, setAuthReady] = useState(false)

  useEffect(() => {
    if (!getToken()) return setAuthReady(true)
    api.me().then(setShop).catch(() => clearToken()).finally(() => setAuthReady(true))
    const out = () => setShop(null)
    window.addEventListener('ds:logout', out)
    return () => window.removeEventListener('ds:logout', out)
  }, [])
  const signIn = (res) => {
    setToken(res.token)
    setShop(res.shop)
    setVersion((v) => v + 1)
  }
  const signOut = () => {
    clearToken()
    if ('speechSynthesis' in window) window.speechSynthesis.cancel()
    setAssistant({ open: false, n: 0, mode: 'listen', text: '' })
    setShop(null)
  }

  const setLang = (l) => {
    setLangState(l)
    save('ds_lang', l)
    document.documentElement.lang = l === 'en' ? 'en' : 'hi'
  }
  const setVoiceOn = (v) => {
    setVoiceOnState(v)
    save('ds_voice', v ? '1' : '0')
    if (!v && 'speechSynthesis' in window) window.speechSynthesis.cancel()
  }

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth({ ok: false, stt: false }))
    if ('speechSynthesis' in window) {
      const loadVoices = () => setVoices(window.speechSynthesis.getVoices())
      loadVoices()
      window.speechSynthesis.onvoiceschanged = loadVoices
    }
  }, [])

  const refresh = useCallback(() => setVersion((v) => v + 1), [])

  const showToast = useCallback((msg, kind = 'ok') => {
    setToast({ msg, kind, id: Date.now() })
  }, [])
  useEffect(() => {
    if (!toast) return
    const id = setTimeout(() => setToast(null), 3200)
    return () => clearTimeout(id)
  }, [toast])

  // ---- text to speech (browser Speech Synthesis)
  const speak = useCallback(
    (text, onEnd) => {
      speakingEnd.current = null
      if (!voiceOn || !text || !('speechSynthesis' in window)) {
        onEnd && onEnd()
        return
      }
      const synth = window.speechSynthesis
      synth.cancel()
      const u = new SpeechSynthesisUtterance(text)
      const bcp = lang === 'en' ? 'en-IN' : 'hi-IN'
      u.lang = bcp
      const v = voices.find((x) => x.lang.replace('_', '-') === bcp) || voices.find((x) => x.lang.toLowerCase().startsWith(bcp.slice(0, 2)))
      if (v) u.voice = v
      u.rate = 0.92
      let finished = false
      const end = () => {
        if (finished) return
        finished = true
        onEnd && onEnd()
      }
      u.onend = end
      u.onerror = end
      synth.speak(u)
    },
    [voiceOn, lang, voices],
  )
  const stopSpeaking = useCallback(() => {
    if ('speechSynthesis' in window) window.speechSynthesis.cancel()
  }, [])

  const openAssistant = useCallback((opts = {}) => {
    setAssistant((a) => ({ open: true, n: a.n + 1, mode: opts.text ? 'text' : 'listen', text: opts.text || '', auto: !!opts.auto }))
  }, [])
  const closeAssistant = useCallback(() => {
    setAssistant((a) => ({ ...a, open: false }))
    if ('speechSynthesis' in window) window.speechSynthesis.cancel()
  }, [])

  const value = useMemo(
    () => ({
      lang, setLang, voiceOn, setVoiceOn, version, refresh, health, toast, showToast, speak, stopSpeaking,
      shop, authReady, signIn, signOut,
      assistant, openAssistant, closeAssistant, t: (k, v) => translate(lang, k, v),
    }),
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [lang, voiceOn, version, health, toast, assistant, speak, shop, authReady],
  )
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>
}

// tiny data hook: reloads whenever the global version changes
export function useData(fn, deps = []) {
  const { version } = useApp()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const fnRef = useRef(fn)
  fnRef.current = fn
  const reload = useCallback(() => {
    setLoading(true)
    return fnRef
      .current()
      .then((d) => {
        setData(d)
        setError(null)
      })
      .catch((e) => setError(e))
      .finally(() => setLoading(false))
  }, [])
  // eslint-disable-next-line react-hooks/exhaustive-deps
  useEffect(() => { reload() }, [version, ...deps])
  return { data, loading, error, reload }
}
