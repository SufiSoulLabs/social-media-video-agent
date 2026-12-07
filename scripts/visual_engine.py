#!/usr/bin/env python3
"""Top-0.1% Editorial Motion Graphics & Companion Carousel Engine (Exhibit B v6.0).

Tactile Swiss-Editorial compositing (Monocle x New Yorker x Vox x Bloomberg x Johnny Harris):
- Pinned HUD vs. animated stage architecture (zero sliding headers on same-theme cuts)
- Zero-seam documentary camera push_in / pull_back on transparent RGBA stage buffer
- Strict 2026 safe-zone layout bounds (x in [64, 888], y in [248, 1228]) across all 16 archetypes
- 16 high-retention scene archetypes (incl. unit_grid, waterfall, document_zoom, map_route)
- Dynamic width-fitted calm Instrument Serif captions (guaranteed zero right-UI deadzone spill)
- Automatic 1080x1350 (4:5) high-save companion carousel & symmetric 4:5 profile-grid cover
"""

from __future__ import annotations

import math
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFont

from visual_primitives import (
    ASSETS,
    FPS,
    H,
    MOTES,
    THEMES,
    W,
    draw_2x_arc_ring,
    draw_2x_line_chart,
    draw_2x_map_route,
    draw_2x_unit_grid,
    draw_2x_waterfall,
    draw_alpha_rect,
    draw_brass_scale,
    draw_callout_pin,
    draw_grease_circle,
    draw_grease_strike,
    draw_grease_underline,
    draw_lines,
    draw_soft_shadow,
    draw_tracked_text,
    ease_out,
    fit_text_lines,
    get_font,
    hex_rgba,
    load_cover_plate,
    load_cutout_plate,
    load_video_frames,
    make_boil_bases,
    make_xray_twin,
    paste_rgba,
    render_newspaper_card,
    render_rotated_stamp,
    resolve_theme,
    spring,
    tracked_length,
    wrap_text,
)

__all__ = [
    "ASSETS", "FPS", "H", "THEMES", "W",
    "get_font", "load_cover_plate", "load_cutout_plate", "load_video_frames",
    "make_boil_bases", "render_carousel", "render_scene_frame", "render_story_card",
    "resolve_theme", "spring", "transition_blend", "wrap_text",
]


def draw_masthead(draw: ImageDraw.ImageDraw, theme: dict, plan: dict, dark_bg: bool = False, x0: int = 64) -> None:
    f_mono = get_font("mono", 19)
    tag = str(plan.get("series_tag", "EXHIBIT B // DOSSIER")).upper()
    handle = str(plan.get("brand_handle", "@EXHIBITB")).upper()
    muted = "#CBD5E1" if dark_bg else theme["muted"]
    ink = "#F7F3EA" if dark_bg else theme["ink"]
    border = "#475569" if dark_bg else theme["border"]
    draw_tracked_text(draw, (x0, 178), tag, font=f_mono, fill=muted, tracking=1.6)
    hw = tracked_length(handle, f_mono, tracking=1.4)
    draw_tracked_text(draw, (x0 + 824 - hw, 178), handle, font=f_mono, fill=ink, tracking=1.4)
    draw.line([(x0, 214), (x0 + 824, 214)], fill=border, width=2)


def draw_progress_rail(draw: ImageDraw.ImageDraw, metas: list[dict], idx: int, lt: float,
                       theme: dict, dark_bg: bool, stage_x: int = 64) -> None:
    n = max(1, len(metas))
    seg_w = (824 - (n - 1) * 10) / n
    track_col = "#475569" if dark_bg else theme["border"]
    for i, m in enumerate(metas):
        rx0 = int(stage_x + i * (seg_w + 10))
        rx1 = int(rx0 + seg_w)
        draw.rounded_rectangle([rx0, 148, rx1, 154], radius=3, fill=track_col)
        frac = 1.0 if i < idx else (min(1.0, lt / max(m["dur"], 0.1)) if i == idx else 0.0)
        if frac > 0:
            draw.rounded_rectangle([rx0, 148, int(rx0 + seg_w * frac), 154], radius=3, fill=theme["accent"])


def draw_rich_headline(
    img: Image.Image, draw: ImageDraw.ImageDraw, text: str, x0: int, y: int,
    font_size: int, max_w: int, lh: int, ink: str, accent: str, dark_mode: bool,
    vt: float, hi_delay: float = 0.24, strike: bool = False, circle: bool = False,
    max_lines: int = 4,
) -> tuple[int, int]:
    """Staggered spring editorial headline with *italic/marker/2x-grease-strike/circle* highlight."""
    # Auto-shrink font size slightly if headline would exceed max_lines
    sz = font_size
    while sz >= 42:
        f_reg = get_font("serif", sz)
        f_ita = get_font("serif_i", sz)
        tokens: list[tuple[str, bool, bool]] = []  # (word, is_hi, attach_prev)
        in_hi = False
        for part in re.split(r"(\*)", str(text or "")):
            if part == "*":
                in_hi = not in_hi
            else:
                for w in part.split():
                    attach = bool(tokens) and bool(re.match(r"^[,.;:!?)\]]+$", w))
                    tokens.append((w, in_hi, attach))
        lines: list[list[tuple[str, bool, bool]]] = []
        cur: list[tuple[str, bool, bool]] = []
        sp = f_reg.getlength(" ")
        cur_w = 0.0
        for tok in tokens:
            tf = f_ita if tok[1] else f_reg
            ww = tf.getlength(tok[0])
            gap_w = 0.0 if tok[2] else (sp if cur else 0.0)
            if cur and not tok[2] and cur_w + gap_w + ww > max_w:
                lines.append(cur)
                cur, cur_w = [(tok[0], tok[1], False)], ww
            else:
                cur_w += gap_w + ww
                cur.append(tok)
        if cur:
            lines.append(cur)
        if len(lines) <= max_lines:
            break
        sz -= 6
    lh = int(sz * 1.07)

    hi_prog = ease_out((vt - hi_delay) / 0.34)
    last_w = 220
    hi_fill = hex_rgba("#F2C56B" if dark_mode else "#F5C451", 70 if dark_mode else 108)
    for li, line in enumerate(lines[:max_lines]):
        ly = y + int((1.0 - spring(vt - li * 0.075)) * 22)
        spans: list[tuple[float, float, str, bool, ImageFont.FreeTypeFont]] = []
        cx = float(x0)
        for wi, (word, is_hi, attach_prev) in enumerate(line):
            tf = f_ita if is_hi else f_reg
            ww = tf.getlength(word)
            if wi > 0 and not attach_prev:
                cx += sp
            spans.append((cx, cx + ww, word, is_hi, tf))
            cx += ww
        if hi_prog > 0.03 and not strike and not circle:
            si = 0
            while si < len(spans):
                if spans[si][3]:
                    sx0 = spans[si][0]
                    sj = si
                    while sj + 1 < len(spans) and spans[sj + 1][3]:
                        sj += 1
                    sx1 = spans[sj][1]
                    draw_alpha_rect(img, (int(sx0) - 7, ly + int(lh * 0.14), int(sx0 + (sx1 - sx0) * hi_prog) + 9, ly + int(lh * 0.90)), 10, hi_fill)
                    si = sj + 1
                else:
                    si += 1
        for sx0, sx1, word, is_hi, tf in spans:
            col = accent if (is_hi and hi_prog > 0.22 and not strike) else ink
            draw.text((int(sx0), ly), word, font=tf, fill=col)
        # Organic 2x supersampled grease-pencil strike or circle across contiguous *highlighted* span
        if hi_prog > 0.04 and (strike or circle):
            si = 0
            while si < len(spans):
                if spans[si][3]:
                    sx0 = int(spans[si][0])
                    sj = si
                    while sj + 1 < len(spans) and spans[sj + 1][3]:
                        sj += 1
                    sx1 = int(spans[sj][1])
                    if strike:
                        draw_grease_strike(img, sx0 - 4, sx1 + 4, ly + int(lh * 0.54), hi_prog, "#C62828")
                    elif circle:
                        draw_grease_circle(img, (sx0 - 10, ly + 4, sx1 + 10, ly + int(lh * 0.94)), hi_prog, "#C62828")
                    si = sj + 1
                else:
                    si += 1
        last_w = int(cx - x0)
        y += lh
    return y, last_w


def render_captions(img: Image.Image, draw: ImageDraw.ImageDraw, t: float, plan: dict,
                    audio: dict, theme: dict, dark_stage: bool | None = None) -> None:
    """Clean Floating Editorial captions (zero boxy pills, progressive word illumination, 0px UI spill)."""
    ch = next((c for c in audio["chunks"] if c["start"] - 0.04 <= t <= c["end"] + 0.07), None)
    if not ch:
        return
    style = str(plan.get("caption_style", "clean_editorial")).lower()
    is_dark = bool(theme["dark"]) if dark_stage is None else bool(dark_stage)
    ws = ch["words"]
    act_i = next((i for i, w in enumerate(ws) if w["start"] - 0.01 <= t <= w["end"] + 0.025), -1)
    max_inner_w = 784  # Strictly centered at x=476 -> x in [84, 868], zero right-UI deadzone spill!

    # Choose typography per style (all zero-box modern editorial!)
    if style == "editorial_underline":
        font_base_k, font_act_k, sz0, min_sz = "serif", "serif", 48, 30
    elif style == "bold_punch":
        font_base_k, font_act_k, sz0, min_sz = "sans_b", "sans_b", 44, 28
    elif style == "cinema_sub":
        font_base_k, font_act_k, sz0, min_sz = "sans_m", "sans_m", 32, 22
    else:  # Default "clean_editorial" (also handles "exhibit", "editorial", "minimal", "whisper_bar")
        font_base_k, font_act_k, sz0, min_sz = "sans_sb", "sans_b", 38, 24

    sz = sz0
    gap = 14 if font_base_k != "serif" else 16
    f_base = get_font(font_base_k, sz)
    f_act = get_font(font_act_k, sz)
    widths = [(f_act if wi == act_i else f_base).getlength(w["word"]) for wi, w in enumerate(ws)]
    while sz > min_sz and (sum(widths) + gap * max(0, len(ws) - 1) > max_inner_w):
        sz -= 2
        gap = max(9, gap - 1)
        f_base = get_font(font_base_k, sz)
        f_act = get_font(font_act_k, sz)
        widths = [(f_act if wi == act_i else f_base).getlength(w["word"]) for wi, w in enumerate(ws)]

    total_w = int(sum(widths) + gap * max(0, len(ws) - 1))
    pad = 24
    ow, oh = total_w + pad * 2, sz + pad * 2 + 18
    cx0 = int(476 - total_w / 2)
    cy0 = 1272

    # Soft diffused ambient drop shadow on dark / photo stages (never harsh cartoon outlines!)
    if is_dark or style in ("bold_punch", "cinema_sub"):
        from PIL import ImageFilter
        sh = Image.new("RGBA", (ow, oh), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sx = float(pad)
        sh_alpha = 185 if is_dark else 58
        for wi, (w, ww) in enumerate(zip(ws, widths)):
            tf = f_act if wi == act_i else f_base
            sd.text((int(sx), pad + 3), w["word"], font=tf, fill=(8, 12, 22, sh_alpha))
            sx += ww + gap
        sh = sh.filter(ImageFilter.GaussianBlur(7 if is_dark else 4))
        paste_rgba(img, sh, (cx0 - pad, cy0 - pad))

    # Crisp RGBA text overlay with true progressive opacity (upcoming dimmed -> spoken steady -> active crisp accent!)
    ov = Image.new("RGBA", (ow, oh), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    base_rgb = (247, 243, 234) if is_dark else (22, 31, 48)
    acc_rgba = hex_rgba("#F2C56B" if is_dark else theme["accent"], 255)
    col_upcoming = (*base_rgb, 118 if is_dark else 96)
    col_spoken = (*base_rgb, 224 if is_dark else 208)
    col_cinema = (*base_rgb, 240)

    cur_x = float(pad)
    for wi, (w, ww) in enumerate(zip(ws, widths)):
        tf = f_act if wi == act_i else f_base
        if style == "cinema_sub":
            col = col_cinema
        elif wi == act_i:
            col = acc_rgba
        elif act_i == -1 or wi < act_i:
            col = col_spoken
        else:
            col = col_upcoming
        od.text((int(cur_x), pad), w["word"], font=tf, fill=col)
        if style == "editorial_underline" and wi == act_i:
            uy = pad + sz + 6
            od.rounded_rectangle([int(cur_x), uy, int(cur_x + ww), uy + 4], radius=2, fill=acc_rgba)
        cur_x += ww + gap

    paste_rgba(img, ov, (cx0 - pad, cy0 - pad))


def _draw_perforated_edge(draw: ImageDraw.ImageDraw, x0: int, x1: int, y: int, bg_hex: str, top: bool = False) -> None:
    """Tactile archival receipt sawtooth perforation along top or bottom edge."""
    for px_t in range(x0 + 16, x1 - 24, 20):
        if top:
            draw.polygon([(px_t, y - 1), (px_t + 10, y + 8), (px_t + 20, y - 1)], fill=bg_hex)
        else:
            draw.polygon([(px_t, y + 1), (px_t + 10, y - 8), (px_t + 20, y + 1)], fill=bg_hex)


def render_scene_frame(
    idx: int, lt: float, t: float, f_idx: int, plan: dict, audio: dict,
    bases: dict[str, list[Image.Image]], themes: dict[str, dict],
    bg_plates: dict[int, Image.Image], art_plates: dict[int, Image.Image],
    cutout_plates: dict[int, tuple[Image.Image, Image.Image]],
    extra_plates: dict[str, Image.Image],
    hide_caps: bool = False, art_videos: dict[int, list[Image.Image]] | None = None,
    hide_rail: bool = False, stage_x: int = 64,
    hide_masthead: bool = False,
) -> Image.Image:
    scenes, metas = plan["scenes"], audio["scenes"]
    sc, meta = scenes[idx], metas[idx]
    ev = audio["events"][idx] if idx < len(audio.get("events", [])) else {
        "hi_delay": 0.24, "stamp_at": meta["dur"] * 0.46, "redact_at": meta["dur"] * 0.42,
        "reveal_at": 0.0, "xray_at": meta["dur"] * 0.34,
    }
    tkey = str(sc.get("theme") or plan.get("theme") or "paper")
    theme = themes[tkey]

    # Pre-stage Scene 0 so Frame 0 muted-autoplay feed thumbnail is immediately crisp & legible
    vt = lt + (0.22 if idx == 0 else 0.0)
    e1, e2, e3 = spring(vt), spring(vt - 0.11), spring(vt - 0.22)

    # Tactile 3-frame damped micro-shake on twist impact or mid-scene ink stamp slam
    shake_y = 0
    if sc.get("twist") and 0.14 <= lt <= 0.28:
        shake_y = int(round(math.sin((lt - 0.14) * 92.0) * 5.0 * (1.0 - (lt - 0.14) / 0.14)))
    if sc.get("stamp"):
        st_dt = lt - ev["stamp_at"]
        if 0.0 <= st_dt <= 0.14:
            shake_y += int(round(math.sin(st_dt * 95.0) * 4.5 * (1.0 - st_dt / 0.14)))

    plate = bg_plates.get(idx)
    if plate is not None:
        zoom = 1.0 + 0.065 * min(1.0, lt / max(meta["dur"], 0.1))
        cw, ch = int(plate.width / zoom), int(plate.height / zoom)
        cx = int((plate.width - cw) * (0.48 + 0.04 * min(1.0, lt / max(meta["dur"], 0.1))))
        cy = (plate.height - ch) // 2
        bg_img = plate.crop((cx, cy, cx + cw, cy + ch)).resize((W, H), Image.Resampling.BICUBIC)
        stage_ink, stage_muted, dark_stage = "#F8FAFC", "#CBD5E1", True
    else:
        boil_list = bases[tkey]
        bg_img = boil_list[(f_idx // 3) % len(boil_list)].copy()
        stage_ink, stage_muted, dark_stage = theme["ink"], theme["muted"], bool(theme["dark"])

    # Zero-seam documentary camera: render stage onto transparent RGBA layer when camera zoom is active!
    cam = str(sc.get("camera", "")).lower()
    use_cam_layer = cam in ("push_in", "pull_back") and stage_x == 64
    if use_cam_layer:
        stage_canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        img = stage_canvas
        draw = ImageDraw.Draw(stage_canvas)
    else:
        img = bg_img
        draw = ImageDraw.Draw(img)

    # Stage origin strictly inside 2026 safe zone: x in [64, 888], y in [250, 1228] (optically centered on 4:5 carousels)
    y_center_shift = 34 if (hide_caps and stage_x == 128) else 0
    y = 264 + y_center_shift + int((1.0 - e1) * 22) + shake_y
    x0, max_w = stage_x, 824
    f_kicker = get_font("mono", 20)
    f_sub = get_font("sans", 28)
    f_bold = get_font("sans_b", 25)

    def draw_kicker(yy: int) -> int:
        if sc.get("badge"):
            bt = str(sc["badge"]).upper()
            bw = int(tracked_length(bt, f_kicker, 1.5)) + 38
            draw.rounded_rectangle([x0, yy, x0 + bw, yy + 40], radius=20, fill=theme["alt"], outline=theme["accent"], width=2)
            draw_tracked_text(draw, (x0 + 19, yy + 9), bt, font=f_kicker, fill=theme["accent"], tracking=1.5)
            yy += 54
        if sc.get("kicker"):
            draw.ellipse([x0, yy + 7, x0 + 11, yy + 18], fill=theme["accent"])
            draw_tracked_text(draw, (x0 + 21, yy), str(sc["kicker"]).upper(), font=f_kicker, fill=theme["accent"], tracking=1.6)
            yy += 44
        return yy

    def draw_title_block(yy: int, text: str, max_lines: int = 2, start_sz: int = 66) -> int:
        ft, lines, sz = fit_text_lines(text, "serif", start_sz, 44, max_w, max_lines)
        return draw_lines(draw, lines, x0, yy, ft, stage_ink, int(sz * 1.07))

    vid_frames = (art_videos or {}).get(idx)
    has_cutout = idx in cutout_plates
    has_art = (idx in art_plates) or has_cutout or bool(vid_frames)

    def draw_art_stage(yy: int, box_h: int) -> int:
        if not has_art:
            return yy
        bob = int(round(math.sin(lt * 1.9) * 3.5))
        yy_b = yy + bob
        xray_on = bool(sc.get("xray"))
        xray_p = ease_out((lt - ev.get("xray_at", meta["dur"] * 0.34)) / 0.72) if xray_on else 0.0
        if has_cutout:
            cut, sh = cutout_plates[idx]
            scale = 0.96 + 0.05 * min(1.0, lt / max(meta["dur"], 0.1))
            cw, ch = int(cut.width * scale), int(cut.height * scale)
            cut_s = cut.resize((cw, ch), Image.Resampling.BICUBIC) if abs(scale - 1.0) > 0.004 else cut.copy()
            cx = x0 + (max_w - cw) // 2
            cy = yy_b + (box_h - ch) // 2
            sh_s = sh.resize((int(sh.width * scale), int(sh.height * scale)), Image.Resampling.BILINEAR)
            paste_rgba(img, sh_s, (cx - int(28 * scale) + 6, cy - int(28 * scale) + 14 - bob // 2))
            if xray_on and xray_p > 0.01:
                xr_full = make_xray_twin(cut).resize((cw, ch), Image.Resampling.BICUBIC)
                scan_x = int(cw * xray_p)
                if scan_x > 0:
                    cut_s.paste(xr_full.crop((0, 0, scan_x, ch)), (0, 0))
            paste_rgba(img, cut_s, (cx, cy))
            if xray_on and 0.02 < xray_p < 0.99:
                lx = cx + int(cw * xray_p)
                draw_alpha_rect(img, (lx - 18, cy - 8, lx + 4, cy + ch + 8), 4, (242, 197, 107, 82))
                draw.line([(lx, cy - 10), (lx, cy + ch + 10)], fill="#FF6B57", width=4)
            if sc.get("callout_pin"):
                draw_callout_pin(img, draw, (cx, cy, cx + cw, cy + ch), sc["callout_pin"], lt, theme,
                                 clamp_box=(x0, cy - 16, x0 + max_w, cy + ch + 16))
            return yy + box_h + 18

        fw, fh = max_w - 22, box_h - 22
        if vid_frames:
            framed = vid_frames[int(lt * FPS) % len(vid_frames)].resize((fw, fh), Image.Resampling.BICUBIC)
        else:
            art = art_plates[idx]
            zoom = 1.0 + 0.055 * min(1.0, lt / max(meta["dur"], 0.1))
            cw, ch = int(art.width / zoom), int(art.height / zoom)
            cx, cy = (art.width - cw) // 2, (art.height - ch) // 2
            framed = art.crop((cx, cy, cx + cw, cy + ch)).resize((fw, fh), Image.Resampling.BICUBIC)
            if xray_on and xray_p > 0.01:
                xr = make_xray_twin(art).crop((cx, cy, cx + cw, cy + ch)).resize((fw, fh), Image.Resampling.BICUBIC)
                scan_x = int(fw * xray_p)
                if scan_x > 0:
                    framed = framed.copy()
                    framed.paste(xr.crop((0, 0, scan_x, fh)), (0, 0))
        box = (x0, yy_b, x0 + max_w, yy_b + box_h)
        if not dark_stage:
            draw_soft_shadow(img, box, radius=18, blur=20, opacity=38, offset=(0, 14))
        draw.rounded_rectangle(box, radius=18, fill=theme["surface"], outline=theme["border"], width=2)
        if img.mode == "RGBA":
            img.paste(framed.convert("RGBA"), (x0 + 11, yy_b + 11))
        else:
            img.paste(framed, (x0 + 11, yy_b + 11))
        if xray_on and 0.02 < xray_p < 0.99:
            lx = x0 + 11 + int(fw * xray_p)
            draw_alpha_rect(img, (lx - 18, yy_b + 11, lx + 4, yy_b + 11 + fh), 2, (242, 197, 107, 84))
            draw.line([(lx, yy_b + 11), (lx, yy_b + 11 + fh)], fill="#FF6B57", width=4)
        if tkey == "noir":
            for mx, my, spd_px, rad in MOTES:
                px = x0 + 16 + int(((mx * fw) + lt * spd_px) % (fw - 8))
                py = yy_b + 16 + int(((my * fh) + lt * (spd_px * 0.42) + math.sin(lt * 1.6 + mx * 6) * 6) % (fh - 8))
                r_now = rad if math.sin(lt * 2.5 + my * 10) > -0.2 else max(1, rad - 1)
                draw.ellipse([px - r_now, py - r_now, px + r_now, py + r_now], fill="#F2C56B")
        if sc.get("callout_pin"):
            draw_callout_pin(img, draw, (x0 + 11, yy_b + 11, x0 + 11 + fw, yy_b + 11 + fh), sc["callout_pin"], lt, theme)
        for rx, ry, dx, dy in ((x0 - 8, yy_b - 8, 16, 16), (x0 + max_w + 8, yy_b - 8, -16, 16),
                               (x0 - 8, yy_b + box_h + 8, 16, -16), (x0 + max_w + 8, yy_b + box_h + 8, -16, -16)):
            draw.line([(rx, ry), (rx + dx, ry)], fill=theme["accent"], width=3)
            draw.line([(rx, ry), (rx, ry + dy)], fill=theme["accent"], width=3)
        return yy + box_h + 24

    _pil_alias = {
        "receipt_tear": "dossier", "thermal_print": "dossier",
        "map_3d": "map_route", "atlas_orbit": "map_route",
        "xray_reveal": "title", "anatomy_split": "title",
    }
    stype = _pil_alias.get(str(sc.get("type", "title")).lower(), str(sc.get("type", "title")).lower())

    if stype in ("title", "hero", "hook_title", "cta_outro", "art"):
        if plate is not None and not has_art:
            y = draw_kicker(max(y + 16, 540 + int((1.0 - e1) * 22) + shake_y))
        else:
            y = draw_kicker(y + (6 if has_art else 52))
        art_top = y
        if has_art:
            y = draw_art_stage(y, 464)
        headline = sc.get("headline") or sc.get("quote") or sc.get("title") or plan.get("title", "")
        h_size = 74 if has_art else (92 if len(str(headline)) < 46 else 78)
        y, last_w = draw_rich_headline(
            img, draw, headline, x0, y, h_size, max_w, int(h_size * 1.07), stage_ink, theme["accent"], dark_stage,
            vt, hi_delay=ev["hi_delay"], strike=bool(sc.get("strike")),
            circle=str(sc.get("annotate", "")).lower() == "circle",
            max_lines=3 if has_art else 4,
        )
        u_prog = ease_out((vt - 0.20) / 0.42)
        if sc.get("underline"):
            draw_grease_underline(img, x0, x0 + min(max_w, max(160, last_w)), y + 16, u_prog, theme["accent"])
        else:
            uw = int(200 * u_prog)
            if uw > 4:
                draw.rounded_rectangle([x0, y + 14, x0 + uw, y + 20], radius=3, fill=theme["accent"])
        y += 36
        if sc.get("subtext") and y < 1145:
            ft_s, s_lines, s_sz = fit_text_lines(sc["subtext"], "sans", 28, 22, max_w, 3)
            y = draw_lines(draw, s_lines, x0, y, ft_s, stage_muted, int(s_sz * 1.35))
        cta = sc.get("cta") or sc.get("cta_pill")
        if cta and y < 1155:
            ct = f"{str(cta).upper()}  →"
            cw = int(tracked_length(ct, f_kicker, 1.4)) + 56
            y += 18
            draw_soft_shadow(img, (x0, y, x0 + cw, y + 58), radius=15, blur=14, opacity=38, offset=(0, 8))
            draw.rounded_rectangle([x0, y, x0 + cw, y + 58], radius=15, fill=theme["accent"])
            draw_tracked_text(draw, (x0 + 28, y + 18), ct, font=f_kicker, fill=theme["accent_fg"], tracking=1.4)
        if sc.get("stamp") and lt >= ev["stamp_at"]:
            sp = spring(lt - ev["stamp_at"], stiffness=280.0, damping=15.0)
            st_img = render_rotated_stamp(str(sc["stamp"]), theme["accent"], theme["accent_fg"])
            scale_s = 1.36 - 0.36 * min(1.08, sp)
            sw, sh_h = max(4, int(st_img.width * scale_s)), max(4, int(st_img.height * scale_s))
            st_now = st_img.resize((sw, sh_h), Image.Resampling.BICUBIC)
            sx = x0 + max_w - sw - 12
            sy = (art_top + 16 if has_art else 282) + int((1.0 - min(1.0, sp)) * -24)
            paste_rgba(img, st_now, (sx, sy))

    elif stype in ("stat", "big_stat"):
        y = draw_kicker(y + (4 if has_art else 28))
        if has_art:
            y = draw_art_stage(y, 300)
        breakdown = sc.get("breakdown") or []
        avail_h = max(360, 1218 - y)
        card_h = min(avail_h, (460 if has_art else 540) + (104 if breakdown else 0))
        box = (x0, y, x0 + max_w, y + card_h)
        if not dark_stage:
            draw_soft_shadow(img, box, radius=24, blur=22, opacity=36, offset=(0, 14))
        draw.rounded_rectangle(box, radius=24, fill=theme["surface"], outline=theme["border"], width=2)

        val = float(sc.get("value", 0))
        rev_at = float(ev.get("reveal_at", 0.0)) if sc.get("reveal_word") else 0.0
        if lt < rev_at:
            num_s = f"{sc.get('prefix', '')}——{sc.get('suffix', '')}"
            ring_p = 0.0
        else:
            cur = val * ease_out((lt - rev_at) / 0.85)
            num_s = f"{sc.get('prefix', '')}{cur:.1f}" if not val.is_integer() else f"{sc.get('prefix', '')}{int(round(cur)):,}"
            num_s += str(sc.get("suffix", ""))
            ring_p = ease_out((lt - rev_at) / 0.90)

        num_max_w = max_w - (250 if not sc.get("delta") else 230)
        n_sz = 148 if len(num_s) <= 6 else 116
        f_num = get_font("serif", n_sz)
        while n_sz > 76 and f_num.getlength(num_s) > num_max_w:
            n_sz -= 8
            f_num = get_font("serif", n_sz)
        draw.text((x0 + 40, y + 32), num_s, font=f_num, fill=theme["accent"])

        if sc.get("delta"):
            dt_s = str(sc["delta"]).upper()
            dw = int(tracked_length(dt_s, f_kicker, 1.3)) + 34
            draw.rounded_rectangle([x0 + max_w - dw - 36, y + 48, x0 + max_w - 36, y + 90], radius=21, fill=theme["alt"], outline=theme["accent"], width=2)
            draw_tracked_text(draw, (x0 + max_w - dw - 19, y + 58), dt_s, font=f_kicker, fill=theme["accent"], tracking=1.3)
        else:
            pct = max(5.0, min(100.0, float(sc.get("ring_percent", val if sc.get("suffix") == "%" else 78))))
            draw_2x_arc_ring(img, (x0 + max_w - 198, y + 38, x0 + max_w - 38, y + 198), pct, ring_p, theme["alt"], theme["accent"])

        rule_y = y + min(206, int(n_sz * 1.35) + 18)
        draw.rounded_rectangle([x0 + 40, rule_y, x0 + 40 + int(175 * e2), rule_y + 6], radius=3, fill=theme["accent"])
        bd_top = (y + card_h - 104) if breakdown else (y + card_h - 18)
        f_lbl, l_lines, l_sz = fit_text_lines(sc.get("label", ""), "serif", 46, 34, max_w - 80, 2)
        ly = draw_lines(draw, l_lines, x0 + 40, rule_y + 20, f_lbl, theme["ink"], int(l_sz * 1.12))
        if sc.get("subtext") and ly + 36 < bd_top:
            f_st, st_lines, st_sz = fit_text_lines(sc["subtext"], "sans", 24, 20, max_w - 80, 2 if (bd_top - ly) > 74 else 1)
            draw_lines(draw, st_lines, x0 + 40, ly + 8, f_st, theme["muted"], int(st_sz * 1.32))
        if breakdown:
            by = bd_top
            draw.line([(x0 + 36, by), (x0 + max_w - 36, by)], fill=theme["border"], width=2)
            cols = breakdown[:3]
            col_w = (max_w - 72) // max(1, len(cols))
            for ci, item in enumerate(cols):
                cx = x0 + 36 + ci * col_w
                draw.text((cx, by + 14), str(item.get("value", "")), font=get_font("serif", 36), fill=theme["ink"])
                draw_tracked_text(draw, (cx, by + 60), str(item.get("label", "")).upper(), font=get_font("mono", 15), fill=theme["muted"], tracking=1.1)

    elif stype == "chart":
        y = draw_kicker(y + 4)
        y = draw_title_block(y, sc.get("title", ""), max_lines=2, start_sz=64) + 20
        card_h = min(560, 1180 - y)
        box = (x0, y, x0 + max_w, y + card_h)
        if not dark_stage:
            draw_soft_shadow(img, box, radius=24, blur=20, opacity=34, offset=(0, 12))
        draw.rounded_rectangle(box, radius=24, fill=theme["surface"], outline=theme["border"], width=2)
        draw_2x_line_chart(
            img, (x0 + 18, y + 20, x0 + max_w - 18, y + card_h - 20),
            sc.get("points", []), ease_out((lt - 0.12) / max(0.9, meta["dur"] * 0.55)),
            theme, y_prefix=str(sc.get("y_prefix", "")), y_suffix=str(sc.get("y_suffix", "")),
            highlight_index=sc.get("highlight_index"), callout=sc.get("callout"),
        )
        if sc.get("source_note"):
            draw_tracked_text(draw, (x0 + 8, y + card_h + 16), f"SOURCE: {str(sc['source_note']).upper()}",
                              font=get_font("mono", 15), fill=stage_muted, tracking=1.2)

    elif stype in ("bars", "bar_chart"):
        y = draw_kicker(y + 4)
        y = draw_title_block(y, sc.get("title", ""), max_lines=2, start_sz=64) + 20
        bars = sc.get("bars", [])[:5]
        avail_h = max(360, 1185 - y)
        row_h = min(112 if len(bars) <= 4 else 96, (avail_h - 44) // max(1, len(bars)))
        card_h = 44 + len(bars) * row_h
        box = (x0, y, x0 + max_w, y + card_h)
        if not dark_stage:
            draw_soft_shadow(img, box, radius=24, blur=20, opacity=34, offset=(0, 12))
        draw.rounded_rectangle(box, radius=24, fill=theme["surface"], outline=theme["border"], width=2)
        max_v = max((float(b.get("value", 0)) for b in bars), default=1.0) or 1.0
        has_hi = any(b.get("highlight") for b in bars)
        by = y + 26
        for i, b in enumerate(bars):
            bp = ease_out((lt - 0.12 - i * 0.12) / 0.62)
            hi = bool(b.get("highlight"))
            col = theme["accent"] if hi else (theme["muted"] if has_hi else theme["ink"])
            disp = str(b.get("display", b.get("value", "")))
            dw = f_bold.getlength(disp)
            lbl_s = str(b.get("label", ""))
            max_lw = max_w - 92 - dw
            while len(lbl_s) > 4 and f_bold.getlength(lbl_s) > max_lw:
                lbl_s = lbl_s[:-2] + "…"
            draw.text((x0 + 34, by), lbl_s, font=f_bold, fill=col)
            draw.text((x0 + max_w - 34 - dw, by), disp, font=f_bold, fill=col)
            track_w = max_w - 68
            bar_h = min(36, max(24, row_h - 56))
            draw.rounded_rectangle([x0 + 34, by + 36, x0 + 34 + track_w, by + 36 + bar_h], radius=10, fill=theme["alt"], outline=theme["border"], width=1)
            fw = int(track_w * (float(b.get("value", 0)) / max_v) * bp)
            if fw > 8:
                draw.rounded_rectangle([x0 + 34, by + 36, x0 + 34 + fw, by + 36 + bar_h], radius=10,
                                       fill=theme["accent"] if hi else (theme["border"] if has_hi else theme["muted"]))
            by += row_h
        if sc.get("source_note"):
            draw_tracked_text(draw, (x0 + 8, y + card_h + 16), f"SOURCE: {str(sc['source_note']).upper()}",
                              font=get_font("mono", 15), fill=stage_muted, tracking=1.2)

    elif stype in ("dossier", "receipt"):
        y = draw_kicker(y + 4)
        y = draw_title_block(y, sc.get("title", ""), max_lines=2, start_sz=64) + 18
        items = sc.get("items", [])[:5]
        total_row = sc.get("total")
        avail_h = max(360, 1212 - y)
        hdr_h = 68
        tot_h = 88 if total_row else 20
        row_h = min(84, max(58, (avail_h - hdr_h - tot_h - 16) // max(1, len(items))))
        card_h = hdr_h + len(items) * row_h + tot_h + 14
        box = (x0 + 30, y, x0 + max_w - 30, y + card_h)
        if not dark_stage:
            draw_soft_shadow(img, box, radius=14, blur=22, opacity=42, offset=(0, 16))
        draw.rounded_rectangle(box, radius=14, fill=theme["surface"], outline=theme["border"], width=2)
        if not use_cam_layer:
            _draw_perforated_edge(draw, box[0], box[2], box[1], theme["bg"], top=True)
            _draw_perforated_edge(draw, box[0], box[2], box[3], theme["bg"], top=False)
        draw.rectangle([box[0] + 2, box[1] + 10, box[2] - 2, box[1] + 58], fill=theme["alt"])
        hdr = str(sc.get("header") or "ARCHIVAL LEDGER // VERIFIED").upper()
        draw_tracked_text(draw, (box[0] + 28, box[1] + 24), hdr, font=get_font("mono", 17), fill=theme["muted"], tracking=1.4)
        ry = box[1] + hdr_h + 6
        f_it = get_font("sans_m", 25 if row_h >= 72 else 22)
        f_val = get_font("mono", 24 if row_h >= 72 else 21)
        for i, it in enumerate(items):
            ie = spring(lt - 0.08 - i * 0.14)
            oy = int((1.0 - ie) * 16)
            hi = bool(it.get("highlight"))
            lbl = str(it.get("label", ""))
            val_s = str(it.get("value", ""))
            vw = int(f_val.getlength(val_s))
            max_lbl_w = (box[2] - box[0]) - 88 - vw
            while len(lbl) > 4 and f_it.getlength(lbl) > max_lbl_w:
                lbl = lbl[:-2] + "…"
            draw.text((box[0] + 28, ry + oy), lbl, font=f_it, fill=theme["accent"] if hi else theme["ink"])
            lw = int(f_it.getlength(lbl))
            vx = box[2] - 28 - vw
            for dx_dot in range(box[0] + 40 + lw, vx - 14, 14):
                draw.ellipse([dx_dot, ry + oy + 18, dx_dot + 3, ry + oy + 21], fill=theme["border"])
            draw.text((vx, ry + oy + 1), val_s, font=f_val, fill=theme["accent"] if hi else theme["ink"])
            if it.get("redact"):
                peel = ease_out((lt - ev["redact_at"]) / 0.38)
                bar_w = int((vw + 18) * (1.0 - peel))
                if bar_w > 4:
                    draw.rectangle([vx - 8 + (vw + 18 - bar_w), ry + oy - 2, vx + vw + 10, ry + oy + 32], fill=theme["ink"])
            if it.get("strike") and lt >= ev["hi_delay"]:
                sp_s = ease_out((lt - ev["hi_delay"]) / 0.30)
                draw_grease_strike(img, vx - 6, vx + vw + 6, ry + oy + 16, sp_s, "#C62828")
            draw.line([(box[0] + 28, ry + row_h - 14), (box[2] - 28, ry + row_h - 14)], fill=theme["grid"], width=2)
            ry += row_h
        if total_row:
            draw.line([(box[0] + 28, ry - 4), (box[2] - 28, ry - 4)], fill=theme["ink"], width=3)
            draw_tracked_text(draw, (box[0] + 28, ry + 20), str(total_row.get("label", "TOTAL")).upper(),
                              font=get_font("mono", 22), fill=theme["ink"], tracking=1.3)
            tv = str(total_row.get("value", ""))
            f_tot = get_font("serif", 42)
            draw.text((box[2] - 28 - f_tot.getlength(tv), ry + 10), tv, font=f_tot, fill=theme["accent"])

    elif stype == "quote":
        y = draw_kicker(y + 38)
        q_ov = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
        ImageDraw.Draw(q_ov).text((0, -24), "“", font=get_font("serif", 220), fill=hex_rgba(theme["accent"], 64))
        paste_rgba(img, q_ov, (x0 - 12, y - 34))
        q_top = y + 36
        q_text = sc.get("quote") or sc.get("headline") or ""
        q_sz = 70 if len(str(q_text)) < 75 else 58
        qy, _ = draw_rich_headline(
            img, draw, q_text, x0 + 36, q_top, q_sz, max_w - 42, int(q_sz * 1.08),
            stage_ink, theme["accent"], dark_stage, vt, hi_delay=ev["hi_delay"],
            strike=bool(sc.get("strike")), circle=str(sc.get("annotate", "")).lower() == "circle", max_lines=5,
        )
        bar_h = int((qy - q_top + 10) * ease_out(vt / 0.45))
        if bar_h > 6:
            draw.rounded_rectangle([x0, q_top + 6, x0 + 8, q_top + 6 + bar_h], radius=4, fill=theme["accent"])
        if sc.get("author") or sc.get("role"):
            ay = qy + 32
            if sc.get("author"):
                draw_tracked_text(draw, (x0 + 36, ay), f"— {str(sc['author']).upper()}", font=get_font("mono", 21), fill=stage_ink, tracking=1.3)
                ay += 34
            if sc.get("role"):
                draw.text((x0 + 36, ay), str(sc["role"]), font=get_font("sans", 24), fill=stage_muted)

    elif stype == "split_reveal":
        y = draw_kicker(y + 4)
        if sc.get("title") or sc.get("headline"):
            y = draw_title_block(y, sc.get("title") or sc.get("headline"), max_lines=2, start_sz=64) + 18
        box_h = min(560, 1190 - y)
        fw, fh = max_w - 20, box_h - 20
        box = (x0, y, x0 + max_w, y + box_h)
        if not dark_stage:
            draw_soft_shadow(img, box, radius=18, blur=20, opacity=38, offset=(0, 14))
        draw.rounded_rectangle(box, radius=18, fill=theme["surface"], outline=theme["border"], width=2)
        im_b = extra_plates.get(f"{idx}:before")
        im_a = extra_plates.get(f"{idx}:after")
        if im_b and im_a:
            wipe_p = ease_out((lt - 0.35) / max(0.85, meta["dur"] * 0.45))
            split_x = int(fw * (0.12 + 0.76 * wipe_p))
            comp = im_b.resize((fw, fh), Image.Resampling.BICUBIC).copy()
            if split_x > 0:
                comp.paste(im_a.resize((fw, fh), Image.Resampling.BICUBIC).crop((0, 0, split_x, fh)), (0, 0))
            if img.mode == "RGBA":
                img.paste(comp.convert("RGBA"), (x0 + 10, y + 10))
            else:
                img.paste(comp, (x0 + 10, y + 10))
            dx = x0 + 10 + split_x
            draw.line([(dx, y + 10), (dx, y + 10 + fh)], fill=theme["accent"], width=6)
            draw.ellipse([dx - 16, y + box_h // 2 - 16, dx + 16, y + box_h // 2 + 16], fill=theme["accent"], outline="#FFFFFF", width=3)
            bl = str(sc.get("before_label", "BEFORE")).upper()
            al = str(sc.get("after_label", "AFTER")).upper()
            aw_l = int(tracked_length(al, f_kicker, 1.3)) + 26
            draw_alpha_rect(img, (x0 + 24, y + 24, x0 + 24 + aw_l, y + 64), 10, (16, 23, 36, 224))
            draw_tracked_text(draw, (x0 + 37, y + 33), al, font=f_kicker, fill="#F7F3EA", tracking=1.3)
            bw_l = int(tracked_length(bl, f_kicker, 1.3)) + 26
            draw_alpha_rect(img, (x0 + max_w - 24 - bw_l, y + 24, x0 + max_w - 24, y + 64), 10, (16, 23, 36, 224))
            draw_tracked_text(draw, (x0 + max_w - 11 - bw_l, y + 33), bl, font=f_kicker, fill="#CBD5E1", tracking=1.3)

    elif stype in ("compare", "split_compare"):
        y = draw_kicker(y + 4)
        y = draw_title_block(y, sc.get("title", ""), max_lines=2, start_sz=64) + 20
        avail_h = max(460, 1214 - y)
        card_h = min(268, (avail_h - 22) // 2)
        cards = [
            (sc.get("left_label", "OLD WAY"), sc.get("left_title", ""), sc.get("left_points", []), False, e2),
            (sc.get("right_label", "TOP 0.1%"), sc.get("right_title", ""), sc.get("right_points", []), True, e3),
        ]
        for lbl, title, pts, win, anim in cards:
            ox = int((1.0 - anim) * (24 if win else -24))
            cbox = (x0 + ox, y, x0 + max_w + ox, y + card_h)
            if win and not dark_stage:
                draw_soft_shadow(img, cbox, radius=22, blur=20, opacity=38, offset=(0, 12))
            draw.rounded_rectangle(
                cbox, radius=22, fill=theme["surface"] if win else theme["alt"],
                outline=theme["accent"] if win else theme["border"], width=4 if win else 2,
            )
            badge_sym = "✓  " if win else "×  "
            draw_tracked_text(draw, (x0 + 32 + ox, y + 22), badge_sym + str(lbl).upper(), font=f_kicker,
                              fill=theme["accent"] if win else theme["muted"], tracking=1.4)
            f_ct, ct_lines, ct_sz = fit_text_lines(title, "serif", 42, 32, max_w - 64, 2)
            ty = draw_lines(draw, ct_lines, x0 + 32 + ox, y + 54, f_ct, theme["ink"] if win else theme["muted"], int(ct_sz * 1.08))
            # Multi-row wrapping chips so points NEVER silently vanish
            cx, cy_chip = x0 + 32 + ox, ty + 12
            f_chip = get_font("sans_sb", 19)
            for pt in pts[:4]:
                pt_s = str(pt)
                pw = int(f_chip.getlength(pt_s)) + 26
                if cx + pw > x0 + max_w - 28 + ox:
                    cx = x0 + 32 + ox
                    cy_chip += 44
                if cy_chip + 36 > y + card_h - 10:
                    break
                draw.rounded_rectangle([cx, cy_chip, cx + pw, cy_chip + 36], radius=10,
                                       fill=theme["alt"] if win else theme["surface"])
                draw.text((cx + 13, cy_chip + 6), pt_s, font=f_chip, fill=theme["accent"] if win else theme["muted"])
                cx += pw + 10
            y += card_h + 22

    elif stype in ("newspaper", "clippings"):
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=62) + 12
        clips = (sc.get("clippings") or [])[:3]
        angles = (-2.4, 2.0, -0.8)
        avail_h = max(460, 1218 - y)
        pitch = min(204, max(150, (avail_h - 240) // max(1, len(clips) - 1))) if len(clips) > 1 else 0
        for ci, cl in enumerate(clips):
            t_in = ci * 0.42
            if lt < t_in and ci > 0:
                continue
            ce = spring(lt - t_in, stiffness=210.0, damping=18.0)
            hi_p = ease_out((lt - (t_in + 0.28)) / 0.42) if cl.get("highlight") else 0.0
            card_im = render_newspaper_card(
                cl.get("source", "ARCHIVE"), cl.get("date", ""), cl.get("headline", ""),
                cl.get("highlight", ""), angles[ci % len(angles)], hi_p, theme,
            )
            cy_c = min(1218 - card_im.height, y + ci * pitch) + int((1.0 - ce) * -38)
            cx_c = x0 + (max_w - card_im.width) // 2
            paste_rgba(img, card_im, (cx_c, cy_c))

    elif stype in ("scale", "balance"):
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=64) + 10
        sh_box = min(540, (1120 if sc.get("verdict") else 1200) - y)
        l_cut = extra_plates.get(f"{idx}:left_cut")
        r_cut = extra_plates.get(f"{idx}:right_cut")
        draw_brass_scale(img, (x0, y, x0 + max_w, y + sh_box), sc, lt, theme, left_cutout=l_cut, right_cutout=r_cut)
        if sc.get("verdict"):
            vy = y + sh_box + 8
            f_v, v_lines, v_sz = fit_text_lines(str(sc["verdict"]), "serif_i", 42, 32, max_w, 2)
            draw_lines(draw, v_lines, x0, vy, f_v, theme["accent"], int(v_sz * 1.12))

    elif stype in ("flow", "diagram"):
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=62) + 18
        nodes = (sc.get("nodes") or [])[:4]
        active = min(len(nodes) - 1, int((lt / max(meta["dur"], 0.1)) * len(nodes))) if nodes else 0
        avail_h = max(420, 1216 - y)
        gap_n = 36 if len(nodes) <= 3 else 28
        nh = min(148, max(106, (avail_h - gap_n * max(0, len(nodes) - 1)) // max(1, len(nodes))))
        for ni, nd in enumerate(nodes):
            ne = spring(lt - 0.08 - ni * 0.16)
            oy = int((1.0 - ne) * 18)
            is_act = ni == active or bool(nd.get("highlight"))
            nbox = (x0 + 16, y + oy, x0 + max_w - 16, y + oy + nh)
            if is_act and not dark_stage:
                draw_soft_shadow(img, nbox, radius=18, blur=16, opacity=34, offset=(0, 10))
            draw.rounded_rectangle(
                nbox, radius=18, fill=theme["surface"] if is_act else theme["alt"],
                outline=theme["accent"] if is_act else theme["border"], width=3 if is_act else 2,
            )
            tag = str(nd.get("tag") or f"STEP 0{ni + 1}").upper()
            draw_tracked_text(draw, (nbox[0] + 26, nbox[1] + 16), tag, font=get_font("mono", 17),
                              fill=theme["accent"] if is_act else theme["muted"], tracking=1.3)
            val_w = 0
            if nd.get("value"):
                vs = str(nd["value"])
                f_nv = get_font("mono", 23)
                val_w = int(f_nv.getlength(vs)) + 24
                draw.text((nbox[2] - 26 - f_nv.getlength(vs), nbox[1] + (nh - 26) // 2), vs, font=f_nv,
                          fill=theme["accent"] if is_act else theme["muted"])
            f_nt, nt_lines, nt_sz = fit_text_lines(str(nd.get("title", "")), "serif", 40 if nh >= 126 else 34, 26, (nbox[2] - nbox[0]) - 56 - val_w, 2)
            draw_lines(draw, nt_lines, nbox[0] + 26, nbox[1] + 44, f_nt, theme["ink"] if is_act else theme["muted"], int(nt_sz * 1.06))
            if ni < len(nodes) - 1:
                ap = ease_out((lt - 0.18 - ni * 0.16) / 0.28)
                ax = x0 + max_w // 2
                ay0 = nbox[3] + 3
                ay1 = ay0 + int((gap_n - 8) * ap)
                if ay1 > ay0 + 4:
                    draw.line([(ax, ay0), (ax, ay1)], fill=theme["accent"] if is_act else theme["border"], width=4)
                    if ap > 0.65:
                        draw.polygon([(ax - 8, ay1 - 7), (ax + 8, ay1 - 7), (ax, ay1 + 4)],
                                     fill=theme["accent"] if is_act else theme["border"])
            y += nh + gap_n

    elif stype in ("unit_grid", "waffle"):
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=62) + 16
        card_h = min(590, 1185 - y)
        box = (x0, y, x0 + max_w, y + card_h)
        if not dark_stage:
            draw_soft_shadow(img, box, radius=24, blur=20, opacity=36, offset=(0, 12))
        draw.rounded_rectangle(box, radius=24, fill=theme["surface"], outline=theme["border"], width=2)
        hi_n = int(sc.get("highlighted", sc.get("highlighted_count", 7)))
        tot_n = int(sc.get("total", sc.get("total_count", 100)))
        grid_h = card_h - 118
        draw_2x_unit_grid(img, (x0 + 18, y + 16, x0 + max_w - 18, y + 16 + grid_h),
                          hi_n, tot_n, ease_out((lt - 0.10) / max(0.85, meta["dur"] * 0.45)),
                          theme, shape=str(sc.get("shape", "circle")))
        # Clean bottom ratio legend bar inside the card
        ly = y + card_h - 92
        draw.line([(x0 + 32, ly), (x0 + max_w - 32, ly)], fill=theme["border"], width=2)
        stat_s = str(sc.get("ratio_display") or f"{hi_n} / {tot_n}")
        f_rs = get_font("serif", 46)
        draw.text((x0 + 32, ly + 18), stat_s, font=f_rs, fill=theme["accent"])
        rx = x0 + 52 + int(f_rs.getlength(stat_s))
        leg_hi = str(sc.get("legend_hi") or "HIGHLIGHTED SHARE").upper()
        leg_rest = str(sc.get("legend_rest") or "REMAINDER").upper()
        draw.ellipse([rx, ly + 24, rx + 14, ly + 38], fill=theme["accent"])
        draw_tracked_text(draw, (rx + 24, ly + 22), leg_hi, font=get_font("mono", 17), fill=theme["ink"], tracking=1.1)
        draw.ellipse([rx, ly + 54, rx + 14, ly + 68], fill=theme["border"])
        draw_tracked_text(draw, (rx + 24, ly + 52), leg_rest, font=get_font("mono", 16), fill=theme["muted"], tracking=1.1)
        if sc.get("source_note"):
            draw_tracked_text(draw, (x0 + 8, y + card_h + 16), f"SOURCE: {str(sc['source_note']).upper()}",
                              font=get_font("mono", 15), fill=stage_muted, tracking=1.2)

    elif stype in ("waterfall", "bridge"):
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=62) + 18
        card_h = min(565, 1182 - y)
        box = (x0, y, x0 + max_w, y + card_h)
        if not dark_stage:
            draw_soft_shadow(img, box, radius=24, blur=20, opacity=34, offset=(0, 12))
        draw.rounded_rectangle(box, radius=24, fill=theme["surface"], outline=theme["border"], width=2)
        draw_2x_waterfall(
            img, (x0 + 16, y + 18, x0 + max_w - 16, y + card_h - 14),
            sc.get("steps", []), ease_out((lt - 0.10) / max(0.9, meta["dur"] * 0.52)),
            theme, prefix=str(sc.get("prefix", "$")), suffix=str(sc.get("suffix", "")),
        )
        if sc.get("source_note"):
            draw_tracked_text(draw, (x0 + 8, y + card_h + 16), f"SOURCE: {str(sc['source_note']).upper()}",
                              font=get_font("mono", 15), fill=stage_muted, tracking=1.2)

    elif stype in ("document_zoom", "evidence"):
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=62) + 18
        card_h = min(565, 1185 - y)
        box = (x0, y, x0 + max_w, y + card_h)
        if not dark_stage:
            draw_soft_shadow(img, box, radius=18, blur=22, opacity=40, offset=(0, 14))
        # Archival fine-print document sheet
        doc_bg = "#FAF6EC" if not theme["dark"] else "#1B2840"
        doc_ink = "#161F30" if not theme["dark"] else "#F7F3EA"
        doc_dim = "#8C93A0" if not theme["dark"] else "#64748B"
        draw.rounded_rectangle(box, radius=18, fill=doc_bg, outline=theme["border"], width=2)
        hdr = str(sc.get("doc_header") or "FILING EXCERPT // SECTION 4.2").upper()
        dt_s = str(sc.get("doc_date") or "PUBLIC RECORD").upper()
        draw_tracked_text(draw, (x0 + 30, y + 22), hdr, font=get_font("mono", 17), fill=doc_dim, tracking=1.3)
        draw_tracked_text(draw, (x0 + max_w - 30 - tracked_length(dt_s, get_font("mono", 17), 1.2), y + 22), dt_s,
                          font=get_font("mono", 17), fill=doc_dim, tracking=1.2)
        draw.line([(x0 + 30, y + 52), (x0 + max_w - 30, y + 52)], fill=theme["border"], width=2)

        f_fine = get_font("sans", 22)
        before_txt = str(sc.get("context_before") or "Notwithstanding any prior notice or promotional offer, standard recurring terms apply automatically upon renewal unless cancelled in writing.")
        after_txt = str(sc.get("context_after") or "Subscriber waives consolidated dispute claims and agrees to revised schedule rates effective on the next billing cycle.")
        cy_d = y + 72
        cy_d = draw_lines(draw, wrap_text(before_txt, f_fine, max_w - 60)[:3], x0 + 30, cy_d, f_fine, doc_dim, 31) + 18

        # Animated magnifying spotlight card lifting out the smoking-gun clause!
        zoom_p = spring(lt - 0.25, stiffness=210.0, damping=18.0)
        clause = str(sc.get("clause") or sc.get("quote") or "")
        f_cl, cl_lines, cl_sz = fit_text_lines(clause, "serif", 44, 30, max_w - 84, 3)
        cl_lh = int(cl_sz * 1.12)
        cl_h = len(cl_lines) * cl_lh + 46
        c_box = (x0 + 18, cy_d - int(zoom_p * 6), x0 + max_w - 18, cy_d - int(zoom_p * 6) + cl_h)
        draw_soft_shadow(img, c_box, radius=16, blur=18, opacity=48, offset=(0, 12))
        draw.rounded_rectangle(c_box, radius=16, fill=theme["surface"], outline=theme["accent"], width=4)
        hi_p = ease_out((lt - ev["hi_delay"]) / 0.42)
        ly_c = c_box[1] + 22
        for ln in cl_lines:
            lw_c = int(f_cl.getlength(ln))
            if hi_p > 0.04:
                draw_alpha_rect(img, (c_box[0] + 24, ly_c + 4, c_box[0] + 28 + int(lw_c * hi_p), ly_c + cl_lh - 4),
                                6, hex_rgba("#F2C56B", 88 if theme["dark"] else 125))
            draw.text((c_box[0] + 26, ly_c), ln, font=f_cl, fill=doc_ink)
            ly_c += cl_lh

        if sc.get("callout") and zoom_p > 0.5:
            co = str(sc["callout"]).upper()
            cw_c = int(tracked_length(co, get_font("mono", 17), 1.3)) + 28
            draw.rounded_rectangle([c_box[2] - cw_c - 18, c_box[1] - 18, c_box[2] - 18, c_box[1] + 18],
                                   radius=9, fill=theme["accent"])
            draw_tracked_text(draw, (c_box[2] - cw_c - 4, c_box[1] - 9), co, font=get_font("mono", 17), fill=theme["accent_fg"], tracking=1.3)

        rem_y = c_box[3] + 22
        if rem_y + 40 < y + card_h - 14:
            draw_lines(draw, wrap_text(after_txt, f_fine, max_w - 60)[:2], x0 + 30, rem_y, f_fine, doc_dim, 31)
        if sc.get("source_note"):
            draw_tracked_text(draw, (x0 + 8, y + card_h + 16), f"SOURCE: {str(sc['source_note']).upper()}",
                              font=get_font("mono", 15), fill=stage_muted, tracking=1.2)

    elif stype in ("map_route", "geo_card"):
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=62) + 18
        card_h = min(560, 1182 - y)
        box = (x0, y, x0 + max_w, y + card_h)
        if not dark_stage:
            draw_soft_shadow(img, box, radius=20, blur=20, opacity=38, offset=(0, 14))
        draw.rounded_rectangle(box, radius=20, fill=theme["surface"], outline=theme["border"], width=2)
        map_im = art_plates.get(idx)
        draw_2x_map_route(
            img, (x0 + 12, y + 12, x0 + max_w - 12, y + card_h - 12),
            sc.get("pins", []), ease_out((lt - 0.12) / max(0.9, meta["dur"] * 0.56)),
            theme, map_plate=map_im, route_label=str(sc.get("route_label", "")),
        )
        if sc.get("source_note"):
            draw_tracked_text(draw, (x0 + 8, y + card_h + 16), f"SOURCE: {str(sc['source_note']).upper()}",
                              font=get_font("mono", 15), fill=stage_muted, tracking=1.2)

    elif stype == "match_cut":
        y = draw_kicker(y + 8)
        raw_frames = sc.get("frames") or sc.get("cards") or [sc.get("headline") or "LOOK CLOSER", "EXACT MATH", "HIDDEN COST"]
        frames_mc = [({"text": f} if isinstance(f, str) else f) for f in raw_frames]
        n_mc = max(1, len(frames_mc))
        fi_mc = min(n_mc - 1, int((lt / max(meta["dur"], 0.1)) * n_mc))
        card_mc = frames_mc[fi_mc]
        mc_palettes = [
            ("#141F33", "#F7F3EA", "#F2C56B"),
            ("#F7F3EA", "#161F30", "#C62828"),
            ("#C62828", "#FFFFFF", "#F2C56B"),
            ("#EFE7D4", "#161F30", "#8C5E08"),
        ]
        bg_c, fg_c, acc_c = mc_palettes[fi_mc % len(mc_palettes)]
        box = (x0, y + 20, x0 + max_w, min(1210, y + 700))
        if not dark_stage:
            draw_soft_shadow(img, box, radius=24, blur=22, opacity=40, offset=(0, 14))
        draw.rounded_rectangle(box, radius=24, fill=card_mc.get("bg", bg_c), outline=acc_c, width=4)
        txt_mc = str(card_mc.get("text", ""))
        f_mc, mc_lines, mc_sz = fit_text_lines(txt_mc, "serif", 104, 54, max_w - 96, 3)
        lh_mc = int(mc_sz * 1.04)
        cy_mc = box[1] + ((box[3] - box[1]) - len(mc_lines) * lh_mc) // 2
        for ln in mc_lines:
            lw_mc = f_mc.getlength(ln)
            draw.text((x0 + (max_w - lw_mc) / 2, cy_mc), ln, font=f_mc, fill=card_mc.get("fg", fg_c))
            cy_mc += lh_mc

    elif stype == "desk_collage":
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=58) + 12
        p_items = (sc.get("polaroids") or sc.get("items") or [])[:3]
        slots = [(x0 + 18, y + 14, 380, 320), (x0 + 422, y + 48, 380, 320), (x0 + 190, y + 276, 420, 290)]
        for pi, pit in enumerate(p_items):
            px, py, pw_p, ph_p = slots[pi % len(slots)]
            pe = spring(lt - pi * 0.22)
            py_now = min(1215 - ph_p, py + int((1.0 - pe) * 34))
            pbox = (px, py_now, px + pw_p, py_now + ph_p)
            draw_soft_shadow(img, pbox, radius=8, blur=18, opacity=44, offset=(0, 14))
            draw.rounded_rectangle(pbox, radius=6, fill="#FDFBF6", outline="#C4B89E", width=2)
            # Masking tape strip on top
            draw_alpha_rect(img, (px + pw_p // 2 - 52, py_now - 10, px + pw_p // 2 + 52, py_now + 14), 3, (232, 218, 186, 215))
            draw.rectangle([px + 14, py_now + 16, px + pw_p - 14, py_now + ph_p - 54], fill=theme["alt"])
            cap = str(pit.get("caption") or pit.get("label") or "")
            f_pc = get_font("serif_i", 28)
            draw.text((px + (pw_p - f_pc.getlength(cap)) / 2, py_now + ph_p - 44), cap, font=f_pc, fill="#161F30")

    elif stype == "statement_shock":
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=58) + 16
        rows_st = (sc.get("rows") or sc.get("items") or [])[:5]
        avail_h = max(380, 1185 - y)
        row_h = min(84, max(58, (avail_h - 148) // max(1, len(rows_st))))
        card_h = min(avail_h, 112 + len(rows_st) * row_h + (56 if sc.get("callout") else 16))
        box = (x0, y, x0 + max_w, y + card_h)
        if not dark_stage:
            draw_soft_shadow(img, box, radius=16, blur=22, opacity=40, offset=(0, 14))
        draw.rounded_rectangle(box, radius=16, fill=theme["surface"], outline=theme["border"], width=2)
        draw_tracked_text(draw, (x0 + 28, y + 22), str(sc.get("issuer") or "MONTHLY STATEMENT // ITEMIZED").upper(),
                          font=get_font("mono", 17), fill=theme["ink"], tracking=1.3)
        draw.line([(x0 + 28, y + 58), (x0 + max_w - 28, y + 58)], fill=theme["ink"], width=3)
        ry = y + 74
        f_sr = get_font("sans_m", 24)
        f_sv = get_font("mono", 23)
        circ_p = ease_out((lt - ev["hi_delay"]) / 0.42)
        for r_it in rows_st:
            flag = bool(r_it.get("highlight") or r_it.get("flagged"))
            if flag:
                draw.rounded_rectangle([x0 + 18, ry - 8, x0 + max_w - 18, ry + row_h - 14], radius=10,
                                       fill=theme["alt"], outline=theme["accent"], width=3)
            col_r = theme["accent"] if flag else theme["muted"]
            lbl_r = str(r_it.get("label", ""))
            val_r = str(r_it.get("value", ""))
            vw_r = int(f_sv.getlength(val_r))
            draw.text((x0 + 30, ry + 8), lbl_r, font=f_sr, fill=col_r)
            vx_r = x0 + max_w - 32 - vw_r
            draw.text((vx_r, ry + 9), val_r, font=f_sv, fill=col_r)
            if flag and circ_p > 0.05:
                draw_grease_circle(img, (vx_r - 8, ry + 2, vx_r + vw_r + 8, ry + 40), circ_p, theme["accent"])
            ry += row_h
        if sc.get("callout") and circ_p > 0.4:
            co_s = f"●  {str(sc['callout']).upper()}"
            cw_s = int(tracked_length(co_s, get_font("mono", 17), 1.3)) + 34
            draw.rounded_rectangle([x0 + 28, ry + 4, x0 + 28 + cw_s, ry + 44], radius=10, fill=theme["accent"])
            draw_tracked_text(draw, (x0 + 44, ry + 14), co_s, font=get_font("mono", 17), fill=theme["accent_fg"], tracking=1.3)

    elif stype == "race_counter":
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=60) + 16
        prog_rc = ease_out((lt - 0.12) / max(1.0, meta["dur"] * 0.56))
        lv = float(sc.get("left_value", 0.38))
        rv = float(sc.get("right_value", 5.75))
        max_rc = max(lv, rv, 1e-6)
        col_w = (max_w - 22) // 2
        card_h = min(490, 1130 - y)
        pre_l = str(sc.get("left_prefix", sc.get("prefix", "$")))
        pre_r = str(sc.get("right_prefix", sc.get("prefix", "$")))
        suf_l = str(sc.get("left_suffix", sc.get("suffix", "")))
        suf_r = str(sc.get("right_suffix", sc.get("suffix", "")))
        for ci, (lbl_c, raw_v, pre_c, suf_c, is_win) in enumerate((
            (sc.get("left_label", "BASELINE"), lv, pre_l, suf_l, lv > rv),
            (sc.get("right_label", "ACTUAL"), rv, pre_r, suf_r, rv >= lv),
        )):
            cx0 = x0 + ci * (col_w + 22)
            cbox = (cx0, y, cx0 + col_w, y + card_h)
            if is_win and not dark_stage:
                draw_soft_shadow(img, cbox, radius=20, blur=18, opacity=38, offset=(0, 12))
            draw.rounded_rectangle(cbox, radius=20, fill=theme["surface"],
                                   outline=theme["accent"] if is_win else theme["border"], width=4 if is_win else 2)
            draw_tracked_text(draw, (cx0 + 24, y + 22), str(lbl_c).upper(), font=get_font("mono", 17),
                              fill=theme["accent"] if is_win else theme["muted"], tracking=1.2)
            cur_v = raw_v * prog_rc
            v_str = f"{pre_c}{int(round(cur_v)):,}{suf_c}" if raw_v.is_integer() else f"{pre_c}{cur_v:.2f}{suf_c}"
            draw.text((cx0 + 24, y + 54), v_str, font=get_font("serif", 68), fill=theme["accent"] if is_win else theme["ink"])
            bar_max_h = max(60, card_h - 176)
            bh_now = max(12, int(bar_max_h * (cur_v / max_rc)))
            bx_bar = cx0 + (col_w - 120) // 2
            draw.rounded_rectangle([bx_bar, y + card_h - 24 - bh_now, bx_bar + 120, y + card_h - 24],
                                   radius=12, fill=theme["accent"] if is_win else theme["border"])
        if sc.get("delta_badge") and lt >= meta["dur"] * 0.50:
            db_s = str(sc["delta_badge"]).upper()
            db_w = int(tracked_length(db_s, get_font("mono", 20), 1.4)) + 48
            dx0 = x0 + (max_w - db_w) // 2
            dy0 = y + card_h + 18
            draw.rounded_rectangle([dx0, dy0, dx0 + db_w, dy0 + 50], radius=25, fill=theme["accent"])
            draw_tracked_text(draw, (dx0 + 24, dy0 + 14), db_s, font=get_font("mono", 20), fill=theme["accent_fg"], tracking=1.4)

    elif stype in ("chat_thread", "notification_shock"):
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=58) + 14
        msgs = (sc.get("messages") or sc.get("items") or [])[:5]
        avail_h = max(360, 1185 - y)
        card_h = min(avail_h, 580)
        box = (x0, y, x0 + max_w, y + card_h)
        if not dark_stage:
            draw_soft_shadow(img, box, radius=22, blur=20, opacity=36, offset=(0, 12))
        draw.rounded_rectangle(box, radius=22, fill=theme["surface"], outline=theme["border"], width=2)
        draw.rectangle([x0 + 2, y + 2, x0 + max_w - 2, y + 54], fill=theme["alt"])
        draw_tracked_text(draw, (x0 + 24, y + 18), f"●  {str(sc.get('channel') or 'VERIFIED THREAD').upper()}", font=get_font("mono", 16), fill=theme["ink"], tracking=1.2)
        by = y + 70
        f_msg = get_font("sans_m", 23)
        for mi, m in enumerate(msgs):
            flag = bool(m.get("highlight") or m.get("flagged"))
            out_side = str(m.get("side") or ("incoming" if mi % 2 == 0 else "outgoing")).lower() in ("outgoing", "right")
            txt_m = str(m.get("text") or m.get("label") or "")
            m_lines = wrap_text(txt_m, f_msg, max_w - 140)[:2]
            bh_m = 34 + len(m_lines) * 30
            if by + bh_m > y + card_h - 14:
                break
            bw_m = min(max_w - 84, max(240, int(max((f_msg.getlength(ln) for ln in m_lines), default=160)) + 44))
            bx0 = (x0 + max_w - 26 - bw_m) if out_side and not flag else (x0 + 26)
            fill_b = theme["accent"] if flag else (theme["ink"] if out_side else theme["alt"])
            fg_b = theme["accent_fg"] if flag else (theme["bg"] if out_side else theme["ink"])
            draw.rounded_rectangle([bx0, by, bx0 + bw_m, by + bh_m], radius=16, fill=fill_b)
            draw_lines(draw, m_lines, bx0 + 20, by + 15, f_msg, fg_b, 30)
            by += bh_m + 14

    elif stype in ("search_bar", "browser_receipt"):
        y = draw_kicker(y + 6)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=58) + 14
        q_txt = str(sc.get("query") or sc.get("headline") or "SEC 10-K filing")
        draw.rounded_rectangle([x0, y, x0 + max_w, y + 72], radius=36, fill=theme["surface"], outline=theme["ink"], width=3)
        draw.text((x0 + 30, y + 20), f"⌕  {q_txt[:36]}", font=get_font("sans_sb", 26), fill=theme["ink"])
        y += 94
        card_h = min(440, 1185 - y)
        box = (x0, y, x0 + max_w, y + card_h)
        if not dark_stage:
            draw_soft_shadow(img, box, radius=20, blur=20, opacity=36, offset=(0, 12))
        draw.rounded_rectangle(box, radius=20, fill=theme["surface"], outline=theme["border"], width=2)
        draw_tracked_text(draw, (x0 + 28, y + 22), str(sc.get("result_url") or "SEC.GOV // ARCHIVE").upper(), font=get_font("mono", 15), fill=theme["muted"], tracking=1.2)
        f_rt, rt_lines, rt_sz = fit_text_lines(str(sc.get("result_title") or sc.get("title") or ""), "serif", 44, 30, max_w - 56, 2)
        ry = draw_lines(draw, rt_lines, x0 + 28, y + 54, f_rt, theme["ink"], int(rt_sz * 1.1)) + 12
        f_sn = get_font("sans", 23)
        draw_lines(draw, wrap_text(str(sc.get("snippet") or sc.get("clause") or ""), f_sn, max_w - 56)[:4], x0 + 28, ry, f_sn, theme["muted"], 32)

    elif stype in ("timeline_scrubber", "scrubber"):
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=58) + 14
        stops = (sc.get("stops") or sc.get("milestones") or sc.get("steps") or [{"year": "2026", "title": "Inflection"}])[:6]
        act_i = min(len(stops) - 1, int((lt / max(meta["dur"], 0.1)) * len(stops)))
        draw.rounded_rectangle([x0, y, x0 + max_w, y + 120], radius=18, fill=theme["surface"], outline=theme["border"], width=2)
        draw.line([(x0 + 48, y + 52), (x0 + max_w - 48, y + 52)], fill=theme["border"], width=4)
        for si, st_it in enumerate(stops):
            sx = x0 + 56 + int((max_w - 112) * (si / max(1, len(stops) - 1)))
            r_dot = 11 if si == act_i else 7
            draw.ellipse([sx - r_dot, y + 52 - r_dot, sx + r_dot, y + 52 + r_dot], fill=theme["accent"] if si <= act_i else theme["border"])
            yr = str(st_it.get("year") or st_it.get("num") or f"0{si + 1}")
            draw.text((sx - 20, y + 74), yr, font=get_font("mono", 16), fill=theme["accent"] if si == act_i else theme["muted"])
        y += 142
        cur = stops[act_i]
        card_h = min(380, 1185 - y)
        draw.rounded_rectangle([x0, y, x0 + max_w, y + card_h], radius=22, fill=theme["surface"], outline=theme["accent"], width=3)
        draw_tracked_text(draw, (x0 + 30, y + 26), str(cur.get("year") or ""), font=get_font("mono", 20), fill=theme["accent"], tracking=1.3)
        if cur.get("value"):
            vs = str(cur["value"])
            f_sv = get_font("serif", 54)
            draw.text((x0 + max_w - 30 - f_sv.getlength(vs), y + 16), vs, font=f_sv, fill=theme["accent"])
        f_ct, ct_l, ct_sz = fit_text_lines(str(cur.get("title") or ""), "serif", 46, 32, max_w - 60, 2)
        ty = draw_lines(draw, ct_l, x0 + 30, y + 84, f_ct, theme["ink"], int(ct_sz * 1.1)) + 10
        if cur.get("desc"):
            draw_lines(draw, wrap_text(str(cur["desc"]), get_font("sans", 23), max_w - 60)[:3], x0 + 30, ty, get_font("sans", 23), theme["muted"], 31)

    elif stype in ("exploded_view", "layered_anatomy"):
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=56) + 10
        art_box = (x0, y, x0 + max_w, min(1130, y + 520))
        if has_art:
            y = draw_art_stage(y, min(500, art_box[3] - y))
        for p_item in (sc.get("pins") or sc.get("callouts") or [])[:4]:
            draw_callout_pin(img, draw, art_box, p_item, lt, theme, clamp_box=art_box)

    elif stype in ("kinetic_type", "type_slam"):
        y = draw_kicker(y + 24) + 32
        lines_k = (sc.get("lines") or [sc.get("headline") or sc.get("title") or plan.get("title", "")])[:4]
        for li, ln_it in enumerate(lines_k):
            txt_k = ln_it.get("text", "") if isinstance(ln_it, dict) else str(ln_it)
            hi_k = bool(ln_it.get("accent") or ln_it.get("highlight")) if isinstance(ln_it, dict) else (li == len(lines_k) - 1)
            f_k, kl, ksz = fit_text_lines(txt_k, "serif_i" if hi_k else "serif", 96, 56, max_w, 2)
            y = draw_lines(draw, kl, x0, y, f_k, theme["accent"] if hi_k else stage_ink, int(ksz * 1.02)) + 10

    elif stype in ("ranking_ladder", "pyramid", "leaderboard"):
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=58) + 16
        tiers = (sc.get("tiers") or sc.get("items") or sc.get("bars") or [])[:5]
        avail_h = max(360, 1185 - y)
        row_h = min(104, max(68, (avail_h - 12 * len(tiers)) // max(1, len(tiers))))
        for ti, tr in enumerate(tiers):
            is_top = bool(tr.get("highlight")) or ti == 0
            w_now = int(max_w * (0.62 + 0.38 * (ti / max(1, len(tiers) - 1)))) if sc.get("pyramid") else max_w
            tx0 = x0 + (max_w - w_now) // 2
            draw.rounded_rectangle([tx0, y, tx0 + w_now, y + row_h - 12], radius=16,
                                   fill=theme["accent"] if is_top else theme["surface"],
                                   outline=theme["accent"] if is_top else theme["border"], width=2)
            fg_t = theme["accent_fg"] if is_top else theme["ink"]
            rk = str(tr.get("rank") or f"#{ti + 1}")
            lbl_t = f"{rk}  {tr.get('label') or tr.get('title') or ''}"
            val_t = str(tr.get("value") if tr.get("value") is not None else tr.get("display", ""))
            draw.text((tx0 + 22, y + (row_h - 44) // 2), lbl_t[:28], font=get_font("serif", 34), fill=fg_t)
            f_tv = get_font("mono", 22)
            draw.text((tx0 + w_now - 22 - f_tv.getlength(val_t), y + (row_h - 36) // 2), val_t, font=f_tv, fill=fg_t)
            y += row_h

    elif stype in ("word_act_out", "act_out"):
        y = draw_kicker(y + 42) + 56
        hero_w = str(sc.get("word") or sc.get("headline") or sc.get("title") or "HIDDEN")
        f_w, wl, wsz = fit_text_lines(hero_w, "serif", 116, 62, max_w, 2)
        y = draw_lines(draw, wl, x0, y, f_w, theme["accent"], int(wsz * 1.04)) + 24
        if sc.get("subtext"):
            f_s, sl, ssz = fit_text_lines(sc["subtext"], "sans", 28, 22, max_w, 3)
            draw_lines(draw, sl, x0, y, f_s, stage_muted, int(ssz * 1.32))

    elif stype in ("ticker_tape", "market_scroll"):
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=58) + 14
        draw.rectangle([x0, y, x0 + max_w, y + 54], fill=theme["alt"], outline=theme["ink"], width=2)
        tks = "   •   ".join(f"{t.get('sym', '')} {t.get('val', '')}" for t in (sc.get("tickers") or [{"sym": "CPI", "val": "+3.4%"}, {"sym": "MARGIN", "val": "15X"}])[:4])
        draw.text((x0 + 18, y + 14), tks[:48], font=get_font("mono", 20), fill=theme["accent"])
        y += 74
        draw.rounded_rectangle([x0, y, x0 + max_w, min(1180, y + 320)], radius=20, fill=theme["surface"], outline=theme["border"], width=2)
        draw.text((x0 + 28, y + 26), str(sc.get("metric_label", "LIVE INDEX")).upper(), font=get_font("mono", 18), fill=theme["muted"])
        draw.text((x0 + 28, y + 62), str(sc.get("metric_value") or sc.get("value") or "+340%"), font=get_font("serif", 92), fill=theme["accent"])

    elif stype in ("redacted_memo", "classified_file"):
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=58) + 14
        lns = (sc.get("lines") or [{"text": "Internal filing declassified."}])[:5]
        box_h = min(560, 86 + len(lns) * 96)
        draw.rounded_rectangle([x0, y, x0 + max_w, y + box_h], radius=16, fill=theme["surface"], outline=theme["border"], width=2)
        ly = y + 28
        for ln in lns:
            txt_m = ln.get("text", "") if isinstance(ln, dict) else str(ln)
            hi_m = bool(ln.get("highlight")) if isinstance(ln, dict) else False
            f_m, ml, msz = fit_text_lines(txt_m, "sans_b" if hi_m else "sans", 26, 20, max_w - 56, 2)
            ly = draw_lines(draw, ml, x0 + 28, ly, f_m, theme["accent"] if hi_m else theme["ink"], int(msz * 1.28)) + 16

    elif stype in ("split_evidence", "object_proof"):
        y = draw_kicker(y + 4)
        if sc.get("title"):
            y = draw_title_block(y, sc["title"], max_lines=2, start_sz=56) + 12
        if idx in cutout_plates:
            cut_im, cut_sh = cutout_plates[idx]
            cx = x0 + (max_w - cut_im.width) // 2
            paste_rgba(img, cut_sh, (cx + 4, y + 10))
            paste_rgba(img, cut_im, (cx, y))
            y += min(370, cut_im.height + 16)
        else:
            y += 24
        rows_e = (sc.get("items") or sc.get("rows") or [])[:3]
        draw.rounded_rectangle([x0, y, x0 + max_w, min(1180, y + 72 + len(rows_e) * 58)], radius=18, fill=theme["surface"], outline=theme["border"], width=2)
        ry = y + 20
        if sc.get("metric"):
            draw.text((x0 + 26, ry), str(sc["metric"]), font=get_font("serif", 46), fill=theme["accent"])
            ry += 56
        for r in rows_e:
            draw.text((x0 + 26, ry), f"{r.get('label', '')}: {r.get('value', '')}"[:44], font=get_font("sans_sb", 24), fill=theme["accent"] if r.get("highlight") else theme["ink"])
            ry += 44

    else:  # steps / process_steps / timeline with connected vertical spine & active spotlight
        y = draw_kicker(y + 4)
        y = draw_title_block(y, sc.get("title", ""), max_lines=2, start_sz=62) + 18
        items = (sc.get("steps") or sc.get("milestones") or [])[:4]
        active = min(len(items) - 1, int((lt / max(meta["dur"], 0.1)) * len(items))) if items else 0
        avail_h = max(440, 1222 - y)
        step_pitch = min(180, avail_h // max(1, len(items)))
        card_h = step_pitch - 16
        if len(items) >= 2:
            draw.line([(x0 + 62, y + card_h // 2), (x0 + 62, y + (len(items) - 1) * step_pitch + card_h // 2)], fill=theme["border"], width=3)
        for i, st in enumerate(items):
            se = spring(lt - 0.08 - i * 0.13)
            oy = int((1.0 - se) * 18)
            is_act = i == active
            sbox = (x0, y + oy, x0 + max_w, y + oy + card_h)
            if is_act and not dark_stage:
                draw_soft_shadow(img, sbox, radius=20, blur=18, opacity=34, offset=(0, 10))
            draw.rounded_rectangle(
                sbox, radius=20, fill=theme["surface"] if is_act else theme["alt"],
                outline=theme["accent"] if is_act else theme["border"], width=3 if is_act else 1,
            )
            num = str(st.get("num") or st.get("year") or f"{i + 1:02d}")
            badge_y = y + oy + max(16, (card_h - 72) // 2)
            draw.rounded_rectangle(
                [x0 + 22, badge_y, x0 + 98, badge_y + 72], radius=16,
                fill=theme["accent"] if is_act else theme["surface"], outline=theme["accent"] if is_act else theme["border"], width=2,
            )
            f_num = get_font("mono", 22 if len(num) > 2 else 28)
            draw.text((x0 + 60 - f_num.getlength(num) / 2, badge_y + 20), num, font=f_num,
                      fill=theme["accent_fg"] if is_act else theme["muted"])
            f_st_t, st_t_lines, _ = fit_text_lines(str(st.get("title", "")), "serif", 38 if card_h >= 148 else 34, 26, max_w - 150, 1)
            draw.text((x0 + 124, y + oy + 16), st_t_lines[0] if st_t_lines else "", font=f_st_t,
                      fill=theme["ink"] if is_act else theme["muted"])
            f_sd = get_font("sans", 22 if card_h >= 148 else 20)
            draw_lines(draw, wrap_text(st.get("desc", ""), f_sd, max_w - 150)[:2],
                       x0 + 124, y + oy + (60 if card_h >= 148 else 54), f_sd, theme["muted"], 27)
            y += step_pitch

    # Composite zero-seam documentary camera zoom strictly onto background (zero rectangular box seam!)
    if use_cam_layer:
        prog_c = min(1.0, lt / max(meta["dur"], 0.1))
        z = (1.0 + 0.045 * prog_c) if cam == "push_in" else (1.045 - 0.045 * prog_c)
        sx0, sy0, sx1, sy1 = 36, 232, 916, 1238
        sw, sh_s = sx1 - sx0, sy1 - sy0
        sub = img.crop((sx0, sy0, sx1, sy1))
        if z > 1.001:
            cw_z, ch_z = int(sw / z), int(sh_s / z)
            zx0, zy0 = (sw - cw_z) // 2, (sh_s - ch_z) // 2
            sub = sub.crop((zx0, zy0, zx0 + cw_z, zy0 + ch_z)).resize((sw, sh_s), Image.Resampling.BICUBIC)
        bg_img.paste(sub, (sx0, sy0), sub)
        img = bg_img
        draw = ImageDraw.Draw(img)

    # Pinned Swiss architectural HUD (masthead + progress rail) rendered cleanly on top
    if not hide_masthead:
        draw_masthead(draw, theme, plan, dark_bg=dark_stage, x0=stage_x)
    if not hide_rail:
        draw_progress_rail(draw, metas, idx, lt, theme, dark_bg=dark_stage, stage_x=stage_x)

    if not hide_caps and plan.get("burn_captions", True):
        render_captions(img, draw, t, plan, audio, theme, dark_stage=dark_stage)

    return img


def transition_blend(prev_img: Image.Image, cur_img: Image.Image, p: float, kind: str,
                     pin_hud: bool = False) -> Image.Image:
    """Broadcast transitions with velocity sheen & optional rock-solid pinned HUD on same-theme cuts."""
    raw_p = max(0.0, min(1.0, p))
    p = ease_out(raw_p)
    if kind == "dissolve":
        out = Image.blend(prev_img, cur_img, p)
    elif kind == "slash":
        out = prev_img.copy() if p < 0.5 else cur_img.copy()
        d = ImageDraw.Draw(out)
        cx = int((1.28 - 1.56 * p) * W)
        d.polygon([(cx - 125, 0), (cx + 125, 0), (cx - 215, H), (cx - 465, H)], fill="#C62828")
        d.polygon([(cx + 125, 0), (cx + 215, 0), (cx - 125, H), (cx - 215, H)], fill="#F2C56B")
        return out
    elif kind in ("wipe", "curtain"):
        out = prev_img.copy()
        split_y = int(H * p)
        if split_y > 0:
            out.paste(cur_img.crop((0, 0, W, split_y)), (0, 0))
            ImageDraw.Draw(out).line([(0, split_y), (W, split_y)], fill="#F2C56B", width=5)
    elif kind == "zoom_cut":
        scale = 1.0 + 0.14 * (1.0 - p)
        cw, ch = int(W / scale), int(H / scale)
        cx, cy = (W - cw) // 2, (H - ch) // 2
        zoomed = cur_img.crop((cx, cy, cx + cw, cy + ch)).resize((W, H), Image.Resampling.BICUBIC)
        out = Image.blend(prev_img, zoomed, min(1.0, p * 1.4))
    else:
        shift = int(W * p)
        out = Image.new("RGB", (W, H))
        if shift < W:
            out.paste(prev_img, (-shift, 0))
        if shift > 0:
            out.paste(cur_img, (W - shift, 0))
            edge_x = W - shift
            if 12 < edge_x < W - 4:
                sh = Image.new("RGBA", (28, H), (0, 0, 0, 0))
                sd = ImageDraw.Draw(sh)
                for k in range(28):
                    sd.line([(k, 0), (k, H)], fill=(8, 10, 16, int(72 * (k / 28.0))))
                paste_rgba(out, sh, (edge_x - 28, 0))
        if 0.10 < raw_p < 0.72:
            trail = ImageChops.offset(out, 14, 0)
            out = Image.blend(out, trail, 0.20 * math.sin(math.pi * raw_p))

    # Keep Swiss masthead + top progress rail rock-solid on same-polarity editorial cuts!
    if pin_hud and kind in ("push", "curtain", "wipe", "zoom_cut"):
        out.paste(cur_img.crop((0, 136, W, 224)), (0, 136))
    return out


def render_carousel(
    plan: dict, out_dir: Path, audio: dict, bases: dict[str, list[Image.Image]],
    themes: dict[str, dict], bg_plates: dict[int, Image.Image], art_plates: dict[int, Image.Image],
    cutout_plates: dict[int, tuple[Image.Image, Image.Image]], extra_plates: dict[str, Image.Image],
    art_videos: dict[int, list[Image.Image]] | None = None,
) -> list[Path]:
    """Generate a museum-grade 1080x1350 (4:5) high-save companion carousel across all 16 archetypes."""
    cdir = out_dir / "carousel"
    cdir.mkdir(parents=True, exist_ok=True)
    CW, CH = 1080, 1350
    scenes, metas = plan.get("scenes", []), audio["scenes"]
    default_tkey = str(plan.get("theme", "paper"))
    saved: list[Path] = []
    n_slides = min(8, len(scenes))

    for i in range(n_slides):
        sc, meta = scenes[i], metas[i]
        tkey = str(sc.get("theme") or default_tkey)
        th = themes[tkey]
        lt_done = max(2.2, meta["dur"] * 0.90)
        full = render_scene_frame(
            i, lt_done, meta["start"] + lt_done, 0, plan, audio, bases, themes,
            bg_plates, art_plates, cutout_plates, extra_plates,
            hide_caps=True, art_videos=art_videos, hide_rail=True, stage_x=128,
        )
        canvas = full.crop((0, 104, CW, 104 + CH)).copy()
        d = ImageDraw.Draw(canvas)
        f_m = get_font("mono", 20)
        d.line([(128, CH - 104), (CW - 128, CH - 104)], fill=th["border"], width=2)
        draw_tracked_text(d, (128, CH - 78), f"{i + 1:02d} / {n_slides:02d}", font=f_m, fill=th["muted"], tracking=1.5)
        cue = "SWIPE  →" if i < n_slides - 1 else "SAVE THIS DOSSIER  ✓"
        cw_cue = tracked_length(cue, f_m, 1.5)
        draw_tracked_text(d, (CW - 128 - cw_cue, CH - 78), cue, font=f_m, fill=th["accent"], tracking=1.5)
        p = cdir / f"slide_{i + 1:02d}.png"
        canvas.save(p)
        saved.append(p)
    return saved


def render_story_card(
    plan: dict, out_path: Path, audio: dict, bases: dict[str, list[Image.Image]],
    themes: dict[str, dict], bg_plates: dict[int, Image.Image], art_plates: dict[int, Image.Image],
    cutout_plates: dict[int, tuple[Image.Image, Image.Image]], extra_plates: dict[str, Image.Image],
    art_videos: dict[int, list[Image.Image]] | None = None,
) -> Path:
    """Render a 9:16 IG Story launch graphic with link-sticker safe clearance."""
    cover_t = min(1.0, audio["total"] * 0.4)
    im = render_scene_frame(
        0, cover_t, cover_t, 0, plan, audio, bases, themes, bg_plates, art_plates,
        cutout_plates, extra_plates, hide_caps=True, art_videos=art_videos, hide_rail=True, stage_x=128,
    ).copy()
    tkey = str(plan.get("theme", "paper"))
    th = themes[tkey]
    d = ImageDraw.Draw(im)
    teaser = str((plan.get("social_metadata") or {}).get("story_teaser") or "NEW DOSSIER JUST DROPPED ↑")[:40].upper()
    f_pill = get_font("mono", 22)
    pw = int(tracked_length(teaser, f_pill, 1.4)) + 68
    px0 = (W - pw) // 2
    py0 = 1580
    draw_soft_shadow(im, (px0, py0, px0 + pw, py0 + 66), radius=33, blur=16, opacity=42, offset=(0, 10))
    d.rounded_rectangle([px0, py0, px0 + pw, py0 + 66], radius=33, fill=th["accent"])
    draw_tracked_text(d, (px0 + 34, py0 + 21), teaser, font=f_pill, fill=th["accent_fg"], tracking=1.4)
    im.save(out_path)
    return out_path

