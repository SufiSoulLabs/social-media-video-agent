#!/usr/bin/env python3
"""The Gauntlet Independent Critic Harness (Builder != Judge) for Exhibit B Apex Studio v11.0.

Assembles a clean, builder-rationale-free critic evidence bundle (qa_sheet.png,
transition_sheet.png, champion_parity.png, cover_4x5.png, story_card.png,
carousel/slide_01.png, energy_profile.json, qa_report.json), runs automated
objective pixel/audio pre-checks, logs round-by-round progress into
gauntlet_ledger.md, and emits the exact fresh-critic evaluation packet.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw


def _extract_video_frame(video_p: Path, t_sec: float, dst_p: Path) -> bool:
    """Extract a single PNG frame from video_p at timestamp t_sec using ffmpeg."""
    if not video_p.exists() or not shutil.which("ffmpeg"):
        return False
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
             "-ss", f"{max(0.0, t_sec):.3f}", "-i", str(video_p),
             "-frames:v", "1", str(dst_p)],
            check=True, capture_output=True,
        )
        return dst_p.exists() and dst_p.stat().st_size > 100
    except Exception:
        return False


def build_champion_parity_sheet(out_dir: Path, qa: dict) -> Path | None:
    """Build 2x2 champion_parity.png comparing ep002 Champion frames beside this episode's Frame 0 & Noir Twist."""
    video_p = out_dir / "final_video.mp4"
    champ_dir = Path(__file__).resolve().parent.parent / "references" / "champion_ep002"
    ref_opener = champ_dir / "01_opener_tape_reel.png"
    ref_noir = champ_dir / "03_noir_brain_xray.png"
    if not video_p.exists() or not ref_opener.exists() or not ref_noir.exists():
        return None

    timings = qa.get("scene_timings") or []
    dur_total = float((qa.get("metrics") or {}).get("duration_s") or 6.0)
    # Locate noir/twist scene midpoint if episode_plan.json is present, else ~60% scene midpoint
    noir_t = max(0.2, dur_total * 0.60)
    plan_p = out_dir / "episode_plan.json"
    if plan_p.exists() and timings:
        try:
            plan_obj = json.loads(plan_p.read_text(encoding="utf-8"))
            scenes = plan_obj.get("scenes") or []
            for idx_s, sc in enumerate(scenes):
                if (sc.get("twist") or str(sc.get("theme", "")).lower() == "noir") and idx_s < len(timings):
                    st_m = timings[idx_s]
                    noir_t = float(st_m["start"]) + float(st_m["dur"]) * 0.55
                    break
        except Exception:
            pass
    elif len(timings) >= 2:
        cand = timings[min(len(timings) - 1, max(1, int(len(timings) * 0.6)))]
        noir_t = float(cand["start"]) + float(cand["dur"]) * 0.55

    with tempfile.TemporaryDirectory() as td:
        f0_p = Path(td) / "ep_f0.png"
        fn_p = Path(td) / "ep_noir.png"
        ok0 = _extract_video_frame(video_p, 0.05, f0_p)
        okn = _extract_video_frame(video_p, min(max(0.1, noir_t), max(0.1, dur_total - 0.15)), fn_p)
        if not ok0 or not okn:
            return None

        tw, th = 360, 640
        pad = 20
        header_h = 34
        grid_w = 2 * tw + 3 * pad
        grid_h = 2 * (th + header_h) + 3 * pad
        canvas = Image.new("RGB", (grid_w, grid_h), (15, 17, 23))
        draw = ImageDraw.Draw(canvas)

        cells = [
            (0, 0, ref_opener, "CHAMPION ep002 - OPENER (BENCHMARK)", (194, 152, 74)),
            (0, 1, f0_p, "THIS EPISODE - FRAME 0 (t=0.05s)", (56, 189, 248)),
            (1, 0, ref_noir, "CHAMPION ep002 - NOIR TWIST (BENCHMARK)", (194, 152, 74)),
            (1, 1, fn_p, f"THIS EPISODE - TWIST / CLIMAX (t={noir_t:.2f}s)", (56, 189, 248)),
        ]
        for r, c, img_p, label, accent in cells:
            x = pad + c * (tw + pad)
            y = pad + r * (th + header_h + pad)
            draw.rectangle([x, y, x + tw, y + header_h], fill=(24, 28, 38))
            draw.rectangle([x, y, x + 5, y + header_h], fill=accent)
            draw.text((x + 14, y + 10), label, fill=(242, 245, 250))
            im = Image.open(img_p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
            canvas.paste(im, (x, y + header_h))
            draw.rectangle([x, y, x + tw, y + header_h + th], outline=(48, 54, 68), width=1)

        out_p = out_dir / "champion_parity.png"
        canvas.save(out_p)
        return out_p


def build_critic_packet(out_dir: Path) -> dict:
    """Inspect rendered artifacts objectively (zero builder rationale) and emit Gauntlet Critic packet."""
    out_dir = out_dir.resolve()
    qa_p = out_dir / "qa_report.json"
    en_p = out_dir / "energy_profile.json"
    if not qa_p.exists():
        raise FileNotFoundError(f"Missing {qa_p}. Render the episode first.")
    qa = json.loads(qa_p.read_text(encoding="utf-8"))
    energy = json.loads(en_p.read_text(encoding="utf-8")) if en_p.exists() else {}

    champ_p = build_champion_parity_sheet(out_dir, qa)
    car_slides = sorted((out_dir / "carousel").glob("slide_*.png")) if (out_dir / "carousel").exists() else []
    artifacts = {
        "video": str(out_dir / "final_video.mp4") if (out_dir / "final_video.mp4").exists() else None,
        "qa_sheet": str(out_dir / "qa_sheet.png") if (out_dir / "qa_sheet.png").exists() else None,
        "transition_sheet": str(out_dir / "transition_sheet.png") if (out_dir / "transition_sheet.png").exists() else None,
        "champion_parity": str(champ_p) if champ_p and champ_p.exists() else None,
        "cover_4x5": str(out_dir / "cover_4x5.png") if (out_dir / "cover_4x5.png").exists() else None,
        "story_card": str(out_dir / "story_card.png") if (out_dir / "story_card.png").exists() else None,
        "carousel_slide_01": str(car_slides[0]) if car_slides else None,
        "carousel_slide_02_resurface": str(car_slides[1]) if len(car_slides) >= 3 else None,
        "carousel_closer": str(car_slides[-1]) if len(car_slides) >= 2 else None,
    }
    missing = [k for k, v in artifacts.items() if v is None and k not in ("carousel_slide_01", "carousel_slide_02_resurface", "carousel_closer", "champion_parity")]

    assets_dir = Path(__file__).resolve().parent.parent / "assets"
    req_fonts = (
        "InstrumentSerif-Regular.ttf", "InstrumentSerif-Italic.ttf", "IBMPlexMono-Bold.ttf",
        "Inter-Variable.ttf", "Newsreader-Variable.ttf", "Newsreader-Italic-Variable.ttf",
    )
    missing_fonts = [fn for fn in req_fonts if not (assets_dir / fn).exists()]

    m = qa.get("metrics", {})
    findings: list[dict] = []
    if not qa.get("passed"):
        findings.append({"severity": "BLOCKER", "area": "gates", "issue": f"Failed hard QA gates: {qa.get('errors')}"})
    if missing:
        findings.append({"severity": "BLOCKER", "area": "artifacts", "issue": f"Missing required deliverables: {missing}"})
    if missing_fonts:
        findings.append({"severity": "MAJOR", "area": "typography", "issue": f"Missing bundled font files in assets/: {missing_fonts}"})
    if float(energy.get("max_frozen_hold_s", 0.0)) > 1.8:
        findings.append({"severity": "MAJOR", "area": "motion_energy", "issue": f"Frozen visual hold {energy.get('max_frozen_hold_s')}s exceeds 1.8s bar (feels like static slide)."})
    if float(energy.get("still_pct", 0.0)) > 55.0:
        findings.append({"severity": "MAJOR", "area": "motion_energy", "issue": f"Still frames {energy.get('still_pct')}% > 55% (increase living motion/parallax)."})
    if int(m.get("max_text_collisions", 0)) > 0:
        findings.append({"severity": "BLOCKER", "area": "layout", "issue": f"Detected {m.get('max_text_collisions')} DOM text-over-text collisions."})
    if int(m.get("missing_beat_stamps", 0)) > 0:
        findings.append({"severity": "BLOCKER", "area": "beats", "issue": f"Detected {m.get('missing_beat_stamps')} missing stamp/beat-stamp DOM nodes."})
    if int(m.get("max_stage_overflow_px", 0)) > 0 or int(m.get("max_hud_spill_px", 0)) > 0:
        findings.append({"severity": "BLOCKER", "area": "safe_zone", "issue": f"Overflow/spill detected: hud={m.get('max_hud_spill_px')}px, stage={m.get('max_stage_overflow_px')}px."})
    if float(m.get("frame0_contrast_ratio", 10.0)) < 4.5:
        findings.append({"severity": "MAJOR", "area": "contrast", "issue": f"Frame-0 WCAG contrast {m.get('frame0_contrast_ratio')}:1 < 4.5:1."})
    if float(m.get("min_scene_contrast_ratio", 10.0)) < 4.5:
        findings.append({"severity": "MAJOR", "area": "contrast", "issue": f"Minimum scene WCAG contrast {m.get('min_scene_contrast_ratio')}:1 < 4.5:1."})
    if qa.get("viral_score", 0) < 90:
        findings.append({"severity": "MAJOR", "area": "script_viral", "issue": f"Viral readiness {qa.get('viral_score')}/100 < 90: {(qa.get('warnings') or [])[:3]}"})
    if m.get("asr_wer") is not None and float(m["asr_wer"]) > 0.08:
        findings.append({"severity": "MINOR", "area": "audio_wer", "issue": f"ASR WER {m['asr_wer']:.1%} > 8% (suspect: {m.get('suspect_pronounce')})."})

    blockers = [f for f in findings if f["severity"] == "BLOCKER"]
    majors = [f for f in findings if f["severity"] == "MAJOR"]
    pre_verdict = "REVISE" if (blockers or majors) else "READY_FOR_VISUAL_CRITIC"

    return {
        "episode_dir": str(out_dir),
        "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "pre_verdict": pre_verdict,
        "studio_score": qa.get("studio_score"),
        "viral_score": qa.get("viral_score"),
        "gates_passed": sum(1 for v in (qa.get("gates") or {}).values() if v),
        "gates_total": len(qa.get("gates") or {}),
        "metrics_summary": {
            "duration_s": m.get("duration_s"),
            "lufs": m.get("lufs"),
            "true_peak_dbtp": m.get("true_peak_dbtp"),
            "social_3mbps_ssim": m.get("social_3mbps_ssim"),
            "max_frozen_hold_s": energy.get("max_frozen_hold_s"),
            "still_pct": energy.get("still_pct"),
            "median_diff": energy.get("median_diff"),
            "hard_cuts": energy.get("hard_cuts"),
            "safe_zone": m.get("safe_zone", "ig"),
            "max_hud_spill_px": m.get("max_hud_spill_px"),
            "tiktok_rail_spill_px": m.get("tiktok_rail_spill_px", 0),
            "max_stage_overflow_px": m.get("max_stage_overflow_px"),
            "max_text_collisions": m.get("max_text_collisions"),
            "missing_beat_stamps": m.get("missing_beat_stamps", 0),
            "beat_interval_stdev_s": m.get("beat_interval_stdev_s"),
            "frame0_contrast_ratio": m.get("frame0_contrast_ratio"),
            "min_scene_contrast_ratio": m.get("min_scene_contrast_ratio"),
            "min_stage_fill_ratio": m.get("min_stage_fill_ratio"),
            "min_hero_height_px": m.get("min_hero_height_px"),
        },
        "artifacts": artifacts,
        "automated_findings": findings,
    }


def append_ledger(out_dir: Path, round_num: int, verdict: str, summary: str, packet: dict) -> Path:
    ledger = out_dir / "gauntlet_ledger.md"
    if not ledger.exists():
        ledger.write_text(
            "# The Gauntlet Critic Ledger (Builder != Judge)\n\n"
            "| Round | Date | Verdict | Gates | Studio | Viral | Max Freeze | Top Findings / Notes |\n"
            "|---|---|---|---|---|---|---|---|\n",
            encoding="utf-8",
        )
    ms = packet["metrics_summary"]
    row = (
        f"| R{round_num} | {dt.date.today().isoformat()} | **{verdict}** | "
        f"`{packet['gates_passed']}/{packet['gates_total']}` | `{packet['studio_score']}/100` | "
        f"`{packet['viral_score']}/100` | `{ms.get('max_frozen_hold_s', '-') }s` | {summary} |\n"
    )
    with ledger.open("a", encoding="utf-8") as fh:
        fh.write(row)
    return ledger


def main() -> int:
    ap = argparse.ArgumentParser(description="The Gauntlet Independent Critic harness (v12.0).")
    ap.add_argument("out_dir", type=Path, help="Rendered episode directory containing qa_report.json")
    ap.add_argument("--log-round", type=int, default=None, help="Optionally append round to gauntlet_ledger.md")
    ap.add_argument("--verdict", default="SHIP", choices=["SHIP", "REVISE"])
    ap.add_argument("--notes", default="Automated + visual critic verified.")
    args = ap.parse_args()
    pkt = build_critic_packet(args.out_dir)
    if args.log_round is not None:
        append_ledger(args.out_dir, args.log_round, args.verdict, args.notes, pkt)
    print(json.dumps(pkt, indent=2))
    return 0 if pkt["pre_verdict"] != "REVISE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
