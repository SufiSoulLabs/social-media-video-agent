# The Gauntlet Independent Critic Rubric (`Builder ≠ Judge`, v9.0)

Adapted from the top-performing 2026 motion-film QA loops (`echris6/motion-video-kit`, `feitangyuan/onetake`, `heygen-com/hyperframes`, and the Exhibit B `ep002` Champion benchmark).

## Golden Laws of The Gauntlet
1. **Builder ≠ Judge:** Never rely solely on the builder agent's own self-approval. For every flagship or Trial-A/B episode, spawn a **fresh read-only critic subagent** (`invoke_subagent(TypeName="research", Role="Gauntlet Visual Critic")`) and hand it **ONLY**:
   - The official `ep002` Champion visual north-star frames (`references/champion_ep002/01_opener_tape_reel.png`, `02_illustrated_polaroids.png`, `03_noir_brain_xray.png`, `04_closer_scale_compass.png`)
   - The rendered artifacts (`qa_sheet.png`, `transition_sheet.png`, `cover_4x5.png`, `story_card.png`, `carousel/slide_01.png`, `carousel/slide_0N.png`)
   - The mechanical measurements (`qa_report.json`, `energy_profile.json`)
   - The original 1-line topic brief
   - **NEVER** give the critic the builder's excuse, rationale, or "what I tried to fix."
2. **Default Status is `REVISE`:** The render must *earn* `SHIP` by clearing all 10 criteria below on pixels and measurements — matching `ep002`'s quiet *New Yorker* physical-storytelling soul rather than crowded spreadsheet cards.
3. **Fix the Biggest Gap First:** Never average away a weak Frame 0 with a pretty Scene 5.
4. **Keep a Ledger (`gauntlet_ledger.md`):** Record every round (`python3 scripts/gauntlet_critic.py <out_dir> --log-round N --verdict SHIP|REVISE --notes "..."`).

---

## 10-Point Broadcast Critic Checklist

| # | Criterion | Pass Bar (Top 0.1% — `ep002` Champion Parity) | Automatic `REVISE` Trigger |
|---|---|---|---|
| **1** | **Frame-0 Muted Scroll-Stop** | Finished, high-contrast composition at `t=0.00s` with monumental frameless `Instrument Serif` masthead + crimson `3px` thesis ribbon or iconic physical prop. | Half-faded opener, blank band, generic SaaS pill card, or Frame-0 punchline spoiler. |
| **2** | **Hero Scale, Negative Space & Physical Soul** | Physical storytelling metaphors (props, Polaroids, brass scales, X-Ray blueprints) with **45–55% quiet breathing negative space** on 80% Sunlit Archival Paper (`#F7F3EA`) + 20% Luminous Prussian-Slate Noir (`#141F33`). | Crowding 70%+ of frames with spreadsheet boxes/dollar tiles, "small card on a void", or flat black backgrounds. |
| **3** | **Transition & Seam Integrity (`transition_sheet.png`)** | Every cut `[cut-3f, cut, cut+3f]` is clean: zero blank flashes, zero color inversion, zero spliced words mid-wipe. | Any 1-frame white/black blink, text-over-text crossfade splice, or unrelated jump. |
| **4** | **Motion Energy (`energy_profile.json`)** | `max_frozen_hold_s <= 1.8s` (excluding intentional twist silence & end card), varied shot rhythm. | Slide-deck feel where `> 60%` of frames are static with frozen holds `> 2.0s`. |
| **5** | **UI Safe Zones & 0px Overflow** | `max_hud_spill_px == 0`, `max_stage_overflow_px == 0`, `max_text_collisions == 0`, clean right/bottom IG/TT deadzones, crisp Monocle hairline folio header + `3px` rail. | Any clipped headline, text touching the right action rail, or caption colliding with stage card. |
| **6** | **Typography & Accent Discipline** | Crisp bundled `Instrument Serif` + `Newsreader` + 4-weight `IBM Plex Mono` + `Inter`, frameless `Newsreader` captions with `3px` solid crimson/brass active-word ink block, WCAG contrast `>= 4.5:1`. | Default system font fallback, illegible sub-labels, bouncy karaoke captions, or crimson splashed everywhere. |
| **7** | **Cutout & Print Materiality** | Matte gouache cutouts grounded on the tabletop horizon with soft elliptical contact shadows, `3px` architectural plates (`1px` hairline + `3px` top accent bar), warm paper-tooth multiply grain & `+` registration marks, zero jagged halos or AI garbled text. | White box borders around cutout, bloated `22px` SaaS pill boxes, glossy 3D plastic stock look, or gibberish AI text. |
| **8** | **Broadcast Audio & Sync** | `-14.0 ± 1.5 LUFS`, `TP <= -1.0 dBTP`, `260ms` pre-twist silence verified, `unmatched_cues == []`, zero room-tone hiss. | Clipping, muffled voice, missed `at_word` beat cues, or audible static on phone speakers. |
| **9** | **Profile Grid & Carousel Conversion** | `cover_4x5.png` is museum-shelf legible at tiny thumbnail size; Slide 1 hooks and Final Slide drives Save/Follow. | Cropped cover headline, redundant cover text, or weak/missing closer CTA. |
| **10** | **Shareability & Loop Payoff** | Concrete verified math (`math_errors == []`), zero AI-slop, unmistakable DM-send reflex (`send_persona`), crisp loop or signature stamp closer. | Generic explainer tone, engagement bait ("comment YES"), or dead-air outro. |

---

## Copy-Ready Fresh Critic Prompt
```text
You are an independent, ruthless Broadcast Video Critic (Builder != Judge). Your default verdict is REVISE.
Inspect ONLY these files using view_file:
- references/champion_ep002/01_opener_tape_reel.png (visual north star)
- references/champion_ep002/03_noir_brain_xray.png (noir north star)
- <out_dir>/qa_sheet.png
- <out_dir>/transition_sheet.png
- <out_dir>/cover_4x5.png
- <out_dir>/story_card.png
- <out_dir>/carousel/slide_01.png
- <out_dir>/qa_report.json
- <out_dir>/energy_profile.json

Audit all 10 criteria from references/gauntlet_rubric.md strictly against the actual pixels, measurements, and ep002 Champion parity.
Output:
1. Verdict: SHIP or REVISE
2. Blocking / Major defects with exact timestamp or filename (or "None")
3. Top 2 concrete visual/pacing upgrades (if any)
```
