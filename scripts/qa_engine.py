#!/usr/bin/env python3
"""8-Dimension Anti-Slop/Humanizer Viral Linter & Fail-Closed Broadcast QA Engine (Exhibit B Apex Cinema v15.0).

Evaluates episode_plan.json pre-render (--lint-only, <15ms) across 8 dimensions
(hook, pacing, shareability, craft, math, voice_clarity, loop, search_seo_and_dm_reflex)
with 5-check AI-Humanizer (slop ban, invisible watermarks, em-dash abuse, FK grade, burstiness),
Jaccard episode-fingerprint originality, anti-repetition checks, and expanded on-screen number
grounding — and enforces fail-closed post-render broadcast gates including Klik Anim p10
floor-relative motion energy, 3-segment 3.2Mbps social SSIM, encoded AAC loudness/true-peak,
zero broken images, hero scale >=140px, frame0 edge density, consistent neural voice,
packaging DOM QA, ±6f cut integrity, and dual visual+verbal Trial Reel originality.
"""

from __future__ import annotations

import ast
import json
import operator
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audio_engine import normalize_for_tts, run_cmd, strip_pause_tags
from studio_common import STUDIO_VERSION, default_history_path

W, H = 1080, 1920
FILLER_TAGS = {"#fyp", "#viral", "#explore", "#reels", "#trending", "#instagood", "#foryou", "#foryoupage", "#viralreels", "#shorts"}
CTA_RE = re.compile(r"(?i)\b(?:save this|share this|send this|follow (?:me|for)|comment\b|dm me|link in bio)\b")
BAIT_CTA_RE = re.compile(r"(?i)\b(?:like and subscribe|smash that|comment yes|drop a |follow for more|share this with \d|link in bio)\b")
BANNED_OPENER_RE = re.compile(r"(?i)^\s*(?:so|and|but|or|well|basically|honestly|today|hey\s+guys|hi\s+everyone|welcome\s+back|in\s+this\s+video|today\s+we(?:'re|\s+are)|let's\s+talk\s+about|did\s+you\s+know)\b")
INVISIBLE_WATERMARK_RE = re.compile(r"[\u200b\u200c\u200d\ufeff\u2060]")
AI_SLOP_RE = re.compile(
    r"(?i)\b(?:delve|tapestry|testament|paramount|multifaceted|intricate|realm|nuanced|landscape|game[- ]changer|"
    r"quietly\s+reshaping|quietly\s+revolutionizing|unlock\s+the\s+power|elevate\s+your|"
    r"here(?:'s|\s+is)\s+the\s+(?:dark\s+)?truth|the\s+dark\s+truth|most\s+people\s+don'?t\s+realize|"
    r"nobody\s+talks\s+about\s+this|let'?s\s+break\s+it\s+down|buckle\s+up|you\s+won'?t\s+believe|"
    r"wait\s+until\s+the\s+end|in\s+a\s+world\s+where|what\s+if\s+i\s+told\s+you|hidden\s+in\s+plain\s+sight)\b"
)
SPECIFIC_RE = re.compile(r"(?:\$?\d[\d.,]*%?|\b(?:19|20)\d{2}\b|\b[A-Z][a-z]{2,}\b)")
_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos,
}
_DYNAMIC_TYPES = {
    "chart", "bars", "bar_chart", "dossier", "receipt", "compare", "split_compare",
    "steps", "process_steps", "timeline", "split_reveal", "newspaper", "clippings",
    "scale", "balance", "flow", "diagram", "unit_grid", "waffle", "waterfall",
    "bridge", "document_zoom", "evidence", "map_route", "geo_card",
    "match_cut", "desk_collage", "statement_shock", "race_counter",
    "chat_thread", "notification_shock", "search_bar", "browser_receipt",
    "timeline_scrubber", "scrubber", "exploded_view", "layered_anatomy",
    "kinetic_type", "type_slam", "ranking_ladder", "pyramid", "leaderboard",
    "word_act_out", "act_out", "ticker_tape", "market_scroll",
    "redacted_memo", "classified_file", "split_evidence", "object_proof",
    "spatial_board", "canvas_tour",
    "map_3d", "atlas_orbit", "receipt_tear", "thermal_print", "xray_reveal", "anatomy_split",
}
_VISUAL_FOCAL_TYPES = set(_DYNAMIC_TYPES)


def _count_syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 1
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    groups = re.findall(r"[aeiouy]{1,2}", w)
    return max(1, len(groups))


def compute_fk_grade(text: str) -> float:
    """Compute Flesch-Kincaid Grade Level for spoken clarity (sweet spot: Grade 5.0 - 9.0)."""
    clean = strip_pause_tags(text)
    sents = [s.strip() for s in re.split(r"[.!?]+", clean) if s.strip()]
    words = [w for w in re.findall(r"[A-Za-z]+", clean)]
    if not sents or len(words) < 6:
        return 6.5
    syl = sum(_count_syllables(w) for w in words)
    grade = 0.39 * (len(words) / len(sents)) + 11.8 * (syl / len(words)) - 15.59
    return round(max(1.0, min(18.0, grade)), 1)


def _eval_math_expr(expr: str) -> float:
    """AST-safe arithmetic evaluator (zero eval() risk) for verifying exact consumer-math claims."""
    def _go(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](_go(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            left, right = _go(node.left), _go(node.right)
            if isinstance(node.op, ast.Pow) and (abs(right) > 12 or abs(left) > 1e6):
                raise ValueError(f"Exponent out of safe range: {left} ** {right}")
            return _OPS[type(node.op)](left, right)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in ("round", "abs"):
            args = [_go(a) for a in node.args]
            return float(round(args[0], int(args[1])) if node.func.id == "round" and len(args) == 2 else (round(args[0]) if node.func.id == "round" else abs(args[0])))
        raise ValueError(f"Unsupported math node: {type(node).__name__}")
    return float(_go(ast.parse(expr, mode="eval").body))


def verify_computed_values(computed: dict) -> list[str]:
    """Verify every exact calculation in episode_plan['computed_values'] (zero guessed LLM math)."""
    errs: list[str] = []
    for k, spec in (computed or {}).items():
        if not isinstance(spec, dict) or "expr" not in spec or "expected" not in spec:
            continue
        try:
            actual = _eval_math_expr(str(spec["expr"]))
            exp = float(spec["expected"])
            tol = float(spec.get("tol", 0.015))
            if abs(actual - exp) > tol:
                errs.append(f"math mismatch '{k}': {spec['expr']} = {actual:.4f} != expected {exp}")
        except Exception as exc:
            errs.append(f"invalid math expr '{k}': {exc}")
    return errs


def _load_recent_history(history_path: Path, n: int = 5) -> list[dict]:
    if not history_path.exists():
        return []
    lines = [ln.strip() for ln in history_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    out = []
    for ln in lines[-n:]:
        try:
            out.append(json.loads(ln))
        except Exception:
            pass
    return out


def evaluate_plan(plan: dict, scenes_meta: list[dict] | None = None,
                  history_path: Path | None = None, plan_dir: Path | None = None) -> dict:
    """Score viral readiness & craft (0-100) across 8 dimensions and emit actionable warnings."""
    warns: list[str] = []
    dims = {
        "hook": 100, "pacing": 100, "shareability": 100, "craft": 100,
        "math": 100, "voice_clarity": 100, "loop": 100, "search_seo_and_dm_reflex": 100,
    }
    score = 100

    def deduct(dim: str, pts: int, msg: str) -> None:
        nonlocal score
        warns.append(msg)
        score -= pts
        dims[dim] = max(0, dims[dim] - min(100, pts * 4))

    meta = plan.get("social_metadata", {}) or {}
    scenes = plan.get("scenes", []) or []

    # 1. Platform copy, 125-char fold, CTA discipline, hashtag cap, DM-send persona
    raw_tags = [str(t).strip() for t in meta.get("hashtags", []) if str(t).strip()]
    clean_tags = [t for t in raw_tags if t.lower() not in FILLER_TAGS][:5]
    if len(clean_tags) < len(raw_tags):
        deduct("shareability", 4, "hashtags trimmed to <=5 non-filler tags (2026 IG cap)")
    ig_cap = str(meta.get("instagram_caption", "")).strip()
    fold = ig_cap[:125] + ("... more" if len(ig_cap) > 125 else "")
    if len(set(m.group(0).lower() for m in CTA_RE.finditer(ig_cap))) > 1:
        deduct("shareability", 5, "instagram_caption stacks multiple CTAs (pick 1 single CTA)")
    yt_title = str(meta.get("youtube_title") or plan.get("title") or "").strip()
    if len(yt_title) > 40:
        deduct("shareability", 4 if len(yt_title) > 60 else 2, f"youtube_title is {len(yt_title)} chars (keep <=40 for mobile Shorts feed)")
    if not str(meta.get("pinned_comment", "")).strip():
        deduct("shareability", 3, "missing pinned_comment (add a debate or series-binge prompt)")

    # 2. 4-Axis Hook & Frame 0 Scroll-Stop check
    if scenes:
        s0 = scenes[0]
        h0 = str(s0.get("headline") or s0.get("title") or s0.get("quote") or "").strip()
        if not h0 and s0.get("type") == "match_cut":
            f0 = (s0.get("frames") or s0.get("cards") or [""])[0]
            h0 = f0.get("text", "") if isinstance(f0, dict) else str(f0)
        h0_clean = h0.replace("*", "").strip()
        h0_words = h0_clean.split()
        n0 = strip_pause_tags(str(s0.get("narration") or ""))
        if len(h0_words) > 10:
            deduct("hook", 8, f"scene 1 headline is {len(h0_words)} words (aim <=8, max 10)")
        if BANNED_OPENER_RE.match(n0) or BANNED_OPENER_RE.match(h0_clean):
            deduct("hook", 10, "scene 1 opens with weak/banned filler (So/And/But/Well/Hey guys/In this video/Did you know)")
        if h0_clean.endswith("?") and re.search(r"\d", h0_clean):
            deduct("hook", 4, "avoid '?' stat-upspeak in scene 1 headline (state tension declaratively)")
        if h0_clean and n0 and h0_clean.lower() == n0.lower().rstrip("."):
            deduct("hook", 5, "scene 1 headline repeats narration verbatim (make visual headline complementary)")
        if len(n0.split()) > 13:
            deduct("hook", 5, f"scene 1 narration is {len(n0.split())} words (aim <=11 for <=3.2s hook)")
        if "thanks for watching" in str(scenes[-1].get("narration", "")).lower():
            deduct("loop", 8, "avoid 'thanks for watching' outro (kills seamless replay loop)")

    # 3. Visual velocity, 80/20 polarity, anti-"mostly text", scene variety, overflow & spoiler locks
    if len(scenes) < 5:
        deduct("pacing", 6, f"only {len(scenes)} scenes (aim 6-8 for sustained visual velocity)")
    types = [str(s.get("type", "title")).lower() for s in scenes]
    for i in range(1, len(types)):
        if types[i] == types[i - 1] and types[i] not in ("title", "art", "hero"):
            deduct("craft", 5, f"scenes {i} and {i + 1} repeat identical type '{types[i]}' back-to-back")
            break
    # Anti-repetition: flag 3+ consecutive identical archetypes (including title/hero) OR 3+ identical explicit camera moves
    for i in range(2, len(types)):
        if types[i] == types[i - 1] == types[i - 2]:
            deduct("craft", 5, f"scenes {i - 1}-{i + 1} repeat '{types[i]}' 3x in a row (break monotony with data/map/receipt/xray)")
            break
    cams = [str(s.get("camera") or "").lower().strip() for s in scenes]
    for i in range(2, len(cams)):
        if cams[i] and cams[i] == cams[i - 1] == cams[i - 2]:
            deduct("craft", 4, f"scenes {i - 1}-{i + 1} repeat identical camera move '{cams[i]}' 3x in a row (alternate lens language)")
            break
    for idx_s, sc in enumerate(scenes):
        st_s = str(sc.get("type", "title")).lower()
        if st_s in ("bars", "bar_chart") and len(sc.get("bars", [])) > 5:
            deduct("craft", 3, f"scene {idx_s + 1} bars has >5 rows (max 5 to avoid cramped mobile layout)")
        if st_s in ("dossier", "receipt") and len(sc.get("items", [])) > 5:
            deduct("craft", 3, f"scene {idx_s + 1} dossier has >5 items (max 5 to stay crisp)")
        if st_s == "statement_shock" and len(sc.get("rows") or sc.get("items") or []) > 5:
            deduct("craft", 3, f"scene {idx_s + 1} statement_shock has >5 rows (max 5 for legibility)")
        if st_s in ("flow", "diagram") and len(sc.get("nodes", [])) > 4:
            deduct("craft", 3, f"scene {idx_s + 1} flow has >4 nodes (max 4 to stay inside safe zone)")
        if st_s in ("waterfall", "bridge") and len(sc.get("steps", [])) > 6:
            deduct("craft", 3, f"scene {idx_s + 1} waterfall has >6 steps (max 6 for mobile legibility)")
        if st_s in ("stat", "big_stat") and sc.get("twist") and not sc.get("reveal_word"):
            deduct("craft", 3, f"scene {idx_s + 1} is a twist stat without reveal_word (risks spoiling number before spoken)")
        if st_s in ("split_evidence", "object_proof"):
            met_s = str(sc.get("metric") or "").strip().lower()
            rows_se = sc.get("items") or sc.get("rows") or []
            if met_s and rows_se and str(rows_se[0].get("value") or "").strip().lower() == met_s:
                deduct("craft", 3, f"scene {idx_s + 1} split_evidence metric '{sc.get('metric')}' duplicates items[0].value (show distinct proof line)")
        if plan_dir is not None:
            for ak in ("art_image", "bg_image", "cutout_image", "before_image", "after_image", "left_image", "right_image"):
                raw_p = sc.get(ak)
                if raw_p and not str(raw_p).startswith(("http://", "https://", "data:")):
                    cand = Path(str(raw_p))
                    if not cand.exists() and not (plan_dir / cand).exists():
                        deduct("craft", 4, f"scene {idx_s + 1} {ak} file not found: '{raw_p}' (checked cwd and {plan_dir.name}/)")
            for list_k in ("polaroids", "nodes", "stops"):
                for item in (sc.get(list_k) or []):
                    if isinstance(item, dict) and item.get("image"):
                        raw_p = str(item["image"])
                        if not raw_p.startswith(("http://", "https://", "data:")):
                            cand = Path(raw_p)
                            if not cand.exists() and not (plan_dir / cand).exists():
                                deduct("craft", 3, f"scene {idx_s + 1} {list_k}[].image not found: '{raw_p}'")

    ck_raw = str(plan.get("cover_kicker") or "").strip().upper()
    st_raw = str(plan.get("series_tag") or plan.get("series") or "").strip().upper()
    s0_badge_raw = str((scenes[0].get("badge") if scenes else "") or "").strip().upper()
    if ck_raw and ((st_raw and ck_raw == st_raw) or (s0_badge_raw and ck_raw == s0_badge_raw)):
        deduct("craft", 2, "cover_kicker repeats series_tag/scene-1 badge verbatim (use a distinct cover eyebrow or omit cover_kicker)")

    if len(scenes) >= 4:
        has_contrast = any(s.get("twist") or (s.get("theme") and s.get("theme") != plan.get("theme", "paper")) for s in scenes)
        if not has_contrast:
            deduct("craft", 6, "no 80/20 polarity flip or twist scene (add 1 noir/twist climax beat)")
        # 2026 IG Reels Anti-"Mostly Text" guard: ensure >=50% scenes have visual art or rich graphic archetype
        visual_scenes = sum(
            1 for s in scenes
            if (s.get("art_image") or s.get("animated_prop") or s.get("bg_image") or s.get("before_image") or s.get("left_image")
                or str(s.get("type", "title")).lower() in _VISUAL_FOCAL_TYPES)
        )
        if visual_scenes / len(scenes) < 0.50:
            deduct("craft", 6, "too many plain text-only scenes (2026 IG demotes 'mostly text' Reels; add cutouts, charts, waterfalls, or desk_collage)")
        full_nar = " ".join(strip_pause_tags(str(s.get("narration", ""))) for s in scenes)
        wc = max(1, len(full_nar.split()))
        spec_hits = len(SPECIFIC_RE.findall(full_nar))
        if spec_hits / (wc / 50.0) < 1.5:
            deduct("shareability", 6, "low specificity density (add concrete numbers, names, dates, or dollar figures)")
        if not any(s.get("art_image") or s.get("animated_prop") or s.get("bg_image") or s.get("before_image") or s.get("left_image") or s.get("polaroids") for s in scenes):
            deduct("craft", 7, "no bespoke art_image/animated_prop/bg_image plates (generate 2-4 physical storytelling plates)")

    # 4. Exact math verification
    math_errs = verify_computed_values(plan.get("computed_values") or {})
    for me in math_errs:
        deduct("math", 15, me)

    # 5. Voice clarity & 5-Check AI-Humanizer (Slop Ban + Invisible Watermarks + Em-Dash + FK Grade + Burstiness)
    all_nar = " ".join(strip_pause_tags(str(sc.get("narration", ""))) for sc in scenes)
    all_text = all_nar + " " + " ".join(str(sc.get("headline") or sc.get("title") or "") for sc in scenes) + " " + ig_cap
    slop_hits = sorted({m.group(0).lower() for m in AI_SLOP_RE.finditer(all_text)})
    if slop_hits:
        deduct("voice_clarity", min(14, 6 + 3 * len(slop_hits)),
               f"AI-slop cliché detected ({', '.join(slop_hits[:4])}) — rewrite in sharp concrete spoken English")
    if INVISIBLE_WATERMARK_RE.search(all_text):
        deduct("voice_clarity", 4, "invisible zero-width unicode watermark characters detected (strip \\u200b/\\u200c/\\u200d/\\ufeff/\\u2060)")
    em_dash_count = all_nar.count("—") + all_nar.count("--")
    if em_dash_count >= 4:
        deduct("voice_clarity", 3, f"{em_dash_count} em-dashes in narration (reads like LLM prose; use short punchy sentences or [pause:0.3])")
    fk_grade = compute_fk_grade(all_nar) if all_nar.strip() else 6.5
    if len(all_nar.split()) >= 20 and fk_grade > 10.5:
        deduct("voice_clarity", 5, f"spoken Flesch-Kincaid grade is {fk_grade} (simplify to crisp Grade 5.5-9.0 documentary prose)")

    if scenes:
        if BAIT_CTA_RE.search(all_nar) or BAIT_CTA_RE.search(ig_cap):
            deduct("shareability", 6, "engagement-bait CTA detected (remove hype/follow-begging; rely on intrinsic curiosity)")
        sents = [s.strip() for sc in scenes for s in re.split(r"[.!?]+", strip_pause_tags(str(sc.get("narration", "")))) if s.strip()]
        if sents:
            sent_lens = [len(s.split()) for s in sents]
            avg_sw = sum(sent_lens) / len(sent_lens)
            if avg_sw > 19.0:
                deduct("pacing", 5, f"average sentence length is {avg_sw:.1f} words (tighten to 9-15 for punchy spoken cadence)")
            if len(sent_lens) >= 5 and float(np.std(sent_lens)) < 1.8:
                deduct("voice_clarity", 3, "flat uniform sentence rhythm (alternate 12-16 word setups with crisp 3-6 word hammer lines)")
        if plan.get("loop", True) and str(plan.get("ending", "seamless_loop")).lower() != "stamp_card" and len(scenes) >= 2:
            last_n = strip_pause_tags(str(scenes[-1].get("narration", ""))).lower()
            h0_tokens = {re.sub(r"[^a-z0-9]", "", w.lower()) for w in strip_pause_tags(str(scenes[0].get("narration", ""))).split() if len(w) >= 4}
            last_tokens = {re.sub(r"[^a-z0-9]", "", w.lower()) for w in last_n.split() if len(w) >= 4}
            has_bridge = last_n.endswith("...") or bool(re.search(r"\b(?:why|how|that|this|because|which is why|reason)\W*$", last_n))
            if not has_bridge and not (h0_tokens & last_tokens):
                deduct("loop", 5, "loop=true but closing narration neither bridges into Scene 1 nor echoes a hook keyword")

    # 6. Timing, WPM & 3.8s-4.5s focal-picture turn discipline (currency-expanded spoken-word accuracy!)
    def _spoken_word_count(sc_item: dict) -> int:
        raw_n = strip_pause_tags(str(sc_item.get("narration", "")))
        norm_n = normalize_for_tts(raw_n)
        # Years (2026) and decimal percents (25.9%) speak as ~3 words
        norm_n = re.sub(r"\b(?:19|20)\d{2}\b", "twenty twenty six", norm_n)
        norm_n = re.sub(r"\d+\.\d+%", "twenty five point nine percent", norm_n)
        norm_n = re.sub(r"\$?\d+\.\d+", "fifteen point one three", norm_n)
        return len(norm_n.split())

    def _explicit_pauses_s(sc_item: dict) -> float:
        raw_t = str(sc_item.get("narration", ""))
        tag_s = sum(float(m.group(1)) for m in re.finditer(r"\[pause:([\d.]+)\]", raw_t))
        return tag_s + float(sc_item.get("pause_after_s", 0.22))

    total_words = sum(len(strip_pause_tags(str(sc.get("narration", ""))).split()) for sc in scenes)
    total_spoken_w = sum(_spoken_word_count(sc) for sc in scenes)
    total_est_pauses = sum(_explicit_pauses_s(sc) for sc in scenes)
    est_dur_s = round(total_spoken_w / 2.32 + total_est_pauses, 1) if total_spoken_w else 0.0
    est_wpm = None
    if not scenes_meta:
        for idx_w, sc in enumerate(scenes):
            nw = _spoken_word_count(sc)
            spd_w = float(sc.get("speed", 1.04 if idx_w == 0 else (0.96 if sc.get("twist") else 1.02)))
            est_sc_s = nw / (2.32 * max(0.8, spd_w)) + _explicit_pauses_s(sc)
            if idx_w == 0 and est_sc_s > 3.55:
                deduct("hook", 5, f"scene 1 spoken hook ~{est_sc_s:.1f}s ({nw} spoken words; tighten for <=3.4s)")
            if idx_w > 0 and est_sc_s > 7.2:
                deduct("pacing", 4, f"scene {idx_w + 1} spoken narration ~{est_sc_s:.1f}s ({nw} spoken words; aim <=6.8s)")
    else:
        if scenes_meta[0]["dur"] > 3.5:
            deduct("hook", 7, f"scene 1 hook is {scenes_meta[0]['dur']:.1f}s (aim <=3.5s)")
        total_s = scenes_meta[-1]["end"]
        est_dur_s = round(total_s, 1)
        if total_s > 0.5 and total_spoken_w > 0:
            est_wpm = round((total_spoken_w / total_s) * 60.0, 1)
            if est_wpm < 120.0 or est_wpm > 235.0:
                deduct("pacing", 4, f"spoken pace is {est_wpm:.0f} WPM (documentary sweet spot is 145-195 WPM)")
        if total_s > 58.0:
            deduct("pacing", 8, f"total duration {total_s:.1f}s nears YouTube 60s Short cap")
        for s in scenes_meta:
            if s["dur"] > 7.2:
                deduct("pacing", 5, f"scene {s['index'] + 1} holds {s['dur']:.1f}s without a cut (aim <=6.8s)")
            if s["dur"] > 3.8 and s["index"] < len(scenes):
                sc_i = scenes[s["index"]]
                st_i = str(sc_i.get("type", "title")).lower()
                has_turn = bool(
                    sc_i.get("stamp") or sc_i.get("xray") or sc_i.get("callout_pin") or sc_i.get("camera")
                    or sc_i.get("reveal_word") or sc_i.get("beats") or sc_i.get("hanging_tag")
                    or st_i in _DYNAMIC_TYPES
                )
                if not has_turn:
                    deduct("pacing", 4 if s["dur"] > 4.5 else 2,
                           f"scene {s['index'] + 1} holds {s['dur']:.1f}s without a mid-scene beat/motion turn (add beats[]/stamp/xray/callout_pin)")
        if len(scenes_meta) >= 4:
            durs = np.array([s["dur"] for s in scenes_meta], dtype=np.float32)
            cv = float(durs.std() / durs.mean()) if durs.mean() > 0 else 0.0
            if cv < 0.20:
                deduct("pacing", 6, f"monotonous shot lengths (CV={cv:.2f}; vary pacing so CV >= 0.20)")

    # 7. Search SEO + Explicit DM-Send Persona Reflex (2026 IG Google Search + TikTok Search + Sends/Reach)
    if len(scenes) >= 4:
        sp = str(meta.get("send_persona") or "").strip()
        if len(sp) < 14:
            deduct("search_seo_and_dm_reflex", 4, "missing concrete social_metadata.send_persona (name exact DM recipient + 1-line forward message)")
        skw = str(meta.get("search_keyword") or "").strip().lower()
        if skw:
            s0_txt = (
                strip_pause_tags(str(scenes[0].get("narration") or "")) + " "
                + str(scenes[0].get("headline") or scenes[0].get("title") or "")
            ).lower()
            cap_txt = (ig_cap + " " + str(meta.get("tiktok_caption") or "")).lower()
            if skw not in s0_txt:
                deduct("search_seo_and_dm_reflex", 4, f"search_keyword '{skw}' missing from Scene 1 narration/headline (speak primary query in first 3s)")
            if skw not in cap_txt:
                deduct("search_seo_and_dm_reflex", 3, f"search_keyword '{skw}' missing from IG/TikTok caption (required for 2026 Search indexing)")

    # 8. 2026 Anti-Template Originality Check + Jaccard Structural Fingerprint vs last 10 OTHER episodes
    cur_title = str(plan.get("title") or "").strip().lower()
    raw_hist = _load_recent_history(history_path or default_history_path(), n=12)
    hist = [
        h for h in raw_hist
        if not (cur_title and str(h.get("title") or "").strip().lower() == cur_title)
    ][-10:]
    fp_now = compute_episode_fingerprint(plan)
    max_jaccard = 0.0
    for h in hist[-5:]:
        h_fp = set(h.get("fingerprint") or [])
        if not h_fp and h.get("types"):
            h_fp = {f"preset:{h.get('preset', 'exhibit_b')}", f"theme:{h.get('theme', 'paper')}",
                    f"mood:{h.get('mood', 'warm')}", *(f"s{i}:{t}" for i, t in enumerate(h.get("types") or []))}
        if h_fp and fp_now:
            j = len(fp_now & h_fp) / max(1, len(fp_now | h_fp))
            max_jaccard = max(max_jaccard, round(j, 3))
    if len(hist) >= 2 and types:
        t_now = str(plan.get("theme", "paper"))
        preset_now = str(plan.get("preset", "exhibit_b"))
        mood_now = str(plan.get("music_mood", "warm"))
        recent2 = hist[-2:]
        if all(h.get("theme") == t_now and h.get("types") == types for h in recent2):
            deduct("craft", 5, "scene sequence & theme identical to last 2 episodes (vary opening polarity/archetype order)")
        elif len(hist) >= 3 and all(
            h.get("theme") == t_now and h.get("preset", "exhibit_b") == preset_now
            and (h.get("types") or [None])[0] == types[0]
            for h in hist[-3:]
        ):
            deduct("craft", 4, "last 3 episodes used identical opening archetype + polarity + preset (rotate match_cut/receipt_tear/document_zoom/noir opener)")
        elif len(hist) >= 5 and sum(
            1 for h in hist[-10:]
            if h.get("preset", "exhibit_b") == preset_now and h.get("mood", "warm") == mood_now
        ) >= 6:
            deduct("craft", 3, "6+ of last 10 episodes used identical preset + music_mood (rotate presets/arrangements to avoid YT Inauthentic Content flags)")
        elif max_jaccard > 0.65:
            deduct("craft", 4, f"episode structural fingerprint Jaccard={max_jaccard:.2f} > 0.65 vs recent episodes (vary archetype order/preset)")

    # 9. On-Screen Number Grounding Check (DEFAULT-ON in v13.0; opt-out only via strict_number_grounding: false)
    ungrounded_nums = check_number_grounding(plan) if plan.get("strict_number_grounding", True) is not False else []
    if ungrounded_nums:
        deduct("math", 5, f"ungrounded on-screen figures not found in narration/computed_values/sources: {', '.join(ungrounded_nums[:4])}")

    s0_nar_clean = strip_pause_tags(str((scenes[0].get("narration") if scenes else "") or "")).strip()
    weak_opener_hit = bool(s0_nar_clean and BANNED_OPENER_RE.search(s0_nar_clean))
    long_hold_scenes: list[int] = []
    if scenes_meta:
        for sm in scenes_meta:
            idx_m = int(sm.get("index", 0))
            dur_m = float(sm.get("dur", 0.0))
            sc_m = scenes[idx_m] if idx_m < len(scenes) else {}
            has_beat = bool(
                sc_m.get("beats") or sc_m.get("stamp_word") or sc_m.get("reveal_word")
                or sc_m.get("redact_word") or sc_m.get("xray_word")
            )
            if dur_m > 8.5 and not has_beat:
                long_hold_scenes.append(idx_m + 1)

    return {
        "viral_score": max(0, min(100, score)),
        "breakdown": dims,
        "fk_grade_level": fk_grade,
        "slop_hits": slop_hits,
        "estimated_duration_s": est_dur_s,
        "estimated_wpm": est_wpm,
        "max_jaccard_similarity": max_jaccard,
        "ungrounded_numbers": ungrounded_nums,
        "weak_opener_hit": weak_opener_hit,
        "long_hold_scenes": long_hold_scenes,
        "clean_tags": clean_tags,
        "warnings": warns,
        "math_errors": math_errs,
        "ig_fold_preview": fold,
    }


def compute_episode_fingerprint(plan: dict) -> set[str]:
    """Build structural feature set for Jaccard anti-template originality verification."""
    feats: set[str] = {
        f"preset:{plan.get('preset', 'exhibit_b')}",
        f"theme:{plan.get('theme', 'paper')}",
        f"mood:{plan.get('music_mood', 'warm')}",
        f"ending:{plan.get('ending', 'seamless_loop')}",
    }
    for i, sc in enumerate(plan.get("scenes") or []):
        st = str(sc.get("type", "title")).lower()
        feats.add(f"s{i}:{st}")
        feats.add(f"type:{st}")
        if sc.get("transition"):
            feats.add(f"tr:{sc['transition']}")
        if sc.get("twist"):
            feats.add(f"twist:{i}")
    return feats


def _canonical_num(raw: str) -> str:
    s = re.sub(r"[^0-9.]", "", str(raw or "")).rstrip(".")
    if not s:
        return ""
    try:
        return f"{float(s):g}"
    except ValueError:
        return s


def check_number_grounding(plan: dict) -> list[str]:
    """Verify prominent currency, percent, stat, waterfall, chart-highlight, multiplier, and year figures appear in narration/computed_values/sources."""
    scenes = plan.get("scenes") or []
    corpus_parts = [strip_pause_tags(str(sc.get("narration", ""))) for sc in scenes]
    for _k, spec in (plan.get("computed_values") or {}).items():
        if isinstance(spec, dict):
            corpus_parts.append(f"{spec.get('expr', '')} {spec.get('expected', '')}")
    for src in (plan.get("sources") or []):
        if isinstance(src, dict):
            # Explicitly exclude src.get("url") so URL IDs/years never falsely ground hallucinated numbers
            lbl = re.sub(r"https?://\S+", " ", str(src.get("label", "")))
            qt = re.sub(r"https?://\S+", " ", str(src.get("quote", "")))
            corpus_parts.append(f"{lbl} {qt}")
    corpus = " ".join(corpus_parts).replace(",", "")
    grounded: set[str] = set()
    for raw_n in re.findall(r"\d+(?:\.\d+)?", corpus):
        cn = _canonical_num(raw_n)
        if cn:
            grounded.add(cn)
            # If spoken cents (e.g. "38 cents"), also ground "$0.38"
            try:
                fv = float(raw_n)
                if 1.0 <= fv < 100.0 and "cent" in corpus.lower():
                    grounded.add(_canonical_num(f"{fv / 100.0:.2f}"))
            except ValueError:
                pass

    def _scan_text(txt: str, out: list[str], scan_mult_year: bool = False) -> None:
        clean_t = re.sub(r"https?://\S+", " ", str(txt or ""))
        pat = r"(?:\$\d[\d,.]*|\d[\d,.]*%|\b\d+(?:\.\d+)?[xX]\b|\b(?:19|20)\d{2}\b)" if scan_mult_year else r"(?:\$\d[\d,.]*|\d[\d,.]*%)"
        for tok in re.findall(pat, clean_t):
            cn = _canonical_num(tok)
            if cn and cn not in grounded:
                out.append(tok)

    ungrounded: list[str] = []
    for sc in scenes:
        stype = str(sc.get("type", "")).lower()
        for key in ("headline", "title", "metric", "metric_value", "callout", "delta_badge", "clause", "subtext", "verdict"):
            _scan_text(sc.get(key), ungrounded, scan_mult_year=(key in ("headline", "title", "metric", "metric_value", "callout")))
        # Structured stat.value (+ prefix/suffix)
        if stype in ("stat", "big_stat") and sc.get("value") is not None:
            raw_sv = f"{sc.get('prefix', '')}{sc.get('value')}{sc.get('suffix', '')}"
            cn_sv = _canonical_num(raw_sv)
            if cn_sv and cn_sv not in grounded:
                ungrounded.append(raw_sv)
        # Structured chart highlight point
        if stype == "chart" and isinstance(sc.get("points"), list) and sc["points"]:
            hi_i = sc.get("highlight_index")
            hi_idx = int(hi_i) if hi_i is not None else (len(sc["points"]) - 1)
            if 0 <= hi_idx < len(sc["points"]) and isinstance(sc["points"][hi_idx], dict):
                yv = sc["points"][hi_idx].get("y")
                if yv is not None and (sc.get("y_prefix") or sc.get("y_suffix")):
                    raw_cy = f"{sc.get('y_prefix', '')}{yv}{sc.get('y_suffix', '')}"
                    cn_cy = _canonical_num(raw_cy)
                    if cn_cy and cn_cy not in grounded:
                        ungrounded.append(raw_cy)
        # Structured waterfall steps
        if stype in ("waterfall", "bridge") and isinstance(sc.get("steps"), list):
            w_pre = sc.get("prefix", "$")
            w_suf = sc.get("suffix", "")
            for st_item in sc["steps"]:
                if isinstance(st_item, dict) and st_item.get("value") is not None:
                    raw_wv = f"{w_pre}{st_item.get('value')}{w_suf}"
                    if re.search(r"[$%]", raw_wv) or st_item.get("highlight") or str(st_item.get("kind", "")).lower() in ("total", "result"):
                        cn_wv = _canonical_num(raw_wv)
                        if cn_wv and cn_wv not in grounded:
                            ungrounded.append(raw_wv)
        tot = sc.get("total")
        if isinstance(tot, dict):
            _scan_text(tot.get("value"), ungrounded)
        for list_k in ("items", "rows", "bars", "points", "steps", "tiers", "stops", "nodes"):
            for it in (sc.get(list_k) or []):
                if isinstance(it, dict):
                    for sub_k in ("value", "display", "sub", "desc", "label", "title"):
                        _scan_text(it.get(sub_k), ungrounded)
    return sorted(set(ungrounded))


def measure_motion_energy(out_mp4: Path, skip_tail_s: float = 0.0) -> dict:
    """Decode rendered MP4 at 108x192@30fps grayscale and measure Klik Anim p10 floor-relative motion energy & frozen holds."""
    w, h = 108, 192
    # Crop out top masthead/HUD (y<236 -> 24px) & bottom caption strip/motes (y>1232 -> 123px) so static slides can't cheat
    y0_crop, y1_crop = 24, 124
    x0_crop, x1_crop = 6, 92
    try:
        proc = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", str(out_mp4), "-vf", f"fps=30,scale={w}:{h},format=gray",
             "-f", "rawvideo", "-"],
            capture_output=True, check=True,
        )
        n_frames = len(proc.stdout) // (w * h)
        if n_frames < 4:
            return {"frames": n_frames, "failed": True, "error": "too_few_frames",
                    "still_pct": 100.0, "max_frozen_hold_s": 99.0, "median_diff": 0.0,
                    "mean_diff": 0.0, "full_mean_diff": 0.0, "p10_floor": 0.0,
                    "peak_to_floor_ratio": 0.0, "rest_ratio_pct": 100.0, "hard_cuts": 0, "per_second_energy": []}
        arr = np.frombuffer(proc.stdout[: n_frames * w * h], dtype=np.uint8).reshape(n_frames, h, w).astype(np.float32)
        stage_arr = arr[:, y0_crop:y1_crop, x0_crop:x1_crop]
        diffs = np.abs(np.diff(stage_arr, axis=0)).mean(axis=(1, 2))
        full_diffs = np.abs(np.diff(arr, axis=0)).mean(axis=(1, 2))
        trim_end = max(1, len(diffs) - int(round(skip_tail_s * 30)))
        active_diffs = diffs[:trim_end]
        # Klik Anim A18 p10 floor-relative motion profile (distinguishes genuine choreography from ambient ink-boil jitter)
        p10_floor = float(np.percentile(active_diffs, 10))
        p95_peak = float(np.percentile(active_diffs, 95))
        peak_to_floor = round(p95_peak / max(p10_floor, 0.05), 2)
        rest_thr = max(0.16, p10_floor * 1.45)
        rest_ratio_pct = round(float((active_diffs <= rest_thr).mean() * 100.0), 1)

        still_mask = active_diffs < 0.12
        max_run, cur_run = 0, 0
        for is_still in still_mask:
            if is_still:
                cur_run += 1
                if cur_run > max_run:
                    max_run = cur_run
            else:
                cur_run = 0
        per_sec = [round(float(diffs[i * 30 : (i + 1) * 30].mean()), 2) for i in range(max(1, len(diffs) // 30))]
        return {
            "frames": int(n_frames),
            "failed": False,
            "still_pct": round(float(still_mask.mean() * 100.0), 1),
            "max_frozen_hold_s": round(max_run / 30.0, 2),
            "median_diff": round(float(np.median(active_diffs)), 2),
            "mean_diff": round(float(active_diffs.mean()), 2),
            "full_mean_diff": round(float(full_diffs[:trim_end].mean()), 2),
            "p10_floor": round(p10_floor, 3),
            "p95_peak": round(p95_peak, 2),
            "peak_to_floor_ratio": peak_to_floor,
            "rest_ratio_pct": rest_ratio_pct,
            "hard_cuts": int((diffs > 14.0).sum()),
            "per_second_energy": per_sec,
        }
    except Exception as exc:
        # Fail-closed on FFmpeg decode error: never falsely report 0 frozen holds!
        return {"error": str(exc), "failed": True, "still_pct": 100.0, "max_frozen_hold_s": 99.0, "median_diff": 0.0,
                "mean_diff": 0.0, "full_mean_diff": 0.0, "p10_floor": 0.0, "p95_peak": 0.0,
                "peak_to_floor_ratio": 0.0, "rest_ratio_pct": 100.0, "hard_cuts": 0, "per_second_energy": []}


def _measure_social_ssim(out_mp4: Path, dur_s: float | None = None) -> float | None:
    """Simulate hostile 3.2 Mbps social re-encode across 3 segments (Opener, Mid/Twist, Closer) and return min SSIM."""
    try:
        if dur_s is None:
            info = json.loads(run_cmd(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", str(out_mp4)]))
            dur_s = float((info.get("format") or {}).get("duration", 5.0))
        if dur_s <= 8.5:
            segments = [(0.0, min(5.0, max(1.0, dur_s)))]
        else:
            seg_len = 3.0
            mid_t = max(0.0, dur_s * 0.50 - seg_len * 0.5)
            end_t = max(0.0, dur_s - seg_len)
            segments = [(0.0, seg_len), (mid_t, seg_len), (end_t, seg_len)]

        scores: list[float] = []
        with tempfile.TemporaryDirectory() as td:
            for si, (st_t, slen) in enumerate(segments):
                orig_seg = Path(td) / f"orig_{si}.mp4"
                reenc = Path(td) / f"reenc_{si}.mp4"
                subprocess.run(
                    ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                     "-ss", f"{st_t:.3f}", "-t", f"{slen:.3f}", "-i", str(out_mp4),
                     "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-an", str(orig_seg)],
                    check=True, capture_output=True,
                )
                subprocess.run(
                    ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                     "-i", str(orig_seg),
                     "-c:v", "libx264", "-preset", "veryfast", "-b:v", "3200k", "-maxrate", "3500k", "-bufsize", "6400k",
                     "-an", str(reenc)],
                    check=True, capture_output=True,
                )
                proc = subprocess.run(
                    ["ffmpeg", "-hide_banner", "-i", str(orig_seg), "-i", str(reenc),
                     "-lavfi", "ssim", "-f", "null", "-"],
                    capture_output=True, text=True,
                )
                m = re.search(r"All:([0-9.]+)", proc.stderr)
                if m:
                    scores.append(float(m.group(1)))
        return round(min(scores), 4) if scores else None
    except Exception:
        return None


def _measure_mp4_loudness(out_mp4: Path) -> dict | None:
    """Measure integrated LUFS, LRA, and True Peak (dBTP) directly on the encoded AAC final_video.mp4."""
    try:
        proc = subprocess.run(
            ["ffmpeg", "-hide_banner", "-i", str(out_mp4), "-vn",
             "-af", "ebur128=peak=true", "-f", "null", "-"],
            capture_output=True, text=True, check=False,
        )
        txt = proc.stderr or ""
        m_i = re.findall(r"I:\s*(-?[\d.]+)\s*LUFS", txt)
        m_lra = re.findall(r"LRA:\s*(-?[\d.]+)\s*LU", txt)
        m_tp = re.findall(r"Peak:\s*(-?[\d.]+)\s*dBFS", txt)
        if not m_i:
            return None
        return {
            "lufs": float(m_i[-1]),
            "lra": float(m_lra[-1]) if m_lra else 4.0,
            "true_peak_dbtp": float(m_tp[-1]) if m_tp else -1.0,
        }
    except Exception:
        return None


def verify_hook_variant_distinctness(
    main_mp4: Path, variant_mp4: Path, main_plan: dict, variant_scene0: dict
) -> dict:
    """Verify a Trial Reel hook variant differs BOTH visually (Frame-0 pixel diff >= 8.0) AND verbally (nar_jaccard < 0.85)."""
    main_nar = strip_pause_tags(str(((main_plan.get("scenes") or [{}])[0]).get("narration", ""))).lower()
    var_nar = strip_pause_tags(str((variant_scene0 or {}).get("narration", ""))).lower()
    w1 = set(re.findall(r"[a-z0-9]+", main_nar))
    w2 = set(re.findall(r"[a-z0-9]+", var_nar))
    jac = (len(w1 & w2) / len(w1 | w2)) if (w1 or w2) else 1.0
    nar_distinct = jac < 0.85

    px_diff = 0.0
    try:
        def _grab_f0(mp4: Path) -> np.ndarray:
            proc = subprocess.run(
                ["ffmpeg", "-v", "error", "-i", str(mp4), "-vframes", "1",
                 "-vf", "scale=180:320,format=rgb24", "-f", "rawvideo", "-"],
                capture_output=True, check=True,
            )
            return np.frombuffer(proc.stdout[: 180 * 320 * 3], dtype=np.uint8).astype(np.float32)

        a0 = _grab_f0(main_mp4)
        b0 = _grab_f0(variant_mp4)
        if a0.size and a0.size == b0.size:
            px_diff = round(float(np.abs(a0 - b0).mean()), 2)
    except Exception:
        px_diff = 0.0

    visual_distinct = px_diff >= 8.0
    # Require BOTH visual AND verbal distinctness to protect 2026 IG Originality Score
    distinct = bool(visual_distinct and nar_distinct)
    reason = "ok" if distinct else f"Trial Reel variant must differ both visually and verbally (frame0_pixel_diff={px_diff}, nar_jaccard={jac:.2f})"
    return {
        "distinct": distinct,
        "frame0_pixel_diff": px_diff,
        "narration_jaccard": round(jac, 3),
        "narration_distinct": nar_distinct,
        "reason": reason,
    }


def verify_render(
    out_mp4: Path, audio: dict, cut_stds: list[float], qa_stds: list[float],
    plan_eval: dict, right_zone_stds: list[float] | None = None,
    bottom_zone_stds: list[float] | None = None,
    dom_audit: dict | None = None,
    skip_tail_freeze_s: float = 0.0,
    safe_zone: str = "ig",
    trial_originality_ok: bool = True,
) -> dict:
    """Run fail-closed broadcast & integrity QA gates (v15.0) including ±6f cut straddle, Klik Anim p10 motion energy, frame0 edge density, Trial Reel dual distinctness, encoded AAC loudness, 3-segment SSIM, zero broken images, hero scale, consistent neural voice, and packaging QA."""
    info = json.loads(run_cmd(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", str(out_mp4)]))
    vs = next(s for s in info["streams"] if s["codec_type"] == "video")
    as_ = next(s for s in info["streams"] if s["codec_type"] == "audio")

    v_dur, a_dur = float(vs["duration"]), float(as_["duration"])
    drift = abs(v_dur - a_dur)
    # Measure encoded AAC final_video.mp4 loudness/true-peak directly (fallback to pre-AAC audio dict if unavailable)
    loud_aac = _measure_mp4_loudness(out_mp4)
    loud = loud_aac or (audio.get("loudness") or {})
    lufs = float(loud.get("lufs", -14.0))
    lra = float(loud.get("lra", 4.0))
    tp = float(loud.get("true_peak_dbtp", -1.0))
    asr = audio.get("asr") or {}
    wer = asr.get("wer")
    suspect = asr.get("suspect_words") or []
    integ = audio.get("integrity") or {}
    edge_db = integ.get("loop_edge_max_dbfs")
    twist_db = integ.get("twist_silence_dbfs")
    ssim_3m = _measure_social_ssim(out_mp4, dur_s=v_dur)
    energy = measure_motion_energy(out_mp4, skip_tail_s=skip_tail_freeze_s)
    da = dom_audit if isinstance(dom_audit, dict) else {}
    has_dom = bool(da) and not bool(da.get("dom_audit_skipped", False))
    pkg_audit = da.get("packaging_audit") if isinstance(da.get("packaging_audit"), dict) else None

    unmatched_cues = [
        cue for ev in (audio.get("events") or []) for cue in (ev.get("unmatched_cues") or [])
    ]
    # Compute visual beat-interval cadence variability (seconds stdev between scene/beat cues)
    beat_times: list[float] = []
    for s_m, ev_m in zip(audio.get("scenes") or [], audio.get("events") or []):
        t_st = float(s_m.get("start", 0.0))
        beat_times.append(t_st)
        for b in (ev_m.get("beats") or []):
            beat_times.append(t_st + float(b.get("at_s", 0.0)))
    beat_times = sorted(set(round(t, 3) for t in beat_times))
    beat_intervals = [beat_times[i] - beat_times[i - 1] for i in range(1, len(beat_times)) if beat_times[i] - beat_times[i - 1] >= 0.15]
    beat_interval_stdev_s = round(float(np.std(beat_intervals)), 3) if len(beat_intervals) >= 2 else None

    max_stage_overflow = int(da.get("max_stage_overflow_px", 0))
    max_text_collisions = int(da.get("max_text_collisions", 0))
    max_broken_images = int(da.get("max_broken_images", 0))
    missing_beat_stamps = int(da.get("missing_beat_stamps", 0))
    tiktok_rail_spill_px = int(da.get("tiktok_rail_spill_px", 0))
    frame0_contrast = float(da.get("frame0_contrast_ratio", 0.0 if not has_dom else 10.0))
    min_scene_contrast = float(da.get("min_scene_contrast_ratio", frame0_contrast))
    min_stage_fill = float(da.get("min_stage_fill_ratio", 0.65))
    min_hero_height_px = int(da.get("min_hero_height_px", 0 if not has_dom else 320))
    dom_audit_skipped = not has_dom
    frame0_edge_density = da.get("frame0_edge_density")
    max_jaccard = float(plan_eval.get("max_jaccard_similarity", 0.0))
    ungrounded_nums = plan_eval.get("ungrounded_numbers") or []
    weak_opener_hit = bool(plan_eval.get("weak_opener_hit", False))
    long_hold_scenes = plan_eval.get("long_hold_scenes") or []

    min_qa_std = min(qa_stds) if qa_stds else 0.0
    frame0_std = qa_stds[0] if qa_stds else 0.0
    min_cut_std = min(cut_stds) if cut_stds else min_qa_std
    max_right_std = max(right_zone_stds) if right_zone_stds else 0.0
    max_bottom_std = max(bottom_zone_stds) if bottom_zone_stds else 0.0
    fps_ok = str(vs.get("r_frame_rate", "")) in ("30/1", "30000/1000")

    engine_name = str(audio.get("engine") or "unknown").lower()
    voice_consistent = bool(audio.get("voice_consistent", True))
    consistent_voice_ok = voice_consistent and ("espeak" not in engine_name)

    loop_ok = (edge_db is None) or (float(edge_db) <= -26.0)
    twist_ok = (twist_db is None) or (float(twist_db) <= -32.0)
    tiktok_ok = (safe_zone not in ("tiktok", "universal")) or (tiktok_rail_spill_px == 0)
    # Fail-closed DOM audit: never pass if DOM audit is missing or skipped
    dom_ok = has_dom and int(da.get("max_hud_spill_px", 0)) == 0 and tiktok_ok and bool(da.get("fonts_loaded", False))
    edge_density_ok = (frame0_edge_density is None) or (0.008 <= float(frame0_edge_density) <= 0.35)
    frame0_ok = (frame0_std >= 16.0) and edge_density_ok
    beats_ok = len(unmatched_cues) == 0 and missing_beat_stamps == 0
    overflow_contrast_ok = has_dom and (max_stage_overflow == 0) and (frame0_contrast >= 4.5) and (min_scene_contrast >= 4.5)
    # Fail-closed motion energy: reject FFmpeg decode errors AND frozen holds / static slides
    energy_ok = (
        not bool(energy.get("failed"))
        and not energy.get("error")
        and float(energy.get("max_frozen_hold_s", 99.0)) <= 1.8
        and float(energy.get("still_pct", 100.0)) <= 55.0
    )
    collisions_ok = has_dom and (max_text_collisions == 0)
    jaccard_ok = max_jaccard <= 0.72
    grounding_ok = len(ungrounded_nums) == 0
    broken_img_ok = has_dom and (max_broken_images == 0)
    hero_scale_ok = has_dom and (min_hero_height_px >= 140)
    # Fail-closed packaging QA: missing packaging_audit fails when DOM audit is expected
    packaging_qa_ok = bool(pkg_audit is not None and pkg_audit.get("passed") is True)
    # Fail-closed 3.2Mbps SSIM: missing SSIM measurement cannot silently pass
    ssim_ok = (ssim_3m is not None) and (ssim_3m >= 0.95)
    n_scenes_aud = len(audio.get("scenes") or [])
    cuts_pm6f_ok = (min_cut_std >= 12.0) and (len(cut_stds) >= 2 if n_scenes_aud >= 2 else True)
    opener_pacing_ok = (not weak_opener_hit) and (len(long_hold_scenes) == 0)
    trial_orig_ok = bool(trial_originality_ok)

    gates = {
        "video_spec_1080x1920_30fps_bt709": (
            int(vs["width"]) == W and int(vs["height"]) == H and fps_ok
            and vs.get("pix_fmt") == "yuv420p"
            and vs.get("color_primaries") == "bt709"
        ),
        "av_sync_le_0_30s": drift <= 0.30,
        "loudness_target_14lufs": (-16.2 <= lufs <= -11.8) and (tp <= -0.3) and (lra <= 10.5),
        "zero_blank_frames": min_qa_std >= 12.0,
        "cuts_zero_blank": min_cut_std >= 12.0,
        "cuts_straddle_pm6f_verified": cuts_pm6f_ok,
        "social_3mbps_ssim_ge_0_95": ssim_ok,
        "right_ui_deadzone_clear": (not right_zone_stds) or (max_right_std <= 18.0),
        "bottom_ui_deadzone_clear": (not bottom_zone_stds) or (max_bottom_std <= 18.0),
        "exact_math_verified": len(plan_eval.get("math_errors") or []) == 0,
        "audio_loop_and_twist_silence": loop_ok and twist_ok,
        "dom_safe_zone_and_fonts_verified": dom_ok,
        "frame0_hook_visual_impact": frame0_ok,
        "beats_and_keywords_synced": beats_ok,
        "stage_overflow_and_contrast_verified": overflow_contrast_ok,
        "motion_energy_no_frozen_slides": energy_ok,
        "zero_dom_text_collisions": collisions_ok,
        "anti_template_jaccard_originality": jaccard_ok,
        "numbers_grounded_in_script_or_sources": grounding_ok,
        "zero_broken_images": broken_img_ok,
        "hero_scale_ok": hero_scale_ok,
        "consistent_neural_voice": consistent_voice_ok,
        "packaging_qa_ok": packaging_qa_ok,
        "strong_opener_and_pacing": opener_pacing_ok,
        "trial_hook_originality_distinct": trial_orig_ok,
    }

    errors = [k for k, ok in gates.items() if not ok]
    warns = list(plan_eval["warnings"])
    if dom_audit_skipped:
        warns.append("DOM safe-zone/contrast audit was missing or skipped (fail-closed in v15.0)")
    if not ssim_ok:
        warns.append(f"3.2Mbps social SSIM check failed or missing (ssim={ssim_3m})")
    if not edge_density_ok:
        warns.append(f"Frame-0 edge density {frame0_edge_density} outside [0.008, 0.35] (too blank or cluttered)")
    if not loop_ok:
        warns.append(f"audio loop-seam edge RMS {edge_db} dBFS > -26.0 dBFS (increase final pause_after_s or loop tail fade)")
    if not twist_ok:
        warns.append(f"pre-twist silence window RMS {twist_db} dBFS > -32.0 dBFS (ensure preceding scene has pause_after_s >= 0.30)")
    if safe_zone == "ig" and tiktok_rail_spill_px > 0:
        warns.append(f"TikTok right-rail overlap: {tiktok_rail_spill_px}px past x=780 (non-blocking in --safe-zone ig; pass --safe-zone universal for TikTok clearance)")
    if unmatched_cues:
        warns.append(f"unmatched word-sync cues: {', '.join(unmatched_cues[:4])}")
    if missing_beat_stamps > 0:
        warns.append(f"{missing_beat_stamps} active stamp/beat-stamp(s) missing from rendered DOM")
    if max_broken_images > 0:
        warns.append(f"{max_broken_images} broken <img> asset(s) failed to load in Chromium stage")
    if not hero_scale_ok:
        warns.append(f"undersized hero focal element ({min_hero_height_px}px < 140px; enlarge cutout/card for mobile presence)")
    if not consistent_voice_ok:
        warns.append(f"voice engine inconsistent or robotic fallback used (engine={audio.get('engine')}, voice_consistent={voice_consistent})")
    if not packaging_qa_ok:
        warns.append(f"packaging DOM QA failed or missing on cover/story/carousel: {(pkg_audit or {}).get('violations', ['missing packaging_audit'])[:3]}")
    if weak_opener_hit:
        warns.append("weak conjunction/filler Scene-1 opener detected (rewrite first word as a concrete noun/number/claim)")
    if long_hold_scenes:
        warns.append(f"scene(s) {long_hold_scenes} hold >8.5s without mid-scene beat cues")
    if not trial_orig_ok:
        warns.append("Trial Reel hook variant is visually or verbally too similar to control (risks 2026 IG Originality Score suppression)")

    studio_score = 100
    if wer is not None and wer > 0.14:
        warns.append(f"ASR pronunciation WER={wer:.1%} (consider pronounce{{}} overrides for: {', '.join(suspect)})")
        studio_score -= 8
    if not asr.get("aligned"):
        warns.append("word-level alignment unavailable (used estimated word timings)")
        studio_score -= 6
    if errors:
        studio_score -= 16 * len(errors)

    scene_timings = [
        {"index": int(s["index"]) + 1, "start": round(float(s["start"]), 3),
         "end": round(float(s["end"]), 3), "dur": round(float(s["dur"]), 3)}
        for s in (audio.get("scenes") or [])
    ]

    return {
        "version": STUDIO_VERSION,
        "passed": len(errors) == 0,
        "studio_score": max(0, min(100, studio_score)),
        "viral_score": plan_eval["viral_score"],
        "viral_breakdown": plan_eval.get("breakdown", {}),
        "gates": gates,
        "errors": errors,
        "warnings": warns,
        "scene_timings": scene_timings,
        "energy_profile": energy,
        "metrics": {
            "duration_s": round(v_dur, 2),
            "size_mb": round(out_mp4.stat().st_size / 1e6, 2),
            "av_drift_s": round(drift, 3),
            "lufs": round(lufs, 2),
            "lra": round(lra, 2),
            "true_peak_dbtp": round(tp, 2),
            "loudness_source": "encoded_aac_mp4" if loud_aac else "master_wav",
            "loop_edge_max_dbfs": edge_db,
            "twist_silence_dbfs": twist_db,
            "social_3mbps_ssim": ssim_3m,
            "max_right_ui_std": round(max_right_std, 2),
            "max_bottom_ui_std": round(max_bottom_std, 2),
            "safe_zone": safe_zone,
            "dom_audit_skipped": dom_audit_skipped,
            "max_hud_spill_px": int(da.get("max_hud_spill_px", 0)),
            "tiktok_rail_spill_px": tiktok_rail_spill_px,
            "max_stage_overflow_px": max_stage_overflow,
            "max_text_collisions": max_text_collisions,
            "max_broken_images": max_broken_images,
            "missing_beat_stamps": missing_beat_stamps,
            "beat_interval_stdev_s": beat_interval_stdev_s,
            "max_frozen_hold_s": energy.get("max_frozen_hold_s"),
            "still_pct": energy.get("still_pct"),
            "p10_floor": energy.get("p10_floor"),
            "peak_to_floor_ratio": energy.get("peak_to_floor_ratio"),
            "rest_ratio_pct": energy.get("rest_ratio_pct"),
            "max_jaccard_similarity": max_jaccard,
            "frame0_contrast_ratio": frame0_contrast,
            "min_scene_contrast_ratio": min_scene_contrast,
            "min_stage_fill_ratio": min_stage_fill,
            "min_hero_height_px": min_hero_height_px,
            "hero_scale_ok": hero_scale_ok,
            "packaging_qa_ok": packaging_qa_ok,
            "fonts_loaded": bool(da.get("fonts_loaded", False)),
            "frame0_std": round(frame0_std, 2),
            "frame0_edge_density": frame0_edge_density,
            "unmatched_cues": unmatched_cues,
            "alignment_source": asr.get("source", "estimated"),
            "whisper_aligned": bool(asr.get("aligned")),
            "asr_wer": wer,
            "suspect_pronounce": suspect,
            "min_frame_std": round(min_qa_std, 2),
            "min_cut_std": round(min_cut_std, 2),
            "engine": audio["engine"],
            "voice": audio["voice"],
            "voice_consistent": voice_consistent,
        },
    }
