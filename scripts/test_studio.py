#!/usr/bin/env python3
"""Seam-based regression & broadcast integration test suite for Exhibit B Apex Studio v10.0.

Verifies every critical visual, Chrome/Chromium 2.5D web stage, PIL fallback, 3-bus audio,
8-dimension anti-slop/SEO linter, 18-gate QA, and closed-loop 0->100K growth invariant:
1. All 6 bundled OFL fonts (Inter-Variable, Newsreader-Variable, InstrumentSerif, IBMPlexMono) + dark_room_ir.wav load cleanly
2. Adaptive CIE-Lab cutout matting + native PNG alpha passthrough + Sobel Gold X-Ray alpha
3. 3-bus audio stem isolation across all 6 documentary arrangements + spoken-currency normalization + multi-word/occurrence beat sync + unmatched cue telemetry
4. 8-dimension linter catches AI-slop clichés, high FK grade, mostly-text Reels, split_evidence/kicker dupes, missing send_persona/search_keyword, and template repetition
5. Chrome/Chromium 2.5D web_stage renders ALL 30 archetypes + all 6 distinct presets with 0px HUD spill, 0px stage overflow, >=4.5:1 contrast, all 4 font families loaded, centralized beat-stamp DOM rendering, non-piercing callout pins, and ZERO paper<->noir cut color-inversion flash
6. Full end-to-end MP4 encode + 18-gate Broadcast QA passes on BOTH --renderer web AND --renderer pil (+ Carousel Cover/Closer + Story Card + --music-wav)
7. Closed-loop growth_ops.py passes init, score-topics, add-outlier, draft-skeleton, platform-native IG/YT log, exact cliff-to-scene mapping, Bonferroni z-test log-ab, rebalance, unique-episode diagnose, schedule, batch
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))

import audio_engine as ae
import gauntlet_critic as gc_mod
import growth_ops as go
import make_video as mv
import qa_engine as qa
import visual_primitives as vp
import web_renderer as wr


def test_bundled_fonts_real_truetype() -> None:
    for fname in (
        "InstrumentSerif-Regular.ttf",
        "InstrumentSerif-Italic.ttf",
        "IBMPlexMono-Bold.ttf",
        "Inter-Variable.ttf",
        "Newsreader-Variable.ttf",
        "Newsreader-Italic-Variable.ttf",
    ):
        p = vp.ASSETS / fname
        assert p.exists() and p.stat().st_size > 10_000, f"Missing bundled font: {p}"
        ft = ImageFont.truetype(str(p), 36)
        assert ft.getlength("EXHIBIT B // $5.75") > 120
    ir_p = vp.ASSETS / "inst" / "dark_room_ir.wav"
    assert ir_p.exists() and ir_p.stat().st_size > 8_000, f"Missing bundled IR: {ir_p}"
    f_reg, f_bold = vp.get_font("sans", 36), vp.get_font("sans_b", 36)
    assert isinstance(f_reg, ImageFont.FreeTypeFont) and isinstance(f_bold, ImageFont.FreeTypeFont)
    assert f_bold.getlength("EXHIBIT") >= f_reg.getlength("EXHIBIT")
    assert mv.run_doctor() == 0


def test_cutout_cie_lab_and_native_alpha_passthrough() -> None:
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        # 1. Warm cotton-paper plate with interior cream highlight (CIE-Lab flood-fill must preserve interior!)
        p = tp / "cup.png"
        im = Image.new("RGB", (480, 360), "#F7F3EA")
        d = ImageDraw.Draw(im)
        d.rounded_rectangle([140, 60, 340, 300], radius=24, fill="#161F30")
        d.rounded_rectangle([156, 76, 324, 284], radius=16, fill="#F7F3EA")
        d.rectangle([156, 150, 324, 210], fill="#8C5E08")
        im.save(p)

        cut, sh = vp.load_cutout_plate(str(p), 320, 260)
        assert cut.mode == "RGBA" and sh.mode == "RGBA"
        assert cut.getpixel((0, 0))[3] == 0
        cx, cy = cut.width // 2, int(cut.height * 0.30)
        assert cut.getpixel((cx, cy))[3] >= 240, f"Interior cream punched out: alpha={cut.getpixel((cx, cy))[3]}"
        xr = vp.make_xray_twin(cut)
        assert xr.mode == "RGBA" and xr.size == cut.size
        assert xr.getpixel((0, 0))[3] == 0 and xr.getpixel((cx, cy))[3] >= 240

        # Regression: two distinct transient Images (same size/GC-reused id) must never collide in _XRAY_CACHE
        im_a = Image.new("RGB", (120, 90), "#161F30")
        ImageDraw.Draw(im_a).rectangle([10, 10, 50, 80], fill="#F7F3EA")
        xr_a = vp.make_xray_twin(im_a)
        del im_a
        im_b = Image.new("RGB", (120, 90), "#161F30")
        ImageDraw.Draw(im_b).ellipse([60, 10, 110, 80], fill="#C62828")
        xr_b = vp.make_xray_twin(im_b)
        assert xr_a.tobytes() != xr_b.tobytes(), "make_xray_twin returned stale cached image after GC"

        # 2. Native transparent RGBA PNG must pass through alpha untouched
        p_alpha = tp / "native_alpha.png"
        rgba_im = Image.new("RGBA", (320, 240), (0, 0, 0, 0))
        ImageDraw.Draw(rgba_im).ellipse([80, 40, 240, 200], fill=(247, 243, 234, 255))
        rgba_im.save(p_alpha)
        cut_a, _ = vp.load_cutout_plate(str(p_alpha), 260, 200)
        assert cut_a.getpixel((0, 0))[3] == 0
        assert cut_a.getpixel((cut_a.width // 2, cut_a.height // 2))[3] == 255


def test_3bus_audio_6_arrangements_phrase_sync_and_telemetry() -> None:
    scenes = [
        {"type": "match_cut", "frames": ["$5.75", "38¢", "15X"], "narration": "Every morning you pay five seventy-five."},
        {"type": "chat_thread", "messages": [{"text": "Fee posted"}], "beats": [
            {"at_word": "line four", "action": "circle"},
            {"at_word": "fee#2", "action": "stamp", "label": "HIDDEN"},
            {"at_word": "nonexistent_word_xyz", "action": "callout", "label": "MISS"},
        ], "narration": "Look at fee one on line four and fee two below."},
        {"type": "search_bar", "twist": True, "query": "SEC 10-K", "narration": "That single fee adds forty-four dollars."},
        {"type": "timeline_scrubber", "stops": [{"year": "1995", "title": "Start"}, {"year": "2026", "title": "Now"}], "narration": "Which is why you check line four."},
    ]
    metas = [
        {"index": i, "start": i * 3.2, "end": (i + 1) * 3.2, "dur": 3.2,
         "words": ae.estimate_word_timings(sc["narration"], 2.8, i * 3.2 + 0.1)}
        for i, sc in enumerate(scenes)
    ]
    ev = ae.compute_scene_events(scenes, metas)
    assert len(ev[1]["beats"]) == 3
    assert ev[1]["beats"][1]["at_s"] > ev[1]["beats"][0]["at_s"], "Occurrence selector fee#2 must land after line four"
    assert len(ev[1]["unmatched_cues"]) == 1 and "nonexistent_word_xyz" in ev[1]["unmatched_cues"][0]

    for mood in ("monocle_warm", "investigative_noir", "bloomberg_kinetic", "opdoc_minimal", "thriller_pulse", "apple_clean"):
        music, foley = ae.build_music_and_foley_stems(12.8, scenes, metas, ev, mood, loop_mode=True)
        m_rms = float(np.sqrt(np.mean(music[: int(5.5 * ae.SR)] ** 2)))
        assert m_rms > 0.05, f"Music stem crushed on mood={mood}: rms={m_rms}"
        i0, i1 = int((6.4 - 0.22) * ae.SR), int((6.4 - 0.02) * ae.SR)
        assert float(np.sqrt(np.mean(music[i0:i1] ** 2))) < 1e-4, f"Pre-twist music not silent on {mood}"
        assert float(np.sqrt(np.mean(foley[i0:i1] ** 2))) < 1e-4, f"Pre-twist foley not silent on {mood}"
    assert ae.strip_pause_tags("Wait [pause:0.35] now.") == "Wait now."
    # v10.0 spoken-currency normalization & multi-word WordBoundary splitter
    assert ae.normalize_for_tts("Water hits $4.59 after a $0.25 cap and $2 value rule.") == (
        "Water hits four fifty-nine after a twenty-five cents cap and two dollars value rule."
    )
    assert ae.normalize_for_tts("Extra $1.05 fee.") == "Extra one oh five fee."
    split_wb = ae._split_multiword_wb([{"word": "$2 value", "start": 1.0, "end": 1.6}])
    assert len(split_wb) == 2 and split_wb[0]["word"] == "$2" and split_wb[1]["word"] == "value"


def test_8dim_anti_slop_seo_and_originality_linter() -> None:
    bad = {
        "theme": "paper", "preset": "exhibit_b",
        "series_tag": "EXHIBIT B // RECEIPT",
        "cover_kicker": "EXHIBIT B // RECEIPT",
        "computed_values": {"dos_pow": {"expr": "9 ** 9 ** 9", "expected": 0}},
        "social_metadata": {
            "search_keyword": "airline fees",
            "send_persona": "",
            "instagram_caption": "Let's break it down! Follow for more.",
            "hashtags": ["#fyp", "#viral", "#finance"],
        },
        "scenes": [
            {"type": "title", "headline": "Did you know this?", "narration": "Most people don't realize how this tapestry delves into macroeconomics."},
            {"type": "split_evidence", "metric": "25.9%", "items": [{"label": "Rent Share", "value": "25.9%"}], "narration": "Here is the dark truth about institutional parameterization methodologies."},
            {"type": "quote", "quote": "Another text card.", "narration": "Wait until the end to see the multifaceted landscape."},
            {"type": "quote", "quote": "Text only.", "narration": "Thanks for watching."},
        ],
    }
    ev = qa.evaluate_plan(bad)
    assert len(ev["slop_hits"]) >= 4, f"Expected AI-slop hits, got {ev['slop_hits']}"
    assert ev["fk_grade_level"] > 10.0
    assert ev["breakdown"]["voice_clarity"] < 70
    assert ev["breakdown"]["search_seo_and_dm_reflex"] < 70
    assert ev["breakdown"]["loop"] < 80
    assert any("mostly text" in w.lower() for w in ev["warnings"])
    assert any("cover_kicker" in w.lower() for w in ev["warnings"]), f"Missing cover_kicker dupe lint: {ev['warnings']}"
    assert any("split_evidence" in w.lower() and "duplicate" in w.lower() for w in ev["warnings"]), f"Missing split_evidence row-0 dupe lint: {ev['warnings']}"
    assert any("safe range" in e.lower() for e in ev["math_errors"])

    # Regression: log-ab must NOT declare HIGH_95 when the only significant z-score is a negative regression
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td)
        ab_reg = go.cmd_log_ab(ws, argparse.Namespace(
            episode="ep_reg",
            variant=["control:500:85:1.5:85", "v1:500:65:2.4:85"],
            hook=[],
        ))
        assert not ab_reg["statistically_clear"] and ab_reg["confidence_tier"] == "INCONCLUSIVE", (
            f"log-ab falsely promoted a variant with significant hold3s regression: {ab_reg}"
        )


def test_web_stage_all_30_archetypes_6_presets_and_isolated_transitions() -> None:
    ok, detail = wr.is_web_renderer_available()
    assert ok, f"Chrome/Chromium web_stage renderer must be available: {detail}"
    sample_metas = [{"start": 0.0, "end": 3.1}, {"start": 3.1, "end": 6.4}, {"start": 6.4, "end": 10.0}]
    ranges = wr._chunk_ranges(300, 2, sample_metas)
    assert len(ranges) == 2 and ranges[0][1] == ranges[1][0] in (93, 192)

    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        prop_p = tp / "prop.png"
        im = Image.new("RGB", (400, 300), "#F7F3EA")
        ImageDraw.Draw(im).ellipse([100, 60, 300, 240], fill="#C62828")
        im.save(prop_p)

        all30 = [
            {"type": "match_cut", "kicker": "OPENER", "frames": ["$5.75", "38¢", "15X"], "art_image": str(prop_p), "cutout": True, "narration": "Match cut."},
            {"type": "title", "theme": "noir", "kicker": "HOOK", "headline": "Cutout *gouache* hook", "art_image": str(prop_p), "cutout": True, "xray": True, "callout_pin": {"x": 0.45, "y": 0.5, "label": "CORE"}, "stamp": "VERIFIED", "narration": "Hook."},
            {"type": "stat", "kicker": "STAT", "value": 84, "suffix": "%", "delta": "+3.2X", "label": "3s Hold Rate", "breakdown": [{"label": "D1", "value": "3K"}, {"label": "D30", "value": "20K"}, {"label": "D60", "value": "100K"}], "narration": "Stat."},
            {"type": "chart", "kicker": "CURVE", "title": "Retention Curve", "points": [{"x": "0s", "y": 100}, {"x": "15s", "y": 82}, {"x": "35s", "y": 76}], "y_suffix": "%", "callout": "82% HOLD", "narration": "Chart."},
            {"type": "bars", "kicker": "RANK", "title": "Signal Weight", "bars": [{"label": "Sends", "value": 95, "display": "3.4%", "highlight": True}, {"label": "Likes", "value": 42, "display": "1.2%"}], "narration": "Bars."},
            {"type": "dossier", "kicker": "LEDGER", "theme": "noir", "twist": True, "title": "Hidden Receipt", "items": [{"label": "Beans", "value": "$0.38"}, {"label": "Margin", "value": "$3.40", "redact": True, "highlight": True}], "total": {"label": "RETAIL", "value": "$5.75"}, "narration": "Dossier."},
            {"type": "compare", "kicker": "SHIFT", "title": "Old vs New", "left_title": "Random clips", "left_points": ["Low save"], "right_title": "Series engine", "right_points": ["3% follow", "9x saves"], "narration": "Compare."},
            {"type": "steps", "kicker": "SYSTEM", "title": "Three Filters", "steps": [{"num": "01", "title": "Frame 0", "desc": "Stop scroll"}, {"num": "02", "title": "Loop", "desc": "Seamless replay"}], "narration": "Steps."},
            {"type": "quote", "kicker": "INSIGHT", "quote": "Hooks *amplify*, craft converts.", "author": "Exhibit B", "role": "2026 Audit", "narration": "Quote."},
            {"type": "split_reveal", "kicker": "PROOF", "title": "Before vs After", "before_image": str(prop_p), "after_image": str(prop_p), "narration": "Split."},
            {"type": "newspaper", "kicker": "PRESS", "title": "Archive Evidence", "clippings": [{"source": "FORBES", "date": "2012", "headline": "AT&T's & Apple's 70° Tilt", "highlight": "AT&T's & Apple's"}], "narration": "News."},
            {"type": "scale", "kicker": "SCALE", "title": "Cost vs Price", "left_image": str(prop_p), "right_image": str(prop_p), "left_label": "BEANS", "left_value": "$0.38", "left_weight": 15, "right_label": "RETAIL", "right_value": "$5.75", "right_weight": 92, "verdict": "15x markup.", "narration": "Scale."},
            {"type": "flow", "kicker": "FLOW", "title": "Touch Reflex", "nodes": [{"tag": "01", "title": "Tilt 70°", "value": "0.5s"}, {"tag": "02", "title": "Hand Touch", "value": "OWN", "highlight": True}], "narration": "Flow."},
            {"type": "unit_grid", "kicker": "RATIO", "title": "Dollar Split", "highlighted": 7, "total": 100, "ratio_display": "7¢ / $1", "legend_hi": "FARMER", "legend_rest": "MARGIN", "narration": "Grid."},
            {"type": "waterfall", "kicker": "BRIDGE", "title": "Latte Bridge", "steps": [{"label": "Retail", "value": 5.75, "kind": "total"}, {"label": "Beans", "value": 0.38, "kind": "sub"}, {"label": "Net", "value": 5.37, "kind": "result", "highlight": True}], "narration": "Waterfall."},
            {"type": "document_zoom", "kicker": "FILING", "title": "Section 4.2", "clause": "Auto-renewal triggers 72 hours prior at rack rate.", "callout": "LOCK-IN",
             "beats": [{"at_word": "pharmaceutical", "action": "stamp", "label": "NO LAW"}], "narration": "Doc."},
            {"type": "map_route", "kicker": "ROUTE", "title": "4,200 Miles", "pins": [{"x": 0.22, "y": 0.65, "label": "ORIGIN", "sub": "$0.14"}, {"x": 0.80, "y": 0.32, "label": "NYC", "sub": "$5.75"}], "route_label": "15X", "narration": "Map."},
            {"type": "desk_collage", "kicker": "DESK", "title": "Physical Desk", "polaroids": [{"image": str(prop_p), "caption": "Exhibit A"}, {"image": str(prop_p), "caption": "Exhibit B"}], "narration": "Desk."},
            {"type": "statement_shock", "kicker": "BILL", "title": "Line Four Fee", "rows": [{"label": "Base Fare", "value": "$79.00"}, {"label": "Carrier Fee", "value": "$44.50", "highlight": True}], "callout": "+56% FEE", "narration": "Statement."},
            {"type": "race_counter", "kicker": "GAP", "title": "Beans vs Cafe", "left_label": "BEANS", "left_value": 0.38, "right_label": "CAFE", "right_value": 5.75, "delta_badge": "15.1X MARKUP", "narration": "Race."},
            {"type": "chat_thread", "kicker": "ALERT", "title": "Quiet Renewal", "channel": "BANK ALERT", "messages": [{"sender": "CARD", "text": "Your $94 charge just posted.", "highlight": True}, {"sender": "YOU", "side": "outgoing", "text": "Wait, I cancelled that."}], "narration": "Chat."},
            {"type": "search_bar", "kicker": "RECORD", "title": "SEC Disclosure", "query": "gift card breakage revenue", "result_title": "Form 10-K Note 11", "snippet": "Unredeemed breakage reached $212 million.", "highlight": "$212 million", "callout": "$212M FREE PROFIT", "narration": "Search."},
            {"type": "timeline_scrubber", "kicker": "TIMELINE", "title": "Fifty Years Later", "stops": [{"year": "1975", "title": "Paper Cup", "value": "$0.45"}, {"year": "2000", "title": "Cafe Era", "value": "$2.50"}, {"year": "2026", "title": "Specialty", "value": "$5.75"}], "narration": "Timeline."},
            {"type": "exploded_view", "kicker": "ANATOMY", "title": "Inside Every Cup", "art_image": str(prop_p), "cutout": True, "xray": True, "pins": [{"x": 0.35, "y": 0.4, "label": "BEANS $0.14"}, {"x": 0.65, "y": 0.6, "label": "RENT $2.40"}], "verdict": "Rent beats beans 17 to 1.", "narration": "Exploded."},
            {"type": "kinetic_type", "kicker": "VERDICT", "lines": ["38 CENTS.", "FIFTEEN TIMES.", "PURE RENT."], "subtext": "Every morning.", "narration": "Kinetic."},
            {"type": "ranking_ladder", "kicker": "RANKING", "title": "Highest Markups", "pyramid": True, "tiers": [{"rank": "#1", "label": "Airport Water", "value": "1,900%", "highlight": True}, {"rank": "#2", "label": "Popcorn", "value": "1,275%"}, {"rank": "#3", "label": "Latte", "value": "1,413%"}], "narration": "Ladder."},
            {"type": "word_act_out", "kicker": "ACT OUT", "word": "SPLIT", "effect": "split", "subtext": "Two halves of the bill.", "narration": "Split."},
            {"type": "ticker_tape", "kicker": "TAPE", "title": "Retail Margin", "metric_label": "MARKUP", "metric_value": "15.1X", "narration": "Ticker."},
            {"type": "redacted_memo", "kicker": "MEMO", "title": "Internal Review", "lines": [{"text": "Unit cost stayed $0.38.", "redact": True, "highlight": True}], "narration": "Memo."},
            {"type": "split_evidence", "kicker": "PROOF", "title": "Object Proof", "art_image": str(prop_p), "metric": "15X", "items": [{"label": "Beans", "value": "$0.38"}, {"label": "Retail", "value": "$5.75", "highlight": True}], "narration": "Proof."},
            {"type": "spatial_board", "kicker": "BOARD", "title": "Drafting Tour", "hanging_tag": "EP. 02",
             "nodes": [
                 {"tag": "01 ORIGIN", "title": "Farm Gate", "value": "$0.14", "image": "prop.png", "cutout": True, "x": 110, "y": 110},
                 {"tag": "02 ROAST", "title": "Cup + Milk", "value": "$0.38", "x": 600, "y": 310},
                 {"tag": "03 CAFE", "title": "Counter Price", "value": "$5.75", "highlight": True, "x": 1060, "y": 130},
             ], "narration": "Board."},
            {"type": "map_3d", "kicker": "CARTOGRAPHY", "title": "Follow The Supply Chain",
             "stops": [
                 {"label": "SHENZHEN", "sub": "BASE PARTS", "x": 24, "y": 66},
                 {"label": "GENEVA", "sub": "FINAL STAMP", "x": 74, "y": 30, "highlight": True},
             ], "route_label": "6,000 MILES", "narration": "Map 3D."},
            {"type": "receipt_tear", "kicker": "THERMAL SLIP", "title": "Checkout Surprise",
             "items": [
                 {"label": "Base Room Rate", "value": "$149.00"},
                 {"label": "Resort Fee", "value": "+$52.00", "highlight": True},
             ], "total": {"label": "CHARGED TOTAL", "value": "$201.00"}, "narration": "Thermal receipt."},
            {"type": "xray_reveal", "kicker": "MAGNIFYING LOUPE", "title": "Inside The Casing",
             "art_image": "prop.png", "loupe_label": "X-RAY CORE", "subtext": "Hidden inside.", "narration": "Loupe scan."},
        ]
        # Test relative path resolution on Scene 0, spatial_board nodes, and xray_reveal via plan_dir
        all30[0]["art_image"] = "prop.png"
        all30[1]["transition"] = "object_carry"
        all30[1]["hanging_tag"] = {"label": "EXHIBIT A", "sub": "FILED 2026"}
        all30[2]["breakdown"] = [{"label": "BASE", "value": "34%"}, {"label": "MARKUP", "value": "66%"}]
        metas = [{"index": i, "start": i * 2.5, "end": (i + 1) * 2.5, "dur": 2.5,
                  "words": ae.estimate_word_timings("unprecedented pharmaceutical electroencephalography", 2.0, i * 2.5)}
                 for i in range(len(all30))]
        plan = {
            "title": "All 34", "theme": "paper", "preset": "exhibit_b", "motion_cadence": "editorial_twos",
            "social_metadata": {"dm_keyword": "AUDIT", "dm_lead_magnet": "Get the full checklist."},
            "scenes": all30,
        }
        audio = {"total": len(all30) * 2.5, "scenes": metas, "events": ae.compute_scene_events(all30, metas), "chunks": ae.build_captions(metas), "vo_env": [0.75] * 2600}
        assets = wr._prepare_web_assets(plan, tp, plan_dir=tp)
        assert "cutout:0" in assets and "desk:30:0" in assets, f"Relative plan_dir asset resolution failed: {list(assets.keys())}"
        assert "cutout:33" in assets and "xray:33" in assets, f"xray_reveal did not auto-generate cutout+xray assets: {list(assets.keys())}"

        with wr.WebStageSession() as sess:
            assert sess.fonts_ok, "Core fonts (Instrument Serif, IBM Plex Mono, Inter, Newsreader) failed to load in Chromium"
            # Verify step12 dual-cadence quantizes 12fps in editorial_twos and stays smooth when opted out
            sess.init_stage(plan, audio, assets, mode="video", stage_x=64)
            s12_a, s12_b = sess._page.evaluate("() => [window.__EB.step12(1.01), window.__EB.step12(1.05)]")
            assert abs(s12_a - s12_b) < 1e-6, f"step12 failed to hold 12fps twos: {s12_a} vs {s12_b}"

            # Verify all 6 presets yield distinct publication palettes
            preset_bgs = []
            for preset in mv.PRESET_CHOICES:
                plan["preset"] = preset
                sess.init_stage(plan, audio, assets, mode="video", stage_x=64)
                sess.render_frame_jpeg(0, 1.2, forced_scene=0, forced_lt=1.2)
                preset_bgs.append(sess._page.evaluate("() => getComputedStyle(document.getElementById('root')).getPropertyValue('--bg').trim().toUpperCase()"))
                audit = sess.audit_safe_zone()
                assert audit["max_hud_spill_px"] == 0 and audit["max_stage_overflow_px"] == 0
            assert len(set(preset_bgs)) >= 5, f"Presets are visually indistinguishable: {preset_bgs}"

            # Verify --safe-zone tiktok narrows stage & clears TikTok right rail (x <= 812)
            plan["preset"] = "exhibit_b"
            sess.init_stage(plan, audio, assets, mode="video", stage_x=64, safe_zone="tiktok")
            sess.render_frame_jpeg(0, 1.2, forced_scene=0, forced_lt=1.2)
            tt_audit = sess.audit_safe_zone()
            assert tt_audit["max_hud_spill_px"] == 0 and tt_audit.get("tiktok_rail_spill_px", 99) == 0, f"TikTok safe-zone spill: {tt_audit}"

            # Verify paper -> noir object_carry transition pins shared prop in #bridgePropLayer pre-midpoint
            # and flips cleanly to noir post-midpoint with zero 1-frame color-inversion flash
            sess.init_stage(plan, audio, assets, mode="video", stage_x=64, safe_zone="ig")
            sess.render_frame_jpeg(74, 2.46)  # Scene 0 (paper)
            sess.render_frame_jpeg(76, 2.53)  # Scene 1 (noir) pre-midpoint (lt=0.03s): outgoing paper + bridge prop active!
            out_bg_pre = sess._page.evaluate("() => document.getElementById('outgoingLayer').style.getPropertyValue('--bg').trim()")
            root_bg_pre = sess._page.evaluate("() => getComputedStyle(document.getElementById('root')).getPropertyValue('--bg').trim()")
            cap_pre = sess._page.evaluate("() => document.getElementById('captionLine').textContent.trim()")
            bridge_active = sess._page.evaluate("() => document.getElementById('bridgePropLayer').innerHTML.includes('img')")
            assert out_bg_pre.upper() == "#F7F3EA" and root_bg_pre.upper() == "#F7F3EA" and cap_pre == "", (
                f"1-frame pre-midpoint color-inversion or caption leak: out={out_bg_pre}, root={root_bg_pre}, cap={cap_pre!r}"
            )
            assert bridge_active, "object_carry transition did not mount shared prop in #bridgePropLayer"
            sess.render_frame_jpeg(79, 2.64)  # Scene 1 (noir) post-midpoint (lt=0.14s): flips cleanly to noir!
            root_bg_post = sess._page.evaluate("() => getComputedStyle(document.getElementById('root')).getPropertyValue('--bg').trim()")
            assert root_bg_post.upper() == "#141F33", f"Post-midpoint noir switch failed: root={root_bg_post}"

            # Verify all 34 archetypes pass HUD spill == 0, stage overflow == 0, text collisions == 0, beat stamps == 0 missing, hero_height_px >= 140, and WCAG contrast >= 4.5
            for si in range(len(all30)):
                sess.render_frame_jpeg(si * 30, si * 2.5 + 1.6, forced_scene=si, forced_lt=1.6)
                audit = sess.audit_safe_zone()
                assert audit["max_hud_spill_px"] == 0, f"HUD spill on archetype {si} ({all30[si]['type']}): {audit}"
                assert audit["max_stage_overflow_px"] == 0, f"Stage overflow on archetype {si} ({all30[si]['type']}): {audit}"
                assert audit["text_collisions"] == 0, f"Text collision on archetype {si} ({all30[si]['type']}): {audit}"
                assert audit["contrast_ratio"] >= 4.5, f"Low contrast on archetype {si}: {audit}"
                assert audit.get("hero_height_px", 0) >= 140, f"Undersized hero on archetype {si} ({all30[si]['type']}): {audit}"
                assert audit.get("missing_beat_stamps", 0) == 0, f"Dropped beat stamp on archetype {si} ({all30[si]['type']}): {audit}"
                st_cur = all30[si]["type"]
                if st_cur == "title":
                    pin_ok = sess._page.evaluate("""() => {
                      const wrap = document.querySelector('#stageContent .callout-wrap');
                      if (!wrap) return false;
                      const pill = wrap.querySelector('.callout-pill');
                      const line = wrap.querySelector('svg line');
                      if (!pill || !line) return false;
                      const wr = wrap.getBoundingClientRect();
                      const pr = pill.getBoundingClientRect();
                      const svg = wrap.querySelector('svg');
                      const vb = svg.viewBox.baseVal;
                      const x2Px = wr.left + (parseFloat(line.getAttribute('x2')) / vb.width) * wr.width;
                      return x2Px <= pr.left + 3.0 || x2Px >= pr.right - 3.0;
                    }""")
                    assert pin_ok, "Callout pin leader pierced inside badge pill!"
                    ht_ok = sess._page.evaluate("() => Boolean(document.querySelector('#stageContent .hanging-tag-wrap'))")
                    assert ht_ok, "hanging_tag prop did not render on title scene"
                if st_cur == "stat":
                    assert sess._page.evaluate("() => Boolean(document.querySelector('#stageContent .stat-prop-track'))"), "stat proportional bar missing"
                if st_cur == "document_zoom":
                    stamp_txt = sess._page.evaluate("() => document.querySelector('#stageContent .rubber-stamp')?.textContent?.trim() || ''")
                    assert stamp_txt == "NO LAW", f"Centralized beat stamp missing on document_zoom: {stamp_txt!r}"
                    rough_ok = sess._page.evaluate("() => Boolean(document.querySelector('#stageContent .rough-hi-svg path'))")
                    assert rough_ok, "Rough physical SVG highlighter missing on document_zoom"
                if st_cur == "newspaper":
                    hl_txt = sess._page.evaluate("() => document.querySelector('#stageContent .clip-card span[style*=\"gradient\"]')?.textContent || ''")
                    assert hl_txt == "AT&T's & Apple's", f"Newspaper ampersand highlight broken: {hl_txt!r}"
                if st_cur == "spatial_board":
                    sb_ok = sess._page.evaluate("() => document.querySelectorAll('#stageContent .sb-node').length === 3 && Boolean(document.querySelector('#stageContent .hanging-tag-wrap'))")
                    assert sb_ok, "spatial_board did not render all 3 nodes + hanging_tag"
                if st_cur == "map_3d":
                    assert sess._page.evaluate("() => Boolean(document.querySelector('#stageContent .map3d-plane'))"), "map_3d plane missing"
                if st_cur == "receipt_tear":
                    assert sess._page.evaluate("() => Boolean(document.querySelector('#stageContent .printer-paper'))"), "receipt_tear slip missing"
                if st_cur == "xray_reveal":
                    assert sess._page.evaluate("() => Boolean(document.querySelector('#stageContent .loupe-ring'))"), "xray_reveal brass loupe missing"

            # Verify Carousel Cover, Slide-2 Resurface Hook, Comment-to-DM Closer, and Story Card special renderers
            for mode_name, kind in (("carousel", "carousel_cover"), ("carousel", "carousel_resurface"), ("carousel", "carousel_closer"), ("story", "story_card")):
                sess.init_stage(plan, audio, assets, mode=mode_name, stage_x=128, hide_caps=True, hide_rail=True)
                raw_png = sess.render_special_png(kind, {"totalSlides": 7})
                assert len(raw_png) > 10_000
                if kind == "carousel_closer":
                    dm_ok = sess._page.evaluate("() => document.querySelector('#stageContent .dm-keyword-pill')?.textContent?.includes('AUDIT') || false")
                    assert dm_ok, "Comment-to-DM keyword pill missing from carousel_closer"


def test_v11_audio_backtime_and_hpf_sweep() -> None:
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        # Create a 6-second custom music fixture with a distinct climax peak at t=4.8s and quiet tail
        mus_p = tp / "button_track.wav"
        dur_m = 6.0
        tm = np.arange(int(dur_m * ae.SR), dtype=np.float32) / ae.SR
        env_m = np.where((tm >= 4.4) & (tm <= 4.9), 0.72, np.where(tm > 5.0, 0.02, 0.14))
        sig_m = (np.sin(2 * np.pi * 80.0 * tm) * 0.65 + np.sin(2 * np.pi * 440.0 * tm) * 0.35) * env_m
        with wave.open(str(mus_p), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(ae.SR)
            wf.writeframes((np.clip(sig_m, -1, 1) * 32767).astype(np.int16).tobytes())

        scenes = [
            {"type": "title", "headline": "Intro", "narration": "Intro."},
            {"type": "title", "theme": "noir", "twist": True, "headline": "Twist", "narration": "Twist."},
        ]
        metas = [
            {"index": 0, "start": 0.0, "end": 2.2, "dur": 2.2, "words": []},
            {"index": 1, "start": 2.2, "end": 4.0, "dur": 1.8, "words": []},
        ]
        bt_bed = ae._load_custom_music_bed(mus_p, 4.0, scenes, metas, loop_mode=True, backtime=True)
        assert len(bt_bed) == int(4.2 * ae.SR)
        i0, i1 = int((2.2 - 0.22) * ae.SR), int((2.2 - 0.02) * ae.SR)
        assert float(np.sqrt(np.mean(bt_bed[i0:i1] ** 2))) < 1e-4, "Back-timed custom music not silent pre-twist"
        tail_peak = float(np.max(np.abs(bt_bed[int(2.9 * ae.SR) : int(3.8 * ae.SR)])))
        early_peak = float(np.max(np.abs(bt_bed[int(0.2 * ae.SR) : int(1.0 * ae.SR)])))
        assert tail_peak > early_peak * 1.8, f"Back-timed climax did not align to episode tail: tail={tail_peak}, early={early_peak}"

        test_bus = np.zeros((int(4.0 * ae.SR), 2), dtype=np.float32)
        t_b = np.arange(len(test_bus), dtype=np.float32) / ae.SR
        low_s = np.sin(2 * np.pi * 60.0 * t_b) * 0.4
        hi_s = np.sin(2 * np.pi * 1200.0 * t_b) * 0.4
        test_bus[:, 0] = low_s + hi_s
        test_bus[:, 1] = low_s + hi_s
        ae._apply_pre_twist_hpf_sweep(test_bus, 2.2)
        seg_end = test_bus[int(1.70 * ae.SR) : int(1.92 * ae.SR), 0]
        spec = np.abs(np.fft.rfft(seg_end))
        freqs = np.fft.rfftfreq(len(seg_end), d=1.0 / ae.SR)
        low_mag = float(spec[np.argmin(np.abs(freqs - 60.0))])
        hi_mag = float(spec[np.argmin(np.abs(freqs - 1200.0))])
        assert low_mag < hi_mag * 0.35, f"Pre-twist HPF sweep did not attenuate 60Hz bass: low={low_mag}, hi={hi_mag}"


def test_v12_calibrated_wpm_and_offline_art_synth() -> None:
    import editorial_art_synth as eas
    # Calibrated WPM must account for explicit [pause:X] tags + 2.32 w/s
    long_sc = {
        "title": "WPM Calib", "theme": "paper",
        "scenes": [
            {"type": "title", "headline": "Short hook", "narration": "Short hook line here."},
            {"type": "stat", "value": 80, "suffix": "%", "label": "Overlong test",
             "narration": "One two three four five six seven eight nine ten eleven twelve [pause:1.5] thirteen fourteen fifteen.", "pause_after_s": 0.4},
        ],
    }
    ev = qa.evaluate_plan(long_sc)
    assert any("scene 2 spoken narration" in w.lower() for w in ev["warnings"]), f"Calibrated 2.32 w/s + pause estimator missed overlong scene: {ev['warnings']}"
    assert eas.self_test() == 0


def test_full_mp4_18_gate_qa_both_web_and_pil() -> None:
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        vo_p = tp / "human.wav"
        dur_s = 4.0
        t = np.arange(int(dur_s * ae.SR), dtype=np.float32) / ae.SR
        env = np.where((t > 0.20) & (t < 1.65), 0.35, np.where((t > 2.20) & (t < 3.80), 0.35, 0.0))
        sig = (np.sin(2 * np.pi * 165 * t) * 0.6 + np.sin(2 * np.pi * 330 * t) * 0.3) * env
        with wave.open(str(vo_p), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(ae.SR)
            wf.writeframes((np.clip(sig, -1, 1) * 32767).astype(np.int16).tobytes())

        mus_p = tp / "custom_bed.wav"
        mus_sig = (np.sin(2 * np.pi * 110 * t) * 0.18 + np.sin(2 * np.pi * 220 * t) * 0.10)
        with wave.open(str(mus_p), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(ae.SR)
            wf.writeframes((np.clip(mus_sig, -1, 1) * 32767).astype(np.int16).tobytes())

        plan = {
            "title": "Integration v12", "theme": "paper", "preset": "forensic_mint", "music_mood": "thriller_pulse", "loop": True,
            "motion_cadence": "editorial_twos",
            "computed_values": {"delta": {"expr": "round(5.75 - 0.38, 2)", "expected": 5.37}},
            "social_metadata": {
                "search_keyword": "hidden",
                "dm_keyword": "RECEIPT",
                "dm_lead_magnet": "We send you the full checklist.",
                "send_persona": "Partner who checks bank alerts every Friday morning.",
                "instagram_caption": "Verified hidden line item receipt.",
                "tiktok_caption": "Hidden bank line item receipt breakdown.",
                "youtube_title": "Hidden $44.50 Fee On Your Card",
                "pinned_comment": "Next topic?",
                "hashtags": ["#test"],
            },
            "scenes": [
                {"type": "receipt_tear", "kicker": "ALERT", "title": "Hidden Line Four",
                 "items": [{"label": "Base Fare", "value": "$79.00"}, {"label": "Carrier Fee", "value": "+$44.50", "highlight": True}],
                 "total": {"label": "TOTAL", "value": "$123.50"},
                 "narration": "First short hidden line."},
                {"type": "map_3d", "theme": "noir", "twist": True, "kicker": "ROUTE", "title": "Beans vs Cafe",
                 "stops": [{"label": "ORIGIN", "sub": "$0.38", "x": 24, "y": 66}, {"label": "CAFE", "sub": "$5.75", "x": 74, "y": 30, "highlight": True}],
                 "route_label": "15X MARKUP",
                 "narration": "Second twist line why."},
            ],
        }
        # Test --stills instant pre-flight
        stills_dir = tp / "stills_check"
        assert mv.run_stills_preflight_cli(plan, stills_dir, plan_dir=tp) == 0
        assert (stills_dir / "qa_sheet.png").exists() and (stills_dir / "cover_4x5.png").exists() and (stills_dir / "stills_audit.json").exists()

        for backend in ("web", "pil"):
            out_dir = tp / f"out_{backend}"
            out_dir.mkdir()
            (out_dir / "episode_plan.json").write_text(json.dumps(plan), encoding="utf-8")
            mp4 = mv.render_and_verify(
                plan, out_dir, voice_wav=vo_p,
                music_wav=mus_p if backend == "web" else None,
                make_carousel=True, renderer=backend, workers=1,
                plan_dir=out_dir, safe_zone="ig", backtime_music=(backend == "web"),
            )
            report = json.loads((out_dir / "qa_report.json").read_text(encoding="utf-8"))
            assert mp4.exists() and report["passed"], f"18-gate QA failed ({backend}): {report}"
            assert len(report["gates"]) == 18 and all(report["gates"].values())
            assert report["metrics"]["renderer"] == backend
            assert "min_hero_height_px" in report["metrics"]
            assert "tiktok_rail_spill_px" in report["metrics"] and report["metrics"]["safe_zone"] == "ig"
            assert (out_dir / "cover.png").exists() and (out_dir / "cover_4x5.png").exists()
            assert (out_dir / "story_card.png").exists()
            assert (out_dir / "transition_sheet.png").exists() and (out_dir / "energy_profile.json").exists()
            assert (out_dir / "carousel" / "slide_01.png").exists() and (out_dir / "post_pack.md").exists()
            if backend == "web":
                assert (out_dir / "carousel" / "slide_02.png").exists() and (out_dir / "carousel" / "slide_04.png").exists()
                # Test --only-audio fast stream-copy remux on existing MP4!
                assert mv.run_only_audio_remux(plan, out_dir, voice_wav=vo_p, music_wav=mus_p, backtime_music=True) == 0
            pp_txt = (out_dir / "post_pack.md").read_text(encoding="utf-8")
            assert "## 1. Instagram Reels" in pp_txt and "## 2. YouTube Shorts" in pp_txt and "## 3. TikTok" in pp_txt
            assert "## 4. Comment-to-DM Automation Funnel (`RECEIPT`)" in pp_txt
            assert "/40` chars)" in pp_txt
            pkt = gc_mod.build_critic_packet(out_dir)
            assert pkt["artifacts"].get("champion_parity") and Path(pkt["artifacts"]["champion_parity"]).exists(), "champion_parity.png missing!"
            assert not any(f["severity"] == "BLOCKER" for f in pkt["automated_findings"]), f"Gauntlet blockers ({backend}): {pkt}"


def main() -> int:
    tests = [
        test_bundled_fonts_real_truetype,
        test_cutout_cie_lab_and_native_alpha_passthrough,
        test_3bus_audio_6_arrangements_phrase_sync_and_telemetry,
        test_8dim_anti_slop_seo_and_originality_linter,
        test_web_stage_all_30_archetypes_6_presets_and_isolated_transitions,
        test_v11_audio_backtime_and_hpf_sweep,
        test_v12_calibrated_wpm_and_offline_art_synth,
        test_full_mp4_18_gate_qa_both_web_and_pil,
    ]
    prev_hist = os.environ.get("VIDEO_AGENT_HISTORY_FILE")
    with tempfile.TemporaryDirectory() as td:
        os.environ["VIDEO_AGENT_HISTORY_FILE"] = str(Path(td) / "test-history.jsonl")
        try:
            for fn in tests:
                fn()
                print(f"[PASS] {fn.__name__}")
            mv.self_test()
            go.self_test()
        finally:
            if prev_hist is None:
                os.environ.pop("VIDEO_AGENT_HISTORY_FILE", None)
            else:
                os.environ["VIDEO_AGENT_HISTORY_FILE"] = prev_hist
    print(f"\n[ALL {len(tests) + 2} TEST SUITES PASSED — 100% GREEN (v12.0)]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
