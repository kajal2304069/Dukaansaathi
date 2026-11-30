"""Speech-to-text with faster-whisper (lazy-loaded, optional)."""
from __future__ import annotations

import math
import os
import tempfile
import threading
from typing import List, Optional

from .config import settings

_model = None
_lock = threading.Lock()
_error: Optional[str] = None


def available() -> bool:
    global _error
    try:
        import faster_whisper  # noqa: F401
        return True
    except Exception as exc:  # not installed
        _error = str(exc)
        return False


def _get_model():
    global _model
    with _lock:
        if _model is None:
            from faster_whisper import WhisperModel
            _model = WhisperModel(settings.WHISPER_MODEL, device=settings.WHISPER_DEVICE, compute_type=settings.WHISPER_COMPUTE)
        return _model


def _prompt(lang: str, names: List[str]) -> str:
    """A short example sentence steers Whisper towards shop vocabulary and Hinglish spelling."""
    sample_names = ", ".join(names[:8])
    if lang == "hi":
        return f"रमेश ने 500 रुपये उधार लिए। सीता ने 300 रुपये चुका दिए। 10 किलो चावल स्टॉक में जोड़ो। {sample_names}"
    if lang == "en":
        return f"Ramesh took 500 rupees credit. Sita paid 300 rupees. Add 10 kg rice to stock. {sample_names}"
    return f"Ramesh ne 500 rupaye udhaar liye. Sita ne 300 rupaye chuka diye. 10 kilo chawal stock mein add karo. {sample_names}"


def transcribe(data: bytes, suffix: str, lang: str, names: List[str]) -> dict:
    model = _get_model()
    fd, path = tempfile.mkstemp(suffix=suffix or ".webm")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        language = "en" if lang == "en" else "hi"
        segments, info = model.transcribe(
            path,
            language=language,
            beam_size=5,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 400},
            initial_prompt=_prompt(lang, names),
            condition_on_previous_text=False,
            temperature=[0.0, 0.2, 0.4],
            no_speech_threshold=0.6,
        )
        segs = list(segments)
        text = " ".join(s.text.strip() for s in segs).strip()
        if segs:
            conf = math.exp(sum(s.avg_logprob for s in segs) / len(segs))
            no_speech = max(s.no_speech_prob for s in segs)
        else:
            conf, no_speech = 0.0, 1.0
        return {"text": text, "language": info.language, "confidence": round(conf, 3), "no_speech": round(no_speech, 3)}
    finally:
        try:
            os.remove(path)
        except OSError:
            pass
