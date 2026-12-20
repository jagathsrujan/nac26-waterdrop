"""Shop-approved Rev C manufacturing exporter and independent validator.

Generates ALL production files strictly from native Rev C FreeCAD solids
(aircraft/config_revc.json -> Airframe.FCStd, Payload.FCStd, jigs.py) into
shop_revc/, completely separate from archival build-kit/ and review_dxf/:
  - shop_revc/laser/*.dxf              (DXF R12, mm, inner holes BEFORE outers,
                                        ENGRAVE labels + grain arrows, SHEET border)
  - shop_revc/laser/kerf_coupons/*.dxf (balsa 1.5 mm + birch 1.5 mm kerf/fit coupons)
  - shop_revc/laser/cut_list_revc.md
  - shop_revc/print/airframe/*.stl     (PETG airframe parts + rub plates + motor wedge)
  - shop_revc/print/reservoir/*.stl    (PETG reservoir parts + 0.2/0.4 shims + funnel)
  - shop_revc/print/jigs/*.stl         (PLA assembly jigs + jig base + PIN-6x11)
  - shop_revc/SHOP_AUDIT.json          (complete Shapely DXF + Mesh STL audit)

Run with FreeCAD Python:
  D=/Applications/FreeCAD.app/Contents/Resources
  PYTHONPATH="$D/lib" "$D/bin/python" aircraft/freecad/shop_export.py
"""
from __future__ import annotations

import FreeCAD as App
import Mesh
import MeshPart
import Part

import json
import math
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FC_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "aircraft" / "lib"))
sys.path.insert(0, str(FC_DIR))

import paths
paths.setup()

import airframe
import jigs
import laser
import payload
from revc_config import CFG

V = App.Vector
SHOP = ROOT / "shop_revc"
LASER_DIR = SHOP / "laser"
KERF_DIR = LASER_DIR / "kerf_coupons"
PRINT_AIR = SHOP / "print" / "airframe"
PRINT_RES = SHOP / "print" / "reservoir"
PRINT_JIG = SHOP / "print" / "jigs"

BED_MM = 256.0  # Bambu P1S build volume


def _extract_profile(p: dict) -> list[dict]:
    """Extract exact outer/inner 2D cut loops from a native FreeCAD flat plate."""
    shape = airframe.local_shape(dict(p, pockets=[])).removeSplitter()
    if len(shape.Solids) != 1 or not shape.isValid():
        raise ValueError(f"Invalid flat solid: {p['name']}")
    z = shape.BoundBox.ZMin
    faces = [f for f in shape.Faces if abs(f.BoundBox.ZMax - z) < 1e-4]
    if len(faces) != 1:
        raise ValueError(f"Expected 1 bottom face for {p['name']}, got {len(faces)}")
    face = faces[0]
    loops = []
    for wire in face.Wires:
        pts = wire.discretize(Deflection=0.015)
        if (pts[-1] - pts[0]).Length > 1e-4:
            raise ValueError(f"Open wire in {p['name']}")
        xy = []
        for q in pts[:-1]:
            pt = (round(q.x, 4), round(q.y, 4))
            if not xy or math.hypot(pt[0] - xy[-1][0], pt[1] - xy[-1][1]) > 1e-4:
                xy.append(pt)
        if len(xy) >= 2 and math.hypot(xy[0][0] - xy[-1][0], xy[0][1] - xy[-1][1]) < 1e-4:
            xy.pop()
        if len(xy) < 3:
            raise ValueError(f"Degenerate loop in {p['name']}")
        loops.append(dict(outer=wire.isSame(face.OuterWire), pts=xy))
    area = sum(
        (1 if lp["outer"] else -1)
        * abs(sum(a * d - b * c for (a, b), (c, d) in zip(lp["pts"], lp["pts"][1:] + lp["pts"][:1])))
        / 2.0
        for lp in loops
    )
    if abs(area - face.Area) > max(0.5, face.Area * 0.004):
        raise ValueError(f"Loop area mismatch for {p['name']}: {area:.3f} vs {face.Area:.3f}")
    return loops


def _grain_arrow_strokes(w: float, h: float) -> list[list[tuple[float, float]]]:
    """Return open polylines for a clean horizontal grain arrow along +X (sheet 300 mm axis)."""
    alen = min(14.0, max(5.0, w * 0.25))
    if w < 10.0 or h < 6.0:
        return []
    cx, cy = w * 0.5, min(h * 0.22, 4.0)
    x0, x1 = cx - alen / 2.0, cx + alen / 2.0
    ah = min(1.8, h * 0.14)
    return [
        [(x0, cy), (x1, cy)],
        [(x1 - ah, cy + ah * 0.7), (x1, cy), (x1 - ah, cy - ah * 0.7)],
    ]


def export_laser_sheets() -> tuple[list[str], list[dict], dict]:
    """Generate shop_revc/laser/*.dxf with internal cuts BEFORE outer perimeters & grain arrows."""
    LASER_DIR.mkdir(parents=True, exist_ok=True)
    for f in LASER_DIR.glob("*.dxf"):
        f.unlink()

    parts_list = laser.laser_parts()
    laser.LOOPS.clear()
    for p in parts_list:
        laser.LOOPS[p["name"]] = _extract_profile(p)

    # Group by (mat, t) and nest using laser.py's MaxRects packer
    groups: dict[tuple[str, float], list[dict]] = {}
    for p in parts_list:
        groups.setdefault((p["mat"], round(p["t"], 2)), []).append(p)

    report = []
    sheets_out = []
    part_lookup = {p["name"]: p for p in parts_list}

    for (mat, t), parts in sorted(groups.items()):
        kind = "balsa" if mat.startswith("balsa") else "ply"
        SW, SH = laser.SHEETS[kind]
        items = []
        for p in parts:
            ga = laser.grain_axis(p["name"], p) if (kind == "balsa" or p.get("grain")) else None
            opts = [0, 1] if ga is None else ([0] if ga == "u" else [1])
            best = None
            for rot in opts:
                geo, (w, h) = laser.transform(p, rot)
                if w <= SW - 2 * laser.MARGIN and h <= SH - 2 * laser.MARGIN:
                    if best is None or h < best[2]:
                        best = (geo, w, h, rot)
            if best is None:
                raise RuntimeError(f"DOES NOT FIT: {p['name']} ({mat} {t} mm)")
            items.append((p["name"], *best))

        sheets = laser.pack(items, SW, SH)
        tag = f"{laser.LASER_MATS[mat].replace(' ', '-')}_{t:g}mm"
        for k, sh in enumerate(sheets):
            dx = laser.DXF()
            dx.poly([(0, 0), (SW, 0), (SW, SH), (0, SH)], "SHEET")
            # Sheet header annotation on ENGRAVE (non-cut) inside top margin
            fn = f"RevC_{tag}_sheet{k + 1:02d}.dxf"
            for name, geo, x, y, rot in sh["parts"]:
                mv = lambda q: (q[0] + x, q[1] + y)
                # CRITICAL SHOP ORDER: Internal holes/cutouts FIRST, outer perimeter LAST
                for q in geo["polys"]:
                    dx.poly([mv(c) for c in q], "CUT")
                for cx, cy, r in geo["circles"]:
                    dx.circle(cx + x, cy + y, r, "CUT")
                dx.poly([mv(q) for q in geo["outline"]], "CUT")
                # Part labels + grain arrow along sheet X axis (300 mm grain axis)
                for st in geo["text"]:
                    dx.poly([mv(c) for c in st], "ENGRAVE", closed=False)
                # Place grain arrow if part has defined grain axis
                pinfo = part_lookup[name]
                if kind == "balsa" or pinfo.get("grain"):
                    u0, u1, v0, v1 = (
                        min(c[0] for c in geo["outline"]),
                        max(c[0] for c in geo["outline"]),
                        min(c[1] for c in geo["outline"]),
                        max(c[1] for c in geo["outline"]),
                    )
                    for st in _grain_arrow_strokes(u1 - u0, v1 - v0):
                        dx.poly([mv(c) for c in st], "ENGRAVE", closed=False)

            dx.save(str(LASER_DIR / fn))
            sheets_out.append(
                dict(
                    file=fn,
                    material=laser.LASER_MATS[mat],
                    t=t,
                    sheet=[SW, SH],
                    parts=[
                        dict(
                            name=n,
                            x=round(x, 2),
                            y=round(y, 2),
                            rot90=bool(r),
                            grain_sheet_axis="X (300 mm)",
                            n_inner=len(g["polys"]),
                        )
                        for n, g, x, y, r in sh["parts"]
                    ],
                )
            )
        report.append(f"{laser.LASER_MATS[mat]:13s} {t:4.1f} mm: {len(items):3d} parts on {len(sheets)} sheet(s) of {SW:g} x {SH:g}")

    (LASER_DIR / "nesting_revc.json").write_text(json.dumps(sheets_out, indent=2) + "\n")

    # Write clean Rev C cut list
    lines = [
        "# Rev C Shop-Approved Laser Cut List",
        "",
        "Generated directly from native Rev C FreeCAD solids (`aircraft/freecad/shop_export.py`).",
        "Format: **DXF R12, millimetres (`$INSUNITS = 4`)**.",
        "- Layer `CUT` (red): through-cuts, **internal holes emitted BEFORE outer perimeter**.",
        "- Layer `ENGRAVE` (blue): single-stroke part IDs + grain direction arrows (`-->` along sheet X axis).",
        "- Layer `SHEET` (grey): sheet boundary — **DO NOT CUT**.",
        "",
        "**Stock:** `1.5 mm` local medium balsa (`100 × 300 mm`, grain along 300 mm X axis) and `1.5 mm` birch ply (`300 × 300 mm`, crossed face-grain layers pre-rotated). **No lite-ply.**",
        "",
        "## Summary",
        "",
        "| Material | Thickness | Parts | Sheets | Sheet Size (mm) |",
        "|---|---:|---:|---:|---|",
    ]
    mat_counts: dict[str, list] = {}
    for s in sheets_out:
        mat_counts.setdefault(s["material"], [0, 0, s["sheet"]])
        mat_counts[s["material"]][0] += len(s["parts"])
        mat_counts[s["material"]][1] += 1
    for m, (np_, ns_, sz) in mat_counts.items():
        lines.append(f"| {m} | 1.5 mm | {np_} | {ns_} | {sz[0]:.0f} × {sz[1]:.0f} |")
    lines += ["", "## Sheets", "", "| Sheet File | Material | Parts |", "|---|---|---|"]
    for s in sheets_out:
        lines.append(f"| `{s['file']}` | {s['material']} | {', '.join(p['name'] for p in s['parts'])} |")
    lines += [
        "",
        "## Strip & Sheet Stock (Cut by Hand to Length)",
        "",
        "| Part | Material | Section (mm) | Length / Span (mm) |",
        "|---|---|---|---:|",
    ]
    for n, m, sec, L in laser.strip_stock():
        lines.append(f"| {n} | {m} | {sec} | {L} |")
    (LASER_DIR / "cut_list_revc.md").write_text("\n".join(lines) + "\n")

    return report, sheets_out, laser.LOOPS


def export_kerf_coupons() -> list[dict]:
    """Generate 1.5 mm balsa and 1.5 mm birch kerf + scale + tab/slot test coupons."""
    KERF_DIR.mkdir(parents=True, exist_ok=True)
    coupons = []
    kerfs = [0.00, 0.05, 0.10, 0.15, 0.20]

    for mat_tag, label in [("balsa_1.5mm", "BALSA 1.5MM"), ("birch_1.5mm", "BIRCH 1.5MM")]:
        dx = laser.DXF()
        SW, SH = 140.0, 90.0
        dx.poly([(0, 0), (SW, 0), (SW, SH), (0, SH)], "SHEET")

        # 1. 100.0 x 20.0 mm caliper verification bar with 5 kerf-adjusted 1.50 mm x 8.00 mm slots
        x0, y0 = 10.0, 10.0
        # Internal slots FIRST
        for i, k in enumerate(kerfs):
            sx = x0 + 12.0 + i * 18.0
            sw = 8.0 - k
            sh = 1.50 - k
            cy = y0 + 10.0
            dx.poly([(sx, cy - sh / 2), (sx + sw, cy - sh / 2), (sx + sw, cy + sh / 2), (sx, cy + sh / 2)], "CUT")
            for st in laser.stroke_text(f"K{int(round(k*100)):02d}", sx + sw / 2, y0 + 4.0, 2.5):
                dx.poly(st, "ENGRAVE", closed=False)
        # Outer bar (exact 100.00 x 20.00 mm)
        dx.poly([(x0, y0), (x0 + 100.0, y0), (x0 + 100.0, y0 + 20.0), (x0, y0 + 20.0)], "CUT")
        for st in laser.stroke_text(f"100MM SCALE {label}", x0 + 50.0, y0 + 16.0, 2.8):
            dx.poly(st, "ENGRAVE", closed=False)
        for st in _grain_arrow_strokes(100.0, 20.0):
            dx.poly([(q[0] + x0, q[1] + y0) for q in st], "ENGRAVE", closed=False)

        # 2. Mating 8.00 mm nominal tab gauge strip (5 tabs, nominal 8.00 x 3.00 mm, plus S2B 3.0 x 6.0 leg test)
        tx0, ty0 = 10.0, 40.0
        # Test mortise slot for 3.0 mm double-ply bridge leg (S1B/S2B) + 4.5 mm triple-ply FS tab
        dx.poly([(tx0 + 15.0, ty0 + 8.0), (tx0 + 23.0, ty0 + 8.0), (tx0 + 23.0, ty0 + 11.0), (tx0 + 15.0, ty0 + 11.0)], "CUT")
        dx.poly([(tx0 + 35.0, ty0 + 7.25), (tx0 + 43.0, ty0 + 7.25), (tx0 + 43.0, ty0 + 11.75), (tx0 + 35.0, ty0 + 11.75)], "CUT")
        # Outer comb with two 8.0 mm x 4.5 mm tabs on top edge
        comb = [
            (tx0, ty0), (tx0 + 80.0, ty0), (tx0 + 80.0, ty0 + 18.0),
            (tx0 + 66.0, ty0 + 18.0), (tx0 + 66.0, ty0 + 22.5), (tx0 + 58.0, ty0 + 22.5), (tx0 + 58.0, ty0 + 18.0),
            (tx0 + 22.0, ty0 + 18.0), (tx0 + 22.0, ty0 + 22.5), (tx0 + 14.0, ty0 + 22.5), (tx0 + 14.0, ty0 + 18.0),
            (tx0, ty0 + 18.0),
        ]
        dx.poly(comb, "CUT")
        for st in laser.stroke_text("S2B-3MM", tx0 + 19.0, ty0 + 4.0, 2.2):
            dx.poly(st, "ENGRAVE", closed=False)
        for st in laser.stroke_text("FS-4.5MM", tx0 + 39.0, ty0 + 4.0, 2.2):
            dx.poly(st, "ENGRAVE", closed=False)
        for st in laser.stroke_text("8MM TABS", tx0 + 62.0, ty0 + 14.0, 2.4):
            dx.poly(st, "ENGRAVE", closed=False)

        # 3. 30 x 30 mm lamination glue-mass & adhesion coupon
        gx0, gy0 = 100.0, 40.0
        dx.poly([(gx0, gy0), (gx0 + 30.0, gy0), (gx0 + 30.0, gy0 + 30.0), (gx0, gy0 + 30.0)], "CUT")
        for st in laser.stroke_text("30X30", gx0 + 15.0, gy0 + 15.0, 3.0):
            dx.poly(st, "ENGRAVE", closed=False)

        fn = f"kerf_coupon_{mat_tag}.dxf"
        dx.save(str(KERF_DIR / fn))
        coupons.append(dict(file=fn, material=label, kerfs_mm=kerfs, sheet_mm=[SW, SH]))

    return coupons


def _build_extra_print_solids() -> dict[str, tuple[Part.Shape, str, str, str]]:
    """Build procedural native solids for print accessories not inside flight FCStd trees."""
    pl = CFG["payload"]
    extras = {}

    # 1. P7s-SHIM-02 and P7s-SHIM-04 (Ø32 mm flat gasket shims for tuning positive squeeze)
    for tag, thk in [("P7s-SHIM-02", 0.20), ("P7s-SHIM-04", 0.40)]:
        s = Part.makeCylinder(pl["fgk_d_mm"] / 2.0, thk, V(0, 0, 0))
        extras[tag] = (s, "reservoir", "PETG", "Flat on bed (100% infill, 0.1 mm layer)")

    # 2. P15-FILL-FUNNEL (ground-only fill funnel matching Rev C Ø11.8 mm fill bore)
    # Spout OD 9.0 mm (ID 6.6 mm, 1.2 mm wall) fits cleanly into Ø11.8 mm bore with 1.4 mm air-bleed annulus!
    spout_r_out, spout_r_in, spout_h = 4.5, 3.3, 25.0
    cone_r_out, cone_h, wall = 35.0, 45.0, 1.4
    cone_r_in = cone_r_out - wall
    outer = Part.makeCylinder(spout_r_out, spout_h, V(0, 0, 0)).fuse(
        Part.makeCone(spout_r_out, cone_r_out, cone_h, V(0, 0, spout_h))
    )
    inner = Part.makeCylinder(spout_r_in, spout_h + 2.0, V(0, 0, -1.0)).fuse(
        Part.makeCone(spout_r_in, cone_r_in, cone_h + 1.0, V(0, 0, spout_h))
    )
    funnel = outer.cut(inner).removeSplitter()
    extras["P15-FILL-FUNNEL"] = (funnel, "reservoir", "PLA/PETG", "Rim down on bed (3 walls, 0% infill, ground-only)")

    # 3. RUB-PLATE-LE & RUB-PLATE-TE (PETG rubber-band chafe protectors for wing LE and TE)
    rub_le = Part.makeBox(22.0, 30.0, 1.2, V(0, -15.0, 0))
    rub_te = Part.makeBox(18.0, 30.0, 1.2, V(0, -15.0, 0))
    extras["RUB-PLATE-LE"] = (rub_le, "airframe", "PETG", "Flat on bed (100% infill)")
    extras["RUB-PLATE-TE"] = (rub_te, "airframe", "PETG", "Flat on bed (100% infill)")

    # 4. MOTOR-WEDGE-2DEG (2 deg down / 2 deg right thrust wedge spacer on firewall M3 X-mount)
    # Outer Ø36 mm, center bore Ø12 mm, 4x M3.2 holes on Ø16/19 mm X-mount circles, tapered 1.5..3.0 mm
    base = Part.makeCylinder(18.0, 6.0, V(0, 0, 0))
    # Cut angled top plane: z = 2.2 + x*tan(2°) + y*tan(2°)
    t2 = math.tan(math.radians(2.0))
    plane_n = V(-t2, -t2, 1.0).normalize()
    rot = App.Rotation(V(0, 0, 1), plane_n)
    cutter = Part.makeBox(80.0, 80.0, 20.0, V(-40.0, -40.0, 0.0))
    cutter.Placement = App.Placement(V(0, 0, 2.2), rot)
    wedge = base.cut(cutter)
    holes = [Part.makeCylinder(6.0, 10.0, V(0, 0, -1.0))]
    for r_c, ang0 in [(8.0, 0.0), (9.5, 90.0)]:
        for a in (ang0, ang0 + 180.0):
            rad = math.radians(a)
            holes.append(Part.makeCylinder(1.6, 10.0, V(r_c * math.cos(rad), r_c * math.sin(rad), -1.0)))
    wedge = wedge.cut(holes).removeSplitter()
    extras["MOTOR-WEDGE-2DEG"] = (wedge, "airframe", "PETG", "Flat base down on bed (100% infill)")

    return extras


def _export_and_verify_stl(
    name: str,
    shape: Part.Shape,
    out_dir: Path,
    material: str,
    orientation: str,
    linear_def: float = 0.05,
    angular_def: float = 0.15,
) -> dict:
    """Export one native FreeCAD solid to binary STL and independently audit the reopened mesh."""
    out_dir.mkdir(parents=True, exist_ok=True)
    if len(shape.Solids) != 1 or not shape.isValid():
        raise ValueError(f"Non-single or invalid solid for STL export: {name} (solids={len(shape.Solids)})")

    # Translate local bounding-box minimum to (0, 0, 0) for clean slicer import (units = mm)
    bb = shape.BoundBox
    s_norm = shape.copy()
    s_norm.translate(V(-bb.XMin, -bb.YMin, -bb.ZMin))

    stl_path = out_dir / f"{name}.stl"
    mesh = MeshPart.meshFromShape(
        Shape=s_norm,
        LinearDeflection=linear_def,
        AngularDeflection=angular_def,
        Relative=False,
    )
    mesh.write(str(stl_path))

    # Independently reopen STL and check mesh integrity
    reopened = Mesh.Mesh(str(stl_path))
    mbb = reopened.BoundBox
    dims = [round(mbb.XLength, 3), round(mbb.YLength, 3), round(mbb.ZLength, 3)]
    sdims = [round(bb.XLength, 3), round(bb.YLength, 3), round(bb.ZLength, 3)]
    max_dim_err = max(abs(a - b) for a, b in zip(dims, sdims))
    vol_solid = float(shape.Volume)
    vol_mesh = float(reopened.Volume)
    vol_err_pct = abs(vol_mesh - vol_solid) / max(vol_solid, 1e-6) * 100.0
    is_solid = bool(reopened.isSolid())
    non_manifold = bool(reopened.hasNonManifolds())
    n_comp = int(reopened.countComponents())
    fits_bed = all(d <= BED_MM + 0.01 for d in dims)

    if not is_solid or non_manifold or n_comp != 1 or max_dim_err > 0.20 or vol_err_pct > 1.5 or not fits_bed:
        raise RuntimeError(
            f"STL audit FAILED for {name}: solid={is_solid} nonManifold={non_manifold} "
            f"comp={n_comp} dimErr={max_dim_err:.3f} volErr={vol_err_pct:.2f}% dims={dims}"
        )

    rho = CFG["materials"]["densities_g_cm3"].get(material.split("/")[0], 1.27)
    return dict(
        name=name,
        file=str(stl_path.relative_to(SHOP)),
        material=material,
        orientation=orientation,
        dims_mm=dims,
        facets=int(reopened.CountFacets),
        vol_solid_mm3=round(vol_solid, 2),
        vol_mesh_mm3=round(vol_mesh, 2),
        vol_err_pct=round(vol_err_pct, 3),
        max_dim_err_mm=round(max_dim_err, 4),
        watertight=is_solid,
        non_manifold=non_manifold,
        components=n_comp,
        fits_256_bed=fits_bed,
        solid_mass_g=round(vol_solid * rho / 1000.0, 2),
    )


def export_all_stls() -> dict[str, list[dict]]:
    """Export and audit all Rev C airframe, reservoir, and jig STLs directly from native solids."""
    for d in (PRINT_AIR, PRINT_RES, PRINT_JIG):
        d.mkdir(parents=True, exist_ok=True)
        for f in d.glob("*.stl"):
            f.unlink()

    audit_rows: dict[str, list[dict]] = {"airframe": [], "reservoir": [], "jigs": []}

    # 1. Airframe PETG parts from Airframe.FCStd
    air_targets = {
        "NOSE-RING": "Front lip down on bed (3 walls, 30% gyroid)",
        "SERVO-MOUNT": "Backing plate Y=53.5 flat on bed (3 walls, 40% gyroid)",
        "TAILBLOCK": "Aft face down (3 walls, 40% gyroid, tree supports in fin socket)",
        "SERVO-FRAME-R": "Flat outer face down (100% infill)",
        "SERVO-FRAME-L": "Flat outer face down (100% infill)",
        "SERVO-HATCH-R": "Outer airfoil face down (100% infill, 0.12 mm layer)",
        "SERVO-HATCH-L": "Outer airfoil face down (100% infill, 0.12 mm layer)",
        "AIL-HORN-R": "Flat side down (100% infill, 0.12 mm layer)",
        "AIL-HORN-L": "Flat side down (100% infill, 0.12 mm layer)",
    }
    doc_a = App.openDocument(str(FC_DIR / "out" / "Airframe.FCStd"))
    air_shapes = {o.PartID: o.Shape.copy() for o in doc_a.Objects if hasattr(o, "PartID") and o.PartID in air_targets}
    App.closeDocument(doc_a.Name)
    if set(air_shapes) != set(air_targets):
        raise RuntimeError(f"Missing airframe PETG parts: {set(air_targets) - set(air_shapes)}")
    for name, orient in air_targets.items():
        audit_rows["airframe"].append(_export_and_verify_stl(name, air_shapes[name], PRINT_AIR, "PETG", orient))

    # 2. Reservoir PETG parts from Payload.FCStd
    res_targets = {
        "P2-INNER-FLANGE": "Flange saddle up / stem down (4 walls, 100% infill, 0.12 mm layer, smooth R2 mouth)",
        "P4-BASE-PLATE": "Saddle up / raised lip down? Print saddle-down w/ support OR lip-up at 0.12 mm + light lap on 400-grit",
        "P5-NUT": "Flat face down (4 walls, 100% infill, 0.12 mm layer)",
        "P6-FLAP": "Gasket top face down on smooth PEI plate (4 walls, 100% infill, 0.12 mm layer)",
        "P11a-FILL-FLANGE": "Stem up (4 walls, 100% infill, 0.12 mm layer)",
        "P11c-FILL-NUT": "Flat face down (4 walls, 100% infill)",
        "P11d-FILL-CAP": "Top wall down on smooth PEI plate (4 walls, 100% infill, 0.12 mm layer; verify 6x Ø2.3 mm clear)",
        "P14-SERVO-ARM": "Flat on bed (100% infill, 0.12 mm layer)",
    }
    doc_p = App.openDocument(str(FC_DIR / "out" / "Payload.FCStd"))
    res_shapes = {o.PartID: o.Shape.copy() for o in doc_p.Objects if hasattr(o, "PartID") and o.PartID in res_targets}
    App.closeDocument(doc_p.Name)
    if set(res_shapes) != set(res_targets):
        raise RuntimeError(f"Missing payload PETG parts: {set(res_targets) - set(res_shapes)}")
    for name, orient in res_targets.items():
        row = _export_and_verify_stl(name, res_shapes[name], PRINT_RES, "PETG", orient, linear_def=0.03, angular_def=0.12)
        # Anti-regression checks on P11d-FILL-CAP and P2-INNER-FLANGE
        if name == "P11d-FILL-CAP":
            d_cap = max(row["dims_mm"][0], row["dims_mm"][1])
            assert abs(d_cap - CFG["payload"]["f_cap_d_mm"]) < 0.15, f"P11d cap OD mismatch: {d_cap}"
            # Verify 6 circular vent edges of radius 1.15 mm (Ø2.3 mm) exist in native solid
            vent_r = CFG["payload"]["f_vhole_d_mm"] / 2.0
            vent_edges = [
                e for e in res_shapes[name].Edges
                if getattr(e.Curve, "Radius", None) is not None and abs(e.Curve.Radius - vent_r) < 0.02
            ]
            assert len(vent_edges) >= 12, f"Expected >=12 Ø{2*vent_r} mm vent edges on P11d, got {len(vent_edges)}"
            row["anti_regression"] = f"PASS: OD={d_cap:.2f} mm, {len(vent_edges)//2} x Ø{2*vent_r:.1f} mm vents verified"
        if name == "P2-INNER-FLANGE":
            bore_r = CFG["payload"]["bore_d_mm"] / 2.0
            bore_edges = [
                e for e in res_shapes[name].Edges
                if getattr(e.Curve, "Radius", None) is not None and abs(e.Curve.Radius - bore_r) < 0.02
            ]
            assert len(bore_edges) >= 1, f"Missing Ø{2*bore_r} mm bore on P2-INNER-FLANGE"
            row["anti_regression"] = f"PASS: Ø{2*bore_r:.1f} mm bore + R{CFG['payload']['bore_entry_r_mm']:.1f} entry verified"
        audit_rows["reservoir"].append(row)

    # 3. Extra accessories (shims, funnel, rub plates, motor wedge)
    for name, (shape, bucket, mat, orient) in _build_extra_print_solids().items():
        out_dir = PRINT_RES if bucket == "reservoir" else PRINT_AIR
        audit_rows[bucket].append(_export_and_verify_stl(name, shape, out_dir, mat, orient, linear_def=0.04))

    # 4. Rev C Assembly Jigs (PLA, bench-only)
    jig_parts = jigs.all_parts()
    for jp in jig_parts:
        s = airframe.local_shape(jp).removeSplitter()
        audit_rows["jigs"].append(
            _export_and_verify_stl(jp["name"], s, PRINT_JIG, "PLA", "Flat base down (3 walls, 25% gyroid, bench-only)", linear_def=0.08, angular_def=0.25)
        )
    # Single locating pin PIN-6x11 (print qty = len(jigs.pin_rounds()))
    n_pins = len(jigs.pin_rounds())
    pin_shape = Part.makeCylinder(2.95, jigs.PIN_L, V(0, 0, 0))
    pin_row = _export_and_verify_stl(
        "PIN-6x11", pin_shape, PRINT_JIG, "PLA", f"Vertical on bed (print qty {n_pins}, 3 walls, 30% infill)"
    )
    pin_row["print_qty"] = n_pins
    audit_rows["jigs"].append(pin_row)

    return audit_rows


def audit_dxf_folder(folder: Path, nesting_file: str) -> dict:
    """Independent DXF R12 readback using Shapely (runs inside FreeCAD python or via shapely)."""
    from shapely.geometry import Polygon, box

    sheets = json.loads((folder / nesting_file).read_text())
    parts_loops: dict[str, int] = {}
    fs_checks: dict[str, dict] = {}
    bh_ef_sym: dict[str, float] = {}
    bridge_checks: dict[str, dict] = {}
    flapstop_check: dict = {}
    side_hex_hits: list[str] = []
    inner_before_outer_ok = True

    for sheet in sheets:
        raw = (folder / sheet["file"]).read_text()
        assert "$INSUNITS\n70\n4\n" in raw, f"Missing mm units in {sheet['file']}"
        boundary = box(0, 0, *sheet["sheet"])
        raw_polys = []
        for loop in raw.split("POLYLINE\n8\nCUT\n")[1:]:
            assert loop.startswith("66\n1\n70\n1\n"), f"Open CUT polyline in {sheet['file']}"
            xy = re.findall(r"VERTEX\n8\nCUT\n10\n(.*)\n20\n(.*)\n", loop)
            poly = Polygon([(float(x), float(y)) for x, y in xy])
            assert poly.is_valid and boundary.contains(poly), (sheet["file"], poly.bounds)
            raw_polys.append(poly)

        # Group into parts: internal loops appear BEFORE their enclosing outer loop!
        grouped = []
        pending_inners = []
        for poly in raw_polys:
            if pending_inners and all(poly.contains(inn) for inn in pending_inners):
                # poly is the outer enclosing all pending inners
                grouped.append([poly] + pending_inners)
                pending_inners = []
            else:
                # Could be an inner of an upcoming outer, or a hole-free outer
                pending_inners.append(poly)
        # Any remaining pending_inners are hole-free standalone outer polygons
        for p in pending_inners:
            grouped.append([p])

        # Fallback grouping if a hole-free outer preceded a part with holes
        if len(grouped) != len(sheet["parts"]):
            # Re-group strictly by containment and verify every inner appeared BEFORE its outer
            outers_idx = [
                i for i, p in enumerate(raw_polys)
                if not any(j != i and q.contains(p) for j, q in enumerate(raw_polys))
            ]
            grouped = []
            for oi in outers_idx:
                outer = raw_polys[oi]
                inners = []
                for j, p in enumerate(raw_polys):
                    if j != oi and outer.contains(p):
                        if j > oi:
                            inner_before_outer_ok = False
                        inners.append(p)
                grouped.append([outer] + inners)

        assert len(grouped) == len(sheet["parts"]), f"Part count mismatch in {sheet['file']}: {len(grouped)} vs {len(sheet['parts'])}"
        # Verify disjointness of all outer contours on the sheet
        for i in range(len(grouped)):
            for j in range(i + 1, len(grouped)):
                assert grouped[i][0].disjoint(grouped[j][0]), f"Overlapping parts on {sheet['file']}"

        for item, polys in zip(sheet["parts"], grouped, strict=True):
            key = item["name"]
            assert key not in parts_loops, f"Duplicate part {key}"
            parts_loops[key] = len(polys)
            outer, inners = polys[0], polys[1:]

            if key.startswith(("RI-", "RO-", "LI-", "LO-")):
                for ip in inners:
                    if len(ip.exterior.coords) == 7 and ip.area < 120.0:
                        side_hex_hits.append(key)

            if key in ("FS-1", "FS-2", "FS-3"):
                assert sheet["material"] == "birch ply", f"{key} must be birch ply"
                # 4 lightening windows (exclude largest central Ø50 circle if > 4 inners)
                wins = sorted(inners, key=lambda q: q.area)
                if len(wins) == 5:
                    wins = wins[:4]
                assert len(wins) == 4, f"{key} expected 4 windows, got {len(wins)}"
                bnds = [w.bounds for w in wins]
                widths = []
                for k in (0, 1):
                    right = sorted(b[k] for b in bnds)[2]
                    left = sorted(b[k + 2] for b in bnds)[1]
                    widths.append(round(right - left, 3))
                assert widths == [22.0, 22.0], f"{key} spoke widths {widths} != [22.0, 22.0]"
                # Verify R3 fillets (filleted windows have many vertices >> 5)
                min_verts = min(len(w.exterior.coords) - 1 for w in wins)
                assert min_verts >= 12, f"{key} window looks unfilleted ({min_verts} verts)"
                fs_checks[key] = dict(spokes_mm=widths, min_window_verts=min_verts)

            if key.startswith(("S1BR-", "S1BL-", "S2BR-", "S2BL-")):
                assert sheet["material"] == "birch ply", f"{key} must be birch ply!"
                diff = outer.envelope.difference(outer)
                arch = max(diff.geoms, key=lambda g: g.area) if hasattr(diff, "geoms") else diff
                ab = arch.bounds
                adims = sorted([round(ab[2] - ab[0], 2), round(ab[3] - ab[1], 2)])
                # 22.0 mm wide x (4.0 mm clear above floor + 1.5 mm floor-mortise leg = 5.5 mm)
                assert adims == [5.5, 22.0], f"{key} arch dims {adims} != [5.5, 22.0]"
                bridge_checks[key] = dict(material=sheet["material"], arch_mm=[22.0, 4.0], leg_depth_mm=1.5)

            if key == "FLAPSTOP":
                assert sheet["material"] == "birch ply"
                fb = outer.bounds
                fdims = sorted([round(fb[2] - fb[0], 2), round(fb[3] - fb[1], 2)])
                assert fdims == [4.8, 40.0], f"FLAPSTOP dims {fdims} != [4.8, 40.0]"
                flapstop_check = dict(material=sheet["material"], dims_mm=fdims)

            if key.startswith(("BH-", "EF-")):
                # Check symmetry on EF (BH is split into a/b halves; check EF symmetry directly)
                if key.startswith("EF-"):
                    eb = outer.bounds
                    # EF outline should be symmetric across its centerline
                    cx = 0.5 * (eb[0] + eb[2])
                    # Reflect outer polygon about X=cx and check symmetric difference area
                    mirrored = Polygon([(2 * cx - x, y) for x, y in outer.exterior.coords])
                    if not item["rot90"]:
                        sym_err = outer.symmetric_difference(mirrored).area
                    else:
                        cy = 0.5 * (eb[1] + eb[3])
                        mirrored_y = Polygon([(x, 2 * cy - y) for x, y in outer.exterior.coords])
                        sym_err = outer.symmetric_difference(mirrored_y).area
                    bh_ef_sym[key] = round(sym_err, 4)
                    assert sym_err < 0.2, f"Asymmetric {key}: {sym_err}"

    assert not side_hex_hits, f"Found forbidden side hexes: {side_hex_hits}"
    assert inner_before_outer_ok, "Internal CUT loop appeared after outer loop!"
    assert sorted(fs_checks) == ["FS-1", "FS-2", "FS-3"], f"Missing FS layers: {fs_checks}"
    assert len(bridge_checks) == 8, f"Expected 8 birch bridge layers, got {bridge_checks}"

    return dict(
        parts_count=len(parts_loops),
        sheets_count=len(sheets),
        total_closed_cut_loops=sum(parts_loops.values()),
        inner_before_outer_verified=inner_before_outer_ok,
        side_hex_hits=side_hex_hits,
        fs_checks=fs_checks,
        bridge_checks=bridge_checks,
        flapstop_check=flapstop_check,
        ef_symmetry_diff_mm2=bh_ef_sym,
    )


def main():
    print("=== 1. Exporting Rev C Shop Laser DXFs ===")
    rep, sheets, _ = export_laser_sheets()
    for line in rep:
        print(" ", line)

    print("=== 2. Exporting Rev C Kerf Test Coupons ===")
    coupons = export_kerf_coupons()
    print(f"  Exported {len(coupons)} kerf coupons -> {KERF_DIR}")

    print("=== 3. Exporting & Auditing Watertight Rev C STLs ===")
    stl_audit = export_all_stls()
    for bucket, rows in stl_audit.items():
        print(f"  {bucket}: {len(rows)} watertight STLs (all single-component, fit 256 mm bed)")

    print("=== 4. Running Independent DXF Audit (Shapely) ===")
    try:
        dxf_audit = audit_dxf_folder(LASER_DIR, "nesting_revc.json")
        # Also verify kerf coupons open cleanly as valid DXF polylines
        from shapely.geometry import Polygon
        kerf_audit = []
        for c in coupons:
            raw = (KERF_DIR / c["file"]).read_text()
            assert "$INSUNITS\n70\n4\n" in raw
            polys = []
            for loop in raw.split("POLYLINE\n8\nCUT\n")[1:]:
                xy = re.findall(r"VERTEX\n8\nCUT\n10\n(.*)\n20\n(.*)\n", loop)
                p = Polygon([(float(x), float(y)) for x, y in xy])
                assert p.is_valid and p.area > 0
                polys.append(p)
            kerf_audit.append(dict(file=c["file"], closed_cut_loops=len(polys)))
        dxf_audit["kerf_coupons"] = kerf_audit
        print("  DXF audit PASS:", dxf_audit["parts_count"], "parts,", dxf_audit["sheets_count"], "sheets,", dxf_audit["total_closed_cut_loops"], "closed loops")
    except ImportError:
        dxf_audit = {"note": "Run audit_dxf via uv --with shapely"}
        print("  Shapely not installed in FreeCAD python; run standalone shapely audit next.")

    summary = dict(
        revision=CFG["revision"],
        date=CFG["date"],
        laser_report=rep,
        dxf_audit=dxf_audit,
        stl_counts={k: len(v) for k, v in stl_audit.items()},
        stl_audit=stl_audit,
        hand_operations=[
            "Hinge slotting: cut 0.8 mm CA-hinge slits along the glue seam of STAB/ELEV, FIN/RUDDER, and AIL-LE (DXFs are through-cuts only).",
            "Tail bevels: sand 35 deg V-bevels on ELEV-R/L and RUDDER leading edges for bind-free +-20 deg / +-25 deg travel.",
            "Front stop FS: laminate 3 x 1.5 mm birch ply crossed (0/90/0) flat under weights, then 30-min epoxy bond 100% of 3-sided perimeter + through-tabs.",
            "Strap bridges S1B/S2B: laminate 2 x 1.5 mm birch ply and 30-min epoxy bond into floor mortises.",
            "FLAPSTOP: glue 1.5 mm birch pad onto OUTER UNDERSIDE of FL-M3 (X=115..119.8, flush with SK3) AFTER lifting pod off jig base.",
            "Gasket P7-EVA: punch Ø32 mm from 3.0 mm closed-cell EVA/silicone foam; fit 0.2 or 0.4 mm PETG shim if wet test requires.",
            "Umbrella P11f: punch Ø11.4 mm from 0.25 mm Shore 20A-30A silicone sheet and thread Ø1.4 mm silicone retention stem.",
            "Safety pin P10 & latch P9: bend Ø2.0 mm spring steel per DWG-03; attach external RBF ribbon to P10 ring outside Y=-55 mm.",
            "P2/P4/P5/P11 threads: chase or tap threads cleanly and verify P2 stem clears P4 internal shelf by >= 0.2 mm.",
        ],
    )
    (SHOP / "SHOP_AUDIT.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"Wrote {SHOP / 'SHOP_AUDIT.json'}")


if __name__ == "__main__":
    main()
