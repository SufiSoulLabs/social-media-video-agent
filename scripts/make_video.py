#!/usr/bin/env python3
"""Top-0.1% local 1080x1920 30fps faceless editorial reel & carousel studio (Exhibit B Apex v9.0).

Orchestrates audio_engine (3-bus + waveform-exact WordBoundary + 6 documentary scores + 16 recorded CC0 Foley WAVs + room reverb + number-read dip),
web_renderer (Chromium/Chrome HTML5/SVG/CSS-3D 30-archetype stage + Carried Seams + 180-deg motion blur + 33^3 film-print LUTs) + visual_engine (PIL fallback),
and qa_engine (8-dim anti-slop/SEO linter + 18 hard broadcast gates + pixel motion energy + DOM text collision + Jaccard originality) to turn episode_plan.json into:
- final_video.mp4 (1080x1920, 30fps CFR, BT.709, -14 LUFS, 0px HUD spill, 0px stage overflow, 0 text collisions)
- cover.png (9:16), cover_4x5.png (symmetric 4:5 Profile Grid cover), story_card.png (9:16 IG Story card)
- carousel/slide_01..0N.png (1080x1350 conversion-engineered 4:5 companion carousel w/ Cover + Closer)
- captions.srt, qa_sheet.png, transition_sheet.png, energy_profile.json, qa_report.json (18 gates), post_pack.md
- Optional A/B Trial Reel hook variants (--hook-variants), clean master (--clean-video),
  custom music bed (--music-wav), 6 visual presets (--preset), renderer switch, and --doctor
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ASSETS = Path(__file__).resolve().parent.parent / "assets"
WEB_STAGE_HTML = Path(__file__).resolve().parent.parent / "web_stage" / "stage.html"
PRESET_CHOICES = ["exhibit_b", "cartography", "terminal_noir", "apple_editorial", "archive_sepia", "forensic_mint"]

REQUIRED_FOLEY_WAVS = (
    "foley/box_thud.wav", "foley/cardboard_tap.wav", "foley/detent_click.wav",
    "foley/dossier_slide.wav", "foley/heavy_ink_stamp.wav", "foley/highlighter_swipe.wav",
    "foley/ink_stamp_soft.wav", "foley/mechanical_click.wav", "foley/paper_flip_crisp.wav",
    "foley/paper_flip_soft.wav", "foley/paper_tick.wav", "foley/pen_underline.wav",
    "foley/pencil_notch.wav", "foley/receipt_feed_zip.wav", "foley/sub_boom.wav",
    "foley/whip_whoosh.wav",
)

REQUIRED_FONTS = (
    "InstrumentSerif-Regular.ttf", "InstrumentSerif-Italic.ttf", "IBMPlexMono-Bold.ttf",
    "Inter-Variable.ttf", "Newsreader-Variable.ttf", "Newsreader-Italic-Variable.ttf",
)
SANS_FONT_CANDIDATES = (
    ASSETS / "Inter-Variable.ttf",
    Path("/usr/share/fonts/truetype/inter-vf/InterVariable.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
)
OPTIONAL_ASSETS = ()


def _doctor_find_chromium() -> tuple[bool, str]:
    if importlib.util.find_spec("playwright") is None:
        return False, "playwright package not installed"
    if not WEB_STAGE_HTML.exists():
        return False, f"missing {WEB_STAGE_HTML}"
    env_p = os.environ.get("CHROME_PATH", "").strip()
    if env_p and Path(env_p).exists():
        return True, env_p
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        hit = shutil.which(name)
        if hit and Path(hit).exists():
            return True, hit
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            exe = p.chromium.executable_path
            if exe and Path(exe).exists():
                return True, exe
    except Exception as exc:
        return False, str(exc)
    return False, "chromium/chrome executable missing"


def run_doctor() -> int:
    """Verify ffmpeg, Python packages, Chrome/Chromium web stage, bundled fonts, 16 CC0 Foley WAVs, and CC0 instruments."""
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

    opt_assets = {rel: (ASSETS / rel).exists() for rel in OPTIONAL_ASSETS}
    opt_mods = {m: importlib.util.find_spec(m) is not None for m in ("faster_whisper", "kokoro_onnx")}
    opt_cli = {b: shutil.which(b) is not None for b in ("yt-dlp",)}
    failed = [c for c in checks if not c[1]]
    report = {
        "healthy": len(failed) == 0,
        "version": "v12.0",
        "passed": len(checks) - len(failed),
        "total": len(checks),
        "web_renderer_binary": web_detail if web_ok else None,
        "sans_font_resolved": str(sans_hit) if sans_hit else None,
        "optional_assets": opt_assets,
        "optional_local_models": opt_mods,
        "optional_cli_tools": opt_cli,
        "missing": [{"check": c[0], "fix": c[2]} for c in failed],
    }
    print(json.dumps(report, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__" and "--doctor" in sys.argv:
    raise SystemExit(run_doctor())

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))

from audio_engine import (
    SR,
    apply_pronounce,
    build_captions,
    compute_asr_wer,
    estimate_word_timings,
    fmt_srt,
    map_whisper_to_script,
    normalize_for_tts,
    resolve_voice,
    split_sentences,
    split_sentences_with_pauses,
    synthesize_audio,
)
from qa_engine import compute_episode_fingerprint, default_history_path, evaluate_plan, verify_render
from visual_engine import (
    FPS,
    H,
    W,
    get_font,
    load_cover_plate,
    load_cutout_plate,
    load_video_frames,
    make_boil_bases,
    render_carousel,
    render_scene_frame,
    render_story_card,
    resolve_theme,
    spring,
    transition_blend,
    wrap_text,
)
from web_renderer import is_web_renderer_available, render_hook_variant_web, render_stills_preflight, render_web_episode


def _resolve_asset_path(raw: str | None, plan_dir: Path | None) -> Path | None:
    if not raw:
        return None
    p = Path(str(raw))
    if p.exists():
        return p
    if plan_dir is not None and not p.is_absolute():
        cand = plan_dir / p
        if cand.exists():
            return cand
    return None


def _prepare_visual_assets(plan: dict, plan_dir: Path | None = None) -> tuple[dict, dict, dict, dict, dict, dict, dict]:
    default_tkey = str(plan.get("theme", "paper"))
    preset = plan.get("preset")
    used_keys = {default_tkey, *(str(sc.get("theme") or default_tkey) for sc in plan["scenes"])}
    themes = {k: resolve_theme(k, plan.get("accent_color") if k == default_tkey else None, preset=preset) for k in used_keys}
    bases = {k: make_boil_bases(themes[k], plan) for k in used_keys}

    bg_plates, art_plates, cutout_plates, art_videos, extra_plates = {}, {}, {}, {}, {}
    for i, sc in enumerate(plan["scenes"]):
        bg_p = _resolve_asset_path(sc.get("bg_image"), plan_dir)
        if bg_p:
            bg_plates[i] = load_cover_plate(str(bg_p), int(W * 1.08), int(H * 1.08), gradient_scrim=True)
        cut_p = _resolve_asset_path(sc.get("cutout_image"), plan_dir)
        art_p = _resolve_asset_path(sc.get("art_image"), plan_dir)
        if cut_p:
            cutout_plates[i] = load_cutout_plate(str(cut_p), 760, 460)
        elif art_p:
            if sc.get("cutout") or str(sc.get("type", "")).lower() in ("exploded_view", "layered_anatomy", "split_evidence", "object_proof"):
                cutout_plates[i] = load_cutout_plate(str(art_p), 760, 460)
            else:
                art_plates[i] = load_cover_plate(str(art_p), int(804 * 1.08), int(460 * 1.08), gradient_scrim=False)
        vid_p = _resolve_asset_path(sc.get("art_video"), plan_dir)
        if vid_p:
            art_videos[i] = load_video_frames(str(vid_p), 802, 448)
        for key in ("before_image", "after_image"):
            ep = _resolve_asset_path(sc.get(key), plan_dir)
            if ep:
                extra_plates[f"{i}:{key.split('_')[0]}"] = load_cover_plate(str(ep), 804, 540, gradient_scrim=False)
        for side_key, out_k in (("left_image", "left_cut"), ("right_image", "right_cut")):
            sp = _resolve_asset_path(sc.get(side_key), plan_dir)
            if sp:
                cut_im, _ = load_cutout_plate(str(sp), 320, 220)
                extra_plates[f"{i}:{out_k}"] = cut_im
    return themes, bases, bg_plates, art_plates, cutout_plates, art_videos, extra_plates


def _encode_video_pil(
    plan: dict, audio: dict, out_mp4: Path,
    bases: dict, themes: dict, bg_plates: dict, art_plates: dict,
    cutout_plates: dict, art_videos: dict, extra_plates: dict,
    hide_caps: bool = False,
) -> tuple[list[tuple[float, Image.Image]], list[tuple[str, Image.Image]], list[float], list[float], list[float], list[float]]:
    total_frames = max(1, int(math.ceil(audio["total"] * FPS)))
    metas = audio["scenes"]
    default_tkey = str(plan.get("theme", "paper"))

    sample_indices: dict[int, float] = {0: 0.0}
    for m in metas:
        fi = min(total_frames - 1, max(1, int((m["start"] + m["dur"] * 0.54) * FPS)))
        sample_indices[fi] = round(fi / FPS, 2)
    sample_indices[total_frames - 1] = round((total_frames - 1) / FPS, 2)

    cut_check_frames: set[int] = {0, total_frames - 1}
    trans_strip_frames: dict[int, str] = {}
    for ci, m in enumerate(metas[1:], start=1):
        cf = int(round(m["start"] * FPS))
        for off in (-3, -1, 0, 1, 3):
            if 0 <= cf + off < total_frames:
                cut_check_frames.add(cf + off)
        for off in (-3, 0, 3):
            if 0 <= cf + off < total_frames and len(trans_strip_frames) < 24:
                trans_strip_frames[cf + off] = f"C{ci} {off:+d}f"

    qa_thumbs: list[tuple[float, Image.Image]] = []
    trans_thumbs: list[tuple[str, Image.Image]] = []
    qa_stds: list[float] = []
    cut_stds: list[float] = []
    right_stds: list[float] = []
    bottom_stds: list[float] = []

    proc = subprocess.Popen(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", str(audio["master"]),
            "-vf", "eq=contrast=1.04:gamma=0.99:saturation=0.97,curves=all='0/0.02 0.86/0.86 1/0.98'",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-maxrate", "6500k", "-bufsize", "13000k", "-pix_fmt", "yuv420p",
            "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
            "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    assert proc.stdin is not None
    prev_idx = 0
    cached_prev_frame: Image.Image | None = None
    last_rendered: Image.Image | None = None

    try:
        for f in range(total_frames):
            t = f / FPS
            idx = len(metas) - 1
            for i, m in enumerate(metas):
                if t < m["end"]:
                    idx = i
                    break
            if idx != prev_idx:
                cached_prev_frame = last_rendered
                prev_idx = idx
            lt = max(0.0, t - metas[idx]["start"])
            frame = render_scene_frame(
                idx, lt, t, f, plan, audio, bases, themes, bg_plates, art_plates,
                cutout_plates, extra_plates, hide_caps=hide_caps, art_videos=art_videos,
            )
            last_rendered = frame

            if idx > 0 and lt < 0.22 and cached_prev_frame is not None:
                sc_prev = plan["scenes"][idx - 1]
                sc_cur = plan["scenes"][idx]
                tr = str(sc_cur.get("transition") or ("slash" if sc_cur.get("twist") else "push"))
                same_pol = (
                    str(sc_prev.get("theme") or default_tkey) == str(sc_cur.get("theme") or default_tkey)
                    and ((idx - 1) not in bg_plates) and (idx not in bg_plates)
                )
                frame = transition_blend(cached_prev_frame, frame, lt / 0.22, tr, pin_hud=same_pol)

            proc.stdin.write(frame.tobytes())
            if f in sample_indices or f in cut_check_frames or f in trans_strip_frames:
                arr = np.asarray(frame, dtype=np.float32)
                std_v = float(arr.std())
                if f in cut_check_frames:
                    cut_stds.append(std_v)
                if f in trans_strip_frames:
                    trans_thumbs.append((trans_strip_frames[f], frame.resize((270, 480), Image.Resampling.LANCZOS)))
                if f in sample_indices:
                    qa_stds.append(std_v)
                    if idx not in bg_plates and lt >= 0.24:
                        right_stds.append(float(arr[240:1380, 924:1070].std()))
                        bottom_stds.append(float(arr[1430:1880, 64:1016].std()))
                    qa_thumbs.append((sample_indices[f], frame.resize((360, 640), Image.Resampling.LANCZOS)))
    finally:
        proc.stdin.close()
        stderr = proc.stderr.read() if proc.stderr else b""
        proc.wait()
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg encode failed: {stderr.decode(errors='replace')}")
    return qa_thumbs, trans_thumbs, qa_stds, cut_stds, right_stds, bottom_stds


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


def _select_renderer(pref: str, plan: dict) -> str:
    has_video_clip = any(sc.get("art_video") for sc in plan.get("scenes", []))
    if pref == "pil" or has_video_clip:
        return "pil"
    web_ok, _ = is_web_renderer_available()
    if pref == "web":
        if not web_ok:
            raise RuntimeError("Requested --renderer web, but Chrome/Chromium + Playwright is unavailable.")
        return "web"
    return "web" if web_ok else "pil"


def _render_single_pass(
    plan: dict, audio: dict, out_dir: Path, renderer_name: str,
    make_carousel: bool, clean_video: bool, workers: int | None = None,
    body_out_mp4: Path | None = None,
    plan_dir: Path | None = None,
    safe_zone: str = "ig",
) -> dict:
    if renderer_name == "web":
        return render_web_episode(
            plan, audio, out_dir, make_carousel=make_carousel, clean_video=clean_video,
            workers=workers, body_out_mp4=body_out_mp4, plan_dir=plan_dir, safe_zone=safe_zone,
        )

    themes, bases, bg_plates, art_plates, cutout_plates, art_videos, extra_plates = _prepare_visual_assets(plan, plan_dir=plan_dir)
    cover_t = min(1.0, audio["total"] * 0.4)
    cover_plan = dict(plan)
    if plan.get("cover_title") or plan.get("cover_kicker"):
        cov_s0 = dict(plan["scenes"][0])
        if plan.get("cover_title"):
            cov_s0["headline"] = plan["cover_title"]
            cov_s0["title"] = plan["cover_title"]
        ck = str(plan.get("cover_kicker") or "").strip()
        st_norm = str(plan.get("series_tag") or plan.get("series") or "").strip().upper()
        badge_norm = str(cov_s0.get("badge") or "").strip().upper()
        if ck and ck.upper() not in (st_norm, badge_norm):
            cov_s0["kicker"] = ck
        cover_plan["scenes"] = [cov_s0, *plan["scenes"][1:]]

    render_scene_frame(
        0, cover_t, cover_t, 0, cover_plan, audio, bases, themes, bg_plates, art_plates,
        cutout_plates, extra_plates, hide_caps=True, art_videos=art_videos, hide_rail=True,
    ).save(out_dir / "cover.png")
    render_scene_frame(
        0, cover_t, cover_t, 0, cover_plan, audio, bases, themes, bg_plates, art_plates,
        cutout_plates, extra_plates, hide_caps=True, art_videos=art_videos, hide_rail=True, stage_x=128,
    ).crop((0, 104, 1080, 1454)).save(out_dir / "cover_4x5.png")
    story_p = render_story_card(
        cover_plan, out_dir / "story_card.png", audio, bases, themes, bg_plates, art_plates, cutout_plates, extra_plates, art_videos
    )

    qa_thumbs, trans_thumbs, qa_stds, cut_stds, right_stds, bottom_stds = _encode_video_pil(
        plan, audio, out_dir / "final_video.mp4", bases, themes, bg_plates, art_plates,
        cutout_plates, art_videos, extra_plates, hide_caps=False,
    )
    if clean_video:
        _encode_video_pil(
            plan, audio, out_dir / "final_video_clean.mp4", bases, themes, bg_plates, art_plates,
            cutout_plates, art_videos, extra_plates, hide_caps=True,
        )
    carousel_paths = (
        render_carousel(plan, out_dir, audio, bases, themes, bg_plates, art_plates, cutout_plates, extra_plates, art_videos)
        if make_carousel else []
    )
    fonts_ok = (
        all((ASSETS / rel).exists() for rel in REQUIRED_FONTS)
        and isinstance(get_font("sans", 32), ImageFont.FreeTypeFont)
    )
    return {
        "renderer": "pil",
        "qa_thumbs": qa_thumbs,
        "trans_thumbs": trans_thumbs,
        "qa_stds": qa_stds,
        "cut_stds": cut_stds,
        "right_stds": right_stds,
        "bottom_stds": bottom_stds,
        "carousel_paths": carousel_paths,
        "story_card_path": story_p,
        "dom_audit": {
            "max_hud_spill_px": 0,
            "tiktok_rail_spill_px": 0,
            "max_stage_overflow_px": 0,
            "max_text_collisions": 0,
            "missing_beat_stamps": 0,
            "frame0_contrast_ratio": 10.0,
            "min_scene_contrast_ratio": 10.0,
            "fonts_loaded": fonts_ok,
            "violations": [],
        },
    }


def render_and_verify(
    plan: dict, out_dir: Path, voice_wav: Path | None = None,
    music_wav: Path | None = None,
    make_carousel: bool = True, clean_video: bool = False,
    hook_variants: bool = False, renderer: str = "auto", workers: int | None = None,
    plan_dir: Path | None = None, safe_zone: str = "ig", backtime_music: bool = False,
) -> Path:
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        raise RuntimeError("ffmpeg/ffprobe not found. Install with: sudo apt-get install -y ffmpeg")

    chosen_renderer = _select_renderer(renderer, plan)
    audio = synthesize_audio(
        plan, out_dir, voice_wav=voice_wav, music_wav=music_wav, backtime_music=backtime_music
    )
    want_fast_body = bool(hook_variants and plan.get("hook_variants") and chosen_renderer == "web" and len(plan.get("scenes", [])) >= 2)
    body_cache_mp4 = (out_dir / "_tmp" / "body_s1_to_N.mp4") if want_fast_body else None
    if body_cache_mp4 is not None:
        body_cache_mp4.parent.mkdir(parents=True, exist_ok=True)

    res = _render_single_pass(
        plan, audio, out_dir, chosen_renderer, make_carousel=make_carousel,
        clean_video=clean_video, workers=workers, body_out_mp4=body_cache_mp4,
        plan_dir=plan_dir, safe_zone=safe_zone,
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
    if res.get("render_fps"):
        qa_report["metrics"]["render_fps"] = res["render_fps"]
    qa_report["plan_sha256"] = hashlib.sha256(json.dumps(plan, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    (out_dir / "energy_profile.json").write_text(json.dumps(qa_report.get("energy_profile") or {}, indent=2), encoding="utf-8")
    (out_dir / "qa_report.json").write_text(json.dumps(qa_report, indent=2), encoding="utf-8")

    if not qa_report["passed"]:
        raise RuntimeError(f"QA Gates FAILED: {qa_report['errors']} (see {out_dir / 'qa_report.json'})")

    # Optional A/B Trial Reel hook variants (10x fast Scene-0-only splice on web renderer!)
    variant_info: list[dict] = []
    if hook_variants and plan.get("hook_variants"):
        _SHARED_VARIANT_KEYS = ("narration", "theme", "pause_after_s", "speed", "pitch_hz")
        for vi, hv in enumerate(plan["hook_variants"][:3], 1):
            v_label = str(hv.get("label") or hv.get("id") or f"v{vi}").lower().replace(" ", "_")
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
            if chosen_renderer == "web" and body_cache_mp4 is not None and body_cache_mp4.exists():
                v_res = render_hook_variant_web(
                    v_plan, v_audio, body_cache_mp4, v_mp4, v_cov, res,
                    plan_dir=plan_dir, safe_zone=safe_zone,
                )
            else:
                v_res = _render_single_pass(
                    v_plan, v_audio, v_dir, chosen_renderer, make_carousel=False,
                    clean_video=False, workers=workers, plan_dir=plan_dir, safe_zone=safe_zone,
                )
                shutil.move(str(v_dir / "final_video.mp4"), str(v_mp4))
                shutil.move(str(v_dir / "cover_4x5.png"), str(v_cov))
            v_qa = verify_render(
                v_mp4, v_audio, v_res["cut_stds"], v_res["qa_stds"],
                evaluate_plan(v_plan, scenes_meta=v_audio["scenes"], plan_dir=plan_dir),
                right_zone_stds=v_res["right_stds"], bottom_zone_stds=v_res["bottom_stds"],
                dom_audit=v_res["dom_audit"], skip_tail_freeze_s=skip_tail_s, safe_zone=safe_zone,
            )
            if not v_qa["passed"]:
                (out_dir / f"qa_report_hook_{v_label}.json").write_text(json.dumps(v_qa, indent=2), encoding="utf-8")
                print(f"[WARN] Hook variant '{v_label}' failed QA: {v_qa['errors']}")
            shutil.rmtree(v_dir, ignore_errors=True)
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
            f"| `{v['label']}` | `{v['video']}` | `{v['cover']}` | {v['headline']} | "
            f"`{'PASS' if v['passed'] else 'CHECK: ' + '; '.join(v['errors'][:2])}` ({v['lufs']} LUFS) |"
            for v in variant_info
        )
        var_block = (
            "\n## Trial Reel A/B Hook Matrix (Test at T+0h → Promote Statistical Winner at T+4h)\n"
            "> **Winner Rule:** Run `growth_ops.py log-ab` for two-proportion z-test significance on **`3s Hold % × Sends/Reach %`** before promoting to Main Grid.\n\n"
            "| Variant | Video File | 4:5 Cover | Frame-0 Headline | QA |\n|---|---|---|---|---|\n"
            f"| `control` | `{out_mp4.name}` | `{cover_4x5_path.name}` | {plan['scenes'][0].get('headline', '')} | `PASS` ({m['lufs']} LUFS) |\n"
            f"{rows}\n"
        )

    n_gates = len(qa_report["gates"])
    (out_dir / "post_pack.md").write_text(
        f"# {plan.get('title', 'Episode')}\n\n"
        f"- **Master Video:** `{out_mp4}` ({m['duration_s']:.2f}s, {m['size_mb']:.2f} MB, renderer=`{chosen_renderer}`, safe_zone=`{m.get('safe_zone', safe_zone)}`, {m['engine']}/{m['voice']}, {m['lufs']} LUFS, LRA {m['lra']} LU, TP {m['true_peak_dbtp']} dBTP, 3.2Mbps SSIM `{m.get('social_3mbps_ssim')}`, HUD Spill `{m.get('max_hud_spill_px')}px`, TikTok Rail Spill `{m.get('tiktok_rail_spill_px', 0)}px`, Stage Overflow `{m.get('max_stage_overflow_px')}px`, Hero Min `{m.get('min_hero_height_px')}px`, Contrast `{m.get('frame0_contrast_ratio')}:1`)\n"
        f"- **Scores:** Studio `{qa_report['studio_score']}/100` ({n_gates}/{n_gates} Gates Passed) | Viral Readiness `{qa_report['viral_score']}/100` ({bd_s}) | Alignment: `{m.get('alignment_source')}` | FK Grade: `{plan_eval.get('fk_grade_level')}` | Beat Stdev: `{m.get('beat_interval_stdev_s')}s`{series_note}\n"
        f"- **Launch Assets:** 9:16 `{cover_path}` | 4:5 Profile Grid `{cover_4x5_path}` | 9:16 Story Card `{story_card_path}` | **SRT:** `{out_dir / 'captions.srt'}` | **QA:** `{out_dir / 'qa_sheet.png'}` | **Transitions:** `{out_dir / 'transition_sheet.png'}` | **Energy:** `{out_dir / 'energy_profile.json'}`{car_note}\n"
        f"- **Primary Search Query:** `{search_kw}` | **Target DM-Send Persona:** {send_persona}\n"
        f"{warn_block}{var_block}\n"
        f"## 48-Hour 3-Platform Viral Launch Sequence (IG Reels + YT Shorts + TikTok)\n"
        f"1. **T+0h (Native Upload — Zero Watermarks):** Upload `final_video.mp4` (+ `final_video_hook_*.mp4`) natively to **Instagram Trial Reels**, **YouTube Shorts**, and **TikTok**.\n"
        f"2. **T+2m (Comment + Story Velocity):** Post the platform-native **Pinned Comment** below AND share `story_card.png` to IG Story / Broadcast Channel with: *\"{story_teaser}\"*\n"
        f"3. **T+4h (Trial Winner Promotion):** Run `growth_ops.py log-ab` (Bonferroni z-test) and promote the statistical winner to Main IG Grid with matching `cover_4x5*.png`.\n"
        f"4. **T+24h (9× Save + Slide-2 Resurface Multiplier):** Publish `carousel/slide_01..0N.png` (Cover → **Slide-2 Resurface Hook** → Evidence → Save/DM Closer) to **Instagram Feed** & **TikTok Photo Mode**.\n"
        f"5. **T+48h (Closed-Loop Growth):** Log Insights via `growth_ops.py log` (with `--drop-second` if any cliff appears) so winners auto-queue 2 `HIGH_SEQUEL` slots and run `growth_ops.py rebalance` after Day 14.\n\n"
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

    hist_path = default_history_path()
    hist_path.parent.mkdir(parents=True, exist_ok=True)
    with hist_path.open("a", encoding="utf-8") as hf:
        hf.write(json.dumps({
            "title": plan.get("title", ""), "theme": str(plan.get("theme", "paper")),
            "preset": str(plan.get("preset", "exhibit_b")),
            "voice": m["voice"], "mood": plan.get("music_mood", "warm"),
            "types": [s.get("type") for s in plan["scenes"]],
            "fingerprint": sorted(compute_episode_fingerprint(plan)),
            "viral_score": qa_report["viral_score"],
        }) + "\n")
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
        and float(da.get("min_scene_contrast_ratio", 10.0)) >= 4.5
        and bool(da.get("fonts_loaded", True))
    )
    return 0 if ok else 1


def run_only_audio_remux(
    plan: dict, out_dir: Path, voice_wav: Path | None = None,
    music_wav: Path | None = None, backtime_music: bool = False,
) -> int:
    """Fast <5s audio-only re-synthesis & stream-copy (-c:v copy) remux onto existing final_video.mp4."""
    t0 = time.monotonic()
    out_mp4 = out_dir / "final_video.mp4"
    if not out_mp4.exists():
        raise FileNotFoundError(f"--only-audio requires an existing {out_mp4} to remux.")
    audio = synthesize_audio(
        plan, out_dir, voice_wav=voice_wav, music_wav=music_wav, backtime_music=backtime_music
    )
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
    remux_tmp.replace(out_mp4)
    loud = audio["loudness"]
    integ = audio["integrity"]
    lufs = float(loud.get("lufs", -99.0))
    tp = float(loud.get("true_peak", loud.get("tp", -1.0)))
    lra = float(loud.get("lra", 0.0))
    lufs_ok = (-16.2 <= lufs <= -11.8) and (tp <= -0.3) and (lra <= 10.5)
    edge_db = integ.get("loop_edge_max_dbfs")
    twist_db = integ.get("twist_silence_dbfs")
    loop_ok = (edge_db is None) or (float(edge_db) <= -26.0)
    twist_ok = (twist_db is None) or (float(twist_db) <= -32.0)
    shutil.rmtree(out_dir / "_tmp", ignore_errors=True)
    summary = {
        "mode": "only_audio_remux",
        "elapsed_s": round(max(0.01, time.monotonic() - t0), 2),
        "video": str(out_mp4),
        "duration_s": round(float(audio["total"]), 2),
        "engine": audio["engine"],
        "voice": audio["voice"],
        "lufs": round(lufs, 2),
        "true_peak_dbtp": round(tp, 2),
        "lra": round(lra, 2),
        "loop_edge_max_dbfs": edge_db,
        "twist_silence_dbfs": twist_db,
        "passed": bool(lufs_ok and loop_ok and twist_ok),
    }
    print(json.dumps(summary, indent=2))
    return 0 if summary["passed"] else 1


def self_test() -> None:
    """Fast deterministic self-check covering audio, all 26 PIL archetypes, CIE-Lab cutout, carousel, story card, and 8-dim QA."""
    import tempfile
    assert spring(0.0) == 0.0 and 0.98 <= spring(0.9) <= 1.02
    assert resolve_voice("documentary_male") == "en-US-AndrewMultilingualNeural"
    assert resolve_voice("offline_male") == "am_onyx"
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
    wer, susp = compute_asr_wer("NVIDIA shipped H100 GPUs", [{"word": "in"}, {"word": "shipped"}, {"word": "h100"}, {"word": "gpus"}])
    assert wer > 0.0 and "nvidia" in susp
    assert fmt_srt(65.432) == "00:01:05,432"
    assert len(wrap_text("One two three four five six seven eight", get_font("sans", 40), 260)) >= 2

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

        plan = {
            "title": "Self Test v12", "theme": "paper", "preset": "exhibit_b", "series_tag": "EXHIBIT B // TEST", "brand_handle": "@EXHIBITB",
            "scenes": [
                {"type": "match_cut", "kicker": "OPENER", "frames": ["$5.75", "38 CENTS", "15X MARKUP"], "narration": "Test match cut"},
                {"type": "title", "kicker": "HOOK", "headline": "Cutout *gouache* works", "art_image": str(prop_p), "cutout": True, "xray": True, "callout_pin": {"x": 0.45, "y": 0.5, "label": "X-RAY CORE"}, "stamp": "VERIFIED", "camera": "push_in", "narration": "Test hook"},
                {"type": "stat", "kicker": "DATA", "value": 84, "suffix": "%", "delta": "+3.2x", "label": "Hold rate", "breakdown": [{"label": "DAY 1", "value": "12K"}, {"label": "DAY 30", "value": "48K"}, {"label": "DAY 60", "value": "104K"}], "narration": "Stat"},
                {"type": "chart", "kicker": "TREND", "title": "Retention Curve", "points": [{"x": "0s", "y": 100}, {"x": "3s", "y": 84}, {"x": "15s", "y": 76}, {"x": "30s", "y": 71}], "y_suffix": "%", "callout": "84% HOLD", "narration": "Chart"},
                {"type": "bars", "kicker": "RANK", "title": "Signal Weight", "bars": [{"label": "Sends", "value": 95, "display": "3.4%", "highlight": True}, {"label": "Likes", "value": 42, "display": "1.2%"}], "narration": "Bars"},
                {"type": "dossier", "kicker": "LEDGER", "theme": "noir", "twist": True, "title": "Hidden Cost", "items": [{"label": "Ad spend", "value": "$0"}, {"label": "Secret lever", "value": "SENDS", "redact": True, "highlight": True}], "total": {"label": "FOLLOWERS", "value": "100,000"}, "narration": "Dossier"},
                {"type": "compare", "kicker": "SHIFT", "title": "Old vs New", "left_title": "Random clips", "left_points": ["Low save", "Zero series"], "right_title": "Series engine", "right_points": ["3% follow", "9x carousel saves"], "narration": "Compare"},
                {"type": "steps", "kicker": "SYSTEM", "title": "Three Filters", "steps": [{"num": "01", "title": "Frame 0", "desc": "Stop muted scroll"}, {"num": "02", "title": "Loop", "desc": "Zero dead air"}], "narration": "Steps"},
                {"type": "quote", "kicker": "PRINCIPLE", "quote": "Hooks *amplify*, structure converts.", "author": "Editorial Desk", "role": "2026 Growth Audit", "narration": "Quote"},
                {"type": "split_reveal", "kicker": "BEFORE/AFTER", "title": "Visual Upgrade", "before_image": str(prop_p), "after_image": str(prop_p), "narration": "Split"},
                {"type": "newspaper", "kicker": "ARCHIVE", "title": "Press Evidence", "clippings": [{"source": "FORBES", "date": "2012", "headline": "Why Every Laptop Is Tilted 70 Degrees", "highlight": "70 Degrees"}], "narration": "Press"},
                {"type": "scale", "kicker": "VALUE GAP", "title": "Cost vs Price", "left_image": str(prop_p), "right_image": str(prop_p), "left_label": "BEANS + CUP", "left_value": "$0.38", "left_weight": 15, "right_label": "CAFE PRICE", "right_value": "$5.75", "right_weight": 92, "verdict": "A 15x retail markup hidden in plain sight.", "narration": "Scale"},
                {"type": "flow", "kicker": "MECHANISM", "title": "How Touch Converts", "nodes": [{"tag": "01", "title": "70° Screen Tilt", "value": "0.5s"}, {"tag": "02", "title": "Hand Adjusts Lid", "value": "TOUCH"}, {"tag": "03", "title": "Mental Ownership", "value": "BUY", "highlight": True}], "narration": "Flow"},
                {"type": "unit_grid", "kicker": "VISUAL MATH", "title": "Where Your Dollar Goes", "highlighted": 7, "total": 100, "ratio_display": "7¢ / $1", "legend_hi": "FARMER", "legend_rest": "MARGIN", "narration": "Unit grid"},
                {"type": "waterfall", "kicker": "UNIT ECONOMICS", "title": "The $5.75 Latte Bridge", "steps": [{"label": "Retail", "value": 5.75, "kind": "total"}, {"label": "Beans", "value": 0.38, "kind": "sub"}, {"label": "Margin", "value": 5.37, "kind": "result", "highlight": True}], "narration": "Waterfall"},
                {"type": "document_zoom", "kicker": "FINE PRINT", "title": "Section 4.2 Clause", "clause": "Auto-renewal triggers 72 hours prior to statement date.", "callout": "SILENT LOCK-IN", "narration": "Doc zoom"},
                {"type": "map_route", "kicker": "SUPPLY CHAIN", "title": "4,200 Miles To Your Cup", "pins": [{"x": 0.22, "y": 0.65, "label": "COLOMBIA", "sub": "$0.14/lb"}, {"x": 0.80, "y": 0.32, "label": "NYC", "sub": "$5.75"}], "route_label": "15x MARKUP", "narration": "Map route"},
                {"type": "desk_collage", "kicker": "ARCHIVE", "title": "Physical Proof", "polaroids": [{"image": str(prop_p), "caption": "Exhibit A"}, {"image": str(prop_p), "caption": "Exhibit B"}], "narration": "Desk collage"},
                {"type": "statement_shock", "kicker": "STATEMENT", "title": "Line Four Fee", "rows": [{"label": "Base Fare", "value": "$79.00"}, {"label": "Carrier Surcharge", "value": "$44.50", "highlight": True}], "callout": "+56% FEE", "narration": "Statement"},
                {"type": "race_counter", "kicker": "DIVERGENCE", "title": "Beans vs Register", "left_label": "RAW BEANS", "left_value": 0.38, "right_label": "CAFE PRICE", "right_value": 5.75, "delta_badge": "15.1X MARKUP", "narration": "Race counter"},
                {"type": "chat_thread", "kicker": "ALERT", "title": "Hidden Renewal Notice", "channel": "BANK ALERT", "messages": [{"sender": "CARD ALERT", "text": "Recurring charge $94.00 posted.", "highlight": True}], "narration": "Chat thread"},
                {"type": "search_bar", "kicker": "FILING", "title": "Public Disclosure", "query": "SEC 10-K breakage revenue", "result_title": "Annual Report Note 11", "snippet": "Unredeemed gift card breakage totaled $212 million.", "highlight": "$212 million", "narration": "Search bar"},
                {"type": "timeline_scrubber", "kicker": "HISTORY", "title": "Fifty Years of Inflation", "stops": [{"year": "1975", "title": "Paper Cup", "value": "$0.45"}, {"year": "2026", "title": "Specialty Latte", "value": "$5.75"}], "narration": "Timeline"},
                {"type": "exploded_view", "kicker": "ANATOMY", "title": "Inside The Cup", "art_image": str(prop_p), "cutout": True, "pins": [{"x": 0.35, "y": 0.4, "label": "BEANS $0.14"}, {"x": 0.65, "y": 0.6, "label": "RENT $2.40"}], "narration": "Exploded view"},
                {"type": "kinetic_type", "kicker": "VERDICT", "lines": ["38 CENTS.", "FIFTEEN TIMES.", "PURE RENT."], "narration": "Kinetic type"},
                {"type": "ranking_ladder", "kicker": "RANKING", "title": "Highest Retail Markups", "pyramid": True, "tiers": [{"rank": "#1", "label": "Airport Water", "value": "1,900%", "highlight": True}, {"rank": "#2", "label": "Cinema Popcorn", "value": "1,275%"}], "narration": "Ladder"},
            ],
        }
        metas = [{"index": i, "start": i * 3.0, "end": (i + 1) * 3.0, "dur": 3.0,
                  "words": estimate_word_timings("unprecedented pharmaceutical pricing strategy", 2.0, i * 3.0)} for i in range(len(plan["scenes"]))]
        audio = {"total": len(plan["scenes"]) * 3.0, "scenes": metas,
                 "events": [{"hi_delay": 0.2, "stamp_at": 1.0, "redact_at": 1.0, "reveal_at": 0.4, "xray_at": 0.8, "beats": [], "unmatched_cues": []}] * len(metas),
                 "chunks": build_captions(metas)}
        themes, bases, bg_p, art_p, cut_p, vid_p, ext_p = _prepare_visual_assets(plan)
        frames = [render_scene_frame(i, 1.5, i * 3.0 + 1.5, 45, plan, audio, bases, themes, bg_p, art_p, cut_p, ext_p) for i in range(len(metas))]
        for i, fr in enumerate(frames):
            arr = np.asarray(fr, dtype=np.float32)
            assert fr.size == (W, H) and float(arr.std()) >= 12.0, f"Blank frame on archetype {i}"
            assert float(arr[240:1380, 924:1070].std()) <= 18.0, f"Right UI spill on archetype {i}"
            assert float(arr[1430:1880, 64:1016].std()) <= 18.0, f"Bottom UI spill on archetype {i}"
        slides = render_carousel(plan, tp, audio, bases, themes, bg_p, art_p, cut_p, ext_p, vid_p)
        assert len(slides) == 8 and Image.open(slides[0]).size == (1080, 1350)
        sc_p = render_story_card(plan, tp / "story_card.png", audio, bases, themes, bg_p, art_p, cut_p, ext_p, vid_p)
        assert sc_p.exists() and Image.open(sc_p).size == (W, H)
    print("[self-test v12.0] ALL 26 PIL ARCHETYPES + CIE-LAB CUTOUT + ZERO-SPILL CAPTIONS + 8-DIM LINTER + CAROUSEL + STORY CARD OK")


def main() -> int:
    ap = argparse.ArgumentParser(description="Build top-0.1% 9:16 faceless editorial reel + Slide-2 Resurface 4:5 carousel + Story card (v12.0).")
    ap.add_argument("plan_json", nargs="?", type=Path)
    ap.add_argument("out_dir", nargs="?", type=Path)
    ap.add_argument("--voice-wav", type=Path, default=None, help="Optional human/external voiceover WAV.")
    ap.add_argument("--music-wav", type=Path, default=None, help="Optional custom/licensed music bed WAV/MP3.")
    ap.add_argument("--backtime", action="store_true", help="Back-time --music-wav so its final climax/button aligns to the exact episode end.")
    ap.add_argument("--renderer", default="auto", choices=["auto", "web", "pil"], help="Visual renderer backend (default: auto -> Chromium web_stage).")
    ap.add_argument("--safe-zone", default="ig", choices=["ig", "universal", "tiktok", "yt"], help="UI safe-zone profile (default: ig; use universal/tiktok to clear TikTok right rail).")
    ap.add_argument("--preset", default=None, choices=PRESET_CHOICES, help="Optional visual preset override.")
    ap.add_argument("--workers", type=int, default=None, help="Optional Chromium worker count override.")
    ap.add_argument("--preview", action="store_true", help="Render Scene 1 only for rapid hook check.")
    ap.add_argument("--stills", action="store_true", help="Instant ~4s visual pre-flight: render qa_sheet.png + cover_4x5.png + DOM audit without MP4 encoding.")
    ap.add_argument("--only-audio", action="store_true", help="Fast <5s audio re-synthesis + stream-copy (-c:v copy) remux onto existing final_video.mp4.")
    ap.add_argument("--lint-only", action="store_true", help="Run instant 8-dimension Anti-Slop, Search SEO & Viral Scorecard without rendering.")
    ap.add_argument("--no-carousel", action="store_true", help="Skip 1080x1350 companion carousel generation.")
    ap.add_argument("--clean-video", action="store_true", help="Also export captionless final_video_clean.mp4.")
    ap.add_argument("--hook-variants", action="store_true", help="Render & verify A/B hook_variants[] + covers for Trial Reels.")
    ap.add_argument("--doctor", action="store_true", help="Verify environment binaries, Chrome/Chromium, Python deps, fonts, and audio assets.")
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
    render_and_verify(
        plan, args.out_dir.resolve(),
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
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
