// Speech input for shopkeepers in noisy shops.
//
//   1. "whisper"  – record with MediaRecorder, stop automatically when the person stops talking
//                   (simple voice-activity detection), send to the server's faster-whisper.
//   2. "browser"  – the browser's own SpeechRecognition (Chrome / Edge / Safari) when the server
//                   has no Whisper installed.
//   3. none       – the UI falls back to the text box.
import { api } from './api'

const SR = typeof window !== 'undefined' ? window.SpeechRecognition || window.webkitSpeechRecognition : null

let whisperFailed = false // after a server failure we switch to the browser engine for this session

export function voiceSupport(health) {
  const canRecord = typeof window !== 'undefined' && window.isSecureContext && !!navigator.mediaDevices?.getUserMedia && typeof MediaRecorder !== 'undefined'
  const whisper = !!health?.stt && canRecord && !whisperFailed
  const browser = !!SR && (typeof window === 'undefined' || window.isSecureContext)
  return { whisper, browser, canRecord, secure: window.isSecureContext, any: whisper || browser, engine: whisper ? 'whisper' : browser ? 'browser' : 'none' }
}

const err = (code, msg) => Object.assign(new Error(msg || code), { code })

/** Start listening. Returns { stop, cancel, done } – `done` resolves with
 *  { text, confidence (0-1 | null), noSpeech (bool), engine } or rejects with Error.code in
 *  'denied' | 'unsupported' | 'stt'. */
export function listen({ lang, health, onLevel, onInterim, onPhase }) {
  const sup = voiceSupport(health)
  const ctl = { stop: () => {}, cancel: () => {} }
  const done = new Promise((resolve, reject) => {
    if (sup.engine === 'whisper') recordWhisper({ lang, onLevel, onPhase, ctl, resolve, reject })
    else if (sup.engine === 'browser') recognizeBrowser({ lang, onInterim, ctl, resolve, reject })
    else reject(err('unsupported'))
  })
  return { stop: () => ctl.stop(), cancel: () => ctl.cancel(), done }
}

// ------------------------------------------------------------------ browser engine
function recognizeBrowser({ lang, onInterim, ctl, resolve, reject }) {
  const r = new SR()
  r.lang = lang === 'en' ? 'en-IN' : 'hi-IN'
  r.interimResults = true
  r.continuous = false
  r.maxAlternatives = 1
  let text = ''
  let conf = null
  let settled = false
  const finish = (fn) => {
    if (settled) return
    settled = true
    fn()
  }
  r.onresult = (e) => {
    let t = ''
    for (let i = 0; i < e.results.length; i++) {
      t += e.results[i][0].transcript
      if (e.results[i].isFinal) conf = e.results[i][0].confidence || null
    }
    text = t.trim()
    onInterim && onInterim(text)
  }
  r.onerror = (e) => {
    if (e.error === 'no-speech' || e.error === 'aborted') return finish(() => resolve({ text: '', confidence: null, noSpeech: true, engine: 'browser' }))
    if (e.error === 'not-allowed' || e.error === 'service-not-allowed') return finish(() => reject(err('denied')))
    finish(() => reject(err('stt', e.error)))
  }
  r.onend = () => finish(() => resolve({ text, confidence: conf, noSpeech: !text, engine: 'browser' }))
  ctl.stop = () => { try { r.stop() } catch {} }
  ctl.cancel = () => finish(() => { try { r.abort() } catch {}; resolve({ text: '', confidence: null, noSpeech: true, cancelled: true, engine: 'browser' }) })
  try {
    r.start()
  } catch (e) {
    finish(() => reject(err('stt', String(e))))
  }
}

// ------------------------------------------------------------------ whisper engine (server)
function recordWhisper({ lang, onLevel, onPhase, ctl, resolve, reject }) {
  let stream, rec, audioCtx, timer
  let cancelled = false
  const chunks = []
  let heardSpeech = false

  const cleanup = () => {
    clearInterval(timer)
    try { stream && stream.getTracks().forEach((t) => t.stop()) } catch {}
    try { audioCtx && audioCtx.close() } catch {}
    onLevel && onLevel(0)
  }

  navigator.mediaDevices
    .getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 } })
    .then((s) => {
      stream = s
      if (cancelled) return cleanup() // cancelled while the permission prompt was open
      const mime = ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4'].find((m) => MediaRecorder.isTypeSupported(m))
      rec = new MediaRecorder(stream, mime ? { mimeType: mime } : undefined)
      rec.ondataavailable = (e) => e.data && e.data.size && chunks.push(e.data)
      rec.onstop = async () => {
        cleanup()
        if (cancelled) return resolve({ text: '', confidence: null, noSpeech: true, cancelled: true, engine: 'whisper' })
        if (!heardSpeech) return resolve({ text: '', confidence: null, noSpeech: true, engine: 'whisper' })
        const blob = new Blob(chunks, { type: rec.mimeType || 'audio/webm' })
        onPhase && onPhase('transcribing')
        try {
          const r = await api.stt(blob, lang)
          resolve({ text: (r.text || '').trim(), confidence: r.confidence ?? null, noSpeech: !r.text || (r.no_speech ?? 0) > 0.85, engine: 'whisper' })
        } catch (e) {
          if (e.status === 503) whisperFailed = true
          reject(err('stt', e.message))
        }
      }

      // --- voice activity detection: stop ~1.6 s after the person stops talking
      const AC = window.AudioContext || window.webkitAudioContext
      audioCtx = new AC()
      const src = audioCtx.createMediaStreamSource(stream)
      const an = audioCtx.createAnalyser()
      an.fftSize = 1024
      src.connect(an)
      const buf = new Float32Array(an.fftSize)
      const t0 = performance.now()
      let floor = 0, calib = 0, over = 0, lastVoice = 0
      timer = setInterval(() => {
        an.getFloatTimeDomainData(buf)
        let sum = 0
        for (let i = 0; i < buf.length; i++) sum += buf[i] * buf[i]
        const rms = Math.sqrt(sum / buf.length)
        const now = performance.now()
        onLevel && onLevel(Math.min(1, rms * 9))
        if (now - t0 < 450) { // measure the shop's background noise first
          floor = (floor * calib + rms) / (calib + 1)
          calib++
          return
        }
        const thr = Math.max(0.02, floor * 2.6)
        if (rms > thr) {
          over++
          if (over >= 2) { heardSpeech = true; lastVoice = now }
        } else over = 0
        if (heardSpeech && now - lastVoice > 1600) ctl.stop()
        else if (!heardSpeech && now - t0 > 8000) ctl.stop() // nobody spoke
        else if (now - t0 > 20000) ctl.stop()
      }, 80)
      rec.start()
    })
    .catch((e) => {
      cleanup()
      reject(err(e && (e.name === 'NotAllowedError' || e.name === 'SecurityError') ? 'denied' : 'unsupported', e && e.message))
    })

  ctl.stop = () => { try { rec && rec.state !== 'inactive' && rec.stop() } catch {} }
  ctl.cancel = () => {
    cancelled = true
    if (rec && rec.state !== 'inactive') ctl.stop()
    else { cleanup(); resolve({ text: '', confidence: null, noSpeech: true, cancelled: true, engine: 'whisper' }) }
  }
}
