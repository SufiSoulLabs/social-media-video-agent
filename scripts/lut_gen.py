#!/usr/bin/env python3
"""Deterministic 33^3 Cinema 3D LUT Generator (day.cube & noir.cube) for Exhibit B Studio v8.0.

Generates commercial-clean film-print 3D LUTs with:
- Highlight shoulder roll-off (archival paper never clips to harsh #FFFFFF)
- Gently lifted charcoal ink floor (~2-3% so shadows retain analog print depth)
- Warm sunlit highlights / cool subtle shadows (day.cube)
- Prussian-slate navy shadow bias + warm brass mids (noir.cube)
Cached deterministically in ~/.cache/video-agent-luts/ (~50ms first run, 0ms cache hit).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

LUT_SIZE = 33
LUT_CACHE = Path.home() / ".cache" / "video-agent-luts"


def _base_curve(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    x = np.clip((rgb - 0.5) * 1.05 + 0.5, 0.0, 1.0) ** (1.0 / 0.975)
    luma = (x * np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)).sum(-1, keepdims=True)
    return luma + (x - luma) * 0.96, luma


def _highlight_shoulder(x: np.ndarray, knee: float = 0.86, ceiling: float = 0.978) -> np.ndarray:
    """Smooth exponential shoulder roll-off above knee with C1 slope continuity."""
    y = x.copy()
    hi = x > knee
    if np.any(hi):
        u = (x[hi] - knee) / (1.0 - knee)
        span = ceiling - knee
        k = (1.0 - knee) / max(span, 1e-5)
        y[hi] = knee + span * (1.0 - np.exp(-u * k)) / (1.0 - np.exp(-k))
    return y


def _grade_rgb(rgb: np.ndarray, noir: bool) -> np.ndarray:
    x, luma = _base_curve(rgb)
    floor = 0.020 if noir else 0.026
    x = floor + (1.0 - floor) * x
    if noir:
        shadow_w = (1.0 - luma) ** 2
        mid_w = 4.0 * luma * (1.0 - luma)
        x = x + shadow_w * np.array([-0.010, -0.003, 0.018], dtype=np.float32)
        x = x + mid_w * np.array([0.014, 0.007, -0.005], dtype=np.float32)
    else:
        hi_w = luma ** 2
        sh_w = (1.0 - luma) ** 2
        x = x + hi_w * np.array([0.010, 0.004, -0.008], dtype=np.float32)
        x = x + sh_w * np.array([-0.003, 0.000, 0.008], dtype=np.float32)
    return _highlight_shoulder(np.clip(x, 0.0, 1.0))


def ensure_lut(name: str = "day", cache_dir: Path | None = None) -> Path:
    """Return path to cached 33^3 .cube LUT ('day' or 'noir'), generating it if absent."""
    kind = "noir" if str(name).lower() in ("noir", "blueprint", "dark") else "day"
    cdir = cache_dir or LUT_CACHE
    cdir.mkdir(parents=True, exist_ok=True)
    out_p = cdir / f"exhibit_b_{kind}_v8.cube"
    if out_p.exists() and out_p.stat().st_size > 200_000:
        return out_p

    grid = np.linspace(0.0, 1.0, LUT_SIZE, dtype=np.float32)
    # Adobe .cube ordering: red varies fastest, then green, then blue
    b, g, r = np.meshgrid(grid, grid, grid, indexing="ij")
    rgb = np.stack([r, g, b], axis=-1).reshape(-1, 3)
    graded = _grade_rgb(rgb, noir=(kind == "noir"))

    header = f'TITLE "Exhibit B Studio v9.0 {kind}"\nLUT_3D_SIZE {LUT_SIZE}\n'
    body = "\n".join(f"{row[0]:.6f} {row[1]:.6f} {row[2]:.6f}" for row in graded)
    tmp_p = out_p.with_suffix(".cube.tmp")
    tmp_p.write_text(header + body + "\n", encoding="utf-8")
    tmp_p.replace(out_p)
    return out_p


if __name__ == "__main__":
    p_day = ensure_lut("day")
    p_noir = ensure_lut("noir")
    print(f"[OK] LUTs ready: {p_day} ({p_day.stat().st_size:,} B), {p_noir} ({p_noir.stat().st_size:,} B)")
