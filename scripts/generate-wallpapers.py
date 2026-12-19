#!/usr/bin/env python3
"""Procedural 4K OLED Wallpaper Generator for CarbonOLED (`carbon-oled`).

Generates 20 distinct, razor-sharp minimalist 4K (3840x2160, 16:9) WebP
wallpapers (-quality 86, stripped metadata, triangular-dithered dark gradients
with pure #000000 outer regions for OLED pixel-off efficiency) into
`backgrounds/` plus 720x405 gallery thumbnails into `assets/`.

All 20 wallpapers are original procedural artwork created for CarbonOLED by
Techaeris and licensed under the MIT License (see LICENSE and CREDITS.md).

Run with:
    uv run --with pillow --with numpy --with pycairo python3 scripts/generate-wallpapers.py
"""

from __future__ import annotations

import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from typing import Callable

import cairo
import numpy as np
from PIL import Image

W, H = 3840, 2160
CX, CY = W / 2.0, H / 2.0

# CarbonOLED restrained low-glare palette (RGB 0..1 tuples)
C_BLACK = (0.0, 0.0, 0.0)
C_VOID = (5 / 255, 5 / 255, 7 / 255)
C_CARBON = (22 / 255, 24 / 255, 29 / 255)         # #16181d
C_GRAPHITE = (42 / 255, 45 / 255, 52 / 255)       # #2a2d34
C_SEL = (35 / 255, 39 / 255, 48 / 255)            # #232730
C_ASH = (100 / 255, 107 / 255, 120 / 255)         # #646b78
C_OFFWHITE = (200 / 255, 205 / 255, 214 / 255)    # #c8cdd6
C_STARLIGHT = (216 / 255, 220 / 255, 228 / 255)   # #d8dce4
C_AMBER = (212 / 255, 154 / 255, 74 / 255)        # #d49a4a
C_AMBER_HI = (227 / 255, 178 / 255, 106 / 255)    # #e3b26a
C_TEAL = (95 / 255, 163 / 255, 168 / 255)         # #5fa3a8
C_TEAL_HI = (124 / 255, 189 / 255, 194 / 255)     # #7cbdc2
C_SAGE = (106 / 255, 153 / 255, 120 / 255)        # #6a9978
C_SLATE = (108 / 255, 122 / 255, 137 / 255)       # #6c7a89
C_RUST = (196 / 255, 109 / 255, 96 / 255)         # #c46d60
C_MAUVE = (158 / 255, 123 / 255, 155 / 255)       # #9e7b9b


def new_cairo_canvas() -> tuple[cairo.ImageSurface, cairo.Context]:
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
    ctx = cairo.Context(surf)
    ctx.set_antialias(cairo.ANTIALIAS_BEST)
    return surf, ctx


def cairo_to_float_rgba(surf: cairo.ImageSurface) -> np.ndarray:
    """Convert premultiplied Cairo BGRA surface to straight float32 RGBA in [0, 1]."""
    buf = np.frombuffer(surf.get_data(), dtype=np.uint8).reshape((H, W, 4))
    bgra = buf.astype(np.float32) * (1.0 / 255.0)
    rgba = np.empty_like(bgra)
    rgba[..., 0] = bgra[..., 2]
    rgba[..., 1] = bgra[..., 1]
    rgba[..., 2] = bgra[..., 0]
    rgba[..., 3] = bgra[..., 3]
    return rgba  # note: RGB channels are premultiplied by alpha


def composite_cairo_over_rgb(base_rgb: np.ndarray, surf: cairo.ImageSurface) -> np.ndarray:
    """Alpha-composite premultiplied Cairo surface over float32 RGB base."""
    ov = cairo_to_float_rgba(surf)
    inv_a = 1.0 - ov[..., 3:4]
    return np.clip(ov[..., :3] + base_rgb * inv_a, 0.0, 1.0)


def dither_to_uint8(rgb: np.ndarray, seed: int) -> np.ndarray:
    """Quantize float32 [0, 1] RGB to uint8 with triangular dithering ONLY where
    signal is non-zero, keeping pure OLED #000000 regions strictly (0, 0, 0)."""
    scaled = rgb * 255.0
    nonzero = np.max(scaled, axis=2, keepdims=True) > 0.35
    rng = np.random.default_rng(seed)
    n1 = rng.random((H, W, 1), dtype=np.float32)
    n2 = rng.random((H, W, 1), dtype=np.float32)
    tpdf = (n1 + n2 - 1.0) * 0.72
    out = np.where(nonzero, scaled + tpdf, 0.0)
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


def draw_frame_and_watermark(ctx: cairo.Context, draw_frame: bool = True) -> None:
    """Draw optional razor-thin outer hairline frame and subtle wide-tracked
    `BUILT BY TECHAERIS` watermark in bottom-right corner (~38% muted stone)."""
    pad = 48.0
    if draw_frame:
        ctx.save()
        ctx.set_source_rgba(*C_GRAPHITE, 0.38)
        ctx.set_line_width(1.2)
        ctx.rectangle(pad + 0.5, pad + 0.5, W - 2 * pad - 1.0, H - 2 * pad - 1.0)
        ctx.stroke()

        # Subtle corner registration ticks
        tick = 14.0
        ctx.set_source_rgba(*C_ASH, 0.34)
        ctx.set_line_width(1.5)
        corners = [
            (pad, pad, 1, 1),
            (W - pad, pad, -1, 1),
            (pad, H - pad, 1, -1),
            (W - pad, H - pad, -1, -1),
        ]
        for x, y, dx, dy in corners:
            ctx.move_to(x, y + dy * tick)
            ctx.line_to(x, y)
            ctx.line_to(x + dx * tick, y)
            ctx.stroke()
        ctx.restore()

    # Crisp, wide-tracked uppercase sans-serif bottom-right OLED watermark
    # Positioned comfortably inside the 48px hairline outer frame (~68-70px from screen edges)
    # Rendered in Starlight (#d8dce4) at 40% opacity for low-glare graphite legibility.
    text = "BUILT BY TECHAERIS"
    tracking = 6.8
    ctx.save()
    ctx.select_font_face("Commissioner", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(18.0)

    # Measure tracked width accurately
    advances = []
    total_w = 0.0
    for ch in text:
        ext = ctx.text_extents(ch)
        adv = ext.x_advance
        advances.append(adv)
        total_w += adv
    total_w += tracking * (len(text) - 1)

    inset_x = 24.0
    inset_y = 22.0
    x_start = W - pad - inset_x - total_w
    y_base = H - pad - inset_y

    # Subtle preceding technical hairline rule in muted warm amber
    ctx.set_source_rgba(*C_AMBER, 0.38)
    ctx.set_line_width(1.4)
    ctx.move_to(x_start - 30.0, y_base - 6.0)
    ctx.line_to(x_start - 12.0, y_base - 6.0)
    ctx.stroke()

    ctx.set_source_rgba(*C_STARLIGHT, 0.40)
    x_cur = x_start
    for ch, adv in zip(text, advances):
        ctx.move_to(x_cur, y_base)
        ctx.show_text(ch)
        x_cur += adv + tracking
    ctx.restore()


def coords_grid() -> tuple[np.ndarray, np.ndarray]:
    """Return normalized coordinates centered at (0, 0) with y in [-1, 1], x in [-16/9, 16/9]."""
    xs = (np.arange(W, dtype=np.float32) - CX) / (H * 0.5)
    ys = (np.arange(H, dtype=np.float32) - CY) / (H * 0.5)
    return xs[None, :], ys[:, None]


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def carbon_twill_field(xg: np.ndarray, yg: np.ndarray, pitch: float = 0.018) -> np.ndarray:
    """Realistic 2x2 diagonal twill carbon-fiber micro-weave reflectance in [0, 1]."""
    u = xg / pitch
    v = yg / pitch
    ui = np.floor(u).astype(np.int32)
    vi = np.floor(v).astype(np.int32)
    uf = u - ui
    vf = v - vi

    # 2x2 twill mask: warp over weft when ((ui + vi) % 4) < 2
    warp = ((ui + vi) & 3) < 2

    # Smooth cylindrical tow profile along cross-axis + subtle specular directional difference
    warp_prof = np.sin(np.pi * uf) ** 0.75 * (0.85 + 0.15 * np.sin(np.pi * vf))
    weft_prof = np.sin(np.pi * vf) ** 0.75 * (0.72 + 0.14 * np.sin(np.pi * uf))
    fiber = np.where(warp, warp_prof * 0.95, weft_prof * 0.62)

    # Fine micro-filament striations inside each tow
    micro = np.where(
        warp,
        0.92 + 0.08 * np.sin(uf * math.pi * 6.0),
        0.92 + 0.08 * np.sin(vf * math.pi * 6.0),
    )
    return (fiber * micro).astype(np.float32)


def draw_regular_polygon(ctx: cairo.Context, cx: float, cy: float, r: float, sides: int, angle_offset: float = 0.0) -> None:
    for i in range(sides):
        a = angle_offset + i * (2.0 * math.pi / sides)
        x = cx + r * math.cos(a)
        y = cy + r * math.sin(a)
        if i == 0:
            ctx.move_to(x, y)
        else:
            ctx.line_to(x, y)
    ctx.close_path()


# =============================================================================
# 20 DISTINCT 4K OLED WALLPAPER GENERATORS
# =============================================================================

def plate_01_carbon_aperture() -> np.ndarray:
    """01: Hexagonal precision aperture over subtle forged carbon weave with amber/teal rim light."""
    xg, yg = coords_grid()
    r = np.hypot(xg, yg)
    rgb = np.zeros((H, W, 3), dtype=np.float32)

    # Subtle forged carbon weave revealed strictly inside central aperture ring
    twill = carbon_twill_field(xg, yg, pitch=0.0155)
    mask = (1.0 - smoothstep(0.36, 0.80, r)) * smoothstep(0.21, 0.25, r)
    # Faint directional amber/teal metallic sheen across carbon weave
    ang = np.arctan2(yg, xg)
    amber_sheen = np.clip(np.cos(ang + 2.35), 0.0, 1.0) ** 2.2
    teal_sheen = np.clip(np.cos(ang - 0.79), 0.0, 1.0) ** 2.2
    base_val = mask * (0.028 + 0.078 * twill)
    rgb[..., 0] = base_val * (0.94 + 0.52 * amber_sheen)
    rgb[..., 1] = base_val * (0.97 + 0.26 * amber_sheen + 0.30 * teal_sheen)
    rgb[..., 2] = base_val * (1.06 + 0.38 * teal_sheen)

    surf, ctx = new_cairo_canvas()

    # Outer concentric precision machined rings
    for rad, lw, alpha in [(720, 1.4, 0.34), (620, 2.0, 0.45), (510, 1.2, 0.30)]:
        ctx.set_source_rgba(*C_GRAPHITE, alpha)
        ctx.set_line_width(lw)
        ctx.arc(CX, CY, rad, 0, 2 * math.pi)
        ctx.stroke()

    # 6 overlapping machined hexagonal aperture blades
    r_outer = 540.0
    r_inner = 235.0
    for i in range(6):
        a0 = math.radians(i * 60 - 30)
        a1 = math.radians((i + 1) * 60 - 30)
        a_next = math.radians((i + 2) * 60 - 30)
        p0 = (CX + r_outer * math.cos(a0), CY + r_outer * math.sin(a0))
        p1 = (CX + r_outer * math.cos(a1), CY + r_outer * math.sin(a1))
        p2 = (CX + r_inner * math.cos(a_next), CY + r_inner * math.sin(a_next))
        p3 = (CX + r_inner * math.cos(a1), CY + r_inner * math.sin(a1))

        pat = cairo.LinearGradient(p0[0], p0[1], p2[0], p2[1])
        shade = 0.055 + 0.018 * (i % 3)
        pat.add_color_stop_rgba(0.0, shade * 1.4, shade * 1.45, shade * 1.65, 0.88)
        pat.add_color_stop_rgba(1.0, 0.02, 0.022, 0.028, 0.94)
        ctx.set_source(pat)
        ctx.move_to(*p0)
        ctx.line_to(*p1)
        ctx.line_to(*p2)
        ctx.line_to(*p3)
        ctx.close_path()
        ctx.fill()

        # Crisp blade seam hairline
        ctx.set_source_rgba(*C_GRAPHITE, 0.72)
        ctx.set_line_width(1.6)
        ctx.move_to(*p1)
        ctx.line_to(*p2)
        ctx.stroke()

    # Pure true-black central hexagonal void
    draw_regular_polygon(ctx, CX, CY, r_inner, 6, math.radians(-30))
    ctx.set_source_rgb(0.0, 0.0, 0.0)
    ctx.fill()

    # Precision hexagonal inner rim with dual amber / teal directional rim light
    pat_rim = cairo.LinearGradient(CX - r_inner, CY - r_inner, CX + r_inner, CY + r_inner)
    pat_rim.add_color_stop_rgba(0.0, *C_AMBER_HI, 0.92)
    pat_rim.add_color_stop_rgba(0.32, *C_AMBER, 0.78)
    pat_rim.add_color_stop_rgba(0.50, *C_GRAPHITE, 0.55)
    pat_rim.add_color_stop_rgba(0.70, *C_TEAL, 0.76)
    pat_rim.add_color_stop_rgba(1.0, *C_TEAL_HI, 0.88)
    draw_regular_polygon(ctx, CX, CY, r_inner, 6, math.radians(-30))
    ctx.set_source(pat_rim)
    ctx.set_line_width(2.8)
    ctx.stroke()

    # Outer hex accent bevel
    pat_out = cairo.LinearGradient(CX - r_outer, CY - r_outer, CX + r_outer, CY + r_outer)
    pat_out.add_color_stop_rgba(0.0, *C_AMBER, 0.52)
    pat_out.add_color_stop_rgba(0.5, *C_GRAPHITE, 0.36)
    pat_out.add_color_stop_rgba(1.0, *C_TEAL, 0.48)
    draw_regular_polygon(ctx, CX, CY, r_outer, 6, math.radians(-30))
    ctx.set_source(pat_out)
    ctx.set_line_width(2.0)
    ctx.stroke()

    # 6 radial index ticks around outer ring
    for i in range(6):
        a = math.radians(i * 60 - 30)
        col = C_AMBER if i in (3, 4, 5) else C_TEAL
        ctx.set_source_rgba(*col, 0.55)
        ctx.set_line_width(2.0)
        ctx.move_to(CX + 595 * math.cos(a), CY + 595 * math.sin(a))
        ctx.line_to(CX + 645 * math.cos(a), CY + 645 * math.sin(a))
        ctx.stroke()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_02_obsidian_topo() -> np.ndarray:
    """02: Fine dark graphite topographic elevation contours with one muted amber ridge line."""
    xg, yg = coords_grid()
    rgb = np.zeros((H, W, 3), dtype=np.float32)

    # Smooth deterministic multi-harmonic elevation surface
    x = xg * 1.65
    y = yg * 1.65
    elev = (
        0.52 * np.sin(x * 1.35 + 0.4) * np.cos(y * 1.55 - 0.3)
        + 0.34 * np.cos(x * 2.1 - y * 1.6 + 0.9)
        + 0.22 * np.sin(x * 3.1 + y * 2.4 - 0.5)
        + 0.14 * np.cos(x * 4.4 - y * 3.5 + 1.2)
        + 0.48 * np.exp(-((xg + 0.28) ** 2 / 0.32 + (yg + 0.08) ** 2 / 0.24))
        + 0.38 * np.exp(-((xg - 0.42) ** 2 / 0.26 + (yg - 0.14) ** 2 / 0.22))
    )

    # Analytical pixel-space gradient magnitude for uniform crisp anti-aliased contour width
    gy, gx = np.gradient(elev)
    grad = np.hypot(gx, gy) + 1e-5

    # Elliptical vignette fading completely to true #000000 at margins (>70% pixel-off)
    r_ell = np.hypot(xg / 1.18, yg / 0.78)
    vig = 1.0 - smoothstep(0.42, 0.96, r_ell)

    # 18 fine topographic contour levels with clean matte elevation bands
    levels = np.linspace(-0.62, 1.08, 19)
    ridge_idx = 13  # Single highlighted muted amber ridge line
    teal_idx = 7    # Subtle low-opacity teal valley contour

    # Subtle matte dark-graphite topographic relief inside the central vignette
    relief = np.clip((elev + 0.45) / 1.55, 0.0, 1.0) * vig * 0.075
    rgb[..., 0] = relief * 0.88
    rgb[..., 1] = relief * 0.94
    rgb[..., 2] = relief * 1.10

    for idx, lv in enumerate(levels):
        dist_px = np.abs(elev - lv) / grad
        if idx == ridge_idx:
            line = np.clip(1.0 - (dist_px - 1.55) / 1.45, 0.0, 1.0) * vig
            for c in range(3):
                rgb[..., c] = np.maximum(rgb[..., c], line * C_AMBER_HI[c] * 0.95)
        elif idx == teal_idx:
            line = np.clip(1.0 - (dist_px - 1.05) / 1.35, 0.0, 1.0) * vig
            for c in range(3):
                rgb[..., c] = np.maximum(rgb[..., c], line * C_TEAL[c] * 0.72)
        else:
            is_major = (idx % 3 == 0)
            w_half = 1.15 if is_major else 0.70
            alpha = 0.88 if is_major else 0.56
            line = np.clip(1.0 - (dist_px - w_half) / 1.25, 0.0, 1.0) * vig
            col = C_SLATE if is_major else C_GRAPHITE
            for c in range(3):
                rgb[..., c] = np.maximum(rgb[..., c], line * col[c] * alpha)

    surf, ctx = new_cairo_canvas()
    # Minimal elevation coordinate callout near the amber peak
    ctx.set_source_rgba(*C_AMBER, 0.52)
    ctx.set_line_width(1.2)
    px, py = CX - 302.0, CY - 86.0
    ctx.arc(px, py, 5.0, 0, 2 * math.pi)
    ctx.stroke()
    ctx.move_to(px + 10, py)
    ctx.line_to(px + 64, py)
    ctx.stroke()
    ctx.select_font_face("JetBrainsMono Nerd Font", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(13.0)
    ctx.set_source_rgba(*C_ASH, 0.52)
    ctx.move_to(px + 72, py + 4.5)
    ctx.show_text("ELV 2160M // RIDGE 02")

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_03_event_horizon() -> np.ndarray:
    """03: True-black sphere eclipsing a soft, low-luminance amber & teal corona ring."""
    xg, yg = coords_grid()
    r = np.hypot(xg, yg)
    ang = np.arctan2(yg, xg)
    rgb = np.zeros((H, W, 3), dtype=np.float32)

    r0 = 0.385
    # Directional dual-tone blend: amber upper-left, teal lower-right
    amber_w = 0.5 + 0.5 * np.cos(ang + 2.35)
    teal_w = 1.0 - amber_w

    # Restrained low-luminance exponential corona strictly outside r0
    dr = np.maximum(r - r0, 0.0)
    corona = np.exp(-dr * 15.5) * 0.22 + np.exp(-dr * 52.0) * 0.42
    # Asymmetric crescent modulation so corona feels atmospheric, not flat
    asym = 0.48 + 0.52 * (np.cos(ang + 2.35) ** 2 + 0.35 * np.sin(ang * 2.0 + 0.4) ** 2)
    corona *= asym * (1.0 - smoothstep(0.62, 0.86, r))
    # Hard pixel-off occultation inside the sphere
    outside = smoothstep(r0 - 0.0025, r0 + 0.0025, r)
    corona *= outside

    # Subtle tilted thin equatorial accretion whisper
    disk_y = (yg * math.cos(0.22) - xg * math.sin(0.22)) / 0.042
    disk_x = (xg * math.cos(0.22) + yg * math.sin(0.22)) / 0.86
    disk = np.exp(-(disk_y ** 2) * 1.8) * (1.0 - smoothstep(0.45, 0.96, np.abs(disk_x))) * outside * 0.095

    for c in range(3):
        col = C_AMBER[c] * amber_w + C_TEAL[c] * teal_w
        rgb[..., c] = np.clip(corona * col + disk * col, 0.0, 1.0)

    surf, ctx = new_cairo_canvas()
    rad_px = r0 * (H * 0.5)

    # True-black central sphere
    ctx.set_source_rgb(0.0, 0.0, 0.0)
    ctx.arc(CX, CY, rad_px, 0, 2 * math.pi)
    ctx.fill()

    # Crisp dual-tone razor photon ring
    pat = cairo.LinearGradient(CX - rad_px, CY - rad_px, CX + rad_px, CY + rad_px)
    pat.add_color_stop_rgba(0.0, *C_AMBER_HI, 0.92)
    pat.add_color_stop_rgba(0.35, *C_AMBER, 0.72)
    pat.add_color_stop_rgba(0.55, *C_GRAPHITE, 0.32)
    pat.add_color_stop_rgba(0.75, *C_TEAL, 0.68)
    pat.add_color_stop_rgba(1.0, *C_TEAL_HI, 0.86)
    ctx.set_source(pat)
    ctx.set_line_width(2.4)
    ctx.arc(CX, CY, rad_px + 1.0, 0, 2 * math.pi)
    ctx.stroke()

    # Subtle outer gravitational calibration ring
    ctx.set_source_rgba(*C_GRAPHITE, 0.34)
    ctx.set_line_width(1.1)
    ctx.arc(CX, CY, rad_px * 1.46, 0, 2 * math.pi)
    ctx.stroke()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_04_forged_hex_matrix() -> np.ndarray:
    """04: Matte hexagonal carbon micro-grid fading smoothly into pure #000000 edges."""
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    surf, ctx = new_cairo_canvas()

    hex_r = 46.0
    dx = hex_r * 1.5
    dy = hex_r * math.sqrt(3.0)
    rng = np.random.default_rng(404)

    cols = int(W / dx) + 3
    rows = int(H / dy) + 3

    for c in range(-1, cols):
        for r_i in range(-1, rows):
            hx = c * dx
            hy = r_i * dy + (dy * 0.5 if c % 2 else 0.0)
            nd = math.hypot((hx - CX) / 1180.0, (hy - CY) / 680.0)
            if nd > 1.02:
                continue
            fade = max(0.0, 1.0 - nd ** 2.1)
            jitter = rng.random()

            # Matte carbon cell fill
            shade = (0.065 + 0.085 * jitter) * fade
            draw_regular_polygon(ctx, hx, hy, hex_r - 2.4, 6, 0.0)
            ctx.set_source_rgba(shade * 0.90, shade * 0.96, shade * 1.12, fade * 0.96)
            ctx.fill()

            # Subtle beveled edge
            draw_regular_polygon(ctx, hx, hy, hex_r - 2.4, 6, 0.0)
            if nd < 0.54 and jitter > 0.92:
                ctx.set_source_rgba(*C_AMBER, 0.90 * fade)
                ctx.set_line_width(2.6)
            elif nd < 0.60 and jitter < 0.07:
                ctx.set_source_rgba(*C_TEAL, 0.84 * fade)
                ctx.set_line_width(2.4)
            else:
                ctx.set_source_rgba(*C_SLATE, 0.56 * fade)
                ctx.set_line_width(1.6)
            ctx.stroke()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_05_precision_reticle() -> np.ndarray:
    """05: Minimalist architectural calibration rings and hairline crosshairs."""
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    surf, ctx = new_cairo_canvas()

    # Subtle dark anodized instrument dial core
    pat_bg = cairo.RadialGradient(CX, CY, 20, CX, CY, 680)
    pat_bg.add_color_stop_rgba(0.0, *C_GRAPHITE, 0.62)
    pat_bg.add_color_stop_rgba(0.55, *C_CARBON, 0.42)
    pat_bg.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    ctx.set_source(pat_bg)
    ctx.arc(CX, CY, 680, 0, 2 * math.pi)
    ctx.fill()

    # Concentric calibrated circles
    rings = [
        (140, 2.6, C_AMBER, 0.90, None),
        (290, 2.2, C_SLATE, 0.80, None),
        (450, 2.4, C_TEAL, 0.76, [20, 10]),
        (610, 2.2, C_SLATE, 0.66, None),
        (760, 1.8, C_GRAPHITE, 0.78, [8, 12]),
    ]
    for rad, lw, col, a, dash in rings:
        ctx.save()
        if dash:
            ctx.set_dash(dash)
        ctx.set_source_rgba(*col, a)
        ctx.set_line_width(lw)
        ctx.arc(CX, CY, rad, 0, 2 * math.pi)
        ctx.stroke()
        ctx.restore()

    # Degree graduation ticks on the 610px vernier ring
    for deg in range(0, 360, 3):
        a = math.radians(deg)
        major = (deg % 30 == 0)
        mid = (deg % 15 == 0)
        r0 = 610.0
        r1 = 610.0 + (28.0 if major else (17.0 if mid else 9.0))
        if major and deg in (0, 90, 180, 270):
            ctx.set_source_rgba(*C_AMBER, 0.90)
            ctx.set_line_width(2.6)
        elif major:
            ctx.set_source_rgba(*C_TEAL, 0.78)
            ctx.set_line_width(2.0)
        else:
            ctx.set_source_rgba(*C_GRAPHITE, 0.72)
            ctx.set_line_width(1.3)
        ctx.move_to(CX + r0 * math.cos(a), CY + r0 * math.sin(a))
        ctx.line_to(CX + r1 * math.cos(a), CY + r1 * math.sin(a))
        ctx.stroke()

    # Interrupted hairline crosshairs extending symmetrically
    ctx.set_source_rgba(*C_SLATE, 0.72)
    ctx.set_line_width(1.6)
    gaps = [(55, 250), (330, 940)]
    for g0, g1 in gaps:
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            ctx.move_to(CX + dx * g0, CY + dy * g0)
            ctx.line_to(CX + dx * g1, CY + dy * g1)
            ctx.stroke()

    # Diagonal 45-degree vernier ticks
    ctx.set_source_rgba(*C_TEAL, 0.45)
    ctx.set_line_width(1.2)
    for deg in (45, 135, 225, 315):
        a = math.radians(deg)
        ctx.move_to(CX + 265 * math.cos(a), CY + 265 * math.sin(a))
        ctx.line_to(CX + 315 * math.cos(a), CY + 315 * math.sin(a))
        ctx.stroke()

    # Center precision crosshair pip
    ctx.set_source_rgba(*C_AMBER_HI, 0.85)
    ctx.arc(CX, CY, 3.5, 0, 2 * math.pi)
    ctx.fill()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_06_deep_field_monolith() -> np.ndarray:
    """06: Vertical obsidian slab catching a razor-edge of warm amber rim light."""
    xg, yg = coords_grid()
    rgb = np.zeros((H, W, 3), dtype=np.float32)

    # Ultra-subtle low-luminance amber ambient graze strictly behind the right monolith edge
    mw = 0.215
    mh = 0.645
    dx_edge = xg - mw
    in_y = np.exp(-np.maximum(np.abs(yg) - mh, 0.0) ** 2 * 45.0)
    graze = np.exp(-np.maximum(dx_edge, 0.0) * 14.0) * (dx_edge >= 0.0) * in_y * 0.14
    graze *= 1.0 - smoothstep(0.24, 0.68, xg)
    for c in range(3):
        rgb[..., c] = graze * C_AMBER[c]

    surf, ctx = new_cairo_canvas()
    slab_w = int(mw * H)
    slab_h = int(mh * H)
    x0 = CX - slab_w * 0.5
    y0 = CY - slab_h * 0.5

    # Matte obsidian monolith face with crisp directional anodized light ramp
    pat = cairo.LinearGradient(x0, y0, x0 + slab_w, y0)
    pat.add_color_stop_rgba(0.0, 0.025, 0.028, 0.036, 1.0)
    pat.add_color_stop_rgba(0.68, 0.072, 0.078, 0.094, 1.0)
    pat.add_color_stop_rgba(0.95, 0.125, 0.132, 0.150, 1.0)
    pat.add_color_stop_rgba(1.0, 0.210, 0.185, 0.145, 1.0)
    ctx.set_source(pat)
    ctx.rectangle(x0, y0, slab_w, slab_h)
    ctx.fill()

    # Subtle matte outline on left & bottom
    ctx.set_source_rgba(*C_SLATE, 0.45)
    ctx.set_line_width(1.5)
    ctx.rectangle(x0 + 0.5, y0 + 0.5, slab_w - 1.0, slab_h - 1.0)
    ctx.stroke()

    # Razor-sharp warm amber vertical rim highlight on the right edge
    pat_rim = cairo.LinearGradient(0, y0, 0, y0 + slab_h)
    pat_rim.add_color_stop_rgba(0.0, *C_AMBER_HI, 0.96)
    pat_rim.add_color_stop_rgba(0.50, *C_AMBER, 0.92)
    pat_rim.add_color_stop_rgba(0.88, *C_AMBER, 0.55)
    pat_rim.add_color_stop_rgba(1.0, *C_GRAPHITE, 0.25)
    ctx.set_source(pat_rim)
    ctx.set_line_width(4.2)
    ctx.move_to(x0 + slab_w, y0)
    ctx.line_to(x0 + slab_w, y0 + slab_h)
    ctx.stroke()

    # Crisp top chamfer highlight fading leftward
    pat_top = cairo.LinearGradient(x0, y0, x0 + slab_w, y0)
    pat_top.add_color_stop_rgba(0.0, *C_GRAPHITE, 0.18)
    pat_top.add_color_stop_rgba(0.75, *C_AMBER, 0.42)
    pat_top.add_color_stop_rgba(1.0, *C_AMBER_HI, 0.92)
    ctx.set_source(pat_top)
    ctx.set_line_width(2.0)
    ctx.move_to(x0, y0)
    ctx.line_to(x0 + slab_w, y0)
    ctx.stroke()

    # Restrained horizontal teal datum plane hairline below the monolith
    hy = y0 + slab_h + 44.0
    pat_floor = cairo.LinearGradient(CX - 540, hy, CX + 540, hy)
    pat_floor.add_color_stop_rgba(0.0, *C_TEAL, 0.0)
    pat_floor.add_color_stop_rgba(0.5, *C_TEAL, 0.36)
    pat_floor.add_color_stop_rgba(1.0, *C_TEAL, 0.0)
    ctx.set_source(pat_floor)
    ctx.set_line_width(1.2)
    ctx.move_to(CX - 540, hy)
    ctx.line_to(CX + 540, hy)
    ctx.stroke()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_07_subpixel_wave() -> np.ndarray:
    """07: Low-amplitude harmonic sine waves in muted teal, sage, and slate."""
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    surf, ctx = new_cairo_canvas()

    n_waves = 28
    xs = np.linspace(260.0, W - 260.0, 720)
    u = (xs - 260.0) / (W - 520.0)
    env = np.sin(np.pi * u) ** 1.75

    for i in range(n_waves):
        t = i / (n_waves - 1)
        phase = t * 2.15
        freq1 = 2.0 * math.pi * (1.85 + 0.15 * math.sin(t * math.pi))
        freq2 = 2.0 * math.pi * 3.45
        amp = (135.0 + 75.0 * math.sin(t * math.pi)) * env
        y_off = (t - 0.5) * 340.0
        ys = CY + y_off + amp * (0.68 * np.sin(freq1 * u + phase) + 0.32 * np.cos(freq2 * u - phase * 1.4))

        # Smooth palette blend across Slate -> Teal -> Sage + single warm Amber crest
        if i == n_waves // 2:
            col = C_AMBER
            alpha = 0.72
            lw = 2.0
        elif t < 0.45:
            f = t / 0.45
            col = tuple(C_SLATE[c] * (1 - f) + C_TEAL[c] * f for c in range(3))
            alpha = 0.22 + 0.30 * math.sin(t * math.pi)
            lw = 1.35
        else:
            f = (t - 0.45) / 0.55
            col = tuple(C_TEAL[c] * (1 - f) + C_SAGE[c] * f for c in range(3))
            alpha = 0.22 + 0.30 * math.sin(t * math.pi)
            lw = 1.35

        ctx.set_source_rgba(*col, alpha)
        ctx.set_line_width(lw)
        ctx.move_to(float(xs[0]), float(ys[0]))
        for x_val, y_val in zip(xs[1:], ys[1:]):
            ctx.line_to(float(x_val), float(y_val))
        ctx.stroke()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_08_eclipse_dual_tone() -> np.ndarray:
    """08: Overlapping matte dark discs creating a restrained gold/slate crescent."""
    xg, yg = coords_grid()
    rgb = np.zeros((H, W, 3), dtype=np.float32)

    # Subtle ambient glow strictly around the two crescents
    r1 = np.hypot(xg - 0.055, yg + 0.035)
    r2 = np.hypot(xg + 0.055, yg - 0.035)
    ring1 = np.exp(-np.abs(r1 - 0.44) * 24.0) * (xg > -0.15) * 0.24
    ring2 = np.exp(-np.abs(r2 - 0.44) * 22.0) * (xg < 0.15) * 0.18
    for c in range(3):
        rgb[..., c] = np.clip(ring1 * C_AMBER[c] + ring2 * C_SLATE[c], 0.0, 1.0)

    surf, ctx = new_cairo_canvas()
    rad = 490.0
    dx, dy = 68.0, 44.0

    # Rear slate-rimmed disc (shifted lower-left)
    c2x, c2y = CX - dx, CY + dy
    pat2 = cairo.RadialGradient(c2x - 160, c2y + 160, 40, c2x, c2y, rad)
    pat2.add_color_stop_rgba(0.0, 0.145, 0.162, 0.190, 1.0)
    pat2.add_color_stop_rgba(1.0, 0.042, 0.048, 0.060, 1.0)
    ctx.set_source(pat2)
    ctx.arc(c2x, c2y, rad, 0, 2 * math.pi)
    ctx.fill()

    ctx.set_source_rgba(*C_SLATE, 0.86)
    ctx.set_line_width(3.0)
    ctx.arc(c2x, c2y, rad, 0, 2 * math.pi)
    ctx.stroke()

    # Gold-rimmed disc (shifted upper-right)
    c1x, c1y = CX + dx, CY - dy
    pat1 = cairo.RadialGradient(c1x + 190, c1y - 190, 30, c1x, c1y, rad)
    pat1.add_color_stop_rgba(0.0, 0.150, 0.132, 0.112, 1.0)
    pat1.add_color_stop_rgba(1.0, 0.030, 0.032, 0.038, 1.0)
    ctx.set_source(pat1)
    ctx.arc(c1x, c1y, rad, 0, 2 * math.pi)
    ctx.fill()

    pat_gold = cairo.LinearGradient(c1x + rad, c1y - rad, c1x - rad, c1y + rad)
    pat_gold.add_color_stop_rgba(0.0, *C_AMBER_HI, 0.96)
    pat_gold.add_color_stop_rgba(0.48, *C_AMBER, 0.78)
    pat_gold.add_color_stop_rgba(1.0, *C_GRAPHITE, 0.32)
    ctx.set_source(pat_gold)
    ctx.set_line_width(3.4)
    ctx.arc(c1x, c1y, rad, 0, 2 * math.pi)
    ctx.stroke()

    # Central occulting obsidian core carving dual crescents
    ctx.set_source_rgb(0.008, 0.008, 0.012)
    ctx.arc(CX, CY, rad * 0.92, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_source_rgba(*C_GRAPHITE, 0.35)
    ctx.set_line_width(1.2)
    ctx.arc(CX, CY, rad * 0.92, 0, 2 * math.pi)
    ctx.stroke()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_09_isometric_carbon() -> np.ndarray:
    """09: Subtle low-contrast isometric diamond/cube lattice fading to black."""
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    surf, ctx = new_cairo_canvas()

    s = 74.0  # cube edge length
    dx = s * math.sqrt(3.0)
    dy = s * 1.5
    rng = np.random.default_rng(909)

    def draw_iso_cube(cx: float, cy: float, fade: float, accent: tuple[float, float, float] | None) -> None:
        # Top diamond
        top = [(cx, cy - s), (cx + dx * 0.5, cy - s * 0.5), (cx, cy), (cx - dx * 0.5, cy - s * 0.5)]
        # Left face
        left = [(cx - dx * 0.5, cy - s * 0.5), (cx, cy), (cx, cy + s), (cx - dx * 0.5, cy + s * 0.5)]
        # Right face
        right = [(cx + dx * 0.5, cy - s * 0.5), (cx + dx * 0.5, cy + s * 0.5), (cx, cy + s), (cx, cy)]

        for pts, shade in [(top, 0.135), (left, 0.082), (right, 0.046)]:
            ctx.set_source_rgba(shade * fade * 0.94, shade * fade * 0.99, shade * fade * 1.14, 0.98)
            ctx.move_to(*pts[0])
            for p in pts[1:]:
                ctx.line_to(*p)
            ctx.close_path()
            ctx.fill()

        # Subtle architectural edges
        ctx.set_line_width(1.4)
        for pts in (top, left, right):
            ctx.set_source_rgba(*C_SLATE, 0.45 * fade)
            ctx.move_to(*pts[0])
            for p in pts[1:]:
                ctx.line_to(*p)
            ctx.close_path()
            ctx.stroke()

        if accent is not None:
            ctx.set_source_rgba(*accent, 0.88 * fade)
            ctx.set_line_width(2.4)
            ctx.move_to(*top[0])
            for p in top[1:]:
                ctx.line_to(*p)
            ctx.close_path()
            ctx.stroke()

    cols = int(W / dx) + 2
    rows = int(H / dy) + 2
    accents = [(0, 0, C_AMBER), (2, -1, C_TEAL), (-2, 1, C_SAGE)]
    for r_i in range(-rows // 2, rows // 2 + 1):
        for c_i in range(-cols // 2, cols // 2 + 1):
            px = CX + c_i * dx + (dx * 0.5 if r_i % 2 else 0.0)
            py = CY + r_i * dy
            nd = math.hypot((px - CX) / 1120.0, (py - CY) / 650.0)
            if nd > 0.98:
                continue
            fade = max(0.0, (1.0 - nd ** 1.9)) * (0.78 + 0.22 * rng.random())
            acc = None
            for ac, ar, acol in accents:
                if c_i == ac and r_i == ar:
                    acc = acol
            draw_iso_cube(px, py, fade, acc)

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_10_horizon_line() -> np.ndarray:
    """10: Ultra-minimal single razor-thin amber-to-teal horizon gradient in pure darkness."""
    xg, yg = coords_grid()
    rgb = np.zeros((H, W, 3), dtype=np.float32)

    hy = 0.08  # slightly below vertical center for calm architectural poise
    dy = np.abs(yg - hy)
    x_fade = 1.0 - smoothstep(0.65, 1.48, np.abs(xg))

    # Tightly-confined low-luminance atmospheric horizon band (keeps >76% pure #000000)
    bloom = (np.exp(-dy * 26.0) * 0.28 + np.exp(-dy * 9.5) * 0.088) * x_fade
    t = np.clip((xg + 1.25) / 2.50, 0.0, 1.0)
    for c in range(3):
        grad_col = (
            C_AMBER[c] * np.clip(1.0 - t * 1.35, 0.0, 1.0)
            + C_SLATE[c] * (1.0 - np.abs(t - 0.5) * 2.0) * 0.45
            + C_TEAL[c] * np.clip((t - 0.30) * 1.40, 0.0, 1.0)
        )
        rgb[..., c] = np.clip(bloom * grad_col, 0.0, 1.0)

    surf, ctx = new_cairo_canvas()
    line_y = CY + hy * (H * 0.5)

    # Razor-thin 3.2px horizon hairline
    pat = cairo.LinearGradient(260.0, line_y, W - 260.0, line_y)
    pat.add_color_stop_rgba(0.0, *C_AMBER, 0.0)
    pat.add_color_stop_rgba(0.22, *C_AMBER_HI, 0.96)
    pat.add_color_stop_rgba(0.50, *C_OFFWHITE, 0.65)
    pat.add_color_stop_rgba(0.78, *C_TEAL_HI, 0.94)
    pat.add_color_stop_rgba(1.0, *C_TEAL, 0.0)
    ctx.set_source(pat)
    ctx.set_line_width(3.2)
    ctx.move_to(260.0, line_y)
    ctx.line_to(W - 260.0, line_y)
    ctx.stroke()

    # Tiny center meridian tick
    ctx.set_source_rgba(*C_ASH, 0.45)
    ctx.set_line_width(1.2)
    ctx.move_to(CX, line_y - 12.0)
    ctx.line_to(CX, line_y + 12.0)
    ctx.stroke()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_11_concentric_echo() -> np.ndarray:
    """11: Off-center concentric acoustic ripple rings in deep graphite and muted teal."""
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    surf, ctx = new_cairo_canvas()

    ox, oy = W * 0.37, H * 0.52
    # Subtle low-luminance acoustic center glow
    pat_g = cairo.RadialGradient(ox, oy, 10, ox, oy, 620)
    pat_g.add_color_stop_rgba(0.0, *C_TEAL, 0.14)
    pat_g.add_color_stop_rgba(0.45, *C_CARBON, 0.32)
    pat_g.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 0.0)
    ctx.set_source(pat_g)
    ctx.arc(ox, oy, 620, 0, 2 * math.pi)
    ctx.fill()

    n_rings = 24
    for i in range(n_rings):
        rad = 42.0 + i * 56.0 + (i ** 1.32) * 4.5
        decay = math.exp(-i * 0.068)
        if i == 0:
            ctx.set_source_rgba(*C_AMBER_HI, 0.96)
            ctx.set_line_width(3.4)
        elif i in (3, 7, 12, 17):
            ctx.set_source_rgba(*C_TEAL_HI, 0.88 * decay)
            ctx.set_line_width(2.8)
        elif i % 3 == 0:
            ctx.set_source_rgba(*C_SLATE, 0.78 * decay)
            ctx.set_line_width(2.2)
        else:
            ctx.set_source_rgba(*C_GRAPHITE, 0.92 * decay)
            ctx.set_line_width(1.9)

        ctx.arc(ox, oy, rad, 0, 2 * math.pi)
        ctx.stroke()

    # Soft radial dark vignette to ensure pure #000000 edges
    pat_v = cairo.RadialGradient(ox, oy, 420, ox, oy, 1720)
    pat_v.add_color_stop_rgba(0.0, 0.0, 0.0, 0.0, 0.0)
    pat_v.add_color_stop_rgba(0.68, 0.0, 0.0, 0.0, 0.42)
    pat_v.add_color_stop_rgba(1.0, 0.0, 0.0, 0.0, 1.0)
    ctx.set_source(pat_v)
    ctx.rectangle(0, 0, W, H)
    ctx.fill()

    # Origin amber acoustic pulse pin
    ctx.set_source_rgba(*C_AMBER_HI, 0.86)
    ctx.arc(ox, oy, 4.5, 0, 2 * math.pi)
    ctx.fill()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_12_brushed_obsidian() -> np.ndarray:
    """12: Subtle dark anodized brushed-metal grain with vertical hairline seam."""
    xg, yg = coords_grid()
    rgb = np.zeros((H, W, 3), dtype=np.float32)

    rng = np.random.default_rng(1212)
    # Horizontal brushed-metal micro-streaks (row-correlated + low-frequency variation)
    row_noise = rng.normal(0.0, 1.0, (H, 1)).astype(np.float32)
    coarse_x = rng.normal(0.0, 1.0, (H, 96)).astype(np.float32)
    # Upsample coarse horizontal variation cleanly by linear interpolation
    xi = np.linspace(0, 95, W, dtype=np.float32)
    x0 = np.floor(xi).astype(np.int32)
    x1 = np.minimum(x0 + 1, 95)
    xf = (xi - x0)[None, :]
    streaks = 0.55 * row_noise + 0.45 * (coarse_x[:, x0] * (1.0 - xf) + coarse_x[:, x1] * xf)
    streaks = np.clip(0.5 + streaks * 0.18, 0.0, 1.0)

    # Focused central anodized sheen fading cleanly to pure #000000 across >70% of canvas
    seam_x = 0.24
    r_win = np.hypot((xg - seam_x * 0.4) / 0.88, yg / 0.68)
    mask = 1.0 - smoothstep(0.28, 0.92, r_win)
    # Slight tonal shift across the vertical machined seam
    panel_tone = np.where(xg < seam_x, 0.062, 0.044)
    val = mask * (panel_tone + 0.032 * streaks)
    rgb[..., 0] = val * 0.92
    rgb[..., 1] = val * 0.97
    rgb[..., 2] = val * 1.12

    surf, ctx = new_cairo_canvas()
    sx = CX + seam_x * (H * 0.5)

    # Precision recessed vertical seam (dark channel + whisper amber bevel + slate counter-edge)
    ctx.set_source_rgb(0.0, 0.0, 0.0)
    ctx.set_line_width(4.0)
    ctx.move_to(sx, 120.0)
    ctx.line_to(sx, H - 120.0)
    ctx.stroke()

    pat_l = cairo.LinearGradient(sx, 120.0, sx, H - 120.0)
    pat_l.add_color_stop_rgba(0.0, *C_AMBER, 0.0)
    pat_l.add_color_stop_rgba(0.28, *C_AMBER, 0.86)
    pat_l.add_color_stop_rgba(0.72, *C_AMBER, 0.72)
    pat_l.add_color_stop_rgba(1.0, *C_AMBER, 0.0)
    ctx.set_source(pat_l)
    ctx.set_line_width(2.2)
    ctx.move_to(sx - 2.4, 120.0)
    ctx.line_to(sx - 2.4, H - 120.0)
    ctx.stroke()

    pat_r = cairo.LinearGradient(sx, 120.0, sx, H - 120.0)
    pat_r.add_color_stop_rgba(0.0, *C_TEAL, 0.0)
    pat_r.add_color_stop_rgba(0.50, *C_TEAL, 0.62)
    pat_r.add_color_stop_rgba(1.0, *C_TEAL, 0.0)
    ctx.set_source(pat_r)
    ctx.set_line_width(1.5)
    ctx.move_to(sx + 2.4, 120.0)
    ctx.line_to(sx + 2.4, H - 120.0)
    ctx.stroke()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_13_minimal_starfield() -> np.ndarray:
    """13: Sparse, dim true-black deep-space starfield with warm amber & cool slate pinpoints."""
    xg, yg = coords_grid()
    rgb = np.zeros((H, W, 3), dtype=np.float32)

    # Whisper-quiet diagonal deep-space slate/teal dust lane strictly along center diagonal (>78% pure #000000)
    diag = (yg + 0.34 * xg) / 0.24
    along = xg / 1.32
    neb = np.exp(-(diag ** 2) * 2.2) * (1.0 - smoothstep(0.35, 1.0, np.abs(along)))
    wave_mod = 0.65 + 0.35 * np.sin(xg * 4.2 - yg * 3.1) * np.cos(xg * 2.3 + yg * 5.0)
    neb_val = neb * wave_mod * 0.068
    for c in range(3):
        rgb[..., c] = neb_val * (C_SLATE[c] * 0.65 + C_TEAL[c] * 0.35)

    surf, ctx = new_cairo_canvas()
    rng = np.random.default_rng(1313)

    # Subtle astronomical celestial arc in lower-left quadrant
    ctx.set_source_rgba(*C_SLATE, 0.36)
    ctx.set_line_width(1.3)
    ctx.arc(W * 0.22, H * 1.18, 1380.0, math.radians(-85), math.radians(-18))
    ctx.stroke()

    # ~680 sparse crisp pinpoint stars across true #000000 void
    for _ in range(680):
        x = float(rng.uniform(86.0, W - 86.0))
        y = float(rng.uniform(86.0, H - 86.0))
        mag = float(rng.random())
        r = 1.0 + (mag ** 2.6) * 2.85
        p = float(rng.random())
        if p < 0.16:
            col = C_AMBER_HI if mag > 0.65 else C_AMBER
            alpha = 0.42 + 0.54 * (mag ** 1.3)
        elif p < 0.30:
            col = C_TEAL_HI if mag > 0.72 else C_TEAL
            alpha = 0.36 + 0.54 * (mag ** 1.3)
        elif p < 0.64:
            col = C_SLATE
            alpha = 0.34 + 0.52 * (mag ** 1.3)
        else:
            col = C_STARLIGHT
            alpha = 0.28 + 0.56 * (mag ** 1.5)

        if mag > 0.84:
            pat = cairo.RadialGradient(x, y, 0.2, x, y, r * 5.2)
            pat.add_color_stop_rgba(0.0, *col, alpha * 0.54)
            pat.add_color_stop_rgba(1.0, *col, 0.0)
            ctx.set_source(pat)
            ctx.arc(x, y, r * 5.2, 0, 2 * math.pi)
            ctx.fill()

        ctx.set_source_rgba(*col, alpha)
        ctx.arc(x, y, r, 0, 2 * math.pi)
        ctx.fill()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_14_void_pyramid() -> np.ndarray:
    """14: Wireframe triangular/hex prism suspended in true #000000 space."""
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    surf, ctx = new_cairo_canvas()

    def project(pt: tuple[float, float, float]) -> tuple[float, float, float]:
        x, y, z = pt
        # Elegant architectural rotation
        ry = math.radians(24.0)
        rx = math.radians(17.0)
        x1 = x * math.cos(ry) + z * math.sin(ry)
        z1 = -x * math.sin(ry) + z * math.cos(ry)
        y2 = y * math.cos(rx) - z1 * math.sin(rx)
        z2 = y * math.sin(rx) + z1 * math.cos(rx)
        fov = 4.6
        scale = 920.0 * fov / (fov + z2)
        return CX + x1 * scale, CY + y2 * scale, z2

    # Outer hexagonal bipyramid + inner inverted triangular wireframe prism
    hex_r = 0.62
    apex_top = (0.0, -0.78, 0.0)
    apex_bot = (0.0, 0.78, 0.0)
    ring = [(hex_r * math.cos(math.radians(i * 60)), 0.0, hex_r * math.sin(math.radians(i * 60))) for i in range(6)]

    # Draw recessed dark facets for subtle depth
    p_top = project(apex_top)
    p_bot = project(apex_bot)
    p_ring = [project(v) for v in ring]

    for i in range(6):
        a = p_ring[i]
        b = p_ring[(i + 1) % 6]
        z_avg = (a[2] + b[2]) * 0.5
        if z_avg < 0.0:
            shade = 0.068 + 0.024 * (i % 3)
            ctx.set_source_rgba(shade * 0.92, shade * 0.98, shade * 1.14, 0.86)
            ctx.move_to(p_top[0], p_top[1])
            ctx.line_to(a[0], a[1])
            ctx.line_to(b[0], b[1])
            ctx.close_path()
            ctx.fill()
            ctx.set_source_rgba(shade * 0.62, shade * 0.66, shade * 0.78, 0.82)
            ctx.move_to(p_bot[0], p_bot[1])
            ctx.line_to(a[0], a[1])
            ctx.line_to(b[0], b[1])
            ctx.close_path()
            ctx.fill()

    # Draw edges depth-sorted
    edges = []
    for i in range(6):
        v1 = p_ring[i]
        v2 = p_ring[(i + 1) % 6]
        edges.append((v1, v2, (v1[2] + v2[2]) * 0.5, "ring"))
        edges.append((p_top, v1, (p_top[2] + v1[2]) * 0.5, "top"))
        edges.append((p_bot, v1, (p_bot[2] + v1[2]) * 0.5, "bot"))

    # Inner nested triangular wireframe
    tri_r = 0.31
    tri_top = [project((tri_r * math.cos(math.radians(i * 120 + 30)), -0.26, tri_r * math.sin(math.radians(i * 120 + 30)))) for i in range(3)]
    tri_bot = [project((tri_r * math.cos(math.radians(i * 120 + 90)), 0.26, tri_r * math.sin(math.radians(i * 120 + 90)))) for i in range(3)]
    for i in range(3):
        edges.append((tri_top[i], tri_top[(i + 1) % 3], 0.0, "inner"))
        edges.append((tri_bot[i], tri_bot[(i + 1) % 3], 0.0, "inner"))
        edges.append((tri_top[i], tri_bot[i], 0.0, "inner"))
        edges.append((tri_top[i], tri_bot[(i + 2) % 3], 0.0, "inner"))

    edges.sort(key=lambda e: e[2], reverse=True)
    for a, b, z_mid, kind in edges:
        front = z_mid < 0.05
        if kind == "inner":
            ctx.set_source_rgba(*C_TEAL, 0.56)
            ctx.set_line_width(1.4)
        elif kind == "top" and front:
            ctx.set_source_rgba(*C_AMBER, 0.78)
            ctx.set_line_width(2.0)
        elif kind == "ring" and front:
            ctx.set_source_rgba(*C_OFFWHITE, 0.62)
            ctx.set_line_width(1.8)
        elif front:
            ctx.set_source_rgba(*C_SLATE, 0.55)
            ctx.set_line_width(1.5)
        else:
            ctx.set_source_rgba(*C_GRAPHITE, 0.38)
            ctx.set_line_width(1.1)
        ctx.move_to(a[0], a[1])
        ctx.line_to(b[0], b[1])
        ctx.stroke()

    # Vertex accent nodes
    for pt, col, rad in [(p_top, C_AMBER_HI, 4.5), (p_bot, C_TEAL_HI, 4.0)]:
        ctx.set_source_rgba(*col, 0.88)
        ctx.arc(pt[0], pt[1], rad, 0, 2 * math.pi)
        ctx.fill()
    for pt in p_ring:
        ctx.set_source_rgba(*C_SLATE, 0.72)
        ctx.arc(pt[0], pt[1], 3.0, 0, 2 * math.pi)
        ctx.fill()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_15_circuit_traces() -> np.ndarray:
    """15: Clean minimalist PCB-style orthogonal hairline traces terminating in dim amber nodes."""
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    surf, ctx = new_cairo_canvas()

    # Central matte silicon die outline (empty true-black interior)
    die = 250.0
    ctx.set_source_rgba(*C_GRAPHITE, 0.55)
    ctx.set_line_width(1.8)
    ctx.rectangle(CX - die, CY - die, die * 2, die * 2)
    ctx.stroke()
    ctx.set_source_rgba(*C_CARBON, 0.72)
    ctx.set_line_width(1.0)
    ctx.rectangle(CX - die + 18, CY - die + 18, (die - 18) * 2, (die - 18) * 2)
    ctx.stroke()

    # Symmetrical architectural 45/90-degree bus traces radiating outward in 4 quadrants
    routes = [
        # (dx_sign, dy_sign, bus_idx, len1, diag, len2, is_amber, is_teal)
        (1, -1, 0, 180, 140, 320, True, False),
        (1, -1, 1, 230, 190, 260, False, True),
        (1, -1, 2, 130, 110, 410, False, False),
        (1, -1, 3, 290, 160, 190, False, False),
        (1, -1, 4, 340, 120, 250, True, False),
        (-1, 1, 0, 180, 140, 320, True, False),
        (-1, 1, 1, 230, 190, 260, False, True),
        (-1, 1, 2, 130, 110, 410, False, False),
        (-1, 1, 3, 290, 160, 190, False, False),
        (-1, 1, 4, 340, 120, 250, True, False),
        (1, 1, 0, 210, 160, 240, False, True),
        (1, 1, 1, 160, 130, 330, False, False),
        (1, 1, 2, 260, 120, 190, True, False),
        (-1, -1, 0, 210, 160, 240, False, True),
        (-1, -1, 1, 160, 130, 330, False, False),
        (-1, -1, 2, 260, 120, 190, True, False),
    ]

    for sx, sy, idx, l1, diag, l2, is_amber, is_teal in routes:
        offset = -110.0 + idx * 54.0
        p0 = (CX + sx * die, CY + sy * (80.0 + idx * 36.0))
        p1 = (p0[0] + sx * l1, p0[1])
        p2 = (p1[0] + sx * diag, p1[1] + sy * diag)
        p3 = (p2[0] + sx * l2, p2[1])

        if is_amber:
            ctx.set_source_rgba(*C_AMBER, 0.84)
            ctx.set_line_width(2.2)
        elif is_teal:
            ctx.set_source_rgba(*C_TEAL, 0.76)
            ctx.set_line_width(2.0)
        else:
            ctx.set_source_rgba(*C_SLATE, 0.62)
            ctx.set_line_width(1.7)

        ctx.move_to(*p0)
        ctx.line_to(*p1)
        ctx.line_to(*p2)
        ctx.line_to(*p3)
        ctx.stroke()

        # Solder via node at termination
        node_col = C_AMBER_HI if is_amber else (C_TEAL if is_teal else C_SLATE)
        node_alpha = 0.92 if is_amber else 0.74
        ctx.set_source_rgb(0.0, 0.0, 0.0)
        ctx.arc(p3[0], p3[1], 8.5, 0, 2 * math.pi)
        ctx.fill()
        ctx.set_source_rgba(*node_col, node_alpha)
        ctx.set_line_width(2.4)
        ctx.arc(p3[0], p3[1], 8.5, 0, 2 * math.pi)
        ctx.stroke()
        if is_amber:
            ctx.arc(p3[0], p3[1], 3.2, 0, 2 * math.pi)
            ctx.fill()

        # Die pin pad
        ctx.set_source_rgba(*C_SLATE, 0.78)
        ctx.rectangle(p0[0] - 4.5, p0[1] - 4.5, 9, 9)
        ctx.fill()

    # Vertical north/south sparse bus traces
    for sy in (-1, 1):
        for k, xoff in enumerate([-96, -32, 32, 96]):
            p0 = (CX + xoff, CY + sy * die)
            p1 = (CX + xoff, p0[1] + sy * (160 + (k % 2) * 90))
            p2 = (p1[0] + (80 if xoff > 0 else -80), p1[1] + sy * 80)
            col = C_AMBER if k == 2 else C_SLATE
            ctx.set_source_rgba(*col, 0.80 if k == 2 else 0.58)
            ctx.set_line_width(2.0)
            ctx.move_to(*p0)
            ctx.line_to(*p1)
            ctx.line_to(*p2)
            ctx.stroke()
            ctx.set_source_rgba(*(C_AMBER_HI if k == 2 else C_TEAL), 0.90 if k == 2 else 0.65)
            ctx.set_line_width(2.2)
            ctx.arc(p2[0], p2[1], 6.5, 0, 2 * math.pi)
            ctx.stroke()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_16_acoustic_bars() -> np.ndarray:
    """16: Restrained horizontal dark-graphite soundwave equalizer silhouette centered in void."""
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    surf, ctx = new_cairo_canvas()

    n_bars = 89
    span = 2280.0
    step = span / (n_bars - 1)
    bar_w = 9.0
    x_start = CX - span * 0.5

    # Calm horizontal zero-axis hairline
    pat_ax = cairo.LinearGradient(x_start - 140, CY, x_start + span + 140, CY)
    pat_ax.add_color_stop_rgba(0.0, *C_GRAPHITE, 0.0)
    pat_ax.add_color_stop_rgba(0.5, *C_GRAPHITE, 0.52)
    pat_ax.add_color_stop_rgba(1.0, *C_GRAPHITE, 0.0)
    ctx.set_source(pat_ax)
    ctx.set_line_width(1.2)
    ctx.move_to(x_start - 140, CY)
    ctx.line_to(x_start + span + 140, CY)
    ctx.stroke()

    for i in range(n_bars):
        u = (i / (n_bars - 1)) * 2.0 - 1.0  # -1..1
        env = math.exp(-(u ** 2) * 3.2)
        wave = (
            0.52 * abs(math.cos(u * 4.2))
            + 0.30 * abs(math.sin(u * 10.5 + 0.5))
            + 0.18 * abs(math.cos(u * 19.0 - 0.3))
        )
        half_h = max(4.0, env * (55.0 + 315.0 * wave))
        x = x_start + i * step - bar_w * 0.5

        pat = cairo.LinearGradient(x, CY - half_h, x, CY + half_h)
        if i == n_bars // 2:
            pat.add_color_stop_rgba(0.0, *C_AMBER, 0.85)
            pat.add_color_stop_rgba(0.5, *C_GRAPHITE, 0.80)
            pat.add_color_stop_rgba(1.0, *C_AMBER, 0.85)
        elif abs(i - n_bars // 2) in (6, 7, 15, 16):
            pat.add_color_stop_rgba(0.0, *C_TEAL, 0.64)
            pat.add_color_stop_rgba(0.5, *C_CARBON, 0.85)
            pat.add_color_stop_rgba(1.0, *C_TEAL, 0.64)
        else:
            pat.add_color_stop_rgba(0.0, *C_GRAPHITE, 0.72 * env + 0.14)
            pat.add_color_stop_rgba(0.5, *C_CARBON, 0.85 * env + 0.12)
            pat.add_color_stop_rgba(1.0, *C_GRAPHITE, 0.72 * env + 0.14)

        ctx.set_source(pat)
        ctx.rectangle(x, CY - half_h, bar_w, half_h * 2.0)
        ctx.fill()

        # Micro peak cap on tall central bars
        if half_h > 205.0 and i != n_bars // 2:
            cap_col = C_SAGE if i % 2 else C_TEAL
            ctx.set_source_rgba(*cap_col, 0.62)
            ctx.rectangle(x, CY - half_h - 8.0, bar_w, 3.0)
            ctx.fill()
            ctx.rectangle(x, CY + half_h + 5.0, bar_w, 3.0)
            ctx.fill()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_17_orbital_arcs() -> np.ndarray:
    """17: Thin planetary orbital arcs with tiny muted teal/amber satellite dots."""
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    surf, ctx = new_cairo_canvas()

    # Subtle matte central planetoid core
    pat_core = cairo.RadialGradient(CX - 28, CY - 28, 6, CX, CY, 88)
    pat_core.add_color_stop_rgba(0.0, 0.12, 0.13, 0.16, 1.0)
    pat_core.add_color_stop_rgba(1.0, 0.025, 0.027, 0.033, 1.0)
    ctx.set_source(pat_core)
    ctx.arc(CX, CY, 88, 0, 2 * math.pi)
    ctx.fill()
    ctx.set_source_rgba(*C_GRAPHITE, 0.65)
    ctx.set_line_width(1.6)
    ctx.arc(CX, CY, 88, 0, 2 * math.pi)
    ctx.stroke()

    orbits = [
        # (rx, ry, rot_deg, sat_deg, sat_col, sat_r, dashed)
        (340, 195, -18, 38, C_AMBER_HI, 6.5, False),
        (540, 295, -18, 212, C_TEAL_HI, 5.5, False),
        (780, 415, -18, 326, C_SAGE, 5.0, True),
        (1040, 540, -18, 152, C_AMBER, 4.8, False),
        (680, 210, 24, 64, C_TEAL, 4.6, True),
        (940, 310, 24, 246, C_SLATE, 4.2, False),
    ]

    for rx, ry, rot_deg, sat_deg, sat_col, sat_r, dashed in orbits:
        ctx.save()
        ctx.translate(CX, CY)
        ctx.rotate(math.radians(rot_deg))

        if dashed:
            ctx.set_dash([10.0, 12.0])
        ctx.set_source_rgba(*C_SLATE, 0.66 if not dashed else 0.48)
        ctx.set_line_width(1.9)
        ctx.save()
        ctx.scale(rx, ry)
        ctx.arc(0, 0, 1.0, 0, 2 * math.pi)
        ctx.restore()
        ctx.stroke()
        ctx.set_dash([])

        # Highlighted trailing orbital arc behind the satellite
        a1 = math.radians(sat_deg)
        a0 = a1 - math.radians(46)
        ctx.set_source_rgba(*sat_col, 0.80)
        ctx.set_line_width(2.6)
        pts = 44
        for k in range(pts + 1):
            a = a0 + (a1 - a0) * (k / pts)
            x, y = rx * math.cos(a), ry * math.sin(a)
            if k == 0:
                ctx.move_to(x, y)
            else:
                ctx.line_to(x, y)
        ctx.stroke()

        # Satellite dot + crisp halo ring
        sx, sy = rx * math.cos(a1), ry * math.sin(a1)
        ctx.set_source_rgba(*sat_col, 0.46)
        ctx.set_line_width(1.6)
        ctx.arc(sx, sy, sat_r + 9.0, 0, 2 * math.pi)
        ctx.stroke()
        ctx.set_source_rgba(*sat_col, 0.96)
        ctx.arc(sx, sy, sat_r + 1.5, 0, 2 * math.pi)
        ctx.fill()
        ctx.restore()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_18_woven_carbon_macro() -> np.ndarray:
    """18: Tight macro diagonal 2x2 twill carbon-fiber weave with soft radial vignette."""
    xg, yg = coords_grid()
    rgb = np.zeros((H, W, 3), dtype=np.float32)

    # Rotate coordinates slightly for architectural diagonal tension
    ca, sa = math.cos(0.34), math.sin(0.34)
    xr = xg * ca - yg * sa
    yr = xg * sa + yg * ca

    twill = carbon_twill_field(xr, yr, pitch=0.022)
    r_ell = np.hypot(xg / 0.96, yg / 0.66)
    vig = (1.0 - smoothstep(0.18, 0.88, r_ell)) ** 1.35

    # Subtle diagonal specular highlight band across the carbon weave
    band = np.exp(-((xr * 0.8 + yr * 1.1) ** 2) * 3.4)
    val = vig * (0.024 + 0.145 * twill * (0.76 + 0.62 * band))

    # Very subtle warm amber / muted teal directional glint on weave peaks
    amber_t = np.clip(0.5 - xr * 0.7, 0.0, 1.0)
    teal_t = np.clip(0.5 + xr * 0.7, 0.0, 1.0)
    rgb[..., 0] = val * (0.92 + 0.24 * band * amber_t)
    rgb[..., 1] = val * (0.96 + 0.14 * band * (amber_t + teal_t) * 0.5)
    rgb[..., 2] = val * (1.08 + 0.22 * band * teal_t)

    surf, ctx = new_cairo_canvas()
    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_19_aperture_blades() -> np.ndarray:
    """19: Overlapping geometric camera-iris blades in matte charcoal with hairline highlights."""
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    surf, ctx = new_cairo_canvas()

    n_blades = 9
    r_outer = 690.0
    r_inner = 230.0

    # Subtle outer lens barrel knurl ring
    ctx.set_source_rgba(*C_GRAPHITE, 0.36)
    ctx.set_line_width(2.0)
    ctx.arc(CX, CY, r_outer + 34, 0, 2 * math.pi)
    ctx.stroke()

    for deg in range(0, 360, 4):
        a = math.radians(deg)
        ctx.set_source_rgba(*C_CARBON, 0.75)
        ctx.set_line_width(2.2)
        ctx.move_to(CX + (r_outer + 18) * math.cos(a), CY + (r_outer + 18) * math.sin(a))
        ctx.line_to(CX + (r_outer + 30) * math.cos(a), CY + (r_outer + 30) * math.sin(a))
        ctx.stroke()

    # Clip blades neatly inside the circular iris housing
    ctx.save()
    ctx.arc(CX, CY, r_outer, 0, 2 * math.pi)
    ctx.clip()

    for i in range(n_blades):
        a0 = i * (2.0 * math.pi / n_blades)
        a1 = (i + 1) * (2.0 * math.pi / n_blades)
        a2 = (i + 2.45) * (2.0 * math.pi / n_blades)

        p0 = (CX + r_inner * math.cos(a0), CY + r_inner * math.sin(a0))
        p1 = (CX + r_inner * math.cos(a1), CY + r_inner * math.sin(a1))
        p2 = (CX + (r_outer + 90) * math.cos(a2), CY + (r_outer + 90) * math.sin(a2))
        p3 = (CX + (r_outer + 90) * math.cos(a1), CY + (r_outer + 90) * math.sin(a1))

        pat = cairo.LinearGradient(p0[0], p0[1], p2[0], p2[1])
        base = 0.048 + 0.014 * (i % 3)
        pat.add_color_stop_rgba(0.0, base * 1.55, base * 1.62, base * 1.82, 0.98)
        pat.add_color_stop_rgba(0.55, base * 0.95, base * 1.00, base * 1.12, 0.98)
        pat.add_color_stop_rgba(1.0, 0.018, 0.020, 0.026, 0.98)

        ctx.set_source(pat)
        ctx.move_to(*p0)
        ctx.line_to(*p1)
        ctx.line_to(*p2)
        ctx.line_to(*p3)
        ctx.close_path()
        ctx.fill()

        # Crisp overlapping blade bevel highlight
        ctx.set_source_rgba(*C_GRAPHITE, 0.78)
        ctx.set_line_width(1.8)
        ctx.move_to(*p1)
        ctx.line_to(*p2)
        ctx.stroke()

        # Subtle inner iris lip highlight alternating amber/teal/slate
        lip_col = C_AMBER if i % 3 == 0 else (C_TEAL if i % 3 == 1 else C_SLATE)
        ctx.set_source_rgba(*lip_col, 0.72 if i % 3 != 2 else 0.45)
        ctx.set_line_width(2.4)
        ctx.move_to(*p0)
        ctx.line_to(*p1)
        ctx.stroke()

    ctx.restore()

    # Pure true-black central nonagonal aperture void
    draw_regular_polygon(ctx, CX, CY, r_inner - 1.0, n_blades, 0.0)
    ctx.set_source_rgb(0.0, 0.0, 0.0)
    ctx.fill()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


def plate_20_monolith_grid() -> np.ndarray:
    """20: Minimalist Bauhaus-inspired dark-slate rectangles with a single subtle amber accent bar."""
    rgb = np.zeros((H, W, 3), dtype=np.float32)
    surf, ctx = new_cairo_canvas()

    # Centered Bauhaus asymmetric composition keeping >74% of canvas true #000000
    gx, gy = 1040.0, 440.0
    gw, gh = 1760.0, 1280.0
    gap = 18.0

    # (x, y, w, h, fill_rgb, fill_alpha, border_rgb, border_alpha)
    blocks = [
        (gx, gy, 540, 740, C_CARBON, 0.92, C_GRAPHITE, 0.55),
        (gx + 540 + gap, gy, 740, 420, (14 / 255, 16 / 255, 21 / 255), 0.94, C_GRAPHITE, 0.48),
        (gx + 1280 + gap * 2, gy, 444, 860, (19 / 255, 22 / 255, 28 / 255), 0.92, C_GRAPHITE, 0.52),
        (gx + 540 + gap, gy + 420 + gap, 410, 422, (28 / 255, 32 / 255, 40 / 255), 0.88, C_SLATE, 0.40),
        (gx + 950 + gap * 2, gy + 420 + gap, 312, 422, (10 / 255, 11 / 255, 15 / 255), 0.96, C_GRAPHITE, 0.50),
        (gx, gy + 740 + gap, 968, 522, (12 / 255, 14 / 255, 18 / 255), 0.94, C_GRAPHITE, 0.48),
        (gx + 968 + gap, gy + 860 + gap, 774, 402, C_CARBON, 0.92, C_GRAPHITE, 0.55),
    ]

    for x, y, w, h, fcol, fa, bcol, ba in blocks:
        ctx.set_source_rgba(*fcol, fa)
        ctx.rectangle(x, y, w, h)
        ctx.fill()
        ctx.set_source_rgba(*bcol, ba)
        ctx.set_line_width(1.3)
        ctx.rectangle(x + 0.5, y + 0.5, w - 1.0, h - 1.0)
        ctx.stroke()

    # Single refined vertical Warm Amber accent bar
    ax = gx + 540 + gap + 410 + gap * 0.5 - 5.0
    ctx.set_source_rgba(*C_AMBER, 0.86)
    ctx.rectangle(ax, gy + 420 + gap, 10.0, 422.0)
    ctx.fill()

    # Subtle Muted Teal geometric pin in upper-right Bauhaus quadrant
    ctx.set_source_rgba(*C_TEAL, 0.68)
    ctx.rectangle(gx + 1280 + gap * 2 + 28, gy + 28, 16.0, 16.0)
    ctx.fill()

    # Subtle extended architectural grid hairlines fading into #000000
    for y_line in (gy, gy + 420 + gap * 0.5, gy + 860 + gap * 0.5, gy + gh):
        pat = cairo.LinearGradient(gx - 380, y_line, gx + gw + 380, y_line)
        pat.add_color_stop_rgba(0.0, *C_GRAPHITE, 0.0)
        pat.add_color_stop_rgba(0.18, *C_GRAPHITE, 0.28)
        pat.add_color_stop_rgba(0.82, *C_GRAPHITE, 0.28)
        pat.add_color_stop_rgba(1.0, *C_GRAPHITE, 0.0)
        ctx.set_source(pat)
        ctx.set_line_width(1.0)
        ctx.move_to(gx - 380, y_line)
        ctx.line_to(gx + gw + 380, y_line)
        ctx.stroke()

    draw_frame_and_watermark(ctx)
    return composite_cairo_over_rgb(rgb, surf)


PLATES: list[tuple[str, Callable[[], np.ndarray]]] = [
    ("01-carbon-aperture", plate_01_carbon_aperture),
    ("02-obsidian-topo", plate_02_obsidian_topo),
    ("03-event-horizon", plate_03_event_horizon),
    ("04-forged-hex-matrix", plate_04_forged_hex_matrix),
    ("05-precision-reticle", plate_05_precision_reticle),
    ("06-deep-field-monolith", plate_06_deep_field_monolith),
    ("07-subpixel-wave", plate_07_subpixel_wave),
    ("08-eclipse-dual-tone", plate_08_eclipse_dual_tone),
    ("09-isometric-carbon", plate_09_isometric_carbon),
    ("10-horizon-line", plate_10_horizon_line),
    ("11-concentric-echo", plate_11_concentric_echo),
    ("12-brushed-obsidian", plate_12_brushed_obsidian),
    ("13-minimal-starfield", plate_13_minimal_starfield),
    ("14-void-pyramid", plate_14_void_pyramid),
    ("15-circuit-traces", plate_15_circuit_traces),
    ("16-acoustic-bars", plate_16_acoustic_bars),
    ("17-orbital-arcs", plate_17_orbital_arcs),
    ("18-woven-carbon-macro", plate_18_woven_carbon_macro),
    ("19-aperture-blades", plate_19_aperture_blades),
    ("20-monolith-grid", plate_20_monolith_grid),
]


def render_one(idx: int, slug: str, out_dir: Path, thumb_dir: Path) -> tuple[str, int, float, float]:
    fn = PLATES[idx][1]
    rgb_f = fn()
    rgb_u8 = dither_to_uint8(rgb_f, seed=202600 + idx)

    # Measure OLED compliance (% true #000000, % dark <= #08080c, and luma std dev)
    mx = np.max(rgb_u8, axis=2)
    pct_true_black = float(np.mean(mx == 0) * 100.0)
    pct_dark = float(np.mean(mx <= 12) * 100.0)
    luma_std = float(np.std(rgb_u8.astype(np.float32) / 255.0))

    img = Image.fromarray(rgb_u8, mode="RGB")
    out_path = out_dir / f"{slug}.webp"
    # Strip all metadata (no exif/icc_profile/xmp) and encode at quality 86
    img.save(out_path, format="WEBP", quality=86, method=6)

    # Save crisp 720x405 gallery thumbnail for README
    thumb_path = thumb_dir / f"preview-{slug}.webp"
    thumb = img.resize((720, 405), Image.Resampling.LANCZOS)
    thumb.save(thumb_path, format="WEBP", quality=84, method=6)

    return slug, out_path.stat().st_size, pct_true_black, pct_dark, luma_std


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    out_dir = repo_root / "backgrounds"
    thumb_dir = repo_root / "assets"
    out_dir.mkdir(parents=True, exist_ok=True)
    thumb_dir.mkdir(parents=True, exist_ok=True)

    workers = min(os.cpu_count() or 4, 6)
    print(f"Generating 20 procedural 4K (3840x2160) OLED WebP wallpapers using {workers} workers...")

    results = []
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futs = {
            pool.submit(render_one, idx, slug, out_dir, thumb_dir): slug
            for idx, (slug, _) in enumerate(PLATES)
        }
        for fut in as_completed(futs):
            results.append(fut.result())

    results.sort(key=lambda r: r[0])
    total_bytes = 0
    for slug, size_b, pct_blk, pct_drk, l_std in results:
        total_bytes += size_b
        print(
            f"  [OK] {slug}.webp  |  3840x2160  |  {size_b / 1024:6.1f} KiB  |  "
            f"true #000000: {pct_blk:5.1f}%  |  OLED dark: {pct_drk:5.1f}%  |  std: {l_std:.3f}"
        )

    print(f"Total 20-plate 4K pack size: {total_bytes / (1024 * 1024):.2f} MiB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
