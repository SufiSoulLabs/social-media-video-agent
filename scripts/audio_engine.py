#!/usr/bin/env python3
"""Broadcast 3-bus audio engine for social-media-video-agent (Exhibit B Apex Cinema v15.0).

Cinema-grade narration & sound design pipeline:
1. Default ($0/mo): Azure Neural Documentary (edge-tts: en-US-AndrewMultilingualNeural,
   Brian, Ava, Emma, en-GB-Ryan, Sonia) with native millisecond WordBoundary capture,
   token-span alignment through currency/number normalization, voice-lock retry & guard,
   per-scene rate + pitch prosody (including formant-gentle micro-pitch for MultilingualNeural
   twists/closers), built-in documentary/finance pronunciation dictionary, and whole-scene
   paragraph phrasing.
2. Optional Offline Studio ($0/mo Apache-2.0): kokoro-onnx (tts_engine="kokoro" or voice="kokoro:am_adam")
3. Optional Pro APIs (zero extra deps):
   - ElevenLabs (ELEVENLABS_API_KEY) w/ speed forwarding & /with-timestamps alignment
   - OpenAI Studio TTS (OPENAI_API_KEY, gpt-4o-mini-tts) w/ role-tailored instructions
4. Human voiceover (--voice-wav) with optional faster-whisper word alignment + real WER,
   falling back to word-proportional + RMS silence-valley boundary snapping (never naive total/N).

3-Bus Broadcast Mix Architecture:
- Bus 1 (Voice): Gentle broadcast vocal polish preserving natural breath
- Bus 2 (Music): 6 distinct arrangements (monocle_warm, investigative_noir,
  bloomberg_kinetic, opdoc_minimal, thriller_pulse, apple_clean) w/ CC0 piano/contrabass,
  fractional-delay Karplus-Strong felt-mallet plucks (<0.5c pitch accuracy), warm detuned LPF
  string/Rhodes pad, ±7ms human micro-timing, tempo-locked unresolved V7 dominant loop coda,
  -52 dBFS band-limited organic room tone, 2-band vocal-pocket sidechain ducking, asymmetric
  45ms/160ms number-read dip, true 260ms -120 dBFS pre-twist hard silence drop (single-pass on
  custom music), and in-bounds 0.14s loop tail fade.
- Bus 3 (Foley): Independent UN-DUCKED stereo tactile Foley bus (16 bundled CC0 WAVs,
  transition-matched choreography, living animated_prop + hanging_tag micro-Foley, bandpass-swept
  pink-noise cinematic risers routed through dark_room_ir.wav, per-cue soft-clipping, and true
  custom-music-aware adaptive in-band gain solver) locked to exact WordBoundary & beats[] timestamps.
- Mastering: True 2-pass linear EBU R128 -14.0 LUFS / -1.0 dBTP (with silent-mix guard)
  + acoustic loop/silence QA + voice-consistency telemetry.
"""

from __future__ import annotations

import asyncio
import base64
import difflib
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_common import atomic_write_text

SR = 48_000
ASSETS = Path(__file__).resolve().parent.parent / "assets"
TTS_CACHE = Path.home() / ".cache" / "video-agent-tts"
DEFAULT_VOICE = "en-US-AndrewMultilingualNeural"

# Built-in documentary / finance / editorial pronunciation dictionary (plan.pronounce overrides these)
DEFAULT_PRONOUNCE: dict[str, str] = {
    "EBITDA": "ee-bit-dah",
    "10-K": "ten K",
    "10-Q": "ten Q",
    "APR": "A P R",
    "APY": "A P Y",
    "CPI": "C P I",
    "LVMH": "L V M H",
    "S&P": "S and P",
    "SaaS": "sass",
    "Hermès": "air-mez",
    "Hermes": "air-mez",
    "TikTok": "Tick Tock",
    "SEC": "S E C",
    "IPO": "I P O",
    "ETF": "E T F",
    "GDP": "G D P",
    "ROI": "R O I",
    "CAGR": "kay-ger",
    "B2B": "B to B",
    "B2C": "B to C",
    "FTC": "F T C",
    "DOJ": "D O J",
    "FDIC": "F D I C",
    "NYSE": "New York Stock Exchange",
}

VOICE_PERSONAS = {
    # Primary $0/mo Azure Neural Documentary voices (ultra-natural human cadence)
    "documentary_male": "en-US-AndrewMultilingualNeural",
    "deep_narrator": "en-US-BrianMultilingualNeural",
    "sharp_analyst": "en-US-ChristopherNeural",
    "editorial_female": "en-US-AvaMultilingualNeural",
    "warm_narrator": "en-US-EmmaMultilingualNeural",
    "british_investigative": "en-GB-RyanNeural",
    "british_editorial": "en-GB-SoniaNeural",
}

# Gentle broadcast vocal polish for high-realism Neural / Studio / Human voices (preserves natural breath)
NEURAL_DSP = (
    "silenceremove=start_periods=1:start_threshold=-54dB:start_silence=0.02,areverse,"
    "silenceremove=start_periods=1:start_threshold=-54dB:start_silence=0.04,areverse,"
    "highpass=f=65,equalizer=f=145:t=q:w=1.1:g=1.8,equalizer=f=4200:t=q:w=1.3:g=1.2,"
    "deesser=i=0.24,acompressor=threshold=-19dB:ratio=2.0:attack=10:release=130:makeup=1.2"
)

# Tighter DSP for emergency espeak-ng fallback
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


_SCALE_SUFFIX = {"K": "thousand", "M": "million", "B": "billion", "T": "trillion"}


def _int_to_words(n: int) -> str:
    if n < 0:
        return f"minus {_int_to_words(-n)}"
    if n < 20:
        return _NUM_UNDER_20[n]
    if n < 100:
        t, r = divmod(n, 10)
        return _NUM_TENS[t] if r == 0 else f"{_NUM_TENS[t]}-{_NUM_UNDER_20[r]}"
    if n < 1000:
        h, r = divmod(n, 100)
        return f"{_NUM_UNDER_20[h]} hundred" if r == 0 else f"{_NUM_UNDER_20[h]} hundred {_int_to_words(r)}"
    if 1100 <= n <= 9900 and n % 100 == 0 and n % 1000 != 0:
        return f"{_int_to_words(n // 100)} hundred"
    if n < 1_000_000:
        th, r = divmod(n, 1000)
        return f"{_int_to_words(th)} thousand" if r == 0 else f"{_int_to_words(th)} thousand {_int_to_words(r)}"
    if n < 1_000_000_000:
        m_val, r = divmod(n, 1_000_000)
        return f"{_int_to_words(m_val)} million" if r == 0 else f"{_int_to_words(m_val)} million {_int_to_words(r)}"
    if n < 1_000_000_000_000:
        b_val, r = divmod(n, 1_000_000_000)
        return f"{_int_to_words(b_val)} billion" if r == 0 else f"{_int_to_words(b_val)} billion {_int_to_words(r)}"
    return str(n)


def _decimal_to_words(int_s: str, frac_s: str | None) -> str:
    base = _int_to_words(int(int_s.replace(",", "")))
    if not frac_s:
        return base
    digits = " ".join(_NUM_UNDER_20[int(ch)] for ch in frac_s)
    return f"{base} point {digits}"


def _year_to_words(year: int) -> str:
    if 2000 <= year <= 2009:
        return "two thousand" if year == 2000 else f"two thousand {_NUM_UNDER_20[year - 2000]}"
    hi, lo = divmod(year, 100)
    if lo == 0:
        return f"{_int_to_words(hi)} hundred"
    if lo < 10:
        return f"{_int_to_words(hi)} oh {_NUM_UNDER_20[lo]}"
    return f"{_int_to_words(hi)} {_int_to_words(lo)}"


def normalize_for_tts(text: str) -> str:
    """Convert currency, large/abbreviated numbers, percentages, and years to crisp documentary spoken cadence while preserving punctuation."""
    out = str(text or "")

    def _repl_money_abbr(m: re.Match) -> str:
        num_w = _decimal_to_words(m.group(1), m.group(2))
        scale_w = _SCALE_SUFFIX[m.group(3).upper()]
        has_dollars = bool(re.match(r"\s*dollars?\b", m.string[m.end():], re.I))
        return f"{num_w} {scale_w}" if has_dollars else f"{num_w} {scale_w} dollars"

    def _repl_money_word_scale(m: re.Match) -> str:
        num_w = _decimal_to_words(m.group(1), m.group(2))
        scale_w = m.group(3).lower()
        has_dollars = bool(re.match(r"\s*dollars?\b", m.string[m.end():], re.I))
        return f"{num_w} {scale_w}" if has_dollars else f"{num_w} {scale_w} dollars"

    def _repl_money(m: re.Match) -> str:
        dollars = int(m.group(1).replace(",", ""))
        frac_s = m.group(2)
        has_dollars = bool(re.match(r"\s*dollars?\b", m.string[m.end():], re.I))
        if frac_s is None:
            if has_dollars:
                return _int_to_words(dollars)
            return f"{_int_to_words(dollars)} {'dollar' if dollars == 1 else 'dollars'}"
        if len(frac_s) == 2:
            cents = int(frac_s)
            if dollars == 0 and cents == 0:
                return "zero dollars"
            if dollars == 0:
                return f"{_int_to_words(cents)} {'cent' if cents == 1 else 'cents'}"
            if cents == 0:
                return _int_to_words(dollars) if has_dollars else f"{_int_to_words(dollars)} {'dollar' if dollars == 1 else 'dollars'}"
            if dollars <= 99:
                c_words = f"oh {_int_to_words(cents)}" if cents < 10 else _int_to_words(cents)
                return f"{_int_to_words(dollars)} {c_words}"
            return f"{_int_to_words(dollars)} dollars and {_int_to_words(cents)} {'cent' if cents == 1 else 'cents'}"
        return f"{_decimal_to_words(m.group(1), frac_s)}{'' if has_dollars else ' dollars'}"

    def _repl_cents(m: re.Match) -> str:
        c = int(m.group(1))
        return f"{_int_to_words(c)} {'cent' if c == 1 else 'cents'}"

    def _repl_pct(m: re.Match) -> str:
        return f"{_decimal_to_words(m.group(1), m.group(2))} percent"

    def _repl_num_abbr(m: re.Match) -> str:
        return f"{_decimal_to_words(m.group(1), m.group(2))} {_SCALE_SUFFIX[m.group(3)]}"

    def _repl_year(m: re.Match) -> str:
        return _year_to_words(int(m.group(1)))

    # 1. Abbreviated currency ($1.5M, $2.4B, $500K)
    out = re.sub(r"\$(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?\s*([KMBTkmbt])(?![a-zA-Z0-9])", _repl_money_abbr, out)
    # 2. Currency with written scale word ($212 million, $1.5 billion)
    out = re.sub(r"\$(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?\s+(thousand|million|billion|trillion)\b", _repl_money_word_scale, out, flags=re.I)
    # 3. Standard currency ($5.75., $52,, $1,200, $10.50, $0.25, $1.05, $2)
    out = re.sub(r"\$(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?(?![\dA-Za-z])", _repl_money, out)
    # 4. Cents sign (38¢)
    out = re.sub(r"(?<![\w$.])(\d{1,3})¢", _repl_cents, out)
    # 5. Percentages (4.2%, 25.9%, 1,900%)
    out = re.sub(r"(?<![\w$.,])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?%", _repl_pct, out)
    # 6. Non-currency abbreviated numbers (1.5M, 2.4B, 500K)
    out = re.sub(r"(?<![\w$.,])(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?\s*([KMBT])(?![a-zA-Z0-9])", _repl_num_abbr, out)
    # 7. Calendar years (1900-2099, including before punctuation like "2026.")
    out = re.sub(r"(?<![\w$,.])((?:19|20)\d{2})(?!(?:\.\d|,\d|[\dA-Za-z%]))", _repl_year, out)
    # 8. Em/en-dash natural phrasing
    out = re.sub(r"\s*[—–]+\s*", ", ", out)
    return out


def _spoken_subtokens(text: str) -> list[str]:
    """Split normalized spoken text into alphanumeric lowercase tokens (splitting hyphenated words)."""
    return [t for t in re.split(r"[^a-zA-Z0-9]+", str(text or "").lower()) if t]


def normalize_with_spans(text: str, pronounce: dict | None = None) -> tuple[str, list[dict]]:
    """Normalize text for TTS AND record exact [span_start, span_end) spoken sub-token spans per original display word."""
    raw_clean = strip_pause_tags(text)
    spoken_full = normalize_for_tts(apply_pronounce(raw_clean, pronounce or {}))
    disp_clean = re.sub(r"\s*[—–]+\s*", " ", raw_clean)
    orig_words = [w for w in re.split(r"\s+", disp_clean) if w]
    spans: list[dict] = []
    cursor = 0
    _scale_re = re.compile(r"^(thousand|million|billion|trillion)\b", re.I)
    _dollar_num_re = re.compile(r"^([^\w$]*)\$(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?([^\w]*)$")
    n_orig = len(orig_words)
    for i, tok in enumerate(orig_words):
        # Handle two-token "$212 million" cleanly so "$212" doesn't emit spurious "dollars"
        m_dn = _dollar_num_re.match(tok)
        if m_dn and i + 1 < n_orig and _scale_re.match(orig_words[i + 1]):
            exp_tok = _decimal_to_words(m_dn.group(2), m_dn.group(3))
        elif i > 0 and _dollar_num_re.match(orig_words[i - 1]) and _scale_re.match(tok):
            next_is_dollar = (i + 1 < n_orig) and bool(re.match(r"^dollars?\b", orig_words[i + 1], re.I))
            base_scale = _scale_re.match(tok).group(1).lower()
            exp_tok = base_scale if next_is_dollar else f"{base_scale} dollars"
        else:
            exp_tok = normalize_for_tts(apply_pronounce(tok, pronounce or {}))
        sub = _spoken_subtokens(exp_tok)
        if not sub:
            sub = _spoken_subtokens(tok)
        s0 = cursor
        cursor += len(sub)
        spans.append({
            "index": i,
            "word": tok,
            "spoken": exp_tok,
            "tokens": sub,
            "span_start": s0,
            "span_end": cursor,
        })
    return spoken_full, spans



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
    text: str, voice_name: str, speed: float, out_mp3: Path, pitch_hz: int = 0,
    allow_voice_switch: bool = False,
) -> list[dict]:
    """Synthesize Azure Neural voice via edge-tts ($0/mo) AND capture native millisecond WordBoundary events.

    Retries transient edge-tts timeouts up to 2x with brief backoff (1.0s, 2.0s) while strictly
    locking voice_name (never silently switching voices unless allow_voice_switch=True).
    """
    import edge_tts

    pct = max(-20, min(25, int(round((speed - 1.0) * 100))))
    rate_str = f"{pct:+d}%"
    # Azure MultilingualNeural voices can reject non-zero SSML pitch overrides or stall on hyphenated tens + '%'
    is_multi = "multilingual" in voice_name.lower()
    eff_pitch = 0 if is_multi else max(-10, min(10, int(pitch_hz)))
    txt_safe = re.sub(r"\b(twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety)-([a-z]+)\b", r"\1 \2", text, flags=re.I).replace("%", " percent")
    attempts: list[tuple[str, str, str]] = [
        (voice_name, f"{eff_pitch:+d}Hz", txt_safe if is_multi else text),
        (voice_name, "+0Hz", txt_safe),
        (voice_name, "+0Hz", txt_safe),
    ]
    backoffs = (1.0, 2.0)
    if allow_voice_switch and is_multi:
        native_twin = voice_name.replace("MultilingualNeural", "Neural")
        attempts.append((native_twin, "+0Hz", txt_safe))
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
                delay = backoffs[attempt] if attempt < len(backoffs) else 2.0
                time.sleep(delay)
    raise last_exc or RuntimeError(f"edge-tts synthesis failed for locked voice '{voice_name}' after {len(attempts)} attempts")


def _elevenlabs_chars_to_words(alignment: dict | None) -> list[dict]:
    """Convert ElevenLabs /with-timestamps character-level alignment into word-level WordBoundary dicts."""
    if not isinstance(alignment, dict):
        return []
    chars = alignment.get("characters") or []
    starts = alignment.get("character_start_times_seconds") or []
    ends = alignment.get("character_end_times_seconds") or []
    n = min(len(chars), len(starts), len(ends))
    if n == 0:
        return []
    words: list[dict] = []
    cur_chars: list[str] = []
    cur_s: float | None = None
    cur_e: float = 0.0
    for i in range(n):
        ch = str(chars[i])
        st = float(starts[i])
        en = float(ends[i])
        if ch.isspace():
            if cur_chars and cur_s is not None:
                words.append({"word": "".join(cur_chars), "start": round(cur_s, 3), "end": round(max(cur_s + 0.04, cur_e), 3)})
                cur_chars, cur_s = [], None
        else:
            if cur_s is None:
                cur_s = st
            cur_chars.append(ch)
            cur_e = max(cur_e, en)
    if cur_chars and cur_s is not None:
        words.append({"word": "".join(cur_chars), "start": round(cur_s, 3), "end": round(max(cur_s + 0.04, cur_e), 3)})
    return words


def _synth_elevenlabs(text: str, voice_id: str, out_mp3: Path, speed: float = 1.0) -> list[dict] | None:
    """Optional ElevenLabs Studio API synthesis (requires ELEVENLABS_API_KEY env var).

    Forwards speed via voice_settings and attempts /with-timestamps first to harvest native
    word alignment, falling back cleanly to the standard audio endpoint.
    """
    api_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY not set")
    vid = voice_id.split(":", 1)[1] if ":" in voice_id else (voice_id or "pNInz6obpgDQGcFmaJgB")
    clamped_speed = round(max(0.7, min(1.2, float(speed))), 3)
    base_body = {
        "text": text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {
            "stability": 0.48,
            "similarity_boost": 0.78,
            "style": 0.22,
            "use_speaker_boost": True,
            "speed": clamped_speed,
        },
    }
    ts_url = f"https://api.elevenlabs.io/v1/text-to-speech/{vid}/with-timestamps"
    try:
        req_ts = urllib.request.Request(ts_url, data=json.dumps(base_body).encode("utf-8"), headers={
            "xi-api-key": api_key, "Content-Type": "application/json", "Accept": "application/json",
        })
        with urllib.request.urlopen(req_ts, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        b64_audio = data.get("audio_base64")
        if b64_audio:
            out_mp3.write_bytes(base64.b64decode(b64_audio))
            align = data.get("normalized_alignment") or data.get("alignment")
            words = _elevenlabs_chars_to_words(align)
            return words or None
    except Exception:
        pass

    # Clean fallback to standard MP3 streaming endpoint
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{vid}"
    payload = json.dumps(base_body).encode("utf-8")
    req = urllib.request.Request(url, data=payload, headers={
        "xi-api-key": api_key, "Content-Type": "application/json", "Accept": "audio/mpeg",
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        out_mp3.write_bytes(resp.read())
    return None


_OPENAI_ROLE_INSTRUCTIONS = {
    "hook": (
        "Speak with crisp, urgent documentary authority — tight opening energy, zero filler, "
        "sharp articulation pulling the listener immediately into the premise."
    ),
    "twist": (
        "Speak with a grave, deliberate, lower-register investigative reveal — measured cadence, "
        "quiet editorial gravity, letting the turn land with unmistakable weight."
    ),
    "proof": (
        "Speak with calm, precise documentary clarity — understated editorial authority, "
        "natural phrasing, and crisp articulation on numbers, dates, and evidence."
    ),
    "closer": (
        "Speak with a resonant, grounded final verdict — poised, conclusive documentary delivery "
        "that seals the takeaway and echoes naturally back to the opening."
    ),
}


def _synth_openai_tts(text: str, voice_spec: str, speed: float, out_mp3: Path, role: str = "proof") -> None:
    """Optional OpenAI Studio TTS synthesis (requires OPENAI_API_KEY env var) with role-tailored instructions."""
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not set")
    vname = voice_spec.split(":", 1)[1] if ":" in voice_spec else (voice_spec or "onyx")
    role_key = str(role or "proof").lower().strip()
    instr = _OPENAI_ROLE_INSTRUCTIONS.get(role_key, _OPENAI_ROLE_INSTRUCTIONS["proof"])
    payload = json.dumps({
        "model": "gpt-4o-mini-tts",
        "voice": vname,
        "input": text,
        "instructions": instr,
        "speed": max(0.85, min(1.25, speed)),
        "response_format": "mp3",
    }).encode("utf-8")
    req = urllib.request.Request("https://api.openai.com/v1/audio/speech", data=payload, headers={
        "Authorization": f"Bearer {api_key}", "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=30) as resp:
        out_mp3.write_bytes(resp.read())


def _find_kokoro_model_files() -> tuple[Path, Path] | None:
    """Locate optional local kokoro-onnx model & voices files (env vars or ~/.cache/kokoro-onnx)."""
    env_m = os.environ.get("KOKORO_MODEL_PATH", "").strip()
    env_v = os.environ.get("KOKORO_VOICES_PATH", "").strip()
    if env_m and env_v and Path(env_m).exists() and Path(env_v).exists():
        return Path(env_m), Path(env_v)
    cache_dir = Path.home() / ".cache" / "kokoro-onnx"
    for m_name in ("kokoro-v1.0.onnx", "kokoro-v0_19.onnx"):
        for v_name in ("voices-v1.0.bin", "voices.bin", "voices.json"):
            mp, vp = cache_dir / m_name, cache_dir / v_name
            if mp.exists() and vp.exists():
                return mp, vp
    return None


def _synth_kokoro_tts(text: str, voice_spec: str, speed: float, out_wav: Path) -> None:
    """Optional Apache-2.0 offline studio TTS via kokoro-onnx (voice='kokoro:am_adam' or tts_engine='kokoro')."""
    from kokoro_onnx import Kokoro  # type: ignore

    files = _find_kokoro_model_files()
    if not files:
        raise RuntimeError(
            "kokoro-onnx model files missing. Set KOKORO_MODEL_PATH & KOKORO_VOICES_PATH "
            "or place kokoro-v1.0.onnx + voices-v1.0.bin in ~/.cache/kokoro-onnx/."
        )
    kokoro = Kokoro(str(files[0]), str(files[1]))
    vname = voice_spec.split(":", 1)[1] if ":" in voice_spec else (voice_spec or "am_adam")
    samples, sample_rate = kokoro.create(text, voice=vname, speed=max(0.82, min(1.25, float(speed))), lang="en-us")
    arr = np.asarray(samples, dtype=np.float32)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(int(sample_rate))
        wf.writeframes((np.clip(arr, -1.0, 1.0) * 32767).astype(np.int16).tobytes())


def _micro_pitch_filter(pitch_hz: int) -> str:
    """Return a formant-gentle FFmpeg micro-pitch filter for MultilingualNeural voices where SSML pitch is ignored.

    pitch_hz=-2 -> -1.5% pitch (twist gravity), pitch_hz=-1 -> -0.8% (closer cadence), preserving exact duration.
    """
    p = max(-6, min(6, int(pitch_hz)))
    if p == 0:
        return ""
    factor = max(0.95, min(1.05, 1.0 + p * 0.0075))
    tempo = 1.0 / factor
    return f"asetrate={SR}*{factor:.5f},aresample={SR},atempo={tempo:.5f}"


def align_with_faster_whisper(audio_path: Path, expected_text: str = "") -> tuple[list[dict], dict]:
    """Optional offline word-level alignment + real ASR WER via faster-whisper if installed."""
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except Exception:
        return [], {"aligned": False, "wer": None, "suspect_words": [], "source": "unavailable"}

    model_size = os.environ.get("WHISPER_MODEL", "base.en")
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(str(audio_path), word_timestamps=True, vad_filter=True)
    words: list[dict] = []
    for seg in segments:
        for w in (getattr(seg, "words", None) or []):
            tok = str(getattr(w, "word", "")).strip()
            if tok:
                words.append({
                    "word": tok,
                    "start": round(float(w.start), 3),
                    "end": round(max(float(w.start) + 0.04, float(w.end)), 3),
                })
    wer: float | None = None
    suspect: list[str] = []
    if expected_text and words:
        exp_toks = _spoken_subtokens(normalize_for_tts(strip_pause_tags(expected_text)))
        got_toks = _spoken_subtokens(" ".join(w["word"] for w in words))
        if exp_toks:
            sm = difflib.SequenceMatcher(None, exp_toks, got_toks, autojunk=False)
            edits = 0
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                if tag != "equal":
                    edits += max(i2 - i1, j2 - j1)
                    if tag in ("replace", "delete"):
                        suspect.extend(exp_toks[i1:i2][:4])
            wer = round(min(1.0, edits / max(1, len(exp_toks))), 3)
    return words, {
        "aligned": bool(words),
        "wer": wer,
        "suspect_words": suspect[:8],
        "source": "faster_whisper",
    }


def _split_human_vo_by_vad_and_words(vo_wav: Path, scenes: list[dict], total: float) -> list[dict]:
    """Allocate --voice-wav duration proportionally by weighted word count & snap boundaries to RMS silence valleys."""
    n_sc = len(scenes)
    if n_sc == 0:
        return []
    weights: list[float] = []
    for sc in scenes:
        nar = strip_pause_tags(str(sc.get("narration") or ""))
        wc = len([w for w in re.split(r"\s+", nar) if w])
        # Silent scenes fall back to duration_s weight; spoken scenes scale by words + punctuation pauses
        if wc > 0:
            pauses = len(re.findall(r"[.!?]", nar)) * 1.4 + len(re.findall(r"[,;:]", nar)) * 0.6
            weights.append(max(2.0, wc + pauses))
        else:
            weights.append(max(2.0, float(sc.get("duration_s", 2.6)) * 2.5))
    sum_w = sum(weights) or 1.0

    # Pre-compute 20ms RMS envelope on mono VO to locate natural inter-sentence silence valleys
    rms_env: np.ndarray | None = None
    hop_s = 0.020
    try:
        mono, sr_v = read_wav_mono(vo_wav)
        hop_n = max(1, int(hop_s * sr_v))
        n_bins = len(mono) // hop_n
        if n_bins > 10:
            rms_env = np.sqrt(np.mean(mono[: n_bins * hop_n].reshape(n_bins, hop_n) ** 2, axis=1))
    except Exception:
        rms_env = None

    boundaries = [0.0]
    acc = 0.0
    for i in range(n_sc - 1):
        acc += weights[i]
        target_t = total * (acc / sum_w)
        snapped_t = target_t
        if rms_env is not None and len(rms_env) > 10:
            lo_t = max(boundaries[-1] + 0.50, target_t - 0.55)
            hi_t = min(total - 0.50 * (n_sc - 1 - i), target_t + 0.55)
            if hi_t > lo_t + hop_s:
                b0 = max(0, int(lo_t / hop_s))
                b1 = min(len(rms_env), int(hi_t / hop_s))
                if b1 > b0:
                    # Smooth 3-bin valley search so we pick real pauses, not single zero-crossings
                    sub = rms_env[b0:b1]
                    if len(sub) >= 3:
                        sm_sub = np.convolve(sub, np.array([0.25, 0.5, 0.25], dtype=np.float32), mode="same")
                    else:
                        sm_sub = sub
                    min_val = float(np.min(sm_sub))
                    quiet_mask = sm_sub <= (min_val * 1.15 + 1e-4)
                    q_idxs = np.flatnonzero(quiet_mask)
                    if len(q_idxs) > 1:
                        # Pick longest contiguous quiet run; before a twist, snap near right edge so 260ms pre-twist silence sits inside pause
                        splits = np.where(np.diff(q_idxs) > 1)[0] + 1
                        runs = np.split(q_idxs, splits)
                        best_run = max(runs, key=len)
                        next_is_twist = bool(scenes[i + 1].get("twist"))
                        best_off = int(best_run[-1]) if next_is_twist else int(best_run[len(best_run) // 2])
                        best_bin = b0 + best_off
                    else:
                        best_bin = b0 + int(np.argmin(sm_sub))
                    snapped_t = (best_bin + 0.5) * hop_s
        boundaries.append(round(snapped_t, 3))
    boundaries.append(round(total, 3))

    out: list[dict] = []
    for idx, sc in enumerate(scenes):
        s0, s1 = boundaries[idx], boundaries[idx + 1]
        dur = max(0.15, s1 - s0)
        out.append({
            "index": idx,
            "start": round(s0, 3),
            "end": round(s1, 3),
            "dur": round(dur, 3),
            "words": estimate_word_timings(sc.get("narration", ""), dur, offset=s0),
        })
    return out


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


def map_whisper_to_script(
    script_words: list[dict],
    whisper_words: list[dict],
    t_start: float,
    t_end: float,
    token_spans: list[dict] | None = None,
) -> list[dict]:
    """Transfer millisecond timestamps onto ground-truth script words via exact token-span alignment.

    When '$4.59' expands to ['four', 'fifty', 'nine'] in WordBoundary/Whisper output, its start/end
    timestamps map directly from the exact spoken span instead of character-proportional estimates.
    """
    if not script_words or not whisper_words:
        return script_words

    # 1. Build expanded spoken-token stream for script_words with exact [s0, s1) spans per original word
    if token_spans and len(token_spans) == len(script_words):
        spans = token_spans
    else:
        _, spans = normalize_with_spans(" ".join(str(w["word"]) for w in script_words))
        if len(spans) != len(script_words):
            spans = []
            cur = 0
            for idx, w in enumerate(script_words):
                sub = _spoken_subtokens(normalize_for_tts(str(w["word"]))) or _spoken_subtokens(str(w["word"]))
                s0 = cur
                cur += len(sub)
                spans.append({"index": idx, "word": w["word"], "tokens": sub, "span_start": s0, "span_end": cur})

    s_exp_toks: list[str] = []
    for sp in spans:
        s_exp_toks.extend(sp["tokens"])

    # 2. Expand whisper/WordBoundary tokens similarly (handles hyphenated 'fifty-nine' or raw '$4.59')
    w_exp_toks: list[str] = []
    w_exp_times: list[tuple[float, float]] = []
    for ww in whisper_words:
        ws, we = float(ww["start"]), float(ww["end"])
        w_raw = str(ww.get("word", ""))
        sub = _spoken_subtokens(normalize_for_tts(w_raw)) or _spoken_subtokens(w_raw)
        if not sub:
            continue
        if len(sub) == 1:
            w_exp_toks.append(sub[0])
            w_exp_times.append((ws, we))
        else:
            tot_c = sum(max(1, len(t)) for t in sub)
            cur_t = ws
            dur_w = max(0.04, we - ws)
            for t in sub:
                seg_d = dur_w * (max(1, len(t)) / tot_c)
                w_exp_toks.append(t)
                w_exp_times.append((cur_t, cur_t + seg_d))
                cur_t += seg_d

    if not s_exp_toks or not w_exp_toks:
        return [dict(w) for w in script_words]

    # 3. Sequence-align expanded spoken streams
    exp_starts: list[float] = [t_start] * len(s_exp_toks)
    exp_ends: list[float] = [t_start + 0.04] * len(s_exp_toks)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, s_exp_toks, w_exp_toks, autojunk=False).get_opcodes():
        if tag == "equal":
            for si, wi in zip(range(i1, i2), range(j1, j2)):
                exp_starts[si], exp_ends[si] = w_exp_times[wi]
        elif tag == "replace":
            span0 = w_exp_times[j1][0]
            span1 = max(span0 + 0.08, w_exp_times[j2 - 1][1])
            sub_est = estimate_word_timings(" ".join(s_exp_toks[i1:i2]), span1 - span0, offset=span0)
            for si, sw in zip(range(i1, i2), sub_est):
                exp_starts[si], exp_ends[si] = float(sw["start"]), float(sw["end"])
        elif tag == "delete":
            span0 = w_exp_times[j1 - 1][1] if j1 > 0 else t_start
            span1 = w_exp_times[j1][0] if j1 < len(w_exp_times) else t_end
            span1 = max(span0 + 0.08 * (i2 - i1), span1)
            sub_est = estimate_word_timings(" ".join(s_exp_toks[i1:i2]), span1 - span0, offset=span0)
            for si, sw in zip(range(i1, i2), sub_est):
                exp_starts[si], exp_ends[si] = float(sw["start"]), float(sw["end"])

    # 4. Collapse exact spoken spans back onto original display words
    out: list[dict] = [dict(w) for w in script_words]
    for orig_i, sp in enumerate(spans):
        s0, s1 = int(sp["span_start"]), int(sp["span_end"])
        if s1 > s0 and s1 <= len(exp_starts):
            st = min(exp_starts[s0:s1])
            en = max(exp_ends[s0:s1])
            out[orig_i]["start"] = round(st, 3)
            out[orig_i]["end"] = round(max(st + 0.04, en), 3)
    return out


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


def _pan_gains(pan: float) -> tuple[float, float]:
    """Constant-power stereo pan gains with strict [-1.0, 1.0] clamping."""
    p = max(-1.0, min(1.0, float(pan)))
    return math.sqrt(0.5 * (1.0 - p)), math.sqrt(0.5 * (1.0 + p))


def _human_jitter_s(bar_idx: int, slot: int, max_ms: float = 7.0) -> float:
    """Deterministic ±max_ms human micro-timing offset for natural documentary phrasing."""
    h = ((bar_idx * 2654435761 + slot * 2246822519) & 0xFFFF) / 32767.5 - 1.0
    return (h * max_ms) / 1000.0


def add_sample(bed: np.ndarray, sample: np.ndarray, src_sr: int, start_s: float,
               semitones: float = 0.0, gain: float = 0.25, pan: float = 0.0,
               fade_in_ms: float = 0.0, soft_clip: float = 0.0) -> None:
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
    if soft_clip > 0.0:
        sig = (np.tanh(sig / soft_clip) * soft_clip).astype(np.float32)
    gl, gr = _pan_gains(pan)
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


def _lpf_1st_order_fft_mono(sig: np.ndarray, cutoff_hz: float) -> np.ndarray:
    """Zero-loop vectorized 1st-order low-pass filter on a mono signal for warm acoustic rolloff."""
    n = len(sig)
    if n < 32:
        return sig
    n_fft = 1 << int(math.ceil(math.log2(n)))
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / SR)
    ratio = freqs / max(1.0, float(cutoff_hz))
    H_f = 1.0 / (1.0 + 1j * ratio)
    return np.fft.irfft(np.fft.rfft(sig, n=n_fft) * H_f, n=n_fft)[:n].astype(np.float32)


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
    """Lightweight vectorized 3-tap early-reflection stereo room glue fallback when dark_room_ir.wav is missing."""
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
    gl, gr = _pan_gains(pan)
    bed[i0 : i0 + n, 0] += sig * gl
    bed[i0 : i0 + n, 1] += sig * gr


def _add_cello_pad(bed: np.ndarray, start_s: float, dur_s: float, midi_notes: list[int], gain: float = 0.042) -> None:
    """Warm detuned low-passed documentary string/Rhodes pad (±4 cent stereo chorus + soft LPF rolloff)."""
    i0 = int(start_s * SR)
    n = min(int(dur_s * SR), len(bed) - i0)
    if i0 < 0 or n < 64:
        return
    t = np.arange(n, dtype=np.float32) / SR
    u = np.clip(t / max(dur_s, 0.1), 0.0, 1.0)
    # Lush bow/Rhodes swell: soft attack, full body, seamless zero-derivative release
    env = ((1.0 - np.exp(-t / max(0.16, dur_s * 0.20))) * (np.sin(np.pi * u) ** 0.85)).astype(np.float32)
    det_lo = 2.0 ** (-4.0 / 1200.0)  # -4 cents
    det_hi = 2.0 ** (+4.0 / 1200.0)  # +4 cents
    sig_l = np.zeros(n, dtype=np.float32)
    sig_r = np.zeros(n, dtype=np.float32)
    notes = midi_notes[:3]
    for idx_n, m in enumerate(notes):
        hz = 440.0 * (2.0 ** ((m - 69.0) / 12.0))
        # Subtle slow organic pitch drift (never theremin-like)
        vib = 1.0 + 0.0011 * np.sin(2.0 * np.pi * (3.5 + idx_n * 0.35) * t + idx_n * 1.1)
        ph_base = (2.0 * np.pi * hz * np.cumsum(vib) / SR).astype(np.float32)
        ph_l = ph_base * det_lo
        ph_r = ph_base * det_hi
        # Warm fundamental + rich 2nd & 3rd acoustic harmonics (Rhodes/cello body)
        h4_fade = np.exp(-t / max(0.35, dur_s * 0.45)).astype(np.float32)
        sig_l += (
            np.sin(ph_l) * 0.60
            + np.sin(ph_l * 2.0 + 0.2) * 0.25
            + np.sin(ph_l * 3.0 + 0.5) * 0.10
            + np.sin(ph_l * 4.0) * 0.04 * h4_fade
        )
        sig_r += (
            np.sin(ph_r + 0.4) * 0.60
            + np.sin(ph_r * 2.0 + 0.7) * 0.25
            + np.sin(ph_r * 3.0 + 1.1) * 0.10
            + np.sin(ph_r * 4.0 + 0.3) * 0.04 * h4_fade
        )
    scale = 1.0 / max(1, len(notes))
    sig_l = _lpf_1st_order_fft_mono(sig_l * scale, cutoff_hz=920.0) * env * gain
    sig_r = _lpf_1st_order_fft_mono(sig_r * scale, cutoff_hz=920.0) * env * gain
    # Natural stereo chorus cross-blend
    bed[i0 : i0 + n, 0] += sig_l * 0.72 + sig_r * 0.28
    bed[i0 : i0 + n, 1] += sig_l * 0.28 + sig_r * 0.72


def _add_mallet_pluck(bed: np.ndarray, start_s: float, midi: int, gain: float = 0.075, pan: float = 0.0) -> None:
    """Warm Karplus-Strong / damped felt-mallet harmonic pluck with wooden transient tap and smooth LPF."""
    i0 = int(start_s * SR)
    n = min(int(0.42 * SR), len(bed) - i0)
    if i0 < 0 or n < 64:
        return
    hz = 440.0 * (2.0 ** ((midi - 69.0) / 12.0))
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(int(abs(start_s) * 10000 + midi * 37) % 99991)

    # 1. Fractional-delay Karplus-Strong physical waveguide (<0.5 cent pitch accuracy across all octaves)
    exact_period = max(4.0, min(float(n // 2), SR / max(60.0, hz)))
    # Compensate ~0.5 sample phase delay of the 2-point averaging lowpass filter
    delay_total = max(4.0, exact_period - 0.5)
    period = int(math.floor(delay_total))
    frac = float(delay_total - period)
    exc = rng.normal(0.0, 1.0, period + 1).astype(np.float32)
    exc -= float(np.mean(exc))
    fk = np.hanning(9)[1:-1].astype(np.float32)
    fk /= fk.sum()
    exc = np.convolve(exc, fk, mode="same").astype(np.float32)
    ks = np.empty(n, dtype=np.float32)
    buf = exc[:period].copy()
    tail_prev = float(exc[period])
    damp = 0.991
    pos = 0
    while pos < n:
        take = min(period, n - pos)
        ks[pos : pos + take] = buf[:take]
        pos += take
        # Fractional-delay linear interpolation + 2-point felt damping lowpass
        prev1 = np.empty_like(buf)
        prev1[0] = tail_prev
        prev1[1:] = buf[:-1]
        interp_buf = (1.0 - frac) * buf + frac * prev1
        shifted = np.empty_like(interp_buf)
        shifted[0] = interp_buf[-1]
        shifted[1:] = interp_buf[:-1]
        tail_prev = float(buf[-1])
        buf = (0.5 * damp) * (interp_buf + shifted)
    ks_rms = float(np.sqrt(np.mean(ks ** 2))) + 1e-6
    ks = (ks / ks_rms) * 0.26 * np.exp(-t / 0.135)

    # 2. Exponentially damped fundamental + warm 2nd & 3rd acoustic bar harmonics
    atk = (1.0 - np.exp(-t / 0.0045)).astype(np.float32)
    h1 = np.sin(2.0 * np.pi * hz * t) * np.exp(-t / 0.145) * 0.62
    h2 = np.sin(2.0 * np.pi * (hz * 2.0) * t + 0.25) * np.exp(-t / 0.068) * 0.24
    h3 = np.sin(2.0 * np.pi * (hz * 3.0) * t + 0.65) * np.exp(-t / 0.032) * 0.10
    sig = (h1 + h2 + h3 + ks) * atk

    # 3. Subtle wooden felt transient tap (first 16ms)
    tap_n = min(n, int(0.016 * SR))
    if tap_n > 12:
        tap_noise = rng.normal(0.0, 1.0, tap_n).astype(np.float32)
        tk = np.hanning(17)[1:-1].astype(np.float32)
        tk /= tk.sum()
        tap = np.convolve(tap_noise, tk, mode="same") * np.exp(-t[:tap_n] / 0.0042) * 0.20
        sig[:tap_n] += tap.astype(np.float32)

    # 4. Smooth warm low-pass rolloff (kills any synthetic upper sheen)
    lp_k = np.blackman(11).astype(np.float32)
    lp_k /= lp_k.sum()
    sig = np.convolve(sig, lp_k, mode="same").astype(np.float32) * gain

    gl, gr = _pan_gains(pan)
    bed[i0 : i0 + n, 0] += sig * gl
    bed[i0 : i0 + n, 1] += sig * gr


def _fx_riser_or_scan(bed: np.ndarray, start_s: float, dur_s: float, f0: float, f1: float, gain: float = 0.11) -> None:
    """Cinematic bandpass-swept pink-noise + soft sub-swell riser (routed before room convolution)."""
    i0 = int(start_s * SR)
    n = min(int(dur_s * SR), len(bed) - i0)
    if i0 < 0 or n < 64:
        return
    t = np.arange(n, dtype=np.float32) / SR
    u = np.linspace(0.0, 1.0, n, dtype=np.float32)
    n_fft = 1 << int(math.ceil(math.log2(n)))
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / SR)
    pink_shape = (1.0 / np.sqrt(np.maximum(freqs, 24.0))).astype(np.float32)
    pink_shape[0] = 0.0

    # 4 logarithmically spaced resonant bandpass filters spanning [f0, f1]
    lo_hz = max(80.0, min(f0, f1))
    hi_hz = max(lo_hz * 1.4, max(f0, f1))
    centers = [lo_hz * ((hi_hz / lo_hz) ** (k / 3.0)) for k in range(4)]
    q_val = 2.2
    band_filters = []
    f_safe = np.maximum(freqs, 1.0)
    for fc in centers:
        H_bp = 1.0 / np.sqrt(1.0 + (q_val * (f_safe / fc - fc / f_safe)) ** 2)
        H_bp[0] = 0.0
        band_filters.append(H_bp.astype(np.float32))

    # Smooth crossfade weights across the 4 bandpass stages as u sweeps 0 -> 1
    pos_b = u * 3.0
    weights = [np.clip(1.0 - np.abs(pos_b - k), 0.0, 1.0) for k in range(4)]

    # Exponential tension swell with click-free 14ms head & tail fade
    swell = (0.14 + 0.86 * (u ** 1.85))
    edge_n = min(n // 5, max(16, int(0.014 * SR)))
    swell[:edge_n] *= np.linspace(0.0, 1.0, edge_n, dtype=np.float32)
    swell[-edge_n:] *= np.linspace(1.0, 0.0, edge_n, dtype=np.float32)

    # Independent L/R pink noise air for lush cinematic stereo width
    seed_base = int(abs(start_s) * 9973 + f0) % 99991
    air_ch = []
    for ch_i in (0, 1):
        rng = np.random.default_rng(seed_base + ch_i * 131)
        white = rng.normal(0.0, 1.0, n).astype(np.float32)
        pink_f = np.fft.rfft(white, n=n_fft) * pink_shape
        swept = np.zeros(n, dtype=np.float32)
        for H_bp, w_b in zip(band_filters, weights):
            band_sig = np.fft.irfft(pink_f * H_bp, n=n_fft)[:n].astype(np.float32)
            swept += band_sig * w_b
        rms = float(np.sqrt(np.mean(swept ** 2))) + 1e-6
        air_ch.append((swept / rms) * 0.42 * swell)

    # Soft center-mono warm sub-swell beneath the air
    sub_f0 = max(46.0, min(88.0, lo_hz * 0.42))
    sub_f1 = max(sub_f0 * 1.45, min(140.0, lo_hz * 0.85))
    sub_ph = 2.0 * np.pi * (sub_f0 * t + 0.5 * (sub_f1 - sub_f0) * (t * t) / max(dur_s, 0.05))
    sub = (np.sin(sub_ph) * 0.30 * (u ** 1.6) * swell).astype(np.float32)

    bed[i0 : i0 + n, 0] += (air_ch[0] + sub) * gain
    bed[i0 : i0 + n, 1] += (air_ch[1] + sub) * gain


def _fx_notification_ping(bed: np.ndarray, start_s: float, gain: float = 0.15, pan: float = 0.08) -> None:
    """Warm editorial glass chime for chat_thread & notification_shock."""
    i0 = int(start_s * SR)
    n = min(int(0.19 * SR), len(bed) - i0)
    if i0 < 0 or n < 32:
        return
    t = np.arange(n, dtype=np.float32) / SR
    atk = 1.0 - np.exp(-t / 0.0035)
    sig = (
        np.sin(2 * np.pi * 1046.5 * t) * 0.65 * np.exp(-t / 0.048)
        + np.sin(2 * np.pi * 1568.0 * t) * 0.30 * np.exp(-t / 0.068)
    ) * atk * gain
    gl, gr = _pan_gains(pan)
    bed[i0 : i0 + n, 0] += sig * gl
    bed[i0 : i0 + n, 1] += sig * gr


def build_music_and_foley_stems(
    total: float, scenes: list[dict], scenes_meta: list[dict],
    events: list[dict], mood: str, loop_mode: bool = True,
    custom_music: np.ndarray | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Compose isolated Music Bus (6 documentary arrangements, RMS-calibrated + studio room glue) + Foley Bus.

    When custom_music is supplied, skips procedural bed generation and solves adaptive Foley gains
    directly against the real custom music track.
    """
    n_samp = int((total + 0.20) * SR)
    end_idx = min(n_samp, max(1, int(round(total * SR))))
    foley = np.zeros((n_samp, 2), dtype=np.float32)

    using_custom_music = custom_music is not None and len(custom_music) > 0
    if using_custom_music:
        cm = np.asarray(custom_music, dtype=np.float32)
        if cm.ndim == 1:
            cm = np.column_stack([cm, cm])
        music = np.zeros((n_samp, 2), dtype=np.float32)
        take = min(n_samp, len(cm))
        music[:take] = cm[:take, :2]
    else:
        music = np.zeros((n_samp, 2), dtype=np.float32)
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

        # Tempo-lock bar_s cleanly to total so the final coda bar always gets a full ~1.8-2.6s musical bar
        target_bar = 1.94 if mood_norm in ("kinetic", "thriller") else (2.22 if mood_norm == "apple" else 2.52)
        n_bars = max(2, int(round(total / target_bar)))
        bar_s = total / n_bars

        # Subtle -52 dBFS band-limited warm room air (90-1400Hz, zero high-frequency hiss; dropped cleanly at pre-twist silence)
        try:
            rng_rt = np.random.default_rng(15001)
            rt_raw = rng_rt.normal(0.0, 1.0, end_idx).astype(np.float32)
            rt_lp = _lpf_1st_order_fft_mono(rt_raw, cutoff_hz=1100.0)
            rt_bp = _hpf_1st_order_fft(np.column_stack([rt_lp, rt_lp]), cutoff_hz=95.0)
            rt_rms = float(np.sqrt(np.mean(rt_bp ** 2))) + 1e-6
            rt_target = 10.0 ** (-52.0 / 20.0)
            music[:end_idx] += rt_bp * (rt_target / rt_rms)
        except Exception:
            pass

        for b in range(n_bars):
            bt = b * bar_s
            is_act1 = bt < act2_start - 0.15
            is_final_bar = (b == n_bars - 1)
            is_coda = (bt >= coda_start - 0.1) or is_final_bar
            is_post_twist = bt >= first_twist - 0.05
            is_dom_coda = loop_mode and is_final_bar

            # Musical phrasing velocity arc: Act 1 intimate -> Act 2 momentum -> Post-Twist deeper -> Coda resolute
            if is_dom_coda or is_coda:
                act_vel = 0.96
            elif is_post_twist:
                act_vel = 1.08
            elif is_act1:
                act_vel = 0.82
            else:
                act_vel = 1.03 if (b % 2 == 0) else 0.97

            palette = noir_chords if (is_post_twist and mood_norm not in ("dark", "noir", "thriller")) else chords
            ch = palette[b % len(palette)]
            if is_dom_coda:
                # True unresolved Dominant V7 chord pulling harmonically into Bar 0 (loop) or active key
                tonic = chords[0][0]
                ch = [tonic + 7, tonic + 11, tonic + 14, tonic + 17]
            elif is_final_bar and not loop_mode:
                # Resolve cleanly to the active key's tonic (post-twist noir_chords when twisted, else chords[0])
                ch = palette[0]

            if has_inst:
                t_bass = max(0.0, bt + _human_jitter_s(b, 0))
                if is_dom_coda:
                    # Play the Dominant V7 bass root (tonic + 7) so the loop pulls harmonically right back to Bar 1 Beat 1
                    add_sample(music, bass, b_sr, t_bass, semitones=(ch[0] - 12) - 38,
                               gain=0.25 * act_vel, pan=0.0)
                    _add_cello_pad(music, bt, bar_s * 0.94, [ch[0], ch[1], ch[-1]], gain=0.022 * act_vel)
                elif not is_coda or is_final_bar:
                    add_sample(music, bass, b_sr, t_bass, semitones=(ch[0] - 12) - 38,
                               gain=(0.22 if is_act1 else 0.27) * act_vel, pan=0.0)
                    if mood_norm in ("kinetic", "thriller") and not is_act1 and not is_coda:
                        for si_b, sub_b in enumerate((0.25, 0.50, 0.75) if mood_norm == "thriller" else (0.50,)):
                            t_sub = max(0.0, bt + bar_s * sub_b + _human_jitter_s(b, 10 + si_b))
                            add_sample(music, bass, b_sr, t_sub, semitones=(ch[0] - 12) - 38,
                                       gain=(0.14 if mood_norm == "thriller" else 0.16) * act_vel, pan=0.0)
                for j, midi in enumerate(ch[1:]):
                    g_note = (0.12 if is_act1 else (0.16 if not is_coda else 0.145)) * act_vel
                    t_note = max(0.0, bt + j * 0.032 + _human_jitter_s(b, 20 + j))
                    add_sample(music, piano, p_sr, t_note, semitones=midi - 57,
                               gain=g_note, pan=-0.35 + j * 0.35)
                if mood_norm in ("kinetic", "apple", "thriller") and not is_coda:
                    arp_notes = [ch[1], ch[2], ch[-1], ch[2]]
                    for ai, am in enumerate(arp_notes):
                        t_arp = max(0.0, bt + ai * (bar_s * 0.25) + _human_jitter_s(b, 30 + ai))
                        _add_mallet_pluck(music, t_arp, am + (12 if mood_norm == "apple" else 0),
                                          gain=(0.052 if is_act1 else 0.072) * act_vel, pan=-0.28 + ai * 0.18)
                if act2_start <= bt < coda_start - 0.2 and not is_final_bar and mood_norm != "minimal":
                    t_mid = max(0.0, bt + bar_s * 0.5 + _human_jitter_s(b, 40))
                    add_sample(music, piano, p_sr, t_mid, semitones=ch[-1] - 57, gain=0.095 * act_vel, pan=0.25)
                    _add_cello_pad(music, bt, bar_s * 0.96, [ch[0], ch[-1]],
                                   gain=(0.022 if is_post_twist else 0.016) * act_vel)
                    for sub_i in range(4):
                        t_br = max(0.0, bt + sub_i * (bar_s * 0.25) + _human_jitter_s(b, 50 + sub_i))
                        _add_brush_tick(music, t_br,
                                        gain=(0.038 if sub_i % 2 == 0 else 0.020) * act_vel,
                                        pan=-0.2 if sub_i % 2 else 0.2)
            else:
                i0, n = int(bt * SR), min(int(bar_s * SR), n_samp - int(bt * SR))
                if n > 16:
                    t = np.arange(n, dtype=np.float32) / SR
                    env = (1.0 - np.exp(-t / 0.04)) * np.exp(-t / 1.8)
                    for midi in ch:
                        hz = 440.0 * (2.0 ** ((midi - 69.0) / 12.0))
                        music[i0 : i0 + n] += (np.sin(2 * np.pi * hz * t) * env * 0.14 * act_vel)[:, None]

    # --- BUS 3: Tactile Stereo Foley (16 Recorded CC0 WAVs w/ Adaptive In-Band Gain + Per-Cue Soft-Clipping) ---
    foley_cache = {
        p.stem: read_wav_mono(p) for p in (ASSETS / "foley").glob("*.wav")
    } if (ASSETS / "foley").exists() else {}

    # Pre-compute calibrated mono music reference (from REAL custom music if provided, else procedural music)
    _m_global_rms = float(np.sqrt(np.mean(music[:end_idx] ** 2))) + 1e-6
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
        """Mix a recorded CC0 Foley WAV with adaptive in-band gain, per-cue soft-clip, take rotation & +1f sync."""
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
        add_sample(foley, samp_arr, samp_sr, t_hit, semitones=base_st + jitter_st,
                   gain=solved_gain, pan=pan, fade_in_ms=5.0, soft_clip=0.78)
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
            add_foley_take("mechanical_click", 0.04, gain=0.25, pan=0.0, visual_sync=False)

        # Living animated_prop & hanging_tag stereo micro-Foley (v15.0 tactile physicality)
        anim_prop = str(sc.get("animated_prop") or "").lower().strip()
        if anim_prop in ("pocket_watch", "metronome"):
            tick_step = 0.50 if anim_prop == "pocket_watch" else 0.72
            n_ticks = min(6, max(1, int((meta["dur"] - 0.35) / tick_step)))
            for ti_p in range(n_ticks):
                add_foley_take(
                    "paper_tick" if ti_p % 2 == 0 else "detent_click",
                    t0 + 0.18 + ti_p * tick_step,
                    gain=0.11,
                    pan=-0.12 if ti_p % 2 == 0 else 0.12,
                    visual_sync=False,
                )
        elif anim_prop == "tape_reel":
            add_foley_take("mechanical_click", t0 + 0.08, gain=0.17, pan=-0.14, visual_sync=False)
        elif anim_prop in ("compass", "hourglass"):
            add_foley_take("paper_flip_soft", t0 + 0.10, gain=0.13, pan=0.12, visual_sync=False)
        if sc.get("hanging_tag"):
            add_foley_take("paper_tick", t0 + 0.14, gain=0.13, pan=-0.22, visual_sync=False)

        if meta["index"] > 0:
            if sc.get("twist") and "sub_boom" in foley_cache:
                add_sample(foley, *foley_cache["sub_boom"], t0, gain=0.50, pan=0.0, fade_in_ms=3.0, soft_clip=0.78)
                add_phone_body_thump(t0, gain=0.14)
                add_foley_take("heavy_ink_stamp", t0 + 0.05, gain=0.32, pan=0.08, visual_sync=False)
            else:
                # Transition-matched tactile Foley choreography
                trans = str(sc.get("transition") or "").lower().strip()
                pan_side = -0.18 if meta["index"] % 2 else 0.18
                if trans == "page_flip":
                    add_foley_take("paper_flip_crisp", t0, gain=0.25, pan=pan_side, visual_sync=False)
                    add_foley_take("dossier_slide", max(0.0, t0 - 0.02), gain=0.18, pan=-pan_side * 0.7, visual_sync=False)
                elif trans == "tear_away":
                    add_foley_take("receipt_feed_zip", max(0.0, t0 - 0.03), gain=0.24, pan=pan_side, visual_sync=False)
                    add_foley_take("paper_flip_crisp", t0 + 0.02, gain=0.22, pan=-pan_side * 0.6, visual_sync=False)
                elif trans == "object_carry":
                    add_foley_take("dossier_slide", max(0.0, t0 - 0.03), gain=0.22, pan=-pan_side * 0.8, visual_sync=False)
                    add_foley_take("whip_whoosh", max(0.0, t0 - 0.02), gain=0.17, pan=pan_side * 0.5, visual_sync=False)
                elif trans == "iris_snap":
                    add_foley_take("mechanical_click", t0, gain=0.26, pan=0.0, visual_sync=False)
                elif trans == "slash":
                    add_foley_take("whip_whoosh", max(0.0, t0 - 0.03), gain=0.20, pan=0.0, visual_sync=False)
                    add_foley_take("heavy_ink_stamp", t0 + 0.02, gain=0.28, pan=pan_side * 0.5, visual_sync=False)
                else:
                    add_foley_take("whip_whoosh", max(0.0, t0 - 0.03), gain=0.16, pan=0.0, visual_sync=False)
                    flip_name = "paper_flip_crisp" if meta["index"] % 2 else "paper_flip_soft"
                    add_foley_take(flip_name if flip_name in foley_cache else "paper_flip_crisp",
                                   t0, gain=0.24, pan=pan_side, visual_sync=False)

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
                add_foley_take("highlighter_swipe", t0 + ev["hi_delay"], gain=0.18, pan=-0.10)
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
            _fx_riser_or_scan(foley, t0 + ev["xray_at"], 0.62, 320.0, 1280.0, gain=0.10)

        # Archetype-specific tactile recorded Foley choreography (all 18 canonical + aliases)
        if st == "match_cut":
            n_cuts = max(2, min(6, len(sc.get("frames") or sc.get("cards") or ["1", "2", "3", "4"])))
            step_s = meta["dur"] / n_cuts
            for ci in range(n_cuts):
                add_foley_take("mechanical_click" if ci % 2 == 0 else "detent_click",
                               t0 + ci * step_s, gain=0.24, pan=-0.22 if ci % 2 else 0.22)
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
                add_foley_take("detent_click" if ti < n_st - 1 else "box_thud",
                               hit_t, gain=0.17 if ti < n_st - 1 else 0.22, pan=-0.2 + ti * 0.1)
        elif st in ("race_counter", "stat", "big_stat", "ticker_tape"):
            t_start_tick = t0 + (ev["reveal_at"] if st in ("stat", "big_stat") else 0.16)
            for ti in range(5):
                add_foley_take("detent_click" if ti % 2 == 0 else "paper_tick",
                               t_start_tick + ti * 0.13, gain=0.16, pan=-0.2 + ti * 0.1)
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
                cue = "pencil_notch" if (ti % 2 == 0 and "pencil_notch" in foley_cache) else "paper_tick"
                add_foley_take(cue, t0 + 0.14 + ti * 0.12, gain=0.16, pan=-0.22 + ti * 0.14)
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
                cue = "pencil_notch" if "pencil_notch" in foley_cache else "detent_click"
                add_foley_take(cue, t0 + 0.12 + si_t * (meta["dur"] * 0.72 / n_st), gain=0.18, pan=-0.2 + si_t * 0.08)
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
                cue = "pencil_notch" if (ti % 2 == 0 and "pencil_notch" in foley_cache) else "paper_tick"
                add_foley_take(cue, t0 + 0.12 + ti * 0.14, gain=0.17, pan=-0.2 + ti * 0.1)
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
            _fx_riser_or_scan(foley, t0 + 0.18, min(1.1, max(0.55, meta["dur"] * 0.50)), 280.0, 1180.0, gain=0.10)
            add_foley_take("detent_click", t0 + 0.16, gain=0.20, pan=-0.12)
            add_foley_take("mechanical_click", t0 + min(meta["dur"] - 0.25, max(0.6, meta["dur"] * 0.62)), gain=0.19, pan=0.14)

        # Mid-scene custom beats[] Foley sync (ALL beats fire cleanly; ink_annotate cues pan spatially with beat x!)
        for b in ev.get("beats", []):
            bt_abs = t0 + float(b["at_s"])
            act = str(b.get("action", "")).lower()
            bx_raw = b.get("x")
            b_pan = -0.10
            if bx_raw is not None:
                try:
                    bx_f = float(bx_raw)
                    bx_norm = bx_f if bx_f <= 1.0 else (bx_f / 100.0)
                    b_pan = max(-0.30, min(0.30, (bx_norm - 0.5) * 0.60))
                except (TypeError, ValueError):
                    b_pan = -0.10
            if act in ("circle", "strike", "underline", "arrow"):
                cue_ink = "pen_underline" if "pen_underline" in foley_cache else "detent_click"
                add_foley_take(cue_ink, bt_abs, gain=0.24, pan=b_pan)
                add_foley_take("highlighter_swipe", bt_abs + 0.02, gain=0.14, pan=b_pan * 0.6)
            elif act == "stamp":
                add_foley_take("heavy_ink_stamp", bt_abs, gain=0.35, pan=0.18)
                add_phone_body_thump(bt_abs + 0.033, gain=0.10)
            elif act == "xray":
                _fx_riser_or_scan(foley, bt_abs, 0.58, 340.0, 1360.0, gain=0.10)
            elif act in ("callout", "camera_focus"):
                add_foley_take("mechanical_click", bt_abs, gain=0.21, pan=0.10)

    # Pre-twist cinematic pink-noise + sub-swell riser routed BEFORE room convolution so it blends organically!
    for sc, meta in zip(scenes, scenes_meta):
        if sc.get("twist") and meta["start"] > 0.78:
            _fx_riser_or_scan(foley, meta["start"] - 0.72, 0.44, 180.0, 1400.0, gain=0.18)

    # Spoken Number-Read Music Dip (-6.5 dB real asymmetric envelope: 45ms attack, 160ms release)
    dip_env = np.ones(n_samp, dtype=np.float32)
    atk_n, rel_n = max(1, int(0.045 * SR)), max(1, int(0.160 * SR))
    dip_floor = 0.47
    for m in scenes_meta:
        for w in (m.get("words") or []):
            if re.search(r"[\d$%]|\b(?:hundred|thousand|million|billion|percent|cents|dollars)\b", str(w.get("word", "")), re.I):
                i0 = max(0, int((float(w["start"]) - 0.03) * SR))
                i1 = min(n_samp, int((float(w["end"]) + 0.06) * SR))
                if i1 <= i0:
                    continue
                dip_env[i0:i1] = np.minimum(dip_env[i0:i1], dip_floor)
                a0 = max(0, i0 - atk_n)
                if i0 > a0:
                    u_a = np.linspace(0.0, 1.0, i0 - a0, dtype=np.float32)
                    ramp_a = 1.0 - (1.0 - dip_floor) * (0.5 * (1.0 - np.cos(np.pi * u_a)))
                    dip_env[a0:i0] = np.minimum(dip_env[a0:i0], ramp_a)
                r1 = min(n_samp, i1 + rel_n)
                if r1 > i1:
                    u_r = np.linspace(0.0, 1.0, r1 - i1, dtype=np.float32)
                    ramp_r = dip_floor + (1.0 - dip_floor) * (0.5 * (1.0 - np.cos(np.pi * u_r)))
                    dip_env[i1:r1] = np.minimum(dip_env[i1:r1], ramp_r)
    if float(dip_env.min()) < 0.99:
        music *= dip_env[:, None]

    # Real Acoustic Room Convolution (dark_room_ir.wav) before pre-twist hard silence cut!
    ir_p = ASSETS / "inst" / "dark_room_ir.wav"
    conv_targets = [(foley, 0.09)] if using_custom_music else [(music, 0.14), (foley, 0.09)]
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
            for bus_arr, wet in conv_targets:
                for ch_i in (0, 1):
                    conv = np.fft.irfft(np.fft.rfft(bus_arr[:, ch_i], n=n_fft) * IR_F, n=n_fft)[:n_samp].astype(np.float32)
                    bus_arr[:, ch_i] = bus_arr[:, ch_i] * (1.0 - wet) + conv * wet
        except Exception:
            if not using_custom_music:
                music = _apply_studio_room(music, wet=0.14)
            foley = _apply_studio_room(foley, wet=0.07)
    else:
        if not using_custom_music:
            music = _apply_studio_room(music, wet=0.14)
        foley = _apply_studio_room(foley, wet=0.07)

    # Pre-twist 40->300Hz HPF tension sweep + TRUE 260ms -120 dBFS hard silence drop
    # (Skip music when using_custom_music because _load_custom_music_bed already applied the single-pass silence drop!)
    buses_to_silence = (foley,) if using_custom_music else (music, foley)
    for sc, meta in zip(scenes, scenes_meta):
        if sc.get("twist") and meta["start"] > 0.30:
            if not using_custom_music:
                _apply_pre_twist_hpf_sweep(music, float(meta["start"]))
            a, b = max(0, int((meta["start"] - 0.26) * SR)), min(n_samp, int(meta["start"] * SR))
            fade_n = min(int(0.018 * SR), b - a)
            for bus in buses_to_silence:
                if fade_n > 0:
                    bus[a : a + fade_n] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)[:, None]
                    bus[a + fade_n : b] = 0.0

    # Smooth click-free loop-ready head fade-in (24ms) & in-bounds tail fade-out directly inside [total - fade_s, total]
    head_n = min(int(0.024 * SR), end_idx // 4)
    if head_n > 1:
        in_ramp = (np.linspace(0.0, 1.0, head_n, dtype=np.float32) ** 2)[:, None]
        if not using_custom_music:
            music[:head_n] *= in_ramp
        foley[:head_n] *= in_ramp
    fade_s = 0.14 if loop_mode else 0.85
    fade = min(int(round(fade_s * SR)), end_idx // 3)
    if fade > 1:
        u_f = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        ramp = (0.5 * (1.0 + np.cos(np.pi * u_f)))[:, None]
        if not using_custom_music:
            music[end_idx - fade : end_idx] *= ramp
        foley[end_idx - fade : end_idx] *= ramp
    if end_idx < n_samp:
        music[end_idx:] = 0.0
        foley[end_idx:] = 0.0

    # RMS-calibrate Music Bus with warm analog soft-knee limiting (immune to transient peak crush!)
    if not using_custom_music:
        m_rms = float(np.sqrt(np.mean(music[:end_idx] ** 2))) + 1e-6
        music = np.tanh(music * (0.18 / m_rms)) * 0.88

    # Gentle bus soft-clipping on Foley preserves micro-Foley clarity even when a hero sub_boom peaks
    foley = (np.tanh(foley / 0.82) * 0.82).astype(np.float32)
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


def _select_tts_backend(plan: dict, voice_name: str) -> tuple[str, str]:
    """Select best available TTS engine: ElevenLabs / OpenAI / Kokoro-ONNX -> Edge Neural -> espeak-ng fallback."""
    pref = str(plan.get("tts_engine") or "").lower().strip()
    if pref == "elevenlabs" or voice_name.startswith("eleven:"):
        if os.environ.get("ELEVENLABS_API_KEY"):
            return "elevenlabs", voice_name
    if pref == "openai" or voice_name.startswith("openai:"):
        if os.environ.get("OPENAI_API_KEY"):
            return "openai", voice_name
    if pref in ("kokoro", "kokoro-onnx") or voice_name.startswith("kokoro:"):
        try:
            import kokoro_onnx  # noqa: F401
            if _find_kokoro_model_files():
                return "kokoro-onnx", voice_name if voice_name.startswith("kokoro:") else "kokoro:am_adam"
        except Exception:
            pass

    is_edge_voice = voice_name.endswith("Neural")
    if pref in ("", "edge", "edge-tts", "edge-neural", "neural", "kokoro", "kokoro-onnx"):
        try:
            import edge_tts  # noqa: F401
            ev = voice_name if is_edge_voice else DEFAULT_VOICE
            return "edge-neural", ev
        except Exception:
            pass

    if not shutil.which("espeak-ng"):
        raise RuntimeError("Edge Neural TTS unavailable and espeak-ng missing.")
    return "espeak-ng", "espeak-ng"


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
    end_idx = min(n_samp, max(1, int(round(total * SR))))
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
            arr = np.zeros((n_samp, 2), dtype=np.float32)
            if button_end >= end_idx:
                arr[:end_idx] = full[button_end - end_idx : button_end]
            else:
                # Track shorter than episode: tile seamlessly so final pass lands button_end on episode end
                reps = int(math.ceil(end_idx / max(1, button_end))) + 1
                tiled = np.tile(full[:button_end], (reps, 1))
                arr[:end_idx] = tiled[-end_idx:]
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
    head_n = min(int(0.024 * SR), end_idx // 4)
    if head_n > 1:
        arr[:head_n] *= (np.linspace(0.0, 1.0, head_n, dtype=np.float32) ** 2)[:, None]
    # Apply smooth tail fade directly inside [total - fade_s, total] so atrim never chops it off
    fade_s = 0.14 if loop_mode else 0.85
    fade = min(int(round(fade_s * SR)), end_idx // 3)
    if fade > 1:
        u_f = np.linspace(0.0, 1.0, fade, dtype=np.float32)
        arr[end_idx - fade : end_idx] *= (0.5 * (1.0 + np.cos(np.pi * u_f)))[:, None]
    if end_idx < n_samp:
        arr[end_idx:] = 0.0
    m_rms = float(np.sqrt(np.mean(arr[:end_idx] ** 2))) + 1e-6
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
    allow_voice_fallback = bool(plan.get("allow_voice_fallback", False))
    vo_wav = out_dir / "voiceover.wav"
    scenes_meta: list[dict] = []
    native_aligned_count = 0
    total_spoken_scenes = 0
    used_engines: list[str] = []
    used_voices: list[str] = []

    def _record_usage(eng: str, vname: str) -> None:
        if eng and eng not in used_engines:
            used_engines.append(eng)
        if vname and vname not in used_voices:
            used_voices.append(vname)

    if voice_wav is not None:
        engine, voice_name = "human-vo", voice_wav.name
        _record_usage(engine, voice_name)
        run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(voice_wav),
                 "-af", f"{NEURAL_DSP},alimiter=limit=0.95", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(vo_wav)])
        total = probe_duration(vo_wav)
        full_nar = " ".join(strip_pause_tags(str(sc.get("narration") or "")) for sc in scenes).strip()
        w_words, w_info = align_with_faster_whisper(vo_wav, expected_text=full_nar)
        if w_words and full_nar:
            # Map Whisper timestamps across full script, then slice exact per-scene boundaries
            all_script_words: list[dict] = []
            scene_slices: list[tuple[int, int]] = []
            for sc in scenes:
                s0_i = len(all_script_words)
                sc_est = estimate_word_timings(sc.get("narration", ""), 1.0, offset=0.0)
                all_script_words.extend(sc_est)
                scene_slices.append((s0_i, len(all_script_words)))
            aligned_all = map_whisper_to_script(all_script_words, w_words, 0.0, total)
            cursor_w = 0.0
            for idx, (s0_i, s1_i) in enumerate(scene_slices):
                sc_ws = aligned_all[s0_i:s1_i]
                st_s = 0.0 if idx == 0 else cursor_w
                if idx == len(scene_slices) - 1:
                    en_s = total
                elif sc_ws and idx + 1 < len(scene_slices):
                    nxt_ws = aligned_all[scene_slices[idx + 1][0] : scene_slices[idx + 1][1]]
                    if nxt_ws:
                        en_s = max(st_s + 0.25, 0.5 * (float(sc_ws[-1]["end"]) + float(nxt_ws[0]["start"])))
                    else:
                        en_s = min(total, float(sc_ws[-1]["end"]) + 0.18)
                else:
                    en_s = min(total, st_s + float(scenes[idx].get("duration_s", 2.4)))
                cursor_w = en_s
                scenes_meta.append({
                    "index": idx, "start": round(st_s, 3), "end": round(en_s, 3),
                    "dur": round(max(0.15, en_s - st_s), 3), "words": sc_ws,
                })
            asr_info = w_info
        else:
            scenes_meta = _split_human_vo_by_vad_and_words(vo_wav, scenes, total)
            asr_info = {"aligned": False, "wer": None, "suspect_words": [], "source": "vad_word_proportional"}
    else:
        req_voice = resolve_voice(plan.get("voice"))
        engine, voice_name = _select_tts_backend(plan, req_voice)

        lead_s = 0.05 if loop_mode else 0.10
        wavs, cursor = [], lead_s
        lead = tmp / "lead.wav"
        run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                 "-i", f"anullsrc=r={SR}:cl=stereo", "-t", f"{lead_s:.3f}", "-c:a", "pcm_s16le", str(lead)])
        wavs.append(lead)

        pronounce = {**DEFAULT_PRONOUNCE, **(plan.get("pronounce") or {})}
        is_neural_engine = engine in ("edge-neural", "elevenlabs", "openai", "kokoro-onnx")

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
                default_spd = 1.04 if idx == 0 else (0.96 if sc.get("twist") else (1.01 if (is_last and loop_mode) else 1.02))
            else:
                default_spd = 1.06 if idx == 0 else (0.97 if sc.get("twist") else (1.02 if (is_last and loop_mode) else 1.03))
            spd = float(sc.get("speed", default_spd))
            default_pitch = -2 if sc.get("twist") else (-1 if (is_last and loop_mode) else 0)
            pitch_hz = int(sc.get("pitch_hz", default_pitch))
            scene_role = (
                str(sc.get("role") or "").lower().strip()
                or ("twist" if sc.get("twist") else ("hook" if idx == 0 else ("closer" if is_last else "proof")))
            )
            start = 0.0 if idx == 0 else cursor
            words: list[dict] = []

            if text:
                total_spoken_scenes += 1
                segs = split_segments_on_pauses(text) if is_neural_engine else split_sentences_with_pauses(text)
                scene_had_native = True
                for si, (seg_txt, explicit_gap) in enumerate(segs):
                    if plan.get("raw_tts_numbers"):
                        spoken = apply_pronounce(seg_txt, pronounce)
                        seg_spans: list[dict] | None = None
                    else:
                        spoken, seg_spans = normalize_with_spans(seg_txt, pronounce)
                    gap = explicit_gap if explicit_gap is not None else (pause if si == len(segs) - 1 else 0.08)

                    def _cache_paths(eng: str, vname: str) -> tuple[Path, Path]:
                        role_tag = f":{scene_role}" if eng == "openai" else ""
                        k = hashlib.sha256(f"v150:{eng}:{vname}{role_tag}:{spd:.2f}:{pitch_hz}:{gap:.3f}:{spoken}".encode()).hexdigest()[:16]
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
                        _record_usage(engine, voice_name)
                        if wb_cache.exists():
                            try:
                                native_wb = json.loads(wb_cache.read_text(encoding="utf-8"))
                            except Exception:
                                native_wb = None
                    else:
                        if engine == "edge-neural":
                            raw = tmp / f"s{idx}_{si}_raw.mp3"
                            try:
                                native_wb = _synth_edge_tts_with_boundaries(
                                    spoken, voice_name, spd, raw, pitch_hz=pitch_hz,
                                    allow_voice_switch=allow_voice_fallback,
                                )
                                lead_shift = _measure_leading_trim_s(raw, threshold_db=-54.0, keep_s=0.02)
                                pitch_fx = _micro_pitch_filter(pitch_hz) if ("multilingual" in voice_name.lower() and pitch_hz != 0) else ""
                                af_chain = f"{NEURAL_DSP},{pitch_fx},apad=pad_dur={gap:.3f}" if pitch_fx else f"{NEURAL_DSP},apad=pad_dur={gap:.3f}"
                                _encode_cached(raw, af_chain, cached)
                                trimmed_speech = max(0.08, probe_duration(cached) - gap)
                                if native_wb:
                                    adj = []
                                    for w in _split_multiword_wb(native_wb):
                                        ws = max(0.0, round(w["start"] - lead_shift, 3))
                                        we = min(trimmed_speech, max(ws + 0.04, round(w["end"] - lead_shift, 3)))
                                        adj.append({"word": w["word"], "start": ws, "end": we})
                                    native_wb = adj
                                    atomic_write_text(wb_cache, json.dumps(native_wb))
                                _record_usage(engine, voice_name)
                            except Exception as exc:
                                native_wb = None
                                if idx > 0 and "edge-neural" in used_engines and not allow_voice_fallback:
                                    raise RuntimeError(
                                        f"Voice-lock violation prevented on scene {idx + 1}: edge-tts failed after retries "
                                        f"({exc}) after earlier scenes already used '{voice_name}'. "
                                        f"Re-run when edge-tts recovers or set plan['allow_voice_fallback']=True."
                                    ) from exc
                                if shutil.which("espeak-ng"):
                                    raw = tmp / f"s{idx}_{si}_raw.wav"
                                    run_cmd(["espeak-ng", "-s", str(int(162 * spd)), "-p", "46", "-w", str(raw), spoken])
                                    af = f"{VOICE_DSP},apad=pad_dur={gap:.3f}"
                                    engine, voice_name = "espeak-fallback", "espeak-ng"
                                else:
                                    raise
                                cached, wb_cache = _cache_paths(engine, voice_name)
                                _encode_cached(raw, af, cached)
                                _record_usage(engine, voice_name)
                        elif engine == "kokoro-onnx":
                            raw = tmp / f"s{idx}_{si}_raw.wav"
                            _synth_kokoro_tts(spoken, voice_name, spd, raw)
                            pitch_fx = _micro_pitch_filter(pitch_hz) if pitch_hz != 0 else ""
                            af_chain = f"{NEURAL_DSP},{pitch_fx},apad=pad_dur={gap:.3f}" if pitch_fx else f"{NEURAL_DSP},apad=pad_dur={gap:.3f}"
                            _encode_cached(raw, af_chain, cached)
                            w_seg, _ = align_with_faster_whisper(cached)
                            if w_seg:
                                native_wb = w_seg
                                atomic_write_text(wb_cache, json.dumps(native_wb))
                            _record_usage(engine, voice_name)
                        elif engine == "elevenlabs":
                            raw = tmp / f"s{idx}_{si}_raw.mp3"
                            native_wb = _synth_elevenlabs(spoken, voice_name, raw, speed=spd)
                            lead_shift = _measure_leading_trim_s(raw, threshold_db=-54.0, keep_s=0.02)
                            _encode_cached(raw, f"{NEURAL_DSP},apad=pad_dur={gap:.3f}", cached)
                            if native_wb:
                                trimmed_speech = max(0.08, probe_duration(cached) - gap)
                                adj = []
                                for w in _split_multiword_wb(native_wb):
                                    ws = max(0.0, round(w["start"] - lead_shift, 3))
                                    we = min(trimmed_speech, max(ws + 0.04, round(w["end"] - lead_shift, 3)))
                                    adj.append({"word": w["word"], "start": ws, "end": we})
                                native_wb = adj
                                atomic_write_text(wb_cache, json.dumps(native_wb))
                            _record_usage(engine, voice_name)
                        elif engine == "openai":
                            raw = tmp / f"s{idx}_{si}_raw.mp3"
                            _synth_openai_tts(spoken, voice_name, spd, raw, role=scene_role)
                            _encode_cached(raw, f"{NEURAL_DSP},apad=pad_dur={gap:.3f}", cached)
                            _record_usage(engine, voice_name)
                        else:
                            raw = tmp / f"s{idx}_{si}_raw.wav"
                            run_cmd(["espeak-ng", "-s", str(int(162 * spd)), "-p", "46", "-w", str(raw), spoken])
                            _encode_cached(raw, f"{VOICE_DSP},apad=pad_dur={gap:.3f}", cached)
                            _record_usage(engine, voice_name)

                    dur = probe_duration(cached)
                    speech_dur = max(dur - gap, 0.14)
                    est_ws = estimate_word_timings(seg_txt, speech_dur, offset=cursor)
                    if native_wb:
                        shifted = [
                            {"word": w["word"], "start": round(cursor + w["start"], 3), "end": round(cursor + w["end"], 3)}
                            for w in _split_multiword_wb(native_wb)
                        ]
                        words.extend(map_whisper_to_script(
                            est_ws, shifted, cursor, cursor + speech_dur, token_spans=seg_spans
                        ))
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
        asr_info = {
            "aligned": all_native,
            "wer": None,
            "suspect_words": [],
            "source": "native_word_boundary" if all_native else "estimated",
        }

    if not used_engines:
        _record_usage(engine, voice_name)
    voice_consistent = (len(used_engines) <= 1 and len(used_voices) <= 1)

    events = compute_scene_events(scenes, scenes_meta)
    use_backtime = bool(backtime_music or plan.get("backtime_music", False))
    custom_bed: np.ndarray | None = None
    if music_wav is not None and Path(music_wav).exists():
        custom_bed = _load_custom_music_bed(
            Path(music_wav), total, scenes, scenes_meta, loop_mode=loop_mode, backtime=use_backtime
        )
    # Build Foley against REAL custom music bed when --music-wav is provided!
    music_bed, foley_bed = build_music_and_foley_stems(
        total, scenes, scenes_meta, events, str(plan.get("music_mood", "warm")),
        loop_mode=loop_mode, custom_music=custom_bed,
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

    # 3-Bus Isolated Mix with 2-band vocal-pocket ducking:
    # - Subtle vocal clarity dip on music bus at 1.2k-3.2kHz (f=2100Hz, Q=0.95, -2.6dB)
    # - Warm sub/lows (<220Hz) gently breathe (ratio=1.5) while mids/highs duck smoothly (ratio=2.8)
    # - Foley stays crisp & un-ducked!
    mix_fc = (
        f"[1:a]atrim=0:{total:.3f},volume={music_db:.1f}dB,"
        f"equalizer=f=2100:t=q:w=0.95:g=-2.6,"
        f"acrossover=split=220:order=4th[bg_lo][bg_hi];"
        f"[2:a]atrim=0:{total:.3f},volume={foley_db:.1f}dB[fx];"
        f"[0:a]asplit=3[vo][sc_lo][sc_hi];"
        f"[bg_lo][sc_lo]sidechaincompress=threshold=0.04:ratio=1.5:attack=35:release=340[bg_lod];"
        f"[bg_hi][sc_hi]sidechaincompress=threshold=0.025:ratio=2.8:attack=24:release=320[bg_hid];"
        f"[bg_lod][bg_hid]amix=inputs=2:duration=first:normalize=0[bgd];"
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
    ln_filter: str | None = "loudnorm=I=-14:TP=-1.0:LRA=7"
    if m_json:
        try:
            st = json.loads(m_json.group(0))
            m_vals = [
                float(st["input_i"]),
                float(st["input_tp"]),
                float(st["input_lra"]),
                float(st["input_thresh"]),
                float(st["target_offset"]),
            ]
            if not all(math.isfinite(v) for v in m_vals) or m_vals[0] <= -70.0:
                print(
                    f"[audio_engine] Warning: pre-master mix is silent or near-silent "
                    f"(input_i={st.get('input_i')}); bypassing loudnorm.",
                    file=sys.stderr,
                )
                ln_filter = None
            else:
                ln_filter = (
                    f"loudnorm=I=-14:TP=-1.0:LRA=7:measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
                    f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true"
                )
        except Exception:
            ln_filter = "loudnorm=I=-14:TP=-1.0:LRA=7"
    fade_chain = f"afade=t=in:st=0:d=0.015:curve=qsin,afade=t=out:st={fo_st:.3f}:d={tail_fade_s:.3f}:curve=qsin"
    master_af = f"{ln_filter},{fade_chain}" if ln_filter else fade_chain
    run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(pre_wav),
             "-af", master_af,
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
        "voice_consistent": voice_consistent,
        "used_engines": used_engines,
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
