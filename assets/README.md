# Kipray brand assets

![Kipray](banner.svg)

[Download the complete repository as a ZIP](https://github.com/kipray/.github/archive/refs/heads/main.zip) and open the `assets` folder.

## Name

**Kipray** is pronounced **/ˈkɪpreɪ/** (*KIP-ray*) and written as a single capitalized word.

## Logo and wordmark

A curved beam of light connects the **K** to the dot above the **i**. Use the full wordmark when introducing Kipray and the compact K where space is limited. Both have transparent backgrounds. Use the single-color versions for print and other surfaces that cannot reproduce gradients.

| Background or use | K symbol | Wordmark |
| --- | --- | --- |
| Light | [SVG](logo.svg) · [PNG](logo.png) | [SVG](wordmark.svg) · [PNG](wordmark.png) |
| Dark | [SVG](logo-dark-bg.svg) · [PNG](logo-dark-bg.png) | [SVG](wordmark-dark-bg.svg) · [PNG](wordmark-dark-bg.png) |
| Black ink | [SVG](mono/logo-black.svg) · [PNG](mono/logo-black.png) | [SVG](mono/wordmark-black.svg) · [PNG](mono/wordmark-black.png) |
| White ink | [SVG](mono/logo-white.svg) · [PNG](mono/logo-white.png) | [SVG](mono/wordmark-white.svg) · [PNG](mono/wordmark-white.png) |

## Avatars and app icons

<img src="icon.svg" alt="Kipray on porcelain white" width="104" height="104"> <img src="icon-dark.svg" alt="Kipray on graphite" width="104" height="104">

| Background | Avatar | Small icon | PNG sizes |
| --- | --- | --- | --- |
| Porcelain white | [SVG](icon.svg) · [1024 px PNG](icon.png) | [16 px SVG](icon-16.svg) | [All sizes](icons/) |
| Graphite | [SVG](icon-dark.svg) · [1024 px PNG](icon-dark.png) | [16 px SVG](icon-dark-16.svg) | [All sizes](icons-dark/) |

Use the porcelain white avatar for GitHub and the graphite icon for desktop apps.

Both sets include 16, 24, 32, 48, 64, 96, 128, 180, 192, 256, 512 and 1024 px PNGs. The 16 px drawings simplify the beam for small displays.

- **Web** — [Adaptive SVG favicon](web/favicon.svg) (light/dark via `prefers-color-scheme`), [rounded ICO favicon](web/favicon.ico) and [Apple touch icon](web/apple-touch-icon.png)
- **macOS** — [App icon](desktop/kipray.icns), [squircle SVG source](desktop/kipray.svg) and [1024 px PNG](desktop/kipray.png)
- **Windows** — [Multi-size ICO](desktop/kipray.ico) (full-bleed graphite)

## Banners and sharing

| Placement | Pixels | Artwork |
| --- | --- | --- |
| GitHub profile | 1280 × 352 | [SVG](banner.svg) · [PNG](banner.png) |
| GitHub social preview | 1280 × 640 | [SVG](social/github.svg) · [PNG](social/github.png) |
| Open Graph | 1200 × 630 | [SVG](social/open-graph.svg) · [PNG](social/open-graph.png) |

All three artworks pair the aurora background with the curved-beam wordmark. Every lettering and tagline glyph is outlined to paths so SVG renders identically across platforms.

## Glacier cyan and graphite

| Surface | Beam | Ink | Background |
| --- | --- | --- | --- |
| Light | `#7664D6` → `#376CDF` → `#148AC4` → `#079DB6` | `#202B38` | `#F8F9FA` |
| Dark | `#A296FF` → `#6C96FF` → `#4CC7F0` → `#74E1F3` | `#F5F7FA` | `#171A21` |

[Download the palette as JSON](colors.json). The SVG sources define the gradient positions and opacity.

## Regenerating derived assets

SVG files are the source of truth. After editing any SVG, regenerate and losslessly optimize all PNG, ICO, and ICNS outputs on macOS with:

```bash
python3 scripts/build-assets.py
```
