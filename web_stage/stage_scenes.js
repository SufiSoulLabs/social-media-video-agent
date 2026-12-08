/* Exhibit B Apex Studio v15.0 — 18 Elite Broadcast Archetypes + Gouache Living SVG Props + Natural Earth 110m Cartography */
(() => {
  'use strict';

  const EB = window.__EB;
  const M = window.__EB_MOTION || {};
  const {
    clamp, easeOut, easeInOut, smoothstep, spring, step12, esc, escTypo, safeColor, iconSVG, isDarkTheme, getAnnotationStyle,
    getBeats, buildRichHeadlineHTML, buildTrackMatteLinesHTML, sceneExitFactor,
    renderRoughHighlightSVG, renderCurvedArrowSVG, renderKickerHTML,
    renderCalloutPinSVG, renderArtStageHTML, _resolveArtVideoFrame,
  } = EB;

  function richTitle(raw) {
    return escTypo(raw || '').replace(/\*([^*]+)\*/g, '<em style="color:var(--accent);font-style:italic;">$1</em>');
  }

  // v15.0 Living 15fps Multi-Tone Gouache-Washed Editorial SVG Hero Props (gradients, crosshatch, paper-edge rim)
  function renderAnimatedPropSVG(kind, lt12, dark, accent, sizePx = 380, xrayMode = false) {
    const k = String(kind || '').toLowerCase().trim();
    const uid = `${k}_${xrayMode ? 'xr' : 'g'}`;
    const ink = xrayMode ? '#F2C56B' : '#161F30';
    const fillMain = xrayMode ? 'rgba(20,31,51,0.78)' : `url(#apBrass_${uid})`;
    const fillLight = xrayMode ? 'rgba(242,197,107,0.10)' : `url(#apCream_${uid})`;
    const fillMid = xrayMode ? 'rgba(242,197,107,0.18)' : '#EAE0CA';
    const fillSlate = xrayMode ? 'rgba(18,28,46,0.88)' : `url(#apSlate_${uid})`;
    const fillWalnut = xrayMode ? 'rgba(20,31,51,0.82)' : `url(#apWalnut_${uid})`;
    const fillAccent = xrayMode ? '#FF6B57' : (accent || '#C62828');
    const rimHi = xrayMode ? 'rgba(242,197,107,0.45)' : 'rgba(255,252,244,0.68)';
    const strokeW = xrayMode ? 3.8 : 6.2;
    const defs = `<defs>
      <linearGradient id="apBrass_${uid}" x1="12%" y1="4%" x2="88%" y2="96%">
        <stop offset="0%" stop-color="#F5D993" />
        <stop offset="32%" stop-color="#E0B45A" />
        <stop offset="68%" stop-color="#C18724" />
        <stop offset="100%" stop-color="#7E5207" />
      </linearGradient>
      <linearGradient id="apCream_${uid}" x1="10%" y1="0%" x2="90%" y2="100%">
        <stop offset="0%" stop-color="#FFFDF8" />
        <stop offset="56%" stop-color="#F4ECD9" />
        <stop offset="100%" stop-color="#DDD0B4" />
      </linearGradient>
      <linearGradient id="apSlate_${uid}" x1="10%" y1="0%" x2="90%" y2="100%">
        <stop offset="0%" stop-color="#455673" />
        <stop offset="52%" stop-color="#2B374C" />
        <stop offset="100%" stop-color="#172030" />
      </linearGradient>
      <linearGradient id="apWalnut_${uid}" x1="8%" y1="0%" x2="92%" y2="100%">
        <stop offset="0%" stop-color="#A6713A" />
        <stop offset="50%" stop-color="#764920" />
        <stop offset="100%" stop-color="#48290E" />
      </linearGradient>
      <pattern id="apHatch_${uid}" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(38)">
        <line x1="0" y1="0" x2="0" y2="9" stroke="${ink}" stroke-width="1.4" opacity="${xrayMode ? '0.28' : '0.18'}" />
      </pattern>
      <clipPath id="hgTopBulb_${uid}">
        <path d="M -58 -122 C -58 -40, -10 -15, -7 -2 L 7 -2 C 10 -15, 58 -40, 58 -122 Z" />
      </clipPath>
      <clipPath id="hgBotBulb_${uid}">
        <path d="M -7 2 C -10 15, -58 40, -58 122 L 58 122 C 58 40, 10 15, 7 2 Z" />
      </clipPath>
    </defs>`;
    let body = '';

    if (k === 'pocket_watch') {
      const secDeg = ((lt12 * 36) % 360);
      const minDeg = 64 + lt12 * 2.4;
      const hrDeg = 312 + lt12 * 0.25;
      body = `
        <g transform="translate(200,218)">
          <circle cx="0" cy="-162" r="32" fill="none" stroke="${fillMain}" stroke-width="14" />
          <circle cx="0" cy="-162" r="32" fill="none" stroke="${ink}" stroke-width="4" />
          <rect x="-21" y="-142" width="42" height="28" rx="6" fill="${fillMain}" stroke="${ink}" stroke-width="${strokeW * 0.82}" />
          <line x1="-11" y1="-138" x2="-11" y2="-118" stroke="${ink}" stroke-width="2" opacity="0.5" />
          <line x1="0" y1="-138" x2="0" y2="-118" stroke="${ink}" stroke-width="2" opacity="0.5" />
          <line x1="11" y1="-138" x2="11" y2="-118" stroke="${ink}" stroke-width="2" opacity="0.5" />
          <!-- Multi-tone brushed brass case + crescent crosshatch shadow + specular paper rim -->
          <circle cx="0" cy="0" r="128" fill="${fillMain}" stroke="${ink}" stroke-width="${strokeW}" />
          <path d="M 90 -90 A 128 128 0 0 1 -90 90 A 118 118 0 0 0 90 -90 Z" fill="url(#apHatch_${uid})" />
          <path d="M -98 -68 A 120 120 0 0 1 64 -102" fill="none" stroke="${rimHi}" stroke-width="5" stroke-linecap="round" />
          <circle cx="0" cy="0" r="106" fill="${fillLight}" stroke="${ink}" stroke-width="4.2" />
          <circle cx="0" cy="0" r="99" fill="none" stroke="${ink}" stroke-width="1.4" opacity="0.28" />
          ${Array.from({ length: 12 }, (_, ti) => {
            const a = (ti * 30 - 90) * Math.PI / 180;
            const major = ti % 3 === 0;
            const r1 = major ? 80 : 88, r2 = 97;
            return `<line x1="${(Math.cos(a) * r1).toFixed(1)}" y1="${(Math.sin(a) * r1).toFixed(1)}" x2="${(Math.cos(a) * r2).toFixed(1)}" y2="${(Math.sin(a) * r2).toFixed(1)}" stroke="${ink}" stroke-width="${major ? 5.2 : 2.8}" stroke-linecap="round" />`;
          }).join('')}
          <!-- Sub-dial escapement -->
          <circle cx="0" cy="48" r="24" fill="${fillMid}" stroke="${ink}" stroke-width="2.8" />
          <line x1="0" y1="48" x2="${(Math.sin(lt12 * 7.2) * 16).toFixed(1)}" y2="${(48 - Math.cos(lt12 * 7.2) * 16).toFixed(1)}" stroke="${fillAccent}" stroke-width="3.2" stroke-linecap="round" />
          <!-- Tapered Breguet-style hour & minute hands -->
          <polygon points="-4,10 -2,-56 0,-62 2,-56 4,10" fill="${ink}" transform="rotate(${hrDeg.toFixed(1)})" />
          <polygon points="-3,12 -1.6,-80 0,-86 1.6,-80 3,12" fill="${ink}" transform="rotate(${minDeg.toFixed(1)})" />
          <line x1="0" y1="20" x2="0" y2="-88" stroke="${fillAccent}" stroke-width="3.4" stroke-linecap="round" transform="rotate(${secDeg.toFixed(1)})" />
          <circle cx="0" cy="0" r="8.5" fill="${fillAccent}" stroke="${ink}" stroke-width="3" />
          ${xrayMode ? `<circle cx="0" cy="0" r="64" fill="none" stroke="#F2C56B" stroke-width="1.8" stroke-dasharray="6 5" opacity="0.72" /><circle cx="-32" cy="-26" r="26" fill="none" stroke="#3AD2BE" stroke-width="1.6" stroke-dasharray="4 4" opacity="0.65" />` : ''}
        </g>`;
    } else if (k === 'tape_reel') {
      const spinDeg = (lt12 * 48) % 360;
      body = `
        <g transform="translate(200,200)">
          <g transform="rotate(${spinDeg.toFixed(1)})">
            <circle cx="0" cy="0" r="146" fill="${fillMain}" stroke="${ink}" stroke-width="${strokeW}" />
            <circle cx="0" cy="0" r="126" fill="${fillSlate}" stroke="${ink}" stroke-width="3.8" />
            <circle cx="0" cy="0" r="118" fill="url(#apHatch_${uid})" />
            ${[0, 120, 240].map((a, wi) => `
              <path d="M -25 -108 A 110 110 0 0 1 25 -108 L 15 -42 A 44 44 0 0 0 -15 -42 Z"
                    fill="${xrayMode ? 'rgba(242,197,107,0.18)' : (wi === 1 ? '#C65A2B' : '#FAF5E8')}" stroke="${ink}" stroke-width="3.8" transform="rotate(${a})" />
            `).join('')}
            <circle cx="0" cy="0" r="43" fill="${fillMain}" stroke="${ink}" stroke-width="4.5" />
            <circle cx="0" cy="0" r="15" fill="${fillLight}" stroke="${ink}" stroke-width="3.5" />
            ${[0, 120, 240].map(a => `<circle cx="0" cy="-28" r="5" fill="${ink}" transform="rotate(${a})" />`).join('')}
          </g>
          <!-- Static studio keylight specular arc on upper-left rim (does not spin with reel!) -->
          <path d="M -112 -82 A 138 138 0 0 1 72 -118" fill="none" stroke="${rimHi}" stroke-width="4.5" stroke-linecap="round" />
        </g>`;
    } else if (k === 'compass') {
      const needleDeg = 28 + Math.sin(lt12 * 3.8) * 16 + Math.cos(lt12 * 1.9) * 6;
      body = `
        <g transform="translate(200,208)">
          <circle cx="0" cy="-148" r="22" fill="none" stroke="${fillMain}" stroke-width="11" />
          <circle cx="0" cy="-148" r="22" fill="none" stroke="${ink}" stroke-width="3.2" />
          <circle cx="0" cy="0" r="134" fill="${fillMain}" stroke="${ink}" stroke-width="${strokeW}" />
          <path d="M 94 -94 A 134 134 0 0 1 -94 94 A 122 122 0 0 0 94 -94 Z" fill="url(#apHatch_${uid})" />
          <path d="M -100 -72 A 124 124 0 0 1 68 -104" fill="none" stroke="${rimHi}" stroke-width="4.5" stroke-linecap="round" />
          <circle cx="0" cy="0" r="112" fill="${fillLight}" stroke="${ink}" stroke-width="4.2" />
          <circle cx="0" cy="0" r="88" fill="none" stroke="${ink}" stroke-width="1.6" stroke-dasharray="4 6" opacity="0.42" />
          ${Array.from({ length: 8 }, (_, ci) => {
            const a = ci * 45;
            const maj = ci % 2 === 0;
            return `<line x1="0" y1="-108" x2="0" y2="${maj ? -90 : -97}" stroke="${ink}" stroke-width="${maj ? 4.8 : 2.5}" transform="rotate(${a})" />`;
          }).join('')}
          <g transform="rotate(${needleDeg.toFixed(1)})">
            <polygon points="0,-84 16,0 0,14 -16,0" fill="${fillAccent}" stroke="${ink}" stroke-width="3.8" stroke-linejoin="round" />
            <polygon points="0,84 16,0 0,-14 -16,0" fill="${xrayMode ? '#3AD2BE' : fillSlate}" stroke="${ink}" stroke-width="3.8" stroke-linejoin="round" />
            <circle cx="0" cy="0" r="9.5" fill="${fillMain}" stroke="${ink}" stroke-width="3.2" />
          </g>
        </g>`;
    } else if (k === 'hourglass') {
      // Smooth continuous cosine-eased fill cycle + curved bulb clipPaths (zero jagged polygon leaks!)
      const cycle = (lt12 % 6.0) / 6.0;
      const drain = 0.14 + 0.74 * smoothstep(cycle);
      const topY = -114 + drain * 94;
      const botH = 16 + drain * 88;
      body = `
        <g transform="translate(200,200)">
          <rect x="-100" y="-148" width="200" height="22" rx="4" fill="${fillMain}" stroke="${ink}" stroke-width="${strokeW * 0.85}" />
          <rect x="-100" y="126" width="200" height="22" rx="4" fill="${fillMain}" stroke="${ink}" stroke-width="${strokeW * 0.85}" />
          <line x1="-88" y1="-142" x2="72" y2="-142" stroke="${rimHi}" stroke-width="3" stroke-linecap="round" />
          <line x1="-76" y1="-126" x2="-76" y2="126" stroke="${ink}" stroke-width="7.5" />
          <line x1="76" y1="-126" x2="76" y2="126" stroke="${ink}" stroke-width="7.5" />
          <path d="M -64 -126 C -64 -38, -12 -14, -10 0 C -12 14, -64 38, -64 126 L 64 126 C 64 38, 12 14, 10 0 C 12 -14, 64 -38, 64 -126 Z"
                fill="${fillLight}" stroke="${ink}" stroke-width="5" />
          <!-- Clipped top & bottom sand perfectly conforming to curved glass bulb -->
          <g clip-path="url(#hgTopBulb_${uid})">
            <rect x="-64" y="${topY.toFixed(1)}" width="128" height="140" fill="${fillMain}" opacity="0.92" />
            <rect x="0" y="${topY.toFixed(1)}" width="64" height="140" fill="url(#apHatch_${uid})" />
          </g>
          <g clip-path="url(#hgBotBulb_${uid})">
            <polygon points="-64,126 64,126 0,${(124 - botH).toFixed(1)}" fill="${fillMain}" opacity="0.94" />
            <polygon points="0,126 64,126 0,${(124 - botH).toFixed(1)}" fill="url(#apHatch_${uid})" />
          </g>
          <line x1="0" y1="0" x2="0" y2="${(124 - botH).toFixed(1)}" stroke="${fillAccent}" stroke-width="3.6" stroke-dasharray="5 4" stroke-dashoffset="${(-lt12 * 36).toFixed(1)}" />
          <path d="M -48 -110 C -48 -62, -24 -34, -16 -16" fill="none" stroke="${rimHi}" stroke-width="4" stroke-linecap="round" opacity="0.85" />
        </g>`;
    } else if (k === 'metronome') {
      const swing = Math.sin(lt12 * 4.4) * 30;
      body = `
        <g transform="translate(200,216)">
          <polygon points="-108,136 -54,-146 54,-146 108,136" fill="${fillWalnut}" stroke="${ink}" stroke-width="${strokeW}" stroke-linejoin="round" />
          <polygon points="0,136 0,-146 54,-146 108,136" fill="url(#apHatch_${uid})" />
          <line x1="-46" y1="-138" x2="-96" y2="118" stroke="${rimHi}" stroke-width="3.5" stroke-linecap="round" opacity="0.55" />
          <polygon points="-42,108 -26,-116 26,-116 42,108" fill="${fillLight}" stroke="${ink}" stroke-width="4" />
          ${[-88, -56, -24, 8, 40, 72].map(y => `<line x1="-18" y1="${y}" x2="18" y2="${y}" stroke="${ink}" stroke-width="2" opacity="0.38" />`).join('')}
          <rect x="-124" y="122" width="248" height="24" rx="4" fill="${fillMain}" stroke="${ink}" stroke-width="5.5" />
          <g transform="translate(0,92) rotate(${swing.toFixed(1)})">
            <line x1="0" y1="0" x2="0" y2="-212" stroke="${ink}" stroke-width="6.5" stroke-linecap="round" />
            <polygon points="-20,-134 20,-134 14,-104 -14,-104" fill="${fillAccent}" stroke="${ink}" stroke-width="3.8" />
            <line x1="-14" y1="-128" x2="14" y2="-128" stroke="${rimHi}" stroke-width="2.5" />
          </g>
          <circle cx="0" cy="92" r="10.5" fill="${fillMain}" stroke="${ink}" stroke-width="3.8" />
        </g>`;
    } else {
      return '';
    }
    return `<svg class="anim-prop-svg" viewBox="0 0 400 400" width="${sizePx}" height="${sizePx}" aria-hidden="true">${defs}${body}</svg>`;
  }

  EB.buildSceneHTML = function buildSceneHTML(idx, sc, meta, lt, ev, plan, assets, tkey, accent) {
    const rawType = String(sc.type || 'title').toLowerCase();
    const LEGACY_ALIAS = { dossier: 'receipt_tear', receipt: 'receipt_tear', split_evidence: 'receipt_tear', object_proof: 'receipt_tear', map_route: 'map_3d', geo_card: 'map_3d', desk_collage: 'spatial_board', flow: 'spatial_board', diagram: 'spatial_board', exploded_view: 'xray_reveal', layered_anatomy: 'xray_reveal', split_reveal: 'xray_reveal', redacted_memo: 'document_zoom', classified_file: 'document_zoom', word_act_out: 'kinetic_type', act_out: 'kinetic_type', scale: 'compare', balance: 'compare' };
    const isMetricAlias = ['bars', 'bar_chart', 'race_counter', 'ticker_tape', 'market_scroll', 'unit_grid', 'waffle'].includes(rawType);
    const stype = LEGACY_ALIAS[rawType] || (isMetricAlias ? ((Array.isArray(sc.points) && sc.points.length) || (Array.isArray(sc.values) && sc.values.length) ? 'chart' : 'stat') : rawType);
    const isLast = idx >= ((plan.scenes || []).length - 1);
    const isF0 = idx === 0 && lt < 0.08;
    const vt = lt + (idx === 0 ? 0.24 : 0);
    // Frame 0 100% settled across ALL 18 archetypes for instant muted scroll-stop
    const e1 = idx === 0 ? 1 : spring(vt);
    const e2 = idx === 0 ? 1 : spring(vt - 0.11);
    const e3 = idx === 0 ? 1 : spring(vt - 0.22);
    const exF = sceneExitFactor(lt, meta.dur, isLast);
    const yIn = (1 - e1) * 20 - exF * 14;
    const exitOp = (1 - exF * 0.28).toFixed(3);
    const isNarrow = document.getElementById('root') && (document.getElementById('root').classList.contains('sz-tiktok') || document.getElementById('root').classList.contains('sz-universal'));
    const stageW = isNarrow ? 696 : 824;
    const dark = isDarkTheme(tkey, Boolean(assets[`bg:${idx}`]));

    const beatXray = getBeats(ev, 'xray')[0] || null;
    const beatPins = getBeats(ev, 'callout');
    const beatCircle = getBeats(ev, 'circle')[0] || null;
    const beatStrike = getBeats(ev, 'strike')[0] || null;
    const beatUnderline = getBeats(ev, 'underline')[0] || null;

    // 1. TITLE / HERO / ART (Track-Matte Line Reveals + ep002 Monumental Masthead + Living Animated Props)
    if (['title', 'hero', 'hook_title', 'cta_outro', 'art'].includes(stype)) {
      const hasBg = Boolean(assets[`bg:${idx}`]);
      const animProp = sc.animated_prop ? String(sc.animated_prop).toLowerCase() : '';
      const hasArt = Boolean(animProp || assets[`cutout:${idx}`] || assets[`art:${idx}`] || (assets[`vid_frames:${idx}`] && assets[`vid_frames:${idx}`].length));
      const headline = sc.headline || sc.quote || sc.title || plan.title || '';
      const layoutMode = String(sc.layout || '').toLowerCase();
      const lt12 = step12(lt);
      const hiDelay = beatCircle ? beatCircle.at_s : (beatStrike ? beatStrike.at_s : ev.hi_delay);
      const useUnderline = Boolean(sc.underline || beatUnderline);
      const uProg = isF0 ? 1 : easeOut(((beatUnderline ? lt : vt) - (beatUnderline ? beatUnderline.at_s : 0.20)) / 0.42);
      const subP = idx === 0 ? 1 : spring(vt - 0.24, 200, 19);

      const renderHeroProp = (boxH) => {
        if (animProp) {
          const bob = Math.sin(lt12 * 2.1) * 4.0;
          const shScale = (1.0 - bob * 0.016).toFixed(3);
          const shOp = clamp(0.88 + bob * 0.03, 0.62, 1.0).toFixed(2);
          return `<div class="cutout-stage depth-front" style="height:${boxH}px;--sh-scale:${shScale};--sh-op:${shOp};">
            <div style="transform:translate3d(0,${bob.toFixed(2)}px,0);">${renderAnimatedPropSVG(animProp, lt12, dark, accent, Math.min(430, boxH - 12), false)}</div>
          </div>`;
        }
        return renderArtStageHTML(idx, sc, meta, lt, ev, assets, accent, boxH, beatXray, beatPins);
      };

      // ep002 Champion Monumental Centered Masthead Layout (layout: "masthead")
      if (layoutMode === 'masthead') {
        const mSize = headline.length <= 16 ? 104 : (headline.length <= 32 ? 84 : 68);
        return `<div class="masthead-wrap" style="transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
          ${renderKickerHTML(sc)}
          <div class="masthead-hl" style="font-size:${mSize}px;">
            ${buildTrackMatteLinesHTML(headline, vt, hiDelay, {
              instant: idx === 0,
              fontSize: mSize,
              maxLinePx: stageW * 0.94,
              strike: Boolean(sc.strike || (beatStrike && lt >= beatStrike.at_s)),
              circle: String(sc.annotate || '').toLowerCase() === 'circle' || Boolean(beatCircle && lt >= beatCircle.at_s),
              annotationStyle: getAnnotationStyle(sc),
            })}
          </div>
          ${sc.ribbon ? `<div class="thesis-ribbon">${escTypo(sc.ribbon)}</div>` : ''}
          ${sc.subtext ? `<div class="sc-sub" style="margin-top:14px;max-width:86%;opacity:${clamp(subP * 1.5, 0, 1).toFixed(2)};">${escTypo(sc.subtext)}</div>` : ''}
          ${hasArt ? `<div class="tabletop-prop">${renderHeroProp(450)}</div>` : ''}
        </div>`;
      }

      const hlSize = hasArt ? (headline.length > 42 ? 64 : 76) : (headline.length < 44 ? 92 : 76);
      const wrapCls = (hasBg && !hasArt) ? 'sc-wrap sc-top-align' : 'sc-wrap';
      const topStyle = (hasBg && !hasArt) ? 'padding-top:34px;' : '';

      return `<div class="${wrapCls}" style="${topStyle}transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${hasArt ? renderHeroProp(456) : ''}
        <div class="rich-hl" style="font-size:${hlSize}px;">
          ${buildTrackMatteLinesHTML(headline, vt, hiDelay, {
            instant: idx === 0,
            fontSize: hlSize,
            maxLineChars: hlSize >= 86 ? 21 : 27,
            strike: Boolean(sc.strike || (beatStrike && lt >= beatStrike.at_s)),
            circle: String(sc.annotate || '').toLowerCase() === 'circle' || Boolean(beatCircle && lt >= beatCircle.at_s),
            annotationStyle: getAnnotationStyle(sc),
          })}
        </div>
        ${useUnderline ? `
          <svg class="ink-boil" viewBox="0 0 420 20" style="width:min(360px, 85%);height:18px;margin-top:10px;overflow:visible;">
            <path d="M 2 12 Q 210 4 418 12" fill="none" stroke="${accent}" stroke-width="6" stroke-linecap="round"
                  stroke-dasharray="430" stroke-dashoffset="${(430 * (1 - uProg)).toFixed(1)}" />
          </svg>` : `<div class="sc-rule" style="width:${Math.round(200 * uProg)}px;"></div>`}
        ${sc.subtext ? `<div class="sc-sub" style="opacity:${clamp(subP * 1.5, 0, 1).toFixed(2)};transform:translate3d(0,${((1 - Math.min(1.04, subP)) * 12).toFixed(1)}px,0);">${escTypo(sc.subtext)}</div>` : ''}
      </div>`;
    }

    // 2. STAT / BIG_STAT (Crisp 0.65s Settle + Working Horizontal Swiss Proportional Bar for 2–3 Segments)
    if (stype === 'stat' || stype === 'big_stat') {
      const hasArt = Boolean(assets[`cutout:${idx}`] || assets[`art:${idx}`] || (assets[`vid_frames:${idx}`] && assets[`vid_frames:${idx}`].length));
      const val = Number(sc.value ?? 0);
      const revAt = sc.reveal_word ? Number(ev.reveal_at || 0) : 0;
      let numStr, ringP;
      if (lt < revAt) {
        numStr = `${sc.prefix || ''}——${sc.suffix || ''}`;
        ringP = 0;
      } else {
        const p = idx === 0 ? 1 : easeOut((lt - revAt) / 0.65);
        const cur = val * p;
        const fmt = Number.isInteger(val) ? Math.round(cur).toLocaleString('en-US') : cur.toFixed(1);
        numStr = `${sc.prefix || ''}${fmt}${sc.suffix || ''}`;
        ringP = idx === 0 ? 1 : easeOut((lt - revAt) / 0.72);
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
            const barP = idx === 0 ? 1 : easeOut((lt - revAt - 0.14) / 0.52);
            const sum = pctItems.reduce((acc, it) => acc + it.pct, 0) || 100;
            const normFactor = sum > 100 ? (100 / sum) : 1.0;
            return `<div class="stat-prop-wrap">
              <div class="stat-prop-track">
                ${pctItems.map((it, si) => `<div class="stat-prop-seg stat-prop-seg-${si}" style="width:${(it.pct * normFactor * barP).toFixed(2)}%;"></div>`).join('')}
              </div>
              <div class="stat-prop-labels">
                ${pctItems.map((it, si) => `<span style="${si === 1 ? 'color:var(--accent);' : ''}">${esc(it.label)} (${it.pct}%)</span>`).join('')}
              </div>
            </div>`;
          })() : ''}
          ${breakdown.length ? `
            <div style="display:grid;grid-template-columns:repeat(${breakdown.length},1fr);gap:16px;margin-top:20px;padding-top:16px;border-top:1px solid var(--border);">
              ${breakdown.map((b, bi) => {
                const bp = idx === 0 ? 1 : spring(vt - 0.16 - bi * 0.09, 200, 19);
                return `<div style="opacity:${clamp(bp * 1.6, 0, 1).toFixed(2)};transform:translate3d(0,${((1 - Math.min(1.04, bp)) * 12).toFixed(1)}px,0);">
                  <div style="font-family:'Instrument Serif',serif;font-size:38px;line-height:1.05;color:var(--ink);font-variant-numeric:tabular-nums;">${esc(b.value)}</div>
                  <div style="font-family:'IBM Plex Mono',monospace;font-size:15px;font-weight:600;letter-spacing:0.09em;color:var(--muted);margin-top:4px;text-transform:uppercase;">${esc(b.label)}</div>
                </div>`;
              }).join('')}
            </div>` : ''}
        </div>
      </div>`;
    }

    // 3. CHART (Vector SVG Catmull-Rom Spline w/ True Path-Length Draw, Dynamic Baseline & Auto-Sized Callout)
    if (stype === 'chart') {
      const pts = sc.points || (Array.isArray(sc.values) ? sc.values.map((v, i) => (typeof v === 'object' && v !== null ? v : { x: String(i + 1), y: Number(v || 0) })) : []);
      const prog = idx === 0 ? 1 : easeOut((lt - 0.12) / Math.max(0.9, meta.dur * 0.54));
      const Wc = 768, Hc = 472, pl = 86, pr = 34, pt = 44, pb = 62;
      const pw = Wc - pl - pr, ph = Hc - pt - pb;
      const ys = pts.map(p => Number(p.y ?? 0));
      let ymin = ys.length ? Math.min(...ys) : 0;
      let ymax = ys.length ? Math.max(...ys) : 1;
      if (sc.zero_baseline || (ymin >= 0 && ymin < ymax * 0.35)) ymin = 0;
      if (Math.abs(ymax - ymin) < 1e-6) { ymin -= 1; ymax += 1; }
      const padY = (ymax - ymin) * 0.15;
      const lo = ymin >= 0 && ymin - padY < 0 ? 0 : ymin - padY;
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
      const calloutTxt = String(sc.callout || '').toUpperCase();
      const calloutW = clamp(calloutTxt.length * 11 + 36, 148, 320);

      return `<div class="sc-wrap" style="padding-top:8px;transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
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
            </g>
            ${dPath ? `<path pathLength="100" d="${dPath}" fill="none" stroke="${accent}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="100" stroke-dashoffset="${((1 - prog) * 100).toFixed(2)}" />` : ''}
            ${coords.map((c, ci) => {
              const ptThr = coords.length > 1 ? (ci / (coords.length - 1)) : 0;
              if (prog + 0.02 < ptThr) return '';
              return `<circle cx="${c.x}" cy="${c.y}" r="5.5" fill="var(--surface)" stroke="${accent}" stroke-width="3" />`;
            }).join('')}
            ${showCallout ? `
              <line x1="${hiPt.x}" y1="${hiPt.y - 10}" x2="${hiPt.x}" y2="${Math.max(38, hiPt.y - 52)}" stroke="${accent}" stroke-width="2.5" />
              <rect x="${clamp(hiPt.x - calloutW / 2, pl, Wc - calloutW - 14)}" y="${Math.max(6, hiPt.y - 84)}" width="${calloutW}" height="36" rx="3" fill="${accent}" />
              <text x="${clamp(hiPt.x - calloutW / 2, pl, Wc - calloutW - 14) + calloutW / 2}" y="${Math.max(6, hiPt.y - 84) + 24}" text-anchor="middle" fill="var(--accent-fg)" font-family="IBM Plex Mono" font-size="16" font-weight="700">${esc(calloutTxt)}</text>` : ''}
          </svg>
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 4. COMPARE / SPLIT_COMPARE
    if (stype === 'compare' || stype === 'split_compare') {
      const liftWin = isF0 ? 1 : easeOut((lt - meta.dur * 0.42) / 0.48);
      const cards = [
        { lbl: sc.left_label || 'OLD WAY', title: sc.left_title || '', pts: sc.left_points || [], win: false, anim: e2 },
        { lbl: sc.right_label || 'TOP 0.1%', title: sc.right_title || '', pts: sc.right_points || [], win: true, anim: e3 },
      ];
      return `<div class="sc-wrap" style="transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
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
      const barH = (isF0 ? 100 : easeOut(vt / 0.45) * 100).toFixed(1);
      return `<div class="sc-wrap" style="transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        <div class="quote-block" style="position:relative;margin-top:24px;padding-left:38px;">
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

    // 6. NEWSPAPER / CLIPPINGS
    if (stype === 'newspaper' || stype === 'clippings') {
      const clips = (sc.clippings || []).slice(0, 3);
      const angles = [-2.2, 1.8, -0.8];
      const pitch = clips.length > 1 ? Math.min(220, Math.max(165, Math.floor(430 / (clips.length - 1)))) : 0;
      const stackH = clips.length ? ((clips.length - 1) * pitch + 245) : 260;
      const clipStep = Math.max(0.45, Math.min(1.4, (meta.dur * 0.45) / Math.max(1, clips.length)));
      return `<div class="sc-wrap" style="transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:60px;">${richTitle(sc.title)}</div>` : ''}
        <div style="position:relative;height:${stackH}px;margin-top:10px;">
          ${clips.map((cl, ci) => {
            const tIn = ci * clipStep;
            if (!isF0 && lt < tIn && ci > 0) return '';
            if (isF0 && ci > 1) return '';
            const ce = isF0 ? 1 : spring(lt - tIn, 210, 18);
            const hiP = cl.highlight ? (isF0 ? 1 : easeOut((lt - (tIn + 0.35)) / 0.55)) : 0;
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

    // 7. WATERFALL / BRIDGE
    if (stype === 'waterfall' || stype === 'bridge') {
      const steps = (sc.steps || []).slice(0, 6);
      const prog = isF0 ? 1 : easeOut((lt + 0.08) / Math.max(1.0, meta.dur * 0.60));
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
        const bp = isF0 ? 1 : easeOut(prog * 1.38 - i * 0.14);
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
        ${sc.title ? `<div class="sc-title" style="font-size:60px;">${richTitle(sc.title)}</div>` : ''}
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
      const zoomP = isF0 ? 1 : spring(lt - 0.16, 210, 18);
      const hiStart = Math.max(0.22, Number(ev.hi_delay || 0.28));
      const hiP = isF0 ? 1 : easeOut((lt - hiStart) / 0.56);
      const markerCol = isDarkTheme(tkey, false) ? 'rgba(242, 197, 107, 0.34)' : 'rgba(242, 197, 107, 0.54)';
      const beforeTxt = sc.context_before || 'Notwithstanding any prior notice or promotional offer, standard recurring terms apply automatically upon renewal unless cancelled in writing.';
      const afterTxt = sc.context_after || 'Subscriber waives consolidated dispute claims and agrees to revised schedule rates effective on the next billing cycle.';
      const memoLine = Array.isArray(sc.lines) && sc.lines.length ? ((sc.lines.find(l => l && l.highlight) || sc.lines[0]).text || sc.lines[0] || '') : '';
      return `<div class="sc-wrap" style="transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:60px;">${richTitle(sc.title)}</div>` : ''}
        <div class="arch-card depth-mid" style="padding:26px 32px 28px;overflow:visible;${focusBlur > 0.08 ? `filter:blur(${focusBlur.toFixed(2)}px);` : ''}">
          <div style="display:flex;justify-content:space-between;font-family:'IBM Plex Mono',monospace;font-size:15px;font-weight:600;letter-spacing:0.12em;color:var(--muted);padding-bottom:14px;border-bottom:1px solid var(--border);margin-bottom:18px;">
            <span>${esc(sc.doc_header || sc.memo_header || 'FILING EXCERPT // SECTION 4.2')}</span>
            <span>${esc(sc.doc_date || sc.memo_id || 'PUBLIC RECORD')}</span>
          </div>
          <div style="font-size:21px;line-height:1.44;color:var(--muted);opacity:0.78;margin-bottom:18px;">${esc(beforeTxt)}</div>
          <div style="position:relative;background:var(--surface);border:1px solid var(--border);border-left:5px solid var(--accent);border-radius:var(--card-radius);padding:24px 28px;box-shadow:var(--shadow-lifted);transform:translateY(${(-zoomP * 6).toFixed(1)}px) scale(${(0.98 + zoomP * 0.030).toFixed(3)});">
            ${sc.callout && zoomP > 0.40 ? `<div style="position:absolute;right:18px;top:-18px;padding:5px 14px;border-radius:var(--card-radius);background:var(--accent);color:var(--accent-fg);font-family:'IBM Plex Mono',monospace;font-size:15px;font-weight:700;letter-spacing:0.12em;text-transform:uppercase;">${esc(sc.callout)}</div>` : ''}
            <div style="font-family:'Newsreader',Georgia,serif;font-size:34px;font-weight:600;line-height:1.26;color:var(--ink);">
              <span class="rough-hi-wrap">${renderRoughHighlightSVG(hiP, markerCol)}${esc(sc.clause || sc.quote || memoLine)}</span>
            </div>
          </div>
          <div style="font-size:21px;line-height:1.44;color:var(--muted);opacity:0.74;margin-top:20px;">${esc(afterTxt)}</div>
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${esc(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 9. MATCH_CUT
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
      const pop = isF0 ? 1 : spring(localStep + 0.08, 280, 17);
      const cutSrc = assets[`cutout:${idx}`] || assets[`art:${idx}`];
      const safeBg = safeColor(card.bg, stC.bg);
      const safeFg = safeColor(card.fg, stC.fg);

      return `<div class="sc-wrap" style="padding-top:16px;justify-content:center;opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        <div class="match-cut-card depth-front" style="height:680px;background:${safeBg};color:${safeFg};border-color:${stC.acc};transform:rotate(${stC.rot}deg) scale(${(0.92 + 0.08 * pop).toFixed(3)});">
          ${card.kicker ? `<div style="font-family:'IBM Plex Mono',monospace;font-size:19px;letter-spacing:0.14em;color:${stC.acc};margin-bottom:22px;text-transform:uppercase;">${esc(card.kicker)}</div>` : ''}
          ${cutSrc && fi === n - 1 ? `<img src="${cutSrc}" style="max-height:240px;max-width:480px;object-fit:contain;margin-bottom:20px;filter:drop-shadow(0 16px 22px rgba(0,0,0,0.22));" />` : ''}
          <div style="font-family:'Instrument Serif',serif;font-size:${String(card.text || '').length > 24 ? 80 : 108}px;line-height:0.98;letter-spacing:-0.015em;">
            ${esc(card.text || '')}
          </div>
          ${card.sub ? `<div style="font-family:'Inter',sans-serif;font-size:28px;margin-top:24px;opacity:0.84;">${esc(card.sub)}</div>` : ''}
        </div>
      </div>`;
    }

    // 10. STATEMENT_SHOCK
    if (stype === 'statement_shock') {
      const rows = (sc.rows || sc.items || []).slice(0, 5);
      const focusP = isF0 ? 1 : easeOut((lt - 0.34) / 0.45);
      const circP = isF0 ? 1 : easeOut((lt - (beatCircle ? beatCircle.at_s : ev.hi_delay)) / 0.42);
      const dash = 460;
      return `<div class="sc-wrap" style="padding-top:8px;transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:58px;">${richTitle(sc.title)}</div>` : ''}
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

    // 11. CHAT_THREAD (SMS / Bank Alert / Corporate Memo / Slack Leak)
    if (stype === 'chat_thread' || stype === 'notification_shock') {
      const msgs = (sc.messages || sc.items || []).slice(0, 5);
      const stepS = Math.min(0.62, Math.max(0.28, (meta.dur * 0.68) / Math.max(1, msgs.length)));
      return `<div class="sc-wrap" style="padding-top:8px;transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:58px;">${richTitle(sc.title)}</div>` : ''}
        <div class="chat-shell depth-mid">
          <div class="chat-header">
            <span style="color:var(--ink);">● &nbsp;${esc(sc.channel || 'VERIFIED THREAD // EXHIBIT')}</span>
            <span style="color:var(--muted);">${esc(sc.date || 'TODAY')}</span>
          </div>
          <div class="chat-body">
            ${msgs.map((m, mi) => {
              const tIn = (idx === 0 && mi <= 1) ? mi * 0.05 : mi * stepS;
              if (lt < tIn && mi > (idx === 0 ? 1 : 0)) return '';
              const me = (isF0 && mi <= 1) ? 1 : spring(vt - tIn, 230, 18);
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
      const typeP = isF0 ? 1 : clamp((vt - 0.04) / Math.min(1.05, meta.dur * 0.36), 0, 1);
      const shownQ = fullQ.slice(0, Math.max(1, Math.round(fullQ.length * typeP)));
      const resP = isF0 ? 1 : spring(vt - (idx === 0 ? 0.04 : Math.min(0.85, meta.dur * 0.28)), 200, 18);
      const hiP = isF0 ? 1 : easeOut((lt - Math.max(ev.hi_delay, 0.95)) / 0.45);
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
      return `<div class="sc-wrap" style="padding-top:12px;transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:58px;">${richTitle(sc.title)}</div>` : ''}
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

    // 13. KINETIC_TYPE (Full-Stage Apple Editorial Word-Synced Typographic Slam)
    if (stype === 'kinetic_type' || stype === 'type_slam') {
      const lines = (sc.lines || [sc.word || sc.headline || sc.title || plan.title || 'LOOK CLOSER']).slice(0, 4);
      const n = Math.max(1, lines.length);
      const step = (meta.dur * 0.68) / n;
      return `<div class="sc-wrap" style="padding-top:16px;opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        <div class="kinetic-stage">
          ${lines.map((ln, li) => {
            const obj = typeof ln === 'string' ? { text: ln } : ln;
            const tIn = obj.at_s != null ? Number(obj.at_s) : li * step;
            if (lt < tIn && li > 0) return '';
            const sp = (isF0 && li === 0) ? 1 : spring(lt - tIn + (li === 0 && idx === 0 ? 0.25 : 0), 260, 17);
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

    // 14. SPATIAL_BOARD / CANVAS_TOUR (Continuous 2.1x Drafting-Table World + Reading-Hold Weighted Stops + True Path Draw + DOF)
    if (stype === 'spatial_board' || stype === 'canvas_tour') {
      const rawNodes = (sc.nodes || sc.clues || sc.steps || sc.polaroids || sc.items || []).slice(0, 4);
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

      // Reading-hold weighted camera timeline (Klik Anim A12: heavier text nodes hold longer!)
      const stopTexts = placed.map(n => `${n.title || ''} ${n.value || ''} ${n.desc || ''}`).concat(['Overview']);
      const stopStarts = M.computeReadingWeights
        ? M.computeReadingWeights(stopTexts, meta.dur, 0.35)
        : stopTexts.map((_, i) => i * (meta.dur / stopTexts.length));
      const nStops = stopStarts.length;
      let sIdx = 0;
      for (let i = 0; i < nStops; i++) {
        if (lt >= stopStarts[i]) sIdx = i;
      }
      const curStart = stopStarts[sIdx] || 0;
      const nextStart = sIdx + 1 < nStops ? stopStarts[sIdx + 1] : meta.dur;
      const segDur = Math.max(0.45, nextStart - curStart);
      const segFrac = clamp((lt - curStart) / segDur, 0, 1);
      const moveP = easeInOut(clamp((segFrac - 0.08) / 0.44, 0, 1));

      const vpW = stageW, vpH = 740;
      const focusZ = isNarrow ? 1.02 : 1.12;
      const camStops = placed.map(p => ({ fx: p.cx, fy: p.cy + 14, z: focusZ }));
      const minX = Math.min(...placed.map(p => p.x));
      const maxX = Math.max(...placed.map(p => p.x + nodeW));
      const minY = Math.min(...placed.map(p => p.y));
      const maxY = Math.max(...placed.map(p => p.y + 260));
      const spanW = Math.max(820, maxX - minX + 120);
      const spanH = Math.max(540, maxY - minY + 120);
      const overviewZ = clamp(Math.min((vpW - 54) / spanW, (vpH - 70) / spanH), 0.44, 0.78);
      camStops.push({ fx: (minX + maxX) / 2, fy: (minY + maxY) / 2, z: overviewZ });

      const fromCam = camStops[Math.max(0, sIdx - 1)];
      const toCam = camStops[sIdx];
      const useInterp = sIdx > 0;
      const fx = useInterp ? fromCam.fx + (toCam.fx - fromCam.fx) * moveP : toCam.fx;
      const fy = useInterp ? fromCam.fy + (toCam.fy - fromCam.fy) * moveP : toCam.fy;
      const cz = useInterp ? fromCam.z + (toCam.z - fromCam.z) * moveP : toCam.z;

      const tx = (vpW / 2) - fx * cz;
      const ty = (vpH / 2) - fy * cz;
      const isOverview = sIdx === placed.length;

      // Progressive catenary-sag causal yarn strings using pathLength="100"
      const stringsSVG = placed.slice(0, -1).map((a, i) => {
        const b = placed[i + 1];
        const mx = (a.cx + b.cx) / 2;
        const my = (a.cy + b.cy) / 2 + 46;
        const tStart = (stopStarts[i] || 0) + 0.18;
        const lineP = isF0 && i === 0 ? 0.85 : clamp((lt - tStart) / Math.max(0.35, (stopStarts[i + 1] - tStart) * 0.65), 0, 1);
        return `<path d="M ${a.cx} ${a.y + 6} Q ${mx} ${my} ${b.cx} ${b.y + 6}" pathLength="100" fill="none" stroke="${accent}" stroke-width="4.5" stroke-linecap="round" stroke-dasharray="100" stroke-dashoffset="${(100 * (1 - lineP)).toFixed(2)}" opacity="${lineP > 0.02 ? '0.92' : '0'}" />`;
      }).join('');

      return `<div class="sc-wrap" style="padding-top:4px;transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:52px;margin-bottom:12px;">${richTitle(sc.title)}</div>` : ''}
        <div class="spatial-board-viewport depth-mid" style="height:${vpH}px;">
          <div class="spatial-board-world" style="transform:translate3d(${tx.toFixed(1)}px,${ty.toFixed(1)}px,0) scale(${cz.toFixed(4)});">
            <svg viewBox="0 0 1680 980" style="position:absolute;inset:0;width:1680px;height:980px;pointer-events:none;overflow:visible;">
              ${stringsSVG}
            </svg>
            ${placed.map((nd, ni) => {
              const isAct = isOverview || ni === sIdx || (moveP < 0.85 && ni === sIdx - 1);
              const isDim = !isOverview && !isAct;
              const hi = Boolean(nd.highlight);
              return `<div class="sb-node ${isAct ? 'active-focus' : ''} ${isDim ? 'dim-bg depth-back' : ''}" style="left:${nd.x}px;top:${nd.y}px;transform:rotate(${nd.rot}deg);${hi ? 'border-top-color:var(--accent);' : ''}">
                <div class="sb-pin"></div>
                ${nd.tag ? `<div style="font-family:'IBM Plex Mono',monospace;font-size:14px;font-weight:700;letter-spacing:0.14em;color:${hi ? 'var(--accent)' : 'var(--ochre)'};text-transform:uppercase;margin-bottom:6px;">${escTypo(nd.tag)}</div>` : ''}
                ${nd.imgSrc ? `<div style="width:100%;height:142px;margin-bottom:10px;display:flex;align-items:center;justify-content:center;overflow:hidden;"><img src="${nd.imgSrc}" style="max-width:100%;max-height:138px;object-fit:contain;" /></div>` : ''}
                ${nd.value ? `<div style="font-family:'Instrument Serif',serif;font-size:62px;line-height:0.96;color:${hi ? 'var(--accent)' : 'var(--ink)'};margin-bottom:4px;">${escTypo(nd.value)}</div>` : ''}
                <div style="font-family:'Instrument Serif',serif;font-size:32px;line-height:1.08;color:var(--ink);">${escTypo(nd.title || '')}</div>
                ${nd.desc ? `<div style="font-family:'Inter',sans-serif;font-size:18px;line-height:1.3;color:var(--muted);margin-top:6px;">${escTypo(nd.desc)}</div>` : ''}
              </div>`;
            }).join('')}
          </div>
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${escTypo(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 15. MAP_3D / ATLAS_ORBIT (Johnny Harris CSS-3D Natural Earth 110m Cartography + Corrected 3D-Locked Pins + Yarn-Tethered Polaroids)
    if (stype === 'map_3d' || stype === 'atlas_orbit') {
      const rawStops = (sc.stops || sc.pins || [
        { label: sc.origin || 'SHENZHEN', sub: sc.origin_sub || 'BASE ASSEMBLY', lat: 22.5, lon: 114.1 },
        { label: sc.destination || 'GENEVA', sub: sc.dest_sub || 'FINAL STAMP', lat: 46.2, lon: 6.1, highlight: true },
      ]).slice(0, 4);
      const stops = rawStops.map((st, si) => {
        if (st.lat != null && st.lon != null && window.__EB_MAPS && window.__EB_MAPS.latLonToMapXY) {
          const p = window.__EB_MAPS.latLonToMapXY(st.lat, st.lon);
          return { ...st, sx: p.x, sy: p.y };
        }
        const rx = Number(st.x ?? (24 + si * 25));
        const ry = Number(st.y ?? (64 - si * 16));
        const xPct = clamp(rx <= 1.0 ? rx * 100 : rx, 8, 92);
        const yPct = clamp(ry <= 1.0 ? ry * 100 : ry, 14, 86);
        return { ...st, sx: xPct * 8.24, sy: yPct * 5.0 };
      });
      const orbitP = clamp(lt / Math.max(meta.dur, 0.1), 0, 1);
      const rotX = 24 - orbitP * 5.0;
      const rotZ = -4.2 + orbitP * 5.8;
      const scale3d = 1.02 + orbitP * 0.04;
      const routeP = isF0 ? 0.65 : easeInOut((lt - 0.14) / Math.max(0.85, meta.dur * 0.56));
      const pLast = stops[stops.length - 1];
      const lt12 = step12(lt);
      const pulseR = 16 + Math.sin(lt12 * 6.0) * 5;
      const badgeText = sc.route_label || sc.distance || `${stops[0].label} → ${pLast.label}`;
      const mapDark = isDarkTheme(tkey, Boolean(assets[`bg:${idx}`]));
      const mapGeo = window.__EB_MAPS
        ? window.__EB_MAPS.buildMapLayerSVG({ region: sc.region || 'world', dark: mapDark, hatchId: `m3dHatch_${idx}` })
        : null;
      const vbStr = (mapGeo && mapGeo.viewBox) ? mapGeo.viewBox : '0 0 824 500';
      const [vx, vy, vw, vh] = vbStr.split(/\s+/).map(Number);
      const scaleF = clamp(vw / 824, 0.48, 1.0);
      const planeW = stageW + 32;
      const planeH = 672;
      const svgScale = Math.min(planeW / vw, planeH / vh);
      const padX = (planeW - vw * svgScale) / 2;
      const padY = (planeH - vh * svgScale) / 2;
      const projectedStops = stops.map(st => ({
        ...st,
        pinLeftPct: clamp(((padX + (st.sx - vx) * svgScale) / planeW) * 100, 10, 90),
        pinTopPct: clamp(((padY + (st.sy - vy) * svgScale) / planeH) * 100, 18, 86),
      }));

      const nLegs = Math.max(1, projectedStops.length - 1);
      const arcsSVG = projectedStops.slice(0, -1).map((a, li) => {
        const b = projectedStops[li + 1];
        const legP = clamp(routeP * nLegs - li, 0, 1);
        const mx = (a.sx + b.sx) / 2;
        const my = Math.min(a.sy, b.sy) - Math.max(54 * scaleF, Math.hypot(b.sx - a.sx, b.sy - a.sy) * 0.27);
        const shadowDrop = 12 * scaleF;
        const shadowArcDrop = 74 * scaleF;
        const mt = 1 - legP;
        const qx = mt * mt * a.sx + 2 * mt * legP * mx + legP * legP * b.sx;
        const qy = mt * mt * a.sy + 2 * mt * legP * my + legP * legP * b.sy;
        const dqx = 2 * mt * (mx - a.sx) + 2 * legP * (b.sx - mx);
        const dqy = 2 * mt * (my - a.sy) + 2 * legP * (b.sy - my);
        const angDeg = Math.atan2(dqy, dqx) * (180 / Math.PI);
        const ms = 11.5 * scaleF;
        const markerSVG = (legP > 0.04 && legP < 0.99) ? `
          <g transform="translate(${qx.toFixed(1)},${qy.toFixed(1)}) rotate(${angDeg.toFixed(1)})">
            <polygon points="${ms.toFixed(1)},0 ${(-ms * 0.72).toFixed(1)},${(-ms * 0.62).toFixed(1)} ${(-ms * 0.32).toFixed(1)},0 ${(-ms * 0.72).toFixed(1)},${(ms * 0.62).toFixed(1)}"
                     fill="${accent}" stroke="var(--surface)" stroke-width="${(2.0 * scaleF).toFixed(2)}" stroke-linejoin="round" />
          </g>` : '';
        return `
          <path d="M ${a.sx.toFixed(1)} ${(a.sy + shadowDrop).toFixed(1)} Q ${mx.toFixed(1)} ${(my + shadowArcDrop).toFixed(1)} ${b.sx.toFixed(1)} ${(b.sy + shadowDrop).toFixed(1)}"
                pathLength="100" fill="none" stroke="rgba(22,31,48,0.22)" stroke-width="${(4.6 * scaleF).toFixed(2)}" stroke-dasharray="100" stroke-dashoffset="${(100 * (1 - legP)).toFixed(2)}" />
          <path d="M ${a.sx.toFixed(1)} ${a.sy.toFixed(1)} Q ${mx.toFixed(1)} ${my.toFixed(1)} ${b.sx.toFixed(1)} ${b.sy.toFixed(1)}"
                pathLength="100" fill="none" stroke="${accent}" stroke-width="${(5.6 * scaleF).toFixed(2)}" stroke-linecap="round" stroke-dasharray="100" stroke-dashoffset="${(100 * (1 - legP)).toFixed(2)}" />
          ${markerSVG}
        `;
      }).join('');

      const pinnedEntries = projectedStops.map((st, si) => ({
        st, si, img: assets[`map_pin:${idx}:${si}`] || '',
      })).filter(e => Boolean(e.img));

      const tetherSVG = pinnedEntries.length ? `<svg class="map3d-polaroid-tether" viewBox="0 0 ${stageW} 640" width="${stageW}" height="640">
        ${pinnedEntries.map((ent, pi) => {
          const sp = isF0 ? 1 : easeOut((lt - 0.24 - ent.si * 0.28) / 0.36);
          if (sp <= 0.05) return '';
          const px = 18 + pi * 176 + 82;
          const py = 640 - 152;
          const tx = (ent.st.pinLeftPct / 100) * stageW;
          const ty = (ent.st.pinTopPct / 100) * 640;
          const cx = (px + tx) / 2;
          const cy = Math.max(py, ty) - 48;
          return `<path d="M ${px.toFixed(1)} ${py.toFixed(1)} Q ${cx.toFixed(1)} ${cy.toFixed(1)} ${tx.toFixed(1)} ${ty.toFixed(1)}" pathLength="100" fill="none" stroke="${accent}" stroke-width="2.2" stroke-dasharray="6 5" opacity="${(0.76 * sp).toFixed(2)}" />`;
        }).join('')}
      </svg>` : '';

      return `<div class="sc-wrap" style="padding-top:4px;transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:52px;margin-bottom:14px;">${richTitle(sc.title)}</div>` : ''}
        <div class="map3d-viewport depth-mid">
          <div class="map3d-plane" style="transform:rotateX(${rotX.toFixed(2)}deg) rotateZ(${rotZ.toFixed(2)}deg) scale(${scale3d.toFixed(4)});">
            <svg viewBox="${vbStr}" style="width:100%;height:100%;display:block;">
              <defs>
                <radialGradient id="m3dGlow_${idx}" cx="50%" cy="48%" r="60%">
                  <stop offset="0%" stop-color="rgba(140,94,8,0.12)" />
                  <stop offset="100%" stop-color="rgba(22,31,48,0.02)" />
                </radialGradient>
                ${mapGeo ? mapGeo.defs : ''}
              </defs>
              <rect x="${vx}" y="${vy}" width="${vw}" height="${vh}" fill="url(#m3dGlow_${idx})" />
              ${mapGeo ? mapGeo.content : ''}
              ${arcsSVG}
              ${projectedStops.map((st, si) => {
                const hi = Boolean(st.highlight || si === projectedStops.length - 1);
                const sp = isF0 ? 1 : easeOut((lt - 0.10 - si * 0.26) / 0.34);
                if (sp <= 0.02) return '';
                return `
                  <circle cx="${st.sx.toFixed(1)}" cy="${st.sy.toFixed(1)}" r="${(pulseR * scaleF * sp).toFixed(1)}" fill="none" stroke="${hi ? accent : 'var(--ochre)'}" stroke-width="${(2.4 * scaleF).toFixed(2)}" opacity="${(0.55 * sp).toFixed(2)}" />
                  <circle cx="${st.sx.toFixed(1)}" cy="${st.sy.toFixed(1)}" r="${(8.2 * scaleF * sp).toFixed(1)}" fill="${hi ? accent : 'var(--ink)'}" stroke="var(--surface)" stroke-width="${(2.8 * scaleF).toFixed(2)}" />
                `;
              }).join('')}
            </svg>
            <!-- Corrected 3D-Locked Inverse-Billboarded Pin Flags (inverse rotations FIRST, then anchor lift!) -->
            ${projectedStops.map((st, si) => {
              const sp = isF0 ? 1 : spring(lt - 0.14 - si * 0.26, 240, 17);
              const hi = Boolean(st.highlight || si === projectedStops.length - 1);
              const liftY = (1 - Math.min(1, sp)) * 14;
              return `<div class="map3d-pin-anchor" style="left:${st.pinLeftPct.toFixed(2)}%;top:${st.pinTopPct.toFixed(2)}%;opacity:${clamp(sp * 1.5, 0, 1).toFixed(2)};transform:rotateZ(${(-rotZ).toFixed(2)}deg) rotateX(${(-rotX).toFixed(2)}deg) translate3d(-50%,calc(-100% + ${(-14 + liftY).toFixed(1)}px),0);">
                <div class="map3d-pin-flag" style="position:relative;border-left-color:${hi ? 'var(--accent)' : 'var(--ochre)'};">
                  <div style="font-family:'IBM Plex Mono',monospace;font-size:16px;font-weight:700;letter-spacing:0.1em;color:${hi ? 'var(--accent)' : 'var(--ink)'};text-transform:uppercase;white-space:nowrap;">${escTypo(st.label || '')}</div>
                  ${st.sub ? `<div style="font-family:'Inter',sans-serif;font-size:13px;color:var(--muted);margin-top:2px;white-space:nowrap;">${escTypo(st.sub)}</div>` : ''}
                </div>
              </div>`;
            }).join('')}
          </div>
          ${tetherSVG}
          ${pinnedEntries.length ? `<div class="map3d-polaroid-dock">${pinnedEntries.map((ent, pi) => {
            const sp = isF0 ? 1 : spring(lt - 0.22 - ent.si * 0.26, 230, 17);
            const rot = pi % 2 === 0 ? -2.2 : 1.9;
            const scScale = M.enterScale ? M.enterScale(Math.min(1, sp), 0.92).toFixed(3) : (0.92 + 0.08 * Math.min(1, sp)).toFixed(3);
            const cap = ent.st.image_caption || ent.st.sub || ent.st.label || '';
            return `<div class="map3d-polaroid" style="opacity:${clamp(sp * 1.6, 0, 1).toFixed(2)};transform:rotate(${rot}deg) scale(${scScale});">
              <img class="map3d-polaroid-img" src="${ent.img}" />
              <div class="map3d-polaroid-cap">${escTypo(cap)}</div>
            </div>`;
          }).join('')}</div>` : ''}
          <div class="map3d-route-pill">${escTypo(String(badgeText).toUpperCase())}</div>
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${escTypo(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 16. RECEIPT_TEAR / THERMAL_PRINT (Dot-Matrix Thermal Printer + Reading-Hold Timing + Barcode + Final Tear Snap)
    if (stype === 'receipt_tear' || stype === 'thermal_print') {
      const rows = (sc.items || sc.rows || [
        { label: 'Base Room Rate', value: '$149.00' },
        { label: 'Mandatory Resort Fee', value: '+$52.00', highlight: true },
        { label: 'Occupancy + Fee Tax', value: '+$28.14' },
      ]).slice(0, 6);
      const total = sc.total || { label: 'CHARGED AT CHECKOUT', value: '$229.14' };
      const lt12 = step12(lt);
      // Proportion row extrusion to scene duration so total ALWAYS receives >= 0.85s reading hold!
      const feedSpan = Math.min(Math.max(0.8, meta.dur * 0.44), Math.max(0.7, meta.dur - 1.05));
      const rowStep = feedSpan / Math.max(1, rows.length + 1);
      const feedProg = isF0 ? 1 : easeOut(lt12 / Math.max(0.45, feedSpan));
      const totDelay = isF0 ? 0 : (0.10 + rows.length * rowStep);
      const tearP = isF0 ? 0 : spring(lt12 - (totDelay + 0.28), 290, 17);
      const slipOffset = (1 - feedProg) * -220 + tearP * 10;
      const tearRot = tearP * 0.72;
      const merchant = sc.merchant || sc.header || 'TERMINAL #04 // VERIFIED SLIP';
      const barcodeBars = [2, 1, 3, 1, 2, 2, 1, 3, 1, 1, 2, 3, 1, 2, 1, 3, 2, 1, 2, 1, 3, 1, 2, 2, 1, 2, 3, 1];
      let bx = 8;
      const barcodeRects = barcodeBars.map((w, bi) => {
        const out = bi % 2 === 0 ? `<rect x="${bx}" y="0" width="${w * 3}" height="28" fill="#161F30" />` : '';
        bx += w * 3 + 2;
        return out;
      }).join('');

      return `<div class="sc-wrap" style="padding-top:4px;transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:54px;margin-bottom:16px;">${richTitle(sc.title)}</div>` : ''}
        <div class="printer-wrap depth-mid">
          <div class="printer-slot">
            <span style="font-family:'IBM Plex Mono',monospace;font-size:14px;font-weight:700;letter-spacing:0.14em;color:#D8D2C5;">${esc(String(merchant).toUpperCase())}</span>
            <div style="display:flex;align-items:center;gap:10px;">
              <span style="font-family:'IBM Plex Mono',monospace;font-size:13px;letter-spacing:0.1em;color:#9EA8BA;">${tearP > 0.35 ? 'TORN' : 'PRINTING'}</span>
              <span class="printer-slot-led" style="opacity:${(0.45 + 0.55 * ((Math.floor(lt * 8) % 2) ? 1 : 0)).toFixed(2)};"></span>
            </div>
          </div>
          <div class="printer-paper-mask">
            <div class="printer-paper" style="transform:translate3d(0,${slipOffset.toFixed(1)}px,0) rotate(${tearRot.toFixed(2)}deg);">
              <div style="text-align:center;font-family:'IBM Plex Mono',monospace;font-size:15px;letter-spacing:0.14em;color:#525B6B;padding-bottom:14px;border-bottom:2px solid #161F30;margin-bottom:10px;">
                ${escTypo(String(sc.store_name || sc.header || 'ITEMIZED RECEIPT AUDIT').toUpperCase())}
              </div>
              ${rows.map((r, ri) => {
                const rp = isF0 ? 1 : easeOut((lt12 - 0.08 - ri * rowStep) / Math.max(0.16, rowStep * 0.85));
                const hi = Boolean(r.highlight);
                return `<div class="printer-row${hi ? ' hi' : ''}" style="opacity:${clamp(rp, 0, 1).toFixed(2)};transform:translate3d(0,${((1 - rp) * -10).toFixed(1)}px,0);">
                  <span>${escTypo(r.label || '')}</span>
                  <span style="font-variant-numeric:tabular-nums;font-weight:${hi ? 700 : 600};">${esc(r.value || '')}</span>
                </div>`;
              }).join('')}
              ${(() => {
                const tp = isF0 ? 1 : spring(lt12 - totDelay, 260, 16);
                const scT = M.enterScale ? M.enterScale(Math.min(1, tp), 0.94).toFixed(3) : (0.94 + 0.06 * Math.min(1, tp)).toFixed(3);
                return `<div class="printer-total" style="opacity:${clamp(tp * 1.5, 0, 1).toFixed(2)};transform:scale(${scT});">
                  <span style="font-size:21px;letter-spacing:0.08em;">${escTypo(total.label || 'TOTAL')}</span>
                  <span style="color:#C62828;font-variant-numeric:tabular-nums;">${esc(total.value || '')}</span>
                </div>`;
              })()}
              <div class="printer-barcode" style="opacity:${(isF0 ? 0.72 : clamp((lt12 - totDelay) * 2.2, 0, 0.72)).toFixed(2)};">
                <svg viewBox="0 0 ${bx + 8} 28" width="210" height="24" aria-hidden="true">${barcodeRects}</svg>
                <span style="font-family:'IBM Plex Mono',monospace;font-size:11px;letter-spacing:0.18em;color:#525B6B;">AUDIT REF // EB-${String(idx + 1).padStart(2, '0')}94</span>
              </div>
            </div>
          </div>
        </div>
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${escTypo(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 17. XRAY_REVEAL / ANATOMY_SPLIT (Brushed-Brass Magnifying Loupe — Beat-Filtered + Smooth Glide + Video/SVG Support + GPU Transform)
    if (stype === 'xray_reveal' || stype === 'anatomy_split') {
      const animProp = sc.animated_prop ? String(sc.animated_prop).toLowerCase() : '';
      const vidSrc = _resolveArtVideoFrame ? _resolveArtVideoFrame(idx, lt, assets) : '';
      const baseSrc = vidSrc || assets[`cutout:${idx}`] || assets[`art:${idx}`] || assets[`before:${idx}`] || '';
      const xrSrc = assets[`xray:${idx}`] || assets[`after:${idx}`] || baseSrc;
      const lt12 = step12(lt);
      const radius = Number(sc.loupe_radius || (isNarrow ? 108 : 122));
      const padX = Math.min(radius + 22, stageW * 0.28);
      const scanP = clamp((lt - 0.10) / Math.max(1.1, meta.dur * 0.72), 0, 1);
      const easeScan = easeInOut(scanP);
      let lx = padX + easeScan * Math.max(80, stageW - padX * 2) + Math.sin(lt * 2.1) * 12;
      let ly = 270 + Math.sin(easeScan * Math.PI * 1.6) * 58;
      let loupeLabel = sc.loupe_label || sc.callout || 'FORENSIC X-RAY SCAN';

      // Strictly filter to xray/loupe beats only (never hijack circle/underline/camera_focus beats!)
      const xrBeats = (ev.beats || [])
        .filter(b => b && b.x != null && b.y != null && ['xray', 'loupe', ''].includes(String(b.action || '').toLowerCase()))
        .sort((a, b) => Number(a.at_s || 0) - Number(b.at_s || 0));
      if (xrBeats.length) {
        const normPt = (b) => {
          const rx = Number(b.x), ry = Number(b.y);
          return {
            x: clamp((rx <= 1.0 ? rx : rx / 100) * stageW, padX, stageW - padX),
            y: clamp((ry <= 1.0 ? ry : ry / 100) * 540, radius + 16, 540 - radius - 16),
            at: Number(b.at_s || 0),
            label: b.label || b.text || '',
          };
        };
        const pts = xrBeats.map(normPt);
        // Smooth start from resting left-center into pts[0] with zero teleport jump!
        let prev = { x: padX + (stageW - padX * 2) * 0.28, y: 270, at: 0, label: loupeLabel };
        lx = prev.x + Math.sin(lt * 1.8) * 10;
        ly = prev.y + Math.cos(lt * 1.4) * 8;
        for (const pt of pts) {
          if (lt >= pt.at) {
            const p = easeInOut(clamp((lt - pt.at) / 0.44, 0, 1));
            lx = prev.x + (pt.x - prev.x) * p;
            ly = prev.y + (pt.y - prev.y) * p;
            if (pt.label && p > 0.35) loupeLabel = pt.label;
            prev = pt;
          } else {
            break;
          }
        }
      }

      const baseVisual = animProp
        ? renderAnimatedPropSVG(animProp, lt12, dark, accent, 420, false)
        : (baseSrc
            ? `<img class="loupe-base-img" src="${baseSrc}" />`
            : `<div style="font-family:'Instrument Serif',serif;font-size:66px;color:var(--ink);padding:0 40px;text-align:center;">${escTypo(sc.headline || sc.label || 'SURFACE LAYER')}</div>`);
      const xrayVisual = animProp
        ? renderAnimatedPropSVG(animProp, lt12, true, accent, 420, true)
        : (xrSrc
            ? `<img class="loupe-xray-img" src="${xrSrc}" style="filter:drop-shadow(0 0 14px rgba(242,197,107,0.45));" />`
            : `<div style="font-family:'IBM Plex Mono',monospace;font-size:32px;font-weight:700;letter-spacing:0.1em;color:#F2C56B;text-align:center;padding:0 36px;">${escTypo(sc.xray_text || 'INTERNAL MECHANISM')}</div>`);
      const tagX = clamp(lx, 175, stageW - 175);
      const tagY = clamp(ly - radius - 48, 16, 460);

      return `<div class="sc-wrap" style="padding-top:4px;transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
        ${renderKickerHTML(sc)}
        ${sc.title ? `<div class="sc-title" style="font-size:52px;margin-bottom:14px;">${richTitle(sc.title)}</div>` : ''}
        <div class="loupe-stage depth-mid">
          ${baseVisual}
          <div class="loupe-xray-layer" style="clip-path:circle(${radius}px at ${lx.toFixed(1)}px ${ly.toFixed(1)}px);">
            ${xrayVisual}
          </div>
          <div class="loupe-ring" style="left:0;top:0;width:${radius * 2 + 4}px;height:${radius * 2 + 4}px;transform:translate3d(${(lx - radius - 2).toFixed(1)}px,${(ly - radius - 2).toFixed(1)}px,0);"></div>
          <div class="loupe-tag" style="left:0;top:0;transform:translate3d(${tagX.toFixed(1)}px,${tagY.toFixed(1)}px,0) translateX(-50%);">${escTypo(String(loupeLabel).toUpperCase())}</div>
        </div>
        ${sc.subtext ? `<div class="sc-sub" style="font-size:24px;margin-top:14px;">${escTypo(sc.subtext)}</div>` : ''}
        ${sc.source_note ? `<div class="sc-source">SOURCE: ${escTypo(sc.source_note)}</div>` : ''}
      </div>`;
    }

    // 18. STEPS / TIMELINE (Editorial Brass Spine + Frame-0 Settled Default Fallback)
    const items = (sc.steps || sc.milestones || sc.stops || sc.tiers || []).slice(0, 4);
    const active = items.length ? Math.min(items.length - 1, Math.floor((lt / Math.max(meta.dur, 0.1)) * items.length)) : 0;
    return `<div class="sc-wrap" style="padding-top:8px;transform:translate3d(0,${yIn.toFixed(2)}px,0);opacity:${exitOp};">
      ${renderKickerHTML(sc)}
      ${sc.title ? `<div class="sc-title" style="font-size:60px;">${richTitle(sc.title)}</div>` : ''}
      <div style="position:relative;display:flex;flex-direction:column;gap:16px;">
        <div style="position:absolute;left:58px;top:36px;bottom:36px;width:2px;background:var(--border);z-index:0;"></div>
        ${items.map((st, i) => {
          const se = isF0 ? 1 : spring(lt - 0.06 - (M.siblingStaggerSec ? M.siblingStaggerSec(i, 0.11, 41) : i * 0.13));
          const act = i === active;
          const num = String(st.num || st.year || String(i + 1).padStart(2, '0'));
          return `<div class="depth-mid" style="position:relative;z-index:1;display:flex;align-items:center;gap:22px;background:${act ? 'var(--surface)' : 'var(--alt)'};border:1px solid ${act ? 'var(--accent)' : 'var(--border)'};border-left:${act ? '4px solid var(--accent)' : '1px solid var(--border)'};border-radius:var(--card-radius);padding:${items.length <= 3 ? '20px 26px' : '15px 22px'};box-shadow:${act ? 'var(--shadow-soft)' : 'none'};transform:translate3d(0,${((1 - se) * 16).toFixed(1)}px,0);">
            <div style="width:72px;height:72px;border-radius:var(--card-radius);background:${act ? 'var(--accent)' : 'var(--surface)'};border:1px solid ${act ? 'var(--accent)' : 'var(--border)'};color:${act ? 'var(--accent-fg)' : 'var(--muted)'};display:flex;align-items:center;justify-content:center;font-family:'IBM Plex Mono',monospace;font-size:${num.length > 2 ? 20 : 26}px;font-weight:700;flex-shrink:0;">${esc(num)}</div>
            <div style="min-width:0;">
              <div style="font-family:'Instrument Serif',serif;font-size:${items.length <= 3 ? 38 : 34}px;line-height:1.08;color:${act ? 'var(--ink)' : 'var(--muted)'};">${escTypo(st.title || '')}</div>
              ${st.desc ? `<div style="font-size:21px;line-height:1.3;color:var(--muted);margin-top:4px;">${escTypo(st.desc)}</div>` : ''}
            </div>
          </div>`;
        }).join('')}
      </div>
    </div>`;
  };
})();
