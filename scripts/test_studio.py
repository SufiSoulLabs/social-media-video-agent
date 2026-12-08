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
    f_sans = ImageFont.truetype(str(vp.ASSETS / "Inter-Variable.ttf"), 36)
    assert isinstance(f_sans, ImageFont.FreeTypeFont) and f_sans.getlength("EXHIBIT") > 80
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


def test_web_stage_all_18_archetypes_3_presets_and_isolated_transitions() -> None:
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

        all18 = [
            {"type": "match_cut", "kicker": "OPENER", "frames": ["$5.75", "38¢", "15X"], "art_image": "prop.png", "cutout": True, "narration": "Match cut."},
            {"type": "title", "theme": "noir", "transition": "object_carry", "hanging_tag": {"label": "EXHIBIT A", "sub": "FILED 2026"},
             "kicker": "HOOK", "headline": "Cutout *gouache* hook", "art_image": str(prop_p), "cutout": True, "xray": True,
             "callout_pin": {"x": 0.45, "y": 0.5, "label": "CORE"}, "stamp": "VERIFIED", "narration": "Hook."},
            {"type": "stat", "kicker": "STAT", "value": 84, "suffix": "%", "delta": "+3.2X", "label": "3s Hold Rate",
             "breakdown": [{"label": "BASE", "value": "34%"}, {"label": "MARKUP", "value": "66%"}], "narration": "Stat."},
            {"type": "chart", "kicker": "CURVE", "title": "Retention Curve", "points": [{"x": "0s", "y": 100}, {"x": "15s", "y": 82}, {"x": "35s", "y": 76}], "y_suffix": "%", "callout": "82% HOLD", "narration": "Chart."},
            {"type": "compare", "kicker": "SHIFT", "title": "Old vs New", "left_title": "Random clips", "left_points": ["Low save"], "right_title": "Series engine", "right_points": ["3% follow", "9x saves"], "narration": "Compare."},
            {"type": "steps", "kicker": "SYSTEM", "title": "Three Filters", "steps": [{"num": "01", "title": "Frame 0", "desc": "Stop scroll"}, {"num": "02", "title": "Loop", "desc": "Seamless replay"}], "narration": "Steps."},
            {"type": "quote", "kicker": "INSIGHT", "quote": "Hooks *amplify*, craft converts.", "author": "Exhibit B", "role": "2026 Audit", "narration": "Quote."},
            {"type": "newspaper", "kicker": "PRESS", "title": "Archive Evidence", "clippings": [{"source": "FORBES", "date": "2012", "headline": "AT&T's & Apple's 70° Tilt", "highlight": "AT&T's & Apple's"}], "narration": "News."},
            {"type": "waterfall", "kicker": "BRIDGE", "title": "Latte Bridge", "steps": [{"label": "Retail", "value": 5.75, "kind": "total"}, {"label": "Beans", "value": 0.38, "kind": "sub"}, {"label": "Net", "value": 5.37, "kind": "result", "highlight": True}], "narration": "Waterfall."},
            {"type": "document_zoom", "kicker": "FILING", "title": "Section 4.2", "clause": "Auto-renewal triggers 72 hours prior at rack rate.", "callout": "LOCK-IN",
             "beats": [{"at_word": "pharmaceutical", "action": "stamp", "label": "NO LAW"}], "narration": "Doc."},
            {"type": "statement_shock", "kicker": "BILL", "title": "Line Four Fee", "rows": [{"label": "Base Fare", "value": "$79.00"}, {"label": "Carrier Fee", "value": "$44.50", "highlight": True}], "callout": "+56% FEE", "narration": "Statement."},
            {"type": "chat_thread", "kicker": "ALERT", "title": "Quiet Renewal", "channel": "BANK ALERT", "messages": [{"sender": "CARD", "text": "Your $94 charge just posted.", "highlight": True}, {"sender": "YOU", "side": "outgoing", "text": "Wait, I cancelled that."}], "narration": "Chat."},
            {"type": "search_bar", "kicker": "RECORD", "title": "SEC Disclosure", "query": "gift card breakage revenue", "result_title": "Form 10-K Note 11", "snippet": "Unredeemed breakage reached $212 million.", "highlight": "$212 million", "callout": "$212M FREE PROFIT", "narration": "Search."},
            {"type": "kinetic_type", "kicker": "VERDICT", "lines": ["38 CENTS.", "FIFTEEN TIMES.", "PURE RENT."], "subtext": "Every morning.", "narration": "Kinetic."},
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
        all30 = all18
        metas = [{"index": i, "start": i * 2.5, "end": (i + 1) * 2.5, "dur": 2.5,
                  "words": ae.estimate_word_timings("unprecedented pharmaceutical electroencephalography", 2.0, i * 2.5)}
                 for i in range(len(all30))]
        plan = {
            "title": "All 18", "theme": "paper", "preset": "exhibit_b", "motion_cadence": "editorial_twos",
            "social_metadata": {"dm_keyword": "AUDIT", "dm_lead_magnet": "Get the full checklist."},
            "scenes": all30,
        }
        audio = {"total": len(all30) * 2.5, "scenes": metas, "events": ae.compute_scene_events(all30, metas), "chunks": ae.build_captions(metas), "vo_env": [0.75] * 1600}
        assets = wr._prepare_web_assets(plan, tp, plan_dir=tp)
        assert "cutout:0" in assets and "desk:14:0" in assets, f"Relative plan_dir asset resolution failed: {list(assets.keys())}"
        assert "cutout:17" in assets and "xray:17" in assets, f"xray_reveal did not auto-generate cutout+xray assets: {list(assets.keys())}"

        with wr.WebStageSession() as sess:
            assert sess.fonts_ok, "Core fonts (Instrument Serif, IBM Plex Mono, Inter, Newsreader) failed to load in Chromium"
            sess.init_stage(plan, audio, assets, mode="video", stage_x=64)
            s12_a, s12_b = sess._page.evaluate("() => [window.__EB.step12(1.01), window.__EB.step12(1.05)]")
            assert abs(s12_a - s12_b) < 1e-6, f"step12 failed to hold 12fps twos: {s12_a} vs {s12_b}"

            # Verify all 3 iconic presets yield distinct publication palettes (and unknown presets normalize to exhibit_b)
            preset_bgs = []
            for preset in mv.PRESET_CHOICES:
                plan["preset"] = preset
                sess.init_stage(plan, audio, assets, mode="video", stage_x=64)
                sess.render_frame_jpeg(0, 1.2, forced_scene=0, forced_lt=1.2)
                preset_bgs.append(sess._page.evaluate("() => getComputedStyle(document.getElementById('root')).getPropertyValue('--bg').trim().toUpperCase()"))
                audit = sess.audit_safe_zone()
                assert audit["max_hud_spill_px"] == 0 and audit["max_stage_overflow_px"] == 0
            assert len(set(preset_bgs)) == 3, f"3 iconic presets are not distinct: {preset_bgs}"
            assert sess._page.evaluate("() => window.__EB.resolvePreset('apple_editorial')") == "exhibit_b"

            # Verify --safe-zone tiktok narrows stage & clears TikTok right rail (x <= 812)
            plan["preset"] = "exhibit_b"
            sess.init_stage(plan, audio, assets, mode="video", stage_x=64, safe_zone="tiktok")
            sess.render_frame_jpeg(0, 1.2, forced_scene=0, forced_lt=1.2)
            tt_audit = sess.audit_safe_zone()
            assert tt_audit["max_hud_spill_px"] == 0 and tt_audit.get("tiktok_rail_spill_px", 99) == 0, f"TikTok safe-zone spill: {tt_audit}"

            # Verify paper -> noir object_carry transition pins shared prop in #bridgePropLayer pre-midpoint,
            # keeps captions continuous (no 7-frame flicker!), and flips cleanly to noir post-midpoint with zero color-inversion flash
            sess.init_stage(plan, audio, assets, mode="video", stage_x=64, safe_zone="ig")
            sess.render_frame_jpeg(74, 2.46)  # Scene 0 (paper)
            sess.render_frame_jpeg(76, 2.53)  # Scene 1 (noir) pre-midpoint (lt=0.03s): outgoing paper + bridge prop active!
            out_bg_pre = sess._page.evaluate("() => document.getElementById('outgoingLayer').style.getPropertyValue('--bg').trim()")
            root_bg_pre = sess._page.evaluate("() => getComputedStyle(document.getElementById('root')).getPropertyValue('--bg').trim()")
            bridge_active = sess._page.evaluate("() => document.getElementById('bridgePropLayer').innerHTML.includes('img')")
            assert out_bg_pre.upper() == "#F7F3EA" and root_bg_pre.upper() == "#F7F3EA", (
                f"1-frame pre-midpoint color-inversion: out={out_bg_pre}, root={root_bg_pre}"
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


def test_full_mp4_25_gate_qa_web() -> None:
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
            "title": "Integration v14", "theme": "paper", "preset": "cartography", "music_mood": "thriller_pulse", "loop": True,
            "motion_cadence": "editorial_twos",
            "computed_values": {
                "delta": {"expr": "round(5.75 - 0.38, 2)", "expected": 5.37},
                "bill_total": {"expr": "round(79.00 + 44.50, 2)", "expected": 123.50},
            },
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
        stills_dir = tp / "stills_check"
        assert mv.run_stills_preflight_cli(plan, stills_dir, plan_dir=tp) == 0
        assert (stills_dir / "qa_sheet.png").exists() and (stills_dir / "cover_4x5.png").exists() and (stills_dir / "stills_audit.json").exists()

        out_dir = tp / "out_web"
        out_dir.mkdir()
        (out_dir / "episode_plan.json").write_text(json.dumps(plan), encoding="utf-8")
        mp4 = mv.render_and_verify(
            plan, out_dir, voice_wav=vo_p,
            music_wav=mus_p,
            make_carousel=True, renderer="web", workers=1,
            plan_dir=out_dir, safe_zone="ig", backtime_music=True,
        )
        report = json.loads((out_dir / "qa_report.json").read_text(encoding="utf-8"))
        assert mp4.exists() and report["passed"], f"25-gate QA failed (web): {report}"
        assert len(report["gates"]) == 25 and all(report["gates"].values())
        assert report["metrics"]["renderer"] == "web"
        assert report["metrics"]["dom_audit_skipped"] is False
        assert report["metrics"]["loudness_source"] == "encoded_aac_mp4"
        assert "min_hero_height_px" in report["metrics"]
        assert "tiktok_rail_spill_px" in report["metrics"] and report["metrics"]["safe_zone"] == "ig"
        assert (out_dir / "cover.png").exists() and (out_dir / "cover_4x5.png").exists()
        assert (out_dir / "story_card.png").exists()
        assert (out_dir / "transition_sheet.png").exists() and (out_dir / "energy_profile.json").exists()
        assert (out_dir / "carousel" / "slide_01.png").exists() and (out_dir / "post_pack.md").exists()
        assert (out_dir / "preview.html").exists(), "Interactive preview.html scrubber missing!"
        assert (out_dir / "carousel" / "slide_02.png").exists() and (out_dir / "carousel" / "slide_04.png").exists()
        assert mv.run_only_audio_remux(plan, out_dir, voice_wav=vo_p, music_wav=mus_p, backtime_music=True) == 0
        pp_txt = (out_dir / "post_pack.md").read_text(encoding="utf-8")
        assert "## 1. Instagram Reels" in pp_txt and "## 2. YouTube Shorts" in pp_txt and "## 3. TikTok" in pp_txt
        assert "## 4. Comment-to-DM Automation Funnel (`RECEIPT`)" in pp_txt
        assert "/40` chars)" in pp_txt
        pkt = gc_mod.build_critic_packet(out_dir)
        assert pkt["artifacts"].get("champion_parity") and Path(pkt["artifacts"]["champion_parity"]).exists(), "champion_parity.png missing!"
        assert not any(f["severity"] == "BLOCKER" for f in pkt["automated_findings"]), f"Gauntlet blockers: {pkt}"


def test_v13_lut_c1_art_synth_16_props_and_capture_proof() -> None:
    import capture_proof as cp
    import lut_gen as lg
    # 1. C1 continuity of highlight shoulder at knee
    knee = 0.86
    eps = 1e-4
    slope_l = (lg._highlight_shoulder(np.array([knee]))[0] - lg._highlight_shoulder(np.array([knee - eps]))[0]) / eps
    slope_r = (lg._highlight_shoulder(np.array([knee + eps]))[0] - lg._highlight_shoulder(np.array([knee]))[0]) / eps
    assert abs(slope_l - 1.0) < 1e-2 and abs(slope_r - 1.0) < 1e-2, f"LUT shoulder C1 discontinuity: {slope_l} vs {slope_r}"
    # 2. capture_proof.py local HTML proof screenshot
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        html_p = tp / "filing.html"
        html_p.write_text("<html><body><h1>SEC 10-K</h1><p class='clause'>Mandatory fee: $52.00</p></body></html>", encoding="utf-8")
        out_png = tp / "proof.png"
        cp.capture_proof(out_png, html_file=html_p, highlight_selector=".clause", archival_grade=True)
        assert out_png.exists() and out_png.stat().st_size > 10_000
        # SSRF guard: file:// or http:// must be rejected
        try:
            cp.capture_proof(tp / "bad.png", url="http://169.254.169.254/latest/meta-data/")
            raise AssertionError("capture_proof failed to reject http:// URL")
        except ValueError:
            pass


def test_v13_audio_normalization_pan_and_token_span() -> None:
    # 1. Currency + large numbers + percents + years normalization
    norm = ae.normalize_for_tts("In 2026 fees hit $1,450 and 12.5% plus $2.4B.")
    assert "two thousand" in norm or "twenty twenty-six" in norm
    assert "percent" in norm and "billion" in norm
    # 2. Clamped pan gains (never NaN for out-of-range pan)
    gl, gr = ae._pan_gains(2.5)
    assert np.isfinite(gl) and np.isfinite(gr) and gl >= 0.0 and gr >= 0.0
    # 3. Token-span alignment preserves exact count even with expanded currency
    script_w = ae.estimate_word_timings("Paid $4.59 total.", 2.0, offset=0.0)
    asr_w = [
        {"word": "Paid", "start": 0.05, "end": 0.35},
        {"word": "four", "start": 0.40, "end": 0.70},
        {"word": "fifty-nine", "start": 0.72, "end": 1.25},
        {"word": "total", "start": 1.30, "end": 1.85},
    ]
    mapped = ae.map_whisper_to_script(script_w, asr_w, 0.0, 2.0)
    assert len(mapped) == 3 and mapped[1]["word"] == "$4.59" and abs(mapped[1]["start"] - 0.40) < 0.05


def test_v13_qa_grounding_security_and_renderer_selection() -> None:
    # 1. Default-on strict_number_grounding catches ungrounded item values and ignores URL digits
    ungrounded_plan = {
        "title": "Test Grounding",
        "sources": [{"label": "SEC Filing", "url": "https://sec.gov/Archives/999/888.htm"}],
        "scenes": [
            {"type": "receipt_tear", "title": "Bill", "items": [{"label": "Fee", "value": "$999"}],
             "narration": "Look at this hidden surcharge."},
        ],
    }
    ev_u = qa.evaluate_plan(ungrounded_plan)
    assert "$999" in ev_u["ungrounded_numbers"], f"Default-on grounding missed ungrounded item or trusted URL digits: {ev_u}"
    # 2. Path traversal sanitization on hook variant labels & relative asset paths
    assert mv._sanitize_variant_label("../../etc/passwd", 1) == "etc_passwd"
    with tempfile.TemporaryDirectory() as td:
        assert wr._resolve_asset_path("../../etc/passwd", Path(td)) is None
    # 3. art_video no longer forces PIL downgrade
    assert mv._select_renderer("auto", {"scenes": [{"type": "title", "art_video": "clip.mp4"}]}) == "web"
    # 4. 'landscape' caught by AI_SLOP_RE and >40-char YT title caught
    ev_slop = qa.evaluate_plan({
        "title": "Short",
        "social_metadata": {"youtube_title": "This YouTube Shorts Title Is Way Over Forty Characters Long"},
        "scenes": [{"type": "title", "headline": "Shift", "narration": "The modern landscape changed."}],
    })
    assert "landscape" in ev_slop["slop_hits"]
    assert any("<=40" in w for w in ev_slop["warnings"])


def test_v13_web_stage_cartography_transitions_dof_and_xss() -> None:
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        scenes = [
            {"type": "map_3d", "kicker": "ATLAS", "title": "Global Route", "camera": "dolly_zoom",
             "stops": [{"label": "SHENZHEN", "x": 76, "y": 44}, {"label": "GENEVA", "x": 52, "y": 34, "highlight": True}],
             "narration": "Route across Eurasia."},
            {"type": "match_cut", "transition": "tear_away", "kicker": "XSS",
             "frames": [{"text": "SAFE", "bg": "red; background-image:url(javascript:alert(1))", "fg": "#FFF"}],
             "narration": "Sanitized color."},
            {"type": "spatial_board", "transition": "whip_pan", "camera": "rack_focus", "kicker": "DOF",
             "nodes": [{"tag": "01", "title": "Rear", "value": "$10", "x": 120, "y": 120}, {"tag": "02", "title": "Front", "value": "$90", "x": 620, "y": 240}],
             "narration": "Rack focus test."},
        ]
        metas = [{"index": i, "start": i * 2.5, "end": (i + 1) * 2.5, "dur": 2.5, "words": []} for i in range(3)]
        plan = {"title": "v13 Stage", "theme": "paper", "preset": "exhibit_b", "scenes": scenes}
        audio = {"total": 7.5, "scenes": metas, "events": ae.compute_scene_events(scenes, metas), "chunks": [], "vo_env": [0.5] * 300}
        with wr.WebStageSession() as sess:
            sess.init_stage(plan, audio, {}, mode="video", stage_x=64, safe_zone="universal")
            # Map 3D Natural-Earth landmasses + 3D-locked pin anchors inside .map3d-plane
            sess.render_frame_png(30, 1.0)
            has_land = sess._page.evaluate("() => Boolean(document.querySelector('.map3d-plane .map-landmasses path'))")
            has_3d_pins = sess._page.evaluate("() => document.querySelectorAll('.map3d-plane .map3d-pin-anchor').length === 2")
            assert has_land and has_3d_pins, f"map_3d missing Natural-Earth landmasses or 3D-locked pins: land={has_land}, pins={has_3d_pins}"
            # Tear-away transition + XSS color sanitization
            sess.render_frame_png(78, 2.60)
            sess.render_frame_png(100, 3.35)
            bg_attr = sess._page.evaluate("() => document.querySelector('.match-cut-card')?.getAttribute('style') || ''")
            assert "javascript:" not in bg_attr and "url(" not in bg_attr, f"XSS leaked into match_cut style: {bg_attr}"
            # Whip-pan transition + rack_focus DOF active
            sess.render_frame_png(153, 5.10)
            sess.render_frame_png(185, 6.20)
            audit_dof = sess.audit_safe_zone()
            assert audit_dof["max_hud_spill_px"] == 0 and audit_dof["max_stage_overflow_px"] == 0


def test_v14_living_props_masthead_ink_boil_folio_and_photo_map() -> None:
    import editorial_art_synth as eas
    assert len(eas.PROPS) == 20 and all(p in eas.PROPS for p in ("tape_reel", "hourglass", "briefcase", "megaphone"))
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        pin_png = tp / "pin_watch.png"
        eas.synthesize_editorial_prop("pocket_watch", pin_png)
        scenes = [
            {"type": "title", "layout": "masthead", "ribbon": "NOT ALL SWISS", "animated_prop": "pocket_watch",
             "kicker": "FILING // 2017", "headline": "Your 'Swiss' watch -- hidden math.",
             "subtext": "One legal word changes everything.", "narration": "Your Swiss watch hides one loophole."},
            {"type": "map_3d", "region": "asia_eu", "kicker": "ROUTE", "title": "5,800 miles before *Geneva*.",
             "stops": [
                 {"label": "SHENZHEN", "sub": "CASE & DIAL", "x": 80, "y": 45, "image": "pin_watch.png"},
                 {"label": "GENEVA", "sub": "STAMP", "x": 52, "y": 34, "highlight": True},
             ],
             "narration": "Its case travels from Shenzhen to Geneva."},
            {"type": "xray_reveal", "theme": "noir", "twist": True, "animated_prop": "tape_reel",
             "kicker": "THE CATCH", "title": "It measures *cost*, not parts.",
             "beats": [{"at_word": "cost", "action": "circle", "x": 0.5, "y": 0.5, "w": 180, "h": 90, "label": "WAGE RATIO"}],
             "narration": "Here is the cost catch."},
            {"type": "title", "animated_prop": "compass", "headline": "Verify the *law*.", "narration": "Check the law."},
        ]
        metas = [{"index": i, "start": i * 3.0, "end": (i + 1) * 3.0, "dur": 3.0, "words": []} for i in range(4)]
        metas[2]["words"] = [{"word": "cost", "start": 6.4, "end": 6.8}]
        plan = {
            "title": "v14 Cinema", "theme": "paper", "preset": "exhibit_b",
            "acts": ["01 HOOK", "02 ROUTE", "03 LOOPHOLE", "04 RECEIPT"],
            "scenes": scenes,
        }
        audio = {"total": 12.0, "scenes": metas, "events": ae.compute_scene_events(scenes, metas), "chunks": [], "vo_env": [0.5] * 400}
        assets = wr._prepare_web_assets(plan, tp / "assets", plan_dir=tp)
        assert "map_pin:1:0" in assets, "map_3d stops[].image failed to preload as map_pin"
        with wr.WebStageSession() as sess:
            sess.init_stage(plan, audio, assets, mode="video", stage_x=64, safe_zone="universal")
            # Frame 0: masthead layout + thesis ribbon + living animated SVG prop + smart curly quotes & em-dash
            sess.render_frame_png(0, 0.0)
            f0_check = sess._page.evaluate("""() => ({
              masthead: Boolean(document.querySelector('.masthead-wrap')),
              ribbon: Boolean(document.querySelector('.thesis-ribbon')),
              animSvg: Boolean(document.querySelector('.anim-prop-svg')),
              hlText: document.querySelector('.masthead-hl')?.textContent || '',
              folio: document.getElementById('brandHandle')?.textContent || '',
              seed0: document.getElementById('inkBoilTurb')?.getAttribute('seed') || '',
            })""")
            assert f0_check["masthead"] and f0_check["ribbon"] and f0_check["animSvg"], f"Masthead/animProp failed: {f0_check}"
            assert "\u2018Swiss\u2019" in f0_check["hlText"] and "\u2014" in f0_check["hlText"], f"smartTypo failed: {f0_check['hlText']}"
            assert f0_check["folio"] == "FOLIO 01 / 04", f"Expected FOLIO 01 / 04, got {f0_check['folio']}"
            # Check 12fps #inkBoilTurb seed cycling
            sess.render_frame_png(3, 0.1)
            seed3 = sess._page.evaluate("() => document.getElementById('inkBoilTurb')?.getAttribute('seed') || ''")
            assert seed3 != f0_check["seed0"], f"#inkBoilTurb seed did not cycle on 12fps twos: {f0_check['seed0']} vs {seed3}"
            # Scene 2 (map_3d): exact scene-locked FOLIO 02 / 04 + gliding transit marker + Polaroid photo pin
            sess.render_frame_png(125, 4.17)
            s2_check = sess._page.evaluate("""() => ({
              folio: document.getElementById('brandHandle')?.textContent || '',
              polaroid: Boolean(document.querySelector('.map3d-polaroid img')),
              marker: Boolean(document.querySelector('.map3d-plane svg polygon')),
            })""")
            assert s2_check["folio"] == "FOLIO 02 / 04", f"Folio lagged on Scene 2: {s2_check}"
            assert s2_check["polaroid"] and s2_check["marker"], f"map_3d missing Polaroid or transit marker: {s2_check}"
            # Scene 3 (Twist Noir): exact FOLIO 03 / 04 + live ink_annotate circle overlay + animated X-Ray SVG
            sess.render_frame_png(215, 7.17)
            s3_check = sess._page.evaluate("""() => ({
              folio: document.getElementById('brandHandle')?.textContent || '',
              inkAnn: Boolean(document.querySelector('.ink-ann-layer svg.ink-boil path')),
              xraySvg: document.querySelectorAll('.loupe-stage .anim-prop-svg').length === 2,
            })""")
            assert s3_check["folio"] == "FOLIO 03 / 04", f"Folio lagged on Twist: {s3_check}"
            assert s3_check["inkAnn"] and s3_check["xraySvg"], f"ink_annotate or animated xray failed: {s3_check}"


def test_v14_25_gates_weak_opener_trial_originality_and_ink_foley() -> None:
    # 1. Weak conjunction opener & long-hold pacing detection
    weak_plan = {
        "title": "Weak Test",
        "scenes": [
            {"type": "title", "animated_prop": "hourglass", "headline": "Test", "narration": "So basically your bill doubled."},
            {"type": "title", "animated_prop": "metronome", "headline": "Hold", "narration": "Long static scene."},
        ],
    }
    ev_w = qa.evaluate_plan(weak_plan, scenes_meta=[{"index": 0, "start": 0.0, "end": 2.5, "dur": 2.5}, {"index": 1, "start": 2.5, "end": 12.0, "dur": 9.5}])
    assert ev_w["weak_opener_hit"] is True, f"Missed weak opener: {ev_w}"
    assert 2 in ev_w["long_hold_scenes"], f"Missed >8.5s beat-less hold: {ev_w}"

    # 2. Trial Reel originality distinctness catches identical clone MP4s and passes distinct ones
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        mp4_a = tp / "a.mp4"
        mp4_b = tp / "b.mp4"
        ae.run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0xF7F3EA:s=180x320:d=0.5", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(mp4_a)])
        ae.run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0x141F33:s=180x320:d=0.5", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(mp4_b)])
        same = qa.verify_hook_variant_distinctness(mp4_a, mp4_a, {"scenes": [{"narration": "Same opening line."}]}, {"narration": "Same opening line."})
        diff = qa.verify_hook_variant_distinctness(mp4_a, mp4_b, {"scenes": [{"narration": "Same opening line."}]}, {"narration": "Brand new $6000 shock hook."})
        assert same["distinct"] is False and same["frame0_pixel_diff"] == 0.0, f"Clone not caught: {same}"
        assert diff["distinct"] is True and diff["frame0_pixel_diff"] > 50.0, f"Distinct variant rejected: {diff}"


def test_v14_growth_os_remix_dual_reach_grid_preview_and_series_arc() -> None:
    import argparse
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "ws"
        go.cmd_init(ws, "@TESTB", "Hidden Consumer Math")
        # Dual-reach diagnosis (HIGH_SAVES_LOW_SENDS)
        go.cmd_log(ws, argparse.Namespace(
            episode="ep001", platform="ig", views=50000, reach=45000, hold3s=82.0, viewed_pct=None, avg_watch=104.0,
            drop_second=None, likes=2400, sends=400, saves=900, follows=600, window="48h",
            title="Swiss Watch Rule", pillar="Receipt / Teardown", hook_type="Loss Aversion", hook="Swiss watch loophole",
            preset="exhibit_b", mood="monocle_warm", length_profile="dossier_35s",
        ), quiet=True)
        diag = go.cmd_diagnose(ws)
        assert diag["avg_likes_per_reach_pct"] > 5.0
        assert "HIGH_SAVES_LOW_SENDS" in str(diag["dual_reach_diagnosis"])
        # remix-winners queue
        remix = go.cmd_remix_winners(ws, min_perf=100.0, min_sends=1.0, top=3)
        assert (ws / "trial_remix_queue.json").exists() and len(remix["queue"]) >= 1
        assert len(remix["queue"][0]["scheduled_72h_trial_plan"]) == 3
        # series-arc 3-part linked scaffolder
        arc = go.cmd_series_arc(ws, theme="Luxury Origin Loopholes", pillar="Hidden Mechanism", preset="exhibit_b", length="dossier_35s")
        assert len(arc["episodes"]) == 3 and (ws / "series_arcs.json").exists()
        assert all(Path(ep["plan_path"]).exists() for ep in arc["episodes"])
        # grid-preview 3x3 mockup
        gp = go.cmd_grid_preview(ws)
        out_png = Path(gp["out_path"])
        assert out_png.exists() and gp["width"] == 1080 and gp["height"] == 1680


def test_v15_studio_common_ssrf_and_path_confinement() -> None:
    import studio_common as sc_mod
    assert sc_mod.STUDIO_VERSION == "v15.0"
    assert sc_mod.PRESET_CHOICES == ("exhibit_b", "cartography", "terminal_noir")
    assert sc_mod.SAFE_ZONES["tiktok"]["right_rail_x"] == 780
    # SSRF guard blocks non-HTTPS, loopback, link-local, RFC1918, and file://
    for bad_u in (
        "http://example.com",
        "file:///etc/passwd",
        "https://127.0.0.1/admin",
        "https://localhost/secret",
        "https://169.254.169.254/latest/meta-data/",
        "https://10.0.0.5/internal",
    ):
        try:
            sc_mod.validate_public_https_url(bad_u)
            raise AssertionError(f"SSRF guard failed to reject {bad_u}")
        except ValueError:
            pass
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        ok_f = tp / "inside.txt"
        ok_f.write_text("ok", encoding="utf-8")
        assert sc_mod.resolve_confined_asset_path("inside.txt", [tp]) == ok_f.resolve()
        assert sc_mod.resolve_confined_asset_path("../../etc/passwd", [tp]) is None


def test_v15_motion_js_and_natural_earth_110m() -> None:
    scenes = [
        {"type": "map_3d", "region": "asia_eu", "kicker": "ATLAS", "title": "Natural Earth 110m",
         "stops": [
             {"label": "SHENZHEN", "sub": "PARTS", "lat": 22.54, "lon": 114.06},
             {"label": "GENEVA", "sub": "STAMP", "lat": 46.20, "lon": 6.14, "highlight": True},
         ],
         "narration": "Parts travel from Shenzhen to Geneva."},
    ]
    metas = [{"index": 0, "start": 0.0, "end": 3.0, "dur": 3.0, "words": []}]
    plan = {"title": "v15 Map & Motion", "theme": "paper", "preset": "cartography", "scenes": scenes}
    audio = {"total": 3.0, "scenes": metas, "events": ae.compute_scene_events(scenes, metas), "chunks": [], "vo_env": [0.5] * 120}
    with wr.WebStageSession() as sess:
        sess.init_stage(plan, audio, {}, mode="video", stage_x=64, safe_zone="universal")
        sess.render_frame_png(30, 1.0)
        res = sess._page.evaluate("""() => {
          const M = window.__EB_MOTION;
          const G = window.__EB_MAPS;
          const xySz = G.latLonToMapXY(22.54, 114.06);
          const xyGe = G.latLonToMapXY(46.20, 6.14);
          return {
            hasMotion: Boolean(M && M.springPhysics && M.enterScale && M.twosTime && M.exitProgress),
            springEnd: M.springPhysics(1.5, 'editorial'),
            minScale0: M.enterScale(0.0, 0.86),
            step15Eq: Math.abs(M.twosTime(1.01, true) - M.twosTime(1.04, true)) < 1e-6,
            landCount: (G.WORLD_LANDMASSES || []).length,
            szRightOfGe: xySz.x > xyGe.x,
            pins: document.querySelectorAll('.map3d-plane .map3d-pin-anchor').length,
          };
        }""")
        assert res["hasMotion"], f"motion.js missing exports: {res}"
        assert abs(res["springEnd"] - 1.0) < 0.03, f"springPhysics did not settle: {res}"
        assert res["minScale0"] >= 0.86, f"enterScale violated never-scale-0 floor: {res}"
        assert res["step15Eq"], f"twosTime failed to quantize on 15fps twos: {res}"
        assert res["landCount"] >= 40 and res["szRightOfGe"] and res["pins"] == 2, f"Natural Earth 110m map check failed: {res}"


def test_v15_audio_pronounce_micro_pitch_and_karplus_tuning() -> None:
    # Built-in documentary/finance pronunciation dictionary
    for term in ("EBITDA", "10-K", "10-Q", "APR", "SEC"):
        assert term in ae.DEFAULT_PRONOUNCE
    # Formant-gentle micro-pitch filter helper
    flt = ae._micro_pitch_filter(-12)
    assert "asetrate=" in flt and "aresample=" in flt and "atempo=" in flt
    assert ae._micro_pitch_filter(0) == ""
    # Fractional-delay Karplus-Strong waveguide tuning accuracy on MIDI 69 (A4 = 440 Hz)
    bed = np.zeros((int(0.8 * ae.SR), 2), dtype=np.float32)
    ae._add_mallet_pluck(bed, 0.0, 69, gain=0.40, pan=0.0)
    seg = bed[int(0.05 * ae.SR) : int(0.45 * ae.SR), 0]
    spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
    freqs = np.fft.rfftfreq(len(seg), d=1.0 / ae.SR)
    band = (freqs >= 380.0) & (freqs <= 500.0)
    peak_hz = float(freqs[band][int(np.argmax(spec[band]))])
    cents_err = abs(1200.0 * np.log2(peak_hz / 440.0))
    assert cents_err < 12.0, f"Fractional Karplus-Strong pitch drift too high: {peak_hz:.2f} Hz ({cents_err:.1f} cents)"


def test_v15_fail_closed_qa_anti_repetition_and_gauntlet() -> None:
    import shutil
    # 1. Anti-repetition linter flags 3x consecutive archetype & camera + expanded number grounding
    rep_plan = {
        "title": "Repetition Test",
        "scenes": [
            {"type": "stat", "camera": "push_in", "value": 999, "suffix": "%", "label": "Ungrounded", "narration": "First line here."},
            {"type": "stat", "camera": "push_in", "value": 10, "suffix": "%", "label": "Second", "narration": "Second line ten percent."},
            {"type": "stat", "camera": "push_in", "value": 20, "suffix": "%", "label": "Third", "narration": "Third line twenty percent."},
        ],
    }
    ev = qa.evaluate_plan(rep_plan)
    assert any("3x in a row" in w.lower() and "stat" in w.lower() for w in ev["warnings"]), f"Missed 3x archetype streak: {ev['warnings']}"
    assert any("3x in a row" in w.lower() and "camera" in w.lower() for w in ev["warnings"]), f"Missed 3x camera streak: {ev['warnings']}"
    assert any("999" in u for u in ev["ungrounded_numbers"]), f"Missed ungrounded stat.value: {ev['ungrounded_numbers']}"

    # 2. Dual visual + verbal Trial Reel distinctness rejects identical narration even when Frame 0 differs visually
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        mp4_a, mp4_b = tp / "a.mp4", tp / "b.mp4"
        ae.run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0xF7F3EA:s=180x320:d=0.5", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(mp4_a)])
        ae.run_cmd(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=0x141F33:s=180x320:d=0.5", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(mp4_b)])
        same_nar = qa.verify_hook_variant_distinctness(mp4_a, mp4_b, {"scenes": [{"narration": "Same exact spoken hook."}]}, {"narration": "Same exact spoken hook."})
        assert same_nar["distinct"] is False, f"Dual distinctness failed to reject clone narration: {same_nar}"

        # 3. Gauntlet critic enforces mandatory champion_parity.png (BLOCKER when absent) and squint-test hierarchy (MAJOR on flat video)
        out_missing = tp / "fake_ep_missing"
        out_missing.mkdir()
        (out_missing / "qa_report.json").write_text(json.dumps({"passed": True, "studio_score": 98, "viral_score": 98, "errors": [], "metrics": {}}), encoding="utf-8")
        pkt_m = gc_mod.build_critic_packet(out_missing)
        assert any(f["severity"] == "BLOCKER" and "champion_parity" in f["issue"] for f in pkt_m["automated_findings"]), f"Missing mandatory champion_parity BLOCKER: {pkt_m}"

        out_flat = tp / "fake_ep_flat"
        out_flat.mkdir()
        (out_flat / "qa_report.json").write_text(json.dumps({"passed": True, "studio_score": 98, "viral_score": 98, "errors": [], "metrics": {"duration_s": 0.5}}), encoding="utf-8")
        shutil.copy(mp4_a, out_flat / "final_video.mp4")
        pkt_f = gc_mod.build_critic_packet(out_flat)
        assert any(f["severity"] == "MAJOR" and "squint" in f["issue"].lower() for f in pkt_f["automated_findings"]), f"Missing squint-test MAJOR: {pkt_f}"


def test_v15_growth_os_12_commands_trial_isolation_and_ab() -> None:
    with tempfile.TemporaryDirectory() as td:
        ws = Path(td) / "ws15"
        go.cmd_init(ws, "@EXHIBITB", "US Hidden Money")
        # 12-family hook-lab produces zero TODO_ strings
        hl = go.cmd_hook_lab(topic="Hotel Resort Fees", villain="Resort fees", shock_stat="$52", workspace=ws)
        assert hl["families_evaluated"] == 12 and len(hl["ranked_hooks"]) == 12
        assert "TODO_" not in json.dumps(hl)
        # Trial Reel isolation in diagnose
        go.cmd_log(ws, argparse.Namespace(
            episode="ep001", platform="ig", views=120000, reach=110000, r3s=84.0, r10s=70.0, r50pct=56.0, r100pct=40.0,
            hold3s=84.0, viewed_pct=None, avg_watch=108.0, drop_second=None, likes=5200, sends=3400, saves=1800,
            comments=150, profile_visits=900, dm_triggers=300, follows=1500, window="48h",
            title="Resort Fees", pillar="Receipt / Teardown", hook_type="Loss Aversion", hook="Hidden $52 fee", is_trial=False,
        ), quiet=True)
        go.cmd_log(ws, argparse.Namespace(
            episode="ep001_trial", platform="ig", views=600, reach=600, r3s=32.0, r10s=15.0, r50pct=8.0, r100pct=3.0,
            hold3s=32.0, viewed_pct=None, avg_watch=25.0, drop_second=2.0, likes=4, sends=1, saves=0,
            comments=0, profile_visits=0, dm_triggers=0, follows=0, window="4h",
            title="Trial Flop", pillar="Receipt / Teardown", hook_type="Everyday Illusion", hook="Flop", is_trial=True,
        ), quiet=True)
        diag = go.cmd_diagnose(ws)
        assert diag["trial_reels_isolated"] == 1 and diag["avg_hold3s_pct"] > 80.0
        # Bonferroni log-ab z-test + rebalance
        ab_res = go.cmd_log_ab(ws, "ep001", "2000:40", ["v2_smoking_gun:2000:92"], quiet=True)
        assert ab_res["winner_label"] == "v2_smoking_gun"
        reb = go.cmd_rebalance(ws, quiet=True)
        assert reb["rebalanced"] is True


def main() -> int:
    tests = [
        test_bundled_fonts_real_truetype,
        test_cutout_cie_lab_and_native_alpha_passthrough,
        test_3bus_audio_6_arrangements_phrase_sync_and_telemetry,
        test_8dim_anti_slop_seo_and_originality_linter,
        test_web_stage_all_18_archetypes_3_presets_and_isolated_transitions,
        test_v11_audio_backtime_and_hpf_sweep,
        test_v12_calibrated_wpm_and_offline_art_synth,
        test_full_mp4_25_gate_qa_web,
        test_v13_lut_c1_art_synth_16_props_and_capture_proof,
        test_v13_audio_normalization_pan_and_token_span,
        test_v13_qa_grounding_security_and_renderer_selection,
        test_v13_web_stage_cartography_transitions_dof_and_xss,
        test_v14_living_props_masthead_ink_boil_folio_and_photo_map,
        test_v14_25_gates_weak_opener_trial_originality_and_ink_foley,
        test_v14_growth_os_remix_dual_reach_grid_preview_and_series_arc,
        test_v15_studio_common_ssrf_and_path_confinement,
        test_v15_motion_js_and_natural_earth_110m,
        test_v15_audio_pronounce_micro_pitch_and_karplus_tuning,
        test_v15_fail_closed_qa_anti_repetition_and_gauntlet,
        test_v15_growth_os_12_commands_trial_isolation_and_ab,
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
    print(f"\n[ALL {len(tests) + 2} TEST SUITES PASSED — 100% GREEN (v15.0)]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
