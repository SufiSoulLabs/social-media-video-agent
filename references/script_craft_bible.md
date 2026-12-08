# The Top-0.1% Faceless Script Craft Bible (Exhibit B Apex Cinema v15.0)

A 100/100 visual engine with a 70/100 script gets 8,000 views. A 100/100 visual engine with a **100/100 script** gets **4,000,000 views**. Follow every law in this manual before writing a single line of `episode_plan.json`.

---

## 1. Visual-First Scripting (The Johnny Harris / Vox Method)

**Never write a script and then hunt for visuals to fill it.** Build the **visual evidence sequence FIRST**, then write sparse spoken commentary that explains what the viewer's eye is already questioning:

1. **Lock Frame 0's Physical Anchor:** One unmistakable, large physical object (`cutout: true` or living 15fps `animated_prop`), `title` with `layout: "masthead"`, rapid `match_cut` sequence, or archival receipt (`receipt_tear` / `statement_shock`) that creates instant visual tension on mute.
2. **Never Narrate the Headline Verbatim:**
   - *Bad:* Headline: `"Your $5.75 latte costs 38 cents"` | Narration: `"Your five dollar seventy-five latte costs thirty-eight cents."` (Redundant — viewer reads faster than you speak and swipes!)
   - *Top-0.1%:* Headline: `"$5.75 latte. *38¢* inside."` | Narration: `"Every morning, you hand a cafe five seventy-five for thirty-eight cents of coffee."` (Visual anchors the math; narration adds rhythm and agency.)
3. **One Focal Turn Every <= 4.5s & Anti-Repetition Rule:** If a scene lasts `> 4.2s`, attach at least one word-synced beat (`beats[]`: `xray`, `callout`, `circle`, `strike`, `underline`, `arrow`, `stamp`, `camera_focus`) or an evolving archetype (`waterfall`, `receipt_tear`, `document_zoom`, `map_3d`, `xray_reveal`, `spatial_board`). Never repeat the same archetype or camera move 3× in a row (`qa_engine.py --lint-only` flags 3× streaks).

---

## 2. The 4-Axis Hook Architecture (`0.0s – 2.8s`)

Every breakout Reel fires **all 4 hook axes simultaneously** in the first 2.8 seconds:

| Axis | Window | Exact Engineering Standard |
|---|---|---|
| **1. Visual Hook** | `0.00–0.40s` | Zero fade-in. 100% settled Frame-0 physical object (`cutout: true` / `animated_prop`), `masthead` + crimson `ribbon`, 3-beat `match_cut`, or crimson grease-pencil `strike` passing the Frame-0 edge-density (`0.008..0.35`) and `90×160` squint tests. |
| **2. Text Hook** | `0.00–0.80s` | `<= 8` words, declarative tension (no `"?"` stat-upspeak), 1–2 `*starred*` power words highlighted on the exact spoken syllable. |
| **3. Verbal Hook** | `0.05–2.20s` | `7–11` crisp Grade 5–7 words opening a curiosity gap. **Zero throat-clearing** (*So, And, But, Well, Hey guys, In this video, Did you know*). Must contain the primary **Search SEO keyword**! |
| **4. Audio Hook** | `0.00–1.50s` | Immediate vocal entry (`0.05s` lead), crisp tactile Foley hit (`paper_flip_crisp`, `camera_shutter`, or `dossier_slide`) on Frame 0–3, warm upright-bass downbeat. |

---

## 3. The "But / Therefore" Causal Spine & Nested 6-Second Open Loops

Viewers swipe the instant a script feels like a listicle (*"First... And then... Also..."*). Connect every scene with **causal tension**:

- **Scene 1 (Hook / Claim):** State the shocking visible anomaly or hidden price gap.
- **Scene 2 (*BECAUSE / PROOF*):** Show the smoking-gun filing, press archive, thermal receipt, or 3D Natural Earth supply-chain map that proves it's real.
- **Scene 3 (*BUT / MECHANISM*):** Reveal the non-obvious mechanism — **open a second mini-loop BEFORE closing the first!** (*"The beans aren't even the expensive part. Look at line four."*)
- **Scene 4 (*THEREFORE / TWIST — Noir + 260ms Hard Silence*):** Drop music to `-120 dBFS` for `260 ms`, flip polarity to `noir`, and unmask the hidden number (`reveal_word` / `redact_word` / `xray_reveal` brass loupe) on the exact spoken word.
- **Scene 5 (*SO WHAT / VISUAL RATIO*):** Make the scale undeniable at a glance (`waterfall`, `stat` proportional bar, `compare`, `chart`).
- **Scene 6 (*IDENTITY SEND CLIMAX*):** Deliver the razor-sharp 1-sentence takeaway viewers immediately DM to a friend/partner/coworker.
- **Scene 7 (*SEAMLESS DOUBLE-LOCK LOOP*):** End on a syntactic bridge (`"...which is the exact reason why..."` or echoing Scene 1's opening noun) while the score plays an unresolved `V7` coda chord that resolves onto Beat 1 of Scene 1 (or resolves cleanly to tonic on non-looping `stamp_card` endings).

---

## 4. The 12 Viral Hook Families (36 Battle-Tested Templates — All Scored in `growth_ops.py hook-lab`)

Rotate across all 12 families using `hook_variants[]` for `--hook-variants` Trial Reels A/B testing (remember: `trial_hook_originality_distinct` enforces BOTH distinct Frame-0 visuals AND distinct opening narration!):

1. **Loss Aversion / Hidden Cost Receipt:** `"Your $[X] [everyday item] actually costs [brand] [Y] cents."` / `"Look at line four on your [bill/receipt]."` / `"You're paying $[X] for $[Y] of raw material."`
2. **Smoking-Gun Clause:** `"Buried on page [N] of your [contract] is one twelve-word trap."` / `"One sentence in [company]'s 10-K just exposed the whole business."` / `"Nobody reads section [X]—and it costs the average household $[Y]."`
3. **Authority Contradiction (`strike: true`):** `"*Cheap* [product] isn't actually cheaper."` / `"You were lied to about [common money rule]."` / `"The [popular strategy] actually loses you [X]%."`
4. **Everyday Illusion:** `"Notice what's missing from every [luxury brand] [object]."` / `"That tiny [detail] on your [everyday object] is a decoy."`
5. **Absurd Ratio:** `"[N]x markup—and nobody notices."` / `"[X] cents to make. $[Y] at the register."` / `"A 1% fee quietly eats [28]% of your life's work."`
6. **Design Conspiracy:** `"Every [brand] [object] is tilted exactly [N] degrees on purpose."` / `"There is a reason [place] never puts [item] near the door."`
7. **Supply-Chain Paradox (`map_3d`):** `"Your '[origin]' [product] crossed [N] borders before bottling."` / `"This $[X] item traveled [Y] miles just to dodge one tariff."`
8. **Before / After Visual Proof (`compare`):** `"Same box. Same price. [18]% less inside."` / `"Same flight. Two seats apart. $[140] difference."`
9. **Identity Mirror:** `"If you pay [rent / coffee / airline] every month, check this number."` / `"Every [job/buyer] makes this exact fifteen-second mistake."`
10. **Classified Redaction (`document_zoom`):** `"Companies hide one line item on every [bill]—until you pull the filing."`
11. **Time-Compressed History (`newspaper`):** `"One signature in [1971] broke [everyday price] forever."` / `"A single hyphen in [1962] vaporized $[18.5] million in 293 seconds."`
12. **Kinetic Match-Cut (`match_cut`):** `"[Object]." → "[Price]." → "[Hidden Cost]." → "Here's where the rest goes."`

---

## 5. Spoken Rhythm, Grade 5–8 Clarity, Pronunciation & The AI-Slop Ban List

### Rhythm & Pronunciation Engineering
- **Target Flesch-Kincaid Grade 5.5 – 8.5:** Short Anglo-Saxon verbs (*cut, hide, charge, tilt, strip, lock*) beat Latinate abstractions (*implement, optimize, facilitate, leverage*).
- **Vary Sentence Length Deliberately (Cadence Variance):** Alternate a 12–16 word setup sentence with a **3–6 word hammer sentence**. Example:
  > *"The roaster pays thirty-eight cents for the beans, the cup, and the lid. [pause:0.30] That's it. Everything else is real estate."*
- **Use `[pause:0.30]` to `[pause:0.45]`** right before a twist number or punchline — silence makes the viewer lean in.
- **Broadcast Pronunciation (`pronounce` + `DEFAULT_PRONOUNCE`):** Common financial/tech acronyms (`EBITDA`, `10-K`, `APR`, `GAAP`, `CAGR`, `SEC`, `NYSE`, `ETF`, `SaaS`, `FICO`, `FTC`) are automatically normalized in `audio_engine.py`; add episode-specific foreign brand/city phonetics in `plan.pronounce`.

### Strict AI-Slop Ban List (Auto-Flagged by `qa_engine.py --lint-only`)
Never allow ANY of these dead-giveaway LLM tropes in narration, headlines, or captions:
- **Banned AI Words:** `delve`, `tapestry`, `landscape`, `testament`, `paramount`, `multifaceted`, `intricate`, `realm`, `nuanced`, `game-changer`, `quietly reshaping`, `quietly revolutionizing`, `unlock the power`, `elevate your`.
- **Banned Clickbait Fillers:** `here's the truth`, `the dark truth`, `most people don't realize`, `nobody talks about this`, `let's break it down`, `buckle up`, `you won't believe`, `wait until the end`, `in a world where`, `what if I told you`.
- **Banned Engagement Bait:** `like and subscribe`, `smash that`, `follow for more`, `comment YES`, `save this and share`, `thanks for watching`.

---

## 6. Engineering the DM-Send Reflex (The #1 2026 Distribution Lever)

Instagram Head Adam Mosseri confirmed that **Sends per Reach (DM shares to a friend) outweigh comments and likes** for non-follower distribution. Before finalizing any `episode_plan.json`, populate `social_metadata.send_persona`:

- **Ask:** *"Who is the EXACT person a viewer forwards this to within 3 seconds, and what message do they type?"*
- Examples:
  - *"Forward to partner: 'We are never buying airport water again.'"*
  - *"Forward to coworker: 'Check line 4 on your renewal notice right now.'"*
  - *"Forward to roommate: 'Look why our grocery box feels lighter.'"*
- If you cannot write a realistic 1-line DM message someone would actually send, **sharpen the everyday villain or proof visual before rendering!**
