---
name: clean-svg-converter
description: >-
  Convert images (PNG/JPG/WebP) or PDFs into crisp, genuinely editable vector SVG figures,
  or draw publication-ready CCF-A conference and top-journal (CVPR, NeurIPS, ICLR, ICML,
  AAAI, ACL, KDD, ACM MM, IEEE TPAMI/TIP/TKDE) architecture diagrams from scratch, styled
  by default in a clean light blue-and-white palette (蓝白浅色调). Use when the user asks
  to convert an image/PDF to SVG (转SVG / 图片转矢量 / 论文图转SVG), redraw an AI-generated
  diagram into editable vector SVG, or build a clean light-blue method/architecture figure
  for Illustrator, Inkscape, Figma, PowerPoint, or LaTeX.
---

# Clean SVG Converter & CCF-A Figure Builder (Light Blue-White Default)

A lean, zero-pip-dependency Agent Skill for converting raster figures/PDFs or method descriptions into **crisp, 100% editable publication-grade SVGs** suited for **CCF-A conferences and top journals** (CVPR, NeurIPS, ICLR, ICML, AAAI, ACL, KDD, ACM MM, IEEE TPAMI/TIP/TKDE), styled by default in a refined **light blue-and-white palette** (unless the user requests original colors).

- Zero-dependency CLI helper: [scripts/svg_tools.py](./scripts/svg_tools.py)
- CCF-A light blue-white design system & ML/DL vector primitives: [references/blue-white-style.md](./references/blue-white-style.md)

Resolve `$SKILL_DIR` to the directory containing this `SKILL.md`.

---

## Core Quality Red Lines

1. **Zero Fake SVG**: NEVER wrap the full source PNG inside an `<image>` tag and call it an SVG, and NEVER use blind pixel auto-tracing (`potrace`/`vtracer`) on diagrams containing text, boxes, or arrows.
2. **True Vector Editability**: Every box (`<rect>`), ellipse/operator (`<circle>`/`<ellipse>`), arrow/connector (`<line>`/`<path>`/`<polyline>` with `<marker>`), tensor stack, and label (`<text>`/`<tspan>`) MUST be a real editable vector primitive—never outlined text curves.
3. **Lossless Patch Embedding Only When Needed**: If a source figure includes real photographs, qualitative examples, or heatmaps that should not be vectorized, crop ONLY those rectangular sub-panels losslessly (`svg_tools.py crop --base64`) and place them inside crisp vector frames.
4. **Always Render & Visually Verify**: Never return an SVG blindly from code. Always run `svg_tools.py check` + `svg_tools.py render` (and `compare` when converting from an image), inspect the rendered PNG with `read_file`, fix any clipping/overlap/arrow misalignment, and re-verify.

---

## Three Production Modes

### Mode 1: Image (PNG / JPG / WebP) → Clean Editable SVG (Primary)

1. **Extract Exact Coordinates (Grid + Local OCR)**:
   Run `grid` and `ocr` on the source image to obtain exact pixel rulers and every text label's exact `[x, y, w, h]` bounding box (zero-install Apple Vision OCR on macOS; Tesseract fallback elsewhere):
   ```bash
   python3 "$SKILL_DIR/scripts/svg_tools.py" grid --input <source.png> --output <work/source_grid.png>
   python3 "$SKILL_DIR/scripts/svg_tools.py" ocr  --input <source.png> --output <work/source_ocr.json>
   ```
   Open `<work/source_grid.png>` with `read_file` and inspect `<work/source_ocr.json>` so every label, symbol, and box position is grounded in real measurements rather than guesses.
2. **Crop Real Photographic Sub-Panels (Only If Present)**:
   ```bash
   python3 "$SKILL_DIR/scripts/svg_tools.py" crop --input <source.png> --rect X,Y,W,H --output <work/patch_1.png> --base64
   ```
3. **Reconstruct Clean Editable SVG**:
   Read [references/blue-white-style.md](./references/blue-white-style.md) and write clean, structured SVG:
   - Default to the **Light Blue-and-White CCF-A Palette** (preserve source colors only if the user explicitly asks `"保留原配色"`).
   - Align containers and modules to a clean `4px`/`5px` grid with generous padding (`>= 10–14px`), orthogonal connectors with smooth `Q` bends, and live `<text>`/`<tspan>` labels & serif italic math symbols.
   - Keep semantic `<g>` layer groups (`background`, `stage-containers`, `modules`, `connectors`, `embedded-patches`, `labels`) — render `connectors` **after** `modules` (or route strictly outside boxes) so arrows are never hidden behind fills.
4. **Audit, Render & Side-by-Side Compare (1–2 Quick Loops)**:
   ```bash
   python3 "$SKILL_DIR/scripts/svg_tools.py" check   --input <out.svg>
   python3 "$SKILL_DIR/scripts/svg_tools.py" compare --source <source.png> --reconstructed <out.svg> --output <work/compare.png>
   ```
   Open `<work/compare.png>` with `read_file`. Verify zero missing labels, zero clipped text, accurate arrow topology, and crisp spacing.
5. **Optional Direct-Selection Flat Export (PowerPoint / Illustrator Single-Click Mode)**:
   If the user edits directly in PowerPoint or prefers zero `<g>` group nesting:
   ```bash
   python3 "$SKILL_DIR/scripts/svg_tools.py" flatten --input <out.svg> --output <out.flat.svg>
   ```

### Mode 2: Vector PDF → Lossless Editable SVG

1. Convert directly with `pdftocairo -svg`:
   ```bash
   python3 "$SKILL_DIR/scripts/svg_tools.py" pdf2svg --input <source.pdf> --output <out.svg> --page 1
   python3 "$SKILL_DIR/scripts/svg_tools.py" check   --input <out.svg>
   python3 "$SKILL_DIR/scripts/svg_tools.py" render  --input <out.svg> --output <work/preview.png> --scale 2
   ```
2. Visually inspect `<work/preview.png>`. If the user wants the figure restyled into the light blue-white palette or the PDF only wrapped a raster bitmap, switch to **Mode 1**.

### Mode 3: Paper Method / Rough Sketch → CCF-A Clean Blue-White SVG

1. Read [references/blue-white-style.md](./references/blue-white-style.md) to select the right layout pattern (left-to-right pipeline, dual-branch fusion, encoder-decoder, or multi-stage training/inference diagram) and reusable ML/DL primitives (3D feature stacks, token grids, operator badges `⊕ ⊗ ⊙`, frozen/trainable markers, dashed gradient flows).
2. Author clean modular SVG directly with explicit `viewBox="0 0 W H"`, crisp typography, and uncluttered arrow corridors.
3. Run `check` and `render` (plus `--pdf <out.pdf>` if the user wants a LaTeX-ready vector PDF):
   ```bash
   python3 "$SKILL_DIR/scripts/svg_tools.py" check  --input <out.svg>
   python3 "$SKILL_DIR/scripts/svg_tools.py" render --input <out.svg> --output <work/preview.png> --pdf <out.pdf> --scale 2
   ```
4. Visually inspect `<work/preview.png>` with `read_file`, polish spacing/alignment, and deliver the final verified `.svg` (and optional `.pdf` / `.flat.svg`).

---

## Delivery Checklist

- `svg_tools.py check` prints `[PASS]` (`0 errors`, zero fake-SVG `<image>` >75% canvas, zero broken `url(#...)` refs).
- Rendered 2× preview (or side-by-side `compare.png`) visually inspected via `read_file` with clean alignment, no overlapping arrows, and no text overflow.
- Report clickable paths to the final `.svg` (and `.pdf` / `.flat.svg` if requested).
