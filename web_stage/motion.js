/* Exhibit B Apex Studio v15.0 — Canonical Deterministic Motion Physics Library (Klik Anim Craft Laws)
 *
 * Pure functions of frame/time (zero Math.random(), zero Date.now(), zero wall-clock timers).
 * - Analytical damped harmonic springs (underdamped, critically damped, overdamped — continuous, no hard snap)
 * - Thin-peak velocity bezier curves (0.83, 0, 0.17, 1) + asymmetric enter/exit timing (exit = 0.65x, easeIn)
 * - Volume-conserving squash & stretch (scaleX * scaleY === 1.0)
 * - Anticipation wind-up, curved arc travel, seeded +/-1f sibling stagger & +/-0.35deg rest micro-tilt
 * - Clean 15fps "on twos" cadence at 30fps (exact 2-2-2 frame hold, zero 3-2-3-2 stutter)
 * - Per-line reading-hold arithmetic (MIN_LEGIBLE_HOLD = max(0.70, 0.25 + chars / 17))
 */
(() => {
  'use strict';

  const clamp = (v, lo, hi) => (v < lo ? lo : v > hi ? hi : v);

  function _cubicBezierSample(t, p1, p2) {
    const u = 1 - t;
    return 3 * u * u * t * p1 + 3 * u * t * t * p2 + t * t * t;
  }

  function _cubicBezierSlope(t, p1, p2) {
    const u = 1 - t;
    return 3 * u * u * p1 + 6 * u * t * (p2 - p1) + 3 * t * t * (1 - p2);
  }

  function cubicBezier(x1, y1, x2, y2) {
    return (x) => {
      if (x <= 0) return 0;
      if (x >= 1) return 1;
      let t = x;
      for (let i = 0; i < 6; i++) {
        const dx = _cubicBezierSample(t, x1, x2) - x;
        if (Math.abs(dx) < 1e-5) break;
        const d = _cubicBezierSlope(t, x1, x2);
        if (Math.abs(d) < 1e-6) break;
        t = clamp(t - dx / d, 0, 1);
      }
      return _cubicBezierSample(t, y1, y2);
    };
  }

  // Canonical curves (A1: thin-peak default, strong settle entrance, quick exit)
  const EASE_THIN_PEAK = cubicBezier(0.83, 0.0, 0.17, 1.0);
  const EASE_OUT_SETTLE = cubicBezier(0.16, 1.0, 0.30, 1.0);
  const EASE_IN_EXIT = cubicBezier(0.70, 0.0, 0.84, 0.0);
  const EASE_WHIP = cubicBezier(0.88, 0.0, 0.12, 1.0);

  // Analytical damped harmonic spring: exact solution for zeta < 1, == 1, > 1
  const SPRING_PRESETS = {
    snap:      { omega: 24.0, zeta: 0.72 }, // crisp stamp / badge / stat pop (3-4% overshoot)
    editorial: { omega: 16.5, zeta: 0.84 }, // New Yorker / Apple card arrival (gentle ~1% settle)
    heavy:     { omega: 12.5, zeta: 0.90 }, // monumental masthead / archival plate
    gentle:    { omega: 10.0, zeta: 1.00 }, // critically damped camera / loupe glide
    bounce:    { omega: 20.0, zeta: 0.60 }, // deliberate hero impact moment
  };

  function springPhysics(t, presetOrOmega = 'editorial', zetaArg = null) {
    if (t <= 0) return 0;
    let omega = 16.5;
    let zeta = 0.84;
    if (typeof presetOrOmega === 'string') {
      const p = SPRING_PRESETS[presetOrOmega] || SPRING_PRESETS.editorial;
      omega = p.omega;
      zeta = zetaArg != null ? zetaArg : p.zeta;
    } else if (typeof presetOrOmega === 'number') {
      omega = presetOrOmega;
      zeta = zetaArg != null ? zetaArg : 0.84;
    }
    if (t >= 3.2) return 1;
    let val;
    if (zeta < 0.999) {
      const wd = omega * Math.sqrt(1 - zeta * zeta);
      const decay = Math.exp(-zeta * omega * t);
      val = 1 - decay * (Math.cos(wd * t) + (zeta * omega / wd) * Math.sin(wd * t));
    } else if (zeta <= 1.001) {
      val = 1 - Math.exp(-omega * t) * (1 + omega * t);
    } else {
      const s = Math.sqrt(zeta * zeta - 1);
      const r1 = -omega * (zeta - s);
      const r2 = -omega * (zeta + s);
      val = 1 - (r2 * Math.exp(r1 * t) - r1 * Math.exp(r2 * t)) / (r2 - r1);
    }
    return Math.abs(1 - val) < 1e-4 ? 1 : val;
  }

  // Deterministic seeded hash -> [-1, 1]
  function seededSigned(seed) {
    let h = (Math.imul(seed | 0, 2654435761) ^ 0x5f3759df) >>> 0;
    h = Math.imul(h ^ (h >>> 15), 2246822519) >>> 0;
    h = Math.imul(h ^ (h >>> 13), 3266489917) >>> 0;
    return (((h ^ (h >>> 16)) >>> 0) / 4294967295) * 2 - 1;
  }

  // Anti-robotic kit (A4): seeded +/-1f sibling stagger offset in seconds & subtle rest tilt
  function siblingStaggerSec(index, baseStepSec = 0.095, seed = 17) {
    if (index <= 0) return 0;
    const jitterFrames = Math.round(seededSigned(seed * 31 + index * 13)); // -1, 0, or +1 frame
    return Math.max(0, index * baseStepSec + jitterFrames / 30.0);
  }

  function restMicroTiltDeg(seed, maxDeg = 0.38) {
    return seededSigned(seed * 47 + 9) * maxDeg;
  }

  // Never enter from scale(0) (A3): start at 0.92..0.96 so mass exists on frame 1 of reveal
  function enterScale(p, minScale = 0.93) {
    return minScale + (1 - minScale) * p;
  }

  // Volume-conserving squash & stretch on impact (scaleX * scaleY === 1.0)
  function impactSquash(tSinceHit, maxDeform = 0.08, dur = 0.34) {
    if (tSinceHit <= 0 || tSinceHit >= dur) return { sx: 1, sy: 1 };
    const u = tSinceHit / dur;
    const wave = Math.sin(u * Math.PI * 2.2) * Math.exp(-u * 4.5);
    const sy = clamp(1 - maxDeform * wave, 0.86, 1.14);
    const sx = 1.0 / sy;
    return { sx, sy };
  }

  // Anticipation dip opposite motion direction before lift (A2)
  function anticipationY(t, dur = 0.42, liftPx = 26) {
    if (t <= 0) return liftPx;
    if (t >= dur) return 0;
    const u = t / dur;
    if (u < 0.16) {
      // Brief 3px wind-up dip before rising
      return liftPx + Math.sin((u / 0.16) * Math.PI) * 3.5;
    }
    const p = springPhysics((u - 0.16) * (dur / 0.84), 'editorial');
    return liftPx * (1 - p);
  }

  // Curved arc travel perpendicular offset (A2: long moves arc slightly, never robotic straight lines)
  function arcPerpOffset(p, bendPx = 14) {
    return Math.sin(clamp(p, 0, 1) * Math.PI) * bendPx;
  }

  // Asymmetric exit helper (A1: exits run ~65% of entry duration with EASE_IN)
  function exitProgress(lt, dur, exitWindowSec = 0.24) {
    const start = Math.max(0, dur - exitWindowSec);
    if (lt <= start) return 0;
    return EASE_IN_EXIT(clamp((lt - start) / Math.max(0.06, exitWindowSec), 0, 1));
  }

  // Exact 15fps "Animating on Twos" at 30fps (clean 2-2-2 cadence, zero 3-2-3-2 stutter)
  function twosStepIndex(frameIdx, isTwos = true) {
    return isTwos ? (Math.floor(Math.max(0, frameIdx) / 2)) : Math.max(0, frameIdx);
  }

  function twosTime(t, fps = 30, isTwos = true) {
    if (!isTwos) return t;
    const stepFps = fps / 2.0; // exact 15fps at 30fps
    return Math.floor(Math.max(0, t) * stepFps) / stepFps;
  }

  // Per-line reading-hold arithmetic (Klik Anim A12: Netflix adult reading standard 17 chars/s)
  function minLegibleHoldSec(textOrChars) {
    const chars = typeof textOrChars === 'number'
      ? textOrChars
      : String(textOrChars || '').replace(/\s+/g, ' ').trim().length;
    return Math.max(0.70, 0.25 + chars / 17.0);
  }

  // Distribute total duration across items proportional to each item's reading weight
  function computeReadingWeights(items, totalDur, holdTailSec = 0.65) {
    const n = Math.max(1, items.length);
    const usable = Math.max(0.4, totalDur - holdTailSec);
    const raw = items.map(it => minLegibleHoldSec(it));
    const sum = raw.reduce((a, b) => a + b, 0) || n;
    const starts = [];
    let acc = 0;
    for (let i = 0; i < n; i++) {
      starts.push(acc);
      acc += (raw[i] / sum) * usable;
    }
    return starts;
  }

  // Organic multi-octave deterministic handheld micro-drift (replaces periodic 2-sine Lissajous)
  function organicHandheld(t, ampX = 2.8, ampY = 2.2, ampRot = 0.22) {
    const x = (Math.sin(t * 1.13) * 0.55 + Math.sin(t * 2.71 + 1.3) * 0.30 + Math.sin(t * 4.37 + 2.6) * 0.15) * ampX;
    const y = (Math.cos(t * 0.97 + 0.5) * 0.55 + Math.sin(t * 2.33 + 0.8) * 0.30 + Math.cos(t * 3.89) * 0.15) * ampY;
    const r = (Math.sin(t * 0.73 + 0.9) * 0.65 + Math.cos(t * 1.91 + 2.1) * 0.35) * ampRot;
    return { x, y, r };
  }

  window.__EB_MOTION = {
    clamp,
    cubicBezier,
    EASE_THIN_PEAK,
    EASE_OUT_SETTLE,
    EASE_IN_EXIT,
    EASE_WHIP,
    SPRING_PRESETS,
    springPhysics,
    seededSigned,
    siblingStaggerSec,
    restMicroTiltDeg,
    enterScale,
    impactSquash,
    anticipationY,
    arcPerpOffset,
    exitProgress,
    twosStepIndex,
    twosTime,
    minLegibleHoldSec,
    computeReadingWeights,
    organicHandheld,
  };
})();
