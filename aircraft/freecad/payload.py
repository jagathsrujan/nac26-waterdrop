"""Rev C removable reservoir and release, closed, in wing coordinates (mm).
Single source of truth: aircraft/config_revc.json loaded via revc_config.CFG.
Native analytic FreeCAD solids for integration, not tooling or thread definitions.
Airframe owns the wood saddles, front stop and release servo case.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import paths
paths.setup()
import FreeCAD as App
import Part
import math
from types import SimpleNamespace
import res_params as _rp
from revc_config import CFG


def _build_params():
    """Assemble Rev C parameter namespace from res_params + config_revc.json."""
    ns = SimpleNamespace(**{k: getattr(_rp, k) for k in dir(_rp) if not k.startswith("__")})
    pl = CFG["payload"]
    comp = CFG["competition"]
    mats = CFG["materials"]["densities_g_cm3"]
    pod = CFG["pod"]

    # Water & bottle placement
    ns.WATER_ML = float(comp["water_ml"])
    ns.WATER_G = float(comp["water_g"])
    ns.BOTTLE_BASE_X = float(pl["bottle_base_x_mm"])
    ns.AXIS_Z = float(pl["axis_z_mm"])
    ns.OUT_X = float(pl["out_x_mm"])
    ns.FILL_X_C = float(pl["fill_x_c_mm"])

    # Outlet & decoupled raised-lip seat (P2..P7)
    ns.BORE_D = float(pl["bore_d_mm"])
    ns.BORE_ENTRY_R = float(pl["bore_entry_r_mm"])
    ns.STEM_OD = float(pl["stem_od_mm"])
    ns.OUT_HOLE_D = float(pl["out_hole_d_mm"])
    ns.PL_HOLE_D = float(pl["pl_hole_d_mm"])
    ns.GK_ID = float(pl["out_hole_d_mm"])
    ns.FL_L = float(pl["fl_l_mm"])
    ns.FL_W = float(pl["fl_w_mm"])
    ns.FL_TOP_R = float(pl["fl_top_r_mm"])
    ns.NUT_OD = float(pl["nut_od_mm"])
    ns.NUT_ID = float(pl["nut_id_mm"])
    ns.NUT_T = float(pl["nut_t_mm"])
    ns.NUT_GAP = float(pl["nut_gap_mm"])
    ns.POCKET_D = float(pl["pocket_d_mm"])
    ns.POCKET_DEPTH = float(pl["pocket_depth_mm"])
    ns.PLATE_BOTTOM_Z = float(pl["plate_bottom_z_mm"])
    ns.SEAT_LIP_OD = float(pl["seat_lip_od_mm"])
    ns.SEAT_LIP_H = float(pl["seat_lip_h_mm"])
    ns.SEAT_Z = float(pl["seat_z_mm"])
    ns.P2_STEM_END_Z = float(pl["p2_stem_end_z_mm"])
    ns.FLAP_ZTOP = float(pl["flap_ztop_mm"])
    ns.FLAP_T = float(pl["flap_t_mm"])
    ns.FLAP_ZBOT = ns.FLAP_ZTOP - ns.FLAP_T
    ns.FGK_D = float(pl["fgk_d_mm"])
    ns.FGK_T_FREE = float(pl["fgk_t_free_mm"])
    ns.FGK_T = float(pl["fgk_t_assembled_mm"])
    ns.GASKET_SQUEEZE = float(pl["gasket_squeeze_nom_mm"])
    ns.GASKET_SHIMS = tuple(float(v) for v in pl["gasket_shim_options_mm"])

    # Latch, safety pin, hinge & widened right guide lug (P4, P6, P8..P10)
    ns.REL_PIN_POS = tuple(float(v) for v in pl["rel_pin_pos_mm"])
    ns.SAF_PIN_POS = tuple(float(v) for v in pl["saf_pin_pos_mm"])
    ns.HINGE_X = float(pl["hinge_pos_mm"][0])
    ns.HINGE_Z = float(pl["hinge_pos_mm"][1])
    ns.LUG_Y = tuple(tuple(float(x) for x in pair) for pair in pl["lug_y_mm"])
    ns.LUG_BOTTOM_Z = float(pl["lug_bottom_z_mm"])
    ns.TAB_BOTTOM_Z = float(pl["tab_bottom_z_mm"])
    ns.RP_TIP_Y = float(pl["rp_tip_y_mm"])
    ns.RP_ENG_END_Y = float(pl["rp_eng_end_y_mm"])
    ns.RP_EYE_Y0 = float(pl["rp_eye_y_mm"][0])
    ns.RP_EYE_Y1 = float(pl["rp_eye_y_mm"][1])
    ns.RP_EYE_D = ns.RP_EYE_Y1 - ns.RP_EYE_Y0
    ns.RP_RETRACT = float(pl["rp_retract_mm"])
    ns.SP_TIP_Y = float(pl["sp_tip_y_mm"])
    ns.SP_STRAIGHT_END_Y = float(pl["sp_straight_end_y_mm"])
    ns.SP_RING_Y0 = float(pl["sp_ring_y_mm"][0])
    ns.SP_RING_Y1 = float(pl["sp_ring_y_mm"][1])
    ns.SP_RING_D = float(pl["sp_ring_d_mm"])
    ns.FLAG = tuple(float(v) for v in pl["flag_dims_mm"])

    # Anti-jam symmetric servo linkage (P14, LINK-ROD)
    ns.SERVO_X_SHAFT = float(pl["servo_x_shaft_mm"])
    ns.SERVO_Y_SHAFT = float(pl["servo_y_shaft_mm"])
    ns.ARM_R = float(pl["arm_r_mm"])
    ns.ARM_CLOSED_DEG = float(pl["arm_closed_deg"])
    ns.ARM_OPEN_DEG = float(pl["arm_open_deg"])
    ns.ARM_Z_CENTER = float(pl["arm_z_center_mm"])
    ns.LINK_WIRE_D = float(pl["link_wire_d_mm"])

    # Straps aligned with Rev C S1 / S2 saddles
    ns.STRAP1_YU = tuple(float(v) for v in pl["strap1_yu_mm"])
    ns.STRAP2_YU = tuple(float(v) for v in pl["strap2_yu_mm"])

    # Redesigned fill & vent umbrella check valve (P11a..f)
    ns.F_BORE = float(pl["f_bore_mm"])
    ns.F_STEM_OD = float(pl["f_stem_od_mm"])
    ns.FILL_HOLE_D = float(pl["fill_hole_d_mm"])
    ns.F_FL_D = float(pl["f_fl_d_mm"])
    ns.F_FL_TOP_R = ns.R_IN - 1.2  # 1.2 mm structural wall for top fill flange (above water level)
    ns.F_GK_OD = float(pl["f_gk_od_mm"])
    ns.F_GK_ID = float(pl["fill_hole_d_mm"])
    ns.F_NUT_D = float(pl["f_nut_d_mm"])
    ns.F_NUT_ID = float(pl["f_stem_od_mm"])
    ns.F_CAP_D = float(pl["f_cap_d_mm"])
    ns.F_CAP_ID = float(pl["f_cap_id_mm"])
    ns.F_CAP_Z1 = float(pl["f_cap_z1_mm"])
    ns.F_STEM_TOP_Z = float(pl["f_stem_top_z_mm"])
    ns.F_SEAL_ID = float(pl["f_seal_id_mm"])
    ns.F_SEAL_OD = float(pl["f_seal_od_mm"])
    ns.F_VHOLES = int(pl["f_vholes"])
    ns.F_VHOLE_D = float(pl["f_vhole_d_mm"])
    ns.F_VHOLE_PCD = float(pl["f_vhole_pcd_mm"])
    ns.F_FLAP_D = float(pl["f_flap_d_mm"])
    ns.F_FLAP_T = float(pl["f_flap_t_mm"])
    ns.F_KNOB_T = float(pl["f_knob_t_mm"])
    ns.F_FLUTE_AT = ns.F_CAP_D / 2.0 + 0.3

    # Pod reference features for clearance checks
    ns.FLAPSTOP_X = tuple(float(v) for v in pod["flapstop_x_mm"])
    ns.FLAPSTOP_HALF_Y = float(pod["flapstop_half_y_mm"])
    ns.FLAPSTOP_Z = tuple(float(v) for v in pod["flapstop_z_mm"])
    ns.FLAG_HOLE_D = float(pod["flag_hole_d_mm"])

    # Material densities from config_revc.json
    ns.RHO = {
        "PETG": float(mats["PETG"]),
        "silicone": float(mats["silicone"]),
        "steel": float(mats["Steel"]),
        "EVA": float(mats["EVA"]),
        "nylon": 1.39,  # woven nylon RBF streamer (~0.50 g for 60x20x0.3 mm)
    }
    return ns


p = _build_params()

V = App.Vector
X, Y, Z = V(1, 0, 0), V(0, 1, 0), V(0, 0, 1)
base, axis = p.BOTTLE_BASE_X, p.AXIS_Z
xo, xf = p.OUT_X, p.FILL_X_C


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def disc(x, d, z0, z1, y=0):
    return Part.makeCylinder(d / 2, z1 - z0, V(x, y, z0))


def ring(x, d, inner, z0, z1):
    return disc(x, d, z0, z1).cut(disc(x, inner, z0 - 1, z1 + 1))


def pin(pos, d, y0, y1):
    return Part.makeCylinder(d / 2, y1 - y0, V(pos[0], y0, pos[1]), Y)


def coax(r, a=-50, b=250):
    return Part.makeCylinder(r, b - a, V(a, 0, axis), X)


def tank():
    # PET shell with spherical punt and plain neck / cap engagement.
    def profile(w):
        stations = [(a, r - w) for a, r in p.BOTTLE_PROFILE if a < p.NECK_Y0]
        stations[0] = (w, stations[0][1])
        rn = p.NECK_BORE_D / 2 if w else p.NECK_OD / 2
        stations += [(p.NECK_Y0, rn), (p.NECK_Y1, rn)]
        pts = [V(base + a, 0, axis + r) for a, r in [(w, 0)] + stations + [(p.NECK_Y1, 0), (w, 0)]]
        sphere_r = (p.PUNT_H ** 2 + p.PUNT_R ** 2) / (2 * p.PUNT_H)
        centre = V(base + p.PUNT_H - sphere_r, 0, axis)
        return Part.Face(Part.makePolygon(pts)).revolve(V(base, 0, axis), X).cut(
            Part.makeSphere(sphere_r + w, centre))
    inner = profile(p.WALL)
    shell = profile(0).fuse(coax(p.RING_D / 2, base + p.RING_Y0, base + p.RING_Y1)).cut(inner)
    shell = shell.cut(disc(xo, p.OUT_HOLE_D, axis - 50, axis - 30)).cut(
        disc(xf, p.FILL_HOLE_D, axis + 30, axis + 50))
    cap = coax(p.CAP_D / 2, base + p.CAP_Y0, base + p.CAP_Y1).cut(
        coax(p.NECK_OD / 2, base + p.CAP_Y0 - 1, base + p.NECK_Y1))
    return shell, cap, inner


def fill_cap():
    cap = disc(xf, p.F_CAP_D, p.F_CAP_Z0, p.F_CAP_Z1).cut(
        disc(xf, p.F_CAP_ID, p.F_CAP_Z0 - 1, p.F_CAP_Z1 - p.F_CAP_WALL))
    # Centre hole is for the umbrella stem, not a seventh vent.
    cuts = [disc(xf, p.F_FLAP_STEM_D + 0.1, -18, -5)]
    for n, d, r in ((p.F_FLUTES, p.F_FLUTE_R * 2, p.F_FLUTE_AT),
                    (p.F_VHOLES, p.F_VHOLE_D, p.F_VHOLE_PCD / 2)):
        for i in range(n):
            a = i * math.tau / n
            cuts.append(disc(xf + r * math.cos(a), d, -18, -5, r * math.sin(a)))
    return cap.cut(cuts).removeSplitter()


def inlet(cavity):
    shoulder = coax(p.GK_R_OUT)
    # Intersect with actual bottle inner cavity so heel taper at X=-20.1..-19.72 never overlaps PET shell.
    flange = disc(xf, p.F_FL_D, -27, -18).common(cavity).cut(coax(p.F_FL_TOP_R))
    flange = flange.fuse(disc(xf, p.F_STEM_OD, -23, p.F_STEM_TOP_Z)).cut(
        disc(xf, p.F_BORE, -30, -5)).removeSplitter()
    yield 'P11a-FILL-FLANGE', flange
    yield 'P11b-FILL-GASKET', ring(xf, p.F_GK_OD, p.F_GK_ID, -24, -16).common(shoulder).cut(coax(p.R_CYL))
    yield 'P11c-FILL-NUT', ring(xf, p.F_NUT_D, p.F_NUT_ID, -24, p.F_NUT_TOP_Z).cut(shoulder)
    yield 'P11d-FILL-CAP', fill_cap()
    z = p.F_CAP_Z1 - p.F_CAP_WALL
    yield 'P11e-FILL-SEAL', ring(xf, p.F_SEAL_OD, p.F_SEAL_ID, z - p.F_SEAL_T, z)
    yield 'P11f-UMBRELLA', disc(xf, p.F_FLAP_D, z - p.F_FLAP_T, z).fuse(
        disc(xf, p.F_FLAP_STEM_D, z, p.F_CAP_Z1)).fuse(
        disc(xf, p.F_KNOB_D, p.F_CAP_Z1, p.F_CAP_Z1 + p.F_KNOB_T)).removeSplitter()


def outlet():
    # P2-INNER-FLANGE: lowered 0.5 mm inner lip (R39.2 inside R39.7), Ø15 bore, Ø18 stem ending at -106.8.
    # Stem is trimmed cleanly by coax(FL_TOP_R) so the 2.0 mm bore entry fillet is clean, valid and
    # preserves 360-deg flange clamping around the Ø18.3 bottle hole.
    r, dx = p.FL_W / 2, (p.FL_L - p.FL_W) / 2
    flange = box(xo - dx, xo + dx, -r, r, -102, -95)
    for s in (-1, 1):
        flange = flange.fuse(disc(xo + s * dx, p.FL_W, -102, -95))
    flange = flange.common(coax(p.R_IN)).cut(coax(p.FL_TOP_R))
    stem = disc(xo, p.STEM_OD, p.P2_STEM_END_Z, -97.0).cut(coax(p.FL_TOP_R))
    body = flange.fuse(stem).cut(disc(xo, p.BORE_D, -111, -90)).removeSplitter()
    bore_edges = [
        e for e in body.Edges
        if e.BoundBox.ZMin > -99.5 and e.BoundBox.ZMax < -98.0
        and e.BoundBox.XMin >= xo - p.BORE_D / 2 - 0.05
        and e.BoundBox.XMax <= xo + p.BORE_D / 2 + 0.05
        and e.BoundBox.YMin >= -p.BORE_D / 2 - 0.05
        and e.BoundBox.YMax <= p.BORE_D / 2 + 0.05
    ]
    assert bore_edges, "P2 bore entry edge not found"
    yield 'P2-INNER-FLANGE', body.makeFillet(p.BORE_ENTRY_R, bore_edges)

    # P3-OUTER-GASKET
    yield 'P3-OUTER-GASKET', ring(xo, p.GK_OD, p.GK_ID, -105, -96).common(coax(p.GK_R_OUT)).cut(coax(p.GK_R_IN))

    # P4-BASE-PLATE: decoupled raised annular sealing lip (ID 15.0, OD 19.6, Z -107.5..-107.0, A=125.0 mm2),
    # internal side-accessible captive nut pocket (Ø24.0 x 3.5 mm above 1.5 mm bottom floor), widened right guide lug.
    zb = p.PLATE_BOTTOM_Z
    pocket_z0 = zb + 1.5  # -105.5: 1.5 mm solid bottom plate floor supporting the raised lip
    pocket_z1 = pocket_z0 + p.POCKET_DEPTH  # -102.0: 1.0..2.65 mm upper saddle ceiling above nut
    plate = disc(xo, p.PL_BODY_D, zb, -94).fuse(box(*p.WEB_X, -p.WEB_Y, p.WEB_Y, zb, zb + p.WEB_T))
    # Monolithic raised annular sealing lip protruding 0.50 mm below plate bottom (-107.0 -> -107.5)
    plate = plate.fuse(ring(xo, p.SEAT_LIP_OD, p.BORE_D, p.SEAT_Z, zb + 0.2))
    hinge = (p.HINGE_X, p.HINGE_Z)
    for a, b in p.LUG_Y:
        plate = plate.fuse(box(*p.LUG_X, a, b, p.LUG_BOTTOM_Z, zb + p.WEB_T))
    for a, b in p.KNUCKLE_Y:
        plate = plate.fuse(box(hinge[0] - p.KNUCKLE_D / 2, hinge[0] + p.KNUCKLE_D / 2, a, b, hinge[1], zb))
        plate = plate.fuse(pin(hinge, p.KNUCKLE_D, a, b))
    # Saddle cutout, Ø15.0 bore through raised lip, Ø18.4 stem clearance bore above plate bottom,
    # and Ø24.0 internal nut pocket with ±Y thumb/spanner access slots (X = xo +- 12).
    pocket_cut = disc(xo, p.POCKET_D, pocket_z0, pocket_z1).fuse(
        box(xo - p.POCKET_D / 2, xo + p.POCKET_D / 2, -20.0, 20.0, pocket_z0, pocket_z1))
    plate = plate.cut(coax(p.PL_SADDLE_R))
    plate = plate.cut(disc(xo, p.BORE_D, p.SEAT_Z - 1.0, zb + 0.5))
    plate = plate.cut(disc(xo, p.PL_HOLE_D, zb, -94.0))
    plate = plate.cut(pocket_cut)
    pinholes = [pin(hinge, p.HINGE_HOLE_D, -16, 16)] + [
        pin(pos, p.PIN_HOLE_D, -16, 16) for pos in (p.REL_PIN_POS, p.SAF_PIN_POS)
    ]
    yield 'P4-BASE-PLATE', plate.cut(pinholes).removeSplitter()

    # P5-NUT: sits inside P4 pocket above the raised lip floor, clamping P4 against P3 & bottle.
    yield 'P5-NUT', ring(xo, p.NUT_OD, p.NUT_ID, pocket_z0 + p.NUT_GAP, pocket_z0 + p.NUT_GAP + p.NUT_T)

    # P6-FLAP: updated Z coordinates + raised upper latch-tab boss (X=51.5..63.0, Z=-109.6..-108.0)
    # giving 1.95 mm upper ligament above pin holes while clearing P4 (-107.0) and P7-EVA (X>=64.0) by 1.0 mm.
    flap = disc(xo, p.FLAP_D, p.FLAP_ZBOT, p.FLAP_ZTOP)
    grid = disc(xo, p.FLAP_D - 2 * p.FLAP_RIM_W, p.FLAP_ZBOT - 1, p.FLAP_ZTOP - p.FLAP_SKIN)
    for rect in p.FLAP_KEEP:
        grid = grid.cut(box(*rect, p.FLAP_ZBOT - 2, p.FLAP_ZTOP + 1))
    w, t = p.FLAP_RIB_W / 2, p.FLAP_RIB_PITCH
    for i in (-1, 0, 1):
        grid = grid.cut(box(xo + i * t - w, xo + i * t + w, -20, 20, p.FLAP_ZBOT - 2, p.FLAP_ZTOP + 1))
        grid = grid.cut(box(xo - 20, xo + 20, i * t - w, i * t + w, p.FLAP_ZBOT - 2, p.FLAP_ZTOP + 1))
    flap = flap.cut(grid)
    flap = flap.fuse(box(*p.TAB_X, -p.TAB_HALF_Y, p.TAB_HALF_Y, p.TAB_BOTTOM_Z, p.FLAP_ZTOP))
    flap = flap.fuse(box(p.TAB_X[0], 63.0, -p.TAB_HALF_Y, p.TAB_HALF_Y, p.FLAP_ZTOP, -108.0))
    k = p.FLAP_KNUCKLE_HALF_Y
    flap = flap.fuse(box(xo + 12, p.HINGE_X, -k, k, p.FLAP_ZBOT, p.FLAP_ZTOP)).fuse(pin(hinge, p.KNUCKLE_D, -k, k))
    yield 'P6-FLAP', flap.cut(pinholes).removeSplitter()

    # P7-EVA: modeled at compressed assembled height 2.10 mm (3.00 mm free, 0.90 mm / 30% squeeze),
    # flush with P4 raised lip (-107.5) and 0.50 mm clear of P4 flat face (-107.0).
    yield 'P7-EVA', disc(xo, p.FGK_D, p.FLAP_ZTOP, p.FLAP_ZTOP + p.FGK_T)

    # P8-HINGE
    yield 'P8-HINGE', pin(hinge, p.HP_D, *p.HP_Y)


def _pin_with_eye(pos, d, y_shaft0, y_shaft1, y_eye_center, eye_od, eye_id, eye_t, collar_dir):
    """Build steel pin with planar-butt collar + eye ring (zero cylinder-cylinder STEP BOP issues)."""
    shaft = pin(pos, d, y_shaft0, y_shaft1)
    # Collar meets shaft circular end coplanarly; eye cylinder fuses cleanly to collar.
    if collar_dir > 0:
        cy0, cy1 = y_shaft1, y_eye_center - eye_id / 2.0 + 0.1
    else:
        cy0, cy1 = y_eye_center + eye_id / 2.0 - 0.1, y_shaft0
    collar = box(pos[0] - d / 2, pos[0] + d / 2, cy0, cy1, pos[1] - d / 2, pos[1] + d / 2)
    eye_out = disc(pos[0], eye_od, pos[1] - eye_t / 2, pos[1] + eye_t / 2, y_eye_center)
    eye_in = disc(pos[0], eye_id, pos[1] - d - 1, pos[1] + d + 1, y_eye_center)
    return shaft.fuse(collar).fuse(eye_out).cut(eye_in).removeSplitter()


def controls():
    # P9-LATCH: full left-lug engagement (-8.5 mm), right guide lug pass-through to 16.5 mm, eye 16.5..22.5 mm.
    p9_eye_y = (p.RP_EYE_Y0 + p.RP_EYE_Y1) / 2.0
    yield 'P9-LATCH', _pin_with_eye(
        p.REL_PIN_POS, p.RP_D, p.RP_TIP_Y, p.RP_ENG_END_Y,
        p9_eye_y, p.RP_EYE_D, 3.6, 1.6, collar_dir=+1)

    # P10-SAFETY: straight Ø2.0 mm shaft from +9.0 out to -56.0, Ø10 mm external pull ring (-66..-56) outside fuselage.
    p10_ring_y = (p.SP_RING_Y0 + p.SP_RING_Y1) / 2.0
    yield 'P10-SAFETY', _pin_with_eye(
        p.SAF_PIN_POS, p.SP_D, p.SP_STRAIGHT_END_Y, p.SP_TIP_Y,
        p10_ring_y, p.SP_RING_D, 7.6, 1.6, collar_dir=-1)

    # P10-FLAG: external 60 x 20 x 0.3 mm REMOVE BEFORE FLIGHT streamer outside the pull ring (removed in Main round).
    fl_len, fl_w, fl_t = p.FLAG
    y_flag_in = min(p.SP_RING_Y0, p.SP_RING_Y1) - 0.1
    yield 'P10-FLAG', box(
        p.SAF_PIN_POS[0] - fl_w / 2, p.SAF_PIN_POS[0] + fl_w / 2,
        y_flag_in - fl_len, y_flag_in,
        p.SAF_PIN_POS[1] - fl_t / 2, p.SAF_PIN_POS[1] + fl_t / 2)

    # P14-SERVO-ARM: symmetric ±45 deg sweep around X=58.0 (shaft at 66.11, 44.90, R=9.50 mm).
    sx, sy, az = p.SERVO_X_SHAFT, p.SERVO_Y_SHAFT, p.ARM_Z_CENTER
    a = math.radians(p.ARM_CLOSED_DEG)
    tx, ty = sx - p.ARM_R * math.cos(a), sy + p.ARM_R * math.sin(a)
    lo, hi = az - p.ARM_T / 2, az + p.ARM_T / 2
    arm = box(sx - p.ARM_R, sx, sy - p.ARM_W / 2, sy + p.ARM_W / 2, lo, hi)
    arm.rotate(V(sx, sy, az), Z, -p.ARM_CLOSED_DEG)
    arm = arm.fuse(disc(sx, 7.0, lo, hi, sy)).fuse(disc(tx, p.ARM_W, lo, hi, ty))
    yield 'P14-SERVO-ARM', arm.cut(disc(sx, p.MG90S['SPLINE_D'], lo - 1, hi + 1, sy)).cut(
        disc(tx, p.LINK_WIRE_D + 0.2, lo - 1, hi + 1, ty)).removeSplitter()
    yield 'SERVO-SHAFT', disc(sx, p.MG90S['SPLINE_D'], lo, -105.1, sy)

    # LINK-ROD: single free-pivoting Ø1.0 mm steel U-bend rod connecting P9 eye to P14 arm tip (no rigid LINK-SNAP!).
    ex, ey = p.REL_PIN_POS[0], p9_eye_y
    z_top = az + 2.0  # -109.0: clear above P14 (top -110.1) and P9 eye (top -110.2), below servo case (-105.1)
    z_bot = az - 1.4  # -112.4: engages cleanly through P14 & P9 eye with 0.1..1.3 mm radial clearance
    ux, uy = tx - ex, ty - ey
    link_len = math.hypot(ux, uy)
    ux, uy = ux / link_len, uy / link_len
    rb = 0.8
    p_a = V(ex, ey, z_bot)
    p_b = V(ex, ey, z_top - rb)
    p_bm = V(ex + rb * (1 - math.cos(math.pi / 4)) * ux,
             ey + rb * (1 - math.cos(math.pi / 4)) * uy,
             z_top - rb * (1 - math.sin(math.pi / 4)))
    p_c = V(ex + rb * ux, ey + rb * uy, z_top)
    p_d = V(tx - rb * ux, ty - rb * uy, z_top)
    p_dm = V(tx - rb * (1 - math.cos(math.pi / 4)) * ux,
             ty - rb * (1 - math.cos(math.pi / 4)) * uy,
             z_top - rb * (1 - math.sin(math.pi / 4)))
    p_e = V(tx, ty, z_top - rb)
    p_f = V(tx, ty, z_bot)
    path_wire = Part.Wire([
        Part.makeLine(p_a, p_b),
        Part.Arc(p_b, p_bm, p_c).toShape(),
        Part.makeLine(p_c, p_d),
        Part.Arc(p_d, p_dm, p_e).toShape(),
        Part.makeLine(p_e, p_f),
    ])
    prof = Part.Wire([Part.makeCircle(p.LINK_WIRE_D / 2.0, p_a, Z)])
    yield 'LINK-ROD', path_wire.makePipeShell([prof], True, True)

    # P13-STRAP-1 / P13-STRAP-2: upper wrap envelope aligned with Rev C S1 / S2 saddles.
    for i, (a0, b0) in enumerate([p.STRAP1_YU, p.STRAP2_YU], 1):
        wrap = coax(p.R_CYL + p.STRAP_T, base + a0, base + b0).cut(coax(p.R_CYL))
        yield 'P13-STRAP-' + str(i), wrap.common(box(-50, 220, -50, 50, axis, -10))


def full_water(cavity):
    # Solve for the horizontal free surface after hardware displacement.
    level = -23.5
    for _ in range(12):
        water = cavity.common(box(-50, 250, -50, 50, -120, level))
        err = water.Volume - p.WATER_ML * 1000
        if abs(err) < 0.05:
            return water
        level -= err / 6200.0
    raise ValueError(f'cannot fit requested water volume (err={err:.2f} mm3)')


def p2_cavity_cutter():
    """Outer obround envelope of P2-INNER-FLANGE extended past R_IN for a clean water-cavity cut."""
    r, dx = p.FL_W / 2, (p.FL_L - p.FL_W) / 2
    flange = box(xo - dx, xo + dx, -r, r, -102, -95)
    for s in (-1, 1):
        flange = flange.fuse(disc(xo + s * dx, p.FL_W, -102, -95))
    return flange.common(coax(p.R_IN + 0.5)).cut(coax(p.FL_TOP_R))


def build():
    shell, cap, cavity = tank()
    parts = [('BOTTLE', shell), ('BOTTLE-CAP', cap), *outlet(), *inlet(cavity), *controls()]
    for name, shape in parts:
        assert shape.isValid() and len(shape.Solids) == 1, name
        yield name, 'Reservoir', shape.Solids[0]
    p11a = [s for n, s in parts if n == 'P11a-FILL-FLANGE']
    cavity = cavity.cut([p2_cavity_cutter(), *p11a])
    yield 'WATER', 'Water', full_water(cavity).Solids[0]


def mass(name, shape):
    """Material, estimated grams. Split PET bottle/cap 20/2 g provisionally.
    Full-density prints. P7-EVA scaled to free uncompressed 3.0 mm pad mass.
    Shaft included in the bought servo. Safety pin + external RBF flag modeled
    in Qualifier state (removed before Main-round launch).
    """
    if name == 'WATER':
        return 'water', p.WATER_G
    if name == 'BOTTLE':
        return 'PET', p.BOTTLE_MASS_G - 2
    if name == 'BOTTLE-CAP':
        return 'plastic', 2.0
    if name.startswith('P13'):
        return 'hook-and-loop', p.STRAP_MASS_G
    if name == 'SERVO-SHAFT':
        return 'servo', 0.0
    if name == 'P10-FLAG':
        return 'nylon', shape.Volume * p.RHO['nylon'] / 1000.0
    if name == 'P7-EVA':
        return 'EVA', shape.Volume * (p.FGK_T_FREE / p.FGK_T) * p.RHO['EVA'] / 1000.0
    if name.startswith(('P3-', 'P11b-', 'P11e-', 'P11f-')):
        mat = 'silicone'
    elif name.startswith(('P8-', 'P9-', 'P10-', 'LINK-')):
        mat = 'steel'
    else:
        mat = 'PETG'
    return mat, shape.Volume * p.RHO[mat] / 1000.0


if __name__ == '__main__':
    for n, g, s in build():
        mat, mg = mass(n, s)
        print(f"{n:18s} valid={s.isValid()} solids={len(s.Solids)} vol={s.Volume:10.2f} mass={mg:7.3f}g CoM=({s.CenterOfMass.x:7.2f},{s.CenterOfMass.y:7.2f},{s.CenterOfMass.z:7.2f})")
