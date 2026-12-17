#!/usr/bin/env python3
"""Zero-dependency SVG toolkit for clean-svg-converter (CCF-A / Top-Journal Figures).

Subcommands:
  inspect  - Print dimensions and metadata of an image, PDF, or SVG.
  ocr      - Extract text labels and exact pixel bounding boxes [x, y, w, h]
             (uses native macOS Vision framework with zero pip install; falls back to tesseract).
  grid     - Overlay a clean coordinate ruler grid onto a PNG/JPG/WebP for exact SVG tracing.
  crop     - Losslessly crop a rectangular sub-panel (X,Y,W,H) from an image (optional base64).
  render   - Render an SVG to crisp high-DPI PNG (and/or lossless vector PDF).
  compare  - Generate a side-by-side visual verification strip (Source | Reconstructed SVG).
  flatten  - Export a flat, ungrouped direct-selection SVG (PowerPoint / Illustrator friendly).
  pdf2svg  - Losslessly convert a vector PDF page to SVG via pdftocairo.
  check    - Deterministically validate SVG XML, editability, anti-fake-SVG, and <defs> refs.
"""

from __future__ import annotations

import argparse
import base64
import copy
import json
import mimetypes
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", XLINK_NS)

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
    shutil.which("google-chrome") or "",
    shutil.which("chromium") or "",
    shutil.which("chromium-browser") or "",
]

MACOS_VISION_SWIFT = r"""
import Foundation
import Vision
import AppKit

let args = CommandLine.arguments
guard args.count >= 2 else { exit(1) }
let path = args[1]
guard let img = NSImage(contentsOfFile: path),
      let cgImg = img.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
    fputs("Failed to load image\n", stderr)
    exit(1)
}
let w = Double(cgImg.width)
let h = Double(cgImg.height)

var results: [[String: Any]] = []
let req = VNRecognizeTextRequest { req, _ in
    guard let obs = req.results as? [VNRecognizedTextObservation] else { return }
    for o in obs {
        guard let cand = o.topCandidates(1).first else { continue }
        let b = o.boundingBox
        let x = Int((b.origin.x * w).rounded())
        let y = Int(((1.0 - b.origin.y - b.size.height) * h).rounded())
        let bw = Int((b.size.width * w).rounded())
        let bh = Int((b.size.height * h).rounded())
        results.append([
            "text": cand.string,
            "confidence": Double((cand.confidence * 1000).rounded()) / 1000.0,
            "bbox": [x, y, bw, bh]
        ])
    }
}
req.recognitionLevel = .accurate
req.recognitionLanguages = ["en-US", "zh-Hans"]
req.usesLanguageCorrection = false

let handler = VNImageRequestHandler(cgImage: cgImg, options: [:])
try handler.perform([req])
let payload: [String: Any] = [
    "backend": "macos-vision",
    "width": Int(w),
    "height": Int(h),
    "count": results.count,
    "items": results
]
let data = try JSONSerialization.data(withJSONObject: payload, options: [.prettyPrinted])
print(String(data: data, encoding: .utf8)!)
"""

INHERITABLE_STYLE_ATTRS = {
    "fill",
    "fill-opacity",
    "stroke",
    "stroke-width",
    "stroke-opacity",
    "stroke-dasharray",
    "stroke-linecap",
    "stroke-linejoin",
    "opacity",
    "font-family",
    "font-size",
    "font-weight",
    "font-style",
    "text-anchor",
    "dominant-baseline",
    "letter-spacing",
}


def find_chrome() -> str | None:
    for c in CHROME_CANDIDATES:
        if c and os.path.exists(c):
            return c
    return None


def image_dimensions(path: Path) -> tuple[int, int]:
    """Read PNG/JPEG/WebP dimensions with stdlib, macOS sips, or PIL."""
    data = path.read_bytes()
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return struct.unpack(">II", data[16:24])
    if shutil.which("sips"):
        out = subprocess.run(
            ["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(path)],
            capture_output=True,
            text=True,
            check=False,
        ).stdout
        mw = re.search(r"pixelWidth:\s*(\d+)", out)
        mh = re.search(r"pixelHeight:\s*(\d+)", out)
        if mw and mh:
            return int(mw.group(1)), int(mh.group(1))
    try:
        from PIL import Image  # type: ignore

        with Image.open(path) as im:
            return im.size
    except Exception as exc:
        raise RuntimeError(f"Cannot determine image dimensions for {path}: {exc}") from exc


def parse_svg_size(svg_path: Path) -> tuple[int, int]:
    root = ET.parse(svg_path).getroot()
    vb = root.attrib.get("viewBox")
    if vb:
        parts = [float(x) for x in re.split(r"[\s,]+", vb.strip()) if x]
        if len(parts) == 4 and parts[2] > 0 and parts[3] > 0:
            return int(round(parts[2])), int(round(parts[3]))
    w_raw = root.attrib.get("width", "")
    h_raw = root.attrib.get("height", "")
    mw = re.match(r"^\s*([0-9.]+)", w_raw)
    mh = re.match(r"^\s*([0-9.]+)", h_raw)
    if mw and mh:
        return int(round(float(mw.group(1)))), int(round(float(mh.group(1))))
    return 1200, 800


def to_data_uri(path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(path))
    if not mime:
        mime = "image/png"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def render_svg_to_png(svg_path: Path, png_path: Path, scale: float = 2.0) -> str:
    svg_path = svg_path.resolve()
    png_path = png_path.resolve()
    png_path.parent.mkdir(parents=True, exist_ok=True)
    w, h = parse_svg_size(svg_path)

    if shutil.which("rsvg-convert"):
        res = subprocess.run(
            ["rsvg-convert", "-w", str(int(w * scale)), "-h", str(int(h * scale)), "-o", str(png_path), str(svg_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0 and png_path.exists():
            return "rsvg-convert"

    chrome = find_chrome()
    if chrome:
        res = subprocess.run(
            [
                chrome,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                f"--force-device-scale-factor={scale}",
                f"--window-size={w},{h}",
                f"--screenshot={png_path}",
                svg_path.as_uri(),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0 and png_path.exists() and png_path.stat().st_size > 0:
            return "chrome-headless"

    if shutil.which("inkscape"):
        res = subprocess.run(
            ["inkscape", str(svg_path), f"--export-filename={png_path}", f"--export-width={int(w * scale)}"],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0 and png_path.exists():
            return "inkscape"

    if shutil.which("qlmanage"):
        with tempfile.TemporaryDirectory() as td:
            res = subprocess.run(
                ["qlmanage", "-t", "-s", str(int(max(w, h) * scale)), "-o", td, str(svg_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            cand = Path(td) / f"{svg_path.name}.png"
            if res.returncode == 0 and cand.exists():
                shutil.copy2(cand, png_path)
                return "qlmanage"

    raise RuntimeError("No SVG renderer available (need rsvg-convert, Chrome/Edge, Inkscape, or qlmanage).")


def render_svg_to_pdf(svg_path: Path, pdf_path: Path) -> str:
    svg_path = svg_path.resolve()
    pdf_path = pdf_path.resolve()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)
    w, h = parse_svg_size(svg_path)

    if shutil.which("rsvg-convert"):
        res = subprocess.run(
            ["rsvg-convert", "-f", "pdf", "-o", str(pdf_path), str(svg_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0 and pdf_path.exists():
            return "rsvg-convert"

    if shutil.which("inkscape"):
        res = subprocess.run(
            ["inkscape", str(svg_path), f"--export-filename={pdf_path}"],
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode == 0 and pdf_path.exists():
            return "inkscape"

    chrome = find_chrome()
    if chrome:
        svg_text = svg_path.read_text(encoding="utf-8")
        html = (
            f"<!doctype html><html><head><meta charset='utf-8'>"
            f"<style>@page{{size:{w}px {h}px;margin:0;}}"
            f"html,body{{margin:0;padding:0;width:{w}px;height:{h}px;overflow:hidden;}}"
            f"svg{{display:block;width:{w}px;height:{h}px;}}</style></head>"
            f"<body>{svg_text}</body></html>"
        )
        with tempfile.TemporaryDirectory() as td:
            hp = Path(td) / "print.html"
            hp.write_text(html, encoding="utf-8")
            res = subprocess.run(
                [
                    chrome,
                    "--headless=new",
                    "--disable-gpu",
                    "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf_path}",
                    hp.as_uri(),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            if res.returncode == 0 and pdf_path.exists() and pdf_path.stat().st_size > 0:
                return "chrome-headless-pdf"

    raise RuntimeError("No SVG-to-PDF exporter available (need rsvg-convert, Inkscape, or Chrome/Edge).")


def cmd_inspect(args: argparse.Namespace) -> int:
    p = Path(args.input).expanduser().resolve()
    if not p.exists():
        print(f"Error: file not found: {p}", file=sys.stderr)
        return 1
    ext = p.suffix.lower()
    info: dict = {"file": str(p), "bytes": p.stat().st_size, "format": ext.lstrip(".")}
    if ext == ".svg":
        w, h = parse_svg_size(p)
        info["width"], info["height"] = w, h
    elif ext == ".pdf":
        if shutil.which("pdfinfo"):
            out = subprocess.run(["pdfinfo", str(p)], capture_output=True, text=True).stdout
            for k in ("Pages", "Page size"):
                m = re.search(rf"^{k}:\s*(.+)$", out, re.M)
                if m:
                    info[k.lower().replace(" ", "_")] = m.group(1).strip()
    else:
        w, h = image_dimensions(p)
        info["width"], info["height"] = w, h
    print(json.dumps(info, ensure_ascii=False, indent=2))
    return 0


def cmd_ocr(args: argparse.Namespace) -> int:
    src = Path(args.input).expanduser().resolve()
    if not src.exists():
        print(f"Error: file not found: {src}", file=sys.stderr)
        return 1

    payload: dict | None = None
    if platform.system() == "Darwin" and shutil.which("swift"):
        with tempfile.TemporaryDirectory() as td:
            sf = Path(td) / "vision_ocr.swift"
            sf.write_text(MACOS_VISION_SWIFT, encoding="utf-8")
            res = subprocess.run(["swift", str(sf), str(src)], capture_output=True, text=True, check=False)
            if res.returncode == 0 and res.stdout.strip():
                payload = json.loads(res.stdout)

    if payload is None and shutil.which("tesseract"):
        w, h = image_dimensions(src)
        res = subprocess.run(["tesseract", str(src), "stdout", "tsv"], capture_output=True, text=True, check=False)
        if res.returncode == 0:
            items = []
            for ln in res.stdout.splitlines()[1:]:
                cols = ln.split("\t")
                if len(cols) >= 12 and cols[11].strip():
                    conf = float(cols[10]) if cols[10] != "-1" else 0.0
                    if conf >= 30.0:
                        items.append(
                            {
                                "text": cols[11].strip(),
                                "confidence": round(conf / 100.0, 3),
                                "bbox": [int(cols[6]), int(cols[7]), int(cols[8]), int(cols[9])],
                            }
                        )
            payload = {"backend": "tesseract", "width": w, "height": h, "count": len(items), "items": items}

    if payload is None:
        w, h = image_dimensions(src)
        payload = {
            "backend": "none",
            "available": False,
            "width": w,
            "height": h,
            "count": 0,
            "items": [],
            "note": "No local OCR backend found (macOS Vision or tesseract). Proceed using grid + visual reading.",
        }

    out_str = json.dumps(payload, ensure_ascii=False, indent=2)
    if args.output:
        out_p = Path(args.output).expanduser().resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(out_str, encoding="utf-8")
        print(f"OCR ({payload['backend']}, {payload['count']} labels) -> {out_p}")
    else:
        print(out_str)
    return 0


def cmd_grid(args: argparse.Namespace) -> int:
    src = Path(args.input).expanduser().resolve()
    out = Path(args.output).expanduser().resolve()
    w, h = image_dimensions(src)
    step = args.step
    pad_l, pad_t = 44, 28
    cw, ch = w + pad_l + 12, h + pad_t + 12
    data_uri = to_data_uri(src)

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{cw}" height="{ch}" viewBox="0 0 {cw} {ch}">',
        f'  <rect width="{cw}" height="{ch}" fill="#F4F8FC"/>',
        f'  <image x="{pad_l}" y="{pad_t}" width="{w}" height="{h}" href="{data_uri}"/>',
    ]
    half = max(25, step // 2)
    for x in range(half, w, step):
        lines.append(
            f'  <line x1="{pad_l + x}" y1="{pad_t}" x2="{pad_l + x}" y2="{pad_t + h}" '
            f'stroke="#2B6CB0" stroke-opacity="0.16" stroke-width="0.7" stroke-dasharray="3,3"/>'
        )
    for y in range(half, h, step):
        lines.append(
            f'  <line x1="{pad_l}" y1="{pad_t + y}" x2="{pad_l + w}" y2="{pad_t + y}" '
            f'stroke="#2B6CB0" stroke-opacity="0.16" stroke-width="0.7" stroke-dasharray="3,3"/>'
        )
    for x in range(0, w + 1, step):
        lines.append(
            f'  <line x1="{pad_l + x}" y1="{pad_t}" x2="{pad_l + x}" y2="{pad_t + h}" '
            f'stroke="#1E5693" stroke-opacity="0.40" stroke-width="1"/>'
        )
        lines.append(
            f'  <text x="{pad_l + x}" y="{pad_t - 8}" text-anchor="middle" '
            f'font-family="Helvetica Neue, Arial, sans-serif" font-size="11" font-weight="600" fill="#1A365D">{x}</text>'
        )
    for y in range(0, h + 1, step):
        lines.append(
            f'  <line x1="{pad_l}" y1="{pad_t + y}" x2="{pad_l + w}" y2="{pad_t + y}" '
            f'stroke="#1E5693" stroke-opacity="0.40" stroke-width="1"/>'
        )
        lines.append(
            f'  <text x="{pad_l - 6}" y="{pad_t + y + 4}" text-anchor="end" '
            f'font-family="Helvetica Neue, Arial, sans-serif" font-size="11" font-weight="600" fill="#1A365D">{y}</text>'
        )
    lines.append(f'  <rect x="{pad_l}" y="{pad_t}" width="{w}" height="{h}" fill="none" stroke="#1E5693" stroke-width="1.2"/>')
    lines.append("</svg>")

    with tempfile.TemporaryDirectory() as td:
        tmp_svg = Path(td) / "grid.svg"
        tmp_svg.write_text("\n".join(lines), encoding="utf-8")
        backend = render_svg_to_png(tmp_svg, out, scale=1.0)
    print(f"Grid overlay ({w}x{h}, step={step}px, backend={backend}) -> {out}")
    return 0


def cmd_crop(args: argparse.Namespace) -> int:
    src = Path(args.input).expanduser().resolve()
    out = Path(args.output).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    x, y, cw, ch = [int(round(float(v))) for v in args.rect.split(",")]
    w, h = image_dimensions(src)
    if cw <= 0 or ch <= 0 or x < 0 or y < 0 or x + cw > w or y + ch > h:
        print(f"Error: rect {x},{y},{cw},{ch} out of image bounds {w}x{h}", file=sys.stderr)
        return 1

    try:
        from PIL import Image  # type: ignore

        with Image.open(src) as im:
            im.crop((x, y, x + cw, y + ch)).save(out, format="PNG")
            used = "pillow"
    except Exception:
        data_uri = to_data_uri(src)
        svg = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{cw}" height="{ch}" viewBox="0 0 {cw} {ch}">'
            f'<image x="{-x}" y="{-y}" width="{w}" height="{h}" href="{data_uri}"/></svg>'
        )
        with tempfile.TemporaryDirectory() as td:
            tmp_svg = Path(td) / "crop.svg"
            tmp_svg.write_text(svg, encoding="utf-8")
            used = render_svg_to_png(tmp_svg, out, scale=1.0)

    print(f"Cropped [{x},{y},{cw},{ch}] from {w}x{h} ({used}) -> {out}")
    if args.base64:
        uri = to_data_uri(out)
        b64_path = out.with_suffix(".b64.txt")
        b64_path.write_text(uri, encoding="utf-8")
        print(f"Data URI ({len(uri)} chars) saved -> {b64_path}")
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    src = Path(args.input).expanduser().resolve()
    if args.output:
        backend = render_svg_to_png(src, Path(args.output).expanduser().resolve(), scale=args.scale)
        print(f"Rendered PNG (scale={args.scale}x, backend={backend}) -> {args.output}")
    if args.pdf:
        backend = render_svg_to_pdf(src, Path(args.pdf).expanduser().resolve())
        print(f"Exported vector PDF (backend={backend}) -> {args.pdf}")
    if not args.output and not args.pdf:
        print("Error: specify --output <png> and/or --pdf <pdf>", file=sys.stderr)
        return 1
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    src_img = Path(args.source).expanduser().resolve()
    rec_path = Path(args.reconstructed).expanduser().resolve()
    out = Path(args.output).expanduser().resolve()

    with tempfile.TemporaryDirectory() as td:
        if rec_path.suffix.lower() == ".svg":
            rec_png = Path(td) / "reconstructed.png"
            render_svg_to_png(rec_path, rec_png, scale=2.0)
        else:
            rec_png = rec_path

        w1, h1 = image_dimensions(src_img)
        w2, h2 = image_dimensions(rec_png)
        panel_w = 720
        sh1 = int(round(h1 * (panel_w / max(1, w1))))
        sh2 = int(round(h2 * (panel_w / max(1, w2))))
        max_h = max(sh1, sh2)
        pad, gap, header_h = 20, 24, 34
        total_w = pad * 2 + panel_w * 2 + gap
        total_h = pad * 2 + header_h + max_h

        u1 = to_data_uri(src_img)
        u2 = to_data_uri(rec_png)
        svg = "\n".join(
            [
                f'<svg xmlns="http://www.w3.org/2000/svg" width="{total_w}" height="{total_h}" viewBox="0 0 {total_w} {total_h}">',
                f'  <rect width="{total_w}" height="{total_h}" fill="#F4F8FC"/>',
                f'  <text x="{pad + panel_w // 2}" y="{pad + 20}" text-anchor="middle" font-family="Helvetica Neue, Arial, sans-serif" font-size="14" font-weight="700" fill="#1A365D">Original Source ({w1}x{h1})</text>',
                f'  <text x="{pad + panel_w + gap + panel_w // 2}" y="{pad + 20}" text-anchor="middle" font-family="Helvetica Neue, Arial, sans-serif" font-size="14" font-weight="700" fill="#2B6CB0">Reconstructed SVG ({w2}x{h2})</text>',
                f'  <rect x="{pad}" y="{pad + header_h}" width="{panel_w}" height="{sh1}" fill="#FFFFFF" stroke="#C8DDF0" stroke-width="1.2"/>',
                f'  <image x="{pad}" y="{pad + header_h}" width="{panel_w}" height="{sh1}" href="{u1}"/>',
                f'  <rect x="{pad + panel_w + gap}" y="{pad + header_h}" width="{panel_w}" height="{sh2}" fill="#FFFFFF" stroke="#2B6CB0" stroke-width="1.4"/>',
                f'  <image x="{pad + panel_w + gap}" y="{pad + header_h}" width="{panel_w}" height="{sh2}" href="{u2}"/>',
                "</svg>",
            ]
        )
        tmp_svg = Path(td) / "compare.svg"
        tmp_svg.write_text(svg, encoding="utf-8")
        backend = render_svg_to_png(tmp_svg, out, scale=1.0)
    print(f"Side-by-side comparison ({total_w}x{total_h}, backend={backend}) -> {out}")
    return 0


def cmd_flatten(args: argparse.Namespace) -> int:
    """Flatten simple <g> containers into root-level primitives for single-click editing in PPT/Illustrator."""
    src = Path(args.input).expanduser().resolve()
    out = Path(args.output).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    tree = ET.parse(src)
    root = tree.getroot()
    new_root = ET.Element(root.tag, dict(root.attrib))

    def emit_children(parent: ET.Element, inherited: dict[str, str], group_label: str | None) -> None:
        for child in parent:
            tag = child.tag.split("}")[-1]
            if tag == "g":
                if "transform" in child.attrib:
                    raise RuntimeError(
                        f"Refusing to flatten <g id='{child.attrib.get('id', '')}'> with transform='{child.attrib['transform']}' "
                        "(flattening transformed groups silently shifts geometry; resolve coordinates first)."
                    )
                next_inherited = dict(inherited)
                for k, v in child.attrib.items():
                    if k in INHERITABLE_STYLE_ATTRS:
                        next_inherited[k] = v
                gid = child.attrib.get("id") or group_label
                emit_children(child, next_inherited, gid)
            else:
                elem = copy.deepcopy(child)
                if tag != "defs":
                    for k, v in inherited.items():
                        if k not in elem.attrib:
                            elem.attrib[k] = v
                    if group_label and "data-layer" not in elem.attrib:
                        elem.attrib["data-layer"] = group_label
                new_root.append(elem)

    emit_children(root, {}, None)
    ET.indent(new_root, space="  ")
    ET.ElementTree(new_root).write(out, encoding="utf-8", xml_declaration=False)
    print(f"Flattened direct-selection SVG -> {out}")
    return 0


def cmd_pdf2svg(args: argparse.Namespace) -> int:
    src = Path(args.input).expanduser().resolve()
    out = Path(args.output).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if not shutil.which("pdftocairo"):
        print("Error: pdftocairo is not installed (brew install poppler).", file=sys.stderr)
        return 1
    cmd = ["pdftocairo", "-svg", "-f", str(args.page), "-l", str(args.page), str(src), str(out)]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        print(f"Error running pdftocairo: {res.stderr}", file=sys.stderr)
        return 1
    print(f"Converted PDF page {args.page} -> {out} ({out.stat().st_size} bytes)")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    src = Path(args.input).expanduser().resolve()
    errors: list[str] = []
    warnings: list[str] = []
    try:
        tree = ET.parse(src)
        root = tree.getroot()
    except Exception as exc:
        print(f"[FAIL] Invalid SVG XML: {exc}")
        return 1

    if not root.tag.endswith("svg"):
        errors.append(f"Root tag is '{root.tag}', expected '<svg>'.")

    if "viewBox" not in root.attrib:
        errors.append("Missing 'viewBox' attribute on <svg>.")
    w, h = parse_svg_size(src)
    canvas_area = max(1, w * h)

    defined_ids: set[str] = set()
    used_refs: set[str] = set()
    counts = {
        "rect": 0,
        "circle": 0,
        "ellipse": 0,
        "line": 0,
        "polyline": 0,
        "polygon": 0,
        "path": 0,
        "text": 0,
        "image": 0,
        "g": 0,
    }
    max_img_ratio = 0.0

    for elem in root.iter():
        tag = elem.tag.split("}")[-1]
        if tag in counts:
            counts[tag] += 1
        eid = elem.attrib.get("id")
        if eid:
            defined_ids.add(eid)
        for av in elem.attrib.values():
            for m in re.finditer(r"url\(#([^)]+)\)", av):
                used_refs.add(m.group(1))
        if tag == "image":
            mw = re.match(r"^\s*([0-9.]+)", elem.attrib.get("width", "0"))
            mh = re.match(r"^\s*([0-9.]+)", elem.attrib.get("height", "0"))
            iw = float(mw.group(1)) if mw else 0.0
            ih = float(mh.group(1)) if mh else 0.0
            max_img_ratio = max(max_img_ratio, (iw * ih) / canvas_area)
            href = elem.attrib.get("href") or elem.attrib.get(f"{{{XLINK_NS}}}href") or ""
            if not href:
                errors.append("Found <image> with empty href.")
            elif not href.startswith("data:") and not (src.parent / href).exists() and not Path(href).exists():
                errors.append(f"Broken external <image> href: {href}")

    if max_img_ratio > 0.75:
        errors.append(
            f"FAKE_SVG_DETECTED: an <image> covers {max_img_ratio * 100:.1f}% of the canvas (>75%). "
            "Do not wrap a full raster image inside SVG."
        )

    missing_refs = sorted(used_refs - defined_ids)
    if missing_refs:
        errors.append(f"Unresolved url(#...) references: {missing_refs}")

    vector_shapes = (
        counts["rect"]
        + counts["circle"]
        + counts["ellipse"]
        + counts["line"]
        + counts["polyline"]
        + counts["polygon"]
        + counts["path"]
    )
    if vector_shapes == 0:
        errors.append("SVG contains zero vector shapes.")
    if counts["text"] == 0:
        warnings.append("SVG contains 0 <text> elements (ensure labels are live editable <text>, not outlined paths).")

    status = "PASS" if not errors else "FAIL"
    print(
        f"[{status}] {src.name} ({w}x{h}) shapes={vector_shapes} text={counts['text']} "
        f"images={counts['image']} groups={counts['g']} errors={len(errors)} warnings={len(warnings)}"
    )
    for e in errors:
        print(f"  ERROR: {e}")
    for warn in warnings:
        print(f"  WARN:  {warn}")
    return 0 if not errors else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="Zero-dependency toolkit for clean editable academic SVGs.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect")
    p_ins.add_argument("--input", required=True)

    p_ocr = sub.add_parser("ocr")
    p_ocr.add_argument("--input", required=True)
    p_ocr.add_argument("--output", default=None, help="Optional JSON output path")

    p_grid = sub.add_parser("grid")
    p_grid.add_argument("--input", required=True)
    p_grid.add_argument("--output", required=True)
    p_grid.add_argument("--step", type=int, default=100)

    p_crop = sub.add_parser("crop")
    p_crop.add_argument("--input", required=True)
    p_crop.add_argument("--rect", required=True, help="X,Y,W,H in source pixels")
    p_crop.add_argument("--output", required=True)
    p_crop.add_argument("--base64", action="store_true")

    p_ren = sub.add_parser("render")
    p_ren.add_argument("--input", required=True)
    p_ren.add_argument("--output", default=None, help="Output PNG path")
    p_ren.add_argument("--pdf", default=None, help="Optional output lossless vector PDF path")
    p_ren.add_argument("--scale", type=float, default=2.0)

    p_cmp = sub.add_parser("compare")
    p_cmp.add_argument("--source", required=True, help="Original raster PNG/JPG")
    p_cmp.add_argument("--reconstructed", required=True, help="Reconstructed SVG or rendered PNG")
    p_cmp.add_argument("--output", required=True, help="Output side-by-side PNG path")

    p_flt = sub.add_parser("flatten")
    p_flt.add_argument("--input", required=True)
    p_flt.add_argument("--output", required=True)

    p_pdf = sub.add_parser("pdf2svg")
    p_pdf.add_argument("--input", required=True)
    p_pdf.add_argument("--output", required=True)
    p_pdf.add_argument("--page", type=int, default=1)

    p_chk = sub.add_parser("check")
    p_chk.add_argument("--input", required=True)

    args = parser.parse_args()
    dispatch = {
        "inspect": cmd_inspect,
        "ocr": cmd_ocr,
        "grid": cmd_grid,
        "crop": cmd_crop,
        "render": cmd_render,
        "compare": cmd_compare,
        "flatten": cmd_flatten,
        "pdf2svg": cmd_pdf2svg,
        "check": cmd_check,
    }
    return dispatch[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
