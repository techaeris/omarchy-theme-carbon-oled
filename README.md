<div align="center">

<img src="assets/hero.webp" alt="CarbonOLED Theme for Omarchy 4.6+ Hero Banner" width="100%" />

# CarbonOLED for Omarchy

**A precision 4K OLED dark desktop theme engineered for low-halation typography, pixel-off efficiency, and restrained warm amber / muted teal accents on Omarchy 4.6+, Arch Linux & Hyprland**

[![Omarchy 4.6+](https://img.shields.io/badge/Omarchy-4.6%2B-d49a4a?style=for-the-badge&labelColor=050507)](https://omarchy.org/)
[![Mode: Dark](https://img.shields.io/badge/Mode-Dark-d8dce4?style=for-the-badge&labelColor=050507)](#color-palette--oled-contrast-matrix)
[![4K OLED](https://img.shields.io/badge/Display-4K%20OLED-6a9978?style=for-the-badge&labelColor=050507)](#oled-design-philosophy)
[![Hyprland](https://img.shields.io/badge/Hyprland-Amber%20%E2%86%92%20Teal%2045%C2%B0-5fa3a8?style=for-the-badge&labelColor=050507)](https://hyprland.org/)
[![Cursors](https://img.shields.io/badge/Cursors-CarbonOLED-e3b26a?style=for-the-badge&labelColor=050507)](#custom-cursor-pack--carbonoled)
[![License: MIT](https://img.shields.io/badge/License-MIT-9e7b9b?style=for-the-badge&labelColor=050507)](LICENSE)
[![More Themes](https://img.shields.io/badge/Techaeris-Omarchy%20Themes-6c7a89?style=for-the-badge&labelColor=050507)](https://techaeris.com/omarchy-themes-github/)

<br />

### Quick One-Line Install (Omarchy 4.6+)

```bash
omarchy-theme-install https://github.com/techaeris/omarchy-theme-carbon-oled
```

</div>

---

## OLED Design Philosophy

**CarbonOLED** (`carbon-oled`) is engineered specifically for **4K OLED displays** and long-duration coding, writing, and desktop sessions:

- **Zero Harsh White-on-Black Halation:** Primary UI surfaces sit at **Obsidian Void** (`#050507`) paired with **Soft Off-White** (`#c8cdd6`, `12.76:1` WCAG AAA) and **Muted Starlight** (`#d8dce4`, `14.81:1` WCAG AAA) typography—crisp and legible without the blooming/halation glare of `#ffffff` on `#000000`.
- **True `#000000` Pixel-Off Efficiency:** Secondary surfaces (bar, popups, sidebars, lockscreen canvas, Discord rails) and **>73%–99% of every 4K wallpaper canvas** remain strictly `#000000` so OLED subpixels turn completely off.
- **Gentler on Blue Subpixels:** Rather than high-luminance electric blues or neon cyans, static UI accents lean on **Warm Amber** (`#d49a4a` / `#e3b26a`), **Muted OLED Teal** (`#5fa3a8` / `#7cbdc2`), **Soft Sage** (`#6a9978`), **Muted Rust** (`#c46d60`), **Anodized Slate** (`#6c7a89`), and **Desaturated Mauve** (`#9e7b9b`).
- **20 Original Procedural 4K Plates:** Every wallpaper in [`backgrounds/`](backgrounds/) is **original procedural artwork created for CarbonOLED by Techaeris** via [`scripts/generate-wallpapers.py`](scripts/generate-wallpapers.py) at native `3840x2160` (16:9) WebP (`-quality 86`, stripped metadata, triangular-dithered gradients with zero dark-area banding) and released under the **MIT License**.

Built natively on Omarchy 4.6's `colors.toml` template engine—shipping **zero `.lua` or terminal config overrides**—so both `omarchy-theme-install` and `./install.sh` apply cleanly without dropped files.

### What Is Themed

- **Omarchy 4.6 Native Palette ([`colors.toml`](colors.toml)):** Drives restrained low-glare Hyprland `45deg` active window borders (`#d49a4a` → `#2a2d34` → `#5fa3a8`), Matte Carbon inactive borders (`#16181d`), **Foot**, **Ghostty**, **Alacritty**, **Kitty**, **Neovim**, **Helix**, **VS Code**, **Qt**, **Obsidian**, **fcitx5**, and RGB keyboard lighting directly via Omarchy's template engine.
- **Omarchy 4.6 Shell & Waybar ([`shell.toml`](shell.toml), [`waybar.css`](waybar.css)):** Skins the bar (`#000000`), launcher, Omarchy menu, notifications, OSD, polkit prompts, background picker, and lockscreen with Obsidian Void, True OLED Black, Graphite Highlight selection (`#232730`), and restrained Amber/Teal accents.
- **System Monitors, Browsers & Icons ([`btop.theme`](btop.theme), [`chromium.theme`](chromium.theme), [`icons.theme`](icons.theme)):** Low-glare Warm Amber / Muted Teal / Soft Sage / Muted Rust telemetry graphs for `btop`, matching Chromium/Helium chrome (`5,5,7`), and `Yaru-yellow` icon tinting.
- **GTK 3 & GTK 4 ([`gtk.css`](gtk.css) + [`hooks/60-gtk-css-sync`](hooks/60-gtk-css-sync)):** Cohesive `#050507` views, `#000000` sidebars & headerbars, `#232730` selection highlights, and Warm Amber accents across GTK 3 & GTK 4 apps.
- **File Managers (Strata & Flea):** Live Omarchy sync plus a standalone [`strata.toml`](strata.toml) custom palette for Strata's theme library.
- **20 Procedural `3840x2160` 4K OLED Wallpapers ([`backgrounds/`](backgrounds/)):** All 20 original minimalist 4K plates by **Techaeris**, reproducibly generated via [`scripts/generate-wallpapers.py`](scripts/generate-wallpapers.py).
- **Custom Cursor Pack ([`cursors/CarbonOLED/`](cursors/CarbonOLED/)):** Dual multi-size XCursor (`24`, `32`, `48` px, 94 entries & symlinks) + native SVG Hyprcursor (`24` `.hlc` archives) featuring a precision-machined obsidian pointer (`#0d0e12` / `#d8dce4` / `#d49a4a`) and an **8-frame rotating segmented aperture ring spinner**, backed by pre-flight visibility verification and safe `Adwaita` fallback in [`install.sh`](install.sh).
- **2 Lockscreen Explorer QML Presets ([`lock-designs/CarbonCenter.qml`](lock-designs/CarbonCenter.qml) & [`lock-designs/CarbonMinimal.qml`](lock-designs/CarbonMinimal.qml)):** Centered soft off-white clock with thin amber/teal aperture rings on `#000000` (`CarbonCenter.qml`) and an asymmetric ultra-low-luminance corner HUD designed to minimize static lit OLED pixels (`CarbonMinimal.qml`).
- **Fastfetch Telemetry Layout ([`fastfetch/`](fastfetch/)):** Minimalist hexagonal aperture ASCII emblem ([`fastfetch/carbon-oled.txt`](fastfetch/carbon-oled.txt)) paired with soft off-white, amber, and teal system telemetry ([`fastfetch/config.jsonc`](fastfetch/config.jsonc)).
- **Custom ASCII Screensaver ([`screensaver/carbon-oled.txt`](screensaver/carbon-oled.txt)):** Zero-wrap `68×20` UTF-8 block-art hexagonal aperture emblem with tracked-out `CARBON • OLED` wordmark for `omarchy-screensaver` / `tte`.
- **Self-Contained Discord / Vencord Theme ([`vencord.theme.css`](vencord.theme.css)):** Full CarbonOLED palette mapped for Vencord, Vesktop, and BetterDiscord with zero external `@import` dependencies.

---

## Desktop Showcase

<div align="center">
  <img src="preview.png" alt="CarbonOLED Desktop Showcase" width="100%" />
  <br />
  <em>Omarchy 4.6 desktop featuring Hero Plate 01 (<code>01-carbon-aperture.webp</code>), restrained 45° Amber → Graphite → Teal active window border, true-black OLED shell bar, CarbonOLED Fastfetch telemetry, and verified ANSI palette swatches</em>
</div>

---

## Color Palette — OLED Contrast Matrix

All foreground and semantic accent colors are validated against **Obsidian Void** (`#050507`) via `omarchy agent look theme` (`problems: none`). Body typography achieves **12.76:1 / 14.81:1 (WCAG AAA)** without harsh white-on-black halation.

| Role | Name | Hex | Contrast on `#050507` |
| :--- | :--- | :---: | :---: |
| Background (`color0`) | Obsidian Void | `#050507` | — |
| Dark / Secondary Surface | True OLED Black | `#000000` | — |
| Raised Surface (`color8`) | Matte Carbon | `#16181d` | — |
| Selection Background | Graphite Highlight | `#232730` | `10.88:1` (`#d8dce4` on sel) |
| Foreground (`color7`) | Soft Off-White | `#c8cdd6` | `12.76:1` (AAA) |
| Bright Foreground (`color15`) | Muted Starlight | `#d8dce4` | `14.81:1` (AAA) |
| Muted / Dark Foreground | Carbon Ash | `#646b78` | `3.80:1` (UI/Large AA) |
| Gold / Accent (`color3` / `color11`) | Warm Amber | `#d49a4a` / `#e3b26a` | `8.26:1` / `10.51:1` (AAA) |
| Teal / Cyan (`color6` / `color14`) | Muted OLED Teal | `#5fa3a8` / `#7cbdc2` | `7.07:1` / `9.61:1` (AAA) |
| Sage / Green (`color2` / `color10`) | Soft Sage | `#6a9978` / `#85b593` | `6.25:1` (AA) / `8.75:1` (AAA) |
| Terracotta / Red (`color1` / `color9`) | Muted Rust | `#c46d60` / `#d9867a` | `5.53:1` (AA) / `7.41:1` (AAA) |
| Slate / Blue (`color4` / `color12`) | Anodized Slate | `#6c7a89` / `#8997a8` | `4.64:1` (AA) / `6.84:1` (AA) |
| Dusk / Magenta (`color5` / `color13`) | Desaturated Mauve | `#9e7b9b` / `#b896b5` | `5.59:1` (AA) / `7.82:1` (AAA) |
| Hyprland Active Border | Low-Glare Gradient (`45deg`) | `#d49a4a` → `#2a2d34` → `#5fa3a8` | — |

---

## 20-Plate 4K OLED Gallery (`3840x2160` WebP • Original Artwork by Techaeris)

All **20 original procedural 4K wallpapers** in [`backgrounds/`](backgrounds/) were created for **CarbonOLED** by **Techaeris** (`scripts/generate-wallpapers.py`). Every plate keeps >73%–99% of the canvas true `#000000`. Click any thumbnail to open the native `3840x2160` WebP master.

<div align="center">

#### Hero Plate `01 / 20` — *Carbon Aperture* (3840×2160 OLED • Built by Techaeris)

[![Plate 01 Carbon Aperture](assets/preview-01-carbon-aperture.webp)](backgrounds/01-carbon-aperture.webp)

</div>

| `PLATE 02 / 20`<br/>*Obsidian Topo* | `PLATE 03 / 20`<br/>*Event Horizon* | `PLATE 04 / 20`<br/>*Forged Hex Matrix* |
| :---: | :---: | :---: |
| [![Plate 02 Obsidian Topo](assets/preview-02-obsidian-topo.webp)](backgrounds/02-obsidian-topo.webp) | [![Plate 03 Event Horizon](assets/preview-03-event-horizon.webp)](backgrounds/03-event-horizon.webp) | [![Plate 04 Forged Hex Matrix](assets/preview-04-forged-hex-matrix.webp)](backgrounds/04-forged-hex-matrix.webp) |

| `PLATE 05 / 20`<br/>*Precision Reticle* | `PLATE 06 / 20`<br/>*Deep Field Monolith* | `PLATE 07 / 20`<br/>*Subpixel Wave* |
| :---: | :---: | :---: |
| [![Plate 05 Precision Reticle](assets/preview-05-precision-reticle.webp)](backgrounds/05-precision-reticle.webp) | [![Plate 06 Deep Field Monolith](assets/preview-06-deep-field-monolith.webp)](backgrounds/06-deep-field-monolith.webp) | [![Plate 07 Subpixel Wave](assets/preview-07-subpixel-wave.webp)](backgrounds/07-subpixel-wave.webp) |

| `PLATE 08 / 20`<br/>*Eclipse Dual Tone* | `PLATE 09 / 20`<br/>*Isometric Carbon* | `PLATE 10 / 20`<br/>*Horizon Line* |
| :---: | :---: | :---: |
| [![Plate 08 Eclipse Dual Tone](assets/preview-08-eclipse-dual-tone.webp)](backgrounds/08-eclipse-dual-tone.webp) | [![Plate 09 Isometric Carbon](assets/preview-09-isometric-carbon.webp)](backgrounds/09-isometric-carbon.webp) | [![Plate 10 Horizon Line](assets/preview-10-horizon-line.webp)](backgrounds/10-horizon-line.webp) |

| `PLATE 11 / 20`<br/>*Concentric Echo* | `PLATE 12 / 20`<br/>*Brushed Obsidian* | `PLATE 13 / 20`<br/>*Minimal Starfield* |
| :---: | :---: | :---: |
| [![Plate 11 Concentric Echo](assets/preview-11-concentric-echo.webp)](backgrounds/11-concentric-echo.webp) | [![Plate 12 Brushed Obsidian](assets/preview-12-brushed-obsidian.webp)](backgrounds/12-brushed-obsidian.webp) | [![Plate 13 Minimal Starfield](assets/preview-13-minimal-starfield.webp)](backgrounds/13-minimal-starfield.webp) |

| `PLATE 14 / 20`<br/>*Void Pyramid* | `PLATE 15 / 20`<br/>*Circuit Traces* | `PLATE 16 / 20`<br/>*Acoustic Bars* |
| :---: | :---: | :---: |
| [![Plate 14 Void Pyramid](assets/preview-14-void-pyramid.webp)](backgrounds/14-void-pyramid.webp) | [![Plate 15 Circuit Traces](assets/preview-15-circuit-traces.webp)](backgrounds/15-circuit-traces.webp) | [![Plate 16 Acoustic Bars](assets/preview-16-acoustic-bars.webp)](backgrounds/16-acoustic-bars.webp) |

| `PLATE 17 / 20`<br/>*Orbital Arcs* | `PLATE 18 / 20`<br/>*Woven Carbon Macro* | `PLATE 19 / 20`<br/>*Aperture Blades* |
| :---: | :---: | :---: |
| [![Plate 17 Orbital Arcs](assets/preview-17-orbital-arcs.webp)](backgrounds/17-orbital-arcs.webp) | [![Plate 18 Woven Carbon Macro](assets/preview-18-woven-carbon-macro.webp)](backgrounds/18-woven-carbon-macro.webp) | [![Plate 19 Aperture Blades](assets/preview-19-aperture-blades.webp)](backgrounds/19-aperture-blades.webp) |

<div align="center">

| `PLATE 20 / 20` — *Monolith Grid* (*Minimalist Bauhaus Dark-Slate & Amber*) |
| :---: |
| [![Plate 20 Monolith Grid](assets/preview-20-monolith-grid.webp)](backgrounds/20-monolith-grid.webp) |

</div>

To regenerate all 20 4K WebP plates from source:

```bash
uv run --with pillow --with numpy --with pycairo python3 scripts/generate-wallpapers.py
```

See [`CREDITS.md`](CREDITS.md) for the complete 20-plate index.

---

## Custom Cursor Pack — `CarbonOLED`

<div align="center">
  <img src="assets/cursor-preview.webp" alt="CarbonOLED Custom Cursor Pack Preview" width="100%" />
</div>

The bundled **`CarbonOLED`** cursor pack ships both **multi-size XCursor** (`24`, `32`, `48` px, 94 entries & symlinks including `default`, `left_ptr`, `pointer`, `text`, `wait`, `progress`, `arrow`, `crosshair`, `help`, `move`, `not-allowed`, `grab`, `grabbing`, `hand1`, `hand2`, `col-resize`, `row-resize`) and **native SVG Hyprcursor** (`24` `.hlc` archives) with validated `index.theme` and `manifest.hl` metadata (`755` directories, `644` files):

- **Pointer (`default` / `left_ptr`):** Minimalist precision-machined pointer with obsidian-carbon fill (`#0d0e12`), sharp soft off-white edge (`#d8dce4`), and subtle warm amber-gold inner chevron (`#d49a4a`).
- **Animated Wait Spinner (`wait` / `progress`):** 8-frame rotating segmented aperture ring cycling through muted Amber-Gold (`#d49a4a`), Muted Teal (`#5fa3a8`), and Graphite (`#4a505c`).
- **Pre-Flight Visibility Safety:** [`install.sh`](install.sh) installs `CarbonOLED` into both `~/.icons/CarbonOLED/` and `~/.local/share/icons/CarbonOLED/`, validates every XCursor binary and `.hlc` archive with `file` and size checks, applies via `hyprctl setcursor CarbonOLED 24` and `gsettings`, and automatically falls back safely to `Adwaita` with a loud warning if any asset ever fails validation.

```bash
mkdir -p ~/.icons ~/.local/share/icons
cp -a cursors/CarbonOLED ~/.icons/CarbonOLED
cp -a cursors/CarbonOLED ~/.local/share/icons/CarbonOLED
hyprctl setcursor CarbonOLED 24
gsettings set org.gnome.desktop.interface cursor-theme "CarbonOLED"
```

---

## Lockscreen Explorer QML Presets

Two custom OLED QML lockscreen presets are included in [`lock-designs/`](lock-designs/) for **Omarchy Lockscreen Explorer**:

| `CarbonCenter.qml` — Minimal Centered Ring | `CarbonMinimal.qml` — Asymmetric Corner HUD |
| :---: | :---: |
| ![CarbonCenter Lockscreen Preview](assets/lockscreen-carbon-center.webp) | ![CarbonMinimal Lockscreen Preview](assets/lockscreen-carbon-minimal.webp) |
| Pure `#000000` pixel-off canvas with a minimal centered soft off-white clock (`#d8dce4` / `#c8cdd6`), whisper-thin Warm Amber (`#d49a4a`) and Muted Teal (`#5fa3a8`) aperture ring arcs, live date/weather, and quiet passcode field. | Asymmetric bottom-left low-luminance corner HUD engineered to minimize static lit OLED pixels, featuring a 2px Amber → Graphite → Teal spine, light soft off-white clock, and subtle passcode input on pure `#000000`. |

```bash
mkdir -p ~/.config/omarchy/lock-designs
cp lock-designs/CarbonCenter.qml lock-designs/CarbonMinimal.qml ~/.config/omarchy/lock-designs/
omarchy-shell lock rescanDesigns
```

---

## Fastfetch Telemetry Layout

<div align="center">
  <img src="assets/fastfetch-preview.webp" alt="CarbonOLED Fastfetch Preview" width="90%" />
</div>

[`fastfetch/carbon-oled.txt`](fastfetch/carbon-oled.txt) and [`fastfetch/config.jsonc`](fastfetch/config.jsonc) pair a minimalist **hexagonal aperture ASCII emblem** with soft off-white, warm amber, and muted teal true-color system telemetry.

```bash
mkdir -p ~/.config/fastfetch
cp fastfetch/config.jsonc fastfetch/carbon-oled.txt ~/.config/fastfetch/
fastfetch
```

---

## Custom ASCII Screensaver

<div align="center">
  <img src="assets/screensaver-preview.webp" alt="CarbonOLED Custom ASCII Screensaver Preview" width="88%" />
</div>

[`screensaver/carbon-oled.txt`](screensaver/carbon-oled.txt) renders a true `#000000` zero-wrap `68×20` UTF-8 block-art **hexagonal aperture emblem** paired with a tracked-out `CARBON • OLED` wordmark engineered for `omarchy-screensaver` / `tte`.

```bash
cp ~/.config/omarchy/branding/screensaver.txt ~/.config/omarchy/branding/screensaver.txt.bak.$(date +%Y%m%d-%H%M%S)
cp screensaver/carbon-oled.txt ~/.config/omarchy/branding/screensaver.txt
```

---

## Discord / Vencord Theme

A self-contained [`vencord.theme.css`](vencord.theme.css) theme file (compatible with **Vencord**, **Vesktop**, and **BetterDiscord**, with zero external `@import` dependencies) maps Discord surfaces, active channel rails, mentions, code blocks, and buttons strictly to the **CarbonOLED** palette.

1. Copy [`vencord.theme.css`](vencord.theme.css) into your Discord client's `themes/` directory:
   ```bash
   # Vesktop
   mkdir -p ~/.config/vesktop/themes
   cp vencord.theme.css ~/.config/vesktop/themes/carbon-oled.theme.css

   # Vencord (standalone)
   mkdir -p ~/.config/Vencord/themes
   cp vencord.theme.css ~/.config/Vencord/themes/carbon-oled.theme.css

   # BetterDiscord
   mkdir -p ~/.config/BetterDiscord/themes
   cp vencord.theme.css ~/.config/BetterDiscord/themes/carbon-oled.theme.css
   ```
2. Open Discord / Vesktop → **Settings → Themes** (or **Vencord → Themes**) and toggle **CarbonOLED** on.

---

## Installation

### Option 1: Omarchy CLI (Recommended)

```bash
omarchy-theme-install https://github.com/techaeris/omarchy-theme-carbon-oled
```

### Option 2: Full Local Install (Includes `CarbonOLED` Cursors + Visibility Verification, GTK Sync Hook, Lockscreen QML Presets & Strata Palette)

```bash
git clone https://github.com/techaeris/omarchy-theme-carbon-oled.git
cd omarchy-theme-carbon-oled
./install.sh
omarchy-theme-set carbon-oled
```

### Using Tern?

This theme works automatically with **[Omarchy for Tern](https://github.com/acrogenesis/tern-omarchy)** by [@acrogenesis](https://github.com/acrogenesis). Install the plugin once inside Tern and it will sync your tabs, sidebar, cursor, selection, and all 16 ANSI colors live whenever you switch Omarchy themes:

```bash
tern plugin install github.com/acrogenesis/tern-omarchy
```

---

## License & Original Artwork Attribution

Released under the **MIT License** (see [`LICENSE`](LICENSE)). Covers the entire **CarbonOLED** theme repository—configs, scripts, CSS, QML lockscreens, the `CarbonOLED` cursor pack, Fastfetch layout, ASCII screensaver, documentation, and **all 20 procedurally generated original 4K OLED wallpapers** created for CarbonOLED by **Techaeris** (see [`CREDITS.md`](CREDITS.md)).

---

<div align="center">

Explore more custom Omarchy themes at **[techaeris.com/omarchy-themes-github](https://techaeris.com/omarchy-themes-github/)**

</div>
