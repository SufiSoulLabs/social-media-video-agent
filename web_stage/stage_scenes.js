/* Exhibit B Apex Studio v12.0 — All 34 Broadcast Archetype Renderers + 12fps Dual-Cadence Choreography */
(() => {
  'use strict';

  const EB = window.__EB;
  const {
    clamp, easeOut, easeInOut, spring, step12, esc, iconSVG, isDarkTheme, getAnnotationStyle,
    getBeats, buildRichHeadlineHTML, buildTrackMatteLinesHTML, sceneExitFactor,
    renderRoughHighlightSVG, renderCurvedArrowSVG, renderKickerHTML,
    renderCalloutPinSVG, renderArtStageHTML,
  } = EB;

  EB.buildSceneHTML = function buildSceneHTML(idx, sc, meta, lt, ev, plan, assets, tkey, accent) {
    const stype = String(sc.type || 'title').toLowerCase();
    const isLast = idx >= ((plan.scenes || []).length - 1);
    const vt = lt + (idx === 0 ? 0.24 : 0);
    const e1 = spring(vt), e2 = spring(vt - 0.11), e3 = spring(vt - 0.22);
    const exF = sceneExitFactor(lt, meta.dur, isLast);
    const yIn = (1 - e1) * 20 - exF * 14;
    const exitOp = (1 - exF * 0.28).toFixed(3);

    // Multi-beat choreography arrays (stamps & hanging_tag are rendered centrally in stage_core.js for all 34 archetypes!)
    const beatXray = getBeats(ev, 'xray')[0] || null;
    const beatPins = getBeats(ev, 'callout');
    const beatCircle = getBeats(ev, 'circle')[0] || null;
    const beatStrike = getBeats(ev, 'strike')[0] || null;
    const beatUnderline = getBeats(ev, 'underline')[0] || null;

    // 1. TITLE / HERO / ART (Track-Matte Line Reveals + Staggered Multi-Property Choreography)
    if (['title', 'hero', 'hook_title', 'cta_outro', 'art'].includes(stype)) {
      const hasBg = Boolean(assets[`bg:${idx}`]);
      const hasArt = Boolean(assets[`cutout:${idx}`] || assets[`art:${idx}`]);
      const headline = sc.headline || sc.quote || sc.title || plan.title || '';
      const hlSize = hasArt ? (headline.length > 42 ? 64 : 76) : (headline.length < 44 ? 92 : 76);
      const wrapCls = (hasBg && !hasArt) ? 'sc-wrap sc-top-align' : 'sc-wrap';
      const topStyle = (hasBg && !hasArt) ? 'padding-top:34px;' : '';
      const hiDelay = beatCircle ? beatCircle.at_s : (beatStrike ? beatStrike.at_s : ev.hi_delay);
      const useUnderline = Boolean(sc.underline || beatUnderline);
      const uProg = easeOut(((beatUnderline ? lt : vt) - (beatUnderline ? beatUnderline.at_s : 0.20)) / 0.42);
      const subP = idx === 0 ? 1 : spring(vt - 0.24, 200, 19);

      return `<div class="${wrapCls}" style="${topStyle}transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${hasArt ? renderArtStageHTML(idx, sc, meta, lt, ev, assets, accent, 456, beatXray, beatPins) : ''}
        <div class="rich-hl" style="font-size:${hlSize}px;">
          ${buildTrackMatteLinesHTML(headline, vt, hiDelay, {
            instant: idx === 0,
            maxLineChars: hlSize >= 86 ? 21 : 27,
            strike: Boolean(sc.strike || (beatStrike && lt >= beatStrike.at_s)),
            circle: String(sc.annotate || '').toLowerCase() === 'circle' || Boolean(beatCircle && lt >= beatCircle.at_s),
            annotationStyle: getAnnotationStyle(sc),
          })}
        </div>
        ${useUnderline ? `
          <svg viewBox="0 0 420 20" style="width:360px;height:18px;margin-top:10px;overflow:visible;">
            <path d="M 2 12 Q 210 4 418 12" fill="none" stroke="${accent}" stroke-width="6" stroke-linecap="round"
                  stroke-dasharray="430" stroke-dashoffset="${(430 * (1 - uProg)).toFixed(1)}" />
          </svg>` : `<div class="sc-rule" style="width:${Math.round(200 * uProg)}px;"></div>`}
        ${sc.subtext ? `<div class="sc-sub" style="opacity:${clamp(subP * 1.5, 0, 1).toFixed(2)};transform:translate3d(0,${((1 - Math.min(1, subP)) * 12).toFixed(1)}px,0);">${esc(sc.subtext)}</div>` : ''}
      </div>`;
    }

    // 2. STAT / BIG_STAT (Crisp 0.65s Settle + Horizontal Swiss Proportional Bar)
    if (stype === 'stat' || stype === 'big_stat') {
      const hasArt = Boolean(assets[`cutout:${idx}`] || assets[`art:${idx}`]);
      const val = Number(sc.value ?? 0);
      const revAt = sc.reveal_word ? Number(ev.reveal_at || 0) : 0;
      let numStr, ringP;
      if (lt < revAt) {
        numStr = `${sc.prefix || ''}——${sc.suffix || ''}`;
        ringP = 0;
      } else {
        const p = easeOut((lt - revAt) / 0.65);
        const cur = val * p;
        const fmt = Number.isInteger(val) ? Math.round(cur).toLocaleString('en-US') : cur.toFixed(1);
        numStr = `${sc.prefix || ''}${fmt}${sc.suffix || ''}`;
        ringP = easeOut((lt - revAt) / 0.72);
      }
      const numSize = numStr.length <= 5 ? 142 : (numStr.length <= 8 ? 116 : 92);
      const pct = clamp(Number(sc.ring_percent ?? (sc.suffix === '%' ? val : 78)), 5, 100);
      const circ = 2 * Math.PI * 66;
      const off = circ * (1 - (pct / 100) * ringP);
      const breakdown = (sc.breakdown || []).slice(0, 3);
      const pctItems = breakdown
        .map(b => {
          const m = String(b.value || '').match(/([\d.]+)\s*%/);
          return m ? { label: String(b.label || ''), pct: clamp(Number(m[1]), 2, 100) } : null;
        })
        .filter(Boolean);
      const showPropBar = pctItems.length >= 2 && pctItems.length <= 3;

      return `<div class="sc-wrap" style="padding-top:${hasArt ? 4 : 24}px;transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${hasArt ? renderArtStageHTML(idx, sc, meta, lt, ev, assets, accent, 280, beatXray, beatPins) : ''}
        <div class="arch-card depth-mid" style="padding:30px 36px 26px;">
          <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:20px;">
            <div style="font-family:'Instrument Serif',serif;font-size:${numSize}px;line-height:0.95;color:var(--accent);font-variant-numeric:tabular-nums;">${esc(numStr)}</div>
            ${sc.delta ? `
              <div style="padding:9px 18px;border-radius:var(--card-radius);background:var(--alt);border:1.5px solid var(--accent);font-family:'IBM Plex Mono',monospace;font-size:19px;font-weight:700;letter-spacing:0.12em;color:var(--accent);white-space:nowrap;margin-top:12px;">${esc(sc.delta)}</div>` : `
              <svg width="152" height="152" viewBox="0 0 156 156" style="flex-shrink:0;">
                <circle cx="78" cy="78" r="66" fill="none" stroke="var(--alt)" stroke-width="14" />
                <circle cx="78" cy="78" r="66" fill="none" stroke="var(--accent)" stroke-width="14" stroke-linecap="round"
                        stroke-dasharray="${circ.toFixed(1)}" stroke-dashoffset="${off.toFixed(1)}" transform="rotate(-90 78 78)" />
              </svg>`}
          </div>
          <div class="sc-rule" style="width:${Math.round(176 * e2)}px;margin:16px 0 14px;"></div>
          <div style="font-family:'Instrument Serif',serif;font-size:44px;line-height:1.1;color:var(--ink);">${esc(sc.label || '')}</div>
          ${sc.subtext ? `<div class="sc-sub" style="font-size:23px;margin-top:10px;">${esc(sc.subtext)}</div>` : ''}
          ${showPropBar ? (() => {
            const p0 = pctItems[0].pct;
            const p1 = pctItems[1].pct;
            const barP = easeOut((lt - revAt - 0.16) / 0.52);
            const sum = p0 + p1;
            const w0 = sum <= 102 ? p0 : clamp(p0, 5, 95);
            const w1 = sum <= 102 ? p1 : clamp(p1, 5, 100);
            return `<div class="stat-prop-wrap">
              <div class="stat-prop-track">
                ${sum <= 102
                  ? `<div class="stat-prop-fill-a" style="width:${(w0 * barP).toFixed(1)}%;"></div><div class="stat-prop-fill-b" style="width:${(w1 * barP).toFixed(1)}%;"></div>`
                  : `<div class="stat-prop-fill-a" style="width:${(Math.min(w0, w1) * barP).toFixed(1)}%;"></div><div class="stat-prop-fill-b" style="width:${(Math.abs(w1 - w0) * barP).toFixed(1)}%;"></div>`}
              </div>
              <div style="display:flex;justify-content:space-between;font-family:'IBM Plex Mono',monospace;font-size:14px;font-weight:700;letter-spacing:0.08em;color:var(--muted);margin-top:6px;text-transform:uppercase;">
                <span>${esc(pctItems[0].label)} (${pctItems[0].pct}%)</span>
                <span style="color:var(--accent);">${esc(pctItems[1].label)} (${pctItems[1].pct}%)</span>
              </div>
            </div>`;
          })() : ''}
          ${breakdown.length ? `
            <div style="display:grid;grid-template-columns:repeat(${breakdown.length},1fr);gap:16px;margin-top:20px;padding-top:16px;border-top:1px solid var(--border);">
              ${breakdown.map((b, bi) => {
                const bp = idx === 0 ? 1 : spring(vt - 0.16 - bi * 0.09, 200, 19);
                return `<div style="opacity:${clamp(bp * 1.6, 0, 1).toFixed(2)};transform:translate3d(0,${((1 - Math.min(1, bp)) * 12).toFixed(1)}px,0);">
                  <div style="font-family:'Instrument Serif',serif;font-size:38px;line-height:1.05;color:var(--ink);font-variant-numeric:tabular-nums;">${esc(b.value)}</div>
                  <div style="font-family:'IBM Plex Mono',monospace;font-size:15px;font-weight:600;letter-spacing:0.09em;color:var(--muted);margin-top:4px;text-transform:uppercase;">${esc(b.label)}</div>
                </div>`;
              }).join('')}
            </div>` : ''}
        </div>
      </div>`;
    }

    // 3. CHART (Vector SVG Catmull-Rom Spline)
    if (stype === 'chart') {
      const pts = sc.points || [];
      const prog = easeOut((lt - 0.12) / Math.max(0.9, meta.dur * 0.54));
      const Wc = 768, Hc = 472, pl = 86, pr = 34, pt = 44, pb = 62;
      const pw = Wc - pl - pr, ph = Hc - pt - pb;
      const ys = pts.map(p => Number(p.y ?? 0));
      let ymin = Math.min(...ys, 0), ymax = Math.max(...ys, 1);
      if (Math.abs(ymax - ymin) < 1e-6) { ymin -= 1; ymax += 1; }
      const padY = (ymax - ymin) * 0.14;
      const lo = ymin >= 0 ? Math.max(0, ymin - padY) : ymin - padY;
      const hi = ymax + padY;
      const coords = pts.map((p, i) => ({
        x: pl + pw * (i / Math.max(1, pts.length - 1)),
        y: pt + ph * (1 - (Number(p.y ?? 0) - lo) / (hi - lo)),
        lbl: String(p.x ?? ''),
      }));
      let dPath = '';
      if (coords.length >= 2) {
        dPath = `M ${coords[0].x.toFixed(1)} ${coords[0].y.toFixed(1)}`;
        for (let i = 0; i < coords.length - 1; i++) {
          const p0 = coords[Math.max(0, i - 1)], p1 = coords[i];
          const p2 = coords[i + 1], p3 = coords[Math.min(coords.length - 1, i + 2)];
          const c1x = p1.x + (p2.x - p0.x) / 6, c1y = clamp(p1.y + (p2.y - p0.y) / 6, pt, pt + ph);
          const c2x = p2.x - (p3.x - p1.x) / 6, c2y = clamp(p2.y - (p3.y - p1.y) / 6, pt, pt + ph);
          dPath += ` C ${c1x.toFixed(1)} ${c1y.toFixed(1)}, ${c2x.toFixed(1)} ${c2y.toFixed(1)}, ${p2.x.toFixed(1)} ${p2.y.toFixed(1)}`;
        }
      }
      const areaPath = coords.length >= 2
        ? `${dPath} L ${coords[coords.length - 1].x.toFixed(1)} ${(pt + ph).toFixed(1)} L ${coords[0].x.toFixed(1)} ${(pt + ph).toFixed(1)} Z` : '';
      const clipW = (pl + pw * prog + 12).toFixed(1);
      const gridLines = [0, 1, 2, 3].map(k => {
        const f = k / 3;
        const gy = pt + ph * (1 - f);
        const val = lo + (hi - lo) * f;
        const lbl = `${sc.y_prefix || ''}${Math.abs(val) >= 10 ? Math.round(val).toLocaleString('en-US') : val.toFixed(1)}${sc.y_suffix || ''}`;
        return `<line x1="${pl}" y1="${gy}" x2="${pl + pw}" y2="${gy}" stroke="var(--border)" stroke-width="1.5" stroke-dasharray="5 5" opacity="0.65" />
                <text x="${pl - 12}" y="${gy + 6}" text-anchor="end" fill="var(--muted)" font-family="IBM Plex Mono" font-size="16">${esc(lbl)}</text>`;
      }).join('');
      const hiIdx = sc.highlight_index != null ? sc.highlight_index : coords.length - 1;
      const hiPt = coords[clamp(hiIdx, 0, Math.max(0, coords.length - 1))];
      const showCallout = sc.callout && hiPt && prog >= (hiIdx / Math.max(1, coords.length - 1)) * 0.9;

      return `<div class="sc-wrap" style="padding-top:8px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        <div class="sc-title">${esc(sc.title || '')}</div>
        <div class="arch-card depth-mid" style="padding:18px 24px;">
          <svg viewBox="0 0 ${Wc} ${Hc}" style="width:100%;height:auto;display:block;">
            <defs>
              <clipPath id="chClip_${idx}"><rect x="0" y="0" width="${clipW}" height="${Hc}" /></clipPath>
              <linearGradient id="chGrad_${idx}" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stop-color="${accent}" stop-opacity="0.28" />
                <stop offset="100%" stop-color="${accent}" stop-opacity="0.02" />
              </linearGradient>
            </defs>
            ${gridLines}
            ${coords.map((c, i) => (i === 0 || i === coords.length - 1 || coords.length <= 6 || i % 2 === 0)
              ? `<text x="${c.x}" y="${pt + ph + 32}" text-anchor="middle" fill="var(--muted)" font-family="IBM Plex Mono" font-size="16">${esc(c.lbl)}</text>` : '').join('')}
            <g clip-path="url(#chClip_${idx})">
              ${areaPath ? `<path d="${areaPath}" fill="url(#chGrad_${idx})" />` : ''}
              ${dPath ? `<path d="${dPath}" fill="none" stroke="${accent}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" />` : ''}
              ${coords.map(c => `<circle cx="${c.x}" cy="${c.y}" r="5.5" fill="var(--surface)" stroke="${accent}" stroke-width="3" />`).join('')}
            </g>
            ${showCallout ? `
              <line x1="${hiPt.x}" y1="${hiPt.y - 10}" x2="${hiPt.x}" y2="${Math.max(38, hiPt.y - 52)}" stroke="${accent}" stroke-width="2.5" />
              <rect x="${clamp(hiPt.x - 86, pl, Wc - 186)}" y="${Math.max(6, hiPt.y - 84)}" width="172" height="36" rx="9" fill="${accent}" />
              <text x="${clamp(hiPt.x - 86, pl, Wc - 186) + 86}" y="${Math.max(6, hiPt.y - 84) + 24}" text-anchor="middle" fill="var(--accent-fg)" font-family="IBM Plex Mono" font-size="16" font-weight="700">${esc(String(sc.callout).toUpperCase())}</text>` : ''}
          </svg>
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 4. BARS / BAR_CHART
    if (stype === 'bars' || stype === 'bar_chart') {
      const bars = (sc.bars || []).slice(0, 5);
      const maxV = Math.max(...bars.map(b => Number(b.value || 0)), 1);
      const hasHi = bars.some(b => b.highlight);
      return `<div class="sc-wrap" style="padding-top:8px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        <div class="sc-title">${esc(sc.title || '')}</div>
        <div class="arch-card depth-mid" style="padding:26px 34px;display:flex;flex-direction:column;gap:${bars.length <= 4 ? 24 : 16}px;">
          ${bars.map((b, i) => {
            const bp = easeOut((lt - 0.10 - i * 0.11) / 0.62);
            const hi = Boolean(b.highlight);
            const pct = clamp((Number(b.value || 0) / maxV) * 100 * bp, 0, 100);
            const col = hi ? 'var(--accent)' : (hasHi ? 'var(--muted)' : 'var(--ink)');
            const fill = hi ? 'var(--accent)' : (hasHi ? 'var(--border)' : 'var(--muted)');
            return `<div>
              <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:8px;font-size:24px;font-weight:700;color:${col};">
                <span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap;max-width:74%;">${esc(b.label)}</span>
                <span style="font-family:'IBM Plex Mono',monospace;font-size:22px;font-variant-numeric:tabular-nums;">${esc(b.display ?? b.value)}</span>
              </div>
              <div style="height:34px;border-radius:10px;background:var(--alt);border:1.5px solid var(--border);overflow:hidden;">
                <div style="height:100%;width:${pct.toFixed(2)}%;border-radius:9px;background:${fill};"></div>
              </div>
            </div>`;
          }).join('')}
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 5. DOSSIER / RECEIPT
    if (stype === 'dossier' || stype === 'receipt') {
      const items = (sc.items || []).slice(0, 5);
      const totalRow = sc.total;
      return `<div class="sc-wrap" style="padding-top:6px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        <div class="sc-title" style="font-size:58px;margin-bottom:22px;">${esc(sc.title || '')}</div>
        <div class="receipt-card depth-mid">
          <div class="receipt-teeth-top"></div>
          <div class="receipt-teeth-bot"></div>
          <div style="background:var(--alt);padding:12px 28px;font-family:'IBM Plex Mono',monospace;font-size:16px;letter-spacing:0.11em;color:var(--muted);text-transform:uppercase;margin-bottom:6px;">
            ${esc(sc.header || 'ARCHIVAL LEDGER // VERIFIED')}
          </div>
          <div style="padding:4px 28px;">
            ${items.map((it, i) => {
              const ie = spring(vt - 0.08 - i * 0.13);
              const hi = Boolean(it.highlight);
              const peel = it.redact ? easeOut((lt - ev.redact_at) / 0.38) : 1;
              const strP = it.strike ? easeOut((lt - ev.hi_delay) / 0.30) : 0;
              return `<div style="display:flex;align-items:baseline;justify-content:space-between;gap:12px;padding:${items.length <= 4 ? 18 : 13}px 0;border-bottom:1.5px solid var(--grid);transform:translateY(${((1 - ie) * 14).toFixed(1)}px);opacity:${clamp(ie * 1.4, 0, 1).toFixed(2)};">
                <span style="font-size:24px;font-weight:500;color:${hi ? 'var(--accent)' : 'var(--ink)'};white-space:nowrap;">${esc(it.label)}</span>
                <span style="flex:1;border-bottom:2.5px dotted var(--border);margin:0 6px 5px;"></span>
                <span style="position:relative;font-family:'IBM Plex Mono',monospace;font-size:23px;font-weight:700;color:${hi ? 'var(--accent)' : 'var(--ink)'};white-space:nowrap;">
                  ${esc(it.value)}
                  ${it.redact && peel < 0.98 ? `<span style="position:absolute;right:-6px;top:-3px;bottom:-3px;width:${((1 - peel) * 116).toFixed(1)}%;background:var(--ink);border-radius:3px;"></span>` : ''}
                  ${it.strike && strP > 0.04 ? `<span style="position:absolute;left:-6px;top:48%;width:${(strP * 114).toFixed(1)}%;height:5px;background:#C62828;border-radius:3px;transform:rotate(-5deg);"></span>` : ''}
                </span>
              </div>`;
            }).join('')}
            ${totalRow ? `
              <div style="display:flex;justify-content:space-between;align-items:baseline;padding-top:16px;margin-top:6px;border-top:3px solid var(--ink);">
                <span style="font-family:'IBM Plex Mono',monospace;font-size:21px;font-weight:700;letter-spacing:0.1em;color:var(--ink);text-transform:uppercase;">${esc(totalRow.label || 'TOTAL')}</span>
                <span style="font-family:'Instrument Serif',serif;font-size:48px;line-height:1;color:var(--accent);font-variant-numeric:tabular-nums;">${esc(totalRow.value)}</span>
              </div>` : ''}
          </div>
        </div>
      </div>`;
    }

    // 6. COMPARE / SPLIT_COMPARE
    if (stype === 'compare' || stype === 'split_compare') {
      const liftWin = easeOut((lt - meta.dur * 0.42) / 0.48);
      const cards = [
        { lbl: sc.left_label || 'OLD WAY', title: sc.left_title || '', pts: sc.left_points || [], win: false, anim: e2 },
        { lbl: sc.right_label || 'TOP 0.1%', title: sc.right_title || '', pts: sc.right_points || [], win: true, anim: e3 },
      ];
      return `<div class="sc-wrap" style="transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        <div class="sc-title">${esc(sc.title || '')}</div>
        <div style="display:flex;flex-direction:column;gap:22px;">
          ${cards.map(c => {
            const ox = (1 - c.anim) * (c.win ? 26 : -26);
            const scWin = c.win ? (1 + 0.018 * liftWin) : (1 - 0.01 * liftWin);
            return `<div class="depth-mid" style="background:${c.win ? 'var(--surface)' : 'var(--alt)'};border:${c.win ? '3.5px solid var(--accent)' : '2px solid var(--border)'};border-radius:var(--card-radius);padding:26px 32px;box-shadow:${c.win ? 'var(--shadow-lifted)' : 'none'};transform:translateX(${ox.toFixed(1)}px) scale(${scWin.toFixed(4)});">
              <div style="display:inline-flex;align-items:center;gap:8px;font-family:'IBM Plex Mono',monospace;font-size:18px;font-weight:700;letter-spacing:0.11em;color:${c.win ? 'var(--accent)' : 'var(--muted)'};margin-bottom:8px;text-transform:uppercase;">
                ${c.win ? iconSVG('check', 18) : iconSVG('cross', 18)}<span>${esc(c.lbl)}</span>
              </div>
              <div style="font-family:var(--display-font);font-size:46px;line-height:1.08;color:${c.win ? 'var(--ink)' : 'var(--muted)'};margin-bottom:14px;">${esc(c.title)}</div>
              <div style="display:flex;flex-wrap:wrap;gap:10px;">
                ${c.pts.slice(0, 4).map(p => `<span style="padding:8px 15px;border-radius:10px;background:${c.win ? 'var(--alt)' : 'var(--surface)'};color:${c.win ? 'var(--accent)' : 'var(--muted)'};font-size:19px;font-weight:600;">${esc(p)}</span>`).join('')}
              </div>
            </div>`;
          }).join('')}
        </div>
      </div>`;
    }

    // 7. QUOTE
    if (stype === 'quote') {
      const qText = sc.quote || sc.headline || '';
      const qSize = qText.length < 75 ? 70 : 58;
      const barH = (easeOut(vt / 0.45) * 100).toFixed(1);
      return `<div class="sc-wrap" style="transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        <div style="position:relative;margin-top:24px;padding-left:38px;">
          <div style="position:absolute;left:-12px;top:-74px;font-family:var(--display-font);font-size:230px;line-height:1;color:var(--accent);opacity:0.24;pointer-events:none;">“</div>
          <div style="position:absolute;left:0;top:8px;width:8px;height:${barH}%;border-radius:4px;background:var(--accent);"></div>
          <div class="rich-hl" style="font-size:${qSize}px;line-height:1.08;">
            ${buildRichHeadlineHTML(qText, vt, beatCircle ? beatCircle.at_s : (beatStrike ? beatStrike.at_s : ev.hi_delay), {
              strike: Boolean(sc.strike || (beatStrike && lt >= beatStrike.at_s)),
              circle: String(sc.annotate || '').toLowerCase() === 'circle' || Boolean(beatCircle && lt >= beatCircle.at_s),
              annotationStyle: getAnnotationStyle(sc),
            })}
          </div>
          ${sc.author || sc.role ? `
            <div style="margin-top:34px;">
              ${sc.author ? `<div style="font-family:'IBM Plex Mono',monospace;font-size:21px;font-weight:700;letter-spacing:0.1em;color:var(--ink);text-transform:uppercase;">— ${esc(sc.author)}</div>` : ''}
              ${sc.role ? `<div class="sc-sub" style="margin-top:6px;font-size:23px;">${esc(sc.role)}</div>` : ''}
            </div>` : ''}
        </div>
      </div>`;
    }

    // 8. SPLIT_REVEAL
    if (stype === 'split_reveal') {
      const bSrc = assets[`before:${idx}`] || assets[`art:${idx}`] || '';
      const aSrc = assets[`after:${idx}`] || assets[`art:${idx}`] || '';
      const wipe = easeOut((lt - 0.34) / Math.max(0.85, meta.dur * 0.45));
      const pct = (12 + 76 * wipe).toFixed(2);
      return `<div class="sc-wrap" style="transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${(sc.title || sc.headline) ? `<div class="sc-title">${esc(sc.title || sc.headline)}</div>` : ''}
        <div class="art-frame depth-mid" style="height:536px;">
          <div class="art-inner">
            ${bSrc ? `<img class="art-img" src="${bSrc}" />` : ''}
            ${aSrc ? `<img class="art-img" src="${aSrc}" style="position:absolute;inset:0;clip-path:inset(0 ${(100 - Number(pct)).toFixed(2)}% 0 0);" />` : ''}
            <div style="position:absolute;top:0;bottom:0;left:${pct}%;width:5px;background:var(--accent);transform:translateX(-2.5px);">
              <div style="position:absolute;top:50%;left:50%;width:34px;height:34px;border-radius:50%;background:var(--accent);border:3px solid #FFF;transform:translate(-50%,-50%);box-shadow:0 4px 12px rgba(0,0,0,0.35);"></div>
            </div>
            <div style="position:absolute;left:18px;top:18px;padding:7px 14px;border-radius:9px;background:rgba(16,23,36,0.88);color:#F7F3EA;font-family:'IBM Plex Mono',monospace;font-size:17px;letter-spacing:0.1em;text-transform:uppercase;">${esc(sc.after_label || 'AFTER')}</div>
            <div style="position:absolute;right:18px;top:18px;padding:7px 14px;border-radius:9px;background:rgba(16,23,36,0.88);color:#CBD5E1;font-family:'IBM Plex Mono',monospace;font-size:17px;letter-spacing:0.1em;text-transform:uppercase;">${esc(sc.before_label || 'BEFORE')}</div>
          </div>
        </div>
      </div>`;
    }

    // 9. NEWSPAPER / CLIPPINGS
    if (stype === 'newspaper' || stype === 'clippings') {
      const clips = (sc.clippings || []).slice(0, 3);
      const angles = [-2.2, 1.8, -0.8];
      const pitch = clips.length > 1 ? Math.min(220, Math.max(165, Math.floor(430 / (clips.length - 1)))) : 0;
      const stackH = clips.length ? ((clips.length - 1) * pitch + 245) : 260;
      const clipStep = Math.max(0.45, Math.min(1.4, (meta.dur * 0.45) / Math.max(1, clips.length)));
      return `<div class="sc-wrap" style="transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:60px;">${esc(sc.title)}</div>` : ''}
        <div style="position:relative;height:${stackH}px;margin-top:10px;">
          ${clips.map((cl, ci) => {
            const tIn = ci * clipStep;
            if (lt < tIn && ci > 0) return '';
            const ce = spring(lt - tIn, 210, 18);
            const hiP = cl.highlight ? easeOut((lt - (tIn + 0.35)) / 0.55) : 0;
            const rawHl = String(cl.headline || '');
            let hlHtml = esc(rawHl);
            if (cl.highlight && hiP > 0.04) {
              const needle = String(cl.highlight);
              const pos = rawHl.toLowerCase().indexOf(needle.toLowerCase());
              if (pos !== -1) {
                const pre = esc(rawHl.slice(0, pos));
                const hit = esc(rawHl.slice(pos, pos + needle.length));
                const post = esc(rawHl.slice(pos + needle.length));
                hlHtml = `${pre}<span style="position:relative;display:inline;background:linear-gradient(to right,rgba(246,202,84,0.68) ${(hiP * 100).toFixed(0)}%,transparent ${(hiP * 100).toFixed(0)}%);border-radius:4px;padding:0 3px;">${hit}</span>${post}`;
              }
            }
            const topY = ci * pitch + (1 - ce) * -36;
            const liveTilt = angles[ci % 3] + Math.sin(lt * 1.1 + ci * 1.7) * 0.35;
            return `<div class="clip-card depth-mid" style="top:${topY.toFixed(1)}px;transform:rotate(${liveTilt.toFixed(2)}deg);">
              <div style="display:flex;justify-content:space-between;font-family:'IBM Plex Mono',monospace;font-size:16px;letter-spacing:0.1em;padding-bottom:8px;border-bottom:3px solid #161F30;margin-bottom:4px;">
                <span style="color:#161F30;">${esc(cl.source || 'ARCHIVE')}</span>
                <span style="color:#525A66;">${esc(cl.date || '')}</span>
              </div>
              <div style="height:1px;background:#B9B09E;margin-bottom:12px;"></div>
              <div style="font-family:'Newsreader',serif;font-size:38px;font-weight:600;line-height:1.15;color:#141822;">${hlHtml}</div>
            </div>`;
          }).join('')}
        </div>
      </div>`;
    }

    // 10. SCALE / BALANCE
    if (stype === 'scale' || stype === 'balance') {
      const lw = Number(sc.left_weight ?? 30), rw = Number(sc.right_weight ?? 85);
      const targetDeg = clamp(((rw - lw) / Math.max(lw, rw, 1)) * 18, -16, 16);
      const angDeg = targetDeg * spring(lt - 0.14, 145, 14);
      const ang = angDeg * Math.PI / 180;
      const cx = 412, fulcY = 122, arm = 246;
      const lx = cx - arm * Math.cos(ang), ly = fulcY - arm * Math.sin(ang);
      const rx = cx + arm * Math.cos(ang), ry = fulcY + arm * Math.sin(ang);
      const lCut = assets[`left_cut:${idx}`], rCut = assets[`right_cut:${idx}`];
      const dark = isDarkTheme(tkey, false);
      const brass = dark ? '#F2C56B' : '#D4A24C';

      const panHTML = (px, py, lbl, valS, heavy, cutSrc) => {
        const panY = py + 174;
        return `
          <line x1="${px}" y1="${py + 5}" x2="${px - 112}" y2="${panY}" stroke="#8C6526" stroke-width="3" />
          <line x1="${px}" y1="${py + 5}" x2="${px + 112}" y2="${panY}" stroke="#8C6526" stroke-width="3" />
          <path d="M ${px - 134} ${panY} A 134 38 0 0 0 ${px + 134} ${panY} Z" fill="${brass}" stroke="#8C6526" stroke-width="3" />
          ${cutSrc
            ? `<image href="${cutSrc}" x="${px - 96}" y="${panY - 134}" width="192" height="130" preserveAspectRatio="xMidYMax meet" />
               <rect x="${px - 114}" y="${panY + 42}" width="228" height="80" rx="12" fill="var(--surface)" stroke="${heavy ? accent : brass}" stroke-width="${heavy ? 4 : 2}" />
               <text x="${px}" y="${panY + 86}" text-anchor="middle" fill="${heavy ? accent : 'var(--ink)'}" font-family="Instrument Serif" font-size="40">${esc(valS)}</text>
               <text x="${px}" y="${panY + 110}" text-anchor="middle" fill="var(--muted)" font-family="IBM Plex Mono" font-size="14" letter-spacing="1.4">${esc(String(lbl).toUpperCase())}</text>`
            : `<rect x="${px - 122}" y="${panY - 118}" width="244" height="110" rx="14" fill="var(--surface)" stroke="${heavy ? accent : brass}" stroke-width="${heavy ? 4 : 2}" />
               <text x="${px}" y="${panY - 62}" text-anchor="middle" fill="${heavy ? accent : 'var(--ink)'}" font-family="Instrument Serif" font-size="48">${esc(valS)}</text>
               <text x="${px}" y="${panY - 26}" text-anchor="middle" fill="var(--muted)" font-family="IBM Plex Mono" font-size="15" letter-spacing="1.4">${esc(String(lbl).toUpperCase())}</text>`}`;
      };

      return `<div class="sc-wrap" style="padding-top:8px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="margin-bottom:8px;">${esc(sc.title)}</div>` : ''}
        <svg viewBox="0 0 824 536" style="width:824px;height:520px;display:block;overflow:visible;">
          <rect x="${cx - 124}" y="478" width="248" height="22" rx="10" fill="#8C6526" />
          <rect x="${cx - 88}" y="462" width="176" height="20" rx="8" fill="${brass}" />
          <rect x="${cx - 8}" y="${fulcY}" width="16" height="346" fill="${brass}" />
          <line x1="${lx}" y1="${ly}" x2="${rx}" y2="${ry}" stroke="#8C6526" stroke-width="12" stroke-linecap="round" />
          <line x1="${lx}" y1="${ly - 2}" x2="${rx}" y2="${ry - 2}" stroke="${brass}" stroke-width="7" stroke-linecap="round" />
          <circle cx="${cx}" cy="${fulcY}" r="18" fill="#8C6526" stroke="#F6DC9B" stroke-width="4" />
          ${panHTML(lx, ly, sc.left_label || 'LEFT', sc.left_value || '', lw > rw, lCut)}
          ${panHTML(rx, ry, sc.right_label || 'RIGHT', sc.right_value || '', rw >= lw, rCut)}
        </svg>
        ${sc.verdict ? `<div style="font-family:'Instrument Serif',serif;font-style:italic;font-size:40px;line-height:1.12;color:var(--accent);margin-top:4px;">${esc(sc.verdict)}</div>` : ''}
      </div>`;
    }

    // 11. FLOW / DIAGRAM
    if (stype === 'flow' || stype === 'diagram') {
      const nodes = (sc.nodes || []).slice(0, 4);
      const active = nodes.length ? Math.min(nodes.length - 1, Math.floor((lt / Math.max(meta.dur, 0.1)) * nodes.length)) : 0;
      return `<div class="sc-wrap" style="padding-top:8px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:60px;">${esc(sc.title)}</div>` : ''}
        <div style="display:flex;flex-direction:column;align-items:center;">
          ${nodes.map((nd, ni) => {
            const ne = spring(lt - 0.08 - ni * 0.15);
            const act = ni === active || Boolean(nd.highlight);
            const ap = easeOut((lt - 0.18 - ni * 0.15) / 0.28);
            return `<div class="depth-mid" style="width:792px;background:${act ? 'var(--surface)' : 'var(--alt)'};border:${act ? '3px solid var(--accent)' : '2px solid var(--border)'};border-radius:18px;padding:${nodes.length <= 3 ? '20px 26px' : '15px 24px'};box-shadow:${act ? 'var(--shadow-soft)' : 'none'};transform:translateY(${((1 - ne) * 16).toFixed(1)}px);display:flex;justify-content:space-between;align-items:center;gap:16px;">
              <div>
                <div style="font-family:'IBM Plex Mono',monospace;font-size:16px;font-weight:700;letter-spacing:0.1em;color:${act ? 'var(--accent)' : 'var(--muted)'};margin-bottom:5px;text-transform:uppercase;">${esc(nd.tag || `STEP 0${ni + 1}`)}</div>
                <div style="font-family:'Instrument Serif',serif;font-size:${nodes.length <= 3 ? 40 : 34}px;line-height:1.06;color:${act ? 'var(--ink)' : 'var(--muted)'};">${esc(nd.title)}</div>
              </div>
              ${nd.value ? `<div style="font-family:'IBM Plex Mono',monospace;font-size:23px;font-weight:700;color:${act ? 'var(--accent)' : 'var(--muted)'};white-space:nowrap;">${esc(nd.value)}</div>` : ''}
            </div>
            ${ni < nodes.length - 1 ? `<svg width="24" height="30" viewBox="0 0 24 32" style="display:block;">
              <line x1="12" y1="2" x2="12" y2="${(2 + 24 * ap).toFixed(1)}" stroke="${act ? accent : 'var(--border)'}" stroke-width="4" stroke-linecap="round" />
              ${ap > 0.65 ? `<polygon points="5,20 19,20 12,30" fill="${act ? accent : 'var(--border)'}" />` : ''}
            </svg>` : ''}`;
          }).join('')}
        </div>
      </div>`;
    }

    // 12. UNIT_GRID / WAFFLE
    if (stype === 'unit_grid' || stype === 'waffle') {
      const tot = clamp(Number(sc.total ?? sc.total_count ?? 100), 4, 100);
      const hiN = clamp(Number(sc.highlighted ?? sc.highlighted_count ?? 7), 0, tot);
      const prog = easeOut((lt - 0.10) / Math.max(0.85, meta.dur * 0.45));
      const hiVis = Math.round(hiN * prog);
      const cols = tot >= 50 ? 10 : (tot >= 15 ? 5 : tot);
      const rows = Math.ceil(tot / cols);
      const gw = 756, gh = 402;
      const cell = Math.min((gw - 40) / cols, (gh - 24) / rows);
      const ox = (gw - cell * cols) / 2, oy = (gh - cell * rows) / 2;
      const rBase = cell * 0.36;
      const isSq = String(sc.shape || 'circle').toLowerCase() === 'square';
      const dots = Array.from({ length: tot }, (_, i) => {
        const r = Math.floor(i / cols), c = i % cols;
        const cx = ox + (c + 0.5) * cell, cy = oy + (r + 0.5) * cell;
        const hi = i < hiVis;
        const rad = rBase * (hi ? 1.08 : 0.90);
        if (isSq) {
          return `<rect x="${(cx - rad).toFixed(1)}" y="${(cy - rad).toFixed(1)}" width="${(rad * 2).toFixed(1)}" height="${(rad * 2).toFixed(1)}" rx="${(rad * 0.34).toFixed(1)}" fill="${hi ? accent : 'var(--border)'}" opacity="${hi ? 1 : 0.72}" />`;
        }
        return `${hi ? `<circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${(rad * 1.28).toFixed(1)}" fill="${accent}" opacity="0.28" />` : ''}
                <circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${rad.toFixed(1)}" fill="${hi ? accent : 'var(--border)'}" opacity="${hi ? 1 : 0.72}" />`;
      }).join('');

      return `<div class="sc-wrap" style="padding-top:8px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:60px;">${esc(sc.title)}</div>` : ''}
        <div class="arch-card depth-mid" style="padding:18px 28px 20px;">
          <svg viewBox="0 0 ${gw} ${gh}" style="width:100%;height:auto;display:block;">${dots}</svg>
          <div style="display:flex;align-items:center;gap:26px;padding-top:16px;margin-top:8px;border-top:2px solid var(--border);">
            <div style="font-family:'Instrument Serif',serif;font-size:48px;line-height:1;color:var(--accent);white-space:nowrap;">${esc(sc.ratio_display || `${hiN} / ${tot}`)}</div>
            <div style="display:flex;flex-direction:column;gap:8px;font-family:'IBM Plex Mono',monospace;font-size:16px;letter-spacing:0.08em;text-transform:uppercase;">
              <div style="display:flex;align-items:center;gap:10px;color:var(--ink);"><span style="width:13px;height:13px;border-radius:50%;background:var(--accent);display:inline-block;"></span>${esc(sc.legend_hi || 'HIGHLIGHTED SHARE')}</div>
              <div style="display:flex;align-items:center;gap:10px;color:var(--muted);"><span style="width:13px;height:13px;border-radius:50%;background:var(--border);display:inline-block;"></span>${esc(sc.legend_rest || 'REMAINDER')}</div>
            </div>
          </div>
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 13. WATERFALL / BRIDGE
    if (stype === 'waterfall' || stype === 'bridge') {
      const steps = (sc.steps || []).slice(0, 6);
      const prog = easeOut((lt + 0.08) / Math.max(1.0, meta.dur * 0.60));
      const pre = sc.prefix ?? '$', suf = sc.suffix ?? '';
      let running = 0, maxVal = 0;
      const calc = steps.map((st, i) => {
        const v = Number(st.value || 0);
        const kind = String(st.kind || (i === 0 ? 'total' : (i === steps.length - 1 ? 'result' : 'sub'))).toLowerCase();
        let loV = 0, hiV = 0;
        if (kind === 'total') { loV = 0; hiV = Math.max(0, v); running = v; }
        else if (kind === 'result') { loV = 0; hiV = Math.max(0, v > 0 ? v : running); running = hiV; }
        else if (kind === 'add') { loV = running; hiV = running + Math.abs(v); running = hiV; }
        else { const nxt = Math.max(0, running - Math.abs(v)); loV = nxt; hiV = running; running = nxt; }
        maxVal = Math.max(maxVal, hiV, loV);
        return { st, kind, loV, hiV, rawV: v };
      });
      maxVal = Math.max(maxVal * 1.15, 1e-6);
      const Ww = 772, Hw = 480, pl = 20, pr = 20, pt = 54, pb = 78;
      const pw = Ww - pl - pr, ph = Hw - pt - pb, baseY = pt + ph;
      const slotW = pw / Math.max(1, calc.length), barW = slotW * 0.56;
      let prevEndY = null, prevX1 = null;

      const barsSVG = calc.map((c, i) => {
        const bp = easeOut(prog * 1.38 - i * 0.14);
        const bx0 = pl + i * slotW + (slotW - barW) / 2, bx1 = bx0 + barW;
        const yHi = baseY - (c.hiV / maxVal) * ph, yLo = baseY - (c.loV / maxVal) * ph;
        const curHi = yLo - (yLo - yHi) * bp;
        const isHi = Boolean(c.st.highlight) || c.kind === 'result';
        const fill = isHi ? accent : (c.kind === 'total' ? 'var(--ink)' : (c.kind === 'add' ? 'var(--teal)' : 'var(--ochre)'));
        const conn = (prevEndY !== null && bp > 0.25)
          ? `<line x1="${prevX1 + 4}" y1="${prevEndY}" x2="${bx0 - 4}" y2="${prevEndY}" stroke="var(--muted)" stroke-width="2" stroke-dasharray="6 5" opacity="0.7" />` : '';
        prevEndY = c.kind === 'sub' ? yLo : yHi;
        prevX1 = bx1;
        const disp = c.st.display ?? (c.kind === 'sub' ? `-${pre}${Math.abs(c.rawV)}${suf}` : `${pre}${c.rawV}${suf}`);
        return `${conn}
          ${Math.abs(yLo - curHi) >= 2 ? `<rect x="${bx0.toFixed(1)}" y="${curHi.toFixed(1)}" width="${barW.toFixed(1)}" height="${Math.max(2, yLo - curHi).toFixed(1)}" rx="2" fill="${fill}" />` : ''}
          ${bp > 0.40 ? `<text x="${(bx0 + barW / 2).toFixed(1)}" y="${Math.max(24, curHi - 12).toFixed(1)}" text-anchor="middle" fill="${isHi ? accent : 'var(--ink)'}" font-family="IBM Plex Mono" font-size="18" font-weight="700">${esc(disp)}</text>` : ''}
          <text x="${(bx0 + barW / 2).toFixed(1)}" y="${baseY + 28}" text-anchor="middle" fill="var(--muted)" font-family="Inter" font-size="17" font-weight="600">${esc(c.st.label)}</text>`;
      }).join('');

      return `<div class="sc-wrap" style="transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:60px;">${esc(sc.title)}</div>` : ''}
        <div class="arch-card depth-mid" style="padding:18px 22px;">
          <svg viewBox="0 0 ${Ww} ${Hw}" style="width:100%;height:auto;display:block;">
            <line x1="${pl}" y1="${baseY}" x2="${pl + pw}" y2="${baseY}" stroke="var(--border)" stroke-width="2" />
            ${barsSVG}
          </svg>
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 14. DOCUMENT_ZOOM / EVIDENCE (Optical Focus Pull + Organic Physical Rough-Ink SVG Marker Behind Text)
    if (stype === 'document_zoom' || stype === 'evidence') {
      const focusBlur = idx === 0 ? 0 : Math.max(0, 2.6 * (1 - easeOut(lt / 0.20)));
      const zoomP = spring(lt - 0.16, 210, 18);
      const hiStart = Math.max(0.22, Number(ev.hi_delay || 0.28));
      const hiP = easeOut((lt - hiStart) / 0.56);
      const markerCol = isDarkTheme(tkey, false) ? 'rgba(242, 197, 107, 0.34)' : 'rgba(242, 197, 107, 0.54)';
      const beforeTxt = sc.context_before || 'Notwithstanding any prior notice or promotional offer, standard recurring terms apply automatically upon renewal unless cancelled in writing.';
      const afterTxt = sc.context_after || 'Subscriber waives consolidated dispute claims and agrees to revised schedule rates effective on the next billing cycle.';
      return `<div class="sc-wrap" style="transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:60px;">${esc(sc.title)}</div>` : ''}
        <div class="arch-card depth-mid" style="padding:26px 32px 28px;overflow:visible;${focusBlur > 0.08 ? `filter:blur(${focusBlur.toFixed(2)}px);` : ''}">
          <div style="display:flex;justify-content:space-between;font-family:'IBM Plex Mono',monospace;font-size:15px;font-weight:600;letter-spacing:0.12em;color:var(--muted);padding-bottom:14px;border-bottom:1px solid var(--border);margin-bottom:18px;">
            <span>${esc(sc.doc_header || 'FILING EXCERPT // SECTION 4.2')}</span>
            <span>${esc(sc.doc_date || 'PUBLIC RECORD')}</span>
          </div>
          <div style="font-size:21px;line-height:1.44;color:var(--muted);opacity:0.78;margin-bottom:18px;">${esc(beforeTxt)}</div>
          <div style="position:relative;background:var(--surface);border:1px solid var(--border);border-left:5px solid var(--accent);border-radius:var(--card-radius);padding:24px 28px;box-shadow:var(--shadow-lifted);transform:translateY(${(-zoomP * 6).toFixed(1)}px) scale(${(0.98 + zoomP * 0.030).toFixed(3)});">
            ${sc.callout && zoomP > 0.40 ? `<div style="position:absolute;right:18px;top:-18px;padding:5px 14px;border-radius:var(--card-radius);background:var(--accent);color:var(--accent-fg);font-family:'IBM Plex Mono',monospace;font-size:15px;font-weight:700;letter-spacing:0.12em;text-transform:uppercase;">${esc(sc.callout)}</div>` : ''}
            <div style="font-family:'Newsreader',Georgia,serif;font-size:34px;font-weight:600;line-height:1.26;color:var(--ink);">
              <span class="rough-hi-wrap">${renderRoughHighlightSVG(hiP, markerCol)}${esc(sc.clause || sc.quote || '')}</span>
            </div>
          </div>
          <div style="font-size:21px;line-height:1.44;color:var(--muted);opacity:0.74;margin-top:20px;">${esc(afterTxt)}</div>
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 15. MAP_ROUTE / GEO_CARD
    if (stype === 'map_route' || stype === 'geo_card') {
      const mapSrc = assets[`art:${idx}`];
      const prog = easeOut((lt - 0.12) / Math.max(0.9, meta.dur * 0.56));
      const Wm = 796, Hm = 516;
      const pins = (sc.pins || []).slice(0, 4).map(p => ({
        x: Wm * clamp(Number(p.x ?? 0.5), 0.11, 0.89),
        y: Hm * clamp(Number(p.y ?? 0.5), 0.15, 0.85),
        label: String(p.label || '').toUpperCase(),
        sub: String(p.sub || ''),
      }));
      let routeD = '';
      if (pins.length >= 2) {
        routeD = `M ${pins[0].x.toFixed(1)} ${pins[0].y.toFixed(1)}`;
        for (let i = 0; i < pins.length - 1; i++) {
          const mx = (pins[i].x + pins[i + 1].x) / 2;
          const my = (pins[i].y + pins[i + 1].y) / 2 - 66;
          routeD += ` Q ${mx.toFixed(1)} ${my.toFixed(1)} ${pins[i + 1].x.toFixed(1)} ${pins[i + 1].y.toFixed(1)}`;
        }
      }
      const midPin = pins.length >= 2 ? {
        x: (pins[0].x + pins[pins.length - 1].x) / 2,
        y: Math.min(...pins.map(p => p.y)) - 34,
      } : null;

      return `<div class="sc-wrap" style="padding-top:8px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:60px;">${esc(sc.title)}</div>` : ''}
        <div class="arch-card depth-mid" style="padding:12px;">
          <div style="position:relative;width:100%;height:${Hm}px;border-radius:12px;overflow:hidden;background:${isDarkTheme(tkey, false) ? '#1A2942' : '#EFE8D8'};">
            ${mapSrc ? `<img src="${mapSrc}" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;opacity:0.88;" />` : ''}
            <svg viewBox="0 0 ${Wm} ${Hm}" style="position:absolute;inset:0;width:100%;height:100%;">
              ${!mapSrc ? (() => {
                const reg = String(sc.region || 'world').toLowerCase();
                const landFill = isDarkTheme(tkey, false) ? '#253B5E' : '#DFD4BC';
                const landStroke = isDarkTheme(tkey, false) ? '#3A5886' : '#B9A98A';
                const paths = reg === 'us'
                  ? `<path d="M 90 120 L 245 106 L 445 112 L 560 122 L 665 114 L 724 148 L 690 232 L 620 286 L 598 362 L 542 396 L 495 342 L 420 356 L 355 412 L 298 370 L 210 340 L 116 286 L 78 198 Z" fill="${landFill}" stroke="${landStroke}" stroke-width="2" />`
                  : reg === 'europe'
                  ? `<path d="M 155 370 L 185 280 L 245 245 L 222 180 L 278 148 L 350 164 L 402 105 L 488 92 L 545 152 L 642 150 L 705 240 L 650 326 L 562 345 L 492 388 L 430 338 L 358 375 L 285 352 L 210 402 Z" fill="${landFill}" stroke="${landStroke}" stroke-width="2" />`
                  : `<path d="M 62 118 L 154 96 L 236 128 L 254 198 L 214 248 L 156 264 L 112 222 L 72 174 Z M 196 278 L 256 286 L 288 346 L 266 436 L 222 468 L 196 410 L 182 332 Z M 356 108 L 468 96 L 512 158 L 456 196 L 372 186 Z M 368 206 L 462 204 L 516 276 L 474 398 L 418 418 L 386 332 L 354 268 Z M 486 112 L 672 106 L 742 182 L 702 272 L 618 294 L 538 258 L 486 194 Z M 638 344 L 722 346 L 740 412 L 672 428 L 628 386 Z" fill="${landFill}" stroke="${landStroke}" stroke-width="2" />`;
                return Array.from({ length: 9 }, (_, i) => `<line x1="${i * 96}" y1="0" x2="${i * 96}" y2="${Hm}" stroke="var(--border)" stroke-width="1.1" opacity="0.48" />`).join('') +
                  Array.from({ length: 6 }, (_, i) => `<line x1="0" y1="${i * 96}" x2="${Wm}" y2="${i * 96}" stroke="var(--border)" stroke-width="1.1" opacity="0.48" />`).join('') +
                  paths +
                  `<text x="18" y="28" fill="var(--muted)" font-family="IBM Plex Mono" font-size="14" opacity="0.82">${esc(sc.coords_label || '40.7128° N // 74.0060° W')}</text>`;
              })() : ''}
              ${routeD ? `<path d="${routeD}" fill="none" stroke="${accent}" stroke-width="5" stroke-dasharray="14 9" stroke-linecap="round" opacity="0.95"
                style="clip-path:inset(0 ${((1 - prog) * 100).toFixed(1)}% 0 0);" />` : ''}
              ${pins.map((p, i) => {
                const thr = pins.length > 1 ? (i / (pins.length - 1)) * 0.78 : 0;
                if (prog < thr) return '';
                return `<circle cx="${p.x}" cy="${p.y}" r="18" fill="${accent}" opacity="0.28" />
                        <circle cx="${p.x}" cy="${p.y}" r="8.5" fill="${accent}" stroke="#FFF" stroke-width="3" />`;
              }).join('')}
            </svg>
            ${pins.map((p, i) => {
              const thr = pins.length > 1 ? (i / (pins.length - 1)) * 0.78 : 0;
              if (prog < thr || !p.label) return '';
              const leftPx = clamp(p.x - 84, 12, Wm - 196);
              const topPx = p.y < Hm - 92 ? p.y + 20 : p.y - 78;
              return `<div style="position:absolute;left:${leftPx.toFixed(0)}px;top:${topPx.toFixed(0)}px;background:rgba(16,23,36,0.92);border:2px solid ${accent};border-radius:8px;padding:6px 12px;box-shadow:0 6px 18px rgba(0,0,0,0.3);">
                <div style="font-family:'IBM Plex Mono',monospace;font-size:15px;font-weight:700;color:#F7F3EA;letter-spacing:0.08em;white-space:nowrap;">${esc(p.label)}</div>
                ${p.sub ? `<div style="font-size:14px;color:#CBD5E1;margin-top:2px;white-space:nowrap;">${esc(p.sub)}</div>` : ''}
              </div>`;
            }).join('')}
            ${sc.route_label && midPin && prog > 0.65 ? `
              <div style="position:absolute;left:${clamp(midPin.x - 88, 16, Wm - 196).toFixed(0)}px;top:${Math.max(16, midPin.y).toFixed(0)}px;background:${accent};color:var(--accent-fg);padding:7px 16px;border-radius:9px;font-family:'IBM Plex Mono',monospace;font-size:16px;font-weight:700;letter-spacing:0.1em;box-shadow:0 8px 20px rgba(0,0,0,0.25);">${esc(sc.route_label)}</div>` : ''}
          </div>
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 16. MATCH_CUT
    if (stype === 'match_cut') {
      const rawFrames = sc.frames || sc.cards || [sc.headline || 'LOOK CLOSER', 'EXACT MATH', 'HIDDEN COST'];
      const frames = rawFrames.map(f => (typeof f === 'string' ? { text: f } : f));
      const n = Math.max(1, frames.length);
      const fi = Math.min(n - 1, Math.floor((lt / Math.max(meta.dur, 0.1)) * n));
      const card = frames[fi];
      const styles = [
        { bg: '#141F33', fg: '#F7F3EA', acc: '#F2C56B', rot: -1.4 },
        { bg: '#F7F3EA', fg: '#161F30', acc: '#C62828', rot: 1.2 },
        { bg: '#C62828', fg: '#FFFFFF', acc: '#F2C56B', rot: -0.9 },
        { bg: '#EFE7D4', fg: '#161F30', acc: '#8C5E08', rot: 1.5 },
      ];
      const stC = styles[fi % styles.length];
      const localStep = (lt - (fi * meta.dur / n));
      const pop = spring(localStep + 0.08, 280, 17);
      const cutSrc = assets[`cutout:${idx}`] || assets[`art:${idx}`];

      return `<div class="sc-wrap" style="padding-top:16px;justify-content:center;">
        ${renderKickerHTML(sc)}
        <div class="match-cut-card depth-front" style="height:680px;background:${card.bg || stC.bg};color:${card.fg || stC.fg};border-color:${stC.acc};transform:rotate(${stC.rot}deg) scale(${(0.92 + 0.08 * pop).toFixed(3)});">
          ${card.kicker ? `<div style="font-family:'IBM Plex Mono',monospace;font-size:19px;letter-spacing:0.14em;color:${stC.acc};margin-bottom:22px;text-transform:uppercase;">${esc(card.kicker)}</div>` : ''}
          ${cutSrc && fi === n - 1 ? `<img src="${cutSrc}" style="max-height:240px;max-width:480px;object-fit:contain;margin-bottom:20px;filter:drop-shadow(0 16px 22px rgba(0,0,0,0.22));" />` : ''}
          <div style="font-family:'Instrument Serif',serif;font-size:${String(card.text || '').length > 24 ? 84 : 112}px;line-height:0.98;letter-spacing:-0.015em;">
            ${esc(card.text || '')}
          </div>
          ${card.sub ? `<div style="font-family:'Inter',sans-serif;font-size:28px;margin-top:24px;opacity:0.84;">${esc(card.sub)}</div>` : ''}
        </div>
      </div>`;
    }

    // 17. DESK_COLLAGE
    if (stype === 'desk_collage') {
      const items = (sc.polaroids || sc.items || []).slice(0, 3);
      const cutSrc = assets[`cutout:${idx}`] || assets[`art:${idx}`];
      const slots = [
        { left: 18, top: 20, w: 382, h: 350, rot: -4.2 },
        { left: 416, top: 62, w: 382, h: 350, rot: 3.4 },
        { left: 196, top: 290, w: 424, h: 316, rot: -1.6 },
      ];
      return `<div class="sc-wrap" style="padding-top:6px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:58px;margin-bottom:10px;">${esc(sc.title)}</div>` : ''}
        <div style="position:relative;width:100%;height:652px;perspective:1200px;">
          ${items.map((it, i) => {
            const sl = slots[i % slots.length];
            const pe = spring(vt - i * 0.24, 185, 17);
            const imgSrc = assets[`desk:${idx}:${i}`] || cutSrc || '';
            const dy = (1 - pe) * 44;
            return `<div class="polaroid depth-mid" style="left:${sl.left}px;top:${(sl.top + dy).toFixed(1)}px;width:${sl.w}px;height:${sl.h}px;transform:rotate(${sl.rot}deg) rotateX(${((1 - pe) * 14).toFixed(1)}deg);opacity:${clamp(pe * 1.4, 0, 1).toFixed(2)};z-index:${i + 2};">
              <div class="masking-tape"></div>
              <div style="width:100%;height:calc(100% - 12px);background:#EFE9DC;display:flex;align-items:center;justify-content:center;overflow:hidden;">
                ${imgSrc ? `<img class="polaroid-img" src="${imgSrc}" />` : `<div style="font-family:'Instrument Serif',serif;font-size:54px;color:#161F30;padding:16px;text-align:center;">${esc(it.value || it.label || '')}</div>`}
              </div>
              <div class="polaroid-cap">${esc(it.caption || it.label || '')}</div>
            </div>`;
          }).join('')}
          ${!items.length && cutSrc ? `<div class="polaroid depth-mid" style="left:92px;top:36px;width:640px;height:520px;transform:rotate(-2.2deg);">
            <div class="masking-tape"></div>
            <img class="polaroid-img" src="${cutSrc}" />
            <div class="polaroid-cap">${esc(sc.caption || sc.subtext || 'Exhibit Archive')}</div>
          </div>` : ''}
          ${sc.callout_pin ? renderCalloutPinSVG(sc.callout_pin, lt, accent, 0.32, 824, 652) : ''}
          ${beatPins.map(bp => lt >= Number(bp.at_s || 0) ? renderCalloutPinSVG(bp, lt, accent, Number(bp.at_s || 0), 824, 652) : '').join('')}
        </div>
      </div>`;
    }

    // 18. STATEMENT_SHOCK
    if (stype === 'statement_shock') {
      const rows = (sc.rows || sc.items || []).slice(0, 5);
      const focusP = easeOut((lt - 0.34) / 0.45);
      const circP = easeOut((lt - (beatCircle ? beatCircle.at_s : ev.hi_delay)) / 0.42);
      const dash = 460;
      return `<div class="sc-wrap" style="padding-top:8px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:58px;">${esc(sc.title)}</div>` : ''}
        <div class="statement-card depth-mid">
          <div style="display:flex;justify-content:space-between;align-items:center;padding-bottom:14px;border-bottom:2.5px solid var(--ink);margin-bottom:10px;">
            <div>
              <div style="font-family:'IBM Plex Mono',monospace;font-size:18px;font-weight:700;letter-spacing:0.1em;color:var(--ink);text-transform:uppercase;">${esc(sc.issuer || 'MONTHLY STATEMENT // ITEMIZED')}</div>
              <div style="font-family:'IBM Plex Mono',monospace;font-size:14px;color:var(--muted);margin-top:3px;">${esc(sc.account_ref || 'ACCT #4910-882 • VERIFIED RECORD')}</div>
            </div>
            <div style="padding:6px 12px;border-radius:6px;background:var(--alt);border:1.5px solid var(--border);font-family:'IBM Plex Mono',monospace;font-size:14px;color:var(--muted);">${esc(sc.date || '2026')}</div>
          </div>
          ${rows.map(r => {
            const flag = Boolean(r.highlight || r.flagged);
            const dimCls = (!flag && focusP > 0.35) ? 'dimmed' : '';
            const flgCls = (flag && focusP > 0.25) ? 'flagged' : '';
            return `<div class="stmt-row ${dimCls} ${flgCls}">
              <div style="display:flex;flex-direction:column;">
                <span style="font-weight:${flag ? 700 : 500};color:${flag ? 'var(--accent)' : 'var(--ink)'};">${esc(r.label)}</span>
                ${r.note ? `<span style="font-size:16px;color:var(--muted);margin-top:2px;">${esc(r.note)}</span>` : ''}
              </div>
              <div style="position:relative;font-family:'IBM Plex Mono',monospace;font-weight:700;font-size:24px;color:${flag ? 'var(--accent)' : 'var(--ink)'};padding:4px 10px;">
                ${esc(r.value)}
                ${flag && circP > 0.04 ? `<svg viewBox="0 0 180 64" preserveAspectRatio="none" style="position:absolute;left:-14px;top:-10px;width:calc(100% + 28px);height:calc(100% + 20px);pointer-events:none;overflow:visible;">
                  <path d="M 24 10 C 86 2, 168 6, 172 32 C 175 56, 98 62, 26 56 C 4 54, 4 16, 36 10" fill="none" stroke="${accent}" stroke-width="5" stroke-linecap="round"
                        stroke-dasharray="${dash}" stroke-dashoffset="${(dash * (1 - circP)).toFixed(1)}" />
                </svg>` : ''}
              </div>
            </div>`;
          }).join('')}
          ${sc.callout && circP > 0.45 ? `<div style="margin-top:16px;display:inline-flex;align-items:center;gap:10px;padding:10px 18px;border-radius:10px;background:var(--accent);color:var(--accent-fg);font-family:'IBM Plex Mono',monospace;font-size:17px;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;">● &nbsp;${esc(sc.callout)}</div>` : ''}
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 19. RACE_COUNTER
    if (stype === 'race_counter') {
      const prog = easeOut((lt - 0.12) / Math.max(1.0, meta.dur * 0.56));
      const lv = Number(sc.left_value ?? 0.38), rv = Number(sc.right_value ?? 5.75);
      const maxV = Math.max(lv, rv, 1e-6);
      const lCur = lv * prog, rCur = rv * prog;
      const fmtVal = (v, raw, pre, suf) => `${pre || ''}${Number.isInteger(raw) ? Math.round(v).toLocaleString('en-US') : v.toFixed(2)}${suf || ''}`;
      const lStr = fmtVal(lCur, lv, sc.left_prefix ?? sc.prefix ?? '$', sc.left_suffix ?? sc.suffix ?? '');
      const rStr = fmtVal(rCur, rv, sc.right_prefix ?? sc.prefix ?? '$', sc.right_suffix ?? sc.suffix ?? '');
      const lPct = clamp((lCur / maxV) * 100, 3, 100);
      const rPct = clamp((rCur / maxV) * 100, 3, 100);
      const rWin = rv >= lv;
      const badgeP = spring(lt - meta.dur * 0.56, 260, 15);

      return `<div class="sc-wrap" style="padding-top:8px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:60px;">${esc(sc.title)}</div>` : ''}
        <div class="race-grid depth-mid" style="height:496px;">
          <div class="race-col ${!rWin ? 'winner' : ''}">
            <div>
              <div style="font-family:'IBM Plex Mono',monospace;font-size:17px;letter-spacing:0.1em;color:var(--muted);text-transform:uppercase;">${esc(sc.left_label || 'BASELINE')}</div>
              <div style="font-family:'Instrument Serif',serif;font-size:72px;line-height:1.02;color:${!rWin ? 'var(--accent)' : 'var(--ink)'};margin-top:10px;font-variant-numeric:tabular-nums;">${esc(lStr)}</div>
            </div>
            <div style="height:256px;display:flex;align-items:flex-end;justify-content:center;padding-top:14px;">
              <div style="width:128px;height:${lPct.toFixed(1)}%;border-radius:14px 14px 6px 6px;background:${!rWin ? 'var(--accent)' : 'var(--border)'};"></div>
            </div>
          </div>
          <div class="race-col ${rWin ? 'winner' : ''}">
            <div>
              <div style="font-family:'IBM Plex Mono',monospace;font-size:17px;letter-spacing:0.1em;color:${rWin ? 'var(--accent)' : 'var(--muted)'};text-transform:uppercase;">${esc(sc.right_label || 'ACTUAL')}</div>
              <div style="font-family:'Instrument Serif',serif;font-size:72px;line-height:1.02;color:${rWin ? 'var(--accent)' : 'var(--ink)'};margin-top:10px;font-variant-numeric:tabular-nums;">${esc(rStr)}</div>
            </div>
            <div style="height:256px;display:flex;align-items:flex-end;justify-content:center;padding-top:14px;">
              <div style="width:128px;height:${rPct.toFixed(1)}%;border-radius:14px 14px 6px 6px;background:${rWin ? 'var(--accent)' : 'var(--border)'};"></div>
            </div>
          </div>
        </div>
        ${sc.delta_badge && badgeP > 0.05 ? `
          <div style="align-self:center;margin-top:18px;padding:12px 28px;border-radius:999px;background:var(--accent);color:var(--accent-fg);font-family:'IBM Plex Mono',monospace;font-size:21px;font-weight:700;letter-spacing:0.12em;text-transform:uppercase;box-shadow:var(--shadow-lifted);transform:scale(${(0.8 + 0.2 * badgeP).toFixed(3)});">
            ${esc(sc.delta_badge)}
          </div>` : ''}
      </div>`;
    }

    // ==================== 6 NEW v8.0 VIRAL ARCHETYPES (21-26) ====================

    // 21. CHAT_THREAD (SMS / Bank Alert / Corporate Memo / Slack Leak)
    if (stype === 'chat_thread' || stype === 'notification_shock') {
      const msgs = (sc.messages || sc.items || []).slice(0, 5);
      const stepS = Math.min(0.62, Math.max(0.28, (meta.dur * 0.68) / Math.max(1, msgs.length)));
      return `<div class="sc-wrap" style="padding-top:8px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:58px;">${esc(sc.title)}</div>` : ''}
        <div class="chat-shell depth-mid">
          <div class="chat-header">
            <span style="color:var(--ink);">● &nbsp;${esc(sc.channel || 'VERIFIED THREAD // EXHIBIT')}</span>
            <span style="color:var(--muted);">${esc(sc.date || 'TODAY')}</span>
          </div>
          <div class="chat-body">
            ${msgs.map((m, mi) => {
              const tIn = (idx === 0 && mi <= 1) ? mi * 0.05 : mi * stepS;
              if (lt < tIn && mi > (idx === 0 ? 1 : 0)) return '';
              const me = spring(vt - tIn, 230, 18);
              const side = String(m.side || (mi % 2 === 0 ? 'incoming' : 'outgoing')).toLowerCase();
              const flag = Boolean(m.highlight || m.flagged);
              const cls = flag ? 'flagged' : (side === 'outgoing' || side === 'right' ? 'outgoing' : 'incoming');
              return `<div class="chat-bubble ${cls}" style="transform:translateY(${((1 - me) * 18).toFixed(1)}px) scale(${(0.95 + 0.05 * me).toFixed(3)});opacity:${clamp(me * 1.4, 0, 1).toFixed(2)};">
                ${(m.sender || m.time) ? `<div class="chat-meta">${esc(m.sender || '')}${m.sender && m.time ? '  •  ' : ''}${esc(m.time || '')}</div>` : ''}
                <div style="font-weight:${flag ? 700 : 500};">${esc(m.text || m.label || '')}</div>
              </div>`;
            }).join('')}
          </div>
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 22. SEARCH_BAR (Johnny Harris / Vox Investigative Search + Lifted Filing Card)
    if (stype === 'search_bar' || stype === 'browser_receipt') {
      const fullQ = String(sc.query || sc.headline || 'SEC 10-K hidden fees');
      const typeP = clamp((vt - 0.04) / Math.min(1.05, meta.dur * 0.36), 0, 1);
      const shownQ = fullQ.slice(0, Math.max(1, Math.round(fullQ.length * typeP)));
      const resP = spring(vt - (idx === 0 ? 0.04 : Math.min(0.85, meta.dur * 0.28)), 200, 18);
      const hiP = easeOut((lt - Math.max(ev.hi_delay, 0.95)) / 0.45);
      const blink = Math.floor(lt * 3) % 2 === 0;
      const snip = String(sc.snippet || sc.clause || '');
      let snipHtml = esc(snip);
      if (sc.highlight && hiP > 0.04) {
        const ndl = String(sc.highlight);
        const pos = snip.toLowerCase().indexOf(ndl.toLowerCase());
        if (pos !== -1) {
          snipHtml = `${esc(snip.slice(0, pos))}<span style="background:linear-gradient(to right,var(--hi-marker) ${(hiP * 100).toFixed(0)}%,transparent ${(hiP * 100).toFixed(0)}%);border-radius:4px;padding:0 3px;font-weight:700;color:var(--ink);">${esc(snip.slice(pos, pos + ndl.length))}</span>${esc(snip.slice(pos + ndl.length))}`;
        }
      }
      return `<div class="sc-wrap" style="padding-top:12px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:58px;">${esc(sc.title)}</div>` : ''}
        <div class="search-input-box depth-mid">
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="var(--accent)" stroke-width="2.8" stroke-linecap="round"><circle cx="11" cy="11" r="7" /><line x1="16.5" y1="16.5" x2="21" y2="21" /></svg>
          <div class="search-query-text">${esc(shownQ)}${typeP < 1 || blink ? '<span class="search-cursor"></span>' : ''}</div>
        </div>
        ${resP > 0.04 ? `
          <div class="search-result-card depth-front" style="transform:translateY(${((1 - resP) * 32).toFixed(1)}px);opacity:${clamp(resP * 1.4, 0, 1).toFixed(2)};">
            <div style="display:flex;justify-content:space-between;align-items:center;font-family:'IBM Plex Mono',monospace;font-size:15px;letter-spacing:0.09em;color:var(--muted);margin-bottom:10px;text-transform:uppercase;">
              <span>${esc(sc.result_url || 'SEC.GOV // ARCHIVAL FILING')}</span>
              <span style="color:var(--accent);font-weight:700;">${esc(sc.result_tag || 'VERIFIED')}</span>
            </div>
            <div style="font-family:'Instrument Serif',serif;font-size:46px;line-height:1.08;color:var(--ink);margin-bottom:14px;">${esc(sc.result_title || sc.title || '')}</div>
            <div style="font-size:24px;line-height:1.45;color:var(--muted);">${snipHtml}</div>
            ${sc.callout ? `<div style="margin-top:20px;display:inline-flex;padding:9px 18px;border-radius:10px;background:var(--accent);color:var(--accent-fg);font-family:'IBM Plex Mono',monospace;font-size:17px;font-weight:700;letter-spacing:0.1em;text-transform:uppercase;">${esc(sc.callout)}</div>` : ''}
          </div>` : ''}
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 23. TIMELINE_SCRUBBER (Horizontal Cinematic Decade Scrubber)
    if (stype === 'timeline_scrubber' || stype === 'scrubber') {
      const stops = (sc.stops || sc.milestones || sc.steps || []).slice(0, 6);
      const n = Math.max(1, stops.length);
      const prog = clamp((lt - 0.08) / Math.max(0.8, meta.dur * 0.72), 0, 1);
      const activeIdx = Math.min(n - 1, Math.floor(prog * n));
      const cur = stops[activeIdx] || { year: '2026', title: '', value: '', desc: '' };
      const needlePct = n > 1 ? (10 + (80 * (activeIdx / (n - 1)))) : 50;

      return `<div class="sc-wrap" style="padding-top:10px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:58px;">${esc(sc.title)}</div>` : ''}
        <div class="scrubber-rail-wrap depth-mid">
          <div style="position:absolute;left:40px;right:40px;top:64px;height:4px;background:var(--border);border-radius:2px;">
            <div style="height:100%;width:${((activeIdx / Math.max(1, n - 1)) * 100).toFixed(1)}%;background:var(--accent);border-radius:2px;"></div>
          </div>
          <div style="position:relative;display:flex;justify-content:space-between;align-items:center;padding:30px 12px 0;">
            ${stops.map((st, si) => {
              const isAct = si === activeIdx;
              const isPast = si <= activeIdx;
              return `<div style="display:flex;flex-direction:column;align-items:center;gap:12px;">
                <div style="width:${isAct ? 22 : 14}px;height:${isAct ? 22 : 14}px;border-radius:50%;background:${isPast ? 'var(--accent)' : 'var(--surface)'};border:3px solid ${isPast ? 'var(--accent)' : 'var(--border)'};box-shadow:${isAct ? '0 0 0 8px rgba(198,40,40,0.18)' : 'none'};"></div>
                <div style="font-family:'IBM Plex Mono',monospace;font-size:${isAct ? 20 : 16}px;font-weight:700;color:${isAct ? 'var(--accent)' : 'var(--muted)'};">${esc(st.year || st.num || `0${si + 1}`)}</div>
              </div>`;
            }).join('')}
          </div>
          <div style="position:absolute;left:${needlePct.toFixed(1)}%;top:10px;width:3px;height:26px;background:var(--accent);transform:translateX(-1.5px);"></div>
        </div>
        <div class="scrubber-card depth-front">
          <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:14px;">
            <span style="font-family:'IBM Plex Mono',monospace;font-size:20px;font-weight:700;letter-spacing:0.11em;color:var(--accent);">${esc(cur.year || cur.num || '')}</span>
            ${cur.value ? `<span style="font-family:'Instrument Serif',serif;font-size:58px;line-height:1;color:var(--accent);font-variant-numeric:tabular-nums;">${esc(cur.value)}</span>` : ''}
          </div>
          <div style="font-family:'Instrument Serif',serif;font-size:48px;line-height:1.08;color:var(--ink);margin-bottom:12px;">${esc(cur.title || '')}</div>
          ${cur.desc ? `<div style="font-size:24px;line-height:1.38;color:var(--muted);">${esc(cur.desc)}</div>` : ''}
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 24. EXPLODED_VIEW (Hero Cutout + 2-4 Sequential Radial Callout Pins + X-Ray)
    if (stype === 'exploded_view' || stype === 'layered_anatomy') {
      const cutSrc = assets[`cutout:${idx}`] || assets[`art:${idx}`] || '';
      const xrSrc = assets[`xray:${idx}`] || '';
      const pins = (sc.pins || sc.callouts || []).slice(0, 4);
      const xrayOn = Boolean(sc.xray || beatXray);
      const xrayStart = beatXray ? Number(beatXray.at_s) : (ev.xray_at ?? meta.dur * 0.36);
      const xrayP = xrayOn ? easeOut((lt - xrayStart) / 0.72) : 0;
      const bob = Math.sin(lt * 1.9) * 3.5;

      return `<div class="sc-wrap" style="padding-top:6px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:56px;margin-bottom:6px;">${esc(sc.title)}</div>` : ''}
        <div class="exploded-stage">
          <div style="position:relative;display:inline-flex;align-items:center;justify-content:center;transform:translate3d(0,${bob.toFixed(2)}px,0);">
            ${cutSrc ? `<img class="cutout-img" src="${cutSrc}" style="max-height:460px;max-width:560px;" />` : `<div class="arch-card" style="width:320px;height:320px;display:flex;align-items:center;justify-content:center;font-family:'Instrument Serif',serif;font-size:48px;">${esc(sc.object_label || 'EXHIBIT')}</div>`}
            ${cutSrc && xrayOn && xrSrc && xrayP > 0.01 ? `<img class="cutout-img" src="${xrSrc}" style="position:absolute;inset:0;max-height:460px;max-width:560px;clip-path:inset(0 ${(100 - xrayP * 100).toFixed(2)}% 0 0);filter:none;" />` : ''}
            ${xrayOn && xrayP > 0.02 && xrayP < 0.99 ? `<div class="xray-laser" style="left:${(xrayP * 100).toFixed(2)}%;"></div>` : ''}
          </div>
          ${pins.map((p, pi) => renderCalloutPinSVG(p, lt, accent, p.at_s != null ? Number(p.at_s) : (0.18 + pi * 0.42), 824, 580)).join('')}
          ${beatPins.map(bp => lt >= Number(bp.at_s || 0) ? renderCalloutPinSVG(bp, lt, accent, Number(bp.at_s || 0), 824, 580) : '').join('')}
        </div>
        ${sc.verdict ? `<div class="sc-sub" style="margin-top:6px;text-align:center;color:var(--ink);font-weight:600;">${esc(sc.verdict)}</div>` : ''}
      </div>`;
    }

    // 25. KINETIC_TYPE (Full-Stage Apple Editorial Word-Synced Typographic Slam)
    if (stype === 'kinetic_type' || stype === 'type_slam') {
      const lines = (sc.lines || [sc.headline || sc.title || plan.title || 'LOOK CLOSER']).slice(0, 4);
      const n = Math.max(1, lines.length);
      const step = (meta.dur * 0.68) / n;
      return `<div class="sc-wrap" style="padding-top:16px;">
        ${renderKickerHTML(sc)}
        <div class="kinetic-stage">
          ${lines.map((ln, li) => {
            const obj = typeof ln === 'string' ? { text: ln } : ln;
            const tIn = obj.at_s != null ? Number(obj.at_s) : li * step;
            if (lt < tIn && li > 0) return '';
            const sp = spring(lt - tIn + (li === 0 && idx === 0 ? 0.25 : 0), 260, 17);
            const hi = Boolean(obj.accent || obj.highlight || li === n - 1);
            const sz = String(obj.text || '').length > 18 ? 78 : 108;
            return `<div class="kinetic-line" style="font-size:${sz}px;margin-bottom:12px;color:${hi ? 'var(--accent)' : 'var(--ink)'};font-style:${hi ? 'italic' : 'normal'};transform:translateY(${((1 - sp) * 26).toFixed(1)}px) scale(${(0.94 + 0.06 * sp).toFixed(3)});opacity:${clamp(sp * 1.4, 0, 1).toFixed(2)};">
              ${esc(obj.text || '')}
            </div>`;
          }).join('')}
          ${sc.subtext ? `<div class="sc-sub" style="margin-top:22px;font-size:28px;">${esc(sc.subtext)}</div>` : ''}
        </div>
      </div>`;
    }

    // 26. RANKING_LADDER (Animated Tiered Pyramid / Leaderboard Save Magnet)
    if (stype === 'ranking_ladder' || stype === 'pyramid' || stype === 'leaderboard') {
      const tiers = (sc.tiers || sc.items || sc.bars || []).slice(0, 5);
      const n = Math.max(1, tiers.length);
      return `<div class="sc-wrap" style="padding-top:8px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:58px;">${esc(sc.title)}</div>` : ''}
        <div class="ladder-wrap depth-mid">
          ${tiers.map((tr, ti) => {
            const ordIdx = sc.pyramid ? (n - 1 - ti) : ti;
            const pe = spring(vt - 0.04 - ordIdx * 0.12, 210, 18);
            const isTop = Boolean(tr.highlight) || ti === 0;
            const widthPct = sc.pyramid ? (58 + (ti / Math.max(1, n - 1)) * 42) : 100;
            const op = idx === 0 && ti === 0 ? Math.max(0.92, clamp(pe * 1.4, 0, 1)) : clamp(pe * 1.4, 0, 1);
            return `<div class="ladder-tier ${isTop ? 'top-tier' : ''}" style="width:${widthPct.toFixed(1)}%;transform:translateY(${((1 - pe) * 20).toFixed(1)}px);opacity:${op.toFixed(2)};">
              <div style="display:flex;align-items:center;gap:16px;min-width:0;">
                <span style="font-family:'IBM Plex Mono',monospace;font-size:20px;font-weight:700;opacity:${isTop ? 1 : 0.7};">${esc(tr.rank || `#${ti + 1}`)}</span>
                <span style="font-family:'Instrument Serif',serif;font-size:38px;line-height:1.05;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;">${esc(tr.label || tr.title || '')}</span>
              </div>
              <span style="font-family:'IBM Plex Mono',monospace;font-size:22px;font-weight:700;white-space:nowrap;margin-left:14px;">${esc(tr.value ?? tr.display ?? '')}</span>
            </div>`;
          }).join('')}
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 27. WORD_ACT_OUT (Act Out Meaning On Exact Spoken Word — split | dodge | shrink | drop | redact)
    if (stype === 'word_act_out' || stype === 'act_out') {
      const heroTxt = String(sc.word || sc.headline || sc.title || 'HIDDEN');
      const eff = String(sc.effect || 'split').toLowerCase();
      const actAt = Number(ev.hi_delay || 0.45);
      const ap = easeOut((lt - actAt) / 0.42);
      let heroHTML = '';
      if (eff === 'split') {
        const half = Math.max(1, Math.floor(heroTxt.length / 2));
        const leftPart = sc.left_word || heroTxt.slice(0, half);
        const rightPart = sc.right_word || heroTxt.slice(half);
        const gap = (ap * 46).toFixed(1);
        const rot = (ap * 4.5).toFixed(2);
        heroHTML = `<div class="actout-hero" style="display:inline-flex;align-items:center;gap:${gap}px;">
          <span style="display:inline-block;transform:rotate(-${rot}deg);">${esc(leftPart)}</span>
          <span style="display:inline-block;width:${(ap * 5).toFixed(1)}px;height:110px;background:var(--accent);opacity:${ap.toFixed(2)};"></span>
          <span style="display:inline-block;color:var(--accent);transform:rotate(${rot}deg);">${esc(rightPart)}</span>
        </div>`;
      } else if (eff === 'dodge') {
        const dx = Math.sin(ap * Math.PI * 3) * 44 * (1 - ap * 0.25);
        heroHTML = `<div class="actout-hero" style="transform:translate3d(${dx.toFixed(1)}px,0,0);color:${ap > 0.2 ? 'var(--accent)' : 'var(--ink)'};">${esc(heroTxt)}</div>`;
      } else if (eff === 'shrink') {
        const scVal = 1.0 - 0.36 * ap;
        heroHTML = `<div class="actout-hero" style="transform:scale(${scVal.toFixed(3)});color:${ap > 0.35 ? 'var(--accent)' : 'var(--ink)'};">${esc(heroTxt)}</div>`;
      } else if (eff === 'drop') {
        const dy = ap * 64;
        const rot = ap * 7.5;
        heroHTML = `<div class="actout-hero" style="transform:translate3d(0,${dy.toFixed(1)}px,0) rotate(${rot.toFixed(2)}deg);color:var(--accent);">${esc(heroTxt)}</div>`;
      } else {
        heroHTML = `<div class="actout-hero" style="position:relative;display:inline-block;">
          ${esc(heroTxt)}
          <span style="position:absolute;left:-8px;top:48%;width:${(ap * 108).toFixed(1)}%;height:10px;background:#C62828;"></span>
        </div>`;
      }
      return `<div class="sc-wrap" style="padding-top:14px;">
        ${renderKickerHTML(sc)}
        <div class="actout-stage">
          ${sc.lead_in ? `<div style="font-family:'IBM Plex Mono',monospace;font-size:21px;letter-spacing:0.11em;color:var(--muted);text-transform:uppercase;">${esc(sc.lead_in)}</div>` : ''}
          ${heroHTML}
          ${sc.subtext ? `<div class="sc-sub" style="max-width:720px;font-size:28px;">${esc(sc.subtext)}</div>` : ''}
          ${sc.badge_after && ap > 0.55 ? `<div style="padding:10px 24px;border-radius:999px;background:var(--accent);color:var(--accent-fg);font-family:'IBM Plex Mono',monospace;font-size:19px;font-weight:700;letter-spacing:0.11em;text-transform:uppercase;">${esc(sc.badge_after)}</div>` : ''}
        </div>
      </div>`;
    }

    // 28. TICKER_TAPE (Bloomberg / Macro Scrolling Tape + Spotlight Metric + Sparkline)
    if (stype === 'ticker_tape' || stype === 'market_scroll') {
      const tickers = (sc.tickers || [
        { sym: 'CPI', val: '+3.4%', neg: true },
        { sym: 'COFFEE', val: '$5.75', neg: true },
        { sym: 'BEANS', val: '$0.38', neg: false },
        { sym: 'MARGIN', val: '15.1X', neg: true },
      ]);
      const shiftX = -((lt * 135) % 520);
      const pts = (sc.sparkline || [22, 26, 25, 34, 48, 62, 88]);
      const xLabels = Array.isArray(sc.sparkline_labels) ? sc.sparkline_labels : [];
      const maxP = Math.max(...pts, 1), minP = Math.min(...pts, 0);
      const spanP = Math.max(1e-5, maxP - minP);
      // Visible immediately at cut +3f (min 22% drawn) so transition frames never show an empty chart box
      const prog = clamp(0.22 + easeOut(lt / Math.max(0.85, meta.dur * 0.55)) * 0.78, 0.22, 1.0);
      const spCoords = pts.map((v, i) => `${(28 + (i / Math.max(1, pts.length - 1)) * 684).toFixed(1)},${(156 - ((v - minP) / spanP) * 124).toFixed(1)}`).join(' ');
      const svgH = xLabels.length >= 2 ? 196 : 176;
      const tickHtml = xLabels.length >= 2
        ? xLabels.map((lbl, i) => {
            const tx = 28 + (i / Math.max(1, xLabels.length - 1)) * 684;
            const anchor = i === 0 ? 'start' : (i === xLabels.length - 1 ? 'end' : 'middle');
            return `<text x="${tx.toFixed(1)}" y="186" text-anchor="${anchor}" fill="var(--muted)" font-family="IBM Plex Mono, monospace" font-size="14" letter-spacing="0.06em">${esc(lbl)}</text>`;
          }).join('')
        : '';
      return `<div class="sc-wrap" style="padding-top:10px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:58px;">${esc(sc.title)}</div>` : ''}
        <div class="ticker-ribbon">
          <div class="ticker-track" style="transform:translate3d(${shiftX.toFixed(1)}px,0,0);">
            ${[...tickers, ...tickers].map(tk => `<span><span style="color:var(--muted);">${esc(tk.sym)}</span> <span style="color:${tk.neg ? 'var(--accent)' : 'var(--teal)'};">${esc(tk.val)}</span></span>`).join('')}
          </div>
        </div>
        <div class="arch-card depth-mid" style="padding:28px 32px;">
          <div style="display:flex;justify-content:space-between;align-items:baseline;margin-bottom:14px;">
            <div>
              <div style="font-family:'IBM Plex Mono',monospace;font-size:17px;letter-spacing:0.1em;color:var(--muted);text-transform:uppercase;">${esc(sc.metric_label || 'LIVE INDEX')}</div>
              <div style="font-family:'Instrument Serif',serif;font-size:96px;line-height:0.98;color:var(--accent);font-variant-numeric:tabular-nums;">${esc(sc.metric_value || sc.value || '+340%')}</div>
            </div>
            ${sc.delta ? `<div style="padding:10px 18px;border-radius:10px;background:var(--accent);color:var(--accent-fg);font-family:'IBM Plex Mono',monospace;font-size:18px;font-weight:700;">${esc(sc.delta)}</div>` : ''}
          </div>
          ${sc.sparkline_title ? `<div style="font-family:'IBM Plex Mono',monospace;font-size:13px;letter-spacing:0.09em;color:var(--muted);text-transform:uppercase;margin-bottom:6px;">${esc(sc.sparkline_title)}</div>` : ''}
          <svg viewBox="0 0 740 ${svgH}" style="width:100%;height:${svgH}px;display:block;">
            <defs><clipPath id="tkClip_${idx}"><rect x="0" y="0" width="${(740 * prog).toFixed(1)}" height="${svgH}" /></clipPath></defs>
            <line x1="24" y1="160" x2="716" y2="160" stroke="var(--border)" stroke-width="2" />
            <g clip-path="url(#tkClip_${idx})">
              <polyline points="${spCoords}" fill="none" stroke="${accent}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" />
            </g>
            ${tickHtml}
          </svg>
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 29. REDACTED_MEMO (Sequential Classified Declassification Peel)
    if (stype === 'redacted_memo' || stype === 'classified_file') {
      const lines = (sc.lines || [
        { text: 'Internal pricing review approved 18% unit reduction.', redact: true },
        { text: 'Retail shelf price unchanged across 4,200 stores.', redact: true, highlight: true },
      ]).slice(0, 5);
      const step = (meta.dur * 0.62) / Math.max(1, lines.length);
      return `<div class="sc-wrap" style="padding-top:8px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:58px;">${esc(sc.title)}</div>` : ''}
        <div class="memo-card depth-mid">
          <div style="display:flex;justify-content:space-between;font-family:'IBM Plex Mono',monospace;font-size:15px;letter-spacing:0.11em;color:var(--muted);padding-bottom:12px;border-bottom:2px solid var(--border);text-transform:uppercase;">
            <span>${esc(sc.memo_header || 'INTERNAL MEMORANDUM // DECLASSIFIED')}</span>
            <span style="color:var(--accent);font-weight:700;">${esc(sc.memo_id || 'REF-042')}</span>
          </div>
          ${lines.map((ln, li) => {
            const obj = typeof ln === 'string' ? { text: ln, redact: true } : ln;
            const peelAt = obj.at_s != null ? Number(obj.at_s) : (0.18 + li * step);
            const peel = obj.redact ? easeOut((lt - peelAt) / 0.36) : 1;
            const isAct = peel > 0.35 && Boolean(obj.highlight);
            return `<div class="memo-line ${isAct ? 'active' : ''}">
              <span style="position:relative;display:inline-block;width:100%;">
                ${esc(obj.text || '')}
                ${obj.redact && peel < 0.98 ? `<span style="position:absolute;right:0;top:2px;bottom:2px;width:${((1 - peel) * 100).toFixed(1)}%;background:var(--ink);border-radius:3px;"></span>` : ''}
              </span>
            </div>`;
          }).join('')}
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 30. SPLIT_EVIDENCE (Hero Physical Cutout + Live Proof Panel — Zero Dead Bands)
    if (stype === 'split_evidence' || stype === 'object_proof') {
      const cutSrc = assets[`cutout:${idx}`] || assets[`art:${idx}`] || '';
      const rows = (sc.items || sc.rows || []).slice(0, 3);
      return `<div class="sc-wrap" style="padding-top:6px;transform:translate3d(0,${yIn.toFixed(2)}px,0);">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:56px;margin-bottom:12px;">${esc(sc.title)}</div>` : ''}
        <div class="split-ev-wrap">
          <div class="split-ev-art depth-front">
            ${cutSrc ? `<img class="cutout-img" src="${cutSrc}" style="max-height:376px;max-width:680px;" />` : `<div class="arch-card" style="width:360px;height:300px;display:flex;align-items:center;justify-content:center;font-family:'Instrument Serif',serif;font-size:54px;">${esc(sc.object_label || 'EXHIBIT')}</div>`}
            ${sc.callout_pin ? renderCalloutPinSVG(sc.callout_pin, lt, accent, 0.25, 824, 390) : ''}
          </div>
          <div class="split-ev-proof depth-mid">
            ${sc.metric ? `<div style="display:flex;justify-content:space-between;align-items:baseline;padding-bottom:10px;border-bottom:2px solid var(--border);">
              <span style="font-family:'IBM Plex Mono',monospace;font-size:17px;letter-spacing:0.1em;color:var(--muted);text-transform:uppercase;">${esc(sc.metric_label || 'VERIFIED GAP')}</span>
              <span style="font-family:'Instrument Serif',serif;font-size:54px;line-height:1;color:var(--accent);">${esc(sc.metric)}</span>
            </div>` : ''}
            ${rows.map((r, ri) => {
              const re = spring(lt - 0.12 - ri * 0.14);
              const hi = Boolean(r.highlight);
              return `<div style="display:flex;justify-content:space-between;align-items:baseline;font-size:23px;opacity:${clamp(re * 1.4, 0, 1).toFixed(2)};transform:translateY(${((1 - re) * 12).toFixed(1)}px);">
                <span style="color:${hi ? 'var(--accent)' : 'var(--ink)'};font-weight:${hi ? 700 : 500};">${esc(r.label || '')}</span>
                <span style="font-family:'IBM Plex Mono',monospace;font-weight:700;color:${hi ? 'var(--accent)' : 'var(--ink)'};">${esc(r.value || '')}</span>
              </div>`;
            }).join('')}
          </div>
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 31. SPATIAL_BOARD / CANVAS_TOUR (Continuous 2.1x Drafting-Table World + Clamped Camera Rig)
    if (stype === 'spatial_board' || stype === 'canvas_tour') {
      const rawNodes = (sc.nodes || sc.clues || sc.steps || []).slice(0, 4);
      const fallbackNodes = [
        { tag: 'CLUE 01', title: 'Sticker Price', value: '$149', desc: 'Displayed at checkout' },
        { tag: 'CLUE 02', title: 'Hidden Line', value: '+$52', desc: 'Added after card entry' },
        { tag: 'VERDICT', title: 'True Total', value: '$201', desc: '+34.9% effective markup', highlight: true },
      ];
      const nodes = rawNodes.length >= 2 ? rawNodes : fallbackNodes;
      const layoutPresets = [
        { x: 110, y: 110, rot: -1.1 },
        { x: 600, y: 310, rot: 0.9 },
        { x: 1060, y: 130, rot: -0.8 },
        { x: 600, y: 570, rot: 0.7 },
      ];
      const nodeW = 396;
      const placed = nodes.map((nd, ni) => {
        const lp = layoutPresets[ni % layoutPresets.length];
        return {
          ...nd,
          x: Number(nd.x ?? lp.x),
          y: Number(nd.y ?? lp.y),
          rot: Number(nd.rot ?? lp.rot),
          cx: Number(nd.x ?? lp.x) + (nodeW / 2),
          cy: Number(nd.y ?? lp.y) + 120,
          imgSrc: assets[`desk:${idx}:${ni}`] || '',
        };
      });

      // Keyframed continuous camera timeline: Node 0 -> Node 1 -> ... -> Final Pull-Back Reveal
      const nStops = placed.length + 1;
      const segDur = Math.max(0.55, meta.dur / nStops);
      const rawSeg = clamp(lt / segDur, 0, nStops - 0.001);
      const sIdx = Math.min(nStops - 1, Math.floor(rawSeg));
      const segFrac = rawSeg - sIdx;
      const moveP = easeInOut(clamp((segFrac - 0.14) / 0.42, 0, 1));

      const camStops = placed.map(p => ({ fx: p.cx, fy: p.cy + 14, z: 1.12 }));
      const minX = Math.min(...placed.map(p => p.x));
      const maxX = Math.max(...placed.map(p => p.x + nodeW));
      const minY = Math.min(...placed.map(p => p.y));
      const maxY = Math.max(...placed.map(p => p.y + 260));
      const spanW = Math.max(820, maxX - minX + 120);
      const spanH = Math.max(540, maxY - minY + 120);
      const overviewZ = clamp(Math.min(770 / spanW, 690 / spanH), 0.48, 0.80);
      camStops.push({ fx: (minX + maxX) / 2, fy: (minY + maxY) / 2, z: overviewZ });

      const fromCam = camStops[Math.max(0, sIdx - 1)];
      const toCam = camStops[sIdx];
      const useInterp = sIdx > 0;
      const fx = useInterp ? fromCam.fx + (toCam.fx - fromCam.fx) * moveP : toCam.fx;
      const fy = useInterp ? fromCam.fy + (toCam.fy - fromCam.fy) * moveP : toCam.fy;
      const cz = useInterp ? fromCam.z + (toCam.z - fromCam.z) * moveP : toCam.z;

      const vpW = 824, vpH = 760;
      const tx = (vpW / 2) - fx * cz;
      const ty = (vpH / 2) - fy * cz;
      const isOverview = sIdx === placed.length;

      // Animated dashed crimson/brass causal strings connecting evidence pins
      const stringsSVG = placed.slice(0, -1).map((a, i) => {
        const b = placed[i + 1];
        const mx = (a.cx + b.cx) / 2;
        const my = (a.cy + b.cy) / 2 - 58;
        const lineP = clamp((lt - (i + 0.45) * segDur) / (segDur * 0.48), 0, 1);
        const dash = 900;
        return `<path d="M ${a.cx} ${a.y + 4} Q ${mx} ${my} ${b.cx} ${b.y + 4}" fill="none" stroke="${accent}" stroke-width="4.5" stroke-dasharray="14 9" stroke-dashoffset="${(dash * (1 - lineP)).toFixed(1)}" opacity="${lineP > 0.02 ? '0.92' : '0'}" />`;
      }).join('');

      return `<div class="sc-wrap" style="padding-top:4px;transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:52px;margin-bottom:12px;">${esc(sc.title)}</div>` : ''}
        <div class="spatial-board-viewport depth-mid">
          <div class="spatial-board-world" style="transform:translate3d(${tx.toFixed(1)}px,${ty.toFixed(1)}px,0) scale(${cz.toFixed(4)});">
            <svg viewBox="0 0 1680 980" style="position:absolute;inset:0;width:1680px;height:980px;pointer-events:none;overflow:visible;">
              ${stringsSVG}
            </svg>
            ${placed.map((nd, ni) => {
              const isAct = isOverview || ni === sIdx;
              const isDim = !isOverview && ni > sIdx;
              const hi = Boolean(nd.highlight);
              return `<div class="sb-node ${isAct ? 'active-focus' : ''} ${isDim ? 'dim-bg' : ''}" style="left:${nd.x}px;top:${nd.y}px;transform:rotate(${nd.rot}deg);${hi ? 'border-top-color:var(--accent);' : ''}">
                <div class="sb-pin"></div>
                ${nd.tag ? `<div style="font-family:'IBM Plex Mono',monospace;font-size:14px;font-weight:700;letter-spacing:0.14em;color:${hi ? 'var(--accent)' : 'var(--ochre)'};text-transform:uppercase;margin-bottom:6px;">${esc(nd.tag)}</div>` : ''}
                ${nd.imgSrc ? `<div style="width:100%;height:142px;margin-bottom:10px;display:flex;align-items:center;justify-content:center;overflow:hidden;"><img src="${nd.imgSrc}" style="max-width:100%;max-height:138px;object-fit:contain;" /></div>` : ''}
                ${nd.value ? `<div style="font-family:'Instrument Serif',serif;font-size:62px;line-height:0.96;color:${hi ? 'var(--accent)' : 'var(--ink)'};margin-bottom:4px;">${esc(nd.value)}</div>` : ''}
                <div style="font-family:'Instrument Serif',serif;font-size:32px;line-height:1.08;color:var(--ink);">${esc(nd.title || '')}</div>
                ${nd.desc ? `<div style="font-family:'Inter',sans-serif;font-size:18px;line-height:1.3;color:var(--muted);margin-top:6px;">${esc(nd.desc)}</div>` : ''}
              </div>`;
            }).join('')}
          </div>
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 32. MAP_3D / ATLAS_ORBIT (Johnny Harris CSS-3D Perspective-Tilted Cartography)
    if (stype === 'map_3d' || stype === 'atlas_orbit') {
      const stops = (sc.stops || sc.pins || [
        { label: sc.origin || 'SHENZHEN', sub: sc.origin_sub || 'BASE ASSEMBLY', x: 24, y: 66 },
        { label: sc.destination || 'GENEVA', sub: sc.dest_sub || 'FINAL STAMP', x: 74, y: 30, highlight: true },
      ]).slice(0, 4);
      const orbitP = clamp(lt / Math.max(meta.dur, 0.1), 0, 1);
      const rotX = 28 - orbitP * 5.5;
      const rotZ = -5.5 + orbitP * 7.0;
      const scale3d = 1.02 + orbitP * 0.045;
      const routeP = easeInOut((lt - 0.18) / Math.max(0.9, meta.dur * 0.56));
      const p0 = stops[0];
      const pLast = stops[stops.length - 1];
      const x1 = Number(p0.x ?? 24) * 8.24;
      const y1 = Number(p0.y ?? 66) * 5.0;
      const x2 = Number(pLast.x ?? 74) * 8.24;
      const y2 = Number(pLast.y ?? 30) * 5.0;
      const cx = (x1 + x2) / 2;
      const cy = Math.min(y1, y2) - 115;
      const dashLen = 1100;
      const lt12 = step12(lt);
      const pulseR = 16 + Math.sin(lt12 * 6.0) * 5;
      const badgeText = sc.route_label || sc.distance || `${stops[0].label} → ${pLast.label}`;

      return `<div class="sc-wrap" style="padding-top:4px;transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:52px;margin-bottom:14px;">${esc(sc.title)}</div>` : ''}
        <div class="map3d-viewport depth-mid">
          <div class="map3d-plane" style="transform:rotateX(${rotX.toFixed(2)}deg) rotateZ(${rotZ.toFixed(2)}deg) scale(${scale3d.toFixed(4)});">
            <svg viewBox="0 0 824 500" style="width:100%;height:100%;display:block;">
              <defs>
                <radialGradient id="m3dGlow_${idx}" cx="50%" cy="48%" r="60%">
                  <stop offset="0%" stop-color="rgba(140,94,8,0.12)" />
                  <stop offset="100%" stop-color="rgba(22,31,48,0.02)" />
                </radialGradient>
              </defs>
              <rect x="0" y="0" width="824" height="500" fill="url(#m3dGlow_${idx})" />
              <!-- Cartographic Topographic Contours & Graticule -->
              ${[100, 200, 300, 400].map(gy => `<line x1="0" y1="${gy}" x2="824" y2="${gy}" stroke="var(--border)" stroke-width="1" stroke-dasharray="4 6" opacity="0.55" />`).join('')}
              ${[140, 280, 420, 560, 700].map(gx => `<line x1="${gx}" y1="0" x2="${gx}" y2="500" stroke="var(--border)" stroke-width="1" stroke-dasharray="4 6" opacity="0.55" />`).join('')}
              <path d="M 38 356 Q 170 250 280 288 T 486 244 T 748 168" fill="none" stroke="var(--border)" stroke-width="2" opacity="0.55" />
              <path d="M 86 410 Q 250 320 412 332 T 764 236" fill="none" stroke="var(--border)" stroke-width="1.5" opacity="0.42" />
              <path d="M 110 175 Q 290 120 448 158 T 740 112" fill="none" stroke="var(--border)" stroke-width="1.5" opacity="0.38" />
              <!-- Ground Shadow of Curved Supply-Chain Arc -->
              <path d="M ${x1.toFixed(1)} ${(y1 + 14).toFixed(1)} Q ${cx.toFixed(1)} ${(cy + 98).toFixed(1)} ${x2.toFixed(1)} ${(y2 + 14).toFixed(1)}"
                    fill="none" stroke="rgba(22,31,48,0.20)" stroke-width="5" stroke-dasharray="${dashLen}" stroke-dashoffset="${(dashLen * (1 - routeP)).toFixed(1)}" />
              <!-- Elevated Vector Route Arc -->
              <path d="M ${x1.toFixed(1)} ${y1.toFixed(1)} Q ${cx.toFixed(1)} ${cy.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}"
                    fill="none" stroke="${accent}" stroke-width="6.5" stroke-linecap="round"
                    stroke-dasharray="${dashLen}" stroke-dashoffset="${(dashLen * (1 - routeP)).toFixed(1)}" />
              <!-- Origin & Destination Brass Rings -->
              ${stops.map((st, si) => {
                const sx = Number(st.x ?? (24 + si * 25)) * 8.24;
                const sy = Number(st.y ?? (64 - si * 16)) * 5.0;
                const hi = Boolean(st.highlight || si === stops.length - 1);
                const sp = easeOut((lt - 0.14 - si * 0.34) / 0.36);
                if (sp <= 0.02) return '';
                return `
                  <circle cx="${sx.toFixed(1)}" cy="${sy.toFixed(1)}" r="${(pulseR * sp).toFixed(1)}" fill="none" stroke="${hi ? accent : 'var(--ochre)'}" stroke-width="2.5" opacity="${(0.55 * sp).toFixed(2)}" />
                  <circle cx="${sx.toFixed(1)}" cy="${sy.toFixed(1)}" r="${(8.5 * sp).toFixed(1)}" fill="${hi ? accent : 'var(--ink)'}" stroke="var(--surface)" stroke-width="3" />
                `;
              }).join('')}
            </svg>
          </div>
          <!-- Altitude-Lifted Crisp Unskewed Pin Flags -->
          ${stops.map((st, si) => {
            const leftPct = clamp(Number(st.x ?? (24 + si * 25)), 16, 78);
            const topPct = clamp(Number(st.y ?? (64 - si * 16)) - 13, 10, 74);
            const sp = spring(lt - 0.18 - si * 0.34, 240, 17);
            const hi = Boolean(st.highlight || si === stops.length - 1);
            return `<div class="map3d-pin-flag" style="left:${leftPct}%;top:${topPct}%;border-left-color:${hi ? 'var(--accent)' : 'var(--ochre)'};opacity:${clamp(sp * 1.5, 0, 1).toFixed(2)};transform:translate(-50%, ${((1 - Math.min(1, sp)) * 14).toFixed(1)}px);">
              <div style="font-family:'IBM Plex Mono',monospace;font-size:17px;font-weight:700;letter-spacing:0.1em;color:${hi ? 'var(--accent)' : 'var(--ink)'};text-transform:uppercase;">${esc(st.label || '')}</div>
              ${st.sub ? `<div style="font-family:'Inter',sans-serif;font-size:14px;color:var(--muted);margin-top:2px;">${esc(st.sub)}</div>` : ''}
            </div>`;
          }).join('')}
          <div class="map3d-route-pill">${esc(String(badgeText).toUpperCase())}</div>
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 33. RECEIPT_TEAR / THERMAL_PRINT (Physical Thermal Printer Slot Extruding Serrated Receipt)
    if (stype === 'receipt_tear' || stype === 'thermal_print') {
      const rows = (sc.items || sc.rows || [
        { label: 'Base Room Rate', value: '$149.00' },
        { label: 'Mandatory Resort Fee', value: '+$52.00', highlight: true },
        { label: 'Occupancy + Fee Tax', value: '+$28.14' },
      ]).slice(0, 6);
      const total = sc.total || { label: 'CHARGED AT CHECKOUT', value: '$229.14' };
      const lt12 = step12(lt);
      const feedProg = easeOut(lt12 / Math.max(1.1, meta.dur * 0.52));
      const slipOffset = (1 - feedProg) * -280;
      const merchant = sc.merchant || sc.header || 'TERMINAL #04 // VERIFIED SLIP';

      return `<div class="sc-wrap" style="padding-top:4px;transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:54px;margin-bottom:16px;">${esc(sc.title)}</div>` : ''}
        <div class="printer-wrap depth-mid">
          <div class="printer-slot">
            <span style="font-family:'IBM Plex Mono',monospace;font-size:14px;font-weight:700;letter-spacing:0.14em;color:#D8D2C5;">${esc(String(merchant).toUpperCase())}</span>
            <div style="display:flex;align-items:center;gap:10px;">
              <span style="font-family:'IBM Plex Mono',monospace;font-size:13px;letter-spacing:0.1em;color:#9EA8BA;">PRINTING</span>
              <span class="printer-slot-led" style="opacity:${(0.45 + 0.55 * ((Math.floor(lt * 8) % 2) ? 1 : 0)).toFixed(2)};"></span>
            </div>
          </div>
          <div class="printer-paper-mask">
            <div class="printer-paper" style="transform:translate3d(0,${slipOffset.toFixed(1)}px,0);">
              <div style="text-align:center;font-family:'IBM Plex Mono',monospace;font-size:15px;letter-spacing:0.14em;color:#525B6B;padding-bottom:14px;border-bottom:2px solid #161F30;margin-bottom:10px;">
                ${esc(String(sc.store_name || sc.header || 'ITEMIZED RECEIPT AUDIT').toUpperCase())}
              </div>
              ${rows.map((r, ri) => {
                const rp = easeOut((lt12 - 0.14 - ri * 0.24) / 0.20);
                const hi = Boolean(r.highlight);
                return `<div class="printer-row${hi ? ' hi' : ''}" style="opacity:${clamp(rp, 0, 1).toFixed(2)};transform:translate3d(0,${((1 - rp) * -10).toFixed(1)}px,0);">
                  <span>${esc(r.label || '')}</span>
                  <span style="font-variant-numeric:tabular-nums;font-weight:${hi ? 700 : 600};">${esc(r.value || '')}</span>
                </div>`;
              }).join('')}
              ${(() => {
                const totDelay = 0.14 + rows.length * 0.24 + 0.12;
                const tp = spring(lt12 - totDelay, 260, 16);
                return `<div class="printer-total" style="opacity:${clamp(tp * 1.5, 0, 1).toFixed(2)};transform:scale(${(0.95 + 0.05 * Math.min(1, tp)).toFixed(3)});">
                  <span style="font-size:21px;letter-spacing:0.08em;">${esc(total.label || 'TOTAL')}</span>
                  <span style="color:#C62828;font-variant-numeric:tabular-nums;">${esc(total.value || '')}</span>
                </div>`;
              })()}
            </div>
          </div>
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 34. XRAY_REVEAL / ANATOMY_SPLIT (Editorial Brushed-Brass Magnifying Loupe X-Ray)
    if (stype === 'xray_reveal' || stype === 'anatomy_split') {
      const baseSrc = assets[`cutout:${idx}`] || assets[`art:${idx}`] || '';
      const xrSrc = assets[`xray:${idx}`] || baseSrc;
      const scanP = clamp((lt - 0.12) / Math.max(1.2, meta.dur * 0.72), 0, 1);
      const easeScan = easeInOut(scanP);
      // Smooth figure-8 / horizontal inspection sweep across the hero object (824x540 stage)
      const lx = 210 + easeScan * 404 + Math.sin(lt * 2.2) * 14;
      const ly = 274 + Math.sin(easeScan * Math.PI * 1.6) * 62;
      const radius = Number(sc.loupe_radius || 122);
      const loupeLabel = sc.loupe_label || sc.callout || 'FORENSIC X-RAY SCAN';

      return `<div class="sc-wrap" style="padding-top:4px;transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:52px;margin-bottom:14px;">${esc(sc.title)}</div>` : ''}
        <div class="loupe-stage depth-mid">
          ${baseSrc
            ? `<img class="loupe-base-img" src="${baseSrc}" />`
            : `<div style="font-family:'Instrument Serif',serif;font-size:66px;color:var(--ink);padding:0 40px;text-align:center;">${esc(sc.headline || sc.label || 'SURFACE LAYER')}</div>`}
          <div class="loupe-xray-layer" style="clip-path:circle(${radius}px at ${lx.toFixed(1)}px ${ly.toFixed(1)}px);">
            ${xrSrc
              ? `<img class="loupe-xray-img" src="${xrSrc}" style="filter:drop-shadow(0 0 14px rgba(242,197,107,0.45));" />`
              : `<div style="font-family:'IBM Plex Mono',monospace;font-size:32px;font-weight:700;letter-spacing:0.1em;color:#F2C56B;text-align:center;padding:0 36px;">${esc(sc.xray_text || 'INTERNAL MECHANISM')}</div>`}
          </div>
          <div class="loupe-ring" style="left:${lx.toFixed(1)}px;top:${ly.toFixed(1)}px;width:${radius * 2 + 4}px;height:${radius * 2 + 4}px;"></div>
          <div class="loupe-tag" style="left:${clamp(lx, 175, 650).toFixed(1)}px;top:${clamp(ly - radius - 48, 16, 460).toFixed(1)}px;">${esc(String(loupeLabel).toUpperCase())}</div>
        </div>
        ${sc.subtext ? `<div class="sc-sub" style="font-size:24px;margin-top:14px;">${esc(sc.subtext)}</div>` : ''}
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 20. STEPS / TIMELINE (Default fallback)
    const items = (sc.steps || sc.milestones || []).slice(0, 4);
    const active = items.length ? Math.min(items.length - 1, Math.floor((lt / Math.max(meta.dur, 0.1)) * items.length)) : 0;
    return `<div class="sc-wrap" style="padding-top:8px;transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
      ${renderKickerHTML(sc)}
      ${sc.title ? `<div class="sc-title" style="font-size:60px;">${esc(sc.title)}</div>` : ''}
      <div style="position:relative;display:flex;flex-direction:column;gap:16px;">
        ${items.map((st, i) => {
          const se = spring(lt - 0.08 - i * 0.13);
          const act = i === active;
          const num = String(st.num || st.year || String(i + 1).padStart(2, '0'));
          return `<div class="depth-mid" style="display:flex;align-items:center;gap:22px;background:${act ? 'var(--surface)' : 'var(--alt)'};border:1px solid ${act ? 'var(--border)' : 'var(--border)'};border-left:${act ? '4px solid var(--accent)' : '1px solid var(--border)'};border-radius:var(--card-radius);padding:${items.length <= 3 ? '20px 26px' : '15px 22px'};box-shadow:${act ? 'var(--shadow-soft)' : 'none'};transform:translateY(${((1 - se) * 16).toFixed(1)}px);">
            <div style="width:72px;height:72px;border-radius:var(--card-radius);background:${act ? 'var(--accent)' : 'var(--surface)'};border:1px solid ${act ? 'var(--accent)' : 'var(--border)'};color:${act ? 'var(--accent-fg)' : 'var(--muted)'};display:flex;align-items:center;justify-content:center;font-family:'IBM Plex Mono',monospace;font-size:${num.length > 2 ? 20 : 26}px;font-weight:700;flex-shrink:0;">${esc(num)}</div>
            <div style="min-width:0;">
              <div style="font-family:'Instrument Serif',serif;font-size:${items.length <= 3 ? 38 : 34}px;line-height:1.08;color:${act ? 'var(--ink)' : 'var(--muted)'};">${esc(st.title || '')}</div>
              ${st.desc ? `<div style="font-size:21px;line-height:1.3;color:var(--muted);margin-top:4px;">${esc(st.desc)}</div>` : ''}
            </div>
          </div>`;
        }).join('')}
      </div>
    </div>`;
  };
})();
