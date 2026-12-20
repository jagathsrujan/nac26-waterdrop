"""Comprehensive Rev C Payload & Release physics, tolerance stack, seal mechanics,
anti-jam linkage, Roark umbrella check-valve, drain matrix, and wet-test generator.

Single source of truth: aircraft/config_revc.json via aircraft/lib/revc_config.py
and measured FreeCAD geometry in aircraft/freecad/out/Payload.json.

Every material allowable, foam stiffness curve, friction coefficient and wall-film
value is cited or explicitly labeled as an estimate; no physical tests have been run yet.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "aircraft" / "lib"))
sys.path.insert(0, str(REPO / "abstract" / "style"))

from revc_config import CFG
import res_params as rp
import figstyle as FS

OUT_DIR = Path(__file__).resolve().parent
FIG_DIR = OUT_DIR / "fig_revc"
FIG_DIR.mkdir(parents=True, exist_ok=True)
OUT_JSON = OUT_DIR / "revc_release_results.json"


# ---------------------------------------------------------------------------
# 1. Exact Roark annular circular plate solver (inner clamped, outer free)
# ---------------------------------------------------------------------------
def roark_annular_deflection(a_m: float, b_m: float, t_m: float, E_Pa: float,
                             nu: float, q_Pa: float) -> float:
    """Exact axisymmetric biharmonic solution for an annular plate of outer radius a,
    clamped at inner radius b (w(b)=0, w'(b)=0), free at outer radius a (Mr(a)=0, Vr(a)=0),
    under uniform pressure q over [b, a]. Returns outer edge deflection w(a) in meters.

    General solution:
        w(r) = (q * r^4) / (64 D) + c1 + c2 * ln(r) + c3 * r^2 + c4 * r^2 * ln(r)
    """
    D = E_Pa * (t_m ** 3) / (12.0 * (1.0 - nu ** 2))
    # Derivatives of basis functions [1, ln(r), r^2, r^2 ln(r)] and particular p(r) = q r^4 / (64 D):
    # w'(r):  [0, 1/r, 2r, r(2 ln r + 1)] + q r^3 / (16 D)
    # w''(r): [0, -1/r^2, 2, 2 ln r + 3] + 3 q r^2 / (16 D)
    # L(w) = (1/r) d/dr(r w') = [0, 0, 4, 4 ln r + 4] + q r^2 / (4 D)
    # dL/dr = [0, 0, 0, 4/r] + q r / (2 D)  (proportional to shear Vr = -D dL/dr)
    # Note: Vr(a) = 0 => dL/dr(a) = 0 => 4 c4 / a + q a / (2 D) = 0 => c4 = -q a^2 / (8 D)
    c4 = -q_Pa * (a_m ** 2) / (8.0 * D)

    # Solve remaining 3x3 for [c1, c2, c3]:
    # (1) w(b) = 0
    # (2) w'(b) = 0
    # (3) Mr(a) = -D (w''(a) + nu/a w'(a)) = 0
    ln_b = math.log(b_m)
    ln_a = math.log(a_m)

    A = np.array([
        [1.0, ln_b, b_m ** 2],
        [0.0, 1.0 / b_m, 2.0 * b_m],
        [0.0, (-1.0 + nu) / (a_m ** 2), 2.0 * (1.0 + nu)],
    ], dtype=float)

    rhs = np.array([
        -(q_Pa * b_m ** 4 / (64.0 * D) + c4 * (b_m ** 2) * ln_b),
        -(q_Pa * b_m ** 3 / (16.0 * D) + c4 * b_m * (2.0 * ln_b + 1.0)),
        -(q_Pa * (a_m ** 2) * (3.0 + nu) / (16.0 * D)
          + c4 * ((2.0 * ln_a + 3.0) + nu * (2.0 * ln_a + 1.0))),
    ], dtype=float)

    c1, c2, c3 = np.linalg.solve(A, rhs)
    w_a = (q_Pa * (a_m ** 4) / (64.0 * D)
           + c1 + c2 * ln_a + c3 * (a_m ** 2) + c4 * (a_m ** 2) * ln_a)
    return float(abs(w_a))


def gent_modulus_Pa(shore_a: float) -> float:
    """Gent (1958) empirical relation from Shore A durometer to Young's modulus (Pa)."""
    e_mpa = (0.0981 * (56.0 + 7.62336 * shore_a)) / (0.137505 * (254.0 - 2.54 * shore_a))
    return e_mpa * 1e6


# ---------------------------------------------------------------------------
# 2. EVA closed-cell foam piecewise stress-strain curve (ISO 7214)
# ---------------------------------------------------------------------------
def eva_stress_kPa(strain: float, sig25_kPa: float, sig50_kPa: float) -> float:
    """Piecewise-smooth compressive stress (kPa) vs engineering strain (0..0.75)
    anchored to ISO 7214 25% and 50% compression-deflection data (Zotefoams Evazote).
    Uses linear elastic region up to 25%, quadratic-hardening transition 25..50%,
    and densification stiffening above 50%.
    """
    if strain <= 0.0:
        return 0.0
    if strain <= 0.25:
        return sig25_kPa * (strain / 0.25)
    if strain <= 0.50:
        u = (strain - 0.25) / 0.25
        # Smooth blend matching value at 0.25 and 0.50 with monotonic slope
        return sig25_kPa + (sig50_kPa - sig25_kPa) * (0.7 * u + 0.3 * u * u)
    # Above 50% densification (exponential/quadratic rise)
    u = (strain - 0.50) / 0.25
    slope50 = (sig50_kPa - sig25_kPa) * 1.3
    return sig50_kPa + slope50 * u + sig50_kPa * 1.2 * u * u


def flap_bending_stiffness_N_per_mm(pl: dict) -> float:
    """PETG ribbed flap bending stiffness k_flap (N/mm) at bore center X=80
    simply supported between hinge (X=100) and release pin (X=58)."""
    E_petg = 2.0e9  # Pa (est., PETG filament datasheets 1.8-2.1 GPa)
    b_flap = 0.8 * rp.FLAP_D / 1000.0
    skin = rp.FLAP_SKIN / 1000.0
    t_tot = pl["flap_t_mm"] / 1000.0
    rw = rp.FLAP_RIB_W / 1000.0
    pitch = rp.FLAP_RIB_PITCH / 1000.0
    nr = max(int(b_flap // pitch), 1)
    hr = t_tot - skin
    A1 = b_flap * skin
    y1 = skin / 2.0
    A2 = nr * rw * hr
    y2 = skin + hr / 2.0
    yc = (A1 * y1 + A2 * y2) / (A1 + A2)
    Ix = (b_flap * skin ** 3 / 12.0 + A1 * (y1 - yc) ** 2
          + nr * rw * hr ** 3 / 12.0 + A2 * (y2 - yc) ** 2)
    EI = E_petg * Ix
    l_pin = (pl["hinge_pos_mm"][0] - pl["rel_pin_pos_mm"][0]) / 1000.0  # 42 mm
    b_load = (pl["hinge_pos_mm"][0] - pl["out_x_mm"]) / 1000.0           # 20 mm
    a_load = l_pin - b_load                                              # 22 mm
    k_flap_N_m = 3.0 * EI * l_pin / (a_load ** 2 * b_load ** 2)
    return k_flap_N_m / 1000.0  # N/mm


def solve_seal_equilibrium(delta_lip_geom_mm: float, lip_h_mm: float, t_free_mm: float,
                           A_lip_mm2: float, A_outer_mm2: float, k_flap_N_mm: float,
                           sig25_kPa: float, sig50_kPa: float) -> dict:
    """Solve coupled nonlinear equilibrium between EVA foam pad (lip zone + optional outer plate zone)
    and bending compliance of the PETG flap:
        delta_lip_eff = delta_lip_geom - F_total / k_flap
        delta_outer_eff = max(0, delta_lip_eff - lip_h_mm)
    where F_total = sigma(eps_lip)*A_lip + sigma(eps_outer)*A_outer.
    Returns lip compression, contact stress, lip force, outer force, total force, flap deflection.
    """
    if delta_lip_geom_mm <= 0.0:
        return dict(delta_lip_eff_mm=0.0, strain_lip_pct=0.0, sigma_lip_kPa=0.0,
                    F_lip_N=0.0, delta_outer_eff_mm=0.0, sigma_outer_kPa=0.0,
                    F_outer_N=0.0, F_total_N=0.0, flap_deflection_mm=0.0)

    def residual(d_lip):
        s_lip = d_lip / t_free_mm
        sig_l = eva_stress_kPa(s_lip, sig25_kPa, sig50_kPa)
        F_l = sig_l * 1e-3 * A_lip_mm2  # kPa * mm^2 * 1e-3 = N
        d_out = max(0.0, d_lip - lip_h_mm)
        s_out = d_out / t_free_mm
        sig_o = eva_stress_kPa(s_out, sig25_kPa, sig50_kPa)
        F_o = sig_o * 1e-3 * A_outer_mm2
        return d_lip + (F_l + F_o) / k_flap_N_mm - delta_lip_geom_mm

    lo, hi = 0.0, delta_lip_geom_mm
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if residual(mid) > 0.0:
            hi = mid
        else:
            lo = mid
    d_lip = 0.5 * (lo + hi)
    s_lip = d_lip / t_free_mm
    sig_l = eva_stress_kPa(s_lip, sig25_kPa, sig50_kPa)
    F_l = sig_l * 1e-3 * A_lip_mm2
    d_out = max(0.0, d_lip - lip_h_mm)
    s_out = d_out / t_free_mm
    sig_o = eva_stress_kPa(s_out, sig25_kPa, sig50_kPa)
    F_o = sig_o * 1e-3 * A_outer_mm2
    F_tot = F_l + F_o
    return dict(
        delta_lip_eff_mm=round(d_lip, 4),
        strain_lip_pct=round(s_lip * 100.0, 2),
        sigma_lip_kPa=round(sig_l, 2),
        F_lip_N=round(F_l, 3),
        delta_outer_eff_mm=round(d_out, 4),
        sigma_outer_kPa=round(sig_o, 2),
        F_outer_N=round(F_o, 3),
        F_total_N=round(F_tot, 3),
        flap_deflection_mm=round(F_tot / k_flap_N_mm, 4),
    )


# ---------------------------------------------------------------------------
# 3. Exact slice-based drain & residual physics engine
# ---------------------------------------------------------------------------
def build_bottle_slices(base_x: float):
    dx = 0.25
    profile = np.array(rp.BOTTLE_PROFILE, dtype=float)
    u = np.arange(dx / 2.0, profile[-1, 0], dx)
    r_in = np.interp(u, profile[:, 0], profile[:, 1]) - rp.WALL
    r_in[u > rp.NECK_Y0] = rp.NECK_BORE_D / 2.0
    R_punt = (rp.PUNT_H ** 2 + rp.PUNT_R ** 2) / (2.0 * rp.PUNT_H)
    r_p = np.sqrt(np.maximum(0.0, R_punt ** 2 - (R_punt - rp.PUNT_H + u) ** 2))
    r_p[u >= rp.PUNT_H] = 0.0
    x = u + base_x
    inner_area_m2 = (np.sum(2.0 * np.pi * r_in) * dx + math.pi * (r_in[0] ** 2 + r_in[-1] ** 2)) * 1e-6
    inner_vol_ml = float(np.sum(math.pi * (r_in ** 2 - r_p ** 2)) * dx / 1000.0)
    return dict(x=x, dx=dx, r=r_in, rp=r_p, inner_area_m2=float(inner_area_m2), inner_vol_ml=inner_vol_ml)


def _seg_area(a: np.ndarray, h: np.ndarray) -> np.ndarray:
    d = np.clip(h, -a, a)
    return a * a * np.arccos(-d / np.maximum(a, 1e-10)) + d * np.sqrt(np.maximum(0.0, a * a - d * d))


def simulate_drain(slices: dict, axis_z: float, xo: float, bore_d_mm: float,
                   fl_top_r_mm: float, seat_z_mm: float, av_mm2: float,
                   pitch_deg: float, load_g: float, cd: float, p_crack_Pa: float,
                   water_ml: float = 1000.0, rho_w: float = 996.0,
                   rho_a: float = 1.15, cd_v: float = 0.60,
                   vented: bool = True, return_trace: bool = False) -> dict:
    """Midpoint volume quadrature drain integration with vent orifice loss, cracking pressure,
    circular-crest weir transition, and Wallis flooding (glug) floor."""
    c = math.cos(math.radians(pitch_deg))
    s = math.sin(math.radians(pitch_deg))
    lip = (axis_z - fl_top_r_mm) * c - xo * s - (bore_d_mm / 2.0) * abs(s)
    exit_z = seat_z_mm * c - xo * s

    x, r, rp_arr, dx = slices["x"], slices["r"], slices["rp"], slices["dx"]
    levels = np.arange(lip, -8.0, 0.025)
    volumes = []
    for chunk in np.array_split(levels, 24):
        h = (chunk[:, None] + x * s) / c - axis_z
        volumes.extend(np.sum(_seg_area(r, h) - _seg_area(rp_arr, h), axis=1) * dx)
    volumes = np.asarray(volumes, dtype=float)

    res_vol_mm3 = float(volumes[0])
    residual_g = res_vol_mm3 * rho_w * 1e-6

    v_start = water_ml * 1000.0
    v_end = res_vol_mm3 + 2.0e6 / rho_w  # within 2 g of undrainable puddle
    v_grid = np.linspace(v_end, v_start, 20001)
    v_mid = 0.5 * (v_grid[1:] + v_grid[:-1])
    h_mid = np.interp(v_mid, volumes, levels)

    g = 9.81 * load_g
    bore = bore_d_mm / 1000.0
    ao = math.pi * bore * bore / 4.0
    av = av_mm2 * 1e-6

    he = np.maximum(0.0, (h_mid - exit_z) / 1000.0)
    hl = np.maximum(0.0, (h_mid - lip) / 1000.0)

    if vented and av > 0:
        loss_ratio = (rho_a / rho_w) * ((cd * ao) / (cd_v * av)) ** 2
        qv = cd * ao * np.sqrt(np.maximum(0.0, 2.0 * (g * he - p_crack_Pa / rho_w)) / (1.0 + loss_ratio))
    else:
        qv = np.zeros_like(he)

    qg = (0.725 / (1.0 + math.sqrt(rho_a / rho_w))) ** 2 * math.sqrt(g * bore) * ao
    qo = np.maximum(qv, np.minimum(qg, cd * ao * np.sqrt(2.0 * g * he)))
    qw = 0.60 * (2.0 / 3.0) * math.sqrt(2.0 * g) * math.pi * bore * (hl ** 1.5)
    q = np.maximum(np.minimum(qo, qw), 1e-12)

    dt = np.diff(v_grid) * 1e-9 / q
    # Integrate backward from full (index -1) to empty (index 0)
    t_cum = np.concatenate([[0.0], np.cumsum(dt[::-1])])
    v_desc = v_grid[::-1]
    t_drain = float(t_cum[-1])

    # Time to 95% of drainable volume
    v_95 = v_start - 0.95 * (v_start - res_vol_mm3)
    t_95 = float(np.interp(v_95, v_desc[::-1], t_cum[::-1]))

    # Drainable water left at 15 s
    if t_drain <= 15.0:
        left_15s_g = 0.0
    else:
        v_at_15 = float(np.interp(15.0, t_cum, v_desc))
        left_15s_g = max(0.0, (v_at_15 - res_vol_mm3) * rho_w * 1e-6)

    out = dict(
        pitch_deg=pitch_deg,
        load_g=load_g,
        Cd=cd,
        p_crack_Pa=p_crack_Pa,
        t_drain_s=round(t_drain, 3),
        t_95pct_s=round(t_95, 3),
        residual_puddle_g=round(residual_g, 3),
        drainable_left_at_15s_g=round(left_15s_g, 3),
    )
    if return_trace:
        idx = np.linspace(0, len(t_cum) - 1, 250).astype(int)
        out["trace_t_s"] = [round(float(val), 3) for val in t_cum[idx]]
        out["trace_m_g"] = [round(float(val * rho_w * 1e-6), 2) for val in v_desc[idx]]
    return out


def residual_vs_pitch(slices: dict, axis_z: float, xo: float, bore_d_mm: float,
                      fl_top_r_mm: float, pitches_deg: np.ndarray, rho_w: float = 996.0) -> np.ndarray:
    x, r, rp_arr, dx = slices["x"], slices["r"], slices["rp"], slices["dx"]
    out = []
    for pitch in pitches_deg:
        c = math.cos(math.radians(float(pitch)))
        s = math.sin(math.radians(float(pitch)))
        lip = (axis_z - fl_top_r_mm) * c - xo * s - (bore_d_mm / 2.0) * abs(s)
        h = (lip + x * s) / c - axis_z
        vol = float(np.sum(_seg_area(r, h) - _seg_area(rp_arr, h)) * dx)
        out.append(vol * rho_w * 1e-6)
    return np.asarray(out, dtype=float)


# ---------------------------------------------------------------------------
# 4. Main Rev C release physics execution
# ---------------------------------------------------------------------------
def run_all():
    pl = CFG["payload"]
    comp = CFG["competition"]
    pr = CFG["propulsion_and_radio"]

    rho_w = float(comp["water_g"]) / float(comp["water_ml"]) * 1000.0  # 996 kg/m^3
    rho_a = float(comp["rho_venue_chennai"])                           # 1.15 kg/m^3
    g0 = 9.81

    # --- A. Mass accounting from Payload.json ---
    payload_json_path = REPO / "aircraft" / "freecad" / "out" / "Payload.json"
    pj = json.loads(payload_json_path.read_text(encoding="utf-8"))
    part_map = {r["body"]: r for r in pj["parts"]}

    ground_ids = {"P10-SAFETY", "P10-FLAG"}
    hw_parts = [r for r in pj["parts"] if r["path"] != "Water"]
    qual_dry_g = sum(r["mass_g"] for r in hw_parts)
    qual_x = sum(r["mass_g"] * r["xyz_mm"][0] for r in hw_parts) / qual_dry_g

    flight_parts = [r for r in hw_parts if r["body"] not in ground_ids]
    flight_dry_g = sum(r["mass_g"] for r in flight_parts)
    flight_x = sum(r["mass_g"] * r["xyz_mm"][0] for r in flight_parts) / flight_dry_g

    kick_spring_g = 0.20  # from config_revc.json reconciled_allowances
    water_row = part_map["WATER"]

    mass_accounting = dict(
        source=str(payload_json_path.relative_to(REPO)),
        qualifier_cad_dry_g=round(qual_dry_g, 3),
        qualifier_cad_dry_with_spring_g=round(qual_dry_g + kick_spring_g, 3),
        qualifier_dry_cg_x_mm=round(qual_x, 3),
        main_round_flight_dry_g=round(flight_dry_g, 3),
        main_round_flight_dry_with_spring_g=round(flight_dry_g + kick_spring_g, 3),
        main_round_dry_cg_x_mm=round(flight_x, 3),
        removed_for_main_round_g=dict(
            P10_SAFETY=round(part_map["P10-SAFETY"]["mass_g"], 3),
            P10_FLAG=round(part_map["P10-FLAG"]["mass_g"], 3),
            total_removed_g=round(part_map["P10-SAFETY"]["mass_g"] + part_map["P10-FLAG"]["mass_g"], 3),
        ),
        water_ml=round(water_row["vol_mm3"] / 1000.0, 4),
        water_g=round(water_row["mass_g"], 3),
        water_com_mm=[round(v, 3) for v in water_row["xyz_mm"]],
    )

    # --- B. Z-Axis Tolerance Stack & Coupled Foam-Flap Seal Analysis ---
    A_lip_mm2 = math.pi / 4.0 * (pl["seat_lip_od_mm"] ** 2 - pl["bore_d_mm"] ** 2)   # 125.004 mm^2
    A_outer_full_mm2 = math.pi / 4.0 * (pl["fgk_d_mm"] ** 2 - pl["seat_lip_od_mm"] ** 2)  # 502.53 mm^2
    # Trimmed-pad option (Ø22.0 mm pad overhanging Ø19.6 lip by 1.2 mm radially -> only 78.4 mm^2 outer)
    A_outer_trim_mm2 = math.pi / 4.0 * (22.0 ** 2 - pl["seat_lip_od_mm"] ** 2)

    t_free_nom = pl["fgk_t_free_mm"]           # 3.00 mm
    gap_nom = pl["seat_z_mm"] - pl["flap_ztop_mm"]  # 2.10 mm
    lip_h = pl["seat_lip_h_mm"]                # 0.50 mm
    sq_cad_nom = t_free_nom - gap_nom          # 0.90 mm (30.0%)

    # Tolerance contributors (all explicitly documented):
    # - t_PET (±0.10 mm) and t_P3 (±0.25 mm): DECOUPLED from door seal (0.00 mm effect!)
    # - P4 monolithic lip-to-hole Z print error: ±0.10 mm
    # - P6 flap-top-to-hole Z print error: ±0.10 mm
    # - Pin + hinge diametral lash (unilateral downward under preload):
    #     nominal CAD radial clearance = 0.05 (lug) + 0.05 (tab) = 0.10 mm
    #     worst-case print hole oversize (+0.10 mm) -> 0.20 mm max unilateral drop
    # - Foam thickness sheet tolerance: ±0.15 mm
    # - Foam permanent compression set (long-term cycling / warm ambient): -0.10 mm unilateral
    tol_p4 = 0.10
    tol_p6 = 0.10
    lash_nom = 0.10
    lash_wc = 0.20
    tol_foam = 0.15
    foam_set = 0.10

    rss_rand = math.sqrt(tol_p4 ** 2 + tol_p6 ** 2 + (lash_wc - lash_nom) ** 2 + tol_foam ** 2)
    sq_asbuilt_nom = sq_cad_nom - lash_nom                                      # 0.80 mm
    sq_rss_min = sq_cad_nom - lash_nom - foam_set - rss_rand                    # 0.471 mm
    sq_wc_min = sq_cad_nom - tol_p4 - tol_p6 - lash_wc - tol_foam - foam_set    # 0.250 mm
    sq_wc_max = sq_cad_nom + tol_p4 + tol_p6 + tol_foam                         # 1.250 mm (zero lash, fresh foam)

    # P2 stem end clearance to P4 internal shelf (-107.0): nominal 0.20 mm (-106.8 vs -107.0)
    # Note: if P3 compresses > 0.20 mm, shorten P2 stem by 0.2 mm to -106.6 mm in shop print.
    p2_clearance_check = dict(
        p2_stem_end_z_mm=pl["p2_stem_end_z_mm"],
        p4_shelf_z_mm=pl["plate_bottom_z_mm"],
        nominal_axial_clearance_mm=round(pl["p2_stem_end_z_mm"] - pl["plate_bottom_z_mm"], 3),
        note="Decoupled from seat_z (-107.5). Verify P3 gasket compression <= 0.20 mm or trim P2 stem 0.2 mm shorter on first article.",
    )

    k_flap = flap_bending_stiffness_N_per_mm(pl)

    # Hydrostatic pressures & door lift forces
    h_max_mm = (pl["axis_z_mm"] + rp.R_IN) - pl["seat_z_mm"]  # (-20.3) - (-107.5) = 87.2 mm
    d_mean_seal = 0.5 * (pl["bore_d_mm"] + pl["seat_lip_od_mm"])  # 17.3 mm
    A_hyd_mean_mm2 = math.pi / 4.0 * d_mean_seal ** 2             # 235.06 mm^2
    A_hyd_od_mm2 = math.pi / 4.0 * pl["seat_lip_od_mm"] ** 2      # 301.72 mm^2
    hydro_cases = {}
    for label, n_g in [("1g", 1.0), ("3g", 3.0), ("10g_limit", 10.0), ("15g_ult", 15.0)]:
        p_kPa = rho_w * n_g * g0 * (h_max_mm / 1000.0) / 1000.0
        hydro_cases[label] = dict(
            n_g=n_g,
            pressure_kPa=round(p_kPa, 3),
            door_force_mean_seal_N=round(p_kPa * 1e-3 * A_hyd_mean_mm2, 3),
            door_force_od_conservative_N=round(p_kPa * 1e-3 * A_hyd_od_mm2, 3),
        )
    p_10g = hydro_cases["10g_limit"]["pressure_kPa"]
    p_15g = hydro_cases["15g_ult"]["pressure_kPa"]
    F_10g = hydro_cases["10g_limit"]["door_force_mean_seal_N"]
    F_15g = hydro_cases["15g_ult"]["door_force_mean_seal_N"]

    eva_cfg = pl["eva_foam_bounds_kPa_at_25pct"]
    foam_grades = {
        "EV30_soft": (eva_cfg["soft_EV30_25pct"], eva_cfg["soft_EV30_50pct"]),
        "EV45_nominal": (eva_cfg["nom_EV45_25pct"], eva_cfg["nom_EV45_50pct"]),
        "craft_EVA_stiff_est": (eva_cfg["stiff_craft_EVA_25pct_est"], eva_cfg["stiff_craft_EVA_50pct_est"]),
    }

    stack_cases = {
        "cad_nominal_0shim": (sq_cad_nom, t_free_nom),
        "asbuilt_nominal_0shim": (sq_asbuilt_nom, t_free_nom),
        "rss_min_0shim": (sq_rss_min, t_free_nom - 0.10),
        "worst_min_0shim": (sq_wc_min, t_free_nom - tol_foam),
        "worst_min_0p2shim": (sq_wc_min + 0.20, t_free_nom - tol_foam),
        "worst_min_0p4shim": (sq_wc_min + 0.40, t_free_nom - tol_foam),
        "worst_max_0shim": (sq_wc_max, t_free_nom + tol_foam),
    }

    seal_matrix = {}
    for gname, (s25, s50) in foam_grades.items():
        seal_matrix[gname] = {}
        for cname, (sq_mm, tf_mm) in stack_cases.items():
            eq_full = solve_seal_equilibrium(sq_mm, lip_h, tf_mm, A_lip_mm2, A_outer_full_mm2, k_flap, s25, s50)
            eq_trim = solve_seal_equilibrium(sq_mm, lip_h, tf_mm, A_lip_mm2, A_outer_trim_mm2, k_flap, s25, s50)
            eq_full["stress_ratio_10g"] = round(eq_full["sigma_lip_kPa"] / p_10g, 2)
            eq_full["stress_ratio_15g"] = round(eq_full["sigma_lip_kPa"] / p_15g, 2)
            eq_full["force_margin_10g"] = round(eq_full["F_lip_N"] / F_10g, 2)
            eq_full["force_margin_15g"] = round(eq_full["F_lip_N"] / F_15g, 2)
            eq_trim["stress_ratio_10g"] = round(eq_trim["sigma_lip_kPa"] / p_10g, 2)
            eq_trim["stress_ratio_15g"] = round(eq_trim["sigma_lip_kPa"] / p_15g, 2)
            eq_trim["force_margin_10g"] = round(eq_trim["F_lip_N"] / F_10g, 2)
            eq_trim["force_margin_15g"] = round(eq_trim["F_lip_N"] / F_15g, 2)
            seal_matrix[gname][cname] = dict(
                geom_squeeze_mm=round(sq_mm, 3),
                pad_32mm_cad=eq_full,
                pad_22mm_trimmed_opt=eq_trim,
            )

    # --- C. Anti-Jam Servo Linkage, Jamming Index J, and MG90S Torque Margin ---
    sx, sy = pl["servo_x_shaft_mm"], pl["servo_y_shaft_mm"]
    arm_r = pl["arm_r_mm"]
    a_cl, a_op = pl["arm_closed_deg"], pl["arm_open_deg"]
    pin_x = pl["rel_pin_pos_mm"][0]
    eye_y_closed = 0.5 * (pl["rp_eye_y_mm"][0] + pl["rp_eye_y_mm"][1])  # 19.5 mm
    L_guide = pl["lug_y_mm"][1][1] - pl["lug_y_mm"][1][0]                # 10.0 mm
    y_guide_mid = 0.5 * (pl["lug_y_mm"][1][0] + pl["lug_y_mm"][1][1])    # 9.0 mm

    # Kinematic sweep across -45..+45 deg
    alphas = np.linspace(a_cl, a_op, 181)
    tx_arr = sx - arm_r * np.cos(np.radians(alphas))
    ty_arr = sy + arm_r * np.sin(np.radians(alphas))
    dx_lat = tx_arr - pin_x
    L_link = math.hypot(tx_arr[0] - pin_x, ty_arr[0] - eye_y_closed)
    # Exact pin eye Y(alpha) for rigid link of length L_link
    eye_y_arr = ty_arr - np.sqrt(np.maximum(0.0, L_link ** 2 - dx_lat ** 2))
    pin_travel_arr = eye_y_arr - eye_y_arr[0]
    phi_rad = np.arcsin(np.clip(dx_lat / L_link, -1.0, 1.0))
    phi_deg = np.degrees(phi_rad)
    max_lat_mm = float(np.max(np.abs(dx_lat)))
    max_phi_deg = float(np.max(np.abs(phi_deg)))
    total_axial_travel_mm = float(pin_travel_arr[-1])
    req_clear_tab_mm = rp.TAB_HALF_Y - pl["rp_tip_y_mm"]  # 3.3 - (-8.5) = 11.8 mm

    # Jamming index J across mu = 0.3, 0.4, 0.5 (evaluated at closed start AND max overhang at release!)
    # Note: at closed start, eye_y = 19.5 mm -> d_arm = 19.5 - 9.0 = 10.5 mm.
    # At tab release (travel = 11.8 mm), eye_y = 31.3 mm -> d_arm = 22.3 mm, BUT phi is smaller (~+2.4 deg) AND vertical tab load drops to 0 once cleared!
    # Evaluate worst-case J over the ENTIRE loaded stroke [0 .. 11.8 mm]!
    loaded_mask = pin_travel_arr <= req_clear_tab_mm
    d_arm_arr = eye_y_arr - y_guide_mid
    jam_summary = {}
    for mu in [0.30, 0.40, 0.50]:
        J_arr = mu * np.abs(np.tan(phi_rad)) * (2.0 * d_arm_arr / L_guide)
        J_start = float(J_arr[0])
        J_max_loaded = float(np.max(J_arr[loaded_mask]))
        idx_jmax = int(np.argmax(J_arr[loaded_mask]))
        jam_summary[f"mu_{mu:.2f}"] = dict(
            mu=mu,
            J_at_start=round(J_start, 4),
            J_max_loaded_stroke=round(J_max_loaded, 4),
            alpha_at_J_max_deg=round(float(alphas[idx_jmax]), 1),
            margin_to_jam_1p0=round(1.0 / J_max_loaded, 1),
            self_locking_risk=bool(J_max_loaded >= 1.0),
        )

    # Servo stall torque: MG90S 1.8 kgf.cm @ 4.8V, 2.2 kgf.cm @ 6.0V -> linear interp @ 5.0V BEC
    T_4V8 = 1.8 * g0 / 100.0                                          # 0.17658 N.m
    T_6V0 = 2.2 * g0 / 100.0                                          # 0.21582 N.m
    V_bec = float(pr["bec_voltage_V"])                                # 5.0 V
    T_5V0 = T_4V8 + (V_bec - 4.8) / (6.0 - 4.8) * (T_6V0 - T_4V8)     # 0.18312 N.m

    # Available axial force F_avail(alpha) along Y from torque T:
    # Torque on arm = F_rod * R * cos(alpha - phi) where F_rod = F_axial / cos(phi)
    # => F_axial(alpha) = T * cos(phi) / (R * cos(alpha - phi))
    eff_lever_m = (arm_r / 1000.0) * np.cos(np.radians(alphas) - phi_rad) / np.cos(phi_rad)
    F_avail_5V0_arr = T_5V0 / eff_lever_m
    F_avail_4V8_arr = T_4V8 / eff_lever_m

    # Normal pin load N_pin for nominal (EV45 as-built nominal) & worst-case (craft EVA max squeeze)
    l_pin_m = (pl["hinge_pos_mm"][0] - pl["rel_pin_pos_mm"][0]) / 1000.0  # 0.042 m
    b_load_m = (pl["hinge_pos_mm"][0] - pl["out_x_mm"]) / 1000.0          # 0.020 m
    m_flap_kg = (part_map["P6-FLAP"]["mass_g"] + part_map["P7-EVA"]["mass_g"]) / 1000.0
    M_spring = 0.002  # N.m kick spring (est.)
    F_aero_closed = 0.5 * 0.5 * rho_a * (14.0 ** 2) * (math.pi / 4.0 * (rp.FLAP_D / 1000.0) ** 2)  # ~0.051 N
    F_hyd_1g = hydro_cases["1g"]["door_force_mean_seal_N"]

    def pin_normal_N(F_gasket_N: float, n_g: float = 1.0) -> float:
        F_door = F_gasket_N + F_hyd_1g * n_g + F_aero_closed + m_flap_kg * n_g * g0
        return (F_door * b_load_m + M_spring) / l_pin_m

    servo_cases = {}
    for label, gname, cname, pad_key, mu in [
        ("nom_EV45_32mm_mu04", "EV45_nominal", "asbuilt_nominal_0shim", "pad_32mm_cad", 0.40),
        ("nom_EV45_22mm_mu04", "EV45_nominal", "asbuilt_nominal_0shim", "pad_22mm_trimmed_opt", 0.40),
        ("worst_EV45_max_32mm_mu05", "EV45_nominal", "worst_max_0shim", "pad_32mm_cad", 0.50),
        ("worst_EV45_max_22mm_mu05", "EV45_nominal", "worst_max_0shim", "pad_22mm_trimmed_opt", 0.50),
        ("extreme_craftEVA_max_32mm_mu05", "craft_EVA_stiff_est", "worst_max_0shim", "pad_32mm_cad", 0.50),
        ("extreme_craftEVA_max_22mm_mu05", "craft_EVA_stiff_est", "worst_max_0shim", "pad_22mm_trimmed_opt", 0.50),
    ]:
        F_gk = seal_matrix[gname][cname][pad_key]["F_total_N"]
        N_p = pin_normal_N(F_gk, 1.0)
        J_st = jam_summary[f"mu_{mu:.2f}"]["J_at_start"]
        J_mx = jam_summary[f"mu_{mu:.2f}"]["J_max_loaded_stroke"]
        F_pull_start = (2.0 * mu * N_p) / (1.0 - J_st)
        F_pull_mid_kin = (2.0 * 0.30 * N_p) / (1.0 - jam_summary["mu_0.30"]["J_max_loaded_stroke"])
        servo_cases[label] = dict(
            F_gasket_total_N=round(F_gk, 3),
            N_pin_N=round(N_p, 3),
            F_pull_start_N=round(F_pull_start, 3),
            F_pull_mid_kinetic_N=round(F_pull_mid_kin, 3),
            margin_start_5V0=round(float(F_avail_5V0_arr[0]) / F_pull_start, 2),
            margin_start_4V8=round(float(F_avail_4V8_arr[0]) / F_pull_start, 2),
            margin_start_4V8_derated50=round(0.5 * float(F_avail_4V8_arr[0]) / F_pull_start, 2),
            margin_min_stroke_5V0_static=round(float(np.min(F_avail_5V0_arr)) / ((2.0 * mu * N_p) / (1.0 - J_mx)), 2),
            margin_min_stroke_4V8_kinetic=round(float(np.min(F_avail_4V8_arr)) / F_pull_mid_kin, 2),
        )

    # Pin / tab structural margins at 15 g ultimate (worst-case max gasket force)
    l_sp_m = (pl["hinge_pos_mm"][0] - pl["saf_pin_pos_mm"][0]) / 1000.0  # 46 mm
    F_gk_ult = seal_matrix["craft_EVA_stiff_est"]["worst_max_0shim"]["pad_32mm_cad"]["F_total_N"]
    N_rp_15g = 1.5 * pin_normal_N(F_gk_ult, 10.0)
    N_sp_15g = N_rp_15g * (l_pin_m / l_sp_m)
    d_pin = rp.RP_D / 1000.0
    A_pin = math.pi / 4.0 * d_pin ** 2
    tau_pin_MPa = N_rp_15g / (2.0 * A_pin) / 1e6
    tab_w_m = 2.0 * rp.TAB_HALF_Y / 1000.0
    sig_bear_MPa = N_rp_15g / (d_pin * tab_w_m) / 1e6
    # Upper ligament above pin hole (-109.95 to raised tab top -108.0 = 1.95 mm)
    lig_upper_m = (-108.0 - (pl["rel_pin_pos_mm"][1] + rp.PIN_HOLE_D / 2.0)) / 1000.0
    # Lower ligament below pin hole (-112.05 to tab bottom -113.6 = 1.55 mm)
    lig_lower_m = ((pl["rel_pin_pos_mm"][1] - rp.PIN_HOLE_D / 2.0) - pl["tab_bottom_z_mm"]) / 1000.0
    tau_tab_upper_MPa = N_rp_15g / (2.0 * lig_upper_m * tab_w_m) / 1e6

    # Command + RX + servo + door latency
    idx_rel = int(np.searchsorted(pin_travel_arr, req_clear_tab_mm))
    alpha_rel = float(alphas[min(idx_rel, len(alphas) - 1)])
    # MG90S speed: 0.10 s / 60 deg @ 4.8V (0.095 s / 60 deg @ 5.0V), x1.3 under load (est.)
    t_rx = 0.020
    t_servo_5V = (alpha_rel - a_cl) / 60.0 * 0.095 * 1.3
    t_servo_4V8 = (alpha_rel - a_cl) / 60.0 * 0.100 * 1.3
    t_door_swing = 0.054  # from release_analysis.m door ODE to stop (~54 ms)
    t_latency_nom = t_rx + t_servo_5V + t_door_swing
    t_latency_4V8 = t_rx + t_servo_4V8 + t_door_swing

    linkage_results = dict(
        servo_shaft_mm=[sx, sy],
        arm_r_mm=arm_r,
        sweep_deg=[a_cl, a_op],
        link_rod_length_mm=round(L_link, 3),
        axial_travel_avail_mm=round(total_axial_travel_mm, 3),
        axial_travel_required_clear_tab_mm=round(req_clear_tab_mm, 2),
        axial_travel_spec_mm=pl["rp_retract_mm"],
        travel_margin_vs_tab=round(total_axial_travel_mm / req_clear_tab_mm, 3),
        max_lateral_excursion_mm=round(max_lat_mm, 3),
        max_link_angle_deg=round(max_phi_deg, 2),
        right_guide_lug_length_mm=L_guide,
        jamming_index_by_mu=jam_summary,
        mg90s_stall_torque_Nm=dict(V4p8=round(T_4V8, 4), V5p0_BEC=round(T_5V0, 4), V6p0=round(T_6V0, 4)),
        F_avail_5V0_N=dict(start=round(float(F_avail_5V0_arr[0]), 2), min_stroke=round(float(np.min(F_avail_5V0_arr)), 2)),
        F_avail_4V8_N=dict(start=round(float(F_avail_4V8_arr[0]), 2), min_stroke=round(float(np.min(F_avail_4V8_arr)), 2)),
        pull_cases=servo_cases,
        structural_15g_ult=dict(
            N_release_pin_ult_N=round(N_rp_15g, 2),
            N_safety_pin_ult_N=round(N_sp_15g, 2),
            pin_shear_MPa=round(tau_pin_MPa, 2),
            pin_shear_margin=round(300.0 / tau_pin_MPa, 1),
            tab_bearing_MPa=round(sig_bear_MPa, 2),
            tab_bearing_margin=round(45.0 / sig_bear_MPa, 1),
            tab_upper_ligament_mm=round(lig_upper_m * 1000.0, 2),
            tab_lower_ligament_mm=round(lig_lower_m * 1000.0, 2),
            tab_upper_shearout_MPa=round(tau_tab_upper_MPa, 2),
            tab_upper_shearout_margin=round(18.0 / tau_tab_upper_MPa, 1),
        ),
        latency_s=dict(
            alpha_at_release_deg=round(alpha_rel, 1),
            t_rx_s=t_rx,
            t_servo_5V_s=round(t_servo_5V, 3),
            t_servo_4V8_s=round(t_servo_4V8, 3),
            t_door_swing_s=t_door_swing,
            total_command_to_open_5V_s=round(t_latency_nom, 3),
            total_command_to_open_4V8_s=round(t_latency_4V8, 3),
        ),
    )

    # --- D. Umbrella Check Valve (Roark Annular Plate) ---
    av_revc = pl["f_vholes"] * math.pi * (pl["f_vhole_d_mm"] / 2.0) ** 2  # 24.9285 mm^2
    av_revb = rp.F_VHOLES * math.pi * (rp.F_VHOLE_D / 2.0) ** 2           # 18.8496 mm^2

    def eval_umbrella(flap_d_mm: float, flap_t_mm: float, stem_d_mm: float,
                      av_mm2: float, shore_a: float, w_crack_mm: float = 0.10):
        a_m = (flap_d_mm / 2.0) / 1000.0
        b_m = (stem_d_mm / 2.0) / 1000.0
        t_m = flap_t_mm / 1000.0
        E_Pa = gent_modulus_Pa(shore_a)
        nu = 0.49
        # Unit-pressure deflection under uniform load over annulus
        w_per_Pa_full = roark_annular_deflection(a_m, b_m, t_m, E_Pa, nu, 1.0)
        # Conservative initial-crack area factor: pressure initially acts only over vent holes A_v
        A_ann_mm2 = math.pi * ((flap_d_mm / 2.0) ** 2 - (stem_d_mm / 2.0) ** 2)
        area_frac = min(1.0, av_mm2 / A_ann_mm2)
        # Cracking pressure for 0.10 mm perimeter lift (conservative: pressure only over vent holes)
        p_crack_cons_Pa = (w_crack_mm / 1000.0) / (w_per_Pa_full * area_frac)
        # Full-curtain lift w_full such that curtain area pi * D_flap * w_full = A_v
        w_full_mm = av_mm2 / (math.pi * flap_d_mm)
        # Once cracked, air spreads under the full annulus -> full-area loading
        p_full_lift_Pa = (w_full_mm / 1000.0) / w_per_Pa_full
        return dict(
            flap_d_mm=flap_d_mm,
            flap_t_mm=flap_t_mm,
            shore_A=shore_a,
            E_MPa=round(E_Pa / 1e6, 3),
            vent_area_mm2=round(av_mm2, 2),
            w_full_curtain_mm=round(w_full_mm, 3),
            p_crack_Pa=round(p_crack_cons_Pa, 2),
            p_full_lift_Pa=round(p_full_lift_Pa, 2),
        )

    umbrella_results = dict(
        revc_geometry=dict(
            vent_holes=f"{pl['f_vholes']} x Ø{pl['f_vhole_d_mm']} mm on PCD {pl['f_vhole_pcd_mm']} mm",
            vent_area_mm2=round(av_revc, 2),
            vent_outer_edge_d_mm=round(pl["f_vhole_pcd_mm"] + pl["f_vhole_d_mm"], 2),
            flap_d_mm=pl["f_flap_d_mm"],
            flap_t_mm=pl["f_flap_t_mm"],
            radial_sealing_overlap_mm=round(pl["f_flap_d_mm"] / 2.0 - (pl["f_vhole_pcd_mm"] + pl["f_vhole_d_mm"]) / 2.0, 2),
            end_of_drain_head_Pa=round(rho_w * g0 * ((pl["axis_z_mm"] - pl["fl_top_r_mm"]) - pl["seat_z_mm"]) / 1000.0, 1),
        ),
        revc_shore_20A=eval_umbrella(pl["f_flap_d_mm"], pl["f_flap_t_mm"], rp.F_FLAP_STEM_D, av_revc, 20.0),
        revc_shore_25A_nom=eval_umbrella(pl["f_flap_d_mm"], pl["f_flap_t_mm"], rp.F_FLAP_STEM_D, av_revc, 25.0),
        revc_shore_30A=eval_umbrella(pl["f_flap_d_mm"], pl["f_flap_t_mm"], rp.F_FLAP_STEM_D, av_revc, 30.0),
        revb_old_0p8mm_30A=eval_umbrella(rp.F_FLAP_D, rp.F_FLAP_T, rp.F_FLAP_STEM_D, av_revb, 30.0),
        revb_old_0p8mm_50A=eval_umbrella(rp.F_FLAP_D, rp.F_FLAP_T, rp.F_FLAP_STEM_D, av_revb, 50.0),
    )

    # --- E. Drain Time & Residual Matrix (Rev C vs Rev B) ---
    slices = build_bottle_slices(pl["bottle_base_x_mm"])
    film_nom_g = 20.0 * slices["inner_area_m2"]  # ~1.19 g (est. 20 g/m^2, range 10..40 g/m^2)
    film_lo_g = 10.0 * slices["inner_area_m2"]
    film_hi_g = 40.0 * slices["inner_area_m2"]

    p_crack_design = 15.0  # Pa conservative design value (Roark Shore 20-30A predicts 2.9-4.5 Pa crack, 10-16 Pa full lift)
    pitches_mat = [-3.0, -2.5, 0.0, 3.0, 5.0]
    loads_mat = [0.8, 1.0, 1.15]
    cds_mat = [0.65, 0.75, 0.80]

    drain_matrix = []
    for pitch in pitches_mat:
        for load_g in loads_mat:
            for cd in cds_mat:
                res = simulate_drain(
                    slices, pl["axis_z_mm"], pl["out_x_mm"], pl["bore_d_mm"],
                    pl["fl_top_r_mm"], pl["seat_z_mm"], av_revc,
                    pitch, load_g, cd, p_crack_design,
                    water_ml=float(comp["water_ml"]), rho_w=rho_w, rho_a=rho_a,
                )
                res["t_total_with_latency_s"] = round(res["t_drain_s"] + t_latency_nom, 3)
                res["residual_with_film_nom_g"] = round(res["residual_puddle_g"] + film_nom_g, 3)
                res["residual_with_film_hi_g"] = round(res["residual_puddle_g"] + film_hi_g, 3)
                drain_matrix.append(res)

    # Uncertainty / sensitivity cases (p_crack = 30, 50 Pa; Cd = 0.60 sharp; no-vent glug; traces)
    trace_cases = {}
    for key, pitch, load_g, cd, pc, vented in [
        ("revc_1g_0deg_Cd080", 0.0, 1.0, 0.80, p_crack_design, True),
        ("revc_1g_0deg_Cd075", 0.0, 1.0, 0.75, p_crack_design, True),
        ("revc_0p8g_0deg_Cd080", 0.0, 0.8, 0.80, p_crack_design, True),
        ("revc_0p8g_0deg_Cd075", 0.0, 0.8, 0.75, p_crack_design, True),
        ("revc_0p8g_0deg_Cd065", 0.0, 0.8, 0.65, p_crack_design, True),
        ("revc_1p15g_0deg_Cd080_30deg_bank", 0.0, 1.15, 0.80, p_crack_design, True),
        ("revc_1g_0deg_Cd080_pcrack50", 0.0, 1.0, 0.80, 50.0, True),
        ("revc_0p8g_0deg_Cd080_pcrack50", 0.0, 0.8, 0.80, 50.0, True),
        ("revc_1g_0deg_Cd060_sharp", 0.0, 1.0, 0.60, p_crack_design, True),
        ("revc_1g_0deg_no_vent_glug", 0.0, 1.0, 0.75, 1e6, False),
    ]:
        trace_cases[key] = simulate_drain(
            slices, pl["axis_z_mm"], pl["out_x_mm"], pl["bore_d_mm"],
            pl["fl_top_r_mm"], pl["seat_z_mm"], av_revc,
            pitch, load_g, cd, pc, water_ml=float(comp["water_ml"]),
            rho_w=rho_w, rho_a=rho_a, vented=vented, return_trace=True,
        )

    # Rev B baseline comparison at key conditions
    revb_compare = {}
    for key, pitch, load_g, cd in [
        ("revb_1g_0deg_Cd080", 0.0, 1.0, 0.80),
        ("revb_0p8g_0deg_Cd080", 0.0, 0.8, 0.80),
        ("revb_0p8g_0deg_Cd075", 0.0, 0.8, 0.75),
        ("revb_1g_m3deg_Cd080", -3.0, 1.0, 0.80),
        ("revb_1g_p3deg_Cd080", 3.0, 1.0, 0.80),
    ]:
        revb_compare[key] = simulate_drain(
            slices, rp.AXIS_Z, rp.OUT_X, rp.BORE_D,
            rp.FL_TOP_R, rp.SEAT_Z, av_revb,
            pitch, load_g, cd, 50.0, water_ml=float(comp["water_ml"]),
            rho_w=rho_w, rho_a=rho_a,
        )

    # Residual vs pitch sweep (-6 to +10 deg, 0.25 deg step) for Rev C vs Rev B
    pitch_sweep = np.arange(-6.0, 10.01, 0.25)
    res_revc = residual_vs_pitch(slices, pl["axis_z_mm"], pl["out_x_mm"], pl["bore_d_mm"], pl["fl_top_r_mm"], pitch_sweep, rho_w)
    res_revb = residual_vs_pitch(slices, rp.AXIS_Z, rp.OUT_X, rp.BORE_D, rp.FL_TOP_R, pitch_sweep, rho_w)

    ok_revc = pitch_sweep[(res_revc + film_nom_g) < 10.0]
    ok_revb = pitch_sweep[(res_revb + film_nom_g) < 10.0]

    residual_summary = dict(
        film_nom_g_est=round(film_nom_g, 2),
        film_range_g_est=[round(film_lo_g, 2), round(film_hi_g, 2)],
        revc_puddle_g_at={
            "-3deg": round(float(np.interp(-3.0, pitch_sweep, res_revc)), 2),
            "-2.5deg": round(float(np.interp(-2.5, pitch_sweep, res_revc)), 2),
            "0deg": round(float(np.interp(0.0, pitch_sweep, res_revc)), 2),
            "+3deg": round(float(np.interp(3.0, pitch_sweep, res_revc)), 2),
            "+5deg": round(float(np.interp(5.0, pitch_sweep, res_revc)), 2),
        },
        revb_puddle_g_at={
            "-3deg": round(float(np.interp(-3.0, pitch_sweep, res_revb)), 2),
            "-2.5deg": round(float(np.interp(-2.5, pitch_sweep, res_revb)), 2),
            "0deg": round(float(np.interp(0.0, pitch_sweep, res_revb)), 2),
            "+3deg": round(float(np.interp(3.0, pitch_sweep, res_revb)), 2),
            "+5deg": round(float(np.interp(5.0, pitch_sweep, res_revb)), 2),
        },
        revc_max_m3_to_p3_with_film_g=round(float(np.max(res_revc[(pitch_sweep >= -3.0) & (pitch_sweep <= 3.0)]) + film_nom_g), 2),
        revb_max_m3_to_p3_with_film_g=round(float(np.max(res_revb[(pitch_sweep >= -3.0) & (pitch_sweep <= 3.0)]) + film_nom_g), 2),
        revc_pitch_band_under_10g_deg=[float(ok_revc[0]), float(ok_revc[-1])],
        revb_pitch_band_under_10g_deg=[float(ok_revb[0]), float(ok_revb[-1])],
    )

    # --- F. Timed Wet-Test Protocol (First-Article Qualification Plan) ---
    wet_test_protocol = [
        dict(id="WT-1", name="1000 mL Fill, Ullage & Mass Check",
             setup="Assemble P2..P11 on actual PET bottle; fill 1000.0 ± 1.0 g water via P15 funnel.",
             pass_criteria=">= 10 mL visible air ullage; no drip around P2/P3 or P11a/P11b threads; record exact dry & wet weights."),
        dict(id="WT-2", name="30-Minute Static Leak Hold (1 g) + Inversion Check",
             setup="Latch P6 with P9 & P10 fitted; hold level over dry absorbent paper 30 min, then pitch ±15° & roll ±30° for 2 min.",
             pass_criteria="0.0 g mass loss; zero moisture spot on tissue at P4 lip and P11f umbrella."),
        dict(id="WT-3", name="10 g Hydrostatic Equivalent Proof Test (8.5–13 kPa)",
             setup="Apply 1.0–1.3 m water column (or 10–13 kPa hand-pump manometer pressure) via fill adapter for 60 s.",
             pass_criteria="Zero continuous dripping (< 0.2 g seep over 60 s) at 10 kPa; record weep onset pressure and shim if < 15 kPa."),
        dict(id="WT-4", name="Warm-Ambient Thermal Soak Check (25 -> 40 °C)",
             setup="Hold full latched bottle in 40 °C sun/warm-box 20 min; observe PET bulge & seal.",
             pass_criteria="No uncommanded weep; safety pin & release pin pull force remains < 6 N."),
        dict(id="WT-5", name="Timed Drain Matrix & Residual Mass (n = 1.0 g)",
             setup="3 repeats each at -3°, 0°, +3° pitch (inclined cradle); video @ 60 fps + 0.1 g scale before/after.",
             pass_criteria="Level drain to residual+2 g <= 12.5 s (proving effective Cd >= 0.72 so 0.8 g flight stays <= 14.5 s); residual <= 10.0 g at all 3 attitudes."),
        dict(id="WT-6", name="Servo Unlatch Reliability & 4.8 V Brownout Margin",
             setup="Full 1000 mL bottle, P10 removed, power MG90S at 5.0 V BEC and 4.8 V bench supply; 10 cycles + spring-scale pin pull force measurement.",
             pass_criteria="10/10 crisp releases <= 0.25 s; measured pin pull force <= 6.0 N (recommend trimming P7-EVA to Ø22 mm if > 6 N); zero lug binding."),
        dict(id="WT-7", name="External Safety Pin & RBF Flag Ergonomics",
             setup="Installed in pod; verify pull ring protrudes outside Y=-55 left wall, RBF flag hangs clear, smooth removal < 5 N.",
             pass_criteria="Single-finger pull clears both lugs cleanly; door stays locked with P9 in and P10 removed."),
        dict(id="WT-8", name="20-Cycle Endurance & Foam Compression-Set Check",
             setup="Latch/unlatch 20 full cycles; leave latched overnight (12 h); re-measure foam thickness & repeat WT-2/WT-3.",
             pass_criteria="Foam thickness recovery >= 2.85 mm (<= 0.15 mm set); still passes 10 kPa proof test without shim adjustment."),
    ]

    results = dict(
        revision=CFG["revision"],
        date=CFG["date"],
        status="analytical_predictions_untested",
        mass_accounting=mass_accounting,
        tolerance_stack=dict(
            decoupled_tolerances_removed=["t_PET (±0.10 mm)", "t_P3 (±0.25 mm)"],
            nominal_cad_squeeze_mm=round(sq_cad_nom, 3),
            asbuilt_nominal_squeeze_mm=round(sq_asbuilt_nom, 3),
            rss_3sigma_min_squeeze_mm=round(sq_rss_min, 3),
            worst_case_min_squeeze_0shim_mm=round(sq_wc_min, 3),
            worst_case_min_squeeze_0p2shim_mm=round(sq_wc_min + 0.20, 3),
            worst_case_min_squeeze_0p4shim_mm=round(sq_wc_min + 0.40, 3),
            worst_case_max_squeeze_0shim_mm=round(sq_wc_max, 3),
            contributors_mm=dict(
                p4_monolithic_z=tol_p4, p6_flap_z=tol_p6,
                pin_hinge_lash_nom_unilateral=lash_nom,
                pin_hinge_lash_wc_unilateral=lash_wc,
                eva_thickness_tol=tol_foam,
                eva_compression_set_unilateral=foam_set,
            ),
            p2_stem_clearance=p2_clearance_check,
        ),
        seal_mechanics=dict(
            A_lip_mm2=round(A_lip_mm2, 2),
            A_outer_32mm_pad_mm2=round(A_outer_full_mm2, 2),
            A_outer_22mm_trimmed_opt_mm2=round(A_outer_trim_mm2, 2),
            k_flap_N_per_mm=round(k_flap, 2),
            h_max_mm=round(h_max_mm, 1),
            hydrostatic=hydro_cases,
            eva_source=eva_cfg["source"],
            matrix=seal_matrix,
            engineering_note=(
                "With the full Ø32.0 mm x 3.0 mm EVA pad, the outer annulus (Ø19.6..32.0, A=502.5 mm^2) contacts "
                "P4's flat bottom face (-107.0) once lip squeeze exceeds 0.50 mm, increasing total door closing force "
                "and PETG flap deflection. Trimming the EVA pad to Ø22.0 mm (or relieving P4 outside Ø21 mm by 0.6 mm) "
                "concentrates preload strictly on the Ø15.0..19.6 sealing lip, cutting pin friction ~45% while increasing "
                "effective lip contact pressure by ~25%."
            ),
        ),
        linkage_and_servo=linkage_results,
        umbrella_valve=umbrella_results,
        drain_matrix=drain_matrix,
        drain_traces_and_sensitivity=trace_cases,
        revb_baseline_compare=revb_compare,
        residual_comparison=residual_summary,
        wet_test_protocol=wet_test_protocol,
    )

    OUT_JSON.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    # -----------------------------------------------------------------------
    # 5. Generate Publication-Quality Matplotlib Figures (fig_revc/)
    # -----------------------------------------------------------------------
    _plot_seal_stack_and_pressure(results)
    _plot_drain_matrix(results)
    _plot_residual_comparison(pitch_sweep, res_revc, res_revb, film_nom_g)
    _plot_umbrella_and_servo(results, alphas, F_avail_5V0_arr, F_avail_4V8_arr)

    return results


def _plot_seal_stack_and_pressure(R: dict):
    FS.apply()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(FS.W_FULL, 2.85), constrained_layout=True)

    # Panel (a): Squeeze tolerance stack
    ts = R["tolerance_stack"]
    labels = ["Rev B\nCAD nom", "Rev C\nWC min\n(0 shim)", "Rev C\nWC min\n(+0.2 shim)", "Rev C\nRSS min", "Rev C\nAs-built\nnom", "Rev C\nWC max"]
    vals = [
        0.0,
        ts["worst_case_min_squeeze_0shim_mm"],
        ts["worst_case_min_squeeze_0p2shim_mm"],
        ts["rss_3sigma_min_squeeze_mm"],
        ts["asbuilt_nominal_squeeze_mm"],
        ts["worst_case_max_squeeze_0shim_mm"],
    ]
    colors = [FS.BAD, FS.WARN, FS.GOOD, FS.C[1], FS.C[0], FS.C[1]]
    bars = ax1.bar(range(len(vals)), vals, color=colors, width=0.62)
    ax1.axhline(0.20, color=FS.INK2, lw=0.9, ls="--")
    ax1.text(-0.42, 0.23, "min seal floor (0.20 mm)", ha="left", va="bottom", fontsize=6.4,
             color=FS.INK2, bbox=dict(facecolor=FS.SURFACE, edgecolor="none", pad=0.8, alpha=0.85))
    ax1.set_xticks(range(len(vals)))
    ax1.set_xticklabels(labels, fontsize=6.6)
    ax1.set_ylabel("Geometric lip squeeze (mm)")
    ax1.set_ylim(0, 1.48)
    ax1.set_title("(a) Z-axis seal squeeze stack")
    for b, v in zip(bars, vals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=6.8, color=FS.INK)

    # Panel (b): Lip contact pressure across foam grades & stack states
    sm = R["seal_mechanics"]
    p10 = sm["hydrostatic"]["10g_limit"]["pressure_kPa"]
    p15 = sm["hydrostatic"]["15g_ult"]["pressure_kPa"]
    grades = ["EV30_soft", "EV45_nominal", "craft_EVA_stiff_est"]
    glabels = ["EV30\n(soft)", "EV45\n(nom.)", "Craft EVA\n(stiff est.)"]
    x = np.arange(len(grades))
    w = 0.25
    sig_wc_min = [sm["matrix"][g]["worst_min_0shim"]["pad_32mm_cad"]["sigma_lip_kPa"] for g in grades]
    sig_wc_sh = [sm["matrix"][g]["worst_min_0p2shim"]["pad_32mm_cad"]["sigma_lip_kPa"] for g in grades]
    sig_nom = [sm["matrix"][g]["asbuilt_nominal_0shim"]["pad_32mm_cad"]["sigma_lip_kPa"] for g in grades]

    ax2.bar(x - w, sig_wc_min, width=w, color=FS.C[2], label="WC min (0 shim)")
    ax2.bar(x, sig_wc_sh, width=w, color=FS.C[1], label="WC min (+0.2 shim)")
    ax2.bar(x + w, sig_nom, width=w, color=FS.C[0], label="As-built nom.")
    ax2.axhline(p10, color=FS.INK2, lw=0.9, ls="--", label=f"10 g hydro ({p10:.1f} kPa)")
    ax2.axhline(p15, color=FS.BAD, lw=0.9, ls=":", label=f"15 g ult ({p15:.1f} kPa)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(glabels, fontsize=7.5)
    ax2.set_ylabel("Effective lip contact pressure (kPa)")
    ax2.set_ylim(0, 62)
    ax2.set_title("(b) Coupled lip pressure vs 10 g / 15 g")
    ax2.legend(loc="upper left", fontsize=6.3)

    FS.save(fig, str(FIG_DIR / "revc_seal_stack_pressure"))


def _plot_drain_matrix(R: dict):
    FS.apply()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(FS.W_FULL, 2.85), constrained_layout=True)

    # Panel (a): Level drain time vs load factor for Cd = 0.65, 0.75, 0.80 + Rev B Cd=0.80
    dm = [c for c in R["drain_matrix"] if abs(c["pitch_deg"]) < 1e-6]
    loads = [0.8, 1.0, 1.15]
    x = np.arange(len(loads))
    w = 0.24
    for idx, cd in enumerate([0.65, 0.75, 0.80]):
        vals = [next(c["t_total_with_latency_s"] for c in dm if abs(c["load_g"] - lg) < 1e-6 and abs(c["Cd"] - cd) < 1e-6) for lg in loads]
        bars = ax1.bar(x + (idx - 1) * w, vals, width=w, color=FS.C[idx], label=f"Rev C Cd={cd:.2f}")
        for b, v in zip(bars, vals):
            ax1.text(b.get_x() + b.get_width() / 2, v + 0.25, f"{v:.1f}", ha="center", va="bottom", fontsize=6.3, color=FS.INK)

    # Rev B markers at 0.8 g & 1.0 g (Cd=0.80 + 0.21 s latency)
    rb_08 = R["revb_baseline_compare"]["revb_0p8g_0deg_Cd080"]["t_drain_s"] + 0.213
    rb_10 = R["revb_baseline_compare"]["revb_1g_0deg_Cd080"]["t_drain_s"] + 0.213
    ax1.plot([0 + w, 1 + w], [rb_08, rb_10], "D", color=FS.BAD, ms=4.5, label="Rev B Cd=0.80")

    ax1.axhline(15.0, color=FS.INK2, lw=1.0, ls="--")
    ax1.text(2.42, 15.3, "15 s target", ha="right", va="bottom", fontsize=6.5, color=FS.INK2)
    ax1.set_xticks(x)
    ax1.set_xticklabels(["0.8 g\n(unloaded)", "1.0 g\n(level)", "1.15 g\n(30° bank)"], fontsize=7.5)
    ax1.set_ylabel("Command-to-empty time (s)")
    ax1.set_ylim(0, 21.8)
    ax1.set_title("(a) Level drain time (incl. 0.23 s latency)")
    ax1.legend(loc="upper right", ncol=2, fontsize=6.0)

    # Panel (b): Drain mass-vs-time traces
    tr = R["drain_traces_and_sensitivity"]
    series = [
        ("revc_1p15g_0deg_Cd080_30deg_bank", "1.15 g (30° bank), Cd 0.80", FS.C[3]),
        ("revc_1g_0deg_Cd080", "1.0 g level, Cd 0.80", FS.C[0]),
        ("revc_0p8g_0deg_Cd080", "0.8 g level, Cd 0.80", FS.C[1]),
        ("revc_0p8g_0deg_Cd075", "0.8 g level, Cd 0.75", FS.C[2]),
        ("revc_1g_0deg_no_vent_glug", "1.0 g no-vent (glug)", FS.C[5]),
    ]
    for key, lbl, col in series:
        ax2.plot(tr[key]["trace_t_s"], tr[key]["trace_m_g"], color=col, lw=FS.LW, label=lbl)
    ax2.axvline(15.0, color=FS.INK2, lw=0.9, ls="--")
    ax2.text(15.5, 90, "15 s limit", fontsize=6.6, color=FS.INK2)
    ax2.axhline(10.0, color=FS.INK2, lw=0.8, ls=":")
    ax2.set_xlim(0, 32)
    ax2.set_ylim(0, 1050)
    ax2.set_xlabel("Time after door opens (s)")
    ax2.set_ylabel("Water remaining (g)")
    ax2.set_title("(b) Drain time histories")
    ax2.legend(loc="upper right", fontsize=6.2)

    FS.save(fig, str(FIG_DIR / "revc_drain_matrix"))


def _plot_residual_comparison(pitch_sweep: np.ndarray, res_revc: np.ndarray,
                              res_revb: np.ndarray, film_g: float):
    FS.apply()
    fig, ax = plt.subplots(figsize=(FS.W_FULL * 0.78, 2.7), constrained_layout=True)

    ax.axvspan(-3.0, 3.0, color=FS.TINT, alpha=0.85, label="Design pitch band (-3° to +3°)")
    ax.plot(pitch_sweep, res_revb + film_g, color=FS.C[5], lw=1.3, ls="--", label="Rev B (1.2 mm lip) puddle + film")
    ax.plot(pitch_sweep, res_revc + film_g, color=FS.C[0], lw=1.8, label="Rev C (0.5 mm lip) puddle + film")
    ax.plot(pitch_sweep, res_revc, color=FS.C[1], lw=1.3, ls=":", label="Rev C puddle only")

    ax.axhline(10.0, color=FS.BAD, lw=1.0, ls="--")
    ax.text(9.6, 10.6, "10 g residual target", ha="right", va="bottom", fontsize=7, color=FS.BAD)

    # Annotate -3 deg improvement in clean whitespace
    y_b = float(np.interp(-3.0, pitch_sweep, res_revb + film_g))
    y_c = float(np.interp(-3.0, pitch_sweep, res_revc + film_g))
    ax.plot([-3.0, -3.0], [y_c, y_b], "o", color=FS.INK, ms=3.5)
    ax.annotate(f"-3°: {y_b:.1f} -> {y_c:.1f} g", xy=(-3.0, y_c), xytext=(-5.7, 22.8),
                arrowprops=dict(arrowstyle="->", color=FS.INK2, lw=0.7), fontsize=7, color=FS.INK)

    ax.set_xlim(-6.0, 10.0)
    ax.set_ylim(0, 28.0)
    ax.set_xlabel("Pod pitch angle (deg, nose-up +)")
    ax.set_ylabel("Residual water mass (g)")
    ax.legend(loc="upper center", fontsize=6.8)

    FS.save(fig, str(FIG_DIR / "revc_residual_comparison"))


def _plot_umbrella_and_servo(R: dict, alphas: np.ndarray,
                             F_5V0: np.ndarray, F_4V8: np.ndarray):
    FS.apply()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(FS.W_FULL, 2.85), constrained_layout=True)

    # Panel (a): Umbrella cracking & full-lift pressure (log scale)
    u = R["umbrella_valve"]
    cats = ["Rev C\n20A\n0.25mm", "Rev C\n25A\n0.25mm", "Rev C\n30A\n0.25mm", "Rev B\n30A\n0.80mm", "Rev B\n50A\n0.80mm"]
    keys = ["revc_shore_20A", "revc_shore_25A_nom", "revc_shore_30A", "revb_old_0p8mm_30A", "revb_old_0p8mm_50A"]
    p_cr = [u[k]["p_crack_Pa"] for k in keys]
    p_fl = [u[k]["p_full_lift_Pa"] for k in keys]
    x = np.arange(len(cats))
    w = 0.34
    ax1.bar(x - w / 2, p_cr, width=w, color=FS.C[1], label="Crack (0.1 mm lift)")
    ax1.bar(x + w / 2, p_fl, width=w, color=FS.C[0], label="Full curtain lift")
    ax1.set_yscale("log")
    ax1.axhline(15.0, color=FS.GOOD, lw=0.9, ls="--")
    ax1.text(-0.42, 16.5, "15 Pa crack target", ha="left", va="bottom", fontsize=6.2,
             color=FS.GOOD, bbox=dict(facecolor=FS.SURFACE, edgecolor="none", pad=0.6, alpha=0.85))
    ax1.axhline(50.0, color=FS.INK2, lw=0.9, ls=":")
    ax1.text(-0.42, 56.0, "50 Pa full-lift limit", ha="left", va="bottom", fontsize=6.2,
             color=FS.INK2, bbox=dict(facecolor=FS.SURFACE, edgecolor="none", pad=0.6, alpha=0.85))
    ax1.set_xticks(x)
    ax1.set_xticklabels(cats, fontsize=6.5)
    ax1.set_ylabel("Differential pressure (Pa, log)")
    ax1.set_ylim(1, 5000)
    ax1.set_title("(a) Umbrella check valve (Roark)")
    ax1.legend(loc="upper left", fontsize=6.2)

    # Panel (b): Servo axial pull capability vs demand across stroke
    lk = R["linkage_and_servo"]
    ax2.plot(alphas, F_5V0, color=FS.C[0], lw=FS.LW, label="MG90S 5.0 V BEC")
    ax2.plot(alphas, F_4V8, color=FS.C[1], lw=1.3, ls="--", label="MG90S 4.8 V sag")
    ax2.plot(alphas, 0.5 * F_4V8, color=FS.C[5], lw=1.1, ls=":", label="50% derated 4.8 V")

    f_nom = lk["pull_cases"]["nom_EV45_32mm_mu04"]["F_pull_start_N"]
    f_wc = lk["pull_cases"]["worst_EV45_max_32mm_mu05"]["F_pull_start_N"]
    f_ext = lk["pull_cases"]["extreme_craftEVA_max_32mm_mu05"]["F_pull_start_N"]
    ax2.axhline(f_nom, color=FS.GOOD, lw=1.2, ls="-", label=f"Nom EV45 ({f_nom:.1f} N)")
    ax2.axhline(f_wc, color=FS.WARN, lw=1.1, ls="-.", label=f"Max EV45 ({f_wc:.1f} N)")
    ax2.axhline(f_ext, color=FS.C[2], lw=1.0, ls="--", label=f"Max craft EVA ({f_ext:.1f} N)")

    ax2.axvline(lk["latency_s"]["alpha_at_release_deg"], color=FS.INK2, lw=0.8, ls=":")
    ax2.text(lk["latency_s"]["alpha_at_release_deg"] - 1.5, 27.5, "tab clear", ha="right", fontsize=6.3, color=FS.INK2)
    ax2.set_xlim(-45, 45)
    ax2.set_ylim(0, 31)
    ax2.set_xlabel("Servo arm angle (deg, closed -45° -> open +45°)")
    ax2.set_ylabel("Axial pin force (N)")
    ax2.set_title(f"(b) Servo margin (J_max={lk['jamming_index_by_mu']['mu_0.50']['J_max_loaded_stroke']:.3f} @ μ=0.5)")
    ax2.legend(loc="center", bbox_to_anchor=(0.44, 0.50), ncol=2, fontsize=5.6, columnspacing=0.8)

    FS.save(fig, str(FIG_DIR / "revc_umbrella_and_servo"))


if __name__ == "__main__":
    res = run_all()
    print("=== REV C PAYLOAD & RELEASE PHYSICS SUMMARY ===")
    ma = res["mass_accounting"]
    print(f"Dry mass: Main-round flight = {ma['main_round_flight_dry_g']:.3f} g (+0.2 g spring = {ma['main_round_flight_dry_with_spring_g']:.3f} g) | "
          f"Qualifier (pin+flag IN) = {ma['qualifier_cad_dry_g']:.3f} g | Water = {ma['water_ml']:.3f} mL @ X={ma['water_com_mm'][0]:.2f}, Z={ma['water_com_mm'][2]:.2f}")
    ts = res["tolerance_stack"]
    print(f"Z-stack squeeze: CAD nom={ts['nominal_cad_squeeze_mm']:.2f}, As-built nom={ts['asbuilt_nominal_squeeze_mm']:.2f}, "
          f"RSS min={ts['rss_3sigma_min_squeeze_mm']:.3f}, WC min(0/0.2/0.4 shim)={ts['worst_case_min_squeeze_0shim_mm']:.2f}/{ts['worst_case_min_squeeze_0p2shim_mm']:.2f}/{ts['worst_case_min_squeeze_0p4shim_mm']:.2f}, WC max={ts['worst_case_max_squeeze_0shim_mm']:.2f} mm")
    sm = res["seal_mechanics"]
    print(f"Hydrostatic: 10g={sm['hydrostatic']['10g_limit']['pressure_kPa']:.2f} kPa ({sm['hydrostatic']['10g_limit']['door_force_mean_seal_N']:.2f} N), "
          f"15g={sm['hydrostatic']['15g_ult']['pressure_kPa']:.2f} kPa ({sm['hydrostatic']['15g_ult']['door_force_mean_seal_N']:.2f} N)")
    for gname in ["EV30_soft", "EV45_nominal", "craft_EVA_stiff_est"]:
        nom32 = sm["matrix"][gname]["asbuilt_nominal_0shim"]["pad_32mm_cad"]
        min32 = sm["matrix"][gname]["worst_min_0shim"]["pad_32mm_cad"]
        minsh = sm["matrix"][gname]["worst_min_0p2shim"]["pad_32mm_cad"]
        print(f"  {gname:20s} | nom32: sig={nom32['sigma_lip_kPa']:5.1f} kPa (15g F-mgn={nom32['force_margin_15g']:.2f}, Ftot={nom32['F_total_N']:.1f}N) "
              f"| WCmin(0): sig={min32['sigma_lip_kPa']:4.1f} kPa (10g F-mgn={min32['force_margin_10g']:.2f}) "
              f"| WCmin(+0.2): sig={minsh['sigma_lip_kPa']:4.1f} kPa (15g F-mgn={minsh['force_margin_15g']:.2f})")
    lk = res["linkage_and_servo"]
    print(f"Linkage: travel={lk['axial_travel_avail_mm']:.3f} mm (req {lk['axial_travel_required_clear_tab_mm']:.1f} mm), "
          f"lat=±{lk['max_lateral_excursion_mm']:.3f} mm, max_phi={lk['max_link_angle_deg']:.2f} deg, "
          f"J_max(mu=0.3/0.4/0.5)={lk['jamming_index_by_mu']['mu_0.30']['J_max_loaded_stroke']:.3f}/{lk['jamming_index_by_mu']['mu_0.40']['J_max_loaded_stroke']:.3f}/{lk['jamming_index_by_mu']['mu_0.50']['J_max_loaded_stroke']:.3f}")
    for k, v in lk["pull_cases"].items():
        print(f"  Servo {k:32s}: F_gk={v['F_gasket_total_N']:5.2f} N, F_pull={v['F_pull_start_N']:5.2f} N, mgn(5V/4.8V/50%4.8V)={v['margin_start_5V0']:.2f}/{v['margin_start_4V8']:.2f}/{v['margin_start_4V8_derated50']:.2f}")
    u = res["umbrella_valve"]
    print(f"Umbrella (Roark): Rev C 20A/25A/30A crack={u['revc_shore_20A']['p_crack_Pa']}/{u['revc_shore_25A_nom']['p_crack_Pa']}/{u['revc_shore_30A']['p_crack_Pa']} Pa, "
          f"full_lift={u['revc_shore_20A']['p_full_lift_Pa']}/{u['revc_shore_25A_nom']['p_full_lift_Pa']}/{u['revc_shore_30A']['p_full_lift_Pa']} Pa "
          f"| Rev B old 30A/50A crack={u['revb_old_0p8mm_30A']['p_crack_Pa']}/{u['revb_old_0p8mm_50A']['p_crack_Pa']} Pa")
    rc = res["residual_comparison"]
    print(f"Residual (-3/0/+3 deg puddle): Rev C={rc['revc_puddle_g_at']['-3deg']}/{rc['revc_puddle_g_at']['0deg']}/{rc['revc_puddle_g_at']['+3deg']} g "
          f"(max+film -3..+3={rc['revc_max_m3_to_p3_with_film_g']} g, band<10g={rc['revc_pitch_band_under_10g_deg']}) "
          f"| Rev B={rc['revb_puddle_g_at']['-3deg']}/{rc['revb_puddle_g_at']['0deg']}/{rc['revb_puddle_g_at']['+3deg']} g")
    for c in res["drain_matrix"]:
        if c["pitch_deg"] in (-3.0, 0.0, 3.0) and c["Cd"] in (0.75, 0.80) and c["load_g"] in (0.8, 1.0, 1.15):
            print(f"  Drain pitch={c['pitch_deg']:+4.1f} n={c['load_g']:.2f}g Cd={c['Cd']:.2f}: t_drain={c['t_drain_s']:5.2f}s (+lat={c['t_total_with_latency_s']:5.2f}s), puddle={c['residual_puddle_g']:4.2f}g (+film={c['residual_with_film_nom_g']:4.2f}g)")
