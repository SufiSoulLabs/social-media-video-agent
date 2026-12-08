# Motion Craft Bible — Exhibit B Apex Cinema v15.0

> Distilled broadcast motion-design constitution synthesizing **`ep002` Champion** (*New Yorker × Monocle* monumental masthead + living physical storytelling), **analytical motion physics (`web_stage/motion.js`)**, **Vox × Johnny Harris × ARTE After Effects craft** (exact `15fps` "Animating on Twos" + living SVG `#inkBoil`, genuine **Natural Earth 110m** 3D tilted cartography with `{lat, lon}` projection, 30° graticule, gliding Bezier transit markers & photo-pinned city Polaroids, thermal receipts with tear-off snap & beat-targeted magnifying loupes), **Cinema Focus Optics** (8 camera moves + 3-plane shallow DOF + cut-clamped linear-light optical shutter blur), **Scoped Spatial Transitions** (`object_carry`, `tear_away`, `whip_pan`, 3D spine-shaded `page_flip`), **Studio 3-Bus Audio** (fractional-delay Karplus-Strong waveguide, 2-band vocal-pocket multiband ducking, `-52 dBFS` room tone, spatial `pen_underline` + living-prop Foley), and **Fail-Closed 2026 QA** (`p10` energy arc, `±6f` cut-straddle, dual visual+verbal Trial Reel originality audit, unified `780px` TikTok right-rail guard).

---

## 1. Visual Hierarchy, Negative Space & 3 Curated Aesthetic Worlds (`ep002` Champion)

- **45–55% Quiet Breathing Space:** Never fill every pixel with rounded SaaS cards. Let one large, grounded native-alpha matte gouache object or living 15fps animated SVG prop (`animated_prop: "pocket_watch"|"tape_reel"|"compass"|"hourglass"|"metronome"`) dominate the frame on multi-scale cotton-rag archival paper (`#F7F3EA`, `512×512` cotton-rag mottle + 240 linen fibers `#printTooth` with `-256px` bleed) or luminous Prussian-Slate Noir (`#141F33`, `#D6E0F0` AAA subtext).
- **3 Curated Aesthetic Worlds (`preset`):**
  - `exhibit_b` *(default)*: Archival Cotton Paper `#F7F3EA` + Prussian-Slate Noir `#141F33`, Crimson `#B8292F` / Gold `#F2C56B`.
  - `cartography`: Warm Atlas Cream `#F4EEDC` + Deep Maritime Indigo `#0E1A2B`, Terracotta `#B84A27` / Ochre `#E3B65B`.
  - `terminal_noir`: Warm Blueprint Paper `#F0F2F4` + Broadcast Carbon `#101724`, Editorial Coral `#C7382D` / Brass `#E8BE67`.
- **`ep002` Monumental Masthead Opener (`layout: "masthead"`):** Centered `86–104px` `Instrument Serif` masthead + solid crimson thesis `ribbon` + swinging stitched `hanging_tag` + tabletop-grounded hero prop resting on the horizon (`y=1136`).
- **Hero-Scale Presence (`min_hero_height_px >= 140px` — Fail-Closed QA Gate):** Every scene must maintain an unmistakable focal hero (`>= 140px` tall in rendered DOM telemetry) and pass the `90×160` mobile-thumb squint test (`squint_contrast_spread >= 45.0`) so no frame looks flat or empty on mobile feeds.
- **Swiss Architectural Geometry & Smart Typography:** Sharp `2px–3px` chamfered corners (`--card-radius`), `1px` crisp hairlines, `3px–5px` accent top/left bars, automatic curly smart quotes & em-dashes (`smartTypo()`), `font-optical-sizing: auto`, canvas-measured balanced headline wraps, and exact scene-locked Monocle folio rail (`sc.act` or twist-snapped `FOLIO 01 / 04`).
- **80/20 Polarity Rule & LUT-Matched Print Pipeline:** Spend ~80% of runtime in Sunlit Paper (`paper`) so the single ~20% Noir (`noir`, `twist: true`) drop hits like a documentary revelation. Video frames pipe through pre-clip highlight-shouldered `33³` film-print LUTs (`lut_gen.py`, `v15` content-hashed cache), and covers/story cards/carousels receive the exact same LUT (`apply_lut_pil`) for 100% visual cohesion.

## 2. Analytical Motion Physics & Choreography Grammar (`web_stage/motion.js`)

1. **Analytical Spring & Disney-12 Primitives (`motion.js`):**
   - **Damped Harmonic Springs (`springValue`)**: Exact closed-form underdamped/critically damped solver (`editorial`, `crisp`, `heavy`, `gentle` presets) — zero linear stiffness or overshoot jitter.
   - **Asymmetric Exit (`exitOut`) & Never `scale(0)` (`minScale`):** Elements exit faster than they enter (`exitOp` wired across all 18 archetypes) and never pop out of a `0×0` singularity (`scale >= 0.86`).
   - **Squash/Stretch (`squashStretch`), Anticipation (`anticipationLift`), Parabolic Arcs (`arcOffset`) & Seeded Jitter (`staggerJitter`):** Tactile props settle onto the tabletop with subtle volume-conserving weight and micro-organic stagger.
   - **Exact `15fps` On-Twos (`step15`) & Multi-Octave Handheld (`handheldOffset`):** Tactile foreground props, living SVG props, rubber stamps, swinging `hanging_tag`, `#inkBoil` turbulence, and thermal receipt feeds step cleanly on exact 30fps÷2 = `15fps` twos while 8 cinema camera moves, parallax, and continuous cross-cut captions glide at silky `30fps`. Set `"motion_cadence": "smooth"` to opt out.
2. **8 Cinema Camera Moves + 3-Plane Shallow DOF + Optical Shutter Blur:** Set `camera` per scene to `"auto"`, `"push_in"`, `"pull_back"`, `"snap_zoom"`, `"dolly_zoom"`, `"rack_focus"`, `"handheld_doc"`, or `"orbit_tilt"`, plus word-synced `beats[].action = "camera_focus"`. Never repeat the same camera or archetype 3× in a row. Zooming past `1.04×` or using `rack_focus` engages `#focusVignette` + real shallow-DOF blur on `.depth-back`, `#bgGrid`, and `#bgFloor`. Rapid pans/whips blend cut-clamped linear-light shutter samples (`shutter_angle`).
3. **Frame 0 Must Never Fade From Blank:** Across ALL 18 canonical archetypes, Scene 0 renders 100% settled at `t = 0.00s` (`e1 = e2 = e3 = 1`) and must pass the Frame-0 edge-density gate (`0.008..0.35`).
4. **Scoped Spatial Transitions (`#stageViewport.theme-*`):**
   - `object_carry`: Fades outgoing card cleanly in `0..0.14` (zero prop-over-text overlap) and spatially morphs the shared gouache cutout between outgoing and incoming anchors across a Paper↔Noir sweep while hiding source/destination duplicates.
   - `tear_away`: Deckle-edge polygonal paper sheet physically tears top-to-bottom off-screen with lift shadow.
   - `whip_pan`: Fast directional swipe driven by SVG horizontal velocity motion-blur (`#velBlurNode`).
   - `page_flip`: 3D perspective page turn with dynamic paper-spine shading.
5. **Signature v15.0 Broadcast Archetypes:**
   - **`map_3d` / `atlas_orbit`:** CSS-3D perspective-tilted **Natural Earth 110m** vector cartography (`web_stage/map_geo.js`, 52 landmasses + 30° graticule + bathymetry halo + `{lat, lon}` projection via `latLonToMapXY`), gliding Bezier directional transit marker, optional Johnny Harris photo-pinned city Polaroids (`stops[].image`), and 3D surface-locked inverse-billboarded pins.
   - **`spatial_board` / `canvas_tour`:** Continuous `1680×980` drafting-table world with `pathLength="100"` progressive causal strings, TikTok-safe viewport scaling, and shallow DOF blur on inactive nodes.
   - **`receipt_tear` / `thermal_print`:** Brushed-slate thermal printer slot extruding a serrated cream receipt slip line-by-line on `15fps` twos with a crisp final tear-off micro-snap.
   - **`xray_reveal` / `anatomy_split`:** Brushed-brass circular magnifying loupe gliding across a matte gouache cutout (alpha-masked Sobel Gold Blueprint X-Ray) OR a living `animated_prop` SVG targeting exact spoken `beats[]` `(x, y)` coordinates.
   - **Native `art_video` Web Playback (`vid_fps`) + 20 Multi-Tone Offline Gouache Props (`editorial_art_synth.py`):** Real motion clips play natively inside Chromium Web Stage with accurate frame indexing and post-rescale alpha decontamination.
6. **Rapid Iteration & Inspection (`--stills`, `--only-audio`, `--platform-pack`, `preview.html`):**
   - Run `--stills` (~4–9s) after `--lint-only` to verify `qa_sheet.png`, `cover_4x5.png` & DOM telemetry before encoding.
   - Use `--only-audio` (<5s, duration-drift & AAC loudness gated, QA recomputed) to tune narration/music without re-rendering frames.
   - Use `--platform-pack` to export both `final_video.mp4` (IG/YT) and `final_video_tiktok.mp4` (`safe_zone="universal"`).

## 3. Broadcast Audio Craft (`audio_engine.py`)

- **Bus 1 (Voice):** Built-in documentary/finance `DEFAULT_PRONOUNCE` dictionary + currency/number/year normalization + token-span `map_whisper_to_script()` alignment, optional offline **`kokoro-onnx`** TTS & **`faster-whisper`** alignment/WER, word-proportional + RMS silence-valley `--voice-wav` splitter, formant-gentle FFmpeg micro-pitch gravitas (`_micro_pitch_filter`) for `MultilingualNeural` twist/closer lines, 2× `edge-tts` retry, and mid-episode voice-consistency lock.
- **Bus 2 (Music):** Fractional-delay Karplus-Strong waveguide (`<0.5¢` tuning) + warm detuned Rhodes/string pads + human micro-timing + non-looping post-twist tonic resolution (or tempo-locked `V7` seamless-loop coda), 48kHz dark-studio convolution IR, `-52 dBFS` band-limited organic room tone, asymmetric 45ms/160ms `-6.5 dB` number-read dip, 2-band `acrossover` vocal-pocket multiband ducking, 1.2s pre-twist `40→300 Hz` HPF sweep + 4-band riser into `260ms` `-120 dBFS` hard silence drop (zero double-fade on custom `--music-wav`).
- **Bus 3 (Foley):** 16 CC0 tabletop WAVs (incl. spatial `pen_underline.wav`, `pencil_notch.wav`, and living `animated_prop` + `hanging_tag` cues) balanced by Adaptive In-Band Foley Gain Solver with `tanh` soft-clipping and 2-pass EBU R128 `-14.0 LUFS` / `-1.0 dBTP` mastering verified directly on the encoded AAC `final_video.mp4`.

## 4. 3-Platform Distribution & Unified Safe-Zone Discipline (2026)

| Platform | Safe Zone Flag | Primary Algorithmic Lever | Companion Multiplier |
|---|---|---|---|
| **Instagram Reels** | `--safe-zone ig` (`x ∈ [64, 888]`) | **3s Hold % × Sends/Reach %** + Google Search SEO + *"Your Algorithm"* topic clarity | Trial Reels A/B (`--hook-variants` + `log-ab`) at T+0h → **Slide-2 Resurface 4:5 Carousel** at T+24h |
| **YouTube Shorts** | `--safe-zone yt` (or `ig`) | **Viewed vs Swiped % × >100% Avg Watch** | **`<= 40-char` mobile-safe title** (linted!) + pinned binge/part-2 comment |
| **TikTok** | `--safe-zone universal` or `tiktok` (`x ∈ [64, 780]`, unified `0px` rail guard) | **Completion Rate × Search Query Match × Debate Comments** | `--platform-pack` TikTok MP4 + Photo Mode Carousel at T+24h + debate comment trigger |
