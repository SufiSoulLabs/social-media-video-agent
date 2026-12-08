#!/usr/bin/env python3
"""Top-0.1% local 1080x1920 30fps faceless editorial reel & carousel studio (Exhibit B Apex Cinema v15.0).

Orchestrates audio_engine (3-bus + waveform-exact WordBoundary + optional kokoro-onnx/faster-whisper +
6 documentary scores + 16 recorded CC0 Foley WAVs + room reverb + vocal-pocket multiband ducking),
web_renderer (Chromium/Chrome HTML5/SVG/CSS-3D 18-archetype stage + motion.js damped spring physics +
Natural Earth 110m cartography + JPEG Q95 / lossless PNG pipe + native art_video + 33^3 LUTs + preview.html),
and qa_engine (8-dim anti-slop/SEO linter + fail-closed broadcast gates + Klik Anim p10 motion energy +
3-segment SSIM + encoded AAC loudness + packaging QA + Trial Reel originality distinctness) to turn
episode_plan.json into:
- final_video.mp4 (1080x1920, 30fps CFR, BT.709, -14 LUFS, 0px HUD spill, 0px stage overflow, 0 text collisions)
- cover.png (9:16), cover_4x5.png (symmetric 4:5 Profile Grid cover), story_card.png (9:16 IG Story card)
- carousel/slide_01..0N.png (1080x1350 Slide-2 Resurface 4:5 companion carousel w/ Cover + Closer)
- preview.html (interactive frame scrubber + IG/TikTok/YT safe-zone HUD overlay)
- captions.srt, qa_sheet.png, transition_sheet.png, energy_profile.json, qa_report.json, post_pack.md
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from studio_common import (
    PRESET_CHOICES as _PRESET_CHOICES_TUPLE,
    REQUIRED_FONTS_9 as REQUIRED_FONTS,
    STUDIO_VERSION,
    default_history_path,
    find_chromium_executable,
    locked_append_jsonl,
)

ASSETS = Path(__file__).resolve().parent.parent / "assets"
WEB_STAGE_HTML = Path(__file__).resolve().parent.parent / "web_stage" / "stage.html"
PRESET_CHOICES = list(_PRESET_CHOICES_TUPLE)

REQUIRED_FOLEY_WAVS = (
    "foley/box_thud.wav", "foley/cardboard_tap.wav", "foley/detent_click.wav",
    "foley/dossier_slide.wav", "foley/heavy_ink_stamp.wav", "foley/highlighter_swipe.wav",
    "foley/ink_stamp_soft.wav", "foley/mechanical_click.wav", "foley/paper_flip_crisp.wav",
    "foley/paper_flip_soft.wav", "foley/paper_tick.wav", "foley/pen_underline.wav",
    "foley/pencil_notch.wav", "foley/receipt_feed_zip.wav", "foley/sub_boom.wav",
    "foley/whip_whoosh.wav",
)

SANS_FONT_CANDIDATES = (
    ASSETS / "Inter-Variable.ttf",
    Path("/usr/share/fonts/truetype/inter-vf/InterVariable.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
)


def _doctor_find_chromium() -> tuple[bool, str]:
    if importlib.util.find_spec("playwright") is None:
        return False, "playwright package not installed"
    if not WEB_STAGE_HTML.exists():
        return False, f"missing {WEB_STAGE_HTML}"
    exe = find_chromium_executable()
    if exe:
        return True, exe
    return False, "chromium/chrome executable missing"


def run_doctor() -> int:
    """Verify ffmpeg, Python packages, Chrome/Chromium web stage, all 9 bundled fonts, 16 CC0 Foley WAVs, and CC0 instruments."""
    checks: list[tuple[str, bool, str]] = []
    for bin_name in ("ffmpeg", "ffprobe"):
        ok = shutil.which(bin_name) is not None
        checks.append((f"binary:{bin_name}", ok, "sudo apt-get install -y ffmpeg"))
    for mod in ("numpy", "PIL", "edge_tts", "playwright"):
        ok = importlib.util.find_spec(mod) is not None
        hint = "pip install -q numpy pillow edge-tts playwright"
        checks.append((f"python:{mod}", ok, hint))
    web_ok, web_detail = _doctor_find_chromium()
    checks.append(("renderer:chromium_web_stage", web_ok, f"playwright install chromium ({web_detail})"))

    pil_font = None
    if importlib.util.find_spec("PIL") is not None:
        from PIL import ImageFont as _IF
        pil_font = _IF

    def _font_valid(p: Path) -> bool:
        if not (p.exists() and p.stat().st_size > 10_000):
            return False
        if pil_font is None:
            return True
        try:
            return pil_font.truetype(str(p), 32).getlength("EXHIBIT B") > 50
        except Exception:
            return False

    for rel in REQUIRED_FONTS:
        p = ASSETS / rel
        checks.append((f"font:{rel}", _font_valid(p), f"Missing or corrupt font: {p}"))

    sans_hit = next((p for p in SANS_FONT_CANDIDATES if _font_valid(p)), None)
    checks.append(("font:sans_truetype", sans_hit is not None, "Install Inter-Variable.ttf in assets/"))

    for rel in (*REQUIRED_FOLEY_WAVS, "inst/piano_c4.wav", "inst/bass_d1.wav", "inst/dark_room_ir.wav"):
        p = ASSETS / rel
        checks.append((f"asset:{rel}", p.exists() and p.stat().st_size > 1024, f"Missing {p}"))

    opt_cli = {
        "yt-dlp": shutil.which("yt-dlp") is not None,
        "kokoro_onnx": importlib.util.find_spec("kokoro_onnx") is not None,
        "faster_whisper": importlib.util.find_spec("faster_whisper") is not None,
    }
    failed = [c for c in checks if not c[1]]
    report = {
        "healthy": len(failed) == 0,
        "version": STUDIO_VERSION,
        "passed": len(checks) - len(failed),
        "total": len(checks),
        "web_renderer_binary": web_detail if web_ok else None,
        "sans_font_resolved": str(sans_hit) if sans_hit else None,
        "optional_cli_tools": opt_cli,
        "missing": [{"check": c[0], "fix": c[2]} for c in failed],
    }
    print(json.dumps(report, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__" and "--doctor" in sys.argv:
    raise SystemExit(run_doctor())

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from audio_engine import (
    SR,
    apply_pronounce,
    build_captions,
    estimate_word_timings,
    fmt_srt,
    map_whisper_to_script,
    normalize_for_tts,
    resolve_voice,
    split_sentences,
    split_sentences_with_pauses,
    synthesize_audio,
)
from qa_engine import (
    _measure_mp4_loudness,
    compute_episode_fingerprint,
    evaluate_plan,
    verify_hook_variant_distinctness,
    verify_render,
)
from visual_primitives import FPS, H, W, load_cutout_plate
from web_renderer import is_web_renderer_available, render_hook_variant_web, render_stills_preflight, render_web_episode


def _save_qa_sheet(qa_thumbs: list[tuple[float, Image.Image]], out_path: Path) -> None:
    """Save full-episode contact sheet (all scenes + IG/TT UI safe-zone guides on Frame 0)."""
    n = max(1, len(qa_thumbs))
    cols = 3
    rows = max(1, math.ceil(n / cols))
    sheet = Image.new("RGB", (cols * 360 + (cols + 1) * 16, rows * 640 + (rows + 1) * 16), (16, 18, 24))
    sdraw = ImageDraw.Draw(sheet)
    for i, (ts, im) in enumerate(qa_thumbs):
        r, c = divmod(i, cols)
        sx, sy = 16 + c * 376, 16 + r * 656
        sheet.paste(im, (sx, sy))
        # Safe-zone stage box drawn 2px outside content edges so glyphs stay crisp
        sdraw.rectangle([sx + 19, sy + 47, sx + 298, sy + 460], outline=(56, 189, 248), width=1)
        if i == 0:
            # 4:5 Profile Grid crop lines (amber) + right IG/TT action rail & bottom UI deadzone (crimson)
            sdraw.line([(sx, sy + 95), (sx + 360, sy + 95)], fill=(245, 158, 11), width=1)
            sdraw.line([(sx, sy + 545), (sx + 360, sy + 545)], fill=(245, 158, 11), width=1)
            sdraw.rectangle([sx + 306, sy + 260, sx + 356, sy + 540], outline=(239, 68, 68), width=1)
            sdraw.rectangle([sx + 8, sy + 476, sx + 300, sy + 632], outline=(239, 68, 68), width=1)
        sdraw.rectangle([sx + 8, sy + 8, sx + 128, sy + 34], fill=(0, 0, 0))
        lbl = "FRAME 0" if i == 0 else f"t = {ts:05.2f}s"
        sdraw.text((sx + 16, sy + 14), lbl, fill=(255, 255, 255))
    sheet.save(out_path)


def _save_transition_sheet(trans_thumbs: list[tuple[str, Image.Image]], out_path: Path) -> None:
    """Save ±3f cut-boundary contact sheet (3 columns per cut) for Gauntlet Critic seam checks."""
    if not trans_thumbs:
        sheet = Image.new("RGB", (302, 120), (16, 18, 24))
        ImageDraw.Draw(sheet).text((16, 50), "SINGLE SCENE (NO CUTS)", fill=(255, 255, 255))
        sheet.save(out_path)
        return
    cols = 3
    rows = max(1, math.ceil(len(trans_thumbs) / cols))
    tw, th = trans_thumbs[0][1].size
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * 12, rows * th + (rows + 1) * 12), (16, 18, 24))
    sdraw = ImageDraw.Draw(sheet)
    for i, (lbl, im) in enumerate(trans_thumbs):
        r, c = divmod(i, cols)
        sx, sy = 12 + c * (tw + 12), 12 + r * (th + 12)
        sheet.paste(im, (sx, sy))
        sdraw.rectangle([sx + 6, sy + 6, sx + 114, sy + 30], fill=(0, 0, 0))
        sdraw.text((sx + 12, sy + 11), lbl, fill=(255, 255, 255))
    sheet.save(out_path)


def _select_renderer(pref: str = "web", plan: dict | None = None) -> str:
    web_ok, detail = is_web_renderer_available()
    if not web_ok:
        raise RuntimeError(f"Chromium web_stage renderer is unavailable ({detail}). Install playwright + chromium.")
    return "web"


def _render_single_pass(
    plan: dict, audio: dict, out_dir: Path, renderer_name: str,
    make_carousel: bool, clean_video: bool, workers: int | None = None,
    body_out_mp4: Path | None = None,
    plan_dir: Path | None = None,
    safe_zone: str = "ig",
    capture_format: str = "jpeg",
) -> dict:
    return render_web_episode(
        plan, audio, out_dir, make_carousel=make_carousel, clean_video=clean_video,
        workers=workers, body_out_mp4=body_out_mp4, plan_dir=plan_dir, safe_zone=safe_zone,
        capture_format=capture_format,
    )


def _sanitize_variant_label(raw: object, idx: int) -> str:
    clean = re.sub(r"[^a-z0-9_-]+", "_", str(raw or "").strip().lower()).strip("_-")
    return clean[:32] or f"v{idx}"


def render_and_verify(
    plan: dict, out_dir: Path, voice_wav: Path | None = None,
    music_wav: Path | None = None,
    make_carousel: bool = True, clean_video: bool = False,
    hook_variants: bool = False, renderer: str = "auto", workers: int | None = None,
    plan_dir: Path | None = None, safe_zone: str = "ig", backtime_music: bool = False,
    capture_format: str = "jpeg",
) -> Path:
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("ffmpeg/ffprobe not found. Install with: sudo apt-get install -y ffmpeg")

    chosen_renderer = _select_renderer(renderer, plan)
    audio = synthesize_audio(
        plan, out_dir, voice_wav=voice_wav, music_wav=music_wav, backtime_music=backtime_music
    )
    want_fast_body = bool(
        hook_variants and plan.get("hook_variants") and chosen_renderer == "web"
        and len(plan.get("scenes", [])) >= 2 and voice_wav is None
    )
    body_cache_mp4 = (out_dir / "_tmp" / "body_s1_to_N.mp4") if want_fast_body else None
    if body_cache_mp4 is not None:
        body_cache_mp4.parent.mkdir(parents=True, exist_ok=True)

    res = _render_single_pass(
        plan, audio, out_dir, chosen_renderer, make_carousel=make_carousel,
        clean_video=clean_video, workers=workers, body_out_mp4=body_cache_mp4,
        plan_dir=plan_dir, safe_zone=safe_zone, capture_format=capture_format,
    )

    out_mp4 = out_dir / "final_video.mp4"
    cover_path = out_dir / "cover.png"
    cover_4x5_path = out_dir / "cover_4x5.png"
    story_card_path = out_dir / "story_card.png"
    _save_qa_sheet(res["qa_thumbs"], out_dir / "qa_sheet.png")
    _save_transition_sheet(res.get("trans_thumbs") or [], out_dir / "transition_sheet.png")

    skip_tail_s = (
        min(1.6, max(0.9, float(plan.get("end_card_dur_s", 1.25))))
        if str(plan.get("ending", "seamless_loop")).lower() == "stamp_card" else 0.0
    )
    plan_eval = evaluate_plan(plan, scenes_meta=audio["scenes"], plan_dir=plan_dir)
    qa_report = verify_render(
        out_mp4, audio, res["cut_stds"], res["qa_stds"], plan_eval,
        right_zone_stds=res["right_stds"], bottom_zone_stds=res["bottom_stds"],
        dom_audit=res["dom_audit"], skip_tail_freeze_s=skip_tail_s, safe_zone=safe_zone,
    )
    qa_report["metrics"]["renderer"] = chosen_renderer
    qa_report["metrics"]["capture_format"] = res.get("capture_format", capture_format)
    if res.get("render_fps"):
        qa_report["metrics"]["render_fps"] = res["render_fps"]
    qa_report["plan_sha256"] = hashlib.sha256(json.dumps(plan, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    (out_dir / "energy_profile.json").write_text(json.dumps(qa_report.get("energy_profile") or {}, indent=2), encoding="utf-8")
    (out_dir / "qa_report.json").write_text(json.dumps(qa_report, indent=2), encoding="utf-8")

    if not qa_report["passed"]:
        raise RuntimeError(f"QA Gates FAILED: {qa_report['errors']} (see {out_dir / 'qa_report.json'})")

    # Optional A/B Trial Reel hook variants (10x fast Scene-0-only splice when Scene-0 timing matches within 0.35s)
    variant_info: list[dict] = []
    if hook_variants and plan.get("hook_variants"):
        if voice_wav is not None:
            print("[WARN] --hook-variants uses neural TTS + full render because --voice-wav matches control narration only.")
        _SHARED_VARIANT_KEYS = ("narration", "theme", "pause_after_s", "speed", "pitch_hz")
        ctrl_s0_dur = float(audio["scenes"][0]["dur"]) if audio.get("scenes") else 0.0
        used_labels: set[str] = set()
        for vi, hv in enumerate(plan["hook_variants"][:3], 1):
            v_label = _sanitize_variant_label(hv.get("label") or hv.get("id") or f"v{vi}", vi)
            while v_label in used_labels:
                v_label = f"{v_label}_{vi}"
            used_labels.add(v_label)

            v_plan = dict(plan)
            # Never let control cover_title / cover_kicker overwrite the variant's own Scene-0 cover!
            v_plan.pop("cover_title", None)
            v_plan.pop("cover_kicker", None)
            v_scenes = [dict(s) for s in plan["scenes"]]
            src_hv = hv["scene0"] if isinstance(hv.get("scene0"), dict) else hv
            hv_clean = {k: v for k, v in src_hv.items() if k not in ("label", "id", "scene0")}
            ctrl_type = str(v_scenes[0].get("type", "title")).lower()
            var_type = str(hv_clean.get("type", ctrl_type)).lower()
            if var_type != ctrl_type:
                base_s0 = {k: v_scenes[0][k] for k in _SHARED_VARIANT_KEYS if k in v_scenes[0]}
                v_scenes[0] = {**base_s0, **hv_clean}
            else:
                v_scenes[0] = {**v_scenes[0], **hv_clean}
            v_plan["scenes"] = v_scenes
            v_dir = out_dir / f"_variant_{v_label}"
            v_dir.mkdir(parents=True, exist_ok=True)
            v_audio = synthesize_audio(
                v_plan, v_dir, voice_wav=None, music_wav=music_wav, backtime_music=backtime_music
            )
            v_mp4 = out_dir / f"final_video_hook_{v_label}.mp4"
            v_cov = out_dir / f"cover_4x5_hook_{v_label}.png"
            v_s0_dur = float(v_audio["scenes"][0]["dur"]) if v_audio.get("scenes") else 0.0
            can_fast_splice = (
                chosen_renderer == "web"
                and voice_wav is None
                and body_cache_mp4 is not None
                and body_cache_mp4.exists()
                and abs(v_s0_dur - ctrl_s0_dur) <= 0.35
            )
            if can_fast_splice:
                v_res = render_hook_variant_web(
                    v_plan, v_audio, body_cache_mp4, v_mp4, v_cov, res,
                    plan_dir=plan_dir, safe_zone=safe_zone, capture_format=capture_format,
                )
            else:
                v_res = _render_single_pass(
                    v_plan, v_audio, v_dir, chosen_renderer, make_carousel=False,
                    clean_video=False, workers=workers, plan_dir=plan_dir, safe_zone=safe_zone,
                    capture_format=capture_format,
                )
                shutil.move(str(v_dir / "final_video.mp4"), str(v_mp4))
                shutil.move(str(v_dir / "cover_4x5.png"), str(v_cov))
            distinct_res = verify_hook_variant_distinctness(out_mp4, v_mp4, plan, v_scenes[0])
            v_qa = verify_render(
                v_mp4, v_audio, v_res["cut_stds"], v_res["qa_stds"],
                evaluate_plan(v_plan, scenes_meta=v_audio["scenes"], plan_dir=plan_dir),
                right_zone_stds=v_res["right_stds"], bottom_zone_stds=v_res["bottom_stds"],
                dom_audit=v_res["dom_audit"], skip_tail_freeze_s=skip_tail_s, safe_zone=safe_zone,
                trial_originality_ok=bool(distinct_res.get("distinct", True)),
            )
            v_qa["metrics"]["trial_frame0_pixel_diff"] = distinct_res.get("frame0_pixel_diff")
            v_qa["metrics"]["trial_narration_distinct"] = distinct_res.get("narration_distinct")
            shutil.rmtree(v_dir, ignore_errors=True)
            if not v_qa["passed"]:
                (out_dir / f"qa_report_hook_{v_label}.json").write_text(json.dumps(v_qa, indent=2), encoding="utf-8")
                v_mp4.unlink(missing_ok=True)
                v_cov.unlink(missing_ok=True)
                print(f"[WARN] Hook variant '{v_label}' FAILED QA and was quarantined (removed broken MP4): {v_qa['errors']}")
                continue
            h_disp = str(v_scenes[0].get("headline") or v_scenes[0].get("title") or "")
            if not h_disp and var_type == "match_cut":
                f0 = (v_scenes[0].get("frames") or v_scenes[0].get("cards") or [""])[0]
                h_disp = f0.get("text", "") if isinstance(f0, dict) else str(f0)
            elif not h_disp and var_type in ("kinetic_type", "type_slam"):
                l0 = (v_scenes[0].get("lines") or [""])[0]
                h_disp = l0.get("text", "") if isinstance(l0, dict) else str(l0)
            variant_info.append({
                "label": v_label, "video": v_mp4.name, "cover": v_cov.name,
                "headline": h_disp,
                "frame0_pixel_diff": distinct_res.get("frame0_pixel_diff"),
                "passed": v_qa["passed"], "lufs": v_qa["metrics"]["lufs"],
                "errors": v_qa.get("errors") or [],
            })

    meta = plan.get("social_metadata", {}) or {}
    tags = " ".join(plan_eval["clean_tags"])
    warns = qa_report["warnings"]
    warn_block = ("\n## QA & Viral Scorecard Warnings\n" + "\n".join(f"- {w}" for w in warns) + "\n") if warns else ""
    srcs = plan.get("sources", [])
    src_block = ("\n## Verified Sources\n" + "\n".join(f"- {s.get('label', 'Source')}: {s.get('url', '')}" for s in srcs) + "\n") if srcs else ""
    m = qa_report["metrics"]
    bd = qa_report.get("viral_breakdown") or {}
    bd_s = " | ".join(f"{k}: `{v}`" for k, v in bd.items()) if bd else ""
    car_note = f" | **Carousel:** `{out_dir / 'carousel'}` ({len(res['carousel_paths'])} slides, 1080×1350 w/ Cover & Closer)" if res["carousel_paths"] else ""
    prev_note = f" | **Preview Scrubber:** `{out_dir / 'preview.html'}`" if (out_dir / "preview.html").exists() else ""
    send_persona = meta.get("send_persona") or "Friend / partner / coworker who pays for this every week"
    story_teaser = meta.get("story_teaser") or "New Exhibit B dossier just dropped — look at slide 1 before you pay this again ↑"
    search_kw = meta.get("search_keyword") or plan.get("title", "")
    ep_num = plan.get("series_episode_num")
    part_next = plan.get("part_next_teaser") or meta.get("part_next_teaser") or ""
    series_note = f" | **Series:** `Ep. {ep_num}`" + (f" → Next: *{part_next}*" if part_next else "") if ep_num else ""
    yt_title_raw = str(meta.get("youtube_title") or plan.get("title", "")).strip()
    yt_title_40 = yt_title_raw if len(yt_title_raw) <= 40 else (yt_title_raw[:37].rstrip() + "...")
    tt_caption = str(meta.get("tiktok_caption") or meta.get("instagram_caption") or "").strip()
    tt_debate = str(meta.get("tiktok_debate_comment") or meta.get("pinned_comment") or "").strip()
    dm_keyword = str(meta.get("dm_keyword") or "").strip().upper()
    dm_magnet = str(meta.get("dm_lead_magnet") or "We'll DM you the verified checklist & primary sources.").strip()
    dm_block = (
        f"\n## 4. Comment-to-DM Automation Funnel (`{dm_keyword}`)\n"
        f"- **Trigger Keyword:** `{dm_keyword}` (also displayed on Carousel Closer Slide)\n"
        f"- **Pinned / Caption CTA:** Comment **`{dm_keyword}`** and I'll send you the exact breakdown & checklist.\n"
        f"- **Instant Auto-DM Reply:** *\"Here's the verified {plan.get('title', 'Exhibit B')} breakdown + checklist: {dm_magnet} — reply with the next everyday fee you want audited.\"*\n"
    ) if dm_keyword else ""

    var_block = ""
    if variant_info:
        rows = "\n".join(
            f"| `{v['label']}` | `{v['video']}` | `{v['cover']}` | {v['headline']} | `PASS` ({v['lufs']} LUFS) |"
            for v in variant_info
        )
        var_block = (
            "\n## Trial Reel Hook Variants (Test at T+0h → Promote Winner at T+4h)\n"
            "> **Winner Rule:** Promote the variant with highest **`3s Hold % × Sends/Reach %`** to Main Grid, then run `growth_ops.py remix-winners` on top performers.\n\n"
            "| Variant | Video File | 4:5 Cover | Frame-0 Headline | QA |\n|---|---|---|---|---|\n"
            f"| `control` | `{out_mp4.name}` | `{cover_4x5_path.name}` | {plan['scenes'][0].get('headline', '')} | `PASS` ({m['lufs']} LUFS) |\n"
            f"{rows}\n"
        )

    n_gates = len(qa_report["gates"])
    (out_dir / "post_pack.md").write_text(
        f"# {plan.get('title', 'Episode')}\n\n"
        f"- **Master Video:** `{out_mp4}` ({m['duration_s']:.2f}s, {m['size_mb']:.2f} MB, renderer=`{chosen_renderer}`, safe_zone=`{m.get('safe_zone', safe_zone)}`, {m['engine']}/{m['voice']}, {m['lufs']} LUFS, LRA {m['lra']} LU, TP {m['true_peak_dbtp']} dBTP, 3.2Mbps SSIM `{m.get('social_3mbps_ssim')}`, HUD Spill `{m.get('max_hud_spill_px')}px`, TikTok Rail Spill `{m.get('tiktok_rail_spill_px', 0)}px`, Stage Overflow `{m.get('max_stage_overflow_px')}px`, Hero Min `{m.get('min_hero_height_px')}px`, Contrast `{m.get('frame0_contrast_ratio')}:1`)\n"
        f"- **Scores:** Studio `{qa_report['studio_score']}/100` ({n_gates}/{n_gates} Gates Passed) | Viral Readiness `{qa_report['viral_score']}/100` ({bd_s}) | Alignment: `{m.get('alignment_source')}` | FK Grade: `{plan_eval.get('fk_grade_level')}` | Beat Stdev: `{m.get('beat_interval_stdev_s')}s`{series_note}\n"
        f"- **Launch Assets:** 9:16 `{cover_path}` | 4:5 Profile Grid `{cover_4x5_path}` | 9:16 Story Card `{story_card_path}` | **SRT:** `{out_dir / 'captions.srt'}` | **QA:** `{out_dir / 'qa_sheet.png'}` | **Transitions:** `{out_dir / 'transition_sheet.png'}` | **Energy:** `{out_dir / 'energy_profile.json'}`{prev_note}{car_note}\n"
        f"- **Primary Search Query:** `{search_kw}` | **Target DM-Send Persona:** {send_persona}\n"
        f"{warn_block}{var_block}\n"
        f"## 48-Hour 3-Platform Viral Launch Sequence (IG Reels + YT Shorts + TikTok)\n"
        f"1. **T+0h (Native Upload — Zero Watermarks):** Upload `final_video.mp4` (+ verified `final_video_hook_*.mp4`) natively to **Instagram Trial Reels**, **YouTube Shorts**, and **TikTok**.\n"
        f"2. **T+2m (Comment + Story Velocity):** Post the platform-native **Pinned Comment** below AND share `story_card.png` to IG Story / Broadcast Channel with: *\"{story_teaser}\"*\n"
        f"3. **T+4h (Trial Winner Promotion):** Promote the highest `3s Hold % × Sends/Reach %` Trial Reel variant to Main IG Grid with matching `cover_4x5*.png`.\n"
        f"4. **T+24h (9× Save + Slide-2 Resurface Multiplier):** Publish `carousel/slide_01..0N.png` (Cover → **Slide-2 Resurface Hook** → Evidence → Save/DM Closer) to **Instagram Feed** & **TikTok Photo Mode**.\n"
        f"5. **T+48h (Closed-Loop Growth):** Log Insights via `growth_ops.py log` (with `--likes` & `--drop-second`), inspect bottlenecks via `growth_ops.py diagnose`, and queue 72h Trial Reel remixes via `growth_ops.py remix-winners`.\n\n"
        f"## 1. Instagram Reels (Google-Search Indexed + Sends/Reach Engine)\n"
        f"- **Feed Fold (first 125 chars):** {plan_eval['ig_fold_preview']}\n"
        f"- **DM-Send Trigger:** Target *{send_persona}* — frame caption as something worth forwarding to one specific person.\n"
        f"- **T+24h Carousel Cue:** Repost `carousel/` 24 hours later (Slide 2 acts as an independent IG Resurface scroll-stopper).\n\n"
        f"{meta.get('instagram_caption', '')}\n\n{tags}\n\n"
        f"- **SEO Alt-Text:** `{meta.get('alt_text') or plan.get('title', 'Editorial motion essay')}`\n\n"
        f"## 2. YouTube Shorts (<=40-Char Mobile SEO Title + Search Intent)\n"
        f"- **Mobile-Safe Title (`{len(yt_title_40)}/40` chars):** **{yt_title_40}**\n"
        f"- **Search Query Target:** `{search_kw}`\n\n"
        f"{meta.get('youtube_description', '')}\n\n{tags}\n\n"
        f"- **Pinned Binge Comment:** > {meta.get('pinned_comment', '')}\n\n"
        f"## 3. TikTok (Search-Intent Caption + Debate Hook)\n"
        f"- **Safe-Zone Telemetry:** `--safe-zone {m.get('safe_zone', safe_zone)}` | TikTok right-rail spill: `{m.get('tiktok_rail_spill_px', 0)}px`\n"
        f"- **Searchable Keyword Caption:**\n\n"
        f"{tt_caption}\n\n{tags}\n\n"
        f"- **TikTok Debate / Comment Trigger:** > {tt_debate}\n"
        f"{dm_block}"
        f"{src_block}",
        encoding="utf-8",
    )

    locked_append_jsonl(default_history_path(), {
        "title": plan.get("title", ""), "theme": str(plan.get("theme", "paper")),
        "preset": str(plan.get("preset", "exhibit_b")),
        "voice": m["voice"], "mood": plan.get("music_mood", "warm"),
        "types": [s.get("type") for s in plan["scenes"]],
        "fingerprint": sorted(compute_episode_fingerprint(plan)),
        "viral_score": qa_report["viral_score"],
    })
    shutil.rmtree(out_dir / "_tmp", ignore_errors=True)
    for w in warns:
        print(f"[WARN] {w}")
    print(f"[OK] {out_mp4.name} ({m['duration_s']:.2f}s, {m['size_mb']:.2f} MB, renderer={chosen_renderer}, {m['lufs']} LUFS, studio={qa_report['studio_score']}/100, viral={qa_report['viral_score']}/100)")
    return out_mp4


def run_stills_preflight_cli(plan: dict, out_dir: Path, plan_dir: Path | None = None, safe_zone: str = "ig") -> int:
    """Instant ~3-5s visual pre-flight without video encoding: renders qa_sheet.png, cover_4x5.png & stills_audit.json."""
    out_dir.mkdir(parents=True, exist_ok=True)
    ev = evaluate_plan(plan, plan_dir=plan_dir)
    res = render_stills_preflight(plan, None, out_dir, plan_dir=plan_dir, safe_zone=safe_zone)
    _save_qa_sheet(res["qa_thumbs"], out_dir / "qa_sheet.png")
    da = res["dom_audit"]
    payload = {
        "mode": "stills_preflight",
        "elapsed_s": res["elapsed_s"],
        "frames_sampled": res["frames_sampled"],
        "qa_sheet": str(out_dir / "qa_sheet.png"),
        "cover_4x5": res["cover_4x5"],
        "viral_score": ev["viral_score"],
        "estimated_duration_s": ev.get("estimated_duration_s"),
        "warnings": ev.get("warnings") or [],
        "dom_audit": da,
    }
    (out_dir / "stills_audit.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(json.dumps(payload, indent=2))
    ok = (
        int(da.get("max_hud_spill_px", 0)) == 0
        and int(da.get("max_stage_overflow_px", 0)) == 0
        and int(da.get("max_text_collisions", 0)) == 0
        and int(da.get("max_broken_images", 0)) == 0
        and float(da.get("min_scene_contrast_ratio", 10.0)) >= 4.5
        and bool(da.get("fonts_loaded", True))
    )
    return 0 if ok else 1


def run_only_audio_remux(
    plan: dict, out_dir: Path, voice_wav: Path | None = None,
    music_wav: Path | None = None, backtime_music: bool = False,
) -> int:
    """Fast <5s audio-only re-synthesis & verified stream-copy (-c:v copy) remux onto existing final_video.mp4."""
    t0 = time.monotonic()
    out_mp4 = out_dir / "final_video.mp4"
    if not out_mp4.exists():
        raise FileNotFoundError(f"--only-audio requires an existing {out_mp4} to remux.")

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "json", str(out_mp4)],
        check=True, capture_output=True, text=True,
    )
    vid_dur = float((json.loads(probe.stdout).get("streams") or [{}])[0].get("duration", 0.0))

    audio = synthesize_audio(
        plan, out_dir, voice_wav=voice_wav, music_wav=music_wav, backtime_music=backtime_music
    )
    new_dur = float(audio["total"])
    dur_drift = abs(new_dur - vid_dur)
    if vid_dur > 0.1 and dur_drift > 0.15:
        shutil.rmtree(out_dir / "_tmp", ignore_errors=True)
        err_payload = {
            "mode": "only_audio_remux",
            "passed": False,
            "error": f"Duration mismatch ({new_dur:.2f}s audio vs {vid_dur:.2f}s video, drift={dur_drift:.2f}s > 0.15s); re-render video instead of --only-audio.",
        }
        print(json.dumps(err_payload, indent=2))
        return 1

    remux_tmp = out_dir / "_tmp" / "remuxed.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(out_mp4), "-i", str(audio["master"]),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR),
            "-shortest", "-movflags", "+faststart", str(remux_tmp),
        ],
        check=True, capture_output=True,
    )
    loud_aac_raw = _measure_mp4_loudness(remux_tmp)
    loud_source = "encoded_aac_mp4" if loud_aac_raw else "master_wav_fallback"
    loud_aac = loud_aac_raw or audio["loudness"]
    integ = audio["integrity"]
    lufs = float(loud_aac.get("lufs", -99.0))
    tp = float(loud_aac.get("true_peak_dbtp", loud_aac.get("true_peak", -1.0)))
    lra = float(loud_aac.get("lra", 0.0))
    lufs_ok = (-16.2 <= lufs <= -11.8) and (tp <= -0.3) and (lra <= 10.5)
    edge_db = integ.get("loop_edge_max_dbfs")
    twist_db = integ.get("twist_silence_dbfs")
    loop_ok = (edge_db is None) or (float(edge_db) <= -26.0)
    twist_ok = (twist_db is None) or (float(twist_db) <= -32.0)
    voice_ok = bool(audio.get("voice_consistent", True)) and ("espeak" not in str(audio.get("engine", "")).lower())
    passed = bool(lufs_ok and loop_ok and twist_ok and voice_ok)

    if passed:
        os.replace(remux_tmp, out_mp4)
        qa_p = out_dir / "qa_report.json"
        if qa_p.exists():
            try:
                qr = json.loads(qa_p.read_text(encoding="utf-8"))
                qr.setdefault("metrics", {}).update({
                    "lufs": round(lufs, 2),
                    "true_peak_dbtp": round(tp, 2),
                    "lra": round(lra, 2),
                    "loop_edge_max_dbfs": edge_db,
                    "twist_silence_dbfs": twist_db,
                    "engine": audio["engine"],
                    "voice": audio["voice"],
                    "voice_consistent": bool(audio.get("voice_consistent", True)),
                    "loudness_source": loud_source,
                })
                gates = qr.setdefault("gates", {})
                gates["loudness_lufs_and_tp"] = lufs_ok
                gates["audio_loop_seam_clean"] = loop_ok
                gates["twist_pre_silence_clean"] = twist_ok
                gates["voice_consistent_no_fallback"] = voice_ok
                if gates:
                    qr["passed"] = all(bool(v) for v in gates.values())
                    qr["studio_score"] = round(100 * sum(1 for v in gates.values() if v) / len(gates))
                    qr["errors"] = [k for k, v in gates.items() if not v]
                qa_p.write_text(json.dumps(qr, indent=2), encoding="utf-8")
            except Exception:
                pass
    shutil.rmtree(out_dir / "_tmp", ignore_errors=True)
    summary = {
        "mode": "only_audio_remux",
        "elapsed_s": round(max(0.01, time.monotonic() - t0), 2),
        "video": str(out_mp4),
        "duration_s": round(new_dur, 2),
        "duration_drift_s": round(dur_drift, 3),
        "engine": audio["engine"],
        "voice": audio["voice"],
        "lufs": round(lufs, 2),
        "true_peak_dbtp": round(tp, 2),
        "lra": round(lra, 2),
        "loudness_source": loud_source,
        "loop_edge_max_dbfs": edge_db,
        "twist_silence_dbfs": twist_db,
        "passed": passed,
    }
    print(json.dumps(summary, indent=2))
    return 0 if passed else 1


def self_test() -> None:
    """Fast deterministic self-check covering audio alignment, CIE-Lab cutout, 8-dim QA linter, and Chromium availability."""
    import tempfile
    assert resolve_voice("documentary_male") == "en-US-AndrewMultilingualNeural"
    assert apply_pronounce("Use API and SQL.", {"API": "A P I"}) == "Use A P I and SQL."
    assert split_sentences("First. Second! Third | Fourth?") == ["First.", "Second!", "Third", "Fourth?"]
    assert split_sentences_with_pauses("Wait. [pause:0.4] Now look.") == [("Wait.", 0.4), ("Now look.", None)]
    ws = estimate_word_timings("Roughly thirty-four percent of viewers", 2.0)
    chs = build_captions([{"words": ws}])
    assert len(chs) >= 2 and all(len(c["text"]) <= 30 for c in chs)
    mapped = map_whisper_to_script(
        estimate_word_timings("won twenty-three percent more", 2.0, offset=10.0),
        [{"word": "1", "start": 10.1, "end": 10.4}, {"word": ".23%", "start": 10.4, "end": 11.4}, {"word": "more", "start": 11.5, "end": 11.9}],
        10.0, 12.0,
    )
    assert [w["word"] for w in mapped] == ["won", "twenty-three", "percent", "more"] and mapped[-1]["start"] == 11.5
    assert fmt_srt(65.432) == "00:01:05,432"

    ev = evaluate_plan(
        {"theme": "paper", "social_metadata": {
            "instagram_caption": "Save this and follow for more tips " + "x" * 110,
            "hashtags": ["#fyp", "#a", "#b", "#c", "#d", "#e", "#f"],
        }, "scenes": [{"headline": "So one two three four five six seven eight nine ten eleven",
                       "narration": "Let's delve into the dark truth tapestry. Thanks for watching."}]},
        scenes_meta=[{"index": 0, "start": 0.0, "end": 4.2, "dur": 4.2}, {"index": 1, "start": 4.2, "end": 62.2, "dur": 8.0}],
    )
    assert ev["clean_tags"] == ["#a", "#b", "#c", "#d", "#e"] and ev["ig_fold_preview"].endswith("... more")
    assert ev["viral_score"] < 65 and len(ev["slop_hits"]) >= 2 and "search_seo_and_dm_reflex" in ev["breakdown"]

    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        prop_im = Image.new("RGB", (400, 300), "#F7F3EA")
        pd = ImageDraw.Draw(prop_im)
        pd.ellipse([100, 50, 300, 250], fill="#C62828")
        pd.ellipse([160, 110, 240, 190], fill="#F7F3EA")
        prop_p = tp / "prop.png"
        prop_im.save(prop_p)
        cut, _ = load_cutout_plate(str(prop_p), 300, 240)
        assert cut.mode == "RGBA" and cut.getpixel((0, 0))[3] == 0
        assert cut.getpixel((cut.width // 2, cut.height // 2))[3] > 235

    web_ok, detail = is_web_renderer_available()
    assert web_ok, f"Chromium web_stage unavailable: {detail}"
    print(f"[self-test {STUDIO_VERSION}] AUDIO ALIGNMENT + CIE-LAB CUTOUT + 8-DIM VIRAL LINTER + CHROMIUM WEB_STAGE OK")


def main() -> int:
    ap = argparse.ArgumentParser(description=f"Build top-0.1% 9:16 faceless editorial reel + Slide-2 Resurface 4:5 carousel + Story card + preview.html ({STUDIO_VERSION}).")
    ap.add_argument("plan_json", nargs="?", type=Path)
    ap.add_argument("out_dir", nargs="?", type=Path)
    ap.add_argument("--voice-wav", type=Path, default=None, help="Optional human/external voiceover WAV.")
    ap.add_argument("--music-wav", type=Path, default=None, help="Optional custom/licensed music bed WAV/MP3.")
    ap.add_argument("--backtime", action="store_true", help="Back-time --music-wav so its final climax/button aligns to the exact episode end.")
    ap.add_argument("--renderer", default="web", choices=["auto", "web"], help="Visual renderer backend (Chromium web_stage).")
    ap.add_argument("--capture-format", default="jpeg", choices=["jpeg", "png"], help="CDP video pipe format for web_stage (default: jpeg Q95 high-throughput; png for lossless archival).")
    ap.add_argument("--safe-zone", default="ig", choices=["ig", "universal", "tiktok", "yt"], help="UI safe-zone profile (default: ig; use universal/tiktok to clear TikTok right rail).")
    ap.add_argument("--platform-pack", action="store_true", help="Emit complete 3-platform pack: IG master + covers/carousel/story + TikTok/YT-safe final_video_tiktok.mp4.")
    ap.add_argument("--preset", default=None, choices=PRESET_CHOICES, help="Optional visual preset override.")
    ap.add_argument("--workers", type=int, default=None, help="Optional Chromium worker count override.")
    ap.add_argument("--preview", action="store_true", help="Render Scene 1 only for rapid hook check.")
    ap.add_argument("--stills", action="store_true", help="Instant ~4s visual pre-flight: render qa_sheet.png + cover_4x5.png + DOM audit without MP4 encoding.")
    ap.add_argument("--only-audio", action="store_true", help="Fast <5s audio re-synthesis + verified stream-copy (-c:v copy) remux onto existing final_video.mp4.")
    ap.add_argument("--lint-only", action="store_true", help="Run instant 8-dimension Anti-Slop, Search SEO & Viral Scorecard without rendering.")
    ap.add_argument("--no-carousel", action="store_true", help="Skip 1080x1350 companion carousel generation.")
    ap.add_argument("--clean-video", action="store_true", help="Also export captionless final_video_clean.mp4.")
    ap.add_argument("--hook-variants", action="store_true", help="Render & verify A/B hook_variants[] + covers for Trial Reels.")
    ap.add_argument("--doctor", action="store_true", help="Verify environment binaries, Chrome/Chromium, Python deps, all 9 fonts, and audio assets.")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.doctor:
        return run_doctor()
    if args.self_test:
        self_test()
        return 0
    if not args.plan_json:
        ap.error("Provide plan_json (and out_dir unless --lint-only), --doctor, or --self-test.")
    plan_path = args.plan_json.resolve()
    plan_dir = plan_path.parent
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if args.preset:
        plan["preset"] = args.preset
    if args.lint_only:
        ev = evaluate_plan(plan, plan_dir=plan_dir)
        print(json.dumps(ev, indent=2))
        return 0 if ev["viral_score"] >= 75 and not ev["math_errors"] else 1
    if not args.out_dir:
        ap.error("Provide out_dir.")
    args.out_dir.mkdir(parents=True, exist_ok=True)
    if args.stills:
        return run_stills_preflight_cli(plan, args.out_dir.resolve(), plan_dir=plan_dir, safe_zone=args.safe_zone)
    if args.only_audio:
        return run_only_audio_remux(
            plan, args.out_dir.resolve(),
            voice_wav=args.voice_wav.resolve() if args.voice_wav else None,
            music_wav=args.music_wav.resolve() if args.music_wav else None,
            backtime_music=args.backtime,
        )
    if args.preview:
        plan = {**plan, "scenes": plan["scenes"][:1]}
    out_resolved = args.out_dir.resolve()
    render_and_verify(
        plan, out_resolved,
        voice_wav=args.voice_wav.resolve() if args.voice_wav else None,
        music_wav=args.music_wav.resolve() if args.music_wav else None,
        make_carousel=not args.no_carousel,
        clean_video=args.clean_video,
        hook_variants=args.hook_variants,
        renderer=args.renderer,
        workers=args.workers,
        plan_dir=plan_dir,
        safe_zone=args.safe_zone,
        backtime_music=args.backtime,
        capture_format=args.capture_format,
    )
    if args.platform_pack and args.safe_zone not in ("universal", "tiktok"):
        tt_tmp = out_resolved / "_platform_tiktok"
        tt_tmp.mkdir(parents=True, exist_ok=True)
        try:
            render_and_verify(
                plan, tt_tmp,
                voice_wav=args.voice_wav.resolve() if args.voice_wav else None,
                music_wav=args.music_wav.resolve() if args.music_wav else None,
                make_carousel=False,
                clean_video=False,
                hook_variants=False,
                renderer=args.renderer,
                workers=args.workers,
                plan_dir=plan_dir,
                safe_zone="universal",
                backtime_music=args.backtime,
                capture_format=args.capture_format,
            )
            shutil.move(str(tt_tmp / "final_video.mp4"), str(out_resolved / "final_video_tiktok.mp4"))
            print(f"[OK] Platform Pack: exported TikTok/YT-safe {out_resolved / 'final_video_tiktok.mp4'}")
        finally:
            shutil.rmtree(tt_tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
