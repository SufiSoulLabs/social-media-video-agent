#!/usr/bin/env python3
"""Exhibit B Offline Matte Gouache-Ink Spot-Prop Synthesizer (v12.0).

Zero-cost ($0/mo), 100% deterministic New Yorker / Monocle editorial spot illustrations
(1200x900 4:3 on #F7F3EA cotton paper, #161F30 hand-inked contours, matte ochre/teal/crimson
gouache fills, diagonal crosshatch shading, ZERO text) rendered via headless Chromium SVG->PNG
so episodes never stall when external image generation APIs are offline or capacity-limited.

Supported props (10):
  hotel_key, receipt_roll, brass_scale, pocket_watch, magnifying_glass,
  concierge_bell, vault_lock, coffee_cup, passport_tag, compass_globe

Usage:
  python3 scripts/editorial_art_synth.py --list
  python3 scripts/editorial_art_synth.py hotel_key ./hotel_key.png
  python3 scripts/editorial_art_synth.py --self-test
"""

from __future__ import annotations

import argparse
import base64
import sys
import tempfile
from pathlib import Path

W, H = 1200, 900
PAPER = "#F7F3EA"
INK = "#161F30"
OCHRE = "#C48A24"
OCHRE_DARK = "#8C5E08"
CREAM = "#EFE7D6"
TEAL = "#1B7A6E"
TEAL_DARK = "#0E4F47"
CRIMSON = "#C62828"
SLATE = "#36455E"

PROPS: tuple[str, ...] = (
    "hotel_key",
    "receipt_roll",
    "brass_scale",
    "pocket_watch",
    "magnifying_glass",
    "concierge_bell",
    "vault_lock",
    "coffee_cup",
    "passport_tag",
    "compass_globe",
)

_SVG_DEFS = f"""
  <defs>
    <pattern id="hatch" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(38)">
      <line x1="0" y1="0" x2="0" y2="12" stroke="{INK}" stroke-width="2.2" opacity="0.22" />
    </pattern>
    <pattern id="hatchDense" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(-35)">
      <line x1="0" y1="0" x2="0" y2="8" stroke="{INK}" stroke-width="2.0" opacity="0.28" />
    </pattern>
    <filter id="gouacheShadow" x="-15%" y="-15%" width="130%" height="130%">
      <feDropShadow dx="10" dy="16" stdDeviation="8" flood-color="#161F30" flood-opacity="0.16" />
    </filter>
    <linearGradient id="brassGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#E4BA60" />
      <stop offset="52%" stop-color="{OCHRE}" />
      <stop offset="100%" stop-color="{OCHRE_DARK}" />
    </linearGradient>
    <linearGradient id="paperSlip" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FAF6EC" />
      <stop offset="100%" stop-color="#ECE3D0" />
    </linearGradient>
  </defs>
"""


def _prop_svg_body(prop: str) -> str:
    """Return crisp, zero-text matte gouache + ink SVG vector artwork centered in 1200x900."""
    p = prop.lower().strip()
    if p == "hotel_key":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,455) rotate(-14)">
          <!-- Diamond vintage hotel fob -->
          <polygon points="-250,0 -40,-128 175,0 -40,128" fill="{TEAL}" stroke="{INK}" stroke-width="9" stroke-linejoin="round" />
          <polygon points="-210,0 -40,-100 135,0 -40,100" fill="none" stroke="#E4BA60" stroke-width="5" />
          <polygon points="-40,128 175,0 -40,100" fill="url(#hatch)" />
          <!-- Brass grommet & ring -->
          <circle cx="-170" cy="0" r="24" fill="{PAPER}" stroke="url(#brassGrad)" stroke-width="11" />
          <circle cx="-170" cy="0" r="24" fill="none" stroke="{INK}" stroke-width="4" />
          <circle cx="195" cy="0" r="34" fill="none" stroke="url(#brassGrad)" stroke-width="14" />
          <circle cx="195" cy="0" r="34" fill="none" stroke="{INK}" stroke-width="4" />
          <!-- Antique brass skeleton key -->
          <g transform="translate(205,0) rotate(12)">
            <circle cx="48" cy="0" r="46" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
            <circle cx="48" cy="0" r="18" fill="{PAPER}" stroke="{INK}" stroke-width="6" />
            <rect x="90" y="-14" width="215" height="28" rx="8" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
            <rect x="230" y="14" width="22" height="58" rx="4" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" />
            <rect x="268" y="14" width="22" height="44" rx="4" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" />
            <line x1="110" y1="-4" x2="285" y2="-4" stroke="#FAF6EC" stroke-width="4" opacity="0.55" />
          </g>
          <!-- Decorative red tassel ribbon -->
          <path d="M -250,0 C -310,-28 -345,18 -395,-6" fill="none" stroke="{CRIMSON}" stroke-width="18" stroke-linecap="round" />
          <path d="M -250,0 C -310,-28 -345,18 -395,-6" fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round" />
        </g>"""

    if p == "receipt_roll":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,455)">
          <!-- Rolled paper cylinder -->
          <ellipse cx="-145" cy="-120" rx="88" ry="132" fill="{CREAM}" stroke="{INK}" stroke-width="8" />
          <ellipse cx="-145" cy="-120" rx="40" ry="62" fill="{SLATE}" stroke="{INK}" stroke-width="7" />
          <ellipse cx="-145" cy="-120" rx="18" ry="28" fill="{PAPER}" stroke="{INK}" stroke-width="5" />
          <path d="M -145,-252 L 135,-252 C 185,-252 215,-190 215,-120 L 215,245 L 182,218 L 150,248 L 118,218 L 86,248 L 54,218 L 22,248 L -10,218 L -42,248 L -74,218 L -106,248 L -106,-120 C -106,-195 -122,-240 -145,-252 Z"
                fill="url(#paperSlip)" stroke="{INK}" stroke-width="8" stroke-linejoin="round" />
          <!-- Abstract ink ledger bars (zero text!) -->
          <rect x="-64" y="-185" width="236" height="18" rx="4" fill="{INK}" opacity="0.82" />
          <line x1="-64" y1="-130" x2="90" y2="-130" stroke="{INK}" stroke-width="10" stroke-linecap="round" opacity="0.55" />
          <line x1="126" y1="-130" x2="172" y2="-130" stroke="{INK}" stroke-width="10" stroke-linecap="round" opacity="0.55" />
          <line x1="-64" y1="-78" x2="72" y2="-78" stroke="{INK}" stroke-width="10" stroke-linecap="round" opacity="0.55" />
          <line x1="126" y1="-78" x2="172" y2="-78" stroke="{INK}" stroke-width="10" stroke-linecap="round" opacity="0.55" />
          <!-- Crimson highlighted surcharge band -->
          <rect x="-76" y="-36" width="262" height="58" rx="6" fill="{CRIMSON}" opacity="0.18" stroke="{CRIMSON}" stroke-width="5" />
          <line x1="-54" y1="-7" x2="96" y2="-7" stroke="{CRIMSON}" stroke-width="12" stroke-linecap="round" />
          <line x1="126" y1="-7" x2="172" y2="-7" stroke="{CRIMSON}" stroke-width="12" stroke-linecap="round" />
          <line x1="-64" y1="64" x2="80" y2="64" stroke="{INK}" stroke-width="10" stroke-linecap="round" opacity="0.55" />
          <line x1="126" y1="64" x2="172" y2="64" stroke="{INK}" stroke-width="10" stroke-linecap="round" opacity="0.55" />
          <line x1="-68" y1="122" x2="176" y2="122" stroke="{INK}" stroke-width="7" />
          <line x1="-64" y1="168" x2="62" y2="168" stroke="{INK}" stroke-width="14" stroke-linecap="round" />
          <line x1="112" y1="168" x2="174" y2="168" stroke="{CRIMSON}" stroke-width="15" stroke-linecap="round" />
          <rect x="-106" y="-20" width="38" height="260" fill="url(#hatch)" />
        </g>"""

    if p == "brass_scale":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,465)">
          <!-- Stepped walnut & brass pedestal -->
          <rect x="-155" y="198" width="310" height="46" rx="10" fill="{SLATE}" stroke="{INK}" stroke-width="8" />
          <rect x="-105" y="156" width="210" height="44" rx="8" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <rect x="-18" y="-178" width="36" height="336" rx="8" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <circle cx="0" cy="-196" r="28" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <!-- Tilted balance beam -->
          <g transform="translate(0,-152) rotate(-11)">
            <rect x="-275" y="-12" width="550" height="24" rx="10" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
            <circle cx="0" cy="0" r="22" fill="{CRIMSON}" stroke="{INK}" stroke-width="7" />
            <!-- Left pan (higher) -->
            <g transform="translate(-245,0) rotate(11)">
              <line x1="0" y1="10" x2="-76" y2="172" stroke="{INK}" stroke-width="5" />
              <line x1="0" y1="10" x2="76" y2="172" stroke="{INK}" stroke-width="5" />
              <path d="M -98,172 Q 0,248 98,172 Z" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" stroke-linejoin="round" />
              <circle cx="0" cy="146" r="34" fill="{TEAL}" stroke="{INK}" stroke-width="7" />
            </g>
            <!-- Right pan (heavier/lower) -->
            <g transform="translate(245,0) rotate(11)">
              <line x1="0" y1="10" x2="-82" y2="188" stroke="{INK}" stroke-width="5" />
              <line x1="0" y1="10" x2="82" y2="188" stroke="{INK}" stroke-width="5" />
              <path d="M -108,188 Q 0,270 108,188 Z" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" stroke-linejoin="round" />
              <rect x="-54" y="102" width="108" height="86" rx="10" fill="{CRIMSON}" stroke="{INK}" stroke-width="7" />
              <rect x="-54" y="102" width="108" height="86" rx="10" fill="url(#hatch)" />
            </g>
          </g>
        </g>"""

    if p == "pocket_watch":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,480)">
          <!-- Crown & bow ring -->
          <circle cx="0" cy="-286" r="56" fill="none" stroke="url(#brassGrad)" stroke-width="18" />
          <circle cx="0" cy="-286" r="56" fill="none" stroke="{INK}" stroke-width="5" />
          <rect x="-28" y="-254" width="56" height="44" rx="8" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <!-- Outer brass case -->
          <circle cx="0" cy="12" r="228" fill="url(#brassGrad)" stroke="{INK}" stroke-width="10" />
          <circle cx="0" cy="12" r="192" fill="{CREAM}" stroke="{INK}" stroke-width="7" />
          <path d="M 0,-180 A 192,192 0 0,1 0,204 L 0,12 Z" fill="url(#hatch)" opacity="0.35" />
          <!-- 12 hour baton ticks -->
          {"".join(f'<line x1="0" y1="-168" x2="0" y2="-142" stroke="{INK}" stroke-width="{9 if k % 3 == 0 else 5}" stroke-linecap="round" transform="translate(0,12) rotate({k*30})" />' for k in range(12))}
          <!-- Sub-seconds dial -->
          <circle cx="0" cy="108" r="46" fill="{PAPER}" stroke="{INK}" stroke-width="5" />
          <line x1="0" y1="108" x2="22" y2="88" stroke="{CRIMSON}" stroke-width="5" stroke-linecap="round" />
          <!-- Watch hands -->
          <line x1="0" y1="12" x2="-74" y2="-78" stroke="{INK}" stroke-width="14" stroke-linecap="round" />
          <line x1="0" y1="12" x2="108" y2="-64" stroke="{INK}" stroke-width="10" stroke-linecap="round" />
          <line x1="0" y1="12" x2="36" y2="112" stroke="{CRIMSON}" stroke-width="6" stroke-linecap="round" />
          <circle cx="0" cy="12" r="18" fill="{CRIMSON}" stroke="{INK}" stroke-width="6" />
        </g>"""

    if p == "magnifying_glass":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(590,450) rotate(-32)">
          <!-- Rosewood & brass handle -->
          <rect x="-26" y="154" width="52" height="225" rx="22" fill="{SLATE}" stroke="{INK}" stroke-width="9" />
          <rect x="-26" y="154" width="52" height="225" rx="22" fill="url(#hatch)" />
          <rect x="-32" y="140" width="64" height="38" rx="6" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <rect x="-30" y="346" width="60" height="34" rx="10" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <!-- Brass lens bezel -->
          <circle cx="0" cy="-35" r="186" fill="url(#brassGrad)" stroke="{INK}" stroke-width="10" />
          <circle cx="0" cy="-35" r="152" fill="#DCEAE8" stroke="{INK}" stroke-width="7" />
          <!-- Optical glass reflection & crimson forensic crosshairs -->
          <path d="M -98,-115 A 128,128 0 0,1 62,-142" fill="none" stroke="#FFFFFF" stroke-width="16" stroke-linecap="round" opacity="0.72" />
          <circle cx="0" cy="-35" r="68" fill="none" stroke="{CRIMSON}" stroke-width="5" stroke-dasharray="12 10" />
          <line x1="-112" y1="-35" x2="112" y2="-35" stroke="{CRIMSON}" stroke-width="4" opacity="0.65" />
          <line x1="0" y1="-147" x2="0" y2="77" stroke="{CRIMSON}" stroke-width="4" opacity="0.65" />
          <circle cx="0" cy="-35" r="12" fill="{CRIMSON}" />
        </g>"""

    if p == "concierge_bell":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,490)">
          <!-- Brass plunger button -->
          <rect x="-18" y="-235" width="36" height="58" rx="6" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <ellipse cx="0" cy="-240" rx="52" ry="20" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <!-- Brass dome -->
          <path d="M -235,105 C -235,-125 -140,-195 0,-195 C 140,-195 235,-125 235,105 Z"
                fill="url(#brassGrad)" stroke="{INK}" stroke-width="10" stroke-linejoin="round" />
          <path d="M 45,-184 C 155,-160 220,-80 228,105 L 115,105 C 110,-40 75,-120 45,-184 Z" fill="url(#hatch)" />
          <path d="M -165,30 C -152,-82 -94,-138 -36,-156" fill="none" stroke="#FAF6EC" stroke-width="14" stroke-linecap="round" opacity="0.65" />
          <!-- Matte slate weighted base -->
          <rect x="-266" y="102" width="532" height="56" rx="18" fill="{SLATE}" stroke="{INK}" stroke-width="10" />
          <rect x="-230" y="156" width="460" height="24" rx="10" fill="{CRIMSON}" stroke="{INK}" stroke-width="8" />
        </g>"""

    if p == "vault_lock":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,455)">
          <!-- Heavy safe door plate -->
          <rect x="-220" y="-220" width="440" height="440" rx="28" fill="{SLATE}" stroke="{INK}" stroke-width="10" />
          <rect x="-188" y="-188" width="376" height="376" rx="18" fill="#465775" stroke="{INK}" stroke-width="6" />
          <rect x="0" y="-188" width="188" height="376" rx="12" fill="url(#hatch)" />
          <!-- Corner rivets -->
          <circle cx="-156" cy="-156" r="14" fill="url(#brassGrad)" stroke="{INK}" stroke-width="5" />
          <circle cx="156" cy="-156" r="14" fill="url(#brassGrad)" stroke="{INK}" stroke-width="5" />
          <circle cx="-156" cy="156" r="14" fill="url(#brassGrad)" stroke="{INK}" stroke-width="5" />
          <circle cx="156" cy="156" r="14" fill="url(#brassGrad)" stroke="{INK}" stroke-width="5" />
          <!-- Brass wheel dial & 4 spokes -->
          <circle cx="0" cy="0" r="134" fill="none" stroke="url(#brassGrad)" stroke-width="26" />
          <circle cx="0" cy="0" r="146" fill="none" stroke="{INK}" stroke-width="7" />
          <circle cx="0" cy="0" r="120" fill="none" stroke="{INK}" stroke-width="6" />
          <line x1="-120" y1="0" x2="120" y2="0" stroke="url(#brassGrad)" stroke-width="22" stroke-linecap="round" />
          <line x1="0" y1="-120" x2="0" y2="120" stroke="url(#brassGrad)" stroke-width="22" stroke-linecap="round" />
          <line x1="-120" y1="0" x2="120" y2="0" stroke="{INK}" stroke-width="5" />
          <line x1="0" y1="-120" x2="0" y2="120" stroke="{INK}" stroke-width="5" />
          <circle cx="0" cy="0" r="46" fill="{CRIMSON}" stroke="{INK}" stroke-width="8" />
          <circle cx="0" cy="0" r="18" fill="url(#brassGrad)" stroke="{INK}" stroke-width="5" />
        </g>"""

    if p == "coffee_cup":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(595,485)">
          <!-- Rising steam curls -->
          <path d="M -52,-205 C -82,-255 -20,-288 -50,-338" fill="none" stroke="{OCHRE_DARK}" stroke-width="10" stroke-linecap="round" opacity="0.65" />
          <path d="M 18,-215 C -10,-265 52,-298 22,-348" fill="none" stroke="{OCHRE_DARK}" stroke-width="10" stroke-linecap="round" opacity="0.65" />
          <!-- Saucer -->
          <ellipse cx="0" cy="156" rx="250" ry="54" fill="{CREAM}" stroke="{INK}" stroke-width="9" />
          <ellipse cx="0" cy="148" rx="160" ry="28" fill="none" stroke="{OCHRE}" stroke-width="5" />
          <!-- Handle -->
          <path d="M 148,-95 C 258,-95 258,52 135,52" fill="none" stroke="{CREAM}" stroke-width="34" stroke-linecap="round" />
          <path d="M 148,-95 C 258,-95 258,52 135,52" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round" />
          <!-- Cup body -->
          <path d="M -162,-142 L 162,-142 L 128,128 C 122,158 -122,158 -128,128 Z" fill="{TEAL}" stroke="{INK}" stroke-width="10" stroke-linejoin="round" />
          <path d="M 12,-142 L 162,-142 L 128,128 L 12,146 Z" fill="url(#hatch)" />
          <rect x="-152" y="-70" width="304" height="36" fill="url(#brassGrad)" stroke="{INK}" stroke-width="6" />
          <!-- Espresso surface -->
          <ellipse cx="0" cy="-142" rx="162" ry="38" fill="{CREAM}" stroke="{INK}" stroke-width="9" />
          <ellipse cx="0" cy="-142" rx="132" ry="24" fill="#3B2314" stroke="{INK}" stroke-width="5" />
        </g>"""

    if p == "passport_tag":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,455) rotate(-8)">
          <!-- Luggage leather strap -->
          <path d="M 0,-295 C 95,-295 110,-200 0,-185 C -110,-200 -95,-295 0,-295 Z" fill="none" stroke="{OCHRE_DARK}" stroke-width="20" />
          <path d="M 0,-295 C 95,-295 110,-200 0,-185 C -110,-200 -95,-295 0,-295 Z" fill="none" stroke="{INK}" stroke-width="5" />
          <!-- Passport / Customs booklet card -->
          <rect x="-178" y="-195" width="356" height="445" rx="22" fill="{CRIMSON}" stroke="{INK}" stroke-width="10" />
          <rect x="-150" y="-168" width="300" height="390" rx="12" fill="none" stroke="#E4BA60" stroke-width="5" />
          <rect x="0" y="-195" width="178" height="445" rx="18" fill="url(#hatch)" />
          <!-- Brass eyelet -->
          <circle cx="0" cy="-138" r="22" fill="{PAPER}" stroke="url(#brassGrad)" stroke-width="10" />
          <circle cx="0" cy="-138" r="22" fill="none" stroke="{INK}" stroke-width="4" />
          <!-- Gold globe emblem (zero text!) -->
          <circle cx="0" cy="24" r="92" fill="none" stroke="#E4BA60" stroke-width="8" />
          <ellipse cx="0" cy="24" rx="44" ry="92" fill="none" stroke="#E4BA60" stroke-width="6" />
          <line x1="-92" y1="24" x2="92" y2="24" stroke="#E4BA60" stroke-width="6" />
          <line x1="-78" y1="-22" x2="78" y2="-22" stroke="#E4BA60" stroke-width="5" />
          <line x1="-78" y1="70" x2="78" y2="70" stroke="#E4BA60" stroke-width="5" />
          <line x1="-88" y1="168" x2="88" y2="168" stroke="#E4BA60" stroke-width="9" stroke-linecap="round" />
        </g>"""

    # Default / compass_globe
    return f"""
    <g filter="url(#gouacheShadow)" transform="translate(600,455)">
      <!-- Brass outer meridian bezel -->
      <circle cx="0" cy="0" r="244" fill="url(#brassGrad)" stroke="{INK}" stroke-width="10" />
      <circle cx="0" cy="0" r="206" fill="{CREAM}" stroke="{INK}" stroke-width="7" />
      <!-- Globe latitude / longitude grid -->
      <circle cx="0" cy="0" r="168" fill="none" stroke="{TEAL}" stroke-width="4" opacity="0.55" />
      <ellipse cx="0" cy="0" rx="84" ry="168" fill="none" stroke="{TEAL}" stroke-width="4" opacity="0.55" />
      <line x1="-168" y1="0" x2="168" y2="0" stroke="{TEAL}" stroke-width="4" opacity="0.55" />
      <line x1="0" y1="-168" x2="0" y2="168" stroke="{TEAL}" stroke-width="4" opacity="0.55" />
      <!-- Cardinal star points -->
      <polygon points="0,-190 26,-26 190,0 26,26 0,190 -26,26 -190,0 -26,-26" fill="{SLATE}" stroke="{INK}" stroke-width="6" opacity="0.22" />
      <!-- Tilted crimson & navy compass needle -->
      <g transform="rotate(34)">
        <polygon points="0,-176 34,0 0,24 -34,0" fill="{CRIMSON}" stroke="{INK}" stroke-width="8" stroke-linejoin="round" />
        <polygon points="0,176 34,0 0,-24 -34,0" fill="{SLATE}" stroke="{INK}" stroke-width="8" stroke-linejoin="round" />
        <circle cx="0" cy="0" r="22" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" />
      </g>
    </g>"""


def build_prop_svg(prop: str) -> str:
    """Build complete standalone 1200x900 New Yorker matte gouache-ink SVG markup."""
    key = prop.lower().strip()
    if key not in PROPS:
        raise ValueError(f"Unknown prop '{prop}'. Valid props: {', '.join(PROPS)}")
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
        f"{_SVG_DEFS}"
        f'<rect width="{W}" height="{H}" fill="{PAPER}" />'
        f"{_prop_svg_body(key)}"
        "</svg>"
    )


def synthesize_batch(items: list[tuple[str, Path]]) -> list[Path]:
    """Render one or more 1200x900 matte gouache-ink spot PNGs inside a single Chromium session."""
    from playwright.sync_api import sync_playwright
    from web_renderer import _find_chromium_executable

    out_paths: list[Path] = []
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        with sync_playwright() as p:
            launch_kw: dict = {"headless": True, "args": ["--allow-file-access-from-files", "--disable-dev-shm-usage"]}
            exe = _find_chromium_executable(p)
            if exe and exe != p.chromium.executable_path:
                launch_kw["executable_path"] = exe
            browser = p.chromium.launch(**launch_kw)
            try:
                ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
                page = ctx.new_page()
                for idx, (prop, out_p) in enumerate(items):
                    out_p = Path(out_p)
                    out_p.parent.mkdir(parents=True, exist_ok=True)
                    svg_xml = build_prop_svg(prop)
                    html = (
                        "<!doctype html><html><head><meta charset='utf-8'>"
                        f"<style>html,body{{margin:0;padding:0;width:{W}px;height:{H}px;overflow:hidden;background:{PAPER};}}</style>"
                        f"</head><body>{svg_xml}</body></html>"
                    )
                    hp = tp / f"prop_{idx}.html"
                    hp.write_text(html, encoding="utf-8")
                    page.goto(hp.resolve().as_uri(), wait_until="load")
                    page.screenshot(path=str(out_p), type="png")
                    out_paths.append(out_p)
            finally:
                browser.close()
    return out_paths


def synthesize_editorial_prop(prop: str, out_path: Path) -> Path:
    """Render a deterministic 1200x900 matte gouache-ink spot illustration PNG via headless Chromium."""
    return synthesize_batch([(prop, Path(out_path))])[0]


def self_test() -> int:
    from PIL import Image
    import numpy as np

    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        batch = [(prop, tp / f"{prop}.png") for prop in ("hotel_key", "receipt_roll", "pocket_watch", "magnifying_glass")]
        outs = synthesize_batch(batch)
        for (prop, _), out in zip(batch, outs):
            im = Image.open(out).convert("RGB")
            assert im.size == (W, H), f"bad size {im.size}"
            arr = np.asarray(im, dtype=np.float32)
            assert float(arr.std()) > 15.0, f"flat image for {prop}"
        # Verify all 10 props generate valid SVG markup cleanly
        for prop in PROPS:
            svg = build_prop_svg(prop)
            assert "<svg " in svg and "</svg>" in svg
    print(f"EDITORIAL_ART_SYNTH_SELF_TEST_PASS ({len(PROPS)} props verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline New Yorker Matte Gouache-Ink Spot-Prop Synthesizer")
    ap.add_argument("prop", nargs="?", help=f"Prop name ({', '.join(PROPS)})")
    ap.add_argument("out", nargs="?", help="Output PNG path")
    ap.add_argument("--list", action="store_true", help="List available editorial props")
    ap.add_argument("--self-test", action="store_true", help="Verify SVG + Chromium PNG synthesis")
    args = ap.parse_args()

    if args.list:
        print("\n".join(PROPS))
        return 0
    if args.self_test:
        return self_test()
    if not args.prop or not args.out:
        ap.error("Provide <prop> <out.png>, --list, or --self-test")
    out = synthesize_editorial_prop(args.prop, Path(args.out))
    print(f"SYNTH_OK {args.prop} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
