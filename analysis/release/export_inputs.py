"""Export the reservoir / release geometry for the MATLAB release analysis (data only, no calculation here).

    python analysis/release/export_inputs.py     ->  analysis/release/inputs.json

Geometry: aircraft/lib/res_params.py through revb_params (the rev B overrides; the reservoir has none), placed where the
rev B Fusion model puts the bottle (aircraft/model/check/bodies.json: BOTTLE bounding box gives the base X and the
axis Z). Flap and servo masses from bodies.json / FIXED_MASSES. Aero data: aircraft/key_numbers.json and
analysis/aero/results.json (AVL). Decisions: D-045 (drain <= 15 s, < 10 g at 0-3 deg), D-061 (flap stop 157 deg).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "aircraft", "lib"))
import paths  # noqa: E402
paths.setup()
from revb_params import RP, BP  # noqa: E402

B = {b["name"]: b for b in json.load(open(os.path.join(REPO, "aircraft", "model", "check", "bodies.json")))}
KN = json.load(open(os.path.join(REPO, "aircraft", "key_numbers.json")))
AVL = json.load(open(os.path.join(REPO, "analysis", "aero", "results.json")))

bb = B["BOTTLE"]["bb"]
flap_bb = B["FLAP"]["bb"]
data = dict(
    generated_by="analysis/release/export_inputs.py",
    frame="X aft from the wing LE, Y right, Z up; mm",
    bottle=dict(profile_outer=RP.BOTTLE_PROFILE, wall=RP.WALL, base_x=bb[0], axis_z=0.5 * (bb[4] + bb[5]),
                length=bb[1] - bb[0], punt_h=RP.PUNT_H, punt_r=RP.PUNT_R, neck_bore_d=RP.NECK_BORE_D,
                neck_y=[RP.NECK_Y0, RP.NECK_Y1], water_ml=RP.WATER_ML, water_g=RP.WATER_G,
                bottle_mass_g=RP.BOTTLE_MASS_G, x_cg_target=RP.X_CG, note="bottle profile (interp.) until measured"),
    outlet=dict(x=RP.OUT_X, bore_d=RP.BORE_D, stem_od=RP.STEM_OD, flange_top_r=RP.FL_TOP_R, flange_l=RP.FL_L,
                flange_w=RP.FL_W, seat_z=RP.SEAT_Z, out_hole_d=RP.OUT_HOLE_D, gasket_od=RP.GK_OD, gasket_id=RP.GK_ID,
                plate_body_d=RP.PL_BODY_D, pocket_d=RP.POCKET_D, nut_od=RP.NUT_OD, nut_id=RP.NUT_ID),
    flap=dict(d=RP.FLAP_D, t=RP.FLAP_T, z_top=RP.FLAP_ZTOP, z_bot=RP.FLAP_ZBOT, skin=RP.FLAP_SKIN,
              rib_w=RP.FLAP_RIB_W, rib_pitch=RP.FLAP_RIB_PITCH, mass_g=B["FLAP"]["mass_g"],
              x_range=[flap_bb[0], flap_bb[1]], tab_x=list(RP.TAB_X), tab_half_y=RP.TAB_HALF_Y,
              tab_bottom_z=RP.TAB_BOTTOM_Z, gasket_d=RP.FGK_D, gasket_t=RP.FGK_T,
              gasket_note="EVA closed-cell foam 2.0 mm, 0.10 g/cm3 (interp.)",
              open_angle_stop_deg=157.0, open_angle_param=RP.OPEN_ANGLE,
              open_angle_note="D-061: flap stop at the aft edge of the belly opening, flap stops at 157 deg"),
    hinge=dict(x=RP.HINGE_X, z=RP.HINGE_Z, pin_d=RP.HP_D, knuckle_d=RP.KNUCKLE_D, spring_g=RP.SPRING_G),
    latch=dict(release_pin=list(RP.REL_PIN_POS), safety_pin=list(RP.SAF_PIN_POS), pin_d=RP.RP_D,
               hole_d=RP.PIN_HOLE_D, lug_x=list(RP.LUG_X), lug_y=[list(v) for v in RP.LUG_Y],
               lug_bottom_z=RP.LUG_BOTTOM_Z, rp_tip_y=RP.RP_TIP_Y, rp_eng_end_y=RP.RP_ENG_END_Y,
               rp_retract=RP.RP_RETRACT, sp_tip_y=RP.SP_TIP_Y, flag=list(RP.FLAG)),
    servo=dict(model="MG90S", mass_g=RP.SERVO_MASS_G, shaft_x=RP.SERVO_X_SHAFT, shaft_y=RP.SERVO_Y_SHAFT,
               arm_r=RP.ARM_R, arm_closed_deg=RP.ARM_CLOSED_DEG, link_wire_d=RP.LINK_WIRE_D,
               arm_z=RP.ARM_Z_CENTER, dims=RP.MG90S),
    vent=dict(x=RP.FILL_X_C, hole_d=RP.F_VHOLE_D, holes=RP.F_VHOLES, hole_pcd=RP.F_VHOLE_PCD,
              umbrella_d=RP.F_FLAP_D, umbrella_t=RP.F_FLAP_T, cap_d=RP.F_CAP_D, cap_z=[RP.F_CAP_Z0, RP.F_CAP_Z1],
              fill_bore=RP.F_BORE, seal=[RP.F_SEAL_ID, RP.F_SEAL_OD, RP.F_SEAL_T]),
    belly=dict(z=RP.BELLY_Z, t=RP.BELLY_T, floor_z=RP.FLOOR_Z, hole=list(RP.FLOOR_HOLE_RECT),
               flap_stop=list(BP.FLAP_STOP_PLY)),
    saddles=dict(s1_yu=list(RP.S1_YU), s2_yu=list(RP.S2_YU), strap1_yu=list(RP.STRAP1_YU),
                 strap2_yu=list(RP.STRAP2_YU), stop_t=RP.STOP_T, stop_gap=RP.STOP_GAP, stop_hole_d=RP.STOP_HOLE_D,
                 stop_z=list(RP.STOP_Z)),
    mass=dict(empty_g=KN["mass"]["empty_g"], water_g=KN["mass"]["water_g"], loaded_g=KN["mass"]["loaded_g"],
              cg_empty_x=KN["mass"]["cg_empty_x_mm"], cg_loaded_x=KN["mass"]["cg_loaded_x_mm"],
              reservoir_group_g=KN["mass"]["groups_g"]["Reservoir"]),
    aero=dict(x_np=KN["aero"]["neutral_point_x_mm"], sm_pct=KN["aero"]["static_margin_pct"], chord=KN["dimensions"]["chord_mm"],
              S=KN["dimensions"]["wing_area_m2"], CLa=AVL["stab_cruise"]["CLa"], Cma=AVL["stab_cruise"]["Cma"],
              Cmq=AVL["stab_cruise"]["Cmq"], Vh=KN["dimensions"]["Vh"], tail_arm_h_mm=KN["dimensions"]["tail_arm_h_mm"],
              stab_area=KN["dimensions"]["stab_area_m2"], stab_span_mm=KN["dimensions"]["stab_span_mm"],
              cruise_loaded=KN["aero"]["cruise_loaded"], cruise_empty=KN["aero"]["cruise_empty"],
              trim=AVL["trim"]),
)
with open(os.path.join(HERE, "inputs.json"), "w") as f:
    json.dump(data, f, indent=1)
print("inputs.json written: bottle base X %.1f, axis Z %.1f, flap %.2f g" % (bb[0], data["bottle"]["axis_z"],
                                                                             B["FLAP"]["mass_g"]))
