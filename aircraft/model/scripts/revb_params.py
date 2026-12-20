"""Rev C parameter overrides backed by aircraft/config_revc.json (via aircraft/lib/revc_config.py).

The immutable Rev A/B parameter files (bal_params, wing_params, fus_params, res_params) stay untouched as reference.
All airframe CAD scripts (pod.py, wing.py, tail.py, linkage.py, jigs.py) import BP, WP, FP, RP and CFG from here so
every dimension comes from the single source of truth in aircraft/config_revc.json."""
import os
import sys
import types

_LIB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "lib"))
if _LIB_DIR not in sys.path:
    sys.path.insert(0, _LIB_DIR)

from revc_config import CFG
import bal_params as _BP
import fus_params as _FP
import res_params as _RP
import wing_params as _WP

_MAT = CFG["materials"]
_POD = CFG["pod"]
_PAY = CFG["payload"]
_TAIL = CFG["tail"]
_WING = CFG["wing"]

STOCK_T = float(_MAT["single_stock_t_mm"])          # the one balsa stock and the one birch-ply stock (1.5 mm)


def _copy(mod, **over):
    ns = types.SimpleNamespace(**{k: getattr(mod, k) for k in dir(mod) if not k.startswith("__")})
    for k, v in over.items():
        if not hasattr(ns, k):
            raise KeyError("override of an unknown parameter: %s.%s" % (mod.__name__, k))
        setattr(ns, k, v)
    ns.__name__ = mod.__name__ + " (Rev C overrides)"
    return ns


_BOTTLE_BASE_X = float(_PAY["bottle_base_x_mm"])
_STOP_T = float(_POD["stop_thickness_mm"])
_STOP_GAP = float(_POD["stop_gap_mm"])
_STOP_X = (_BOTTLE_BASE_X - _STOP_GAP - _STOP_T, _BOTTLE_BASE_X - _STOP_GAP)
_NOSE_KINK = _STOP_X[0]
_S2_YU = tuple(float(v) for v in _POD["saddle2_yu_mm"])
_SADDLE2_X = (_BOTTLE_BASE_X + _S2_YU[0], _BOTTLE_BASE_X + _S2_YU[1])

RP = _copy(_RP,
           AXIS_Z=float(_PAY["axis_z_mm"]),
           OUT_X=float(_PAY["out_x_mm"]),
           REL_PIN_POS=tuple(float(v) for v in _PAY["rel_pin_pos_mm"]),
           SAF_PIN_POS=tuple(float(v) for v in _PAY["saf_pin_pos_mm"]),
           HINGE_X=float(_PAY["hinge_pos_mm"][0]),
           HINGE_Z=float(_PAY["hinge_pos_mm"][1]),
           SERVO_X_SHAFT=float(_PAY["servo_x_shaft_mm"]),
           SERVO_Y_SHAFT=float(_PAY["servo_y_shaft_mm"]),
           ARM_R=float(_PAY["arm_r_mm"]),
           ARM_Z_CENTER=float(_PAY["arm_z_center_mm"]),
           S2_YU=_S2_YU,
           STRAP1_YU=tuple(float(v) for v in _PAY["strap1_yu_mm"]),
           STRAP2_YU=tuple(float(v) for v in _PAY["strap2_yu_mm"]),
           STOP_T=_STOP_T,
           STOP_GAP=_STOP_GAP)

FP = _copy(_FP,
           BOTTLE_BASE_X=_BOTTLE_BASE_X,
           TRAY_Z=float(_POD["tray_z_mm"]),
           BATT_XC=float(_POD["batt_xc_nominal_mm"]),
           BATT_XC_RANGE=tuple(float(v) for v in _POD["batt_xc_range_mm"]),
           ESC_X0=float(_POD["esc_x0_mm"]),
           RX=tuple(float(v) for v in _POD["rx_dims_mm"]),          # (L_x, W_y, H_z) for FS-iA6B
           STOP_X=_STOP_X,
           SADDLE2_X=_SADDLE2_X,
           POCKET_X=tuple(float(v) for v in _POD["servo_pocket_x_mm"]),
           POCKET_Z=tuple(float(v) for v in _POD["servo_pocket_z_mm"]),
           REL_PIN_POS=RP.REL_PIN_POS,
           SAF_PIN_POS=RP.SAF_PIN_POS,
           FLAG_HOLE_D=float(_POD["flag_hole_d_mm"]),
           SERVO_X_SHAFT=RP.SERVO_X_SHAFT,
           SERVO_Y_SHAFT=RP.SERVO_Y_SHAFT,
           ARM_R=RP.ARM_R,
           ARM_Z_CENTER=RP.ARM_Z_CENTER)

_PLAN = [(_BP.X_FRONT, 28.0), (_NOSE_KINK, FP.Y_LIMIT), (_BP.AFT_KINK, FP.Y_LIMIT), (_BP.X_END, 30.0)]
_BOTTOM = [(_BP.X_FRONT, -78.0), (_NOSE_KINK, FP.BELLY_Z), (_BP.AFT_KINK, FP.BELLY_Z), (_BP.X_END, -62.0)]
_TOP = ([(_BP.X_FRONT, -22.0), (_NOSE_KINK, -5.0), (2.0, -5.0)]
        + [(x, z - _BP.SEAT_GAP) for x, z in _BP.WING_LOWER[1:]]
        + [(_BP.X_END, -16.5)])

BP = _copy(_BP,
           NOSE_KINK=_NOSE_KINK,
           PLAN=_PLAN,
           BOTTOM=_BOTTOM,
           TOP=_TOP,
           T_SIDE_IN=STOCK_T,
           TRAY_T=float(_POD["tray_t_mm"]),
           TRAY_X=(float(_POD["tray_x0_mm"]), _NOSE_KINK - 0.03),
           BATT_XC_RANGE=tuple(float(v) for v in _POD["batt_xc_range_mm"]),
           STOP_SPOKE=float(_POD["stop_spoke_mm"]),
           T_HATCH=STOCK_T,
           RX_X0=float(_POD["rx_x0_mm"]),
           FIREWALL_X=tuple(float(v) for v in _POD["firewall_x_mm"]),
           NOSE_RING_X=tuple(float(v) for v in _POD["nose_ring_x_mm"]),
           FLAP_STOP_PLY=(float(_POD["flapstop_x_mm"][0]), float(_POD["flapstop_x_mm"][1]),
                          float(_POD["flapstop_half_y_mm"]),
                          float(_POD["flapstop_z_mm"][1] - _POD["flapstop_z_mm"][0])))

WP = _copy(_WP,
           RIB_C=(_WP.RIB_C[0], 2 * STOCK_T),
           RIBS=[(y, STOCK_T if abs(t - 2.0) < 1e-6 else t) for y, t in _WP.RIBS],
           AIL_RIB_T=STOCK_T,
           TIP_RIB=(_WP.HALF_SPAN - 2 * STOCK_T + STOCK_T / 2, STOCK_T),
           TIP_CAP=(_WP.HALF_SPAN - STOCK_T, _WP.HALF_SPAN),
           Y_END=_WP.HALF_SPAN - STOCK_T,
           REAR_WEB_Y=165.0 - STOCK_T / 2)

SIDE_HEX = bool(_POD["side_hex"])

# Former layers and material (Rev C: FS upgraded to 3 x 1.5 mm crossed birch ply, 0/90/0)
FORMER = {"N1": (3, "balsa_med"), "N2": (3, "balsa_med"), "FS": (int(_POD["stop_layers"]), "ply"),
          "B1": (3, "balsa_med"), "B2": (3, "balsa_med"), "B4": (3, "balsa_med"),
          "BH": (4, "balsa_med"), "EF": (3, "balsa_med")}

# Floor bearing pads under the saddle feet: birch 1.5 mm, 15 mm wide on the skid line
PAD_W = 15.0
PAD_X = {"S1": (-8.0, 32.0), "S2": tuple(float(v) for v in _POD["pad_s2_x_mm"])}

# laminated balsa / birch parts: name -> list of layers, each (grain axis 'u' | 'v', split) where split is None,
# ('u', [cuts]) or ('v', [cuts]): the layer is cut into pieces at those local coordinates (pieces <= 100 mm across the
# grain on the 100 mm balsa sheet); joints are staggered between layers. Filled in by pod.py / wing.py / tail.py.
