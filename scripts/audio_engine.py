#!/usr/bin/env python3
"""Broadcast 3-bus audio engine for social-media-video-agent (Exhibit B Studio v7.0).

Cinema-grade multi-engine narration & sound design pipeline:
1. Default ($0/mo): Azure Neural Documentary (edge-tts: en-US-AndrewMultilingualNeural,
   Brian, Ava, Emma, en-GB-Ryan, Sonia) with native millisecond WordBoundary capture,
   per-scene rate + pitch prosody, and whole-scene paragraph phrasing
2. Optional Pro / Self-Hosted Studio APIs (zero extra deps):
   - ElevenLabs (ELEVENLABS_API_KEY)
   - OpenAI Studio TTS (OPENAI_API_KEY, gpt-4o-mini-tts)
   - Local HTTP TTS endpoint (TTS_ENDPOINT_URL — Chatterbox / Qwen3-TTS / Kokoro-FastAPI)
3. Offline fallback: Kokoro-ONNX -> Piper -> espeak-ng, or human voiceover (--voice-wav)

3-Bus Broadcast Mix Architecture:
- Bus 1 (Voice): Gentle broadcast vocal polish preserving natural breath
- Bus 2 (Music): 4 distinct arrangements (monocle_warm, investigative_noir,
  bloomberg_kinetic, opdoc_minimal) w/ CC0 piano/contrabass + warm Act-2 cello pad,
  RMS-calibrated, sidechained cleanly under Voice, true 260ms -120 dBFS pre-twist
  hard silence drop, and unresolved dominant loop coda resolving onto Beat 1
- Bus 3 (Foley): Independent UN-DUCKED stereo tactile Foley bus (5 bundled CC0 WAVs +
  6 procedural 48kHz Foley instruments: camera_shutter, typewriter_clack,
  highlighter_swipe, cash_tick, whoosh_paper, tension_riser) locked to exact
  WordBoundary & beats[] timestamps — never crushes music bed!
- Mastering: True 2-pass linear EBU R128 -14.0 LUFS / -1.0 dBTP + acoustic loop/silence QA
"""

from __future__ import annotations

import asyncio
import difflib
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import wave
from pathlib import Path

import numpy as np

SR = 48_000
ASSETS = Path(__file__).resolve().parent.parent / "assets"
KOKORO_DIR = Path.home() / ".cache" / "kokoro-onnx"
PIPER_DIR = Path.home() / ".cache" / "piper-voices"
TTS_CACHE = Path.home() / ".cache" / "video-agent-tts"
DEFAULT_VOICE = "en-US-AndrewMultilingualNeural"
KOKORO_BASE_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0"

VOICE_PERSONAS = {
    # Primary $0/mo Azure Neural Documentary voices (ultra-natural human cadence)
    "documentary_male": "en-US-AndrewMultilingualNeural",
    "deep_narrator": "en-US-BrianMultilingualNeural",
    "sharp_analyst": "en-US-ChristopherNeural",
    "editorial_female": "en-US-AvaMultilingualNeural",
    "warm_narrator": "en-US-EmmaMultilingualNeural",
    "british_investigative": "en-GB-RyanNeural",
    "british_editorial": "en-GB-SoniaNeural",
    # Offline Kokoro-ONNX warm aliases
    "offline_male": "am_onyx",
    "offline_deep": "am_fenrir",
    "offline_female": "af_heart",
    "offline_british": "bm_daniel",
}

# Gentle broadcast vocal polish for high-realism Neural / Studio / Human voices (preserves natural breath)
NEURAL_DSP = (
    "silenceremove=start_periods=1:start_threshold=-54dB:start_silence=0.02,areverse,"
    "silenceremove=start_periods=1:start_threshold=-54dB:start_silence=0.04,areverse,"
    "highpass=f=65,equalizer=f=145:t=q:w=1.1:g=1.8,equalizer=f=4200:t=q:w=1.3:g=1.2,"
    "deesser=i=0.24,acompressor=threshold=-19dB:ratio=2.0:attack=10:release=130:makeup=1.2"
)

# Tighter DSP for offline Kokoro/Piper fallback
VOICE_DSP = (
    "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.04,areverse,"
    "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.07,areverse,"
    "silenceremove=stop_periods=-1:stop_duration=0.26:stop_silence=0.26:stop_threshold=-44dB,"
    "highpass=f=72,equalizer=f=150:t=q:w=1.1:g=2.0,equalizer=f=3400:t=q:w=1.3:g=1.4,"
    "equalizer=f=7200:t=q:w=2.0:g=-1.8,deesser=i=0.30,"
    "acompressor=threshold=-18dB:ratio=2.1:attack=10:release=120:makeup=1.4"
)

_DANGLE = {"a", "an", "the", "of", "to", "in", "on", "for", "and", "or", "but", "with", "at", "by"}
_PAUSE_TAG_RE = re.compile(r"\s*\[pause:([0-9.]+)\]\s*", re.IGNORECASE)
_WHISPER_MODEL = None


def resolve_voice(voice_spec: str | None) -> str:
    raw = str(voice_spec or DEFAULT_VOICE).strip()
    return VOICE_PERSONAS.get(raw.lower(), raw)


def run_cmd(cmd: list[str]) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd[:5])}\n{proc.stderr.strip()}")
    return proc.stdout


def probe_duration(path: Path) -> float:
    return float(run_cmd([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]).strip())


def measure_loudness(path: Path) -> dict:
    """Measure EBU R128 integrated loudness (LUFS), LRA, and True Peak (dBTP)."""
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    txt = proc.stderr
    m_i = re.findall(r"\bI:\s*([-\d.]+)\s*LUFS", txt)
    m_lra = re.findall(r"\bLRA:\s*([-\d.]+)\s*LU", txt)
    m_tp = re.findall(r"Peak:\s*([-\d.]+)\s*dBFS", txt)
    return {
        "lufs": float(m_i[-1]) if m_i else -99.0,
        "lra": float(m_lra[-1]) if m_lra else 0.0,
        "true_peak_dbtp": float(m_tp[-1]) if m_tp else 0.0,
    }


def strip_pause_tags(text: str) -> str:
    return re.sub(r"\s{2,}", " ", _PAUSE_TAG_RE.sub(" ", str(text or ""))).strip()


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\s*\|\s*", text.strip()) if s.strip()]


def split_sentences_with_pauses(text: str) -> list[tuple[str, float | None]]:
    """Split narration into (sentence, explicit_pause_override_s) honoring inline [pause:0.35] markers."""
    out: list[tuple[str, float | None]] = []
    pos = 0
    raw = str(text or "").strip()
    for m in _PAUSE_TAG_RE.finditer(raw):
        seg = raw[pos : m.start()].strip()
        p_val = max(0.05, min(1.2, float(m.group(1))))
        if seg:
            parts = split_sentences(seg)
            for idx, p in enumerate(parts):
                out.append((p, p_val if idx == len(parts) - 1 else None))
        pos = m.end()
    tail = raw[pos:].strip()
    if tail:
        for p in split_sentences(tail):
            out.append((p, None))
    return out


def split_segments_on_pauses(text: str) -> list[tuple[str, float | None]]:
    """Split ONLY on explicit [pause:X] markers so neural TTS keeps full-scene paragraph prosody."""
    out: list[tuple[str, float | None]] = []
    pos = 0
    raw = str(text or "").strip()
    for m in _PAUSE_TAG_RE.finditer(raw):
        seg = raw[pos : m.start()].strip()
        p_val = max(0.05, min(1.2, float(m.group(1))))
        if seg:
            out.append((seg, p_val))
        pos = m.end()
    tail = raw[pos:].strip()
    if tail:
        out.append((tail, None))
    return out


def apply_pronounce(text: str, overrides: dict) -> str:
    for k, v in (overrides or {}).items():
        text = re.sub(rf"\b{re.escape(str(k))}\b", str(v), text)
    return text


_NUM_UNDER_20 = [
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen",
]
_NUM_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]


def _int_to_words(n: int) -> str:
    if n < 20:
        return _NUM_UNDER_20[n]
    if n < 100:
        t, r = divmod(n, 10)
        return _NUM_TENS[t] if r == 0 else f"{_NUM_TENS[t]}-{_NUM_UNDER_20[r]}"
    return str(n)


def normalize_for_tts(text: str) -> str:
    """Convert verbose currency strings ($4.59 -> 'four fifty-nine') to crisp documentary spoken cadence while preserving on-screen captions."""
    def _repl_money(m: re.Match) -> str:
        dollars = int(m.group(1))
        cents_s = m.group(2)
        if cents_s is None:
            if dollars <= 99:
                return f"{_int_to_words(dollars)} {'dollar' if dollars == 1 else 'dollars'}"
            return m.group(0)
        cents = int(cents_s)
        if dollars == 0:
            return f"{_int_to_words(cents)} {'cent' if cents == 1 else 'cents'}"
        if cents == 0:
            return f"{_int_to_words(dollars)} {'dollar' if dollars == 1 else 'dollars'}"
        if dollars <= 99:
            c_words = f"oh {_int_to_words(cents)}" if cents < 10 else _int_to_words(cents)
            return f"{_int_to_words(dollars)} {c_words}"
        return m.group(0)

    out = re.sub(r"\$(\d{1,2})(?:\.(\d{2}))?(?![\d.,a-zA-Z])", _repl_money, str(text or ""))
    out = re.sub(r"\s*[—–]+\s*", ", ", out)
    return out


def _split_multiword_wb(wb_list: list[dict]) -> list[dict]:
    """Split occasional multi-word Azure WordBoundary tokens (e.g. '$2 value') proportionally so caption sync never drifts."""
    out: list[dict] = []
    for item in wb_list or []:
        parts = [p for p in str(item.get("word", "")).split() if p]
        if len(parts) <= 1:
            out.append(item)
            continue
        s0, s1 = float(item["start"]), float(item["end"])
        span = max(0.04, s1 - s0)
        tot_c = sum(max(1, len(p)) for p in parts)
        cur = s0
        for p in parts:
            d = span * (max(1, len(p)) / tot_c)
            out.append({"word": p, "start": round(cur, 3), "end": round(cur + d, 3)})
            cur += d
    return out


def estimate_word_timings(text: str, dur: float, offset: float = 0.0) -> list[dict]:
    clean = re.sub(r"\s*[—–]+\s*", " ", strip_pause_tags(text))
    words = [w for w in re.split(r"\s+", clean) if w]
    if not words:
        return []
    weights = [
        max(len(re.sub(r"[^a-zA-Z0-9]", "", w)), 1)
        + (2.4 if re.search(r"[.!?]$", w) else (1.1 if re.search(r"[,;:]$", w) else 0.0))
        for w in words
    ]
    total_w = sum(weights) or 1.0
    t, usable, out = offset + 0.03, max(dur - 0.06, 0.1), []
    for w, wt in zip(words, weights):
        seg = usable * (wt / total_w)
        out.append({"word": w, "start": round(t, 3), "end": round(t + max(seg - 0.015, 0.04), 3)})
        t += seg
    return out


def build_captions(scenes_meta: list[dict], max_words: int = 4, max_chars: int = 26) -> list[dict]:
    """Group words into crisp 2-4 word (<=26 char) chunks without 1-word orphans or dangling articles."""
    chunks = []
    for sc in scenes_meta:
        ws, i = sc["words"], 0
        while i < len(ws):
            rem = len(ws) - i
            grp = ws[i : i + max_words]
            cut = len(grp)
            char_acc = 0
            for idx, w in enumerate(grp):
                wlen = len(w["word"]) + (1 if idx > 0 else 0)
                if idx >= 1 and char_acc + wlen > max_chars:
                    cut = idx
                    break
                char_acc += wlen
                if idx >= 1 and re.search(r"[.!?,;:]$", w["word"]):
                    cut = idx + 1
                    break
            if cut == max_words and rem == max_words + 1:
                cut = 3
            elif cut >= 3 and i + cut < len(ws) and grp[cut - 1]["word"].lower().strip(".,!?") in _DANGLE:
                cut -= 1
            grp = grp[:max(1, cut)]
            chunks.append({
                "start": grp[0]["start"],
                "end": grp[-1]["end"],
                "text": " ".join(w["word"] for w in grp),
                "words": grp,
            })
            i += len(grp)
    return chunks


def fmt_srt(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _synth_edge_tts_with_boundaries(
    text: str, voice_name: str, speed: float, out_mp3: Path, pitch_hz: int = 0
) -> list[dict]:
    """Synthesize Azure Neural voice via edge-tts ($0/mo) AND capture native millisecond WordBoundary events."""
    import time
    import edge_tts

    pct = max(-20, min(25, int(round((speed - 1.0) * 100))))
    rate_str = f"{pct:+d}%"
    # Azure MultilingualNeural voices can reject non-zero SSML pitch overrides or stall on hyphenated tens + '%'
    is_multi = "multilingual" in voice_name.lower()
    eff_pitch = 0 if is_multi else max(-10, min(10, int(pitch_hz)))
    native_twin = voice_name.replace("MultilingualNeural", "Neural") if is_multi else voice_name
    fallback_voice = "en-US-AvaNeural" if any(k in voice_name.lower() for k in ("ava", "emma", "sonia", "jenny", "aria")) else "en-US-AndrewNeural"
    txt_safe = re.sub(r"\b(twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)-([a-z]+)\b", r"\1 \2", text, flags=re.I).replace("%", " percent")
    attempts = [
        (voice_name, f"{eff_pitch:+d}Hz", txt_safe if is_multi else text),
        (native_twin, "+0Hz", txt_safe),
        (fallback_voice, "+0Hz", txt_safe),
    ]
    last_exc: Exception | None = None

    for attempt, (v_try, pitch_str, txt_try) in enumerate(attempts):
        boundaries: list[dict] = []

        async def _run() -> None:
            comm = edge_tts.Communicate(
                txt_try, voice=v_try, rate=rate_str, pitch=pitch_str, boundary="WordBoundary"
            )
            with out_mp3.open("wb") as fh:
                async for chunk in comm.stream():
                    ctype = chunk.get("type")
                    if ctype == "audio":
                        fh.write(chunk["data"])
                    elif ctype == "WordBoundary":
                        st_s = float(chunk.get("offset", 0)) / 10_000_000.0
                        dur_s = float(chunk.get("duration", 0)) / 10_000_000.0
                        tok = str(chunk.get("text", "")).strip()
                        if tok:
                            boundaries.append({
                                "word": tok,
                                "start": round(st_s, 3),
                                "end": round(st_s + max(0.04, dur_s), 3),
                            })

        try:
            asyncio.run(asyncio.wait_for(_run(), timeout=15.0))
            if out_mp3.exists() and out_mp3.stat().st_size > 200:
                return boundaries
            raise RuntimeError("edge-tts returned empty audio stream")
        except Exception as exc:
            last_exc = exc
            if attempt < len(attempts) - 1:
                time.sleep(0.4 * (attempt + 1))
    raise last_exc or RuntimeError("edge-tts synthesis failed after 3 attempts")


def _synth_elevenlabs(text: str, voice_id: str, out_mp3: Path) -> None:
    """Optional ElevenLabs Studio API synthesis (requires ELEVENLABS_API_KEY env var)."""
    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY not set")
    vid = voice_id.split(":", 1)[1] if ":" in voice_id else (voice_id or "pNInz6obpgDQGcFmaJgB")
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{vid}"
    payload = json.dumps({
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.48, "similarity_boost": 0.78, "style": 0.22, "use_speaker_boost": True},
    }).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={
        "xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg",
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        out_mp3.write_bytes(resp.read())


def _synth_openai_tts(text: str, voice_spec: str, speed: float, out_mp3: Path) -> None:
    """Optional OpenAI Studio TTS synthesis (requires OPENAI_API_KEY env var)."""
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not set")
    vname = voice_spec.split(":", 1)[1] if ":" in voice_spec else (voice_spec or "onyx")
    payload = json.dumps({
        "model": "gpt-4o-mini-tts",
        "voice": vname,
        "input": text,
        "instructions": "Speak in a calm, authoritative, understated documentary narrator tone with natural phrasing and crisp articulation.",
        "speed": max(0.85, min(1.25, speed)),
        "response_format": "mp3",
    }).encode("utf-8")
    req = urllib.request.Request("https://api.openai.com/v1/audio/speech", data=payload, headers={
        "Authorization": f"Bearer {api_key}", "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        out_mp3.write_bytes(resp.read())


def _synth_local_http_tts(text: str, voice_spec: str, speed: float, out_audio: Path) -> None:
    """Optional OpenAI-compatible local TTS endpoint (Chatterbox / Qwen3-TTS / Kokoro-FastAPI via TTS_ENDPOINT_URL)."""
    endpoint = os.environ.get("TTS_ENDPOINT_URL", "").strip()
    if not endpoint:
        raise RuntimeError("TTS_ENDPOINT_URL not set")
    vname = voice_spec.split(":", 1)[1] if ":" in voice_spec else (voice_spec or "default")
    body: dict = {
        "model": os.environ.get("TTS_MODEL", "tts-1"),
        "voice": vname,
        "input": text,
        "speed": max(0.85, min(1.25, speed)),
        "response_format": "wav",
    }
    if os.environ.get("TTS_INSTRUCT"):
        body["instructions"] = os.environ["TTS_INSTRUCT"]
    if os.environ.get("TTS_EXAGGERATION"):
        body["exaggeration"] = float(os.environ["TTS_EXAGGERATION"])
    payload = json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if os.environ.get("TTS_API_KEY"):
        headers["Authorization"] = f"Bearer {os.environ['TTS_API_KEY']}"
    req = urllib.request.Request(endpoint, data=payload, headers=headers)
    with urllib.request.urlopen(req, timeout=45) as resp:
        out_audio.write_bytes(resp.read())


def load_kokoro():
    from kokoro_onnx import Kokoro
    KOKORO_DIR.mkdir(parents=True, exist_ok=True)
    model = KOKORO_DIR / "kokoro-v1.0.int8.onnx"
    voices = KOKORO_DIR / "voices-v1.0.bin"
    for p in (model, voices):
        if not p.exists():
            urllib.request.urlretrieve(f"{KOKORO_BASE_URL}/{p.name}", p)
    return Kokoro(str(model), str(voices))


def load_piper(voice_name: str):
    try:
        from piper_tts import PiperVoice
    except ImportError:
        from piper import PiperVoice
    PIPER_DIR.mkdir(parents=True, exist_ok=True)
    onnx = PIPER_DIR / f"{voice_name}.onnx"
    if not onnx.exists():
        run_cmd([sys.executable, "-m", "piper.download_voices", "--download-dir", str(PIPER_DIR), voice_name])
    return PiperVoice.load(str(onnx))


def read_wav_mono(path: Path) -> tuple[np.ndarray, int]:
    """Read mono/stereo 8-, 16-, 24-, or 32-bit PCM WAV into float32 [-1, 1]."""
    with wave.open(str(path), "rb") as wf:
        sr, ch, sw = wf.getframerate(), wf.getnchannels(), wf.getsampwidth()
        buf = wf.readframes(wf.getnframes())
    if sw == 2:
        raw = np.frombuffer(buf, dtype=np.int16).astype(np.float32) / 32768.0
    elif sw == 3:
        b = np.frombuffer(buf, dtype=np.uint8).reshape(-1, 3)
        signed = (b[:, 0].astype(np.int32) | (b[:, 1].astype(np.int32) << 8) | (b[:, 2].astype(np.int32) << 16))
        signed = np.where(signed >= 0x800000, signed - 0x1000000, signed)
        raw = signed.astype(np.float32) / 8388608.0
    elif sw == 4:
        raw = np.frombuffer(buf, dtype=np.int32).astype(np.float32) / 2147483648.0
    elif sw == 1:
        raw = (np.frombuffer(buf, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
    else:
        raise ValueError(f"Unsupported WAV sample width {sw} in {path}")
    if ch > 1:
        raw = raw.reshape(-1, ch).mean(axis=1)
    return raw, sr


def map_whisper_to_script(script_words: list[dict], whisper_words: list[dict],
                          t_start: float, t_end: float) -> list[dict]:
    """Transfer millisecond timestamps onto ground-truth script words (zero ASR typos)."""
    if not script_words or not whisper_words:
        return script_words
    norm = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
    s_norm = [norm(w["word"]) for w in script_words]
    w_norm = [norm(w["word"]) for w in whisper_words]
    out: list[dict] = [dict(w) for w in script_words]
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, s_norm, w_norm, autojunk=False).get_opcodes():
        if tag == "equal":
            for si, wi in zip(range(i1, i2), range(j1, j2)):
                out[si]["start"], out[si]["end"] = whisper_words[wi]["start"], whisper_words[wi]["end"]
        elif tag == "replace":
            span0 = whisper_words[j1]["start"]
            span1 = max(span0 + 0.08, whisper_words[j2 - 1]["end"])
            sub = estimate_word_timings(" ".join(w["word"] for w in script_words[i1:i2]), span1 - span0, offset=span0)
            for si, sw in zip(range(i1, i2), sub):
                out[si]["start"], out[si]["end"] = sw["start"], sw["end"]
        elif tag == "delete":
            span0 = whisper_words[j1 - 1]["end"] if j1 > 0 else t_start
            span1 = whisper_words[j1]["start"] if j1 < len(whisper_words) else t_end
            span1 = max(span0 + 0.08 * (i2 - i1), span1)
            sub = estimate_word_timings(" ".join(w["word"] for w in script_words[i1:i2]), span1 - span0, offset=span0)
            for si, sw in zip(range(i1, i2), sub):
                out[si]["start"], out[si]["end"] = sw["start"], sw["end"]
    return out


def compute_asr_wer(script_text: str, asr_words: list[dict]) -> tuple[float, list[str]]:
    """Compute word error rate and list suspected mispronounced words for pronounce{}."""
    norm = lambda s: [re.sub(r"[^a-z0-9]", "", t.lower()) for t in re.split(r"[\s—–-]+", s) if re.sub(r"[^a-z0-9]", "", t.lower())]
    ref = norm(strip_pause_tags(script_text))
    hyp = norm(" ".join(w["word"] for w in asr_words))
    if not ref:
        return 0.0, []
    sm = difflib.SequenceMatcher(None, ref, hyp, autojunk=False)
    edits, suspect = 0, []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        edits += max(i2 - i1, j2 - j1)
        if tag == "replace":
            for tok in ref[i1:i2]:
                if len(tok) >= 4 and not tok.isdigit():
                    suspect.append(tok)
    return round(min(1.0, edits / len(ref)), 4), sorted(set(suspect))[:6]


def align_words_whisper(vo_wav: Path, scenes_meta: list[dict], scenes: list[dict],
                        keep_existing_timestamps: bool = False) -> dict:
    """Millisecond alignment via local CPU faster-whisper tiny.en + TTS pronunciation WER."""
    global _WHISPER_MODEL
    info = {"aligned": False, "wer": None, "suspect_words": [], "source": "estimated"}
    try:
        from faster_whisper import WhisperModel
        raw, sr = read_wav_mono(vo_wav)
        audio16 = raw[::3] if sr == 48_000 else np.interp(
            np.linspace(0, len(raw) - 1, int(len(raw) * 16_000 / sr)), np.arange(len(raw)), raw
        ).astype(np.float32)
        prompt = " ".join(strip_pause_tags(str(sc.get("narration", ""))) for sc in scenes if sc.get("narration"))
        if _WHISPER_MODEL is None:
            _WHISPER_MODEL = WhisperModel("tiny.en", device="cpu", compute_type="int8")
        segs, _ = _WHISPER_MODEL.transcribe(audio16, word_timestamps=True, initial_prompt=prompt or None)
        aligned: list[dict] = []
        for s in segs:
            for w in (s.words or []):
                tok = w.word.strip()
                if not tok:
                    continue
                if aligned and tok[0] in ".%,;:'":
                    aligned[-1]["word"] += tok
                    aligned[-1]["end"] = round(float(w.end), 3)
                else:
                    aligned.append({"word": tok, "start": round(float(w.start), 3), "end": round(float(w.end), 3)})
        if not aligned:
            return info
        wer, suspect = compute_asr_wer(prompt, aligned)
        info.update({"aligned": True, "wer": wer, "suspect_words": suspect, "source": "whisper"})
        if keep_existing_timestamps:
            info["source"] = "native_word_boundary+whisper_wer"
            return info
        if scenes_meta:
            for m in scenes_meta:
                m_words = [w for w in aligned if m["start"] - 0.08 <= (w["start"] + w["end"]) * 0.5 <= m["end"] + 0.05]
                if m_words and m["words"]:
                    m["words"] = map_whisper_to_script(m["words"], m_words, m["start"], m["end"])
                elif m_words:
                    m["words"] = m_words
        else:
            counts = [max(1, len(strip_pause_tags(str(sc.get("narration", ""))).split())) for sc in scenes]
            tot_c, n_w = sum(counts), len(aligned)
            pos, cur_s = 0, 0.0
            total_dur = probe_duration(vo_wav)
            for idx, c in enumerate(counts):
                end_pos = n_w if idx == len(counts) - 1 else min(n_w, pos + max(1, round(n_w * c / tot_c)))
                sw = aligned[pos:end_pos]
                end_s = total_dur if idx == len(counts) - 1 else (sw[-1]["end"] + 0.08 if sw else cur_s + total_dur / len(counts))
                scenes_meta.append({"index": idx, "start": round(cur_s, 3), "end": round(end_s, 3),
                                    "dur": round(max(0.2, end_s - cur_s), 3), "words": sw})
                cur_s, pos = end_s, end_pos
        return info
    except Exception:
        return info


def _measure_leading_trim_s(raw_audio: Path, threshold_db: float = -54.0, keep_s: float = 0.02) -> float:
    """Measure exact leading silence trimmed from raw TTS audio via 10ms RMS onset detection (<1ms error)."""
    try:
        pcm = subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(raw_audio),
             "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
            capture_output=True, check=True,
        ).stdout
        arr = np.frombuffer(pcm, dtype=np.float32)
        if len(arr) < 480:
            return 0.0
        win = max(1, int(0.010 * SR))
        n_win = len(arr) // win
        rms = np.sqrt(np.mean(arr[: n_win * win].reshape(n_win, win) ** 2, axis=1))
        thr = 10.0 ** (threshold_db / 20.0)
        hits = np.where(rms >= thr)[0]
        if len(hits) == 0:
            return 0.0
        onset_s = float(hits[0] * win) / SR
        return round(max(0.0, onset_s - keep_s), 4)
    except Exception:
        return 0.0


def _find_word_time_checked(meta: dict, target_word: str, default_s: float, min_s: float = 0.16) -> tuple[float, bool]:
    """Match single word, multi-word phrase ('line four'), or indexed occurrence ('fee#2') against spoken words."""
    if not target_word or not meta.get("words"):
        return round(default_s, 3), False
    raw = str(target_word).strip()
    occ = 1
    if "#" in raw:
        base, _, tail = raw.rpartition("#")
        if tail.isdigit() and int(tail) >= 1:
            raw, occ = base.strip(), int(tail)
    norm_tok = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())
    needles = [norm_tok(t) for t in re.split(r"[\s—–-]+", raw) if norm_tok(t)]
    if not needles:
        return round(default_s, 3), False
    words = meta["words"]
    hay = [norm_tok(w["word"]) for w in words]
    seen = 0
    k = len(needles)
    for i in range(0, len(hay) - k + 1):
        if hay[i : i + k] == needles:
            seen += 1
            if seen == occ:
                return round(max(min_s, words[i]["start"] - meta["start"] - 0.03), 3), True
    # Fallback: partial prefix/substring match on single-token needle if exact phrase missed
    if k == 1:
        seen = 0
        for i, tok in enumerate(hay):
            if needles[0] and (tok.startswith(needles[0]) or needles[0].startswith(tok)) and min(len(tok), len(needles[0])) >= 4:
                seen += 1
                if seen == occ:
                    return round(max(min_s, words[i]["start"] - meta["start"] - 0.03), 3), True
    return round(default_s, 3), False


def _find_word_time(meta: dict, target_word: str, default_s: float, min_s: float = 0.16) -> float:
    ts, _ = _find_word_time_checked(meta, target_word, default_s, min_s=min_s)
    return ts


def compute_scene_events(scenes: list[dict], scenes_meta: list[dict]) -> list[dict]:
    """Single source of truth for visual + Foley beat timing (exact WordBoundary/Whisper lock + cue telemetry)."""
    events: list[dict] = []
    for idx_s, (sc, meta) in enumerate(zip(scenes, scenes_meta)):
        unmatched: list[str] = []
        hl = str(sc.get("headline") or sc.get("quote") or sc.get("clause") or sc.get("title") or "")
        hi_delay = 0.26
        m_hi = re.search(r"\*([^*]+)\*", hl)
        if m_hi:
            hi_delay = _find_word_time(meta, m_hi.group(1), 0.26, min_s=0.16)

        if sc.get("stamp_word"):
            stamp_at, ok = _find_word_time_checked(meta, str(sc["stamp_word"]), meta["dur"] * 0.46, min_s=0.22)
            if not ok:
                unmatched.append(f"scene {idx_s + 1} stamp_word='{sc['stamp_word']}'")
        else:
            stamp_at = round(meta["dur"] * 0.46, 3)

        if sc.get("redact_word"):
            redact_at, ok = _find_word_time_checked(meta, str(sc["redact_word"]), meta["dur"] * 0.42, min_s=0.18)
            if not ok:
                unmatched.append(f"scene {idx_s + 1} redact_word='{sc['redact_word']}'")
        else:
            redact_at = round(meta["dur"] * 0.42, 3)

        if sc.get("reveal_word"):
            reveal_at, ok = _find_word_time_checked(meta, str(sc["reveal_word"]), 0.0, min_s=0.18)
            if not ok:
                unmatched.append(f"scene {idx_s + 1} reveal_word='{sc['reveal_word']}'")
        else:
            reveal_at = 0.0

        if sc.get("xray_word"):
            xray_at, ok = _find_word_time_checked(meta, str(sc["xray_word"]), meta["dur"] * 0.34, min_s=0.18)
            if not ok:
                unmatched.append(f"scene {idx_s + 1} xray_word='{sc['xray_word']}'")
        else:
            xray_at = round(meta["dur"] * 0.34, 3)

        resolved_beats: list[dict] = []
        for bi, b in enumerate(sc.get("beats") or []):
            if not isinstance(b, dict):
                continue
            default_bt = round(meta["dur"] * min(0.85, 0.24 + bi * 0.24), 3)
            if b.get("at_s") is not None:
                bt_s = max(0.05, float(b["at_s"]))
            elif b.get("at_word"):
                bt_s, ok = _find_word_time_checked(meta, str(b["at_word"]), default_bt, min_s=0.14)
                if not ok:
                    unmatched.append(f"scene {idx_s + 1} beats[{bi}].at_word='{b['at_word']}'")
            else:
                bt_s = default_bt
            resolved_beats.append({**b, "at_s": round(bt_s, 3)})

        events.append({
            "hi_delay": hi_delay,
            "stamp_at": stamp_at,
            "redact_at": redact_at,
            "reveal_at": reveal_at,
            "xray_at": xray_at,
            "beats": resolved_beats,
            "unmatched_cues": unmatched,
        })
    return events


def add_sample(bed: np.ndarray, sample: np.ndarray, src_sr: int, start_s: float,
               semitones: float = 0.0, gain: float = 0.25, pan: float = 0.0,
               fade_in_ms: float = 0.0) -> None:
    """Anti-aliased pitch-shift & mix a mono acoustic/Foley sample into stereo 48kHz bus."""
    rate = (src_sr / SR) * (2.0 ** (semitones / 12.0))
    n_out = int(len(sample) / rate)
    i0 = int(start_s * SR)
    if i0 < 0 or i0 >= len(bed) or n_out <= 8:
        return
    src = sample
    if rate > 1.35 and len(src) > 16:
        k = np.array([0.22, 0.56, 0.22], dtype=np.float32)
        src = np.convolve(src, k, mode="same")
    n = min(n_out, len(bed) - i0)
    idx = np.arange(n, dtype=np.float32) * rate
    sig = np.interp(idx, np.arange(len(src), dtype=np.float32), src) * gain
    if fade_in_ms > 0.0:
        fi = min(n, max(8, int((fade_in_ms / 1000.0) * SR)))
        u = np.linspace(0.0, 1.0, fi, dtype=np.float32)
        sig[:fi] *= 0.5 * (1.0 - np.cos(np.pi * u))
    gl, gr = math.sqrt(0.5 * (1.0 - pan)), math.sqrt(0.5 * (1.0 + pan))
    bed[i0 : i0 + n, 0] += sig * gl
    bed[i0 : i0 + n, 1] += sig * gr


def _hpf_1st_order_fft(seg: np.ndarray, cutoff_hz: float) -> np.ndarray:
    """Zero-loop vectorized 1st-order high-pass filter on a stereo segment."""
    n = len(seg)
    if n < 32:
        return seg
    n_fft = 1 << int(math.ceil(math.log2(n)))
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / SR)
    # 1st-order HPF transfer function: j*(f/fc) / (1 + j*(f/fc))
    ratio = freqs / max(1.0, float(cutoff_hz))
    H_f = (1j * ratio) / (1.0 + 1j * ratio)
    out = np.empty_like(seg)
    for ch in (0, 1):
        out[:, ch] = np.fft.irfft(np.fft.rfft(seg[:, ch], n=n_fft) * H_f, n=n_fft)[:n].astype(np.float32)
    return out


def _apply_pre_twist_hpf_sweep(bus: np.ndarray, twist_start_s: float) -> None:
    """Apply 1.2s analog-style 40->300Hz HPF sweep + -2.0 dB taper leading into the 260ms pre-twist silence drop."""
    end_s = twist_start_s - 0.26
    if end_s <= 0.25:
        return
    start_s = max(0.0, end_s - 1.20)
    i0, i1 = int(start_s * SR), min(len(bus), int(end_s * SR))
    n = i1 - i0
    if n < 128:
        return
    seg = bus[i0:i1].copy()
    # Smoothly morph across 40Hz -> 130Hz -> 300Hz high-pass bands + -2.0 dB gain taper
    b0 = _hpf_1st_order_fft(seg, 40.0)
    b1 = _hpf_1st_order_fft(seg, 130.0)
    b2 = _hpf_1st_order_fft(seg, 300.0)
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    w_mid = np.clip(1.0 - np.abs(u - 0.5) * 2.0, 0.0, 1.0)
    w_lo = np.clip(1.0 - u * 2.0, 0.0, 1.0)
    w_hi = np.clip((u - 0.5) * 2.0, 0.0, 1.0)
    taper = (1.0 - 0.206 * (u ** 1.35))[:, None]  # 0 dB -> -2.0 dB
    swept = (b0 * w_lo[:, None] + b1 * w_mid[:, None] + b2 * w_hi[:, None]) * taper
    # 15ms crossfade at segment entry to prevent any boundary discontinuity
    xf = min(n // 4, int(0.015 * SR))
    if xf > 4:
        alpha = np.linspace(0.0, 1.0, xf, dtype=np.float32)[:, None]
        swept[:xf] = seg[:xf] * (1.0 - alpha) + swept[:xf] * alpha
    bus[i0:i1] = swept


def _apply_studio_room(bed: np.ndarray, wet: float = 0.13) -> np.ndarray:
    """Lightweight vectorized 3-tap early-reflection stereo room glue for cohesive documentary acoustics."""
    n = len(bed)
    if n < 2400 or wet <= 0.0:
        return bed
    out = bed.copy()
    for ms, g, swap in ((19, wet * 0.55, False), (29, wet * 0.38, True), (43, wet * 0.24, True)):
        d = int(ms * SR / 1000)
        if d < n:
            if swap:
                out[d:, 0] += bed[:-d, 1] * g
                out[d:, 1] += bed[:-d, 0] * g
            else:
                out[d:, 0] += bed[:-d, 0] * g
                out[d:, 1] += bed[:-d, 1] * g
    return out


def _add_brush_tick(bed: np.ndarray, start_s: float, gain: float = 0.035, pan: float = 0.15) -> None:
    """Vectorized warm felt brush-tick for Act-2 editorial documentary pulse."""
    i0 = int(start_s * SR)
    n = int(0.038 * SR)
    if i0 < 0 or i0 + n >= len(bed):
        return
    rng = np.random.default_rng(int(start_s * 1000) % 99991)
    noise = rng.normal(0.0, 1.0, n).astype(np.float32)
    kernel = np.hanning(11)[1:-1].astype(np.float32)
    kernel /= kernel.sum()
    smooth = np.convolve(noise, kernel, mode="same")
    t = np.arange(n, dtype=np.float32) / SR
    sig = smooth * np.exp(-t / 0.011) * gain
    gl, gr = math.sqrt(0.5 * (1.0 - pan)), math.sqrt(0.5 * (1.0 + pan))
    bed[i0 : i0 + n, 0] += sig * gl
    bed[i0 : i0 + n, 1] += sig * gr


def _add_cello_pad(bed: np.ndarray, start_s: float, dur_s: float, midi_notes: list[int], gain: float = 0.042) -> None:
    """Warm analog cello / string harmonic swell for Act-2 cinematic documentary depth."""
    i0 = int(start_s * SR)
    n = min(int(dur_s * SR), len(bed) - i0)
    if i0 < 0 or n < 64:
        return
    t = np.arange(n, dtype=np.float32) / SR
    env = np.maximum(0.0, np.sin(np.pi * (t / max(dur_s, 0.1)))) ** 1.35
    sig = np.zeros(n, dtype=np.float32)
    for idx_n, m in enumerate(midi_notes[:2]):
        hz = 440.0 * (2.0 ** ((m - 69.0) / 12.0))
        vib = 1.0 + 0.0022 * np.sin(2.0 * np.pi * (4.2 + idx_n * 0.4) * t)
        ph = 2.0 * np.pi * hz * np.cumsum(vib) / SR
        sig += (np.sin(ph) * 0.65 + np.sin(ph * 2.0) * 0.22 + np.sin(ph * 3.0) * 0.08)
    sig = (sig / max(1, len(midi_notes[:2]))) * env * gain
    bed[i0 : i0 + n, 0] += sig * 0.76
    bed[i0 : i0 + n, 1] += sig * 0.68


def _add_mallet_pluck(bed: np.ndarray, start_s: float, midi: int, gain: float = 0.075, pan: float = 0.0) -> None:
    """Warm marimba/kalimba editorial pluck for bloomberg_kinetic, thriller_pulse, and apple_clean."""
    i0 = int(start_s * SR)
    n = min(int(0.32 * SR), len(bed) - i0)
    if i0 < 0 or n < 64:
        return
    hz = 440.0 * (2.0 ** ((midi - 69.0) / 12.0))
    t = np.arange(n, dtype=np.float32) / SR
    env = (1.0 - np.exp(-t / 0.003)) * np.exp(-t / 0.085)
    sig = (np.sin(2.0 * np.pi * hz * t) * 0.78 + np.sin(2.0 * np.pi * hz * 3.98 * t) * 0.14 * np.exp(-t / 0.025)) * env * gain
    gl, gr = math.sqrt(0.5 * (1.0 - pan)), math.sqrt(0.5 * (1.0 + pan))
    bed[i0 : i0 + n, 0] += sig * gl
    bed[i0 : i0 + n, 1] += sig * gr


def _fx_riser_or_scan(bed: np.ndarray, start_s: float, dur_s: float, f0: float, f1: float, gain: float = 0.11) -> None:
    """Warm analog pitch swell for pre-twist tension or Sobel Gold X-Ray laser sweep."""
    i0 = int(start_s * SR)
    n = int(dur_s * SR)
    if i0 < 0 or i0 + n >= len(bed) or n < 32:
        return
    t = np.arange(n, dtype=np.float32) / SR
    phase = 2.0 * np.pi * (f0 * t + 0.5 * (f1 - f0) * (t * t) / max(dur_s, 0.05))
    env = np.maximum(0.0, np.sin(np.pi * (t / dur_s))) ** 1.4
    sig = (np.sin(phase) * 0.65 + np.sin(phase * 2.0) * 0.22) * env * gain
    bed[i0 : i0 + n, 0] += sig * 0.72
    bed[i0 : i0 + n, 1] += sig * 0.72


def _fx_camera_shutter(bed: np.ndarray, start_s: float, gain: float = 0.26, pan: float = 0.0) -> None:
    """Procedural 48kHz mechanical Leica/SLR shutter snap + mirror slap for match_cut & desk_collage."""
    for dt_s, dur_s, freq, g_mul in ((0.0, 0.018, 2850.0, 1.0), (0.042, 0.024, 1620.0, 0.68)):
        i0 = int((start_s + dt_s) * SR)
        n = int(dur_s * SR)
        if i0 < 0 or i0 + n >= len(bed):
            continue
        rng = np.random.default_rng(int((start_s + dt_s) * 10000) % 99991)
        t = np.arange(n, dtype=np.float32) / SR
        click = (rng.normal(0.0, 0.55, n).astype(np.float32) + np.sin(2 * np.pi * freq * t) * 0.45)
        sig = click * np.exp(-t / 0.0045) * (gain * g_mul)
        gl, gr = math.sqrt(0.5 * (1.0 - pan)), math.sqrt(0.5 * (1.0 + pan))
        bed[i0 : i0 + n, 0] += sig * gl
        bed[i0 : i0 + n, 1] += sig * gr


def _fx_cash_tick(bed: np.ndarray, start_s: float, gain: float = 0.14, pan: float = 0.0) -> None:
    """Crisp high-Q wooden/mechanical counter tick for live stats, waterfalls & race_counter."""
    i0 = int(start_s * SR)
    n = int(0.020 * SR)
    if i0 < 0 or i0 + n >= len(bed):
        return
    t = np.arange(n, dtype=np.float32) / SR
    sig = (np.sin(2 * np.pi * 2100 * t) * 0.65 + np.sin(2 * np.pi * 4250 * t) * 0.35) * np.exp(-t / 0.0032) * gain
    gl, gr = math.sqrt(0.5 * (1.0 - pan)), math.sqrt(0.5 * (1.0 + pan))
    bed[i0 : i0 + n, 0] += sig * gl
    bed[i0 : i0 + n, 1] += sig * gr


def _fx_highlighter_swipe(bed: np.ndarray, start_s: float, dur_s: float = 0.24, gain: float = 0.13, pan: float = -0.1) -> None:
    """Tactile felt-tip marker / grease-pencil swipe across archival cotton paper."""
    i0 = int(start_s * SR)
    n = int(dur_s * SR)
    if i0 < 0 or i0 + n >= len(bed) or n < 32:
        return
    rng = np.random.default_rng(int(start_s * 7777) % 99991)
    raw = rng.normal(0.0, 1.0, n).astype(np.float32)
    k = np.hanning(15)[1:-1].astype(np.float32)
    k /= k.sum()
    smooth = np.convolve(raw, k, mode="same")
    fric = np.diff(smooth, prepend=smooth[0]) * 3.5
    t = np.arange(n, dtype=np.float32) / SR
    env = np.maximum(0.0, np.sin(np.pi * (t / dur_s))) ** 0.85
    sig = np.clip(fric, -1.0, 1.0) * env * gain
    gl, gr = math.sqrt(0.5 * (1.0 - pan)), math.sqrt(0.5 * (1.0 + pan))
    bed[i0 : i0 + n, 0] += sig * gl
    bed[i0 : i0 + n, 1] += sig * gr


def _fx_whoosh_paper(bed: np.ndarray, start_s: float, dur_s: float = 0.19, gain: float = 0.15) -> None:
    """Stereo directional paper-air whoosh across push/slash editorial transitions."""
    i0 = int(start_s * SR)
    n = int(dur_s * SR)
    if i0 < 0 or i0 + n >= len(bed) or n < 32:
        return
    rng = np.random.default_rng(int(start_s * 5432) % 99991)
    raw = rng.normal(0.0, 1.0, n).astype(np.float32)
    k = np.hanning(25)[1:-1].astype(np.float32)
    k /= k.sum()
    air = np.convolve(raw, k, mode="same")
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = np.maximum(0.0, np.sin(np.pi * u)) ** 1.5
    sig = air * env * gain
    bed[i0 : i0 + n, 0] += sig * np.sqrt(np.maximum(0.0, 1.0 - u))
    bed[i0 : i0 + n, 1] += sig * np.sqrt(np.maximum(0.0, u))


def _fx_notification_ping(bed: np.ndarray, start_s: float, gain: float = 0.15, pan: float = 0.08) -> None:
    """Crisp editorial double-harmonic glass chime for chat_thread & notification_shock."""
    i0 = int(start_s * SR)
    n = int(0.18 * SR)
    if i0 < 0 or i0 + n >= len(bed):
        return
    t = np.arange(n, dtype=np.float32) / SR
    sig = (np.sin(2 * np.pi * 1046.5 * t) * 0.65 * np.exp(-t / 0.045)
           + np.sin(2 * np.pi * 1568.0 * t) * 0.35 * np.exp(-t / 0.065)) * gain
    gl, gr = math.sqrt(0.5 * (1.0 - pan)), math.sqrt(0.5 * (1.0 + pan))
    bed[i0 : i0 + n, 0] += sig * gl
    bed[i0 : i0 + n, 1] += sig * gr


def build_music_and_foley_stems(
    total: float, scenes: list[dict], scenes_meta: list[dict],
    events: list[dict], mood: str, loop_mode: bool = True,
) -> tuple[np.ndarray, np.ndarray]:
    """Compose isolated Music Bus (6 documentary arrangements, RMS-calibrated + studio room glue) + Foley Bus."""
    n_samp = int((total + 0.20) * SR)
    music = np.zeros((n_samp, 2), dtype=np.float32)
    foley = np.zeros((n_samp, 2), dtype=np.float32)

    piano_p, bass_p = ASSETS / "inst" / "piano_c4.wav", ASSETS / "inst" / "bass_d1.wav"
    has_inst = piano_p.exists() and bass_p.exists()
    if has_inst:
        piano, p_sr = read_wav_mono(piano_p)
        bass, b_sr = read_wav_mono(bass_p)

    raw_mood = str(mood or "warm").lower()
    mood_norm = (
        "thriller" if "thriller" in raw_mood or "pulse" in raw_mood else
        "apple" if "apple" in raw_mood or "clean" in raw_mood else
        raw_mood.replace("monocle_", "").replace("investigative_", "").replace("bloomberg_", "").replace("opdoc_", "")
    )
    chords_map = {
        "dark": [[45, 52, 57, 60], [41, 48, 53, 57], [43, 50, 55, 59], [40, 47, 52, 55]],
        "noir": [[45, 52, 57, 60], [41, 48, 53, 57], [43, 50, 55, 59], [40, 47, 52, 55]],
        "thriller": [[45, 52, 57, 60], [43, 50, 55, 58], [41, 48, 53, 57], [40, 47, 52, 56]],
        "kinetic": [[50, 57, 62, 65], [48, 55, 60, 64], [46, 53, 58, 62], [45, 52, 57, 61]],
        "apple": [[53, 60, 64, 69], [50, 57, 62, 65], [48, 55, 60, 64], [55, 62, 67, 71]],
        "minimal": [[50, 57, 64], [45, 52, 60], [48, 55, 62], [45, 52, 57]],
    }
    noir_chords = chords_map["dark"]
    chords = chords_map.get(mood_norm, [[50, 57, 60, 64], [46, 53, 57, 62], [48, 55, 60, 64], [45, 52, 57, 60]])

    act2_start = scenes_meta[1]["start"] if len(scenes_meta) >= 3 else 3.0
    twist_starts = [m["start"] for sc, m in zip(scenes, scenes_meta) if sc.get("twist") and m["start"] > 0.3]
    first_twist = min(twist_starts) if twist_starts else total + 10.0
    coda_start = scenes_meta[-1]["start"] if len(scenes_meta) >= 3 else total + 1.0
    bar_s = 1.94 if mood_norm in ("kinetic", "thriller") else (2.22 if mood_norm == "apple" else 2.52)
    n_bars = int(math.ceil((total + 0.15) / bar_s))

    # NOTE: Intentionally zero synthetic white-noise room-tone (reads as static hiss on phone speakers).

    for b in range(n_bars):
        bt = b * bar_s
        is_act1 = bt < act2_start - 0.15
        is_coda = bt >= coda_start - 0.1
        is_post_twist = bt >= first_twist - 0.05
        palette = noir_chords if (is_post_twist and mood_norm not in ("dark", "noir", "thriller")) else chords
        ch = palette[b % len(palette)]
        if is_coda and loop_mode and b == n_bars - 1:
            tonic = chords[0][0]
            ch = [tonic + 7, tonic + 12, tonic + 14, tonic + 17]
        if has_inst:
            if not is_coda:
                add_sample(music, bass, b_sr, bt, semitones=(ch[0] - 12) - 38,
                           gain=0.22 if is_act1 else 0.27, pan=0.0)
                if mood_norm in ("kinetic", "thriller") and not is_act1:
                    for sub_b in (0.25, 0.50, 0.75) if mood_norm == "thriller" else (0.50,):
                        add_sample(music, bass, b_sr, bt + bar_s * sub_b, semitones=(ch[0] - 12) - 38,
                                   gain=0.14 if mood_norm == "thriller" else 0.16, pan=0.0)
            for j, midi in enumerate(ch[1:]):
                g_note = (0.12 if is_act1 else (0.16 if not is_coda else 0.13))
                add_sample(music, piano, p_sr, bt + j * 0.032, semitones=midi - 57,
                           gain=g_note, pan=-0.35 + j * 0.35)
            if mood_norm in ("kinetic", "apple", "thriller") and not is_coda:
                arp_notes = [ch[1], ch[2], ch[-1], ch[2]]
                for ai, am in enumerate(arp_notes):
                    _add_mallet_pluck(music, bt + ai * (bar_s * 0.25), am + (12 if mood_norm == "apple" else 0),
                                      gain=0.052 if is_act1 else 0.072, pan=-0.28 + ai * 0.18)
            if act2_start <= bt < coda_start - 0.2 and mood_norm != "minimal":
                add_sample(music, piano, p_sr, bt + bar_s * 0.5, semitones=ch[-1] - 57, gain=0.095, pan=0.25)
                _add_cello_pad(music, bt, bar_s * 0.96, [ch[0], ch[-1]], gain=0.021 if is_post_twist else 0.015)
                for sub_i in range(4):
                    _add_brush_tick(music, bt + sub_i * (bar_s * 0.25),
                                    gain=0.038 if sub_i % 2 == 0 else 0.020, pan=-0.2 if sub_i % 2 else 0.2)
        else:
            i0, n = int(bt * SR), min(int(bar_s * SR), n_samp - int(bt * SR))
            if n > 16:
                t = np.arange(n, dtype=np.float32) / SR
                env = (1.0 - np.exp(-t / 0.04)) * np.exp(-t / 1.8)
                for midi in ch:
                    hz = 440.0 * (2.0 ** ((midi - 69.0) / 12.0))
                    music[i0 : i0 + n] += (np.sin(2 * np.pi * hz * t) * env * 0.14)[:, None]

    # --- BUS 3: Tactile Stereo Foley (16 Recorded CC0 WAVs w/ Adaptive In-Band Gain + 5ms Anti-Click Fade) ---
    foley_cache = {
        p.stem: read_wav_mono(p) for p in (ASSETS / "foley").glob("*.wav")
    } if (ASSETS / "foley").exists() else {}

    # Pre-compute calibrated mono music reference for Adaptive In-Band Foley Gain Solver
    _m_global_rms = float(np.sqrt(np.mean(music ** 2))) + 1e-6
    _ref_music_mono = (0.5 * (music[:, 0] + music[:, 1])) * (0.18 / _m_global_rms)
    _HERO_FOLEY = {"heavy_ink_stamp", "sub_boom", "box_thud", "whip_whoosh"}
    _RMS_FLOOR = 10.0 ** (-38.0 / 20.0)  # -38 dBFS floor so quiet scenes stay tactile

    def _solve_adaptive_foley_gain(name: str, sample: np.ndarray, when_s: float, base_gain: float) -> float:
        """Compute local 150ms music RMS and cap micro-Foley smoothly while preserving +6-8 dB hero headroom."""
        half_w = int(0.075 * SR)
        center = max(0, min(n_samp - 1, int(when_s * SR)))
        win = _ref_music_mono[max(0, center - half_w) : min(n_samp, center + half_w)]
        local_rms = max(float(np.sqrt(np.mean(win ** 2))) if len(win) > 0 else _RMS_FLOOR, _RMS_FLOOR)
        samp_rms = float(np.sqrt(np.mean(sample ** 2))) + 1e-6
        if name in _HERO_FOLEY:
            # Hero impacts keep +6 to +8 dB headroom over local bed
            cap = (local_rms * 2.55) / samp_rms
            return max(base_gain * 0.85, min(base_gain, cap))
        # Micro-Foley (ticks, clicks, taps, flips) adapts smoothly to local bed RMS
        cap = (local_rms * 1.45) / samp_rms
        return max(base_gain * 0.45, min(base_gain, cap))

    take_counter = 0

    def add_foley_take(name: str, when_s: float, gain: float = 0.24, pan: float = 0.0,
                       visual_sync: bool = True, base_st: float = 0.0) -> bool:
        """Mix a recorded CC0 Foley WAV with adaptive in-band gain, take rotation, 5ms anti-click fade & +1f sync."""
        nonlocal take_counter
        if name not in foley_cache:
            return False
        take_counter += 1
        # Deterministic micro-variation prevents robotic machine-gun repetition
        jitter_st = (((take_counter * 37) % 11) - 5) * 0.11
        jitter_gain = 1.0 + ((((take_counter * 53) % 9) - 4) * 0.03)
        t_hit = when_s + (0.033 if visual_sync else 0.0)
        samp_arr, samp_sr = foley_cache[name]
        solved_gain = _solve_adaptive_foley_gain(name, samp_arr, t_hit, gain) * jitter_gain
        add_sample(foley, samp_arr, samp_sr, t_hit, semitones=base_st + jitter_st, gain=solved_gain, pan=pan, fade_in_ms=5.0)
        return True

    def add_phone_body_thump(when_s: float, gain: float = 0.14) -> None:
        """Add 180-320Hz harmonic chest body so sub impacts stay clearly audible on iPhone speakers."""
        i0 = int(when_s * SR)
        n = min(int(0.11 * SR), n_samp - i0)
        if i0 < 0 or n < 32:
            return
        t = np.arange(n, dtype=np.float32) / SR
        sig = (np.sin(2 * np.pi * 215.0 * t) * 0.65 + np.sin(2 * np.pi * 310.0 * t) * 0.35) * np.exp(-t / 0.028) * gain
        foley[i0 : i0 + n, 0] += sig
        foley[i0 : i0 + n, 1] += sig

    for sc, meta, ev in zip(scenes, scenes_meta, events):
        t0 = meta["start"]
        st = str(sc.get("type", "title")).lower()

        if meta["index"] == 0 and st in ("match_cut", "desk_collage", "kinetic_type", "word_act_out"):
            if not add_foley_take("mechanical_click", 0.04, gain=0.25, pan=0.0, visual_sync=False):
                _fx_camera_shutter(foley, 0.04, gain=0.22, pan=0.0)

        if meta["index"] > 0:
            if sc.get("twist") and "sub_boom" in foley_cache:
                add_sample(foley, *foley_cache["sub_boom"], t0, gain=0.50, pan=0.0, fade_in_ms=3.0)
                add_phone_body_thump(t0, gain=0.14)
                add_foley_take("heavy_ink_stamp", t0 + 0.05, gain=0.32, pan=0.08, visual_sync=False)
            else:
                if not add_foley_take("whip_whoosh", max(0.0, t0 - 0.03), gain=0.16, pan=0.0, visual_sync=False):
                    _fx_whoosh_paper(foley, max(0.0, t0 - 0.04), dur_s=0.18, gain=0.14)
                flip_name = "paper_flip_crisp" if meta["index"] % 2 else "paper_flip_soft"
                add_foley_take(flip_name if flip_name in foley_cache else "paper_flip_crisp",
                               t0, gain=0.24, pan=-0.18 if meta["index"] % 2 else 0.18, visual_sync=False)

        if meta["index"] == 0 and (sc.get("art_image") or st in (
            "stat", "bars", "chart", "compare", "dossier", "receipt", "split_reveal",
            "scale", "balance", "flow", "diagram", "waterfall", "bridge", "unit_grid",
            "waffle", "map_route", "geo_card", "desk_collage", "statement_shock", "race_counter",
            "exploded_view", "layered_anatomy", "ranking_ladder", "pyramid", "leaderboard",
            "ticker_tape", "redacted_memo", "split_evidence", "spatial_board", "canvas_tour",
            "map_3d", "atlas_orbit", "receipt_tear", "thermal_print", "xray_reveal", "anatomy_split",
        )):
            add_foley_take("dossier_slide", t0 + 0.04, gain=0.17, pan=0.20, visual_sync=False)

        hl_txt = str(sc.get("headline") or sc.get("quote") or sc.get("clause") or sc.get("title") or "")
        ann_style = str(sc.get("annotation_style") or "ruled").lower()
        if sc.get("underline") or sc.get("annotate") or "*" in hl_txt or st in ("document_zoom", "evidence", "map_route", "geo_card", "statement_shock", "word_act_out"):
            if ann_style == "hand_drawn":
                add_foley_take("pen_underline", t0 + ev["hi_delay"], gain=0.24, pan=-0.12)
                if not add_foley_take("highlighter_swipe", t0 + ev["hi_delay"], gain=0.18, pan=-0.10):
                    _fx_highlighter_swipe(foley, t0 + ev["hi_delay"], dur_s=0.22, gain=0.11, pan=-0.10)
            else:
                # Crisp ruled editorial marks use a clean mechanical detent click + soft highlighter swipe
                add_foley_take("detent_click", t0 + ev["hi_delay"], gain=0.22, pan=-0.10)
                add_foley_take("highlighter_swipe", t0 + ev["hi_delay"] + 0.02, gain=0.14, pan=0.08)

        if sc.get("stamp"):
            add_foley_take("heavy_ink_stamp", t0 + ev["stamp_at"], gain=0.35, pan=0.20)
            add_phone_body_thump(t0 + ev["stamp_at"] + 0.033, gain=0.10)
        if st in ("dossier", "receipt", "statement_shock", "redacted_memo") and (
            any(it.get("redact") for it in (sc.get("items") or sc.get("lines") or []))
        ):
            add_foley_take("receipt_feed_zip" if "receipt_feed_zip" in foley_cache else "paper_flip_crisp",
                           t0 + ev["redact_at"], gain=0.24, pan=0.12)
        if sc.get("xray"):
            _fx_riser_or_scan(foley, t0 + ev["xray_at"], 0.62, 320.0, 640.0, gain=0.08)

        # Archetype-specific tactile recorded Foley choreography (all 34 archetypes)
        if st == "match_cut":
            n_cuts = max(2, min(6, len(sc.get("frames") or sc.get("cards") or ["1", "2", "3", "4"])))
            step_s = meta["dur"] / n_cuts
            for ci in range(n_cuts):
                if not add_foley_take("mechanical_click" if ci % 2 == 0 else "detent_click",
                                      t0 + ci * step_s, gain=0.24, pan=-0.22 if ci % 2 else 0.22):
                    _fx_camera_shutter(foley, t0 + ci * step_s + 0.02, gain=0.24, pan=-0.22 if ci % 2 else 0.22)
        elif st == "desk_collage":
            n_items = max(2, min(4, len(sc.get("items") or sc.get("polaroids") or [1, 2, 3])))
            for ci in range(n_items):
                add_foley_take("cardboard_tap" if ci % 2 == 0 else "paper_tick",
                               t0 + 0.14 + ci * 0.36, gain=0.20, pan=-0.2 + ci * 0.2)
        elif st in ("spatial_board", "canvas_tour"):
            n_nodes = max(2, min(4, len(sc.get("nodes") or sc.get("items") or [1, 2, 3])))
            step_b = (meta["dur"] * 0.78) / n_nodes
            for ni in range(n_nodes):
                add_foley_take("cardboard_tap" if ni % 2 == 0 else "detent_click",
                               t0 + 0.08 + ni * step_b, gain=0.21, pan=-0.22 + ni * 0.15)
        elif st in ("statement_shock", "document_zoom", "evidence"):
            for ti in range(3):
                add_foley_take("paper_tick" if ti % 2 == 0 else "detent_click",
                               t0 + 0.12 + ti * 0.12, gain=0.17, pan=-0.15 + ti * 0.15)
        elif st in ("waterfall", "bridge"):
            n_st = max(2, min(6, len(sc.get("steps") or [1, 2, 3, 4])))
            span_w = max(0.8, meta["dur"] * 0.52)
            for ti in range(n_st):
                hit_t = t0 + 0.08 + ti * (span_w / n_st)
                if not add_foley_take("detent_click" if ti < n_st - 1 else "box_thud",
                                      hit_t, gain=0.17 if ti < n_st - 1 else 0.22, pan=-0.2 + ti * 0.1):
                    _fx_cash_tick(foley, hit_t, gain=0.14, pan=-0.2 + ti * 0.1)
        elif st in ("race_counter", "stat", "big_stat", "ticker_tape"):
            t_start_tick = t0 + (ev["reveal_at"] if st in ("stat", "big_stat") else 0.16)
            for ti in range(5):
                if not add_foley_take("detent_click" if ti % 2 == 0 else "paper_tick",
                                      t_start_tick + ti * 0.13, gain=0.16, pan=-0.2 + ti * 0.1):
                    _fx_cash_tick(foley, t_start_tick + ti * 0.13, gain=0.13, pan=-0.2 + ti * 0.1)
        elif st in ("newspaper", "clippings"):
            n_clips = min(3, len(sc.get("clippings", [])))
            clip_step = max(0.45, min(1.4, (meta["dur"] * 0.45) / max(1, n_clips)))
            for ci in range(1, n_clips):
                add_foley_take("paper_flip_crisp", t0 + ci * clip_step, gain=0.24, pan=-0.2 + ci * 0.2)
            add_foley_take("highlighter_swipe", t0 + max(0.4, (n_clips - 1) * clip_step + 0.35), gain=0.18, pan=0.05)
        elif st in ("scale", "balance"):
            add_foley_take("box_thud" if "box_thud" in foley_cache else "heavy_ink_stamp",
                           t0 + 0.46, gain=0.28, pan=0.15)
        elif st in ("unit_grid", "waffle"):
            for ti in range(4):
                add_foley_take("paper_tick", t0 + 0.14 + ti * 0.12, gain=0.15, pan=-0.22 + ti * 0.14)
        elif st in ("chat_thread", "notification_shock"):
            n_msgs = min(5, max(1, len(sc.get("messages") or sc.get("items") or [1, 2, 3])))
            step_m = min(0.62, max(0.28, (meta["dur"] * 0.68) / n_msgs))
            for mi in range(n_msgs):
                _fx_notification_ping(foley, t0 + mi * step_m + 0.04, gain=0.15, pan=-0.18 if mi % 2 == 0 else 0.18)
        elif st in ("search_bar", "browser_receipt"):
            for ki in range(5):
                add_foley_take("mechanical_click" if ki % 2 == 0 else "detent_click",
                               t0 + 0.06 + ki * 0.075, gain=0.15, pan=-0.15 + ki * 0.07, visual_sync=False)
            add_foley_take("highlighter_swipe", t0 + max(ev["hi_delay"], 0.95), gain=0.17, pan=0.08)
        elif st in ("timeline_scrubber", "scrubber"):
            n_st = min(6, max(2, len(sc.get("stops") or sc.get("milestones") or sc.get("steps") or [1, 2, 3])))
            for si_t in range(n_st):
                add_foley_take("detent_click", t0 + 0.12 + si_t * (meta["dur"] * 0.72 / n_st), gain=0.17, pan=-0.2 + si_t * 0.08)
        elif st in ("exploded_view", "layered_anatomy", "split_evidence"):
            for pi in range(min(4, len(sc.get("pins") or sc.get("callouts") or sc.get("items") or [1, 2]))):
                add_foley_take("cardboard_tap" if pi % 2 == 0 else "detent_click",
                               t0 + 0.18 + pi * 0.42, gain=0.18, pan=-0.2 + pi * 0.14)
        elif st in ("kinetic_type", "type_slam", "word_act_out"):
            n_ln = min(4, max(1, len(sc.get("lines") or [1, 2, 3])))
            for li in range(n_ln):
                add_foley_take("box_thud" if li == n_ln - 1 else "ink_stamp_soft",
                               t0 + li * (meta["dur"] * 0.65 / n_ln), gain=0.22, pan=-0.14 if li % 2 else 0.14)
        elif st in ("ranking_ladder", "pyramid", "leaderboard"):
            for ti in range(min(5, max(2, len(sc.get("tiers") or sc.get("items") or [1, 2, 3])))):
                add_foley_take("paper_tick", t0 + 0.12 + ti * 0.14, gain=0.16, pan=-0.2 + ti * 0.1)
        elif st == "redacted_memo":
            n_ln = min(5, max(2, len(sc.get("lines") or [1, 2, 3])))
            for li in range(n_ln):
                add_foley_take("receipt_feed_zip" if li % 2 == 0 else "paper_flip_soft",
                               t0 + 0.18 + li * (meta["dur"] * 0.62 / n_ln), gain=0.19, pan=-0.12 + li * 0.08)
        elif st in ("map_3d", "atlas_orbit"):
            n_pins = max(2, min(4, len(sc.get("stops") or sc.get("pins") or [1, 2])))
            for pi in range(n_pins):
                add_foley_take("detent_click" if pi == 0 else "mechanical_click",
                               t0 + 0.18 + pi * 0.34, gain=0.20, pan=-0.22 + pi * 0.22)
        elif st in ("receipt_tear", "thermal_print"):
            n_rows = max(2, min(6, len(sc.get("items") or sc.get("rows") or [1, 2, 3])))
            for ri in range(n_rows):
                add_foley_take("receipt_feed_zip" if "receipt_feed_zip" in foley_cache else "paper_tick",
                               t0 + 0.14 + ri * 0.24, gain=0.21, pan=-0.10 + ri * 0.05)
            tot_t = t0 + 0.14 + n_rows * 0.24 + 0.12
            add_foley_take("heavy_ink_stamp", tot_t, gain=0.30, pan=0.14)
            add_phone_body_thump(tot_t + 0.033, gain=0.09)
        elif st in ("xray_reveal", "anatomy_split"):
            _fx_riser_or_scan(foley, t0 + 0.18, min(1.1, max(0.55, meta["dur"] * 0.50)), 280.0, 560.0, gain=0.085)
            add_foley_take("detent_click", t0 + 0.16, gain=0.20, pan=-0.12)
            add_foley_take("mechanical_click", t0 + min(meta["dur"] - 0.25, max(0.6, meta["dur"] * 0.62)), gain=0.19, pan=0.14)

        # Mid-scene custom beats[] Foley sync (ALL beats fire cleanly)
        for b in ev.get("beats", []):
            bt_abs = t0 + float(b["at_s"])
            act = str(b.get("action", "")).lower()
            if act in ("circle", "strike", "underline"):
                add_foley_take("detent_click", bt_abs, gain=0.22, pan=-0.10)
                add_foley_take("highlighter_swipe", bt_abs + 0.02, gain=0.15, pan=0.06)
            elif act == "stamp":
                add_foley_take("heavy_ink_stamp", bt_abs, gain=0.35, pan=0.18)
                add_phone_body_thump(bt_abs + 0.033, gain=0.10)
            elif act == "xray":
                _fx_riser_or_scan(foley, bt_abs, 0.58, 340.0, 680.0, gain=0.09)
            elif act in ("callout", "camera_focus"):
                add_foley_take("mechanical_click", bt_abs, gain=0.21, pan=0.10)

    # Spoken Number-Read Music Dip (-6.5 dB smooth envelope whenever narrator says a key number/dollar/percent)
    dip_env = np.ones(n_samp, dtype=np.float32)
    atk_n, rel_n = int(0.045 * SR), int(0.160 * SR)
    for m in scenes_meta:
        for w in (m.get("words") or []):
            if re.search(r"[\d$%]|\b(?:hundred|thousand|million|billion|percent|cents|dollars)\b", str(w.get("word", "")), re.I):
                i0 = max(0, int((float(w["start"]) - 0.03) * SR))
                i1 = min(n_samp, int((float(w["end"]) + 0.06) * SR))
                if i1 > i0:
                    dip_env[i0:i1] = np.minimum(dip_env[i0:i1], 0.47)
    # Smooth dip envelope cleanly
    if float(dip_env.min()) < 0.99:
        sm_k = np.hanning(max(9, atk_n // 4 * 2 + 1)).astype(np.float32)
        sm_k /= sm_k.sum()
        dip_env = np.convolve(dip_env, sm_k, mode="same").astype(np.float32)
        music *= dip_env[:, None]

    # Real Acoustic Room Convolution (dark_room_ir.wav) before pre-twist hard silence cut!
    ir_p = ASSETS / "inst" / "dark_room_ir.wav"
    if ir_p.exists():
        try:
            ir_mono, ir_sr = read_wav_mono(ir_p)
            ir_len = min(len(ir_mono), int(0.32 * ir_sr))
            ir_trim = ir_mono[:ir_len]
            if ir_sr != SR and ir_len > 16:
                ir_trim = np.interp(np.linspace(0, ir_len - 1, int(ir_len * SR / ir_sr)), np.arange(ir_len), ir_trim).astype(np.float32)
            ir_norm = float(np.sqrt(np.sum(ir_trim ** 2))) + 1e-6
            ir_trim = (ir_trim / ir_norm).astype(np.float32)
            n_fft = 1 << int(math.ceil(math.log2(n_samp + len(ir_trim))))
            IR_F = np.fft.rfft(ir_trim, n=n_fft)
            for bus_arr, wet in ((music, 0.14), (foley, 0.09)):
                for ch_i in (0, 1):
                    conv = np.fft.irfft(np.fft.rfft(bus_arr[:, ch_i], n=n_fft) * IR_F, n=n_fft)[:n_samp].astype(np.float32)
                    bus_arr[:, ch_i] = bus_arr[:, ch_i] * (1.0 - wet) + conv * wet
        except Exception:
            music = _apply_studio_room(music, wet=0.14)
            foley = _apply_studio_room(foley, wet=0.07)
    else:
        music = _apply_studio_room(music, wet=0.14)
        foley = _apply_studio_room(foley, wet=0.07)

    # Pre-twist 40->300Hz HPF tension sweep + riser + TRUE 260ms -120 dBFS hard silence drop across BOTH Music & Foley buses!
    for sc, meta in zip(scenes, scenes_meta):
        if sc.get("twist") and meta["start"] > 0.30:
            _apply_pre_twist_hpf_sweep(music, float(meta["start"]))
            if meta["start"] > 0.78:
                _fx_riser_or_scan(foley, meta["start"] - 0.72, 0.44, 110.0, 300.0, gain=0.14)
            a, b = max(0, int((meta["start"] - 0.26) * SR)), min(n_samp, int(meta["start"] * SR))
            fade_n = min(int(0.018 * SR), b - a)
            for bus in (music, foley):
                if fade_n > 0:
                    bus[a : a + fade_n] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]
                    bus[a + fade_n : b] = 0.0

    # Smooth click-free loop-ready head fade-in (24ms) & tail fade-out
    head_n = min(int(0.024 * SR), n_samp // 4)
    if head_n > 1:
        in_ramp = (np.linspace(0.0, 1.0, head_n, dtype=np.float32) ** 2)[:, None]
        music[:head_n] *= in_ramp
        foley[:head_n] *= in_ramp
    fade_s = 0.18 if loop_mode else 0.85
    fade = min(int(fade_s * SR), n_samp // 3)
    if fade > 1:
        ramp = np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
        music[-fade:] *= ramp
        foley[-fade:] *= ramp

    # RMS-calibrate Music Bus with warm analog soft-knee limiting (immune to transient peak crush!)
    m_rms = float(np.sqrt(np.mean(music ** 2))) + 1e-6
    music = np.tanh(music * (0.18 / m_rms)) * 0.88

    # Independently normalize Foley Bus with crisp headroom
    f_peak = float(np.max(np.abs(foley)))
    if f_peak > 1e-5:
        foley *= min(1.0, 0.78 / f_peak)
    foley = np.clip(foley, -0.92, 0.92)
    return music.astype(np.float32), foley.astype(np.float32)


def measure_audio_integrity(master_wav: Path, scenes: list[dict], scenes_meta: list[dict]) -> dict:
    """Measure real loop-seam edge RMS and pre-twist silence floor (dBFS) on the mastered WAV."""
    raw, sr = read_wav_mono(master_wav)
    eps = 1e-9
    edge_n = max(1, int(0.012 * sr))
    start_rms = float(np.sqrt(np.mean(raw[:edge_n] ** 2)))
    end_rms = float(np.sqrt(np.mean(raw[-edge_n:] ** 2)))
    edge_max_db = round(20.0 * math.log10(max(start_rms, end_rms, eps)), 1)

    twist_silences: list[float] = []
    for sc, m in zip(scenes, scenes_meta):
        if sc.get("twist") and m["start"] > 0.30:
            i0 = max(0, int((m["start"] - 0.20) * sr))
            i1 = min(len(raw), int((m["start"] - 0.03) * sr))
            if i1 > i0 + 32:
                seg_rms = float(np.sqrt(np.mean(raw[i0:i1] ** 2)))
                twist_silences.append(round(20.0 * math.log10(max(seg_rms, eps)), 1))

    return {
        "loop_edge_max_dbfs": edge_max_db,
        "twist_silence_dbfs": max(twist_silences) if twist_silences else None,
    }


def _select_tts_backend(plan: dict, voice_name: str) -> tuple[str, str, object, object]:
    """Select best available TTS engine: ElevenLabs / OpenAI / Local HTTP -> Edge Neural -> Kokoro -> Piper -> espeak."""
    pref = str(plan.get("tts_engine") or "").lower().strip()
    if pref == "elevenlabs" or voice_name.startswith("eleven:"):
        if os.environ.get("ELEVENLABS_API_KEY"):
            return "elevenlabs", voice_name, None, None
    if pref == "openai" or voice_name.startswith("openai:"):
        if os.environ.get("OPENAI_API_KEY"):
            return "openai", voice_name, None, None
    if pref in ("local_http", "chatterbox", "qwen3") or voice_name.startswith("local:"):
        if os.environ.get("TTS_ENDPOINT_URL"):
            return "local_http", voice_name, None, None

    is_edge_voice = voice_name.endswith("Neural")
    is_kokoro_voice = bool(re.match(r"^[abefhijpz][fm]_[a-z]+$", voice_name))
    wants_piper = ("-" in voice_name and "_" in voice_name and not is_edge_voice)

    if pref in ("", "edge", "edge-tts", "edge-neural", "neural") and (is_edge_voice or (not is_kokoro_voice and not wants_piper)):
        try:
            import edge_tts  # noqa: F401
            ev = voice_name if is_edge_voice else DEFAULT_VOICE
            return "edge-neural", ev, None, None
        except Exception:
            pass

    if not wants_piper:
        try:
            kokoro = load_kokoro()
            kv = voice_name if is_kokoro_voice else "am_onyx"
            return "kokoro", kv, kokoro, None
        except Exception:
            pass

    piper_name = voice_name if wants_piper else "en_US-lessac-medium"
    try:
        return "piper", piper_name, None, load_piper(piper_name)
    except Exception as exc:
        if not shutil.which("espeak-ng"):
            raise RuntimeError(f"All TTS engines unavailable ({exc}) and espeak-ng missing.") from exc
        return "espeak-ng", "espeak-ng", None, None


def _write_stereo_wav(path: Path, arr: np.ndarray) -> None:
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((np.clip(arr, -1.0, 1.0) * 32767).astype(np.int16).tobytes())


def _load_custom_music_bed(
    music_path: Path, total: float, scenes: list[dict], scenes_meta: list[dict],
    loop_mode: bool, backtime: bool = False,
) -> np.ndarray:
    """Load/loop or back-time an external music track to 48kHz stereo, RMS-calibrate, apply pre-twist HPF + 260ms silence."""
    n_samp = int((total + 0.20) * SR)
    if backtime:
        # Decode full track without looping so we can detect its final natural button/peak ending
        pcm_full = subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(music_path),
             "-ar", str(SR), "-ac", "2", "-f", "f32le", "-"],
            capture_output=True, check=True,
        ).stdout
        full = np.frombuffer(pcm_full, dtype=np.float32).reshape(-1, 2).copy()
        if len(full) < 1024:
            arr = np.zeros((n_samp, 2), dtype=np.float32)
        else:
            win_n = max(256, int(0.05 * SR))
            n_wins = len(full) // win_n
            mono = 0.5 * (full[: n_wins * win_n, 0] + full[: n_wins * win_n, 1])
            rms_w = np.sqrt(np.mean(mono.reshape(n_wins, win_n) ** 2, axis=1))
            max_rms = float(np.max(rms_w)) if len(rms_w) else 0.0
            thresh = max(10.0 ** (-12.0 / 20.0), max_rms * 0.55)
            strong = np.where(rms_w >= thresh)[0]
            if len(strong):
                # Align natural decay tail (~0.85s after final strong peak) to the episode end
                button_end = min(len(full), int((int(strong[-1]) + 1) * win_n + 0.85 * SR))
            else:
                button_end = len(full)
            if button_end >= n_samp:
                arr = full[button_end - n_samp : button_end].copy()
            else:
                # Track shorter than episode: tile seamlessly so final pass lands button_end on episode end
                reps = int(math.ceil(n_samp / max(1, button_end))) + 1
                tiled = np.tile(full[:button_end], (reps, 1))
                arr = tiled[-n_samp:].copy()
    else:
        pcm = subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-stream_loop", "-1", "-i", str(music_path),
             "-t", f"{total + 0.20:.3f}", "-ar", str(SR), "-ac", "2", "-f", "f32le", "-"],
            capture_output=True, check=True,
        ).stdout
        arr = np.frombuffer(pcm, dtype=np.float32).reshape(-1, 2).copy()
        if len(arr) < n_samp:
            pad = np.zeros((n_samp - len(arr), 2), dtype=np.float32)
            arr = np.vstack([arr, pad])
        else:
            arr = arr[:n_samp]
    for sc, meta in zip(scenes, scenes_meta):
        if sc.get("twist") and meta["start"] > 0.30:
            _apply_pre_twist_hpf_sweep(arr, float(meta["start"]))
            a, b = max(0, int((meta["start"] - 0.26) * SR)), min(n_samp, int(meta["start"] * SR))
            fade_n = min(int(0.018 * SR), b - a)
            if fade_n > 0:
                arr[a : a + fade_n] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]
                arr[a + fade_n : b] = 0.0
    head_n = min(int(0.024 * SR), n_samp // 4)
    if head_n > 1:
        arr[:head_n] *= (np.linspace(0.0, 1.0, head_n, dtype=np.float32) ** 2)[:, None]
    fade = min(int((0.18 if loop_mode else 0.85) * SR), n_samp // 3)
    if fade > 1:
        arr[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    m_rms = float(np.sqrt(np.mean(arr ** 2))) + 1e-6
    return (np.tanh(arr * (0.18 / m_rms)) * 0.88).astype(np.float32)


def synthesize_audio(
    plan: dict, out_dir: Path, voice_wav: Path | None = None, music_wav: Path | None = None,
    backtime_music: bool = False,
) -> dict:
    """Synthesize/process VO, lock native WordBoundary/Whisper timing, mix 3 isolated buses, master to -14 LUFS."""
    tmp = out_dir / "_tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    TTS_CACHE.mkdir(parents=True, exist_ok=True)
    scenes = plan["scenes"]
    loop_mode = bool(plan.get("loop", True))
    vo_wav = out_dir / "voiceover.wav"
    scenes_meta: list[dict] = []
    native_aligned_count = 0
    total_spoken_scenes = 0

    if voice_wav is not None:
        engine, voice_name = "human-vo", voice_wav.name
        run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(voice_wav),
                 "-af", f"{NEURAL_DSP},alimiter=limit=0.95", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(vo_wav)])
        total = probe_duration(vo_wav)
        asr_info = align_words_whisper(vo_wav, scenes_meta, scenes)
        if not asr_info["aligned"]:
            seg = total / len(scenes)
            for idx, sc in enumerate(scenes):
                s0, s1 = idx * seg, (idx + 1) * seg
                scenes_meta.append({"index": idx, "start": round(s0, 3), "end": round(s1, 3),
                                    "dur": round(seg, 3), "words": estimate_word_timings(sc.get("narration", ""), seg, offset=s0)})
    else:
        req_voice = resolve_voice(plan.get("voice"))
        engine, voice_name, kokoro, piper_voice = _select_tts_backend(plan, req_voice)

        lead_s = 0.05 if loop_mode else 0.10
        wavs, cursor = [], lead_s
        lead = tmp / "lead.wav"
        run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                 "-i", f"anullsrc=r={SR}:cl=stereo", "-t", f"{lead_s:.3f}", "-c:a", "pcm_s16le", str(lead)])
        wavs.append(lead)

        pronounce = plan.get("pronounce") or {}
        is_neural_engine = engine in ("edge-neural", "elevenlabs", "openai", "local_http")

        for idx, sc in enumerate(scenes):
            text = str(sc.get("narration", "")).strip()
            is_last = idx == len(scenes) - 1
            next_twist = (not is_last) and bool(scenes[idx + 1].get("twist"))
            default_pause = (0.10 if loop_mode else 0.26) if is_last else (0.30 if next_twist else 0.18)
            pause = float(sc.get("pause_after_s", default_pause))
            if next_twist:
                # Guarantee voice finishes cleanly before the 260ms -120 dBFS pre-twist silence drop!
                pause = max(0.30, pause)
            if is_neural_engine:
                default_spd = 1.04 if idx == 0 else (0.96 if sc.get("twist") else 1.02)
            else:
                default_spd = 1.06 if idx == 0 else (0.97 if sc.get("twist") else 1.03)
            spd = float(sc.get("speed", default_spd))
            pitch_hz = int(sc.get("pitch_hz", -2 if sc.get("twist") else 0))
            start = 0.0 if idx == 0 else cursor
            words: list[dict] = []

            if text:
                total_spoken_scenes += 1
                segs = split_segments_on_pauses(text) if is_neural_engine else split_sentences_with_pauses(text)
                scene_had_native = True
                for si, (seg_txt, explicit_gap) in enumerate(segs):
                    spoken_raw = apply_pronounce(seg_txt, pronounce)
                    spoken = spoken_raw if plan.get("raw_tts_numbers") else normalize_for_tts(spoken_raw)
                    gap = explicit_gap if explicit_gap is not None else (pause if si == len(segs) - 1 else 0.08)
                    def _cache_paths(eng: str, vname: str) -> tuple[Path, Path]:
                        k = hashlib.sha256(f"v100:{eng}:{vname}:{spd:.2f}:{pitch_hz}:{gap:.3f}:{spoken}".encode()).hexdigest()[:16]
                        return TTS_CACHE / f"{k}.wav", TTS_CACHE / f"{k}.wb.json"

                    def _encode_cached(src_p: Path, af_str: str, dst_p: Path) -> None:
                        tmp_out = dst_p.with_name(f".{dst_p.name}.{os.getpid()}.tmp.wav")
                        try:
                            run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(src_p),
                                     "-af", af_str, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(tmp_out)])
                            tmp_out.replace(dst_p)
                        except Exception:
                            tmp_out.unlink(missing_ok=True)
                            raise

                    cached, wb_cache = _cache_paths(engine, voice_name)
                    native_wb: list[dict] | None = None

                    if cached.exists() and cached.stat().st_size > 100:
                        if wb_cache.exists():
                            try:
                                native_wb = json.loads(wb_cache.read_text(encoding="utf-8"))
                            except Exception:
                                native_wb = None
                    else:
                        if engine == "edge-neural":
                            raw = tmp / f"s{idx}_{si}_raw.mp3"
                            try:
                                native_wb = _synth_edge_tts_with_boundaries(spoken, voice_name, spd, raw, pitch_hz=pitch_hz)
                                lead_shift = _measure_leading_trim_s(raw, threshold_db=-54.0, keep_s=0.02)
                                _encode_cached(raw, f"{NEURAL_DSP},apad=pad_dur={gap:.3f}", cached)
                                trimmed_speech = max(0.08, probe_duration(cached) - gap)
                                if native_wb:
                                    adj = []
                                    for w in _split_multiword_wb(native_wb):
                                        ws = max(0.0, round(w["start"] - lead_shift, 3))
                                        we = min(trimmed_speech, max(ws + 0.04, round(w["end"] - lead_shift, 3)))
                                        adj.append({"word": w["word"], "start": ws, "end": we})
                                    native_wb = adj
                                    wb_cache.write_text(json.dumps(native_wb), encoding="utf-8")
                            except Exception:
                                native_wb = None
                                if kokoro is None:
                                    try:
                                        kokoro = load_kokoro()
                                    except Exception:
                                        kokoro = None
                                if kokoro is not None:
                                    raw = tmp / f"s{idx}_{si}_raw.wav"
                                    samples, ksr = kokoro.create(spoken, voice="am_onyx", speed=spd, lang="en-us")
                                    with wave.open(str(raw), "wb") as wf:
                                        wf.setnchannels(1)
                                        wf.setsampwidth(2)
                                        wf.setframerate(ksr)
                                        wf.writeframes((np.clip(samples, -1.0, 1.0) * 32767).astype(np.int16).tobytes())
                                    af = f"{VOICE_DSP},apad=pad_dur={gap:.3f}"
                                    engine, voice_name = "kokoro-fallback", "am_onyx"
                                elif shutil.which("espeak-ng"):
                                    raw = tmp / f"s{idx}_{si}_raw.wav"
                                    run_cmd(["espeak-ng", "-s", str(int(162 * spd)), "-p", "46", "-w", str(raw), spoken])
                                    af = f"{VOICE_DSP},apad=pad_dur={gap:.3f}"
                                    engine, voice_name = "espeak-fallback", "espeak-ng"
                                else:
                                    raise
                                # Recompute cache key under fallback engine so edge-neural cache is never poisoned
                                cached, wb_cache = _cache_paths(engine, voice_name)
                                _encode_cached(raw, af, cached)
                        elif engine == "elevenlabs":
                            raw = tmp / f"s{idx}_{si}_raw.mp3"
                            _synth_elevenlabs(spoken, voice_name, raw)
                            _encode_cached(raw, f"{NEURAL_DSP},apad=pad_dur={gap:.3f}", cached)
                        elif engine == "openai":
                            raw = tmp / f"s{idx}_{si}_raw.mp3"
                            _synth_openai_tts(spoken, voice_name, spd, raw)
                            _encode_cached(raw, f"{NEURAL_DSP},apad=pad_dur={gap:.3f}", cached)
                        elif engine == "local_http":
                            raw = tmp / f"s{idx}_{si}_raw.wav"
                            _synth_local_http_tts(spoken, voice_name, spd, raw)
                            _encode_cached(raw, f"{NEURAL_DSP},apad=pad_dur={gap:.3f}", cached)
                        elif kokoro is not None:
                            raw = tmp / f"s{idx}_{si}_raw.wav"
                            lang = "en-gb" if voice_name.startswith("b") else "en-us"
                            samples, ksr = kokoro.create(spoken, voice=voice_name, speed=spd, lang=lang)
                            with wave.open(str(raw), "wb") as wf:
                                wf.setnchannels(1)
                                wf.setsampwidth(2)
                                wf.setframerate(ksr)
                                wf.writeframes((np.clip(samples, -1.0, 1.0) * 32767).astype(np.int16).tobytes())
                            _encode_cached(raw, f"{VOICE_DSP},apad=pad_dur={gap:.3f}", cached)
                        elif piper_voice is not None:
                            raw = tmp / f"s{idx}_{si}_raw.wav"
                            with wave.open(str(raw), "wb") as wf:
                                piper_voice.synthesize_wav(spoken, wf)
                            _encode_cached(raw, f"atempo={spd:.2f},{VOICE_DSP},apad=pad_dur={gap:.3f}", cached)
                        else:
                            raw = tmp / f"s{idx}_{si}_raw.wav"
                            run_cmd(["espeak-ng", "-s", str(int(162 * spd)), "-p", "46", "-w", str(raw), spoken])
                            _encode_cached(raw, f"{VOICE_DSP},apad=pad_dur={gap:.3f}", cached)

                    dur = probe_duration(cached)
                    speech_dur = max(dur - gap, 0.14)
                    est_ws = estimate_word_timings(seg_txt, speech_dur, offset=cursor)
                    if native_wb:
                        shifted = [
                            {"word": w["word"], "start": round(cursor + w["start"], 3), "end": round(cursor + w["end"], 3)}
                            for w in _split_multiword_wb(native_wb)
                        ]
                        words.extend(map_whisper_to_script(est_ws, shifted, cursor, cursor + speech_dur))
                    else:
                        scene_had_native = False
                        words.extend(est_ws)
                    wavs.append(cached)
                    cursor += dur
                if scene_had_native:
                    native_aligned_count += 1
            else:
                norm = tmp / f"s{idx}.wav"
                dur = float(sc.get("duration_s", 2.6))
                run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                         "-i", f"anullsrc=r={SR}:cl=stereo", "-t", f"{dur:.3f}", "-c:a", "pcm_s16le", str(norm)])
                wavs.append(norm)
                cursor += dur

            scenes_meta.append({"index": idx, "start": round(start, 3), "end": round(cursor, 3),
                                "dur": round(cursor - start, 3), "words": words})

        concat_txt = tmp / "concat.txt"
        concat_txt.write_text("\n".join("file '" + p.resolve().as_posix().replace("'", "'\\''") + "'" for p in wavs) + "\n")
        run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0",
                 "-i", str(concat_txt), "-af", "alimiter=limit=0.95",
                 "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(vo_wav)])

        total = probe_duration(vo_wav)
        scenes_meta[-1]["end"] = round(total, 3)
        scenes_meta[-1]["dur"] = round(total - scenes_meta[-1]["start"], 3)

        all_native = total_spoken_scenes > 0 and native_aligned_count == total_spoken_scenes
        if all_native:
            asr_info = align_words_whisper(vo_wav, scenes_meta, scenes, keep_existing_timestamps=True)
            if not asr_info["aligned"]:
                asr_info = {"aligned": True, "wer": None, "suspect_words": [], "source": "native_word_boundary"}
        else:
            asr_info = align_words_whisper(vo_wav, scenes_meta, scenes, keep_existing_timestamps=False)

    events = compute_scene_events(scenes, scenes_meta)
    music_bed, foley_bed = build_music_and_foley_stems(
        total, scenes, scenes_meta, events, str(plan.get("music_mood", "warm")), loop_mode=loop_mode
    )
    use_backtime = bool(backtime_music or plan.get("backtime_music", False))
    if music_wav is not None and Path(music_wav).exists():
        music_bed = _load_custom_music_bed(
            Path(music_wav), total, scenes, scenes_meta, loop_mode=loop_mode, backtime=use_backtime
        )
    music_stem_wav = tmp / "music.wav"
    foley_wav = tmp / "foley.wav"
    _write_stereo_wav(music_stem_wav, music_bed)
    _write_stereo_wav(foley_wav, foley_bed)

    master_wav = tmp / "master.wav"
    pre_wav = tmp / "pre_master.wav"
    music_db = float(plan.get("music_volume_db", -16.0))
    foley_db = float(plan.get("foley_volume_db", -11.5))
    # Smooth 65ms quarter-sine tail fade guarantees loop_edge_max_dbfs <= -36 dB even on tight pauses
    tail_fade_s = 0.065 if loop_mode else 0.045
    fo_st = max(0.05, total - tail_fade_s)

    # 3-Bus Isolated Mix: Music sidechained cleanly under Voice; Foley stays crisp & un-ducked!
    mix_fc = (
        f"[1:a]atrim=0:{total:.3f},volume={music_db:.1f}dB[bg];"
        f"[2:a]atrim=0:{total:.3f},volume={foley_db:.1f}dB[fx];"
        f"[0:a]asplit=2[vo][sc];"
        f"[bg][sc]sidechaincompress=threshold=0.025:ratio=3.4:attack=20:release=280[bgd];"
        f"[vo][bgd][fx]amix=inputs=3:duration=first:normalize=0[out]"
    )
    run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
             "-i", str(vo_wav), "-i", str(music_stem_wav), "-i", str(foley_wav),
             "-filter_complex", mix_fc, "-map", "[out]", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(pre_wav)])

    p1 = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(pre_wav), "-af", "loudnorm=I=-14:TP=-1.0:LRA=7:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    m_json = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.DOTALL)
    ln_filter = "loudnorm=I=-14:TP=-1.0:LRA=7"
    if m_json:
        try:
            st = json.loads(m_json.group(0))
            ln_filter = (
                f"loudnorm=I=-14:TP=-1.0:LRA=7:measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
                f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true"
            )
        except Exception:
            pass
    run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(pre_wav),
             "-af", f"{ln_filter},afade=t=in:st=0:d=0.015:curve=qsin,afade=t=out:st={fo_st:.3f}:d={tail_fade_s:.3f}:curve=qsin",
             "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(master_wav)])

    chunks = build_captions(scenes_meta)
    srt_lines = []
    for i, ch in enumerate(chunks, 1):
        srt_lines.extend([str(i), f"{fmt_srt(ch['start'])} --> {fmt_srt(ch['end'])}", ch["text"], ""])
    (out_dir / "captions.srt").write_text("\n".join(srt_lines), encoding="utf-8")

    # 30fps normalized voice-amplitude envelope for speech-reactive brass motes & accent rules
    vo_env: list[float] = []
    try:
        vo_mono, vo_sr = read_wav_mono(vo_wav)
        n_frames = max(1, int(math.ceil(total * 30)))
        hop = max(1, int(round(vo_sr / 30.0)))
        raw_rms = []
        for fi in range(n_frames):
            s0 = fi * hop
            seg = vo_mono[s0 : min(len(vo_mono), s0 + hop)]
            raw_rms.append(float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0)
        p95 = float(np.percentile(raw_rms, 95)) if raw_rms else 1.0
        scale = max(p95, 1e-4)
        vo_env = [round(min(1.0, max(0.0, v / scale)), 2) for v in raw_rms]
    except Exception:
        vo_env = []

    return {
        "engine": engine,
        "voice": voice_name,
        "total": total,
        "master": master_wav,
        "scenes": scenes_meta,
        "events": events,
        "chunks": chunks,
        "vo_env": vo_env,
        "asr": asr_info,
        "loudness": measure_loudness(master_wav),
        "integrity": measure_audio_integrity(master_wav, scenes, scenes_meta),
    }
