---
name: 建筑室内设计
description: 自动化生成符合国标（GB/T）的中文住宅与建筑室内设计二维 CAD 图纸（原始尺寸图、功能分区图、隔墙定位及墙体做法图、平面布置图、家具尺寸图、室内立面图），基于 Python ezdxf + AutoCAD 2023 accoreconsole.exe 输出原生 .dwg、.dxf 与 A3 矢量 .pdf 并进行多 DPI 视觉核验。
---

# 建筑室内设计 CAD 自动化绘图 Skill（Residential Interior CAD）

Reusable workflow and Python toolkit (`scripts/cad_kit.py`) for generating GB/T-compliant Chinese interior architectural drawings (`原始尺寸图`, `功能分区图`, `隔墙定位及墙体做法图`, `平面布置图`, `家具尺寸图`, `立面图`) as native AutoCAD 2018 `.dwg`, `.dxf`, and vector A3 `.pdf` files.

## 1. Environment & Critical AutoCAD 2023 Rules

1. **Fonts (`TTF` only, NEVER `.ttc`)**:
   - AutoCAD `accoreconsole.exe` fails to substitute/render TrueType Collection (`.ttc`) fonts such as `simsun.ttc` or `msyh.ttc`, causing Chinese glyphs to disappear or plot as `?`.
   - Always use standalone `.ttf` fonts installed in `C:\Windows\Fonts`:
     - `simfang.ttf` (仿宋 — standard GB/T architectural notes & dimension text)
     - `simhei.ttf` (黑体 — bold drawing titles & headers)
     - `arial.ttf` (clean Latin / numeric fallback if needed)
2. **ASCII Temp Path Staging for `accoreconsole.exe`**:
   - AutoCAD `accoreconsole.exe` script execution (`/s <scr>`) and `_-PLOT` can fail or misparse non-ASCII (Chinese) folder/file paths on Windows.
   - Stage `.dxf` and `.scr` in an ASCII-only temp directory (e.g. `C:\Users\M\.gemini\antigravity\brain\<conv>\scratch\acad_tmp\`), execute `_SAVEAS` and `_-PLOT` there, then copy the resulting `.dwg` and `.pdf` back to the Chinese target paths.
3. **English Underscore Commands**:
   - AutoCAD CHS (`R24.2\chs`) expects localized Chinese command prompts unless prefixed with `_`. Always use `_SAVEAS`, `_-PLOT`, `_TILEMODE`, `_ZOOM`, `_QUIT`.
4. **Paper Space A3 Plotting**:
   - Set `LTSCALE` appropriately (`180` for `1:60`, `90` for `1:30`).
   - Plot each named A3 layout (`420 × 297 mm`) using `DWG To PDF.pc3` with `acad.ctb` (or `monochrome.ctb` when strict B/W lineweight output is desired), `ISO full bleed A3 (420.00 x 297.00 MM)`.

## 2. Standard Interior CAD Layers

| Layer | ACI Color | Linetype | Lineweight (0.01mm) | Purpose |
|---|---|---|---|---|
| `AXIS_MAIN` | 1 (Red) | `CENTER` | 13 | Primary structural grid axes |
| `AXIS` | 8 (Dark Gray) | `CENTER` | 13 | Secondary axes |
| `AXIS_BUBBLE` | 7 (White/Black) | `CONTINUOUS` | 18 | Axis grid circles & labels |
| `WALL_EXIST` | 7 | `CONTINUOUS` | 35 | Existing structural load-bearing walls (solid hatch) |
| `WALL_NEW_BRICK` | 7 | `CONTINUOUS` | 25 | New masonry / wet-area brick walls |
| `WALL_NEW_DRY` | 7 | `CONTINUOUS` | 25 | New light-steel / drywall partitions |
| `WALL_HALF` | 7 | `CONTINUOUS` | 20 | Half-height walls (`完成面高度1150mm` etc.) |
| `BEAM` | 8 | `DASHED` | 15 | Overhead structural beams & slab edges |
| `WINDOW` | 7 | `CONTINUOUS` | 18 | Windows & bay window frames |
| `DOOR` | 7 | `CONTINUOUS` | 18 | Swing, sliding & hidden doors |
| `FURNITURE` | 8 | `CONTINUOUS` | 13 | Loose & built-in furniture, rugs, curtains |
| `FIXTURE` | 7 | `CONTINUOUS` | 15 | Sanitaryware, kitchen appliances, sinks |
| `DIM` | 8 | `CONTINUOUS` | 13 | Outer structural & axis dimensions |
| `DIM_INT` | 8 | `CONTINUOUS` | 9 | Interior furniture, clearance & detail dimensions |
| `TEXT` | 7 | `CONTINUOUS` | 18 | Room labels & general text |
| `SYMBOL` | 7 | `CONTINUOUS` | 18 | Elevation marks, index bubbles, MEP symbols |
| `ANNO_LEADER` | 8 | `CONTINUOUS` | 13 | Construction callout leaders & notes |
| `ZONE_BOUNDARY` | 6 (Magenta) | `CONTINUOUS` | 20 | Functional zone boundary rectangles |
| `ZONE_HATCH` | 8 | `CONTINUOUS` | 9 | Corridor / grey-space hatching |
| `ELEV_OUTLINE` | 7 | `CONTINUOUS` | 25 | Elevation cabinetry, wall & ceiling outlines |
| `ELEV_DETAIL` | 7 | `CONTINUOUS` | 15 | Elevation trims, swing diagonals, shelves |
| `ELEV_HATCH` | 8 | `CONTINUOUS` | 9 | Wood grain, stone vein & concrete section hatches |
| `FRAME` | 7 | `CONTINUOUS` | 25 | A3 inner border & title block |
| `FRAME_OUTER` | 8 | `CONTINUOUS` | 13 | A3 trim boundary |

## 3. A3 Model Space Scale Guide

- **1:60 Floor Plans**: A3 sheet in model space = `25200 × 17820 mm`.
  - Outer axis dimension text height: `155 mm` (`ARCH_60`).
  - Interior furniture dimension text height: `105 mm` (`ARCH_60_INT`).
  - Room title height: `170–190 mm`.
- **1:30 Interior Elevations**: A3 sheet in model space = `12600 × 8910 mm`.
  - Elevation dimension text height: `65 mm` (`ARCH_30`).
  - Callout label text height: `75–85 mm`.
  - Section title height: `220 mm`.

## 4. Workflow (`scripts/cad_kit.py`)

1. Create document with `setup_interior_doc(scale=60)` or `scale=30`.
2. Draw architectural shell, partitions, furniture/elevations, and dimensions using primitives in `cad_kit.py`.
3. Add A3 frame & title block (`draw_a3_frame_minimal`) and configure Paper Space viewport (`configure_a3_layout`).
4. Save `.dxf`, then call `run_autocad_convert_and_plot(...)` to compile native `.dwg` and plot vector `.pdf` via `accoreconsole.exe`.
5. Render `.pdf` to PNG (`render_pdf_pages`) and visually inspect every sheet for text legibility, zero collisions, accurate geometry, and clean hatches.
