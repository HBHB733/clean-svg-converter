# CCF-A & Top-Journal Light Blue-and-White SVG Style Guide

Visual specification for general academic paper diagrams (CVPR, ICCV, ECCV, NeurIPS, ICLR, ICML, AAAI, ACL, KDD, ACM MM, IEEE TPAMI/TIP/TKDE, Nature-family): **clean, airy, light blue-and-white vector aesthetics** that stay sharp at print scale and open effortlessly in Adobe Illustrator, Inkscape, Figma, PowerPoint, and LaTeX.

---

## 1. Light Blue-and-White Palette (蓝白浅色调核心色板)

Keep **80–90%+** of the canvas pure white and whisper-light ice blues. Use deeper blues exclusively for crisp borders, directional arrows, focal headers, and readable typography.

### Canvas & Neutrals
| Role | Hex | Usage |
| :--- | :--- | :--- |
| Pure White Canvas | `#FFFFFF` | Root background `<rect>` and clean standard module cards |
| Ice-Mist Stage Container | `#F4F8FC` | Outer pipeline stage / phase container card |
| Stage Container Border | `#C5DCF0` | `1.3px` solid or dashed (`stroke-dasharray="5,4"`) |
| Primary Ink (Text / Math) | `#1A365D` | Deep slate-navy (crisper and softer than harsh `#000000`) |
| Secondary Ink (Sub-labels) | `#4A6580` | Muted blue-gray for tensor shapes, annotations, axis labels |
| Subtle Divider / Grid | `#DCE8F4` | Internal separators, matrix grid lines |

### 3-Tier Blue Module Hierarchy
| Tier | Fill | Border | Text | Typical Academic Role |
| :--- | :--- | :--- | :--- | :--- |
| **Tier 1 — Standard Module** | `#FFFFFF` | `#5B92C9` (`1.6px`) | `#1A365D` | Standard layers (`MLP`, `Linear`, `Conv`, `Norm`, `Backbone`) |
| **Tier 2 — Proposed / Core Module** | `#EBF4FD` | `#2B6CB0` (`1.8px`) | `#1A365D` | Key novel blocks (`Cross-Attention`, `Router`, `Fusion Core`) |
| **Tier 3 — Focal Output / Header Pill** | `#D6E8FA` | `#1E5693` (`1.8px`) | `#102A43` | Output heads, focal operators, loss badges, stage headers |

### Arrows & Flows
| Flow Type | Stroke | Width | Dash / Marker |
| :--- | :--- | :--- | :--- |
| Primary Forward Data Flow | `#2B6CB0` | `1.8px` | Solid + `#2B6CB0` triangle marker |
| Secondary / Auxiliary / Skip Flow | `#6A9BC7` | `1.5px` | Solid or short dash (`4,3`) + `#6A9BC7` marker |
| Gradient / Supervision / Training-Only Flow | `#1E5693` | `1.5px` | Dashed (`6,4`) + `#1E5693` marker |

### Optional Ultra-Restrained Secondary Tints (Use Sparingly, <=15% Area)
Only when a CCF-A diagram genuinely needs to separate a frozen/auxiliary branch or loss highlight without breaking the light blue-white aesthetic:
- **Frozen / Reference Module (Cool Slate)**: Fill `#F1F5F9`, Border `#7B8FA3`, Text `#334E68`
- **Second Modality / Auxiliary Branch (Ice Teal)**: Fill `#ECF8F8`, Border `#31828A`, Text `#164E54`
- **Loss / Gradient Accent (Whisper Coral, tiny badge only)**: Fill `#FDF4F0`, Border `#C46338`, Text `#7B341E`

> **Avoid**: heavy drop shadows (`feDropShadow` rasterizes inconsistently in Illustrator/PDF), pure `#000000` thick borders, neon greens/yellows, or more than 2 accent hues per figure.

---

## 2. Reusable CCF-A Deep-Learning & ML Vector Primitives

### A. Reusable `<defs>` Arrowheads
Stop connector endpoints `2px` before target edges so arrowheads kiss the border cleanly:
```xml
<defs>
  <marker id="arrow-main" viewBox="0 0 10 10" refX="8.5" refY="5"
          markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">
    <path d="M 0 1.5 L 9.5 5 L 0 8.5 z" fill="#2B6CB0"/>
  </marker>
  <marker id="arrow-muted" viewBox="0 0 10 10" refX="8.5" refY="5"
          markerWidth="6" markerHeight="6" orient="auto-start-reverse">
    <path d="M 0 1.5 L 9.5 5 L 0 8.5 z" fill="#6A9BC7"/>
  </marker>
  <marker id="arrow-grad" viewBox="0 0 10 10" refX="8.5" refY="5"
          markerWidth="6" markerHeight="6" orient="auto-start-reverse">
    <path d="M 0 1.5 L 9.5 5 L 0 8.5 z" fill="#1E5693"/>
  </marker>
</defs>
```

### B. 2.5D Stacked Feature Map / Tensor Block
Draw 3 offset rounded rectangles (back-to-front) with subtle blue gradient shift:
```xml
<rect x="68" y="88" width="44" height="56" rx="4" fill="#D6E8FA" stroke="#5B92C9" stroke-width="1.2"/>
<rect x="60" y="94" width="44" height="56" rx="4" fill="#EBF4FD" stroke="#4A89C7" stroke-width="1.2"/>
<rect x="52" y="100" width="44" height="56" rx="4" fill="#FFFFFF" stroke="#2B6CB0" stroke-width="1.5"/>
```

### C. Token / Patch Sequence Row
Draw compact adjacent rounded cells (`18x18` or `20x20`) with a highlighted `[CLS]` or query token:
```xml
<rect x="100" y="100" width="18" height="18" rx="3" fill="#D6E8FA" stroke="#1E5693" stroke-width="1.2"/>
<rect x="122" y="100" width="18" height="18" rx="3" fill="#EBF4FD" stroke="#5B92C9" stroke-width="1.2"/>
<rect x="144" y="100" width="18" height="18" rx="3" fill="#FFFFFF" stroke="#5B92C9" stroke-width="1.2"/>
<rect x="166" y="100" width="18" height="18" rx="3" fill="#FFFFFF" stroke="#5B92C9" stroke-width="1.2"/>
```

### D. Operator Circle Badges (`⊕` Add, `⊗` MatMul, `⊙` Hadamard, `©` Concat)
```xml
<circle cx="300" cy="140" r="13" fill="#FFFFFF" stroke="#2B6CB0" stroke-width="1.6"/>
<text x="300" y="145" text-anchor="middle" font-family="Helvetica Neue, Arial, sans-serif" font-size="16" font-weight="600" fill="#1A365D">&#x2295;</text>
```

### E. Live Editable Serif Math Formula (`<tspan>` Subscripts/Superscripts)
```xml
<text x="420" y="160" text-anchor="middle" font-family="Times New Roman, Georgia, serif" font-size="14" fill="#1A365D">
  <tspan font-style="italic">L</tspan><tspan dy="3" font-size="10">total</tspan><tspan dy="-3"> = </tspan><tspan font-style="italic">L</tspan><tspan dy="3" font-size="10">task</tspan><tspan dy="-3"> + &#x3BB;</tspan><tspan font-style="italic">L</tspan><tspan dy="3" font-size="10">reg</tspan>
</text>
```

---

## 3. CCF-A Layout & SVG Craftsmanship Rules

1. **Layer Paint Order**: Put `connectors` **after** `modules` (or route connectors cleanly in dedicated `28–40px` corridors between boxes) so arrows are never clipped or hidden behind box fills.
   ```xml
   <defs> ... </defs>
   <g id="background"> ... </g>
   <g id="stage-containers"> ... </g>
   <g id="modules"> ... </g>
   <g id="embedded-patches"> ... </g>
   <g id="connectors"> ... </g>
   <g id="labels"> ... </g>
   ```
2. **Orthogonal Routing with Soft Bends**: Prefer clean horizontal/vertical paths with `6px` quadratic corner bends (`L x1 y1 Q x2 y1 x2 y2`) instead of messy diagonal arrows.
3. **Typography Hierarchy (Print-Legible)**:
   - Stage header: `13–14px` bold (`#1E5693` or `#4A6580`)
   - Module title: `13.5–15px` semibold/bold (`#1A365D`)
   - Module subtitle / tensor dims (e.g. `B × N × D`): `11–12px` regular (`#4A6580`)
   - Font stack: `Helvetica Neue, Arial, PingFang SC, Microsoft YaHei, sans-serif` (UI/module labels) and `Times New Roman, Georgia, serif` (math variables).
4. **Generous Breathing Room**: Keep `>= 12px` horizontal and `>= 10px` vertical padding inside every card, `>= 28px` between sibling cards, and a clean `16–24px` outer margin around the full figure.
5. **White Halo Pill Behind Edge Labels**: When placing a short label on top of an arrow, place a tiny `<rect fill="#FFFFFF" opacity="0.94" rx="3"/>` behind it so the line never cuts through text.
6. **Direct-Selection Compatibility**: Keep `<g>` transforms absent (`no transform="..."` on `<g>`) so `svg_tools.py flatten` can always emit a 100% lossless flat single-click SVG for PowerPoint / Illustrator whenever needed.
