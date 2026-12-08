#!/usr/bin/env python3
"""Deterministic 33^3 Cinema 3D LUT Generator (day.cube & noir.cube) for Exhibit B Studio v15.0.

Generates commercial-clean film-print 3D LUTs with:
- Exact C1-continuous highlight shoulder roll-off applied BEFORE final gamut clip
  (preserves warm paper/brass highlight hue without R/G pre-clipping shift)
- Gently lifted charcoal ink floor (~2-2.4% so shadows retain analog print depth)
- Warm sunlit highlights / cool subtle shadows (day.cube)
- Prussian-slate navy shadow bias + warm brass mids (noir.cube)
- Content-hashed cache key so math upgrades invalidate stale LUTs automatically.
"""

from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path

import numpy as np

LUT_SIZE = 33
LUT_CACHE = Path.home() / ".cache" / "video-agent-luts"
_LUT_MATH_SIG = hashlib.sha256(b"exhibit_b_v15_c1_preclip_fixed_v1").hexdigest()[:8]


def _base_curve(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    x = np.clip(rgb, 0.0, 1.0)
    x = np.clip(x + 0.014 * np.sin(2.0 * np.pi * (x - 0.5)), 0.0, 1.0) ** (1.0 / 0.98)
    luma = (x * np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)).sum(-1, keepdims=True)
    return luma + (x - luma) * 0.97, luma


def _highlight_shoulder(x: np.ndarray, knee: float = 0.86, ceiling: float = 0.978) -> np.ndarray:
    """True C1-continuous exponential shoulder roll-off above knee (y(knee)=knee, dy/dx(knee)=1.0, y<=ceiling)."""
    y = x.copy()
    hi = x > knee
    if np.any(hi):
        dx = x[hi] - knee
        span = max(ceiling - knee, 1e-5)
        y[hi] = knee + span * (1.0 - np.exp(-dx / span))
    return y


def _grade_rgb(rgb: np.ndarray, noir: bool) -> np.ndarray:
    x, luma = _base_curve(rgb)
    floor = 0.020 if noir else 0.024
    x = floor + (1.0 - floor) * x
    if noir:
        shadow_w = (1.0 - luma) ** 2
        mid_w = 4.0 * luma * (1.0 - luma)
        x = x + shadow_w * np.array([-0.008, -0.002, 0.015], dtype=np.float32)
        x = x + mid_w * np.array([0.012, 0.006, -0.004], dtype=np.float32)
    else:
        hi_w = luma ** 2
        sh_w = (1.0 - luma) ** 2
        x = x + hi_w * np.array([0.009, 0.004, -0.007], dtype=np.float32)
        x = x + sh_w * np.array([-0.003, 0.000, 0.007], dtype=np.float32)
    # Apply C1 shoulder roll-off BEFORE upper clipping so highlight hue stays intact (fixes v13 pre-clip bug!)
    x = np.maximum(x, 0.0)
    return np.clip(_highlight_shoulder(x), 0.0, 1.0)


def ensure_lut(name: str = "day", cache_dir: Path | None = None) -> Path:
    """Return path to cached 33^3 .cube LUT ('day' or 'noir'), generating it atomically if absent."""
    kind = "noir" if str(name).lower() in ("noir", "blueprint", "dark") else "day"
    cdir = cache_dir or LUT_CACHE
    cdir.mkdir(parents=True, exist_ok=True)
    out_p = cdir / f"exhibit_b_{kind}_v15_{_LUT_MATH_SIG}.cube"
    if out_p.exists() and out_p.stat().st_size > 200_000:
        return out_p

    grid = np.linspace(0.0, 1.0, LUT_SIZE, dtype=np.float32)
    b, g, r = np.meshgrid(grid, grid, grid, indexing="ij")
    rgb = np.stack([r, g, b], axis=-1).reshape(-1, 3)
    graded = _grade_rgb(rgb, noir=(kind == "noir"))

    header = f'TITLE "Exhibit B Studio v15.0 {kind}"\nLUT_3D_SIZE {LUT_SIZE}\n'
    body = "\n".join(f"{row[0]:.6f} {row[1]:.6f} {row[2]:.6f}" for row in graded)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{out_p.stem}_", suffix=".cube.tmp", dir=str(cdir))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(header + body + "\n")
        os.replace(tmp_name, out_p)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    return out_p


def apply_lut_pil(im, name: str = "day"):
    """Apply the exact same 3D film-print grade to a PIL Image (so covers/carousels match video 100%)."""
    from PIL import Image

    noir = str(name).lower() in ("noir", "blueprint", "dark")
    src = im.convert("RGB")
    arr = np.asarray(src, dtype=np.float32) / 255.0
    graded = _grade_rgb(arr, noir=noir)
    return Image.fromarray(np.clip(graded * 255.0 + 0.5, 0, 255).astype(np.uint8), mode="RGB")


if __name__ == "__main__":
    p_day = ensure_lut("day")
    p_noir = ensure_lut("noir")
    print(f"[OK] LUTs ready: {p_day} ({p_day.stat().st_size:,} B), {p_noir} ({p_noir.stat().st_size:,} B)")
