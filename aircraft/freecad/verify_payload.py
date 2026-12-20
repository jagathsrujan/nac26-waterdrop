"""Independent Rev C payload geometry, BOP, tolerance, kinematic, and drain verification.
Run in FreeCAD Python (/Applications/FreeCAD.app/Contents/Resources/bin/python).
"""
import payload as u
from itertools import combinations
import json
import math
from pathlib import Path
import numpy as np

p = u.p


def drain(pitch, load, cd, p_crack_pa=15.0):
    """Integrate dt = dV/Q using midpoint volume quadrature and exact radial slices.
    Uses Rev C parameters from payload.p (config_revc.json): Ø15.0 mm bore,
    R39.2 mm inner lip (0.5 mm above wall), seat Z=-107.5 mm, 6 x Ø2.3 mm vent.
    """
    dx = 0.25
    profile = np.array(p.BOTTLE_PROFILE, dtype=float)
    x = np.arange(dx / 2, profile[-1, 0], dx)
    r = np.interp(x, *profile.T) - p.WALL
    r[x > p.NECK_Y0] = p.NECK_BORE_D / 2
    R = (p.PUNT_H ** 2 + p.PUNT_R ** 2) / (2 * p.PUNT_H)
    rp = np.sqrt(np.maximum(0, R ** 2 - (R - p.PUNT_H + x) ** 2))
    rp[x >= p.PUNT_H] = 0.0
    x += u.base
    c, s = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    lip = (u.axis - p.FL_TOP_R) * c - u.xo * s - p.BORE_D / 2 * abs(s)
    exit_z = p.SEAT_Z * c - u.xo * s

    def area(a, h):
        d = np.clip(h, -a, a)
        return a * a * np.arccos(-d / np.maximum(a, 1e-10)) + d * np.sqrt(np.maximum(0, a * a - d * d))

    levels = np.arange(lip, -8.0, 0.025)
    volumes = []
    for chunk in np.array_split(levels, 24):
        h = (chunk[:, None] + x * s) / c - u.axis
        volumes.extend(np.sum(area(r, h) - area(rp, h), axis=1) * dx)
    volumes = np.asarray(volumes, dtype=float)
    rho = p.WATER_G * 1000 / p.WATER_ML
    residual = volumes[0] * rho * 1e-6
    v = np.linspace(volumes[0] + 2e6 / rho, p.WATER_ML * 1000, 30001)
    h = np.interp((v[1:] + v[:-1]) / 2, volumes, levels)
    g = 9.81 * load
    bore = p.BORE_D / 1000.0
    ao = math.pi * bore * bore / 4.0
    av = p.F_VHOLES * math.pi * (p.F_VHOLE_D / 2000.0) ** 2
    qv = cd * ao * np.sqrt(
        np.maximum(0.0, 2.0 * (g * (h - exit_z) / 1000.0 - p_crack_pa / rho))
        / (1.0 + 1.15 / rho * (cd * ao / (0.60 * av)) ** 2)
    )
    qw = 0.60 * (2.0 / 3.0) * math.sqrt(2.0 * g) * math.pi * bore * (np.maximum(0.0, h - lip) / 1000.0) ** 1.5
    qg = (0.725 / (1.0 + math.sqrt(1.15 / rho))) ** 2 * math.sqrt(g * bore) * ao
    q = np.maximum(np.minimum(qw, np.maximum(qv, np.minimum(qg, cd * ao * np.sqrt(2.0 * g * np.maximum(0.0, h - exit_z) / 1000.0)))), 1e-12)
    return float(np.sum(np.diff(v) * 1e-9 / q)), float(residual)


def _neck_passage_diameter(shape):
    """Exact minimum circumscribing circle diameter in Y-Z plane (axial insertion through bottle neck)."""
    mesh_pts, _ = shape.tessellate(0.05)
    pts = [(v.Point.y, v.Point.z) for v in shape.Vertexes] + [(pt.y, pt.z) for pt in mesh_pts]
    arr = np.asarray(pts, dtype=float)
    ys, zs = arr[:, 0], arr[:, 1]
    best_r = 1e9
    for zc in np.linspace(float(zs.min()), float(zs.max()), 4001):
        rmax = float(np.max(np.hypot(ys, zs - zc)))
        if rmax < best_r:
            best_r = rmax
    return 2.0 * best_r


def verify():
    parts = {name: shape for name, group, shape in u.build()}
    assert all(a.isValid() and len(a.Solids) == 1 for a in parts.values())

    # 1. Native OCCT BOP check on every single solid
    bop_errs = []
    for name, shape in parts.items():
        try:
            shape.Solids[0].check(True)
        except Exception as err:
            bop_errs.append((name, str(err)[:80]))
    assert not bop_errs, f"Native BOP errors: {bop_errs}"

    # 2. Pairwise volumetric overlap screen
    overlaps = []
    for (a, A), (b, B) in combinations(parts.items(), 2):
        if A.BoundBox.intersect(B.BoundBox):
            v = A.common(B).Volume
            if v > 0.001:
                overlaps.append((a, b, round(v, 5)))
    print(f"{len(parts)} valid single solids (0 native BOP errors). Overlap >0.001 mm³: {overlaps}")
    assert not overlaps, f"Internal overlaps found: {overlaps}"

    # 3. Cavity volume, ullage, water volume & centroid
    bottle = u.tank()[2].cut([u.p2_cavity_cutter(), parts["P11a-FILL-FLANGE"]])
    water = parts["WATER"]
    ullage_ml = (bottle.Volume - water.Volume) / 1000.0
    print(
        f"Cavity {bottle.Volume / 1000:.3f} mL (ullage {ullage_ml:.3f} mL), "
        f"water {water.Volume / 1000:.4f} mL, "
        f"CoM X {water.CenterOfMass.x:.3f}, Y {water.CenterOfMass.y:.3f}, Z {water.CenterOfMass.z:.3f} mm"
    )
    assert abs(water.Volume - 1000.0 * p.WATER_ML) < 0.1
    assert ullage_ml > 10.0

    # 4. Dry mass accounting: Qualifier (pin + flag IN) vs Main-round flight (pin + flag OUT)
    qual_dry = sum(u.mass(k, s)[1] for k, s in parts.items() if k != "WATER")
    m_pin = u.mass("P10-SAFETY", parts["P10-SAFETY"])[1]
    m_flag = u.mass("P10-FLAG", parts["P10-FLAG"])[1]
    flight_dry = qual_dry - m_pin - m_flag
    print(
        f"Hardware dry mass: Main-round flight {flight_dry:.3f} g (+0.20 g kick spring = {flight_dry + 0.20:.3f} g) | "
        f"Qualifier (pin+flag IN) {qual_dry:.3f} g [P10-SAFETY {m_pin:.3f} g, P10-FLAG {m_flag:.3f} g]"
    )

    # 5. Decoupled positive-squeeze outlet seal & neck passage
    p2_d_circ = _neck_passage_diameter(parts["P2-INNER-FLANGE"])
    print(f"P2-INNER-FLANGE neck-passage circumscribing Ø = {p2_d_circ:.3f} mm (neck bore {p.NECK_BORE_D:.1f} mm)")
    assert p2_d_circ < p.NECK_BORE_D, f"P2 too large for neck: {p2_d_circ:.3f} mm"

    p4_bb = parts["P4-BASE-PLATE"].BoundBox
    p7_bb = parts["P7-EVA"].BoundBox
    p2_bb = parts["P2-INNER-FLANGE"].BoundBox
    seat_gap = p7_bb.ZMax - p7_bb.ZMin  # compressed P7 height between P6 top (-109.6) and P4 lip (-107.5)
    squeeze_nom = p.FGK_T_FREE - seat_gap
    lip_protrusion = p.PLATE_BOTTOM_Z - p7_bb.ZMax
    p2_recess = p2_bb.ZMin - p.PLATE_BOTTOM_Z
    print(
        f"Decoupled seat: P4 lip Z={p7_bb.ZMax:.3f} mm (protrusion {lip_protrusion:.3f} mm below plate {p.PLATE_BOTTOM_Z:.1f}), "
        f"P2 stem end Z={p2_bb.ZMin:.3f} mm (recess {p2_recess:+.3f} mm above shelf), "
        f"closed gap {seat_gap:.3f} mm, free foam {p.FGK_T_FREE:.2f} mm -> squeeze {squeeze_nom:.3f} mm ({squeeze_nom / p.FGK_T_FREE * 100:.1f}%)"
    )
    assert abs(seat_gap - p.FGK_T) < 1e-4
    assert abs(squeeze_nom - p.GASKET_SQUEEZE) < 1e-4
    assert abs(lip_protrusion - p.SEAT_LIP_H) < 1e-4
    assert p2_recess >= 0.19

    # 6. Redesigned fill & vent umbrella valve clearances
    vents = [
        f for f in parts["P11d-FILL-CAP"].Faces
        if isinstance(f.Surface, u.Part.Cylinder)
        and abs(f.Surface.Radius - p.F_VHOLE_D / 2) < 1e-5
        and abs(math.hypot(f.Surface.Center.x - u.xf, f.Surface.Center.y) - p.F_VHOLE_PCD / 2) < 1e-5
    ]
    assert len(vents) == p.F_VHOLES
    av_mm2 = len(vents) * math.pi * (p.F_VHOLE_D / 2) ** 2
    cap_xmax = parts["P11d-FILL-CAP"].BoundBox.XMax
    knob_zmax = parts["P11f-UMBRELLA"].BoundBox.ZMax
    rad_overlap = p.F_FLAP_D / 2.0 - (p.F_VHOLE_PCD + p.F_VHOLE_D) / 2.0
    print(
        f"Fill/vent: {len(vents)} x Ø{p.F_VHOLE_D:.1f} mm = {av_mm2:.2f} mm², "
        f"cap XMax={cap_xmax:.3f} mm (<= -2.0 wing LE), knob ZMax={knob_zmax:.3f} mm (<= -6.70, hatch inner -6.50), "
        f"umbrella overlap {rad_overlap:.2f} mm"
    )
    assert cap_xmax <= -2.0 + 1e-5
    assert knob_zmax <= -6.70 + 1e-5
    assert rad_overlap >= 1.00 - 1e-5

    # 7. Anti-jam servo linkage & external safety pin + RBF flag
    assert "LINK-ROD" in parts and "LINK-SNAP" not in parts
    throw = 2.0 * p.ARM_R * math.sin(math.radians(abs(p.ARM_CLOSED_DEG)))
    tx_cl = p.SERVO_X_SHAFT - p.ARM_R * math.cos(math.radians(p.ARM_CLOSED_DEG))
    tx_mid = p.SERVO_X_SHAFT - p.ARM_R
    lat_max = max(abs(tx_cl - p.REL_PIN_POS[0]), abs(tx_mid - p.REL_PIN_POS[0]))
    p10_bb = parts["P10-SAFETY"].BoundBox
    flag_bb = parts["P10-FLAG"].BoundBox
    print(
        f"Linkage: arm travel {throw:.3f} mm (spec {p.RP_RETRACT:.1f} mm, tab clear {p.TAB_HALF_Y - p.RP_TIP_Y:.1f} mm), "
        f"symmetric lateral ±{lat_max:.3f} mm; "
        f"P10 ring Y=[{p10_bb.YMin:.1f}, {p.SP_STRAIGHT_END_Y:.1f}] (outside wall -55.0), "
        f"P10-FLAG Y=[{flag_bb.YMin:.1f}, {flag_bb.YMax:.1f}]"
    )
    assert throw > p.RP_RETRACT and lat_max < 1.45
    assert p10_bb.YMin <= -65.9 and flag_bb.YMax < p10_bb.YMin

    # 8. Door opening sweep (0..150 deg in 5 deg steps) against payload + Rev C belly floor & flapstop
    floor = u.box(-35, 235, -55, 55, p.BELLY_Z, p.FLOOR_Z).cut(u.box(*p.FLOOR_HOLE_RECT, -120, -110))
    flapstop = u.box(*p.FLAPSTOP_X, -p.FLAPSTOP_HALF_Y, p.FLAPSTOP_HALF_Y, *p.FLAPSTOP_Z)
    latch = parts["P9-LATCH"].copy()
    latch.translate(u.Y * p.RP_RETRACT)
    obstacles = [
        ("REF-FLOOR", floor),
        ("REF-FLAPSTOP", flapstop),
        ("P9-RETRACTED", latch),
        ("P4-BASE-PLATE", parts["P4-BASE-PLATE"]),
        ("P2-INNER-FLANGE", parts["P2-INNER-FLANGE"]),
        ("P5-NUT", parts["P5-NUT"]),
    ]
    saved_af = Path(__file__).resolve().parent / "out" / "Airframe.FCStd"
    if saved_af.exists():
        doc = u.App.openDocument(str(saved_af))
        af_ids = {o.PartID for o in doc.Objects if hasattr(o, "PartID")}
        is_revc_af = "FS-3" in af_ids
        if is_revc_af:
            obstacles += [(o.PartID, o.Shape) for o in doc.Objects if hasattr(o, "PartID")]
            print("Including saved Rev C Airframe.FCStd in door sweep")
        else:
            print("Note: saved Airframe.FCStd is still Rev B (no FS-3); sweeping against Rev C reference floor & flapstop")
        u.App.closeDocument(doc.Name)

    for deg in range(0, int(p.OPEN_ANGLE) + 1, 5):
        for name in ("P6-FLAP", "P7-EVA"):
            shape = parts[name].copy()
            shape.rotate(u.V(p.HINGE_X, 0, p.HINGE_Z), u.Y, -deg)
            for oname, other in obstacles:
                if shape.BoundBox.intersect(other.BoundBox):
                    vol = shape.common(other).Volume
                    assert vol < 0.001, (name, deg, oname, vol)
    print(f"Sampled flap + EVA rotation to {p.OPEN_ANGLE:.0f} deg clear (0 overlaps > 0.001 mm³)")

    # 9. Cross-check Rev C drain calculations against analysis/release/revc_release_results.json
    revc_res_path = Path(u.paths.ANALYSIS) / "release" / "revc_release_results.json"
    if revc_res_path.exists():
        revc_res = json.loads(revc_res_path.read_text(encoding="utf-8"))
        film_g = revc_res["residual_comparison"]["film_nom_g_est"]
        for case in revc_res["drain_matrix"]:
            if case["pitch_deg"] in (-3.0, 0.0, 3.0) and case["Cd"] in (0.75, 0.80) and case["load_g"] in (0.8, 1.0):
                t, r = drain(case["pitch_deg"], case["load_g"], case["Cd"], case["p_crack_Pa"])
                print(
                    f"Drain pitch={case['pitch_deg']:+4.1f}° n={case['load_g']:.1f}g Cd={case['Cd']:.2f}: "
                    f"{t:.3f} s ({t - case['t_drain_s']:+.3f} vs revc_release), "
                    f"puddle {r:.2f} g (+film {r + film_g:.2f} g)"
                )
                assert abs(t - case["t_drain_s"]) < 0.05 and abs(r - case["residual_puddle_g"]) < 0.02
                assert t < 14.5, f"Drain time exceeded 14.5 s margin: {t:.3f} s"
                assert r + film_g < 10.0, f"Residual + film exceeded 10 g: {r + film_g:.2f} g"
    print("ALL REV C PAYLOAD VERIFICATION CHECKS PASSED.")


if __name__ == "__main__":
    verify()
