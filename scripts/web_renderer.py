#!/usr/bin/env python3
"""Chromium HTML5/SVG/CSS-3D Broadcast Renderer for Exhibit B Apex Studio v8.0.

Drives web_stage/stage.html deterministically frame-by-frame via Playwright + CDP
(auto-detecting Playwright Chromium OR system google-chrome / chromium) piped to FFmpeg
with multi-core scene-cut chunk parallelism, full-stage DOM overflow & WCAG contrast auditing,
conversion-engineered 4:5 Companion Carousel (Cover + Evidence + Closer), and 9:16 Story Card.
"""

from __future__ import annotations

import base64
import concurrent.futures
import importlib.util
import io
import math
import multiprocessing
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image

from audio_engine import SR
from lut_gen import ensure_lut
from visual_primitives import FPS, H, W, load_cover_plate, load_cutout_plate, make_xray_twin

WEB_STAGE_HTML = Path(__file__).resolve().parent.parent / "web_stage" / "stage.html"


def _find_chromium_executable(playwright_obj=None) -> str | None:
    """Resolve Chrome/Chromium binary: CHROME_PATH -> Playwright Chromium -> system google-chrome/chromium."""
    env_p = os.environ.get("CHROME_PATH", "").strip()
    if env_p and Path(env_p).exists():
        return env_p
    if playwright_obj is not None:
        try:
            exe = playwright_obj.chromium.executable_path
            if exe and Path(exe).exists():
                return exe
        except Exception:
            pass
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        hit = shutil.which(name)
        if hit and Path(hit).exists():
            return hit
    return None


def is_web_renderer_available() -> tuple[bool, str]:
    """Check whether Playwright + headless Chrome/Chromium are ready on this machine."""
    if importlib.util.find_spec("playwright") is None:
        return False, "playwright package not installed"
    if not WEB_STAGE_HTML.exists():
        return False, f"missing {WEB_STAGE_HTML}"
    # Fast path avoids spinning up Playwright's event loop before ProcessPoolExecutor
    exe = _find_chromium_executable(None)
    if exe:
        return True, exe
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            exe = _find_chromium_executable(p)
            if exe:
                return True, exe
        return False, "chromium/chrome executable missing"
    except Exception as exc:
        return False, str(exc)


def _resolve_asset_path(raw: str | Path | None, plan_dir: Path | None = None) -> Path | None:
    """Resolve an episode asset path relative to plan_dir first, then CWD (never silently drop relative files)."""
    if not raw:
        return None
    p = Path(str(raw))
    if p.is_absolute():
        return p if p.exists() else None
    if plan_dir is not None:
        cand = plan_dir / p
        if cand.exists():
            return cand
    return p if p.exists() else None


def _prepare_web_assets(plan: dict, tmp_dir: Path, plan_dir: Path | None = None) -> dict[str, str]:
    """Pre-compute CIE-Lab flood-fill cutouts, Sobel Gold X-Ray twins, and cropped plates as local file:// URIs."""
    adir = tmp_dir / "_web_assets"
    adir.mkdir(parents=True, exist_ok=True)
    uri_map: dict[str, str] = {}

    def save_uri(im: Image.Image, name: str) -> str:
        p = adir / name
        im.save(p, format="PNG")
        return p.resolve().as_uri()

    cov_p = _resolve_asset_path(plan.get("cover_image"), plan_dir)
    if cov_p is not None:
        cov_cut, _ = load_cutout_plate(cov_p, 760, 460)
        uri_map["cover:hero"] = save_uri(cov_cut, "cover_hero.png")

    for i, sc in enumerate(plan.get("scenes", [])):
        bg_p = _resolve_asset_path(sc.get("bg_image"), plan_dir)
        if bg_p is not None:
            im = load_cover_plate(bg_p, int(W * 1.08), int(H * 1.08), gradient_scrim=False)
            uri_map[f"bg:{i}"] = save_uri(im, f"bg_{i}.png")

        cut_p = _resolve_asset_path(sc.get("cutout_image"), plan_dir)
        art_p = _resolve_asset_path(sc.get("art_image"), plan_dir)
        st_l = str(sc.get("type", "")).lower()
        wants_xray = bool(
            sc.get("xray")
            or st_l in ("xray_reveal", "anatomy_split")
            or any(str(b.get("action", "")).lower() == "xray" for b in (sc.get("beats") or []))
        )
        if cut_p is not None:
            cut, _ = load_cutout_plate(cut_p, 760, 460)
            uri_map[f"cutout:{i}"] = save_uri(cut, f"cut_{i}.png")
            if wants_xray:
                uri_map[f"xray:{i}"] = save_uri(make_xray_twin(cut), f"xray_{i}.png")
        elif art_p is not None:
            if sc.get("cutout") or st_l in ("exploded_view", "layered_anatomy", "split_evidence", "object_proof", "xray_reveal", "anatomy_split"):
                cut, _ = load_cutout_plate(art_p, 760, 460)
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
                cut_im, _ = load_cutout_plate(sp, 320, 220)
                uri_map[f"{out_k}:{i}"] = save_uri(cut_im, f"{out_k}_{i}.png")

        for di, item in enumerate((sc.get("polaroids") or sc.get("items") or sc.get("nodes") or [])[:4]):
            if isinstance(item, dict):
                ip = _resolve_asset_path(item.get("image"), plan_dir)
                if ip is not None:
                    if item.get("cutout"):
                        im, _ = load_cutout_plate(ip, 440, 340)
                    else:
                        im = load_cover_plate(ip, 480, 400, gradient_scrim=False)
                    uri_map[f"desk:{i}:{di}"] = save_uri(im, f"desk_{i}_{di}.png")

    return uri_map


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


class WebStageSession:
    """Persistent headless Chrome/Chromium broadcast render session with deterministic CDP capture."""

    def __init__(self) -> None:
        from playwright.sync_api import sync_playwright
        self._pw = None
        self._browser = None
        self._context = None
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
        for obj in (self._context, self._browser, self._pw):
            if obj is None:
                continue
            try:
                obj.close() if hasattr(obj, "close") else obj.stop()
            except Exception:
                pass
        self._context = self._browser = self._pw = None

    def __enter__(self) -> "WebStageSession":
        return self

    def __exit__(self, *args) -> None:
        self.close()

    def init_stage(self, plan: dict, audio: dict, assets: dict[str, str],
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
        self._page.evaluate("""() => Promise.all(
            Array.from(document.images).map(im => im.complete ? null : new Promise(r => { im.onload = im.onerror = r; }))
        )""")

    def render_frame_jpeg(self, frame_idx: int, t: float, quality: int = 92,
                          forced_scene: int | None = None, forced_lt: float | None = None) -> bytes:
        self._page.evaluate(
            "([f, t, s, lt]) => window.__renderFrame(f, t, s, lt)",
            [frame_idx, float(t), forced_scene, forced_lt],
        )
        res = self._cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": quality, "optimizeForSpeed": True})
        return base64.b64decode(res["data"])

    def render_blurred_frame_jpeg(self, frame_idx: int, t: float, subframes: int = 5, quality: int = 92) -> bytes:
        """Micro-shutter accumulation blur via pure-function sub-frame linear averaging (5 subframes, 100-deg shutter)."""
        dt = 0.28 / FPS
        acc = None
        for k in range(subframes):
            frac = k / max(1, subframes - 1)
            t_sub = max(0.0, t - dt * (1.0 - frac))
            raw = self.render_frame_jpeg(frame_idx, t_sub, quality=90)
            arr = np.asarray(Image.open(io.BytesIO(raw)).convert("RGB"), dtype=np.float32)
            acc = arr if acc is None else (acc + arr)
        avg = np.clip(acc / subframes, 0, 255).astype(np.uint8)
        buf = io.BytesIO()
        Image.fromarray(avg).save(buf, format="JPEG", quality=quality)
        return buf.getvalue()

    def render_frame_png(self, frame_idx: int, t: float,
                         forced_scene: int | None = None, forced_lt: float | None = None) -> bytes:
        self._page.evaluate(
            "([f, t, s, lt]) => window.__renderFrame(f, t, s, lt)",
            [frame_idx, float(t), forced_scene, forced_lt],
        )
        res = self._cdp.send("Page.captureScreenshot", {"format": "png", "optimizeForSpeed": True})
        return base64.b64decode(res["data"])

    def render_special_png(self, kind: str, opts: dict | None = None) -> bytes:
        self._page.evaluate("([k, o]) => window.__renderSpecial(k, o)", [kind, opts or {}])
        res = self._cdp.send("Page.captureScreenshot", {"format": "png", "optimizeForSpeed": True})
        return base64.b64decode(res["data"])

    def audit_safe_zone(self) -> dict:
        return dict(self._page.evaluate("() => window.__auditSafeZone()"))


def _render_chunk_worker(args: tuple) -> dict:
    """Worker process encoding a contiguous [f_start, f_end) frame range to a lossless-concat H.264 chunk."""
    if len(args) == 16:
        (chunk_idx, f_start, f_end, chunk_mp4, plan, slim_audio, assets,
         hide_caps, sample_indices, cut_check_frames, trans_strip_frames, beat_audit_frames, blur_frames, lut_path_str, collect_qa, safe_zone) = args
    else:
        (chunk_idx, f_start, f_end, chunk_mp4, plan, slim_audio, assets,
         hide_caps, sample_indices, cut_check_frames, trans_strip_frames, beat_audit_frames, blur_frames, lut_path_str, collect_qa) = args
        safe_zone = "ig"
    metas = slim_audio["scenes"]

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
    missing_beat_stamps = 0
    tiktok_rail_spill = 0
    dom_violations: list[str] = []

    vf_chain = "eq=contrast=1.03:gamma=0.99:saturation=0.98"
    if lut_path_str and Path(lut_path_str).exists():
        esc_lut = lut_path_str.replace("\\", "/").replace(":", "\\:")
        vf_chain = f"lut3d=file='{esc_lut}':interp=tetrahedral"

    with WebStageSession() as sess:
        fonts_ok = sess.fonts_ok
        sess.init_stage(plan, slim_audio, assets, mode="video", stage_x=64, hide_caps=hide_caps, hide_rail=False, safe_zone=safe_zone)

        proc = subprocess.Popen(
            [
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(FPS), "-i", "-",
                "-vf", vf_chain,
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-maxrate", "6500k", "-bufsize", "13000k",
                "-pix_fmt", "yuv420p",
                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                "-an", str(chunk_mp4),
            ],
            stdin=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        assert proc.stdin is not None
        try:
            for f in range(f_start, f_end):
                t = f / FPS
                if f in blur_frames:
                    jpg = sess.render_blurred_frame_jpeg(f, t, subframes=5, quality=92)
                else:
                    jpg = sess.render_frame_jpeg(f, t, quality=92)
                proc.stdin.write(jpg)
                if collect_qa and f in beat_audit_frames and f not in sample_indices:
                    audit_b = sess.audit_safe_zone()
                    missing_beat_stamps += int(audit_b.get("missing_beat_stamps", 0))
                    if audit_b.get("violations"):
                        dom_violations.extend(audit_b["violations"])
                if collect_qa and (f in sample_indices or f in cut_check_frames or f in trans_strip_frames):
                    im = Image.open(io.BytesIO(jpg)).convert("RGB")
                    arr = np.asarray(im, dtype=np.float32)
                    std_v = float(arr.std())
                    if f in cut_check_frames:
                        cut_stds.append(std_v)
                    if f in trans_strip_frames:
                        tbuf = io.BytesIO()
                        im.resize((270, 480), Image.Resampling.LANCZOS).save(tbuf, format="PNG")
                        trans_thumbs_bytes.append((trans_strip_frames[f], tbuf.getvalue()))
                    if f in sample_indices:
                        qa_stds.append(std_v)
                        idx = len(metas) - 1
                        for i, m in enumerate(metas):
                            if t < m["end"]:
                                idx = i
                                break
                        lt = max(0.0, t - metas[idx]["start"])
                        audit = sess.audit_safe_zone()
                        max_hud_spill = max(max_hud_spill, int(audit.get("max_hud_spill_px", 0)))
                        max_stage_overflow = max(max_stage_overflow, int(audit.get("max_stage_overflow_px", 0)))
                        max_text_collisions = max(max_text_collisions, int(audit.get("text_collisions", 0)))
                        missing_beat_stamps += int(audit.get("missing_beat_stamps", 0))
                        tiktok_rail_spill = max(tiktok_rail_spill, int(audit.get("tiktok_rail_spill_px", 0)))
                        min_scene_contrast = min(min_scene_contrast, float(audit.get("min_contrast_ratio", 10.0)))
                        min_stage_fill = min(min_stage_fill, float(audit.get("stage_fill_ratio", 0.65)))
                        min_hero_height_px = min(min_hero_height_px, int(audit.get("hero_height_px", 320)))
                        if audit.get("violations"):
                            dom_violations.extend(audit["violations"])
                        if f == 0:
                            gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
                            gx = np.abs(np.diff(gray, axis=1))
                            gy = np.abs(np.diff(gray, axis=0))
                            frame0_edge = round(float((gx[:, :-1].mean() + gy[:-1, :].mean()) * 0.5), 2)
                            frame0_contrast = float(audit.get("contrast_ratio", 10.0))
                        if f"bg:{idx}" not in assets and lt >= 0.24:
                            right_stds.append(float(arr[240:1380, 924:1070].std()))
                            bottom_stds.append(float(arr[1430:1880, 64:1016].std()))
                        buf = io.BytesIO()
                        im.resize((360, 640), Image.Resampling.LANCZOS).save(buf, format="PNG")
                        qa_thumbs_bytes.append((sample_indices[f], buf.getvalue()))
        finally:
            proc.stdin.close()
            stderr = proc.stderr.read() if proc.stderr else b""
            proc.wait()
        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg chunk {chunk_idx} failed: {stderr.decode(errors='replace')}")

    return {
        "chunk_idx": chunk_idx, "chunk_mp4": str(chunk_mp4), "fonts_ok": fonts_ok,
        "qa_thumbs_bytes": qa_thumbs_bytes, "trans_thumbs_bytes": trans_thumbs_bytes,
        "qa_stds": qa_stds, "cut_stds": cut_stds,
        "right_stds": right_stds, "bottom_stds": bottom_stds, "frame0_edge": frame0_edge,
        "frame0_contrast": frame0_contrast, "min_scene_contrast": min_scene_contrast,
        "min_stage_fill": min_stage_fill, "min_hero_height_px": min_hero_height_px if min_hero_height_px < 9999 else 320,
        "max_hud_spill": max_hud_spill,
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
    subprocess.run(cmd, check=True, capture_output=True)


def render_web_episode(
    plan: dict, audio: dict, out_dir: Path,
    make_carousel: bool = True, clean_video: bool = False, workers: int | None = None,
    body_out_mp4: Path | None = None, plan_dir: Path | None = None, safe_zone: str = "ig",
) -> dict:
    """Render full 1080x1920 30fps MP4 (w/ 33^3 LUT), covers, Story card, Slide-2 Resurface carousel & DOM telemetry."""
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

    sample_indices: dict[int, float] = {0: 0.0}
    beat_audit_frames: set[int] = set()
    for m, sc, ev in zip(metas, plan.get("scenes", []), audio.get("events", []) or [{} for _ in metas]):
        fi = min(total_frames - 1, max(1, int((m["start"] + m["dur"] * 0.54) * FPS)))
        sample_indices[fi] = round(fi / FPS, 2)
        if sc.get("stamp"):
            bf = min(total_frames - 1, int(math.ceil((m["start"] + float(ev.get("stamp_at", 0.5)) + 0.35) * FPS)))
            beat_audit_frames.add(bf)
        for b in (ev.get("beats") or []):
            if str(b.get("action", "")).lower() == "stamp":
                bf = min(total_frames - 1, int(math.ceil((m["start"] + float(b.get("at_s", 0.5)) + 0.35) * FPS)))
                beat_audit_frames.add(bf)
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
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        assets = _prepare_web_assets(plan, tp, plan_dir=plan_dir)

        def _encode_video_pass(target_mp4: Path, hide_caps: bool, collect_qa: bool, save_body: Path | None = None) -> dict:
            ranges = _chunk_ranges(total_frames, n_workers, metas, force_split_frame=body_split_frame if save_body else None)
            jobs = [
                (
                    wi, f0, f1, tp / f"chunk_{'c' if hide_caps else 'm'}_{wi}.mp4",
                    plan, slim_audio, assets, hide_caps, sample_indices, cut_check_frames,
                    trans_strip_frames if collect_qa else {}, beat_audit_frames if collect_qa else set(),
                    blur_frames, lut_path_str, collect_qa, safe_zone,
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
                "missing_beat_stamps": sum(int(r["missing_beat_stamps"]) for r in results),
                "tiktok_rail_spill": max((int(r.get("tiktok_rail_spill", 0)) for r in results), default=0),
                "dom_violations": sorted({v for r in results for v in r["dom_violations"]})[:10],
            }

        main_res = _encode_video_pass(out_mp4, hide_caps=False, collect_qa=True, save_body=body_out_mp4)
        if clean_video:
            _encode_video_pass(out_dir / "final_video_clean.mp4", hide_caps=True, collect_qa=False)

        with WebStageSession() as sess:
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
                elif ck and ck.upper() == badge_norm:
                    cov_s0.pop("kicker", None)
                cover_plan["scenes"] = [cov_s0, *plan["scenes"][1:]]

            sess.init_stage(cover_plan, slim_audio, assets, mode="cover", stage_x=64, hide_caps=True, hide_rail=True)
            cover_path.write_bytes(sess.render_frame_png(0, cover_t, forced_scene=0, forced_lt=cover_t))

            sess.init_stage(cover_plan, slim_audio, assets, mode="cover", stage_x=128, hide_caps=True, hide_rail=True)
            cov_png = sess.render_frame_png(0, cover_t, forced_scene=0, forced_lt=cover_t)
            Image.open(io.BytesIO(cov_png)).convert("RGB").crop((0, 104, 1080, 1454)).save(cover_4x5_path)

            sess.init_stage(cover_plan, slim_audio, assets, mode="story", stage_x=128, hide_caps=True, hide_rail=True)
            story_card_path.write_bytes(sess.render_special_png("story_card"))

            if make_carousel:
                cdir = out_dir / "carousel"
                cdir.mkdir(parents=True, exist_ok=True)
                ev_indices = list(range(1, min(len(plan.get("scenes", [])), 6)))
                # Slide 1 (Cover) + Slide 2 (2026 IG Resurface Hook) + Evidence Slides + Final Closer
                total_slides = 2 + len(ev_indices) + 1

                sess.init_stage(plan, slim_audio, assets, mode="carousel", stage_x=128, hide_caps=True, hide_rail=True,
                                carousel_total=total_slides, carousel_slide_num=1)
                s1_png = sess.render_special_png("carousel_cover", {"totalSlides": total_slides})
                p1 = cdir / "slide_01.png"
                Image.open(io.BytesIO(s1_png)).convert("RGB").crop((0, 104, 1080, 1454)).save(p1)
                carousel_paths.append(p1)

                sess._page.evaluate("(n) => window.__setCarouselSlide(n)", 2)
                s2_png = sess.render_special_png("carousel_resurface", {"totalSlides": total_slides})
                p2 = cdir / "slide_02.png"
                Image.open(io.BytesIO(s2_png)).convert("RGB").crop((0, 104, 1080, 1454)).save(p2)
                carousel_paths.append(p2)

                for out_pos, si in enumerate(ev_indices, start=3):
                    m = metas[si]
                    lt_done = max(2.0, m["dur"] * 0.90)
                    sess._page.evaluate("(n) => window.__setCarouselSlide(n)", out_pos)
                    png_bytes = sess.render_frame_png(0, m["start"] + lt_done, forced_scene=si, forced_lt=lt_done)
                    sp = cdir / f"slide_{out_pos:02d}.png"
                    Image.open(io.BytesIO(png_bytes)).convert("RGB").crop((0, 104, 1080, 1454)).save(sp)
                    carousel_paths.append(sp)

                sess._page.evaluate("(n) => window.__setCarouselSlide(n)", total_slides)
                closer_png = sess.render_special_png("carousel_closer", {"totalSlides": total_slides})
                p_end = cdir / f"slide_{total_slides:02d}.png"
                Image.open(io.BytesIO(closer_png)).convert("RGB").crop((0, 104, 1080, 1454)).save(p_end)
                carousel_paths.append(p_end)

    elapsed = max(0.01, time.monotonic() - t_start)
    return {
        "renderer": "web",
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
        "dom_audit": {
            "max_hud_spill_px": main_res["max_hud_spill"],
            "max_stage_overflow_px": main_res["max_stage_overflow"],
            "max_text_collisions": main_res["max_text_collisions"],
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
        # Zero-TTS instant layout pre-flight using estimated durations
        metas = []
        cursor = 0.0
        for idx, sc in enumerate(scenes):
            words = len(str(sc.get("narration", "")).split())
            dur = round(max(2.2, words / 2.32 + float(sc.get("pause_after_s", 0.22))), 2)
            metas.append({"index": idx, "start": round(cursor, 2), "end": round(cursor + dur, 2), "dur": dur, "words": []})
            cursor += dur
        slim_audio = {"total": max(1.0, round(cursor, 2)), "scenes": metas, "events": [], "chunks": [], "vo_env": []}

    qa_thumbs: list[tuple[float, Image.Image]] = []
    max_hud = max_ov = max_col = tiktok_spill = 0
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
                jpg = sess.render_frame_jpeg(f_idx, t_abs, quality=90, forced_scene=s_idx, forced_lt=lt)
                im = Image.open(io.BytesIO(jpg)).convert("RGB")
                qa_thumbs.append((t_abs, im.resize((360, 640), Image.Resampling.LANCZOS)))
                audit = sess.audit_safe_zone()
                max_hud = max(max_hud, int(audit.get("max_hud_spill_px", 0)))
                max_ov = max(max_ov, int(audit.get("max_stage_overflow_px", 0)))
                max_col = max(max_col, int(audit.get("text_collisions", 0)))
                tiktok_spill = max(tiktok_spill, int(audit.get("tiktok_rail_spill_px", 0)))
                min_contrast = min(min_contrast, float(audit.get("min_contrast_ratio", 10.0)))
                min_fill = min(min_fill, float(audit.get("stage_fill_ratio", 0.65)))
                min_hero_px = min(min_hero_px, int(audit.get("hero_height_px", 320)))
                violations.extend(audit.get("violations") or [])

            cover_t = min(1.0, metas[0]["dur"] * 0.45) if metas else 0.5
            sess.init_stage(plan, slim_audio, assets, mode="cover", stage_x=128, hide_caps=True, hide_rail=True)
            cov_png = sess.render_frame_png(0, cover_t, forced_scene=0, forced_lt=cover_t)
            Image.open(io.BytesIO(cov_png)).convert("RGB").crop((0, 104, 1080, 1454)).save(out_dir / "cover_4x5.png")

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
    cut_check_frames = {0}
    if len(metas) >= 2:
        cf = int(math.ceil(metas[1]["start"] * FPS - 1e-9))
        for off in (-6, -3, -1, 0, 1, 3, 6):
            if 0 <= cf + off < head_end:
                cut_check_frames.add(cf + off)

    lut_path_str = ""
    if v_plan.get("grade", True) is not False:
        try:
            lut_kind = "noir" if str(v_plan.get("theme", "paper")).lower() in ("noir", "blueprint") else "day"
            lut_path_str = str(ensure_lut(lut_kind).resolve())
        except Exception:
            lut_path_str = ""

    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        assets = _prepare_web_assets(v_plan, tp, plan_dir=plan_dir)
        head_mp4 = tp / "head_s0.mp4"
        h_res = _render_chunk_worker((
            0, 0, head_end, head_mp4, v_plan, slim_audio, assets, False,
            sample_indices, cut_check_frames, {}, set(), set(), lut_path_str, True, safe_zone,
        ))
        chunks = [head_mp4, body_mp4] if (body_mp4.exists() and head_end < total_frames) else [head_mp4]
        _concat_chunks_ffmpeg(chunks, out_mp4, Path(v_audio["master"]), tp, "hv")

        with WebStageSession() as sess:
            cover_t = min(1.0, metas[0]["dur"] * 0.45)
            sess.init_stage(v_plan, slim_audio, assets, mode="cover", stage_x=128, hide_caps=True, hide_rail=True)
            cov_png = sess.render_frame_png(0, cover_t, forced_scene=0, forced_lt=cover_t)
            Image.open(io.BytesIO(cov_png)).convert("RGB").crop((0, 104, 1080, 1454)).save(out_cover_4x5)

    base_da = base_res.get("dom_audit") or {}
    return {
        "qa_stds": h_res["qa_stds"] + list(base_res.get("qa_stds") or [])[1:],
        "cut_stds": h_res["cut_stds"] + list(base_res.get("cut_stds") or [])[1:],
        "right_stds": h_res["right_stds"] + list(base_res.get("right_stds") or []),
        "bottom_stds": h_res["bottom_stds"] + list(base_res.get("bottom_stds") or []),
        "dom_audit": {
            "max_hud_spill_px": max(h_res["max_hud_spill"], int(base_da.get("max_hud_spill_px", 0))),
            "max_stage_overflow_px": max(h_res["max_stage_overflow"], int(base_da.get("max_stage_overflow_px", 0))),
            "max_text_collisions": max(h_res["max_text_collisions"], int(base_da.get("max_text_collisions", 0))),
            "missing_beat_stamps": h_res["missing_beat_stamps"] + int(base_da.get("missing_beat_stamps", 0)),
            "tiktok_rail_spill_px": max(int(h_res.get("tiktok_rail_spill", 0)), int(base_da.get("tiktok_rail_spill_px", 0))),
            "safe_zone": safe_zone,
            "frame0_contrast_ratio": h_res["frame0_contrast"],
            "min_scene_contrast_ratio": min(h_res["min_scene_contrast"], float(base_da.get("min_scene_contrast_ratio", 10.0))),
            "min_hero_height_px": min(int(h_res.get("min_hero_height_px", 320)), int(base_da.get("min_hero_height_px", 320))),
            "fonts_loaded": bool(h_res["fonts_ok"] and base_da.get("fonts_loaded", True)),
            "frame0_edge_density": h_res["frame0_edge"],
            "violations": sorted(set(h_res["dom_violations"] + list(base_da.get("violations") or [])))[:10],
        },
    }
