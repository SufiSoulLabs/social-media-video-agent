/* Exhibit B Apex Studio v8.0 — Core Stage, 3-Plane Parallax Camera, Isolated Transitions & Full-Stage DOM Auditor */
(() => {
  'use strict';

  let STATE = null;
  let LAST_SCENE_IDX = -1;
  let OUTGOING_SNAP = null;
  const IMG_PRELOAD = [];

  const THEME_VARS = [
    '--bg', '--surface', '--alt', '--ink', '--muted', '--accent', '--accent-fg',
    '--ochre', '--teal', '--coral', '--border', '--grid', '--hi-marker',
    '--shadow-soft', '--shadow-lifted',
  ];

  const MOTES = Array.from({ length: 24 }, (_, i) => ({
    x: 0.08 + ((i * 0.37) % 0.84),
    y: 0.08 + ((i * 0.53) % 0.84),
    spd: 12 + (i % 5) * 6,
    r: 1.8 + (i % 3) * 1.1,
  }));

  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function easeOut(x) { const c = clamp(x, 0, 1); return 1 - Math.pow(1 - c, 3); }
  function easeInOut(x) { const c = clamp(x, 0, 1); return c < 0.5 ? 4 * c * c * c : 1 - Math.pow(-2 * c + 2, 3) / 2; }

  function spring(t, stiffness = 195, damping = 19.5) {
    if (t <= 0) return 0;
    if (t >= 0.9) return 1;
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
      .replace(/"/g, '&quot;');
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

  function isDarkTheme(tkey, hasBgPhoto) {
    return Boolean(hasBgPhoto || tkey === 'noir' || tkey === 'blueprint');
  }

  function getAccentColor(tkey, preset, override) {
    if (override) return override;
    if (tkey === 'noir') return '#F2C56B';
    if (tkey === 'blueprint') return '#38BDF8';
    if (tkey === 'poster' || preset === 'apple_editorial') return '#1D4ED8';
    if (preset === 'terminal_noir') return '#9A3412';
    if (preset === 'cartography') return '#B83227';
    if (preset === 'archive_sepia') return '#1B5E3F';
    if (preset === 'forensic_mint') return '#0B7A6E';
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
    const parts = String(text || '').split('*');
    const hiProg = easeOut((vt - hiDelay) / 0.34);
    const strike = Boolean(opts.strike);
    const circle = Boolean(opts.circle);
    const handDrawn = String(opts.annotationStyle || (STATE && STATE.plan && STATE.plan.annotation_style) || 'ruled').toLowerCase() === 'hand_drawn';
    let out = '';
    for (let i = 0; i < parts.length; i++) {
      const seg = parts[i];
      if (!seg) continue;
      if (i % 2 === 1) {
        const bgW = (hiProg * 104).toFixed(1);
        const colStyle = (hiProg > 0.22 && !strike) ? 'color:var(--accent);' : '';
        let deco = '';
        if (!strike && !circle && hiProg > 0.03) {
          deco = `<span class="hl-bg" style="width:${bgW}%;"></span>`;
        } else if (strike && hiProg > 0.03) {
          if (handDrawn) {
            const dash = 300;
            const off = (dash * (1 - hiProg)).toFixed(1);
            deco = `<svg viewBox="0 0 260 40" preserveAspectRatio="none" style="position:absolute;left:-6px;right:-6px;top:34%;width:calc(100% + 12px);height:36%;pointer-events:none;overflow:visible;">
              <path d="M 2 24 Q 130 14 258 14" fill="none" stroke="#C62828" stroke-width="7" stroke-linecap="round" stroke-dasharray="${dash}" stroke-dashoffset="${off}" />
            </svg>`;
          } else {
            deco = `<span class="ruled-strike" style="width:${(hiProg * 108).toFixed(1)}%;"></span>`;
          }
        } else if (circle && hiProg > 0.03) {
          if (handDrawn) {
            const dash = 720;
            const off = (dash * (1 - hiProg)).toFixed(1);
            deco = `<svg viewBox="0 0 280 96" preserveAspectRatio="none" style="position:absolute;left:-14px;top:-8px;width:calc(100% + 28px);height:calc(100% + 16px);pointer-events:none;overflow:visible;">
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

  function buildTrackMatteLinesHTML(text, vt, hiDelay, opts = {}) {
    const raw = String(text || '').trim();
    if (!raw) return '';
    // Keep Scene 0 Frame 0 100% settled for instant muted scroll-stop; stagger subsequent scenes cleanly
    const instant = Boolean(opts.instant);
    const maxChars = Number(opts.maxLineChars || 26);
    const words = raw.split(/\s+/);
    const lines = [];
    let cur = '';
    for (const w of words) {
      const plainCur = cur.replace(/\*/g, '');
      const plainW = w.replace(/\*/g, '');
      if (cur && (plainCur.length + 1 + plainW.length) > maxChars) {
        lines.push(cur);
        cur = w;
      } else {
        cur = cur ? `${cur} ${w}` : w;
      }
    }
    if (cur) lines.push(cur);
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
      const sp = instant ? 1 : spring(vt - li * 0.11, 215, 20);
      const dyPct = (1 - Math.min(1.04, sp)) * 108;
      const op = instant ? 1 : clamp(sp * 1.6, 0, 1);
      const inner = buildRichHeadlineHTML(ln, vt, hiDelay, opts);
      return `<span class="tm-clip"><span class="tm-line" style="transform:translate3d(0,${dyPct.toFixed(1)}%,0);opacity:${op.toFixed(2)};">${inner}</span></span>`;
    }).join('');
  }

  function step12(t) {
    const cad = String((STATE && STATE.plan && STATE.plan.motion_cadence) || 'editorial_twos').toLowerCase();
    return cad === 'smooth' ? t : (Math.floor(Math.max(0, t) * 12) / 12);
  }

  function sceneExitFactor(lt, dur, isLastScene) {
    if (isLastScene || dur < 1.2) return 0;
    const rem = dur - lt;
    if (rem >= 0.16) return 0;
    return easeInOut(clamp((0.16 - rem) / 0.16, 0, 1));
  }

  function renderRoughHighlightSVG(prog, color = 'rgba(242, 197, 107, 0.54)') {
    const cad = String((STATE && STATE.plan && STATE.plan.motion_cadence) || 'editorial_twos').toLowerCase();
    const rawP = clamp(prog, 0, 1);
    const p = cad === 'smooth' ? rawP : Math.min(1, Math.floor(rawP * 12) / 12);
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
    const dash = 700;
    const off = (dash * (1 - p)).toFixed(1);
    const ang = Math.atan2(y2 - cy, x2 - cx);
    const ah = 16;
    const ax1 = (x2 - ah * Math.cos(ang - 0.5)).toFixed(1);
    const ay1 = (y2 - ah * Math.sin(ang - 0.5)).toFixed(1);
    const ax2 = (x2 - ah * Math.cos(ang + 0.5)).toFixed(1);
    const ay2 = (y2 - ah * Math.sin(ang + 0.5)).toFixed(1);
    return `<svg viewBox="0 0 ${vw} ${vh}" style="position:absolute;inset:0;width:100%;height:100%;pointer-events:none;overflow:visible;">
      <path d="M ${x1} ${y1} Q ${cx} ${cy} ${x2} ${y2}" fill="none" stroke="${color}" stroke-width="4.5" stroke-linecap="round" stroke-dasharray="14 9" stroke-dashoffset="${off}" opacity="${clamp(p * 1.4, 0, 0.95).toFixed(2)}" />
      ${p > 0.78 ? `<polygon points="${x2},${y2} ${ax1},${ay1} ${ax2},${ay2}" fill="${color}" />` : ''}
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
    const tgt = Array.isArray(pin.target) && pin.target.length >= 2 ? pin.target : null;
    const box = Array.isArray(pin.box) && pin.box.length >= 2 ? pin.box : null;
    const px = clamp(Number(tgt ? tgt[0] : (pin.x ?? 0.5)), 0.14, 0.86) * 100;
    const py = clamp(Number(tgt ? tgt[1] : (pin.y ?? 0.5)), 0.16, 0.84) * 100;
    const goRight = box ? (Number(box[0]) * 100 >= px) : (pin.side ? pin.side === 'right' : (px <= 66));
    // Anchor line endpoint strictly to the badge border edge so the leader NEVER pierces its own pill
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
          <circle cx="${(px * vw / 100).toFixed(1)}" cy="${(py * vh / 100).toFixed(1)}" r="${pulseR.toFixed(1)}" fill="none" stroke="${accent}" stroke-width="3" opacity="0.82" />
          <circle cx="${(px * vw / 100).toFixed(1)}" cy="${(py * vh / 100).toFixed(1)}" r="6.5" fill="${accent}" stroke="#FFFFFF" stroke-width="2.5" />
          <line x1="${(px * vw / 100).toFixed(1)}" y1="${(py * vh / 100).toFixed(1)}" x2="${(lx * vw / 100).toFixed(1)}" y2="${(ly * vh / 100).toFixed(1)}" stroke="${accent}" stroke-width="3" stroke-linecap="round" />
        </svg>
        ${p > 0.55 && lbl ? `<div class="callout-pill" style="position:absolute;${tagPosStyle}top:${ey.toFixed(1)}%;transform:translateY(-50%);background:rgba(16,23,36,0.95);color:#F7F3EA;border:2px solid ${accent};border-radius:8px;padding:7px 14px;font-family:'IBM Plex Mono',monospace;font-size:16px;font-weight:700;letter-spacing:0.09em;white-space:nowrap;box-shadow:0 8px 20px rgba(0,0,0,0.32);">${esc(lbl)}</div>` : ''}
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
      const dy = (1 - Math.min(1, sp)) * -26;
      const settledCls = dt > 0.36 ? ' settled' : '';
      return `<div class="rubber-stamp depth-front${settledCls}" style="${st.pos}transform:translateY(${dy.toFixed(1)}px) rotate(-8.5deg) scale(${scale.toFixed(3)});">${esc(st.text)}</div>`;
    }).join('');
  }

  function renderArtStageHTML(idx, sc, meta, lt, ev, assets, accent, boxH = 446, beatXray = null, beatPins = []) {
    const cutSrc = assets[`cutout:${idx}`];
    const artSrc = assets[`art:${idx}`];
    const xrSrc = assets[`xray:${idx}`];
    if (!cutSrc && !artSrc) return '';

    const lt12 = step12(lt);
    const bob = Math.sin(lt12 * 2.1) * 4.2;
    const tilt = Math.sin(lt12 * 5.4) * 0.36;
    const xrayOn = Boolean(sc.xray || beatXray);
    const xrayStart = beatXray ? Number(beatXray.at_s) : (ev.xray_at ?? meta.dur * 0.34);
    const xrayP = xrayOn ? easeOut((lt - xrayStart) / 0.72) : 0;

    const allPins = [];
    if (sc.callout_pin) allPins.push({ pin: sc.callout_pin, startAt: 0.32 });
    (beatPins || []).forEach(bp => {
      if (lt >= Number(bp.at_s || 0)) allPins.push({ pin: bp, startAt: Number(bp.at_s || 0) });
    });

    if (cutSrc) {
      const scGrow = 0.96 + 0.062 * clamp(lt / Math.max(meta.dur, 0.1), 0, 1);
      const xrClip = `inset(0 ${(100 - xrayP * 100).toFixed(2)}% 0 0)`;
      return `
        <div class="cutout-stage depth-front" style="height:${boxH}px;transform:translate3d(0,${bob.toFixed(2)}px,0) rotate(${tilt.toFixed(2)}deg);">
          <div style="position:relative;display:inline-flex;align-items:center;justify-content:center;transform:scale(${scGrow.toFixed(4)});">
            <img class="cutout-img" src="${cutSrc}" style="max-height:${boxH - 22}px;" />
            ${xrayOn && xrSrc && xrayP > 0.01 ? `<img class="cutout-img" src="${xrSrc}" style="position:absolute;inset:0;max-height:${boxH - 22}px;clip-path:${xrClip};filter:none;" />` : ''}
            ${xrayOn && xrayP > 0.02 && xrayP < 0.99 ? `<div class="xray-laser" style="left:${(xrayP * 100).toFixed(2)}%;"></div>` : ''}
          </div>
          ${allPins.map(p => renderCalloutPinSVG(p.pin, lt, accent, p.startAt, 824, boxH)).join('')}
        </div>`;
    }

    const zoom = 1.0 + 0.065 * clamp(lt / Math.max(meta.dur, 0.1), 0, 1);
    const xrClip = `inset(0 ${(100 - xrayP * 100).toFixed(2)}% 0 0)`;
    return `
      <div class="art-frame depth-mid" style="height:${boxH}px;transform:translate3d(0,${bob.toFixed(2)}px,0);">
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
      lineEl.innerHTML = '';
      return;
    }
    const chunks = STATE.audio.chunks || [];
    const sStart = meta ? Number(meta.start || 0) : 0;
    const sEnd = meta ? Number(meta.end || 9999) : 9999;
    // Clamp captions strictly to active scene boundaries so next-scene words never bleed before a cut
    const ch = chunks.find(c =>
      t >= c.start - 0.015 && t <= c.end + 0.05
      && c.start >= sStart - 0.02 && c.start < sEnd - 0.015
    );
    if (!ch) {
      lineEl.innerHTML = '';
      return;
    }
    const style = String(STATE.plan.caption_style || 'newsreader_box').toLowerCase();
    lineEl.className = `style-${style}`;
    const ws = ch.words || [];
    const actI = ws.findIndex(w => t >= w.start - 0.01 && t <= w.end + 0.025);
    lineEl.innerHTML = ws.map((w, wi) => {
      const cls = wi === actI ? 'active' : ((actI === -1 || wi < actI) ? 'spoken' : '');
      const numCls = /\d/.test(String(w.word || '')) ? ' num' : '';
      return `<span class="cap-word${numCls} ${cls}">${esc(w.word)}</span>`;
    }).join('');

    const cacheKey = `${style}:${ch.text || ws.map(w => w.word).join(' ')}`;
    if (CAP_SIZE_CACHE.has(cacheKey)) {
      const cachedSz = CAP_SIZE_CACHE.get(cacheKey);
      lineEl.style.fontSize = cachedSz ? `${cachedSz}px` : '';
    } else {
      lineEl.style.fontSize = '';
      let curSize = parseFloat(getComputedStyle(lineEl).fontSize) || 38;
      let changed = false;
      while (curSize > 22 && lineEl.scrollWidth > 780) {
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

  function synthesizeOutgoingSnapshot(prevIdx) {
    const plan = STATE.plan;
    const metas = STATE.audio.scenes;
    if (prevIdx < 0 || prevIdx >= metas.length) return null;
    const meta = metas[prevIdx];
    const sc = plan.scenes[prevIdx];
    const ev = (STATE.audio.events || [])[prevIdx] || { hi_delay: 0.24, stamp_at: meta.dur * 0.46, redact_at: meta.dur * 0.42, reveal_at: 0, xray_at: meta.dur * 0.34, beats: [] };
    const defaultTkey = resolveThemeKey(plan.theme || 'paper');
    const tkey = resolveThemeKey(sc.theme || defaultTkey);
    const preset = String(plan.preset || 'exhibit_b').toLowerCase();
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
    const ltEnd = Math.max(0, meta.dur - 0.01);
    const beatStamps = getBeats(ev, 'stamp');
    const stampsHtml = renderStampHTML(sc, ltEnd, ev, beatStamps);
    const html = window.__EB.buildSceneHTML(prevIdx, sc, meta, ltEnd, ev, plan, STATE.assets, tkey, accent) + stampsHtml;
    return {
      html,
      transform: '',
      darkHud,
      bgPhotoDisplay: bgSrc ? 'block' : 'none',
      bgPhotoImg: bgSrc ? `url("${bgSrc}")` : '',
      bgPhotoTransform: bgSrc ? 'scale(1.065)' : '',
      vars,
    };
  }

  const FIT_CACHE = new Map();

  function applyTransition(idx, lt, scCur, samePol) {
    const outEl = document.getElementById('outgoingLayer');
    const outBg = document.getElementById('outgoingBg');
    const outBgPhoto = document.getElementById('outgoingBgPhoto');
    const outContent = document.getElementById('outgoingContent');
    const inEl = document.getElementById('stageViewport');
    const ovEl = document.getElementById('transitionOverlay');
    const brEl = document.getElementById('bridgePropLayer');
    let kind = String(scCur.transition || (scCur.twist ? 'slash' : 'zoom_cut')).toLowerCase();
    // Never cross-dissolve opposite light<->dark polarities into washed-out mid-gray
    if (!samePol && (kind === 'dissolve' || kind === 'push')) {
      kind = 'slash';
    }
    const dur = kind === 'object_carry' ? 0.26 : ((kind === 'carry' || kind === 'zoom_through') ? 0.24 : 0.20);

    if (idx <= 0 || lt >= dur || STATE.mode !== 'video') {
      outEl.style.display = 'none';
      ovEl.style.display = 'none';
      if (brEl) { brEl.style.display = 'none'; brEl.innerHTML = ''; }
      inEl.classList.remove('opaque-wipe');
      inEl.style.transform = '';
      inEl.style.opacity = '1';
      inEl.style.filter = '';
      inEl.style.clipPath = '';
      return;
    }

    // Pure-function seek determinism: always ensure outgoing matches idx - 1 regardless of seek order!
    if (!OUTGOING_SNAP || OUTGOING_SNAP_IDX !== idx - 1) {
      OUTGOING_SNAP = synthesizeOutgoingSnapshot(idx - 1);
      OUTGOING_SNAP_IDX = idx - 1;
    }
    if (!OUTGOING_SNAP) return;

    const rawP = clamp(lt / dur, 0, 1);
    const p = easeOut(rawP);
    const p4 = rawP < 0.5 ? 8 * Math.pow(rawP, 4) : 1 - Math.pow(-2 * rawP + 2, 4) / 2;

    for (const [k, v] of Object.entries(OUTGOING_SNAP.vars)) {
      outEl.style.setProperty(k, v);
    }
    outEl.classList.toggle('dark-hud', OUTGOING_SNAP.darkHud);
    outEl.style.display = 'block';
    outBg.style.display = samePol ? 'none' : 'block';
    if (!samePol && OUTGOING_SNAP.bgPhotoDisplay === 'block') {
      outBgPhoto.style.display = 'block';
      outBgPhoto.style.backgroundImage = OUTGOING_SNAP.bgPhotoImg;
      outBgPhoto.style.transform = OUTGOING_SNAP.bgPhotoTransform;
    } else {
      outBgPhoto.style.display = 'none';
    }
    outContent.innerHTML = OUTGOING_SNAP.html;
    outContent.style.transform = OUTGOING_SNAP.transform;
    inEl.classList.remove('opaque-wipe');
    if (brEl) { brEl.style.display = 'none'; brEl.innerHTML = ''; }

    if (kind === 'object_carry') {
      // Shared-Object Polarity Morph: wipe background cleanly underneath while hero cutout stays anchored/glides!
      const sharedCut = STATE.assets[`cutout:${idx}`] || STATE.assets[`cutout:${idx - 1}`];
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
        const liftScale = 1.0 + Math.sin(rawP * Math.PI) * 0.055;
        const liftY = -Math.sin(rawP * Math.PI) * 14;
        brEl.style.display = 'flex';
        brEl.innerHTML = `<div class="bridge-prop-inner" style="transform:translate3d(0,${liftY.toFixed(1)}px,0) scale(${liftScale.toFixed(4)});">
          <img class="cutout-img" src="${sharedCut}" style="max-height:434px;filter:drop-shadow(0 24px 32px rgba(10,16,28,0.34));" />
        </div>`;
      }
    } else if (kind === 'carry') {
      // Midpoint momentum handoff (zero dual-text overlap)
      if (rawP < 0.45) {
        const op = easeInOut(rawP / 0.45);
        outEl.style.opacity = (1 - op * 0.25).toFixed(3);
        outEl.style.transform = `translate3d(${(-140 * op).toFixed(1)}px,0,0) scale(${(1 - 0.05 * op).toFixed(4)})`;
        inEl.style.opacity = '0';
      } else {
        const ip = easeOut((rawP - 0.45) / 0.55);
        outEl.style.opacity = '0';
        inEl.style.opacity = '1';
        inEl.style.transform = `translate3d(${(140 * (1 - ip)).toFixed(1)}px,0,0) scale(${(0.95 + 0.05 * ip).toFixed(4)})`;
      }
      inEl.style.filter = '';
      inEl.style.clipPath = '';
      ovEl.style.display = 'none';
    } else if (kind === 'zoom_through') {
      // Clean Z-dive midpoint swap
      if (rawP < 0.45) {
        const op = easeInOut(rawP / 0.45);
        outEl.style.opacity = '1';
        outEl.style.transform = `scale(${(1 + 0.16 * op).toFixed(4)})`;
        inEl.style.opacity = '0';
      } else {
        const ip = easeOut((rawP - 0.45) / 0.55);
        outEl.style.opacity = '0';
        inEl.style.opacity = '1';
        inEl.style.transform = `scale(${(0.88 + 0.12 * ip).toFixed(4)})`;
      }
      inEl.style.filter = '';
      inEl.style.clipPath = '';
      ovEl.style.display = 'none';
    } else if (kind === 'dissolve') {
      outEl.style.transform = '';
      outEl.style.opacity = (1 - p).toFixed(3);
      inEl.style.transform = '';
      inEl.style.opacity = p.toFixed(3);
      inEl.style.filter = '';
      inEl.style.clipPath = '';
      ovEl.style.display = 'none';
    } else if (kind === 'slash') {
      outEl.style.opacity = p < 0.5 ? '1' : '0';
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
      inEl.style.opacity = '1';
      inEl.style.transform = '';
      inEl.style.filter = '';
      inEl.style.clipPath = `circle(${(p * 125).toFixed(1)}% at 45% 42%)`;
      ovEl.style.display = 'none';
    } else if (kind === 'zoom_cut') {
      // Crisp editorial whip-zoom midpoint swap (zero double-exposed dual-text mud!)
      if (rawP < 0.45) {
        const op = easeInOut(rawP / 0.45);
        outEl.style.opacity = '1';
        outEl.style.transform = `scale(${(1 + 0.08 * op).toFixed(4)})`;
        inEl.style.opacity = '0';
        inEl.style.transform = '';
      } else {
        const ip = easeOut((rawP - 0.45) / 0.55);
        outEl.style.opacity = '0';
        inEl.style.opacity = '1';
        inEl.style.transform = `scale(${(0.93 + 0.07 * ip).toFixed(4)})`;
      }
      inEl.style.filter = '';
      inEl.style.clipPath = '';
      ovEl.style.display = 'none';
    } else if (kind === 'page_flip') {
      outEl.style.opacity = p < 0.5 ? '1' : '0';
      outEl.style.transform = `perspective(1600px) rotateY(${(-p * 90).toFixed(1)}deg)`;
      inEl.style.opacity = p >= 0.5 ? '1' : '0';
      inEl.style.transform = `perspective(1600px) rotateY(${((1 - p) * 90).toFixed(1)}deg)`;
      inEl.style.filter = '';
      inEl.style.clipPath = '';
      ovEl.style.display = 'none';
    } else {
      // Opaque desk-slide with tight handoff (zero blank cotton-paper seam)
      inEl.classList.add('opaque-wipe');
      const shift = 940 * p4;
      outEl.style.opacity = '1';
      outEl.style.transform = `translate3d(${(-shift).toFixed(1)}px,0,0)`;
      inEl.style.opacity = '1';
      inEl.style.transform = `translate3d(${(940 - shift).toFixed(1)}px,0,0)`;
      inEl.style.filter = '';
      inEl.style.clipPath = '';
      ovEl.style.display = 'none';
    }
  }

  /* ==================== NON-DESTRUCTIVE AUTO-FIT OVERFLOW GUARD (MEMOIZED) ==================== */
  function autoFitStage(cacheKey = null) {
    const stageEl = document.getElementById('stageContent');
    const wrap = stageEl.firstElementChild;
    if (!wrap) return;
    if (cacheKey && FIT_CACHE.has(cacheKey)) {
      const cached = FIT_CACHE.get(cacheKey);
      wrap.style.zoom = cached < 0.999 ? cached.toFixed(4) : '';
      return;
    }
    wrap.style.zoom = '';
    const maxH = stageEl.clientHeight || 996;
    const needed = Math.max(stageEl.scrollHeight, wrap.scrollHeight);
    let ratio = 1.0;
    if (needed > maxH - 4) {
      ratio = clamp((maxH - 8) / needed, 0.74, 1.0);
      wrap.style.zoom = ratio.toFixed(4);
    }
    if (cacheKey) FIT_CACHE.set(cacheKey, ratio);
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
    FIT_CACHE.clear();

    IMG_PRELOAD.length = 0;
    Object.values(payload.assets || {}).forEach(uri => {
      if (typeof uri === 'string' && uri.length > 0) {
        const im = new Image();
        im.src = uri;
        IMG_PRELOAD.push(im);
      }
    });

    const root = document.getElementById('root');
    const preset = String(payload.plan.preset || 'exhibit_b').toLowerCase();
    root.dataset.preset = preset;

    const toothEl = document.getElementById('printTooth');
    if (toothEl && !toothEl.dataset.baked) {
      const tc = document.createElement('canvas');
      tc.width = 180; tc.height = 180;
      const tx = tc.getContext('2d');
      const timg = tx.createImageData(180, 180);
      const td = timg.data;
      const hashT = (n) => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
      for (let i = 0; i < td.length; i += 4) {
        const h = hashT(i * 0.17 + 9);
        const darkSpeck = h < 0.5;
        td[i] = darkSpeck ? 44 : 252;
        td[i + 1] = darkSpeck ? 38 : 248;
        td[i + 2] = darkSpeck ? 30 : 238;
        td[i + 3] = Math.floor(Math.abs(h - 0.5) * 44);
      }
      tx.putImageData(timg, 0, 0);
      toothEl.style.backgroundImage = `url(${tc.toDataURL('image/png')})`;
      toothEl.style.backgroundRepeat = 'repeat';
      toothEl.dataset.baked = '1';
    }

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
    return { ok: true, scenes: metas.length };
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
          <div style="font-family:'IBM Plex Mono',monospace;font-size:19px;letter-spacing:0.14em;color:#525B6B;opacity:${easeOut((dt - 0.35) / 0.3).toFixed(2)};">${esc(String(plan.brand_handle || '@EXHIBITB').toUpperCase())}</div>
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
    const preset = String(plan.preset || 'exhibit_b').toLowerCase();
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
    const trDur = trKind === 'object_carry' ? 0.26 : ((trKind === 'carry' || trKind === 'zoom_through') ? 0.24 : 0.20);
    const trRawP = (STATE.mode === 'video' && idx > 0 && lt < trDur) ? clamp(lt / trDur, 0, 1) : 1;
    const trEaseP = easeOut(trRawP);
    // Lock root theme/HUD/captions to outgoing scene until midpoint swap (eliminates 1-frame +0f color-inversion flash)
    const holdOutgoingVisual = STATE.mode === 'video' && idx > 0 && lt < trDur && (
      (trKind === 'slash' || trKind === 'page_flip' || trKind === 'object_carry')
        ? (trEaseP < 0.5)
        : ((trKind === 'zoom_cut' || trKind === 'carry' || trKind === 'zoom_through') ? (trRawP < 0.45) : false)
    );
    const effTkey = holdOutgoingVisual ? prevTkey : tkey;
    const effDarkHud = holdOutgoingVisual ? prevDarkHud : darkHud;
    const effAccent = holdOutgoingVisual ? prevAccent : accent;
    const effBgSrc = holdOutgoingVisual ? prevBgSrc : bgSrc;

    const szCls = (STATE.mode === 'video' && (STATE.safeZone === 'tiktok' || STATE.safeZone === 'universal')) ? ` sz-${STATE.safeZone}` : '';
    const root = document.getElementById('root');
    root.className = `preset-${preset} theme-${effTkey}${effDarkHud ? ' dark-hud' : ''}${szCls}${Number(STATE.stageX || 64) === 128 ? ' mode-centered' : ''}${STATE.mode === 'cover' ? ' mode-cover' : ''}${STATE.mode === 'carousel' ? ' mode-carousel' : ''}${STATE.mode === 'story' ? ' mode-story' : ''}`;
    root.style.setProperty('--accent', effAccent);

    const bgPhoto = document.getElementById('bgPhoto');
    if (effBgSrc) {
      bgPhoto.style.display = 'block';
      bgPhoto.style.backgroundImage = `url("${effBgSrc}")`;
      const bZoom = holdOutgoingVisual ? 1.065 : (1.0 + 0.065 * clamp(lt / Math.max(meta.dur, 0.1), 0, 1));
      bgPhoto.style.transform = `scale(${bZoom.toFixed(4)})`;
    } else {
      bgPhoto.style.display = 'none';
    }

    const toothEl = document.getElementById('printTooth');
    if (toothEl) {
      const boil12 = Math.floor(frameIdx / 2.5);
      toothEl.style.transform = `translate3d(${(boil12 * 29) % 180}px, ${(boil12 * 47) % 180}px, 0)`;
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
        const totalDur = Math.max(0.1, Number(STATE.audio.total || 0.1));
        const globalFrac = clamp(t / totalDur, 0, 1);
        const curAct = Math.min(nActs - 1, Math.floor((idx / Math.max(1, metas.length)) * nActs));
        for (let i = 0; i < nActs; i++) {
          const el = document.getElementById(`railFill_${i}`);
          const wrap = document.getElementById(`railWrap_${i}`);
          const segStart = i / nActs;
          const segEnd = (i + 1) / nActs;
          const frac = clamp((globalFrac - segStart) / (segEnd - segStart), 0, 1);
          if (el) el.style.width = `${(frac * 100).toFixed(2)}%`;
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
          el.style.width = `${(frac * 100).toFixed(2)}%`;
        }
      }
    }

    stageEl.innerHTML = window.__EB.buildSceneHTML(idx, sc, meta, lt, ev, plan, STATE.assets, tkey, accent);
    // Centralized stamp, beat-stamp & ep002 hanging_tag overlays across ALL 34 archetypes
    const beatStamps = getBeats(ev, 'stamp');
    const centralStamps = renderStampHTML(sc, lt, ev, beatStamps);
    const hangingHtml = sc.hanging_tag ? renderHangingTagHTML(sc.hanging_tag, lt, idx === 0) : '';
    if ((centralStamps || hangingHtml) && stageEl.firstElementChild) {
      stageEl.firstElementChild.insertAdjacentHTML('beforeend', centralStamps + hangingHtml);
    }
    const fitKey = STATE.mode === 'video' ? `${idx}:${STATE.safeZone}:${centralStamps ? 1 : 0}` : null;
    autoFitStage(fitKey);

    // Subtle speech-reactive micro-pulse on primary editorial accent rule
    if (voAmp > 0.05) {
      const ruleEl = stageEl.querySelector('.sc-rule');
      if (ruleEl) ruleEl.style.opacity = clamp(0.84 + voAmp * 0.16, 0.84, 1.0).toFixed(2);
    }

    // Multi-Keyframe 3-Plane 2.5D Parallax Camera Rig + Living Documentary Breathing Motion
    let zoom = 1.0, panX = 0, panY = 0;
    const prog = clamp(lt / Math.max(meta.dur, 0.1), 0, 1);
    if (STATE.mode === 'video') {
      const cam = String(sc.camera || 'auto').toLowerCase();
      if (cam === 'push_in') {
        zoom = 1.0 + 0.042 * prog;
      } else if (cam === 'pull_back') {
        zoom = 1.042 - 0.042 * prog;
      } else if (cam !== 'none') {
        // Subtle living camera drift prevents flat slide-deck freeze while keeping edges inside safe zone
        zoom = 1.0 + 0.028 * prog;
        panX = Math.sin(lt * 0.85 + idx * 1.1) * 4.5;
        panY = Math.cos(lt * 0.65 + idx * 0.7) * 3.0;
      }

      const camBeats = getBeats(ev, 'camera_focus').sort((a, b) => Number(a.at_s) - Number(b.at_s));
      let prevZ = zoom, prevX = panX, prevY = panY;
      for (const cb of camBeats) {
        if (lt < Number(cb.at_s)) break;
        const cp = easeInOut((lt - Number(cb.at_s)) / 0.55);
        const tz = clamp(Number(cb.zoom || 1.10), 1.0, 1.15);
        const tx = (0.5 - Number(cb.x ?? 0.5)) * 150;
        const ty = (0.5 - Number(cb.y ?? 0.5)) * 150;
        zoom = prevZ + (tz - prevZ) * cp;
        panX = prevX + (tx - prevX) * cp;
        panY = prevY + (ty - prevY) * cp;
        prevZ = zoom; prevX = panX; prevY = panY;
      }

      // Cinema Focus Optics: radial focus vignette + subtle shallow DOF on .depth-back during camera_focus zoom
      const camFocusAmt = clamp((zoom - 1.04) / 0.10, 0, 1);
      const fvEl = document.getElementById('focusVignette');
      if (fvEl) fvEl.style.opacity = (camFocusAmt * 0.82).toFixed(3);

      // Real 3-Plane 2.5D Parallax across .depth-back / .depth-mid / .depth-front elements
      const pxBase = Math.sin(lt * 0.95 + idx) * 3.2 + panX * 0.18;
      const pyBase = Math.cos(lt * 0.75 + idx) * 2.2 + panY * 0.18;
      stageEl.querySelectorAll('.depth-back, .depth-mid, .depth-front').forEach(el => {
        if (el.classList.contains('rubber-stamp') || el.classList.contains('callout-wrap')) return;
        const mult = el.classList.contains('depth-front') ? 1.45 : (el.classList.contains('depth-mid') ? 0.85 : 0.40);
        const curT = el.style.transform || '';
        el.style.transform = `${curT} translate3d(${(pxBase * mult).toFixed(2)}px, ${(pyBase * mult).toFixed(2)}px, 0)`.trim();
        if (camFocusAmt > 0.08 && el.classList.contains('depth-back')) {
          el.style.filter = `blur(${(camFocusAmt * 1.8).toFixed(2)}px)`;
        }
      });
    } else {
      const fvEl = document.getElementById('focusVignette');
      if (fvEl) fvEl.style.opacity = '0';
    }

    const bgGrid = document.getElementById('bgGrid');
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
    stageEl.style.transform = `translate3d(${panX.toFixed(2)}px, ${(panY + shakeY).toFixed(2)}px, 0) scale(${zoom.toFixed(4)})`;

    STATE._lastRenderCtx = { idx, sc, meta, lt, ev };

    applyTransition(idx, lt, sc, samePol);

    renderMotes(lt, effDarkHud && !effBgSrc, voAmp);
    if (holdOutgoingVisual || (STATE.mode === 'video' && idx > 0 && trKind === 'object_carry' && lt < trDur)) {
      document.getElementById('captionLine').innerHTML = '';
    } else {
      renderCaptions(t, meta);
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
    return { idx, lt };
  };

  window.__renderSpecial = function renderSpecial(kind, opts = {}) {
    const plan = STATE.plan;
    const defaultTkey = resolveThemeKey(opts.theme || plan.theme || 'paper');
    const preset = String(plan.preset || 'exhibit_b').toLowerCase();
    const accent = getAccentColor(defaultTkey, preset, plan.accent_color || null);
    const root = document.getElementById('root');
    const stageEl = document.getElementById('stageContent');
    const s0 = (plan.scenes || [])[0] || {};
    const bgSrc = STATE.assets['bg:0'];
    const firstCutKey = Object.keys(STATE.assets || {}).find(k => k.startsWith('cutout:'));
    const cutSrc = STATE.assets['cover:hero'] || STATE.assets['cutout:0'] || STATE.assets['art:0'] || (firstCutKey ? STATE.assets[firstCutKey] : '');
    const darkHud = isDarkTheme(defaultTkey, kind !== 'carousel_closer' && Boolean(bgSrc));

    root.className = `preset-${preset} theme-${defaultTkey}${darkHud ? ' dark-hud' : ''}${Number(STATE.stageX || 64) === 128 ? ' mode-centered' : ''}${STATE.mode === 'carousel' ? ' mode-carousel' : ''}${STATE.mode === 'story' ? ' mode-story' : ''}`;
    root.style.setProperty('--accent', accent);
    document.getElementById('outgoingLayer').style.display = 'none';
    document.getElementById('transitionOverlay').style.display = 'none';
    const endEl = document.getElementById('stampEndCard');
    if (endEl) endEl.style.display = 'none';
    stageEl.style.transform = '';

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
        const fb = fallback && normTag(fallback) !== seriesNorm ? fallback : '';
        return fb;
      }
      return cand;
    };

    if (kind === 'carousel_cover') {
      const headline = plan.cover_title || s0.headline || s0.title || plan.title || '';
      const kicker = dedupKicker(plan.cover_kicker, s0.kicker || 'EVIDENCE DOSSIER');
      const sub = (s0.subtext || (plan.social_metadata && plan.social_metadata.story_teaser) || 'Swipe through the verified numbers behind the story.').replace(/\s*[↑→]+\s*$/, '');
      stageEl.innerHTML = `<div class="sc-wrap carousel-cover-card">
        <div>
          ${kicker ? `<div class="sc-badge">${esc(kicker)}</div>` : ''}
          ${cutSrc ? `<div class="cutout-stage" style="height:390px;margin-bottom:16px;"><img class="cutout-img" src="${cutSrc}" style="max-height:372px;" /></div>` : ''}
          <div class="rich-hl" style="font-size:${cutSrc ? 76 : 96}px;">${buildRichHeadlineHTML(headline, 1.0, 0.0)}</div>
          <div class="sc-rule" style="width:220px;"></div>
          <div class="sc-sub" style="font-size:26px;margin-top:16px;">${esc(sub)}</div>
        </div>
        <div style="display:inline-flex;align-items:center;gap:12px;align-self:flex-start;padding:15px 28px;border-radius:999px;background:var(--accent);color:var(--accent-fg);font-family:'IBM Plex Mono',monospace;font-size:19px;font-weight:700;letter-spacing:0.12em;">
          <span>SWIPE FOR THE RECEIPT</span> ${iconSVG('arrow_right', 20)}
        </div>
      </div>`;
      const tot = Number(opts.totalSlides || 6);
      document.getElementById('carouselCounter').textContent = `01 / ${String(tot).padStart(2, '0')}`;
      // Hide redundant footer SWIPE cue on Slide 01 since the primary CTA pill is right above it
      document.getElementById('carouselCue').innerHTML = '';
    } else if (kind === 'carousel_resurface') {
      // Instagram 2026 Slide-2 Resurface Hook: independent scroll-stopper shown when IG re-serves Slide 2 to non-swipers
      const meta = plan.social_metadata || {};
      const scenes = plan.scenes || [];
      const shockSc = scenes.find(s => ['stat', 'big_stat', 'receipt_tear', 'thermal_print', 'dossier', 'receipt'].includes(String(s.type || '').toLowerCase())) || scenes[1] || s0;
      const shockNum = opts.shock_stat || meta.resurface_stat || (
        shockSc.value != null ? `${shockSc.prefix || ''}${shockSc.value}${shockSc.suffix || ''}` : (shockSc.total ? shockSc.total.value : '3×')
      );
      const shockHl = opts.headline || meta.resurface_headline || shockSc.label || shockSc.title || shockSc.headline || plan.title || 'The number hidden inside the fine print.';
      const shockSub = opts.subtext || meta.resurface_subtext || shockSc.subtext || 'Most people scroll past slide one without ever seeing what they actually pay for.';
      const srcNote = shockSc.source_note || '';
      stageEl.innerHTML = `<div class="sc-wrap">
        <div class="sc-badge">THE SMOKING GUN</div>
        <div class="resurface-card">
          <div style="font-family:'Instrument Serif',serif;font-size:132px;line-height:0.92;color:var(--accent);font-variant-numeric:tabular-nums;">${esc(String(shockNum))}</div>
          <div class="sc-rule" style="width:190px;margin:18px 0 18px;"></div>
          <div class="rich-hl" style="font-size:62px;line-height:1.06;">${buildRichHeadlineHTML(shockHl, 1.0, 0.0)}</div>
          <div class="sc-sub" style="font-size:25px;margin-top:16px;">${esc(shockSub)}</div>
          ${srcNote ? `<div class="sc-source" style="margin-top:18px;">SOURCE: ${esc(srcNote)}</div>` : ''}
        </div>
        <div style="display:inline-flex;align-items:center;gap:12px;align-self:flex-start;margin-top:24px;padding:14px 26px;border-radius:999px;background:var(--ink);color:#F7F3EA;font-family:'IBM Plex Mono',monospace;font-size:18px;font-weight:700;letter-spacing:0.12em;">
          <span>SWIPE FOR FULL PROOF</span> ${iconSVG('arrow_right', 19)}
        </div>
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
      const rawPersona = String(meta.carousel_cta || meta.send_persona || 'Send this dossier to someone who pays this every week.');
      const dmMatch = rawPersona.match(/DM:\s*['"]?(.+?)['"]?\s*$/i);
      const persona = dmMatch ? `Forward with one line: “${dmMatch[1]}”` : rawPersona;
      const dmKeyword = String(opts.dm_keyword || meta.dm_keyword || '').trim().toUpperCase();
      const dmMagnet = String(opts.dm_lead_magnet || meta.dm_lead_magnet || 'We will DM you the full verified breakdown & checklist.');
      stageEl.innerHTML = `<div class="sc-wrap carousel-closer-card">
        <div class="sc-badge">KEY TAKEAWAY</div>
        <div class="rich-hl" style="font-size:78px;line-height:1.02;">${buildRichHeadlineHTML('Save the *receipt*.', 1.0, 0.0)}<br/>Send it to one friend.</div>
        <div class="closer-action-box">
          <div style="font-family:'IBM Plex Mono',monospace;font-size:17px;letter-spacing:0.11em;color:var(--accent);margin-bottom:10px;">JOIN THE DISCUSSION</div>
          <div style="font-family:var(--display-font);font-size:40px;line-height:1.12;color:var(--ink);">${esc(takeaway)}</div>
          <div style="font-size:21px;color:var(--muted);margin-top:12px;line-height:1.38;">${esc(persona)}</div>
        </div>
        ${dmKeyword ? `
          <div class="dm-keyword-box">
            <div style="min-width:0;">
              <div style="font-family:'IBM Plex Mono',monospace;font-size:15px;letter-spacing:0.12em;color:#F2C56B;margin-bottom:4px;">INSTANT DM CHECKLIST</div>
              <div style="font-family:'Inter',sans-serif;font-size:20px;line-height:1.28;color:#F7F3EA;">${esc(dmMagnet)}</div>
            </div>
            <div class="dm-keyword-pill">COMMENT "${esc(dmKeyword)}"</div>
          </div>` : ''}
        <div style="display:flex;align-items:center;gap:18px;margin-top:8px;">
          <div style="padding:14px 26px;border-radius:14px;background:var(--accent);color:var(--accent-fg);font-family:'IBM Plex Mono',monospace;font-size:20px;font-weight:700;letter-spacing:0.1em;">FOLLOW ${esc(handle)}</div>
          <div style="font-family:'IBM Plex Mono',monospace;font-size:18px;color:var(--muted);letter-spacing:0.08em;">NEW DOSSIER DAILY</div>
        </div>
      </div>`;
      const tot = Number(opts.totalSlides || 6);
      document.getElementById('carouselCounter').textContent = `${String(tot).padStart(2, '0')} / ${String(tot).padStart(2, '0')}`;
      const cueEl = document.getElementById('carouselCue');
      cueEl.style.display = 'inline-flex';
      cueEl.style.alignItems = 'center';
      cueEl.style.gap = '8px';
      cueEl.innerHTML = dmKeyword ? `COMMENT "${esc(dmKeyword)}" ${iconSVG('check', 18)}` : `SAVE &amp; FOLLOW ${iconSVG('check', 18)}`;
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
      stageEl.innerHTML = `<div class="sc-wrap">
        ${kicker ? `<div class="sc-badge">${esc(kicker)}</div>` : ''}
        ${cutSrc ? `<div class="cutout-stage" style="height:460px;margin-bottom:20px;"><img class="cutout-img" src="${cutSrc}" style="max-height:438px;" /></div>` : ''}
        <div class="rich-hl" style="font-size:${cutSrc ? 78 : 96}px;">${buildRichHeadlineHTML(headline, 1.0, 0.0)}</div>
        <div class="sc-rule" style="width:220px;"></div>
        <div class="sc-sub" style="font-size:27px;margin-top:18px;">${esc(sub)}</div>
      </div>`;
    }
    autoFitStage();
    renderMotes(1.2, darkHud && !bgSrc, 0);
    return { ok: true, kind };
  };

  window.__auditSafeZone = function auditSafeZone() {
    const isNarrow = STATE && (STATE.safeZone === 'tiktok' || STATE.safeZone === 'universal') && Number(STATE.stageX || 64) !== 128;
    const rightLimit = Number(STATE.stageX || 64) === 128 ? 964 : (isNarrow ? 806 : 914);
    const bottomLimit = 1385;
    let maxRight = 0, maxBottom = 0, maxStageOverflow = 0, textCollisions = 0, missingBeatStamps = 0, tiktokRailSpill = 0;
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
      if (r.bottom > 840 && r.right > 780) {
        tiktokRailSpill = Math.max(tiktokRailSpill, Math.round(r.right - 780));
      }
    });

    const rig = document.getElementById('cameraRig');
    const rigRect = rig.getBoundingClientRect();
    if (rigRect.right > rightLimit) {
      const sp = Math.round(rigRect.right - rightLimit);
      maxRight = Math.max(maxRight, sp);
      violations.push(`cameraRig:right+${sp}px`);
    }

    const stageEl = document.getElementById('stageContent');
    const stageRect = stageEl.getBoundingClientRect();
    const wrap = stageEl.firstElementChild;
    let stageFillRatio = 0.65;
    let heroHeightPx = 320;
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
      // Measure real visual vertical fill & focal hero height of children inside centered wrap
      const kids = Array.from(wrap.children).filter(el => !el.classList.contains('rubber-stamp') && !el.classList.contains('hanging-tag-wrap') && el.getBoundingClientRect().height > 2);
      if (kids.length) {
        const minTop = Math.min(...kids.map(k => k.getBoundingClientRect().top));
        const maxBot = Math.max(...kids.map(k => k.getBoundingClientRect().bottom));
        stageFillRatio = Number(clamp((maxBot - minTop) / Math.max(1, stageRect.height), 0, 1).toFixed(2));
        heroHeightPx = Math.round(Math.max(...kids.map(k => k.getBoundingClientRect().height)));
        kids.forEach(k => {
          const kr = k.getBoundingClientRect();
          if (kr.bottom > 840 && kr.right > 812) {
            tiktokRailSpill = Math.max(tiktokRailSpill, Math.round(kr.right - 812));
          }
        });
      }
    }

    // Verify expected stamp / beat stamp actually exists in DOM when active
    const ctx = STATE && STATE._lastRenderCtx;
    if (ctx && STATE.mode === 'video') {
      const expectStamp = (ctx.sc.stamp && ctx.lt >= ctx.ev.stamp_at)
        || getBeats(ctx.ev, 'stamp').some(b => (b.label || b.text) && ctx.lt >= Number(b.at_s || 0));
      if (expectStamp && !stageEl.querySelector('.rubber-stamp')) {
        missingBeatStamps += 1;
        violations.push(`missingStamp:scene${ctx.idx + 1}`);
      }
    }

    // DOM Text-Over-Text Collision Audit on major headline/kicker/subtext/source blocks
    const blocks = Array.from(document.querySelectorAll('#stageContent .sc-kicker-row, #stageContent .sc-title, #stageContent .rich-hl, #stageContent .sc-sub, #stageContent .sc-source'))
      .filter(el => {
        const st = getComputedStyle(el);
        const r = el.getBoundingClientRect();
        return st.display !== 'none' && st.visibility !== 'hidden' && r.width > 4 && r.height > 4;
      });
    for (let i = 0; i < blocks.length; i++) {
      const a = blocks[i].getBoundingClientRect();
      for (let j = i + 1; j < blocks.length; j++) {
        if (blocks[i].contains(blocks[j]) || blocks[j].contains(blocks[i])) continue;
        const b = blocks[j].getBoundingClientRect();
        const ox = Math.min(a.right, b.right) - Math.max(a.left, b.left);
        const oy = Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top);
        if (ox > 12 && oy > 8) {
          textCollisions += 1;
          violations.push(`textCollision:${blocks[i].className}x${blocks[j].className}`);
        }
      }
    }

    // Multi-element WCAG Contrast Audit across headline, title, subtext, and card text
    const rootBg = getComputedStyle(document.getElementById('root')).backgroundColor;
    const surfaceBg = getComputedStyle(document.getElementById('root')).getPropertyValue('--surface').trim();
    const contrastEls = Array.from(document.querySelectorAll(
      '#stageContent .rich-hl, #stageContent .sc-title, #stageContent .kinetic-line, #stageContent .actout-hero, #stageContent .match-cut-card, #stageContent .sc-sub, #stageContent .chat-bubble'
    ));
    let contrastRatio = 10.0;
    let minContrast = 21.0;
    let checkedAny = false;
    contrastEls.forEach((el, ci) => {
      const hcs = getComputedStyle(el);
      if (hcs.display === 'none' || hcs.visibility === 'hidden') return;
      const cardAncestor = el.closest('.arch-card, .receipt-card, .memo-card, .split-ev-proof, .sb-node, .resurface-card, .printer-paper');
      const localBg = (hcs.backgroundColor && hcs.backgroundColor !== 'rgba(0, 0, 0, 0)')
        ? hcs.backgroundColor
        : (cardAncestor && surfaceBg ? getComputedStyle(cardAncestor).backgroundColor : rootBg);
      const ratio = computeContrastRatio(hcs.color, localBg);
      if (ci === 0) contrastRatio = ratio;
      minContrast = Math.min(minContrast, ratio);
      checkedAny = true;
    });
    if (!checkedAny) minContrast = contrastRatio;

    return {
      max_hud_spill_px: Math.max(maxRight, maxBottom),
      max_stage_overflow_px: maxStageOverflow,
      text_collisions: textCollisions,
      missing_beat_stamps: missingBeatStamps,
      tiktok_rail_spill_px: tiktokRailSpill,
      right_deadzone_spill_px: maxRight,
      bottom_deadzone_spill_px: maxBottom,
      contrast_ratio: contrastRatio,
      min_contrast_ratio: Number(minContrast.toFixed(2)),
      stage_fill_ratio: stageFillRatio,
      hero_height_px: heroHeightPx,
      violations,
    };
  };

  window.__EB = {
    clamp, easeOut, easeInOut, spring, step12, esc, iconSVG,
    resolveThemeKey, isDarkTheme, getAccentColor, getAnnotationStyle,
    getBeats, getActiveBeats,
    buildRichHeadlineHTML, buildTrackMatteLinesHTML, sceneExitFactor,
    renderRoughHighlightSVG, renderCurvedArrowSVG, renderHangingTagHTML,
    renderKickerHTML, renderCalloutPinSVG, renderStampHTML, renderArtStageHTML,
    buildSceneHTML: () => '',
  };
})();
