# Motion Craft Bible — Exhibit B Apex Studio v12.0

> Distilled broadcast motion-design constitution synthesizing **`ep002` Champion** (*New Yorker × Monocle* physical storytelling), **Vox × Johnny Harris After Effects craft** (selective 12fps "Animating on Twos", 3D tilted cartography, thermal receipts & magnifying loupes), **anything2explainer** (hero-scale telemetry & camera-focus lighting vignette), **HyperFrames** (orchestrated entrances/exits & spatial canvas camera), **Motion Video Kit** (adaptive in-band Foley & back-timed audio), and **2026 Algorithm Benchmarks** (Slide-2 Carousel Resurface & `<40-char` mobile YT Shorts titles).

---

## 1. Visual Hierarchy & Negative Space (`ep002` Champion North Star)

- **45–55% Quiet Breathing Space:** Never fill every pixel with rounded SaaS cards. Let one large, grounded physical gouache object or crisp architectural table dominate the frame on sunlit cotton paper (`#F7F3EA`) or luminous Prussian-Slate Noir (`#141F33`).
- **Hero-Scale Presence (`min_hero_height_px >= 140px`):** Every scene must maintain an unmistakable focal hero (`>= 140px` tall in rendered DOM telemetry) so no frame looks empty or tiny on mobile feeds.
- **Swiss Architectural Geometry:** Sharp `2px–3px` chamfered corners (`--card-radius`), `1px` crisp hairlines, `3px–5px` accent top/left bars, and zero bubbly `16px+` pill clutter.
- **80/20 Polarity Rule:** Spend ~80% of runtime in Sunlit Archival Paper (`paper`) so the single ~20% Prussian-Slate Noir (`noir`, `twist: true`) drop hits like a documentary revelation.
- **Zero Duplicate Labels:** Never repeat `series_tag` inside `cover_kicker`, and never repeat a `split_evidence` hero metric in `items[0].value`.

## 2. Motion Choreography Grammar (34 Broadcast Archetypes)

1. **Dual-Cadence `12fps` "Animating on Twos" (`"motion_cadence": "editorial_twos"` default):** Tactile foreground props (gouache cutouts, rubber stamps, swinging `hanging_tag`, rough-ink highlighters, thermal receipt paper feeds) step on crisp `12fps` twos (`step12(t)`) for authentic handmade Vox / Johnny Harris tactility, while camera pan/zoom, parallax, and captions glide at silky `30fps`. Set `"motion_cadence": "smooth"` to opt out.
2. **Cinema Focus Optics & `vo_env` Reactivity:** When a `camera_focus` beat zooms past `1.04×`, `#focusVignette` smoothly darkens the peripheral edges while `.depth-back` blurs subtly (`<= 1.8px`) for realistic shallow depth-of-field. Noir brass motes and editorial accent rules pulse subtly to the 30fps normalized `vo_env[]` voice envelope.
3. **Frame 0 Must Never Fade From Blank:** Scene 0 enters at 100% crispness on `t = 0.00s` (`instant: idx === 0`) so muted-scroll viewers see the hook headline + physical object immediately.
4. **Track-Matte Line Reveals & Micro-Settled Exits:** Headline lines rise cleanly out of `overflow: hidden` baseline masks staggered by `3 frames (100ms)` with smooth `4–6f` pre-cut exits (`sceneExitFactor`).
5. **Shared-Object Polarity Morph (`transition: "object_carry"`):** Pins the shared gouache cutout in `#bridgePropLayer` across the `0.26s` Paper↔Noir sweep while the background flips cleanly underneath.
6. **Signature v12.0 Broadcast Archetypes:**
   - **#31 `spatial_board` / `canvas_tour`:** Continuous `1680×980` drafting-table world with clamped pan bounds (`396px` nodes, zero edge clipping) gliding `Node 0 → Node 1 → Node 2 → Overview`.
   - **#32 `map_3d` / `atlas_orbit`:** CSS-3D perspective-tilted drafting atlas (`rotateX(28→22.5deg)`) with animated curved vector supply-chain arc, pulsing brass rings, and altitude-lifted pin flags.
   - **#33 `receipt_tear` / `thermal_print`:** Physical brushed-slate thermal printer slot extruding a serrated cream receipt slip line-by-line on `12fps` twos with a crimson hidden-surcharge highlight and bold total.
   - **#34 `xray_reveal` / `anatomy_split`:** A brushed-brass circular magnifying loupe glides smoothly across a matte gouache cutout, revealing the Sobel Gold Blueprint X-Ray *strictly inside* the moving circular aperture (`clip-path: circle(...)`).
   - **Upgraded `stat`:** Crisp `0.65s` count-up settle + horizontal Swiss proportional bar (`.stat-prop-wrap`) rendered automatically whenever `breakdown[]` contains numeric `%` values.
7. **Rapid Iteration Discipline (`--stills` & `--only-audio`):**
   - Run `--stills` (~3–5s) right after `--lint-only` to inspect `qa_sheet.png` + `cover_4x5.png` + DOM telemetry before full MP4 encoding.
   - Use `--only-audio` (<5s) when tuning narration speed, music bed, or `--backtime` without re-rendering video frames.

## 3. Broadcast Audio Craft (`audio_engine.py`)

- **Adaptive In-Band Foley Gain Solver:** Micro-Foley (`paper_tick`, `detent_click`, `cardboard_tap`, `paper_flip_*`, `receipt_feed_zip`) automatically scales against local `150ms` music RMS (floor `-38 dBFS`) with `5ms` anti-click cosine fades, while hero impacts (`heavy_ink_stamp`, `sub_boom`, `box_thud`, `whip_whoosh`) retain `+6–8 dB` headroom.
- **Pre-Twist Tension High-Pass Sweep:** Over the `1.2s` leading into a `twist: true` cut, the music bed sweeps through a `40 → 300 Hz` 1st-order HPF + `-2.0 dB` taper right into the `260ms` `-120 dBFS` hard silence vacuum before the Noir sub-boom drops.
- **Back-Timed Custom Music (`--backtime`):** Auto-detects the track's natural button/peak ending and aligns it frame-accurately to the final frame without mid-song loops.
- **Guaranteed Loop Seam:** `loop: true` applies a smooth `65ms` quarter-sine master tail fade so `loop_edge_max_dbfs <= -36 dB`.

## 4. 3-Platform Distribution, Slide-2 Resurface & Safe-Zone Discipline (2026)

| Platform | Safe Zone Flag | Primary Algorithmic Lever | Companion Multiplier |
|---|---|---|---|
| **Instagram Reels** | `--safe-zone ig` (default, `x ∈ [64, 888]`) | **3s Hold % × Sends/Reach %** + Google Search SEO | Trial Reels A/B (`--hook-variants`) at T+0h → **Slide-2 Resurface 4:5 Carousel** at T+24h (`2.2×` views, `9×` saves) + **Comment-to-DM** (`dm_keyword`) |
| **YouTube Shorts** | `--safe-zone yt` (or `ig`) | **Viewed vs Swiped % × >100% Avg Watch** | **`<= 40-char` mobile-safe title** + pinned binge/part-2 comment |
| **TikTok** | `--safe-zone universal` or `tiktok` (`x ∈ [64, 780]`) | **Completion Rate × Search Query Match × Debate Comments** | Photo Mode Carousel at T+24h + debate comment trigger |

> Tip: Always keep offline fallback art ready via `python3 scripts/editorial_art_synth.py <prop> <out.png>` when external image generators hit capacity limits.
