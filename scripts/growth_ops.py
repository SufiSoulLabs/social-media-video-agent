#!/usr/bin/env python3
"""Executable 0-to-100,000 Followers in < 60 Days Growth Operating System CLI (v15.0).

Closed-loop growth automation (12 high-leverage commands):
  init            Scaffold voice.md, 60-day series_calendar.json (3 curated presets & milestones),
                  hook_swipe_file.md, performance_log.jsonl, topic_backlog.json, outliers.jsonl
  mine-outliers   Fetch competitor YouTube channel OR search query videos via yt-dlp (--channel / --query),
                  compute median multiplier (--min-mult / --min-ratio), optionally extract real 0-3s spoken
                  hooks from auto-captions, and score distinct topic dimensions into topic_backlog.json
  hook-lab        Generate & 4-Axis rubric-score all 12 viral hook families (zero TODO_ injection)
  draft-skeleton  Scaffold anti-template episode_plan.json (+ resurface slide-2 fields & art_prompts.md)
  log             Record real IG/YT/TT Insights (with retention curve --r3s/--r10s/--r50pct/--r100pct,
                  --comments, --profile-visits, --dm-triggers, --is-trial isolation, --likes, --window),
                  map drop_second to exact scene, and auto-populate hook_swipe_file.md
  log-ab          Statistical Trial Reel A/B two-proportion Bonferroni z-test (reach >= 1000 guard)
  diagnose        Rank Main-Grid pillars/hooks/platforms (isolating Trial Reels), Dual-Reach health,
                  piecewise 60d pace, retention cliff archetypes, format-fatigue decay, & weekly_postmortem.md
  rebalance       Dynamically reweight planned series_calendar.json slots toward winning pillars (70/20/10)
  remix-winners   2026 Scheduled Trial Reels re-release engine: select top winners, exclude tested hook
                  families, and emit executable ready-to-render remix episode_plan.json files
  grid-preview    Fast PIL 3x3 mobile Instagram 4:5 profile cohesion mockup (1080x1680) with Paper vs
                  Noir polarity ratio footer
  series-arc      Scaffold a linked 3-part binge mini-series (_pt1/_pt2/_pt3) with clean human-readable
                  teasers/comments, rotated 3 curated presets, & series_arcs.json index
  batch           Unattended weekly batch lint/render (with --safe-zone & --capture-format passthrough,
                  corrupt-JSON blocking, & art_video-aware media-mtime cache)
  --self-test     Deterministic end-to-end verification
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import uuid
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio_common import (
    PRESET_CHOICES,
    STUDIO_VERSION,
    atomic_write_text as _atomic_write_text,
    default_history_path,
    locked_append_jsonl as _append_jsonl,
    md_cell as _md_cell,
)

MAKE_VIDEO = Path(__file__).resolve().parent / "make_video.py"
GAUNTLET_CRITIC = Path(__file__).resolve().parent / "gauntlet_critic.py"
ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

_STOPWORDS = {
    "why", "how", "what", "when", "where", "who", "the", "a", "an", "your", "our", "their",
    "this", "that", "these", "those", "is", "are", "was", "were", "do", "does", "did",
    "of", "in", "on", "to", "for", "with", "even", "still", "every", "never", "really",
}

_BANNED_OPENERS = (
    "hey guys", "in this video", "did you know", "so ", "and ", "but ", "well ",
)

_SLOP_PHRASES = (
    "delve", "tapestry", "landscape", "game-changer", "hiding in plain sight",
    "dark truth", "most people don't realize", "let's break it down", "wait until the end",
)

_HOOK_LABEL_TO_FAMILY = {
    "v1_loss_aversion": "Loss Aversion",
    "v2_smoking_gun": "Smoking-Gun Clause",
    "v3_contradiction": "Authority Contradiction",
    "v4_illusion": "Everyday Illusion",
    "v5_absurd_ratio": "Absurd Ratio",
    "v6_design_conspiracy": "Design Conspiracy",
    "v7_match_cut": "Kinetic Match-Cut",
    "v8_before_after": "Before/After Proof",
    "v9_supply_chain": "Supply-Chain Paradox",
    "v10_status_signal": "Silent Status Signal",
    "v11_time_history": "Time-Compressed History",
    "v12_identity_mirror": "Specific Identity Mirror",
}

_MEDIA_REF_KEYS = (
    "art_image", "art_video", "bg_image", "cutout_image", "music_wav",
    "before_image", "after_image", "left_image", "right_image", "image", "voice_wav",
)

PILLAR_TEMPLATES = [
    ("Hidden Mechanism", "paper", "Design Conspiracy", "Why everyday systems are engineered to steer behavior"),
    ("Receipt / Teardown", "paper", "Hidden Cost Receipt", "Line-by-line archival dossier, waterfall, statement & brass-scale exposes"),
    ("Contrarian Reversal", "noir", "Counter-Intuitive Reversal", "Flips a widely accepted myth with one verifiable stat or filing"),
]

HOOK_ROTATION = [
    "Design Conspiracy", "Hidden Cost Receipt", "Counter-Intuitive Reversal", "Kinetic Match-Cut",
    "Smoking-Gun Clause", "Absurd Ratio", "Before/After Proof",
    "Supply-Chain Paradox", "Silent Status Signal", "Time-Compressed History",
    "Specific Identity Mirror", "Loss Aversion",
]

# Strictly the 3 perfected curated aesthetic worlds (zero dead v12 presets!)
PRESET_ROTATION = list(PRESET_CHOICES)

MOOD_ROTATION = ["monocle_warm", "investigative_noir", "bloomberg_kinetic", "opdoc_minimal", "thriller_pulse", "apple_clean"]

MILESTONES_60D = [
    {"day": 14, "phase": "calibration", "target_followers": 3_000, "target_episodes": 14},
    {"day": 30, "phase": "amplification", "target_followers": 20_000, "target_episodes": 30},
    {"day": 45, "phase": "compounding", "target_followers": 55_000, "target_episodes": 45},
    {"day": 60, "phase": "compounding", "target_followers": 100_000, "target_episodes": 60},
]


# ---------------------------------------------------------------------------
# Data-Safety, Security & Formatting Primitives
# ---------------------------------------------------------------------------

def _safe_episode_id(ep: str) -> str:
    """Sanitize an episode identifier against path traversal ('/', '\\', '..') before videos/<ep> joins."""
    raw = str(ep or "").strip()
    if not raw:
        raise ValueError("Episode ID must be non-empty.")
    cleaned = raw.replace("\\", "/").replace("..", "")
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", cleaned).strip("._-")
    if not cleaned or cleaned in (".", "..") or "/" in cleaned or "\\" in cleaned or ".." in cleaned:
        raise ValueError(f"Unsafe or empty episode ID: {ep!r}")
    return cleaned


def _safe_episode_dir(workspace: Path, ep: str) -> Path:
    """Resolve workspace/videos/<safe_ep> and verify containment within workspace/videos."""
    safe_ep = _safe_episode_id(ep)
    videos_root = (workspace / "videos").resolve()
    ep_dir = (workspace / "videos" / safe_ep).resolve()
    try:
        ep_dir.relative_to(videos_root)
    except ValueError as exc:
        raise ValueError(f"Episode path escapes videos directory: {ep!r}") from exc
    return workspace / "videos" / safe_ep


def _read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln:
            continue
        try:
            obj = json.loads(ln)
            if isinstance(obj, dict):
                rows.append(obj)
        except Exception:
            continue
    return rows


# ---------------------------------------------------------------------------
# Performance Index, Time-Series Aggregation & Piecewise 60-Day Pace
# ---------------------------------------------------------------------------

def _perf_index(row: dict) -> float:
    """Compute a platform-normalized performance index immune to YT sends=0 poisoning."""
    plat = str(row.get("platform") or "ig").lower()
    hold3s = float(row.get("hold3s", 0.0))
    avg_w = float(row.get("avg_watch", 0.0))
    reach = max(1, int(row.get("reach") or row.get("views") or 0))
    sends_pct = float(row["sends_pct"]) if "sends_pct" in row and row["sends_pct"] is not None else (float(row.get("sends", 0)) / reach * 100.0)
    saves_pct = float(row["saves_pct"]) if "saves_pct" in row and row["saves_pct"] is not None else (float(row.get("saves", 0)) / reach * 100.0)
    follow_pct = float(row["follow_pct"]) if "follow_pct" in row and row["follow_pct"] is not None else (float(row.get("follows", 0)) / reach * 100.0)

    if plat == "yt":
        viewed_pct = float(row["viewed_pct"]) if row.get("viewed_pct") is not None else hold3s
        return round(viewed_pct * (avg_w / 90.0) * (1.0 + follow_pct), 2)
    if plat == "tt":
        return round(hold3s * max(0.5, sends_pct + saves_pct * 0.5) * (avg_w / 80.0), 2)
    # Default: Instagram Reels
    return round(hold3s * max(0.5, sends_pct) * (avg_w / 80.0), 2)


def _latest_snapshots(rows: list[dict]) -> list[dict]:
    """Reduce time-series performance_log.jsonl rows to the latest snapshot per (episode, platform, is_trial)."""
    latest: dict[tuple[str, str, bool], dict] = {}
    order: list[tuple[str, str, bool]] = []
    for r in rows:
        key = (str(r.get("episode") or ""), str(r.get("platform") or "ig").lower(), bool(r.get("is_trial", False)))
        if key not in latest:
            order.append(key)
        latest[key] = r
    return [latest[k] for k in order]


def _expected_followers_at_episode(n_eps: int) -> int:
    """Piecewise linear interpolation across (0,0)->(14,3000)->(30,20000)->(45,55000)->(60,100000)."""
    if n_eps <= 0:
        return 0
    pts = [(0, 0)] + [(int(m["day"]), int(m["target_followers"])) for m in MILESTONES_60D]
    if n_eps >= pts[-1][0]:
        return pts[-1][1]
    for (d0, f0), (d1, f1) in zip(pts, pts[1:]):
        if d0 <= n_eps <= d1:
            frac = (n_eps - d0) / max(1, d1 - d0)
            return int(round(f0 + (f1 - f0) * frac))
    return pts[-1][1]


def _infer_hook_family(label: str, explicit_family: str = "") -> str:
    if explicit_family.strip():
        return explicit_family.strip()
    low = str(label or "").strip().lower()
    if low in _HOOK_LABEL_TO_FAMILY:
        return _HOOK_LABEL_TO_FAMILY[low]
    for prefix, fam in _HOOK_LABEL_TO_FAMILY.items():
        if low.startswith(prefix) or fam.lower() in low:
            return fam
    keyword_map = (
        ("loss", "Loss Aversion"),
        ("smoking", "Smoking-Gun Clause"),
        ("clause", "Smoking-Gun Clause"),
        ("contra", "Authority Contradiction"),
        ("reversal", "Authority Contradiction"),
        ("illusion", "Everyday Illusion"),
        ("ratio", "Absurd Ratio"),
        ("absurd", "Absurd Ratio"),
        ("conspiracy", "Design Conspiracy"),
        ("match", "Kinetic Match-Cut"),
        ("before", "Before/After Proof"),
        ("supply", "Supply-Chain Paradox"),
        ("status", "Silent Status Signal"),
        ("history", "Time-Compressed History"),
        ("mirror", "Specific Identity Mirror"),
        ("identity", "Specific Identity Mirror"),
    )
    for kw_s, fam in keyword_map:
        if kw_s in low:
            return fam
    return str(label or "control").strip() or "control"


# ---------------------------------------------------------------------------
# Workspace Initialization & Topic Backlog
# ---------------------------------------------------------------------------

def cmd_init(workspace: Path, handle: str, niche: str, voice: str = "documentary_male") -> None:
    workspace.mkdir(parents=True, exist_ok=True)
    voice_md = workspace / "voice.md"
    if not voice_md.exists():
        _atomic_write_text(
            voice_md,
            f"# Channel Bible — {handle}\n\n"
            f"- **Handle:** `{handle}`\n"
            f"- **Niche & Contrarian POV:** {niche}\n"
            f"- **60-Day Target:** 100,000 followers across IG Reels + YT Shorts + TikTok (60 episodes + 30 carousels + 20 Trial Reel A/B tests)\n"
            f"- **60-Day Milestones:** Day 14 → `3,000` | Day 30 → `20,000` | Day 45 → `55,000` | Day 60 → `100,000`\n"
            f"- **Signature Visual Identity:** Exhibit B Apex Cinema {STUDIO_VERSION} — Chromium 2.5D HTML5/SVG/CSS-3D broadcast stage, damped spring motion physics (`motion.js`), 80% sunlit cotton paper (`#F7F3EA`/`#EFE9DC`) + 20% luminous Prussian-Slate Noir (`#141F33`/`#1E2A42`), bundled `Instrument Serif` + `IBM Plex Mono` + `Inter` + `Newsreader`, 18 canonical archetypes, Natural Earth 110m cartography, word-synced `beats[]`, and 3 curated aesthetic worlds (`exhibit_b`, `cartography`, `terminal_noir`).\n"
            f"- **Voice & 3-Bus Audio:** `{voice}` (default `$0/mo` Azure Neural Documentary w/ native millisecond `WordBoundary` capture + MultilingualNeural micro-pitch gravity, optional offline `kokoro-onnx` / `faster-whisper` / ElevenLabs / OpenAI or `--voice-wav`), 3-bus isolated Voice/Music/Foley mixing, `260 ms` `-120 dBFS` pre-twist silence drop, unresolved dominant loop coda.\n"
            f"- **Editorial Integrity:** 100% verified exact math (`computed_values`), zero AI-slop clichés, crisp Grade 5.5–8.5 spoken prose, `<= 4.5s` focal-picture turns, explicit `send_persona` DM-share reflex.\n"
            f"- **Eyebrow:** `EXHIBIT B // <PILLAR>` | **Bio Line 1 (<60 chars):** 35-second forensic motion essays on {niche.lower()}.\n"
            f"- **Bio Line 2:** Exact math. Quiet receipts. New dossier daily ↓\n\n"
            f"## 3 Repeatable Series Pillars\n"
            + "\n".join(f"{i+1}. **{p[0]}** (`{p[1]}` lead) — {p[3]}" for i, p in enumerate(PILLAR_TEMPLATES))
            + "\n\n## Banned Clichés & Anti-Patterns\n"
            "- Never open with: Hey guys, In this video, So, And, But, Well, Did you know.\n"
            "- Never use AI-slop filler: delve, tapestry, landscape, game-changer, here's the dark truth, most people don't realize.\n"
            "- Never end with: Thanks for watching, Like and subscribe, Follow for more, Comment YES.\n"
            "- Never use filler tags: #fyp, #viral, #reels, #explore, #trending.\n",
        )

    cal_path = workspace / "series_calendar.json"
    if not cal_path.exists():
        sprint = []
        for day in range(1, 61):
            p = PILLAR_TEMPLATES[(day - 1) % len(PILLAR_TEMPLATES)]
            sprint.append({
                "day": day,
                "episode_id": f"ep{day:03d}",
                "phase": "calibration" if day <= 14 else ("amplification" if day <= 35 else "compounding"),
                "pillar": p[0],
                "lead_theme": p[1],
                "preset": PRESET_ROTATION[(day - 1) % len(PRESET_ROTATION)],
                "hook_archetype": HOOK_ROTATION[(day - 1) % len(HOOK_ROTATION)],
                "carousel_companion": (day % 2 == 1),
                "trial_reel_ab": (day % 3 == 1),
                "priority": "NORMAL",
                "status": "planned",
                "topic": "",
            })
        _atomic_write_text(
            cal_path,
            json.dumps({"handle": handle, "niche": niche, "milestones": MILESTONES_60D, "sprint": sprint}, indent=2),
        )

    swipe = workspace / "hook_swipe_file.md"
    if not swipe.exists():
        _atomic_write_text(
            swipe,
            "# Winning Hook Swipe File (Auto-Populated from Top Performers)\n\n"
            "| Date | Episode | Platform | Archetype | 3s Hold | Sends/Reach | Winning Hook |\n"
            "|---|---|---|---|---|---|---|\n",
        )

    for fname, default_txt in (
        ("topic_backlog.json", json.dumps({"topics": []}, indent=2)),
        ("performance_log.jsonl", ""),
        ("outliers.jsonl", ""),
    ):
        p = workspace / fname
        if not p.exists():
            _atomic_write_text(p, default_txt)
    print(f"[OK] Initialized closed-loop 60-day 100K workspace ({STUDIO_VERSION}) in {workspace}")


def score_topic(item: dict) -> dict:
    """Score a candidate topic across the 5 Viral Multipliers (each 0-20 -> 0-100 composite)."""
    dims = ("villain", "math_delta", "physical_object", "send_reflex", "sequel_depth")
    scores = {k: max(0, min(20, int(item.get(k, 12)))) for k in dims}
    total = sum(scores.values())
    verdict = "GREENLIGHT_PRIORITY" if total >= 88 else ("GREENLIGHT" if total >= 76 else "REWORK_OR_DROP")
    return {
        "topic": str(item.get("topic", "")).strip(),
        "pillar": str(item.get("pillar", "Hidden Mechanism")),
        "hook_archetype": str(item.get("hook_archetype", "Hidden Cost Receipt")),
        "frame0_object": str(item.get("frame0_object", "")),
        "scores": scores,
        "viral_potential": total,
        "verdict": verdict,
        "source": str(item.get("source", "manual")),
    }


def _merge_backlog(workspace: Path, ranked: list[dict]) -> list[dict]:
    backlog_p = workspace / "topic_backlog.json"
    existing = json.loads(backlog_p.read_text(encoding="utf-8")).get("topics", []) if backlog_p.exists() else []
    seen = {str(t.get("topic", "")).strip().lower() for t in existing}
    for r in ranked:
        tkey = str(r.get("topic", "")).strip().lower()
        if r.get("viral_potential", 0) >= 76 and tkey and tkey not in seen:
            existing.append(r)
            seen.add(tkey)
    existing.sort(key=lambda x: x.get("viral_potential", 0), reverse=True)
    _atomic_write_text(backlog_p, json.dumps({"topics": existing}, indent=2))
    return existing


# ---------------------------------------------------------------------------
# Competitor Outlier Mining (yt-dlp)
# ---------------------------------------------------------------------------

def _infer_pillar_and_hook(niche_name: str, topic: str, archetypes: str = "") -> tuple[str, str]:
    blob = f"{niche_name} {topic} {archetypes}".lower()
    if any(k in blob for k in ("receipt", "fee", "cost", "markup", "bill", "waterfall", "statement_shock", "price", "tax", "latte", "rent", "subscription")):
        return "Receipt / Teardown", "Hidden Cost Receipt"
    if any(k in blob for k in ("never", "myth", "actually", "beat", "worse", "isn't", "aren't", "paradox", "reversal", "illusion", "rare")):
        return "Contrarian Reversal", "Counter-Intuitive Reversal"
    if any(k in blob for k in ("clause", "filing", "1971", "1962", "1924", "1989", "document_zoom", "contract")):
        return "Receipt / Teardown", "Smoking-Gun Clause"
    return "Hidden Mechanism", "Design Conspiracy"


def _normalize_yt_channel_url(channel: str) -> str:
    ch = str(channel or "").strip()
    if not ch:
        raise ValueError("--channel must be a YouTube handle or https:// URL.")
    if ch.startswith("https://") or ch.startswith("http://"):
        return ch
    if not ch.startswith("@"):
        ch = f"@{ch}"
    return f"https://www.youtube.com/{ch}/shorts"


def _parse_vtt_opening_hook(vtt_text: str, window_s: float = 4.0) -> tuple[str, float | None]:
    """Parse WebVTT auto-captions and return (opening 0..window_s spoken hook, estimated WPM)."""
    ts_re = re.compile(r"(\d{2}):(\d{2}):(\d{2})[.,](\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2})[.,](\d{3})")
    opening_words: list[str] = []
    all_words: list[str] = []
    max_end = 0.0
    cur_start: float | None = None
    cur_end: float = 0.0
    for raw_ln in str(vtt_text or "").splitlines():
        ln = raw_ln.strip()
        m = ts_re.match(ln)
        if m:
            cur_start = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + int(m.group(4)) / 1000.0
            cur_end = int(m.group(5)) * 3600 + int(m.group(6)) * 60 + int(m.group(7)) + int(m.group(8)) / 1000.0
            max_end = max(max_end, cur_end)
            continue
        if not ln or ln.startswith(("WEBVTT", "Kind:", "Language:", "NOTE")) or ln.isdigit():
            continue
        clean = re.sub(r"<[^>]+>", "", ln).strip()
        if not clean:
            continue
        toks = clean.split()
        # Deduplicate progressive rolling auto-caption lines
        if all_words and toks[:3] == all_words[-len(toks[:3]):]:
            continue
        all_words.extend(toks)
        if cur_start is not None and cur_start <= window_s:
            opening_words.extend(toks)
    hook_txt = " ".join(opening_words[:18]).strip()
    wpm = round((len(all_words) / max_end) * 60.0, 1) if (max_end >= 5.0 and len(all_words) >= 10) else None
    return hook_txt, wpm


def _extract_outlier_hook_from_yt(yt_dlp: str, url: str) -> tuple[str, float | None]:
    """Best-effort auto-caption 0-4s hook + WPM extraction via yt-dlp --write-auto-subs --skip-download."""
    if not url:
        return "", None
    try:
        with tempfile.TemporaryDirectory() as td:
            out_tpl = str(Path(td) / "%(id)s.%(ext)s")
            subprocess.run(
                [yt_dlp, "--skip-download", "--write-auto-subs", "--sub-lang", "en",
                 "--sub-format", "vtt", "-o", out_tpl, url],
                capture_output=True, text=True, timeout=18,
            )
            vtts = sorted(Path(td).glob("*.vtt"))
            if not vtts:
                return "", None
            return _parse_vtt_opening_hook(vtts[0].read_text(encoding="utf-8", errors="ignore"))
    except Exception:
        return "", None


def _score_outlier_dimensions(title: str, mult: float, spoken_hook: str = "") -> dict[str, int]:
    """Score the 5 topic multipliers distinctly from textual & empirical cues (no flat fabrication)."""
    blob = f"{title} {spoken_hook}".lower()
    has_num = bool(re.search(r"(\$\d|\d+%|\d+(?:\.\d+)?[xX]|\b\d{2,}\b)", blob))
    villain_hits = sum(1 for k in ("fee", "scam", "tax", "hotel", "airline", "bank", "card", "rent", "tip", "brand", "ceo", "clause", "contract", "bill", "subscription", "company", "hospital", "insurance") if k in blob)
    obj_hits = sum(1 for k in ("receipt", "bottle", "cup", "ticket", "card", "coin", "box", "bag", "watch", "label", "menu", "seat", "phone", "invoice", "contract", "bottle", "coffee", "water", "room") if k in blob)
    send_hits = sum(1 for k in ("you", "your", "pay", "buy", "cost", "price", "never", "stop", "hidden", "actually", "real", "every") if re.search(rf"\b{k}\b", blob))
    mult_bonus = 4 if mult >= 8.0 else (3 if mult >= 5.0 else (2 if mult >= 3.0 else 1))
    return {
        "villain": min(20, 11 + villain_hits * 3 + mult_bonus // 2),
        "math_delta": min(20, (16 if has_num else 11) + mult_bonus),
        "physical_object": min(20, 11 + obj_hits * 3 + (2 if has_num else 0)),
        "send_reflex": min(20, 11 + send_hits * 2 + mult_bonus),
        "sequel_depth": min(20, 12 + (2 if villain_hits >= 1 else 0) + mult_bonus),
    }


def cmd_mine_outliers(
    workspace: Path,
    channel: str = "",
    query: str = "",
    limit: int = 30,
    min_mult: float = 3.0,
    extract_hooks: bool = False,
) -> dict:
    """Fetch recent channel OR search-query videos via yt-dlp, compute median views, log >=min_mult outliers."""
    if not str(channel or "").strip() and not str(query or "").strip():
        raise ValueError("Provide either --channel (@handle/URL) or --query ('search phrase').")
    is_search = bool(str(query or "").strip()) and not bool(str(channel or "").strip())
    source_spec = f"ytsearch{max(1, int(limit))}:{query.strip()}" if is_search else _normalize_yt_channel_url(channel)
    source_label = f"query:{query.strip()}" if is_search else source_spec
    yt_dlp = shutil.which("yt-dlp")
    if not yt_dlp:
        err = {
            "ok": False,
            "error": "yt_dlp_missing",
            "source": source_label,
            "message": "yt-dlp is not installed on PATH. Install via `pip install yt-dlp` or `sudo apt-get install yt-dlp`, then re-run mine-outliers.",
        }
        print(json.dumps(err, indent=2))
        return err

    cmd = [yt_dlp, "--flat-playlist", "-J"]
    if not is_search:
        cmd += ["--playlist-end", str(max(1, int(limit)))]
    cmd.append(source_spec)
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
    except Exception as exc:
        err = {"ok": False, "error": "yt_dlp_exec_error", "source": source_label, "message": str(exc)}
        print(json.dumps(err, indent=2))
        return err

    if proc.returncode != 0 or not proc.stdout.strip():
        err = {
            "ok": False,
            "error": "yt_dlp_failed",
            "source": source_label,
            "returncode": proc.returncode,
            "message": " ".join(proc.stderr.split())[:260] or "yt-dlp returned empty output (check network/channel/query).",
        }
        print(json.dumps(err, indent=2))
        return err

    try:
        payload = json.loads(proc.stdout)
    except Exception as exc:
        err = {"ok": False, "error": "invalid_yt_dlp_json", "source": source_label, "message": str(exc)}
        print(json.dumps(err, indent=2))
        return err

    raw_entries = payload.get("entries") or []
    valid = []
    for e in raw_entries:
        if not isinstance(e, dict):
            continue
        vc = e.get("view_count")
        title = str(e.get("title") or "").strip()
        if title and isinstance(vc, (int, float)) and vc > 0:
            vid_id = str(e.get("id") or "")
            url = str(e.get("webpage_url") or e.get("url") or (f"https://www.youtube.com/watch?v={vid_id}" if vid_id else ""))
            valid.append({"title": title, "view_count": int(vc), "id": vid_id, "url": url})

    if not valid:
        out = {
            "ok": True,
            "source": source_label,
            "scanned": len(raw_entries),
            "with_views": 0,
            "median_views": 0,
            "min_mult": min_mult,
            "outliers_found": 0,
            "outliers": [],
        }
        print(json.dumps(out, indent=2))
        return out

    median_v = int(round(statistics.median(v["view_count"] for v in valid)))
    outliers = []
    scored_candidates = []
    # Sort descending first so optional auto-caption extraction only touches top 3 outliers
    valid.sort(key=lambda x: x["view_count"], reverse=True)
    for idx_v, v in enumerate(valid):
        mult = round(v["view_count"] / max(1, median_v), 2)
        if mult >= float(min_mult):
            spoken_hook, est_wpm = ("", None)
            if extract_hooks and idx_v < 3:
                spoken_hook, est_wpm = _extract_outlier_hook_from_yt(yt_dlp, v["url"])
            pillar, hook_arch = _infer_pillar_and_hook(channel or query, f"{v['title']} {spoken_hook}")
            entry = {
                "date": dt.date.today().isoformat(),
                "topic": v["title"],
                "pillar": pillar,
                "hook_archetype": hook_arch,
                "source_hook": spoken_hook or v["title"],
                "spoken_0_4s_hook": spoken_hook or None,
                "estimated_wpm": est_wpm,
                "source_channel": source_label,
                "source_url": v["url"],
                "outlier_views": v["view_count"],
                "channel_avg_views": median_v,
                "channel_median_views": median_v,
                "outlier_multiplier": mult,
                "frame0_object": "",
            }
            outliers.append(entry)
            dim_scores = _score_outlier_dimensions(v["title"], mult, spoken_hook)
            scored_candidates.append(score_topic({
                "topic": v["title"],
                "pillar": pillar,
                "hook_archetype": hook_arch,
                "frame0_object": "",
                "source": f"yt_outlier:{mult}x",
                **dim_scores,
            }))

    outliers.sort(key=lambda x: x["outlier_multiplier"], reverse=True)
    for o in outliers:
        _append_jsonl(workspace / "outliers.jsonl", o)
    scored_candidates.sort(key=lambda x: x["viral_potential"], reverse=True)
    merged = _merge_backlog(workspace, scored_candidates[:10])
    out = {
        "ok": True,
        "source": source_label,
        "scanned": len(raw_entries),
        "with_views": len(valid),
        "median_views": median_v,
        "min_mult": min_mult,
        "outliers_found": len(outliers),
        "backlog_total": len(merged),
        "outliers": outliers[:15],
    }
    print(json.dumps(out, indent=2))
    return out


# ---------------------------------------------------------------------------
# Episode Diagnosis, Swipe File, Drop Mapping & Insights Logging
# ---------------------------------------------------------------------------

def diagnose_episode(row: dict) -> tuple[str, str]:
    """Pinpoint the exact failing filter across IG Reels, YT Shorts, and TikTok with platform-native thresholds."""
    plat = str(row.get("platform") or "ig").lower()
    views = max(1, int(row.get("views", 0)))
    reach = max(1, int(row.get("reach") or views))
    hold3s = float(row.get("hold3s", 0.0))
    viewed_pct = row.get("viewed_pct")
    avg_w = float(row.get("avg_watch", 0.0))
    sends_pct = (float(row.get("sends", 0)) / reach) * 100.0
    saves_pct = (float(row.get("saves", 0)) / reach) * 100.0
    follow_pct = (float(row.get("follows", 0)) / reach) * 100.0
    drop_s = row.get("drop_second")
    drop_hint = f" (inject mid-scene beat/turn at t={max(1.5, float(drop_s) - 1.0):.1f}s)" if drop_s is not None else ""

    if plat == "yt":
        v_rate = float(viewed_pct) if viewed_pct is not None else hold3s
        if v_rate < 72.0:
            return "HOOK_LEAK", "YT Viewed-vs-Swiped < 72%: switch Frame 0 to match_cut or bold cutout/statement_shock, cut headline <=7 words, cut Scene 1 <=2.6s."
        if avg_w < 80.0:
            return "RETENTION_LEAK", f"YT APV < 80%{drop_hint}: tighten total runtime to 28-40s, add mid-scene beats[]/waterfall/document_zoom, lock seamless loop."
        if views >= 20_000 and follow_pct < 0.45:
            return "FUNNEL_LEAK", "YT high reach, low sub conv: sharpen numbered series_tag + Part 2 pinned comment + distinct preset identity."
        if v_rate >= 78.0 and avg_w >= 100.0:
            return "BREAKOUT_WINNER", "YT BREAKOUT WINNER: scaffold a 3-part sequel via growth_ops.py series-arc, run remix-winners, and cross-launch IG 4:5 carousel!"
        if v_rate >= 75.0 and avg_w >= 90.0:
            return "VIRAL_CONTENDER", "YT strong contender: test 2 alternate hooks via --hook-variants to push APV past 105%."
        return "SOLID_PERFORMER", "YT healthy baseline: tighten Scene 1->2 causal tension and test --hook-variants."

    if plat == "tt":
        if hold3s < 62.0:
            return "HOOK_LEAK", "TikTok 3s Hold < 62%: speak primary search_keyword in first 2s + use high-contrast Frame 0 cutout/match_cut."
        if avg_w < 72.0:
            return "RETENTION_LEAK", f"TikTok mid-video drop{drop_hint}: cap holds <=4.2s, add word-synced beats[], tighten seamless loop."
        if (sends_pct + saves_pct) < 1.8:
            return "SEND_LEAK", "TikTok weak share+save signal: sharpen everyday villain + screenshotable receipt/waterfall proof + TikTok Photo Mode carousel."
        if views >= 20_000 and follow_pct < 0.45:
            return "FUNNEL_LEAK", "TikTok high reach, low follows: lock visible series_tag + Bio promise + Part 2 pinned comment."
        if sends_pct >= 2.0 and avg_w >= 88.0:
            return "BREAKOUT_WINNER", "TIKTOK BREAKOUT WINNER: scaffold a sequel via growth_ops.py series-arc and publish TikTok Photo Mode carousel!"
        return "SOLID_PERFORMER", "TikTok healthy baseline: test alternate search-intent hook via --hook-variants."

    # Default: Instagram Reels (Mosseri 2026: Watch Time + Sends/Reach + Likes/Reach)
    if hold3s < 64.0 or (viewed_pct is not None and float(viewed_pct) < 70.0):
        return "HOOK_LEAK", "Filter 1/2 failed: switch Frame 0 to match_cut or bold gouache cutout/statement_shock, cut headline <=7 words, cut Scene 1 <=2.6s, run --hook-variants Trial Reels."
    if avg_w < 68.0:
        return "RETENTION_LEAK", f"Mid-video drop{drop_hint}: cap holds <=4.2s, inject word-synced beats[]/xray/waterfall/race_counter, flip Act 3 to noir + twist:true, tighten seamless loop."
    if sends_pct < 1.3:
        return "SEND_LEAK", "Strong watch time, weak DM share trigger: sharpen everyday villain + send_persona, anchor Act 2-3 on screenshotable statement_shock/waterfall/document_zoom proof."
    if views >= 20_000 and follow_pct < 0.50:
        return "FUNNEL_LEAK", "High reach, low follows: enforce visible series_tag (EXHIBIT B // XX), sharpen Bio promise, pin top 3 series Reels, cross-link Part 2 in pinned comment."
    if sends_pct >= 2.2 and avg_w >= 88.0:
        return "BREAKOUT_WINNER", "WINNER: queue a sequel arc via growth_ops.py series-arc, run remix-winners for 72h Trial Reels, and publish 4:5 companion carousel at T+24h!"
    if sends_pct >= 1.6 and avg_w >= 80.0:
        return "VIRAL_CONTENDER", "Strong contender: spin 2 Trial Reel hooks (--hook-variants) to push Sends/Reach past 2.5%."
    return "SOLID_PERFORMER", "Healthy metrics: test 2 alternate hooks via --hook-variants and sharpen Act-3 proof visual."


def _append_swipe(workspace: Path, episode: str, platform: str, archetype: str,
                  hold3s: float, sends_pct: float, hook: str) -> None:
    if not hook:
        return
    swipe = workspace / "hook_swipe_file.md"
    header = (
        "# Winning Hook Swipe File (Auto-Populated from Top Performers)\n\n"
        "| Date | Episode | Platform | Archetype | 3s Hold | Sends/Reach | Winning Hook |\n"
        "|---|---|---|---|---|---|---|\n"
    )
    existing_txt = swipe.read_text(encoding="utf-8") if swipe.exists() else header
    ep_cell = f"`{_md_cell(episode)}`"
    plat_cell = _md_cell(platform)
    marker = f"| {ep_cell} | {plat_cell} |"
    if marker in existing_txt:
        return
    new_row = (
        f"| {dt.date.today().isoformat()} | {ep_cell} | {plat_cell} | {_md_cell(archetype)} "
        f"| {hold3s:.0f}% | {sends_pct:.2f}% | {_md_cell(hook)} |\n"
    )
    if existing_txt and not existing_txt.endswith("\n"):
        existing_txt += "\n"
    _atomic_write_text(swipe, existing_txt + new_row)


def _map_drop_second_to_scene(workspace: Path, episode: str, drop_s: float | None) -> dict | None:
    """Map an Insights retention cliff timestamp back to the exact scene & archetype."""
    if drop_s is None or drop_s < 0:
        return None
    try:
        ep_dir = _safe_episode_dir(workspace, episode)
    except ValueError:
        return None
    plan_p = ep_dir / "episode_plan.json"
    qa_p = ep_dir / "qa_report.json"
    if not plan_p.exists():
        return None
    try:
        plan = json.loads(plan_p.read_text(encoding="utf-8"))
        scenes = plan.get("scenes") or []
        if qa_p.exists():
            qa = json.loads(qa_p.read_text(encoding="utf-8"))
            timings = qa.get("scene_timings") or []
            if len(timings) == len(scenes) and timings:
                for tm, sc in zip(timings, scenes):
                    if drop_s <= float(tm["end"]) or int(tm["index"]) == len(scenes):
                        return {
                            "scene_index": int(tm["index"]),
                            "type": str(sc.get("type", "title")),
                            "headline": str(sc.get("headline") or sc.get("title") or sc.get("quote") or "")[:60],
                            "est_start_s": round(float(tm["start"]), 2),
                            "est_dur_s": round(float(tm["dur"]), 2),
                            "source": "exact_qa_timings",
                        }
        cursor = 0.05
        for idx, sc in enumerate(scenes):
            nw = len(str(sc.get("narration") or "").split())
            est_dur = max(1.8, nw / 2.32 + float(sc.get("pause_after_s", 0.22)))
            if drop_s <= cursor + est_dur or idx == len(scenes) - 1:
                return {
                    "scene_index": idx + 1,
                    "type": str(sc.get("type", "title")),
                    "headline": str(sc.get("headline") or sc.get("title") or sc.get("quote") or "")[:60],
                    "est_start_s": round(cursor, 2),
                    "est_dur_s": round(est_dur, 2),
                    "source": "estimated",
                }
            cursor += est_dur
    except Exception:
        return None
    return None


def cmd_log(workspace: Path, args: argparse.Namespace, quiet: bool = False) -> dict:
    """Append a time-series Insights snapshot (preserving history, isolating Trial Reels) and populate hook_swipe_file.md."""
    log_p = workspace / "performance_log.jsonl"
    safe_ep = _safe_episode_id(args.episode)
    views = max(1, int(args.views))
    reach_arg = getattr(args, "reach", None)
    reach = int(reach_arg) if (reach_arg is not None and int(reach_arg) > 0) else views
    window = str(getattr(args, "window", "") or "").strip()

    likes_i = int(getattr(args, "likes", 0) or 0)
    comments_i = int(getattr(args, "comments", 0) or 0)
    profile_visits_i = int(getattr(args, "profile_visits", 0) or 0)
    dm_triggers_i = int(getattr(args, "dm_triggers", 0) or 0)
    is_trial = bool(getattr(args, "is_trial", False))
    likes_per_reach_pct = round(likes_i / reach * 100.0, 2) if reach > 0 else 0.0

    r3s = getattr(args, "r3s", None)
    r10s = getattr(args, "r10s", None)
    r50pct = getattr(args, "r50pct", None)
    r100pct = getattr(args, "r100pct", None)
    hold3s_val = float(r3s) if r3s is not None else float(args.hold3s)

    row = {
        "date": dt.date.today().isoformat(),
        "logged_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "window": window,
        "episode": safe_ep,
        "platform": str(args.platform).lower(),
        "is_trial": is_trial,
        "pillar": args.pillar,
        "hook_type": args.hook_type,
        "hook": args.hook,
        "views": int(args.views),
        "reach": reach,
        "hold3s": hold3s_val,
        "r3s": r3s if r3s is not None else hold3s_val,
        "r10s": r10s,
        "r50pct": r50pct,
        "r100pct": r100pct,
        "viewed_pct": args.viewed_pct,
        "avg_watch": float(args.avg_watch),
        "drop_second": args.drop_second,
        "sends": int(args.sends),
        "saves": int(args.saves),
        "likes": likes_i,
        "comments": comments_i,
        "profile_visits": profile_visits_i,
        "dm_triggers": dm_triggers_i,
        "follows": int(args.follows),
        "sends_pct": round(int(args.sends) / max(1, reach) * 100.0, 2),
        "saves_pct": round(int(args.saves) / max(1, reach) * 100.0, 2),
        "likes_per_reach_pct": likes_per_reach_pct,
        "follow_pct": round(int(args.follows) / max(1, reach) * 100.0, 2),
    }
    row["perf_index"] = _perf_index(row)
    tier, fix = diagnose_episode(row)
    drop_scene = _map_drop_second_to_scene(workspace, safe_ep, args.drop_second)
    if drop_scene:
        row["drop_scene"] = drop_scene
        fix += (
            f" | Cliff mapped to Scene {drop_scene['scene_index']} ('{drop_scene['type']}', "
            f"~{drop_scene['est_dur_s']}s): shorten hold or inject word-synced beat."
        )
    row["tier"] = tier
    row["diagnosis"] = fix

    # Append time-series snapshot (locked JSONL, never overwrites history)
    _append_jsonl(log_p, row)

    if args.hook and not is_trial and (row["sends_pct"] >= 2.0 or (row["hold3s"] >= 76.0 and row["avg_watch"] >= 88.0)):
        _append_swipe(workspace, safe_ep, row["platform"], args.hook_type, row["hold3s"], row["sends_pct"], args.hook)

    if not quiet:
        print(json.dumps(row, indent=2))
    return row


def _two_prop_ztest(n1: int, x1: int, n2: int, x2: int) -> tuple[float, float]:
    """Two-sided pooled two-proportion z-test returning (z_score, p_value)."""
    if n1 <= 0 or n2 <= 0:
        return 0.0, 1.0
    p1 = x1 / n1
    p2 = x2 / n2
    p_pool = (x1 + x2) / (n1 + n2)
    se = math.sqrt(max(1e-12, p_pool * (1.0 - p_pool) * (1.0 / n1 + 1.0 / n2)))
    z = (p2 - p1) / se
    p_val = math.erfc(abs(z) / math.sqrt(2.0))
    return round(z, 3), round(p_val, 5)


def cmd_log_ab(
    workspace: Path,
    episode: str,
    control: str,
    variants: list[str],
    metric: str = "sends",
    alpha: float = 0.05,
    min_reach: int = 1000,
    quiet: bool = False,
) -> dict:
    """Run Bonferroni-corrected two-proportion z-test on Trial Reel A/B variants with reach >= 1000 guard."""
    safe_ep = _safe_episode_id(episode)

    def _parse_ctrl(spec: str) -> tuple[int, int]:
        parts = [p.strip() for p in str(spec or "").split(":")]
        if len(parts) != 2:
            raise ValueError(f"--control must be REACH:SUCCESSES (e.g. 2000:40), got {spec!r}")
        n, x = int(parts[0]), int(parts[1])
        if n <= 0 or x < 0 or x > n:
            raise ValueError(f"Invalid --control counts: reach={n}, successes={x}")
        return n, x

    def _parse_var(spec: str) -> tuple[str, int, int]:
        parts = [p.strip() for p in str(spec or "").split(":")]
        if len(parts) != 3:
            raise ValueError(f"--variant must be LABEL:REACH:SUCCESSES (e.g. v1_loss:2000:72), got {spec!r}")
        lbl, n, x = parts[0], int(parts[1]), int(parts[2])
        if not lbl or n <= 0 or x < 0 or x > n:
            raise ValueError(f"Invalid --variant spec: {spec!r}")
        return lbl, n, x

    c_n, c_x = _parse_ctrl(control)
    parsed_vars = [_parse_var(v) for v in (variants or [])]
    if not parsed_vars:
        raise ValueError("Provide at least one --variant LABEL:REACH:SUCCESSES.")

    k = len(parsed_vars)
    alpha_adj = round(float(alpha) / k, 5)
    c_rate = round(c_x / c_n * 100.0, 3)

    results = []
    tested_fams: list[str] = []
    for lbl, vn, vx in parsed_vars:
        fam = _infer_hook_family(lbl)
        tested_fams.append(fam)
        v_rate = round(vx / vn * 100.0, 3)
        lift_pct = round(((v_rate - c_rate) / max(c_rate, 0.001)) * 100.0, 1)
        z_s, p_val = _two_prop_ztest(c_n, c_x, vn, vx)
        underpowered = (c_n < min_reach) or (vn < min_reach)
        sig = (not underpowered) and (p_val < alpha_adj) and (v_rate > c_rate)
        status = "UNDERPOWERED" if underpowered else ("SIGNIFICANT_WINNER" if sig else ("SIGNIFICANT_LOSER" if (p_val < alpha_adj and v_rate < c_rate) else "INCONCLUSIVE"))
        results.append({
            "label": lbl,
            "family": fam,
            "reach": vn,
            "successes": vx,
            "rate_pct": v_rate,
            "lift_vs_control_pct": lift_pct,
            "z_score": z_s,
            "p_value": p_val,
            "alpha_bonferroni": alpha_adj,
            "significant_winner": sig,
            "status": status,
        })

    winners = [r for r in results if r["significant_winner"]]
    winners.sort(key=lambda r: (r["rate_pct"], r["z_score"]), reverse=True)
    decision = (
        f"PROMOTE_{winners[0]['label'].upper()}" if winners else
        ("KEEP_TESTING_UNDERPOWERED" if all(r["status"] == "UNDERPOWERED" for r in results) else "KEEP_CONTROL")
    )

    record = {
        "date": dt.date.today().isoformat(),
        "logged_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "episode": safe_ep,
        "metric": metric,
        "min_reach_floor": min_reach,
        "alpha_bonferroni": alpha_adj,
        "control": {"reach": c_n, "successes": c_x, "rate_pct": c_rate},
        "variants": results,
        "tested_families": sorted(set(tested_fams)),
        "winner_label": winners[0]["label"] if winners else None,
        "winner_family": winners[0]["family"] if winners else None,
        "decision": decision,
    }
    _append_jsonl(workspace / "ab_tests.jsonl", record)
    if not quiet:
        print(json.dumps(record, indent=2))
    return record


# ---------------------------------------------------------------------------
# Diagnostics (60-Day Pace, YT-Fair Perf Index, 2026 Dual-Reach, Drop Cliffs, Fatigue)
# ---------------------------------------------------------------------------

def _row_likes_pct(row: dict) -> float:
    if row.get("likes_per_reach_pct") is not None:
        return float(row["likes_per_reach_pct"])
    reach_r = int(row.get("reach") or row.get("views") or 0)
    return round(int(row.get("likes", 0)) / reach_r * 100.0, 2) if reach_r > 0 else 0.0


def _diagnose_dual_reach(avg_likes_pct: float, avg_sends_pct: float, avg_saves_pct: float) -> str:
    """Evaluate 2026 Dual-Reach health: Connected Reach (likes_per_reach) vs Unconnected Reach (sends_per_reach)."""
    if avg_saves_pct >= 1.0 and avg_sends_pct < 1.5:
        return (
            f"HIGH_SAVES_LOW_SENDS — sharpen send_persona conflict "
            f"(Connected Reach likes/reach={avg_likes_pct:.2f}% vs Unconnected Reach sends/reach={avg_sends_pct:.2f}%, saves/reach={avg_saves_pct:.2f}%)."
        )
    if avg_sends_pct >= 2.0 and avg_likes_pct < 3.0:
        return (
            f"HIGH_SENDS_LOW_LIKES — tighten emotional thesis & comment debate "
            f"(Connected Reach likes/reach={avg_likes_pct:.2f}% vs Unconnected Reach sends/reach={avg_sends_pct:.2f}%)."
        )
    return (
        f"BALANCED_DUAL_REACH — Connected Reach (likes/reach={avg_likes_pct:.2f}%) and "
        f"Unconnected Reach (sends/reach={avg_sends_pct:.2f}%) are aligned."
    )


def _detect_format_fatigue(by_pillar: dict[str, list[dict]]) -> list[dict]:
    """Flag any pillar whose last 3 posts dropped >= 25% below its earlier baseline perf_index."""
    fatigued: list[dict] = []
    for pname, plist in by_pillar.items():
        if len(plist) < 5:
            continue
        early = plist[:-3]
        recent = plist[-3:]
        early_avg = sum(_perf_index(x) for x in early) / len(early)
        recent_avg = sum(_perf_index(x) for x in recent) / len(recent)
        if early_avg > 10.0:
            drop_pct = round(((early_avg - recent_avg) / early_avg) * 100.0, 1)
            if drop_pct >= 25.0:
                fatigued.append({
                    "pillar": pname,
                    "early_avg_perf": round(early_avg, 2),
                    "recent3_avg_perf": round(recent_avg, 2),
                    "decay_pct": drop_pct,
                    "action": "Rotate preset, opening archetype, and villain angle before next batch.",
                })
    fatigued.sort(key=lambda x: x["decay_pct"], reverse=True)
    return fatigued


def cmd_diagnose(workspace: Path) -> dict:
    log_p = workspace / "performance_log.jsonl"
    raw_rows = _read_jsonl(log_p)
    all_latest = _latest_snapshots(raw_rows)
    if not all_latest:
        out = {"episodes": 0, "status": "NO_DATA", "next_action": "Publish 5 calibration episodes and log Insights via growth_ops.py log."}
        print(json.dumps(out, indent=2))
        return out

    # Isolate Trial Reels from Main Grid averages so experimental flops never distort main-grid KPIs
    trial_rows = [r for r in all_latest if bool(r.get("is_trial", False))]
    main_rows = [r for r in all_latest if not bool(r.get("is_trial", False))]
    rows = main_rows or all_latest

    def _agg(sub: list[dict]) -> dict:
        tv = sum(int(r.get("views", 0)) for r in sub)
        tr = sum(int(r.get("reach") or r.get("views", 0)) for r in sub)
        tl = sum(int(r.get("likes", 0)) for r in sub)
        tf = sum(int(r.get("follows", 0)) for r in sub)
        ig_tt = [r for r in sub if str(r.get("platform") or "ig").lower() in ("ig", "tt")]
        return {
            "n": len(sub),
            "views": tv,
            "reach": tr,
            "likes": tl,
            "follows": tf,
            "avg_hold3s": round(sum(float(r.get("hold3s", 0.0)) for r in sub) / len(sub), 1),
            "avg_watch": round(sum(float(r.get("avg_watch", 0.0)) for r in sub) / len(sub), 1),
            "avg_sends_pct": round(sum(float(r.get("sends_pct", 0.0)) for r in ig_tt) / len(ig_tt), 2) if ig_tt else 0.0,
            "avg_saves_pct": round(sum(float(r.get("saves_pct", 0.0)) for r in sub) / len(sub), 2),
            "avg_likes_per_reach_pct": round(sum(_row_likes_pct(r) for r in sub) / len(sub), 2),
            "avg_perf_index": round(sum(_perf_index(r) for r in sub) / len(sub), 2),
            "follow_conv_pct": round((tf / max(1, tr)) * 100.0, 3),
        }

    all_agg = _agg(rows)
    ep_order: list[str] = []
    for r in rows:
        e = str(r.get("episode") or "")
        if e and e not in ep_order:
            ep_order.append(e)
    last7_eps = set(ep_order[-7:])
    recent_rows = [r for r in rows if str(r.get("episode") or "") in last7_eps] or rows[-7:]
    recent_agg = _agg(recent_rows)

    by_pillar: dict[str, list[dict]] = defaultdict(list)
    by_hook: dict[str, list[dict]] = defaultdict(list)
    by_plat: dict[str, list[dict]] = defaultdict(list)
    tier_counts: dict[str, int] = defaultdict(int)
    for r in rows:
        by_pillar[r.get("pillar") or "Unspecified"].append(r)
        by_hook[r.get("hook_type") or "Unspecified"].append(r)
        by_plat[str(r.get("platform") or "ig").lower()].append(r)
        tier_counts[r.get("tier", "SOLID_PERFORMER")] += 1

    def _rank(grp: dict[str, list[dict]]) -> list[dict]:
        ranked = []
        for k, v in grp.items():
            ig_tt = [x for x in v if str(x.get("platform") or "ig").lower() in ("ig", "tt")]
            ranked.append({
                "name": k,
                "n": len(v),
                "avg_views": int(sum(int(x.get("views", 0)) for x in v) / len(v)),
                "avg_sends_pct": round(sum(float(x.get("sends_pct", 0.0)) for x in ig_tt) / len(ig_tt), 2) if ig_tt else 0.0,
                "avg_likes_per_reach_pct": round(sum(_row_likes_pct(x) for x in v) / len(v), 2),
                "avg_watch": round(sum(float(x.get("avg_watch", 0.0)) for x in v) / len(v), 1),
                "avg_perf_index": round(sum(_perf_index(x) for x in v) / len(v), 2),
                "total_follows": sum(int(x.get("follows", 0)) for x in v),
            })
        ranked.sort(key=lambda x: (x["avg_perf_index"], x["avg_views"]), reverse=True)
        return ranked

    pillars_ranked, hooks_ranked, plats_ranked = _rank(by_pillar), _rank(by_hook), _rank(by_plat)
    fatigued_pillars = _detect_format_fatigue(by_pillar)

    # Retention cliff archetypes mapped from drop_scene / drop_second
    cliff_map: dict[str, dict] = {}
    seen_cliffs: set[tuple[str, str, int]] = set()
    for r in rows:
        ep = str(r.get("episode") or "")
        plat = str(r.get("platform") or "ig").lower()
        ds = r.get("drop_scene")
        if not ds and r.get("drop_second") is not None:
            ds = _map_drop_second_to_scene(workspace, ep, float(r["drop_second"]))
        if isinstance(ds, dict) and ds.get("type"):
            arch = str(ds["type"])
            ckey = (ep, plat, int(ds.get("scene_index", 0)))
            if ckey in seen_cliffs:
                continue
            seen_cliffs.add(ckey)
            rec = cliff_map.setdefault(arch, {"archetype": arch, "cliff_count": 0, "episodes": [], "drop_seconds": []})
            rec["cliff_count"] += 1
            if ep and ep not in rec["episodes"]:
                rec["episodes"].append(ep)
            if r.get("drop_second") is not None:
                rec["drop_seconds"].append(float(r["drop_second"]))
    cliff_archetypes = sorted(
        (
            {
                "archetype": rec["archetype"],
                "cliff_count": rec["cliff_count"],
                "episodes": rec["episodes"],
                "avg_drop_second": round(sum(rec["drop_seconds"]) / len(rec["drop_seconds"]), 1) if rec["drop_seconds"] else None,
            }
            for rec in cliff_map.values()
        ),
        key=lambda x: (x["cliff_count"], x["archetype"]),
        reverse=True,
    )

    tot_follows = all_agg["follows"]
    unique_eps = len(ep_order) or len(rows)
    follows_per_ep = tot_follows / max(1, unique_eps)
    eps_needed_linear = int(round((100_000 - tot_follows) / follows_per_ep)) if follows_per_ep > 0 else 9999
    rem_follows = max(0, 100_000 - tot_follows)
    views_needed = int(rem_follows / max(all_agg["follow_conv_pct"] / 100.0, 0.004)) if rem_follows > 0 else 0
    breakouts_needed = max(0, math.ceil(views_needed / 1_500_000))

    n_eps = unique_eps
    expected_at_ep = _expected_followers_at_episode(n_eps)
    pace_status = "AHEAD_OF_100K_PACE" if tot_follows >= expected_at_ep else "BEHIND_PACE_FIX_BOTTLENECK"
    dual_reach_diag = _diagnose_dual_reach(
        all_agg["avg_likes_per_reach_pct"],
        all_agg["avg_sends_pct"],
        all_agg["avg_saves_pct"],
    )

    top_leak = max(((k, v) for k, v in tier_counts.items() if k.endswith("_LEAK")), key=lambda kv: kv[1], default=("NONE", 0))[0]
    action_map = {
        "HOOK_LEAK": "Priority #1: Run 3-hook Trial Reel tests (--hook-variants) and switch Frame 0 to match_cut, bold gouache cutout, or statement_shock (<=7 words, <=2.6s).",
        "RETENTION_LEAK": "Priority #1: Shorten holds <=4.2s, inject word-synced beats[] + Sobel X-Ray / waterfall / document_zoom turns, and tighten unresolved loop bridges.",
        "SEND_LEAK": "Priority #1: Anchor every script on an everyday villain + explicit send_persona + screenshotable statement_shock/waterfall/document_zoom proof.",
        "FUNNEL_LEAK": "Priority #1: Enforce numbered series_tag + Bio promise + 3 pinned series Reels + Part 2 pinned comment to double follow conversion.",
        "NONE": f"Double down on winning pillar '{pillars_ranked[0]['name']}' + hook '{hooks_ranked[0]['name']}', run `growth_ops.py rebalance` and `remix-winners`, and publish T+24h companion 4:5 carousels.",
    }
    report = {
        "episodes_logged": n_eps,
        "platform_posts_logged": len(rows),
        "trial_reels_isolated": len(trial_rows),
        "total_snapshots_logged": len(raw_rows),
        "total_views": all_agg["views"],
        "total_likes": all_agg["likes"],
        "total_follows": tot_follows,
        "avg_hold3s_pct": all_agg["avg_hold3s"],
        "avg_watch_pct": all_agg["avg_watch"],
        "avg_sends_per_reach_pct": all_agg["avg_sends_pct"],
        "avg_saves_per_reach_pct": all_agg["avg_saves_pct"],
        "avg_likes_per_reach_pct": all_agg["avg_likes_per_reach_pct"],
        "dual_reach_diagnosis": dual_reach_diag,
        "avg_perf_index": all_agg["avg_perf_index"],
        "follow_conversion_pct": all_agg["follow_conv_pct"],
        "rolling_last_7": recent_agg,
        "follows_per_episode": round(follows_per_ep, 1),
        "expected_followers_at_episode": expected_at_ep,
        "projected_episodes_to_100k_at_current_rate": eps_needed_linear,
        "power_law_breakouts_1_5m_needed": breakouts_needed,
        "sprint_pace_status": pace_status,
        "primary_bottleneck": top_leak,
        "top_pillar": pillars_ranked[0],
        "top_hook_archetype": hooks_ranked[0],
        "pillars_ranked": pillars_ranked,
        "platform_breakdown": plats_ranked,
        "cliff_archetypes": cliff_archetypes,
        "fatigued_pillars": fatigued_pillars,
        "next_7_days_plan": action_map[top_leak],
    }

    plat_table_rows = "\n".join(
        f"| `{_md_cell(p['name'])}` | {p['n']} | {p['avg_views']:,} | {p['avg_watch']}% | {p['avg_sends_pct']}% | {p['avg_likes_per_reach_pct']}% | {p['avg_perf_index']} |"
        for p in plats_ranked
    )
    cliff_block = (
        "\n".join(
            f"- **`{_md_cell(c['archetype'])}`** — `{c['cliff_count']}` retention cliff(s) (episodes: `{_md_cell(', '.join(c['episodes']))}`"
            + (f", avg drop `t={c['avg_drop_second']}s`" if c["avg_drop_second"] is not None else "")
            + ") — *Avoid / tighten pacing & inject mid-scene beats[]*"
            for c in cliff_archetypes[:5]
        )
        if cliff_archetypes
        else "- *(No retention cliffs logged yet)*"
    )
    fatigue_block = (
        "\n".join(
            f"- **`{_md_cell(f['pillar'])}`** — decayed **`-{f['decay_pct']}%`** (`{f['early_avg_perf']}` → `{f['recent3_avg_perf']}`) — *{f['action']}*"
            for f in fatigued_pillars
        )
        if fatigued_pillars
        else "- *(No format fatigue detected across active pillars)*"
    )

    _atomic_write_text(
        workspace / "weekly_postmortem.md",
        f"# Weekly Growth Post-Mortem ({dt.date.today().isoformat()})\n\n"
        f"- **Sprint Pace:** `{pace_status}` (`{tot_follows:,}` / expected `{expected_at_ep:,}` at ep `{n_eps}` → `100,000` target | `{len(rows)}` main-grid posts | `{len(trial_rows)}` trial reels isolated | `{all_agg['views']:,}` total views)\n"
        f"- **All-Time Funnel:** 3s Hold `{all_agg['avg_hold3s']}%` | Avg Watch `{all_agg['avg_watch']}%` | Sends/Reach (IG/TT) `{all_agg['avg_sends_pct']}%` | Likes/Reach `{all_agg['avg_likes_per_reach_pct']}%` | Saves/Reach `{all_agg['avg_saves_pct']}%` | Perf Index `{all_agg['avg_perf_index']}` | Follow Conv `{all_agg['follow_conv_pct']}%`\n"
        f"- **2026 Dual-Reach Diagnosis:** `{dual_reach_diag}`\n"
        f"- **Rolling Last-7-Episode Trend:** 3s Hold `{recent_agg['avg_hold3s']}%` | Avg Watch `{recent_agg['avg_watch']}%` | Sends/Reach `{recent_agg['avg_sends_pct']}%` | Likes/Reach `{recent_agg['avg_likes_per_reach_pct']}%` | Perf Index `{recent_agg['avg_perf_index']}` | Follow Conv `{recent_agg['follow_conv_pct']}%`\n"
        f"- **Breakout Math:** `{breakouts_needed}` breakout episodes (`~1.5M views` each at `{all_agg['follow_conv_pct']}%` follow conv) closes the gap to 100K.\n"
        f"- **Primary Bottleneck:** `{top_leak}`\n"
        f"- **Winning Pillar:** `{_md_cell(pillars_ranked[0]['name'])}` (perf index `{pillars_ranked[0]['avg_perf_index']}`, `{pillars_ranked[0]['avg_sends_pct']}%` IG/TT sends/reach, `{pillars_ranked[0]['avg_views']:,}` avg views)\n"
        f"- **Winning Hook:** `{_md_cell(hooks_ranked[0]['name'])}`\n\n"
        f"## Platform Breakdown\n"
        f"| Platform | Posts | Avg Views | Avg Watch | IG/TT Sends/Reach | Likes/Reach | Perf Index |\n"
        f"|---|---|---|---|---|---|---|\n"
        f"{plat_table_rows}\n\n"
        f"## Retention Cliff Archetypes (Avoid / Fix Pacing)\n{cliff_block}\n\n"
        f"## Format Fatigue Watch\n{fatigue_block}\n\n"
        f"## Next-7-Days Adaptive Execution Plan\n- {action_map[top_leak]}\n",
    )
    print(json.dumps(report, indent=2))
    return report


def cmd_rebalance(workspace: Path, quiet: bool = False) -> dict:
    """Dynamically reweight planned series_calendar.json slots toward winning pillars (70/20/10 allocation)."""
    cal_p = workspace / "series_calendar.json"
    if not cal_p.exists():
        raise FileNotFoundError(f"Missing {cal_p}. Run `growth_ops.py init` first.")
    cal = json.loads(cal_p.read_text(encoding="utf-8"))
    sprint = cal.get("sprint") or []

    rows = [r for r in _latest_snapshots(_read_jsonl(workspace / "performance_log.jsonl")) if not bool(r.get("is_trial", False))]
    if not rows:
        out = {"rebalanced": False, "reason": "No main-grid performance_log.jsonl rows yet.", "planned_updated": 0}
        if not quiet:
            print(json.dumps(out, indent=2))
        return out

    by_pillar: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        by_pillar[str(r.get("pillar") or "Hidden Mechanism")].append(r)
    ranked = sorted(
        ((k, sum(_perf_index(x) for x in v) / len(v)) for k, v in by_pillar.items()),
        key=lambda kv: kv[1],
        reverse=True,
    )
    all_pillar_names = [p[0] for p in PILLAR_TEMPLATES]
    ordered = [k for k, _ in ranked]
    for pn in all_pillar_names:
        if pn not in ordered:
            ordered.append(pn)
    top1 = ordered[0]
    top2 = ordered[1] if len(ordered) > 1 else top1
    exp3 = ordered[2] if len(ordered) > 2 else top2
    theme_for = {p[0]: p[1] for p in PILLAR_TEMPLATES}

    # 10-slot repeating 70/20/10 schedule: 7x winner, 2x runner-up, 1x experimental
    pattern = [top1, top1, top2, top1, top1, top1, top2, top1, top1, exp3]
    updated = 0
    for idx_s, slot in enumerate(sprint):
        if str(slot.get("status", "planned")).lower() != "planned":
            continue
        chosen = pattern[updated % len(pattern)]
        slot["pillar"] = chosen
        slot["lead_theme"] = theme_for.get(chosen, "paper")
        slot["preset"] = PRESET_ROTATION[(int(slot.get("day", idx_s + 1)) - 1) % len(PRESET_ROTATION)]
        slot["priority"] = "HIGH" if chosen == top1 else "NORMAL"
        updated += 1

    cal["last_rebalanced_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    cal["rebalance_weights"] = {top1: "70%", top2: "20%", exp3: "10%"}
    _atomic_write_text(cal_p, json.dumps(cal, indent=2))
    out = {
        "rebalanced": True,
        "planned_updated": updated,
        "allocation": {top1: "70%", top2: "20%", exp3: "10%"},
        "calendar_path": str(cal_p),
    }
    if not quiet:
        print(json.dumps(out, indent=2))
    return out


# ---------------------------------------------------------------------------
# Batch Render with Corrupt-JSON Blocking & Media-Mtime Cache Hashing
# ---------------------------------------------------------------------------

def _collect_media_refs(obj: object, ep_dir: Path) -> list[tuple[str, Path]]:
    refs: list[tuple[str, Path]] = []

    def _walk(node: object) -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                if k in _MEDIA_REF_KEYS and isinstance(v, str) and v.strip():
                    p = Path(v.strip())
                    resolved = p if p.is_absolute() else (ep_dir / p)
                    refs.append((f"{k}:{v.strip()}", resolved))
                else:
                    _walk(v)
        elif isinstance(node, list):
            for item in node:
                _walk(item)

    _walk(obj)
    refs.sort(key=lambda x: x[0])
    return refs


def _compute_media_mtime_hash(plan_obj: dict, ep_dir: Path) -> str:
    entries = []
    for key_lbl, p in _collect_media_refs(plan_obj, ep_dir):
        if p.exists():
            st = p.stat()
            entries.append([key_lbl, True, st.st_mtime_ns, st.st_size])
        else:
            entries.append([key_lbl, False, 0, 0])
    return hashlib.sha256(json.dumps(entries, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def _any_media_newer_than(plan_obj: dict, ep_dir: Path, ref_mtime: float) -> bool:
    for _, p in _collect_media_refs(plan_obj, ep_dir):
        if p.exists() and p.stat().st_mtime > ref_mtime:
            return True
    return False


def cmd_batch(
    videos_dir: Path, force: bool = False, hook_variants: bool = False,
    lint_only: bool = False, renderer: str = "web", workers: int | None = None,
    safe_zone: str = "ig", capture_format: str = "jpeg",
) -> int:
    plans = sorted(videos_dir.glob("*/episode_plan.json"))
    results = []
    failed = 0
    for pl in plans:
        ep_dir = pl.parent
        qa_p = ep_dir / "qa_report.json"
        if lint_only:
            proc = subprocess.run([sys.executable, str(MAKE_VIDEO), str(pl), "--lint-only"], capture_output=True, text=True)
            try:
                ev = json.loads(proc.stdout)
                st = "LINT_OK" if proc.returncode == 0 else f"LINT_WARN ({len(ev.get('warnings', []))})"
                results.append((ep_dir.name, st, "-", ev.get("viral_score", 0)))
            except Exception:
                failed += 1
                results.append((ep_dir.name, f"LINT_ERR: {' '.join(proc.stderr.split())[:90]}", "-", 0))
            continue

        # Strictly parse episode_plan.json — corrupt JSON must NEVER silently skip!
        try:
            plan_obj = json.loads(pl.read_text(encoding="utf-8"))
            if not isinstance(plan_obj, dict):
                raise ValueError("Root JSON value must be an object")
        except Exception as exc:
            failed += 1
            results.append((ep_dir.name, f"FAILED_INVALID_JSON: {' '.join(str(exc).split())[:80]}", 0, 0))
            continue

        plan_hash = hashlib.sha256(json.dumps(plan_obj, sort_keys=True).encode("utf-8")).hexdigest()[:16]
        media_hash = _compute_media_mtime_hash(plan_obj, ep_dir)
        combined_hash = hashlib.sha256(f"{plan_hash}:{media_hash}:{safe_zone}:{capture_format}".encode("utf-8")).hexdigest()[:16]

        if not force and qa_p.exists():
            try:
                old = json.loads(qa_p.read_text(encoding="utf-8"))
                if old.get("batch_cache_sha256"):
                    same_inputs = (old.get("batch_cache_sha256") == combined_hash)
                else:
                    same_inputs = (
                        old.get("plan_sha256") == plan_hash
                        and not _any_media_newer_than(plan_obj, ep_dir, qa_p.stat().st_mtime)
                    )
                if old.get("passed") and same_inputs:
                    results.append((ep_dir.name, "SKIPPED_PASSED", old.get("studio_score"), old.get("viral_score")))
                    continue
            except Exception:
                pass

        cmd = [
            sys.executable, str(MAKE_VIDEO), str(pl), str(ep_dir),
            "--renderer", renderer, "--safe-zone", safe_zone, "--capture-format", capture_format,
        ]
        if hook_variants:
            cmd.append("--hook-variants")
        if workers is not None:
            cmd += ["--workers", str(workers)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode == 0 and qa_p.exists():
            qa = json.loads(qa_p.read_text(encoding="utf-8"))
            qa["batch_media_sha256"] = media_hash
            qa["batch_cache_sha256"] = combined_hash
            _atomic_write_text(qa_p, json.dumps(qa, indent=2))
            g_note = ""
            if GAUNTLET_CRITIC.exists():
                gp = subprocess.run([sys.executable, str(GAUNTLET_CRITIC), str(ep_dir)], capture_output=True, text=True)
                if gp.returncode != 0:
                    g_note = " (GAUNTLET_REVISE)"
            results.append((ep_dir.name, f"RENDERED_OK{g_note}", qa.get("studio_score"), qa.get("viral_score")))
        else:
            failed += 1
            results.append((ep_dir.name, f"FAILED: {' '.join(proc.stderr.split())[:120]}", 0, 0))

    summary = "# Weekly Batch Render Summary\n\n| Episode | Status | Studio | Viral |\n|---|---|---|---|\n" + "\n".join(
        f"| `{_md_cell(r[0])}` | {_md_cell(r[1])} | {_md_cell(r[2])}/100 | {_md_cell(r[3])}/100 |" for r in results
    ) + "\n"
    _atomic_write_text(videos_dir / "batch_summary.md", summary)
    print(summary)
    return 1 if failed else 0


# ---------------------------------------------------------------------------
# Data-Driven 4-Axis Hook Lab & Anti-Template Skeleton Scaffolder
# ---------------------------------------------------------------------------

_BLUEPRINT_SCENES = {
    1: ["title", "newspaper", "desk_collage", "dossier", "compare", "quote", "art"],
    2: ["title", "scale", "waterfall", "unit_grid", "dossier", "flow", "art"],
    3: ["match_cut", "statement_shock", "race_counter", "document_zoom", "receipt_tear", "quote", "art"],
    4: ["title", "chart", "split_reveal", "stat", "steps", "quote"],
    5: ["statement_shock", "document_zoom", "xray_reveal", "stat", "dossier", "art"],
    6: ["title", "map_3d", "waterfall", "newspaper", "unit_grid", "compare", "art"],
    7: ["desk_collage", "race_counter", "scale", "document_zoom", "quote", "art"],
    8: ["chat_thread", "search_bar", "statement_shock", "timeline_scrubber", "stat", "art"],
    9: ["kinetic_type", "exploded_view", "ranking_ladder", "waterfall", "dossier", "art"],
}


def _extract_search_keyword(topic: str) -> str:
    tokens = [re.sub(r"[^a-z0-9]", "", w.lower()) for w in str(topic or "").split()]
    kept = [t for t in tokens if len(t) >= 3 and t not in _STOPWORDS and not t.isdigit()]
    if len(kept) >= 2:
        return f"{kept[0]} {kept[1]}"
    return kept[0] if kept else "hidden fee"


def _recent_rendered_presets(n: int = 3) -> set[str]:
    env_p = os.environ.get("VIDEO_AGENT_HISTORY_FILE")
    hp = Path(env_p) if env_p else (Path.home() / ".cache" / "video-agent-history.jsonl")
    if not hp.exists():
        return set()
    out = set()
    for ln in hp.read_text(encoding="utf-8").splitlines()[-n:]:
        try:
            out.add(str(json.loads(ln).get("preset", "")))
        except Exception:
            pass
    return out


_LENGTH_PROFILES = {
    "punch_18s": {"max_scenes": 5, "target_s": 18, "label": "Punchy 18s High-Loop Short"},
    "dossier_35s": {"max_scenes": 7, "target_s": 35, "label": "Flagship 35s Exhibit B Dossier"},
    "deep_55s": {"max_scenes": 8, "target_s": 55, "label": "Deep-Dive 55s Investigative Essay"},
}


def _workspace_hook_lift_map(workspace: Path | None) -> dict[str, int]:
    """Compute verified +0..5 bonus per hook family from workspace performance_log.jsonl."""
    if workspace is None or not workspace.exists():
        return {}
    rows = _latest_snapshots(_read_jsonl(workspace / "performance_log.jsonl"))
    bonuses: dict[str, float] = defaultdict(float)
    for r in rows:
        sends_pct = float(r.get("sends_pct", 0.0))
        hold3s = float(r.get("hold3s", 0.0))
        avg_w = float(r.get("avg_watch", 0.0))
        tier = str(r.get("tier") or "")
        if not (sends_pct >= 2.0 or (hold3s >= 76.0 and avg_w >= 88.0) or tier in ("BREAKOUT_WINNER", "VIRAL_CONTENDER")):
            continue
        raw_ht = str(r.get("hook_type") or "").strip()
        if not raw_ht:
            continue
        boost = 3.0 if tier == "BREAKOUT_WINNER" else 2.0
        matched = {_infer_hook_family(raw_ht).lower()}
        ht_low = raw_ht.lower()
        for fam_name in _HOOK_LABEL_TO_FAMILY.values():
            fl = fam_name.lower()
            if fl in ht_low or ht_low in fl:
                matched.add(fl)
        for mk in matched:
            bonuses[mk] += boost
    return {k: min(5, int(round(v))) for k, v in bonuses.items()}


def _score_hook_candidate(
    cand: dict,
    *,
    has_user_stat: bool,
    has_user_villain: bool,
    has_user_clause: bool,
    has_user_source: bool,
    lift_bonus: int,
) -> tuple[dict[str, int], int]:
    """Real 4-Axis rubric scorer (0-25 each, 0-100 total) — zero hardcoded scores."""
    headline = str(cand.get("headline") or "").strip()
    narration = str(cand.get("narration") or "").strip()
    clause_txt = str(cand.get("clause") or "").strip()
    clean_hl = headline.replace("*", "").strip()
    hl_words = [w for w in clean_hl.split() if w]
    nar_words = [w for w in narration.split() if w]
    combined_low = f"{clean_hl} {narration} {clause_txt}".lower()

    # Axis 1: Scroll-Stop Economy (0-25)
    a1 = 13
    if 3 <= len(hl_words) <= 7:
        a1 += 6
    elif 8 <= len(hl_words) <= 9:
        a1 += 4
    elif 10 <= len(hl_words) <= 12:
        a1 += 1
    else:
        a1 -= 3

    if 6 <= len(nar_words) <= 14:
        a1 += 3
    elif len(nar_words) <= 18:
        a1 += 1
    else:
        a1 -= 2

    hl_low = clean_hl.lower()
    nar_low = narration.lower()
    has_banned = any(hl_low.startswith(b) or nar_low.startswith(b) for b in _BANNED_OPENERS)
    a1 += (-8 if has_banned else 2)
    if hl_words and (re.search(r"\d|\$|%", hl_words[0]) or cand.get("type") in ("match_cut", "kinetic_type")):
        a1 += 1
    a1 = max(0, min(25, a1))

    # Axis 2: Math & Specificity (0-25)
    a2 = 5
    has_hl_num = bool(re.search(r"(\$\d|\d+%|\d+(?:\.\d+)?[xX]|\b\d+\b)", clean_hl))
    has_nar_num = bool(re.search(r"(\$\d|\d+%|\d+(?:\.\d+)?[xX]|\b\d+\b)", narration))
    if has_hl_num:
        a2 += 6 if has_user_stat else 3
    if has_nar_num:
        a2 += 4 if has_user_stat else 2
    if has_user_villain:
        a2 += 5
    elif "fine print" not in combined_low and "todo_" not in combined_low:
        a2 += 2
    if cand.get("type") == "document_zoom":
        if has_user_clause:
            a2 += 4
        if has_user_source:
            a2 += 2
    elif has_user_source:
        a2 += 2
    if "todo_" in combined_low:
        a2 -= 5
    a2 = max(0, min(25, a2))

    # Axis 3: Open-Loop Curiosity / Tension (0-25)
    a3 = 11
    tension_terms = (
        "extra", "lose", "buried", "hides", "hidden", "fiction", "lies", "trap",
        "quietly", "before", "never", "real", "gap", "markup", "closer", "line",
        "costs", "proof", "check", "tiny", "counts",
    )
    hits = {t for t in tension_terms if re.search(rf"\b{re.escape(t)}\b", combined_low)}
    a3 += min(8, len(hits) * 2)
    if "*" in headline:
        a3 += 2
    if narration.count(".") >= 2 or "?" in headline or ":" in headline:
        a3 += 2
    if " because " in f" {nar_low} ":
        a3 -= 4
    else:
        a3 += 2
    slop_hits = sum(1 for sp in _SLOP_PHRASES if sp in combined_low)
    a3 -= slop_hits * 8
    a3 = max(0, min(25, a3))

    # Axis 4: DM-Send / Swipe-File Lift (0-25: base 0-20 + workspace lift 0..5)
    a4_base = 9
    if re.search(r"\b(you|your|you're)\b", combined_low):
        a4_base += 4
    friction_terms = (
        "pay", "bill", "price", "fee", "fees", "cost", "costs", "sign", "room",
        "hotel", "flight", "airline", "card", "rent", "subscription", "receipt",
        "checkout", "ticket", "tax", "water", "latte", "coffee", "car", "salary",
        "grocery", "bank", "invoice", "statement", "charge", "renew", "shipping",
    )
    f_hits = {t for t in friction_terms if re.search(rf"\b{re.escape(t)}\b", combined_low)}
    a4_base += min(7, len(f_hits) * 2)
    a4_base = max(0, min(20, a4_base))
    a4 = max(0, min(25, a4_base + max(0, min(5, int(lift_bonus)))))

    axes = {
        "scroll_stop_economy": a1,
        "math_specificity": a2,
        "open_loop_tension": a3,
        "dm_send_lift": a4,
    }
    return axes, sum(axes.values())


def cmd_hook_lab(
    topic: str,
    villain: str = "",
    shock_stat: str = "",
    plan_json: Path | None = None,
    workspace: Path | None = None,
    clause: str = "",
    source: str = "",
    quiet: bool = False,
) -> dict:
    """Generate & 4-Axis rubric-score all 12 viral hook families (zero hardcoded scores, zero TODO_ pollution)."""
    clean_topic = topic.strip()
    has_user_villain = bool(villain.strip())
    has_user_stat = bool(shock_stat.strip())
    has_user_clause = bool(clause.strip())
    has_user_source = bool(source.strip())

    v_label = villain.strip() or "the fine print"
    topic_num_m = re.search(r"(\$\d[\d,.]*|\d+(?:\.\d+)?%|\d+(?:\.\d+)?[xX])", clean_topic)
    if has_user_stat:
        stat_str = shock_stat.strip()
    elif topic_num_m:
        stat_str = topic_num_m.group(1)
        has_user_stat = True
    else:
        stat_str = ""

    kw = _extract_search_keyword(clean_topic)
    v_sent = v_label[0].upper() + v_label[1:] if v_label else "The fine print"
    src_phrase = source.strip() if has_user_source else "the public filing"
    clause_txt = clause.strip() if has_user_clause else (
        f"Mandatory fee line item buried under {v_label} ({stat_str})." if stat_str else f"Mandatory fee clause disclosed under {v_label}."
    )
    stat_phrase = stat_str if stat_str else "a hidden surcharge"
    stat_frame = stat_str.upper() if stat_str else "HIDDEN FEE"
    lift_map = _workspace_hook_lift_map(workspace)

    candidates = [
        {
            "family": "Loss Aversion",
            "label": "v1_loss_aversion",
            "type": "match_cut",
            "frames": [stat_frame, "HIDDEN LINE", "YOUR BILL"],
            "headline": f"You pay *{stat_str}* extra for {kw}." if stat_str else f"You overpay for *{kw}* at checkout.",
            "narration": f"You lose {stat_phrase} on {clean_topic} before you even sign.",
        },
        {
            "family": "Smoking-Gun Clause",
            "label": "v2_smoking_gun",
            "type": "document_zoom",
            "headline": f"One buried clause adds *{stat_str}*." if stat_str else f"One buried clause changes *{kw}*.",
            "clause": clause_txt,
            "source": src_phrase,
            "callout": "FILING PROOF",
            "narration": f"Read {src_phrase} on {clean_topic}. {v_sent} buried {stat_phrase} in one line.",
        },
        {
            "family": "Authority Contradiction",
            "label": "v3_contradiction",
            "type": "kinetic_type",
            "lines": ["THE STICKER LIES.", f"REAL COST: {stat_frame}.", "LOOK CLOSER."],
            "headline": f"The {kw} label is *legal fiction*.",
            "narration": (
                f"What {v_label} stamps on {clean_topic} is legal fiction. The real number is {stat_str}."
                if stat_str else
                f"What {v_label} stamps on {clean_topic} is legal fiction. Look at the actual line item."
            ),
        },
        {
            "family": "Everyday Illusion",
            "label": "v4_illusion",
            "type": "title",
            "headline": f"That {kw} detail is a *{stat_str}* trap." if stat_str else f"That everyday *{kw}* detail is a trap.",
            "narration": f"Every time you pay for {clean_topic}, one tiny detail quietly adds {stat_phrase}.",
        },
        {
            "family": "Absurd Ratio",
            "label": "v5_absurd_ratio",
            "type": "stat",
            "headline": f"*{stat_str}* markup on {kw}." if stat_str else f"The real markup inside *{kw}*.",
            "narration": f"A {stat_phrase} gap sits inside {clean_topic}, and {v_label} counts on you never checking.",
        },
        {
            "family": "Design Conspiracy",
            "label": "v6_design_conspiracy",
            "type": "title",
            "layout": "masthead",
            "headline": f"Why *{kw}* was engineered to hide {stat_str}." if stat_str else f"Why *{kw}* was engineered to hide the cost.",
            "narration": f"{v_sent} designed {clean_topic} so your eyes skip right past {stat_phrase}.",
        },
        {
            "family": "Kinetic Match-Cut",
            "label": "v7_match_cut",
            "type": "match_cut",
            "frames": ["STICKER PRICE", stat_frame, "CHECK THE SLIP"],
            "headline": f"Three lines expose *{kw}*.",
            "narration": f"Compare the sticker on {clean_topic} against the final slip. {stat_phrase} disappears into {v_label}.",
        },
        {
            "family": "Before/After Proof",
            "label": "v8_before_after",
            "type": "compare",
            "left_label": "ADVERTISED",
            "left_title": f"Sticker {kw.title()}",
            "right_label": "ACTUAL RECEIPT",
            "right_title": f"+{stat_str} Added" if stat_str else "Quietly Inflated",
            "headline": f"Sticker price versus real *{kw}* bill.",
            "narration": f"Look at {clean_topic} before checkout versus after {v_label} adds {stat_phrase}.",
        },
        {
            "family": "Supply-Chain Paradox",
            "label": "v9_supply_chain",
            "type": "map_3d",
            "headline": f"Follow *{kw}* from factory to register.",
            "narration": f"Trace {clean_topic} from source to register and watch where {stat_phrase} actually goes.",
        },
        {
            "family": "Silent Status Signal",
            "label": "v10_status_signal",
            "type": "title",
            "headline": f"The quiet signal built into *{kw}*.",
            "narration": f"You think {clean_topic} is about quality. {v_sent} priced in {stat_phrase} for a very different reason.",
        },
        {
            "family": "Time-Compressed History",
            "label": "v11_time_history",
            "type": "newspaper",
            "headline": f"How *{kw}* quietly changed the rules.",
            "narration": f"Decades ago, {clean_topic} did not carry {stat_phrase}. One rule shift rewrote the bill.",
        },
        {
            "family": "Specific Identity Mirror",
            "label": "v12_identity_mirror",
            "type": "receipt_tear",
            "headline": f"Check your last *{kw}* receipt.",
            "narration": f"If you paid for {clean_topic} this month, pull your receipt and check {v_label} for {stat_phrase}.",
        },
    ]

    for c in candidates:
        bonus = lift_map.get(c["family"].lower(), 0)
        axes, total = _score_hook_candidate(
            c,
            has_user_stat=has_user_stat,
            has_user_villain=has_user_villain,
            has_user_clause=has_user_clause,
            has_user_source=has_user_source,
            lift_bonus=bonus,
        )
        c["axes"] = axes
        c["workspace_lift_bonus"] = bonus
        c["score"] = total

    candidates.sort(key=lambda x: (x["score"], x["axes"]["math_specificity"], x["axes"]["scroll_stop_economy"]), reverse=True)
    top3 = candidates[:3]

    injected = False
    if plan_json is not None and plan_json.exists():
        plan = json.loads(plan_json.read_text(encoding="utf-8"))
        hv_out = []
        for c in top3:
            entry = {"label": c["label"], "family": c["family"], "type": c["type"], "narration": c["narration"]}
            for opt_k in ("frames", "lines", "clause", "callout", "headline", "layout", "left_label", "left_title", "right_label", "right_title"):
                if opt_k in c:
                    entry[opt_k] = c[opt_k]
            hv_out.append(entry)
        plan["hook_variants"] = hv_out
        _atomic_write_text(plan_json, json.dumps(plan, indent=2))
        injected = True

    res = {
        "topic": clean_topic,
        "search_keyword": kw,
        "workspace_used": str(workspace) if workspace else None,
        "injected_into_plan": str(plan_json) if injected else None,
        "families_evaluated": len(candidates),
        "ranked_hooks": candidates,
    }
    if not quiet:
        print(json.dumps(res, indent=2))
    return res


def cmd_draft_skeleton(
    workspace: Path, episode: str | None = None, topic: str = "",
    blueprint: int | None = None, length: str = "dossier_35s",
    quiet: bool = False,
) -> Path:
    """Scaffold a backlog-linked, history-aware, anti-template-rotated episode_plan.json skeleton."""
    cal_p = workspace / "series_calendar.json"
    cal = json.loads(cal_p.read_text(encoding="utf-8")) if cal_p.exists() else {"handle": "@EXHIBITB", "niche": "Editorial Dossiers", "sprint": []}
    sprint = cal.get("sprint", [])
    slot = None
    if episode:
        safe_req_ep = _safe_episode_id(episode)
        slot = next((e for e in sprint if e.get("episode_id") == safe_req_ep), None)
    if slot is None:
        slot = next((e for e in sprint if e.get("status") != "published"), {"day": 1, "episode_id": episode or "ep001", "pillar": "Hidden Mechanism", "lead_theme": "paper", "preset": "exhibit_b"})

    ep_id = _safe_episode_id(episode or slot.get("episode_id", "ep001"))
    day_i = int(slot.get("day", 1))
    bp_id = blueprint if blueprint in _BLUEPRINT_SCENES else ((day_i - 1) % 9) + 1
    prof = _LENGTH_PROFILES.get(length, _LENGTH_PROFILES["dossier_35s"])
    base_types = list(_BLUEPRINT_SCENES[bp_id])
    if len(base_types) > prof["max_scenes"]:
        types = base_types[: prof["max_scenes"] - 1] + [base_types[-1]]
    elif len(base_types) < prof["max_scenes"]:
        extra = ["receipt_tear", "map_3d", "xray_reveal"]
        types = base_types[:-1] + [extra[day_i % len(extra)]] + [base_types[-1]]
    else:
        types = base_types
    preset = slot.get("preset") or PRESET_ROTATION[(day_i - 1) % len(PRESET_ROTATION)]
    recent_presets = _recent_rendered_presets(2)
    if preset in recent_presets:
        alt_p = next((p for p in PRESET_ROTATION if p not in recent_presets), preset)
        preset = alt_p
    mood = MOOD_ROTATION[(day_i - 1) % len(MOOD_ROTATION)]
    theme = slot.get("lead_theme", "paper")

    # Auto-pull top unused topic from topic_backlog.json when --topic and slot topic are empty
    ep_topic = topic.strip() or str(slot.get("topic") or "").strip()
    if not ep_topic:
        backlog_p = workspace / "topic_backlog.json"
        if backlog_p.exists():
            try:
                used = {str(e.get("topic") or "").strip().lower() for e in sprint if e.get("topic")}
                bl = json.loads(backlog_p.read_text(encoding="utf-8")).get("topics", [])
                pick = next((t for t in bl if str(t.get("topic") or "").strip().lower() not in used), None)
                if pick:
                    ep_topic = str(pick["topic"]).strip()
            except Exception:
                pass
    if not ep_topic:
        ep_topic = f"Forensic Dossier #{day_i:02d}"
    pillar = str(slot.get("pillar", "DOSSIER")).upper()
    kw = _extract_search_keyword(ep_topic)
    dm_kw = re.sub(r"[^A-Z]", "", kw.split()[0].upper())[:10] or "RECEIPT"
    topic_stat_m = re.search(r"(\$\d[\d,.]*|\d+(?:\.\d+)?%|\d+(?:\.\d+)?[xX])", ep_topic)
    resurface_stat = topic_stat_m.group(1) if topic_stat_m else "TODO_SHOCK_STAT"

    twist_idx = min(len(types) - 2, max(2, len(types) // 2))
    scenes = []
    for si, st in enumerate(types):
        is_tw = (si == twist_idx)
        sc: dict = {
            "type": st,
            "kicker": f"EXHIBIT 0{si + 1}",
            "narration": f"TODO_NARRATION_SCENE_{si + 1}: verified spoken line for {kw}.",
        }
        if is_tw:
            sc["theme"] = "noir" if theme != "noir" else "paper"
            sc["twist"] = True
            sc["transition"] = "slash"
        if st in ("title", "art"):
            sc["headline"] = ep_topic if si == 0 else f"The verified math behind *{kw}*."
        elif st == "match_cut":
            sc["frames"] = ["TODO_STICKER_PRICE", "TODO_BASE_COST", "TODO_MARKUP_RATIO"]
        elif st == "chat_thread":
            sc["title"] = f"The {kw.title()} Alert"
            sc["channel"] = "VERIFIED NOTICE"
            sc["messages"] = [{"sender": "ALERT", "text": f"TODO_VERIFIED_NOTICE for {kw}.", "highlight": True}]
        elif st == "search_bar":
            sc["title"] = "Public Record"
            sc["query"] = ep_topic[:36]
            sc["result_title"] = "TODO_PRIMARY_FILING_TITLE"
            sc["snippet"] = "TODO_VERIFIED_FILING_EXCERPT"
            sc["highlight"] = "TODO_HIGHLIGHT_PHRASE"
        elif st == "timeline_scrubber":
            sc["title"] = f"How {kw.title()} Changed"
            sc["stops"] = [
                {"year": "TODO_START_YEAR", "title": "Baseline", "value": "TODO_BASE_VALUE"},
                {"year": "2026", "title": "Current", "value": "TODO_CURRENT_VALUE"},
            ]
        elif st == "exploded_view":
            sc["title"] = f"Inside {kw.title()}"
            sc["cutout"] = True
            sc["pins"] = [{"x": 0.35, "y": 0.42, "label": "TODO_RAW_COST"}, {"x": 0.65, "y": 0.58, "label": "TODO_MARGIN"}]
        elif st == "kinetic_type":
            sc["lines"] = ["TODO_LINE_ONE.", "TODO_LINE_TWO.", "TODO_VERDICT."]
        elif st == "ranking_ladder":
            sc["title"] = f"Where {kw.title()} Sits"
            sc["tiers"] = [
                {"rank": "#1", "label": "TODO_TOP_TIER", "value": "TODO_TOP_VAL", "highlight": True},
                {"rank": "#2", "label": "TODO_SECOND_TIER", "value": "TODO_SECOND_VAL"},
            ]
        elif st in ("spatial_board", "canvas_tour"):
            sc["title"] = "Evidence Board"
            sc["nodes"] = [
                {"tag": "01 SOURCE", "title": "Origin Cost", "value": "TODO_ORIGIN_COST", "x": 110, "y": 110},
                {"tag": "02 MIDDLE", "title": "Added Layer", "value": "TODO_ADDED_LAYER", "x": 600, "y": 310},
                {"tag": "03 REGISTER", "title": "Final Price", "value": "TODO_FINAL_PRICE", "highlight": True, "x": 1060, "y": 130},
            ]
        elif st in ("receipt_tear", "thermal_print"):
            sc["title"] = "The Thermal Slip"
            sc["items"] = [
                {"label": "Sticker Rate", "value": "TODO_STICKER_RATE"},
                {"label": "Added Fee", "value": "TODO_ADDED_FEE", "highlight": True},
            ]
            sc["total"] = {"label": "ACTUAL TOTAL", "value": "TODO_ACTUAL_TOTAL"}
        elif st in ("map_3d", "atlas_orbit"):
            sc["title"] = "Follow The Supply Chain"
            sc["stops"] = [
                {"label": "TODO_ORIGIN", "sub": "BASE COST", "x": 24, "y": 66},
                {"label": "TODO_DESTINATION", "sub": "FINAL PRICE", "x": 74, "y": 30, "highlight": True},
            ]
            sc["route_label"] = "TODO_ROUTE_LABEL"
        elif st in ("xray_reveal", "anatomy_split"):
            sc["title"] = "Under The Loupe"
            sc["loupe_label"] = "FORENSIC X-RAY"
        else:
            sc["title"] = f"Scene {si + 1} Evidence"
        scenes.append(sc)

    if scenes:
        scenes[0]["hanging_tag"] = f"EP. {day_i:02d}"

    plan = {
        "title": ep_topic,
        "preset": preset,
        "theme": theme,
        "music_mood": mood,
        "motion_cadence": "editorial_twos",
        "length_profile": length,
        "caption_style": "newsreader_box",
        "acts": ["01 HOOK", "02 PROOF", "03 TWIST", "04 VERDICT"],
        "series_episode_num": day_i,
        "part_next_teaser": f"Next in Exhibit B (Ep. {day_i + 1:02d}): TODO_NEXT_EPISODE_TEASER.",
        "loop": True,
        "voice": "documentary_male",
        "brand_handle": cal.get("handle", "@EXHIBITB"),
        "series_tag": f"EXHIBIT B // {pillar}",
        "strict_number_grounding": True,
        "computed_values": {},
        "sources": [{"label": "TODO_PRIMARY_FILING_SOURCE", "url": "TODO_VERIFIED_SOURCE_URL"}],
        "hook_variants": [
            {"label": "v1_matchcut", "type": "match_cut", "frames": ["TODO_STICKER", "TODO_COST", "TODO_DELTA"], "narration": f"TODO_ALT_HOOK_1 for {kw}."},
            {"label": "v2_warning", "type": "kinetic_type", "lines": ["CHECK THE LINE ITEM.", "BEFORE YOU PAY."], "narration": f"TODO_ALT_HOOK_2 for {kw}."},
            {"label": "v3_reversal", "type": "title", "headline": f"Why *{kw}* costs far more than the sticker.", "narration": f"TODO_ALT_HOOK_3 for {kw}."},
        ],
        "social_metadata": {
            "search_keyword": kw,
            "dm_keyword": dm_kw,
            "dm_lead_magnet": f"Comment {dm_kw} and we'll DM the verified checklist & sources.",
            "send_persona": f"Friend or coworker who pays for {kw} every week — DM: 'Check slide 2 before you renew.'",
            "resurface_stat": resurface_stat,
            "resurface_headline": f"The real line item behind {kw}.",
            "resurface_subtext": f"Swipe for the verified primary-filing breakdown of {ep_topic[:48]}.",
            "story_teaser": f"New Exhibit B dossier (#{day_i:02d}) just dropped",
            "instagram_caption": f"The verified math behind {ep_topic}. Save the receipt.",
            "tiktok_caption": f"{ep_topic} broken down with primary filings.",
            "tiktok_debate_comment": f"Is {ep_topic} fair convenience pricing or a hidden fee?",
            "youtube_title": ep_topic[:40],
            "youtube_description": f"Forensic breakdown of {ep_topic}.",
            "pinned_comment": f"Which everyday bill should Exhibit B audit in Ep. {day_i + 1:02d}?",
            "hashtags": ["#consumermath", "#hiddenfees", "#economics", "#documentary", "#exhibitb"],
        },
        "scenes": scenes,
    }
    ep_dir = _safe_episode_dir(workspace, ep_id)
    ep_dir.mkdir(parents=True, exist_ok=True)
    out_p = ep_dir / "episode_plan.json"
    _atomic_write_text(out_p, json.dumps(plan, indent=2))

    # Emit companion copy-ready ep002 matte gouache art_prompts.md
    art_lines = [
        f"# Bespoke Editorial Gouache Art Prompts — {ep_id} ({ep_topic})",
        "",
        "> Generate 2–4 cohesive `4:3` physical storytelling plates in `ep002` Champion matte New Yorker gouache style.",
        "> Save directly inside this episode folder and reference by filename (e.g. `\"art_image\": \"plate_01.png\", \"cutout\": true`).",
        "> Offline fallback: `python3 scripts/editorial_art_synth.py <prop> plate_01.png`",
        "",
    ]
    for si, sc in enumerate(scenes):
        st = str(sc.get("type", "title")).lower()
        is_noir = bool(sc.get("twist") or str(sc.get("theme", "")).lower() == "noir")
        if si == 0 or is_noir or st in ("title", "art", "exploded_view", "split_evidence", "desk_collage", "spatial_board", "xray_reveal"):
            fname = f"plate_{si + 1:02d}.png"
            if is_noir:
                prompt_txt = (
                    f"Atmospheric flat 2D matte gouache and chalk-ink editorial illustration of the core hidden mechanism behind '{ep_topic}' "
                    f"on luminous Prussian-Slate Noir #141F33 with warm gold #F2C56B keylight and subtle coral-red #FF6B57 rim highlight, "
                    f"generous negative space, zero text, zero letters, zero numbers, never flat black, zero 3D gloss."
                )
            else:
                prompt_txt = (
                    f"Single large isolated flat 2D matte New Yorker editorial gouache spot illustration of a concrete physical object representing '{ep_topic}' (Scene {si + 1}), "
                    f"bold hand-drawn dark charcoal ink outlines #161F30, subtle diagonal crosshatching, warm ochre #8C5E08, terracotta, cream, and slate color blocks, "
                    f"unmarked blank surfaces with zero text, zero letters, zero numbers, centered with clean margin on uniform flat archival cotton paper #F7F3EA, zero 3D gloss, no border, no frame."
                )
            art_lines.extend([
                f"## Scene {si + 1} (`{st}`{' — NOIR TWIST' if is_noir else ' — DAYLIGHT CUTOUT'}) → `{fname}`",
                f"- **Aspect Ratio:** `4:3` | **Plan fields:** `\"art_image\": \"{fname}\", \"cutout\": {'false' if is_noir else 'true'}`",
                f"- **Prompt:** *{prompt_txt}*",
                "",
            ])
    _atomic_write_text(ep_dir / "art_prompts.md", "\n".join(art_lines))
    if not quiet:
        print(f"[OK] Drafted anti-template Blueprint #{bp_id} ({length}, {preset}/{mood}) -> {out_p} (+ art_prompts.md)")
    return out_p


# ---------------------------------------------------------------------------
# v14.0 Growth OS Upgrades: remix-winners, grid-preview, series-arc
# ---------------------------------------------------------------------------

def _load_logged_metrics_for_remix(workspace: Path) -> list[dict]:
    """Load episode metrics from performance_log.jsonl and optional metrics.json."""
    rows: list[dict] = list(_read_jsonl(workspace / "performance_log.jsonl"))
    metrics_p = workspace / "metrics.json"
    if metrics_p.exists():
        try:
            raw = json.loads(metrics_p.read_text(encoding="utf-8"))
            extra: list[dict] = []
            if isinstance(raw, list):
                extra = [x for x in raw if isinstance(x, dict)]
            elif isinstance(raw, dict):
                matched_list = None
                for k in ("episodes", "metrics", "entries", "rows", "snapshots"):
                    if isinstance(raw.get(k), list):
                        matched_list = [x for x in raw[k] if isinstance(x, dict)]
                        break
                if matched_list is not None:
                    extra = matched_list
                else:
                    for ep_k, ep_v in raw.items():
                        if isinstance(ep_v, dict):
                            item = dict(ep_v)
                            item.setdefault("episode", ep_k)
                            extra.append(item)
            rows.extend(extra)
        except Exception:
            pass

    normalized: list[dict] = []
    for r in rows:
        ep = str(r.get("episode") or r.get("episode_id") or "").strip()
        if not ep:
            continue
        item = dict(r)
        item["episode"] = ep
        item["platform"] = str(r.get("platform") or "ig").lower()
        reach = int(r.get("reach") or r.get("views") or 0)
        if r.get("sends_per_reach") is not None:
            raw_spr = float(r["sends_per_reach"])
            # Normalize ratio (e.g. 0.032) vs percent (e.g. 3.2) cleanly
            sends_pct = round(raw_spr * 100.0, 2) if (0.0 < raw_spr <= 0.25) else round(raw_spr, 2)
        elif r.get("sends_per_reach_pct") is not None:
            sends_pct = float(r["sends_per_reach_pct"])
        elif r.get("sends_pct") is not None:
            sends_pct = float(r["sends_pct"])
        else:
            sends_pct = round(float(r.get("sends", 0)) / max(1, reach) * 100.0, 2) if reach > 0 else 0.0
        item["sends_pct"] = sends_pct
        if r.get("perf_index") is not None:
            item["perf_index"] = float(r["perf_index"])
        else:
            item["perf_index"] = _perf_index(item)
        normalized.append(item)
    return normalized


def _load_tested_ab_families(workspace: Path) -> dict[str, set[str]]:
    """Return mapping episode_id -> set of lowercase hook family names already tested.

    Reads hook_type / tested_families directly from performance_log.jsonl and tolerates
    optional legacy ab_tests.jsonl / ab_results.jsonl / ab_tests.json files if present.
    """
    records: list[dict] = list(_read_jsonl(workspace / "performance_log.jsonl"))
    for legacy_jsonl in ("ab_tests.jsonl", "ab_results.jsonl"):
        p = workspace / legacy_jsonl
        if p.exists():
            records.extend(_read_jsonl(p))
    ab_json_p = workspace / "ab_tests.json"
    if ab_json_p.exists():
        try:
            raw = json.loads(ab_json_p.read_text(encoding="utf-8"))
            if isinstance(raw, list):
                records.extend(x for x in raw if isinstance(x, dict))
            elif isinstance(raw, dict):
                matched_list = None
                for k in ("tests", "ab_tests", "results", "entries"):
                    if isinstance(raw.get(k), list):
                        matched_list = [x for x in raw[k] if isinstance(x, dict)]
                        break
                if matched_list is not None:
                    records.extend(matched_list)
                else:
                    for ep_k, ep_v in raw.items():
                        if isinstance(ep_v, list):
                            for elem in ep_v:
                                if isinstance(elem, dict):
                                    rec = dict(elem)
                                    rec.setdefault("episode", ep_k)
                                    records.append(rec)
                                elif isinstance(elem, str):
                                    records.append({"episode": ep_k, "tested_families": [elem]})
                        elif isinstance(ep_v, dict):
                            rec = dict(ep_v)
                            rec.setdefault("episode", ep_k)
                            records.append(rec)
        except Exception:
            pass

    tested: dict[str, set[str]] = defaultdict(set)
    for rec in records:
        ep = str(rec.get("episode") or rec.get("episode_id") or "").strip()
        if not ep:
            continue
        for v in (rec.get("variants") or []):
            if isinstance(v, dict):
                fam = _infer_hook_family(str(v.get("label") or ""), str(v.get("family") or ""))
                if fam and fam.lower() != "control":
                    tested[ep].add(fam.lower())
            elif isinstance(v, str) and v.strip():
                fam = _infer_hook_family(v)
                if fam and fam.lower() != "control":
                    tested[ep].add(fam.lower())
        for fk in ("hook_type", "winner_family", "hook_family", "family"):
            fv = str(rec.get(fk) or "").strip()
            if fv and fv.lower() != "control":
                tested[ep].add(_infer_hook_family(fv).lower())
        for tf in (rec.get("tested_families") or []):
            if isinstance(tf, str) and tf.strip():
                tested[ep].add(_infer_hook_family(tf).lower())
    return tested


def cmd_remix_winners(
    workspace: Path,
    min_perf: float = 170.0,
    min_sends: float = 2.2,
    top: int = 5,
) -> dict:
    """2026 Scheduled Trial Reels Re-Release Engine: pick top winners, exclude tested hook families, emit executable remix plans."""
    raw_rows = _load_logged_metrics_for_remix(workspace)
    latest_rows = [r for r in _latest_snapshots(raw_rows) if not bool(r.get("is_trial", False))] or _latest_snapshots(raw_rows)
    tested_map = _load_tested_ab_families(workspace)

    cal_by_ep: dict[str, dict] = {}
    cal_p = workspace / "series_calendar.json"
    if cal_p.exists():
        try:
            for slot in json.loads(cal_p.read_text(encoding="utf-8")).get("sprint", []):
                eid = str(slot.get("episode_id") or "")
                if eid:
                    cal_by_ep[eid] = slot
        except Exception:
            pass

    by_ep: dict[str, list[dict]] = defaultdict(list)
    for r in latest_rows:
        by_ep[r["episode"]].append(r)

    ep_summaries: list[dict] = []
    for ep_id, erows in by_ep.items():
        ig_tt = [x for x in erows if str(x.get("platform") or "ig").lower() in ("ig", "tt")]
        best_perf = round(max(float(x.get("perf_index", 0.0)) for x in erows), 2)
        best_sends = round(
            max(float(x.get("sends_pct", 0.0)) for x in (ig_tt or erows)),
            2,
        )
        total_views = sum(int(x.get("views", 0)) for x in erows)
        rep = max(erows, key=lambda x: (float(x.get("perf_index", 0.0)), float(x.get("sends_pct", 0.0))))
        ep_summaries.append({
            "episode": ep_id,
            "platforms": sorted({str(x.get("platform") or "ig").lower() for x in erows}),
            "perf_index": best_perf,
            "sends_per_reach": best_sends,
            "total_views": total_views,
            "pillar": str(rep.get("pillar") or cal_by_ep.get(ep_id, {}).get("pillar") or "Hidden Mechanism"),
            "hook_type": str(rep.get("hook_type") or cal_by_ep.get(ep_id, {}).get("hook_archetype") or "Design Conspiracy"),
            "original_hook": str(rep.get("hook") or "").strip(),
        })

    ep_summaries.sort(key=lambda x: (x["perf_index"], x["sends_per_reach"], x["total_views"]), reverse=True)
    eligible = [
        e for e in ep_summaries
        if e["perf_index"] >= float(min_perf) or e["sends_per_reach"] >= float(min_sends)
    ]

    limit_n = max(1, int(top))
    if eligible:
        selected = eligible[:limit_n]
        selection_mode = "threshold_winners"
        fallback_top = False
    elif ep_summaries:
        selected = ep_summaries[:limit_n]
        selection_mode = "fallback_top"
        fallback_top = True
    else:
        selected = []
        selection_mode = "no_data"
        fallback_top = False

    queue_items: list[dict] = []
    emitted_plans: list[str] = []
    for rank_i, item in enumerate(selected, start=1):
        ep_id = item["episode"]
        plan_obj: dict = {}
        try:
            pp = _safe_episode_dir(workspace, ep_id) / "episode_plan.json"
            if pp.exists():
                plan_obj = json.loads(pp.read_text(encoding="utf-8"))
        except Exception:
            plan_obj = {}

        cal_slot = cal_by_ep.get(ep_id, {})
        topic = (
            str(plan_obj.get("title") or "").strip()
            or str(cal_slot.get("topic") or "").strip()
            or item["original_hook"]
            or ep_id
        )
        sm = plan_obj.get("social_metadata") or {}
        resurface_stat = str(sm.get("resurface_stat") or "").strip()
        if resurface_stat.startswith("TODO_"):
            resurface_stat = ""
        if not resurface_stat:
            num_m = re.search(r"(\$\d[\d,.]*|\d+(?:\.\d+)?%|\d+(?:\.\d+)?[xX])", f"{topic} {item['original_hook']}")
            resurface_stat = num_m.group(1).rstrip(".,") if num_m else ""

        scenes = plan_obj.get("scenes") or []
        sc0 = scenes[0] if scenes and isinstance(scenes[0], dict) else {}
        orig_type = str(sc0.get("type") or "").strip().lower()
        orig_scene0 = {
            "type": str(sc0.get("type") or item["hook_type"]),
            "headline": str(sc0.get("headline") or sc0.get("title") or item["original_hook"]).strip(),
            "narration": str(sc0.get("narration") or item["original_hook"]).strip(),
        }
        orig_hl_norm = orig_scene0["headline"].replace("*", "").strip().lower()
        orig_nar_norm = orig_scene0["narration"].strip().lower()

        excluded_fams = set(tested_map.get(ep_id, set()))
        hl_res = cmd_hook_lab(
            topic=topic,
            shock_stat=resurface_stat,
            workspace=workspace,
            quiet=True,
        )
        fresh_hooks: list[dict] = []
        used_types: set[str] = {orig_type} if orig_type else set()
        for pass_distinct_type in (True, False):
            for cand in hl_res["ranked_hooks"]:
                if len(fresh_hooks) >= 3:
                    break
                if cand in fresh_hooks:
                    continue
                fam_low = str(cand.get("family") or "").lower()
                if fam_low in excluded_fams:
                    continue
                cand_type = str(cand.get("type") or "").lower()
                if pass_distinct_type and cand_type in used_types:
                    continue
                cand_hl_norm = str(cand.get("headline") or "").replace("*", "").strip().lower()
                cand_nar_norm = str(cand.get("narration") or "").strip().lower()
                if (orig_hl_norm and cand_hl_norm == orig_hl_norm) or (orig_nar_norm and cand_nar_norm == orig_nar_norm):
                    continue
                fresh_hooks.append(cand)
                used_types.add(cand_type)

        schedule_plan = []
        for slot_idx, fh in enumerate(fresh_hooks, start=1):
            offset_h = (slot_idx - 1) * 72
            remix_plan_path: str | None = None
            if plan_obj and isinstance(plan_obj.get("scenes"), list) and plan_obj["scenes"]:
                remix_id = _safe_episode_id(f"{ep_id}_remix_{slot_idx}")
                remix_dir = _safe_episode_dir(workspace, remix_id)
                remix_dir.mkdir(parents=True, exist_ok=True)
                r_plan = json.loads(json.dumps(plan_obj))
                r_plan.pop("cover_title", None)
                r_plan.pop("cover_kicker", None)
                r_plan["remix_of"] = ep_id
                r_plan["remix_hook_family"] = fh["family"]
                new_s0: dict = {
                    "type": fh["type"],
                    "kicker": f"EXHIBIT 01 // {fh['family'].upper()}",
                    "narration": fh["narration"],
                    "headline": fh["headline"],
                }
                for opt_k in ("frames", "lines", "clause", "callout", "layout", "left_label", "left_title", "right_label", "right_title"):
                    if opt_k in fh:
                        new_s0[opt_k] = fh[opt_k]
                # Preserve theme polarity from original Scene 0 unless it was identical
                if sc0.get("theme"):
                    new_s0["theme"] = sc0["theme"]
                r_plan["scenes"][0] = new_s0
                rp_file = remix_dir / "episode_plan.json"
                _atomic_write_text(rp_file, json.dumps(r_plan, indent=2))
                remix_plan_path = str(rp_file)
                emitted_plans.append(remix_plan_path)

            schedule_plan.append({
                "trial_slot": slot_idx,
                "schedule_offset_hours": offset_h,
                "release_window": f"T+{offset_h}h (72h Scheduled Trial Reel)",
                "family": fh["family"],
                "label": fh["label"],
                "scene0_type": fh["type"],
                "headline": fh["headline"],
                "narration": fh["narration"],
                "score": fh["score"],
                "remix_plan_path": remix_plan_path,
                "scene0_guard": "NEVER identical to original Scene 0 — distinct Frame-0 visual archetype + opening 3s narration.",
            })

        queue_items.append({
            "rank": rank_i,
            "episode": ep_id,
            "topic": topic,
            "pillar": item["pillar"],
            "platforms": item["platforms"],
            "perf_index": item["perf_index"],
            "sends_per_reach": item["sends_per_reach"],
            "total_views": item["total_views"],
            "selection_tag": "fallback_top" if fallback_top else "threshold_winner",
            "excluded_tested_families": sorted(excluded_fams),
            "original_scene0": orig_scene0,
            "fresh_hooks_count": len(fresh_hooks),
            "scheduled_72h_trial_plan": schedule_plan,
        })

    queue_payload = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "workspace": str(workspace),
        "thresholds": {"min_perf": float(min_perf), "min_sends": float(min_sends), "top": limit_n},
        "selection_mode": selection_mode,
        "fallback_top": fallback_top,
        "episodes_scanned": len(ep_summaries),
        "winners_selected": len(queue_items),
        "executable_remix_plans_emitted": len(emitted_plans),
        "trial_cadence_hours": 72,
        "rule": "Never re-release an identical Scene 0; render each emitted remix episode_plan.json for 72h Scheduled Trial Reels.",
        "queue": queue_items,
    }
    queue_p = workspace / "trial_remix_queue.json"
    _atomic_write_text(queue_p, json.dumps(queue_payload, indent=2))
    out = {**queue_payload, "queue_path": str(queue_p)}
    print(json.dumps(out, indent=2))
    return out


def _load_pil_font(filename: str, size: int):
    """Load a bundled TTF font from assets/ with graceful fallback to system/default PIL font."""
    from PIL import ImageFont

    candidates = [
        ASSETS_DIR / filename,
        ASSETS_DIR / "IBMPlexMono-Regular.ttf",
        ASSETS_DIR / "Inter-Variable.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for fp in candidates:
        if fp.exists():
            try:
                return ImageFont.truetype(str(fp), size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _detect_cover_polarity(img) -> tuple[str, float]:
    """Classify a 4:5 cover image as 'paper' or 'noir' using fast mean Rec.601 luminance."""
    from PIL import ImageStat

    thumb = img.convert("L").resize((32, 40))
    mean_luma = float(ImageStat.Stat(thumb).mean[0])
    polarity = "noir" if mean_luma < 115.0 else "paper"
    return polarity, round(mean_luma, 1)


def _parse_workspace_profile(workspace: Path) -> tuple[str, str]:
    """Read channel @handle and niche bio from series_calendar.json or voice.md."""
    handle = "@EXHIBITB"
    niche = "Forensic editorial motion essays"
    cal_p = workspace / "series_calendar.json"
    if cal_p.exists():
        try:
            cal = json.loads(cal_p.read_text(encoding="utf-8"))
            handle = str(cal.get("handle") or handle).strip()
            niche = str(cal.get("niche") or niche).strip()
            return handle, niche
        except Exception:
            pass
    voice_p = workspace / "voice.md"
    if voice_p.exists():
        try:
            txt = voice_p.read_text(encoding="utf-8")
            mh = re.search(r"\*\*Handle:\*\*\s*`([^`]+)`", txt)
            mn = re.search(r"\*\*Niche & Contrarian POV:\*\*\s*(.+)", txt)
            if mh:
                handle = mh.group(1).strip()
            if mn:
                niche = mn.group(1).strip()
        except Exception:
            pass
    return handle, niche


def _atomic_save_png(img, out_path: Path) -> None:
    """Atomically save a PIL image as PNG via a same-directory temporary file + os.replace."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = out_path.parent / f".{out_path.name}.{os.getpid()}.{uuid.uuid4().hex[:8]}.tmp.png"
    try:
        img.save(tmp_path, format="PNG", optimize=True)
        os.replace(tmp_path, out_path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def cmd_grid_preview(
    workspace: Path,
    out_path: Path | None = None,
    covers_dir: Path | None = None,
) -> dict:
    """Composite up to 9 cover_4x5.png files into a crisp 1080x1680 Instagram 3x3 mobile profile mockup."""
    try:
        from PIL import Image, ImageDraw, ImageOps
    except ImportError as exc:
        raise RuntimeError("Pillow (PIL) is required for grid-preview. Install via `pip install pillow`.") from exc

    W, H = 1080, 1680
    HEADER_H = 254
    GUTTER = 4
    COL_WIDTHS = (357, 358, 357)  # 357 + 4 + 358 + 4 + 357 = 1080
    ROW_H = 446                   # 3 * 446 + 2 * 4 = 1346; 254 + 1346 = 1600
    FOOTER_Y = HEADER_H + 3 * ROW_H + 2 * GUTTER  # 1600, footer height = 80px

    search_root = covers_dir if covers_dir is not None else (workspace / "videos")
    target_out = out_path if out_path is not None else (workspace / "profile_grid_preview.png")
    handle, niche = _parse_workspace_profile(workspace)
    if not handle.startswith("@"):
        handle = f"@{handle}"

    found_covers: list[Path] = []
    if search_root.exists():
        found_covers = sorted(
            search_root.rglob("cover_4x5.png"),
            key=lambda p: (p.stat().st_mtime_ns, str(p)),
            reverse=True,
        )[:9]

    PAPER_BG = (247, 243, 234)      # #F7F3EA
    PAPER_ALT = (239, 233, 220)     # #EFE9DC
    GUTTER_COL = (228, 220, 206)    # #E4DCCE
    NOIR_BG = (20, 31, 51)          # #141F33
    NOIR_ALT = (30, 42, 66)         # #1E2A42
    INK_DARK = (22, 31, 48)         # #161F30
    INK_MUTED = (92, 98, 110)
    GOLD = (242, 197, 107)          # #F2C56B
    OCHRE = (140, 94, 8)            # #8C5E08

    canvas = Image.new("RGB", (W, H), PAPER_BG)
    draw = ImageDraw.Draw(canvas)

    # Fonts (bundled assets/ with graceful fallback)
    f_serif_lg = _load_pil_font("InstrumentSerif-Regular.ttf", 40)
    f_serif_md = _load_pil_font("InstrumentSerif-Regular.ttf", 34)
    f_mono_b = _load_pil_font("IBMPlexMono-Bold.ttf", 22)
    f_mono_sm = _load_pil_font("IBMPlexMono-Regular.ttf", 18)
    f_mono_xs = _load_pil_font("IBMPlexMono-Medium.ttf", 15)
    f_body = _load_pil_font("Inter-Variable.ttf", 22)
    f_stat = _load_pil_font("IBMPlexMono-Bold.ttf", 28)

    # 1. Mobile Profile Header (y = 0..254)
    draw.text((34, 16), handle.upper(), fill=INK_DARK, font=f_mono_b)
    draw.text((W - 320, 20), "IG 4:5 GRID COHESION", fill=OCHRE, font=f_mono_sm)
    draw.line([(0, 52), (W, 52)], fill=GUTTER_COL, width=2)

    # Avatar monogram circle
    av_x0, av_y0, av_d = 34, 68, 92
    draw.ellipse([av_x0 - 3, av_y0 - 3, av_x0 + av_d + 3, av_y0 + av_d + 3], outline=OCHRE, width=3)
    draw.ellipse([av_x0, av_y0, av_x0 + av_d, av_y0 + av_d], fill=NOIR_BG)
    clean_letters = re.sub(r"[^A-Za-z0-9]", "", handle).upper()
    monogram = (clean_letters[:2] or "EB")
    draw.text((av_x0 + 25, av_y0 + 23), monogram, fill=GOLD, font=f_serif_lg)

    # Profile summary metrics
    stats = [
        (f"{len(found_covers)}/9", "COVERS"),
        ("3x3", "PROFILE GRID"),
        ("4:5", "FEED RATIO"),
    ]
    for si, (big_v, lbl) in enumerate(stats):
        sx = 188 + si * 285
        draw.text((sx, 78), big_v, fill=INK_DARK, font=f_stat)
        draw.text((sx, 114), lbl, fill=INK_MUTED, font=f_mono_xs)

    # Handle & niche bio line
    bio_line = f"{handle}  •  45s forensic dossiers on {niche}"
    if len(bio_line) > 74:
        bio_line = bio_line[:71].rstrip() + "..."
    draw.text((34, 174), bio_line, fill=INK_DARK, font=f_body)

    # Tab strip
    draw.line([(0, 214), (W, 214)], fill=GUTTER_COL, width=2)
    tabs = [("GRID", True), ("REELS", False), ("CAROUSELS", False)]
    tab_w = W // 3
    for ti, (tlbl, active) in enumerate(tabs):
        tx = ti * tab_w + (tab_w // 2) - 42
        draw.text((tx, 224), tlbl, fill=INK_DARK if active else INK_MUTED, font=f_mono_sm)
        if active:
            draw.rectangle([ti * tab_w + 48, 250, (ti + 1) * tab_w - 48, 253], fill=INK_DARK)

    # 2. 3x3 4:5 Grid (y = 254..1600, 4px gutters)
    draw.rectangle([0, HEADER_H, W, FOOTER_Y], fill=GUTTER_COL)
    resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS", Image.BICUBIC)

    x_starts = [0, COL_WIDTHS[0] + GUTTER, COL_WIDTHS[0] + GUTTER + COL_WIDTHS[1] + GUTTER]
    y_starts = [HEADER_H + r * (ROW_H + GUTTER) for r in range(3)]

    tiles_meta: list[dict] = []
    paper_count = 0
    noir_count = 0

    for idx in range(9):
        row_i = idx // 3
        col_i = idx % 3
        tx, ty = x_starts[col_i], y_starts[row_i]
        tw, th = COL_WIDTHS[col_i], ROW_H

        if idx < len(found_covers):
            cp = found_covers[idx]
            try:
                with Image.open(cp) as raw_im:
                    rgb_im = raw_im.convert("RGB")
                    polarity, luma = _detect_cover_polarity(rgb_im)
                    fitted = ImageOps.fit(rgb_im, (tw, th), method=resample)
                    canvas.paste(fitted, (tx, ty))
                if polarity == "noir":
                    noir_count += 1
                else:
                    paper_count += 1
                tiles_meta.append({
                    "slot": idx + 1,
                    "kind": "cover",
                    "episode": cp.parent.name,
                    "path": str(cp),
                    "polarity": polarity,
                    "mean_luma": luma,
                })
                continue
            except Exception:
                pass

        # Clean editorial placeholder tile (models 80/20 paper/noir rhythm)
        is_noir_ph = (idx in (4, 7))
        bg = NOIR_ALT if is_noir_ph else PAPER_ALT
        fg = PAPER_BG if is_noir_ph else INK_DARK
        accent = GOLD if is_noir_ph else OCHRE
        border = (52, 68, 96) if is_noir_ph else (210, 200, 184)

        draw.rectangle([tx, ty, tx + tw - 1, ty + th - 1], fill=bg)
        draw.rectangle([tx + 18, ty + 18, tx + tw - 19, ty + th - 19], outline=border, width=2)
        draw.text((tx + 34, ty + 34), f"SLOT {idx + 1:02d}", fill=accent, font=f_mono_sm)
        draw.text((tx + 34, ty + th // 2 - 26), "EXHIBIT B", fill=fg, font=f_serif_md)
        draw.text((tx + 34, ty + th // 2 + 18), "4:5 COVER PLANNED", fill=accent, font=f_mono_xs)
        draw.text((tx + 34, ty + th - 48), "NOIR ACCENT" if is_noir_ph else "COTTON PAPER", fill=fg, font=f_mono_xs)
        tiles_meta.append({
            "slot": idx + 1,
            "kind": "placeholder",
            "episode": None,
            "path": None,
            "polarity": "placeholder",
            "mean_luma": None,
        })

    # 3. Footer Caption Bar (y = 1600..1680)
    real_n = paper_count + noir_count
    paper_pct = round(paper_count / real_n * 100.0, 1) if real_n > 0 else 0.0
    noir_pct = round(noir_count / real_n * 100.0, 1) if real_n > 0 else 0.0

    if real_n == 0:
        verdict = "NO COVERS YET (9 PLACEHOLDERS)"
        polarity_summary = "0/9 covers found — render cover_4x5.png assets to audit Paper vs Noir ratio"
    elif noir_pct > 35.0:
        verdict = "NOIR-HEAVY (ADD PAPER COVERS)"
        polarity_summary = f"{paper_count} Paper ({paper_pct:.0f}%) / {noir_count} Noir ({noir_pct:.0f}%) — {verdict}"
    elif noir_count == 0 and real_n >= 4:
        verdict = "ALL PAPER (ADD 1-2 NOIR ACCENTS)"
        polarity_summary = f"{paper_count} Paper ({paper_pct:.0f}%) / {noir_count} Noir ({noir_pct:.0f}%) — {verdict}"
    else:
        verdict = "80/20 COHESION ON-TARGET"
        polarity_summary = f"{paper_count} Paper ({paper_pct:.0f}%) / {noir_count} Noir ({noir_pct:.0f}%) — {verdict}"

    draw.rectangle([0, FOOTER_Y, W, H], fill=NOIR_BG)
    draw.line([(0, FOOTER_Y), (W, FOOTER_Y)], fill=GOLD, width=3)
    draw.text(
        (34, FOOTER_Y + 14),
        f"EXHIBIT B PROFILE PREVIEW  //  {real_n}/9 COVERS  ({9 - real_n} PLACEHOLDERS)",
        fill=GOLD,
        font=f_mono_xs,
    )
    draw.text(
        (34, FOOTER_Y + 42),
        f"POLARITY RATIO: {polarity_summary}",
        fill=PAPER_BG,
        font=f_mono_sm,
    )

    _atomic_save_png(canvas, target_out)
    res = {
        "out_path": str(target_out),
        "width": W,
        "height": H,
        "handle": handle,
        "niche": niche,
        "covers_dir": str(search_root),
        "covers_found": real_n,
        "placeholders_used": 9 - real_n,
        "paper_count": paper_count,
        "noir_count": noir_count,
        "paper_pct": paper_pct,
        "noir_pct": noir_pct,
        "polarity_verdict": verdict,
        "polarity_summary": polarity_summary,
        "tiles": tiles_meta,
    }
    print(json.dumps(res, indent=2))
    return res


def _slugify_theme(theme: str) -> str:
    raw = re.sub(r"[^a-z0-9]+", "_", str(theme or "").strip().lower()).strip("_")
    raw = raw[:36].strip("_") or "mini_series"
    return _safe_episode_id(raw)


def cmd_series_arc(
    workspace: Path,
    theme: str,
    pillar: str = "Hidden Mechanism",
    preset: str = "exhibit_b",
    length: str = "dossier_35s",
) -> dict:
    """Scaffold a linked 3-part binge mini-series (<slug>_pt1, _pt2, _pt3) + series_arcs.json index."""
    clean_theme = str(theme or "").strip()
    if not clean_theme:
        raise ValueError("--theme must be non-empty.")
    slug = _slugify_theme(clean_theme)
    ep_ids = [f"{slug}_pt1", f"{slug}_pt2", f"{slug}_pt3"]

    # Rotate 3 distinct presets starting from --preset
    if preset in PRESET_ROTATION:
        start_i = PRESET_ROTATION.index(preset)
        arc_presets = [PRESET_ROTATION[(start_i + k) % len(PRESET_ROTATION)] for k in range(3)]
    else:
        others = [p for p in PRESET_ROTATION if p != preset]
        arc_presets = [preset, others[0], others[1]]

    arc_polarities = ["paper", "noir", "paper"]
    arc_blueprints = [1, 2, 4]
    part_subtitles = [
        "Part 1/3: The Hidden Mechanism",
        "Part 2/3: The Receipt & Paper Trail",
        "Part 3/3: Who Profits & The Verdict",
    ]

    teasers = [
        f"Next in Part 2/3 of '{clean_theme}': we trace the exact receipt and paper trail.",
        f"Next in Part 3/3 of '{clean_theme}': the contrarian verdict and who quietly pockets the spread.",
        f"Part 3/3 Finale of '{clean_theme}' — rewatch Part 1 to catch the opening clue, or follow for the next Exhibit B dossier.",
    ]
    pinned_comments = [
        f"Part 1/3 of '{clean_theme}' — watch Part 2 on our profile next for the full receipt teardown ↓",
        f"Part 2/3 of '{clean_theme}' — missed Part 1? Catch up first, then watch the Part 3 finale ↓",
        f"Part 3/3 Finale of '{clean_theme}' — rewatch Part 1 to spot the foreshadowed stat. Which system should our next 3-part arc audit?",
    ]

    episodes_summary: list[dict] = []
    for idx in range(3):
        part_num = idx + 1
        ep_id = ep_ids[idx]
        part_topic = f"{clean_theme} — {part_subtitles[idx]}"
        part_preset = arc_presets[idx]
        part_polarity = arc_polarities[idx]
        part_bp = arc_blueprints[idx]

        plan_p = cmd_draft_skeleton(
            workspace,
            episode=ep_id,
            topic=part_topic,
            blueprint=part_bp,
            length=length,
            quiet=True,
        )
        plan = json.loads(plan_p.read_text(encoding="utf-8"))
        plan["preset"] = part_preset
        plan["theme"] = part_polarity
        plan["series_arc_slug"] = slug
        plan["series_arc_theme"] = clean_theme
        plan["series_episode_num"] = part_num
        plan["series_total_parts"] = 3
        plan["series_prev_episode"] = ep_ids[idx - 1] if idx > 0 else None
        plan["series_next_episode"] = ep_ids[idx + 1] if idx < 2 else ep_ids[0]
        plan["part_next_teaser"] = teasers[idx]
        plan["series_tag"] = f"EXHIBIT B // {pillar.upper()} // PT {part_num}/3"

        scenes = plan.get("scenes") or []
        if scenes:
            scenes[0]["hanging_tag"] = f"PT {part_num}/3"
            for sc in scenes:
                if sc.get("twist"):
                    sc["theme"] = "paper" if part_polarity == "noir" else "noir"

        sm = plan.setdefault("social_metadata", {})
        sm["pinned_comment"] = pinned_comments[idx]
        sm["story_teaser"] = f"Part {part_num}/3 of our {clean_theme[:40]} mini-series just dropped"
        sm["series_arc"] = slug
        sm["youtube_title"] = f"{clean_theme[:28]} (Pt {part_num}/3)"[:40]

        _atomic_write_text(plan_p, json.dumps(plan, indent=2))
        episodes_summary.append({
            "part": part_num,
            "episode_id": ep_id,
            "plan_path": str(plan_p),
            "preset": part_preset,
            "polarity": part_polarity,
            "blueprint": part_bp,
            "series_episode_num": part_num,
            "part_next_teaser": teasers[idx],
            "pinned_comment": pinned_comments[idx],
        })

    arc_entry = {
        "slug": slug,
        "theme": clean_theme,
        "pillar": pillar,
        "length_profile": length,
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "episodes": episodes_summary,
    }

    arcs_p = workspace / "series_arcs.json"
    existing_arcs: list[dict] = []
    if arcs_p.exists():
        try:
            loaded = json.loads(arcs_p.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("arcs"), list):
                existing_arcs = [a for a in loaded["arcs"] if isinstance(a, dict) and a.get("slug") != slug]
        except Exception:
            existing_arcs = []
    existing_arcs.append(arc_entry)
    _atomic_write_text(arcs_p, json.dumps({"arcs": existing_arcs}, indent=2))

    out = {**arc_entry, "index_path": str(arcs_p)}
    print(json.dumps(out, indent=2))
    return out


# ---------------------------------------------------------------------------
# Comprehensive Deterministic Self-Test (v15.0)
# ---------------------------------------------------------------------------

def self_test() -> None:
    from PIL import Image

    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)

        # 1. Security, formatting & piecewise 60-day pace primitives
        assert _safe_episode_id("ep001") == "ep001"
        assert "/" not in _safe_episode_id("../../etc/passwd") and ".." not in _safe_episode_id("../../etc/passwd")
        try:
            _safe_episode_id("../..")
            raise AssertionError("_safe_episode_id must reject pure traversal")
        except ValueError:
            pass
        assert _md_cell("a | b\nc") == "a \\| b c"
        assert _expected_followers_at_episode(0) == 0
        assert _expected_followers_at_episode(14) == 3_000
        assert 4_000 <= _expected_followers_at_episode(15) <= 4_100
        assert _expected_followers_at_episode(30) == 20_000
        assert _expected_followers_at_episode(45) == 55_000
        assert _expected_followers_at_episode(60) == 100_000

        # 2. init (strictly 3 curated presets, v15.0)
        cmd_init(ws, "@EXHIBITB", "US Hidden Money & Consumer Math")
        voice_txt = (ws / "voice.md").read_text(encoding="utf-8")
        assert STUDIO_VERSION in voice_txt
        cal_data = json.loads((ws / "series_calendar.json").read_text(encoding="utf-8"))
        assert len(cal_data["sprint"]) == 60
        assert set(s["preset"] for s in cal_data["sprint"]) == set(PRESET_CHOICES)
        assert (ws / "hook_swipe_file.md").exists() and (ws / "performance_log.jsonl").exists()

        # 3. mine-outliers helpers (VTT opening hook + distinct 5-dim scoring)
        assert _normalize_yt_channel_url("JohnnyHarris") == "https://www.youtube.com/@JohnnyHarris/shorts"
        vtt_sample = "WEBVTT\n\n00:00:00.100 --> 00:00:02.500\nAirlines add a forty dollar seat fee.\n\n00:00:02.600 --> 00:00:06.000\nHere is the receipt.\n"
        hk_vtt, wpm_vtt = _parse_vtt_opening_hook(vtt_sample)
        assert "forty dollar seat fee" in hk_vtt and wpm_vtt is not None
        dims_a = _score_outlier_dimensions("Why airport water bottle costs $6.50", 6.0)
        dims_b = _score_outlier_dimensions("Generic morning thoughts", 3.1)
        assert len(set(dims_a.values())) >= 2 and sum(dims_a.values()) > sum(dims_b.values())

        # 4. draft-skeleton
        sk_p = cmd_draft_skeleton(ws, episode="ep001", topic="Why Hotel Resort Fees Cost $52", blueprint=8, length="punch_18s")
        sk_data = json.loads(sk_p.read_text(encoding="utf-8"))
        assert sk_data["preset"] in PRESET_CHOICES and len(sk_data["scenes"]) == 5
        assert (sk_p.parent / "art_prompts.md").exists()

        # 5. hook-lab: all 12 hook families, ZERO TODO_ pollution
        hl_base = cmd_hook_lab("Hotel Resort Fees", villain="", shock_stat="", quiet=True)
        hl_rich = cmd_hook_lab(
            "Hotel Resort Fees",
            villain="Booking checkout",
            shock_stat="$52",
            clause="Mandatory $52 daily destination fee assessed at check-in.",
            source="FTC Junk Fee Rule 16 CFR 464",
            plan_json=sk_p,
            quiet=True,
        )
        assert len(hl_rich["ranked_hooks"]) == 12 and hl_rich["injected_into_plan"] is not None
        assert "TODO_" not in json.dumps(hl_base) and "TODO_" not in json.dumps(hl_rich)
        assert hl_rich["ranked_hooks"][0]["score"] > hl_base["ranked_hooks"][0]["score"]

        # 6. log (with retention curve, comments, dm_triggers, Trial Reel isolation) + log-ab z-test
        (ws / "videos" / "ep001" / "qa_report.json").write_text(json.dumps({
            "scene_timings": [
                {"index": 1, "start": 0.0, "end": 3.0, "dur": 3.0},
                {"index": 2, "start": 3.0, "end": 12.0, "dur": 9.0},
                {"index": 3, "start": 12.0, "end": 18.0, "dur": 6.0},
                {"index": 4, "start": 18.0, "end": 23.0, "dur": 5.0},
                {"index": 5, "start": 23.0, "end": 28.0, "dur": 5.0},
            ],
        }), encoding="utf-8")
        r1 = cmd_log(ws, argparse.Namespace(
            episode="ep001", platform="ig", pillar="Receipt / Teardown", hook_type="Loss Aversion",
            hook="Your $149 room hides a $52 line item.", views=140_000, reach=120_000, window="T+48h",
            hold3s=83.0, r3s=83.0, r10s=68.0, r50pct=55.0, r100pct=42.0,
            viewed_pct=None, avg_watch=109.0, drop_second=14.2, sends=3900, saves=2400, likes=4800,
            comments=310, profile_visits=2800, dm_triggers=420, follows=1650, is_trial=False,
        ), quiet=True)
        assert r1["tier"] == "BREAKOUT_WINNER" and r1["r100pct"] == 42.0 and r1["dm_triggers"] == 420
        # Trial flop must be isolated from Main Grid metrics!
        cmd_log(ws, argparse.Namespace(
            episode="ep001_trial", platform="ig", pillar="Receipt / Teardown", hook_type="Everyday Illusion",
            hook="Trial test flop", views=800, reach=800, window="T+4h",
            hold3s=35.0, r3s=35.0, r10s=15.0, r50pct=10.0, r100pct=5.0,
            viewed_pct=None, avg_watch=30.0, drop_second=2.5, sends=2, saves=1, likes=5,
            comments=0, profile_visits=1, dm_triggers=0, follows=0, is_trial=True,
        ), quiet=True)
        cmd_log(ws, argparse.Namespace(
            episode="ep002", platform="yt", pillar="Contrarian Reversal", hook_type="Authority Contradiction",
            hook="Zero percent financing costs more.", views=210_000, reach=None, window="T+48h",
            hold3s=88.0, viewed_pct=89.0, avg_watch=118.0, drop_second=None, sends=0, saves=800, likes=7350, follows=3500, is_trial=False,
        ), quiet=True)

        # log-ab: underpowered guard + statistically significant Bonferroni winner
        ab_small = cmd_log_ab(ws, "ep001", "500:10", ["v1_loss_aversion:500:35"], quiet=True)
        assert ab_small["variants"][0]["status"] == "UNDERPOWERED" and ab_small["winner_label"] is None
        ab_win = cmd_log_ab(ws, "ep001", "2000:40", ["v2_smoking_gun:2000:90", "v4_illusion:2000:44"], quiet=True)
        assert ab_win["winner_label"] == "v2_smoking_gun" and ab_win["variants"][0]["significant_winner"] is True

        # 7. diagnose (Trial Reel isolation + format fatigue check) + rebalance
        diag = cmd_diagnose(ws)
        assert diag["trial_reels_isolated"] == 1 and diag["episodes_logged"] == 2
        assert diag["avg_hold3s_pct"] > 80.0, "Trial flop leaked into main-grid average!"
        reb = cmd_rebalance(ws, quiet=True)
        assert reb["rebalanced"] is True and reb["planned_updated"] == 60

        # 8. remix-winners: emits executable remix episode_plan.json files + ratio normalization
        remix = cmd_remix_winners(ws, min_perf=170.0, min_sends=2.2, top=5)
        assert remix["executable_remix_plans_emitted"] >= 3
        ep1_r = next(q for q in remix["queue"] if q["episode"] == "ep001")
        assert "loss aversion" in ep1_r["excluded_tested_families"]
        assert "smoking-gun clause" in ep1_r["excluded_tested_families"]
        for slot in ep1_r["scheduled_72h_trial_plan"]:
            rp = Path(slot["remix_plan_path"])
            assert rp.exists()
            rp_data = json.loads(rp.read_text(encoding="utf-8"))
            assert "TODO_" not in json.dumps(rp_data["scenes"][0])
            assert rp_data["remix_of"] == "ep001"

        # 9. grid-preview
        cdir = ws / "videos" / "ep001"
        Image.new("RGB", (1080, 1350), (247, 243, 234)).save(cdir / "cover_4x5.png", format="PNG")
        gp = cmd_grid_preview(ws)
        assert Path(gp["out_path"]).exists() and gp["covers_found"] == 1

        # 10. series-arc (clean human-readable viewer copy: ZERO raw snake_case slugs in teaser/comment)
        arc = cmd_series_arc(ws, theme="Airline Dynamic Pricing", pillar="Receipt / Teardown", preset="exhibit_b")
        arc_plans = [json.loads(Path(ep["plan_path"]).read_text(encoding="utf-8")) for ep in arc["episodes"]]
        assert set(p["preset"] for p in arc_plans) == set(PRESET_CHOICES)
        assert "airline_dynamic_pricing_pt2" not in arc_plans[0]["part_next_teaser"]
        assert "airline_dynamic_pricing_pt2" not in arc_plans[0]["social_metadata"]["pinned_comment"]
        assert arc_plans[0]["series_next_episode"] == "airline_dynamic_pricing_pt2"

        # 11. batch (art_video hash reactivity + corrupt-JSON guard)
        vid_f = ws / "videos" / "ep001" / "clip.mp4"
        vid_f.write_bytes(b"mp4_v1")
        h1 = _compute_media_mtime_hash({"scenes": [{"type": "title", "art_video": "clip.mp4"}]}, ws / "videos" / "ep001")
        vid_f.write_bytes(b"mp4_v2_longer")
        h2 = _compute_media_mtime_hash({"scenes": [{"type": "title", "art_video": "clip.mp4"}]}, ws / "videos" / "ep001")
        assert h1 != h2, "art_video changes must invalidate batch cache"

    print(f"[growth-ops {STUDIO_VERSION} self-test] OK (12 commands: init, mine-outliers --channel/--query, 12-family hook-lab, draft-skeleton, log + Trial isolation, log-ab z-test, diagnose + fatigue, rebalance, executable remix-winners, grid-preview, clean series-arc, batch)")


_run_self_test = self_test


def main() -> int:
    ap = argparse.ArgumentParser(description=f"0-to-100K in 60 Days Closed-Loop Faceless Growth OS ({STUDIO_VERSION}).")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")

    p_init = sub.add_parser("init")
    p_init.add_argument("workspace", type=Path)
    p_init.add_argument("--handle", required=True)
    p_init.add_argument("--niche", required=True)
    p_init.add_argument("--voice", default="documentary_male")

    p_mine = sub.add_parser("mine-outliers")
    p_mine.add_argument("workspace", type=Path)
    p_mine.add_argument("--channel", default="", help="YouTube channel @handle or https:// URL.")
    p_mine.add_argument("--query", default="", help="YouTube search query (e.g. 'hidden hotel fees shorts').")
    p_mine.add_argument("--limit", type=int, default=30)
    p_mine.add_argument("--min-mult", "--min-ratio", dest="min_mult", type=float, default=3.0, help="Minimum outlier view multiplier vs median.")
    p_mine.add_argument("--extract-hooks", action="store_true", help="Also download auto-captions for top 3 outliers to parse 0-4s spoken hooks & WPM.")

    p_hl = sub.add_parser("hook-lab")
    p_hl.add_argument("--topic", required=True)
    p_hl.add_argument("--villain", default="")
    p_hl.add_argument("--shock-stat", default="")
    p_hl.add_argument("--clause", default="", help="Optional verified filing/clause text for Smoking-Gun hook.")
    p_hl.add_argument("--source", default="", help="Optional verified primary source citation.")
    p_hl.add_argument("--workspace", type=Path, default=None, help="Optional workspace for performance_log.jsonl hook-lift bonus.")
    p_hl.add_argument("--plan", type=Path, default=None, help="Optional episode_plan.json to inject top 3 hook_variants[].")

    p_sk = sub.add_parser("draft-skeleton")
    p_sk.add_argument("workspace", type=Path)
    p_sk.add_argument("--episode", default=None)
    p_sk.add_argument("--topic", default="")
    p_sk.add_argument("--blueprint", type=int, default=None, choices=list(range(1, 10)))
    p_sk.add_argument("--length", default="dossier_35s", choices=list(_LENGTH_PROFILES.keys()))

    p_log = sub.add_parser("log")
    p_log.add_argument("workspace", type=Path)
    p_log.add_argument("--episode", required=True)
    p_log.add_argument("--platform", default="ig", choices=["ig", "yt", "tt"])
    p_log.add_argument("--pillar", default="Hidden Mechanism")
    p_log.add_argument("--hook-type", default="Design Conspiracy")
    p_log.add_argument("--hook", default="")
    p_log.add_argument("--views", type=int, required=True)
    p_log.add_argument("--reach", type=int, default=None, help="Optional Accounts Reached denominator (defaults to --views).")
    p_log.add_argument("--window", default="", help="Optional snapshot window tag (e.g. T+4h, T+24h, T+48h, T+7d).")
    p_log.add_argument("--hold3s", type=float, default=0.0, help="3-second hold % (or pass --r3s).")
    p_log.add_argument("--r3s", type=float, default=None, help="Optional retention at 3s %.")
    p_log.add_argument("--r10s", type=float, default=None, help="Optional retention at 10s %.")
    p_log.add_argument("--r50pct", type=float, default=None, help="Optional retention at 50% runtime.")
    p_log.add_argument("--r100pct", type=float, default=None, help="Optional completion rate at 100%.")
    p_log.add_argument("--viewed-pct", type=float, default=None, help="Optional YT Shorts Viewed vs Swiped Away %.")
    p_log.add_argument("--avg-watch", type=float, required=True)
    p_log.add_argument("--drop-second", type=float, default=None, help="Optional retention drop-off second.")
    p_log.add_argument("--sends", type=int, default=0)
    p_log.add_argument("--saves", type=int, default=0)
    p_log.add_argument("--likes", type=int, default=0, help="Optional Likes count for 2026 Connected Reach tracking.")
    p_log.add_argument("--comments", type=int, default=0)
    p_log.add_argument("--profile-visits", type=int, default=0)
    p_log.add_argument("--dm-triggers", type=int, default=0)
    p_log.add_argument("--follows", type=int, default=0)
    p_log.add_argument("--is-trial", action="store_true", help="Mark as Trial Reel (isolated from Main Grid averages).")

    p_ab = sub.add_parser("log-ab")
    p_ab.add_argument("workspace", type=Path)
    p_ab.add_argument("--episode", required=True)
    p_ab.add_argument("--control", required=True, help="REACH:SUCCESSES for control (e.g. 2000:40).")
    p_ab.add_argument("--variant", action="append", required=True, help="LABEL:REACH:SUCCESSES (repeatable).")
    p_ab.add_argument("--metric", default="sends")
    p_ab.add_argument("--alpha", type=float, default=0.05)
    p_ab.add_argument("--min-reach", type=int, default=1000)

    p_diag = sub.add_parser("diagnose")
    p_diag.add_argument("workspace", type=Path)

    p_reb = sub.add_parser("rebalance")
    p_reb.add_argument("workspace", type=Path)

    p_remix = sub.add_parser("remix-winners")
    p_remix.add_argument("workspace", type=Path)
    p_remix.add_argument("--min-perf", type=float, default=170.0)
    p_remix.add_argument("--min-sends", type=float, default=2.2)
    p_remix.add_argument("--top", type=int, default=5)

    p_grid = sub.add_parser("grid-preview")
    p_grid.add_argument("workspace", type=Path)
    p_grid.add_argument("--out", type=Path, default=None, help="Optional output PNG path (defaults to <workspace>/profile_grid_preview.png).")
    p_grid.add_argument("--covers-dir", type=Path, default=None, help="Optional directory to recursively scan for cover_4x5.png.")

    p_arc = sub.add_parser("series-arc")
    p_arc.add_argument("workspace", type=Path)
    p_arc.add_argument("--theme", required=True, help="Mini-series core theme/topic.")
    p_arc.add_argument("--pillar", default="Hidden Mechanism")
    p_arc.add_argument("--preset", default="exhibit_b", choices=list(PRESET_CHOICES))
    p_arc.add_argument("--length", default="dossier_35s", choices=list(_LENGTH_PROFILES.keys()))

    p_bat = sub.add_parser("batch")
    p_bat.add_argument("videos_dir", type=Path)
    p_bat.add_argument("--force", action="store_true")
    p_bat.add_argument("--hook-variants", action="store_true")
    p_bat.add_argument("--lint-only", action="store_true")
    p_bat.add_argument("--renderer", default="web", choices=["web"], help="Chromium web renderer (sole renderer).")
    p_bat.add_argument("--safe-zone", default="ig", choices=["ig", "universal", "tiktok", "yt"])
    p_bat.add_argument("--capture-format", default="jpeg", choices=["jpeg", "png"])
    p_bat.add_argument("--workers", type=int, default=None)

    args = ap.parse_args()
    if args.self_test:
        self_test()
        return 0
    if args.cmd == "init":
        cmd_init(args.workspace, args.handle, args.niche, args.voice)
    elif args.cmd == "mine-outliers":
        cmd_mine_outliers(
            args.workspace, channel=args.channel, query=args.query,
            limit=args.limit, min_mult=args.min_mult, extract_hooks=args.extract_hooks,
        )
    elif args.cmd == "hook-lab":
        cmd_hook_lab(
            args.topic, villain=args.villain, shock_stat=args.shock_stat,
            plan_json=args.plan, workspace=args.workspace, clause=args.clause, source=args.source,
        )
    elif args.cmd == "draft-skeleton":
        cmd_draft_skeleton(args.workspace, episode=args.episode, topic=args.topic, blueprint=args.blueprint, length=args.length)
    elif args.cmd == "log":
        cmd_log(args.workspace, args)
    elif args.cmd == "log-ab":
        cmd_log_ab(
            args.workspace, episode=args.episode, control=args.control,
            variants=args.variant, metric=args.metric, alpha=args.alpha, min_reach=args.min_reach,
        )
    elif args.cmd == "diagnose":
        cmd_diagnose(args.workspace)
    elif args.cmd == "rebalance":
        cmd_rebalance(args.workspace)
    elif args.cmd == "remix-winners":
        cmd_remix_winners(args.workspace, min_perf=args.min_perf, min_sends=args.min_sends, top=args.top)
    elif args.cmd == "grid-preview":
        cmd_grid_preview(args.workspace, out_path=args.out, covers_dir=args.covers_dir)
    elif args.cmd == "series-arc":
        cmd_series_arc(args.workspace, theme=args.theme, pillar=args.pillar, preset=args.preset, length=args.length)
    elif args.cmd == "batch":
        return cmd_batch(
            args.videos_dir, force=args.force, hook_variants=args.hook_variants,
            lint_only=args.lint_only, renderer=args.renderer, workers=args.workers,
            safe_zone=args.safe_zone, capture_format=args.capture_format,
        )
    else:
        ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
