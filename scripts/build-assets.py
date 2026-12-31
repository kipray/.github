#!/usr/bin/env python3
"""Build all derived Kipray brand assets (PNG, ICO, ICNS) from SVG sources.

Zero third-party dependencies on macOS (uses Python 3 stdlib, Swift/WKWebView,
and Apple iconutil). Run from the repository root:

    python3 scripts/build-assets.py
"""

from __future__ import annotations

import json
import os
import shutil
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

ICON_SIZES = [16, 24, 32, 48, 64, 96, 128, 180, 192, 256, 512, 1024]
DESKTOP_ICO_SIZES = [16, 24, 32, 48, 64, 128, 256]
FAVICON_ICO_SIZES = [16, 32, 48]
ICNS_ENTRIES = [
    ("icon_16x16.png", 16),
    ("icon_16x16@2x.png", 32),
    ("icon_32x32.png", 32),
    ("icon_32x32@2x.png", 64),
    ("icon_128x128.png", 128),
    ("icon_128x128@2x.png", 256),
    ("icon_256x256.png", 256),
    ("icon_256x256@2x.png", 512),
    ("icon_512x512.png", 512),
    ("icon_512x512@2x.png", 1024),
]

SWIFT_RENDERER = r'''
import AppKit
import Foundation
import WebKit

struct Job: Decodable {
    let svg: String
    let width: Int
    let height: Int
    let out: String
}

guard CommandLine.arguments.count == 2 else {
    fputs("Usage: renderer <jobs.json>\n", stderr)
    exit(1)
}

let jobsData = try Data(contentsOf: URL(fileURLWithPath: CommandLine.arguments[1]))
let jobs = try JSONDecoder().decode([Job].self, from: jobsData)

let app = NSApplication.shared
app.setActivationPolicy(.prohibited)

final class BatchRenderer: NSObject, WKNavigationDelegate {
    private let jobs: [Job]
    private var index = 0
    private let webView: WKWebView

    init(jobs: [Job]) {
        self.jobs = jobs
        let cfg = WKWebViewConfiguration()
        self.webView = WKWebView(frame: NSRect(x: 0, y: 0, width: 1024, height: 1024), configuration: cfg)
        super.init()
        webView.setValue(false, forKey: "drawsBackground")
        webView.appearance = NSAppearance(named: .aqua)
        webView.navigationDelegate = self
    }

    func start() {
        runNext()
    }

    private func runNext() {
        guard index < jobs.count else {
            exit(0)
        }
        let job = jobs[index]
        webView.frame = NSRect(x: 0, y: 0, width: job.width, height: job.height)
        guard let svg = try? String(contentsOfFile: job.svg, encoding: .utf8) else {
            fputs("Failed to read \(job.svg)\n", stderr)
            exit(1)
        }
        let html = """
        <!doctype html>
        <html>
        <head>
        <meta charset="utf-8">
        <style>
          * { margin: 0; padding: 0; background: transparent; }
          html, body { width: \(job.width)px; height: \(job.height)px; overflow: hidden; }
          svg { display: block; width: \(job.width)px; height: \(job.height)px; }
        </style>
        </head>
        <body>\(svg)</body>
        </html>
        """
        webView.loadHTMLString(html, baseURL: nil)
    }

    func webView(_ webView: WKWebView, didFinish navigation: WKNavigation!) {
        let job = jobs[index]
        let cfg = WKSnapshotConfiguration()
        cfg.rect = NSRect(x: 0, y: 0, width: job.width, height: job.height)
        cfg.snapshotWidth = NSNumber(value: job.width)
        webView.takeSnapshot(with: cfg) { image, err in
            guard let image = image else {
                fputs("Snapshot failed for \(job.out): \(String(describing: err))\n", stderr)
                exit(1)
            }
            guard let rep = NSBitmapImageRep(
                bitmapDataPlanes: nil,
                pixelsWide: job.width,
                pixelsHigh: job.height,
                bitsPerSample: 8,
                samplesPerPixel: 4,
                hasAlpha: true,
                isPlanar: false,
                colorSpaceName: .deviceRGB,
                bytesPerRow: 0,
                bitsPerPixel: 0
            ) else {
                fputs("Bitmap allocation failed for \(job.out)\n", stderr)
                exit(1)
            }
            rep.size = NSSize(width: job.width, height: job.height)
            NSGraphicsContext.saveGraphicsState()
            let ctx = NSGraphicsContext(bitmapImageRep: rep)
            ctx?.imageInterpolation = .high
            NSGraphicsContext.current = ctx
            image.draw(
                in: NSRect(x: 0, y: 0, width: job.width, height: job.height),
                from: .zero,
                operation: .copy,
                fraction: 1.0
            )
            NSGraphicsContext.restoreGraphicsState()
            guard let png = rep.representation(using: .png, properties: [:]) else {
                fputs("PNG encoding failed for \(job.out)\n", stderr)
                exit(1)
            }
            let outURL = URL(fileURLWithPath: job.out)
            try? FileManager.default.createDirectory(at: outURL.deletingLastPathComponent(), withIntermediateDirectories: true)
            do {
                try png.write(to: outURL)
            } catch {
                fputs("Write failed for \(job.out): \(error)\n", stderr)
                exit(1)
            }
            self.index += 1
            self.runNext()
        }
    }
}

let renderer = BatchRenderer(jobs: jobs)
renderer.start()
app.run()
'''


def _png_chunk(ctype: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(ctype + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + ctype + data + struct.pack(">I", crc)


def _decode_rgba_png(path: Path) -> tuple[int, int, list[bytearray]]:
    raw = path.read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n", f"Not a PNG: {path}"
    pos = 8
    idat = bytearray()
    w = h = bd = ct = 0
    while pos < len(raw):
        clen, ctype = struct.unpack(">I4s", raw[pos : pos + 8])
        chunk = raw[pos + 8 : pos + 8 + clen]
        if ctype == b"IHDR":
            w, h, bd, ct = struct.unpack(">IIBB", chunk[:10])
        elif ctype == b"IDAT":
            idat.extend(chunk)
        pos += 12 + clen
    assert bd == 8 and ct == 6, f"Expected 8-bit RGBA PNG from WKWebView, got bd={bd} ct={ct}"
    data = zlib.decompress(bytes(idat))
    bpp = 4
    stride = w * bpp
    prev = bytes(stride)
    rows: list[bytearray] = []
    idx = 0
    for _ in range(h):
        ftype = data[idx]
        idx += 1
        row = bytearray(data[idx : idx + stride])
        idx += stride
        if ftype == 1:
            for i in range(bpp, stride):
                row[i] = (row[i] + row[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                row[i] = (row[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                row[i] = (row[i] + ((a + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = row[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                row[i] = (row[i] + pr) & 0xFF
        rows.append(row)
        prev = row
    return w, h, rows


def _filter_rows(rows: list[bytes], bpp: int) -> bytes:
    """Apply per-scanline adaptive PNG filtering (min-sum heuristic)."""
    out = bytearray()
    stride = len(rows[0])
    prev = bytes(stride)
    # Lookup table mapping byte 0..255 to abs(signed_byte)
    abs_lut = [x if x < 128 else 256 - x for x in range(256)]
    for row in rows:
        # Filter 0: None
        best_type = 0
        best_data: bytes | bytearray = row
        best_score = sum(abs_lut[x] for x in row)

        # Filter 1: Sub
        f1 = bytes(row[:bpp]) + bytes((a - b) & 0xFF for a, b in zip(row[bpp:], row))
        s1 = sum(abs_lut[x] for x in f1)
        if s1 < best_score:
            best_score, best_type, best_data = s1, 1, f1

        # Filter 2: Up
        f2 = bytes((a - b) & 0xFF for a, b in zip(row, prev))
        s2 = sum(abs_lut[x] for x in f2)
        if s2 < best_score:
            best_score, best_type, best_data = s2, 2, f2

        # Filter 3: Average
        left = b"\x00" * bpp + row[:-bpp]
        f3 = bytes((x - ((a + b) >> 1)) & 0xFF for x, a, b in zip(row, left, prev))
        s3 = sum(abs_lut[x] for x in f3)
        if s3 < best_score:
            best_score, best_type, best_data = s3, 3, f3

        # Filter 4: Paeth
        up_left = b"\x00" * bpp + prev[:-bpp]
        f4 = bytearray(stride)
        s4 = 0
        for i, (x, a, b, c) in enumerate(zip(row, left, prev, up_left)):
            p = a + b - c
            pa = p - a if p >= a else a - p
            pb = p - b if p >= b else b - p
            pc = p - c if p >= c else c - p
            pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
            v = (x - pr) & 0xFF
            f4[i] = v
            s4 += abs_lut[v]
        if s4 < best_score:
            best_type, best_data = 4, f4

        out.append(best_type)
        out.extend(best_data)
        prev = row
    return bytes(out)


def optimize_png(path: Path) -> tuple[int, int]:
    """Losslessly optimize a PNG (color-type reduction, adaptive filtering, strip metadata)."""
    before = path.stat().st_size
    w, h, rgba_rows = _decode_rgba_png(path)

    # Normalize fully transparent pixels to (0,0,0,0) for better compressibility
    has_alpha = False
    is_gray = True
    unique_colors: set[tuple[int, int, int, int]] = set()
    too_many_colors = False

    for row in rgba_rows:
        for i in range(0, len(row), 4):
            a = row[i + 3]
            if a == 0:
                row[i] = row[i + 1] = row[i + 2] = 0
                has_alpha = True
                if not too_many_colors:
                    unique_colors.add((0, 0, 0, 0))
            else:
                r, g, b = row[i], row[i + 1], row[i + 2]
                if a < 255:
                    has_alpha = True
                if r != g or g != b:
                    is_gray = False
                if not too_many_colors:
                    unique_colors.add((r, g, b, a))
                    if len(unique_colors) > 256:
                        too_many_colors = True

    candidates: list[bytes] = []

    def build_png(ct: int, packed_rows: list[bytes], bpp: int, extra: list[bytes] = []) -> bytes:
        filtered = _filter_rows(packed_rows, bpp)
        comp = zlib.compress(filtered, level=9)
        ihdr = struct.pack(">IIBBBBB", w, h, 8, ct, 0, 0, 0)
        parts = [b"\x89PNG\r\n\x1a\n", _png_chunk(b"IHDR", ihdr), _png_chunk(b"sRGB", b"\x00")]
        parts.extend(extra)
        parts.append(_png_chunk(b"IDAT", comp))
        parts.append(_png_chunk(b"IEND", b""))
        return b"".join(parts)

    if not too_many_colors:
        # Indexed palette (ColorType 3)
        palette = sorted(unique_colors, key=lambda c: (c[3], c[0], c[1], c[2]))
        lut = {c: idx for idx, c in enumerate(palette)}
        plte = bytearray()
        trns = bytearray()
        for r, g, b, a in palette:
            plte.extend((r, g, b))
            trns.append(a)
        while trns and trns[-1] == 255:
            trns.pop()
        idx_rows = [
            bytes(lut[(row[i], row[i + 1], row[i + 2], row[i + 3])] for i in range(0, len(row), 4))
            for row in rgba_rows
        ]
        extra = [_png_chunk(b"PLTE", bytes(plte))]
        if trns:
            extra.append(_png_chunk(b"tRNS", bytes(trns)))
        # For palette images, filter None often beats adaptive filters
        none_stream = b"".join(b"\x00" + r for r in idx_rows)
        ihdr = struct.pack(">IIBBBBB", w, h, 8, 3, 0, 0, 0)
        p_none = b"".join(
            [b"\x89PNG\r\n\x1a\n", _png_chunk(b"IHDR", ihdr), _png_chunk(b"sRGB", b"\x00")]
            + extra
            + [_png_chunk(b"IDAT", zlib.compress(none_stream, level=9)), _png_chunk(b"IEND", b"")]
        )
        candidates.append(p_none)
        candidates.append(build_png(3, idx_rows, 1, extra))

    if is_gray and not has_alpha:
        g_rows = [bytes(row[i] for i in range(0, len(row), 4)) for row in rgba_rows]
        candidates.append(build_png(0, g_rows, 1))
    elif is_gray and has_alpha:
        ga_rows = [
            bytes(v for i in range(0, len(row), 4) for v in (row[i], row[i + 3]))
            for row in rgba_rows
        ]
        candidates.append(build_png(4, ga_rows, 2))
    elif not has_alpha:
        rgb_rows = [
            bytes(v for i in range(0, len(row), 4) for v in (row[i], row[i + 1], row[i + 2]))
            for row in rgba_rows
        ]
        candidates.append(build_png(2, rgb_rows, 3))
    else:
        candidates.append(build_png(6, [bytes(r) for r in rgba_rows], 4))

    best = min(candidates, key=len)
    if len(best) < before:
        path.write_bytes(best)
        return before, len(best)
    return before, before


def write_ico(png_paths: list[tuple[int, Path]], out_path: Path) -> None:
    blobs = [(size, p.read_bytes()) for size, p in png_paths]
    count = len(blobs)
    header = struct.pack("<HHH", 0, 1, count)
    offset = 6 + count * 16
    entries = bytearray()
    payload = bytearray()
    for size, data in blobs:
        dim = 0 if size >= 256 else size
        entries.extend(struct.pack("<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset))
        payload.extend(data)
        offset += len(data)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(header + bytes(entries) + bytes(payload))


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="kipray-assets-") as tmpdir:
        tmp = Path(tmpdir)
        jobs: list[dict[str, object]] = []

        def add(svg: Path, w: int, h: int, out: Path) -> None:
            jobs.append({"svg": str(svg), "width": w, "height": h, "out": str(out)})

        # Core logos & wordmarks
        add(ASSETS / "logo.svg", 1024, 1024, ASSETS / "logo.png")
        add(ASSETS / "logo-dark-bg.svg", 1024, 1024, ASSETS / "logo-dark-bg.png")
        add(ASSETS / "wordmark.svg", 1275, 450, ASSETS / "wordmark.png")
        add(ASSETS / "wordmark-dark-bg.svg", 1275, 450, ASSETS / "wordmark-dark-bg.png")

        # Monochrome variants
        add(ASSETS / "mono/logo-black.svg", 1024, 1024, ASSETS / "mono/logo-black.png")
        add(ASSETS / "mono/logo-white.svg", 1024, 1024, ASSETS / "mono/logo-white.png")
        add(ASSETS / "mono/wordmark-black.svg", 1275, 450, ASSETS / "mono/wordmark-black.png")
        add(ASSETS / "mono/wordmark-white.svg", 1275, 450, ASSETS / "mono/wordmark-white.png")

        # Multi-size icons (light & dark)
        for s in ICON_SIZES:
            src_light = ASSETS / ("icon-16.svg" if s == 16 else "icon.svg")
            src_dark = ASSETS / ("icon-dark-16.svg" if s == 16 else "icon-dark.svg")
            add(src_light, s, s, ASSETS / f"icons/icon-{s}.png")
            add(src_dark, s, s, ASSETS / f"icons-dark/icon-{s}.png")

        # Rounded favicon frames for web/favicon.ico
        favicon_frames: list[tuple[int, Path]] = []
        for s in FAVICON_ICO_SIZES:
            frame = tmp / f"favicon-{s}.png"
            add(ASSETS / "web/favicon.svg", s, s, frame)
            favicon_frames.append((s, frame))

        # Desktop rounded icon & macOS iconset frames
        add(ASSETS / "desktop/kipray.svg", 1024, 1024, ASSETS / "desktop/kipray.png")
        iconset_dir = tmp / "kipray.iconset"
        iconset_dir.mkdir()
        icns_frames: list[Path] = []
        for filename, s in ICNS_ENTRIES:
            frame = iconset_dir / filename
            add(ASSETS / "desktop/kipray.svg", s, s, frame)
            icns_frames.append(frame)

        # Banners and social cards
        add(ASSETS / "banner.svg", 1280, 352, ASSETS / "banner.png")
        add(ASSETS / "social/github.svg", 1280, 640, ASSETS / "social/github.png")
        add(ASSETS / "social/open-graph.svg", 1200, 630, ASSETS / "social/open-graph.png")

        # Render all SVGs in one WKWebView batch
        swift_file = tmp / "render.swift"
        jobs_file = tmp / "jobs.json"
        swift_file.write_text(SWIFT_RENDERER, encoding="utf-8")
        jobs_file.write_text(json.dumps(jobs), encoding="utf-8")
        print(f"Rendering {len(jobs)} PNGs via WKWebView...")
        subprocess.run(["swift", str(swift_file), str(jobs_file)], check=True)

        # Losslessly optimize all rendered PNGs
        total_before = 0
        total_after = 0
        all_pngs = [Path(str(j["out"])) for j in jobs]
        print(f"Optimizing {len(all_pngs)} PNGs losslessly...")
        for png in all_pngs:
            b, a = optimize_png(png)
            total_before += b
            total_after += a

        # Sync canonical copies
        shutil.copyfile(ASSETS / "icons/icon-1024.png", ASSETS / "icon.png")
        shutil.copyfile(ASSETS / "icons-dark/icon-1024.png", ASSETS / "icon-dark.png")
        shutil.copyfile(ASSETS / "icons/icon-180.png", ASSETS / "web/apple-touch-icon.png")

        # Build ICO files
        write_ico(favicon_frames, ASSETS / "web/favicon.ico")
        write_ico(
            [(s, ASSETS / f"icons-dark/icon-{s}.png") for s in DESKTOP_ICO_SIZES],
            ASSETS / "desktop/kipray.ico",
        )

        # Build macOS ICNS via iconutil
        subprocess.run(
            ["iconutil", "-c", "icns", str(iconset_dir), "-o", str(ASSETS / "desktop/kipray.icns")],
            check=True,
        )

        saved_pct = (1 - total_after / total_before) * 100 if total_before else 0.0
        print(
            f"Done! PNG optimization: {total_before / 1024:.1f} KB -> {total_after / 1024:.1f} KB "
            f"(-{saved_pct:.1f}%)"
        )


if __name__ == "__main__":
    main()
