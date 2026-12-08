#!/usr/bin/env python3
"""Exhibit B Offline Matte Gouache-Ink Spot-Prop Synthesizer (v14.0).

Zero-cost ($0/mo), 100% deterministic New Yorker / Monocle editorial spot illustrations
(1200x900 4:3 transparent RGBA PNG by default, zero halo, #161F30 hand-inked organic contours,
multi-tone watercolor-gouache pigment washes + warm paper-edge highlight strokes + subtle pigment
grain + diagonal crosshatching, ZERO text) rendered via headless Chromium SVG->PNG so episodes
never stall when external image APIs are offline.

Supported props (20):
  hotel_key, receipt_roll, brass_scale, pocket_watch, magnifying_glass,
  concierge_bell, vault_lock, coffee_cup, passport_tag, compass_globe,
  credit_card, boarding_pass, pill_bottle, microchip, shipping_container,
  gavel, tape_reel, hourglass, briefcase, megaphone

Usage:
  python3 scripts/editorial_art_synth.py --list
  python3 scripts/editorial_art_synth.py hotel_key ./hotel_key.png
  python3 scripts/editorial_art_synth.py tape_reel ./tape_reel.png --paper-bg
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
PAPER_EDGE = "#FAF6EC"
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
    "credit_card",
    "boarding_pass",
    "pill_bottle",
    "microchip",
    "shipping_container",
    "gavel",
    "tape_reel",
    "hourglass",
    "briefcase",
    "megaphone",
)

_SVG_DEFS = f"""
  <defs>
    <pattern id="hatch" width="11" height="11" patternUnits="userSpaceOnUse" patternTransform="rotate(38)">
      <line x1="0" y1="0" x2="0" y2="11" stroke="{INK}" stroke-width="2.1" opacity="0.22" />
    </pattern>
    <pattern id="hatchDense" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(-35)">
      <line x1="0" y1="0" x2="0" y2="7" stroke="{INK}" stroke-width="1.9" opacity="0.26" />
    </pattern>
    <pattern id="gouacheGrain" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="4" cy="6" r="1.15" fill="{INK}" opacity="0.065" />
      <circle cx="15" cy="4" r="1.45" fill="{PAPER_EDGE}" opacity="0.16" />
      <circle cx="19" cy="15" r="1.05" fill="{INK}" opacity="0.06" />
      <circle cx="8" cy="19" r="1.35" fill="{PAPER_EDGE}" opacity="0.14" />
    </pattern>
    <!-- Hand-inked New Yorker organic contour wobble (zero baked drop-shadow halo!) -->
    <filter id="gouacheShadow" x="-8%" y="-8%" width="116%" height="116%">
      <feTurbulence type="fractalNoise" baseFrequency="0.022" numOctaves="3" seed="14" result="wobble" />
      <feDisplacementMap in="SourceGraphic" in2="wobble" scale="2.6" xChannelSelector="R" yChannelSelector="G" />
    </filter>
    <!-- Multi-tone watercolor-gouache pigment washes (New Yorker / Monocle depth) -->
    <linearGradient id="brassGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#F2D28B" />
      <stop offset="28%" stop-color="#E4BA60" />
      <stop offset="62%" stop-color="{OCHRE}" />
      <stop offset="100%" stop-color="{OCHRE_DARK}" />
    </linearGradient>
    <linearGradient id="creamWash" x1="8%" y1="0%" x2="92%" y2="100%">
      <stop offset="0%" stop-color="#FCF9F2" />
      <stop offset="48%" stop-color="{CREAM}" />
      <stop offset="100%" stop-color="#DDD0B6" />
    </linearGradient>
    <linearGradient id="tealWash" x1="6%" y1="0%" x2="94%" y2="100%">
      <stop offset="0%" stop-color="#2D998B" />
      <stop offset="48%" stop-color="{TEAL}" />
      <stop offset="100%" stop-color="{TEAL_DARK}" />
    </linearGradient>
    <linearGradient id="crimsonWash" x1="6%" y1="0%" x2="94%" y2="100%">
      <stop offset="0%" stop-color="#DE483B" />
      <stop offset="50%" stop-color="{CRIMSON}" />
      <stop offset="100%" stop-color="#8C1A1A" />
    </linearGradient>
    <linearGradient id="slateWash" x1="6%" y1="0%" x2="94%" y2="100%">
      <stop offset="0%" stop-color="#4D6080" />
      <stop offset="52%" stop-color="{SLATE}" />
      <stop offset="100%" stop-color="#212C3F" />
    </linearGradient>
    <linearGradient id="walnutWash" x1="6%" y1="0%" x2="94%" y2="100%">
      <stop offset="0%" stop-color="#9B6933" />
      <stop offset="52%" stop-color="#6E441B" />
      <stop offset="100%" stop-color="#42260D" />
    </linearGradient>
    <linearGradient id="glassWash" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#EFF7F6" />
      <stop offset="55%" stop-color="#D7E8E6" />
      <stop offset="100%" stop-color="#B8D2CF" />
    </linearGradient>
    <linearGradient id="paperSlip" x1="0%" y1="0%" x2="12%" y2="100%">
      <stop offset="0%" stop-color="#FCF9F2" />
      <stop offset="58%" stop-color="#F3ECDD" />
      <stop offset="100%" stop-color="#E4D8C1" />
    </linearGradient>
    <!-- Warm paper-edge gouache highlight stroke gradient -->
    <linearGradient id="paperEdge" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{PAPER_EDGE}" stop-opacity="0.78" />
      <stop offset="100%" stop-color="#EFE5CF" stop-opacity="0.22" />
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
          <polygon points="-250,0 -40,-128 175,0 -40,128" fill="url(#tealWash)" stroke="{INK}" stroke-width="9" stroke-linejoin="round" />
          <polygon points="-250,0 -40,-128 175,0 -40,128" fill="url(#gouacheGrain)" />
          <polyline points="-226,-6 -40,-116 146,-8" fill="none" stroke="url(#paperEdge)" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" />
          <polygon points="-210,0 -40,-100 135,0 -40,100" fill="none" stroke="#E4BA60" stroke-width="5" />
          <polygon points="-40,128 175,0 -40,100" fill="url(#hatch)" />
          <!-- Brass grommet & ring -->
          <circle cx="-170" cy="0" r="24" fill="none" stroke="url(#brassGrad)" stroke-width="11" />
          <circle cx="-170" cy="0" r="24" fill="none" stroke="{INK}" stroke-width="4" />
          <circle cx="195" cy="0" r="34" fill="none" stroke="url(#brassGrad)" stroke-width="14" />
          <circle cx="195" cy="0" r="34" fill="none" stroke="{INK}" stroke-width="4" />
          <!-- Antique brass skeleton key -->
          <g transform="translate(205,0) rotate(12)">
            <circle cx="48" cy="0" r="46" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
            <circle cx="48" cy="0" r="18" fill="{SLATE}" opacity="0.22" stroke="{INK}" stroke-width="6" />
            <rect x="90" y="-14" width="215" height="28" rx="8" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
            <rect x="230" y="14" width="22" height="58" rx="4" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" />
            <rect x="268" y="14" width="22" height="44" rx="4" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" />
            <line x1="110" y1="-5" x2="285" y2="-5" stroke="{PAPER_EDGE}" stroke-width="4.5" opacity="0.68" stroke-linecap="round" />
          </g>
          <!-- Decorative crimson tassel ribbon -->
          <path d="M -250,0 C -310,-28 -345,18 -395,-6" fill="none" stroke="url(#crimsonWash)" stroke-width="18" stroke-linecap="round" />
          <path d="M -250,0 C -310,-28 -345,18 -395,-6" fill="none" stroke="{INK}" stroke-width="5" stroke-linecap="round" />
        </g>"""

    if p == "receipt_roll":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,455)">
          <!-- Rolled paper cylinder -->
          <ellipse cx="-145" cy="-120" rx="88" ry="132" fill="url(#creamWash)" stroke="{INK}" stroke-width="8" />
          <ellipse cx="-145" cy="-120" rx="88" ry="132" fill="url(#gouacheGrain)" />
          <ellipse cx="-145" cy="-120" rx="40" ry="62" fill="url(#slateWash)" stroke="{INK}" stroke-width="7" />
          <ellipse cx="-145" cy="-120" rx="18" ry="28" fill="url(#creamWash)" stroke="{INK}" stroke-width="5" />
          <path d="M -145,-252 L 135,-252 C 185,-252 215,-190 215,-120 L 215,245 L 182,218 L 150,248 L 118,218 L 86,248 L 54,218 L 22,248 L -10,218 L -42,248 L -74,218 L -106,248 L -106,-120 C -106,-195 -122,-240 -145,-252 Z"
                fill="url(#paperSlip)" stroke="{INK}" stroke-width="8" stroke-linejoin="round" />
          <path d="M -145,-252 L 135,-252 C 185,-252 215,-190 215,-120 L 215,245 L -106,248 L -106,-120 C -106,-195 -122,-240 -145,-252 Z"
                fill="url(#gouacheGrain)" />
          <path d="M -126,-242 L 132,-242 C 174,-242 200,-188 204,-124" fill="none" stroke="url(#paperEdge)" stroke-width="6" stroke-linecap="round" />
          <!-- Abstract ink ledger bars (zero text!) -->
          <rect x="-64" y="-185" width="236" height="18" rx="4" fill="{INK}" opacity="0.82" />
          <line x1="-64" y1="-130" x2="90" y2="-130" stroke="{INK}" stroke-width="10" stroke-linecap="round" opacity="0.55" />
          <line x1="126" y1="-130" x2="172" y2="-130" stroke="{INK}" stroke-width="10" stroke-linecap="round" opacity="0.55" />
          <line x1="-64" y1="-78" x2="72" y2="-78" stroke="{INK}" stroke-width="10" stroke-linecap="round" opacity="0.55" />
          <line x1="126" y1="-78" x2="172" y2="-78" stroke="{INK}" stroke-width="10" stroke-linecap="round" opacity="0.55" />
          <!-- Crimson highlighted surcharge band -->
          <rect x="-76" y="-36" width="262" height="58" rx="6" fill="url(#crimsonWash)" opacity="0.22" stroke="{CRIMSON}" stroke-width="5" />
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
          <rect x="-155" y="198" width="310" height="46" rx="10" fill="url(#slateWash)" stroke="{INK}" stroke-width="8" />
          <rect x="-155" y="198" width="310" height="46" rx="10" fill="url(#gouacheGrain)" />
          <line x1="-138" y1="208" x2="130" y2="208" stroke="url(#paperEdge)" stroke-width="5" stroke-linecap="round" />
          <rect x="-105" y="156" width="210" height="44" rx="8" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <rect x="-18" y="-178" width="36" height="336" rx="8" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <line x1="-8" y1="-166" x2="-8" y2="148" stroke="{PAPER_EDGE}" stroke-width="4" opacity="0.55" stroke-linecap="round" />
          <circle cx="0" cy="-196" r="28" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <!-- Tilted balance beam -->
          <g transform="translate(0,-152) rotate(-11)">
            <rect x="-275" y="-12" width="550" height="24" rx="10" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
            <line x1="-258" y1="-4" x2="258" y2="-4" stroke="{PAPER_EDGE}" stroke-width="3.5" opacity="0.58" stroke-linecap="round" />
            <circle cx="0" cy="0" r="22" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="7" />
            <!-- Left pan (higher) -->
            <g transform="translate(-245,0) rotate(11)">
              <line x1="0" y1="10" x2="-76" y2="172" stroke="{INK}" stroke-width="5" />
              <line x1="0" y1="10" x2="76" y2="172" stroke="{INK}" stroke-width="5" />
              <path d="M -98,172 Q 0,248 98,172 Z" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" stroke-linejoin="round" />
              <circle cx="0" cy="146" r="34" fill="url(#tealWash)" stroke="{INK}" stroke-width="7" />
              <path d="M -20,132 A 24,24 0 0,1 8,124" fill="none" stroke="{PAPER_EDGE}" stroke-width="4.5" stroke-linecap="round" opacity="0.65" />
            </g>
            <!-- Right pan (heavier/lower) -->
            <g transform="translate(245,0) rotate(11)">
              <line x1="0" y1="10" x2="-82" y2="188" stroke="{INK}" stroke-width="5" />
              <line x1="0" y1="10" x2="82" y2="188" stroke="{INK}" stroke-width="5" />
              <path d="M -108,188 Q 0,270 108,188 Z" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" stroke-linejoin="round" />
              <rect x="-54" y="102" width="108" height="86" rx="10" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="7" />
              <rect x="-54" y="102" width="108" height="86" rx="10" fill="url(#gouacheGrain)" />
              <rect x="-54" y="102" width="108" height="86" rx="10" fill="url(#hatch)" />
              <line x1="-42" y1="112" x2="36" y2="112" stroke="url(#paperEdge)" stroke-width="4.5" stroke-linecap="round" />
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
          <path d="M -176,-116 A 214,214 0 0,1 124,-166" fill="none" stroke="url(#paperEdge)" stroke-width="8" stroke-linecap="round" />
          <circle cx="0" cy="12" r="192" fill="url(#creamWash)" stroke="{INK}" stroke-width="7" />
          <circle cx="0" cy="12" r="192" fill="url(#gouacheGrain)" />
          <path d="M 0,-180 A 192,192 0 0,1 0,204 L 0,12 Z" fill="url(#hatch)" opacity="0.35" />
          <!-- 12 hour baton ticks -->
          {"".join(f'<line x1="0" y1="-168" x2="0" y2="-142" stroke="{INK}" stroke-width="{9 if k % 3 == 0 else 5}" stroke-linecap="round" transform="translate(0,12) rotate({k*30})" />' for k in range(12))}
          <!-- Sub-seconds dial -->
          <circle cx="0" cy="108" r="46" fill="url(#paperSlip)" stroke="{INK}" stroke-width="5" />
          <line x1="0" y1="108" x2="22" y2="88" stroke="{CRIMSON}" stroke-width="5" stroke-linecap="round" />
          <!-- Watch hands -->
          <line x1="0" y1="12" x2="-74" y2="-78" stroke="{INK}" stroke-width="14" stroke-linecap="round" />
          <line x1="0" y1="12" x2="108" y2="-64" stroke="{INK}" stroke-width="10" stroke-linecap="round" />
          <line x1="0" y1="12" x2="36" y2="112" stroke="{CRIMSON}" stroke-width="6" stroke-linecap="round" />
          <circle cx="0" cy="12" r="18" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="6" />
        </g>"""

    if p == "magnifying_glass":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(590,450) rotate(-32)">
          <!-- Rosewood & brass handle -->
          <rect x="-26" y="154" width="52" height="225" rx="22" fill="url(#slateWash)" stroke="{INK}" stroke-width="9" />
          <rect x="-26" y="154" width="52" height="225" rx="22" fill="url(#gouacheGrain)" />
          <rect x="-26" y="154" width="52" height="225" rx="22" fill="url(#hatch)" />
          <line x1="-13" y1="184" x2="-13" y2="338" stroke="url(#paperEdge)" stroke-width="5" stroke-linecap="round" />
          <rect x="-32" y="140" width="64" height="38" rx="6" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <rect x="-30" y="346" width="60" height="34" rx="10" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <!-- Brass lens bezel -->
          <circle cx="0" cy="-35" r="186" fill="url(#brassGrad)" stroke="{INK}" stroke-width="10" />
          <path d="M -142,-142 A 174,174 0 0,1 104,-174" fill="none" stroke="url(#paperEdge)" stroke-width="7" stroke-linecap="round" />
          <circle cx="0" cy="-35" r="152" fill="url(#glassWash)" stroke="{INK}" stroke-width="7" />
          <circle cx="0" cy="-35" r="152" fill="url(#gouacheGrain)" />
          <!-- Optical glass reflection & crimson forensic crosshairs -->
          <path d="M -98,-115 A 128,128 0 0,1 62,-142" fill="none" stroke="{PAPER_EDGE}" stroke-width="16" stroke-linecap="round" opacity="0.78" />
          <circle cx="0" cy="-35" r="68" fill="none" stroke="{CRIMSON}" stroke-width="5" stroke-dasharray="12 10" />
          <line x1="-112" y1="-35" x2="112" y2="-35" stroke="{CRIMSON}" stroke-width="4" opacity="0.65" />
          <line x1="0" y1="-147" x2="0" y2="77" stroke="{CRIMSON}" stroke-width="4" opacity="0.65" />
          <circle cx="0" cy="-35" r="12" fill="url(#crimsonWash)" />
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
          <path d="M -235,105 C -235,-125 -140,-195 0,-195 C 140,-195 235,-125 235,105 Z" fill="url(#gouacheGrain)" />
          <path d="M 45,-184 C 155,-160 220,-80 228,105 L 115,105 C 110,-40 75,-120 45,-184 Z" fill="url(#hatch)" />
          <path d="M -165,30 C -152,-82 -94,-138 -36,-156" fill="none" stroke="{PAPER_EDGE}" stroke-width="14" stroke-linecap="round" opacity="0.72" />
          <!-- Matte slate weighted base -->
          <rect x="-266" y="102" width="532" height="56" rx="18" fill="url(#slateWash)" stroke="{INK}" stroke-width="10" />
          <line x1="-242" y1="114" x2="220" y2="114" stroke="url(#paperEdge)" stroke-width="5" stroke-linecap="round" />
          <rect x="-230" y="156" width="460" height="24" rx="10" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="8" />
        </g>"""

    if p == "vault_lock":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,455)">
          <!-- Heavy safe door plate -->
          <rect x="-220" y="-220" width="440" height="440" rx="28" fill="url(#slateWash)" stroke="{INK}" stroke-width="10" />
          <rect x="-220" y="-220" width="440" height="440" rx="28" fill="url(#gouacheGrain)" />
          <polyline points="-202,165 -202,-202 178,-202" fill="none" stroke="url(#paperEdge)" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" />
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
          <circle cx="0" cy="0" r="46" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="8" />
          <circle cx="0" cy="0" r="18" fill="url(#brassGrad)" stroke="{INK}" stroke-width="5" />
        </g>"""

    if p == "coffee_cup":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(595,485)">
          <!-- Rising steam curls -->
          <path d="M -52,-205 C -82,-255 -20,-288 -50,-338" fill="none" stroke="{OCHRE_DARK}" stroke-width="10" stroke-linecap="round" opacity="0.65" />
          <path d="M 18,-215 C -10,-265 52,-298 22,-348" fill="none" stroke="{OCHRE_DARK}" stroke-width="10" stroke-linecap="round" opacity="0.65" />
          <!-- Saucer -->
          <ellipse cx="0" cy="156" rx="250" ry="54" fill="url(#creamWash)" stroke="{INK}" stroke-width="9" />
          <ellipse cx="0" cy="156" rx="250" ry="54" fill="url(#gouacheGrain)" />
          <ellipse cx="0" cy="148" rx="160" ry="28" fill="none" stroke="{OCHRE}" stroke-width="5" />
          <!-- Handle -->
          <path d="M 148,-95 C 258,-95 258,52 135,52" fill="none" stroke="url(#creamWash)" stroke-width="34" stroke-linecap="round" />
          <path d="M 148,-95 C 258,-95 258,52 135,52" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round" />
          <!-- Cup body -->
          <path d="M -162,-142 L 162,-142 L 128,128 C 122,158 -122,158 -128,128 Z" fill="url(#tealWash)" stroke="{INK}" stroke-width="10" stroke-linejoin="round" />
          <path d="M -162,-142 L 162,-142 L 128,128 C 122,158 -122,158 -128,128 Z" fill="url(#gouacheGrain)" />
          <line x1="-138" y1="-108" x2="-112" y2="112" stroke="url(#paperEdge)" stroke-width="9" stroke-linecap="round" />
          <path d="M 12,-142 L 162,-142 L 128,128 L 12,146 Z" fill="url(#hatch)" />
          <rect x="-152" y="-70" width="304" height="36" fill="url(#brassGrad)" stroke="{INK}" stroke-width="6" />
          <!-- Espresso surface -->
          <ellipse cx="0" cy="-142" rx="162" ry="38" fill="url(#creamWash)" stroke="{INK}" stroke-width="9" />
          <ellipse cx="0" cy="-142" rx="132" ry="24" fill="#3B2314" stroke="{INK}" stroke-width="5" />
        </g>"""

    if p == "passport_tag":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,455) rotate(-8)">
          <!-- Luggage leather strap -->
          <path d="M 0,-295 C 95,-295 110,-200 0,-185 C -110,-200 -95,-295 0,-295 Z" fill="none" stroke="url(#walnutWash)" stroke-width="20" />
          <path d="M 0,-295 C 95,-295 110,-200 0,-185 C -110,-200 -95,-295 0,-295 Z" fill="none" stroke="{INK}" stroke-width="5" />
          <!-- Passport / Customs booklet card -->
          <rect x="-178" y="-195" width="356" height="445" rx="22" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="10" />
          <rect x="-178" y="-195" width="356" height="445" rx="22" fill="url(#gouacheGrain)" />
          <polyline points="-164,225 -164,-180 148,-180" fill="none" stroke="url(#paperEdge)" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" />
          <rect x="-150" y="-168" width="300" height="390" rx="12" fill="none" stroke="#E4BA60" stroke-width="5" />
          <rect x="0" y="-195" width="178" height="445" rx="18" fill="url(#hatch)" />
          <!-- Brass eyelet -->
          <circle cx="0" cy="-138" r="22" fill="url(#creamWash)" stroke="url(#brassGrad)" stroke-width="10" />
          <circle cx="0" cy="-138" r="22" fill="none" stroke="{INK}" stroke-width="4" />
          <!-- Gold globe emblem (zero text!) -->
          <circle cx="0" cy="24" r="92" fill="none" stroke="#E4BA60" stroke-width="8" />
          <ellipse cx="0" cy="24" rx="44" ry="92" fill="none" stroke="#E4BA60" stroke-width="6" />
          <line x1="-92" y1="24" x2="92" y2="24" stroke="#E4BA60" stroke-width="6" />
          <line x1="-78" y1="-22" x2="78" y2="-22" stroke="#E4BA60" stroke-width="5" />
          <line x1="-78" y1="70" x2="78" y2="70" stroke="#E4BA60" stroke-width="5" />
          <line x1="-88" y1="168" x2="88" y2="168" stroke="#E4BA60" stroke-width="9" stroke-linecap="round" />
        </g>"""

    if p == "credit_card":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,455) rotate(-10)">
          <!-- Metallic charcoal/prussian card body -->
          <rect x="-285" y="-175" width="570" height="350" rx="22" fill="url(#slateWash)" stroke="{INK}" stroke-width="10" />
          <rect x="-285" y="-175" width="570" height="350" rx="22" fill="url(#gouacheGrain)" />
          <rect x="60" y="-175" width="225" height="350" rx="18" fill="url(#hatch)" />
          <polyline points="-270,145 -270,-160 258,-160" fill="none" stroke="url(#paperEdge)" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" />
          <!-- Crimson magnetic/status stripe -->
          <rect x="-285" y="-122" width="570" height="44" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="6" />
          <!-- Brass EMV chip -->
          <rect x="-220" y="-42" width="112" height="86" rx="12" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <line x1="-182" y1="-42" x2="-182" y2="44" stroke="{INK}" stroke-width="5" />
          <line x1="-146" y1="-42" x2="-146" y2="44" stroke="{INK}" stroke-width="5" />
          <line x1="-220" y1="0" x2="-108" y2="0" stroke="{INK}" stroke-width="5" />
          <!-- Abstract embossed card number bars (zero text!) -->
          <rect x="-220" y="78" width="96" height="18" rx="4" fill="url(#creamWash)" stroke="{INK}" stroke-width="4" />
          <rect x="-98" y="78" width="96" height="18" rx="4" fill="url(#creamWash)" stroke="{INK}" stroke-width="4" />
          <rect x="24" y="78" width="96" height="18" rx="4" fill="url(#creamWash)" stroke="{INK}" stroke-width="4" />
          <rect x="146" y="78" width="84" height="18" rx="4" fill="url(#brassGrad)" stroke="{INK}" stroke-width="4" />
          <!-- Overlapping network circles -->
          <circle cx="155" cy="-14" r="34" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="6" />
          <circle cx="198" cy="-14" r="34" fill="url(#brassGrad)" stroke="{INK}" stroke-width="6" opacity="0.92" />
        </g>"""

    if p == "boarding_pass":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,455) rotate(-7)">
          <!-- Main ticket + perforated stub silhouette -->
          <path d="M -310,-155 L 145,-155 A 22,22 0 0,0 189,-155 L 310,-155 L 310,155 L 189,155 A 22,22 0 0,0 145,155 L -310,155 Z"
                fill="url(#paperSlip)" stroke="{INK}" stroke-width="9" stroke-linejoin="round" />
          <path d="M -310,-155 L 145,-155 A 22,22 0 0,0 189,-155 L 310,-155 L 310,155 L 189,155 A 22,22 0 0,0 145,155 L -310,155 Z"
                fill="url(#gouacheGrain)" />
          <path d="M -310,-155 L 145,-155 A 22,22 0 0,0 189,-155 L 310,-155 L 310,-82 L -310,-82 Z"
                fill="url(#tealWash)" stroke="{INK}" stroke-width="8" />
          <line x1="-294" y1="-142" x2="132" y2="-142" stroke="url(#paperEdge)" stroke-width="5" stroke-linecap="round" />
          <!-- Perforated tear line -->
          <line x1="167" y1="-128" x2="167" y2="128" stroke="{INK}" stroke-width="5" stroke-dasharray="12 12" />
          <!-- Airplane silhouette emblem -->
          <path d="M -90,10 L -18,-8 L -28,-62 L -8,-62 L 22,-8 L 78,-14 C 92,-14 96,4 78,8 L 22,12 L -8,68 L -28,68 L -18,16 L -90,26 Z"
                fill="url(#slateWash)" stroke="{INK}" stroke-width="7" stroke-linejoin="round" />
          <!-- Crimson surcharge stamp bar on stub -->
          <rect x="196" y="-42" width="84" height="44" rx="4" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="6" />
          <!-- Barcode stripes -->
          {"".join(f'<rect x="{-268 + k * 14}" y="92" width="{8 if k % 3 == 0 else 5}" height="42" fill="{INK}" />' for k in range(12))}
          {"".join(f'<rect x="{196 + k * 11}" y="42" width="{6 if k % 2 == 0 else 4}" height="82" fill="{INK}" />' for k in range(8))}
        </g>"""

    if p == "pill_bottle":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,460) rotate(-6)">
          <!-- Ribbed child-proof cream cap -->
          <rect x="-148" y="-255" width="296" height="82" rx="12" fill="url(#creamWash)" stroke="{INK}" stroke-width="9" />
          <line x1="-132" y1="-242" x2="128" y2="-242" stroke="url(#paperEdge)" stroke-width="5" stroke-linecap="round" />
          {"".join(f'<line x1="{-120 + k * 24}" y1="-246" x2="{-120 + k * 24}" y2="-182" stroke="{INK}" stroke-width="5" opacity="0.45" />' for k in range(11))}
          <!-- Amber translucent bottle body -->
          <rect x="-132" y="-175" width="264" height="395" rx="20" fill="url(#brassGrad)" stroke="{INK}" stroke-width="10" />
          <rect x="-132" y="-175" width="264" height="395" rx="20" fill="url(#gouacheGrain)" />
          <line x1="-114" y1="-155" x2="-114" y2="195" stroke="url(#paperEdge)" stroke-width="8" stroke-linecap="round" />
          <rect x="0" y="-175" width="132" height="395" rx="16" fill="url(#hatch)" />
          <!-- Archival prescription label (zero text!) -->
          <rect x="-126" y="-102" width="252" height="252" fill="url(#paperSlip)" stroke="{INK}" stroke-width="7" />
          <rect x="-126" y="-102" width="252" height="46" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="6" />
          <line x1="-96" y1="-16" x2="92" y2="-16" stroke="{INK}" stroke-width="12" stroke-linecap="round" />
          <line x1="-96" y1="26" x2="54" y2="26" stroke="{INK}" stroke-width="9" stroke-linecap="round" opacity="0.58" />
          <line x1="-96" y1="68" x2="78" y2="68" stroke="{INK}" stroke-width="9" stroke-linecap="round" opacity="0.58" />
          <line x1="-96" y1="112" x2="24" y2="112" stroke="{CRIMSON}" stroke-width="11" stroke-linecap="round" />
          <!-- Two-tone capsule resting beside bottle -->
          <g transform="translate(195,168) rotate(22)">
            <rect x="-64" y="-24" width="128" height="48" rx="24" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="8" />
            <path d="M 0,-24 L 40,-24 A 24,24 0 0,1 40,24 L 0,24 Z" fill="url(#creamWash)" stroke="{INK}" stroke-width="8" />
            <line x1="-42" y1="-11" x2="28" y2="-11" stroke="{PAPER_EDGE}" stroke-width="4" stroke-linecap="round" opacity="0.65" />
          </g>
        </g>"""

    if p == "microchip":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,455)">
          <!-- Gold contact pins on all 4 sides -->
          {"".join(f'<rect x="{-165 + k * 48}" y="-265" width="22" height="65" rx="4" fill="url(#brassGrad)" stroke="{INK}" stroke-width="6" />' for k in range(7))}
          {"".join(f'<rect x="{-165 + k * 48}" y="200" width="22" height="65" rx="4" fill="url(#brassGrad)" stroke="{INK}" stroke-width="6" />' for k in range(7))}
          {"".join(f'<rect x="-265" y="{-165 + k * 48}" width="65" height="22" rx="4" fill="url(#brassGrad)" stroke="{INK}" stroke-width="6" />' for k in range(7))}
          {"".join(f'<rect x="200" y="{-165 + k * 48}" width="65" height="22" rx="4" fill="url(#brassGrad)" stroke="{INK}" stroke-width="6" />' for k in range(7))}
          <!-- Ceramic slate substrate -->
          <rect x="-205" y="-205" width="410" height="410" rx="22" fill="url(#slateWash)" stroke="{INK}" stroke-width="10" />
          <rect x="-205" y="-205" width="410" height="410" rx="22" fill="url(#gouacheGrain)" />
          <rect x="0" y="-205" width="205" height="410" rx="18" fill="url(#hatch)" />
          <polyline points="-188,162 -188,-188 168,-188" fill="none" stroke="url(#paperEdge)" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" />
          <!-- Inner brass die window -->
          <rect x="-120" y="-120" width="240" height="240" rx="12" fill="url(#tealWash)" stroke="url(#brassGrad)" stroke-width="10" />
          <rect x="-120" y="-120" width="240" height="240" rx="12" fill="none" stroke="{INK}" stroke-width="5" />
          <!-- Silicon circuit traces -->
          <path d="M -78,-78 L -18,-78 L -18,-18 L 78,-18 M -78,24 L 18,24 L 18,78 L 78,78 M -24,78 L -24,24"
                fill="none" stroke="#E4BA60" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" />
          <circle cx="-78" cy="-78" r="12" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="4" />
          <circle cx="78" cy="-18" r="12" fill="#E4BA60" stroke="{INK}" stroke-width="4" />
          <circle cx="78" cy="78" r="12" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="4" />
        </g>"""

    if p == "shipping_container":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,465)">
          <!-- Isometric 2.5D corrugated freight container -->
          <!-- Top roof -->
          <polygon points="-285,-85 55,-205 295,-115 -45,5" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="9" stroke-linejoin="round" />
          <polygon points="-285,-85 55,-205 295,-115 -45,5" fill="url(#gouacheGrain)" />
          <polyline points="-262,-84 55,-194 270,-114" fill="none" stroke="url(#paperEdge)" stroke-width="6" stroke-linecap="round" stroke-linejoin="round" />
          <!-- Left front corrugated wall -->
          <polygon points="-285,-85 -45,5 -45,210 -285,120" fill="#9A1E1E" stroke="{INK}" stroke-width="9" stroke-linejoin="round" />
          <polygon points="-285,-85 -45,5 -45,210 -285,120" fill="url(#hatch)" />
          <!-- Right side corrugated wall -->
          <polygon points="-45,5 295,-115 295,90 -45,210" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="9" stroke-linejoin="round" />
          <polygon points="-45,5 295,-115 295,90 -45,210" fill="url(#gouacheGrain)" />
          <!-- Corrugation ribs on right side -->
          {"".join(f'<line x1="{-10 + k * 34}" y1="{-7 - k * 12}" x2="{-10 + k * 34}" y2="{194 - k * 12}" stroke="{INK}" stroke-width="6" opacity="0.48" />' for k in range(9))}
          <!-- Steel double-door lock bars on left face -->
          <line x1="-215" y1="-55" x2="-215" y2="144" stroke="url(#brassGrad)" stroke-width="11" stroke-linecap="round" />
          <line x1="-125" y1="-22" x2="-125" y2="178" stroke="url(#brassGrad)" stroke-width="11" stroke-linecap="round" />
          <line x1="-165" y1="-40" x2="-165" y2="165" stroke="{INK}" stroke-width="7" />
        </g>"""

    if p == "gavel":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,470)">
          <!-- Sounding block base -->
          <ellipse cx="95" cy="185" rx="185" ry="44" fill="url(#slateWash)" stroke="{INK}" stroke-width="9" />
          <ellipse cx="95" cy="162" rx="158" ry="34" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <path d="M -38,154 A 145,28 0 0,1 215,152" fill="none" stroke="url(#paperEdge)" stroke-width="5" stroke-linecap="round" />
          <!-- Angled walnut & brass gavel -->
          <g transform="translate(-30,-40) rotate(-32)">
            <!-- Handle -->
            <rect x="-24" y="-10" width="48" height="310" rx="18" fill="url(#walnutWash)" stroke="{INK}" stroke-width="9" />
            <rect x="-24" y="-10" width="48" height="310" rx="18" fill="url(#hatch)" />
            <line x1="-11" y1="22" x2="-11" y2="232" stroke="url(#paperEdge)" stroke-width="5" stroke-linecap="round" />
            <rect x="-30" y="242" width="60" height="34" rx="8" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" />
            <!-- Mallet head -->
            <rect x="-150" y="-102" width="300" height="114" rx="16" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="10" />
            <rect x="-150" y="-102" width="300" height="114" rx="16" fill="url(#gouacheGrain)" />
            <rect x="0" y="-102" width="150" height="114" rx="12" fill="url(#hatch)" />
            <line x1="-114" y1="-88" x2="112" y2="-88" stroke="url(#paperEdge)" stroke-width="6" stroke-linecap="round" />
            <!-- Brass end bands -->
            <rect x="-166" y="-112" width="42" height="134" rx="10" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
            <rect x="124" y="-112" width="42" height="134" rx="10" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          </g>
        </g>"""

    if p == "tape_reel":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,455)">
          <!-- Loose magnetic archival tape tail unspooling smoothly off bottom-right -->
          <path d="M 186,144 C 232,196 286,204 334,238" fill="none" stroke="{INK}" stroke-width="24" stroke-linecap="round" />
          <path d="M 186,144 C 232,196 286,204 334,238" fill="none" stroke="#232B3A" stroke-width="15" stroke-linecap="round" />
          <path d="M 192,140 C 236,190 288,198 332,231" fill="none" stroke="#E4BA60" stroke-width="3.5" stroke-linecap="round" opacity="0.58" />
          <!-- Outer archival charcoal/slate reel flange -->
          <circle cx="0" cy="0" r="244" fill="url(#slateWash)" stroke="{INK}" stroke-width="10" />
          <circle cx="0" cy="0" r="244" fill="url(#gouacheGrain)" />
          <path d="M 18,-238 A 240,240 0 0,1 238,34 L 0,0 Z" fill="url(#hatch)" opacity="0.45" />
          <!-- Warm paper-edge highlight rim on upper-left flange -->
          <path d="M -184,-144 A 232,232 0 0,1 142,-184" fill="none" stroke="url(#paperEdge)" stroke-width="8" stroke-linecap="round" />
          <!-- Brushed brass outer trim ring -->
          <circle cx="0" cy="0" r="222" fill="none" stroke="url(#brassGrad)" stroke-width="11" />
          <circle cx="0" cy="0" r="216" fill="none" stroke="{INK}" stroke-width="4" />
          <!-- 3-spoke archival reel cutouts revealing coiled dark magnetic tape & subtle sheen -->
          {"".join(
              f'''<g transform="rotate({deg})">
                <path d="M -56,-68 L -126,-152 A 198,198 0 0,1 126,-152 L 56,-68 A 88,88 0 0,0 -56,-68 Z"
                      fill="#1D2330" stroke="{INK}" stroke-width="8" stroke-linejoin="round" />
                <path d="M -104,-140 A 174,174 0 0,1 104,-140" fill="none" stroke="#39465E" stroke-width="5" opacity="0.72" />
                <path d="M -90,-122 A 151,151 0 0,1 90,-122" fill="none" stroke="#C48A24" stroke-width="4" opacity="0.38" />
                <path d="M -76,-102 A 128,128 0 0,1 76,-102" fill="none" stroke="#39465E" stroke-width="4.5" opacity="0.68" />
                <path d="M -62,-82 A 104,104 0 0,1 62,-82" fill="none" stroke="#E4BA60" stroke-width="3.5" opacity="0.32" />
                <path d="M -68,-154 L -32,-88" fill="none" stroke="{PAPER_EDGE}" stroke-width="7" stroke-linecap="round" opacity="0.28" />
              </g>'''
              for deg in (-18, 102, 222)
          )}
          <!-- Brass flange rivets along the 3 solid spokes -->
          {"".join(
              f'''<g transform="rotate({deg})">
                <circle cx="0" cy="-148" r="12" fill="url(#brassGrad)" stroke="{INK}" stroke-width="4.5" />
                <line x1="-18" y1="-194" x2="18" y2="-194" stroke="url(#paperEdge)" stroke-width="4" stroke-linecap="round" />
              </g>'''
              for deg in (42, 162, 282)
          )}
          <!-- Crimson archival splice marker tab near inner hub -->
          <rect x="-14" y="-96" width="28" height="18" rx="4" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="4" transform="rotate(42)" />
          <!-- Central precision brass NAB spindle hub -->
          <circle cx="0" cy="0" r="74" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <path d="M -52,-40 A 64,64 0 0,1 42,-48" fill="none" stroke="{PAPER_EDGE}" stroke-width="5" stroke-linecap="round" opacity="0.72" />
          <circle cx="0" cy="0" r="48" fill="url(#slateWash)" stroke="{INK}" stroke-width="6" />
          <circle cx="0" cy="0" r="20" fill="url(#creamWash)" stroke="{INK}" stroke-width="6" />
          {"".join(
              f'<rect x="-7" y="-38" width="14" height="20" rx="3" fill="url(#creamWash)" stroke="{INK}" stroke-width="4" transform="rotate({deg})" />'
              for deg in (-18, 102, 222)
          )}
        </g>"""

    if p == "hourglass":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,455)">
          <!-- Two turned brass side support pillars -->
          <rect x="-148" y="-204" width="22" height="408" rx="6" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" />
          <rect x="126" y="-204" width="22" height="408" rx="6" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" />
          <rect x="-154" y="-14" width="34" height="28" rx="6" fill="url(#brassGrad)" stroke="{INK}" stroke-width="6" />
          <rect x="120" y="-14" width="34" height="28" rx="6" fill="url(#brassGrad)" stroke="{INK}" stroke-width="6" />
          <line x1="-141" y1="-186" x2="-141" y2="186" stroke="{PAPER_EDGE}" stroke-width="3.5" opacity="0.58" stroke-linecap="round" />
          <line x1="133" y1="-186" x2="133" y2="186" stroke="{PAPER_EDGE}" stroke-width="3.5" opacity="0.58" stroke-linecap="round" />
          <!-- Hand-blown glass twin bulbs -->
          <path d="M -102,-200 L 102,-200 C 102,-92 22,-32 14,0 C 22,32 102,92 102,200 L -102,200 C -102,92 -22,32 -14,0 C -22,-32 -102,-92 -102,-200 Z"
                fill="url(#glassWash)" stroke="{INK}" stroke-width="9" stroke-linejoin="round" />
          <path d="M -102,-200 L 102,-200 C 102,-92 22,-32 14,0 C 22,32 102,92 102,200 L -102,200 C -102,92 -22,32 -14,0 C -22,-32 -102,-92 -102,-200 Z"
                fill="url(#gouacheGrain)" />
          <!-- Upper bulb golden sand reservoir -->
          <path d="M -78,-94 Q 0,-74 78,-94 C 66,-44 20,-22 8,-2 L -8,-2 C -20,-22 -66,-44 -78,-94 Z"
                fill="url(#brassGrad)" stroke="{INK}" stroke-width="5" stroke-linejoin="round" />
          <ellipse cx="0" cy="-94" rx="78" ry="13" fill="#E9C26D" stroke="{INK}" stroke-width="4.5" />
          <path d="M 0,-94 L 78,-94 C 66,-44 20,-22 8,-2 L 0,-2 Z" fill="url(#hatch)" opacity="0.55" />
          <!-- Vertical flowing golden sand stream -->
          <line x1="0" y1="-2" x2="0" y2="122" stroke="#E4BA60" stroke-width="8" stroke-linecap="round" />
          <line x1="0" y1="6" x2="0" y2="118" stroke="{OCHRE_DARK}" stroke-width="3" stroke-dasharray="6 8" stroke-linecap="round" />
          <!-- Lower bulb conical golden sand mound -->
          <path d="M -96,196 C -84,156 -36,130 0,114 C 36,130 84,156 96,196 Z"
                fill="url(#brassGrad)" stroke="{INK}" stroke-width="5.5" stroke-linejoin="round" />
          <path d="M -96,196 C -84,156 -36,130 0,114 C 36,130 84,156 96,196 Z" fill="url(#gouacheGrain)" />
          <path d="M 0,114 C 36,130 84,156 96,196 L 0,196 Z" fill="url(#hatch)" opacity="0.6" />
          <path d="M -74,186 C -58,158 -28,140 -8,128" fill="none" stroke="{PAPER_EDGE}" stroke-width="5" stroke-linecap="round" opacity="0.68" />
          <!-- Glass optical specular highlights -->
          <path d="M -82,-176 C -80,-116 -50,-66 -26,-32" fill="none" stroke="{PAPER_EDGE}" stroke-width="10" stroke-linecap="round" opacity="0.78" />
          <path d="M -26,34 C -54,68 -80,116 -84,174" fill="none" stroke="{PAPER_EDGE}" stroke-width="10" stroke-linecap="round" opacity="0.72" />
          <!-- Turned walnut-wood & brass top cornice -->
          <rect x="-150" y="-216" width="300" height="18" rx="6" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" />
          <rect x="-162" y="-242" width="324" height="28" rx="8" fill="url(#walnutWash)" stroke="{INK}" stroke-width="8" />
          <rect x="-184" y="-276" width="368" height="36" rx="12" fill="url(#walnutWash)" stroke="{INK}" stroke-width="9" />
          <rect x="0" y="-276" width="184" height="62" rx="10" fill="url(#hatch)" />
          <line x1="-166" y1="-264" x2="152" y2="-264" stroke="url(#paperEdge)" stroke-width="5.5" stroke-linecap="round" />
          <!-- Turned walnut-wood & brass base -->
          <rect x="-150" y="198" width="300" height="18" rx="6" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" />
          <rect x="-162" y="214" width="324" height="28" rx="8" fill="url(#walnutWash)" stroke="{INK}" stroke-width="8" />
          <rect x="-184" y="240" width="368" height="36" rx="12" fill="url(#walnutWash)" stroke="{INK}" stroke-width="9" />
          <rect x="0" y="214" width="184" height="62" rx="10" fill="url(#hatch)" />
          <line x1="-166" y1="252" x2="152" y2="252" stroke="url(#paperEdge)" stroke-width="5.5" stroke-linecap="round" />
        </g>"""

    if p == "briefcase":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(600,470) rotate(-4)">
          <!-- Top arched saddle-leather carry handle -->
          <path d="M -88,-182 C -88,-268 88,-268 88,-182" fill="none" stroke="{INK}" stroke-width="34" stroke-linecap="round" />
          <path d="M -88,-182 C -88,-268 88,-268 88,-182" fill="none" stroke="url(#walnutWash)" stroke-width="20" stroke-linecap="round" />
          <path d="M -72,-206 C -54,-252 54,-252 72,-206" fill="none" stroke="url(#paperEdge)" stroke-width="4.5" stroke-linecap="round" />
          <!-- Brass handle mounts -->
          <rect x="-112" y="-204" width="38" height="28" rx="6" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" />
          <rect x="74" y="-204" width="38" height="28" rx="6" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" />
          <!-- Main dark-leather / slate executive briefcase body -->
          <rect x="-292" y="-182" width="584" height="372" rx="24" fill="url(#slateWash)" stroke="{INK}" stroke-width="10" />
          <rect x="-292" y="-182" width="584" height="372" rx="24" fill="url(#gouacheGrain)" />
          <rect x="46" y="-182" width="246" height="372" rx="20" fill="url(#hatch)" />
          <!-- Reinforced crimson-oxblood corner leather patches + brass studs -->
          <path d="M -292,-124 L -292,-158 A 24,24 0 0,1 -268,-182 L -232,-182 Z" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="6" />
          <path d="M 232,-182 L 268,-182 A 24,24 0 0,1 292,-158 L 292,-124 Z" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="6" />
          <path d="M -292,132 L -292,166 A 24,24 0 0,0 -268,190 L -232,190 Z" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="6" />
          <path d="M 232,190 L 268,190 A 24,24 0 0,0 292,166 L 292,132 Z" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="6" />
          <circle cx="-266" cy="164" r="6" fill="url(#brassGrad)" stroke="{INK}" stroke-width="3" />
          <circle cx="266" cy="164" r="6" fill="url(#brassGrad)" stroke="{INK}" stroke-width="3" />
          <!-- Structured upper briefcase flap + saddle stitching -->
          <path d="M -292,-158 A 24,24 0 0,1 -268,-182 L 268,-182 A 24,24 0 0,1 292,-158 L 292,-46 Q 292,-24 270,-24 L -270,-24 Q -292,-24 -292,-46 Z"
                fill="url(#slateWash)" stroke="{INK}" stroke-width="9" stroke-linejoin="round" />
          <path d="M -292,-158 A 24,24 0 0,1 -268,-182 L 268,-182 A 24,24 0 0,1 292,-158 L 292,-46 Q 292,-24 270,-24 L -270,-24 Q -292,-24 -292,-46 Z"
                fill="url(#gouacheGrain)" />
          <line x1="-266" y1="-168" x2="254" y2="-168" stroke="url(#paperEdge)" stroke-width="6" stroke-linecap="round" />
          <line x1="-272" y1="-40" x2="272" y2="-40" stroke="#E4BA60" stroke-width="4" stroke-dasharray="10 9" opacity="0.72" />
          <!-- Vertical saddle-leather luggage straps -->
          <rect x="-176" y="-182" width="42" height="372" rx="6" fill="url(#walnutWash)" stroke="{INK}" stroke-width="7" />
          <rect x="134" y="-182" width="42" height="372" rx="6" fill="url(#walnutWash)" stroke="{INK}" stroke-width="7" />
          <line x1="-164" y1="-168" x2="-164" y2="176" stroke="url(#paperEdge)" stroke-width="3.5" stroke-linecap="round" />
          <line x1="146" y1="-168" x2="146" y2="176" stroke="url(#paperEdge)" stroke-width="3.5" stroke-linecap="round" />
          <!-- Twin brass snap latches & strap buckles -->
          <rect x="-186" y="-58" width="62" height="68" rx="9" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" />
          <rect x="-168" y="-36" width="26" height="24" rx="4" fill="url(#slateWash)" stroke="{INK}" stroke-width="4" />
          <rect x="124" y="-58" width="62" height="68" rx="9" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" />
          <rect x="142" y="-36" width="26" height="24" rx="4" fill="url(#slateWash)" stroke="{INK}" stroke-width="4" />
          <!-- Center brass lock escutcheon -->
          <rect x="-28" y="-48" width="56" height="48" rx="8" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" />
          <circle cx="0" cy="-28" r="7" fill="{INK}" />
          <rect x="-3.5" y="-26" width="7" height="14" rx="2" fill="{INK}" />
          <!-- Dangling crimson archival luggage tag (zero text!) -->
          <g transform="translate(108,-178) rotate(14)">
            <line x1="0" y1="0" x2="0" y2="28" stroke="url(#walnutWash)" stroke-width="8" stroke-linecap="round" />
            <rect x="-26" y="24" width="52" height="86" rx="8" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="6" />
            <circle cx="0" cy="40" r="7" fill="url(#creamWash)" stroke="url(#brassGrad)" stroke-width="4" />
            <line x1="-14" y1="68" x2="14" y2="68" stroke="#E4BA60" stroke-width="5" stroke-linecap="round" />
            <line x1="-10" y1="86" x2="10" y2="86" stroke="#E4BA60" stroke-width="4" stroke-linecap="round" />
          </g>
        </g>"""

    if p == "megaphone":
        return f"""
        <g filter="url(#gouacheShadow)" transform="translate(590,460) rotate(-10)">
          <!-- Pistol-grip slate handle & brass trigger -->
          <path d="M -178,42 L -216,188 C -220,208 -204,224 -182,224 L -142,224 C -122,224 -110,208 -114,188 L -128,50 Z"
                fill="url(#slateWash)" stroke="{INK}" stroke-width="9" stroke-linejoin="round" />
          <path d="M -178,42 L -216,188 C -220,208 -204,224 -182,224 L -142,224 C -122,224 -110,208 -114,188 L -128,50 Z"
                fill="url(#hatch)" />
          <line x1="-178" y1="74" x2="-200" y2="188" stroke="url(#paperEdge)" stroke-width="5" stroke-linecap="round" />
          <path d="M -124,72 L -88,82 L -98,118 L -126,108 Z" fill="url(#brassGrad)" stroke="{INK}" stroke-width="6" stroke-linejoin="round" />
          <!-- Rear acoustic housing & crimson press button -->
          <rect x="-312" y="-24" width="30" height="48" rx="10" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="7" />
          <rect x="-288" y="-54" width="114" height="108" rx="22" fill="url(#slateWash)" stroke="{INK}" stroke-width="9" />
          <rect x="-288" y="-54" width="114" height="108" rx="22" fill="url(#gouacheGrain)" />
          <line x1="-268" y1="-38" x2="-194" y2="-38" stroke="url(#paperEdge)" stroke-width="5" stroke-linecap="round" />
          <!-- Brass junction collar -->
          <rect x="-192" y="-62" width="32" height="124" rx="8" fill="url(#brassGrad)" stroke="{INK}" stroke-width="8" />
          <!-- Flared terracotta/crimson conical horn bell -->
          <path d="M -164,-54 C -42,-66 84,-122 214,-196 L 214,196 C 84,122 -42,66 -164,54 Z"
                fill="url(#crimsonWash)" stroke="{INK}" stroke-width="10" stroke-linejoin="round" />
          <path d="M -164,-54 C -42,-66 84,-122 214,-196 L 214,196 C 84,122 -42,66 -164,54 Z"
                fill="url(#gouacheGrain)" />
          <!-- Crosshatched lower bell shadow depth -->
          <path d="M -164,12 C -42,20 84,58 214,108 L 214,196 C 84,122 -42,66 -164,54 Z" fill="url(#hatchDense)" />
          <path d="M -164,12 C -42,20 84,58 214,108 L 214,196 C 84,122 -42,66 -164,54 Z" fill="url(#hatch)" />
          <!-- Mid-horn brass reinforcing band -->
          <path d="M 10,-94 L 44,-110 L 44,110 L 10,94 Z" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" stroke-linejoin="round" />
          <!-- Warm paper-edge highlight streak along upper horn -->
          <path d="M -144,-40 C -36,-52 74,-100 182,-162" fill="none" stroke="{PAPER_EDGE}" stroke-width="11" stroke-linecap="round" opacity="0.68" />
          <!-- Flared brass bell mouth & crosshatched acoustic cavity -->
          <ellipse cx="214" cy="0" rx="54" ry="196" fill="url(#brassGrad)" stroke="{INK}" stroke-width="10" />
          <ellipse cx="222" cy="0" rx="36" ry="166" fill="url(#slateWash)" stroke="{INK}" stroke-width="7" />
          <ellipse cx="222" cy="0" rx="36" ry="166" fill="url(#hatchDense)" />
          <ellipse cx="208" cy="0" rx="15" ry="52" fill="url(#brassGrad)" stroke="{INK}" stroke-width="5" />
          <!-- Editorial broadcast sound-wave arcs (zero text!) -->
          <path d="M 288,-76 Q 326,0 288,76" fill="none" stroke="url(#brassGrad)" stroke-width="11" stroke-linecap="round" />
          <path d="M 288,-76 Q 326,0 288,76" fill="none" stroke="{INK}" stroke-width="3.5" stroke-linecap="round" />
          <path d="M 328,-122 Q 380,0 328,122" fill="none" stroke="url(#brassGrad)" stroke-width="11" stroke-linecap="round" />
          <path d="M 328,-122 Q 380,0 328,122" fill="none" stroke="{INK}" stroke-width="3.5" stroke-linecap="round" />
        </g>"""

    # Default / compass_globe
    return f"""
    <g filter="url(#gouacheShadow)" transform="translate(600,455)">
      <!-- Brass outer meridian bezel -->
      <circle cx="0" cy="0" r="244" fill="url(#brassGrad)" stroke="{INK}" stroke-width="10" />
      <path d="M -186,-132 A 228,228 0 0,1 134,-184" fill="none" stroke="url(#paperEdge)" stroke-width="8" stroke-linecap="round" />
      <circle cx="0" cy="0" r="206" fill="url(#creamWash)" stroke="{INK}" stroke-width="7" />
      <circle cx="0" cy="0" r="206" fill="url(#gouacheGrain)" />
      <!-- Globe latitude / longitude grid -->
      <circle cx="0" cy="0" r="168" fill="none" stroke="{TEAL}" stroke-width="4" opacity="0.55" />
      <ellipse cx="0" cy="0" rx="84" ry="168" fill="none" stroke="{TEAL}" stroke-width="4" opacity="0.55" />
      <line x1="-168" y1="0" x2="168" y2="0" stroke="{TEAL}" stroke-width="4" opacity="0.55" />
      <line x1="0" y1="-168" x2="0" y2="168" stroke="{TEAL}" stroke-width="4" opacity="0.55" />
      <!-- Cardinal star points -->
      <polygon points="0,-190 26,-26 190,0 26,26 0,190 -26,26 -190,0 -26,-26" fill="url(#slateWash)" stroke="{INK}" stroke-width="6" opacity="0.22" />
      <!-- Tilted crimson & navy compass needle -->
      <g transform="rotate(34)">
        <polygon points="0,-176 34,0 0,24 -34,0" fill="url(#crimsonWash)" stroke="{INK}" stroke-width="8" stroke-linejoin="round" />
        <polygon points="0,176 34,0 0,-24 -34,0" fill="url(#slateWash)" stroke="{INK}" stroke-width="8" stroke-linejoin="round" />
        <circle cx="0" cy="0" r="22" fill="url(#brassGrad)" stroke="{INK}" stroke-width="7" />
      </g>
    </g>"""


def build_prop_svg(prop: str, transparent: bool = True) -> str:
    """Build complete standalone 1200x900 New Yorker matte gouache-ink SVG markup (transparent by default)."""
    key = prop.lower().strip()
    if key not in PROPS:
        raise ValueError(f"Unknown prop '{prop}'. Valid props: {', '.join(PROPS)}")
    bg_rect = "" if transparent else f'<rect width="{W}" height="{H}" fill="{PAPER}" />'
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">'
        f"{_SVG_DEFS}"
        f"{bg_rect}"
        f"{_prop_svg_body(key)}"
        "</svg>"
    )


def synthesize_batch(items: list[tuple[str, Path]], transparent: bool = True) -> list[Path]:
    """Render one or more 1200x900 matte gouache-ink spot PNGs inside a single Chromium session."""
    from playwright.sync_api import sync_playwright
    _sdir = str(Path(__file__).resolve().parent)
    if _sdir not in sys.path:
        sys.path.insert(0, _sdir)
    from studio_common import find_chromium_executable

    out_paths: list[Path] = []
    bg_css = "transparent" if transparent else PAPER
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        with sync_playwright() as p:
            launch_kw: dict = {"headless": True, "args": ["--allow-file-access-from-files", "--disable-dev-shm-usage"]}
            exe = find_chromium_executable(p)
            if exe and exe != p.chromium.executable_path:
                launch_kw["executable_path"] = exe
            browser = p.chromium.launch(**launch_kw)
            ctx = None
            try:
                ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
                page = ctx.new_page()
                for idx, (prop, out_p) in enumerate(items):
                    out_p = Path(out_p)
                    out_p.parent.mkdir(parents=True, exist_ok=True)
                    svg_xml = build_prop_svg(prop, transparent=transparent)
                    html = (
                        "<!doctype html><html><head><meta charset='utf-8'>"
                        f"<style>html,body{{margin:0;padding:0;width:{W}px;height:{H}px;overflow:hidden;background:{bg_css};}}</style>"
                        f"</head><body>{svg_xml}</body></html>"
                    )
                    hp = tp / f"prop_{idx}.html"
                    hp.write_text(html, encoding="utf-8")
                    page.goto(hp.resolve().as_uri(), wait_until="load")
                    page.screenshot(path=str(out_p), type="png", omit_background=transparent)
                    out_paths.append(out_p)
            finally:
                if ctx is not None:
                    try:
                        ctx.close()
                    except Exception:
                        pass
                browser.close()
    return out_paths


def synthesize_editorial_prop(prop: str, out_path: Path, transparent: bool = True) -> Path:
    """Render a deterministic 1200x900 matte gouache-ink spot illustration PNG via headless Chromium."""
    return synthesize_batch([(prop, Path(out_path))], transparent=transparent)[0]


def self_test() -> int:
    from PIL import Image
    import numpy as np

    assert len(PROPS) == 20, f"expected 20 props, got {len(PROPS)}"
    for grad_id in ("creamWash", "tealWash", "crimsonWash", "slateWash", "brassGrad", "paperEdge"):
        assert f'id="{grad_id}"' in _SVG_DEFS, f"missing gradient {grad_id} in _SVG_DEFS"

    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        # Verify all 20 props emit clean zero-text SVG and render true transparent RGBA PNGs
        for prop in PROPS:
            svg = build_prop_svg(prop, transparent=True)
            assert "<svg " in svg and "</svg>" in svg, f"invalid svg for {prop}"
            assert "<text" not in svg.lower(), f"unexpected <text> element in {prop}"

        batch = [(prop, tp / f"{prop}.png") for prop in PROPS]
        outs = synthesize_batch(batch, transparent=True)
        for (prop, _), out in zip(batch, outs):
            im = Image.open(out).convert("RGBA")
            assert im.size == (W, H), f"bad size {im.size} for {prop}"
            arr = np.asarray(im, dtype=np.float32)
            # Verify all 4 corners have true transparent alpha == 0
            corners = (
                float(arr[0, 0, 3]),
                float(arr[0, W - 1, 3]),
                float(arr[H - 1, 0, 3]),
                float(arr[H - 1, W - 1, 3]),
            )
            assert max(corners) < 5.0, f"expected transparent corners for {prop}, got {corners}"
            # Verify non-blank opaque subject pixels in center ROI and overall frame
            center = arr[H // 4 : 3 * H // 4, W // 4 : 3 * W // 4]
            assert float((center[:, :, 3] > 200).mean()) > 0.08, f"blank center for {prop}"
            assert float(center[:, :, :3].std()) > 15.0, f"flat center pixels for {prop}"
            assert float((arr[:, :, 3] > 200).mean()) > 0.04, f"subject too small for {prop}"
            assert float(arr[:, :, :3].std()) > 15.0, f"flat image for {prop}"

        # Verify --paper-bg (transparent=False) opt-in renders opaque #F7F3EA paper corners
        paper_out = synthesize_editorial_prop("tape_reel", tp / "tape_reel_paper.png", transparent=False)
        paper_arr = np.asarray(Image.open(paper_out).convert("RGBA"), dtype=np.float32)
        assert float(paper_arr[0, 0, 3]) > 250.0, "expected opaque paper-bg corner alpha"
        expected_rgb = np.array([247.0, 243.0, 234.0], dtype=np.float32)
        assert float(np.abs(paper_arr[0, 0, :3] - expected_rgb).max()) <= 3.0, (
            f"expected {PAPER} corner RGB, got {paper_arr[0, 0, :3].tolist()}"
        )

    print(f"EDITORIAL_ART_SYNTH_SELF_TEST_PASS ({len(PROPS)} transparent RGBA props + paper-bg verified)")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline New Yorker Matte Gouache-Ink Spot-Prop Synthesizer (v14.0)")
    ap.add_argument("prop", nargs="?", help=f"Prop name ({', '.join(PROPS)})")
    ap.add_argument("out", nargs="?", help="Output PNG path")
    ap.add_argument("--list", action="store_true", help="List available editorial props")
    ap.add_argument("--paper-bg", action="store_true", help="Render opaque #F7F3EA paper background instead of transparent RGBA")
    ap.add_argument("--self-test", action="store_true", help="Verify SVG + Chromium transparent RGBA PNG synthesis for all 20 props")
    args = ap.parse_args()

    if args.list:
        print("\n".join(PROPS))
        return 0
    if args.self_test:
        return self_test()
    if not args.prop or not args.out:
        ap.error("Provide <prop> <out.png>, --list, or --self-test")
    out = synthesize_editorial_prop(args.prop, Path(args.out), transparent=not args.paper_bg)
    print(f"SYNTH_OK {args.prop} -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

