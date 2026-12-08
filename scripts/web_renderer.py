#!/usr/bin/env python3
"""Chromium HTML5/SVG/CSS-3D Broadcast Renderer for Exhibit B Apex Studio v15.0.

Drives web_stage/stage.html deterministically frame-by-frame via Playwright + CDP
(auto-detecting Playwright Chromium OR system google-chrome / chromium) piped as
JPEG Q95+ (or lossless PNG opt-in) to FFmpeg with multi-core scene-cut chunk
parallelism, chunk-scoped asset manifests, native web art_video playback,
linear-light cut-clamped shutter blur, dual-LUT grading (incl. LUT-matched
covers/carousels), multi-frame DOM + real pixel-sampled contrast auditing,
strict 0px packaging QA, Slide-2 Resurface deduplication, and preview.html.
"""

from __future__ import annotations

import base64
import concurrent.futures
import importlib.util
import io
import json
import math
import multiprocessing
import os
import re
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from audio_engine import SR
from lut_gen import apply_lut_pil, ensure_lut
from studio_common import find_chromium_executable, resolve_confined_asset_path
from visual_primitives import FPS, H, W, load_cover_plate, load_cutout_plate, make_xray_twin

WEB_STAGE_HTML = Path(__file__).resolve().parent.parent / "web_stage" / "stage.html"
SKILL_ROOT = Path(__file__).resolve().parent.parent


def _find_chromium_executable(playwright_obj=None) -> str | None:
    """Resolve Chrome/Chromium binary via shared studio_common SSOT."""
    return find_chromium_executable(playwright_obj)


def is_web_renderer_available() -> tuple[bool, str]:
    """Check whether Playwright + headless Chrome/Chromium are ready on this machine."""
    if importlib.util.find_spec("playwright") is None:
        return False, "playwright package not installed"
    if not WEB_STAGE_HTML.exists():
        return False, f"missing {WEB_STAGE_HTML}"
    exe = _find_chromium_executable(None)
    if exe:
        return True, exe
    return False, "chromium/chrome executable missing"


def _resolve_asset_path(raw: str | Path | None, plan_dir: Path | None = None) -> Path | None:
    """Resolve and strictly confine BOTH relative and absolute asset paths to allowed workspace/plan/skill/tmp roots."""
    if not raw:
        return None
    raw_s = str(raw).strip()
    if not raw_s:
        return None
    allowed_roots: list[Path] = [Path.cwd().resolve(), SKILL_ROOT.resolve(), Path(tempfile.gettempdir()).resolve()]
    if plan_dir is not None:
        pdir = Path(plan_dir).resolve()
        allowed_roots.insert(0, pdir)
        if pdir.parent != pdir:
            allowed_roots.append(pdir.parent)
    return resolve_confined_asset_path(raw_s, allowed_roots)


def _escape_ffmpeg_filter_path(path_str: str) -> str:
    """Escape path characters that break FFmpeg filtergraph arguments (\\ : ' , ; [ ])."""
    s = path_str.replace("\\", "/")
    for ch in ("'", ":", ",", ";", "[", "]"):
        s = s.replace(ch, f"\\{ch}")
    return s


def _extract_video_frames(vid_path: Path, adir: Path, scene_idx: int, max_frames: int = 180, extract_fps: int = 12) -> tuple[list[str], int]:
    """Extract up to max_frames frames at extract_fps from art_video for native Web Stage playback."""
    vdir = adir / f"vid_{scene_idx}"
    vdir.mkdir(parents=True, exist_ok=True)
    out_pat = str(vdir / "f_%04d.jpg")
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(vid_path),
        "-vf", f"fps={extract_fps},scale=760:460:force_original_aspect_ratio=decrease",
        "-frames:v", str(max_frames),
        "-q:v", "3",
        out_pat,
    ]
    try:
        subprocess.run(cmd, check=True, capture_output=True, timeout=60)
    except Exception:
        return [], extract_fps
    frames = sorted(vdir.glob("f_*.jpg"))
    return [f.resolve().as_uri() for f in frames], extract_fps


def _prepare_web_assets(plan: dict, tmp_dir: Path, plan_dir: Path | None = None) -> dict[str, Any]:
    """Pre-compute CIE-Lab cutouts, Sobel Gold X-Ray twins, plates, and art_video frames as local file:// URIs."""
    adir = tmp_dir / "_web_assets"
    adir.mkdir(parents=True, exist_ok=True)
    uri_map: dict[str, Any] = {}

    def save_uri(im: Image.Image, name: str) -> str:
        p = adir / name
        im.save(p, format="PNG")
        return p.resolve().as_uri()

    cov_p = _resolve_asset_path(plan.get("cover_image"), plan_dir)
    if cov_p is not None:
        cov_cut, _ = load_cutout_plate(cov_p, 760, 460, make_shadow=False)
        uri_map["cover:hero"] = save_uri(cov_cut, "cover_hero.png")

    for i, sc in enumerate(plan.get("scenes", [])):
        bg_p = _resolve_asset_path(sc.get("bg_image"), plan_dir)
        if bg_p is not None:
            im = load_cover_plate(bg_p, int(W * 1.08), int(H * 1.08), gradient_scrim=False)
            uri_map[f"bg:{i}"] = save_uri(im, f"bg_{i}.png")

        vid_p = _resolve_asset_path(sc.get("art_video"), plan_dir)
        if vid_p is not None:
            vframes, vfps = _extract_video_frames(vid_p, adir, i, max_frames=180, extract_fps=12)
            if vframes:
                uri_map[f"vid_frames:{i}"] = vframes
                uri_map[f"vid_fps:{i}"] = vfps

        cut_p = _resolve_asset_path(sc.get("cutout_image"), plan_dir)
        art_p = _resolve_asset_path(sc.get("art_image"), plan_dir)
        st_l = str(sc.get("type", "")).lower()
        wants_xray = bool(
            sc.get("xray")
            or st_l in ("xray_reveal", "anatomy_split")
            or any(str(b.get("action", "")).lower() == "xray" for b in (sc.get("beats") or []))
        )
        if cut_p is not None:
            cut, _ = load_cutout_plate(cut_p, 760, 460, make_shadow=False)
            uri_map[f"cutout:{i}"] = save_uri(cut, f"cut_{i}.png")
            if wants_xray:
                uri_map[f"xray:{i}"] = save_uri(make_xray_twin(cut), f"xray_{i}.png")
        elif art_p is not None:
            if sc.get("cutout") or st_l in ("exploded_view", "layered_anatomy", "split_evidence", "object_proof", "xray_reveal", "anatomy_split"):
                cut, _ = load_cutout_plate(art_p, 760, 460, make_shadow=False)
                uri_map[f"cutout:{i}"] = save_uri(cut, f"cut_{i}.png")
                if wants_xray:
                    uri_map[f"xray:{i}"] = save_uri(make_xray_twin(cut), f"xray_{i}.png")
            else:
                art = load_cover_plate(art_p, int(804 * 1.08), int(460 * 1.08), gradient_scrim=False)
                uri_map[f"art:{i}"] = save_uri(art, f"art_{i}.png")
                if wants_xray:
                    uri_map[f"xray:{i}"] = save_uri(make_xray_twin(art), f"xray_{i}.png")

        for key in ("before_image", "after_image"):
            kp = _resolve_asset_path(sc.get(key), plan_dir)
            if kp is not None:
                im = load_cover_plate(kp, 804, 540, gradient_scrim=False)
                uri_map[f"{key.split('_')[0]}:{i}"] = save_uri(im, f"{key}_{i}.png")

        for side_key, out_k in (("left_image", "left_cut"), ("right_image", "right_cut")):
            sp = _resolve_asset_path(sc.get(side_key), plan_dir)
            if sp is not None:
                cut_im, _ = load_cutout_plate(sp, 320, 220, make_shadow=False)
                uri_map[f"{out_k}:{i}"] = save_uri(cut_im, f"{out_k}_{i}.png")

        for di, item in enumerate((sc.get("polaroids") or sc.get("items") or sc.get("nodes") or [])[:4]):
            if isinstance(item, dict):
                ip = _resolve_asset_path(item.get("image"), plan_dir)
                if ip is not None:
                    if item.get("cutout"):
                        im, _ = load_cutout_plate(ip, 440, 340, make_shadow=False)
                    else:
                        im = load_cover_plate(ip, 480, 400, gradient_scrim=False)
                    uri_map[f"desk:{i}:{di}"] = save_uri(im, f"desk_{i}_{di}.png")

        for si, stop in enumerate((sc.get("stops") or sc.get("pins") or [])[:4]):
            if isinstance(stop, dict):
                sp_img = _resolve_asset_path(stop.get("image"), plan_dir)
                if sp_img is not None:
                    if stop.get("cutout", True):
                        im, _ = load_cutout_plate(sp_img, 240, 180, make_shadow=False)
                    else:
                        im = load_cover_plate(sp_img, 240, 180, gradient_scrim=False)
                    uri_map[f"map_pin:{i}:{si}"] = save_uri(im, f"map_pin_{i}_{si}.png")

    return uri_map


def _parse_css_rgb(color_str: str) -> tuple[float, float, float] | None:
    m = re.findall(r"[\d.]+", str(color_str or ""))
    if len(m) >= 3:
        return (float(m[0]), float(m[1]), float(m[2]))
    return None


def _rel_lum(rgb: tuple[float, float, float]) -> float:
    vals = []
    for c in rgb:
        s = max(0.0, min(1.0, c / 255.0))
        vals.append(s / 12.92 if s <= 0.03928 else ((s + 0.055) / 1.055) ** 2.4)
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]


def _sample_headline_pixel_contrast(arr: np.ndarray, headline_boxes: list[dict]) -> float | None:
    """Compute true pixel-sampled WCAG contrast for text rendered over photo/video backgrounds."""
    if not headline_boxes:
        return None
    h_img, w_img = arr.shape[:2]
    worst: float | None = None
    for box in headline_boxes:
        if not box.get("over_photo"):
            continue
        fg = _parse_css_rgb(box.get("fg", ""))
        if fg is None:
            continue
        x0 = max(0, min(w_img - 4, int(box.get("x", 0))))
        y0 = max(0, min(h_img - 4, int(box.get("y", 0))))
        x1 = max(x0 + 4, min(w_img, int(box.get("x", 0) + box.get("w", 0))))
        y1 = max(y0 + 4, min(h_img, int(box.get("y", 0) + box.get("h", 0))))
        crop = arr[y0:y1, x0:x1]
        if crop.size == 0:
            continue
        # Sample background pixels by excluding pixels closest to foreground ink
        dist = np.abs(crop[:, :, 0] - fg[0]) + np.abs(crop[:, :, 1] - fg[1]) + np.abs(crop[:, :, 2] - fg[2])
        bg_mask = dist > 75.0
        if np.count_nonzero(bg_mask) >= 16:
            bg_rgb = tuple(float(np.median(crop[:, :, c][bg_mask])) for c in range(3))
        else:
            bg_rgb = tuple(float(np.median(crop[:, :, c])) for c in range(3))
        l1, l2 = _rel_lum(fg), _rel_lum(bg_rgb)
        cr = (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)
        worst = cr if worst is None else min(worst, cr)
    return round(worst, 2) if worst is not None else None


def _fast_motion_frames(plan: dict, metas: list[dict], events: list[dict], total_frames: int) -> set[int]:
    """Identify fast-velocity frame windows for opt-in micro-shutter motion blur (default off for crisp 30fps editorial)."""
    if not plan.get("motion_blur", False):
        return set()
    blur_f: set[int] = set()
    for m in metas[1:]:
        cf = int(math.ceil(m["start"] * FPS - 1e-9))
        for off in range(0, 6):
            if 0 <= cf + off < total_frames:
                blur_f.add(cf + off)
    for sc, m, ev in zip(plan.get("scenes", []), metas, events or []):
        st = str(sc.get("type", "")).lower()
        if sc.get("stamp"):
            sf = int(math.ceil((m["start"] + float(ev.get("stamp_at", 0.5))) * FPS - 1e-9))
            for off in range(0, 4):
                if 0 <= sf + off < total_frames:
                    blur_f.add(sf + off)
        for b in (ev.get("beats") or []):
            if str(b.get("action", "")).lower() == "stamp":
                sf = int(math.ceil((m["start"] + float(b.get("at_s", 0.5))) * FPS - 1e-9))
                for off in range(0, 4):
                    if 0 <= sf + off < total_frames:
                        blur_f.add(sf + off)
        if st == "match_cut":
            n = max(1, len(sc.get("frames") or sc.get("cards") or ["1"]))
            for ci in range(1, n):
                mf = int(math.ceil((m["start"] + ci * m["dur"] / n) * FPS - 1e-9))
                for off in range(0, 2):
                    if 0 <= mf + off < total_frames:
                        blur_f.add(mf + off)
    return blur_f


def _make_cover_plan(plan: dict) -> dict:
    """Apply cover_title and deduplicated cover_kicker consistently for covers & stills pre-flight."""
    cover_plan = dict(plan)
    scenes = list(plan.get("scenes") or [])
    if not scenes:
        return cover_plan
    if plan.get("cover_title") or plan.get("cover_kicker"):
        cov_s0 = dict(scenes[0])
        if plan.get("cover_title"):
            cov_s0["headline"] = plan["cover_title"]
            cov_s0["title"] = plan["cover_title"]
        ck = str(plan.get("cover_kicker") or "").strip()
        st_norm = str(plan.get("series_tag") or plan.get("series") or "").strip().upper()
        badge_norm = str(cov_s0.get("badge") or "").strip().upper()
        if ck and ck.upper() not in (st_norm, badge_norm):
            cov_s0["kicker"] = ck
        elif ck and ck.upper() == badge_norm:
            cov_s0.pop("kicker", None)
        cover_plan["scenes"] = [cov_s0, *scenes[1:]]
    return cover_plan


def _resurface_scene_index(plan: dict) -> int | None:
    """Single source of truth for Slide-2 Resurface scene selection (passed to stage_core.js too!)."""
    scenes = plan.get("scenes") or []
    if len(scenes) <= 1:
        return None
    preferred = {"stat", "big_stat", "compare", "split_compare", "receipt_tear", "thermal_print", "document_zoom", "statement_shock"}
    for i in range(1, len(scenes)):
        if str(scenes[i].get("type", "")).lower() in preferred:
            return i
    return 1


def _slice_assets_for_chunk(assets: dict[str, Any], metas: list[dict], f_start: int, f_end: int) -> dict[str, Any]:
    """Scope asset preloads strictly to scenes inside [f_start, f_end) plus the outgoing transition scene."""
    if not assets or not metas:
        return assets
    t0 = f_start / FPS
    t1 = max(t0, (f_end - 1) / FPS)
    active_idxs: set[int] = set()
    for i, m in enumerate(metas):
        if m["end"] >= t0 - 0.05 and m["start"] <= t1 + 0.05:
            active_idxs.add(i)
            if i > 0:
                active_idxs.add(i - 1)
    if not active_idxs:
        return assets
    sliced: dict[str, Any] = {}
    for k, v in assets.items():
        if k.startswith("cover:"):
            continue
        parts = k.split(":")
        if len(parts) >= 2 and parts[1].isdigit():
            if int(parts[1]) in active_idxs:
                sliced[k] = v
        else:
            sliced[k] = v
    return sliced


class WebStageSession:
    """Persistent headless Chrome/Chromium broadcast render session with deterministic CDP capture."""

    def __init__(self) -> None:
        from playwright.sync_api import sync_playwright
        self._pw = None
        self._browser = None
        self._context = None
        self._page = None
        self._cdp = None
        try:
            self._pw = sync_playwright().start()
            launch_kw: dict = {
                "headless": True,
                "args": [
                    "--allow-file-access-from-files",
                    "--disable-gpu-vsync",
                    "--disable-dev-shm-usage",
                    "--disable-background-timer-throttling",
                    "--disable-renderer-backgrounding",
                    "--font-render-hinting=none",
                    "--force-color-profile=srgb",
                ],
            }
            exe = _find_chromium_executable(self._pw)
            if exe and exe != self._pw.chromium.executable_path:
                launch_kw["executable_path"] = exe
            self._browser = self._pw.chromium.launch(**launch_kw)
            self._context = self._browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
            self._page = self._context.new_page()
            self._cdp = self._context.new_cdp_session(self._page)
            self._page.goto(WEB_STAGE_HTML.resolve().as_uri(), wait_until="load")
            self.fonts_ok = bool(self._page.evaluate("""async () => {
                await Promise.allSettled([
                    document.fonts.load('400 48px "Instrument Serif"'),
                    document.fonts.load('italic 400 48px "Instrument Serif"'),
                    document.fonts.load('600 32px "Inter"'),
                    document.fonts.load('700 32px "Inter"'),
                    document.fonts.load('600 40px "Newsreader"'),
                    document.fonts.load('700 18px "IBM Plex Mono"'),
                ]);
                await document.fonts.ready;
                const loaded = new Set(
                    Array.from(document.fonts)
                        .filter(f => f.status === 'loaded')
                        .map(f => String(f.family || '').replace(/^["']|["']$/g, ''))
                );
                return ['Instrument Serif', 'IBM Plex Mono', 'Inter', 'Newsreader'].every(n => loaded.has(n));
            }"""))
        except Exception:
            self.close()
            raise

    def close(self) -> None:
        if self._cdp is not None:
            try:
                self._cdp.detach()
            except Exception:
                pass
        if self._page is not None:
            try:
                self._page.close()
            except Exception:
                pass
        for obj in (self._context, self._browser, self._pw):
            if obj is None:
                continue
            try:
                obj.close() if hasattr(obj, "close") else obj.stop()
            except Exception:
                pass
        self._cdp = self._page = self._context = self._browser = self._pw = None

    def __enter__(self) -> "WebStageSession":
        return self

    def __exit__(self, *args) -> None:
        self.close()

    def init_stage(self, plan: dict, audio: dict, assets: dict[str, Any],
                   mode: str = "video", stage_x: int = 64,
                   hide_caps: bool = False, hide_rail: bool = False, hide_masthead: bool = False,
                   carousel_total: int | None = None, carousel_slide_num: int | None = None,
                   safe_zone: str = "ig") -> None:
        slim_audio = {
            "total": audio["total"],
            "scenes": audio["scenes"],
            "events": audio.get("events", []),
            "chunks": audio.get("chunks", []),
            "vo_env": audio.get("vo_env", []),
        }
        self._page.evaluate(
            "(payload) => window.__init(payload)",
            {
                "plan": plan, "audio": slim_audio, "assets": assets, "mode": mode,
                "stageX": stage_x, "hideCaps": hide_caps, "hideRail": hide_rail, "hideMasthead": hide_masthead,
                "carouselTotal": carousel_total, "carouselSlideNum": carousel_slide_num, "safeZone": safe_zone,
            },
        )
        self._page.evaluate("async () => { if (window.__waitAssetsReady) await window.__waitAssetsReady(); }")

    def precompute_scene_fits(self) -> None:
        """Warm FIT_BY_SCENE across all scenes so multi-worker chunk boundaries never snap-zoom."""
        self._page.evaluate("() => { if (window.__precomputeSceneFits) window.__precomputeSceneFits(); }")

    def render_frame_jpeg(self, frame_idx: int, t: float, quality: int = 95,
                          forced_scene: int | None = None, forced_lt: float | None = None) -> bytes:
        self._page.evaluate(
            "([f, t, s, lt]) => window.__renderFrame(f, t, s, lt)",
            [frame_idx, float(t), forced_scene, forced_lt],
        )
        res = self._cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": quality, "optimizeForSpeed": True})
        return base64.b64decode(res["data"])

    def render_frame_png(self, frame_idx: int, t: float,
                         forced_scene: int | None = None, forced_lt: float | None = None) -> bytes:
        self._page.evaluate(
            "([f, t, s, lt]) => window.__renderFrame(f, t, s, lt)",
            [frame_idx, float(t), forced_scene, forced_lt],
        )
        res = self._cdp.send("Page.captureScreenshot", {"format": "png", "optimizeForSpeed": True})
        return base64.b64decode(res["data"])

    def render_blurred_frame(self, frame_idx: int, t: float, capture_format: str = "png",
                             subframes: int = 5, quality: int = 95, scene_start: float = 0.0) -> bytes:
        """Cut-clamped linear-light micro-shutter accumulation blur (zero cross-cut ghosting, zero sRGB dark halos)."""
        dt = 0.28 / FPS
        acc = None
        min_t = max(0.0, float(scene_start))
        for k in range(subframes):
            frac = k / max(1, subframes - 1)
            t_sub = max(min_t, t - dt * (1.0 - frac))
            raw = self.render_frame_png(frame_idx, t_sub) if capture_format == "png" else self.render_frame_jpeg(frame_idx, t_sub, quality=quality)
            srgb = np.asarray(Image.open(io.BytesIO(raw)).convert("RGB"), dtype=np.float32) / 255.0
            # Approximate linear-light accumulation (gamma 2.2) to avoid dark edge halos on paper/ink edges
            lin = np.power(np.clip(srgb, 0.0, 1.0), 2.2)
            acc = lin if acc is None else (acc + lin)
        avg = np.clip(np.power(np.clip(acc / subframes, 0.0, 1.0), 1.0 / 2.2) * 255.0 + 0.5, 0, 255).astype(np.uint8)
        buf = io.BytesIO()
        if capture_format == "png":
            Image.fromarray(avg).save(buf, format="PNG", compress_level=1)
        else:
            Image.fromarray(avg).save(buf, format="JPEG", quality=quality)
        return buf.getvalue()

    def render_blurred_frame_jpeg(self, frame_idx: int, t: float, subframes: int = 5, quality: int = 95) -> bytes:
        return self.render_blurred_frame(frame_idx, t, capture_format="jpeg", subframes=subframes, quality=quality)

    def render_special_png(self, kind: str, opts: dict | None = None) -> bytes:
        self._page.evaluate("([k, o]) => window.__renderSpecial(k, o)", [kind, opts or {}])
        res = self._cdp.send("Page.captureScreenshot", {"format": "png", "optimizeForSpeed": True})
        return base64.b64decode(res["data"])

    def audit_safe_zone(self) -> dict:
        return dict(self._page.evaluate("() => window.__auditSafeZone()"))


def _render_chunk_worker(args: tuple) -> dict:
    """Worker process encoding a contiguous [f_start, f_end) frame range to a lossless-concat H.264 chunk."""
    (chunk_idx, f_start, f_end, chunk_mp4, plan, slim_audio, assets,
     hide_caps, sample_indices, cut_check_frames, trans_strip_frames,
     dom_audit_frames, blur_frames, lut_path_str, collect_qa, safe_zone, capture_format) = args[:17]

    cap_fmt = "jpeg" if str(capture_format).lower() in ("jpg", "jpeg") else "png"
    vcodec = "mjpeg" if cap_fmt == "jpeg" else "png"
    metas = slim_audio["scenes"]
    chunk_assets = _slice_assets_for_chunk(assets, metas, f_start, f_end)

    qa_thumbs_bytes: list[tuple[float, bytes]] = []
    trans_thumbs_bytes: list[tuple[str, bytes]] = []
    qa_stds: list[float] = []
    cut_stds: list[float] = []
    right_stds: list[float] = []
    bottom_stds: list[float] = []
    frame0_edge = 0.0
    frame0_contrast = 10.0
    min_scene_contrast = 21.0
    min_stage_fill = 1.0
    min_hero_height_px = 9999
    max_hud_spill = 0
    max_stage_overflow = 0
    max_text_collisions = 0
    max_broken_images = 0
    missing_beat_stamps = 0
    tiktok_rail_spill = 0
    dom_violations: list[str] = []

    vf_chain = "eq=contrast=1.03:gamma=0.99:saturation=0.98"
    if lut_path_str and Path(lut_path_str).exists():
        esc_lut = _escape_ffmpeg_filter_path(lut_path_str)
        vf_chain = f"lut3d=file='{esc_lut}':interp=tetrahedral"

    def _scene_idx_at(t_val: float) -> int:
        for i_m, m_obj in enumerate(metas):
            if t_val < m_obj["end"]:
                return i_m
        return max(0, len(metas) - 1)

    err_log = Path(chunk_mp4).with_suffix(".ffmpeg.err")
    with WebStageSession() as sess:
        fonts_ok = sess.fonts_ok
        sess.init_stage(plan, slim_audio, chunk_assets, mode="video", stage_x=64, hide_caps=hide_caps, hide_rail=False, safe_zone=safe_zone)
        if chunk_idx > 0:
            sess.precompute_scene_fits()

        with open(err_log, "wb") as err_fh:
            proc = subprocess.Popen(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "image2pipe", "-vcodec", vcodec, "-framerate", str(FPS), "-i", "-",
                    "-vf", vf_chain,
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-maxrate", "7000k", "-bufsize", "14000k",
                    "-pix_fmt", "yuv420p",
                    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                    "-an", str(chunk_mp4),
                ],
                stdin=subprocess.PIPE, stderr=err_fh,
            )
            assert proc.stdin is not None
            pipe_exc: Exception | None = None
            try:
                for f in range(f_start, f_end):
                    t = f / FPS
                    if f in blur_frames:
                        sc_i = _scene_idx_at(t)
                        sc_start = float(metas[sc_i]["start"]) if metas else 0.0
                        raw_bytes = sess.render_blurred_frame(f, t, capture_format=cap_fmt, subframes=5, quality=95, scene_start=sc_start)
                    elif cap_fmt == "png":
                        raw_bytes = sess.render_frame_png(f, t)
                    else:
                        raw_bytes = sess.render_frame_jpeg(f, t, quality=95)
                    proc.stdin.write(raw_bytes)

                    needs_img = collect_qa and (f in sample_indices or f in cut_check_frames or f in trans_strip_frames)
                    needs_dom = collect_qa and (f in sample_indices or f in dom_audit_frames)
                    if not (needs_img or needs_dom):
                        continue

                    arr = None
                    im = None
                    if needs_img:
                        im = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
                        arr = np.asarray(im, dtype=np.float32)
                        std_v = float(arr.std())
                        if f in cut_check_frames:
                            cut_stds.append(std_v)
                        if f in trans_strip_frames:
                            tbuf = io.BytesIO()
                            im.resize((270, 480), Image.Resampling.LANCZOS).save(tbuf, format="PNG")
                            trans_thumbs_bytes.append((trans_strip_frames[f], tbuf.getvalue()))

                    if needs_dom:
                        audit = sess.audit_safe_zone()
                        max_hud_spill = max(max_hud_spill, int(audit.get("max_hud_spill_px", 0)))
                        max_stage_overflow = max(max_stage_overflow, int(audit.get("max_stage_overflow_px", 0)))
                        max_text_collisions = max(max_text_collisions, int(audit.get("text_collisions", 0)))
                        max_broken_images = max(max_broken_images, int(audit.get("broken_images", 0)))
                        missing_beat_stamps += int(audit.get("missing_beat_stamps", 0))
                        tiktok_rail_spill = max(tiktok_rail_spill, int(audit.get("tiktok_rail_spill_px", 0)))

                        frame_cr = float(audit.get("min_contrast_ratio", 10.0))
                        hboxes = audit.get("headline_boxes") or []
                        if any(b.get("over_photo") for b in hboxes):
                            if arr is None:
                                im = Image.open(io.BytesIO(raw_bytes)).convert("RGB")
                                arr = np.asarray(im, dtype=np.float32)
                            pix_cr = _sample_headline_pixel_contrast(arr, hboxes)
                            if pix_cr is not None:
                                frame_cr = min(frame_cr, pix_cr)
                                if pix_cr < 4.5:
                                    dom_violations.append(f"photo-headline pixel contrast {pix_cr:.2f}:1 < 4.5:1")
                        min_scene_contrast = min(min_scene_contrast, frame_cr)
                        if f in sample_indices:
                            min_stage_fill = min(min_stage_fill, float(audit.get("stage_fill_ratio", 0.65)))
                            min_hero_height_px = min(min_hero_height_px, int(audit.get("hero_height_px", 320)))
                        if audit.get("violations"):
                            dom_violations.extend(audit["violations"])

                    if collect_qa and f in sample_indices and arr is not None and im is not None:
                        qa_stds.append(float(arr.std()))
                        idx = _scene_idx_at(t)
                        lt = max(0.0, t - metas[idx]["start"])
                        if f == 0:
                            gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
                            gx = np.abs(np.diff(gray, axis=1))
                            gy = np.abs(np.diff(gray, axis=0))
                            frame0_edge = round(float(((gx[:-1, :] + gy[:, :-1]) >= 18.0).mean()), 4)
                            frame0_contrast = min(float(audit.get("contrast_ratio", 10.0)), frame_cr)
                        if f"bg:{idx}" not in assets and lt >= 0.24:
                            right_stds.append(float(arr[240:1380, 924:1070].std()))
                            bottom_stds.append(float(arr[1430:1880, 64:1016].std()))
                        buf = io.BytesIO()
                        im.resize((360, 640), Image.Resampling.LANCZOS).save(buf, format="PNG")
                        qa_thumbs_bytes.append((sample_indices[f], buf.getvalue()))
            except BrokenPipeError as exc:
                pipe_exc = exc
            finally:
                try:
                    proc.stdin.close()
                except Exception:
                    pass
                proc.wait()
        if proc.returncode != 0 or pipe_exc is not None:
            err_txt = err_log.read_text(errors="replace") if err_log.exists() else str(pipe_exc or "")
            raise RuntimeError(f"FFmpeg chunk {chunk_idx} failed (rc={proc.returncode}): {err_txt}")

    return {
        "chunk_idx": chunk_idx, "chunk_mp4": str(chunk_mp4), "fonts_ok": fonts_ok,
        "qa_thumbs_bytes": qa_thumbs_bytes, "trans_thumbs_bytes": trans_thumbs_bytes,
        "qa_stds": qa_stds, "cut_stds": cut_stds,
        "right_stds": right_stds, "bottom_stds": bottom_stds, "frame0_edge": frame0_edge,
        "frame0_contrast": frame0_contrast, "min_scene_contrast": min_scene_contrast,
        "min_stage_fill": min_stage_fill, "min_hero_height_px": min_hero_height_px if min_hero_height_px < 9999 else 320,
        "max_hud_spill": max_hud_spill, "max_broken_images": max_broken_images,
        "max_stage_overflow": max_stage_overflow, "max_text_collisions": max_text_collisions,
        "missing_beat_stamps": missing_beat_stamps, "tiktok_rail_spill": tiktok_rail_spill,
        "dom_violations": dom_violations,
    }


def _chunk_ranges(total_frames: int, n_workers: int, metas: list[dict], force_split_frame: int | None = None) -> list[tuple[int, int]]:
    """Split [0, total_frames) across workers strictly at scene-start cut frames (+ optional forced splice frame)."""
    if (n_workers <= 1 or len(metas) <= 1) and not force_split_frame:
        return [(0, total_frames)]
    cuts = sorted({
        f for m in metas[:-1]
        if 0 < (f := int(math.ceil(m["end"] * FPS - 1e-9))) < total_frames
    })
    chosen: list[int] = []
    if force_split_frame and 0 < force_split_frame < total_frames:
        chosen.append(force_split_frame)
    if n_workers > 1 and cuts:
        for wi in range(1, n_workers):
            target = total_frames * wi / n_workers
            best = min(cuts, key=lambda c: abs(c - target))
            if best not in chosen and (not force_split_frame or abs(best - force_split_frame) > 30):
                chosen.append(best)
    bounds = [0, *sorted(chosen), total_frames]
    return [(bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1) if bounds[i] < bounds[i + 1]]


def _concat_chunks_ffmpeg(chunk_paths: list[str | Path], target_mp4: Path, master_audio: Path | None, td: Path, tag: str) -> None:
    if len(chunk_paths) == 1:
        v_in = ["-i", str(chunk_paths[0])]
    else:
        cfile = td / f"concat_{tag}.txt"
        esc_q = lambda p: Path(p).resolve().as_posix().replace("'", "'\\''")
        cfile.write_text("\n".join(f"file '{esc_q(p)}'" for p in chunk_paths) + "\n")
        v_in = ["-f", "concat", "-safe", "0", "-i", str(cfile)]
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *v_in]
    if master_audio is not None:
        cmd += ["-i", str(master_audio), "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-shortest", "-movflags", "+faststart", str(target_mp4)]
    else:
        cmd += ["-c:v", "copy", "-an", str(target_mp4)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg concat ({tag}) failed (rc={res.returncode}): {res.stderr.strip()}")


def write_preview_html(out_dir: Path, plan: dict, metas: list[dict], safe_zone: str = "ig") -> Path:
    """Emit a standalone zero-build interactive frame scrubber & IG/TikTok/YT safe-zone inspector (preview.html)."""
    scenes = plan.get("scenes") or []
    cuts = []
    for i, m in enumerate(metas):
        sc = scenes[i] if i < len(scenes) else {}
        cuts.append({
            "idx": i,
            "start": round(float(m["start"]), 3),
            "dur": round(float(m["dur"]), 2),
            "type": str(sc.get("type", "scene")),
            "label": str(sc.get("title") or sc.get("headline") or sc.get("kicker") or f"Scene {i+1}")[:44],
        })
    title_safe = str(plan.get("title") or "Exhibit B Preview").replace("<", "&lt;").replace(">", "&gt;")
    cuts_json = json.dumps(cuts).replace("</", "<\\/")
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>{title_safe} — Apex Studio v13.0 Preview</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: #0E131D; color: #F5EFE3; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; display: flex; min-height: 100vh; padding: 20px; gap: 24px; justify-content: center; align-items: flex-start; flex-wrap: wrap; }}
  .phone {{ position: relative; width: 390px; aspect-ratio: 9 / 16; background: #000; border-radius: 14px; overflow: hidden; box-shadow: 0 24px 60px rgba(0,0,0,0.6); border: 1px solid rgba(255,255,255,0.12); }}
  video {{ width: 100%; height: 100%; display: block; object-fit: cover; }}
  .hud {{ position: absolute; inset: 0; pointer-events: none; display: none; }}
  .hud.on {{ display: block; }}
  .hud .zone {{ position: absolute; background: rgba(198, 40, 40, 0.22); border: 1px dashed rgba(242, 197, 107, 0.85); color: #F2C56B; font-size: 10px; padding: 4px 6px; letter-spacing: 0.08em; }}
  .panel {{ width: 420px; max-width: 100%; display: flex; flex-direction: column; gap: 14px; }}
  h1 {{ font-size: 16px; letter-spacing: 0.06em; color: #F2C56B; }}
  .row {{ display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }}
  button {{ background: #1B2435; color: #F5EFE3; border: 1px solid #303E57; padding: 8px 12px; border-radius: 4px; cursor: pointer; font: inherit; font-size: 12px; }}
  button.active {{ background: #C62828; border-color: #C62828; color: #fff; font-weight: 700; }}
  input[type=range] {{ width: 100%; accent-color: #C62828; }}
  .cuts {{ display: flex; flex-direction: column; gap: 6px; max-height: 430px; overflow-y: auto; }}
  .cut-btn {{ text-align: left; display: flex; justify-content: space-between; gap: 8px; width: 100%; padding: 8px 10px; }}
  .meta {{ font-size: 11px; color: #9BA5B8; }}
</style>
</head>
<body>
  <div class="phone">
    <video id="vid" src="final_video.mp4" poster="cover_4x5.png" playsinline preload="auto"></video>
    <div id="hud" class="hud on"></div>
  </div>
  <div class="panel">
    <h1>EXHIBIT B APEX STUDIO v15.0 // SCRUBBER</h1>
    <div class="meta">{title_safe} &bull; 30fps CFR BT.709 &bull; Space: Play &bull; &larr;/&rarr;: &plusmn;1f</div>
    <div class="row">
      <button id="playBtn">PLAY</button>
      <button id="prevF">-1f</button>
      <button id="nextF">+1f</button>
      <span id="tc" style="font-size:13px;color:#F2C56B;">00.00s (f0)</span>
    </div>
    <input id="scrub" type="range" min="0" max="1" step="0.033333" value="0" />
    <div class="row">
      <span class="meta">SAFE-ZONE HUD:</span>
      <button class="sz" data-sz="off">OFF</button>
      <button class="sz" data-sz="ig">IG</button>
      <button class="sz" data-sz="tiktok">TIKTOK</button>
      <button class="sz" data-sz="yt">YT</button>
      <button class="sz" data-sz="universal">UNIVERSAL</button>
    </div>
    <div class="cuts" id="cuts"></div>
  </div>
<script>
const FPS = {FPS};
const CUTS = {cuts_json};
const ZONES = {{
  off: [],
  ig: [
    ['TOP 220px', 0, 0, 100, 11.46],
    ['IG RIGHT RAIL', 85.2, 18, 14.8, 64],
    ['IG BOTTOM 420px', 0, 78.1, 100, 21.9],
  ],
  tiktok: [
    ['TOP 220px', 0, 0, 100, 11.46],
    ['TIKTOK RAIL 300px', 72.2, 18, 27.8, 64],
    ['TIKTOK BOTTOM 540px', 0, 71.9, 100, 28.1],
  ],
  yt: [
    ['TOP 220px', 0, 0, 100, 11.46],
    ['YT RAIL', 85.2, 20, 14.8, 60],
    ['YT BOTTOM 440px', 0, 77.1, 100, 22.9],
  ],
  universal: [
    ['TOP 220px', 0, 0, 100, 11.46],
    ['UNIVERSAL RAIL 300px', 72.2, 18, 27.8, 64],
    ['UNIVERSAL BOTTOM 540px', 0, 71.9, 100, 28.1],
  ],
}};
const vid = document.getElementById('vid');
const scrub = document.getElementById('scrub');
const tc = document.getElementById('tc');
const hud = document.getElementById('hud');
const playBtn = document.getElementById('playBtn');
function renderHud(sz) {{
  document.querySelectorAll('.sz').forEach(b => b.classList.toggle('active', b.dataset.sz === sz));
  const list = ZONES[sz] || [];
  hud.classList.toggle('on', list.length > 0);
  hud.innerHTML = list.map(([lbl, l, t, w, h]) =>
    `<div class="zone" style="left:${{l}}%;top:${{t}}%;width:${{w}}%;height:${{h}}%;">${{lbl}}</div>`
  ).join('');
}}
function syncUI() {{
  const t = vid.currentTime || 0;
  scrub.value = t;
  tc.textContent = `${{t.toFixed(2)}}s (f${{Math.round(t * FPS)}})`;
  document.querySelectorAll('.cut-btn').forEach((b, i) => {{
    const c = CUTS[i];
    const nxt = CUTS[i + 1] ? CUTS[i + 1].start : 9999;
    b.classList.toggle('active', t >= c.start - 0.02 && t < nxt - 0.02);
  }});
}}
vid.addEventListener('loadedmetadata', () => {{ scrub.max = vid.duration || 1; syncUI(); }});
vid.addEventListener('timeupdate', syncUI);
vid.addEventListener('play', () => {{ playBtn.textContent = 'PAUSE'; }});
vid.addEventListener('pause', () => {{ playBtn.textContent = 'PLAY'; }});
playBtn.onclick = () => vid.paused ? vid.play() : vid.pause();
scrub.oninput = () => {{ vid.pause(); vid.currentTime = Number(scrub.value); syncUI(); }};
document.getElementById('prevF').onclick = () => {{ vid.pause(); vid.currentTime = Math.max(0, vid.currentTime - 1 / FPS); syncUI(); }};
document.getElementById('nextF').onclick = () => {{ vid.pause(); vid.currentTime = Math.min(vid.duration || 0, vid.currentTime + 1 / FPS); syncUI(); }};
document.querySelectorAll('.sz').forEach(b => b.onclick = () => renderHud(b.dataset.sz));
document.getElementById('cuts').innerHTML = CUTS.map(c =>
  `<button class="cut-btn" data-t="${{c.start}}"><span><b>S${{c.idx + 1}}</b> ${{c.type}} — ${{c.label}}</span><span class="meta">${{c.start.toFixed(1)}}s</span></button>`
).join('');
document.querySelectorAll('.cut-btn').forEach(b => b.onclick = () => {{ vid.pause(); vid.currentTime = Number(b.dataset.t); syncUI(); }});
window.addEventListener('keydown', e => {{
  if (e.code === 'Space') {{ e.preventDefault(); playBtn.click(); }}
  else if (e.code === 'ArrowLeft') {{ e.preventDefault(); document.getElementById('prevF').click(); }}
  else if (e.code === 'ArrowRight') {{ e.preventDefault(); document.getElementById('nextF').click(); }}
}});
renderHud({json.dumps(safe_zone)});
</script>
</body>
</html>
"""
    p = out_dir / "preview.html"
    p.write_text(html, encoding="utf-8")
    return p


def render_web_episode(
    plan: dict, audio: dict, out_dir: Path,
    make_carousel: bool = True, clean_video: bool = False, workers: int | None = None,
    body_out_mp4: Path | None = None, plan_dir: Path | None = None, safe_zone: str = "ig",
    capture_format: str = "jpeg",
) -> dict:
    """Render full 1080x1920 30fps MP4 (w/ 33^3 LUT), covers, Story card, Slide-2 Resurface carousel, preview.html & DOM QA."""
    t_start = time.monotonic()
    out_mp4 = out_dir / "final_video.mp4"
    cover_path = out_dir / "cover.png"
    cover_4x5_path = out_dir / "cover_4x5.png"
    story_card_path = out_dir / "story_card.png"
    total_frames = max(1, int(math.ceil(audio["total"] * FPS)))
    metas = audio["scenes"]

    slim_audio = {
        "total": audio["total"], "scenes": audio["scenes"],
        "events": audio.get("events", []), "chunks": audio.get("chunks", []),
        "vo_env": audio.get("vo_env", []),
    }

    # Visual QA thumbnails (Frame 0 + 1 midpoint per scene + last frame) + multi-frame DOM checkpoints
    sample_indices: dict[int, float] = {0: 0.0}
    dom_audit_frames: set[int] = {0, total_frames - 1}
    for m, sc, ev in zip(metas, plan.get("scenes", []), audio.get("events", []) or [{} for _ in metas]):
        fi_mid = min(total_frames - 1, max(1, int((m["start"] + m["dur"] * 0.54) * FPS)))
        sample_indices[fi_mid] = round(fi_mid / FPS, 2)
        for frac in (0.22, 0.54, 0.88):
            dom_audit_frames.add(min(total_frames - 1, max(0, int((m["start"] + m["dur"] * frac) * FPS))))
        if sc.get("stamp"):
            bf = min(total_frames - 1, int(math.ceil((m["start"] + float(ev.get("stamp_at", 0.5)) + 0.35) * FPS)))
            dom_audit_frames.add(bf)
        for b in (ev.get("beats") or []):
            bf = min(total_frames - 1, int(math.ceil((m["start"] + float(b.get("at_s", 0.5)) + 0.35) * FPS)))
            dom_audit_frames.add(bf)
    sample_indices[total_frames - 1] = round((total_frames - 1) / FPS, 2)

    # Dense ±6f cut-integrity check & ±3f transition strip capture (exact ceil frame alignment!)
    cut_check_frames: set[int] = {0, total_frames - 1}
    trans_strip_frames: dict[int, str] = {}
    for ci, m in enumerate(metas[1:], start=1):
        cf = int(math.ceil(m["start"] * FPS - 1e-9))
        for off in (-6, -3, -1, 0, 1, 3, 6):
            if 0 <= cf + off < total_frames:
                cut_check_frames.add(cf + off)
        for off in (-3, 0, 3):
            if 0 <= cf + off < total_frames and len(trans_strip_frames) < 24:
                trans_strip_frames[cf + off] = f"C{ci} {off:+d}f"

    blur_frames = _fast_motion_frames(plan, metas, audio.get("events", []), total_frames)
    lut_path_str = ""
    if plan.get("grade", True) is not False:
        try:
            lut_kind = "noir" if str(plan.get("theme", "paper")).lower() in ("noir", "blueprint") else "day"
            lut_path_str = str(ensure_lut(lut_kind).resolve())
        except Exception:
            lut_path_str = ""

    cpu_n = max(1, os.cpu_count() or 1)
    if workers is not None:
        n_workers = max(1, int(workers))
    elif total_frames >= 150:
        n_workers = min(6, cpu_n)
    elif total_frames >= 60 and len(metas) >= 2:
        n_workers = min(2, cpu_n)
    else:
        n_workers = 1

    # Optional splice point after Scene 0->1 transition finishes (+8f) for 10x faster --hook-variants
    body_split_frame: int | None = None
    if body_out_mp4 is not None and len(metas) >= 2:
        cand_split = int(math.ceil(metas[1]["start"] * FPS - 1e-9)) + 8
        if cand_split < total_frames - 15:
            body_split_frame = cand_split

    carousel_paths: list[Path] = []
    packaging_audit = {
        "max_overflow_px": 0,
        "max_collisions": 0,
        "max_broken_images": 0,
        "min_contrast_ratio": 21.0,
        "violations": [],
        "passed": True,
    }

    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        assets = _prepare_web_assets(plan, tp, plan_dir=plan_dir)

        def _encode_video_pass(target_mp4: Path, hide_caps: bool, collect_qa: bool, save_body: Path | None = None) -> dict:
            ranges = _chunk_ranges(total_frames, n_workers, metas, force_split_frame=body_split_frame if save_body else None)
            jobs = [
                (
                    wi, f0, f1, tp / f"chunk_{'c' if hide_caps else 'm'}_{wi}.mp4",
                    plan, slim_audio, assets, hide_caps, sample_indices, cut_check_frames,
                    trans_strip_frames if collect_qa else {}, dom_audit_frames if collect_qa else set(),
                    blur_frames, lut_path_str, collect_qa, safe_zone, capture_format,
                )
                for wi, (f0, f1) in enumerate(ranges)
            ]
            if len(jobs) == 1:
                results = [_render_chunk_worker(jobs[0])]
            else:
                ctx = multiprocessing.get_context("spawn")
                with concurrent.futures.ProcessPoolExecutor(max_workers=len(jobs), mp_context=ctx) as ex:
                    results = list(ex.map(_render_chunk_worker, jobs))
            results.sort(key=lambda r: r["chunk_idx"])

            _concat_chunks_ffmpeg([r["chunk_mp4"] for r in results], target_mp4, Path(audio["master"]), tp, "c" if hide_caps else "m")
            if save_body is not None and body_split_frame is not None and len(results) >= 2:
                body_chunks = [r["chunk_mp4"] for r, (f0, _) in zip(results, ranges) if f0 >= body_split_frame]
                if body_chunks:
                    _concat_chunks_ffmpeg(body_chunks, save_body, None, tp, "body")

            agg_thumbs: list[tuple[float, Image.Image]] = []
            agg_trans: list[tuple[str, Image.Image]] = []
            for r in results:
                for ts, b in r["qa_thumbs_bytes"]:
                    agg_thumbs.append((ts, Image.open(io.BytesIO(b)).convert("RGB")))
                for lbl, b in r["trans_thumbs_bytes"]:
                    agg_trans.append((lbl, Image.open(io.BytesIO(b)).convert("RGB")))
            agg_thumbs.sort(key=lambda x: x[0])
            return {
                "fonts_ok": all(r["fonts_ok"] for r in results),
                "qa_thumbs": agg_thumbs,
                "trans_thumbs": agg_trans,
                "qa_stds": [v for r in results for v in r["qa_stds"]],
                "cut_stds": [v for r in results for v in r["cut_stds"]],
                "right_stds": [v for r in results for v in r["right_stds"]],
                "bottom_stds": [v for r in results for v in r["bottom_stds"]],
                "frame0_edge": next((r["frame0_edge"] for r in results if r["frame0_edge"] > 0), 0.0),
                "frame0_contrast": next((r["frame0_contrast"] for r in results if r["chunk_idx"] == 0), 10.0),
                "min_scene_contrast": min((r["min_scene_contrast"] for r in results), default=10.0),
                "min_stage_fill": min((r["min_stage_fill"] for r in results), default=0.65),
                "min_hero_height_px": min((int(r.get("min_hero_height_px", 320)) for r in results), default=320),
                "max_hud_spill": max((r["max_hud_spill"] for r in results), default=0),
                "max_stage_overflow": max((r["max_stage_overflow"] for r in results), default=0),
                "max_text_collisions": max((r["max_text_collisions"] for r in results), default=0),
                "max_broken_images": max((int(r.get("max_broken_images", 0)) for r in results), default=0),
                "missing_beat_stamps": sum(int(r["missing_beat_stamps"]) for r in results),
                "tiktok_rail_spill": max((int(r.get("tiktok_rail_spill", 0)) for r in results), default=0),
                "dom_violations": sorted({v for r in results for v in r["dom_violations"]})[:12],
            }

        main_res = _encode_video_pass(out_mp4, hide_caps=False, collect_qa=True, save_body=body_out_mp4)
        if clean_video:
            _encode_video_pass(out_dir / "final_video_clean.mp4", hide_caps=True, collect_qa=False)

        def _record_pkg_audit(tag: str, sess: WebStageSession) -> None:
            pa = sess.audit_safe_zone()
            ov = int(pa.get("max_stage_overflow_px", 0))
            col = int(pa.get("text_collisions", 0))
            bi = int(pa.get("broken_images", 0))
            cr = float(pa.get("min_contrast_ratio", 10.0))
            packaging_audit["max_overflow_px"] = max(packaging_audit["max_overflow_px"], ov)
            packaging_audit["max_collisions"] = max(packaging_audit["max_collisions"], col)
            packaging_audit["max_broken_images"] = max(packaging_audit["max_broken_images"], bi)
            packaging_audit["min_contrast_ratio"] = round(min(packaging_audit["min_contrast_ratio"], cr), 2)
            for v in (pa.get("violations") or []):
                packaging_audit["violations"].append(f"{tag}: {v}")

        want_lut = plan.get("grade", True) is not False
        default_lut_kind = "noir" if str(plan.get("theme", "paper")).lower() in ("noir", "blueprint") else "day"

        def _save_pkg_image(png_bytes: bytes, dst: Path, crop_4x5: bool = False, theme_hint: str | None = None) -> None:
            im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
            if crop_4x5:
                im = im.crop((0, 104, 1080, 1454))
            if want_lut:
                lk = "noir" if str(theme_hint or default_lut_kind).lower() in ("noir", "blueprint", "dark") else "day"
                im = apply_lut_pil(im, lk)
            im.save(dst, format="PNG")

        with WebStageSession() as sess:
            cover_t = min(1.0, audio["total"] * 0.4)
            cover_plan = _make_cover_plan(plan)
            s0_theme = str((cover_plan.get("scenes") or [{}])[0].get("theme") or plan.get("theme", "paper"))

            sess.init_stage(cover_plan, slim_audio, assets, mode="cover", stage_x=64, hide_caps=True, hide_rail=True)
            cov9_png = sess.render_frame_png(int(round(cover_t * FPS)), cover_t, forced_scene=0, forced_lt=cover_t)
            _record_pkg_audit("cover_9x16", sess)
            _save_pkg_image(cov9_png, cover_path, crop_4x5=False, theme_hint=s0_theme)

            sess.init_stage(cover_plan, slim_audio, assets, mode="cover", stage_x=128, hide_caps=True, hide_rail=True)
            cov_png = sess.render_frame_png(int(round(cover_t * FPS)), cover_t, forced_scene=0, forced_lt=cover_t)
            _record_pkg_audit("cover_4x5", sess)
            _save_pkg_image(cov_png, cover_4x5_path, crop_4x5=True, theme_hint=s0_theme)

            sess.init_stage(cover_plan, slim_audio, assets, mode="story", stage_x=128, hide_caps=True, hide_rail=True)
            st_png = sess.render_special_png("story_card")
            _record_pkg_audit("story_card", sess)
            _save_pkg_image(st_png, story_card_path, crop_4x5=False, theme_hint=s0_theme)

            if make_carousel:
                cdir = out_dir / "carousel"
                cdir.mkdir(parents=True, exist_ok=True)
                n_sc = len(plan.get("scenes", []))
                resurf_idx = _resurface_scene_index(plan)
                cand_ev = list(range(1, min(n_sc, 7)))
                if resurf_idx is not None and len(cand_ev) >= 3:
                    ev_indices = [si for si in cand_ev if si != resurf_idx][:4]
                else:
                    ev_indices = cand_ev[:4]
                total_slides = 2 + len(ev_indices) + 1

                sess.init_stage(plan, slim_audio, assets, mode="carousel", stage_x=128, hide_caps=True, hide_rail=True,
                                carousel_total=total_slides, carousel_slide_num=1)
                s1_png = sess.render_special_png("carousel_cover", {"totalSlides": total_slides})
                _record_pkg_audit("slide_01", sess)
                p1 = cdir / "slide_01.png"
                _save_pkg_image(s1_png, p1, crop_4x5=True, theme_hint=s0_theme)
                carousel_paths.append(p1)

                sess._page.evaluate("(n) => window.__setCarouselSlide(n)", 2)
                s2_png = sess.render_special_png("carousel_resurface", {"totalSlides": total_slides, "resurface_idx": resurf_idx})
                _record_pkg_audit("slide_02", sess)
                p2 = cdir / "slide_02.png"
                _save_pkg_image(s2_png, p2, crop_4x5=True, theme_hint=s0_theme)
                carousel_paths.append(p2)

                for out_pos, si in enumerate(ev_indices, start=3):
                    m = metas[si]
                    lt_done = max(2.0, m["dur"] * 0.90)
                    sc_theme = str((plan.get("scenes") or [])[si].get("theme") or plan.get("theme", "paper"))
                    sess._page.evaluate("(n) => window.__setCarouselSlide(n)", out_pos)
                    png_bytes = sess.render_frame_png(int(round((m["start"] + lt_done) * FPS)), m["start"] + lt_done, forced_scene=si, forced_lt=lt_done)
                    _record_pkg_audit(f"slide_{out_pos:02d}", sess)
                    sp = cdir / f"slide_{out_pos:02d}.png"
                    _save_pkg_image(png_bytes, sp, crop_4x5=True, theme_hint=sc_theme)
                    carousel_paths.append(sp)

                sess._page.evaluate("(n) => window.__setCarouselSlide(n)", total_slides)
                closer_png = sess.render_special_png("carousel_closer", {"totalSlides": total_slides})
                _record_pkg_audit(f"slide_{total_slides:02d}", sess)
                p_end = cdir / f"slide_{total_slides:02d}.png"
                _save_pkg_image(closer_png, p_end, crop_4x5=True, theme_hint=default_lut_kind)
                carousel_paths.append(p_end)

    packaging_audit["violations"] = sorted(set(packaging_audit["violations"]))[:10]
    packaging_audit["passed"] = (
        packaging_audit["max_overflow_px"] == 0
        and packaging_audit["max_collisions"] == 0
        and packaging_audit["max_broken_images"] == 0
        and packaging_audit["min_contrast_ratio"] >= 4.5
    )

    preview_path = write_preview_html(out_dir, plan, metas, safe_zone=safe_zone)
    elapsed = max(0.01, time.monotonic() - t_start)
    return {
        "renderer": "web",
        "capture_format": capture_format,
        "workers": n_workers,
        "render_fps": round(total_frames / elapsed, 1),
        "elapsed_s": round(elapsed, 2),
        "motion_blur_frames": len(blur_frames),
        "lut_applied": bool(lut_path_str),
        "body_split_frame": body_split_frame,
        "qa_thumbs": main_res["qa_thumbs"],
        "trans_thumbs": main_res["trans_thumbs"],
        "qa_stds": main_res["qa_stds"],
        "cut_stds": main_res["cut_stds"],
        "right_stds": main_res["right_stds"],
        "bottom_stds": main_res["bottom_stds"],
        "carousel_paths": carousel_paths,
        "story_card_path": story_card_path,
        "preview_html_path": preview_path,
        "packaging_audit": packaging_audit,
        "dom_audit": {
            "max_hud_spill_px": main_res["max_hud_spill"],
            "max_stage_overflow_px": main_res["max_stage_overflow"],
            "max_text_collisions": main_res["max_text_collisions"],
            "max_broken_images": main_res["max_broken_images"],
            "missing_beat_stamps": main_res["missing_beat_stamps"],
            "tiktok_rail_spill_px": main_res["tiktok_rail_spill"],
            "safe_zone": safe_zone,
            "frame0_contrast_ratio": main_res["frame0_contrast"],
            "min_scene_contrast_ratio": round(main_res["min_scene_contrast"], 2),
            "min_stage_fill_ratio": round(main_res["min_stage_fill"], 2),
            "min_hero_height_px": main_res["min_hero_height_px"],
            "fonts_loaded": main_res["fonts_ok"],
            "frame0_edge_density": main_res["frame0_edge"],
            "violations": main_res["dom_violations"],
            "packaging_audit": packaging_audit,
        },
    }


def render_stills_preflight(
    plan: dict, audio: dict | None, out_dir: Path,
    plan_dir: Path | None = None, safe_zone: str = "ig",
) -> dict:
    """Instant ~3-5s visual pre-flight: renders Frame 0, every scene midpoint, cover_4x5.png, qa_sheet.png & DOM audit."""
    t_start = time.monotonic()
    out_dir.mkdir(parents=True, exist_ok=True)
    scenes = plan.get("scenes") or []
    if audio and audio.get("scenes"):
        metas = audio["scenes"]
        slim_audio = {
            "total": audio["total"], "scenes": metas,
            "events": audio.get("events", []), "chunks": audio.get("chunks", []),
            "vo_env": audio.get("vo_env", []),
        }
    else:
        metas = []
        cursor = 0.0
        for idx, sc in enumerate(scenes):
            words = len(str(sc.get("narration", "")).split())
            dur = round(max(2.2, words / 2.32 + float(sc.get("pause_after_s", 0.22))), 2)
            metas.append({"index": idx, "start": round(cursor, 2), "end": round(cursor + dur, 2), "dur": dur, "words": []})
            cursor += dur
        slim_audio = {"total": max(1.0, round(cursor, 2)), "scenes": metas, "events": [], "chunks": [], "vo_env": []}

    qa_thumbs: list[tuple[float, Image.Image]] = []
    max_hud = max_ov = max_col = max_broken = tiktok_spill = 0
    min_contrast = 21.0
    min_fill = 1.0
    min_hero_px = 9999
    violations: list[str] = []
    fonts_ok = True

    with tempfile.TemporaryDirectory() as td:
        assets = _prepare_web_assets(plan, Path(td), plan_dir=plan_dir)
        with WebStageSession() as sess:
            fonts_ok = sess.fonts_ok
            sess.init_stage(plan, slim_audio, assets, mode="video", stage_x=64, hide_caps=False, hide_rail=False, safe_zone=safe_zone)

            sample_pts: list[tuple[int, float, int, float]] = [(0, 0.0, 0, 0.0)]
            for idx, m in enumerate(metas):
                lt = round(max(0.5, m["dur"] * 0.56), 2)
                t_abs = round(m["start"] + lt, 2)
                sample_pts.append((int(round(t_abs * FPS)), t_abs, idx, lt))

            for f_idx, t_abs, s_idx, lt in sample_pts:
                png = sess.render_frame_png(f_idx, t_abs, forced_scene=s_idx, forced_lt=lt)
                im = Image.open(io.BytesIO(png)).convert("RGB")
                arr = np.asarray(im, dtype=np.float32)
                qa_thumbs.append((t_abs, im.resize((360, 640), Image.Resampling.LANCZOS)))
                audit = sess.audit_safe_zone()
                max_hud = max(max_hud, int(audit.get("max_hud_spill_px", 0)))
                max_ov = max(max_ov, int(audit.get("max_stage_overflow_px", 0)))
                max_col = max(max_col, int(audit.get("text_collisions", 0)))
                max_broken = max(max_broken, int(audit.get("broken_images", 0)))
                tiktok_spill = max(tiktok_spill, int(audit.get("tiktok_rail_spill_px", 0)))
                f_cr = float(audit.get("min_contrast_ratio", 10.0))
                hboxes = audit.get("headline_boxes") or []
                if any(b.get("over_photo") for b in hboxes):
                    pix_cr = _sample_headline_pixel_contrast(arr, hboxes)
                    if pix_cr is not None:
                        f_cr = min(f_cr, pix_cr)
                min_contrast = min(min_contrast, f_cr)
                min_fill = min(min_fill, float(audit.get("stage_fill_ratio", 0.65)))
                min_hero_px = min(min_hero_px, int(audit.get("hero_height_px", 320)))
                violations.extend(audit.get("violations") or [])

            cover_t = min(1.0, metas[0]["dur"] * 0.45) if metas else 0.5
            cover_plan = _make_cover_plan(plan)
            sess.init_stage(cover_plan, slim_audio, assets, mode="cover", stage_x=128, hide_caps=True, hide_rail=True)
            cov_png = sess.render_frame_png(int(round(cover_t * FPS)), cover_t, forced_scene=0, forced_lt=cover_t)
            cov_im = Image.open(io.BytesIO(cov_png)).convert("RGB").crop((0, 104, 1080, 1454))
            if plan.get("grade", True) is not False:
                lk = "noir" if str(plan.get("theme", "paper")).lower() in ("noir", "blueprint") else "day"
                cov_im = apply_lut_pil(cov_im, lk)
            cov_im.save(out_dir / "cover_4x5.png")

    elapsed = round(max(0.01, time.monotonic() - t_start), 2)
    return {
        "mode": "stills_preflight",
        "elapsed_s": elapsed,
        "frames_sampled": len(qa_thumbs),
        "qa_thumbs": qa_thumbs,
        "cover_4x5": str(out_dir / "cover_4x5.png"),
        "dom_audit": {
            "max_hud_spill_px": max_hud,
            "max_stage_overflow_px": max_ov,
            "max_text_collisions": max_col,
            "max_broken_images": max_broken,
            "tiktok_rail_spill_px": tiktok_spill,
            "safe_zone": safe_zone,
            "min_scene_contrast_ratio": round(min_contrast, 2),
            "min_stage_fill_ratio": round(min_fill, 2),
            "min_hero_height_px": min_hero_px if min_hero_px < 9999 else 320,
            "fonts_loaded": fonts_ok,
            "violations": sorted(set(violations))[:12],
        },
    }


def render_hook_variant_web(
    v_plan: dict, v_audio: dict, body_mp4: Path, out_mp4: Path, out_cover_4x5: Path,
    base_res: dict, plan_dir: Path | None = None, safe_zone: str = "ig",
    capture_format: str = "jpeg",
) -> dict:
    """Fast Scene-0-only hook-variant renderer: renders only [0, s1_start+8f), stream-copies body_mp4 (~10x faster)."""
    metas = v_audio["scenes"]
    total_frames = max(1, int(math.ceil(v_audio["total"] * FPS)))
    head_end = min(total_frames, int(math.ceil(metas[1]["start"] * FPS - 1e-9)) + 8) if len(metas) >= 2 else total_frames

    slim_audio = {
        "total": v_audio["total"], "scenes": v_audio["scenes"],
        "events": v_audio.get("events", []), "chunks": v_audio.get("chunks", []),
        "vo_env": v_audio.get("vo_env", []),
    }
    sample_indices = {0: 0.0, min(head_end - 1, max(1, int(metas[0]["dur"] * 0.54 * FPS))): round(metas[0]["dur"] * 0.54, 2)}
    dom_audit_frames: set[int] = {0}
    for frac in (0.22, 0.54, 0.88):
        dom_audit_frames.add(min(head_end - 1, max(0, int(metas[0]["dur"] * frac * FPS))))
    s0_ev = (v_audio.get("events") or [{}])[0]
    for b in (s0_ev.get("beats") or []):
        dom_audit_frames.add(min(head_end - 1, int(math.ceil((float(b.get("at_s", 0.5)) + 0.35) * FPS))))

    cut_check_frames = {0}
    if len(metas) >= 2:
        cf = int(math.ceil(metas[1]["start"] * FPS - 1e-9))
        for off in (-6, -3, -1, 0, 1, 3, 6):
            if 0 <= cf + off < head_end:
                cut_check_frames.add(cf + off)

    blur_frames = _fast_motion_frames(v_plan, metas[:2], (v_audio.get("events") or [])[:2], head_end)
    lut_path_str = ""
    if v_plan.get("grade", True) is not False:
        try:
            lut_kind = "noir" if str(v_plan.get("theme", "paper")).lower() in ("noir", "blueprint") else "day"
            lut_path_str = str(ensure_lut(lut_kind).resolve())
        except Exception:
            lut_path_str = ""

    v_pkg_audit = {"max_overflow_px": 0, "max_collisions": 0, "max_broken_images": 0, "min_contrast_ratio": 21.0, "violations": [], "passed": False}
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        assets = _prepare_web_assets(v_plan, tp, plan_dir=plan_dir)
        head_mp4 = tp / "head_s0.mp4"
        h_res = _render_chunk_worker((
            0, 0, head_end, head_mp4, v_plan, slim_audio, assets, False,
            sample_indices, cut_check_frames, {}, dom_audit_frames, blur_frames, lut_path_str, True, safe_zone, capture_format,
        ))
        chunks = [head_mp4, body_mp4] if (body_mp4.exists() and head_end < total_frames) else [head_mp4]
        _concat_chunks_ffmpeg(chunks, out_mp4, Path(v_audio["master"]), tp, "hv")

        with WebStageSession() as sess:
            cover_t = min(1.0, metas[0]["dur"] * 0.45)
            cover_plan = _make_cover_plan(v_plan)
            sess.init_stage(cover_plan, slim_audio, assets, mode="cover", stage_x=128, hide_caps=True, hide_rail=True)
            cov_png = sess.render_frame_png(int(round(cover_t * FPS)), cover_t, forced_scene=0, forced_lt=cover_t)
            pa = sess.audit_safe_zone()
            v_pkg_audit = {
                "max_overflow_px": int(pa.get("max_stage_overflow_px", 0)),
                "max_collisions": int(pa.get("text_collisions", 0)),
                "max_broken_images": int(pa.get("broken_images", 0)),
                "min_contrast_ratio": round(float(pa.get("min_contrast_ratio", 10.0)), 2),
                "violations": list(pa.get("violations") or [])[:8],
            }
            v_pkg_audit["passed"] = (
                v_pkg_audit["max_overflow_px"] == 0
                and v_pkg_audit["max_collisions"] == 0
                and v_pkg_audit["max_broken_images"] == 0
                and v_pkg_audit["min_contrast_ratio"] >= 4.5
            )
            cov_im = Image.open(io.BytesIO(cov_png)).convert("RGB").crop((0, 104, 1080, 1454))
            if v_plan.get("grade", True) is not False:
                s0_th = str((cover_plan.get("scenes") or [{}])[0].get("theme") or v_plan.get("theme", "paper"))
                lk = "noir" if s0_th.lower() in ("noir", "blueprint") else "day"
                cov_im = apply_lut_pil(cov_im, lk)
            cov_im.save(out_cover_4x5)

    base_da = base_res.get("dom_audit") or {}
    return {
        "qa_stds": h_res["qa_stds"] + list(base_res.get("qa_stds") or [])[1:],
        "cut_stds": h_res["cut_stds"] + list(base_res.get("cut_stds") or [])[1:],
        "right_stds": h_res["right_stds"] + list(base_res.get("right_stds") or []),
        "bottom_stds": h_res["bottom_stds"] + list(base_res.get("bottom_stds") or []),
        "packaging_audit": v_pkg_audit,
        "dom_audit": {
            "max_hud_spill_px": max(h_res["max_hud_spill"], int(base_da.get("max_hud_spill_px", 0))),
            "max_stage_overflow_px": max(h_res["max_stage_overflow"], int(base_da.get("max_stage_overflow_px", 0))),
            "max_text_collisions": max(h_res["max_text_collisions"], int(base_da.get("max_text_collisions", 0))),
            "max_broken_images": max(int(h_res.get("max_broken_images", 0)), int(base_da.get("max_broken_images", 0))),
            "missing_beat_stamps": h_res["missing_beat_stamps"] + int(base_da.get("missing_beat_stamps", 0)),
            "tiktok_rail_spill_px": max(int(h_res.get("tiktok_rail_spill", 0)), int(base_da.get("tiktok_rail_spill_px", 0))),
            "safe_zone": safe_zone,
            "frame0_contrast_ratio": h_res["frame0_contrast"],
            "min_scene_contrast_ratio": min(h_res["min_scene_contrast"], float(base_da.get("min_scene_contrast_ratio", 10.0))),
            "min_hero_height_px": min(int(h_res.get("min_hero_height_px", 320)), int(base_da.get("min_hero_height_px", 320))),
            "fonts_loaded": bool(h_res["fonts_ok"] and base_da.get("fonts_loaded", True)),
            "frame0_edge_density": h_res["frame0_edge"],
            "violations": sorted(set(h_res["dom_violations"] + list(base_da.get("violations") or [])))[:12],
            "packaging_audit": v_pkg_audit,
        },
    }
