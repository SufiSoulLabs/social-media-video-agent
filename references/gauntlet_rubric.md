# The Gauntlet Independent Critic Rubric (`Builder ≠ Judge`, v15.0)

Adapted from top-performing 2026 motion-film QA loops and anchored to our **First-Principles Exhibit B Cinema Standard** (studio-defined top-0.1% visual taste — never tethered to one static past reel) + fail-closed 25 hard broadcast gates.

## First-Principles Champion Standard (What Defines Top 0.1%)
1. **One Unmistakable Physical Subject, Zero Template Feel:** Open on a single large tactile focal object (bespoke matte gouache cutout, living 15fps animated SVG prop, archival document, thermal receipt, or tilted Natural Earth 110m map) grounded on a studio plane with **45–55% quiet breathing space**.
2. **Sunlit Archival Paper ↔ Luminous Prussian-Slate Noir:** 80% warm cotton rag / atlas cream paired with a deliberate 20% luminous dark twist (`#141F33` / `#0E1A2B`, never muddy flat black) hitting on the narrative turn.
3. **Instant Squint-Test Hierarchy (`<= 0.5s` on Mute):** At `90×160` mobile-thumb scale, Frame 0 reads immediately (`squint_contrast_spread >= 45.0`, `<= 7` words, italic accent emphasis, `3px` architectural rules, zero clutter).
4. **Physical Spring Motion & Earned Pacing:** Analytical damped springs (`motion.js`), 15fps tactile twos + subtle `#inkBoil`, crisp spatial transitions (`object_carry`, `tear_away`, `whip_pan`, `page_flip`), and one focal visual turn every `<= 4.5s`.
5. **Museum-Shelf Packaging Cohesion:** LUT-matched 4:5 Profile Cover (`cover_4x5.png`) and independent Slide-2 Resurface Hook (`carousel/slide_02.png`) audited alongside Frame 0 and Twist/Climax in `visual_audit_sheet.png`.

## Golden Laws of The Gauntlet
1. **Builder ≠ Judge:** Never rely solely on the builder agent's own self-approval. For every flagship or Trial-A/B episode, spawn a **fresh read-only critic subagent** (`invoke_subagent(TypeName="research", Role="Gauntlet Visual Critic")`) and hand it **ONLY**:
   - The rendered artifacts (`visual_audit_sheet.png` 4-panel board — **mandatory BLOCKER if missing**, `qa_sheet.png`, `transition_sheet.png`, `cover_4x5.png`, `story_card.png`, `carousel/slide_01.png`, `carousel/slide_02.png`, `carousel/slide_0N.png`)
   - The mechanical measurements (`qa_report.json` fail-closed 25 gates, `energy_profile.json` w/ `p10_floor`/`p95_peak`)
   - The original 1-line topic brief
   - **NEVER** give the critic the builder's excuse, rationale, or "what I tried to fix."
2. **Default Status is `REVISE`:** The render must *earn* `SHIP` by clearing all 10 criteria below on actual pixels and measurements — upholding quiet *New Yorker × Monocle × Vox × Johnny Harris* physical storytelling rather than crowded spreadsheet cards.
3. **Fix the Biggest Gap First:** Never average away a weak Frame 0 with a pretty Scene 5.
4. **Keep a Ledger (`gauntlet_ledger.md`):** Record every round (`python3 scripts/gauntlet_critic.py <out_dir> --log-round N --verdict SHIP|REVISE --notes "..."`).

---

## 10-Point Broadcast Critic Checklist (v15.0)

| # | Criterion | Pass Bar (Top 0.1% — Exhibit B Cinema Standard) | Automatic `REVISE` Trigger |
|---|---|---|---|
| **1** | **Frame-0 Muted Scroll-Stop & Squint Test** | Finished, 100% settled composition at `t=0.00s` with monumental balanced `Instrument Serif` masthead (`layout: "masthead"` or editorial title) + crisp living/gouache prop or thesis ribbon, Frame-0 edge density in `0.008..0.35`, and `90×160` squint-test contrast spread `>= 45.0`. | Half-faded opener, blank band, flat low-contrast thumbnail (`squint_contrast_spread < 45`), weak filler opener (`So/And/But/Well`), or Frame-0 punchline spoiler. |
| **2** | **Hero Scale, Negative Space & Physical Soul** | Physical storytelling metaphors (living 15fps animated SVG props, bespoke matte gouache cutouts, Natural Earth 110m photo-pinned 3D cartography, thermal receipts, real archival proof, X-Ray loupes) with **45–55% quiet breathing negative space** and `min_hero_height_px >= 140px` across one of the 3 curated presets (`exhibit_b`, `cartography`, `terminal_noir`). | Crowding 70%+ of frames with spreadsheet boxes, undersized hero (`< 140px`), broken `<img>` (`max_broken_images > 0`), 3× repeated archetypes/cameras, or flat black backgrounds. |
| **3** | **Transition & Seam Integrity (`transition_sheet.png`)** | Every cut `±6f` straddle (`cuts_straddle_pm6f_verified`) & `[-3f, 0f, +3f]` strip is clean (`object_carry` spatial morph, `tear_away`, `whip_pan`, `page_flip`): zero blank flashes, zero prop-over-text overlap, zero duplicate props, continuous non-blinking captions, scoped `#stageViewport.theme-*` polarity transitions. | Any 1-frame white/black blink, prop-over-text overlap, text-over-text crossfade splice, duplicate cutout during `object_carry`, or global CSS theme flash. |
| **4** | **Motion Energy & Chapter Sync (`energy_profile.json`)** | Foreground stage-cropped `max_frozen_hold_s <= 1.8s`, healthy `p10_floor`/`p95_peak`/`peak_to_floor_ratio` dynamic motion arc (spring-physics settle + breathing rest), no scene `> 8.5s` without mid-scene beat cues, exact scene-locked Monocle folio rail (`01..04`). | Slide-deck feel (`still_pct > 55%`), frozen holds `> 1.8s`, FFmpeg measurement failure (fail-closed!), or lagging folio chapters. |
| **5** | **UI Safe Zones & Unified 780px Right-Rail Guard** | `max_hud_spill_px == 0`, `max_stage_overflow_px == 0`, `max_text_collisions == 0`, `tiktok_rail_spill_px == 0` in `--safe-zone universal|tiktok`, and TikTok right-rail pixel clutter `right_rail_std <= 22.0` (`gauntlet_critic.py`). | Any clipped headline, text/clutter intruding into the `x >= 780` TikTok action rail, or caption colliding with stage card. |
| **6** | **Typography & Accent Discipline** | All 9 bundled subsetted OFL TTFs loaded (`Instrument Serif`, `Newsreader`, 4-weight `IBM Plex Mono`, `Inter`), curly typographic smart quotes & em-dashes, frameless `Newsreader` captions with `3px` solid crimson/brass active-word ink block, true pixel-sampled WCAG contrast `>= 4.5:1`. | System font fallback, straight ASCII quotes in display copy, illegible sub-labels over photos (`< 4.5:1`), or crimson splashed everywhere. |
| **7** | **Cutout, Cartography & Print Materiality** | Native transparent RGBA gouache cutouts (post-rescale alpha-decontaminated) & living SVG props with height-coupled elliptical shadows, genuine Natural Earth 110m landmasses + 30° graticule + 3D-locked pins + gliding transit marker on `map_3d`, `-256px`-bleed `#printTooth` cotton grain, 15fps `#inkBoil`, LUT-matched packaging, `SSIM >= 0.95` at 3.2 Mbps. | White box halos around cutout, drifting 3D map pins, jagged raster artifacts, or gibberish AI text. |
| **8** | **Broadcast Audio & Sync (Encoded AAC)** | Encoded AAC `final_video.mp4` hits `-14.0 ± 1.5 LUFS`, `TP <= -0.3 dBTP`, `260ms` pre-twist silence verified, `consistent_neural_voice == true` (`edge-tts` / clean `--voice-wav`), fractional-delay Karplus-Strong piano, `-52 dBFS` room tone, stereo `pen_underline` + living-prop Foley, `unmatched_cues == []`. | Clipping, muffled voice, mid-episode voice switch, missed `at_word` beat cues, double fade on custom music, or audible static. |
| **9** | **Profile Grid & LUT-Matched Slide-2 Resurface Packaging** | `packaging_qa_ok == true` (fail-closed, `0px` overflow); LUT-matched `cover_4x5.png` museum-shelf legible at tiny `3×3` grid scale; Slide 1 hooks, Slide 2 acts as an independent Resurface hook (not duplicated on Slide 3+), and Final Slide drives Comment-to-DM Save/Follow. | Cropped cover headline, LUT color mismatch vs video, low-contrast closer button, or duplicated Slide-2 content. |
| **10** | **Shareability, Number Grounding, Trial Originality & Loop Payoff** | Exact verified math (`math_errors == []`), expanded default-on number grounding (`ungrounded_numbers == []`), dual visual+verbal `trial_hook_originality_distinct == true` (`frame0_pixel_diff >= 8.0` AND `narration_distinct`), zero AI-slop, `<= 40-char` YT Shorts title, unmistakable `send_persona` DM reflex, crisp loop or tonic-resolved stamp closer. | Hallucinated on-screen numbers, clone Trial Reel hook variants, engagement bait, or dead-air outro. |

---

## Copy-Ready Fresh Critic Prompt
```text
You are an independent, ruthless Broadcast Video Critic (Builder != Judge). Your default verdict is REVISE.
Inspect ONLY these files using view_file:
- <out_dir>/visual_audit_sheet.png (4-panel Frame 0 / Twist / Cover / Slide-2 board — BLOCKER if absent)
- <out_dir>/qa_sheet.png
- <out_dir>/transition_sheet.png
- <out_dir>/cover_4x5.png
- <out_dir>/story_card.png
- <out_dir>/carousel/slide_01.png
- <out_dir>/carousel/slide_02.png
- <out_dir>/qa_report.json
- <out_dir>/energy_profile.json

Audit all 10 criteria from references/gauntlet_rubric.md strictly against the actual pixels, measurements, and our First-Principles Exhibit B Cinema Standard.
Output:
1. Verdict: SHIP or REVISE
2. Blocking / Major defects with exact timestamp or filename (or "None")
3. Top 2 concrete visual/pacing upgrades (if any)
```
