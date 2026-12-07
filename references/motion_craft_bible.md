# Motion Craft Bible — Exhibit B Apex Studio v11.0

> Distilled broadcast motion-design constitution synthesizing **`ep002` Champion** (*New Yorker × Monocle* physical storytelling), **HeyGen HyperFrames** (orchestrated entrances/exits & spatial canvas camera), **Motion Video Kit** (adaptive in-band Foley & back-timed audio), **Liamrjohnston** (track-matte line reveals & rough-ink physical markers), and **haidrrrry** (non-uniform beat cadence).

---

## 1. Visual Hierarchy & Negative Space (`ep002` Champion North Star)

- **45–55% Quiet Breathing Space:** Never fill every pixel with rounded SaaS cards. Let one large, grounded physical gouache object or crisp architectural table dominate the frame on sunlit cotton paper (`#F7F3EA`) or luminous Prussian-Slate Noir (`#141F33`).
- **Swiss Architectural Geometry:** Sharp `2px–3px` chamfered corners (`--card-radius`), `1px` crisp hairlines, `3px–5px` accent top/left bars, and zero bubbly `16px+` pill clutter.
- **80/20 Polarity Rule:** Spend ~80% of runtime in Sunlit Archival Paper (`paper`) so the single ~20% Prussian-Slate Noir (`noir`, `twist: true`) drop hits like a documentary revelation.
- **Zero Duplicate Labels:** Never repeat `series_tag` inside `cover_kicker`, and never repeat a `split_evidence` hero metric in `items[0].value`.

## 2. Motion Choreography Grammar

1. **Frame 0 Must Never Fade From Blank:** Scene 0 enters at 100% crispness on `t = 0.00s` (`instant: idx === 0`) so muted-scroll viewers see the hook headline + physical object immediately.
2. **Track-Matte Line Reveals (Scenes 1+):** Headline lines rise cleanly out of `overflow: hidden` baseline masks staggered by `3 frames (100ms)` with crisp deceleration — never amateur opacity cross-fades.
3. **Micro-Settled Exits:** Outgoing text/plates begin a subtle `4–6 frame` (`130–200ms`) lift-and-fade (`sceneExitFactor`) right before a cut so transitions feel choreographed rather than abruptly chopped.
4. **Shared-Object Polarity Morph (`transition: "object_carry"`):** When cutting from a Daylight Paper object into a Prussian-Slate Noir twist (or vice versa), set `"transition": "object_carry"` on the incoming scene. The shared gouache object remains visually pinned in `#bridgePropLayer` across the `0.26s` polarity sweep while the background flips beneath it.
5. **Continuous Drafting-Table Camera (`type: "spatial_board"` / `"canvas_tour"`):** Instead of 3 disconnected slides, pin 3–4 evidence nodes onto a single `1680×980` world connected by animated dashed SVG strings. The camera glides smoothly `Node 0 → Node 1 → Node 2 → Wide Overview Pull-Back` with tactile pin-detent Foley.
6. **Physical Evidence Modifiers:**
   - `"hanging_tag": "EP. 02"` (or `{"label": "EXHIBIT A", "sub": "FILED 2026"}`) suspends a dark-slate stitched tabletop tag on a damped pendulum string at the top-right safe edge.
   - `document_zoom` automatically opens with a brief `6f` optical focus-pull (`blur(4px) → 0px`) and sweeps a hand-drawn rough-ink SVG highlighter behind the highlighted clause.
7. **Non-Uniform Beat Cadence:** Vary scene durations (`CV >= 0.20`) and inject mid-scene word-synced `beats[]` (`camera_focus`, `stamp`, `xray`, `circle`, `underline`, `callout`) whenever a scene exceeds `3.8s`.

## 3. Broadcast Audio Craft (`audio_engine.py`)

- **Adaptive In-Band Foley Gain Solver:** Micro-Foley (`paper_tick`, `detent_click`, `cardboard_tap`, `paper_flip_*`) automatically scales against the local `150ms` music RMS (floor `-38 dBFS`) with `5ms` anti-click cosine fades, while hero impacts (`heavy_ink_stamp`, `sub_boom`, `box_thud`, `whip_whoosh`) retain `+6–8 dB` headroom.
- **Pre-Twist Tension High-Pass Sweep:** Over the `1.2s` leading into a `twist: true` cut, the music bed sweeps through a `40 → 300 Hz` 1st-order HPF + `-2.0 dB` taper right into the `260ms` `-120 dBFS` hard silence vacuum before the Noir sub-boom drops.
- **Back-Timed Custom Music (`--backtime`):** When supplying `--music-wav`, pass `--backtime` to automatically detect the track's natural button/peak ending and align it frame-accurately to the final frame without mid-song loops.
- **Guaranteed Loop Seam:** `loop: true` applies a smooth `65ms` quarter-sine master tail fade so `loop_edge_max_dbfs <= -36 dB` even on tight closing pauses.

## 4. 3-Platform Distribution & Safe-Zone Discipline (2026)

| Platform | Safe Zone Flag | Primary Algorithmic Lever | Companion Multiplier |
|---|---|---|---|
| **Instagram Reels** | `--safe-zone ig` (default, `x ∈ [64, 888]`) | **3s Hold % × Sends/Reach %** + Google Search SEO | Trial Reels A/B (`--hook-variants`) at T+0h → 4:5 Carousel at T+24h (`9×` saves) |
| **YouTube Shorts** | `--safe-zone yt` (or `ig`) | **Viewed vs Swiped % × >100% Avg Watch** | `<55-char` searchable title + pinned binge/part-2 comment |
| **TikTok** | `--safe-zone universal` or `tiktok` (`x ∈ [64, 780]`) | **Completion Rate × Search Query Match × Debate Comments** | Photo Mode Carousel at T+24h + debate comment trigger |

> Tip: In default `--safe-zone ig`, `qa_report.json` still reports non-blocking `tiktok_rail_spill_px` so you know immediately if any element crosses `x = 812px` before posting natively to TikTok.
