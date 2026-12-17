# Clean SVG Converter (`clean-svg-converter`)

> **Zero-pip-dependency Agent Skill for converting images/PDFs into crisp, 100% editable vector SVGs — or building clean CCF-A / top-journal paper diagrams from scratch in a refined light blue-and-white palette (蓝白浅色调).**

面向 **CCF-A 顶会与顶刊**（CVPR / ICCV / ECCV / NeurIPS / ICLR / ICML / AAAI / ACL / KDD / ACM MM / IEEE TPAMI / TIP / TKDE）的轻量级科研矢量图 Agent Skill：将位图（PNG/JPG/WebP）、AI 生成草图、PDF 或文字描述转化为**真正可编辑、零假矢量、默认蓝白浅色调**的出版级 SVG（无缝支持 Illustrator / Inkscape / Figma / PowerPoint / LaTeX）。

<p align="center">
  <img src="assets/demo-ccfa-framework.png" alt="CCF-A Light Blue-and-White Editable SVG Showcase" width="96%"/>
</p>

*Above: 100% native editable vector SVG (`assets/demo-ccfa-framework.svg`, 41 vector primitives + 30 live editable text/math elements, zero embedded raster).*

---

## Why This Skill? / 核心特色

- **Zero Fake SVG（拒绝假矢量）**：内置 `svg_tools.py check` 强制校验，自动拦截把整张 PNG 包进 `<svg>` 的假矢量，严禁把文字转曲或用传统像素描边把架构图碎成几千条不可编辑 `<path>`。
- **Zero-Install Coordinate Grounding（零安装精准定位）**：
  - **`grid`**：自动给原图叠 100px/50px 坐标标尺网格，读图定坐标不再盲猜；
  - **`ocr`**：macOS 原生调用系统 Apple Vision 框架（**零 GPU、零 `pip install`、0.5 秒出图**）提取中英文标签与精确像素框 `[x, y, w, h]`（Linux/Windows 自动降级 Tesseract 或纯视觉读图）；
  - **`crop --base64`**：仅当原图包含真实照片/定性样例/热图时，无损裁剪子区域嵌入清晰矢量框内。
- **Visual Closed-Loop QA（渲染+左右对比验收）**：
  - **`render`**：自动调用本地 `rsvg-convert` / Chrome Headless / Inkscape 导出 2× 高清 PNG 与无损矢量 PDF；
  - **`compare`**：一键生成「原图 vs 重建 SVG」左右并排对比图，一眼抓出文字裁切、漏字或箭头错位。
- **Illustrator & PowerPoint Ready（一键扁平直选）**：
  - 默认保留清晰的语义 `<g>` 图层组（`background`, `stage-containers`, `modules`, `connectors`, `labels`）；
  - 提供 **`flatten`** 一键去嵌套命令，方便在 PowerPoint / Illustrator 中单击直接选中每个方框和文字，无需层层取消组合。
- **CCF-A Light Blue-and-White Design System（通用蓝白浅色调）**：
  - 80–90%+ 纯净白与冰蓝浅底（`#FFFFFF` / `#F4F8FC` / `#EBF4FD` / `#D6E8FA`）+ 深石板蓝字（`#1A365D`）+ 钢蓝主箭头（`#2B6CB0`）；
  - 内置 2.5D 特征张量堆叠、Token 网格、算子圆徽章（`⊕ ⊗ ⊙`）、冻结/可训练分支、虚线梯度流与活文本 `<tspan>` 数学公式规范（详见 [`references/blue-white-style.md`](references/blue-white-style.md)）。

---

## Quick Install / 快速安装

Compatible with **Antigravity**, **Claude Code**, **Codex**, and any Agent Skills-compatible client:

```bash
# Antigravity
git clone https://github.com/HBHB733/clean-svg-converter.git \
  ~/.gemini/config/skills/clean-svg-converter

# Claude Code
git clone https://github.com/HBHB733/clean-svg-converter.git \
  ~/.claude/skills/clean-svg-converter

# Codex
git clone https://github.com/HBHB733/clean-svg-converter.git \
  ~/.codex/skills/clean-svg-converter
```

### Runtime Requirements / 运行环境
- **Python 3.10+**（纯标准库，无需 `pip install`）
- **SVG → PNG / PDF 渲染器（任选其一即可）**：Google Chrome / Edge（推荐，开箱即用）、`rsvg-convert`、Inkscape 或 macOS `qlmanage`
- **可选 PDF → SVG**：`pdftocairo`（macOS: `brew install poppler`）
- **可选 OCR**：macOS 自动使用原生 Apple Vision（免安装）；Linux/Windows 可选装 `tesseract`

---

## Usage / 使用示例

### In Your AI Agent / 对话直接调用
- **图片转可编辑蓝白 SVG**：`用 clean-svg-converter 把这张架构图 PNG 转成清晰的蓝白浅色调可编辑 SVG`
- **保留原图配色重绘**：`用 clean-svg-converter 把这张图转成真矢量 SVG，保留原配色`
- **PDF 转 SVG**：`用 clean-svg-converter 把 paper_fig.pdf 转成无损 SVG`
- **从零画 CCF-A 架构图**：`用 clean-svg-converter 帮我画一张蓝白浅色调的 Transformer 跨模态交互框架图，输出 SVG 和矢量 PDF`
- **导出 PPT 单击直选版**：`同时帮我用 flatten 导出一份 PowerPoint 单击直选的扁平化 SVG`

### CLI Toolkit (`scripts/svg_tools.py`)

```bash
# 1. Inspect dimensions & extract OCR text + bounding boxes
python3 scripts/svg_tools.py inspect --input source.png
python3 scripts/svg_tools.py ocr     --input source.png --output work/ocr.json

# 2. Overlay coordinate ruler grid onto source raster
python3 scripts/svg_tools.py grid    --input source.png --output work/grid.png --step 100

# 3. Losslessly crop real image/heatmap sub-panels (optional base64 data URI)
python3 scripts/svg_tools.py crop    --input source.png --rect 80,60,200,150 --output work/patch.png --base64

# 4. Validate XML, <defs> refs, and anti-fake-SVG gate
python3 scripts/svg_tools.py check   --input figure.svg

# 5. Render 2x Retina PNG and lossless vector PDF
python3 scripts/svg_tools.py render  --input figure.svg --output figure.png --pdf figure.pdf --scale 2

# 6. Side-by-side visual comparison (Source vs. Reconstructed SVG)
python3 scripts/svg_tools.py compare --source source.png --reconstructed figure.svg --output work/compare.png

# 7. Export flat direct-selection SVG (zero <g> nesting for PowerPoint/Illustrator)
python3 scripts/svg_tools.py flatten --input figure.svg --output figure.flat.svg

# 8. Lossless PDF -> SVG via pdftocairo
python3 scripts/svg_tools.py pdf2svg --input figure.pdf --output figure.svg --page 1
```

---

## Repository Layout / 目录结构

```text
clean-svg-converter/
├── SKILL.md                      # Agent Skill entrypoint (3 modes + quality red lines)
├── README.md                     # Documentation & visual showcase
├── LICENSE                       # MIT License
├── assets/
│   ├── demo-ccfa-framework.svg   # Editable CCF-A showcase SVG (Light Blue-White)
│   └── demo-ccfa-framework.png   # 2x rendered preview
├── references/
│   └── blue-white-style.md       # Light Blue-White color system & CCF-A ML/DL SVG primitives
└── scripts/
    └── svg_tools.py              # Zero-dependency 9-in-1 CLI helper
```

## License

MIT License — see [LICENSE](LICENSE).
