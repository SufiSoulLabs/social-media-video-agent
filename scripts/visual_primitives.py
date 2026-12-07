#!/usr/bin/env python3
"""Tactile Swiss-Editorial Visual Primitives (Exhibit B Studio v6.0).

Deep module encapsulating typography, cotton-paper materiality, flood-fill
gouache cutout matting with edge decontamination, Sobel Gold Blueprint X-Ray
synthesis, 2x supersampled organic grease-pencil annotations, and data/physical
widgets (brass scale, cubic charts, waffle unit grids, price waterfalls,
forensic loupe lens, and Johnny Harris route maps).
"""

from __future__ import annotations

import hashlib
import math
import subprocess
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
ASSETS = Path(__file__).resolve().parent.parent / "assets"

THEMES = {
    "paper": dict(
        bg="#F7F3EA", surface="#FCF9F2", alt="#EFE9DC", ink="#161F30", muted="#555E6F",
        accent="#C62828", accent_fg="#FFFFFF", ochre="#8C5E08", teal="#0B7A6E", coral="#C62828",
        border="#D3C8B4", grid="#EAE2D2",
        cap_bg=(22, 31, 48, 236), cap_fg="#F7F3EA", cap_hi="#C62828", grain=3.2, dark=False,
    ),
    "noir": dict(
        bg="#141F33", surface="#1E2A42", alt="#263552", ink="#F7F3EA", muted="#A4B1C6",
        accent="#F2C56B", accent_fg="#141F33", ochre="#F2C56B", teal="#0B7A6E", coral="#FF6B57",
        border="#314468", grid="#1A2740",
        cap_bg=(16, 25, 42, 240), cap_fg="#F7F3EA", cap_hi="#F2C56B", grain=2.8, dark=True,
    ),
    "blueprint": dict(
        bg="#0F213B", surface="#172E50", alt="#1F3C66", ink="#EEF6FF", muted="#8EB3DC",
        accent="#38BDF8", accent_fg="#061428", ochre="#F2C56B", teal="#0B7A6E", coral="#FF6B57",
        border="#274E82", grid="#14294A",
        cap_bg=(12, 26, 48, 240), cap_fg="#EEF6FF", cap_hi="#38BDF8", grain=2.6, dark=True,
    ),
    "poster": dict(
        bg="#F8F8F6", surface="#FFFFFF", alt="#ECECE8", ink="#161F30", muted="#52525B",
        accent="#1D4ED8", accent_fg="#FFFFFF", ochre="#8C5E08", teal="#0B7A6E", coral="#C62828",
        border="#18181B", grid="#ECECE8",
        cap_bg=(22, 31, 48, 238), cap_fg="#FFFFFF", cap_hi="#60A5FA", grain=2.4, dark=False,
    ),
}

_FONT_CACHE: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}
_SHADOW_CACHE: dict[tuple[int, int, int, int], Image.Image] = {}
_STAMP_CACHE: dict[tuple[str, str, str], Image.Image] = {}
_XRAY_CACHE: dict[int, Image.Image] = {}
_CLIP_CACHE: dict[tuple, Image.Image] = {}
_WIDGET_CACHE: dict[tuple, Image.Image] = {}
MOTES = [(0.12 + (i * 0.37) % 0.80, 0.08 + (i * 0.53) % 0.82, 11 + (i % 5) * 5, 2 + (i % 3)) for i in range(22)]


def hex_rgba(hex_str: str, alpha: int = 255) -> tuple[int, int, int, int]:
    h = str(hex_str).lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


PRESET_OVERRIDES = {
    "cartography": {"paper": dict(bg="#F1EADB", surface="#FAF6EC", alt="#E5DBC6", ink="#1C232D", accent="#B83227", ochre="#9A6712", border="#C4B497", grid="#E3D8C3")},
    "terminal_noir": {"paper": dict(bg="#F4F5F7", surface="#FFFFFF", alt="#E6E9EF", ink="#0F172A", accent="#D97706", border="#CBD5E1", grid="#E2E8F0")},
    "apple_editorial": {"paper": dict(bg="#FAF9F6", surface="#FFFFFF", alt="#F2F0EB", ink="#111827", muted="#6B7280", accent="#1D4ED8", border="#E5E2DB", grid="#F0EDE6")},
    "archive_sepia": {"paper": dict(bg="#F3ECE0", surface="#FAF5EB", alt="#E8DEC9", ink="#1E241E", muted="#5B6358", accent="#1B5E3F", ochre="#9A6B1C", border="#CBBFA6", grid="#E5DAC4")},
    "forensic_mint": {"paper": dict(bg="#F3F6F4", surface="#FFFFFF", alt="#E5EFEA", ink="#102124", muted="#4A6368", accent="#0B7A6E", coral="#D13438", border="#C4D6CE", grid="#E2ECE7")},
}


def resolve_theme(name: str, accent_override: str | None = None, preset: str | None = None) -> dict:
    key = str(name or "paper").replace("editorial_", "").replace("swiss_", "").replace("_tech", "").replace("kinetic_", "")
    th = dict(THEMES.get(key, THEMES["paper"]))
    p_ov = PRESET_OVERRIDES.get(str(preset or "").lower(), {}).get(key)
    if p_ov:
        th.update(p_ov)
    if accent_override:
        th["accent"] = accent_override
    return th


def get_font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    key = (kind, int(size))
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    inter_p = ASSETS / "Inter-Variable.ttf"
    if kind in ("sans", "sans_m", "sans_sb", "sans_b") and inter_p.exists():
        ft = ImageFont.truetype(str(inter_p), int(size))
        wt = {"sans": 400, "sans_m": 500, "sans_sb": 600, "sans_b": 700}[kind]
        opsz = min(32, max(14, int(size)))
        try:
            ft.set_variation_by_axes([opsz, wt])
        except Exception:
            try:
                var = {"sans": "Regular", "sans_m": "Medium", "sans_sb": "SemiBold", "sans_b": "Bold"}[kind]
                ft.set_variation_by_name(var)
            except Exception:
                pass
        _FONT_CACHE[key] = ft
        return ft
    cands = {
        "serif": [ASSETS / "InstrumentSerif-Regular.ttf", Path("/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf")],
        "serif_i": [ASSETS / "InstrumentSerif-Italic.ttf", ASSETS / "InstrumentSerif-Regular.ttf"],
        "mono": [ASSETS / "IBMPlexMono-Bold.ttf", Path("/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf")],
        "sans": [Path("/usr/share/fonts/truetype/inter-vf/InterVariable.ttf"), Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf")],
        "sans_m": [Path("/usr/share/fonts/truetype/inter-vf/InterVariable.ttf"), Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf")],
        "sans_sb": [Path("/usr/share/fonts/truetype/inter-vf/InterVariable.ttf"), Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")],
        "sans_b": [Path("/usr/share/fonts/truetype/inter-vf/InterVariable.ttf"), Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf")],
    }.get(kind, [])
    path = next((str(p) for p in cands if p.exists()), None)
    _FONT_CACHE[key] = ImageFont.truetype(path, int(size)) if path else ImageFont.load_default()
    return _FONT_CACHE[key]


def tracked_length(text: str, font: ImageFont.FreeTypeFont, tracking: float = 1.4) -> float:
    s = str(text or "")
    if not s:
        return 0.0
    return sum(font.getlength(ch) for ch in s) + tracking * max(0, len(s) - 1)


def draw_tracked_text(draw: ImageDraw.ImageDraw, xy: tuple[float, float], text: str,
                      font: ImageFont.FreeTypeFont, fill, tracking: float = 1.4) -> float:
    """Monocle/NYT wide-tracked typography for uppercase mono kickers, badges, and mastheads."""
    x, y = float(xy[0]), float(xy[1])
    for ch in str(text or ""):
        draw.text((x, y), ch, font=font, fill=fill)
        x += font.getlength(ch) + tracking
    return x


def ease_out(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return 1.0 - (1.0 - x) ** 3


def spring(t: float, stiffness: float = 195.0, damping: float = 19.5) -> float:
    if t <= 0.0:
        return 0.0
    if t >= 0.85:
        return 1.0
    w0 = math.sqrt(stiffness)
    z = damping / (2.0 * w0)
    if z < 1.0:
        wd = w0 * math.sqrt(1.0 - z * z)
        return 1.0 - math.exp(-z * w0 * t) * (math.cos(wd * t) + (z * w0 / wd) * math.sin(wd * t))
    return 1.0 - math.exp(-w0 * t) * (1.0 + w0 * t)


def wrap_text(text: str, font: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    words = str(text or "").split()
    if not words:
        return []
    lines, cur = [], words[0]
    for w in words[1:]:
        cand = f"{cur} {w}"
        if font.getlength(cand) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def fit_text_lines(text: str, kind: str, start_size: int, min_size: int,
                   max_w: int, max_lines: int) -> tuple[ImageFont.FreeTypeFont, list[str], int]:
    """Responsively size typography so text NEVER clips or overflows its safe-zone box."""
    for sz in range(start_size, min_size - 1, -2):
        ft = get_font(kind, sz)
        lines = wrap_text(text, ft, max_w)
        if len(lines) <= max_lines and all(ft.getlength(ln) <= max_w + 2 for ln in lines):
            return ft, lines, sz
    ft = get_font(kind, min_size)
    return ft, wrap_text(text, ft, max_w)[:max_lines], min_size


def draw_lines(draw: ImageDraw.ImageDraw, lines: list[str], x: int, y: int,
               font: ImageFont.FreeTypeFont, fill, line_h: int) -> int:
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += line_h
    return y


def paste_rgba(base: Image.Image, overlay: Image.Image, xy: tuple[int, int]) -> None:
    if base.mode == "RGBA":
        base.alpha_composite(overlay, xy)
    else:
        base.paste(overlay, xy, overlay)


def draw_soft_shadow(img: Image.Image, box: tuple[int, int, int, int], radius: int = 18,
                     blur: int = 18, opacity: int = 44, offset: tuple[int, int] = (0, 12)) -> None:
    x0, y0, x1, y1 = box
    bw, bh = max(2, x1 - x0), max(2, y1 - y0)
    key = (bw, bh, radius, opacity)
    if key not in _SHADOW_CACHE:
        pad = blur * 2
        sh = Image.new("RGBA", (bw + pad * 2, bh + pad * 2), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle([pad, pad, pad + bw, pad + bh], radius=radius, fill=(14, 18, 28, opacity))
        _SHADOW_CACHE[key] = sh.filter(ImageFilter.GaussianBlur(blur))
        if len(_SHADOW_CACHE) > 96:
            _SHADOW_CACHE.clear()
    pad = blur * 2
    paste_rgba(img, _SHADOW_CACHE[key], (x0 - pad + offset[0], y0 - pad + offset[1]))


def draw_alpha_rect(img: Image.Image, box: tuple[int, int, int, int], radius: int,
                    fill_rgba: tuple[int, int, int, int], outline_rgba: tuple[int, int, int, int] | None = None,
                    width: int = 2) -> None:
    x0, y0, x1, y1 = box
    bw, bh = max(2, x1 - x0), max(2, y1 - y0)
    ov = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rounded_rectangle([0, 0, bw - 1, bh - 1], radius=radius, fill=fill_rgba, outline=outline_rgba, width=width)
    paste_rgba(img, ov, (x0, y0))


def load_cover_plate(path_str: str, tw: int, th: int, gradient_scrim: bool = False) -> Image.Image:
    im = Image.open(path_str).convert("RGB")
    mx, my = int(im.width * 0.03), int(im.height * 0.03)
    if im.width > 200 and im.height > 200:
        im = im.crop((mx, my, im.width - mx, im.height - my))
    scale = max(tw / im.width, th / im.height)
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.Resampling.LANCZOS)
    x0, y0 = (im.width - tw) // 2, (im.height - th) // 2
    cropped = im.crop((x0, y0, x0 + tw, y0 + th))
    if not gradient_scrim:
        return cropped
    arr = np.asarray(cropped, dtype=np.float32)
    yy = np.linspace(0.0, 1.0, th, dtype=np.float32)[:, None, None]
    top_scrim = np.clip((0.22 - yy) / 0.22, 0.0, 1.0) * 0.62
    bot_scrim = np.clip((yy - 0.34) / 0.42, 0.0, 1.0) * 0.80
    alpha = np.clip(0.16 + top_scrim + bot_scrim, 0.0, 0.88)
    dark = np.array([12.0, 18.0, 30.0], dtype=np.float32)[None, None, :]
    out = arr * (1.0 - alpha) + dark * alpha
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def _rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """Vectorized sRGB [0..255] -> perceptual CIE-Lab for accurate gouache paper/subject separation."""
    s = np.clip(rgb / 255.0, 0.0, 1.0)
    lin = np.where(s > 0.04045, ((s + 0.055) / 1.055) ** 2.4, s / 12.92)
    x = (lin[..., 0] * 0.4124564 + lin[..., 1] * 0.3575761 + lin[..., 2] * 0.1804375) / 0.95047
    y = (lin[..., 0] * 0.2126729 + lin[..., 1] * 0.7151522 + lin[..., 2] * 0.0721750)
    z = (lin[..., 0] * 0.0193339 + lin[..., 1] * 0.1191920 + lin[..., 2] * 0.9503041) / 1.08883
    eps, kappa = 216.0 / 24389.0, 24389.0 / 27.0
    f = lambda t: np.where(t > eps, np.cbrt(np.maximum(t, 0.0)), (kappa * t + 16.0) / 116.0)
    fx, fy, fz = f(x), f(y), f(z)
    return np.stack([116.0 * fy - 16.0, 500.0 * (fx - fy), 200.0 * (fy - fz)], axis=-1)


def load_cutout_plate(path_str: str, max_w: int, max_h: int) -> tuple[Image.Image, Image.Image]:
    """Native-alpha passthrough OR adaptive perceptual CIE-Lab flood-fill matting + RGB halo decontamination."""
    im = Image.open(path_str).convert("RGBA")
    arr_init = np.asarray(im, dtype=np.float32)
    border_a = np.concatenate([arr_init[0, :, 3], arr_init[-1, :, 3], arr_init[:, 0, 3], arr_init[:, -1, 3]])
    has_native_alpha = bool(float(border_a.mean()) < 40.0 and float(arr_init[:, :, 3].max()) > 200.0)

    if has_native_alpha:
        if max(im.width, im.height) > 960:
            s0 = 960.0 / max(im.width, im.height)
            im = im.resize((max(2, int(im.width * s0)), max(2, int(im.height * s0))), Image.Resampling.LANCZOS)
        arr = np.asarray(im, dtype=np.float32)
        hh, ww = arr.shape[:2]
        alpha = arr[:, :, 3] / 255.0
    else:
        if im.width > 450 and im.height > 450:
            mx, my = int(im.width * 0.035), int(im.height * 0.035)
            im = im.crop((mx, my, im.width - mx, im.height - my))
        if max(im.width, im.height) > 960:
            s0 = 960.0 / max(im.width, im.height)
            im = im.resize((max(2, int(im.width * s0)), max(2, int(im.height * s0))), Image.Resampling.LANCZOS)
        arr = np.asarray(im, dtype=np.float32)
        hh, ww = arr.shape[:2]
        border_rgb = np.concatenate([arr[0, :, :3], arr[-1, :, :3], arr[:, 0, :3], arr[:, -1, :3]], axis=0)
        bg_rgb = np.median(border_rgb, axis=0)
        lab = _rgb_to_lab(arr[:, :, :3])
        border_lab = np.concatenate([lab[0, :, :], lab[-1, :, :], lab[:, 0, :], lab[:, -1, :]], axis=0)
        bg_lab = np.median(border_lab, axis=0)
        delta_e = np.sqrt(np.sum((lab - bg_lab[None, None, :]) ** 2, axis=2))
        border_de = np.sqrt(np.sum((border_lab - bg_lab[None, :]) ** 2, axis=1))
        adaptive_thresh = float(np.clip(14.5 + np.percentile(border_de, 90) * 1.45, 13.0, 26.0))

        bg_cand = delta_e < adaptive_thresh
        bg_mask = np.zeros((hh, ww), dtype=bool)
        q: deque[tuple[int, int]] = deque()
        for x in range(ww):
            if bg_cand[0, x]:
                bg_mask[0, x] = True
                q.append((0, x))
            if bg_cand[hh - 1, x] and not bg_mask[hh - 1, x]:
                bg_mask[hh - 1, x] = True
                q.append((hh - 1, x))
        for y in range(1, hh - 1):
            if bg_cand[y, 0] and not bg_mask[y, 0]:
                bg_mask[y, 0] = True
                q.append((y, 0))
            if bg_cand[y, ww - 1] and not bg_mask[y, ww - 1]:
                bg_mask[y, ww - 1] = True
                q.append((y, ww - 1))

        while q:
            cy, cx = q.popleft()
            if cy > 0 and bg_cand[cy - 1, cx] and not bg_mask[cy - 1, cx]:
                bg_mask[cy - 1, cx] = True
                q.append((cy - 1, cx))
            if cy + 1 < hh and bg_cand[cy + 1, cx] and not bg_mask[cy + 1, cx]:
                bg_mask[cy + 1, cx] = True
                q.append((cy + 1, cx))
            if cx > 0 and bg_cand[cy, cx - 1] and not bg_mask[cy, cx - 1]:
                bg_mask[cy, cx - 1] = True
                q.append((cy, cx - 1))
            if cx + 1 < ww and bg_cand[cy, cx + 1] and not bg_mask[cy, cx + 1]:
                bg_mask[cy, cx + 1] = True
                q.append((cy, cx + 1))

        fg_raw = (~bg_mask).astype(np.float32)
        alpha_im = Image.fromarray((fg_raw * 255.0).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(1.0))
        alpha = np.asarray(alpha_im, dtype=np.float32) / 255.0
        edge_band = (alpha > 0.04) & (alpha < 0.96)
        alpha = np.where(bg_mask & (delta_e < adaptive_thresh * 0.72), 0.0, alpha)
        alpha = np.clip((alpha - 0.08) / 0.86, 0.0, 1.0)
        if np.any(edge_band):
            a_safe = np.maximum(alpha[:, :, None], 0.30)
            decontam = np.clip((arr[:, :, :3] - (1.0 - alpha[:, :, None]) * bg_rgb[None, None, :]) / a_safe, 0.0, 255.0)
            arr[:, :, :3] = np.where(edge_band[:, :, None], decontam, arr[:, :, :3])

    mask = alpha > 0.15
    if mask.any():
        ys, xs = np.where(mask)
        pad = 8
        y0, y1 = max(0, int(ys.min()) - pad), min(hh, int(ys.max()) + pad)
        x0, x1 = max(0, int(xs.min()) - pad), min(ww, int(xs.max()) + pad)
        arr = arr[y0:y1, x0:x1]
        alpha = alpha[y0:y1, x0:x1]
    arr[:, :, 3] = np.clip(alpha * 255.0, 0, 255)
    cut = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
    scale = min(max_w / max(1, cut.width), max_h / max(1, cut.height))
    nw, nh = max(2, int(cut.width * scale)), max(2, int(cut.height * scale))
    cut = cut.resize((nw, nh), Image.Resampling.LANCZOS)

    pad = 28
    sh_canvas = Image.new("RGBA", (nw + pad * 2, nh + pad * 2), (0, 0, 0, 0))
    sh_alpha = cut.getchannel("A").point(lambda a: int(a * 0.28))
    sh_rgb = Image.new("RGBA", (nw, nh), (14, 18, 28, 255))
    sh_rgb.putalpha(sh_alpha)
    sh_canvas.paste(sh_rgb, (pad, pad))
    shadow = sh_canvas.filter(ImageFilter.GaussianBlur(14))
    return cut, shadow


def load_video_frames(path_str: str, tw: int, th: int, max_s: float = 8.0) -> list[Image.Image]:
    raw = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-t", f"{max_s:.2f}", "-i", path_str,
         "-vf", f"fps={FPS},scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th}",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True, check=True,
    ).stdout
    fsz = tw * th * 3
    return [Image.frombytes("RGB", (tw, th), raw[i : i + fsz]) for i in range(0, len(raw) - fsz + 1, fsz)]


def make_xray_twin(im: Image.Image) -> Image.Image:
    """Sobel-gradient Prussian-slate & warm-brass Gold Blueprint X-Ray twin ($0.00)."""
    has_a = im.mode == "RGBA"
    src_im = im if im.mode in ("RGBA", "RGB") else im.convert("RGB")
    key = (src_im.size, src_im.mode, hashlib.blake2b(src_im.tobytes(), digest_size=8).digest())
    if key in _XRAY_CACHE:
        return _XRAY_CACHE[key]
    arr = np.asarray(src_im, dtype=np.float32)
    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    # True 3x3 vectorized Sobel operator for razor-sharp architectural schematic contours
    gp = np.pad(gray, 1, mode="edge")
    gx = (gp[:-2, 2:] + 2.0 * gp[1:-1, 2:] + gp[2:, 2:]) - (gp[:-2, :-2] + 2.0 * gp[1:-1, :-2] + gp[2:, :-2])
    gy = (gp[2:, :-2] + 2.0 * gp[2:, 1:-1] + gp[2:, 2:]) - (gp[:-2, :-2] + 2.0 * gp[:-2, 1:-1] + gp[:-2, 2:])
    edge = np.clip(np.sqrt(gx * gx + gy * gy) * 1.45, 0.0, 255.0) / 255.0
    # Subtle architectural drafting grid inside the X-ray silhouette
    hh, ww = gray.shape
    grid_y = (np.arange(hh)[:, None] % 28 == 0).astype(np.float32)
    grid_x = (np.arange(ww)[None, :] % 28 == 0).astype(np.float32)
    grid = np.clip(grid_y + grid_x, 0.0, 1.0) * 0.16

    bg_r, bg_g, bg_b = 18.0, 29.0, 48.0
    gd_r, gd_g, gd_b = 242.0, 197.0, 107.0
    out = np.empty_like(arr)
    out[:, :, 0] = np.clip(bg_r + (edge + grid) * (gd_r - bg_r) + (gray / 255.0) * 14.0, 0, 255)
    out[:, :, 1] = np.clip(bg_g + (edge + grid) * (gd_g - bg_g) + (gray / 255.0) * 20.0, 0, 255)
    out[:, :, 2] = np.clip(bg_b + (edge + grid) * (gd_b - bg_b) + (gray / 255.0) * 32.0, 0, 255)
    if has_a:
        out[:, :, 3] = arr[:, :, 3]
    res = Image.fromarray(out.astype(np.uint8), mode="RGBA" if has_a else "RGB")
    if len(_XRAY_CACHE) > 48:
        _XRAY_CACHE.clear()
    _XRAY_CACHE[key] = res
    return res


def make_boil_bases(theme: dict, plan: dict, n_boil: int = 2) -> list[Image.Image]:
    """Multi-frequency cotton-paper boil (subtle fiber tooth + architectural grid + luminous vignette)."""
    base = Image.new("RGB", (W, H), theme["bg"])
    d = ImageDraw.Draw(base)
    for x in range(0, W, 72):
        d.line([(x, 0), (x, H)], fill=theme["grid"], width=1)
    for y in range(0, H, 72):
        d.line([(0, y), (W, y)], fill=theme["grid"], width=1)
    arr0 = np.asarray(base, dtype=np.float32)
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    vig = 1.0 - (0.10 if theme["dark"] else 0.062) * np.clip(xx * xx + yy * yy, 0.0, 1.5)
    keylight = (1.0 + 0.11 * np.exp(-((xx + 0.42) ** 2 + (yy + 0.52) ** 2) * 2.1)) if theme["dark"] else 1.0
    rng = np.random.default_rng(17)
    g_amp = float(theme.get("grain", 3.0))
    fine = rng.normal(0.0, g_amp * 0.48, (180, 180, 1)).astype(np.float32)
    # Subtle horizontal + vertical cotton fiber weave for genuine tactile print paper feel
    h_fib = rng.normal(0.0, g_amp * 0.18, (180, 1, 1)).astype(np.float32)
    v_fib = rng.normal(0.0, g_amp * 0.14, (1, 180, 1)).astype(np.float32)
    base_tile = fine + h_fib + v_fib
    out = []
    for k in range(max(1, n_boil)):
        tile = np.roll(base_tile, shift=(k * 3, k * 2), axis=(0, 1))
        noise = np.tile(tile, (math.ceil(H / 180), math.ceil(W / 180), 1))[:H, :W, :]
        arr = np.clip((arr0 + noise) * (vig * keylight)[:, :, None], 0, 255).astype(np.uint8)
        out.append(Image.fromarray(arr))
    return out


def draw_grease_circle(img: Image.Image, box: tuple[int, int, int, int], prog: float, color_hex: str = "#C62828") -> None:
    """2x supersampled organic double-pass wax grease-pencil oval (hand-drawn editor feel)."""
    if prog <= 0.04:
        return
    x0, y0, x1, y1 = box
    pad = 16
    bw, bh = max(8, x1 - x0 + pad * 2), max(8, y1 - y0 + pad * 2)
    S = 2
    ov = Image.new("RGBA", (bw * S, bh * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    cx, cy = bw * S / 2.0, bh * S / 2.0
    rx, ry = (x1 - x0) * S / 2.0 + 10 * S, (y1 - y0) * S / 2.0 + 4 * S
    col = hex_rgba(color_hex, 232)
    col2 = hex_rgba(color_hex, 130)
    steps = max(4, int(44 * min(1.0, prog)))
    pts, pts2 = [], []
    for k in range(steps + 1):
        u = k / 44.0
        ang = -math.pi * 0.62 + u * math.pi * 2.12
        wob = 1.0 + 0.035 * math.sin(ang * 3.0) + 0.02 * math.cos(ang * 2.0)
        pts.append((cx + math.cos(ang) * rx * wob, cy + math.sin(ang) * ry * (1.0 - 0.025 * math.cos(ang))))
        pts2.append((cx + math.cos(ang) * (rx * wob + 2.5 * S), cy + math.sin(ang) * (ry + 2.0 * S)))
    if len(pts) >= 2:
        d.line(pts2, fill=col2, width=4 * S, joint="curve")
        d.line(pts, fill=col, width=5 * S, joint="curve")
    paste_rgba(img, ov.resize((bw, bh), Image.Resampling.LANCZOS), (x0 - pad, y0 - pad))


def draw_grease_strike(img: Image.Image, x0: int, x1: int, y: int, prog: float, color_hex: str = "#C62828") -> None:
    """2x supersampled organic forensic crimson wax strikethrough."""
    if prog <= 0.04 or x1 <= x0:
        return
    pad = 14
    bw, bh = (x1 - x0) + pad * 2, 34
    S = 2
    ov = Image.new("RGBA", (bw * S, bh * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    n = max(2, int(20 * min(1.0, prog)))
    pts = []
    for k in range(n + 1):
        u = k / 20.0
        px = (pad + (x1 - x0) * u) * S
        py = (bh * 0.5 + (6.0 - 12.0 * u) + math.sin(u * math.pi) * -2.2) * S
        pts.append((px, py))
    d.line(pts, fill=hex_rgba(color_hex, 238), width=6 * S, joint="curve")
    paste_rgba(img, ov.resize((bw, bh), Image.Resampling.LANCZOS), (x0 - pad, y - bh // 2))


def draw_grease_underline(img: Image.Image, x0: int, x1: int, y: int, prog: float, color_hex: str = "#C62828") -> None:
    """2x supersampled gently-arched wax-pencil underline."""
    if prog <= 0.04 or x1 <= x0:
        return
    pad = 10
    bw, bh = (x1 - x0) + pad * 2, 24
    S = 2
    ov = Image.new("RGBA", (bw * S, bh * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    n = max(2, int(22 * min(1.0, prog)))
    pts = []
    for k in range(n + 1):
        u = k / 22.0
        px = (pad + (x1 - x0) * u) * S
        py = (bh * 0.55 - math.sin(u * math.pi) * 2.8) * S
        pts.append((px, py))
    d.line(pts, fill=hex_rgba(color_hex, 242), width=6 * S, joint="curve")
    paste_rgba(img, ov.resize((bw, bh), Image.Resampling.LANCZOS), (x0 - pad, y - bh // 2))


def render_rotated_stamp(text: str, accent_hex: str, fg_hex: str) -> Image.Image:
    """2x supersampled angled double-border archival rubber stamp with subtle authentic ink distress."""
    key = (text, accent_hex, fg_hex)
    if key in _STAMP_CACHE:
        return _STAMP_CACHE[key]
    st_txt = str(text).upper()
    f2 = get_font("mono", 44)
    tw = int(tracked_length(st_txt, f2, tracking=2.6))
    w2, h2 = tw + 104, 114
    ov = Image.new("RGBA", (w2, h2), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    acc = hex_rgba(accent_hex, 242)
    d.rounded_rectangle([4, 4, w2 - 5, h2 - 5], radius=16, fill=hex_rgba(accent_hex, 224), outline=acc, width=6)
    d.rounded_rectangle([14, 14, w2 - 15, h2 - 15], radius=10, outline=hex_rgba(fg_hex, 185), width=3)
    draw_tracked_text(d, (52, 31), st_txt, font=f2, fill=hex_rgba(fg_hex, 250), tracking=2.6)
    # Deterministic organic micro-distress (makes rubber ink look printed, not vector plastic)
    arr = np.asarray(ov, dtype=np.uint8).copy()
    rng = np.random.default_rng(abs(hash(st_txt)) % 99991)
    speck = rng.random((h2, w2)) < 0.045
    arr[:, :, 3] = np.where(speck, (arr[:, :, 3] * 0.70).astype(np.uint8), arr[:, :, 3])
    ov = Image.fromarray(arr, mode="RGBA")
    rot = ov.rotate(8.5, resample=Image.Resampling.BICUBIC, expand=True)
    res = rot.resize((rot.width // 2, rot.height // 2), Image.Resampling.LANCZOS)
    if len(_STAMP_CACHE) > 48:
        _STAMP_CACHE.clear()
    _STAMP_CACHE[key] = res
    return res


def draw_callout_pin(img: Image.Image, draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int],
                     pin: dict, lt: float, theme: dict,
                     clamp_box: tuple[int, int, int, int] | None = None) -> None:
    """2x supersampled Johnny Harris / Vox target reticle + elbow leader + tracked mono tag."""
    p = spring(lt - 0.35, stiffness=220.0, damping=18.0)
    if p <= 0.05:
        return
    bx0, by0, bx1, by1 = box
    cx0, cy0, cx1, cy1 = clamp_box or box
    px = int(bx0 + (bx1 - bx0) * float(pin.get("x", 0.5)))
    py = int(by0 + (by1 - by0) * float(pin.get("y", 0.5)))
    lbl = str(pin.get("label", "")).upper()
    f_m = get_font("mono", 18)
    tw = int(tracked_length(lbl, f_m, tracking=1.3)) + 30
    go_right = px <= (cx0 + cx1) // 2 + 40
    # Extend cleanly outside narrow cutout silhouettes into negative archival paper space
    reach_x = max(72, (bx1 - px) + 26) if (go_right and clamp_box is not None and (bx1 + tw + 34) <= cx1) else (
        max(72, (px - bx0) + 26) if (not go_right and clamp_box is not None and (bx0 - tw - 34) >= cx0) else 68
    )
    ex = px + (reach_x if go_right else -reach_x)
    ey = max(cy0 + 28, py - 46)

    pulse = 12 + int(4 * (0.5 + 0.5 * math.sin(lt * 6.5)))
    S = 2
    rad = (pulse + 8) * S
    ov = Image.new("RGBA", (rad * 2, rad * 2), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.ellipse([rad - pulse * S, rad - pulse * S, rad + pulse * S, rad + pulse * S],
               outline=hex_rgba(theme["accent"], 205), width=3 * S)
    od.ellipse([rad - 6 * S, rad - 6 * S, rad + 6 * S, rad + 6 * S],
               fill=hex_rgba(theme["accent"], 255), outline=(255, 255, 255, 255), width=2 * S)
    paste_rgba(img, ov.resize((rad, rad), Image.Resampling.LANCZOS), (px - rad // 2, py - rad // 2))

    lx = int(px + (ex - px) * min(1.0, p))
    ly = int(py + (ey - py) * min(1.0, p))
    draw.line([(px, py), (lx, ly)], fill=theme["accent"], width=3)
    if p > 0.65 and lbl:
        tx0 = ex if go_right else (ex - tw)
        tx0 = max(cx0 + 8, min(cx1 - tw - 8, tx0))
        draw_alpha_rect(img, (tx0, ey - 18, tx0 + tw, ey + 20), 8, (16, 23, 36, 236),
                        outline_rgba=hex_rgba(theme["accent"], 235), width=2)
        draw_tracked_text(draw, (tx0 + 14, ey - 8), lbl, font=f_m, fill="#F7F3EA", tracking=1.3)


def render_newspaper_card(source: str, date_s: str, headline: str, highlight: str, angle: float,
                          hi_prog: float, theme: dict) -> Image.Image:
    """Cached tilted archival newspaper/journal clipping with live ochre highlighter sweep."""
    bucket = int(round(hi_prog * 12)) if highlight else 0
    key = (source, date_s, headline, highlight, angle, bucket, theme["accent"])
    if key in _CLIP_CACHE:
        return _CLIP_CACHE[key]
    cw, ch = 736, 224
    card = Image.new("RGBA", (cw + 48, ch + 48), (0, 0, 0, 0))
    sh = Image.new("RGBA", (cw + 48, ch + 48), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([24, 30, 24 + cw, 30 + ch], radius=10, fill=(10, 14, 22, 74))
    card = Image.alpha_composite(card, sh.filter(ImageFilter.GaussianBlur(10)))
    d = ImageDraw.Draw(card)
    x0, y0 = 24, 20
    d.rounded_rectangle([x0, y0, x0 + cw, y0 + ch], radius=8, fill=(252, 248, 239, 255), outline=(196, 186, 166, 255), width=2)
    f_src = get_font("mono", 17)
    draw_tracked_text(d, (x0 + 28, y0 + 18), str(source).upper(), font=f_src, fill=(22, 31, 48, 255), tracking=1.4)
    dt = str(date_s).upper()
    draw_tracked_text(d, (x0 + cw - 28 - tracked_length(dt, f_src, 1.2), y0 + 18), dt, font=f_src, fill=(100, 108, 120, 255), tracking=1.2)
    d.line([(x0 + 28, y0 + 44), (x0 + cw - 28, y0 + 44)], fill=(22, 31, 48, 255), width=3)
    d.line([(x0 + 28, y0 + 50), (x0 + cw - 28, y0 + 50)], fill=(185, 176, 158, 255), width=1)
    f_hl, lines, hsz = fit_text_lines(headline, "serif", 46, 36, cw - 56, 3)
    lh = int(hsz * 1.10)
    hy = y0 + 62
    hl_low = str(highlight or "").lower().strip()
    hl_words = [w for w in hl_low.split() if len(w) >= 3]
    for ln in lines:
        ln_low = ln.lower()
        if hl_low and hi_prog > 0.04:
            if hl_low in ln_low:
                idx_m = ln_low.find(hl_low)
                pre_w = f_hl.getlength(ln[:idx_m])
                mid_w = f_hl.getlength(ln[idx_m : idx_m + len(hl_low)])
                d.rounded_rectangle([int(x0 + 26 + pre_w), hy + 5, int(x0 + 30 + pre_w + mid_w * hi_prog), hy + lh - 2],
                                    radius=6, fill=(246, 202, 84, 158))
            elif len(hl_words) >= 2:
                for hw in hl_words:
                    idx_m = ln_low.find(hw)
                    if idx_m >= 0:
                        pre_w = f_hl.getlength(ln[:idx_m])
                        mid_w = f_hl.getlength(ln[idx_m : idx_m + len(hw)])
                        d.rounded_rectangle([int(x0 + 26 + pre_w), hy + 5, int(x0 + 30 + pre_w + mid_w * hi_prog), hy + lh - 2],
                                            radius=6, fill=(246, 202, 84, 158))
        d.text((x0 + 28, hy), ln, font=f_hl, fill=(20, 24, 34, 255))
        hy += lh
    rot = card.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    if len(_CLIP_CACHE) > 96:
        _CLIP_CACHE.clear()
    _CLIP_CACHE[key] = rot
    return rot


def draw_brass_scale(img: Image.Image, box: tuple[int, int, int, int], sc: dict, lt: float, theme: dict,
                     left_cutout: Image.Image | None = None, right_cutout: Image.Image | None = None) -> None:
    """2x supersampled tactile brass balance scale with underdamped physics & optional physical cutouts on pans."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    lw = float(sc.get("left_weight", 30))
    rw = float(sc.get("right_weight", 85))
    target_deg = max(-16.0, min(16.0, ((rw - lw) / max(lw, rw, 1.0)) * 18.0))
    ang_deg = round(target_deg * spring(lt - 0.14, stiffness=145.0, damping=14.0), 1)
    ckey = ("scale", bw, bh, ang_deg, sc.get("left_label"), sc.get("left_value"), sc.get("right_label"),
            sc.get("right_value"), theme["accent"], theme["dark"], id(left_cutout), id(right_cutout))
    if ckey in _WIDGET_CACHE:
        paste_rgba(img, _WIDGET_CACHE[ckey], (x0, y0))
        return
    S = 2
    ov = Image.new("RGBA", (bw * S, bh * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    cx = bw * S // 2
    ang = math.radians(ang_deg)
    brass = hex_rgba("#D4A24C" if not theme["dark"] else "#F2C56B", 255)
    brass_hi = hex_rgba("#F6DC9B", 255)
    brass_dk = hex_rgba("#8C6526", 255)
    ink_c = hex_rgba(theme["ink"], 255)
    surf_c = hex_rgba(theme["surface"], 250)
    acc_c = hex_rgba(theme["accent"], 255)

    base_y = bh * S - 54 * S
    fulc_y = 122 * S
    d.rounded_rectangle([cx - 124 * S, base_y, cx + 124 * S, base_y + 22 * S], radius=10 * S, fill=brass_dk)
    d.rounded_rectangle([cx - 88 * S, base_y - 16 * S, cx + 88 * S, base_y + 4 * S], radius=8 * S, fill=brass)
    d.rectangle([cx - 8 * S, fulc_y, cx + 8 * S, base_y - 12 * S], fill=brass)
    d.line([(cx - 3 * S, fulc_y + 10 * S), (cx - 3 * S, base_y - 16 * S)], fill=brass_hi, width=2 * S)

    arm = 248 * S
    lx, ly = int(cx - arm * math.cos(ang)), int(fulc_y - arm * math.sin(ang))
    rx, ry = int(cx + arm * math.cos(ang)), int(fulc_y + arm * math.sin(ang))
    d.line([(lx, ly), (rx, ry)], fill=brass_dk, width=12 * S)
    d.line([(lx, ly - 2 * S), (rx, ry - 2 * S)], fill=brass, width=8 * S)
    d.ellipse([cx - 18 * S, fulc_y - 18 * S, cx + 18 * S, fulc_y + 18 * S], fill=brass_dk, outline=brass_hi, width=4 * S)

    for px, py, lbl, val_s, is_heavy, p_cut in (
        (lx, ly, sc.get("left_label", "LEFT"), sc.get("left_value", ""), lw > rw, left_cutout),
        (rx, ry, sc.get("right_label", "RIGHT"), sc.get("right_value", ""), rw >= lw, right_cutout),
    ):
        pan_y = py + 178 * S
        pw = 136 * S
        d.line([(px, py + 6 * S), (px - pw + 22 * S, pan_y)], fill=brass_dk, width=3 * S)
        d.line([(px, py + 6 * S), (px + pw - 22 * S, pan_y)], fill=brass_dk, width=3 * S)
        d.pieslice([px - pw, pan_y - 34 * S, px + pw, pan_y + 38 * S], 0, 180, fill=brass, outline=brass_dk, width=3 * S)
        if p_cut is not None:
            sc_p = min((210 * S) / max(1, p_cut.width), (140 * S) / max(1, p_cut.height))
            pw_c, ph_c = max(2, int(p_cut.width * sc_p)), max(2, int(p_cut.height * sc_p))
            p_res = p_cut.resize((pw_c, ph_c), Image.Resampling.LANCZOS)
            ov.paste(p_res, (px - pw_c // 2, pan_y - ph_c - 2 * S), p_res)
            cw, ch_c = 228 * S, 82 * S
            py_pill = pan_y + 42 * S
            d.rounded_rectangle([px - cw // 2, py_pill, px + cw // 2, py_pill + ch_c],
                                radius=12 * S, fill=surf_c, outline=acc_c if is_heavy else brass, width=4 * S if is_heavy else 2 * S)
            f_v = get_font("serif", 40 * S)
            f_l = get_font("mono", 15 * S)
            vs, ls = str(val_s), str(lbl).upper()
            d.text((px - f_v.getlength(vs) / 2, py_pill + 6 * S), vs, font=f_v, fill=acc_c if is_heavy else ink_c)
            d.text((px - f_l.getlength(ls) / 2, py_pill + 52 * S), ls, font=f_l, fill=hex_rgba(theme["muted"], 240))
        else:
            cw, ch_c = 244 * S, 114 * S
            d.rounded_rectangle([px - cw // 2, pan_y - ch_c - 6 * S, px + cw // 2, pan_y - 2 * S],
                                radius=14 * S, fill=surf_c, outline=acc_c if is_heavy else brass, width=4 * S if is_heavy else 2 * S)
            f_v = get_font("serif", 48 * S)
            f_l = get_font("mono", 16 * S)
            vs, ls = str(val_s), str(lbl).upper()
            d.text((px - f_v.getlength(vs) / 2, pan_y - ch_c + 10 * S), vs, font=f_v, fill=acc_c if is_heavy else ink_c)
            d.text((px - f_l.getlength(ls) / 2, pan_y - 36 * S), ls, font=f_l, fill=hex_rgba(theme["muted"], 240))

    res = ov.resize((bw, bh), Image.Resampling.LANCZOS)
    if len(_WIDGET_CACHE) > 96:
        _WIDGET_CACHE.clear()
    _WIDGET_CACHE[ckey] = res
    paste_rgba(img, res, (x0, y0))


def draw_2x_arc_ring(img: Image.Image, box: tuple[int, int, int, int], pct: float, prog: float,
                     track_hex: str, accent_hex: str, stroke: int = 14) -> None:
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    ov = Image.new("RGBA", (bw * 2, bh * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pad = 8
    d.arc([pad, pad, bw * 2 - pad, bh * 2 - pad], 0, 360, fill=hex_rgba(track_hex, 230), width=stroke * 2)
    sweep = int(360 * (pct / 100.0) * prog)
    if sweep > 2:
        d.arc([pad, pad, bw * 2 - pad, bh * 2 - pad], -90, -90 + sweep, fill=hex_rgba(accent_hex, 255), width=stroke * 2)
    paste_rgba(img, ov.resize((bw, bh), Image.Resampling.LANCZOS), (x0, y0))


def draw_2x_line_chart(img: Image.Image, box: tuple[int, int, int, int], points: list[dict],
                       prog: float, theme: dict, y_prefix: str = "", y_suffix: str = "",
                       highlight_index: int | None = None, callout: str | None = None) -> None:
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    if len(points) < 2:
        return
    S = 2
    ov = Image.new("RGBA", (bw * S, bh * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pl, pr, pt, pb = 84 * S, 36 * S, 48 * S, 64 * S
    pw, ph = bw * S - pl - pr, bh * S - pt - pb

    ys = [float(p.get("y", 0)) for p in points]
    ymin, ymax = min(ys), max(ys)
    if abs(ymax - ymin) < 1e-6:
        ymin, ymax = ymin - 1.0, ymax + 1.0
    pad_y = (ymax - ymin) * 0.14
    lo, hi = max(0.0, ymin - pad_y) if ymin >= 0 else ymin - pad_y, ymax + pad_y

    f_ax = get_font("mono", 17 * S)
    grid_c = hex_rgba(theme["border"], 120)
    txt_c = hex_rgba(theme["muted"], 235)
    for k in range(4):
        frac = k / 3.0
        gy = int(pt + ph * (1.0 - frac))
        d.line([(pl, gy), (pl + pw, gy)], fill=grid_c, width=2)
        val = lo + (hi - lo) * frac
        lbl = f"{y_prefix}{val:,.0f}{y_suffix}" if abs(val) >= 10 else f"{y_prefix}{val:.1f}{y_suffix}"
        d.text((10 * S, gy - 11 * S), lbl, font=f_ax, fill=txt_c)

    raw_pts = []
    for i, p in enumerate(points):
        px = pl + pw * (i / max(1, len(points) - 1))
        py = pt + ph * (1.0 - (float(p.get("y", 0)) - lo) / (hi - lo))
        raw_pts.append((px, py))
        if i == 0 or i == len(points) - 1 or len(points) <= 6 or i % 2 == 0:
            xlbl = str(p.get("x", ""))
            d.text((int(px - f_ax.getlength(xlbl) / 2), pt + ph + 16 * S), xlbl, font=f_ax, fill=txt_c)

    dense: list[tuple[float, float]] = []
    steps_seg = 12
    for i in range(len(raw_pts) - 1):
        p0, p1 = raw_pts[max(0, i - 1)], raw_pts[i]
        p2, p3 = raw_pts[i + 1], raw_pts[min(len(raw_pts) - 1, i + 2)]
        for s_i in range(steps_seg):
            u = s_i / steps_seg
            u2, u3 = u * u, u * u * u
            cx = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * u + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * u2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * u3)
            cy = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * u + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * u2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * u3)
            dense.append((cx, min(pt + ph, max(pt, cy))))
    dense.append(raw_pts[-1])

    n_vis = max(2, int(round(len(dense) * max(0.02, min(1.0, prog)))))
    vis = dense[:n_vis]
    poly = vis + [(vis[-1][0], pt + ph), (vis[0][0], pt + ph)]
    d.polygon(poly, fill=hex_rgba(theme["accent"], 46))
    d.line(vis, fill=hex_rgba(theme["accent"], 255), width=6 * S, joint="curve")

    lx, ly = vis[-1]
    d.ellipse([lx - 15 * S, ly - 15 * S, lx + 15 * S, ly + 15 * S], fill=hex_rgba(theme["accent"], 80))
    d.ellipse([lx - 8 * S, ly - 8 * S, lx + 8 * S, ly + 8 * S], fill=hex_rgba(theme["accent"], 255), outline=hex_rgba(theme["surface"], 255), width=3 * S)

    hi_i = highlight_index if highlight_index is not None else len(raw_pts) - 1
    if 0 <= hi_i < len(raw_pts) and prog >= (hi_i / max(1, len(raw_pts) - 1)) * 0.92 and callout:
        hx, hy = raw_pts[hi_i]
        ct = str(callout).upper()
        f_co = get_font("mono", 19 * S)
        cw = int(f_co.getlength(ct)) + 34 * S
        bx = int(min(bw * S - cw - 12 * S, max(pl, hx - cw / 2)))
        by = int(max(8 * S, hy - 68 * S))
        d.line([(hx, hy - 10 * S), (hx, by + 40 * S)], fill=hex_rgba(theme["accent"], 215), width=3 * S)
        d.rounded_rectangle([bx, by, bx + cw, by + 42 * S], radius=10 * S, fill=hex_rgba(theme["accent"], 250))
        d.text((bx + 17 * S, by + 9 * S), ct, font=f_co, fill=hex_rgba(theme["accent_fg"], 255))

    paste_rgba(img, ov.resize((bw, bh), Image.Resampling.LANCZOS), (x0, y0))


def draw_2x_unit_grid(img: Image.Image, box: tuple[int, int, int, int], highlighted: int, total: int,
                      prog: float, theme: dict, shape: str = "circle") -> None:
    """2x supersampled Vox/New Yorker visual ratio waffle grid (instant 0.3s muted comprehension)."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    total = max(4, min(100, int(total)))
    highlighted = max(0, min(total, int(highlighted)))
    hi_vis = int(round(highlighted * min(1.0, prog)))
    ckey = ("grid", bw, bh, total, hi_vis, shape, theme["accent"], theme["dark"])
    if ckey in _WIDGET_CACHE:
        paste_rgba(img, _WIDGET_CACHE[ckey], (x0, y0))
        return
    cols = 10 if total >= 50 else (5 if total >= 15 else total)
    rows = math.ceil(total / cols)
    S = 2
    ov = Image.new("RGBA", (bw * S, bh * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    pad_x, pad_y = 26 * S, 20 * S
    gw, gh = bw * S - pad_x * 2, bh * S - pad_y * 2
    cell = min(gw / cols, gh / rows)
    ox = (bw * S - cell * cols) / 2.0
    oy = (bh * S - cell * rows) / 2.0
    r_full = cell * 0.36
    muted_fill = hex_rgba(theme["border"], 195 if not theme["dark"] else 155)
    hi_fill = hex_rgba(theme["accent"], 255)
    hi_ring = hex_rgba(theme["accent"], 75)

    for idx in range(total):
        r, c = divmod(idx, cols)
        cx = ox + (c + 0.5) * cell
        cy = oy + (r + 0.5) * cell
        is_hi = idx < hi_vis
        rad = r_full * (1.08 if is_hi else 0.92)
        if shape == "square":
            d.rounded_rectangle([cx - rad, cy - rad, cx + rad, cy + rad], radius=int(rad * 0.32), fill=hi_fill if is_hi else muted_fill)
        else:
            if is_hi:
                d.ellipse([cx - rad * 1.24, cy - rad * 1.24, cx + rad * 1.24, cy + rad * 1.24], fill=hi_ring)
            d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=hi_fill if is_hi else muted_fill)

    res = ov.resize((bw, bh), Image.Resampling.LANCZOS)
    if len(_WIDGET_CACHE) > 96:
        _WIDGET_CACHE.clear()
    _WIDGET_CACHE[ckey] = res
    paste_rgba(img, res, (x0, y0))


def draw_2x_waterfall(img: Image.Image, box: tuple[int, int, int, int], steps: list[dict],
                      prog: float, theme: dict, prefix: str = "$", suffix: str = "") -> None:
    """2x supersampled Bloomberg/McKinsey unit-economics price bridge waterfall chart."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    steps = (steps or [])[:6]
    if not steps:
        return
    p_q = 1.0 if prog >= 0.995 else round(prog, 2)
    ckey = ("waterfall", bw, bh, p_q, prefix, suffix, theme["accent"], theme["dark"],
            tuple((s.get("label"), s.get("value"), s.get("kind"), s.get("display"), s.get("highlight")) for s in steps))
    if ckey in _WIDGET_CACHE:
        paste_rgba(img, _WIDGET_CACHE[ckey], (x0, y0))
        return
    S = 2
    ov = Image.new("RGBA", (bw * S, bh * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    pl, pr, pt, pb = 28 * S, 28 * S, 54 * S, 86 * S
    pw, ph = bw * S - pl - pr, bh * S - pt - pb

    bars_calc = []
    running = 0.0
    max_val = 0.0
    for idx, st in enumerate(steps):
        v = float(st.get("value", 0.0))
        kind = str(st.get("kind", "total" if idx == 0 else ("result" if idx == len(steps) - 1 else "sub"))).lower()
        if kind == "total":
            lo_v, hi_v = 0.0, max(0.0, v)
            running = v
        elif kind == "result":
            lo_v, hi_v = 0.0, max(0.0, v if v > 0 else running)
            running = hi_v
        elif kind == "add":
            lo_v, hi_v = running, running + abs(v)
            running = hi_v
        else:
            nxt = max(0.0, running - abs(v))
            lo_v, hi_v = nxt, running
            running = nxt
        max_val = max(max_val, hi_v, lo_v)
        bars_calc.append((st, kind, lo_v, hi_v, v))
    max_val = max(max_val * 1.12, 1e-6)

    n = len(bars_calc)
    slot_w = pw / n
    bar_w = slot_w * 0.56
    f_val = get_font("mono", 18 * S)
    f_lbl = get_font("sans_sb", 17 * S)
    base_y = pt + ph
    d.line([(pl, base_y), (pl + pw, base_y)], fill=hex_rgba(theme["border"], 220), width=3)

    prev_end_y = None
    prev_x1 = None
    for i, (st, kind, lo_v, hi_v, raw_v) in enumerate(bars_calc):
        bp = ease_out((p_q * 1.35) - i * 0.14)
        bx0 = pl + i * slot_w + (slot_w - bar_w) / 2.0
        bx1 = bx0 + bar_w
        y_hi = base_y - (hi_v / max_val) * ph
        y_lo = base_y - (lo_v / max_val) * ph
        cur_y_hi = y_lo - (y_lo - y_hi) * bp

        is_hi = bool(st.get("highlight")) or kind == "result"
        if is_hi:
            fill_c = hex_rgba(theme["accent"], 250)
        elif kind == "total":
            fill_c = hex_rgba(theme["ink"], 225)
        elif kind == "add":
            fill_c = hex_rgba(theme["teal"], 235)
        else:
            fill_c = hex_rgba(theme["ochre"], 215)

        if abs(y_lo - cur_y_hi) >= 4:
            d.rounded_rectangle([bx0, cur_y_hi, bx1, y_lo], radius=8 * S, fill=fill_c)

        if prev_end_y is not None and prev_x1 is not None and bp > 0.25:
            dash_x = prev_x1 + 4 * S
            while dash_x < bx0 - 4 * S:
                d.line([(dash_x, prev_end_y), (min(bx0 - 4 * S, dash_x + 8 * S), prev_end_y)],
                       fill=hex_rgba(theme["muted"], 165), width=2 * S)
                dash_x += 14 * S

        prev_end_y = y_lo if kind == "sub" else y_hi
        prev_x1 = bx1

        if bp > 0.45:
            disp = str(st.get("display") or (f"-{prefix}{abs(raw_v):g}{suffix}" if kind == "sub" else f"{prefix}{raw_v:g}{suffix}"))
            vw = f_val.getlength(disp)
            d.text((bx0 + (bar_w - vw) / 2.0, max(6 * S, cur_y_hi - 30 * S)), disp, font=f_val,
                   fill=hex_rgba(theme["accent"] if is_hi else theme["ink"], 255))

        lbl_lines = wrap_text(str(st.get("label", "")), f_lbl, int(slot_w * 0.92))[:2]
        ly = base_y + 14 * S
        for ln in lbl_lines:
            lw_t = f_lbl.getlength(ln)
            d.text((bx0 + (bar_w - lw_t) / 2.0, ly), ln, font=f_lbl, fill=hex_rgba(theme["muted"], 245))
            ly += 24 * S

    res = ov.resize((bw, bh), Image.Resampling.LANCZOS)
    if len(_WIDGET_CACHE) > 96:
        _WIDGET_CACHE.clear()
    _WIDGET_CACHE[ckey] = res
    paste_rgba(img, res, (x0, y0))


def draw_2x_map_route(img: Image.Image, box: tuple[int, int, int, int], pins: list[dict],
                      prog: float, theme: dict, map_plate: Image.Image | None = None,
                      route_label: str = "") -> None:
    """2x supersampled Johnny Harris editorial map plate with animated dashed Bezier route & pulsing pins."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    S = 2
    ov = Image.new("RGBA", (bw * S, bh * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if map_plate is not None:
        bg_m = map_plate.resize((bw * S, bh * S), Image.Resampling.LANCZOS).convert("RGBA")
        ov.paste(bg_m, (0, 0))
        # Subtle editorial tint scrim so crimson/gold route pops cleanly
        tint = Image.new("RGBA", (bw * S, bh * S), (20, 31, 51, 68 if theme["dark"] else 28))
        ov = Image.alpha_composite(ov, tint)
        d = ImageDraw.Draw(ov)
    else:
        # Crisp archival cartographic graticule & coordinate grid
        fill_map = hex_rgba("#1A2942" if theme["dark"] else "#EFE8D8", 255)
        d.rectangle([0, 0, bw * S, bh * S], fill=fill_map)
        g_col = hex_rgba(theme["border"], 120)
        for gx in range(0, bw * S, 96 * S):
            d.line([(gx, 0), (gx, bh * S)], fill=g_col, width=2)
        for gy in range(0, bh * S, 96 * S):
            d.line([(0, gy), (bw * S, gy)], fill=g_col, width=2)
        f_coord = get_font("mono", 14 * S)
        d.text((18 * S, 14 * S), "40.7128° N  //  74.0060° W", font=f_coord, fill=hex_rgba(theme["muted"], 180))

    pts = [
        (int(bw * S * max(0.10, min(0.90, float(p.get("x", 0.5))))),
         int(bh * S * max(0.14, min(0.86, float(p.get("y", 0.5))))),
         str(p.get("label", "")).upper(),
         str(p.get("sub", "")))
        for p in (pins or [])[:4]
    ]
    acc = hex_rgba(theme["accent"], 255)
    # Animated curved Bezier dashed route connecting pins in sequence
    if len(pts) >= 2:
        all_seg: list[tuple[float, float]] = []
        for i in range(len(pts) - 1):
            p0, p1 = pts[i], pts[i + 1]
            mx = (p0[0] + p1[0]) * 0.5
            my = (p0[1] + p1[1]) * 0.5 - 64 * S
            for k in range(32):
                u = k / 32.0
                qx = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * mx + u * u * p1[0]
                qy = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * my + u * u * p1[1]
                all_seg.append((qx, qy))
        all_seg.append((pts[-1][0], pts[-1][1]))
        n_vis = max(2, int(len(all_seg) * max(0.02, min(1.0, prog))))
        for k in range(0, n_vis - 1, 2):
            d.line([all_seg[k], all_seg[min(n_vis - 1, k + 1)]], fill=acc, width=5 * S)
        if route_label and prog > 0.65:
            mid_pt = all_seg[n_vis // 2]
            f_rl = get_font("mono", 17 * S)
            rl = str(route_label).upper()
            rw_t = int(f_rl.getlength(rl)) + 28 * S
            rx0 = int(max(14 * S, min(bw * S - rw_t - 14 * S, mid_pt[0] - rw_t / 2)))
            ry0 = int(max(14 * S, mid_pt[1] - 46 * S))
            d.rounded_rectangle([rx0, ry0, rx0 + rw_t, ry0 + 36 * S], radius=8 * S, fill=acc)
            d.text((rx0 + 14 * S, ry0 + 7 * S), rl, font=f_rl, fill=hex_rgba(theme["accent_fg"], 255))

    f_pin = get_font("mono", 17 * S)
    f_sub = get_font("sans_m", 15 * S)
    for idx, (px, py, lbl, sub) in enumerate(pts):
        thresh = idx / max(1, len(pts) - 1) * 0.82 if len(pts) > 1 else 0.0
        if prog < thresh:
            continue
        d.ellipse([px - 18 * S, py - 18 * S, px + 18 * S, py + 18 * S], fill=hex_rgba(theme["accent"], 78))
        d.ellipse([px - 9 * S, py - 9 * S, px + 9 * S, py + 9 * S], fill=acc, outline=(255, 255, 255, 255), width=3 * S)
        if lbl:
            tw = int(max(f_pin.getlength(lbl), f_sub.getlength(sub))) + 28 * S
            bh_t = (56 if sub else 34) * S
            tx0 = int(max(12 * S, min(bw * S - tw - 12 * S, px - tw / 2)))
            ty0 = int(py + 22 * S) if py < bh * S - 96 * S else int(py - bh_t - 22 * S)
            d.rounded_rectangle([tx0, ty0, tx0 + tw, ty0 + bh_t], radius=8 * S,
                                fill=(16, 23, 36, 234), outline=acc, width=2 * S)
            d.text((tx0 + 14 * S, ty0 + 7 * S), lbl, font=f_pin, fill=(247, 243, 234, 255))
            if sub:
                d.text((tx0 + 14 * S, ty0 + 30 * S), sub, font=f_sub, fill=(203, 213, 225, 240))

    paste_rgba(img, ov.resize((bw, bh), Image.Resampling.LANCZOS), (x0, y0))
