#!/usr/bin/env python3
"""Image Preparation Primitives for Exhibit B Apex Studio (v15.0).

Deep module providing pixel-level asset transforms consumed by web_renderer.py:
- load_cover_plate: cover-fit photo plate with optional gradient scrim
- load_cutout_plate: native-alpha passthrough OR fast BFS CIE-Lab flood-fill
  gouache matting with exact RGB edge decontamination (no halo, skips unused shadow blur)
- make_xray_twin: alpha-interior-masked 3x3 Sobel Gold Blueprint X-Ray synthesis ($0.00)
"""

from __future__ import annotations

import hashlib
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

W, H, FPS = 1080, 1920, 30
ASSETS = Path(__file__).resolve().parent.parent / "assets"

_XRAY_CACHE: dict[tuple, Image.Image] = {}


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


def _flood_mask_from_seeds(cand: np.ndarray, seed_mask: np.ndarray) -> np.ndarray:
    """Fast O(H*W) 4-connected flood fill using scanline runs (eliminates O(N*max_dim) full-array copies)."""
    hh, ww = cand.shape
    visited = np.zeros((hh, ww), dtype=bool)
    start = seed_mask & cand
    if not start.any():
        return visited
    ys, xs = np.where(start)
    q = deque(zip(ys.tolist(), xs.tolist()))
    for y, x in q:
        visited[y, x] = True
    while q:
        y, x = q.popleft()
        # Scanline horizontal expansion for high speed in pure Python + NumPy
        xl = x
        while xl > 0 and cand[y, xl - 1] and not visited[y, xl - 1]:
            xl -= 1
            visited[y, xl] = True
        xr = x
        while xr + 1 < ww and cand[y, xr + 1] and not visited[y, xr + 1]:
            xr += 1
            visited[y, xr] = True
        for ny in (y - 1, y + 1):
            if 0 <= ny < hh:
                row_c = cand[ny, xl:xr + 1]
                row_v = visited[ny, xl:xr + 1]
                need = row_c & (~row_v)
                if need.any():
                    idxs = np.flatnonzero(need)
                    # Enqueue start of each contiguous run only
                    for k, off in enumerate(idxs):
                        if k == 0 or off != idxs[k - 1] + 1:
                            nx = xl + int(off)
                            visited[ny, nx] = True
                            q.append((ny, nx))
    return visited


def load_cutout_plate(
    path_str: str,
    max_w: int,
    max_h: int,
    punch_holes: bool = False,
    make_shadow: bool = True,
) -> tuple[Image.Image, Image.Image | None]:
    """Native-alpha passthrough OR adaptive CIE-Lab flood-fill + RGB halo decontamination."""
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
        border_seeds = np.zeros((hh, ww), dtype=bool)
        border_seeds[0, :] = True
        border_seeds[-1, :] = True
        border_seeds[:, 0] = True
        border_seeds[:, -1] = True
        bg_mask = _flood_mask_from_seeds(bg_cand, border_seeds)

        if punch_holes:
            hole_tight = (delta_e < min(7.5, adaptive_thresh * 0.48)) & (~bg_mask)
            if hole_tight.any():
                hole_area = int(hole_tight.sum())
                if 36 <= hole_area <= int(hh * ww * 0.12):
                    hole_grown = _flood_mask_from_seeds(delta_e < (adaptive_thresh * 0.72), hole_tight)
                    if int(hole_grown.sum()) <= int(hh * ww * 0.18):
                        bg_mask |= hole_grown

        fg_raw = (~bg_mask).astype(np.float32)
        alpha_im = Image.fromarray((fg_raw * 255.0).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(1.0))
        alpha_pre = np.asarray(alpha_im, dtype=np.float32) / 255.0
        alpha = np.where(bg_mask & (delta_e < adaptive_thresh * 0.72), 0.0, alpha_pre)
        alpha = np.clip((alpha - 0.08) / 0.86, 0.0, 1.0)
        # Compute edge_band AFTER alpha rescaling so decontamination matches final alpha accurately
        edge_band = (alpha > 0.04) & (alpha < 0.96)
        if np.any(edge_band):
            a_safe = np.maximum(alpha[:, :, None], 0.25)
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

    if not make_shadow:
        return cut, None

    pad = 28
    sh_canvas = Image.new("RGBA", (nw + pad * 2, nh + pad * 2), (0, 0, 0, 0))
    sh_alpha = cut.getchannel("A").point(lambda a: int(a * 0.28))
    sh_rgb = Image.new("RGBA", (nw, nh), (14, 18, 28, 255))
    sh_rgb.putalpha(sh_alpha)
    sh_canvas.paste(sh_rgb, (pad, pad))
    shadow = sh_canvas.filter(ImageFilter.GaussianBlur(14))
    return cut, shadow


def make_xray_twin(im: Image.Image) -> Image.Image:
    """Alpha-interior-masked Sobel Gold Blueprint X-Ray twin ($0.00, zero transparent-border halo)."""
    has_a = im.mode == "RGBA"
    src_im = im if im.mode in ("RGBA", "RGB") else im.convert("RGB")
    key = (src_im.size, src_im.mode, hashlib.blake2b(src_im.tobytes(), digest_size=8).digest())
    if key in _XRAY_CACHE:
        return _XRAY_CACHE[key]
    arr = np.asarray(src_im, dtype=np.float32)
    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    # Mask transparent exterior pixels to median interior gray before Sobel so alpha boundary never creates false halo
    if has_a:
        a_norm = arr[:, :, 3] / 255.0
        opaque = a_norm > 0.35
        fill_g = float(np.median(gray[opaque])) if opaque.any() else 128.0
        gray_clean = np.where(opaque, gray, fill_g)
        # Erode interior mask 1px so Sobel emphasizes internal linework + subtle rim, not noisy cut edges
        op_pad = np.pad(opaque, 1, mode="constant", constant_values=False)
        interior = op_pad[:-2, 1:-1] & op_pad[2:, 1:-1] & op_pad[1:-1, :-2] & op_pad[1:-1, 2:]
        rim = opaque & (~interior)
    else:
        gray_clean = gray
        interior = np.ones_like(gray, dtype=bool)
        rim = np.zeros_like(gray, dtype=bool)

    gp = np.pad(gray_clean, 1, mode="edge")
    gx = (gp[:-2, 2:] + 2.0 * gp[1:-1, 2:] + gp[2:, 2:]) - (gp[:-2, :-2] + 2.0 * gp[1:-1, :-2] + gp[2:, :-2])
    gy = (gp[2:, :-2] + 2.0 * gp[2:, 1:-1] + gp[2:, 2:]) - (gp[:-2, :-2] + 2.0 * gp[:-2, 1:-1] + gp[:-2, 2:])
    edge = np.clip(np.sqrt(gx * gx + gy * gy) * 1.50, 0.0, 255.0) / 255.0
    if has_a:
        edge = np.where(interior, edge, np.where(rim, np.maximum(edge * 0.45, 0.55), 0.0))

    hh, ww = gray.shape
    grid_y = (np.arange(hh)[:, None] % 24 == 0).astype(np.float32)
    grid_x = (np.arange(ww)[None, :] % 24 == 0).astype(np.float32)
    grid = np.clip(grid_y + grid_x, 0.0, 1.0) * 0.14

    bg_r, bg_g, bg_b = 18.0, 29.0, 48.0
    gd_r, gd_g, gd_b = 242.0, 197.0, 107.0
    out = np.empty_like(arr)
    out[:, :, 0] = np.clip(bg_r + (edge + grid) * (gd_r - bg_r) + (gray_clean / 255.0) * 14.0, 0, 255)
    out[:, :, 1] = np.clip(bg_g + (edge + grid) * (gd_g - bg_g) + (gray_clean / 255.0) * 20.0, 0, 255)
    out[:, :, 2] = np.clip(bg_b + (edge + grid) * (gd_b - bg_b) + (gray_clean / 255.0) * 32.0, 0, 255)
    if has_a:
        out[:, :, 3] = arr[:, :, 3]
    res = Image.fromarray(out.astype(np.uint8), mode="RGBA" if has_a else "RGB")
    if len(_XRAY_CACHE) > 48:
        _XRAY_CACHE.clear()
    _XRAY_CACHE[key] = res
    return res
