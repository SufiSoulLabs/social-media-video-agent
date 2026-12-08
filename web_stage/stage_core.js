/* Exhibit B Apex Studio v13.0 — Core Stage, C1 Cinema Camera, 3-Plane Depth, Velocity Blur & Full-Stage DOM Auditor */
(() => {
  'use strict';

  let STATE = null;
  let LAST_SCENE_IDX = -1;
  let OUTGOING_SNAP = null;
  let OUTGOING_RENDERED_IDX = -1;
  let LAST_CAP_KEY = '';
  const IMG_PRELOAD = [];
  let _MEASURE_CTX = null;

  const THEME_VARS = [
    '--bg', '--surface', '--alt', '--ink', '--muted', '--accent', '--accent-fg',
    '--cta-bg', '--cta-fg', '--cta-kicker',
    '--ochre', '--teal', '--coral', '--border', '--grid', '--hi-marker',
    '--shadow-soft', '--shadow-lifted',
  ];

  const MOTES = Array.from({ length: 24 }, (_, i) => ({
    x: 0.08 + ((i * 0.37) % 0.84),
    y: 0.08 + ((i * 0.53) % 0.84),
    spd: 12 + (i % 5) * 6,
    r: 1.8 + (i % 3) * 1.1,
  }));

  const M = window.__EB_MOTION || {};
  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function easeOut(x) { const c = clamp(x, 0, 1); return M.EASE_OUT_SETTLE ? M.EASE_OUT_SETTLE(c) : (1 - Math.pow(1 - c, 3)); }
  function easeInOut(x) { const c = clamp(x, 0, 1); return M.EASE_THIN_PEAK ? M.EASE_THIN_PEAK(c) : (c < 0.5 ? 4 * c * c * c : 1 - Math.pow(-2 * c + 2, 3) / 2); }
  function smoothstep(x) { const c = clamp(x, 0, 1); return c * c * (3 - 2 * c); }

  function spring(t, stiffness = 195, damping = 19.5) {
    if (t <= 0) return 0;
    if (M.springPhysics) {
      const w0 = Math.sqrt(Math.max(1, stiffness));
      const z = damping / (2 * w0);
      return M.springPhysics(t, w0, z);
    }
    const w0 = Math.sqrt(stiffness);
    const z = damping / (2 * w0);
    if (z < 1) {
      const wd = w0 * Math.sqrt(1 - z * z);
      return 1 - Math.exp(-z * w0 * t) * (Math.cos(wd * t) + (z * w0 / wd) * Math.sin(wd * t));
    }
    return 1 - Math.exp(-w0 * t) * (1 + w0 * t);
  }

  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function smartTypo(s) {
    const raw = String(s == null ? '' : s);
    if (!raw || /https?:\/\//i.test(raw)) return raw;
    return raw
      .replace(/\.\.\./g, '\u2026')
      .replace(/(^|\s)--(?=\s|$)/g, '$1\u2014')
      .replace(/(\d)\s*-\s*(\d)/g, '$1\u2013$2')
      .replace(/(^|[\s(\[{—–])'(?=\d{2}s\b)/gi, '$1\u2019')
      .replace(/(^|[\s(\[{—–])"(?=\S)/g, '$1\u201C')
      .replace(/"/g, '\u201D')
      .replace(/(^|[\s(\[{—–])'(?=\S)/g, '$1\u2018')
      .replace(/'/g, '\u2019');
  }

  function escTypo(s) {
    return esc(smartTypo(s));
  }

  const SAFE_COLOR_RE = /^(?:#[0-9a-fA-F]{3,8}|rgba?\(\s*[0-9.%\s,]+\s*\)|var\(--[a-zA-Z0-9-]+\)|transparent)$/;
  function safeColor(val, fallback = '#C62828') {
    const s = String(val == null ? '' : val).trim();
    return SAFE_COLOR_RE.test(s) ? s : fallback;
  }

  function resolveThemeKey(name) {
    const k = String(name || 'paper')
      .toLowerCase()
      .replace('editorial_', '')
      .replace('swiss_', '')
      .replace('_tech', '')
      .replace('kinetic_', '');
    return ['paper', 'noir', 'blueprint', 'poster'].includes(k) ? k : 'paper';
  }

  function resolvePreset(name) {
    const p = String(name || 'exhibit_b').toLowerCase().trim();
    return ['exhibit_b', 'cartography', 'terminal_noir'].includes(p) ? p : 'exhibit_b';
  }

  function isDarkTheme(tkey, hasBgPhoto) {
    return Boolean(hasBgPhoto || tkey === 'noir' || tkey === 'blueprint');
  }

  function getAccentColor(tkey, preset, override) {
    if (override) {
      const clean = safeColor(override, '');
      if (clean) return clean;
    }
    const p = resolvePreset(preset);
    if (tkey === 'noir') return '#F2C56B';
    if (tkey === 'blueprint') return '#38BDF8';
    if (tkey === 'poster') return '#1D4ED8';
    if (p === 'terminal_noir') return '#9A3412';
    if (p === 'cartography') return '#B83227';
    return '#C62828';
  }

  function getBeats(ev, action) {
    const target = String(action || '').toLowerCase();
    return ((ev && ev.beats) || []).filter(b => String(b.action || '').toLowerCase() === target);
  }

  function getActiveBeats(ev, action, lt) {
    return getBeats(ev, action).filter(b => lt >= Number(b.at_s || 0));
  }

  function getAnnotationStyle(sc) {
    return String((sc && sc.annotation_style) || (STATE && STATE.plan && STATE.plan.annotation_style) || 'ruled').toLowerCase();
  }

  function buildRichHeadlineHTML(text, vt, hiDelay, opts = {}) {
    const parts = smartTypo(String(text || '')).split('*');
    const hiProg = easeOut((vt - hiDelay) / 0.34);
    const strike = Boolean(opts.strike);
    const circle = Boolean(opts.circle);
    const handDrawn = String(opts.annotationStyle || (STATE && STATE.plan && STATE.plan.annotation_style) || 'ruled').toLowerCase() === 'hand_drawn';
    let out = '';
    for (let i = 0; i < parts.length; i++) {
      const seg = parts[i];
      if (!seg) continue;
      if (i % 2 === 1) {
        const colStyle = (hiProg > 0.22 && !strike) ? 'color:var(--accent);' : '';
        let deco = '';
        if (!strike && !circle && hiProg > 0.03) {
          deco = `<span class="hl-bg" style="width:104%;transform:scaleX(${hiProg.toFixed(3)});"></span>`;
        } else if (strike && hiProg > 0.03) {
          if (handDrawn) {
            const dash = 300;
            const off = (dash * (1 - hiProg)).toFixed(1);
            deco = `<svg class="ink-boil" viewBox="0 0 260 40" preserveAspectRatio="none" style="position:absolute;left:-6px;right:-6px;top:34%;width:calc(100% + 12px);height:36%;pointer-events:none;overflow:visible;">
              <path d="M 2 24 Q 130 14 258 14" fill="none" stroke="#C62828" stroke-width="7" stroke-linecap="round" stroke-dasharray="${dash}" stroke-dashoffset="${off}" />
            </svg>`;
          } else {
            deco = `<span class="ruled-strike" style="width:108%;transform:scaleX(${hiProg.toFixed(3)});"></span>`;
          }
        } else if (circle && hiProg > 0.03) {
          if (handDrawn) {
            const dash = 720;
            const off = (dash * (1 - hiProg)).toFixed(1);
            deco = `<svg class="ink-boil" viewBox="0 0 280 96" preserveAspectRatio="none" style="position:absolute;left:-14px;top:-8px;width:calc(100% + 28px);height:calc(100% + 16px);pointer-events:none;overflow:visible;">
              <path d="M 38 14 C 135 2, 266 10, 270 48 C 274 84, 152 94, 42 84 C 4 80, 4 24, 56 14" fill="none" stroke="#C62828" stroke-width="5.5" stroke-linecap="round" stroke-dasharray="${dash}" stroke-dashoffset="${off}" />
            </svg>`;
          } else {
            deco = `<span class="ruled-box" style="opacity:${clamp(hiProg * 1.4, 0, 1).toFixed(2)};transform:scale(${(1.06 - 0.06 * hiProg).toFixed(3)});"></span>`;
          }
        }
        out += `<span class="hl-span" style="${colStyle}">${deco}${esc(seg)}</span>`;
      } else {
        out += esc(seg);
      }
    }
    return out;
  }

  function _measureSerifWidth(text, fontSize) {
    if (!_MEASURE_CTX) {
      const c = document.createElement('canvas');
      _MEASURE_CTX = c.getContext('2d');
    }
    const preset = STATE && STATE.plan ? resolvePreset(STATE.plan.preset) : 'exhibit_b';
    const fam = preset === 'terminal_noir' ? '"Newsreader", Georgia, serif' : '"Instrument Serif", Georgia, serif';
    const wt = preset === 'terminal_noir' ? '600' : '400';
    _MEASURE_CTX.font = `${wt} ${fontSize}px ${fam}`;
    const clean = smartTypo(String(text || '')).replace(/\*/g, '');
    // Account for -0.022em display tracking cleanly
    return Math.max(0, _MEASURE_CTX.measureText(clean).width - clean.length * fontSize * 0.018);
  }

  function buildTrackMatteLinesHTML(text, vt, hiDelay, opts = {}) {
    const raw = smartTypo(String(text || '').trim());
    if (!raw) return '';
    const instant = Boolean(opts.instant);
    const fontSize = Number(opts.fontSize || (Number(opts.maxLineChars || 26) <= 22 ? 86 : 72));
    const stageW = (STATE && (STATE.safeZone === 'tiktok' || STATE.safeZone === 'universal') && Number(STATE.stageX || 64) !== 128) ? 696 : 804;
    const maxPx = Number(opts.maxLinePx || (stageW * 0.96));
    const words = raw.split(/\s+/);
    const lines = [];
    let cur = '';
    for (const w of words) {
      const cand = cur ? `${cur} ${w}` : w;
      if (cur && _measureSerifWidth(cand, fontSize) > maxPx) {
        lines.push(cur);
        cur = w;
      } else {
        cur = cand;
      }
    }
    if (cur) lines.push(cur);
    // Balance 2-line and 3-line headlines to eliminate 1-word orphans
    if (lines.length === 2 && words.length >= 4) {
      let bestSplit = -1, bestDiff = Infinity;
      for (let k = 1; k < words.length; k++) {
        const w1 = _measureSerifWidth(words.slice(0, k).join(' '), fontSize);
        const w2 = _measureSerifWidth(words.slice(k).join(' '), fontSize);
        if (w1 <= maxPx && w2 <= maxPx) {
          const diff = Math.abs(w1 - w2);
          if (diff < bestDiff) { bestDiff = diff; bestSplit = k; }
        }
      }
      if (bestSplit > 0) {
        lines[0] = words.slice(0, bestSplit).join(' ');
        lines[1] = words.slice(bestSplit).join(' ');
      }
    } else if (lines.length === 3 && words.length >= 6) {
      let bestA = -1, bestB = -1, bestSpread = Infinity;
      for (let a = 1; a < words.length - 1; a++) {
        const w1 = _measureSerifWidth(words.slice(0, a).join(' '), fontSize);
        if (w1 > maxPx) break;
        for (let b = a + 1; b < words.length; b++) {
          const w2 = _measureSerifWidth(words.slice(a, b).join(' '), fontSize);
          if (w2 > maxPx) break;
          const w3 = _measureSerifWidth(words.slice(b).join(' '), fontSize);
          if (w3 > maxPx) continue;
          const orphanPen = (words.length - b === 1) ? 260 : 0;
          const spread = Math.max(w1, w2, w3) - Math.min(w1, w2, w3) + orphanPen;
          if (spread < bestSpread) { bestSpread = spread; bestA = a; bestB = b; }
        }
      }
      if (bestA > 0 && bestB > bestA) {
        lines[0] = words.slice(0, bestA).join(' ');
        lines[1] = words.slice(bestA, bestB).join(' ');
        lines[2] = words.slice(bestB).join(' ');
      }
    }
    // Preserve paired *...* highlight spans if a line break fell inside one
    let openStar = false;
    const balanced = lines.map(ln => {
      let s = openStar ? `*${ln}` : ln;
      const cnt = (s.match(/\*/g) || []).length;
      if (cnt % 2 === 1) {
        s = `${s}*`;
        openStar = true;
      } else {
        openStar = false;
      }
      return s;
    });
    return balanced.map((ln, li) => {
      const delay = M.siblingStaggerSec ? M.siblingStaggerSec(li, 0.095, 29) : (li * 0.11);
      const sp = instant ? 1 : spring(vt - delay, 225, 21);
      const dyPct = (1 - Math.min(1.04, sp)) * 104;
      const op = instant ? 1 : clamp(sp * 1.65, 0, 1);
      const inner = buildRichHeadlineHTML(ln, vt, hiDelay, opts);
      return `<span class="tm-clip"><span class="tm-line" style="transform:translate3d(0,${dyPct.toFixed(1)}%,0);opacity:${op.toFixed(2)};">${inner}</span></span>`;
    }).join('');
  }

  function step12(t) {
    const cad = String((STATE && STATE.plan && STATE.plan.motion_cadence) || 'editorial_twos').toLowerCase();
    // Exact 15fps on-twos at 30fps (clean 2-2-2 cadence, zero 3-2-3-2 stutter!)
    return M.twosTime ? M.twosTime(t, 30, cad !== 'smooth') : (cad === 'smooth' ? t : (Math.floor(Math.max(0, t) * 15) / 15));
  }

  function sceneExitFactor(lt, dur, isLastScene) {
    if (isLastScene || dur < 1.2) return 0;
    return M.exitProgress ? M.exitProgress(lt, dur, 0.18) : (dur - lt >= 0.16 ? 0 : easeInOut(clamp((0.16 - (dur - lt)) / 0.16, 0, 1)));
  }

  function renderRoughHighlightSVG(prog, color = 'rgba(242, 197, 107, 0.54)') {
    const cad = String((STATE && STATE.plan && STATE.plan.motion_cadence) || 'editorial_twos').toLowerCase();
    const rawP = clamp(prog, 0, 1);
    const p = cad === 'smooth' ? rawP : Math.min(1, Math.floor(rawP * 15) / 15);
    if (p <= 0.02) return '';
    const clipRight = ((1 - p) * 100).toFixed(1);
    return `<svg class="rough-hi-svg" viewBox="0 0 400 44" preserveAspectRatio="none" style="clip-path:inset(0 ${clipRight}% 0 0);">
      <path d="M 4 9 Q 120 4, 240 8 T 396 6 L 392 38 Q 260 41, 130 37 T 2 40 Z" fill="${color}" />
      <path d="M 8 14 Q 160 10, 388 13 L 385 33 Q 210 36, 7 34 Z" fill="${color}" opacity="0.45" />
    </svg>`;
  }

  function renderCurvedArrowSVG(x1, y1, cx, cy, x2, y2, prog, color = '#C62828', vw = 824, vh = 600) {
    const p = clamp(prog, 0, 1);
    if (p <= 0.02) return '';
    const col = safeColor(color, '#C62828');
    const off = (100 * (1 - p)).toFixed(2);
    const ang = Math.atan2(y2 - cy, x2 - cx);
    const ah = 16;
    const ax1 = (x2 - ah * Math.cos(ang - 0.5)).toFixed(1);
    const ay1 = (y2 - ah * Math.sin(ang - 0.5)).toFixed(1);
    const ax2 = (x2 - ah * Math.cos(ang + 0.5)).toFixed(1);
    const ay2 = (y2 - ah * Math.sin(ang + 0.5)).toFixed(1);
    return `<svg viewBox="0 0 ${vw} ${vh}" style="position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible;">
      <path pathLength="100" d="M ${x1} ${y1} Q ${cx} ${cy} ${x2} ${y2}" fill="none" stroke="${col}" stroke-width="4.5" stroke-linecap="round" stroke-dasharray="100" stroke-dashoffset="${off}" opacity="${clamp(p * 1.4, 0, 0.95).toFixed(2)}" />
      ${p > 0.78 ? `<polygon points="${x2},${y2} ${ax1},${ay1} ${ax2},${ay2}" fill="${col}" />` : ''}
    </svg>`;
  }

  function renderHangingTagHTML(tag, lt, isInstant = false) {
    if (!tag) return '';
    const title = typeof tag === 'string' ? tag : (tag.title || tag.label || 'FILE #01');
    const sub = typeof tag === 'object' ? (tag.sub || tag.sublabel || '') : '';
    const tStepped = step12(lt);
    const dropP = isInstant ? 1 : spring(tStepped - 0.05, 195, 16);
    const swing = Math.cos(tStepped * 3.1) * Math.exp(-tStepped * 0.45) * 9.5 + Math.sin(tStepped * 1.35) * 2.4;
    const dy = (1 - Math.min(1.06, dropP)) * -84;
    const posStyle = (typeof tag === 'object' && tag.left != null)
      ? `left:${Number(tag.left)}px;right:auto;`
      : '';
    return `<div class="hanging-tag-wrap depth-front" style="${posStyle}transform:translate3d(0,${dy.toFixed(1)}px,0) rotate(${swing.toFixed(2)}deg);opacity:${clamp(dropP * 1.8, 0, 1).toFixed(2)};">
      <div class="hanging-tag-string"></div>
      <div class="hanging-tag-card">
        <div class="hanging-tag-eyelet"></div>
        <div class="hanging-tag-title">${esc(title)}</div>
        ${sub ? `<div class="hanging-tag-sub">${esc(sub)}</div>` : ''}
      </div>
    </div>`;
  }

  function iconSVG(kind, size = 18) {
    const s = Number(size) || 18;
    if (kind === 'check') {
      return `<svg class="icon-svg" width="${s}" height="${s}" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><polyline points="4 10.5 8.2 14.8 16.2 5.6"/></svg>`;
    }
    if (kind === 'cross') {
      return `<svg class="icon-svg" width="${s}" height="${s}" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><line x1="5" y1="5" x2="15" y2="15"/><line x1="15" y1="5" x2="5" y2="15"/></svg>`;
    }
    if (kind === 'arrow_up') {
      return `<svg class="icon-svg" width="${s}" height="${s}" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><line x1="10" y1="16" x2="10" y2="4"/><polyline points="5 9 10 4 15 9"/></svg>`;
    }
    return `<svg class="icon-svg" width="${s}" height="${s}" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><line x1="3.5" y1="10" x2="15.5" y2="10"/><polyline points="11 5.5 15.8 10 11 14.5"/></svg>`;
  }

  function normTag(s) {
    return String(s || '').trim().toUpperCase().replace(/\s+/g, ' ');
  }

  function renderKickerHTML(sc) {
    let html = '';
    const seriesNorm = STATE && STATE.plan ? normTag(STATE.plan.series_tag || STATE.plan.series || '') : '';
    const hideMast = Boolean(STATE && STATE.hideMasthead);
    if (sc.badge) {
      const bNorm = normTag(sc.badge);
      if (hideMast || !seriesNorm || bNorm !== seriesNorm) {
        html += `<div class="sc-badge">${esc(sc.badge)}</div>`;
      }
    }
    if (sc.kicker) {
      const kNorm = normTag(sc.kicker);
      if (hideMast || !seriesNorm || kNorm !== seriesNorm) {
        html += `<div class="sc-kicker-row"><span class="sc-dot"></span><span class="sc-kicker">${esc(sc.kicker)}</span></div>`;
      }
    }
    return html;
  }

  function renderCalloutPinSVG(pin, lt, accent, startAt = 0.32, vw = 800, vh = 440) {
    if (!pin) return '';
    const p = spring(lt - startAt, 220, 18);
    if (p <= 0.05) return '';
    const col = safeColor(accent, '#C62828');
    const tgt = Array.isArray(pin.target) && pin.target.length >= 2 ? pin.target : null;
    const box = Array.isArray(pin.box) && pin.box.length >= 2 ? pin.box : null;
    const px = clamp(Number(tgt ? tgt[0] : (pin.x ?? 0.5)), 0.14, 0.86) * 100;
    const py = clamp(Number(tgt ? tgt[1] : (pin.y ?? 0.5)), 0.16, 0.84) * 100;
    const goRight = box ? (Number(box[0]) * 100 >= px) : (pin.side ? pin.side === 'right' : (px <= 66));
    const ex = box
      ? clamp(Number(box[0]) * 100, 12, 88)
      : (goRight ? clamp(px + 13, 20, 68) : clamp(px - 13, 32, 80));
    const ey = box ? clamp(Number(box[1]) * 100, 14, 86) : clamp(py - (pin.dy != null ? Number(pin.dy) : 13), 14, 82);
    const lx = px + (ex - px) * clamp(p, 0, 1);
    const ly = py + (ey - py) * clamp(p, 0, 1);
    const pulseR = 13 + 4 * (0.5 + 0.5 * Math.sin(lt * 6.5));
    const lbl = String(pin.label || pin.text || '').toUpperCase();
    const tagPosStyle = goRight
      ? `left:${ex.toFixed(1)}%;`
      : `right:${(100 - ex).toFixed(1)}%;`;

    return `
      <div class="callout-wrap depth-front">
        <svg viewBox="0 0 ${vw} ${vh}" preserveAspectRatio="none" style="position:absolute;inset:0;width:100%;height:100%;">
          <circle cx="${(px * vw / 100).toFixed(1)}" cy="${(py * vh / 100).toFixed(1)}" r="${pulseR.toFixed(1)}" fill="none" stroke="${col}" stroke-width="3" opacity="0.82" />
          <circle cx="${(px * vw / 100).toFixed(1)}" cy="${(py * vh / 100).toFixed(1)}" r="6.5" fill="${col}" stroke="#FFFFFF" stroke-width="2.5" />
          <line x1="${(px * vw / 100).toFixed(1)}" y1="${(py * vh / 100).toFixed(1)}" x2="${(lx * vw / 100).toFixed(1)}" y2="${(ly * vh / 100).toFixed(1)}" stroke="${col}" stroke-width="3" stroke-linecap="round" />
        </svg>
        ${p > 0.55 && lbl ? `<div class="callout-pill" style="position:absolute;${tagPosStyle}top:${ey.toFixed(1)}%;transform:translateY(-50%);background:rgba(16,23,36,0.95);color:#F7F3EA;border:2px solid ${col};border-radius:3px;padding:7px 14px;font-family:'IBM Plex Mono',monospace;font-size:16px;font-weight:700;letter-spacing:0.09em;white-space:nowrap;box-shadow:0 8px 20px rgba(0,0,0,0.32);">${esc(lbl)}</div>` : ''}
      </div>`;
  }

  function renderStampHTML(sc, lt, ev, beatStamps, posStyle = '') {
    const activeStamps = [];
    if (sc.stamp && lt >= ev.stamp_at) {
      activeStamps.push({ text: sc.stamp, at_s: ev.stamp_at, pos: posStyle });
    }
    (beatStamps || []).forEach((bs, bi) => {
      const txt = bs.label || bs.text;
      if (txt && lt >= Number(bs.at_s || 0)) {
        const extraPos = bi > 0 ? `top:${32 + bi * 86}px;` : posStyle;
        activeStamps.push({ text: txt, at_s: Number(bs.at_s || 0), pos: extraPos });
      }
    });
    return activeStamps.map(st => {
      const dt = step12(lt - st.at_s);
      const sp = spring(dt, 280, 15);
      const scale = 1.38 - 0.38 * Math.min(1.08, sp);
      const dy = (1 - Math.min(1.05, sp)) * -26;
      const settledCls = dt > 0.36 ? ' settled' : '';
      return `<div class="rubber-stamp depth-front${settledCls}" style="${st.pos}transform:translateY(${dy.toFixed(1)}px) rotate(-8.5deg) scale(${scale.toFixed(3)});">${esc(st.text)}</div>`;
    }).join('');
  }

  function renderInkAnnotationsHTML(ev, lt, accent, vw = 824, vh = 996) {
    const marks = ((ev && ev.beats) || []).filter(b => {
      const act = String((b && b.action) || '').toLowerCase();
      return ['circle', 'underline', 'strike', 'arrow'].includes(act) && b.x != null && b.y != null && lt >= Number(b.at_s || 0);
    });
    if (!marks.length) return '';
    const lt12 = step12(lt);
    const svgMarks = marks.map((b, mi) => {
      const act = String(b.action || '').toLowerCase();
      const rx = Number(b.x);
      const ry = Number(b.y);
      const cx = (rx <= 1.0 ? rx * vw : (rx / 100) * vw);
      const cy = (ry <= 1.0 ? ry * vh : (ry / 100) * vh);
      const bw = Number(b.w || (act === 'circle' ? 180 : 210));
      const bh = Number(b.h || 72);
      const col = safeColor(b.color || accent || '#C62828', '#C62828');
      const p = easeOut((lt12 - Number(b.at_s || 0)) / 0.34);
      if (p <= 0.02) return '';
      const off = (100 * (1 - p)).toFixed(2);
      let geom = '';
      if (act === 'circle') {
        const rxE = bw * 0.5, ryE = bh * 0.5;
        geom = `<path d="M ${(cx - rxE * 0.7).toFixed(1)} ${(cy - ryE * 0.85).toFixed(1)} C ${(cx + rxE * 0.6).toFixed(1)} ${(cy - ryE * 1.15).toFixed(1)}, ${(cx + rxE * 1.15).toFixed(1)} ${(cy + ryE * 0.2).toFixed(1)}, ${(cx + rxE * 0.25).toFixed(1)} ${(cy + ryE * 0.98).toFixed(1)} C ${(cx - rxE * 0.95).toFixed(1)} ${(cy + ryE * 1.05).toFixed(1)}, ${(cx - rxE * 1.12).toFixed(1)} ${(cy - ryE * 0.35).toFixed(1)}, ${(cx - rxE * 0.52).toFixed(1)} ${(cy - ryE * 0.88).toFixed(1)}" pathLength="100" fill="none" stroke="${col}" stroke-width="5.5" stroke-linecap="round" stroke-dasharray="100" stroke-dashoffset="${off}" />`;
      } else if (act === 'underline') {
        geom = `<path d="M ${(cx - bw / 2).toFixed(1)} ${(cy + 4).toFixed(1)} Q ${cx.toFixed(1)} ${(cy - 6).toFixed(1)} ${(cx + bw / 2).toFixed(1)} ${(cy + 3).toFixed(1)}" pathLength="100" fill="none" stroke="${col}" stroke-width="6" stroke-linecap="round" stroke-dasharray="100" stroke-dashoffset="${off}" />`;
      } else if (act === 'strike') {
        geom = `<path d="M ${(cx - bw / 2).toFixed(1)} ${(cy + 8).toFixed(1)} Q ${cx.toFixed(1)} ${(cy - 4).toFixed(1)} ${(cx + bw / 2).toFixed(1)} ${(cy - 8).toFixed(1)}" pathLength="100" fill="none" stroke="${col}" stroke-width="6.5" stroke-linecap="round" stroke-dasharray="100" stroke-dashoffset="${off}" />`;
      } else if (act === 'arrow') {
        const tx = b.to_x != null ? (Number(b.to_x) <= 1 ? Number(b.to_x) * vw : (Number(b.to_x) / 100) * vw) : (cx + 120);
        const ty = b.to_y != null ? (Number(b.to_y) <= 1 ? Number(b.to_y) * vh : (Number(b.to_y) / 100) * vh) : (cy - 64);
        const mx = (cx + tx) / 2;
        const my = Math.min(cy, ty) - 34;
        const ang = Math.atan2(ty - my, tx - mx);
        const h1x = tx - Math.cos(ang - 0.52) * 18, h1y = ty - Math.sin(ang - 0.52) * 18;
        const h2x = tx - Math.cos(ang + 0.52) * 18, h2y = ty - Math.sin(ang + 0.52) * 18;
        geom = `<path d="M ${cx.toFixed(1)} ${cy.toFixed(1)} Q ${mx.toFixed(1)} ${my.toFixed(1)} ${tx.toFixed(1)} ${ty.toFixed(1)}" pathLength="100" fill="none" stroke="${col}" stroke-width="5" stroke-linecap="round" stroke-dasharray="100" stroke-dashoffset="${off}" />`
          + (p > 0.72 ? `<path d="M ${h1x.toFixed(1)} ${h1y.toFixed(1)} L ${tx.toFixed(1)} ${ty.toFixed(1)} L ${h2x.toFixed(1)} ${h2y.toFixed(1)}" fill="none" stroke="${col}" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" />` : '');
      }
      const lbl = b.label ? `<div class="callout-pill" style="position:absolute;left:${clamp((cx / vw) * 100, 14, 82).toFixed(1)}%;top:${clamp(((cy - bh * 0.65) / vh) * 100, 8, 86).toFixed(1)}%;transform:translate(-50%,-50%);background:#141F33;color:#F8F5EE;border:1.5px solid ${col};border-radius:3px;padding:5px 11px;font-family:'IBM Plex Mono',monospace;font-size:15px;font-weight:700;letter-spacing:0.09em;white-space:nowrap;opacity:${clamp((p - 0.35) * 2.2, 0, 1).toFixed(2)};">${escTypo(b.label)}</div>` : '';
      return { geom, lbl, mi };
    }).filter(Boolean);
    if (!svgMarks.length) return '';
    return `<div class="ink-ann-layer depth-front">
      <svg class="ink-boil" viewBox="0 0 ${vw} ${vh}" preserveAspectRatio="none" style="position:absolute;inset:0;width:100%;height:100%;overflow:visible;">
        ${svgMarks.map(m => m.geom).join('')}
      </svg>
      ${svgMarks.map(m => m.lbl).join('')}
    </div>`;
  }

  function _resolveArtVideoFrame(idx, lt, assets) {
    const frames = assets && assets[`vid_frames:${idx}`];
    if (!Array.isArray(frames) || !frames.length) return '';
    const vfps = Math.max(1, Number((assets && assets[`vid_fps:${idx}`]) || 12));
    const fi = Math.floor(Math.max(0, lt) * vfps) % frames.length;
    return frames[fi] || frames[0] || '';
  }

  function renderArtStageHTML(idx, sc, meta, lt, ev, assets, accent, boxH = 446, beatXray = null, beatPins = []) {
    const cutSrc = assets[`cutout:${idx}`];
    const vidSrc = _resolveArtVideoFrame(idx, lt, assets);
    const artSrc = vidSrc || assets[`art:${idx}`];
    const xrSrc = assets[`xray:${idx}`];
    if (!cutSrc && !artSrc) return '';

    const lt12 = step12(lt);
    const bob = Math.sin(lt12 * 2.1) * 4.4;
    const tilt = Math.sin(lt12 * 5.4) * 0.38;
    const shScale = (1.0 - bob * 0.016).toFixed(3);
    const shOp = clamp(0.88 + bob * 0.032, 0.62, 1.0).toFixed(2);
    const xrayOn = Boolean(sc.xray || beatXray);
    const xrayStart = beatXray ? Number(beatXray.at_s) : (ev.xray_at ?? meta.dur * 0.34);
    const xrayP = xrayOn ? easeOut((lt - xrayStart) / 0.72) : 0;

    const allPins = [];
    if (sc.callout_pin) allPins.push({ pin: sc.callout_pin, startAt: 0.32 });
    (beatPins || []).forEach(bp => {
      if (lt >= Number(bp.at_s || 0)) allPins.push({ pin: bp, startAt: Number(bp.at_s || 0) });
    });

    if (cutSrc && !vidSrc) {
      const scGrow = 0.96 + 0.062 * smoothstep(lt / Math.max(meta.dur, 0.1));
      const xrClip = `inset(0 ${(100 - xrayP * 100).toFixed(2)}% 0 0)`;
      return `
        <div class="cutout-stage depth-front" style="height:${boxH}px;--sh-scale:${shScale};--sh-op:${shOp};">
          <div style="position:relative;display:inline-flex;align-items:center;justify-content:center;transform:translate3d(0,${bob.toFixed(2)}px,0) rotate(${tilt.toFixed(2)}deg) scale(${scGrow.toFixed(4)});">
            <img class="cutout-img" src="${cutSrc}" style="max-height:${boxH - 22}px;" />
            ${xrayOn && xrSrc && xrayP > 0.01 ? `<img class="cutout-img" src="${xrSrc}" style="position:absolute;inset:0;max-height:${boxH - 22}px;clip-path:${xrClip};filter:none;" />` : ''}
            ${xrayOn && xrayP > 0.02 && xrayP < 0.99 ? `<div class="xray-laser" style="left:${(xrayP * 100).toFixed(2)}%;"></div>` : ''}
          </div>
          ${allPins.map(p => renderCalloutPinSVG(p.pin, lt, accent, p.startAt, 824, boxH)).join('')}
        </div>`;
    }

    const zoom = 1.0 + 0.055 * smoothstep(lt / Math.max(meta.dur, 0.1));
    const xrClip = `inset(0 ${(100 - xrayP * 100).toFixed(2)}% 0 0)`;
    return `
      <div class="art-frame depth-mid" style="height:${boxH}px;transform:translate3d(0,${(bob * 0.6).toFixed(2)}px,0);">
        <span class="crop-mark crop-tl"></span><span class="crop-mark crop-tr"></span>
        <span class="crop-mark crop-bl"></span><span class="crop-mark crop-br"></span>
        <div class="art-inner">
          <img class="art-img" src="${artSrc}" style="transform:scale(${zoom.toFixed(4)});" />
          ${xrayOn && xrSrc && xrayP > 0.01 ? `<img class="art-img" src="${xrSrc}" style="position:absolute;inset:0;transform:scale(${zoom.toFixed(4)});clip-path:${xrClip};" />` : ''}
          ${xrayOn && xrayP > 0.02 && xrayP < 0.99 ? `<div class="xray-laser" style="left:${(xrayP * 100).toFixed(2)}%;"></div>` : ''}
          ${allPins.map(p => renderCalloutPinSVG(p.pin, lt, accent, p.startAt, 800, boxH - 22)).join('')}
        </div>
      </div>`;
  }

  /* ==================== CAPTION & ATMOSPHERE CONTROLLERS ==================== */
  const CAP_SIZE_CACHE = new Map();

  function renderCaptions(t, meta) {
    const lineEl = document.getElementById('captionLine');
    if (STATE.hideCaps || STATE.plan.burn_captions === false) {
      if (LAST_CAP_KEY !== '__OFF__') { lineEl.innerHTML = ''; LAST_CAP_KEY = '__OFF__'; }
      return;
    }
    const chunks = STATE.audio.chunks || [];
    const sStart = meta ? Number(meta.start || 0) : 0;
    const sEnd = meta ? Number(meta.end || 9999) : 9999;
    const chIdx = chunks.findIndex(c =>
      t >= c.start - 0.015 && t <= c.end + 0.05
      && c.start >= sStart - 0.02 && c.start < sEnd - 0.015
    );
    if (chIdx === -1) {
      if (LAST_CAP_KEY !== '__EMPTY__') { lineEl.innerHTML = ''; LAST_CAP_KEY = '__EMPTY__'; }
      return;
    }
    const ch = chunks[chIdx];
    const style = String(STATE.plan.caption_style || 'newsreader_box').toLowerCase();
    const ws = ch.words || [];
    const actI = ws.findIndex(w => t >= w.start - 0.01 && t <= w.end + 0.025);
    const spokenCnt = ws.reduce((acc, w) => acc + (t > Number(w.end || 0) ? 1 : 0), 0);
    const isNarrow = (STATE.safeZone === 'tiktok' || STATE.safeZone === 'universal') && Number(STATE.stageX || 64) !== 128;
    const maxCapW = isNarrow ? 684 : 780;
    const renderKey = `${chIdx}:${actI}:${spokenCnt}:${style}:${maxCapW}`;
    if (LAST_CAP_KEY === renderKey) return;
    LAST_CAP_KEY = renderKey;

    lineEl.className = `style-${style}`;
    lineEl.innerHTML = ws.map((w, wi) => {
      const isSpoken = actI !== -1 ? (wi < actI) : (t > Number(w.end || 0));
      const cls = wi === actI ? 'active' : (isSpoken ? 'spoken' : '');
      const numCls = /\d/.test(String(w.word || '')) ? ' num' : '';
      return `<span class="cap-word${numCls} ${cls}">${escTypo(w.word)}</span>`;
    }).join('');

    const cacheKey = `${style}:${maxCapW}:${ch.text || ws.map(w => w.word).join(' ')}`;
    if (CAP_SIZE_CACHE.has(cacheKey)) {
      const cachedSz = CAP_SIZE_CACHE.get(cacheKey);
      lineEl.style.fontSize = cachedSz ? `${cachedSz}px` : '';
    } else {
      lineEl.style.fontSize = '';
      let curSize = parseFloat(getComputedStyle(lineEl).fontSize) || 38;
      let changed = false;
      while (curSize > 22 && lineEl.scrollWidth > maxCapW) {
        curSize -= 2;
        lineEl.style.fontSize = `${curSize}px`;
        changed = true;
      }
      CAP_SIZE_CACHE.set(cacheKey, changed ? curSize : 0);
    }
  }

  function renderMotes(lt, dark, voAmp = 0) {
    const cv = document.getElementById('motesCanvas');
    if (!cv) return;
    if (!dark) {
      if (cv.style.display !== 'none') cv.style.display = 'none';
      return;
    }
    if (cv.style.display !== 'block') cv.style.display = 'block';
    const ctx = cv.getContext('2d');
    ctx.clearRect(0, 0, 1080, 1920);
    const alpha = clamp(0.52 + voAmp * 0.28, 0.45, 0.85);
    ctx.fillStyle = `rgba(242, 197, 107, ${alpha.toFixed(2)})`;
    for (const m of MOTES) {
      const px = ((m.x * 900) + lt * m.spd) % 880 + 40;
      const py = ((m.y * 1200) + lt * (m.spd * 0.42) + Math.sin(lt * 1.6 + m.x * 6) * 8) % 1180 + 180;
      const r = m.r * (0.75 + 0.35 * Math.sin(lt * 2.4 + m.y * 10) + voAmp * 0.22);
      ctx.beginPath();
      ctx.arc(px, py, Math.max(0.8, r), 0, Math.PI * 2);
      ctx.fill();
    }
  }

  /* ==================== PURE-FUNCTION THEME-ISOLATED OPTICAL TRANSITIONS ==================== */
  let OUTGOING_SNAP_IDX = -1;

  function _computeCameraPose(idx, sc, meta, lt, ev) {
    let zoom = 1.0, panX = 0, panY = 0, rotY = 0, velBlurX = 0, rackAmt = 0;
    const prog = clamp(lt / Math.max(meta.dur, 0.1), 0, 1);
    const smP = easeInOut(prog);
    const cam = String(sc.camera || 'auto').toLowerCase();

    if (cam === 'push_in') {
      zoom = 1.0 + 0.052 * smP;
    } else if (cam === 'pull_back') {
      zoom = 1.052 - 0.052 * smP;
    } else if (cam === 'snap_zoom') {
      const sp = M.springPhysics ? M.springPhysics(lt - 0.04, 'snap') : spring(lt - 0.04, 240, 17);
      zoom = 1.0 + 0.072 * sp;
      // Velocity smear lives ONLY during the fastest 2-5 frames of arrival (A5)
      if (lt >= 0.04 && lt <= 0.17) velBlurX = Math.max(velBlurX, Math.sin(((lt - 0.04) / 0.13) * Math.PI) * 2.8);
    } else if (cam === 'dolly_zoom') {
      zoom = 1.0 + 0.065 * smP;
      panY = -12 * smP;
    } else if (cam === 'rack_focus') {
      zoom = 1.015 + 0.045 * smP;
      rackAmt = Math.sin(prog * Math.PI);
    } else if (cam === 'handheld_doc') {
      const t15 = step12(lt);
      zoom = 1.018 + 0.024 * smP;
      if (M.organicHandheld) {
        const hh = M.organicHandheld(t15 + idx * 1.7, 5.4, 3.8, 0.25);
        panX = hh.x;
        panY = hh.y;
      } else {
        panX = Math.sin(t15 * 1.45 + idx) * 5.2 + Math.cos(t15 * 2.9) * 2.1;
        panY = Math.cos(t15 * 1.15 + idx * 0.7) * 3.8 + Math.sin(t15 * 2.3) * 1.5;
      }
    } else if (cam === 'orbit_tilt') {
      zoom = 1.015 + 0.032 * smP;
      rotY = -2.2 + 4.4 * smP;
      panX = Math.sin(smP * Math.PI) * 8.0;
    } else if (cam !== 'none') {
      zoom = 1.0 + 0.034 * smoothstep(prog);
      panX = Math.sin(lt * 0.78 + idx * 1.1) * 5.0 * smoothstep(Math.min(1, lt / 0.6));
      panY = Math.cos(lt * 0.58 + idx * 0.7) * 3.2 * smoothstep(Math.min(1, lt / 0.6));
    }

    const camBeats = getBeats(ev, 'camera_focus').sort((a, b) => Number(a.at_s) - Number(b.at_s));
    let prevZ = zoom, prevX = panX, prevY = panY;
    for (const cb of camBeats) {
      const atS = Number(cb.at_s);
      if (lt < atS) break;
      const dt = lt - atS;
      const cp = easeInOut(dt / 0.52);
      const tz = clamp(Number(cb.zoom || 1.12), 1.0, 1.16);
      const rawX = Number(cb.x ?? 0.5);
      const rawY = Number(cb.y ?? 0.5);
      const nx = clamp(rawX > 1.0 ? rawX / 100.0 : rawX, 0.05, 0.95);
      const ny = clamp(rawY > 1.0 ? rawY / 100.0 : rawY, 0.05, 0.95);
      const tx = (0.5 - nx) * 150;
      const ty = (0.5 - ny) * 150;
      zoom = prevZ + (tz - prevZ) * cp;
      panX = prevX + (tx - prevX) * cp;
      panY = prevY + (ty - prevY) * cp;
      if (dt < 0.22) velBlurX = Math.max(velBlurX, Math.sin((dt / 0.22) * Math.PI) * 2.2);
      prevZ = zoom; prevX = panX; prevY = panY;
    }

    return { zoom, panX, panY, rotY, velBlurX, rackAmt };
  }

  function synthesizeOutgoingSnapshot(prevIdx) {
    const plan = STATE.plan;
    const metas = STATE.audio.scenes;
    if (prevIdx < 0 || prevIdx >= metas.length) return null;
    const meta = metas[prevIdx];
    const sc = plan.scenes[prevIdx];
    const ev = (STATE.audio.events || [])[prevIdx] || { hi_delay: 0.24, stamp_at: meta.dur * 0.46, redact_at: meta.dur * 0.42, reveal_at: 0, xray_at: meta.dur * 0.34, beats: [] };
    const defaultTkey = resolveThemeKey(plan.theme || 'paper');
    const tkey = resolveThemeKey(sc.theme || defaultTkey);
    const preset = resolvePreset(plan.preset);
    const accent = getAccentColor(tkey, preset, tkey === defaultTkey ? plan.accent_color : null);
    const bgSrc = STATE.assets[`bg:${prevIdx}`];
    const darkHud = isDarkTheme(tkey, Boolean(bgSrc));
    const root = document.getElementById('root');
    const prevCls = root.className;
    const prevAcc = root.style.getPropertyValue('--accent');
    root.className = `preset-${preset} theme-${tkey}${darkHud ? ' dark-hud' : ''}`;
    root.style.setProperty('--accent', accent);
    const cs = getComputedStyle(root);
    const vars = {};
    for (const v of THEME_VARS) vars[v] = cs.getPropertyValue(v);
    root.className = prevCls;
    if (prevAcc) root.style.setProperty('--accent', prevAcc);
    else root.style.removeProperty('--accent');

    const ltEnd = Math.max(0, meta.dur - 0.01);
    const beatStamps = getBeats(ev, 'stamp');
    const stampsHtml = renderStampHTML(sc, ltEnd, ev, beatStamps);
    const hangingHtml = sc.hanging_tag ? renderHangingTagHTML(sc.hanging_tag, ltEnd, prevIdx === 0) : '';
    const isNarrowSz = STATE.mode === 'video' && (STATE.safeZone === 'tiktok' || STATE.safeZone === 'universal') && Number(STATE.stageX || 64) !== 128;
    const stageWCur = isNarrowSz ? 696 : 824;
    const inkAnnHtml = renderInkAnnotationsHTML(ev, ltEnd, accent, stageWCur, 996);
    const baseHtml = window.__EB.buildSceneHTML(prevIdx, sc, meta, ltEnd, ev, plan, STATE.assets, tkey, accent);

    const pose = _computeCameraPose(prevIdx, sc, meta, ltEnd, ev);
    let pZoom = pose.zoom, pPanX = pose.panX, pPanY = pose.panY, pRotY = pose.rotY;
    if (isNarrowSz) {
      pZoom = Math.min(pZoom, 1.028);
      const maxPanX = 6 - Math.max(0, (pZoom - 1.0) * 372);
      pPanX = clamp(pPanX, -8, maxPanX);
    }
    const rotStr = Math.abs(pRotY) > 0.05 ? ` rotateY(${pRotY.toFixed(2)}deg)` : '';
    const camTransform = `translate3d(${pPanX.toFixed(2)}px, ${pPanY.toFixed(2)}px, 0) scale(${pZoom.toFixed(4)})${rotStr}`;
    const lastZoom = FIT_BY_SCENE.get(prevIdx) || 1.0;
    return {
      html: baseHtml,
      overlayHtml: stampsHtml + hangingHtml + inkAnnHtml,
      transform: camTransform,
      fitZoom: lastZoom,
      darkHud,
      bgPhotoDisplay: bgSrc ? 'block' : 'none',
      bgPhotoImg: bgSrc ? `url("${bgSrc}")` : '',
      bgPhotoTransform: bgSrc ? 'scale(1.065)' : '',
      vars,
    };
  }

  const FIT_CACHE = new Map();
  const FIT_BY_SCENE = new Map();

  function _setVelBlur(vx, vy = 0) {
    const node = document.getElementById('velBlurNode');
    if (node) node.setAttribute('stdDeviation', `${Math.max(0, vx).toFixed(2)} ${Math.max(0, vy).toFixed(2)}`);
  }

  function applyTransition(idx, lt, scCur, samePol) {
    const outEl = document.getElementById('outgoingLayer');
    const outBg = document.getElementById('outgoingBg');
    const outBgPhoto = document.getElementById('outgoingBgPhoto');
    const outContent = document.getElementById('outgoingContent');
    const inEl = document.getElementById('stageViewport');
    const stageEl = document.getElementById('stageContent');
    const ovEl = document.getElementById('transitionOverlay');
    const brEl = document.getElementById('bridgePropLayer');
    let kind = String(scCur.transition || (scCur.twist ? 'slash' : 'zoom_cut')).toLowerCase();
    if (!samePol && (kind === 'dissolve' || kind === 'push')) {
      kind = 'slash';
    }
    const dur = kind === 'object_carry' ? 0.28 : ((kind === 'carry' || kind === 'zoom_through' || kind === 'whip_pan' || kind === 'tear_away') ? 0.24 : 0.20);

    outContent.classList.remove('object-carry-hide');
    stageEl.classList.remove('object-carry-hide');

    if (idx <= 0 || lt >= dur || STATE.mode !== 'video') {
      outEl.style.display = 'none';
      ovEl.style.display = 'none';
      if (brEl) { brEl.style.display = 'none'; brEl.innerHTML = ''; }
      inEl.classList.remove('opaque-wipe');
      inEl.style.transform = '';
      inEl.style.opacity = '1';
      inEl.style.filter = '';
      inEl.style.clipPath = '';
      outEl.style.filter = '';
      return 0;
    }

    if (!OUTGOING_SNAP || OUTGOING_SNAP_IDX !== idx - 1) {
      OUTGOING_SNAP = synthesizeOutgoingSnapshot(idx - 1);
      OUTGOING_SNAP_IDX = idx - 1;
      OUTGOING_RENDERED_IDX = -1;
    }
    if (!OUTGOING_SNAP) return 0;

    const rawP = clamp(lt / dur, 0, 1);
    const p = easeOut(rawP);
    const p4 = rawP < 0.5 ? 8 * Math.pow(rawP, 4) : 1 - Math.pow(-2 * rawP + 2, 4) / 2;

    if (OUTGOING_RENDERED_IDX !== idx - 1) {
      for (const [k, v] of Object.entries(OUTGOING_SNAP.vars)) {
        outEl.style.setProperty(k, v);
      }
      outEl.classList.toggle('dark-hud', OUTGOING_SNAP.darkHud);
      outContent.innerHTML = OUTGOING_SNAP.html;
      if (OUTGOING_SNAP.overlayHtml && outContent.firstElementChild) {
        outContent.firstElementChild.insertAdjacentHTML('beforeend', OUTGOING_SNAP.overlayHtml);
      }
      if (outContent.firstElementChild && OUTGOING_SNAP.fitZoom < 0.999) {
        outContent.firstElementChild.style.zoom = OUTGOING_SNAP.fitZoom.toFixed(4);
      }
      OUTGOING_RENDERED_IDX = idx - 1;
    }

    outEl.style.display = 'block';
    outBg.style.display = samePol ? 'none' : 'block';
    if (!samePol && OUTGOING_SNAP.bgPhotoDisplay === 'block') {
      outBgPhoto.style.display = 'block';
      outBgPhoto.style.backgroundImage = OUTGOING_SNAP.bgPhotoImg;
      outBgPhoto.style.transform = OUTGOING_SNAP.bgPhotoTransform;
    } else {
      outBgPhoto.style.display = 'none';
    }
    outContent.style.transform = OUTGOING_SNAP.transform;
    outContent.style.opacity = '1';
    inEl.classList.remove('opaque-wipe');
    if (brEl) { brEl.style.display = 'none'; brEl.innerHTML = ''; }
    let blurAmt = 0;

    if (kind === 'object_carry') {
      // Shared-Object Polarity Morph (v14.0): fade outgoing card completely in 0..0.14 (before bridge prop lifts)
      // and morph carried prop smoothly between outgoing and incoming vertical anchors (zero prop-over-text overlap!)
      const sharedCut = STATE.assets[`cutout:${idx}`] || STATE.assets[`cutout:${idx - 1}`];
      if (sharedCut) {
        outContent.classList.add('object-carry-hide');
        stageEl.classList.add('object-carry-hide');
      }
      outContent.style.opacity = clamp(1 - rawP / 0.14, 0, 1).toFixed(3);
      inEl.classList.add('opaque-wipe');
      outEl.style.opacity = '1';
      outEl.style.transform = '';
      inEl.style.opacity = '1';
      inEl.style.transform = '';
      inEl.style.filter = '';
      inEl.style.clipPath = `inset(0 0 ${((1 - p4) * 100).toFixed(2)}% 0)`;
      ovEl.style.display = 'block';
      ovEl.innerHTML = `<div style="position:absolute;left:0;right:0;top:${(p4 * 1920).toFixed(1)}px;height:4px;background:#F2C56B;box-shadow:0 0 14px rgba(242,197,107,0.55);"></div>`;
      if (brEl && sharedCut) {
        const outSc = (STATE.plan.scenes || [])[idx - 1] || {};
        const inSc = (STATE.plan.scenes || [])[idx] || {};
        const startY = ['stat', 'big_stat'].includes(String(outSc.type || '').toLowerCase()) ? -168 : 0;
        const endY = ['xray_reveal', 'anatomy_split'].includes(String(inSc.type || '').toLowerCase()) ? 24 : 0;
        const morphY = startY + (endY - startY) * p4 - Math.sin(rawP * Math.PI) * 18;
        const startScale = ['stat', 'big_stat'].includes(String(outSc.type || '').toLowerCase()) ? 0.66 : 1.0;
        const liftScale = startScale + (1.0 - startScale) * p4 + Math.sin(rawP * Math.PI) * 0.05;
        brEl.style.display = 'flex';
        brEl.innerHTML = `<div class="bridge-prop-inner" style="transform:translate3d(0,${morphY.toFixed(1)}px,0) scale(${liftScale.toFixed(4)});">
          <img class="cutout-img" src="${sharedCut}" style="max-height:434px;filter:drop-shadow(0 24px 32px rgba(10,16,28,0.34));" />
        </div>`;
      }
    } else if (kind === 'tear_away') {
      // Physical serrated paper tear reveal (top-to-bottom 0% -> 100% deckle-edge reveal)
      inEl.classList.add('opaque-wipe');
      const edgeY = p4 * 100;
      const pts = ['0% 0%', '100% 0%'];
      for (let k = 10; k >= 0; k--) {
        const xPct = (k * 10).toFixed(0);
        const jag = (k % 2 === 0 ? 1.8 : -1.8) * Math.sin(rawP * Math.PI);
        pts.push(`${xPct}% ${clamp(edgeY + jag, 0, 100).toFixed(1)}%`);
      }
      outEl.style.opacity = '1';
      outEl.style.transform = `translate3d(0,${(p4 * 34).toFixed(1)}px,0)`;
      inEl.style.opacity = '1';
      inEl.style.transform = '';
      inEl.style.filter = '';
      inEl.style.clipPath = `polygon(${pts.join(',')})`;
      ovEl.style.display = 'block';
      ovEl.innerHTML = `<div style="position:absolute;left:0;right:0;top:${(edgeY * 19.2).toFixed(1)}px;height:8px;background:linear-gradient(to bottom, rgba(16,22,36,0.28), transparent);"></div>`;
    } else if (kind === 'whip_pan') {
      // AE Velocity-Blurred Horizontal Whip Pan
      inEl.classList.add('opaque-wipe');
      const shift = 1080 * p4;
      blurAmt = Math.sin(rawP * Math.PI) * 11.0;
      _setVelBlur(blurAmt, 0);
      outEl.style.opacity = '1';
      outEl.style.transform = `translate3d(${(-shift).toFixed(1)}px,0,0)`;
      outEl.style.filter = blurAmt > 0.6 ? 'url(#velBlur)' : '';
      inEl.style.opacity = '1';
      inEl.style.transform = `translate3d(${(1080 - shift).toFixed(1)}px,0,0)`;
      inEl.style.filter = blurAmt > 0.6 ? 'url(#velBlur)' : '';
      inEl.style.clipPath = '';
      ovEl.style.display = 'none';
    } else if (kind === 'carry') {
      blurAmt = Math.sin(rawP * Math.PI) * 6.5;
      _setVelBlur(blurAmt, 0);
      if (rawP < 0.45) {
        const op = easeInOut(rawP / 0.45);
        outEl.style.opacity = (1 - op * 0.25).toFixed(3);
        outEl.style.transform = `translate3d(${(-140 * op).toFixed(1)}px,0,0) scale(${(1 - 0.05 * op).toFixed(4)})`;
        outEl.style.filter = blurAmt > 0.5 ? 'url(#velBlur)' : '';
        inEl.style.opacity = '0';
        inEl.style.filter = '';
      } else {
        const ip = easeOut((rawP - 0.45) / 0.55);
        outEl.style.opacity = '0';
        outEl.style.filter = '';
        inEl.style.opacity = '1';
        inEl.style.transform = `translate3d(${(140 * (1 - ip)).toFixed(1)}px,0,0) scale(${(0.95 + 0.05 * ip).toFixed(4)})`;
        inEl.style.filter = blurAmt > 0.5 ? 'url(#velBlur)' : '';
      }
      inEl.style.clipPath = '';
      ovEl.style.display = 'none';
    } else if (kind === 'zoom_through') {
      blurAmt = Math.sin(rawP * Math.PI) * 4.5;
      _setVelBlur(blurAmt * 0.6, blurAmt * 0.6);
      if (rawP < 0.45) {
        const op = easeInOut(rawP / 0.45);
        outEl.style.opacity = '1';
        outEl.style.transform = `scale(${(1 + 0.16 * op).toFixed(4)})`;
        outEl.style.filter = blurAmt > 0.5 ? 'url(#velBlur)' : '';
        inEl.style.opacity = '0';
        inEl.style.filter = '';
      } else {
        const ip = easeOut((rawP - 0.45) / 0.55);
        outEl.style.opacity = '0';
        outEl.style.filter = '';
        inEl.style.opacity = '1';
        inEl.style.transform = `scale(${(0.88 + 0.12 * ip).toFixed(4)})`;
        inEl.style.filter = blurAmt > 0.5 ? 'url(#velBlur)' : '';
      }
      inEl.style.clipPath = '';
      ovEl.style.display = 'none';
    } else if (kind === 'dissolve') {
      outEl.style.transform = '';
      outEl.style.opacity = (1 - p).toFixed(3);
      outEl.style.filter = '';
      inEl.style.transform = '';
      inEl.style.opacity = p.toFixed(3);
      inEl.style.filter = '';
      inEl.style.clipPath = '';
      ovEl.style.display = 'none';
    } else if (kind === 'slash') {
      outEl.style.opacity = p < 0.5 ? '1' : '0';
      outEl.style.filter = '';
      inEl.style.opacity = p < 0.5 ? '0' : '1';
      inEl.style.transform = '';
      inEl.style.filter = '';
      inEl.style.clipPath = '';
      const cx = (1.28 - 1.56 * p) * 1080;
      ovEl.style.display = 'block';
      ovEl.innerHTML = `<svg viewBox="0 0 1080 1920" style="width:1080px;height:1920px;display:block;">
        <polygon points="${cx - 125},0 ${cx + 125},0 ${cx - 215},1920 ${cx - 465},1920" fill="#C62828" />
        <polygon points="${cx + 125},0 ${cx + 215},0 ${cx - 125},1920 ${cx - 215},1920" fill="#F2C56B" />
      </svg>`;
    } else if (kind === 'curtain' || kind === 'wipe') {
      inEl.classList.add('opaque-wipe');
      outEl.style.opacity = '1';
      outEl.style.transform = '';
      outEl.style.filter = '';
      inEl.style.opacity = '1';
      inEl.style.transform = '';
      inEl.style.filter = '';
      inEl.style.clipPath = `inset(0 0 ${((1 - p) * 100).toFixed(2)}% 0)`;
      ovEl.style.display = 'block';
      ovEl.innerHTML = `<div style="position:absolute;left:0;right:0;top:${(p * 1920).toFixed(1)}px;height:5px;background:#F2C56B;"></div>`;
    } else if (kind === 'iris_snap') {
      inEl.classList.add('opaque-wipe');
      outEl.style.opacity = '1';
      outEl.style.transform = '';
      outEl.style.filter = '';
      inEl.style.opacity = '1';
      inEl.style.transform = '';
      inEl.style.filter = '';
      inEl.style.clipPath = `circle(${(p * 125).toFixed(1)}% at 45% 42%)`;
      ovEl.style.display = 'none';
    } else if (kind === 'zoom_cut') {
      if (rawP < 0.45) {
        const op = easeInOut(rawP / 0.45);
        outEl.style.opacity = '1';
        outEl.style.transform = `scale(${(1 + 0.08 * op).toFixed(4)})`;
        outEl.style.filter = '';
        inEl.style.opacity = '0';
        inEl.style.transform = '';
      } else {
        const ip = easeOut((rawP - 0.45) / 0.55);
        outEl.style.opacity = '0';
        outEl.style.filter = '';
        inEl.style.opacity = '1';
        inEl.style.transform = `scale(${(0.93 + 0.07 * ip).toFixed(4)})`;
      }
      inEl.style.filter = '';
      inEl.style.clipPath = '';
      ovEl.style.display = 'none';
    } else if (kind === 'page_flip') {
      // 3D Page Turn with dynamic spine crease shading
      const foldShade = Math.sin(p * Math.PI) * 0.34;
      outEl.style.opacity = p < 0.5 ? '1' : '0';
      outEl.style.transform = `perspective(1600px) rotateY(${(-p * 90).toFixed(1)}deg)`;
      outEl.style.filter = p < 0.5 ? `brightness(${(1 - foldShade).toFixed(2)})` : '';
      inEl.style.opacity = p >= 0.5 ? '1' : '0';
      inEl.style.transform = `perspective(1600px) rotateY(${((1 - p) * 90).toFixed(1)}deg)`;
      inEl.style.filter = p >= 0.5 ? `brightness(${(1 - foldShade).toFixed(2)})` : '';
      inEl.style.clipPath = '';
      ovEl.style.display = 'block';
      ovEl.innerHTML = `<div style="position:absolute;top:0;bottom:0;left:${((1 - p) * 100).toFixed(1)}%;width:36px;transform:translateX(-50%);background:linear-gradient(90deg, transparent, rgba(16,22,36,${(foldShade * 0.9).toFixed(2)}), transparent);"></div>`;
    } else {
      inEl.classList.add('opaque-wipe');
      const shift = 940 * p4;
      outEl.style.opacity = '1';
      outEl.style.transform = `translate3d(${(-shift).toFixed(1)}px,0,0)`;
      outEl.style.filter = '';
      inEl.style.opacity = '1';
      inEl.style.transform = `translate3d(${(940 - shift).toFixed(1)}px,0,0)`;
      inEl.style.filter = '';
      inEl.style.clipPath = '';
      ovEl.style.display = 'none';
    }
    return blurAmt;
  }

  /* ==================== NON-DESTRUCTIVE AUTO-FIT OVERFLOW GUARD (DYNAMIC-MOUNT SAFE) ==================== */
  function autoFitStage(cacheKey = null, sceneIdx = -1) {
    const stageEl = document.getElementById('stageContent');
    const wrap = stageEl.firstElementChild;
    if (!wrap) return;
    // Include live child count in cache key so dynamic beats/elements mounting after Frame 0 never reuse stale zoom=1.0
    const fullKey = cacheKey ? `${cacheKey}:c${wrap.querySelectorAll('*').length}` : null;
    if (fullKey && FIT_CACHE.has(fullKey)) {
      const cached = FIT_CACHE.get(fullKey);
      wrap.style.zoom = cached < 0.999 ? cached.toFixed(4) : '';
      if (sceneIdx >= 0) FIT_BY_SCENE.set(sceneIdx, cached);
      return;
    }
    wrap.style.zoom = '';
    const maxH = stageEl.clientHeight || 996;
    const needed = Math.max(stageEl.scrollHeight, wrap.scrollHeight);
    let ratio = 1.0;
    if (needed > maxH - 4) {
      ratio = clamp((maxH - 8) / needed, 0.72, 1.0);
      wrap.style.zoom = ratio.toFixed(4);
    }
    if (fullKey) FIT_CACHE.set(fullKey, ratio);
    if (sceneIdx >= 0) FIT_BY_SCENE.set(sceneIdx, ratio);
  }

  /* ==================== WCAG LUMINANCE CONTRAST CALCULATOR ==================== */
  function parseRGB(cssColor) {
    const m = String(cssColor || '').match(/rgba?\(\s*(\d+),\s*(\d+),\s*(\d+)/);
    return m ? [Number(m[1]), Number(m[2]), Number(m[3])] : null;
  }

  function relLuminance([r, g, b]) {
    const f = c => {
      const s = c / 255;
      return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
    };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  }

  function computeContrastRatio(fgCss, bgCss) {
    const fg = parseRGB(fgCss);
    const bg = parseRGB(bgCss);
    if (!fg || !bg) return 10.0;
    const l1 = relLuminance(fg);
    const l2 = relLuminance(bg);
    return Number(((Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05)).toFixed(2));
  }

  /* ==================== PUBLIC DETERMINISTIC API ==================== */
  window.__init = function initStage(payload) {
    STATE = payload;
    STATE.safeZone = String(payload.safeZone || 'ig').toLowerCase();
    LAST_SCENE_IDX = -1;
    OUTGOING_SNAP = null;
    OUTGOING_SNAP_IDX = -1;
    OUTGOING_RENDERED_IDX = -1;
    LAST_CAP_KEY = '';
    FIT_CACHE.clear();
    FIT_BY_SCENE.clear();
    CAP_SIZE_CACHE.clear();

    IMG_PRELOAD.length = 0;
    Object.values(payload.assets || {}).forEach(val => {
      const uris = Array.isArray(val) ? val : [val];
      uris.forEach(uri => {
        if (typeof uri === 'string' && uri.length > 0) {
          const im = new Image();
          im.src = uri;
          IMG_PRELOAD.push(im);
        }
      });
    });

    const root = document.getElementById('root');
    const preset = resolvePreset(payload.plan.preset);
    root.dataset.preset = preset;

    // 512x512 Multi-Scale Archival Cotton-Rag Paper Texture (soft paper mottle + fine flecks + 240 curved linen fibers)
    const toothEl = document.getElementById('printTooth');
    if (toothEl && !toothEl.dataset.baked) {
      const S = 512;
      const tc = document.createElement('canvas');
      tc.width = S; tc.height = S;
      const tx = tc.getContext('2d');
      const timg = tx.createImageData(S, S);
      const td = timg.data;
      const hashT = (n) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
      for (let i = 0; i < td.length; i += 4) {
        const h = hashT(i * 0.13 + 17);
        if (h > 0.34) continue;
        const darkSpeck = h < 0.17;
        td[i] = darkSpeck ? 62 : 254;
        td[i + 1] = darkSpeck ? 50 : 249;
        td[i + 2] = darkSpeck ? 38 : 238;
        td[i + 3] = Math.floor((0.34 - h) * 84);
      }
      tx.putImageData(timg, 0, 0);
      // Soft mid-scale cotton-rag mottle clouds (survives 3.2 Mbps H.264 compression like ep002!)
      for (let m = 0; m < 44; m++) {
        const mx = hashT(m * 31.3 + 7) * S;
        const my = hashT(m * 17.9 + 19) * S;
        const mr = 24 + hashT(m * 11.1 + 5) * 44;
        const warm = m % 2 === 0;
        const rg = tx.createRadialGradient(mx, my, 2, mx, my, mr);
        rg.addColorStop(0, warm ? 'rgba(138, 114, 82, 0.036)' : 'rgba(255, 251, 240, 0.048)');
        rg.addColorStop(1, 'rgba(0, 0, 0, 0)');
        tx.fillStyle = rg;
        tx.fillRect(mx - mr, my - mr, mr * 2, mr * 2);
      }
      // 240 organic curved linen/cotton fibers
      tx.lineWidth = 0.95;
      for (let f = 0; f < 240; f++) {
        const fx = hashT(f * 13.7 + 3) * S;
        const fy = hashT(f * 29.3 + 11) * S;
        const ang = hashT(f * 7.1 + 5) * Math.PI * 2;
        const len = 9 + hashT(f * 19.9 + 2) * 20;
        const cx = fx + Math.cos(ang + 0.4) * (len * 0.5);
        const cy = fy + Math.sin(ang + 0.4) * (len * 0.5);
        const ex = fx + Math.cos(ang) * len;
        const ey = fy + Math.sin(ang) * len;
        tx.strokeStyle = f % 3 === 0 ? 'rgba(92, 74, 52, 0.068)' : 'rgba(255, 250, 238, 0.105)';
        tx.beginPath();
        tx.moveTo(fx, fy);
        tx.quadraticCurveTo(cx, cy, ex, ey);
        tx.stroke();
      }
      toothEl.style.backgroundImage = `url(${tc.toDataURL('image/png')})`;
      toothEl.style.backgroundRepeat = 'repeat';
      toothEl.dataset.baked = '1';
    }

    // Clamp archival print margin rules to active safe-zone width
    const isNarrow = payload.mode === 'video' && (STATE.safeZone === 'tiktok' || STATE.safeZone === 'universal') && Number(payload.stageX || 64) !== 128;
    const ruleX2 = isNarrow ? '768' : '888';
    const pmTop = document.getElementById('pmRuleTop');
    const pmBot = document.getElementById('pmRuleBot');
    if (pmTop) pmTop.setAttribute('x2', ruleX2);
    if (pmBot) pmBot.setAttribute('x2', ruleX2);

    document.getElementById('seriesTag').textContent = String(payload.plan.series_tag || payload.plan.series || 'EXHIBIT B // DOSSIER').toUpperCase();
    document.getElementById('brandHandle').textContent = String(payload.plan.brand_handle || '@EXHIBITB').toUpperCase();

    const rail = document.getElementById('progressRail');
    const metas = payload.audio.scenes || [];
    const rawActs = Array.isArray(payload.plan.acts) && payload.plan.acts.length ? payload.plan.acts.slice(0, 4) : null;
    if (rawActs) {
      rail.innerHTML = rawActs.map((act, i) => {
        const lbl = typeof act === 'string' ? act : (act.label || `0${i + 1}`);
        const twistCls = (typeof act === 'object' && act && act.twist) ? ' twist' : '';
        return `<div class="rail-seg-wrap${twistCls}" id="railWrap_${i}"><div class="rail-lbl">${esc(lbl)}</div><div class="rail-seg"><div class="rail-fill" id="railFill_${i}"></div></div></div>`;
      }).join('');
    } else {
      rail.innerHTML = metas.map((_, i) => `<div class="rail-seg"><div class="rail-fill" id="railFill_${i}"></div></div>`).join('');
    }
    rail.style.display = payload.hideRail ? 'none' : 'flex';
    document.getElementById('masthead').style.display = payload.hideMasthead ? 'none' : 'flex';
    document.getElementById('mastheadRule').style.display = payload.hideMasthead ? 'none' : 'block';
    document.getElementById('captionLayer').style.display = payload.hideCaps ? 'none' : 'flex';
    const endEl = document.getElementById('stampEndCard');
    if (endEl) endEl.style.display = 'none';

    root.classList.toggle('mode-centered', Number(payload.stageX || 64) === 128);
    root.classList.toggle('mode-carousel', payload.mode === 'carousel');
    root.classList.toggle('mode-story', payload.mode === 'story');
    return { ok: true, scenes: metas.length, preloaded: IMG_PRELOAD.length };
  };

  window.__waitAssetsReady = async function waitAssetsReady() {
    await Promise.allSettled(IMG_PRELOAD.map(im => {
      if (im.complete) return im.decode ? im.decode().catch(() => {}) : Promise.resolve();
      return new Promise(res => {
        im.onload = () => (im.decode ? im.decode().catch(() => {}).finally(res) : res());
        im.onerror = () => res();
      });
    }));
    const failed = IMG_PRELOAD.filter(im => im.complete && im.naturalWidth === 0).length;
    return { total: IMG_PRELOAD.length, failed };
  };

  window.__setCarouselSlide = function setCarouselSlide(slideNum) {
    if (STATE) STATE.carouselSlideNum = slideNum;
  };

  window.__renderFrame = function renderFrame(frameIdx, t, forcedSceneIdx = null, forcedLt = null) {
    const plan = STATE.plan;
    const metas = STATE.audio.scenes;
    const endEl = document.getElementById('stampEndCard');
    if (endEl) endEl.style.display = 'none';

    // Optional Signature Stamp End-Card (ending: "stamp_card")
    if (STATE.mode === 'video' && forcedSceneIdx == null && String(plan.ending || 'seamless_loop').toLowerCase() === 'stamp_card') {
      const cardDur = Math.min(1.6, Math.max(0.9, Number(plan.end_card_dur_s || 1.25)));
      const cardStart = Math.max(0.5, Number(STATE.audio.total || 0) - cardDur);
      if (t >= cardStart && endEl) {
        const dt = t - cardStart;
        const sp = spring(dt - 0.14, 290, 15);
        const scale = 1.44 - 0.44 * Math.min(1.06, sp);
        const rot = -6.5 + (1 - Math.min(1, sp)) * -3.5;
        const label = String(plan.end_card_label || plan.brand_handle || 'EXHIBIT B').replace(/^@/, '').toUpperCase();
        endEl.style.display = 'flex';
        endEl.innerHTML = `
          <div class="endcard-stamp" style="opacity:${dt < 0.12 ? 0 : 1};transform:rotate(${rot.toFixed(2)}deg) scale(${scale.toFixed(3)});">${esc(label)}</div>
          <div style="font-family:'IBM Plex Mono',monospace;font-size:19px;letter-spacing:0.14em;color:var(--muted);opacity:${easeOut((dt - 0.35) / 0.3).toFixed(2)};">${esc(String(plan.brand_handle || '@EXHIBITB').toUpperCase())}</div>
        `;
        return { idx: metas.length - 1, lt: dt, endCard: true };
      }
    }

    let idx = forcedSceneIdx != null ? forcedSceneIdx : metas.length - 1;
    if (forcedSceneIdx == null) {
      for (let i = 0; i < metas.length; i++) {
        if (t < metas[i].end) { idx = i; break; }
      }
    }
    const meta = metas[idx];
    const sc = plan.scenes[idx];
    const ev = (STATE.audio.events || [])[idx] || { hi_delay: 0.24, stamp_at: meta.dur * 0.46, redact_at: meta.dur * 0.42, reveal_at: 0, xray_at: meta.dur * 0.34, beats: [] };
    const lt = forcedLt != null ? forcedLt : Math.max(0, t - meta.start);

    const stageEl = document.getElementById('stageContent');
    LAST_SCENE_IDX = idx;

    const defaultTkey = resolveThemeKey(plan.theme || 'paper');
    const tkey = resolveThemeKey(sc.theme || defaultTkey);
    const preset = resolvePreset(plan.preset);
    const accent = getAccentColor(tkey, preset, tkey === defaultTkey ? plan.accent_color : null);
    const bgSrc = STATE.assets[`bg:${idx}`];
    const darkHud = isDarkTheme(tkey, Boolean(bgSrc));

    const prevSc = idx > 0 ? plan.scenes[idx - 1] : null;
    const prevTkey = prevSc ? resolveThemeKey(prevSc.theme || defaultTkey) : tkey;
    const prevBgSrc = idx > 0 ? STATE.assets[`bg:${idx - 1}`] : null;
    const prevDarkHud = prevSc ? isDarkTheme(prevTkey, Boolean(prevBgSrc)) : darkHud;
    const prevAccent = prevSc ? getAccentColor(prevTkey, preset, prevTkey === defaultTkey ? plan.accent_color : null) : accent;
    const samePol = Boolean(prevSc && prevTkey === tkey && !prevBgSrc && !bgSrc);
    let trKind = String(sc.transition || (sc.twist ? 'slash' : 'zoom_cut')).toLowerCase();
    if (!samePol && (trKind === 'dissolve' || trKind === 'push')) trKind = 'slash';
    const trDur = trKind === 'object_carry' ? 0.28 : ((trKind === 'carry' || trKind === 'zoom_through' || trKind === 'whip_pan' || trKind === 'tear_away') ? 0.24 : 0.20);
    const trRawP = (STATE.mode === 'video' && idx > 0 && lt < trDur) ? clamp(lt / trDur, 0, 1) : 1;
    const trEaseP = easeOut(trRawP);
    const holdOutgoingVisual = STATE.mode === 'video' && idx > 0 && lt < trDur && (
      (trKind === 'slash' || trKind === 'page_flip' || trKind === 'tear_away')
        ? (trEaseP < 0.5)
        : (trKind === 'object_carry'
            ? (trRawP < 0.50)
            : ((trKind === 'zoom_cut' || trKind === 'carry' || trKind === 'zoom_through' || trKind === 'whip_pan') ? (trRawP < 0.45) : false))
    );
    const effTkey = holdOutgoingVisual ? prevTkey : tkey;
    const effDarkHud = holdOutgoingVisual ? prevDarkHud : darkHud;
    const effAccent = holdOutgoingVisual ? prevAccent : accent;
    const effBgSrc = holdOutgoingVisual ? prevBgSrc : bgSrc;

    const szCls = (STATE.mode === 'video' && (STATE.safeZone === 'tiktok' || STATE.safeZone === 'universal')) ? ` sz-${STATE.safeZone}` : '';
    const root = document.getElementById('root');
    root.className = `preset-${preset} theme-${effTkey}${effDarkHud ? ' dark-hud' : ''}${szCls}${Number(STATE.stageX || 64) === 128 ? ' mode-centered' : ''}${STATE.mode === 'cover' ? ' mode-cover' : ''}${STATE.mode === 'carousel' ? ' mode-carousel' : ''}${STATE.mode === 'story' ? ' mode-story' : ''}`;
    root.style.setProperty('--accent', effAccent);

    // Scope incoming scene theme tokens onto #stageViewport so Paper<->Noir wipes NEVER flash outgoing palette!
    const inViewport = document.getElementById('stageViewport');
    if (inViewport) {
      const keepOpaque = inViewport.classList.contains('opaque-wipe');
      inViewport.className = `stage-layer theme-${tkey}${darkHud ? ' dark-hud' : ''}${keepOpaque ? ' opaque-wipe' : ''}`;
      inViewport.style.setProperty('--accent', accent);
    }

    const bgPhoto = document.getElementById('bgPhoto');
    if (effBgSrc) {
      bgPhoto.style.display = 'block';
      bgPhoto.style.backgroundImage = `url("${effBgSrc}")`;
      const bZoom = holdOutgoingVisual ? 1.065 : (1.0 + 0.065 * smoothstep(lt / Math.max(meta.dur, 0.1)));
      bgPhoto.style.transform = `scale(${bZoom.toFixed(4)})`;
    } else {
      bgPhoto.style.display = 'none';
    }

    const cad = String((plan && plan.motion_cadence) || 'editorial_twos').toLowerCase();
    const toothEl = document.getElementById('printTooth');
    const boilTurb = document.getElementById('inkBoilTurb');
    if (cad === 'smooth') {
      if (toothEl) toothEl.style.transform = 'translate3d(0,0,0)';
      if (boilTurb) boilTurb.setAttribute('seed', '2');
    } else {
      // Exact 15fps on-twos (2-2-2 cadence at 30fps) with -256px bleed -> zero edge seam leak!
      const boilStep = M.twosStepIndex ? M.twosStepIndex(frameIdx, true) : Math.floor(frameIdx / 2);
      if (toothEl) toothEl.style.transform = `translate3d(${(boilStep * 37) % 256}px, ${(boilStep * 61) % 256}px, 0)`;
      if (boilTurb) boilTurb.setAttribute('seed', String([2, 7, 13][boilStep % 3]));
    }
    const sunEl = document.getElementById('bgSunShaft');
    if (sunEl) {
      const sunShift = Math.sin(frameIdx * 0.015) * 42;
      sunEl.style.transform = `translate3d(${sunShift.toFixed(1)}px, 0, 0)`;
    }

    const voArr = (STATE.audio && Array.isArray(STATE.audio.vo_env)) ? STATE.audio.vo_env : null;
    const voAmp = (voArr && voArr.length) ? clamp(Number(voArr[Math.min(voArr.length - 1, Math.max(0, frameIdx))] || 0), 0, 1) : 0;

    if (!STATE.hideRail) {
      const rawActs = Array.isArray(plan.acts) && plan.acts.length ? plan.acts.slice(0, 4) : null;
      if (rawActs) {
        const nActs = rawActs.length;
        const scenesArr = plan.scenes || [];
        const twistIdx = scenesArr.findIndex(s => Boolean(s && s.twist));
        const sceneActMap = metas.map((_, si) => {
          const scI = scenesArr[si] || {};
          if (scI.act != null && Number.isFinite(Number(scI.act))) {
            return clamp(Math.round(Number(scI.act)) - 1, 0, nActs - 1);
          }
          if (nActs >= 4 && twistIdx > 0 && twistIdx < metas.length - 1) {
            if (si === 0) return 0;
            if (si < twistIdx) return 1;
            if (si === twistIdx) return 2;
            return 3;
          }
          if (nActs === 3 && twistIdx > 0) {
            if (si === 0) return 0;
            if (si < twistIdx) return 1;
            return 2;
          }
          return Math.min(nActs - 1, Math.floor((si / Math.max(1, metas.length)) * nActs));
        });
        const curAct = sceneActMap[idx] ?? 0;
        for (let i = 0; i < nActs; i++) {
          const el = document.getElementById(`railFill_${i}`);
          const wrap = document.getElementById(`railWrap_${i}`);
          let frac = 0;
          if (i < curAct) {
            frac = 1;
          } else if (i === curAct) {
            const actIndices = sceneActMap.map((a, si) => (a === i ? si : -1)).filter(si => si >= 0);
            const segStart = actIndices.length ? Number(metas[actIndices[0]].start || 0) : 0;
            const segEnd = actIndices.length ? Number(metas[actIndices[actIndices.length - 1]].end || segStart + 0.1) : segStart + 0.1;
            frac = clamp((t - segStart) / Math.max(0.05, segEnd - segStart), 0, 1);
          }
          if (el) el.style.transform = `scaleX(${frac.toFixed(4)})`;
          if (wrap) {
            wrap.classList.toggle('cur', i === curAct);
            wrap.classList.toggle('done', i < curAct);
          }
        }
        const bh = document.getElementById('brandHandle');
        if (bh && !plan.keep_handle_with_acts) {
          bh.textContent = `FOLIO 0${curAct + 1} / 0${nActs}`;
        }
      } else {
        for (let i = 0; i < metas.length; i++) {
          const el = document.getElementById(`railFill_${i}`);
          if (!el) continue;
          const frac = i < idx ? 1 : (i === idx ? clamp(lt / Math.max(meta.dur, 0.1), 0, 1) : 0);
          el.style.transform = `scaleX(${frac.toFixed(4)})`;
        }
      }
    }

    stageEl.innerHTML = window.__EB.buildSceneHTML(idx, sc, meta, lt, ev, plan, STATE.assets, tkey, accent);
    const beatStamps = getBeats(ev, 'stamp');
    const centralStamps = renderStampHTML(sc, lt, ev, beatStamps);
    const hangingHtml = sc.hanging_tag ? renderHangingTagHTML(sc.hanging_tag, lt, idx === 0) : '';
    const stageWCur = (STATE.mode === 'video' && (STATE.safeZone === 'tiktok' || STATE.safeZone === 'universal') && Number(STATE.stageX || 64) !== 128) ? 696 : 824;
    const inkAnnHtml = renderInkAnnotationsHTML(ev, lt, accent, stageWCur, 996);
    if ((centralStamps || hangingHtml || inkAnnHtml) && stageEl.firstElementChild) {
      stageEl.firstElementChild.insertAdjacentHTML('beforeend', centralStamps + hangingHtml + inkAnnHtml);
    }
    const fitKey = STATE.mode === 'video' ? `${idx}:${STATE.safeZone}:${centralStamps ? 1 : 0}` : null;
    autoFitStage(fitKey, idx);

    if (voAmp > 0.05) {
      const ruleEl = stageEl.querySelector('.sc-rule');
      if (ruleEl) ruleEl.style.opacity = clamp(0.84 + voAmp * 0.16, 0.84, 1.0).toFixed(2);
    }

    // Cinema C1 Spline Camera Rig + Real 3-Plane 2.5D Depth + Shallow DOF Optics (Working in Narrow Mode too!)
    let zoom = 1.0, panX = 0, panY = 0, rotY = 0, camBlur = 0, dofAmt = 0;
    const bgGrid = document.getElementById('bgGrid');
    const bgFloor = document.getElementById('bgFloor');
    if (STATE.mode === 'video') {
      const pose = _computeCameraPose(idx, sc, meta, lt, ev);
      zoom = pose.zoom;
      panX = pose.panX;
      panY = pose.panY;
      rotY = pose.rotY;
      camBlur = pose.velBlurX;

      if (cad !== 'smooth') {
        const gw = M.twosStepIndex ? M.twosStepIndex(frameIdx, true) : Math.floor(frameIdx / 2);
        panX += Math.sin(gw * 1.7 + 0.3) * 0.42;
        panY += Math.cos(gw * 2.1 + 0.9) * 0.32;
      }
      const isNarrowSz = (STATE.safeZone === 'tiktok' || STATE.safeZone === 'universal') && Number(STATE.stageX || 64) !== 128;
      if (isNarrowSz) {
        zoom = Math.min(zoom, 1.018);
        panX = clamp(panX, -2, 0);
      }

      const dofFloor = isNarrowSz ? 1.012 : 1.04;
      const dofSpan = isNarrowSz ? 0.016 : 0.10;
      const camFocusAmt = clamp((zoom - dofFloor) / dofSpan, 0, 1);
      dofAmt = Math.max(camFocusAmt, pose.rackAmt * 0.95);
      const fvEl = document.getElementById('focusVignette');
      if (fvEl) fvEl.style.opacity = (dofAmt * (effDarkHud ? 0.76 : 0.24)).toFixed(3);
      if (bgGrid) bgGrid.style.filter = dofAmt > 0.08 ? `blur(${(dofAmt * 1.6).toFixed(2)}px)` : '';
      if (bgFloor) bgFloor.style.filter = dofAmt > 0.08 ? `blur(${(dofAmt * 1.4).toFixed(2)}px)` : '';

      const pxBase = Math.sin(lt * 0.95 + idx) * 3.0 + panX * 0.18;
      const pyBase = Math.cos(lt * 0.75 + idx) * 2.0 + panY * 0.18;
      stageEl.querySelectorAll('.depth-back, .depth-mid, .depth-front').forEach(el => {
        if (el.classList.contains('rubber-stamp') || el.classList.contains('callout-wrap')) return;
        const isBack = el.classList.contains('depth-back');
        const mult = el.classList.contains('depth-front') ? 1.45 : (isBack ? 0.35 : 0.85);
        const curT = el.style.transform || '';
        // Prepend screen-space parallax BEFORE local rotate/scale transforms
        el.style.transform = `translate3d(${(pxBase * mult).toFixed(2)}px, ${(pyBase * mult).toFixed(2)}px, 0) ${curT}`.trim();
        if (dofAmt > 0.08 && isBack) {
          const prevF = (el.style.filter || '').replace(/blur\([^)]*\)/g, '').trim();
          el.style.filter = `${prevF} blur(${(dofAmt * 2.1).toFixed(2)}px)`.trim();
        }
      });
    } else {
      const fvEl = document.getElementById('focusVignette');
      if (fvEl) fvEl.style.opacity = '0';
      if (bgGrid) bgGrid.style.filter = '';
      if (bgFloor) bgFloor.style.filter = '';
    }

    const gridPeriod = effDarkHud ? 64 : 48;
    const driftX = (panX * 0.45 - (lt * 8.0)) % gridPeriod;
    const driftY = (panY * 0.45 - (lt * 4.4)) % gridPeriod;
    bgGrid.style.transform = `translate3d(${driftX.toFixed(1)}px, ${driftY.toFixed(1)}px, 0)`;

    const pmEl = document.getElementById('printMarks');
    if (pmEl) {
      pmEl.style.transform = `translate3d(${(panX * 0.35).toFixed(2)}px, ${(panY * 0.35).toFixed(2)}px, 0)`;
    }

    let shakeY = 0;
    if (STATE.mode === 'video' && sc.twist && lt >= 0.14 && lt <= 0.28) {
      shakeY += Math.sin((lt - 0.14) * 92) * 5 * (1 - (lt - 0.14) / 0.14);
    }
    const allStampTimes = [];
    if (sc.stamp) allStampTimes.push(ev.stamp_at);
    beatStamps.forEach(b => allStampTimes.push(Number(b.at_s || 0)));
    for (const stAt of allStampTimes) {
      if (STATE.mode === 'video' && lt >= stAt && lt <= stAt + 0.14) {
        const dt = lt - stAt;
        shakeY += Math.sin(dt * 95) * 4.5 * (1 - dt / 0.14);
      }
    }
    // Let .camera-rig's perspective: 1400px govern 3D rotation without fighting inline perspective()
    const rotStr = Math.abs(rotY) > 0.05 ? ` rotateY(${rotY.toFixed(2)}deg)` : '';
    stageEl.style.transform = `translate3d(${panX.toFixed(2)}px, ${(panY + shakeY).toFixed(2)}px, 0) scale(${zoom.toFixed(4)})${rotStr}`;

    STATE._lastRenderCtx = { idx, sc, meta, lt, ev, dofAmt };

    const trBlur = applyTransition(idx, lt, sc, samePol);
    if (trBlur <= 0.4 && camBlur > 0.4) {
      _setVelBlur(camBlur, camBlur * 0.45);
      stageEl.style.filter = 'url(#velBlur)';
    } else {
      stageEl.style.filter = '';
      if (trBlur <= 0.4) _setVelBlur(0, 0);
    }

    renderMotes(lt, effDarkHud && !effBgSrc, voAmp);
    const polarityFlipMid = !samePol && STATE.mode === 'video' && idx > 0 && trRawP > 0.20 && trRawP < 0.78;
    if (polarityFlipMid) {
      if (LAST_CAP_KEY !== '__MID__') { document.getElementById('captionLine').innerHTML = ''; LAST_CAP_KEY = '__MID__'; }
    } else {
      renderCaptions(t, holdOutgoingVisual && idx > 0 ? metas[idx - 1] : meta);
    }

    if (STATE.mode === 'carousel') {
      const totalSlides = Number(STATE.carouselTotal || Math.min(8, plan.scenes.length));
      const slideNum = Number(STATE.carouselSlideNum || (idx + 1));
      document.getElementById('carouselCounter').textContent = `${String(slideNum).padStart(2, '0')} / ${String(totalSlides).padStart(2, '0')}`;
      const cueEl = document.getElementById('carouselCue');
      cueEl.style.display = 'inline-flex';
      cueEl.style.alignItems = 'center';
      cueEl.style.gap = '8px';
      cueEl.innerHTML = slideNum < totalSlides
        ? `SWIPE ${iconSVG('arrow_right', 18)}`
        : `SAVE THIS DOSSIER ${iconSVG('check', 18)}`;
    }
    return { idx, lt, dofAmt };
  };

  window.__precomputeSceneFits = function precomputeSceneFits() {
    if (!STATE || !STATE.audio || !Array.isArray(STATE.audio.scenes)) return {};
    const metas = STATE.audio.scenes;
    const savedMode = STATE.mode;
    STATE.mode = 'video';
    const out = {};
    for (let i = 0; i < metas.length; i++) {
      const m = metas[i];
      const tEnd = Math.max(m.start, m.end - 0.05);
      window.__renderFrame(Math.round(tEnd * 30), tEnd, i, Math.max(0, m.dur - 0.05));
      out[i] = FIT_BY_SCENE.get(i) || 1.0;
    }
    STATE.mode = savedMode;
    OUTGOING_SNAP = null;
    OUTGOING_SNAP_IDX = -1;
    OUTGOING_RENDERED_IDX = -1;
    LAST_CAP_KEY = '';
    return out;
  };

  window.__renderSpecial = function renderSpecial(kind, opts = {}) {
    const plan = STATE.plan;
    const defaultTkey = resolveThemeKey(opts.theme || plan.theme || 'paper');
    const preset = resolvePreset(plan.preset);
    const accent = getAccentColor(defaultTkey, preset, plan.accent_color || null);
    const root = document.getElementById('root');
    const inViewport = document.getElementById('stageViewport');
    const stageEl = document.getElementById('stageContent');
    const s0 = (plan.scenes || [])[0] || {};
    const bgSrc = STATE.assets['bg:0'];
    const firstCutKey = Object.keys(STATE.assets || {}).find(k => k.startsWith('cutout:'));
    const cutSrc = STATE.assets['cover:hero'] || STATE.assets['cutout:0'] || STATE.assets['art:0'] || (firstCutKey ? STATE.assets[firstCutKey] : '');
    const darkHud = isDarkTheme(defaultTkey, kind !== 'carousel_closer' && Boolean(bgSrc));

    root.className = `preset-${preset} theme-${defaultTkey}${darkHud ? ' dark-hud' : ''}${Number(STATE.stageX || 64) === 128 ? ' mode-centered' : ''}${STATE.mode === 'cover' ? ' mode-cover' : ''}${STATE.mode === 'carousel' ? ' mode-carousel' : ''}${STATE.mode === 'story' ? ' mode-story' : ''}`;
    root.style.setProperty('--accent', accent);
    if (inViewport) {
      inViewport.className = `stage-layer theme-${defaultTkey}${darkHud ? ' dark-hud' : ''}`;
      inViewport.style.setProperty('--accent', accent);
    }
    document.getElementById('outgoingLayer').style.display = 'none';
    document.getElementById('transitionOverlay').style.display = 'none';
    const endEl = document.getElementById('stampEndCard');
    if (endEl) endEl.style.display = 'none';
    stageEl.style.transform = '';
    stageEl.style.filter = '';

    const bgPhoto = document.getElementById('bgPhoto');
    if (bgSrc && kind !== 'carousel_closer') {
      bgPhoto.style.display = 'block';
      bgPhoto.style.backgroundImage = `url("${bgSrc}")`;
      bgPhoto.style.transform = 'scale(1.03)';
    } else {
      bgPhoto.style.display = 'none';
    }

    const seriesNorm = normTag(plan.series_tag || plan.series || '');
    const dedupKicker = (primary, fallback) => {
      const cand = primary || fallback || '';
      if (!cand || normTag(cand) === seriesNorm) {
        return fallback && normTag(fallback) !== seriesNorm ? fallback : '';
      }
      return cand;
    };

    if (kind === 'carousel_cover') {
      const headline = plan.cover_title || s0.headline || s0.title || plan.title || '';
      const kicker = dedupKicker(plan.cover_kicker, s0.kicker || 'EVIDENCE DOSSIER');
      const sub = (s0.subtext || (plan.social_metadata && plan.social_metadata.story_teaser) || 'Swipe through the verified numbers behind the story.').replace(/\s*[↑→]+\s*$/, '');
      stageEl.innerHTML = `<div class="sc-wrap carousel-cover-card">
        <div>
          ${kicker ? `<div class="sc-badge">${escTypo(kicker)}</div>` : ''}
          ${cutSrc ? `<div class="cutout-stage" style="height:410px;margin-bottom:18px;"><img class="cutout-img" src="${cutSrc}" style="max-height:390px;" /></div>` : ''}
          <div class="rich-hl" style="font-size:${cutSrc ? 78 : 98}px;">${buildRichHeadlineHTML(headline, 1.0, 0.0)}</div>
          <div class="sc-rule" style="width:220px;"></div>
          <div class="sc-sub" style="font-size:27px;margin-top:18px;">${escTypo(sub)}</div>
        </div>
        <div class="swiss-cta-btn"><span>SWIPE FOR THE RECEIPT</span> ${iconSVG('arrow_right', 20)}</div>
      </div>`;
      const tot = Number(opts.totalSlides || 6);
      document.getElementById('carouselCounter').textContent = `01 / ${String(tot).padStart(2, '0')}`;
      document.getElementById('carouselCue').innerHTML = '';
    } else if (kind === 'carousel_resurface') {
      const meta = plan.social_metadata || {};
      const scenes = plan.scenes || [];
      const resIdx = opts.resurface_idx != null ? Number(opts.resurface_idx) : -1;
      const shockSc = (resIdx >= 0 && resIdx < scenes.length)
        ? scenes[resIdx]
        : (scenes.slice(1).find(s => ['stat', 'big_stat', 'receipt_tear', 'thermal_print', 'document_zoom', 'statement_shock', 'compare'].includes(String(s.type || '').toLowerCase())) || scenes[1] || s0);
      const shockNum = String(opts.shock_stat || meta.resurface_stat || (
        shockSc.value != null ? `${shockSc.prefix || ''}${shockSc.value}${shockSc.suffix || ''}` : (shockSc.total ? shockSc.total.value : '3×')
      ));
      const statSz = shockNum.length <= 4 ? 132 : (shockNum.length <= 7 ? 104 : (shockNum.length <= 10 ? 84 : 68));
      const shockHl = opts.headline || meta.resurface_headline || shockSc.label || shockSc.title || shockSc.headline || plan.title || 'The number hidden inside the fine print.';
      const shockSub = opts.subtext || meta.resurface_sub || meta.resurface_subtext || shockSc.subtext || s0.subtext || 'Swipe for the verified cost breakdown and primary filing.';
      const srcNote = shockSc.source_note || '';
      stageEl.innerHTML = `<div class="sc-wrap carousel-cover-card">
        <div>
          <div class="sc-badge">THE SMOKING GUN</div>
          <div class="resurface-card">
            <div class="stat-val" style="font-family:'Instrument Serif',serif;font-size:${statSz}px;line-height:0.92;color:var(--accent);font-variant-numeric:tabular-nums;">${escTypo(shockNum)}</div>
            <div class="sc-rule" style="width:190px;margin:18px 0 18px;"></div>
            <div class="rich-hl" style="font-size:56px;line-height:1.08;">${buildRichHeadlineHTML(shockHl, 1.0, 0.0)}</div>
            <div class="sc-sub" style="font-size:24px;margin-top:16px;">${escTypo(shockSub)}</div>
            ${srcNote ? `<div class="sc-source" style="margin-top:18px;">SOURCE: ${escTypo(srcNote)}</div>` : ''}
          </div>
        </div>
        <div class="swiss-cta-btn inverse" style="margin-top:20px;"><span>SWIPE FOR FULL PROOF</span> ${iconSVG('arrow_right', 19)}</div>
      </div>`;
      const tot = Number(opts.totalSlides || 6);
      document.getElementById('carouselCounter').textContent = `02 / ${String(tot).padStart(2, '0')}`;
      const cueEl = document.getElementById('carouselCue');
      cueEl.style.display = 'inline-flex';
      cueEl.style.alignItems = 'center';
      cueEl.style.gap = '8px';
      cueEl.innerHTML = `SWIPE ${iconSVG('arrow_right', 18)}`;
    } else if (kind === 'carousel_closer') {
      const handle = String(plan.brand_handle || '@EXHIBITB').toUpperCase();
      const meta = plan.social_metadata || {};
      const takeaway = opts.takeaway || meta.pinned_comment || plan.title || 'Follow for daily forensic motion essays.';
      const rawPersona = String(meta.carousel_cta || meta.send_persona || '').trim();
      const dmMatch = rawPersona.match(/DM:\s*['"]?(.+?)['"]?\s*$/i);
      const personaText = dmMatch ? `“${dmMatch[1]}”` : rawPersona;
      const dmKeyword = String(opts.dm_keyword || meta.dm_keyword || '').trim().toUpperCase();
      const dmMagnet = String(opts.dm_lead_magnet || meta.dm_lead_magnet || 'We will DM you the full verified breakdown & checklist.');
      stageEl.innerHTML = `<div class="sc-wrap carousel-closer-card">
        <div class="sc-badge">KEY TAKEAWAY</div>
        <div class="rich-hl" style="font-size:78px;line-height:1.02;">${buildRichHeadlineHTML('Save the *receipt*.', 1.0, 0.0)}<br/>Send it to one friend.</div>
        <div class="closer-action-box">
          <div style="font-family:'IBM Plex Mono',monospace;font-size:17px;letter-spacing:0.11em;color:var(--accent);margin-bottom:10px;">JOIN THE DISCUSSION</div>
          <div style="font-family:var(--display-font);font-size:40px;line-height:1.12;color:var(--ink);">${escTypo(takeaway)}</div>
          ${personaText ? `<div style="margin-top:16px;padding-top:14px;border-top:1px solid var(--border);display:flex;flex-direction:column;gap:4px;">
            <span style="font-family:'IBM Plex Mono',monospace;font-size:14px;font-weight:700;letter-spacing:0.11em;color:var(--muted);">SEND THIS DOSSIER TO</span>
            <span style="font-size:20px;color:var(--ink);line-height:1.36;">${escTypo(personaText)}</span>
          </div>` : ''}
        </div>
        ${dmKeyword ? `
          <div class="dm-keyword-box">
            <div style="min-width:0;">
              <div style="font-family:'IBM Plex Mono',monospace;font-size:15px;letter-spacing:0.12em;color:var(--cta-kicker);margin-bottom:4px;">INSTANT DM CHECKLIST</div>
              <div style="font-family:'Inter',sans-serif;font-size:20px;line-height:1.28;color:var(--cta-fg);">${escTypo(dmMagnet)}</div>
            </div>
            <div class="dm-keyword-pill">COMMENT “${esc(dmKeyword)}”</div>
          </div>` : ''}
        <div style="display:flex;align-items:center;gap:18px;margin-top:8px;">
          <div class="swiss-cta-btn">FOLLOW ${esc(handle)}</div>
          <div style="font-family:'IBM Plex Mono',monospace;font-size:18px;color:var(--muted);letter-spacing:0.08em;">NEW DOSSIER DAILY</div>
        </div>
      </div>`;
      const tot = Number(opts.totalSlides || 6);
      document.getElementById('carouselCounter').textContent = `${String(tot).padStart(2, '0')} / ${String(tot).padStart(2, '0')}`;
      const cueEl = document.getElementById('carouselCue');
      cueEl.style.display = 'inline-flex';
      cueEl.style.alignItems = 'center';
      cueEl.style.gap = '8px';
      cueEl.innerHTML = dmKeyword ? `COMMENT “${esc(dmKeyword)}” ${iconSVG('check', 18)}` : `SAVE &amp; FOLLOW ${iconSVG('check', 18)}`;
    } else if (kind === 'story_card') {
      const headline = plan.cover_title || s0.headline || s0.title || plan.title || '';
      const kicker = dedupKicker(plan.cover_kicker, s0.kicker || 'NEW DOSSIER');
      const rawSub = (plan.social_metadata && plan.social_metadata.story_teaser) || s0.subtext || 'Verified numbers in 35 seconds.';
      const sub = String(rawSub).replace(/\s*[↑→]+\s*$/, '').trim();
      const rawTeaser = (plan.social_metadata && plan.social_metadata.story_pill) || 'NEW DOSSIER JUST DROPPED';
      const teaser = String(rawTeaser).replace(/\s*[↑→]+\s*$/, '').slice(0, 40).toUpperCase();
      const pillEl = document.getElementById('storyPill');
      pillEl.style.display = 'inline-flex';
      pillEl.style.alignItems = 'center';
      pillEl.style.gap = '10px';
      pillEl.innerHTML = `<span>${esc(teaser)}</span> ${iconSVG('arrow_up', 22)}`;
      document.getElementById('storyHint').textContent = `${String(plan.brand_handle || '@EXHIBITB').toUpperCase()}  •  TAP LINK STICKER TO WATCH`;
      stageEl.innerHTML = `<div class="sc-wrap story-hero-wrap">
        ${kicker ? `<div class="sc-badge">${escTypo(kicker)}</div>` : ''}
        ${cutSrc ? `<div class="cutout-stage" style="height:500px;margin-bottom:8px;"><img class="cutout-img" src="${cutSrc}" style="max-height:472px;" /></div>` : ''}
        <div class="rich-hl" style="font-size:${cutSrc ? 82 : 102}px;">${buildRichHeadlineHTML(headline, 1.0, 0.0)}</div>
        <div class="sc-rule" style="width:220px;"></div>
        <div class="sc-sub" style="font-size:28px;">${escTypo(sub)}</div>
      </div>`;
    }
    autoFitStage();
    renderMotes(1.2, darkHud && !bgSrc, 0);
    return { ok: true, kind };
  };

  window.__auditSafeZone = function auditSafeZone() {
    const isNarrow = STATE && (STATE.safeZone === 'tiktok' || STATE.safeZone === 'universal') && Number(STATE.stageX || 64) !== 128;
    // Unified SSOT right-rail threshold: 780px in TikTok/Universal, 914px in IG/YT, 964px in centered packaging
    const rightLimit = Number(STATE.stageX || 64) === 128 ? 964 : (isNarrow ? 780 : 914);
    const tiktokRailX = 780;
    const bottomLimit = 1385;
    let maxRight = 0, maxBottom = 0, maxStageOverflow = 0, textCollisions = 0, missingBeatStamps = 0, tiktokRailSpill = 0, brokenImages = 0;
    const violations = [];

    const targets = document.querySelectorAll('#masthead, #progressRail, #captionLine');
    targets.forEach(el => {
      const st = getComputedStyle(el);
      if (st.display === 'none' || st.visibility === 'hidden') return;
      const r = el.getBoundingClientRect();
      if (r.width === 0 || r.height === 0) return;
      if (r.right > rightLimit) {
        const sp = Math.round(r.right - rightLimit);
        maxRight = Math.max(maxRight, sp);
        violations.push(`${el.id}:right+${sp}px`);
      }
      if (r.bottom > bottomLimit) {
        const sp = Math.round(r.bottom - bottomLimit);
        maxBottom = Math.max(maxBottom, sp);
        violations.push(`${el.id}:bottom+${sp}px`);
      }
      if (r.bottom > 840 && r.right > tiktokRailX) {
        tiktokRailSpill = Math.max(tiktokRailSpill, Math.round(r.right - tiktokRailX));
      }
    });

    const rig = document.getElementById('cameraRig');
    const rigRect = rig.getBoundingClientRect();
    if (rigRect.right > rightLimit + 24) {
      const sp = Math.round(rigRect.right - (rightLimit + 24));
      maxRight = Math.max(maxRight, sp);
      violations.push(`cameraRig:right+${sp}px`);
    }

    const stageEl = document.getElementById('stageContent');
    const stageRect = stageEl.getBoundingClientRect();
    const wrap = stageEl.firstElementChild;
    let stageFillRatio = 0.65;
    let heroHeightPx = 0;

    stageEl.querySelectorAll('img').forEach(im => {
      const st = getComputedStyle(im);
      if (st.display === 'none' || st.visibility === 'hidden') return;
      if (im.complete && im.naturalWidth === 0) {
        brokenImages += 1;
        violations.push(`brokenImage:${im.getAttribute('src') || 'empty'}`);
      }
    });

    if (wrap) {
      const wrapRect = wrap.getBoundingClientRect();
      const vOver = Math.round(wrapRect.bottom - (stageRect.bottom + 8));
      const hOver = Math.round(wrapRect.right - (stageRect.right + 12));
      if (vOver > 0) {
        maxStageOverflow = Math.max(maxStageOverflow, vOver);
        violations.push(`stageContent:bottom+${vOver}px`);
      }
      if (hOver > 0) {
        maxStageOverflow = Math.max(maxStageOverflow, hOver);
        violations.push(`stageContent:right+${hOver}px`);
      }
      const posCheck = stageEl.querySelectorAll('.clip-card, .rubber-stamp, .hanging-tag-wrap, .callout-pill');
      posCheck.forEach(el => {
        const st = getComputedStyle(el);
        if (st.display === 'none' || st.visibility === 'hidden' || Number(st.opacity) < 0.05) return;
        const r = el.getBoundingClientRect();
        if (r.width < 4 || r.height < 4) return;
        const ovR = Math.round(r.right - (stageRect.right + 14));
        if (ovR > 0) {
          maxStageOverflow = Math.max(maxStageOverflow, ovR);
          violations.push(`absChild:right+${ovR}px`);
        }
        if (r.bottom > 840 && r.right > tiktokRailX) {
          tiktokRailSpill = Math.max(tiktokRailSpill, Math.round(r.right - tiktokRailX));
        }
      });

      const kids = Array.from(wrap.children).filter(el => !el.classList.contains('rubber-stamp') && !el.classList.contains('hanging-tag-wrap') && el.getBoundingClientRect().height > 2);
      if (kids.length) {
        const minTop = Math.min(...kids.map(k => k.getBoundingClientRect().top));
        const maxBot = Math.max(...kids.map(k => k.getBoundingClientRect().bottom));
        stageFillRatio = Number(clamp((maxBot - minTop) / Math.max(1, stageRect.height), 0, 1).toFixed(2));
        kids.forEach(k => {
          const kr = k.getBoundingClientRect();
          if (kr.bottom > 840 && kr.right > tiktokRailX) {
            tiktokRailSpill = Math.max(tiktokRailSpill, Math.round(kr.right - tiktokRailX));
          }
        });
      }

      // Measure true visual/plate focal heroes OR monumental headlines (>=64px fontSize), not plain body text
      const visualHeroes = stageEl.querySelectorAll(
        '.cutout-img, .anim-prop-svg, .art-frame, .arch-card, .printer-paper, .loupe-stage, .map3d-viewport, .spatial-board-viewport, .statement-card, .match-cut-card, .resurface-card, .quote-block, .chat-shell, .search-result-card, .kinetic-stage, .clip-card, .closer-action-box'
      );
      visualHeroes.forEach(fn => {
        const r = fn.getBoundingClientRect();
        if (r.width > 24 && r.height > 24) heroHeightPx = Math.max(heroHeightPx, Math.round(r.height));
      });
      stageEl.querySelectorAll('.rich-hl, .masthead-hl').forEach(hl => {
        const fs = parseFloat(getComputedStyle(hl).fontSize || '0');
        const r = hl.getBoundingClientRect();
        if (fs >= 60 && r.height > 24) heroHeightPx = Math.max(heroHeightPx, Math.round(r.height));
      });
      if (heroHeightPx === 0 && kids.length) {
        heroHeightPx = Math.round(Math.max(...kids.map(k => k.getBoundingClientRect().height)));
      }
    }

    const ctx = STATE && STATE._lastRenderCtx;
    if (ctx && STATE.mode === 'video') {
      const expectStamp = (ctx.sc.stamp && ctx.lt >= ctx.ev.stamp_at)
        || getBeats(ctx.ev, 'stamp').some(b => (b.label || b.text) && ctx.lt >= Number(b.at_s || 0));
      if (expectStamp && !stageEl.querySelector('.rubber-stamp')) {
        missingBeatStamps += 1;
        violations.push(`missingStamp:scene${ctx.idx + 1}`);
      }
    }

    // Expanded Universal Text, Caption & Prop/Card Collision Audit (v15.0)
    const blocks = Array.from(document.querySelectorAll(
      '#stageContent .sc-kicker-row, #stageContent .sc-title, #stageContent .rich-hl, #stageContent .masthead-hl, #stageContent .thesis-ribbon, #stageContent .sc-sub, #stageContent .sc-source, #stageContent .hanging-tag-wrap, #captionLine'
    )).filter(el => {
      const st = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      return st.display !== 'none' && st.visibility !== 'hidden' && Number(st.opacity) > 0.15 && r.width > 4 && r.height > 4;
    });
    for (let i = 0; i < blocks.length; i++) {
      const a = blocks[i].getBoundingClientRect();
      for (let j = i + 1; j < blocks.length; j++) {
        if (blocks[i].contains(blocks[j]) || blocks[j].contains(blocks[i])) continue;
        const b = blocks[j].getBoundingClientRect();
        const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left);
        const oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
        if (ox > 14 && oy > 10) {
          textCollisions += 1;
          violations.push(`textCollision:${blocks[i].id || blocks[i].className}x${blocks[j].id || blocks[j].className}`);
        }
      }
    }
    // Check #captionLine never collides with primary stage cards/visuals
    const capEl = document.getElementById('captionLine');
    if (capEl && getComputedStyle(capEl).display !== 'none') {
      const cr = capEl.getBoundingClientRect();
      if (cr.width > 10 && cr.height > 10) {
        stageEl.querySelectorAll('.arch-card, .printer-paper, .map3d-viewport, .loupe-stage, .chat-shell, .search-result-card').forEach(card => {
          const r = card.getBoundingClientRect();
          const ox = Math.min(cr.right, r.right) - Math.max(cr.left, r.left);
          const oy = Math.min(cr.bottom, r.bottom) - Math.max(cr.top, r.top);
          if (ox > 16 && oy > 10) {
            textCollisions += 1;
            violations.push(`captionCardCollision:${card.className}`);
          }
        });
      }
    }

    // Multi-element WCAG Contrast Audit + screen-space boxes for Python pixel-sampled contrast (bg_image AND art_image)
    const rootEl = document.getElementById('root');
    const inVp = document.getElementById('stageViewport');
    const activeThemeHost = (inVp && inVp.className.includes('theme-')) ? inVp : rootEl;
    const rootBg = getComputedStyle(activeThemeHost).backgroundColor && getComputedStyle(activeThemeHost).backgroundColor !== 'rgba(0, 0, 0, 0)'
      ? getComputedStyle(activeThemeHost).backgroundColor
      : getComputedStyle(rootEl).backgroundColor;
    const hasPhotoBg = getComputedStyle(document.getElementById('bgPhoto')).display !== 'none';
    const hasArtImg = Boolean(stageEl.querySelector('.art-img, .cutout-img'));
    const contrastEls = Array.from(document.querySelectorAll(
      '#stageContent .rich-hl, #stageContent .masthead-hl, #stageContent .sc-title, #stageContent .kinetic-line, #stageContent .match-cut-card, #stageContent .sc-sub, #stageContent .chat-bubble, #stageContent .dm-keyword-box, #stageContent .swiss-cta-btn, #stageContent .printer-row'
    ));
    let contrastRatio = 10.0;
    let minContrast = 21.0;
    let checkedAny = false;
    const headlineBoxes = [];
    const parseRGBA = (s) => {
      const m = String(s || '').match(/rgba?\(\s*([\d.]+)\s*,\s*([\d.]+)\s*,\s*([\d.]+)(?:\s*,\s*([\d.]+))?\s*\)/i);
      if (!m) return null;
      return [Number(m[1]), Number(m[2]), Number(m[3]), m[4] == null ? 1.0 : Number(m[4])];
    };
    const blendOver = (fgStr, bgStr) => {
      const f = parseRGBA(fgStr), b = parseRGBA(bgStr);
      if (!f) return bgStr;
      if (!b || f[3] >= 0.99) return `rgb(${Math.round(f[0])}, ${Math.round(f[1])}, ${Math.round(f[2])})`;
      const a = clamp(f[3], 0, 1);
      return `rgb(${Math.round(f[0] * a + b[0] * (1 - a))}, ${Math.round(f[1] * a + b[1] * (1 - a))}, ${Math.round(f[2] * a + b[2] * (1 - a))})`;
    };
    contrastEls.forEach((el, ci) => {
      const hcs = getComputedStyle(el);
      if (hcs.display === 'none' || hcs.visibility === 'hidden' || Number(hcs.opacity) < 0.08) return;
      const r = el.getBoundingClientRect();
      if (r.width < 10 || r.height < 10) return;
      const cardAncestor = el.closest('.arch-card, .sb-node, .resurface-card, .printer-paper, .dm-keyword-box, .swiss-cta-btn, .closer-action-box');
      let baseBg = hasPhotoBg && !cardAncestor ? 'rgb(16, 22, 34)' : rootBg;
      if (cardAncestor) {
        const cBg = getComputedStyle(cardAncestor).backgroundColor;
        const cRgba = parseRGBA(cBg);
        if (cRgba && cRgba[3] > 0.01) baseBg = blendOver(cBg, rootBg);
      }
      let localBg = baseBg;
      const eRgba = parseRGBA(hcs.backgroundColor);
      if (eRgba && eRgba[3] > 0.01) {
        localBg = blendOver(hcs.backgroundColor, baseBg);
      }
      const ratio = computeContrastRatio(hcs.color, localBg);
      if (ci === 0) contrastRatio = ratio;
      minContrast = Math.min(minContrast, ratio);
      checkedAny = true;
      if (headlineBoxes.length < 12) {
        headlineBoxes.push({
          x: Math.max(0, Math.round(r.left)),
          y: Math.max(0, Math.round(r.top)),
          w: Math.round(r.width),
          h: Math.round(r.height),
          fg: parseRGB(hcs.color) || [22, 31, 48],
          over_photo: Boolean((hasPhotoBg || hasArtImg) && !cardAncestor),
        });
      }
    });
    if (!checkedAny) minContrast = contrastRatio;

    return {
      max_hud_spill_px: Math.max(maxRight, maxBottom),
      max_stage_overflow_px: maxStageOverflow,
      text_collisions: textCollisions,
      missing_beat_stamps: missingBeatStamps,
      broken_images: brokenImages,
      tiktok_rail_spill_px: tiktokRailSpill,
      right_deadzone_spill_px: maxRight,
      bottom_deadzone_spill_px: maxBottom,
      contrast_ratio: contrastRatio,
      min_contrast_ratio: Number(minContrast.toFixed(2)),
      stage_fill_ratio: stageFillRatio,
      hero_height_px: heroHeightPx,
      has_photo_bg: hasPhotoBg,
      headline_boxes: headlineBoxes,
      dof_active: Boolean(ctx && ctx.dofAmt > 0.08),
      violations,
    };
  };

  window.__EB = {
    clamp, easeOut, easeInOut, smoothstep, spring, step12, esc, smartTypo, escTypo, safeColor, iconSVG,
    resolveThemeKey, resolvePreset, isDarkTheme, getAccentColor, getAnnotationStyle,
    getBeats, getActiveBeats,
    buildRichHeadlineHTML, buildTrackMatteLinesHTML, sceneExitFactor,
    renderRoughHighlightSVG, renderCurvedArrowSVG, renderHangingTagHTML,
    renderKickerHTML, renderCalloutPinSVG, renderStampHTML, renderInkAnnotationsHTML, renderArtStageHTML,
    _resolveArtVideoFrame,
    buildSceneHTML: () => '',
  };
})();
