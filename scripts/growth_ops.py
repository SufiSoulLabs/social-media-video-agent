#!/usr/bin/env python3
"""Executable 0-to-100,000 Followers in < 60 Days Growth Operating System CLI (v7.0).

Closed-loop growth automation:
  init          Scaffold voice.md, 60-day series_calendar.json (with milestones & presets),
                hook_swipe_file.md, performance_log.jsonl, topic_backlog.json, outliers.jsonl
  score-topics  Score candidate topics across the 5 Viral Multipliers (0-100) into topic_backlog.json
  add-outlier   Log a viral niche/competitor outlier, compute Outlier Multiplier, and queue an
                Exhibit B adaptation into topic_backlog.json
  log           Record real IG/YT/TT Insights (incl. YT viewed_pct & retention drop_second),
                pinpoint failing filter, promote winning hooks, sync series_calendar.json,
                and auto-queue 2 HIGH_SEQUEL slots on BREAKOUT_WINNER
  log-ab        Evaluate Instagram Trial Reel A/B hook variants (3s Hold x Sends/Reach), verify
                >=15% lift at >=300 views, promote winner to hook_swipe_file.md, and print Main Grid cmd
  rebalance     Shift remaining planned calendar slots from 33/33/33 calibration -> 70/20/10
                winner compounding while preserving HIGH_SEQUEL slots & rotating visual presets
  diagnose      Rank pillars, hooks & platforms across all-time AND rolling last-7-episode trend,
                track 60-day power-law milestone pace, and emit weekly_postmortem.md
  schedule      Export 14-day schedule.csv + dynamic next_episode_brief.md
  batch         Unattended weekly batch lint/render over queued videos/*/episode_plan.json folders
  --self-test   Deterministic end-to-end verification
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

MAKE_VIDEO = Path(__file__).resolve().parent / "make_video.py"
GAUNTLET_CRITIC = Path(__file__).resolve().parent / "gauntlet_critic.py"
_STOPWORDS = {
    "why", "how", "what", "when", "where", "who", "the", "a", "an", "your", "our", "their",
    "this", "that", "these", "those", "is", "are", "was", "were", "do", "does", "did",
    "of", "in", "on", "to", "for", "with", "even", "still", "every", "never", "really",
}

PILLAR_TEMPLATES = [
    ("Hidden Mechanism", "paper", "Design Conspiracy", "Why everyday systems are engineered to steer behavior"),
    ("Receipt / Teardown", "paper", "Hidden Cost Receipt", "Line-by-line archival dossier, waterfall, statement & brass-scale exposes"),
    ("Contrarian Reversal", "noir", "Counter-Intuitive Reversal", "Flips a widely accepted myth with one verifiable stat or filing"),
]

HOOK_ROTATION = [
    "Design Conspiracy", "Hidden Cost Receipt", "Counter-Intuitive Reversal", "Kinetic Match-Cut",
    "Smoking-Gun Clause", "Absurd Number Anchoring", "Before/After Visual Proof",
    "Supply-Chain Paradox", "Silent Status Signal", "Time-Compressed History",
    "Specific Identity Mirror", "Classified Redaction",
]

PRESET_ROTATION = ["exhibit_b", "cartography", "terminal_noir", "apple_editorial", "archive_sepia", "forensic_mint"]

MOOD_ROTATION = ["monocle_warm", "investigative_noir", "bloomberg_kinetic", "opdoc_minimal", "thriller_pulse", "apple_clean"]

MILESTONES_60D = [
    {"day": 14, "phase": "calibration", "target_followers": 3_000, "target_episodes": 14},
    {"day": 30, "phase": "amplification", "target_followers": 20_000, "target_episodes": 30},
    {"day": 45, "phase": "compounding", "target_followers": 55_000, "target_episodes": 45},
    {"day": 60, "phase": "compounding", "target_followers": 100_000, "target_episodes": 60},
]


def cmd_init(workspace: Path, handle: str, niche: str, voice: str = "documentary_male") -> None:
    workspace.mkdir(parents=True, exist_ok=True)
    voice_md = workspace / "voice.md"
    if not voice_md.exists():
        voice_md.write_text(
            f"# Channel Bible — {handle}\n\n"
            f"- **Handle:** `{handle}`\n"
            f"- **Niche & Contrarian POV:** {niche}\n"
            f"- **60-Day Target:** 100,000 followers across IG Reels + YT Shorts + TikTok (60 episodes + 30 carousels + 20 Trial Reel A/B tests)\n"
            f"- **60-Day Milestones:** Day 14 → `3,000` | Day 30 → `20,000` | Day 45 → `55,000` | Day 60 → `100,000`\n"
            f"- **Signature Visual Identity:** Exhibit B Studio v9.0 — Chromium 2.5D HTML5/SVG/CSS-3D broadcast stage, 80% sunlit cotton paper (`#F7F3EA`/`#EFE9DC`) + 20% luminous Prussian-Slate Noir (`#141F33`/`#1E2A42`), bundled `Instrument Serif` + `IBM Plex Mono` + sans, 30 visual archetypes, word-synced `beats[]`, and 6 curated anti-template presets.\n"
            f"- **Voice & 3-Bus Audio:** `{voice}` (default `$0/mo` Azure Neural Documentary w/ native millisecond `WordBoundary` capture, optional ElevenLabs/OpenAI/local Chatterbox/Qwen3-TTS or `--voice-wav`), 3-bus isolated Voice/Music/Foley mixing, `260 ms` `-120 dBFS` pre-twist silence drop, unresolved dominant loop coda.\n"
            f"- **Editorial Integrity:** 100% verified exact math (`computed_values`), zero AI-slop clichés, crisp Grade 5.5–8.5 spoken prose, `<= 4.5s` focal-picture turns, explicit `send_persona` DM-share reflex.\n"
            f"- **Eyebrow:** `EXHIBIT B // <PILLAR>` | **Bio Line 1 (<60 chars):** 45-second forensic motion essays on {niche.lower()}.\n"
            f"- **Bio Line 2:** Exact math. Quiet receipts. New dossier daily ↓\n\n"
            f"## 3 Repeatable Series Pillars\n"
            + "\n".join(f"{i+1}. **{p[0]}** (`{p[1]}` lead) — {p[3]}" for i, p in enumerate(PILLAR_TEMPLATES))
            + "\n\n## Banned Clichés & Anti-Patterns\n"
            "- Never open with: Hey guys, In this video, So, And, But, Well, Did you know.\n"
            "- Never use AI-slop filler: delve, tapestry, landscape, game-changer, here's the dark truth, most people don't realize.\n"
            "- Never end with: Thanks for watching, Like and subscribe, Follow for more, Comment YES.\n"
            "- Never use filler tags: #fyp, #viral, #reels, #explore, #trending.\n",
            encoding="utf-8",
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
        cal_path.write_text(
            json.dumps({"handle": handle, "niche": niche, "milestones": MILESTONES_60D, "sprint": sprint}, indent=2),
            encoding="utf-8",
        )

    swipe = workspace / "hook_swipe_file.md"
    if not swipe.exists():
        swipe.write_text(
            "# Winning Hook Swipe File (Auto-Populated from Top Performers & Trial A/B Winners)\n\n"
            "| Date | Episode | Platform | Archetype | 3s Hold | Sends/Reach | Winning Hook |\n"
            "|---|---|---|---|---|---|---|\n",
            encoding="utf-8",
        )

    for fname, default_txt in (
        ("topic_backlog.json", json.dumps({"topics": []}, indent=2)),
        ("performance_log.jsonl", ""),
        ("outliers.jsonl", ""),
        ("ab_results.jsonl", ""),
    ):
        p = workspace / fname
        if not p.exists():
            p.write_text(default_txt, encoding="utf-8")
    print(f"[OK] Initialized closed-loop 60-day 100K workspace (v7.0) in {workspace}")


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
    seen = {t["topic"].lower() for t in existing}
    for r in ranked:
        if r["viral_potential"] >= 76 and r["topic"].lower() not in seen:
            existing.append(r)
            seen.add(r["topic"].lower())
    existing.sort(key=lambda x: x["viral_potential"], reverse=True)
    backlog_p.write_text(json.dumps({"topics": existing}, indent=2), encoding="utf-8")
    return existing


def cmd_score_topics(workspace: Path, topics_json: Path) -> list[dict]:
    """Score & rank candidate topics and merge >=76 winners into workspace/topic_backlog.json."""
    raw = json.loads(topics_json.read_text(encoding="utf-8"))
    items = raw if isinstance(raw, list) else raw.get("topics", [])
    ranked = sorted((score_topic(it) for it in items if it.get("topic")), key=lambda x: x["viral_potential"], reverse=True)
    _merge_backlog(workspace, ranked)
    print(json.dumps({"evaluated": len(ranked), "greenlit": sum(1 for r in ranked if r["viral_potential"] >= 76), "top": ranked[:5]}, indent=2))
    return ranked


def cmd_add_outlier(workspace: Path, args: argparse.Namespace) -> dict:
    """Log a viral competitor/niche outlier, compute Outlier Multiplier, and inject into topic_backlog.json."""
    mult = round(args.outlier_views / max(1, args.channel_avg_views), 2)
    base_boost = 19 if mult >= 8.0 else (17 if mult >= 4.0 else 15)
    entry = {
        "date": dt.date.today().isoformat(),
        "topic": args.topic,
        "pillar": args.pillar,
        "hook_archetype": args.hook_type,
        "source_hook": args.hook,
        "outlier_views": args.outlier_views,
        "channel_avg_views": args.channel_avg_views,
        "outlier_multiplier": mult,
        "frame0_object": args.frame0_object,
    }
    with (workspace / "outliers.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry) + "\n")
    scored = score_topic({
        "topic": args.topic, "pillar": args.pillar, "hook_archetype": args.hook_type,
        "frame0_object": args.frame0_object, "source": f"outlier:{mult}x",
        "villain": base_boost, "math_delta": base_boost, "physical_object": 18,
        "send_reflex": base_boost, "sequel_depth": 17,
    })
    _merge_backlog(workspace, [scored])
    out = {**entry, "backlog_score": scored["viral_potential"], "verdict": scored["verdict"]}
    print(json.dumps(out, indent=2))
    return out


def diagnose_episode(row: dict) -> tuple[str, str]:
    """Pinpoint the exact failing filter across IG Reels, YT Shorts, and TikTok with platform-native thresholds."""
    plat = str(row.get("platform") or "ig").lower()
    views = max(1, int(row.get("views", 0)))
    hold3s = float(row.get("hold3s", 0.0))
    viewed_pct = row.get("viewed_pct")
    avg_w = float(row.get("avg_watch", 0.0))
    sends_pct = (float(row.get("sends", 0)) / views) * 100.0
    saves_pct = (float(row.get("saves", 0)) / views) * 100.0
    follow_pct = (float(row.get("follows", 0)) / views) * 100.0
    drop_s = row.get("drop_second")
    drop_hint = f" (inject mid-scene beat/turn at t={max(1.5, float(drop_s) - 1.0):.1f}s)" if drop_s else ""

    if plat == "yt":
        v_rate = float(viewed_pct) if viewed_pct is not None else hold3s
        if v_rate < 72.0:
            return "HOOK_LEAK", "YT Viewed-vs-Swiped < 72%: switch Frame 0 to match_cut or bold cutout/statement_shock, cut headline <=7 words, cut Scene 1 <=2.6s."
        if avg_w < 80.0:
            return "RETENTION_LEAK", f"YT APV < 80%{drop_hint}: tighten total runtime to 28-40s, add mid-scene beats[]/waterfall/document_zoom, lock seamless loop."
        if views >= 20_000 and follow_pct < 0.45:
            return "FUNNEL_LEAK", "YT high reach, low sub conv: sharpen numbered series_tag + Part 2 pinned comment + distinct preset identity."
        if v_rate >= 78.0 and avg_w >= 100.0:
            return "BREAKOUT_WINNER", "YT BREAKOUT WINNER: auto-queued 2 HIGH_SEQUEL slots in this pillar + hook archetype; cross-launch IG 4:5 carousel!"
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
            return "BREAKOUT_WINNER", "TIKTOK BREAKOUT WINNER: auto-queued 2 HIGH_SEQUEL slots + publish TikTok Photo Mode carousel!"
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
        return "BREAKOUT_WINNER", "WINNER: auto-queued 2 HIGH_SEQUEL slots in this exact pillar + hook archetype; publish 4:5 companion carousel at T+24h and run rebalance!"
    if sends_pct >= 1.6 and avg_w >= 80.0:
        return "VIRAL_CONTENDER", "Strong contender: spin 2 Trial Reel A/B hooks (--hook-variants) to push Sends/Reach past 2.5%."
    return "SOLID_PERFORMER", "Healthy metrics: test 2 alternate hooks via --hook-variants and sharpen Act-3 proof visual."


def _sync_calendar_on_log(workspace: Path, row: dict) -> int:
    """Mark published episode in series_calendar.json and auto-inject 2 sequel slots on BREAKOUT_WINNER."""
    cal_p = workspace / "series_calendar.json"
    if not cal_p.exists():
        return 0
    cal = json.loads(cal_p.read_text(encoding="utf-8"))
    sprint = cal.get("sprint", [])
    for ep in sprint:
        if ep.get("episode_id") == row["episode"]:
            ep["status"] = "published"
            ep["metrics"] = {
                "views": row["views"], "hold3s": row["hold3s"], "avg_watch": row["avg_watch"],
                "sends_pct": row["sends_pct"], "follows": row["follows"], "tier": row["tier"],
            }
            if row.get("hook") and not ep.get("topic"):
                ep["topic"] = row["hook"][:80]
            break

    sequels_added = 0
    already_queued = any(f"to {row['episode']} (" in str(ep.get("topic", "")) for ep in sprint)
    if row["tier"] == "BREAKOUT_WINNER" and not already_queued:
        for ep in sprint:
            if ep.get("status") == "planned" and ep.get("priority") != "HIGH_SEQUEL":
                sequels_added += 1
                ep["priority"] = "HIGH_SEQUEL"
                ep["pillar"] = row["pillar"]
                ep["hook_archetype"] = row["hook_type"]
                ep["trial_reel_ab"] = True
                ep["carousel_companion"] = True
                ep["topic"] = f"SEQUEL #{sequels_added} to {row['episode']} ({row['pillar']} // {row['hook_type']})"
                if sequels_added >= 2:
                    break
    cal_p.write_text(json.dumps(cal, indent=2), encoding="utf-8")
    return sequels_added


def _append_swipe(workspace: Path, episode: str, platform: str, archetype: str,
                  hold3s: float, sends_pct: float, hook: str) -> None:
    if not hook:
        return
    swipe = workspace / "hook_swipe_file.md"
    if not swipe.exists():
        swipe.write_text("# Winning Hook Swipe File\n\n| Date | Episode | Platform | Archetype | 3s Hold | Sends/Reach | Winning Hook |\n|---|---|---|---|---|---|---|\n", encoding="utf-8")
    if f"| `{episode}` | {platform} |" in swipe.read_text(encoding="utf-8"):
        return
    with swipe.open("a", encoding="utf-8") as sf:
        sf.write(f"| {dt.date.today().isoformat()} | `{episode}` | {platform} | {archetype} | {hold3s:.0f}% | {sends_pct:.2f}% | {hook} |\n")


def _map_drop_second_to_scene(workspace: Path, episode: str, drop_s: float | None) -> dict | None:
    """Map an Insights retention cliff timestamp back to the exact scene & archetype (using exact qa_report.json scene_timings first!)."""
    if drop_s is None or drop_s < 0:
        return None
    ep_dir = workspace / "videos" / episode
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
            est_dur = max(1.8, nw / 2.55 + float(sc.get("pause_after_s", 0.22)))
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


def _two_prop_ztest(p1: float, n1: int, p2: float, n2: int) -> tuple[float, float]:
    """Two-sided two-proportion z-test using stdlib math.erfc (zero external deps)."""
    if n1 <= 0 or n2 <= 0:
        return 0.0, 1.0
    p1c, p2c = max(0.0, min(1.0, p1)), max(0.0, min(1.0, p2))
    p_pool = (p1c * n1 + p2c * n2) / (n1 + n2)
    se = math.sqrt(max(1e-12, p_pool * (1.0 - p_pool) * (1.0 / n1 + 1.0 / n2)))
    z = (p1c - p2c) / se
    pval = math.erfc(abs(z) / math.sqrt(2.0))
    return round(z, 3), round(pval, 4)


def cmd_log(workspace: Path, args: argparse.Namespace) -> dict:
    log_p = workspace / "performance_log.jsonl"
    views = max(1, args.views)
    row = {
        "date": dt.date.today().isoformat(),
        "episode": args.episode,
        "platform": args.platform,
        "pillar": args.pillar,
        "hook_type": args.hook_type,
        "hook": args.hook,
        "views": args.views,
        "hold3s": args.hold3s,
        "viewed_pct": args.viewed_pct,
        "avg_watch": args.avg_watch,
        "drop_second": args.drop_second,
        "sends": args.sends,
        "saves": args.saves,
        "follows": args.follows,
        "sends_pct": round(args.sends / views * 100.0, 2),
        "saves_pct": round(args.saves / views * 100.0, 2),
        "follow_pct": round(args.follows / views * 100.0, 2),
    }
    tier, fix = diagnose_episode(row)
    drop_scene = _map_drop_second_to_scene(workspace, args.episode, args.drop_second)
    if drop_scene:
        row["drop_scene"] = drop_scene
        fix += (
            f" | Cliff mapped to Scene {drop_scene['scene_index']} ('{drop_scene['type']}', "
            f"~{drop_scene['est_dur_s']}s): shorten hold or inject word-synced beat."
        )
    row["tier"] = tier
    row["diagnosis"] = fix
    existing = [json.loads(ln) for ln in log_p.read_text(encoding="utf-8").splitlines() if ln.strip()] if log_p.exists() else []
    replaced = False
    for idx_e, old in enumerate(existing):
        if old.get("episode") == row["episode"] and old.get("platform") == row["platform"]:
            existing[idx_e] = row
            replaced = True
            break
    if not replaced:
        existing.append(row)
    log_p.write_text("\n".join(json.dumps(r) for r in existing) + "\n", encoding="utf-8")

    sequels_queued = _sync_calendar_on_log(workspace, row)
    row["sequels_auto_queued"] = sequels_queued

    if args.hook and (row["sends_pct"] >= 2.0 or (args.hold3s >= 76.0 and args.avg_watch >= 88.0)):
        _append_swipe(workspace, args.episode, args.platform, args.hook_type, args.hold3s, row["sends_pct"], args.hook)

    print(json.dumps(row, indent=2))
    return row


def cmd_log_ab(workspace: Path, args: argparse.Namespace) -> dict:
    """Evaluate Trial Reel A/B hook variants with Bonferroni-adjusted z-test significance on 3s Hold, Sends/Reach & avg_watch guard."""
    hooks_map: dict[str, str] = {}
    for hspec in (args.hook or []):
        if ":" in hspec:
            k, v = hspec.split(":", 1)
            hooks_map[k.strip().lower()] = v.strip()

    parsed = []
    for spec in args.variant:
        parts = spec.split(":")
        if len(parts) < 4:
            raise ValueError(f"Invalid --variant '{spec}'. Expected label:views:hold3s:sends_pct[:avg_watch]")
        lbl = parts[0].strip().lower()
        views = int(parts[1])
        hold3s = float(parts[2])
        sends_pct = float(parts[3])
        avg_w = float(parts[4]) if len(parts) >= 5 else 80.0
        comp = round(hold3s * sends_pct, 2)
        parsed.append({
            "label": lbl, "views": views, "hold3s": hold3s, "sends_pct": sends_pct,
            "avg_watch": avg_w, "composite": comp, "hook": hooks_map.get(lbl, ""),
        })
    parsed.sort(key=lambda x: x["composite"], reverse=True)
    best = parsed[0]
    runner = parsed[1] if len(parsed) > 1 else None
    lift_pct = round(((best["composite"] - runner["composite"]) / max(runner["composite"], 0.01)) * 100.0, 1) if runner else 100.0

    z_hold, p_hold = _two_prop_ztest(best["hold3s"] / 100.0, best["views"], runner["hold3s"] / 100.0, runner["views"]) if runner else (0.0, 1.0)
    z_sends, p_sends = _two_prop_ztest(best["sends_pct"] / 100.0, best["views"], runner["sends_pct"] / 100.0, runner["views"]) if runner else (0.0, 1.0)
    # Only count significance in the winning direction (z > 0), apply Bonferroni correction for multiple variants/metrics,
    # and block promotion if either proportion significantly regressed or avg_watch dropped >8 pts
    p_hold_pos = p_hold if z_hold > 0 else 1.0
    p_sends_pos = p_sends if z_sends > 0 else 1.0
    n_tests = max(1, 2 * max(1, len(parsed) - 1))
    best_p_raw = min(p_hold_pos, p_sends_pos)
    best_p = round(min(1.0, best_p_raw * n_tests), 4)
    has_sig_regression = (z_hold < -1.96) or (z_sends < -1.96) or (runner is not None and best["avg_watch"] < runner["avg_watch"] - 8.0)
    enough_sample = all(v["views"] >= 300 for v in parsed)

    if enough_sample and lift_pct >= 15.0 and not has_sig_regression and best_p <= 0.05:
        confidence = "HIGH_95"
    elif enough_sample and lift_pct >= 15.0 and not has_sig_regression and best_p <= 0.10:
        confidence = "MODERATE_90"
    else:
        confidence = "INCONCLUSIVE"
    confident = confidence in ("HIGH_95", "MODERATE_90")

    # Estimate minimum views/variant needed for 80% power at alpha=0.05 on sends rate if inconclusive
    views_needed = 0
    if not confident and runner:
        p1, p2 = best["sends_pct"] / 100.0, runner["sends_pct"] / 100.0
        delta = max(abs(p1 - p2), 0.005)
        pbar = max(0.005, min(0.95, 0.5 * (p1 + p2)))
        req_n = int(math.ceil(2.0 * (2.8 ** 2) * pbar * (1.0 - pbar) / (delta ** 2)))
        views_needed = max(300, min(15_000, req_n))

    vid_file = "final_video.mp4" if best["label"] == "control" else f"final_video_hook_{best['label']}.mp4"
    cov_file = "cover_4x5.png" if best["label"] == "control" else f"cover_4x5_hook_{best['label']}.png"
    res = {
        "date": dt.date.today().isoformat(),
        "episode": args.episode,
        "winner": best["label"],
        "lift_over_runner_up_pct": lift_pct,
        "statistically_clear": confident,
        "confidence_tier": confidence,
        "stats": {"z_hold": z_hold, "p_hold": p_hold, "z_sends": z_sends, "p_sends": p_sends, "p_bonferroni": best_p},
        "recommended_views_per_variant": views_needed if not confident else best["views"],
        "promote_video": vid_file,
        "promote_cover": cov_file,
        "recommendation": (
            f"PROMOTE `{best['label']}` ({vid_file} + {cov_file}) to Main IG Grid now! "
            f"(+{lift_pct}% lift, {confidence}, p_adj={best_p})"
            if confident else
            f"INCONCLUSIVE: `{best['label']}` leads (+{lift_pct}%, p_adj={best_p}); wait for ~{views_needed} views/variant before locking Main Grid."
        ),
        "variants": parsed,
    }
    with (workspace / "ab_results.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(res) + "\n")
    if confident and best.get("hook"):
        _append_swipe(workspace, f"{args.episode}:{best['label']}", "ig-trial", "Trial-AB-Winner",
                      best["hold3s"], best["sends_pct"], best["hook"])
    print(json.dumps(res, indent=2))
    return res


def cmd_rebalance(workspace: Path) -> dict:
    """Dynamically rebalance remaining planned calendar slots to 70% #1 winner / 20% #2 / 10% wildcard."""
    log_p = workspace / "performance_log.jsonl"
    cal_p = workspace / "series_calendar.json"
    if not cal_p.exists():
        raise FileNotFoundError(f"Missing {cal_p}")
    rows = [json.loads(ln) for ln in log_p.read_text(encoding="utf-8").splitlines() if ln.strip()] if log_p.exists() else []
    if not rows:
        out = {"rebalanced": 0, "reason": "No performance_log.jsonl data yet."}
        print(json.dumps(out, indent=2))
        return out

    by_p: dict[str, list[dict]] = defaultdict(list)
    for r in rows[-14:]:
        by_p[r.get("pillar") or "Hidden Mechanism"].append(r)
    ranked_p = sorted(
        by_p.keys(),
        key=lambda k: (sum(x["sends_pct"] * x["avg_watch"] for x in by_p[k]) / len(by_p[k])),
        reverse=True,
    )
    all_names = [p[0] for p in PILLAR_TEMPLATES]
    for nm in all_names:
        if nm not in ranked_p:
            ranked_p.append(nm)
    p1, p2, p3 = ranked_p[0], ranked_p[1], ranked_p[2]
    theme_map = {p[0]: p[1] for p in PILLAR_TEMPLATES}
    hook_map = {p[0]: p[2] for p in PILLAR_TEMPLATES}

    # 70/20/10 repeating 10-slot pattern
    pattern = [p1, p1, p2, p1, p1, p1, p2, p1, p1, p3]
    cal = json.loads(cal_p.read_text(encoding="utf-8"))
    changed = 0
    slot_i = 0
    for ep in cal.get("sprint", []):
        if ep.get("status") == "planned" and ep.get("priority") != "HIGH_SEQUEL" and not str(ep.get("topic") or "").strip():
            target_p = pattern[slot_i % len(pattern)]
            if ep.get("pillar") != target_p:
                ep["hook_archetype"] = hook_map.get(target_p, ep.get("hook_archetype", "Design Conspiracy"))
            ep["pillar"] = target_p
            ep["lead_theme"] = theme_map.get(target_p, "paper")
            ep["preset"] = PRESET_ROTATION[slot_i % len(PRESET_ROTATION)]
            slot_i += 1
            changed += 1
    cal_p.write_text(json.dumps(cal, indent=2), encoding="utf-8")
    out = {"rebalanced_slots": changed, "allocation": {"70%": p1, "20%": p2, "10%": p3}}
    print(json.dumps(out, indent=2))
    return out


def cmd_diagnose(workspace: Path) -> dict:
    log_p = workspace / "performance_log.jsonl"
    rows = [json.loads(ln) for ln in log_p.read_text(encoding="utf-8").splitlines() if ln.strip()] if log_p.exists() else []
    if not rows:
        out = {"episodes": 0, "status": "NO_DATA", "next_action": "Publish 5 calibration episodes and log Insights via growth_ops.py log."}
        print(json.dumps(out, indent=2))
        return out

    def _agg(sub: list[dict]) -> dict:
        tv = sum(r["views"] for r in sub)
        tf = sum(r["follows"] for r in sub)
        return {
            "n": len(sub), "views": tv, "follows": tf,
            "avg_hold3s": round(sum(r["hold3s"] for r in sub) / len(sub), 1),
            "avg_watch": round(sum(r["avg_watch"] for r in sub) / len(sub), 1),
            "avg_sends_pct": round(sum(r["sends_pct"] for r in sub) / len(sub), 2),
            "avg_saves_pct": round(sum(r.get("saves_pct", 0.0) for r in sub) / len(sub), 2),
            "follow_conv_pct": round((tf / max(1, tv)) * 100.0, 3),
        }

    all_agg = _agg(rows)
    recent_agg = _agg(rows[-7:])

    by_pillar: dict[str, list[dict]] = defaultdict(list)
    by_hook: dict[str, list[dict]] = defaultdict(list)
    by_plat: dict[str, list[dict]] = defaultdict(list)
    tier_counts: dict[str, int] = defaultdict(int)
    for r in rows:
        by_pillar[r.get("pillar") or "Unspecified"].append(r)
        by_hook[r.get("hook_type") or "Unspecified"].append(r)
        by_plat[r.get("platform") or "ig"].append(r)
        tier_counts[r.get("tier", "SOLID_PERFORMER")] += 1

    rank = lambda grp: sorted(
        [{"name": k, "n": len(v), "avg_views": int(sum(x["views"] for x in v) / len(v)),
          "avg_sends_pct": round(sum(x["sends_pct"] for x in v) / len(v), 2),
          "avg_watch": round(sum(x["avg_watch"] for x in v) / len(v), 1),
          "total_follows": sum(x["follows"] for x in v)} for k, v in grp.items()],
        key=lambda x: (x["avg_sends_pct"], x["avg_views"]), reverse=True,
    )
    pillars_ranked, hooks_ranked, plats_ranked = rank(by_pillar), rank(by_hook), rank(by_plat)

    tot_follows = all_agg["follows"]
    unique_eps = len({r.get("episode") for r in rows if r.get("episode")}) or len(rows)
    follows_per_ep = tot_follows / max(1, unique_eps)
    eps_needed_linear = int(round((100_000 - tot_follows) / follows_per_ep)) if follows_per_ep > 0 else 9999
    rem_follows = max(0, 100_000 - tot_follows)
    views_needed = int(rem_follows / max(all_agg["follow_conv_pct"] / 100.0, 0.004)) if rem_follows > 0 else 0
    breakouts_needed = max(0, math.ceil(views_needed / 1_500_000))

    n_eps = unique_eps
    milestone = next((m for m in MILESTONES_60D if n_eps <= m["day"]), MILESTONES_60D[-1])
    expected_at_ep = int(milestone["target_followers"] * min(1.0, n_eps / milestone["day"]))
    pace_status = "AHEAD_OF_100K_PACE" if tot_follows >= expected_at_ep else "BEHIND_PACE_FIX_BOTTLENECK"

    top_leak = max(((k, v) for k, v in tier_counts.items() if k.endswith("_LEAK")), key=lambda kv: kv[1], default=("NONE", 0))[0]
    action_map = {
        "HOOK_LEAK": "Priority #1: Run 3-hook Trial Reel tests (--hook-variants) and switch Frame 0 to match_cut, bold gouache cutout, or statement_shock (<=7 words, <=2.6s).",
        "RETENTION_LEAK": "Priority #1: Shorten holds <=4.2s, inject word-synced beats[] + Sobel X-Ray / waterfall / race_counter / document_zoom turns, and tighten unresolved loop bridges.",
        "SEND_LEAK": "Priority #1: Anchor every script on an everyday villain + explicit send_persona + screenshotable statement_shock/waterfall/document_zoom proof.",
        "FUNNEL_LEAK": "Priority #1: Enforce numbered series_tag + Bio promise + 3 pinned series Reels + Part 2 pinned comment to double follow conversion.",
        "NONE": f"Run `growth_ops.py rebalance` to lock 70% on winning pillar '{pillars_ranked[0]['name']}' + hook '{hooks_ranked[0]['name']}' and publish T+24h companion 4:5 carousels.",
    }
    report = {
        "episodes_logged": n_eps,
        "platform_posts_logged": len(rows),
        "total_views": all_agg["views"],
        "total_follows": tot_follows,
        "avg_hold3s_pct": all_agg["avg_hold3s"],
        "avg_watch_pct": all_agg["avg_watch"],
        "avg_sends_per_reach_pct": all_agg["avg_sends_pct"],
        "avg_saves_per_reach_pct": all_agg["avg_saves_pct"],
        "follow_conversion_pct": all_agg["follow_conv_pct"],
        "rolling_last_7": recent_agg,
        "follows_per_episode": round(follows_per_ep, 1),
        "projected_episodes_to_100k_at_current_rate": eps_needed_linear,
        "power_law_breakouts_1_5m_needed": breakouts_needed,
        "sprint_pace_status": pace_status,
        "primary_bottleneck": top_leak,
        "top_pillar": pillars_ranked[0],
        "top_hook_archetype": hooks_ranked[0],
        "platform_breakdown": plats_ranked,
        "next_7_days_plan": action_map[top_leak],
    }
    (workspace / "weekly_postmortem.md").write_text(
        f"# Weekly Growth Post-Mortem ({dt.date.today().isoformat()})\n\n"
        f"- **Sprint Pace:** `{pace_status}` (`{tot_follows:,}` / `100,000` followers across `{n_eps}` unique episodes / `{len(rows)}` platform posts | `{all_agg['views']:,}` total views)\n"
        f"- **All-Time Funnel:** 3s Hold `{all_agg['avg_hold3s']}%` | Avg Watch `{all_agg['avg_watch']}%` | Sends/Reach `{all_agg['avg_sends_pct']}%` | Saves/Reach `{all_agg['avg_saves_pct']}%` | Follow Conv `{all_agg['follow_conv_pct']}%`\n"
        f"- **Rolling Last-7 Trend:** 3s Hold `{recent_agg['avg_hold3s']}%` | Avg Watch `{recent_agg['avg_watch']}%` | Sends/Reach `{recent_agg['avg_sends_pct']}%` | Follow Conv `{recent_agg['follow_conv_pct']}%`\n"
        f"- **Breakout Math:** `{breakouts_needed}` breakout episodes (`~1.5M views` each at `{all_agg['follow_conv_pct']}%` follow conv) closes the gap to 100K.\n"
        f"- **Primary Bottleneck:** `{top_leak}`\n"
        f"- **Winning Pillar:** `{pillars_ranked[0]['name']}` (`{pillars_ranked[0]['avg_sends_pct']}%` sends/reach, `{pillars_ranked[0]['avg_views']:,}` avg views)\n"
        f"- **Winning Hook:** `{hooks_ranked[0]['name']}`\n\n"
        f"## Next-7-Days Adaptive Execution Plan\n- {action_map[top_leak]}\n",
        encoding="utf-8",
    )
    print(json.dumps(report, indent=2))
    return report


def cmd_batch(videos_dir: Path, force: bool = False, hook_variants: bool = False,
              lint_only: bool = False, renderer: str = "auto", workers: int | None = None) -> int:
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
        cur_hash = ""
        try:
            cur_hash = hashlib.sha256(json.dumps(json.loads(pl.read_text(encoding="utf-8")), sort_keys=True).encode("utf-8")).hexdigest()[:16]
        except Exception:
            cur_hash = ""
        if not force and qa_p.exists():
            try:
                old = json.loads(qa_p.read_text(encoding="utf-8"))
                same_plan = (not cur_hash) or (old.get("plan_sha256") == cur_hash)
                if old.get("passed") and same_plan:
                    results.append((ep_dir.name, "SKIPPED_PASSED", old.get("studio_score"), old.get("viral_score")))
                    continue
            except Exception:
                pass
        cmd = [sys.executable, str(MAKE_VIDEO), str(pl), str(ep_dir), "--renderer", renderer]
        if hook_variants:
            cmd.append("--hook-variants")
        if workers is not None:
            cmd += ["--workers", str(workers)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode == 0 and qa_p.exists():
            qa = json.loads(qa_p.read_text(encoding="utf-8"))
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
        f"| `{r[0]}` | {r[1]} | {r[2]}/100 | {r[3]}/100 |" for r in results
    ) + "\n"
    (videos_dir / "batch_summary.md").write_text(summary, encoding="utf-8")
    print(summary)
    return 1 if failed else 0


def cmd_schedule(workspace: Path, days: int = 14) -> Path:
    """Export 14-day cross-platform schedule.csv + dynamic next_episode_brief.md."""
    cal_p = workspace / "series_calendar.json"
    if not cal_p.exists():
        raise FileNotFoundError(f"Missing {cal_p}. Run: growth_ops.py init {workspace} --handle ... --niche ...")
    cal = json.loads(cal_p.read_text(encoding="utf-8"))
    sprint = cal.get("sprint", [])
    planned = [e for e in sprint if e.get("status") != "published"][:days]
    start_d = dt.date.today()

    csv_p = workspace / "schedule.csv"
    with csv_p.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["publish_date", "day", "episode_id", "phase", "priority", "pillar", "lead_theme", "preset",
                    "hook_archetype", "reel_platforms", "trial_reel_ab", "carousel_24h_later", "status", "topic"])
        for idx, ep in enumerate(planned):
            pub = (start_d + dt.timedelta(days=idx)).isoformat()
            w.writerow([
                pub, ep["day"], ep["episode_id"], ep["phase"], ep.get("priority", "NORMAL"), ep["pillar"],
                ep["lead_theme"], ep.get("preset", "exhibit_b"), ep["hook_archetype"], "IG Reels + YT Shorts + TikTok",
                "YES (2-3 hooks)" if ep.get("trial_reel_ab") else "no",
                "YES (IG Feed + TikTok Photo)" if ep.get("carousel_companion") else "no",
                ep.get("status", "planned"), ep.get("topic", ""),
            ])

    swipe_p = workspace / "hook_swipe_file.md"
    top_hooks = [ln for ln in swipe_p.read_text(encoding="utf-8").splitlines() if ln.startswith("| 20")][-3:] if swipe_p.exists() else []
    backlog_p = workspace / "topic_backlog.json"
    backlog = json.loads(backlog_p.read_text(encoding="utf-8")).get("topics", [])[:4] if backlog_p.exists() else []

    nxt = planned[0] if planned else {"day": 1, "episode_id": "ep001", "pillar": "Hidden Mechanism", "lead_theme": "paper", "preset": "exhibit_b", "hook_archetype": "Design Conspiracy", "priority": "NORMAL", "topic": ""}
    bp_map = {
        "Hidden Mechanism": "Blueprint 1 or 7 (Hidden Mechanism / Quiet Desk — cutout+xray or desk_collage -> newspaper -> noir dossier -> compare -> quote -> loop)",
        "Receipt / Teardown": "Blueprint 2 or 3 (Cost Teardown / Match-Cut — match_cut or statement_shock -> noir scale/race_counter -> waterfall -> unit_grid -> dossier -> loop)",
        "Contrarian Reversal": "Blueprint 4 or 5 (Contrarian / Filing — noir bg_image+strike -> chart -> document_zoom -> noir stat -> steps -> loop)",
    }
    backlog_block = "\n".join(
        f"- `[{t['viral_potential']}/100]` **{t['topic']}** (*{t['pillar']}* / `{t['hook_archetype']}` / `{t.get('source', 'manual')}`)" for t in backlog
    ) if backlog else "- *(Run `growth_ops.py score-topics` or `add-outlier`, or pick from `references/viral_topic_bank.md`)*"

    brief_p = workspace / "next_episode_brief.md"
    brief_p.write_text(
        f"# Next Episode Production Brief — `{nxt['episode_id']}` (Day {nxt['day']} / 60)\n\n"
        f"- **Channel:** `{cal.get('handle')}` | **Niche:** {cal.get('niche')}\n"
        f"- **Priority:** `{nxt.get('priority', 'NORMAL')}` | **Assigned Topic:** {nxt.get('topic') or '*(pick top-ranked backlog topic below)*'}\n"
        f"- **Series Pillar:** **{nxt['pillar']}** | **Lead Theme Polarity:** `{nxt['lead_theme']}` | **Visual Preset:** `{nxt.get('preset', 'exhibit_b')}`\n"
        f"- **Assigned Hook Archetype:** `{nxt['hook_archetype']}`\n"
        f"- **Recommended Blueprint (`references/blueprint_templates.md`):** {bp_map.get(nxt['pillar'], bp_map['Hidden Mechanism'])}\n"
        f"- **Trial Reel A/B Hooks:** `{'REQUIRED (--hook-variants)' if nxt.get('trial_reel_ab') else 'Optional'}`\n"
        f"- **Companion 4:5 Carousel (T+24h):** `{'YES (auto-rendered)' if nxt.get('carousel_companion') else 'Optional'}`\n\n"
        f"## Top Scored Topics in Backlog (`topic_backlog.json`)\n{backlog_block}\n\n"
        f"## Recent Winning Hooks to Model (`hook_swipe_file.md`)\n"
        + ("\n".join(top_hooks) if top_hooks else "- *(No winners logged yet — run Calibration Sprint Days 1–14 and log via `growth_ops.py log`)*")
        + f"\n\n## 14-Day Schedule Export\n- Saved to `{csv_p}`\n",
        encoding="utf-8",
    )
    print(f"[OK] Exported {csv_p} ({len(planned)} days) and {brief_p}")
    return brief_p


_BLUEPRINT_SCENES = {
    1: ["title", "newspaper", "desk_collage", "dossier", "compare", "quote", "art"],
    2: ["title", "scale", "waterfall", "unit_grid", "dossier", "flow", "art"],
    3: ["match_cut", "statement_shock", "race_counter", "document_zoom", "bars", "quote", "art"],
    4: ["title", "chart", "split_reveal", "stat", "steps", "quote"],
    5: ["statement_shock", "document_zoom", "bars", "stat", "dossier", "art"],
    6: ["title", "map_route", "waterfall", "newspaper", "unit_grid", "compare", "art"],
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


def cmd_hook_lab(topic: str, villain: str = "", shock_stat: str = "", plan_json: Path | None = None) -> dict:
    """Generate & 4-Axis-score 5 distinct viral hook families for a topic, optionally writing top 3 to episode_plan.json."""
    clean_topic = topic.strip()
    v_label = villain.strip() or "the fine print"
    stat_str = shock_stat.strip() or "3x"
    kw = _extract_search_keyword(clean_topic)

    candidates = [
        {
            "family": "Loss Aversion",
            "label": "v1_loss_aversion",
            "type": "match_cut",
            "frames": [stat_str.upper(), "HIDDEN LINE", "YOUR BILL"],
            "headline": f"You pay *{stat_str}* extra for {kw}.",
            "narration": f"You lose {stat_str} on {clean_topic} before you even sign.",
            "axes": {"thumb_stop": 24, "curiosity_gap": 24, "specificity": 23, "send_reflex": 24},
        },
        {
            "family": "Smoking-Gun Clause",
            "label": "v2_smoking_gun",
            "type": "document_zoom",
            "headline": f"Line four hides *{stat_str}*.",
            "clause": f"Section 4.2 discloses {stat_str} added by {v_label}.",
            "callout": "LINE 4 PROOF",
            "narration": f"Check line four of {clean_topic}. {v_label} buried {stat_str} right there.",
            "axes": {"thumb_stop": 23, "curiosity_gap": 25, "specificity": 25, "send_reflex": 23},
        },
        {
            "family": "Authority Contradiction",
            "label": "v3_contradiction",
            "type": "kinetic_type",
            "lines": ["THE STICKER LIES.", f"IT COSTS {stat_str.upper()}.", "LOOK CLOSER."],
            "headline": f"The {kw} label is *legal fiction*.",
            "narration": f"What they stamp on {clean_topic} is legal fiction. The real number is {stat_str}.",
            "axes": {"thumb_stop": 25, "curiosity_gap": 23, "specificity": 22, "send_reflex": 23},
        },
        {
            "family": "Everyday Illusion",
            "label": "v4_illusion",
            "type": "title",
            "headline": f"That {kw} detail is a *{stat_str}* trap.",
            "narration": f"Every time you see {clean_topic}, one tiny detail quietly adds {stat_str}.",
            "axes": {"thumb_stop": 22, "curiosity_gap": 23, "specificity": 21, "send_reflex": 22},
        },
        {
            "family": "Absurd Ratio",
            "label": "v5_absurd_ratio",
            "type": "stat",
            "headline": f"*{stat_str}* markup on {kw}.",
            "narration": f"A {stat_str} gap hides inside {clean_topic}, and {v_label} counts on you never checking.",
            "axes": {"thumb_stop": 23, "curiosity_gap": 22, "specificity": 24, "send_reflex": 21},
        },
    ]

    for c in candidates:
        c["score"] = sum(c["axes"].values())
    candidates.sort(key=lambda x: x["score"], reverse=True)
    top3 = candidates[:3]

    injected = False
    if plan_json is not None and plan_json.exists():
        plan = json.loads(plan_json.read_text(encoding="utf-8"))
        hv_out = []
        for c in top3:
            entry = {"label": c["label"], "type": c["type"], "narration": c["narration"]}
            if "frames" in c:
                entry["frames"] = c["frames"]
            if "lines" in c:
                entry["lines"] = c["lines"]
            if "clause" in c:
                entry["clause"] = c["clause"]
                entry["callout"] = c.get("callout", "PROOF")
            if "headline" in c:
                entry["headline"] = c["headline"]
            hv_out.append(entry)
        plan["hook_variants"] = hv_out
        plan_json.write_text(json.dumps(plan, indent=2), encoding="utf-8")
        injected = True

    res = {
        "topic": clean_topic,
        "search_keyword": kw,
        "injected_into_plan": str(plan_json) if injected else None,
        "ranked_hooks": candidates,
    }
    print(json.dumps(res, indent=2))
    return res


def cmd_draft_skeleton(
    workspace: Path, episode: str | None = None, topic: str = "",
    blueprint: int | None = None, length: str = "dossier_35s",
) -> Path:
    """Scaffold a backlog-linked, history-aware, anti-template-rotated episode_plan.json skeleton."""
    cal_p = workspace / "series_calendar.json"
    cal = json.loads(cal_p.read_text(encoding="utf-8")) if cal_p.exists() else {"handle": "@EXHIBITB", "niche": "Editorial Dossiers", "sprint": []}
    sprint = cal.get("sprint", [])
    slot = None
    if episode:
        slot = next((e for e in sprint if e.get("episode_id") == episode), None)
    if slot is None:
        slot = next((e for e in sprint if e.get("status") != "published"), {"day": 1, "episode_id": episode or "ep001", "pillar": "Hidden Mechanism", "lead_theme": "paper", "preset": "exhibit_b"})

    ep_id = episode or slot.get("episode_id", "ep001")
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

    twist_idx = min(len(types) - 2, max(2, len(types) // 2))
    scenes = []
    for si, st in enumerate(types):
        is_tw = (si == twist_idx)
        sc: dict = {
            "type": st,
            "kicker": f"EXHIBIT 0{si + 1}",
            "narration": f"Replace with verified spoken narration for scene {si + 1}.",
        }
        if is_tw:
            sc["theme"] = "noir" if theme != "noir" else "paper"
            sc["twist"] = True
            sc["transition"] = "slash"
        if st in ("title", "art"):
            sc["headline"] = ep_topic if si == 0 else "The quiet reason behind the *price*."
        elif st == "match_cut":
            sc["frames"] = ["$5.75", "38 CENTS", "15X MARKUP"]
        elif st == "chat_thread":
            sc["title"] = "The Quiet Alert"
            sc["channel"] = "BANK ALERT // VERIFIED"
            sc["messages"] = [{"sender": "ALERT", "text": "Replace with exact verified notice.", "highlight": True}]
        elif st == "search_bar":
            sc["title"] = "Public Record"
            sc["query"] = ep_topic[:36]
            sc["result_title"] = "Primary Filing Excerpt"
            sc["snippet"] = "Replace with verified primary filing quote."
            sc["highlight"] = "verified primary"
        elif st == "timeline_scrubber":
            sc["title"] = "How The Number Moved"
            sc["stops"] = [{"year": "1995", "title": "Baseline", "value": "$1.00"}, {"year": "2026", "title": "Today", "value": "$5.75"}]
        elif st == "exploded_view":
            sc["title"] = "Inside The Price"
            sc["cutout"] = True
            sc["pins"] = [{"x": 0.35, "y": 0.42, "label": "RAW COST"}, {"x": 0.65, "y": 0.58, "label": "MARGIN"}]
        elif st == "kinetic_type":
            sc["lines"] = ["ONE NUMBER.", "FIFTEEN TIMES.", "PURE RENT."]
        elif st == "ranking_ladder":
            sc["title"] = "Where The Margin Sits"
            sc["tiers"] = [{"rank": "#1", "label": "Top Line", "value": "85%", "highlight": True}, {"rank": "#2", "label": "Remainder", "value": "15%"}]
        elif st in ("spatial_board", "canvas_tour"):
            sc["title"] = "Evidence Board"
            sc["nodes"] = [
                {"tag": "01 SOURCE", "title": "Origin Cost", "value": "$0.38", "x": 110, "y": 110},
                {"tag": "02 MIDDLE", "title": "Hidden Layer", "value": "+11x", "x": 600, "y": 310},
                {"tag": "03 REGISTER", "title": "Final Price", "value": "$5.75", "highlight": True, "x": 1060, "y": 130},
            ]
        elif st in ("receipt_tear", "thermal_print"):
            sc["title"] = "The Thermal Slip"
            sc["items"] = [
                {"label": "Sticker Rate", "value": "$149.00"},
                {"label": "Hidden Fee", "value": "+$52.00", "highlight": True},
            ]
            sc["total"] = {"label": "ACTUAL TOTAL", "value": "$201.00"}
        elif st in ("map_3d", "atlas_orbit"):
            sc["title"] = "Follow The Supply Chain"
            sc["stops"] = [
                {"label": "ORIGIN", "sub": "BASE COST", "x": 24, "y": 66},
                {"label": "FINAL STAMP", "sub": "RETAIL MARKUP", "x": 74, "y": 30, "highlight": True},
            ]
            sc["route_label"] = "SUPPLY ROUTE"
        elif st in ("xray_reveal", "anatomy_split"):
            sc["title"] = "Under The Loupe"
            sc["loupe_label"] = "FORENSIC X-RAY"
        else:
            sc["title"] = f"Scene {si + 1} Evidence"
        scenes.append(sc)

    if scenes:
        scenes[0]["hanging_tag"] = f"EP. {day_i:02d}"

    kw = _extract_search_keyword(ep_topic)
    dm_kw = re.sub(r"[^A-Z]", "", kw.split()[0].upper())[:10] or "RECEIPT"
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
        "part_next_teaser": f"Next in Exhibit B (Ep. {day_i + 1:02d}): the quiet fee hiding on your monthly statement.",
        "loop": True,
        "voice": "documentary_male",
        "brand_handle": cal.get("handle", "@EXHIBITB"),
        "series_tag": f"EXHIBIT B // {pillar}",
        "strict_number_grounding": True,
        "computed_values": {"example_delta": {"expr": "round(5.75 - 0.38, 2)", "expected": 5.37}},
        "sources": [{"label": "Primary Filing / Source", "url": "https://example.com"}],
        "hook_variants": [
            {"label": "v1_matchcut", "type": "match_cut", "frames": ["PRICE", "COST", "MARKUP"], "narration": "Alternate 2.4s kinetic match-cut hook."},
            {"label": "v2_warning", "type": "kinetic_type", "lines": ["CHECK LINE FOUR.", "RIGHT NOW."], "narration": "Alternate direct-warning pattern interrupt hook."},
            {"label": "v3_reversal", "type": "title", "headline": "The *15x* markup hiding in plain sight.", "narration": "Alternate contrarian reversal stat hook."},
        ],
        "social_metadata": {
            "search_keyword": kw,
            "dm_keyword": dm_kw,
            "dm_lead_magnet": f"Comment {dm_kw} and we'll DM the verified checklist & sources.",
            "send_persona": "Friend or coworker who pays this every week — DM: 'Look at slide 4 before you renew.'",
            "story_teaser": f"New Exhibit B dossier (#{day_i:02d}) just dropped",
            "instagram_caption": f"The exact math behind {ep_topic}. Save the receipt.",
            "tiktok_caption": f"{ep_topic} broken down with primary filings.",
            "tiktok_debate_comment": f"Is {ep_topic} fair convenience pricing or a hidden tax?",
            "youtube_title": ep_topic[:40],
            "youtube_description": f"Forensic breakdown of {ep_topic}.",
            "pinned_comment": f"Which everyday price should Exhibit B audit in Ep. {day_i + 1:02d}?",
            "hashtags": ["#consumermath", "#hiddenfees", "#economics", "#documentary", "#exhibitb"],
        },
        "scenes": scenes,
    }
    ep_dir = workspace / "videos" / ep_id
    ep_dir.mkdir(parents=True, exist_ok=True)
    out_p = ep_dir / "episode_plan.json"
    out_p.write_text(json.dumps(plan, indent=2), encoding="utf-8")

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
    (ep_dir / "art_prompts.md").write_text("\n".join(art_lines), encoding="utf-8")
    print(f"[OK] Drafted anti-template Blueprint #{bp_id} ({length}, {preset}/{mood}) -> {out_p} (+ art_prompts.md)")
    return out_p


def self_test() -> None:
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)
        cmd_init(ws, "@EXHIBITB", "US Hidden Money & Consumer Math")
        assert (ws / "voice.md").exists() and len(json.loads((ws / "series_calendar.json").read_text())["sprint"]) == 60
        cand_p = ws / "cands.json"
        cand_p.write_text(json.dumps([
            {"topic": "Why airport water costs $6.50", "pillar": "Receipt / Teardown", "villain": 19, "math_delta": 18, "physical_object": 19, "send_reflex": 18, "sequel_depth": 17},
            {"topic": "Generic savings tips", "pillar": "Hidden Mechanism", "villain": 5, "math_delta": 4, "physical_object": 6, "send_reflex": 4, "sequel_depth": 5},
        ]), encoding="utf-8")
        ranked = cmd_score_topics(ws, cand_p)
        assert ranked[0]["verdict"] == "GREENLIGHT_PRIORITY" and ranked[1]["verdict"] == "REWORK_OR_DROP"
        out_r = cmd_add_outlier(ws, argparse.Namespace(
            topic="Why Hotel Resort Fees Cost $52", outlier_views=1_800_000, channel_avg_views=120_000,
            hook="Your $149 room hides a $52 line item.", pillar="Receipt / Teardown",
            hook_type="Smoking-Gun Clause", frame0_object="Hotel invoice statement",
        ))
        assert out_r["outlier_multiplier"] == 15.0 and out_r["backlog_score"] >= 88
        # Auto-pull from topic_backlog + --length punch_18s + dm_keyword + hook-lab injection
        sk_p = cmd_draft_skeleton(ws, episode="ep001", topic="", blueprint=8, length="punch_18s")
        sk_data = json.loads(sk_p.read_text())
        assert sk_p.exists() and sk_data["scenes"][0]["type"] == "chat_thread" and len(sk_data["scenes"]) == 5
        assert len(sk_data.get("acts") or []) == 4 and len(sk_data.get("hook_variants") or []) == 3
        assert sk_data.get("motion_cadence") == "editorial_twos"
        assert sk_data["social_metadata"].get("dm_keyword") and len(sk_data["social_metadata"]["youtube_title"]) <= 40
        assert (sk_p.parent / "art_prompts.md").exists()
        assert sk_data["social_metadata"]["search_keyword"] not in _STOPWORDS
        hl_res = cmd_hook_lab("Hotel Resort Fees", villain="Booking checkout", shock_stat="$52", plan_json=sk_p)
        assert len(hl_res["ranked_hooks"]) == 5 and hl_res["injected_into_plan"] is not None
        assert len(json.loads(sk_p.read_text())["hook_variants"]) == 3
        # Exact qa_report.json scene_timings cliff mapping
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
            episode="ep001", platform="ig", pillar="Receipt / Teardown", hook_type="Hidden Cost Receipt",
            hook="$5.75 latte. 38 cents inside.", views=140_000, hold3s=83.0, viewed_pct=None, avg_watch=109.0,
            drop_second=14.2, sends=3900, saves=2400, follows=1650,
        ))
        assert r1["tier"] == "BREAKOUT_WINNER" and r1["sequels_auto_queued"] == 2
        assert r1.get("drop_scene", {}).get("scene_index") == 3 and r1["drop_scene"]["source"] == "exact_qa_timings"
        r_yt = cmd_log(ws, argparse.Namespace(
            episode="ep001", platform="yt", pillar="Receipt / Teardown", hook_type="Hidden Cost Receipt",
            hook="$5.75 latte. 38 cents inside.", views=95_000, hold3s=82.0, viewed_pct=84.0, avg_watch=108.0,
            drop_second=None, sends=0, saves=400, follows=900,
        ))
        assert r_yt["tier"] == "BREAKOUT_WINNER"
        diag = cmd_diagnose(ws)
        assert diag["episodes_logged"] == 1 and diag["platform_posts_logged"] == 2 and diag["total_views"] == 235_000
        ab = cmd_log_ab(ws, argparse.Namespace(
            episode="ep001",
            variant=["control:520:70:1.6:82", "v1:550:84:3.0:101", "v2:490:65:1.1:75"],
            hook=["v1:$5.75 latte. 38 cents inside."],
        ))
        assert ab["winner"] == "v1" and ab["statistically_clear"] and ab["confidence_tier"] == "HIGH_95"
        assert ab["promote_video"] == "final_video_hook_v1.mp4"
        ab_watch_reg = cmd_log_ab(ws, argparse.Namespace(
            episode="ep003",
            variant=["control:600:70:1.6:96", "v1:600:85:3.2:74"],
            hook=[],
        ))
        assert not ab_watch_reg["statistically_clear"]
        ab_noise = cmd_log_ab(ws, argparse.Namespace(
            episode="ep002",
            variant=["control:320:72:2.0:80", "v1:320:74:2.3:81"],
            hook=[],
        ))
        assert not ab_noise["statistically_clear"] and ab_noise["confidence_tier"] == "INCONCLUSIVE"
        assert ab_noise["recommended_views_per_variant"] >= 300
        cal_p = ws / "series_calendar.json"
        cal_d = json.loads(cal_p.read_text(encoding="utf-8"))
        cal_d["sprint"][4]["topic"] = "Locked Sponsor Essay"
        cal_d["sprint"][4]["pillar"] = "Contrarian Reversal"
        cal_p.write_text(json.dumps(cal_d, indent=2), encoding="utf-8")
        reb = cmd_rebalance(ws)
        cal_after = json.loads(cal_p.read_text(encoding="utf-8"))
        assert cal_after["sprint"][4]["pillar"] == "Contrarian Reversal"
        assert reb["rebalanced_slots"] > 50 and reb["allocation"]["70%"] == "Receipt / Teardown"
        brief = cmd_schedule(ws, days=14)
        assert brief.exists() and (ws / "schedule.csv").exists() and "HIGH_SEQUEL" in brief.read_text()
        vdir = ws / "videos"
        (vdir / "ep_bad").mkdir(parents=True)
        (vdir / "ep_bad" / "episode_plan.json").write_text("{broken json", encoding="utf-8")
        assert cmd_batch(vdir, lint_only=True) == 1
        (vdir / "ep_bad" / "episode_plan.json").write_text(json.dumps({"title": "Clean", "scenes": [{"type": "title", "headline": "Short", "narration": "Crisp line."}]}), encoding="utf-8")
        assert cmd_batch(vdir, lint_only=True) == 0
    print("[growth-ops v12.0 self-test] OK (hook-lab 5-family scorer + bimodal --length + dm_keyword + platform-native IG/YT/TT + Bonferroni A/B)")


def main() -> int:
    ap = argparse.ArgumentParser(description="0-to-100K in 60 Days Closed-Loop Faceless Growth OS (v12.0).")
    ap.add_argument("--self-test", action="store_true")
    sub = ap.add_subparsers(dest="cmd")

    p_init = sub.add_parser("init")
    p_init.add_argument("workspace", type=Path)
    p_init.add_argument("--handle", required=True)
    p_init.add_argument("--niche", required=True)
    p_init.add_argument("--voice", default="documentary_male")

    p_score = sub.add_parser("score-topics")
    p_score.add_argument("workspace", type=Path)
    p_score.add_argument("topics_json", type=Path)

    p_out = sub.add_parser("add-outlier")
    p_out.add_argument("workspace", type=Path)
    p_out.add_argument("--topic", required=True)
    p_out.add_argument("--outlier-views", type=int, required=True)
    p_out.add_argument("--channel-avg-views", type=int, required=True)
    p_out.add_argument("--hook", default="")
    p_out.add_argument("--pillar", default="Receipt / Teardown")
    p_out.add_argument("--hook-type", default="Smoking-Gun Clause")
    p_out.add_argument("--frame0-object", default="")

    p_hl = sub.add_parser("hook-lab")
    p_hl.add_argument("--topic", required=True)
    p_hl.add_argument("--villain", default="")
    p_hl.add_argument("--shock-stat", default="")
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
    p_log.add_argument("--hold3s", type=float, required=True)
    p_log.add_argument("--viewed-pct", type=float, default=None, help="Optional YT Shorts Viewed vs Swiped Away %.")
    p_log.add_argument("--avg-watch", type=float, required=True)
    p_log.add_argument("--drop-second", type=float, default=None, help="Optional retention drop-off second.")
    p_log.add_argument("--sends", type=int, default=0)
    p_log.add_argument("--saves", type=int, default=0)
    p_log.add_argument("--follows", type=int, default=0)

    p_ab = sub.add_parser("log-ab")
    p_ab.add_argument("workspace", type=Path)
    p_ab.add_argument("--episode", required=True)
    p_ab.add_argument("--variant", action="append", required=True, help="Format: label:views:hold3s:sends_pct[:avg_watch]")
    p_ab.add_argument("--hook", action="append", default=[], help="Optional label:hook_text")

    p_reb = sub.add_parser("rebalance")
    p_reb.add_argument("workspace", type=Path)

    p_diag = sub.add_parser("diagnose")
    p_diag.add_argument("workspace", type=Path)

    p_sched = sub.add_parser("schedule")
    p_sched.add_argument("workspace", type=Path)
    p_sched.add_argument("--days", type=int, default=14)

    p_bat = sub.add_parser("batch")
    p_bat.add_argument("videos_dir", type=Path)
    p_bat.add_argument("--force", action="store_true")
    p_bat.add_argument("--hook-variants", action="store_true")
    p_bat.add_argument("--lint-only", action="store_true")
    p_bat.add_argument("--renderer", default="auto", choices=["auto", "web", "pil"])
    p_bat.add_argument("--workers", type=int, default=None)

    args = ap.parse_args()
    if args.self_test:
        self_test()
        return 0
    if args.cmd == "init":
        cmd_init(args.workspace, args.handle, args.niche, args.voice)
    elif args.cmd == "score-topics":
        cmd_score_topics(args.workspace, args.topics_json)
    elif args.cmd == "add-outlier":
        cmd_add_outlier(args.workspace, args)
    elif args.cmd == "hook-lab":
        cmd_hook_lab(args.topic, villain=args.villain, shock_stat=args.shock_stat, plan_json=args.plan)
    elif args.cmd == "draft-skeleton":
        cmd_draft_skeleton(args.workspace, episode=args.episode, topic=args.topic, blueprint=args.blueprint, length=args.length)
    elif args.cmd == "log":
        cmd_log(args.workspace, args)
    elif args.cmd == "log-ab":
        cmd_log_ab(args.workspace, args)
    elif args.cmd == "rebalance":
        cmd_rebalance(args.workspace)
    elif args.cmd == "diagnose":
        cmd_diagnose(args.workspace)
    elif args.cmd == "schedule":
        cmd_schedule(args.workspace, days=args.days)
    elif args.cmd == "batch":
        return cmd_batch(args.videos_dir, force=args.force, hook_variants=args.hook_variants,
                         lint_only=args.lint_only, renderer=args.renderer, workers=args.workers)
    else:
        ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
