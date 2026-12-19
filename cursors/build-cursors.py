#!/usr/bin/env python3
"""Build the CarbonOLED dual XCursor (24/32/48px), native SVG Hyprcursor (.hlc)
pack, and cursor contact sheet (`assets/cursor-preview.webp`).

Designed for CarbonOLED (`carbon-oled`) on 4K OLED displays:
  - Minimalist precision-machined pointer: obsidian-carbon fill (`#0d0e12`),
    sharp soft off-white edge (`#d8dce4`), subtle warm amber-gold inner chevron
    (`#d49a4a`)
  - Animated Wait Spinner (`wait` / `progress`): 8-frame rotating segmented
    aperture ring cycling through muted Amber-Gold (`#d49a4a`), Muted Teal
    (`#5fa3a8`), and Graphite (`#4a505c`)
  - Full 24-shape XCursor + Hyprcursor set with complete X11/Wayland symlinks
    (`default`, `left_ptr`, `pointer`, `text`, `wait`, `progress`, `arrow`,
    `crosshair`, `help`, `move`, `not-allowed`, `grab`, `grabbing`, `hand1`,
    `hand2`, `col-resize`, `row-resize`, and standard desktop aliases)
  - Strict permissions (`0755` dirs, `0644` files) and built-in binary/zip
    integrity verification so cursors are guaranteed 100% visible.

Requirements:
  - rsvg-convert (librsvg)
  - Pillow (`uv run --with pillow python3 cursors/build-cursors.py`)
"""

from __future__ import annotations

import math
import os
import struct
import subprocess
import tempfile
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

THEME_NAME = "CarbonOLED"
THEME_COMMENT = "CarbonOLED — Precision-machined obsidian pointer & 8-frame segmented aperture spinner for Omarchy"

# CarbonOLED Low-Glare Palette
OLED_BLACK = "#000000"
OBSIDIAN_VOID = "#050507"
OBSIDIAN_CARBON = "#0d0e12"
MATTE_CARBON = "#16181d"
SEL_GRAPHITE = "#232730"
DARK_GRAPHITE = "#2a2d34"
MID_GRAPHITE = "#4a505c"
CARBON_ASH = "#646b78"
SOFT_OFFWHITE = "#c8cdd6"
STARLIGHT = "#d8dce4"
WARM_AMBER = "#d49a4a"
BRIGHT_AMBER = "#e3b26a"
OLED_TEAL = "#5fa3a8"
BRIGHT_TEAL = "#7cbdc2"
SOFT_SAGE = "#6a9978"
MUTED_RUST = "#c46d60"
ANODIZED_SLATE = "#6c7a89"
DESAT_MAUVE = "#9e7b9b"

SIZES = (24, 32, 48)
FRAME_DELAY_MS = 85

OVERRIDES: dict[str, list[str]] = {
    "alias": ["3085a0e285430894940527032f8b26df", "dnd-link", "link"],
    "all-resize": ["all-scroll", "fleur", "size_all"],
    "col-resize": ["split_h"],
    "context-menu": ["dnd-ask"],
    "copy": ["1081e37283d90000800003c07f3ef6bf", "dnd-copy"],
    "crosshair": ["cross", "cross_reverse", "diamond_cross", "tcross"],
    "default": ["X_cursor", "arrow", "dnd-move", "left_ptr", "move", "top_left_arrow"],
    "ew-resize": ["e-resize", "h_double_arrow", "left_side", "right_side", "sb_h_double_arrow", "size_hor", "w-resize"],
    "grab": ["hand1", "openhand"],
    "grabbing": ["closedhand", "dnd-none"],
    "help": ["d9ce0ab605698f320427677b458ad60b", "question_arrow", "whats_this"],
    "nesw-resize": ["bottom_left_corner", "fd_double_arrow", "ne-resize", "size_bdiag", "sw-resize", "top_right_corner"],
    "not-allowed": ["03b6e0fcb3499374a867c041f52298f0", "crossed_circle", "forbidden", "no-drop"],
    "ns-resize": ["bottom_side", "n-resize", "s-resize", "sb_v_double_arrow", "size_ver", "top_side", "v_double_arrow"],
    "nwse-resize": ["bd_double_arrow", "bottom_right_corner", "nw-resize", "se-resize", "size_fdiag", "top_left_corner"],
    "pointer": ["9d800788f1b08800ae810202380a0822", "e29285e634086352946a0e7090d73106", "hand", "hand2", "pointing_hand"],
    "progress": ["08e8e1c95fe2fc01f976f1e063a24ccd", "3ecb610c1bf2410f44200f48c40d3599", "half-busy", "left_ptr_watch"],
    "row-resize": ["split_v"],
    "text": ["ibeam", "xterm"],
    "wait": ["watch"],
}

HOTSPOTS: dict[str, tuple[float, float]] = {
    "default": (3.0, 2.5),
    "pointer": (11.0, 3.0),
    "text": (16.0, 16.0),
    "vertical-text": (16.0, 16.0),
    "crosshair": (16.0, 16.0),
    "cell": (16.0, 16.0),
    "grab": (16.0, 14.0),
    "grabbing": (16.0, 15.0),
    "all-resize": (16.0, 16.0),
    "ew-resize": (16.0, 16.0),
    "ns-resize": (16.0, 16.0),
    "nwse-resize": (16.0, 16.0),
    "nesw-resize": (16.0, 16.0),
    "col-resize": (16.0, 16.0),
    "row-resize": (16.0, 16.0),
    "not-allowed": (16.0, 16.0),
    "help": (3.0, 2.5),
    "context-menu": (3.0, 2.5),
    "copy": (3.0, 2.5),
    "alias": (3.0, 2.5),
    "zoom-in": (14.0, 14.0),
    "zoom-out": (14.0, 14.0),
    "wait": (16.0, 16.0),
    "progress": (3.0, 2.5),
}


def svg_wrap(body: str) -> str:
    """Clean, filter-free SVG compatible with both librsvg and Hyprcursor."""
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 32 32">\n'
        "  <defs>\n"
        '    <linearGradient id="carbonCore" x1="0%" y1="0%" x2="100%" y2="100%">\n'
        f'      <stop offset="0%" stop-color="{MATTE_CARBON}"/>\n'
        f'      <stop offset="45%" stop-color="{OBSIDIAN_CARBON}"/>\n'
        f'      <stop offset="100%" stop-color="{OBSIDIAN_VOID}"/>\n'
        "    </linearGradient>\n"
        '    <linearGradient id="amberAccent" x1="0%" y1="0%" x2="100%" y2="100%">\n'
        f'      <stop offset="0%" stop-color="{BRIGHT_AMBER}"/>\n'
        f'      <stop offset="100%" stop-color="{WARM_AMBER}"/>\n'
        "    </linearGradient>\n"
        "  </defs>\n"
        f"{body}\n"
        "</svg>\n"
    )


def carbon_machined_pointer(scale: float = 1.0) -> str:
    """Minimalist precision-machined pointer:
    - Obsidian-carbon fill (#0d0e12)
    - Sharp soft off-white edge (#d8dce4)
    - Subtle warm amber-gold inner chevron (#d49a4a)
    """
    tf = f' transform="scale({scale:.3f})"' if scale != 1.0 else ""
    pts = "3.0,2.5 5.1,24.4 10.6,18.9 14.8,28.1 17.8,26.8 13.6,17.7 22.1,15.8"
    return (
        f"  <g{tf}>\n"
        # Subtle dark silhouette for crisp separation on bright web pages
        f'    <polygon points="{pts}" transform="translate(0.7, 0.9)" fill="{OLED_BLACK}" fill-opacity="0.68"/>\n'
        # Sharp soft off-white outer edge (#d8dce4)
        f'    <polygon points="{pts}" fill="none" stroke="{STARLIGHT}" stroke-width="2.35" stroke-linejoin="miter" stroke-miterlimit="3"/>\n'
        # Obsidian-carbon machined fill (#0d0e12)
        f'    <polygon points="{pts}" fill="url(#carbonCore)" stroke="{DARK_GRAPHITE}" stroke-width="0.55" stroke-linejoin="miter" stroke-miterlimit="3"/>\n'
        # Subtle warm amber-gold inner chevron (#d49a4a)
        f'    <polyline points="6.6,17.2 7.8,10.8 14.2,13.6" fill="none" stroke="{WARM_AMBER}" stroke-width="1.65" stroke-linecap="square" stroke-linejoin="miter"/>\n'
        # Precision machined center bevel line in dark graphite -> amber
        f'    <line x1="6.4" y1="6.6" x2="11.2" y2="14.9" stroke="{MID_GRAPHITE}" stroke-width="1.05" stroke-linecap="square"/>\n'
        # Subtle muted teal index notch on stem
        f'    <line x1="13.2" y1="20.8" x2="15.9" y2="26.2" stroke="{OLED_TEAL}" stroke-width="1.20" stroke-linecap="round"/>\n'
        # Precision tip highlight
        f'    <polygon points="3.0,2.5 5.4,4.4 4.1,5.7" fill="{STARLIGHT}"/>\n'
        "  </g>"
    )


def aperture_ring_spinner_svg(cx: float, cy: float, r: float, frame_idx: int) -> str:
    """1 of 8 frames of a rotating segmented aperture ring cycling through
    muted Amber-Gold (#d49a4a), Muted Teal (#5fa3a8), and Graphite (#4a505c)."""
    angle = frame_idx * 45.0
    cycle_palette = [WARM_AMBER, OLED_TEAL, MID_GRAPHITE]
    lead_col = cycle_palette[frame_idx % 3]
    r_inner = r * 0.56

    def arc_path(rad: float, deg0: float, deg1: float) -> str:
        a0, a1 = math.radians(deg0), math.radians(deg1)
        x0, y0 = cx + rad * math.cos(a0), cy + rad * math.sin(a0)
        x1, y1 = cx + rad * math.cos(a1), cy + rad * math.sin(a1)
        large = 1 if (deg1 - deg0) > 180 else 0
        return f"M {x0:.2f},{y0:.2f} A {rad:.2f},{rad:.2f} 0 {large},1 {x1:.2f},{y1:.2f}"

    # 6 segmented aperture arcs cycling Amber-Gold -> Muted Teal -> Graphite
    arcs = []
    for k in range(6):
        col = cycle_palette[(k + frame_idx) % 3]
        a0 = angle + k * 60.0 + 7.0
        a1 = angle + (k + 1) * 60.0 - 9.0
        width = 2.55 if col != MID_GRAPHITE else 2.05
        arcs.append(
            f'    <path d="{arc_path(r, a0, a1)}" fill="none" stroke="{col}" stroke-width="{width}" stroke-linecap="butt"/>'
        )

    # Inner hexagonal aperture pupil outline rotating counter-clockwise
    hex_pts = []
    for k in range(6):
        a = math.radians(-angle * 0.5 + k * 60.0)
        hex_pts.append(f"{cx + r_inner * math.cos(a):.2f},{cy + r_inner * math.sin(a):.2f}")
    hex_str = " ".join(hex_pts)

    # Leading precision marker dot on the active amber/teal segment
    lead_a = math.radians(angle + 25.0)
    lx, ly = cx + (r + 0.1) * math.cos(lead_a), cy + (r + 0.1) * math.sin(lead_a)

    return (
        "  <g>\n"
        # Obsidian-carbon disc backing with crisp soft off-white rim
        f'    <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r + 2.1:.2f}" fill="{OBSIDIAN_CARBON}" fill-opacity="0.96" stroke="{STARLIGHT}" stroke-width="0.95"/>\n'
        f'    <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="none" stroke="{MATTE_CARBON}" stroke-width="1.3"/>\n'
        + "\n".join(arcs) + "\n"
        f'    <polygon points="{hex_str}" fill="{OLED_BLACK}" stroke="{DARK_GRAPHITE}" stroke-width="1.15" stroke-linejoin="miter"/>\n'
        f'    <circle cx="{lx:.2f}" cy="{ly:.2f}" r="1.45" fill="{STARLIGHT}" stroke="{lead_col}" stroke-width="0.55"/>\n'
        f'    <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r * 0.19:.2f}" fill="{lead_col}"/>\n'
        "  </g>"
    )


def arrow_double_svg(angle_deg: float, accent: str = WARM_AMBER) -> str:
    return (
        f'  <g transform="rotate({angle_deg} 16 16)">\n'
        f'    <path d="M 3.5,16 L 10.5,10.5 L 10.5,13.6 L 21.5,13.6 L 21.5,10.5 L 28.5,16 L 21.5,21.5 L 21.5,18.4 L 10.5,18.4 L 10.5,21.5 Z" '
        f'fill="url(#carbonCore)" stroke="{STARLIGHT}" stroke-width="1.75" stroke-linejoin="miter"/>\n'
        f'    <polygon points="16,13.6 18.4,16 16,18.4 13.6,16" fill="{accent}"/>\n'
        "  </g>"
    )


def split_resize_svg(angle_deg: float) -> str:
    return (
        f'  <g transform="rotate({angle_deg} 16 16)">\n'
        f'    <rect x="14.3" y="4.5" width="3.4" height="23" rx="1.4" fill="{OBSIDIAN_CARBON}" stroke="{WARM_AMBER}" stroke-width="1.35"/>\n'
        f'    <polygon points="3.5,16 11,11 11,21" fill="url(#carbonCore)" stroke="{STARLIGHT}" stroke-width="1.5" stroke-linejoin="miter"/>\n'
        f'    <polygon points="28.5,16 21,11 21,21" fill="url(#carbonCore)" stroke="{STARLIGHT}" stroke-width="1.5" stroke-linejoin="miter"/>\n'
        "  </g>"
    )


def badge_on_pointer(badge_body: str) -> str:
    return carbon_machined_pointer(0.84) + "\n" + badge_body


def build_svg_map() -> dict[str, list[str]]:
    svgs: dict[str, list[str]] = {}

    svgs["default"] = [svg_wrap(carbon_machined_pointer())]

    # Minimalist precision pointing hand
    svgs["pointer"] = [svg_wrap(
        f'  <path d="M 11,3.2 C 12.6,3.2 13.4,4.4 13.4,6 L 13.4,12.5 L 15.6,11.6 C 17,11.6 17.8,12.5 18,13.6 '
        f'L 20.1,12.9 C 21.5,12.9 22.4,13.8 22.5,15 L 24.4,14.8 C 25.6,15 26.3,16 26.3,17.4 L 25.7,22.8 '
        f'C 25.3,26.2 22.5,28.5 18.8,28.5 L 13.8,28.5 C 10.9,28.5 8.8,26.8 7.5,24.2 L 4.8,18.8 '
        f'C 4.1,17.3 4.8,15.8 6.3,15.5 C 7.5,15.3 8.4,16 9.1,17.2 L 9.1,6 C 9.1,4.4 9.7,3.2 11,3.2 Z" '
        f'fill="url(#carbonCore)" stroke="{STARLIGHT}" stroke-width="1.85" stroke-linejoin="round"/>\n'
        f'  <line x1="11.2" y1="6.4" x2="11.2" y2="14.8" stroke="{WARM_AMBER}" stroke-width="1.45" stroke-linecap="round"/>\n'
        f'  <line x1="12.2" y1="24.6" x2="21.4" y2="24.6" stroke="{OLED_TEAL}" stroke-width="1.50" stroke-linecap="round"/>'
    )]

    # Precision I-beam text cursor
    svgs["text"] = [svg_wrap(
        f'  <path d="M 10.5,4.5 L 21.5,4.5 M 10.5,27.5 L 21.5,27.5 M 16,4.5 L 16,27.5" '
        f'fill="none" stroke="{OBSIDIAN_CARBON}" stroke-width="4.6" stroke-linecap="round"/>\n'
        f'  <path d="M 10.5,4.5 L 21.5,4.5 M 10.5,27.5 L 21.5,27.5 M 16,4.5 L 16,27.5" '
        f'fill="none" stroke="{STARLIGHT}" stroke-width="1.85" stroke-linecap="round"/>\n'
        f'  <line x1="12.8" y1="16" x2="19.2" y2="16" stroke="{WARM_AMBER}" stroke-width="1.75" stroke-linecap="round"/>'
    )]

    svgs["vertical-text"] = [svg_wrap(
        f'  <g transform="rotate(90 16 16)">\n'
        f'    <path d="M 10.5,4.5 L 21.5,4.5 M 10.5,27.5 L 21.5,27.5 M 16,4.5 L 16,27.5" '
        f'fill="none" stroke="{OBSIDIAN_CARBON}" stroke-width="4.6" stroke-linecap="round"/>\n'
        f'    <path d="M 10.5,4.5 L 21.5,4.5 M 10.5,27.5 L 21.5,27.5 M 16,4.5 L 16,27.5" '
        f'fill="none" stroke="{STARLIGHT}" stroke-width="1.85" stroke-linecap="round"/>\n'
        f'    <line x1="12.8" y1="16" x2="19.2" y2="16" stroke="{WARM_AMBER}" stroke-width="1.75" stroke-linecap="round"/>\n'
        "  </g>"
    )]

    # Precision reticle crosshair
    svgs["crosshair"] = [svg_wrap(
        f'  <circle cx="16" cy="16" r="7.5" fill="none" stroke="{OBSIDIAN_CARBON}" stroke-width="3.2"/>\n'
        f'  <circle cx="16" cy="16" r="7.5" fill="none" stroke="{OLED_TEAL}" stroke-width="1.45"/>\n'
        f'  <path d="M 16,3.5 L 16,11.5 M 16,20.5 L 16,28.5 M 3.5,16 L 11.5,16 M 20.5,16 L 28.5,16" '
        f'stroke="{OBSIDIAN_CARBON}" stroke-width="3.8" stroke-linecap="round"/>\n'
        f'  <path d="M 16,3.5 L 16,11.5 M 16,20.5 L 16,28.5 M 3.5,16 L 11.5,16 M 20.5,16 L 28.5,16" '
        f'stroke="{STARLIGHT}" stroke-width="1.65" stroke-linecap="round"/>\n'
        f'  <circle cx="16" cy="16" r="1.8" fill="{WARM_AMBER}"/>'
    )]

    svgs["cell"] = [svg_wrap(
        f'  <path d="M 13,4.5 H 19 V 13 H 27.5 V 19 H 19 V 27.5 H 13 V 19 H 4.5 V 13 H 13 Z" '
        f'fill="url(#carbonCore)" stroke="{STARLIGHT}" stroke-width="1.70" stroke-linejoin="miter"/>\n'
        f'  <polygon points="16,13.6 18.4,16 16,18.4 13.6,16" fill="{OLED_TEAL}"/>'
    )]

    # Open grab hand
    svgs["grab"] = [svg_wrap(
        f'  <path d="M 10,12 L 10,7.5 C 10,6.3 12.2,6.3 12.2,7.5 L 12.2,12 L 13.8,6.5 C 13.8,5.3 16.2,5.3 16.2,6.5 '
        f'L 16.2,12 L 17.8,7.2 C 17.8,6 20.2,6 20.2,7.2 L 20.2,12.5 L 21.8,9.5 C 21.8,8.4 24,8.6 24,10 L 24,19 '
        f'C 24,23.5 21,26.8 16.5,26.8 L 13.5,26.8 C 9.8,26.8 7.5,24.2 6.8,20.5 L 5.8,14.8 C 5.6,13.4 7.6,12.6 8.6,14 Z" '
        f'fill="url(#carbonCore)" stroke="{STARLIGHT}" stroke-width="1.80" stroke-linejoin="round"/>\n'
        f'  <line x1="11" y1="22.8" x2="20.5" y2="22.8" stroke="{WARM_AMBER}" stroke-width="1.50" stroke-linecap="round"/>'
    )]

    # Closed grab fist
    svgs["grabbing"] = [svg_wrap(
        f'  <path d="M 8.5,14.5 C 8.5,11.2 11,10 13.2,11 C 14.5,9.8 17.5,9.8 18.8,11 C 21,10.2 23.5,11.6 23.5,14.5 '
        f'L 23.5,20 C 23.5,24.2 20.5,26.8 16.2,26.8 L 13.8,26.8 C 10,26.8 8,24 8,20 Z" '
        f'fill="url(#carbonCore)" stroke="{STARLIGHT}" stroke-width="1.85" stroke-linejoin="round"/>\n'
        f'  <line x1="11.5" y1="22.4" x2="20" y2="22.4" stroke="{BRIGHT_AMBER}" stroke-width="1.55" stroke-linecap="round"/>'
    )]

    # 4-way precision move
    svgs["all-resize"] = [svg_wrap(
        f'  <path d="M 16,3 L 20.5,8.5 H 17.8 V 14.2 H 23.5 V 11.5 L 29,16 L 23.5,20.5 V 17.8 H 17.8 V 23.5 H 20.5 '
        f'L 16,29 L 11.5,23.5 H 14.2 V 17.8 H 8.5 V 20.5 L 3,16 L 8.5,11.5 V 14.2 H 14.2 V 8.5 H 11.5 Z" '
        f'fill="url(#carbonCore)" stroke="{STARLIGHT}" stroke-width="1.60" stroke-linejoin="miter"/>\n'
        f'  <circle cx="16" cy="16" r="2.2" fill="{WARM_AMBER}"/>'
    )]

    svgs["ew-resize"] = [svg_wrap(arrow_double_svg(0, WARM_AMBER))]
    svgs["ns-resize"] = [svg_wrap(arrow_double_svg(90, WARM_AMBER))]
    svgs["nwse-resize"] = [svg_wrap(arrow_double_svg(45, OLED_TEAL))]
    svgs["nesw-resize"] = [svg_wrap(arrow_double_svg(-45, OLED_TEAL))]
    svgs["col-resize"] = [svg_wrap(split_resize_svg(0))]
    svgs["row-resize"] = [svg_wrap(split_resize_svg(90))]

    # Muted Rust not-allowed badge
    svgs["not-allowed"] = [svg_wrap(
        f'  <circle cx="16" cy="16" r="10.2" fill="{OBSIDIAN_CARBON}" stroke="{STARLIGHT}" stroke-width="1.80"/>\n'
        f'  <circle cx="16" cy="16" r="8.2" fill="none" stroke="{MUTED_RUST}" stroke-width="2.15"/>\n'
        f'  <line x1="10.2" y1="10.2" x2="21.8" y2="21.8" stroke="{WARM_AMBER}" stroke-width="2.25" stroke-linecap="round"/>'
    )]

    # Help badge
    svgs["help"] = [svg_wrap(badge_on_pointer(
        f'  <circle cx="22.5" cy="23.5" r="6.4" fill="{OBSIDIAN_CARBON}" stroke="{WARM_AMBER}" stroke-width="1.55"/>\n'
        f'  <text x="22.5" y="27.2" text-anchor="middle" font-family="sans-serif" font-weight="bold" font-size="10.5" fill="{STARLIGHT}">?</text>'
    ))]

    # Context menu badge
    svgs["context-menu"] = [svg_wrap(badge_on_pointer(
        f'  <rect x="17" y="18.2" width="11.5" height="10.5" rx="1.6" fill="{OBSIDIAN_CARBON}" stroke="{WARM_AMBER}" stroke-width="1.40"/>\n'
        f'  <line x1="19.5" y1="21.2" x2="26" y2="21.2" stroke="{STARLIGHT}" stroke-width="1.20" stroke-linecap="round"/>\n'
        f'  <line x1="19.5" y1="23.5" x2="26" y2="23.5" stroke="{WARM_AMBER}" stroke-width="1.20" stroke-linecap="round"/>\n'
        f'  <line x1="19.5" y1="25.8" x2="24.5" y2="25.8" stroke="{OLED_TEAL}" stroke-width="1.20" stroke-linecap="round"/>'
    ))]

    # Copy badge
    svgs["copy"] = [svg_wrap(badge_on_pointer(
        f'  <circle cx="22.5" cy="23.5" r="6.2" fill="{OBSIDIAN_CARBON}" stroke="{SOFT_SAGE}" stroke-width="1.55"/>\n'
        f'  <path d="M 22.5,20.2 V 26.8 M 19.2,23.5 H 25.8" stroke="{STARLIGHT}" stroke-width="1.75" stroke-linecap="round"/>'
    ))]

    # Alias / link badge
    svgs["alias"] = [svg_wrap(badge_on_pointer(
        f'  <circle cx="22.5" cy="23.5" r="6.2" fill="{OBSIDIAN_CARBON}" stroke="{OLED_TEAL}" stroke-width="1.55"/>\n'
        f'  <path d="M 19.8,25.8 C 20,22.8 21.8,21.4 25.0,21.4 M 23.0,19.6 L 25.4,21.4 L 23.0,23.2" '
        f'fill="none" stroke="{STARLIGHT}" stroke-width="1.45" stroke-linecap="round" stroke-linejoin="round"/>'
    ))]

    # Zoom-in / Zoom-out
    for zname, plus in [("zoom-in", True), ("zoom-out", False)]:
        vert = f'<line x1="13.5" y1="10.4" x2="13.5" y2="16.6" stroke="{BRIGHT_AMBER}" stroke-width="1.70" stroke-linecap="round"/>' if plus else ""
        svgs[zname] = [svg_wrap(
            f'  <line x1="19.5" y1="19.5" x2="27.2" y2="27.2" stroke="{STARLIGHT}" stroke-width="3.8" stroke-linecap="round"/>\n'
            f'  <line x1="19.5" y1="19.5" x2="27.2" y2="27.2" stroke="{WARM_AMBER}" stroke-width="1.9" stroke-linecap="round"/>\n'
            f'  <circle cx="13.5" cy="13.5" r="8.2" fill="{OBSIDIAN_CARBON}" stroke="{STARLIGHT}" stroke-width="1.80"/>\n'
            f'  <circle cx="13.5" cy="13.5" r="6.6" fill="none" stroke="{OLED_TEAL}" stroke-width="1.05"/>\n'
            f'  <line x1="10.4" y1="13.5" x2="16.6" y2="13.5" stroke="{BRIGHT_AMBER}" stroke-width="1.70" stroke-linecap="round"/>\n'
            f'  {vert}'
        )]

    # 8-frame rotating segmented aperture ring (Amber-Gold / Muted Teal / Graphite)
    svgs["wait"] = [svg_wrap(aperture_ring_spinner_svg(16.0, 16.0, 10.2, i)) for i in range(8)]
    # 8-frame progress (CarbonOLED pointer + rotating segmented aperture badge)
    svgs["progress"] = [
        svg_wrap(badge_on_pointer(aperture_ring_spinner_svg(22.2, 23.2, 6.0, i)))
        for i in range(8)
    ]

    return svgs


def render_svg_to_rgba(svg_text: str, size: int, tmp_dir: Path) -> Image.Image:
    svg_path = tmp_dir / "icon.svg"
    png_path = tmp_dir / f"icon_{size}.png"
    svg_path.write_text(svg_text, encoding="utf-8")
    subprocess.run(
        ["rsvg-convert", "-w", str(size), "-h", str(size), str(svg_path), "-o", str(png_path)],
        check=True,
    )
    with Image.open(png_path) as im:
        return im.convert("RGBA")


def write_xcursor(out_path: Path, frames: list[tuple[int, int, int, int, Image.Image]]) -> None:
    """Write standard Xcursor binary file (premultiplied ARGB little-endian)."""
    ntoc = len(frames)
    toc_entries = bytearray()
    chunks = bytearray()
    cursor_pos = 16 + ntoc * 12

    for size, hx, hy, delay, img in frames:
        w, h = img.size
        rgba = img.tobytes("raw", "RGBA")
        pixels = bytearray(w * h * 4)
        for i in range(0, len(rgba), 4):
            r, g, b, a = rgba[i], rgba[i + 1], rgba[i + 2], rgba[i + 3]
            pr = (r * a + 127) // 255
            pg = (g * a + 127) // 255
            pb = (b * a + 127) // 255
            pixels[i] = pb
            pixels[i + 1] = pg
            pixels[i + 2] = pr
            pixels[i + 3] = a

        toc_entries += struct.pack("<III", 0xFFFD0002, size, cursor_pos)
        chunks += struct.pack("<9I", 36, 0xFFFD0002, size, 1, w, h, hx, hy, delay)
        chunks += pixels
        cursor_pos += 36 + len(pixels)

    header = struct.pack("<4sIII", b"Xcur", 16, 0x10000, ntoc)
    out_path.write_bytes(header + toc_entries + chunks)


def write_hlc(
    out_path: Path,
    name: str,
    svg_frames: list[str],
    hx_norm: float,
    hy_norm: float,
    overrides: list[str],
) -> None:
    """Package a native SVG Hyprcursor (.hlc) zip archive."""
    meta_lines = [
        "resize_algorithm = none",
        f"hotspot_x = {hx_norm:.4f}",
        f"hotspot_y = {hy_norm:.4f}",
    ]
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        if len(svg_frames) == 1:
            fname = f"{name}.svg"
            meta_lines.append(f"define_size = 0, {fname}")
            zf.writestr(fname, svg_frames[0])
        else:
            for idx, frame in enumerate(svg_frames):
                fname = f"{name}_{idx:02d}.svg"
                meta_lines.append(f"define_size = 0, {fname}, {FRAME_DELAY_MS}")
                zf.writestr(fname, frame)
        for ov in overrides:
            meta_lines.append(f"define_override = {ov}")
        zf.writestr("meta.hl", "\n".join(meta_lines) + "\n")


def resolve_font(pattern: str) -> str:
    return subprocess.check_output(["fc-match", "-f", "%{file}", pattern], text=True).strip()


def render_cursor_preview_sheet(svg_map: dict[str, list[str]], out_path: Path, tmp_dir: Path) -> None:
    """Render a CarbonOLED-styled cursor contact sheet for inspection & README."""
    W, H = 1600, 820
    bg = (0, 0, 0)                # #000000 True OLED Black
    void = (5, 5, 7)              # #050507 Obsidian Void
    card_bg = (13, 14, 18)        # #0d0e12 Obsidian Carbon
    raised = (22, 24, 29)         # #16181d Matte Carbon
    border = (42, 45, 52)         # #2a2d34 Dark Graphite
    mid_graph = (74, 80, 92)      # #4a505c Graphite
    muted = (100, 107, 120)       # #646b78 Carbon Ash
    fg = (200, 205, 214)          # #c8cdd6 Soft Off-White
    bright = (216, 220, 228)      # #d8dce4 Muted Starlight
    amber = (212, 154, 74)        # #d49a4a Warm Amber
    teal = (95, 163, 168)         # #5fa3a8 Muted OLED Teal
    sage = (106, 153, 120)        # #6a9978 Soft Sage

    img = Image.new("RGBA", (W, H), (*bg, 255))
    draw = ImageDraw.Draw(img)

    # Outer precision hairline frame
    draw.rectangle([16, 16, W - 16, H - 16], outline=(*border, 220), width=1)
    draw.rectangle([22, 22, W - 22, H - 22], outline=(*raised, 200), width=1)

    f_sans_path = resolve_font("Commissioner:style=Bold")
    f_bold_path = resolve_font("JetBrainsMono Nerd Font:style=Bold")
    f_reg_path = resolve_font("JetBrainsMono Nerd Font:style=Regular")
    f_title = ImageFont.truetype(f_sans_path, 44)
    f_sub = ImageFont.truetype(f_reg_path, 14)
    f_badge = ImageFont.truetype(f_bold_path, 13)
    f_name = ImageFont.truetype(f_bold_path, 13)
    f_desc = ImageFont.truetype(f_reg_path, 11)
    f_sec = ImageFont.truetype(f_bold_path, 14)

    # Header
    draw.text((48, 30), "CarbonOLED", font=f_title, fill=(*bright, 255))
    draw.text((48, 86), "PRECISION OLED CURSOR PACK  //  CARBON-OLED  •  #0D0E12", font=f_sub, fill=(*fg, 220))

    # Spec pill badge
    bx0, by0, bx1, by1 = 960, 44, 1552, 84
    draw.rounded_rectangle([bx0, by0, bx1, by1], radius=6, fill=(*void, 255), outline=(*amber, 190), width=1)
    draw.text((bx0 + 22, by0 + 12), "XCURSOR 24/32/48px  •  HYPRCURSOR .HLC  •  94 ENTRIES", font=f_badge, fill=(*bright, 255))

    # Amber -> Graphite -> Teal divider
    draw.rectangle([48, 112, 620, 115], fill=(*amber, 230))
    draw.rectangle([630, 112, 1020, 115], fill=(*border, 255))
    draw.rectangle([1030, 112, W - 48, 115], fill=(*teal, 230))

    grid_items = [
        ("default", "Machined Pointer"),
        ("pointer", "Precision Hand"),
        ("text", "Calibrated I-Beam"),
        ("crosshair", "OLED Reticle"),
        ("grab", "Open Grip"),
        ("grabbing", "Locked Grip"),
        ("all-resize", "4-Way Move"),
        ("not-allowed", "Rust Guard"),
        ("ew-resize", "Resize H"),
        ("ns-resize", "Resize V"),
        ("nwse-resize", "Resize NW-SE"),
        ("nesw-resize", "Resize NE-SW"),
        ("col-resize", "Split Col"),
        ("row-resize", "Split Row"),
        ("help", "Query Badge"),
        ("progress", "Pointer + Iris"),
    ]

    cols = 8
    margin_x = 48
    gap_x = 14
    card_w = (W - 2 * margin_x - (cols - 1) * gap_x) // cols
    card_h = 178
    row_ys = [136, 330]
    row_accents = [amber, teal, border, sage]

    for idx, (cname, cdesc) in enumerate(grid_items):
        r = idx // cols
        c = idx % cols
        x0 = margin_x + c * (card_w + gap_x)
        y0 = row_ys[r]
        x1 = x0 + card_w
        y1 = y0 + card_h

        draw.rounded_rectangle([x0, y0, x1, y1], radius=6, fill=(*void, 255), outline=(*raised, 255), width=1)
        top_accent = row_accents[(r * 3 + c) % len(row_accents)]
        draw.rectangle([x0 + 12, y0, x1 - 12, y0 + 2], fill=(*top_accent, 210))

        sx0, sy0, sx1, sy1 = x0 + 12, y0 + 12, x1 - 12, y0 + 122
        draw.rounded_rectangle([sx0, sy0, sx1, sy1], radius=5, fill=(*card_bg, 255), outline=(*border, 190), width=1)

        icon = render_svg_to_rgba(svg_map[cname][0], 84, tmp_dir)
        img.alpha_composite(icon, ((sx0 + sx1) // 2 - 42, (sy0 + sy1) // 2 - 42))

        tw1 = draw.textlength(cname, font=f_name)
        tw2 = draw.textlength(cdesc, font=f_desc)
        draw.text(((x0 + x1) / 2 - tw1 / 2, y0 + 132), cname, font=f_name, fill=(*bright, 255))
        draw.text(((x0 + x1) / 2 - tw2 / 2, y0 + 153), cdesc, font=f_desc, fill=(*muted, 255))

    # Bottom 8-frame rotating segmented aperture ring showcase
    draw.text(
        (48, 532),
        "WAIT SPINNER  //  8-FRAME SEGMENTED APERTURE RING (AMBER #D49A4A • TEAL #5FA3A8 • GRAPHITE #4A505C  |  85ms)",
        font=f_sec,
        fill=(*amber, 240),
    )

    box_x0, box_y0, box_x1, box_y1 = 48, 562, W - 48, 760
    draw.rounded_rectangle([box_x0, box_y0, box_x1, box_y1], radius=8, fill=(*void, 255), outline=(*border, 220), width=1)

    f_pad_x = 18
    f_gap = 14
    fw = (box_x1 - box_x0 - 2 * f_pad_x - 7 * f_gap) // 8
    cycle_cols = [amber, teal, mid_graph]
    for i in range(8):
        fx0 = box_x0 + f_pad_x + i * (fw + f_gap)
        fy0 = box_y0 + 16
        fx1 = fx0 + fw
        fy1 = fy0 + 116
        draw.rounded_rectangle([fx0, fy0, fx1, fy1], radius=5, fill=(*card_bg, 255), outline=(*border, 210), width=1)

        frame_img = render_svg_to_rgba(svg_map["wait"][i], 84, tmp_dir)
        img.alpha_composite(frame_img, ((fx0 + fx1) // 2 - 42, (fy0 + fy1) // 2 - 42))

        lbl = f"FRAME {i + 1:02d}"
        deg = f"{i * 45}°"
        draw.text(((fx0 + fx1) / 2 - draw.textlength(lbl, font=f_name) / 2, fy1 + 12), lbl, font=f_name, fill=(*bright, 255))
        draw.text(((fx0 + fx1) / 2 - draw.textlength(deg, font=f_desc) / 2, fy1 + 33), deg, font=f_desc, fill=(*cycle_cols[i % 3], 255))

    # Footer
    draw.text(
        (48, 778),
        "PALETTE: OBSIDIAN #0D0E12  •  STARLIGHT #D8DCE4  •  AMBER #D49A4A  •  TEAL #5FA3A8  •  GRAPHITE #4A505C",
        font=f_desc,
        fill=(*fg, 200),
    )
    colophon = "CARBONOLED // BUILT BY TECHAERIS"
    draw.text((W - 48 - draw.textlength(colophon, font=f_desc), 778), colophon, font=f_desc, fill=(*muted, 255))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(out_path, format="WEBP", quality=88, method=6)


def enforce_permissions(base_dir: Path) -> None:
    os.chmod(base_dir, 0o755)
    for root, dirs, files in os.walk(base_dir):
        os.chmod(root, 0o755)
        for d in dirs:
            os.chmod(Path(root) / d, 0o755)
        for f in files:
            p = Path(root) / f
            if not p.is_symlink():
                os.chmod(p, 0o644)


def verify_cursor_pack(base_dir: Path) -> None:
    """Validate every manifest, XCursor binary, symlink, and Hyprcursor .hlc archive."""
    for mf in ("index.theme", "manifest.hl"):
        p = base_dir / mf
        assert p.is_file() and p.stat().st_size > 20, f"Invalid or empty manifest: {p}"

    xcur_dir = base_dir / "cursors"
    hcur_dir = base_dir / "hyprcursors"

    essential = [
        "default", "left_ptr", "pointer", "text", "wait", "progress",
        "arrow", "crosshair", "help", "move", "not-allowed", "grab",
        "grabbing", "hand1", "hand2", "col-resize", "row-resize",
    ]
    for name in essential:
        p = xcur_dir / name
        assert p.exists(), f"Missing essential XCursor entry: {p}"
        resolved = p.resolve()
        assert resolved.is_file() and resolved.stat().st_size > 64, f"Empty/broken cursor target: {p} -> {resolved}"
        assert resolved.read_bytes()[:4] == b"Xcur", f"Invalid XCursor header: {resolved}"

    for entry in xcur_dir.iterdir():
        resolved = entry.resolve()
        assert resolved.is_file() and resolved.stat().st_size > 64, f"Broken XCursor entry: {entry}"
        assert resolved.read_bytes()[:4] == b"Xcur", f"Invalid XCursor magic: {entry}"

    for hlc in hcur_dir.glob("*.hlc"):
        assert hlc.stat().st_size > 64, f"Empty .hlc archive: {hlc}"
        with zipfile.ZipFile(hlc, "r") as zf:
            names = zf.namelist()
            assert "meta.hl" in names, f"Missing meta.hl in {hlc}"
            svgs = [n for n in names if n.endswith(".svg")]
            assert len(svgs) >= 1, f"Missing SVG payload in {hlc}"
            for s in svgs:
                assert len(zf.read(s)) > 50, f"Empty SVG {s} in {hlc}"


def main() -> int:
    script_dir = Path(__file__).resolve().parent
    base_dir = script_dir / THEME_NAME
    xcur_dir = base_dir / "cursors"
    hcur_dir = base_dir / "hyprcursors"
    xcur_dir.mkdir(parents=True, exist_ok=True)
    hcur_dir.mkdir(parents=True, exist_ok=True)

    (base_dir / "index.theme").write_text(
        f"[Icon Theme]\nName={THEME_NAME}\nComment={THEME_COMMENT}\nInherits=Adwaita\n",
        encoding="utf-8",
    )
    (base_dir / "manifest.hl").write_text(
        f"name = {THEME_NAME}\n"
        f"description = {THEME_COMMENT}\n"
        "version = 1.0\n"
        "cursors_directory = hyprcursors\n",
        encoding="utf-8",
    )

    svg_map = build_svg_map()
    alias_count = 0

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for name, frames in svg_map.items():
            hx32, hy32 = HOTSPOTS[name]
            hx_norm = hx32 / 32.0
            hy_norm = hy32 / 32.0
            overrides = OVERRIDES.get(name, [])

            xcursor_frames: list[tuple[int, int, int, int, Image.Image]] = []
            for size in SIZES:
                hx = int(round(hx_norm * size))
                hy = int(round(hy_norm * size))
                delay = FRAME_DELAY_MS if len(frames) > 1 else 50
                for frame_svg in frames:
                    img = render_svg_to_rgba(frame_svg, size, tmp_path)
                    xcursor_frames.append((size, hx, hy, delay, img))
            write_xcursor(xcur_dir / name, xcursor_frames)

            for alias in overrides:
                link_path = xcur_dir / alias
                if link_path.exists() or link_path.is_symlink():
                    link_path.unlink()
                os.symlink(name, link_path)
                alias_count += 1

            write_hlc(hcur_dir / f"{name}.hlc", name, frames, hx_norm, hy_norm, overrides)

        preview_out = script_dir.parent / "assets" / "cursor-preview.webp"
        render_cursor_preview_sheet(svg_map, preview_out, tmp_path)
        print(f"Rendered cursor preview sheet -> {preview_out} ({preview_out.stat().st_size // 1024} KiB)")

    enforce_permissions(base_dir)
    verify_cursor_pack(base_dir)
    print(f"Verified {len(svg_map)} XCursor binaries (24/32/48px, {alias_count} symlinks) + {len(svg_map)} SVG Hyprcursors in {base_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
