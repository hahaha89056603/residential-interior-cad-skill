"""Reusable AutoCAD 2023 + ezdxf Interior Design CAD Toolkit.

Provides GB/T-compliant layer setups, dimension styles, architectural & furniture
primitives, elevation material hatches (procedural wood grain, stone veins, concrete
sections, brick/drywall fills), and an ASCII-staged AutoCAD 2023 accoreconsole.exe
DXF -> DWG -> Vector PDF -> PNG verification pipeline.
"""

from __future__ import annotations

import math
import os
import shutil
import subprocess
from pathlib import Path
from typing import Iterable, Sequence, Tuple

import ezdxf
from ezdxf.enums import TextEntityAlignment

ACCORECONSOLE = Path(r"C:\Program Files\Autodesk\AutoCAD 2023\accoreconsole.exe")
DEFAULT_SCRATCH_ACAD = Path(
    r"C:\Users\M\.gemini\antigravity\brain\91405faa-8f8b-44f8-97eb-9a01e086259c\scratch\acad_tmp"
)

# Standard interior layers: (name, aci_color, linetype, lineweight_01mm)
INTERIOR_LAYERS = [
    ("AXIS_MAIN", 1, "CENTER", 13),
    ("AXIS", 8, "CENTER", 13),
    ("AXIS_BUBBLE", 7, "CONTINUOUS", 18),
    ("WALL_EXIST", 7, "CONTINUOUS", 35),
    ("WALL_HOLLOW", 8, "CONTINUOUS", 18),
    ("WALL_NEW_BRICK", 7, "CONTINUOUS", 25),
    ("WALL_NEW_DRY", 7, "CONTINUOUS", 25),
    ("WALL_HALF", 7, "CONTINUOUS", 20),
    ("BEAM", 8, "DASHED", 15),
    ("WINDOW", 7, "CONTINUOUS", 18),
    ("DOOR", 7, "CONTINUOUS", 18),
    ("FURNITURE", 8, "CONTINUOUS", 13),
    ("FIXTURE", 7, "CONTINUOUS", 15),
    ("DIM", 8, "CONTINUOUS", 13),
    ("DIM_INT", 8, "CONTINUOUS", 9),
    ("TEXT", 7, "CONTINUOUS", 18),
    ("SYMBOL", 7, "CONTINUOUS", 18),
    ("ANNO_LEADER", 8, "CONTINUOUS", 13),
    ("ZONE_BOUNDARY", 6, "CONTINUOUS", 20),
    ("ZONE_HATCH", 8, "CONTINUOUS", 9),
    ("ELEV_OUTLINE", 7, "CONTINUOUS", 25),
    ("ELEV_DETAIL", 7, "CONTINUOUS", 15),
    ("ELEV_HATCH", 8, "CONTINUOUS", 9),
    ("FRAME", 7, "CONTINUOUS", 25),
    ("FRAME_OUTER", 8, "CONTINUOUS", 13),
]


def setup_interior_doc(scale: int = 60) -> ezdxf.document.Drawing:
    """Create an R2018 DXF document configured for metric Chinese interior drafting."""
    doc = ezdxf.new("R2018", setup=True)
    doc.header["$INSUNITS"] = 4  # millimeters
    doc.header["$MEASUREMENT"] = 1  # metric
    doc.header["$LTSCALE"] = float(scale * 3.0)
    doc.header["$CELTSCALE"] = 1.0
    doc.header["$PSLTSCALE"] = 0  # consistent dashed lines across viewports

    # Standalone TTF fonts only (TTC fails in accoreconsole)
    for style_name, font_name in [
        ("CN_TEXT", "simfang.ttf"),
        ("CN_TITLE", "simhei.ttf"),
        ("EN_STD", "simfang.ttf"),
    ]:
        if style_name in doc.styles:
            doc.styles.remove(style_name)
        doc.styles.add(style_name, font=font_name)

    if "CENTER" not in doc.linetypes:
        doc.linetypes.add("CENTER", pattern=[2.0, 1.25, -0.25, 0.25, -0.25])
    if "DASHED" not in doc.linetypes:
        doc.linetypes.add("DASHED", pattern=[1.0, 0.6, -0.4])
    if "DOT" not in doc.linetypes:
        doc.linetypes.add("DOT", pattern=[0.5, 0.0, -0.5])

    for name, color, ltype, lw in INTERIOR_LAYERS:
        if name in doc.layers:
            lyr = doc.layers.get(name)
            lyr.color = color
            lyr.dxf.linetype = ltype
            lyr.dxf.lineweight = lw
        else:
            doc.layers.add(name, color=color, linetype=ltype, lineweight=lw)

    _add_dimstyle(
        doc,
        "ARCH_60",
        dimtxt=155.0,
        dimtsz=75.0,
        dimexe=100.0,
        dimexo=80.0,
        dimgap=55.0,
        dimtix=1,
        dimtmove=0,
    )
    _add_dimstyle(
        doc,
        "ARCH_60_INT",
        dimtxt=95.0,
        dimtsz=40.0,
        dimexe=48.0,
        dimexo=35.0,
        dimgap=25.0,
        dimtix=0,
        dimtmove=1,
    )
    _add_dimstyle(
        doc,
        "ARCH_30",
        dimtxt=72.0,
        dimtsz=32.0,
        dimexe=45.0,
        dimexo=35.0,
        dimgap=24.0,
        dimtix=0,
        dimtmove=1,
    )
    return doc


def _add_dimstyle(
    doc: ezdxf.document.Drawing,
    name: str,
    dimtxt: float,
    dimtsz: float,
    dimexe: float,
    dimexo: float,
    dimgap: float,
    dimtix: int,
    dimtmove: int,
) -> None:
    if name in doc.dimstyles:
        doc.dimstyles.remove(name)
    ds = doc.dimstyles.new(name)
    ds.dxf.dimtxsty = "CN_TEXT"
    ds.dxf.dimtxt = dimtxt
    ds.dxf.dimasz = dimtsz
    ds.dxf.dimtsz = dimtsz
    ds.dxf.dimexe = dimexe
    ds.dxf.dimexo = dimexo
    ds.dxf.dimgap = dimgap
    ds.dxf.dimdec = 0
    ds.dxf.dimtad = 1
    ds.dxf.dimtih = 0
    ds.dxf.dimtoh = 0
    ds.dxf.dimclrd = 8
    ds.dxf.dimclre = 8
    ds.dxf.dimclrt = 7
    ds.dxf.dimlfac = 1.0
    ds.dxf.dimtix = dimtix
    ds.dxf.dimtmove = dimtmove


def add_text(
    msp,
    content: str,
    pos: Tuple[float, float],
    height: float = 150.0,
    style: str = "CN_TEXT",
    layer: str = "TEXT",
    align: TextEntityAlignment = TextEntityAlignment.MIDDLE_CENTER,
    rotation: float = 0.0,
    color: int | None = None,
):
    attribs = {"style": style, "layer": layer, "rotation": rotation}
    if color is not None:
        attribs["color"] = color
    t = msp.add_text(content, height=height, dxfattribs=attribs)
    t.set_placement(pos, align=align)
    return t


def add_lin_dim(
    msp,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    base: Tuple[float, float],
    angle: float = 0.0,
    dimstyle: str = "ARCH_60",
    layer: str = "DIM",
    text_override: str | None = None,
    text_offset: Tuple[float, float] | None = None,
):
    kw = {}
    if text_offset is not None:
        # Suppress auto-centered text and place staggered label with hairline leader
        kw["text"] = " "
    elif text_override is not None:
        kw["text"] = text_override
    dim = msp.add_linear_dim(
        base=base,
        p1=p1,
        p2=p2,
        angle=angle,
        dimstyle=dimstyle,
        dxfattribs={"layer": layer},
        **kw,
    )
    dim.render()
    if text_offset is not None:
        label_str = text_override if text_override is not None else str(
            int(round(abs(p2[0] - p1[0]) if abs(angle) < 1e-3 else abs(p2[1] - p1[1])))
        )
        mx = 0.5 * (p1[0] + p2[0]) if abs(angle) < 1e-3 else base[0]
        my = base[1] if abs(angle) < 1e-3 else 0.5 * (p1[1] + p2[1])
        tx, ty = mx + text_offset[0], my + text_offset[1]
        msp.add_line((mx, my), (tx, ty), dxfattribs={"layer": layer})
        txt_h = 68.0 if "30" in dimstyle else 100.0
        add_text(
            msp,
            label_str,
            (tx, ty + (35.0 if text_offset[1] >= 0 else -45.0)),
            height=txt_h,
            layer="TEXT",
            rotation=angle if abs(angle - 90.0) < 1e-3 and abs(text_offset[0]) < 1.0 else 0.0,
        )
    return dim


# ---------------------------------------------------------------------------
# Wall & Partition Primitives
# ---------------------------------------------------------------------------


def add_solid_wall_poly(
    msp, pts: Sequence[Tuple[float, float]], layer: str = "WALL_EXIST"
):
    """Draw existing structural solid wall from an arbitrary closed polygon."""
    pts_list = list(pts)
    msp.add_lwpolyline(pts_list, close=True, dxfattribs={"layer": layer})
    hatch = msp.add_hatch(color=7, dxfattribs={"layer": layer})
    hatch.paths.add_polyline_path(pts_list, is_closed=True)


def add_solid_wall(
    msp, x1: float, y1: float, x2: float, y2: float, layer: str = "WALL_EXIST"
):
    """Draw existing structural solid wall with solid black/white fill."""
    x1, x2 = min(x1, x2), max(x1, x2)
    y1, y2 = min(y1, y2), max(y1, y2)
    add_solid_wall_poly(msp, [(x1, y1), (x2, y1), (x2, y2), (x1, y2)], layer=layer)


def add_brick_wall(
    msp,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    layer: str = "WALL_NEW_BRICK",
    course: float = 120.0,
):
    """Draw new masonry brick wall with clean procedural running-bond brick lines."""
    x1, x2 = min(x1, x2), max(x1, x2)
    y1, y2 = min(y1, y2), max(y1, y2)
    pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})
    w = x2 - x1
    h = y2 - y1
    h_layer = "ELEV_HATCH"
    if w >= h:
        # Horizontal wall: vertical mortar joints + centerline
        ym = 0.5 * (y1 + y2)
        msp.add_line((x1, ym), (x2, ym), dxfattribs={"layer": h_layer, "color": 8})
        step = max(course, h * 0.85)
        n = max(1, int(w / step))
        dx = w / n
        for i in range(1, n):
            xi = x1 + i * dx
            msp.add_line((xi, y1), (xi, ym), dxfattribs={"layer": h_layer, "color": 8})
            xi2 = x1 + (i - 0.5) * dx
            msp.add_line((xi2, ym), (xi2, y2), dxfattribs={"layer": h_layer, "color": 8})
        msp.add_line(
            (x1 + (n - 0.5) * dx, ym),
            (x1 + (n - 0.5) * dx, y2),
            dxfattribs={"layer": h_layer, "color": 8},
        )
    else:
        xm = 0.5 * (x1 + x2)
        msp.add_line((xm, y1), (xm, y2), dxfattribs={"layer": h_layer, "color": 8})
        step = max(course, w * 0.85)
        n = max(1, int(h / step))
        dy = h / n
        for i in range(1, n):
            yi = y1 + i * dy
            msp.add_line((x1, yi), (xm, yi), dxfattribs={"layer": h_layer, "color": 8})
            yi2 = y1 + (i - 0.5) * dy
            msp.add_line((xm, yi2), (x2, yi2), dxfattribs={"layer": h_layer, "color": 8})
        msp.add_line(
            (xm, y1 + (n - 0.5) * dy),
            (x2, y1 + (n - 0.5) * dy),
            dxfattribs={"layer": h_layer, "color": 8},
        )


def add_drywall(
    msp,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    layer: str = "WALL_NEW_DRY",
    pitch: float = 95.0,
):
    """Draw light-steel / wood-framed partition wall with zig-zag/cross stud fill."""
    x1, x2 = min(x1, x2), max(x1, x2)
    y1, y2 = min(y1, y2), max(y1, y2)
    pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})
    w = x2 - x1
    h = y2 - y1
    h_layer = "ELEV_HATCH"
    if w >= h:
        n = max(2, int(round(w / max(pitch, h * 0.7))))
        dx = w / n
        zig = []
        for i in range(n + 1):
            xi = x1 + i * dx
            yi = y1 if i % 2 == 0 else y2
            zig.append((xi, yi))
        msp.add_lwpolyline(zig, close=False, dxfattribs={"layer": h_layer, "color": 8})
        # Reverse diagonal for classic cross-X partition fill
        zig2 = []
        for i in range(n + 1):
            xi = x1 + i * dx
            yi = y2 if i % 2 == 0 else y1
            zig2.append((xi, yi))
        msp.add_lwpolyline(zig2, close=False, dxfattribs={"layer": h_layer, "color": 8})
    else:
        n = max(2, int(round(h / max(pitch, w * 0.7))))
        dy = h / n
        zig = []
        for i in range(n + 1):
            yi = y1 + i * dy
            xi = x1 if i % 2 == 0 else x2
            zig.append((xi, yi))
        msp.add_lwpolyline(zig, close=False, dxfattribs={"layer": h_layer, "color": 8})
        zig2 = []
        for i in range(n + 1):
            yi = y1 + i * dy
            xi = x2 if i % 2 == 0 else x1
            zig2.append((xi, yi))
        msp.add_lwpolyline(zig2, close=False, dxfattribs={"layer": h_layer, "color": 8})


def add_concrete_slab_section(
    msp,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    layer: str = "ELEV_OUTLINE",
    hatch_layer: str = "ELEV_HATCH",
    spacing: float = 130.0,
):
    """Draw structural concrete section box with diagonal lines and aggregate speckles."""
    x1, x2 = min(x1, x2), max(x1, x2)
    y1, y2 = min(y1, y2), max(y1, y2)
    pts = [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})
    w = x2 - x1
    h = y2 - y1
    # Clip -45 deg diagonal lines inside (x1..x2, y1..y2): x + y = c
    c_min = x1 + y1 + spacing * 0.5
    c_max = x2 + y2 - spacing * 0.5
    c = c_min
    idx = 0
    while c < c_max:
        seg_pts = []
        # Intersect x + y = c with box edges
        for tx in (x1, x2):
            ty = c - tx
            if y1 - 1e-6 <= ty <= y2 + 1e-6:
                seg_pts.append((tx, max(y1, min(y2, ty))))
        for ty in (y1, y2):
            tx = c - ty
            if x1 - 1e-6 <= tx <= x2 + 1e-6:
                seg_pts.append((max(x1, min(x2, tx)), ty))
        # Deduplicate close points
        uniq = []
        for p in seg_pts:
            if not any(math.hypot(p[0] - q[0], p[1] - q[1]) < 1.0 for q in uniq):
                uniq.append(p)
        if len(uniq) == 2:
            msp.add_line(uniq[0], uniq[1], dxfattribs={"layer": hatch_layer, "color": 8})
            if idx % 2 == 0:
                mx = 0.5 * (uniq[0][0] + uniq[1][0])
                my = 0.5 * (uniq[0][1] + uniq[1][1])
                tri_r = min(14.0, min(w, h) * 0.14)
                if (
                    x1 + tri_r < mx < x2 - tri_r
                    and y1 + tri_r < my < y2 - tri_r
                ):
                    msp.add_lwpolyline(
                        [
                            (mx - tri_r * 0.6, my - tri_r * 0.4),
                            (mx + tri_r * 0.6, my - tri_r * 0.2),
                            (mx, my + tri_r * 0.6),
                        ],
                        close=True,
                        dxfattribs={"layer": hatch_layer, "color": 8},
                    )
        c += spacing
        idx += 1


# ---------------------------------------------------------------------------
# Openings (Windows, Doors, Curtains)
# ---------------------------------------------------------------------------


def add_window_rect(
    msp,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    orientation: str = "H",
    layer: str = "WINDOW",
    with_jambs: bool = True,
    jamb_len: float = 38.0,
    sash_thick: float = 96.0,
    wall_outline_layer: str | None = "WALL_HOLLOW",
):
    """Draw uniform equidistant 4-line architectural window with optional jamb caps."""
    x1, x2 = min(x1, x2), max(x1, x2)
    y1, y2 = min(y1, y2), max(y1, y2)
    if with_jambs:
        if wall_outline_layer:
            msp.add_lwpolyline(
                [(x1, y1), (x2, y1), (x2, y2), (x1, y2)],
                close=True,
                dxfattribs={"layer": wall_outline_layer},
            )
        if orientation == "H":
            st = min(sash_thick, y2 - y1)
            ym = 0.5 * (y1 + y2)
            sy1, sy2 = ym - 0.5 * st, ym + 0.5 * st
            jl = min(jamb_len, 0.25 * (x2 - x1))
            ix1, ix2 = x1 + jl, x2 - jl
            msp.add_lwpolyline([(x1, sy1), (ix1, sy1), (ix1, sy2), (x1, sy2)], close=True, dxfattribs={"layer": layer})
            msp.add_lwpolyline([(ix2, sy1), (x2, sy1), (x2, sy2), (ix2, sy2)], close=True, dxfattribs={"layer": layer})
            msp.add_lwpolyline([(ix1, sy1), (ix2, sy1), (ix2, sy2), (ix1, sy2)], close=True, dxfattribs={"layer": layer})
            step = st / 3.0
            msp.add_line((ix1, sy1 + step), (ix2, sy1 + step), dxfattribs={"layer": layer})
            msp.add_line((ix1, sy1 + 2.0 * step), (ix2, sy1 + 2.0 * step), dxfattribs={"layer": layer})
        else:
            st = min(sash_thick, x2 - x1)
            xm = 0.5 * (x1 + x2)
            sx1, sx2 = xm - 0.5 * st, xm + 0.5 * st
            jl = min(jamb_len, 0.25 * (y2 - y1))
            iy1, iy2 = y1 + jl, y2 - jl
            msp.add_lwpolyline([(sx1, y1), (sx2, y1), (sx2, iy1), (sx1, iy1)], close=True, dxfattribs={"layer": layer})
            msp.add_lwpolyline([(sx1, iy2), (sx2, iy2), (sx2, y2), (sx1, y2)], close=True, dxfattribs={"layer": layer})
            msp.add_lwpolyline([(sx1, iy1), (sx2, iy1), (sx2, iy2), (sx1, iy2)], close=True, dxfattribs={"layer": layer})
            step = st / 3.0
            msp.add_line((sx1 + step, iy1), (sx1 + step, iy2), dxfattribs={"layer": layer})
            msp.add_line((sx1 + 2.0 * step, iy1), (sx1 + 2.0 * step, iy2), dxfattribs={"layer": layer})
    else:
        msp.add_lwpolyline(
            [(x1, y1), (x2, y1), (x2, y2), (x1, y2)],
            close=True,
            dxfattribs={"layer": layer},
        )
        if orientation == "H":
            step = (y2 - y1) / 3.0
            msp.add_line((x1, y1 + step), (x2, y1 + step), dxfattribs={"layer": layer})
            msp.add_line((x1, y1 + 2.0 * step), (x2, y1 + 2.0 * step), dxfattribs={"layer": layer})
        else:
            step = (x2 - x1) / 3.0
            msp.add_line((x1 + step, y1), (x1 + step, y2), dxfattribs={"layer": layer})
            msp.add_line((x1 + 2.0 * step, y1), (x1 + 2.0 * step, y2), dxfattribs={"layer": layer})


def add_swing_door(
    msp,
    hinge: Tuple[float, float],
    width: float,
    closed_deg: float,
    open_deg: float,
    leaf_thick: float = 40.0,
    layer: str = "DOOR",
):
    """Draw hinged door leaf in open position plus 90-degree swing arc.

    closed_deg: angle (degrees) from hinge toward latch when closed.
    open_deg: angle (degrees) from hinge toward latch when open (typically closed_deg +- 90).
    """
    hx, hy = hinge
    rad_open = math.radians(open_deg)
    ux, uy = math.cos(rad_open), math.sin(rad_open)
    # Normal pointing toward closed side for door thickness
    diff = (closed_deg - open_deg + 180) % 360 - 180
    sign = 1.0 if diff >= 0 else -1.0
    nx, ny = -uy * sign, ux * sign
    p0 = (hx, hy)
    p1 = (hx + width * ux, hy + width * uy)
    p2 = (p1[0] + leaf_thick * nx, p1[1] + leaf_thick * ny)
    p3 = (hx + leaf_thick * nx, hy + leaf_thick * ny)
    msp.add_lwpolyline([p0, p1, p2, p3], close=True, dxfattribs={"layer": layer})

    a1 = closed_deg % 360
    a2 = open_deg % 360
    ccw = (a2 - a1) % 360
    if ccw <= 180:
        start_a, end_a = a1, a2
    else:
        start_a, end_a = a2, a1
    msp.add_arc(
        center=(hx, hy),
        radius=width,
        start_angle=start_a,
        end_angle=end_a,
        dxfattribs={"layer": layer},
    )


def add_sliding_door(
    msp,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    orientation: str = "H",
    panels: int = 2,
    layer: str = "DOOR",
):
    x1, x2 = min(x1, x2), max(x1, x2)
    y1, y2 = min(y1, y2), max(y1, y2)
    msp.add_lwpolyline(
        [(x1, y1), (x2, y1), (x2, y2), (x1, y2)],
        close=True,
        dxfattribs={"layer": layer},
    )
    if orientation == "H":
        ym = 0.5 * (y1 + y2)
        off = (y2 - y1) * 0.22
        pw = (x2 - x1) / panels
        for i in range(panels):
            sx1 = x1 + i * pw - (30 if i > 0 else 0)
            sx2 = x1 + (i + 1) * pw + (30 if i < panels - 1 else 0)
            yc = ym + (off if i % 2 == 0 else -off)
            msp.add_lwpolyline(
                [
                    (sx1, yc - 15),
                    (sx2, yc - 15),
                    (sx2, yc + 15),
                    (sx1, yc + 15),
                ],
                close=True,
                dxfattribs={"layer": layer},
            )
    else:
        xm = 0.5 * (x1 + x2)
        off = (x2 - x1) * 0.22
        ph = (y2 - y1) / panels
        for i in range(panels):
            sy1 = y1 + i * ph - (30 if i > 0 else 0)
            sy2 = y1 + (i + 1) * ph + (30 if i < panels - 1 else 0)
            xc = xm + (off if i % 2 == 0 else -off)
            msp.add_lwpolyline(
                [
                    (xc - 15, sy1),
                    (xc + 15, sy1),
                    (xc + 15, sy2),
                    (xc - 15, sy2),
                ],
                close=True,
                dxfattribs={"layer": layer},
            )


def add_curtain_wave(
    msp,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    amp: float = 45.0,
    waves: int = 8,
    layer: str = "FURNITURE",
):
    """Draw draped curtain wave polyline between p1 and p2."""
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    L = math.hypot(dx, dy)
    if L < 1e-3:
        return
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    pts = []
    steps = waves * 8
    for i in range(steps + 1):
        t = i / steps
        off = amp * math.sin(t * waves * 2.0 * math.pi)
        pts.append((x1 + t * dx + off * nx, y1 + t * dy + off * ny))
    msp.add_lwpolyline(pts, close=False, dxfattribs={"layer": layer})


# ---------------------------------------------------------------------------
# Furniture & Sanitary/Kitchen Fixtures
# ---------------------------------------------------------------------------


def add_cabinet_x(
    msp,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    layer: str = "FURNITURE",
    with_x: bool = True,
):
    x1, x2 = min(x1, x2), max(x1, x2)
    y1, y2 = min(y1, y2), max(y1, y2)
    msp.add_lwpolyline(
        [(x1, y1), (x2, y1), (x2, y2), (x1, y2)],
        close=True,
        dxfattribs={"layer": layer},
    )
    if with_x:
        msp.add_line((x1, y1), (x2, y2), dxfattribs={"layer": layer})
        msp.add_line((x1, y2), (x2, y1), dxfattribs={"layer": layer})


def add_wardrobe_bay(
    msp,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    orientation: str = "H",
    hangers: int = 7,
    layer: str = "FURNITURE",
):
    """Draw wardrobe cabinet box with central hanging rod and schematic clothes hangers."""
    x1, x2 = min(x1, x2), max(x1, x2)
    y1, y2 = min(y1, y2), max(y1, y2)
    msp.add_lwpolyline(
        [(x1, y1), (x2, y1), (x2, y2), (x1, y2)],
        close=True,
        dxfattribs={"layer": layer},
    )
    if orientation == "H":
        ym = 0.5 * (y1 + y2)
        h_span = (y2 - y1) * 0.34
        msp.add_line((x1 + 30, ym), (x2 - 30, ym), dxfattribs={"layer": layer})
        step = (x2 - x1) / (hangers + 1)
        for i in range(1, hangers + 1):
            hx = x1 + i * step
            tilt = (i % 3 - 1) * 18.0
            msp.add_lwpolyline(
                [(hx - 12, ym - h_span), (hx + tilt, ym), (hx + 12, ym + h_span)],
                close=False,
                dxfattribs={"layer": layer},
            )
    else:
        xm = 0.5 * (x1 + x2)
        w_span = (x2 - x1) * 0.34
        msp.add_line((xm, y1 + 30), (xm, y2 - 30), dxfattribs={"layer": layer})
        step = (y2 - y1) / (hangers + 1)
        for i in range(1, hangers + 1):
            hy = y1 + i * step
            tilt = (i % 3 - 1) * 18.0
            msp.add_lwpolyline(
                [(xm - w_span, hy - 12), (xm, hy + tilt), (xm + w_span, hy + 12)],
                close=False,
                dxfattribs={"layer": layer},
            )


def add_bed(
    msp,
    cx: float,
    top_y: float,
    width: float,
    length: float,
    head_dir: str = "N",
    layer: str = "FURNITURE",
):
    """Draw bed with headboard, 2 pillows, mattress, and folded duvet wave."""
    if head_dir == "N":
        x1, x2 = cx - width * 0.5, cx + width * 0.5
        y2 = top_y
        y1 = top_y - length
        # Outer frame
        msp.add_lwpolyline(
            [(x1, y1), (x2, y1), (x2, y2), (x1, y2)],
            close=True,
            dxfattribs={"layer": layer},
        )
        # Headboard
        hb = 100.0
        msp.add_lwpolyline(
            [(x1, y2 - hb), (x2, y2 - hb), (x2, y2), (x1, y2)],
            close=True,
            dxfattribs={"layer": layer},
        )
        # Pillows
        pw = width * 0.36
        ph = 320.0
        py2 = y2 - hb - 60.0
        py1 = py2 - ph
        for side in (-1, 1):
            pcx = cx + side * width * 0.23
            msp.add_lwpolyline(
                [
                    (pcx - pw * 0.5, py1),
                    (pcx + pw * 0.5, py1),
                    (pcx + pw * 0.5, py2),
                    (pcx - pw * 0.5, py2),
                ],
                close=True,
                dxfattribs={"layer": layer},
            )
        # Duvet fold line
        fold_y = py1 - 180.0
        msp.add_lwpolyline(
            [
                (x1, fold_y),
                (x1 + width * 0.35, fold_y - 45),
                (x2 - width * 0.25, fold_y + 25),
                (x2, fold_y - 30),
            ],
            close=False,
            dxfattribs={"layer": layer},
        )


def add_nightstand_with_lamp(
    msp,
    cx: float,
    cy: float,
    w: float = 480.0,
    d: float = 450.0,
    lamp_r: float = 150.0,
    layer: str = "FURNITURE",
):
    msp.add_lwpolyline(
        [(cx - w / 2, cy - d / 2), (cx + w / 2, cy - d / 2),
         (cx + w / 2, cy + d / 2), (cx - w / 2, cy + d / 2)],
        close=True,
        dxfattribs={"layer": layer},
    )
    msp.add_circle((cx, cy), radius=lamp_r, dxfattribs={"layer": layer})
    msp.add_circle((cx, cy), radius=lamp_r * 0.28, dxfattribs={"layer": layer})


def add_round_table(
    msp, cx: float, cy: float, radius: float, layer: str = "FURNITURE", dashed: bool = False
):
    attribs = {"layer": layer}
    if dashed:
        attribs["linetype"] = "DASHED"
    msp.add_circle((cx, cy), radius=radius, dxfattribs=attribs)


def add_armchair(
    msp,
    cx: float,
    cy: float,
    w: float = 720.0,
    d: float = 720.0,
    rot_deg: float = 0.0,
    layer: str = "FURNITURE",
):
    pts = [
        (-w / 2, -d / 2),
        (w / 2, -d / 2),
        (w / 2, d / 2),
        (-w / 2, d / 2),
    ]
    inner = [
        (-w * 0.36, -d * 0.35),
        (w * 0.36, -d * 0.35),
        (w * 0.36, d * 0.28),
        (-w * 0.36, d * 0.28),
    ]
    rad = math.radians(rot_deg)
    c, s = math.cos(rad), math.sin(rad)

    def xform(p):
        return (cx + p[0] * c - p[1] * s, cy + p[0] * s + p[1] * c)

    msp.add_lwpolyline([xform(p) for p in pts], close=True, dxfattribs={"layer": layer})
    msp.add_lwpolyline([xform(p) for p in inner], close=True, dxfattribs={"layer": layer})


def add_dining_chair(
    msp, cx: float, cy: float, w: float = 460.0, d: float = 440.0, face: str = "S", layer: str = "FURNITURE"
):
    x1, x2 = cx - w / 2, cx + w / 2
    y1, y2 = cy - d / 2, cy + d / 2
    msp.add_lwpolyline([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], close=True, dxfattribs={"layer": layer})
    back = 65.0
    if face == "S":
        msp.add_line((x1, y2 - back), (x2, y2 - back), dxfattribs={"layer": layer})
    elif face == "N":
        msp.add_line((x1, y1 + back), (x2, y1 + back), dxfattribs={"layer": layer})


def add_bathtub(
    msp, x1: float, y1: float, x2: float, y2: float, layer: str = "FIXTURE"
):
    x1, x2 = min(x1, x2), max(x1, x2)
    y1, y2 = min(y1, y2), max(y1, y2)
    msp.add_lwpolyline([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], close=True, dxfattribs={"layer": layer})
    # Rounded inner basin
    pad = 90.0
    ix1, iy1, ix2, iy2 = x1 + pad, y1 + pad, x2 - pad, y2 - pad
    r = min((iy2 - iy1) * 0.45, 230.0)
    pts = [
        (ix1 + r, iy1),
        (ix2 - r, iy1),
        (ix2, iy1 + r),
        (ix2, iy2 - r),
        (ix2 - r, iy2),
        (ix1 + r, iy2),
        (ix1, iy2 - r),
        (ix1, iy1 + r),
    ]
    msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})
    msp.add_circle((0.5 * (ix1 + ix2), iy2 - 80.0), radius=24.0, dxfattribs={"layer": layer})


def add_toilet(
    msp,
    cx: float,
    cy: float,
    face: str = "W",
    bowl_w: float = 380.0,
    bowl_l: float = 540.0,
    layer: str = "FIXTURE",
):
    """Draw wall-hung or floor-mounted toilet bowl."""
    if face == "W":
        # Mounted on east wall, facing west
        pts = [
            (cx, cy - bowl_w / 2),
            (cx - bowl_l * 0.72, cy - bowl_w / 2),
            (cx - bowl_l, cy - bowl_w * 0.28),
            (cx - bowl_l, cy + bowl_w * 0.28),
            (cx - bowl_l * 0.72, cy + bowl_w / 2),
            (cx, cy + bowl_w / 2),
        ]
        msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})
        msp.add_circle((cx - bowl_l * 0.52, cy), radius=bowl_w * 0.30, dxfattribs={"layer": layer})
    elif face == "S":
        # Mounted on north wall, facing south
        pts = [
            (cx - bowl_w / 2, cy),
            (cx - bowl_w / 2, cy - bowl_l * 0.72),
            (cx - bowl_w * 0.28, cy - bowl_l),
            (cx + bowl_w * 0.28, cy - bowl_l),
            (cx + bowl_w / 2, cy - bowl_l * 0.72),
            (cx + bowl_w / 2, cy),
        ]
        msp.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})
        msp.add_circle((cx, cy - bowl_l * 0.52), radius=bowl_w * 0.30, dxfattribs={"layer": layer})


def add_vanity_sink(
    msp,
    cx: float,
    cy: float,
    w: float = 420.0,
    h: float = 620.0,
    faucet_side: str = "W",
    layer: str = "FIXTURE",
):
    x1, x2 = cx - w / 2, cx + w / 2
    y1, y2 = cy - h / 2, cy + h / 2
    msp.add_lwpolyline([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], close=True, dxfattribs={"layer": layer})
    msp.add_lwpolyline(
        [(x1 + 45, y1 + 45), (x2 - 45, y1 + 45), (x2 - 45, y2 - 45), (x1 + 45, y2 - 45)],
        close=True,
        dxfattribs={"layer": layer},
    )
    msp.add_circle((cx, cy), radius=24.0, dxfattribs={"layer": layer})
    if faucet_side == "W":
        msp.add_line((x1 + 15, cy), (x1 + 85, cy), dxfattribs={"layer": layer})
    elif faucet_side == "N":
        msp.add_line((cx, y2 - 15), (cx, y2 - 85), dxfattribs={"layer": layer})


def add_cooktop_2burner(
    msp, cx: float, cy: float, w: float = 740.0, d: float = 420.0, layer: str = "FIXTURE"
):
    x1, x2 = cx - w / 2, cx + w / 2
    y1, y2 = cy - d / 2, cy + d / 2
    msp.add_lwpolyline([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], close=True, dxfattribs={"layer": layer})
    for bx in (cx - w * 0.24, cx + w * 0.24):
        msp.add_circle((bx, cy), radius=105.0, dxfattribs={"layer": layer})
        msp.add_circle((bx, cy), radius=42.0, dxfattribs={"layer": layer})
        for ang in (45, 135, 225, 315):
            r = math.radians(ang)
            msp.add_line(
                (bx + 55 * math.cos(r), cy + 55 * math.sin(r)),
                (bx + 120 * math.cos(r), cy + 120 * math.sin(r)),
                dxfattribs={"layer": layer},
            )


def add_kitchen_sink(
    msp, x1: float, y1: float, x2: float, y2: float, faucet_side: str = "E", layer: str = "FIXTURE"
):
    x1, x2 = min(x1, x2), max(x1, x2)
    y1, y2 = min(y1, y2), max(y1, y2)
    msp.add_lwpolyline([(x1, y1), (x2, y1), (x2, y2), (x1, y2)], close=True, dxfattribs={"layer": layer})
    msp.add_lwpolyline(
        [(x1 + 35, y1 + 35), (x2 - 35, y1 + 35), (x2 - 35, y2 - 35), (x1 + 35, y2 - 35)],
        close=True,
        dxfattribs={"layer": layer},
    )
    cx, cy = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
    msp.add_circle((cx, cy), radius=26.0, dxfattribs={"layer": layer})
    if faucet_side == "E":
        msp.add_circle((x2 - 20, cy), radius=22.0, dxfattribs={"layer": layer})
        msp.add_line((x2 - 20, cy), (cx + 20, cy), dxfattribs={"layer": layer})


# ---------------------------------------------------------------------------
# Elevation Material & Annotation Primitives
# ---------------------------------------------------------------------------


def add_elevation_mark(
    msp,
    x: float,
    y: float,
    label: str,
    side: str = "left",
    layer: str = "SYMBOL",
    text_h: float = 82.0,
):
    """Draw half-filled architectural elevation datum triangle & label."""
    tri_h = 85.0
    tri_w = 75.0
    if side == "left":
        # Tip at (x, y), triangle pointing down-right or standard datum
        msp.add_line((x - 160, y), (x + 120, y), dxfattribs={"layer": layer})
        msp.add_lwpolyline(
            [(x, y), (x - tri_w, y + tri_h), (x + tri_w, y + tri_h)],
            close=True,
            dxfattribs={"layer": layer},
        )
        msp.add_solid(
            [(x, y), (x, y + tri_h), (x + tri_w, y + tri_h)],
            dxfattribs={"layer": layer},
        )
        add_text(
            msp,
            label,
            (x - 180, y + 35),
            height=text_h,
            layer="TEXT",
            align=TextEntityAlignment.BOTTOM_RIGHT,
        )
    else:
        msp.add_line((x - 120, y), (x + 160, y), dxfattribs={"layer": layer})
        msp.add_lwpolyline(
            [(x, y), (x - tri_w, y + tri_h), (x + tri_w, y + tri_h)],
            close=True,
            dxfattribs={"layer": layer},
        )
        msp.add_solid(
            [(x, y), (x, y + tri_h), (x + tri_w, y + tri_h)],
            dxfattribs={"layer": layer},
        )
        add_text(
            msp,
            label,
            (x + 180, y + 35),
            height=text_h,
            layer="TEXT",
            align=TextEntityAlignment.BOTTOM_LEFT,
        )


def add_callout_leader(
    msp,
    target: Tuple[float, float],
    knee: Tuple[float, float],
    text: str,
    text_right: bool = True,
    text_h: float = 78.0,
    tail_len: float = 280.0,
    layer: str = "ANNO_LEADER",
):
    """Draw multi-segment CAD callout leader with horizontal shelf and crisp text."""
    tx, ty = target
    kx, ky = knee
    ex = kx + tail_len if text_right else kx - tail_len
    msp.add_lwpolyline([(tx, ty), (kx, ky), (ex, ky)], close=False, dxfattribs={"layer": layer})
    msp.add_circle((tx, ty), radius=10.0, dxfattribs={"layer": layer})
    align = TextEntityAlignment.MIDDLE_LEFT if text_right else TextEntityAlignment.MIDDLE_RIGHT
    gap = 25.0 if text_right else -25.0
    add_text(msp, text, (ex + gap, ky), height=text_h, layer="TEXT", align=align)


def add_index_bubble(
    msp,
    cx: float,
    cy: float,
    top_label: str,
    bot_label: str,
    radius: float = 160.0,
    layer: str = "SYMBOL",
):
    msp.add_circle((cx, cy), radius=radius, dxfattribs={"layer": layer})
    msp.add_line((cx - radius, cy), (cx + radius, cy), dxfattribs={"layer": layer})
    add_text(msp, top_label, (cx, cy + radius * 0.42), height=radius * 0.55, layer="TEXT")
    add_text(msp, bot_label, (cx, cy - radius * 0.45), height=radius * 0.50, layer="TEXT")


def add_wood_grain_panel(
    msp,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    pitch: float = 38.0,
    amp: float = 14.0,
    freq: float = 0.0065,
    layer: str = "ELEV_HATCH",
):
    """Draw procedural sinusoidal vertical wood grain clipped neatly inside rectangle."""
    x1, x2 = min(x1, x2), max(x1, x2)
    y1, y2 = min(y1, y2), max(y1, y2)
    w = x2 - x1
    h = y2 - y1
    if w <= 5 or h <= 5:
        return
    n_lines = max(2, int(w / pitch))
    dx = w / (n_lines + 0.5)
    n_seg = max(10, int(h / 45.0))
    for i in range(n_lines):
        bx = x1 + (i + 0.5) * dx
        phase = i * 1.15
        pts = []
        for j in range(n_seg + 1):
            y = y1 + (h * j) / n_seg
            x = bx + amp * math.sin(y * freq + phase) + (amp * 0.35) * math.sin(y * freq * 2.3 + phase * 1.7)
            x = max(x1 + 2.0, min(x2 - 2.0, x))
            pts.append((x, y))
        msp.add_lwpolyline(pts, close=False, dxfattribs={"layer": layer, "color": 8})


def add_stone_vein_panel(
    msp,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    layer: str = "ELEV_HATCH",
):
    """Draw procedural sintered-stone / marble vein pattern clipped inside rectangle."""
    x1, x2 = min(x1, x2), max(x1, x2)
    y1, y2 = min(y1, y2), max(y1, y2)
    w = x2 - x1
    h = y2 - y1
    # Normalized organic marble vein polylines (0..1 space)
    veins = [
        [(0.02, 0.78), (0.18, 0.68), (0.31, 0.74), (0.48, 0.55), (0.65, 0.60), (0.82, 0.42), (0.98, 0.48)],
        [(0.31, 0.74), (0.40, 0.85), (0.55, 0.92), (0.72, 0.97)],
        [(0.48, 0.55), (0.44, 0.38), (0.58, 0.25), (0.74, 0.14), (0.92, 0.04)],
        [(0.04, 0.32), (0.20, 0.40), (0.36, 0.34), (0.44, 0.38)],
        [(0.15, 0.06), (0.28, 0.18), (0.42, 0.12), (0.58, 0.25)],
        [(0.65, 0.60), (0.78, 0.76), (0.95, 0.82)],
        [(0.22, 0.95), (0.35, 0.88), (0.40, 0.85)],
    ]
    for v in veins:
        pts = [(x1 + px * w, y1 + py * h) for px, py in v]
        msp.add_lwpolyline(pts, close=False, dxfattribs={"layer": layer, "color": 8})


def add_cabinet_swing_lines(
    msp,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    hinge: str = "L",
    layer: str = "ELEV_DETAIL",
):
    """Draw thin V-shaped cabinet swing indicator lines on an elevation door."""
    x1, x2 = min(x1, x2), max(x1, x2)
    y1, y2 = min(y1, y2), max(y1, y2)
    ym = 0.5 * (y1 + y2)
    xm = 0.5 * (x1 + x2)
    if hinge == "L":
        msp.add_line((x2, y1), (x1, ym), dxfattribs={"layer": layer, "color": 8})
        msp.add_line((x1, ym), (x2, y2), dxfattribs={"layer": layer, "color": 8})
    elif hinge == "R":
        msp.add_line((x1, y1), (x2, ym), dxfattribs={"layer": layer, "color": 8})
        msp.add_line((x2, ym), (x1, y2), dxfattribs={"layer": layer, "color": 8})
    elif hinge == "T":
        msp.add_line((x1, y2), (xm, y1), dxfattribs={"layer": layer, "color": 8})
        msp.add_line((xm, y1), (x2, y2), dxfattribs={"layer": layer, "color": 8})
    elif hinge == "B":
        msp.add_line((x1, y1), (xm, y2), dxfattribs={"layer": layer, "color": 8})
        msp.add_line((xm, y2), (x2, y1), dxfattribs={"layer": layer, "color": 8})


def add_recessed_downlight(
    msp, cx: float, cy: float, w: float = 95.0, h: float = 55.0, layer: str = "ELEV_DETAIL"
):
    msp.add_lwpolyline(
        [(cx - w / 2, cy), (cx + w / 2, cy), (cx + w * 0.35, cy + h), (cx - w * 0.35, cy + h)],
        close=True,
        dxfattribs={"layer": layer},
    )
    msp.add_circle((cx, cy + h * 0.38), radius=w * 0.16, dxfattribs={"layer": layer})


def add_socket_symbol(
    msp, cx: float, cy: float, size: float = 86.0, layer: str = "ELEV_DETAIL"
):
    hs = size * 0.5
    msp.add_lwpolyline(
        [(cx - hs, cy - hs), (cx + hs, cy - hs), (cx + hs, cy + hs), (cx - hs, cy + hs)],
        close=True,
        dxfattribs={"layer": layer},
    )
    msp.add_lwpolyline(
        [
            (cx - hs * 0.55, cy - hs * 0.55),
            (cx + hs * 0.55, cy - hs * 0.55),
            (cx + hs * 0.55, cy + hs * 0.55),
            (cx - hs * 0.55, cy + hs * 0.55),
        ],
        close=True,
        dxfattribs={"layer": layer},
    )


# ---------------------------------------------------------------------------
# A3 Frame, Title Block & AutoCAD Layout / Plot Pipeline
# ---------------------------------------------------------------------------


def draw_a3_frame_minimal(
    msp,
    frame_bounds: Tuple[float, float, float, float],
    title: str,
    scale_str: str = "SCALE:1:60 (A3)    UNIT:MM",
    scale: int = 60,
):
    """Draw clean A3 landscape border + bottom-right double-underlined title block."""
    fx1, fy1, fx2, fy2 = frame_bounds
    msp.add_lwpolyline(
        [(fx1, fy1), (fx2, fy1), (fx2, fy2), (fx1, fy2)],
        close=True,
        dxfattribs={"layer": "FRAME_OUTER"},
    )
    inset = 7.0 * scale  # 7 mm on paper
    bx1, by1, bx2, by2 = fx1 + inset, fy1 + inset, fx2 - inset, fy2 - inset
    msp.add_lwpolyline(
        [(bx1, by1), (bx2, by1), (bx2, by2), (bx1, by2)],
        close=True,
        dxfattribs={"layer": "FRAME"},
    )

    # Bottom-right title placement matching reference PDFs (auto-fit long titles)
    if len(title) >= 8:
        title_h = 4.9 * scale
        title_w = max(54.0, len(title) * 5.6) * scale
        title_cx = bx2 - (title_w * 0.56 + 4.0 * scale)
    else:
        title_h = 6.2 * scale
        title_w = 54.0 * scale
        title_cx = bx2 - 36.0 * scale
    title_y = by1 + 11.5 * scale
    add_text(
        msp,
        title,
        (title_cx, title_y),
        height=title_h,
        style="CN_TITLE",
        layer="TEXT",
        align=TextEntityAlignment.MIDDLE_CENTER,
    )
    ul_x1 = title_cx - title_w * 0.52
    ul_x2 = title_cx + title_w * 0.52
    ul_y1 = by1 + 6.2 * scale
    ul_y2 = by1 + 5.2 * scale
    msp.add_line((ul_x1, ul_y1), (ul_x2, ul_y1), dxfattribs={"layer": "FRAME"})
    msp.add_line((ul_x1, ul_y2), (ul_x2, ul_y2), dxfattribs={"layer": "FRAME"})
    add_text(
        msp,
        scale_str,
        (title_cx, by1 + 2.5 * scale),
        height=2.6 * scale,
        style="EN_STD",
        layer="TEXT",
        align=TextEntityAlignment.MIDDLE_CENTER,
    )


def configure_a3_layout(
    doc: ezdxf.document.Drawing,
    layout_name: str,
    frame_bounds: Tuple[float, float, float, float],
    replace_layout1: bool = True,
):
    """Create or configure an A3 landscape Paper Space layout centered on frame_bounds."""
    fx1, fy1, fx2, fy2 = frame_bounds
    if replace_layout1 and "Layout1" in doc.layouts:
        doc.layouts.rename("Layout1", layout_name)
        layout = doc.layouts.get(layout_name)
    elif layout_name in doc.layouts:
        layout = doc.layouts.get(layout_name)
    else:
        layout = doc.layouts.new(layout_name)

    layout.page_setup(size=(420, 297), margins=(0, 0, 0, 0), units="mm")
    vcx = 0.5 * (fx1 + fx2)
    vcy = 0.5 * (fy1 + fy2)
    vh = fy2 - fy1
    layout.add_viewport(
        center=(210.0, 148.5),
        size=(420.0, 297.0),
        view_center_point=(vcx, vcy),
        view_height=vh,
    )
    return layout


def run_autocad_convert_and_plot(
    dxf_path: Path,
    dwg_out: Path | None = None,
    pdf_out: Path | None = None,
    layout_names: Sequence[str] | None = None,
    ctb: str = "acad.ctb",
    scratch_dir: Path = DEFAULT_SCRATCH_ACAD,
) -> list[Path]:
    """Stage DXF to ASCII temp folder, convert to native DWG & plot A3 PDF(s) via accoreconsole.exe."""
    if not ACCORECONSOLE.exists():
        raise FileNotFoundError(f"AutoCAD accoreconsole.exe not found: {ACCORECONSOLE}")

    scratch_dir.mkdir(parents=True, exist_ok=True)
    stem = "job_work"
    tmp_dxf = scratch_dir / f"{stem}.dxf"
    tmp_dwg = scratch_dir / f"{stem}.dwg"
    tmp_scr = scratch_dir / f"{stem}.scr"

    for old in scratch_dir.glob(f"{stem}*"):
        old.unlink()

    shutil.copy2(dxf_path, tmp_dxf)

    lines = [
        "_FILEDIA",
        "0",
        "_CMDDIA",
        "0",
    ]

    plotted_pdfs: list[tuple[str, Path]] = []
    if pdf_out is not None:
        if not layout_names:
            doc = ezdxf.readfile(dxf_path)
            layout_names = [l.name for l in doc.layouts if l.name != "Model"]
        for idx, lname in enumerate(layout_names):
            out_p = scratch_dir / f"{stem}_{idx}.pdf"
            plotted_pdfs.append((lname, out_p))
            lines.extend(
                [
                    "_-LAYOUT",
                    "_S",
                    lname,
                    "_-PLOT",
                    "_Y",
                    lname,
                    "DWG To PDF.pc3",
                    "ISO_full_bleed_A3_(420.00_x_297.00_MM)",
                    "_M",
                    "_L",
                    "_N",
                    "_L",
                    "1:1",
                    "0,0",
                    "_Y",
                    ctb,
                    "_Y",
                    "_N",
                    "_N",
                    "_N",
                    str(out_p),
                    "_N",
                    "_Y",
                ]
            )

    lines.extend(["_TILEMODE", "1", "_ZOOM", "_E"])
    if dwg_out is not None:
        lines.extend(["_SAVEAS", "2018", str(tmp_dwg)])

    lines.append("_QUIT")
    # UTF-8 with BOM ensures AutoCAD 2023 accoreconsole reads cleanly
    tmp_scr.write_text("\n".join(lines) + "\n", encoding="utf-8-sig")

    proc = subprocess.Popen(
        [str(ACCORECONSOLE), "/i", str(tmp_dxf), "/s", str(tmp_scr)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    try:
        out_b, err_b = proc.communicate(timeout=90)
    except subprocess.TimeoutExpired:
        proc.kill()
        out_b, err_b = proc.communicate()
    stdout_txt = out_b.decode("utf-16-le", errors="replace") if out_b else ""
    stderr_txt = err_b.decode("utf-8", errors="replace") if err_b else ""

    if dwg_out is not None:
        if not tmp_dwg.exists():
            raise RuntimeError(
                f"AutoCAD failed to save DWG.\nSTDOUT:\n{stdout_txt[-2000:]}\nSTDERR:\n{stderr_txt}"
            )
        dwg_out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(tmp_dwg, dwg_out)

    created_pdfs: list[Path] = []
    if pdf_out is not None:
        missing = [p for _, p in plotted_pdfs if not p.exists()]
        if missing:
            raise RuntimeError(
                f"AutoCAD failed to plot PDF(s): {missing}\nSTDOUT:\n{stdout_txt[-2000:]}\nSTDERR:\n{stderr_txt}"
            )
        pdf_out.parent.mkdir(parents=True, exist_ok=True)
        if len(plotted_pdfs) == 1:
            shutil.copy2(plotted_pdfs[0][1], pdf_out)
        else:
            import fitz

            merged = fitz.open()
            for _, p in plotted_pdfs:
                sub = fitz.open(p)
                merged.insert_pdf(sub)
                sub.close()
            merged.save(pdf_out)
            merged.close()
        created_pdfs.append(pdf_out)

    return created_pdfs


def render_pdf_pages(pdf_path: Path, out_dir: Path, prefix: str = "", dpi: int = 200) -> list[Path]:
    """Render every page of a vector PDF to PNG for visual inspection."""
    import fitz

    out_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(pdf_path)
    out_paths = []
    for i, page in enumerate(doc):
        pix = page.get_pixmap(dpi=dpi)
        name = f"{prefix}page_{i + 1:02d}.png" if len(doc) > 1 else f"{prefix or pdf_path.stem}.png"
        p = out_dir / name
        pix.save(p)
        out_paths.append(p)
    doc.close()
    return out_paths
