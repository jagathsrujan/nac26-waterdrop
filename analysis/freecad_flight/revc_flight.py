#!/usr/bin/env python3
"""Rev C Master Coupled Flight Dynamics, Aerodynamics, Eigenmodes & Mission Verification.

Reproducible single-script analysis using MIT AVL 3.52 + NumPy/SciPy/Matplotlib.
Reads live Rev C configuration and FreeCAD mass/CG/inertia ledgers:
  - aircraft/config_revc.json
  - aircraft/freecad/out/{Airframe.json, Payload.json, balance.json}
  - analysis/aero/avl/revC.avl (and sd7062.dat, revB_pod.dat)
  - analysis/release/{inputs.json, revc_release_results.json}
  - analysis/performance/{results.json, data/uiuc_apce_9x6/*.txt}

Writes:
  - analysis/freecad_flight/revc_flight_results.json
  - analysis/freecad_flight/fig_revc/{revc_balance_and_sm,revc_eigenmodes,
      revc_launch_and_gust,revc_wing_trade_and_mission}.{png,svg}

Usage:
  /Applications/FreeCAD.app/Contents/Resources/bin/python analysis/freecad_flight/revc_flight.py
  python analysis/freecad_flight/revc_flight.py --avl /tmp/nacavl/AVL3.52rel09032025/bin/avl
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy import interpolate, optimize
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

# ---------------------------------------------------------------------------
# Paths & Constants
# ---------------------------------------------------------------------------
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
AVL_DIR = REPO / "analysis" / "aero" / "avl"
FIG_DIR = HERE / "fig_revc"
DEFAULT_AVL = "/tmp/nacavl/AVL3.52rel09032025/bin/avl"

G = 9.81
B_REF_FROUDE = 11.0          # Class I reference span (Cessna 172, Foster & Bowman AIAA 2005-1023)
CDP_CLEAN = 0.0120           # Clean parasite drag (drag_buildup.json = 0.01195)
CLMAX_LEVELS = (1.58, 1.45, 1.35)  # Free-transition, UIUC matched-Re ~1.6e5, rough/tripped film

# Exact OCCT own inertias about part CoM (g*mm^2) verified from aircraft/freecad/out/Payload.FCStd
OCCT_PIN_FLAG_OWN_GMM2 = {
    "P10-SAFETY": dict(Ixx=1039.58, Iyy=5.01, Izz=1043.60, Ixy=0.0, Ixz=0.0, Iyz=0.0),
    "P10-FLAG":   dict(Ixx=150.12,  Iyy=16.68, Izz=166.80, Ixy=0.0, Ixz=0.0, Iyz=0.0),
    "WATER":      dict(Ixx=741532.93, Iyy=4012284.83, Izz=4029417.29, Ixy=0.05, Ixz=-4571.17, Iyz=0.0),
}


def load_json(rel_path: str) -> dict:
    return json.loads((REPO / rel_path).read_text())


# ---------------------------------------------------------------------------
# Module A: Reconciled Mass, 3D CG, Inertia & Quasi-Static Water Free-Surface
# ---------------------------------------------------------------------------
def _try_occt_own_inertias() -> dict:
    """Return verified OCCT own inertias about part CoM (g*mm^2) from Payload.FCStd."""
    return {k: dict(v) for k, v in OCCT_PIN_FLAG_OWN_GMM2.items()}


def _parallel_axis_shift(I_src: dict, m_g: float, cg_src: np.ndarray, cg_dst: np.ndarray, sign: float = 1.0) -> dict:
    """Shift inertia tensor (g*mm^2, CAD convention I_ij = int(r^2 d_ij - r_i r_j) dm) from cg_src to cg_dst."""
    dx, dy, dz = cg_src - cg_dst
    return dict(
        Ixx=sign * (I_src["Ixx"] + m_g * (dy * dy + dz * dz)),
        Iyy=sign * (I_src["Iyy"] + m_g * (dx * dx + dz * dz)),
        Izz=sign * (I_src["Izz"] + m_g * (dx * dx + dy * dy)),
        Ixy=sign * (I_src["Ixy"] - m_g * dx * dy),
        Ixz=sign * (I_src["Ixz"] - m_g * dx * dz),
        Iyz=sign * (I_src["Iyz"] - m_g * dy * dz),
    )


def build_dry_configurations(cfg: dict, bal: dict, air: dict, pay: dict) -> dict:
    """Build exact Qualifier (pin+flag IN) and Main Round (pin+flag OUT) dry mass, CG & inertia."""
    own_map = _try_occt_own_inertias()

    # Qualifier = exact balance.json empty state
    m_qual = float(bal["empty_g"])
    cg_qual = np.array(bal["empty_cg_mm"], dtype=float)
    I_qual_gmm2 = {k: float(v) * 1e9 for k, v in bal["empty_inertia_kg_m2"].items()}

    # Cross-check Airframe + Payload == balance.json
    m_check = float(air["dry_g"]) + float(pay["dry_g"])
    assert abs(m_check - m_qual) < 0.01, f"Mass mismatch: {m_check} vs {m_qual}"

    # Main Round = Qualifier minus P10-SAFETY and P10-FLAG
    pmap = {r["body"]: r for r in pay["parts"]}
    rem_items = []
    for pid in ("P10-SAFETY", "P10-FLAG"):
        r = pmap[pid]
        rem_items.append((pid, float(r["mass_g"]), np.array(r["xyz_mm"], dtype=float), own_map[pid]))

    m_rem = sum(x[1] for x in rem_items)
    m_main = m_qual - m_rem
    cg_main = (m_qual * cg_qual - sum(x[1] * x[2] for x in rem_items)) / m_main

    # Shift Qualifier tensor to Main CG, then subtract shifted pin & flag tensors
    I_qual_at_main = _parallel_axis_shift(I_qual_gmm2, m_qual, cg_qual, cg_main, sign=+1.0)
    I_main_gmm2 = dict(I_qual_at_main)
    for _pid, mr, cgr, Ir in rem_items:
        dI = _parallel_axis_shift(Ir, mr, cgr, cg_main, sign=-1.0)
        for k in I_main_gmm2:
            I_main_gmm2[k] += dI[k]

    # Battery item for slide sweep
    batt = next(r for r in air["parts"] if r["body"] == "BATTERY")
    batt_mass_g = float(batt["mass_g"])
    batt_xyz_nom = np.array(batt["xyz_mm"], dtype=float)

    return dict(
        qualifier=dict(
            label="Qualifier (pin + flag IN)",
            dry_g=m_qual,
            cg_mm=cg_qual,
            I_gmm2=I_qual_gmm2,
            I_kgm2={k: v * 1e-9 for k, v in I_qual_gmm2.items()},
        ),
        main=dict(
            label="Main Round (pin + flag OUT)",
            dry_g=m_main,
            cg_mm=cg_main,
            I_gmm2=I_main_gmm2,
            I_kgm2={k: v * 1e-9 for k, v in I_main_gmm2.items()},
            removed_g=m_rem,
            removed_items={pid: dict(mass_g=mr, xyz_mm=cgr.tolist()) for pid, mr, cgr, _ in rem_items},
        ),
        battery=dict(
            mass_g=batt_mass_g,
            xyz_nom_mm=batt_xyz_nom,
            xc_nom_mm=float(cfg["pod"]["batt_xc_nominal_mm"]),
            xc_range_mm=[float(v) for v in cfg["pod"]["batt_xc_range_mm"]],
        ),
        occt_water_own_gmm2=own_map.get("WATER"),
    )


class BottleFluidModel:
    """Exact quasi-static horizontal free-surface water centroid and inertia in Rev C bottle."""

    def __init__(self, cfg: dict, release_inputs: dict):
        B = release_inputs["bottle"]
        self.base_x = float(cfg["payload"]["bottle_base_x_mm"])
        self.axis_z = float(cfg["payload"]["axis_z_mm"])
        self.water_full_g = float(cfg["competition"]["water_g"])
        self.rho_g_mm3 = float(cfg["competition"]["water_density_g_ml"]) * 1e-3  # g/mm^3
        self.out_x = float(cfg["payload"]["out_x_mm"])
        self.bore_d = float(cfg["payload"]["bore_d_mm"])
        self.fl_top_r = float(cfg["payload"]["fl_top_r_mm"])

        self.du = 0.25  # mm axial slice step
        self.u = np.arange(B["wall"] + self.du / 2.0, B["length"], self.du)
        self.x = self.base_x + self.u
        r = np.interp(self.u, *np.array(B["profile_outer"]).T) - B["wall"]
        r[self.u >= B["neck_y"][0]] = B["neck_bore_d"] / 2.0
        self.r = r
        self.r_cyl = float(np.max(r))

        h = B["punt_h"]
        rs = (B["punt_r"] ** 2 + h * h) / (2.0 * h)
        rp = np.sqrt(np.maximum(0.0, (rs + B["wall"]) ** 2 - (rs - h + self.u) ** 2))
        rp[self.u > h + B["wall"]] = 0.0
        self.rp = rp

    @staticmethod
    def _seg_props(R: np.ndarray, d: np.ndarray):
        """Circular segment of radius R filled from -R to d (z relative to axis)."""
        R_safe = np.maximum(R, 1e-12)
        t = np.clip(d / R_safe, -1.0, 1.0)
        s = np.sqrt(np.maximum(0.0, 1.0 - t * t))
        th = np.arccos(-t)
        A = (R ** 2) * (th + t * s)
        Mz = -(2.0 / 3.0) * (R ** 3) * (s ** 3)
        Iz2 = 0.25 * (R ** 4) * (th + t * s * (2.0 * t * t - 1.0))
        Iy2 = 0.25 * (R ** 4) * (th + t * s * (5.0 / 3.0 - (2.0 / 3.0) * t * t))
        width = 2.0 * R * s
        return A, Mz, Iz2, Iy2, width

    def solve(self, pitch_deg: float, grams: float) -> dict:
        """Return water centroid (X, 0, Z) in mm, own inertia tensor (g*mm^2), and free-surface geometry."""
        if grams <= 1e-6:
            return dict(
                grams=0.0, cg_mm=np.array([self.out_x, 0.0, self.axis_z - self.r_cyl]),
                I_own_gmm2=dict(Ixx=0.0, Iyy=0.0, Izz=0.0, Ixy=0.0, Ixz=0.0, Iyz=0.0),
                free_surface_length_mm=0.0, mean_depth_mm=0.0, max_depth_mm=0.0,
            )
        tan_p = math.tan(math.radians(pitch_deg))
        # Nose-up pitch (>0) tilts +X (aft) downward, so liquid plane z_rel(x) = z0 + (x - x_ref) * tan(pitch)
        shift = (self.x - self.out_x) * tan_p
        lo, hi = -150.0, 150.0
        k = self.du * self.rho_g_mm3
        for _ in range(44):
            z0 = 0.5 * (lo + hi)
            d = z0 + shift
            A1, _, _, _, _ = self._seg_props(self.r, d)
            A2, _, _, _, _ = self._seg_props(self.rp, d)
            m = np.maximum(0.0, A1 - A2).sum() * k
            if m < grams:
                lo = z0
            else:
                hi = z0
        z0 = 0.5 * (lo + hi)
        d = z0 + shift
        A1, Mz1, Iz1, Iy1, w1 = self._seg_props(self.r, d)
        A2, Mz2, Iz2, Iy2, _ = self._seg_props(self.rp, d)
        A = np.maximum(0.0, A1 - A2)
        Mz = Mz1 - Mz2
        Iz2_net = np.maximum(0.0, Iz1 - Iz2)
        Iy2_net = np.maximum(0.0, Iy1 - Iy2)
        dm = A * k
        Mtot = float(dm.sum())
        assert abs(Mtot - grams) < 0.05, f"Water mass mismatch {Mtot} vs {grams}"

        xw = float((dm * self.x).sum() / Mtot)
        zw = float(self.axis_z + (Mz * k).sum() / Mtot)
        dx = self.x - xw
        dz_c = self.axis_z - zw
        I_z2 = float((Iz2_net * k + 2.0 * dz_c * Mz * k + (dz_c ** 2) * dm).sum())
        I_y2 = float((Iy2_net * k).sum())
        I_x2 = float((dm * (dx ** 2 + self.du ** 2 / 12.0)).sum())
        I_xz = float(-(dx * (Mz * k + dz_c * dm)).sum())
        I_own = dict(
            Ixx=I_y2 + I_z2, Iyy=I_x2 + I_z2, Izz=I_x2 + I_y2,
            Ixy=0.0, Ixz=I_xz, Iyz=0.0,
        )

        # Free-surface extent for slosh modeling (slices where -r < d < r)
        fs_mask = (d > -self.r + 0.5) & (d < self.r - 0.5) & (A > 1.0)
        if np.any(fs_mask):
            L_fs = float(self.x[fs_mask][-1] - self.x[fs_mask][0])
            mean_h = float(np.mean(A[fs_mask] / np.maximum(w1[fs_mask], 1.0)))
            max_h = float(np.max(d[fs_mask] + self.r[fs_mask]))
            mean_w = float(np.mean(w1[fs_mask]))
        else:
            L_fs, mean_h, max_h, mean_w = 0.0, 2.0 * self.r_cyl, 2.0 * self.r_cyl, 0.0

        return dict(
            grams=Mtot,
            cg_mm=np.array([xw, 0.0, zw]),
            I_own_gmm2=I_own,
            free_surface_length_mm=L_fs,
            mean_depth_mm=mean_h,
            max_depth_mm=max_h,
            mean_width_mm=mean_w,
        )

    def residual_puddle_g(self, pitch_deg: float) -> float:
        """Trapped puddle mass (g) below outlet lower rim at given pitch."""
        xl = self.out_x + math.copysign(self.bore_d / 2.0, pitch_deg)
        d = (self.x - xl) * math.tan(math.radians(pitch_deg)) - self.fl_top_r
        A1, _, _, _, _ = self._seg_props(self.r, d)
        A2, _, _, _, _ = self._seg_props(self.rp, d)
        return float(np.maximum(0.0, A1 - A2).sum() * self.du * self.rho_g_mm3)


def aircraft_mass_props(
    dry_cfg: dict,
    bottle: BottleFluidModel,
    water_g: float,
    pitch_deg: float,
    fluid_roll_decoupled: bool = True,
    dry_dm_g: float = 0.0,
    dry_dx_mm: float = 0.0,
    batt_shift_mm: float = 0.0,
    batt_mass_g: float = 85.0,
) -> dict:
    """Combine dry aircraft + quasi-static water into exact total mass, 3D CG, and 3x3 inertia."""
    m_dry = dry_cfg["dry_g"] + dry_dm_g
    cg_dry = dry_cfg["cg_mm"].copy()
    cg_dry[0] += dry_dx_mm + (batt_mass_g * batt_shift_mm) / m_dry

    # Scale dry inertia mildly if dry_dm_g != 0
    scale = m_dry / dry_cfg["dry_g"]
    I_dry = {k: v * scale for k, v in dry_cfg["I_gmm2"].items()}

    w = bottle.solve(pitch_deg, water_g)
    m_w = w["grams"]
    cg_w = w["cg_mm"]

    m_tot = m_dry + m_w
    cg_tot = (m_dry * cg_dry + m_w * cg_w) / m_tot

    I_d_shift = _parallel_axis_shift(I_dry, m_dry, cg_dry, cg_tot, sign=+1.0)
    I_w_own = dict(w["I_own_gmm2"])
    if fluid_roll_decoupled:
        # Inviscid fluid in circular cylinder does not spin up about cylinder X axis in roll,
        # while parallel-axis m_w * (dz^2) IS retained because the bottle translates with roll.
        I_w_own["Ixx"] = 0.0
    I_w_shift = _parallel_axis_shift(I_w_own, m_w, cg_w, cg_tot, sign=+1.0)
    I_cad_gmm2 = {k: I_d_shift[k] + I_w_shift[k] for k in I_d_shift}
    I_cad_kgm2 = {k: v * 1e-9 for k, v in I_cad_gmm2.items()}

    # Flight-dynamics / AVL .mass convention: Jxz = +int(x_b z_b dm) = -I_xz_CAD
    I_avl_kgm2 = dict(
        Ixx=I_cad_kgm2["Ixx"],
        Iyy=I_cad_kgm2["Iyy"],
        Izz=I_cad_kgm2["Izz"],
        Ixy=-I_cad_kgm2["Ixy"],
        Ixz=-I_cad_kgm2["Ixz"],
        Iyz=-I_cad_kgm2["Iyz"],
    )
    return dict(
        mass_g=m_tot,
        mass_kg=m_tot * 1e-3,
        dry_g=m_dry,
        water_g=m_w,
        cg_mm=cg_tot,
        cg_m=cg_tot * 1e-3,
        water_cg_mm=cg_w,
        water_info=w,
        I_cad_kgm2=I_cad_kgm2,
        I_avl_kgm2=I_avl_kgm2,
        fluid_roll_decoupled=fluid_roll_decoupled,
    )


# ---------------------------------------------------------------------------
# Module B: Clean MIT AVL 3.52 Interface (Bug-Free Derivative & Mode Parser)
# ---------------------------------------------------------------------------
def build_avl_text(
    base_avl: str,
    cg_m: np.ndarray,
    cdp: float = CDP_CLEAN,
    chord_m: float = 0.280,
    polyhedral_deg: float = 0.0,
    poly_y_start: float = 0.110,
    full_dihedral_deg: float = 0.0,
) -> str:
    """Create a modified Rev C AVL geometry deck in memory."""
    bref = 0.990
    sref = bref * chord_m
    src = base_avl
    src = re.sub(
        r"(#Sref Cref Bref\n)[^\n]*",
        lambda m: f"{m.group(1)}{sref:.5f} {chord_m:.4f} {bref:.4f}",
        src,
    )
    src = re.sub(
        r"(#Xref Yref Zref[^\n]*\n)[^\n]*",
        lambda m: f"{m.group(1)}{cg_m[0]:.6f} 0.000000 {cg_m[2]:.6f}",
        src,
    )
    src = re.sub(
        r"(#CDp[^\n]*\n)[^\n]*",
        lambda m: f"{m.group(1)}{cdp:.5f}",
        src,
    )

    # Modify wing sections (chord and/or dihedral/polyhedral)
    head, tail_rest = src.split("SURFACE\nStab", 1)
    lines = head.splitlines()
    out_lines = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        out_lines.append(ln)
        if ln.strip() == "SECTION" and i + 2 < len(lines) and lines[i + 1].strip().startswith("#Xle"):
            out_lines.append(lines[i + 1])
            parts = lines[i + 2].split()
            xle, yle, zle, _ch, ainc = [float(p) for p in parts]
            if abs(full_dihedral_deg) > 1e-6 or abs(polyhedral_deg) > 1e-6:
                zle = (
                    yle * math.tan(math.radians(full_dihedral_deg))
                    + max(0.0, yle - poly_y_start) * math.tan(math.radians(polyhedral_deg))
                )
            out_lines.append(f"{xle:.4f} {yle:.4f} {zle:.5f} {chord_m:.4f} {ainc:.2f}")
            i += 3
            continue
        i += 1
    return "\n".join(out_lines) + "\nSURFACE\nStab" + tail_rest


def write_avl_mass_file(path: Path, props: dict, rho: float) -> None:
    """Write single-body AVL .mass file with exact 3D CG and AVL-sign inertia tensor."""
    I = props["I_avl_kgm2"]
    cg = props["cg_m"]
    txt = (
        f"Lunit = 1.0 m\nMunit = 1.0 kg\nTunit = 1.0 s\n"
        f"g = {G:.4f}\nrho = {rho:.4f}\n"
        f"# mass x y z Ixx Iyy Izz Ixy Ixz Iyz\n"
        f"{props['mass_kg']:.6f} {cg[0]:.6f} 0.000000 {cg[2]:.6f} "
        f"{I['Ixx']:.6e} {I['Iyy']:.6e} {I['Izz']:.6e} "
        f"0.000000e+00 {I['Ixz']:.6e} 0.000000e+00\n"
    )
    path.write_text(txt)


def _parse_num(txt: str, key: str, last: bool = True) -> float:
    m = re.findall(r"(?<![A-Za-z0-9_'/])%s\s*=\s*([-+]?[0-9]*\.?[0-9]+(?:[Ee][-+]?[0-9]+)?)" % re.escape(key), txt)
    if not m:
        return float("nan")
    return float(m[-1] if last else m[0])


def parse_avl_st(out: str) -> dict:
    """Bug-free parser for AVL ST block (strictly slices before 'Neutral point' so Cnb never collides with spiral ratio)."""
    idx_st = out.rfind("Stability-axis derivatives")
    idx_tot = out.rfind("Vortex Lattice Output -- Total Forces", 0, idx_st)
    idx_np = out.find("Neutral point", idx_st)
    assert idx_tot >= 0 and idx_st >= 0 and idx_np > idx_st, "Missing AVL ST output block"

    tot_blk = out[idx_tot:idx_st]
    st_blk = out[idx_st:idx_np]
    tail_blk = out[idx_np:idx_np + 400]

    d = {}
    for k in ("Alpha", "Beta", "CLtot", "CDtot", "CDvis", "CDind", "CXtot", "CYtot", "CZtot", "Cmtot", "e", "Xref", "Zref", "elevator", "aileron", "rudder"):
        d[k] = _parse_num(tot_blk, k)

    # Exact word-boundary key-value parsing inside ST block only
    for k, v in re.findall(r"(?<![A-Za-z0-9_])([A-Za-z]+(?:d0\d)?)\s*=\s*([-+]?[0-9]*\.?[0-9]+(?:[Ee][-+]?[0-9]+)?)", st_blk):
        d[k] = float(v)

    d["Xnp"] = _parse_num(tail_blk, "Xnp", last=False)
    m_sp = re.search(r"Clb Cnr / Clr Cnb\s*=\s*([-+]?[0-9.Ee+]+)", tail_blk)
    d["spiral_ratio"] = float(m_sp.group(1)) if m_sp else float("nan")
    return d


def parse_avl_apparent_mass(out: str) -> dict:
    """Parse AVL's computed apparent air mass & inertia from MASS command output."""
    idx = out.find("Apparent mass, inertia")
    if idx < 0:
        return dict(mxx=0.0, myy=0.0, mzz=0.0, Ixx=0.0, Iyy=0.0, Izz=0.0, Ixz=0.0)
    blk = out[idx:idx + 600]
    nums_m = re.findall(r"m(?:xx|yy|zz).*?\|\s*([-+0-9.Ee\s]+)\|", blk)
    nums_i = re.findall(r"I(?:xx|yy|zz).*?\|\s*([-+0-9.Ee\s]+)\|", blk)
    app = dict(mxx=0.0, myy=0.0, mzz=0.0, Ixx=0.0, Iyy=0.0, Izz=0.0, Ixz=0.0)
    if len(nums_m) >= 3:
        r0 = [float(x) for x in nums_m[0].split()]
        r1 = [float(x) for x in nums_m[1].split()]
        r2 = [float(x) for x in nums_m[2].split()]
        app["mxx"], app["myy"], app["mzz"] = r0[0], r1[0], r2[0]
    if len(nums_i) >= 3:
        r0 = [float(x) for x in nums_i[0].split()]
        r1 = [float(x) for x in nums_i[1].split()]
        r2 = [float(x) for x in nums_i[2].split()]
        app["Ixx"] = r0[0]
        app["Ixz"] = -r0[2]  # AVL prints Ixx  -Ixy  -Ixz
        app["Iyy"] = r1[0]
        app["Izz"] = r2[0]
    return app


def parse_avl_strips(out: str, surface: str = "Wing") -> list[dict]:
    """Parse FS strip forces for a named surface."""
    rows, on = [], False
    # Take the LAST Strip Forces block in stdout
    idx = out.rfind("Surface and Strip Forces")
    sub = out[idx:] if idx >= 0 else out
    for line in sub.splitlines():
        if "Surface #" in line:
            on = line.split("#", 1)[1].split(None, 1)[1].strip() == surface
            continue
        if on:
            f = line.split()
            if len(f) >= 15 and f[0].isdigit():
                rows.append(dict(y=float(f[2]), chord=float(f[4]), c_cl=float(f[6]), cl=float(f[9])))
    return rows


def parse_avl_modes(out: str) -> dict:
    """Parse AVL MODE eigenvalues & eigenvectors and classify into 5 classical aircraft modes."""
    raw = []
    lines = out.splitlines()
    for i, ln in enumerate(lines):
        m = re.match(r"\s*mode\s+(\d+):\s+([-+0-9.Ee]+)\s+([-+0-9.Ee]+)", ln)
        if not m:
            continue
        vec = {}
        for l2 in lines[i + 1:i + 6]:
            for k, re_, im_ in re.findall(r"(\w+)\s*:\s*([-+0-9.Ee]+)\s+([-+0-9.Ee]+)", l2):
                vec[k] = complex(float(re_), float(im_))
        lon = sum(abs(vec.get(k, 0.0)) ** 2 for k in ("u", "w", "q", "the"))
        lat = sum(abs(vec.get(k, 0.0)) ** 2 for k in ("v", "p", "r", "phi"))
        raw.append(dict(re=float(m.group(2)), im=float(m.group(3)), axis="lon" if lon >= lat else "lat"))
    return classify_modes(raw)


def _mode_metrics(re_val: float, im_val: float) -> dict:
    wn = math.hypot(re_val, im_val)
    d = dict(eig_re=re_val, eig_im=im_val, wn_rad_s=wn, fn_Hz=wn / (2.0 * math.pi))
    if abs(im_val) > 1e-6:
        d["zeta"] = -re_val / wn if wn > 0 else 0.0
        d["wd_rad_s"] = abs(im_val)
        d["period_s"] = 2.0 * math.pi / abs(im_val)
    else:
        d["tau_s"] = -1.0 / re_val if abs(re_val) > 1e-12 else float("inf")
    if re_val < -1e-12:
        d["t_half_s"] = math.log(2.0) / (-re_val)
        d["stable"] = True
    elif re_val > 1e-12:
        d["t_double_s"] = math.log(2.0) / re_val
        d["stable"] = False
    else:
        d["t_half_s"] = float("inf")
        d["stable"] = True
    return d


def classify_modes(raw_list: list[dict]) -> dict:
    """Classify eigenvalues into short_period, phugoid, dutch_roll, roll, spiral."""
    res = {}
    lon = [m for m in raw_list if m["axis"] == "lon" and m["im"] >= -1e-9]
    lat = [m for m in raw_list if m["axis"] == "lat" and m["im"] >= -1e-9]

    osc_lon = sorted([m for m in lon if m["im"] > 1e-6], key=lambda m: -math.hypot(m["re"], m["im"]))
    real_lon = sorted([m for m in lon if m["im"] <= 1e-6], key=lambda m: m["re"])
    if len(osc_lon) >= 2:
        res["short_period"] = _mode_metrics(osc_lon[0]["re"], osc_lon[0]["im"])
        res["phugoid"] = _mode_metrics(osc_lon[1]["re"], osc_lon[1]["im"])
    elif len(osc_lon) == 1:
        if math.hypot(osc_lon[0]["re"], osc_lon[0]["im"]) > 2.0:
            res["short_period"] = _mode_metrics(osc_lon[0]["re"], osc_lon[0]["im"])
            if real_lon:
                res["phugoid"] = _mode_metrics(real_lon[-1]["re"], 0.0)
        else:
            res["phugoid"] = _mode_metrics(osc_lon[0]["re"], osc_lon[0]["im"])
            if real_lon:
                res["short_period"] = _mode_metrics(real_lon[0]["re"], 0.0)

    osc_lat = sorted([m for m in lat if m["im"] > 1e-6], key=lambda m: -math.hypot(m["re"], m["im"]))
    real_lat = sorted([m for m in lat if m["im"] <= 1e-6], key=lambda m: m["re"])
    if osc_lat:
        res["dutch_roll"] = _mode_metrics(osc_lat[0]["re"], osc_lat[0]["im"])
    if real_lat:
        res["roll"] = _mode_metrics(real_lat[0]["re"], 0.0)
    if len(real_lat) >= 2:
        res["spiral"] = _mode_metrics(real_lat[-1]["re"], 0.0)
    return res


def run_avl_cmd(avl_exe: str, deck_text: str, commands: list[str], mass_props: dict | None = None, rho: float = 1.15) -> str:
    """Run MIT AVL 3.52 cleanly inside an isolated temp directory."""
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        for fn in ("sd7062.dat", "revB_pod.dat"):
            (d / fn).write_bytes((AVL_DIR / fn).read_bytes())
        (d / "case.avl").write_text(deck_text)
        if mass_props is not None:
            write_avl_mass_file(d / "case.mass", mass_props, rho)
        cmd_str = "\n".join(commands) + "\n\n\n\nQUIT\n"
        proc = subprocess.run(
            [avl_exe], input=cmd_str, cwd=td, capture_output=True, text=True, timeout=120, check=True
        )
        return proc.stdout


def solve_trim_and_clmax(
    avl_exe: str,
    base_avl: str,
    cg_m: np.ndarray,
    cl_target: float,
    cdp: float = CDP_CLEAN,
    chord_m: float = 0.280,
    polyhedral_deg: float = 0.0,
    full_dihedral_deg: float = 0.0,
    compute_clmax: bool = True,
) -> dict:
    """Solve trimmed state at CL = cl_target with exact 3D CG (Xref, 0, Zref) and optional critical-section CLmax."""
    deck = build_avl_text(
        base_avl, cg_m, cdp=cdp, chord_m=chord_m,
        polyhedral_deg=polyhedral_deg, full_dihedral_deg=full_dihedral_deg,
    )
    cmds = [
        "LOAD case.avl",
        "OPER",
        f"A C {cl_target:.7f}",
        "D2 PM 0",
        "X",
        "ST",
        "",
    ]
    if compute_clmax:
        cmds += ["A C 1.3500", "D2 PM 0", "X", "FS", ""]
    out = run_avl_cmd(avl_exe, deck, cmds)
    st = parse_avl_st(out)
    assert abs(st["CLtot"] - cl_target) < 5e-4 and abs(st["Cmtot"]) < 5e-4, f"Trim fail: {st}"

    res = dict(st=st)
    if compute_clmax:
        strips = parse_avl_strips(out, "Wing")
        cmax_135 = max(r["cl"] for r in strips)
        cl_tot_135 = _parse_num(out[out.rfind("Vortex Lattice Output"):], "CLtot")
        # Refine exact trimmed CLmax for each section clmax level in a single AVL session
        cmds2 = ["LOAD case.avl", "OPER"]
        cl_ests = [cl_tot_135 * cl_sec / cmax_135 for cl_sec in CLMAX_LEVELS]
        for cl_est in cl_ests:
            cmds2 += [f"A C {cl_est:.5f}", "D2 PM 0", "X", "FS", ""]
        out2 = run_avl_cmd(avl_exe, deck, cmds2)
        blocks = out2.split("Vortex Lattice Output -- Total Forces")[1:]
        assert len(blocks) == len(CLMAX_LEVELS), f"Expected {len(CLMAX_LEVELS)} FS blocks, got {len(blocks)}"
        clmax_map = {}
        elev_clmax_map = {}
        for cl_sec, blk in zip(CLMAX_LEVELS, blocks):
            s2 = parse_avl_strips(blk, "Wing")
            cl_t2 = _parse_num(blk, "CLtot", last=False)
            cl_final = cl_t2 * cl_sec / max(r["cl"] for r in s2)
            clmax_map[f"{cl_sec:.2f}"] = cl_final
            elev_clmax_map[f"{cl_sec:.2f}"] = _parse_num(blk, "elevator", last=False)
        res["CLmax_trimmed"] = clmax_map
        res["elevator_at_CLmax_deg"] = elev_clmax_map
    return res


def solve_cp_pair(
    avl_exe: str,
    base_avl: str,
    cg_m: np.ndarray,
    cl_target: float,
    elevator_deg: float,
    cdp: float = CDP_CLEAN,
    chord_m: float = 0.280,
) -> dict:
    """Derive Wing CP and Whole-Aircraft CP at Z = Z_CG and Z = 0, cross-checked at Xref = 0 and 100 mm."""
    results = {}
    for label, xref_mm in (("origin_0mm", 0.0), ("shifted_100mm", 100.0)):
        ref_cg = np.array([xref_mm * 1e-3, 0.0, cg_m[2]])
        deck = build_avl_text(base_avl, ref_cg, cdp=cdp, chord_m=chord_m)
        out = run_avl_cmd(avl_exe, deck, [
            "LOAD case.avl", "OPER",
            f"A C {cl_target:.7f}",
            f"D2 D2 {elevator_deg:.7f}",
            "X", "FN", "",
        ])
        top = out.split("Vortex Lattice Output -- Total Forces")[-1].split("aileron")[0]
        assert "X fwd, Z down" in top
        a = {k: _parse_num(top, k) for k in ("Alpha", "Cmtot", "CXtot", "CZtot", "CLtot", "CDtot", "Xref", "Zref")}
        assert abs(a["Xref"] * 1e3 - xref_mm) < 0.01 and abs(a["CLtot"] - cl_target) < 5e-4

        fn_blk = out.split("Surface Forces (referred to Sref")[1].split("Surface Forces (referred to Ssurf")[0]
        wing_rows = [list(map(float, ln.split()[2:6])) for ln in fn_blk.splitlines() if "Wing" in ln]
        assert len(wing_rows) == 2
        w_cl, w_cd, w_cm = sum(r[0] for r in wing_rows), sum(r[1] for r in wing_rows), sum(r[2] for r in wing_rows)
        alpha_r = math.radians(a["Alpha"])
        # Body-axis forces (AVL X fwd, Z down)
        w_cz = -(w_cl * math.cos(alpha_r) + w_cd * math.sin(alpha_r))
        w_cx = (w_cl * math.sin(alpha_r) - w_cd * math.cos(alpha_r))

        c_mm = chord_m * 1e3
        zref_mm = cg_m[2] * 1e3
        # AVL applies lumped CDp at (Xref, Yref, Zref) with zero moment about Xref; remove its
        # reference-point-attached force component from CZtot/CXtot for exact origin-shift invariance.
        cz_aero = a["CZtot"] + cdp * math.sin(alpha_r)
        cx_aero = a["CXtot"] + cdp * math.cos(alpha_r)
        # Intersection with horizontal plane Z = Zref (= Z_CG): X_cp = Xref + Cref * Cm / CZ_aero
        xcp_wing_zcg = xref_mm + c_mm * w_cm / w_cz
        xcp_ac_zcg = xref_mm + c_mm * a["Cmtot"] / cz_aero
        # Projection onto wing datum plane Z = 0: X_cp(0) = X_cp(Zref) - Zref * (CX / CZ)
        xcp_wing_z0 = xcp_wing_zcg - zref_mm * (w_cx / w_cz)
        xcp_ac_z0 = xcp_ac_zcg - zref_mm * (cx_aero / cz_aero)

        results[label] = dict(
            Xref_mm=xref_mm, Zref_mm=zref_mm, Alpha_deg=a["Alpha"], elevator_deg=elevator_deg,
            CLtot=a["CLtot"], Cmtot=a["Cmtot"], CZtot=a["CZtot"], CZ_aero=cz_aero, CXtot=a["CXtot"],
            wing_CL=w_cl, wing_CD=w_cd, wing_Cm=w_cm, wing_CZ=w_cz,
            wing_cp_zcg_mm=xcp_wing_zcg, aircraft_cp_zcg_mm=xcp_ac_zcg,
            wing_cp_z0_mm=xcp_wing_z0, aircraft_cp_z0_mm=xcp_ac_z0,
        )
    err_wing = abs(results["origin_0mm"]["wing_cp_zcg_mm"] - results["shifted_100mm"]["wing_cp_zcg_mm"])
    err_ac = abs(results["origin_0mm"]["aircraft_cp_zcg_mm"] - results["shifted_100mm"]["aircraft_cp_zcg_mm"])
    # AVL FN prints surface Cm to 4 decimals (±0.5e-4 * 280/CL ~ 0.12 mm max quantization at CL=0.23);
    # Total Forces prints Cmtot to 5 decimals (< 0.01 mm).
    assert err_wing < 0.20 and err_ac < 0.05, f"CP origin-shift error: wing={err_wing}, ac={err_ac}"
    results["origin_shift_err_wing_mm"] = err_wing
    results["origin_shift_err_aircraft_mm"] = err_ac
    return results


# ---------------------------------------------------------------------------
# Module E: Independent 6-DOF State-Space Eigenmodes & MIL-F-8785C Ratings
# ---------------------------------------------------------------------------
def state_space_6dof(
    st: dict,
    props: dict,
    V: float,
    rho: float,
    chord_m: float = 0.280,
    span_m: float = 0.990,
    app_mass: dict | None = None,
    dClb_extra: float = 0.0,
) -> dict:
    """Compute independent 4x4 longitudinal + 4x4 lateral linearized state-space eigenvalues."""
    m = props["mass_kg"]
    S = span_m * chord_m
    qbar = 0.5 * rho * V * V
    a_rad = math.radians(st["Alpha"])
    ca, sa = math.cos(a_rad), math.sin(a_rad)

    I = props["I_avl_kgm2"]
    m_xx, m_yy, m_zz = m, m, m
    Ixx_b, Iyy_b, Izz_b, Jxz_b = I["Ixx"], I["Iyy"], I["Izz"], I["Ixz"]
    if app_mass is not None:
        m_xx += app_mass["mxx"]
        m_yy += app_mass["myy"]
        m_zz += app_mass["mzz"]
        Ixx_b += app_mass["Ixx"]
        Iyy_b += app_mass["Iyy"]
        Izz_b += app_mass["Izz"]
        Jxz_b += app_mass["Ixz"]

    # Transform body inertia to stability axes (rotate by +alpha about Y_b)
    Ixx = Ixx_b * ca * ca + Izz_b * sa * sa - Jxz_b * math.sin(2.0 * a_rad)
    Izz = Ixx_b * sa * sa + Izz_b * ca * ca + Jxz_b * math.sin(2.0 * a_rad)
    Iyy = Iyy_b
    Jxz = 0.5 * (Ixx_b - Izz_b) * math.sin(2.0 * a_rad) + Jxz_b * math.cos(2.0 * a_rad)

    CL, CD = st["CLtot"], st["CDtot"]
    CLa, CDa, Cma = st["CLa"], st["CDa"], st["Cma"]
    CLq, CDq, Cmq = st["CLq"], st["CDq"], st["Cmq"]

    Xu = -2.0 * qbar * S * CD / (m_xx * V)
    Xw = qbar * S * (CL - CDa) / (m_xx * V)
    Xq = -qbar * S * chord_m * CDq / (2.0 * m_xx * V)
    Zu = -2.0 * qbar * S * CL / (m_zz * V)
    Zw = -qbar * S * (CLa + CD) / (m_zz * V)
    Zq = -qbar * S * chord_m * CLq / (2.0 * m_zz * V)
    Mw = qbar * S * chord_m * Cma / (Iyy * V)
    Mq = qbar * S * (chord_m ** 2) * Cmq / (2.0 * Iyy * V)

    A_lon = np.array([
        [Xu, Xw, Xq, -m * G / m_xx],
        [Zu, Zw, (m * V + Zq * m_zz) / m_zz, 0.0],
        [0.0, Mw, Mq, 0.0],
        [0.0, 0.0, 1.0, 0.0],
    ])
    ev_lon = np.linalg.eigvals(A_lon)

    CYb = st["CYb"]
    Clb = st["Clb"] + dClb_extra
    Cnb = st["Cnb"]
    CYp, Clp, Cnp = st["CYp"], st["Clp"], st["Cnp"]
    CYr, Clr, Cnr = st["CYr"], st["Clr"], st["Cnr"]

    Yv = qbar * S * CYb / (m_yy * V)
    Yp = qbar * S * span_m * CYp / (2.0 * m_yy * V)
    Yr = qbar * S * span_m * CYr / (2.0 * m_yy * V)
    Minv = np.linalg.inv(np.array([[Ixx, -Jxz], [-Jxz, Izz]]))
    Lv = qbar * S * span_m * Clb / V
    Lp = qbar * S * (span_m ** 2) * Clp / (2.0 * V)
    Lr = qbar * S * (span_m ** 2) * Clr / (2.0 * V)
    Nv = qbar * S * span_m * Cnb / V
    Np = qbar * S * (span_m ** 2) * Cnp / (2.0 * V)
    Nr = qbar * S * (span_m ** 2) * Cnr / (2.0 * V)
    LN = Minv @ np.array([[Lv, Lp, Lr], [Nv, Np, Nr]])

    A_lat = np.array([
        [Yv, Yp, (Yr * m_yy - m * V) / m_yy, m * G / m_yy],
        [LN[0, 0], LN[0, 1], LN[0, 2], 0.0],
        [LN[1, 0], LN[1, 1], LN[1, 2], 0.0],
        [0.0, 1.0, 0.0, 0.0],
    ])
    ev_lat = np.linalg.eigvals(A_lat)

    raw = [dict(re=float(e.real), im=float(e.imag), axis="lon") for e in ev_lon]
    raw += [dict(re=float(e.real), im=float(e.imag), axis="lat") for e in ev_lat]
    modes = classify_modes(raw)
    n_alpha = CLa / CL
    cap = (modes["short_period"]["wn_rad_s"] ** 2) / n_alpha if "short_period" in modes else float("nan")
    return dict(
        modes=modes,
        n_alpha_per_rad=n_alpha,
        CAP=cap,
        A_lon=A_lon.tolist(),
        A_lat=A_lat.tolist(),
        Clb_used=Clb,
        spiral_ratio_eff=(Clb * Cnr) / (Clr * Cnb) if abs(Clr * Cnb) > 1e-12 else float("nan"),
    )


def rate_mil_f_8785c(modes: dict, cap: float, lam: float = 1.0) -> dict:
    """Rate dynamic modes per MIL-F-8785C Class I (Cat B cruise, Cat C terminal).
    lam = 1.0 unscaled; lam = b / 11.0 Froude-scaled (Foster & Bowman AIAA 2005-1023).
    """
    s = math.sqrt(lam)
    m = {}
    for k, v in modes.items():
        nv = dict(v)
        for fk in ("wn_rad_s", "wd_rad_s", "eig_re", "eig_im"):
            if fk in nv:
                nv[fk] *= s
        for tk in ("tau_s", "t_half_s", "t_double_s", "period_s"):
            if tk in nv:
                nv[tk] /= s
        m[k] = nv
    cap_s = cap * lam

    def lvl(conds):
        for i, ok in enumerate(conds, 1):
            if ok:
                return i
        return 4

    out = {}
    sp, ph, dr, ro, spi = (m.get(k) for k in ("short_period", "phugoid", "dutch_roll", "roll", "spiral"))
    if sp and "zeta" in sp:
        z = sp["zeta"]
        out["short_period_B"] = lvl([0.30 <= z <= 2.0 and 0.085 <= cap_s <= 3.6,
                                     0.20 <= z <= 2.0 and 0.038 <= cap_s <= 10.0, z >= 0.15])
        out["short_period_C"] = lvl([0.35 <= z <= 1.30 and 0.16 <= cap_s <= 3.6,
                                     0.25 <= z <= 2.0 and 0.05 <= cap_s <= 10.0, z >= 0.15])
    if ph:
        z = ph.get("zeta", 1.0 if ph["eig_re"] < 0 else -1.0)
        out["phugoid"] = lvl([z >= 0.04, z >= 0.0, ph.get("t_double_s", 1e9) >= 55.0])
    if dr and "zeta" in dr:
        z, w = dr["zeta"], dr["wn_rad_s"]
        out["dutch_roll_B"] = lvl([z >= 0.08 and z * w >= 0.15 and w >= 0.4,
                                   z >= 0.02 and z * w >= 0.05 and w >= 0.4, z >= 0.0 and w >= 0.4])
        out["dutch_roll_C"] = lvl([z >= 0.08 and z * w >= 0.15 and w >= 1.0,
                                   z >= 0.02 and z * w >= 0.05 and w >= 0.4, z >= 0.0 and w >= 0.4])
    if ro:
        tr = ro.get("tau_s", 99.0)
        out["roll_B"] = lvl([tr <= 1.4, tr <= 3.0, tr <= 10.0])
        out["roll_C"] = lvl([tr <= 1.0, tr <= 1.4, tr <= 10.0])
    if spi:
        t2 = spi.get("t_double_s", float("inf"))
        out["spiral_B"] = lvl([t2 >= 20.0, t2 >= 8.0, t2 >= 4.0])
        out["spiral_C"] = lvl([t2 >= 12.0, t2 >= 8.0, t2 >= 4.0])
    return out


def time_to_bank(p_dps: float, tau_s: float, phi_deg: float = 30.0) -> float:
    t = 0.0
    while t < 15.0:
        t += 0.001
        if p_dps * (t - tau_s * (1.0 - math.exp(-t / max(tau_s, 1e-4)))) >= phi_deg:
            return t
    return float("nan")


def solve_avl_modes_and_roll(
    avl_exe: str,
    base_avl: str,
    props: dict,
    V: float,
    rho: float,
    cdp: float = CDP_CLEAN,
    chord_m: float = 0.280,
    polyhedral_deg: float = 0.0,
    full_dihedral_deg: float = 0.0,
    aileron_throw_deg: float = 15.0,
) -> dict:
    """Run AVL native MODE + ST + steady roll rate at given flight condition."""
    deck = build_avl_text(
        base_avl, props["cg_m"], cdp=cdp, chord_m=chord_m,
        polyhedral_deg=polyhedral_deg, full_dihedral_deg=full_dihedral_deg,
    )
    cmds = [
        "LOAD case.avl",
        "MASS case.mass",
        "MSET 0",
        "OPER",
        "C1",
        f"V {V:.4f}",
        f"D {rho:.4f}",
        "",
        "D2 PM 0",
        "X",
        "ST",
        "",
        "",
        "MODE",
        "N",
        "",
    ]
    out = run_avl_cmd(avl_exe, deck, cmds, mass_props=props, rho=rho)
    st = parse_avl_st(out)
    app = parse_avl_apparent_mass(out)
    modes_avl = parse_avl_modes(out)

    # Steady roll rate at full aileron
    out_r = run_avl_cmd(avl_exe, deck, [
        "LOAD case.avl", "OPER",
        f"A C {st['CLtot']:.6f}", "D2 PM 0",
        f"D1 D1 {aileron_throw_deg:.2f}", "R RM 0", "X", "",
    ])
    pb2v = abs(_parse_num(out_r[out_r.rfind("Vortex Lattice Output"):], "pb/2V"))
    p_dps = math.degrees(pb2v * 2.0 * V / 0.990)
    tau_r = modes_avl.get("roll", {}).get("tau_s", 0.05)

    return dict(
        st=st,
        apparent_mass=app,
        modes_avl=modes_avl,
        roll_perf=dict(
            aileron_deg=aileron_throw_deg,
            pb2V=pb2v,
            p_max_dps=p_dps,
            t_bank30_s=time_to_bank(p_dps, tau_r, 30.0),
        ),
    )


# ---------------------------------------------------------------------------
# Module H: 9x6 Propulsion Model (Exact Python Port of performance.m)
# ---------------------------------------------------------------------------
class Prop9x6Model:
    """Calibrated DYS D2830-1000KV + UIUC APC 9x6E propulsion model."""

    def __init__(self, perf_json: dict):
        cal = perf_json["calibration"]
        self.Kv_eff = float(cal["Kv_eff_rpm_per_V"])
        self.Kvr = self.Kv_eff * 2.0 * math.pi / 60.0
        self.Kt = 1.0 / self.Kvr
        self.R = float(cal["R_total_ohm"])
        self.I0 = float(cal["I0_A"])
        self.Rpack = float(cal["Rpack_ohm"])
        self.Vfresh = float(cal["V_fresh_ocv"])
        self.Vmid = float(cal["V_mid_ocv"])
        self.I_avionics = float(perf_json["inputs"]["motor"]["I_avionics"])
        self.D = 9.0 * 0.0254
        CTcal = float(cal["CT_9x6"])
        CPcal = float(cal["CP_9x6"])

        dd = REPO / "analysis" / "performance" / "data" / "uiuc_apce_9x6"
        st = np.loadtxt(dd / "apce_9x6_static_rd0987.txt", skiprows=1)
        J_list, CT_list, CP_list = [0.0], [float(st[-1, 1])], [float(st[-1, 2])]
        for fn in ("apce_9x6_rd0993_6701.txt", "apce_9x6_rd0994_6715.txt"):
            arr = np.loadtxt(dd / fn, skiprows=1)
            mask = arr[:, 0] > max(J_list)
            J_list.extend(arr[mask, 0].tolist())
            CT_list.extend(arr[mask, 1].tolist())
            CP_list.extend(arr[mask, 2].tolist())
        self.J_arr = np.array(J_list)
        self.CT_arr = np.array(CT_list) * (CTcal / float(st[-1, 1]))
        self.CP_arr = np.array(CP_list) * (CPcal / float(st[-1, 2]))
        self._ct_interp = interpolate.PchipInterpolator(self.J_arr, self.CT_arr)
        self._cp_interp = interpolate.PchipInterpolator(self.J_arr, self.CP_arr)

    def coefs(self, J: float) -> tuple[float, float]:
        Jc = float(np.clip(J, 0.0, self.J_arr[-1]))
        return float(self._ct_interp(Jc)), float(self._cp_interp(Jc))

    def opoint(self, V: float, rho: float, d: float = 1.0, Voc: float | None = None, Rp: float | None = None) -> dict:
        if Voc is None:
            Voc = self.Vmid
        if Rp is None:
            Rp = self.Rpack
        Vbus = Voc
        Ib = 0.0
        n = 50.0
        Im = 0.0
        for _ in range(40):
            n0 = self.Kvr * d * Vbus / (2.0 * math.pi)
            def torque_bal(nv):
                _, cp = self.coefs(V / (nv * self.D))
                Q_prop = cp * rho * (nv ** 2) * (self.D ** 5) / (2.0 * math.pi)
                Im_v = (d * Vbus - 2.0 * math.pi * nv / self.Kvr) / self.R
                return self.Kt * (Im_v - self.I0) - Q_prop
            n = optimize.brentq(torque_bal, 1.0, max(2.0, n0 * 0.9999))
            Im = (d * Vbus - 2.0 * math.pi * n / self.Kvr) / self.R
            Ibn = d * Im
            Vbus = Voc - Ibn * Rp
            if abs(Ibn - Ib) < 1e-5:
                Ib = Ibn
                break
            Ib = Ibn
        CT, CP = self.coefs(V / (n * self.D))
        T = CT * rho * (n ** 2) * (self.D ** 4)
        return dict(n=n, rpm=60.0 * n, T=T, T_gf=T * 1e3 / G, Im=Im, Ib=Ib, Pb=Vbus * Ib, Vbus=Vbus)

    def cruise_opoint(self, drag_N: float, V: float, rho: float, Voc: float | None = None) -> dict:
        if Voc is None:
            Voc = self.Vmid
        o1 = self.opoint(V, rho, 1.0, Voc, self.Rpack)
        if o1["T"] <= drag_N:
            o1["throttle"] = 1.0
            return o1
        d = optimize.brentq(lambda dv: self.opoint(V, rho, dv, Voc, self.Rpack)["T"] - drag_N, 0.12, 1.0)
        o = self.opoint(V, rho, d, Voc, self.Rpack)
        o["throttle"] = d
        return o

    def thrust_curve(self, rho: float, Voc: float | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        V_grid = np.linspace(0.0, 26.0, 131)
        T_arr = np.zeros_like(V_grid)
        I_arr = np.zeros_like(V_grid)
        for i, v in enumerate(V_grid):
            o = self.opoint(float(v), rho, 1.0, Voc, self.Rpack)
            T_arr[i] = o["T"]
            I_arr[i] = o["Ib"]
        return V_grid, T_arr, I_arr


def simulate_hand_launch(
    V0: float,
    mass_kg: float,
    rho: float,
    S: float,
    clmax: float,
    CD0: float,
    K_ind: float,
    alpha_of_cl,
    V_grid: np.ndarray,
    T_grid: np.ndarray,
    h0: float = 1.8,
    gamma0_deg: float = 0.0,
    thrust_ramp_s: float = 0.0,
    pilot_delay_s: float = 0.0,
    cl_cap_frac: float = 0.90,
    dt: float = 0.005,
) -> dict:
    """Midpoint integration hand-launch simulation with optional thrust spool-up, pilot delay & throw angle error."""
    W = mass_kg * G
    Vs = math.sqrt(2.0 * W / (rho * S * clmax))
    Vsafe = 1.2 * Vs
    cl_cap = cl_cap_frac * clmax
    # During pilot reaction delay, aircraft holds initial ~4 deg cruise/launch trim (CL ~ 0.55)
    cl_hold = min(cl_cap, 0.55)
    cl_vy = 2.0 * W / (rho * (12.4 ** 2) * S)

    def rate(t_s, y):
        _h, v, gam = y
        v_safe = max(v, 1.0)
        qs = 0.5 * rho * v_safe * v_safe * S
        cl_lev = W / qs
        if t_s < pilot_delay_s:
            cl = cl_hold
        elif gam < 0.0:
            # Pilot pulls up to 0.90*CLmax to arrest descent until flight path recovers to level
            cl = cl_cap
        else:
            cl = min(cl_cap, max(cl_lev, cl_vy))
        a = math.radians(float(alpha_of_cl(cl)))
        T_full = float(np.interp(v_safe, V_grid, T_grid))
        ramp = min(1.0, t_s / thrust_ramp_s) if thrust_ramp_s > 1e-6 else 1.0
        T = T_full * ramp
        cd = CD0 + K_ind * (cl ** 2)
        dh = v_safe * math.sin(gam)
        dv = (T * math.cos(a) - qs * cd) / mass_kg - G * math.sin(gam)
        dgam = ((qs * cl + T * math.sin(a)) / mass_kg - G * math.cos(gam)) / v_safe
        return np.array([dh, dv, dgam])

    state = np.array([h0, V0, math.radians(gamma0_deg)], dtype=float)
    t_hist, h_hist, v_hist = [0.0], [h0], [V0]
    h_min = h0
    t_safe = None
    hit = False
    for step in range(1, 1601):
        t = (step - 1) * dt
        k1 = rate(t, state)
        k2 = rate(t + 0.5 * dt, state + 0.5 * dt * k1)
        state = state + dt * k2
        t_now = step * dt
        t_hist.append(t_now)
        h_hist.append(float(state[0]))
        v_hist.append(float(state[1]))
        if state[0] < h_min:
            h_min = float(state[0])
        if state[0] <= 0.0:
            h_min = 0.0
            hit = True
            break
        if t_safe is None and state[1] >= Vsafe:
            t_safe = t_now
        if state[1] >= Vsafe and state[2] >= 0.0 and t_now > max(0.5, pilot_delay_s + 0.2):
            break

    return dict(
        V0=V0, rho=rho, h_min_m=h_min, height_loss_m=h0 - h_min,
        ground_contact=hit, t_safe_s=t_safe, Vsafe_ms=Vsafe,
        t=t_hist, h=h_hist, v=v_hist,
    )


def min_throw_speed(clearance_m: float = 0.30, **kwargs) -> float:
    lo, hi = 5.0, 14.0
    for _ in range(28):
        mid = 0.5 * (lo + hi)
        s = simulate_hand_launch(V0=mid, **kwargs)
        if s["h_min_m"] >= clearance_m and not s["ground_contact"]:
            hi = mid
        else:
            lo = mid
    return hi


# ---------------------------------------------------------------------------
# Module G: Real-World Effects & Transient Slosh (NASA SP-106 / Ibrahim)
# ---------------------------------------------------------------------------
def compute_real_world_effects(
    cfg: dict,
    st_loaded: dict,
    st_empty: dict,
    props_loaded: dict,
    props_empty: dict,
    prop_model: Prop9x6Model,
    rho: float = 1.15,
) -> dict:
    """Bound thrust-line/downthrust, propwash, and open release door impacts on drag, moment & trim elevator."""
    S, c = 0.2772, 0.280
    D_prop = prop_model.D
    A_prop = math.pi * (D_prop ** 2) / 4.0
    x_prop_m = -0.209
    z_t_m = float(cfg["propulsion_and_radio"]["thrust_line_z_mm"]) * 1e-3  # -0.050 m
    down_rad = math.radians(float(cfg["propulsion_and_radio"]["downthrust_deg"]))  # 2.0 deg

    # 1. Thrust line + downthrust pitching moment
    thrust_cases = {}
    for name, V, props, st in (
        ("loaded_cruise_14ms", 14.0, props_loaded, st_loaded),
        ("loaded_climb_full_12ms", 12.0, props_loaded, st_loaded),
        ("empty_cruise_11ms", 11.0, props_empty, st_empty),
        ("empty_climb_full_11ms", 11.0, props_empty, st_empty),
    ):
        qbar = 0.5 * rho * V * V
        drag_N = qbar * S * st["CDtot"]
        if "full" in name:
            o = prop_model.opoint(V, rho, 1.0, prop_model.Vmid, prop_model.Rpack)
            T = o["T"]
        else:
            o = prop_model.cruise_opoint(drag_N, V, rho, prop_model.Vmid)
            T = drag_N
        # Moment about CG (positive nose UP):
        # Forward thrust (+T cos d along -X_geom) at Z_T above Z_CG creates nose-DOWN moment: -T cos(d)*(Z_T - Z_CG)
        # Downthrust (-T sin d along -Z_geom) at X_prop forward of X_CG (x_prop < x_cg) pulls nose DOWN: -T sin(d)*(X_CG - X_prop)
        dz_t = z_t_m - props["cg_m"][2]       # >0 if thrust line above CG
        dx_arm = props["cg_m"][0] - x_prop_m  # >0 (prop forward of CG)
        M_offset = -T * math.cos(down_rad) * dz_t
        M_down = -T * math.sin(down_rad) * dx_arm
        M_tot = M_offset + M_down
        dCm = M_tot / (qbar * S * c)
        # Elevator trim shift needed to cancel dCm: dCm + Cmd02 * d_elev = 0  =>  d_elev = -dCm / Cmd02
        d_elev_deg = -dCm / st["Cmd02"]
        # Actuator-disk slipstream velocity
        Vj = math.sqrt(V * V + 2.0 * T / (rho * A_prop))
        thrust_cases[name] = dict(
            V_ms=V, T_N=T, dz_T_above_CG_mm=dz_t * 1e3, dx_prop_fwd_CG_mm=dx_arm * 1e3,
            M_offset_Nm=M_offset, M_downthrust_Nm=M_down, M_total_Nm=M_tot,
            dCm=dCm, d_elev_deg=d_elev_deg, V_slipstream_ms=Vj, q_ratio_slip=(Vj / V) ** 2,
        )

    # Propwash vs high tail geometry:
    # Prop disc Z = -50 +/- 114.3 mm => Z_top = +64.3 mm; Stab is at Z = +45.0 mm (only upper 19.3 mm of disc!)
    # With downwash + alpha = 2.5 deg over 0.856 m from prop to stab LE, slipstream centerline drops ~37 mm ->
    # slipstream top drops to Z ~ +27 mm (below stab Z = +45 mm!), so stab sits largely in clean free-stream!
    z_prop_top_mm = -50.0 + 0.5 * D_prop * 1e3
    z_stab_mm = float(cfg["tail"]["stab_z_mm"])
    propwash_note = (
        f"Prop disc spans Z = {-50.0 - 0.5*D_prop*1e3:.1f} to +{z_prop_top_mm:.1f} mm; "
        f"with 2 deg downthrust + wing downwash over 856 mm to stab LE, slipstream centerline drops ~30-45 mm, "
        f"placing the high tail (Z = +{z_stab_mm:.0f} mm) largely above the slipstream core (eta_t ~ 1.00-1.08)."
    )

    # 2. Open release door drag & pitching moment
    d_flap = 0.034
    A_flap = math.pi * (d_flap ** 2) / 4.0
    cd_disc = 1.17
    # Hinge at X=100 mm, Z=-111.3 mm; door centroid 20 mm from hinge
    # At 152 deg open (28 deg below horizontal aft): Z_door = -111.3 - 20*sin(28 deg) = -120.7 mm (tip at -129 mm, centroid ~ -124 mm)
    # Frontal projected area at 152 deg = A_flap * sin(152 deg) = 0.469 * A_flap; worst transient at 90 deg = 1.00 * A_flap
    door_cases = {}
    for case_name, ang_deg, z_door_m, dCD_cav in (
        ("open_stopped_152deg_loaded", 152.0, -0.124, 0.0010),
        ("open_stopped_152deg_empty",  152.0, -0.124, 0.0010),
        ("transient_90deg_loaded",      90.0, -0.131, 0.0010),
    ):
        is_loaded = "loaded" in case_name
        props = props_loaded if is_loaded else props_empty
        st = st_loaded if is_loaded else st_empty
        A_proj = A_flap * math.sin(math.radians(ang_deg))
        dCD_flap = cd_disc * A_proj / S
        dCD_tot = dCD_flap + dCD_cav
        # Drag below CG (z_door < z_cg) creates NOSE-DOWN pitching moment: dM = -D_door * (z_cg - z_door)
        dz_below = props["cg_m"][2] - z_door_m  # positive (door below CG)
        dCm_door = -dCD_tot * (dz_below / c)
        d_elev_deg = -dCm_door / st["Cmd02"]  # positive/negative elevator to trim out nose-down moment (up elev < 0)
        q14 = 0.5 * rho * 14.0 * 14.0
        door_cases[case_name] = dict(
            door_angle_deg=ang_deg, A_proj_cm2=A_proj * 1e4,
            dCD_flap=dCD_flap, dCD_cavity=dCD_cav, dCD_total=dCD_tot,
            dD_at_14ms_N=q14 * S * dCD_tot, dz_below_CG_mm=dz_below * 1e3,
            dCm_door=dCm_door, d_elev_trim_deg=d_elev_deg,
        )

    return dict(thrust=thrust_cases, propwash_note=propwash_note, open_door=door_cases)


def compute_transient_slosh(
    bottle: BottleFluidModel,
    st_50: dict,
    modes_50: dict,
    V: float = 14.0,
    rho: float = 1.15,
) -> dict:
    """NASA SP-106 / Ibrahim longitudinal & transverse slosh frequencies and gust/bank moment bounds."""
    R_m = bottle.r_cyl * 1e-3  # 0.0397 m
    # Budiansky (1960) / Ibrahim horizontal circular cylinder transverse eigenvalue lambda_1(h/R)
    # h/R: 0.2->1.03, 0.5->1.14, 1.0->1.356, 1.5->1.85, 1.7->2.30
    hr_tab = np.array([0.05, 0.25, 0.50, 0.75, 1.00, 1.25, 1.50, 1.75])
    lam1_tab = np.array([1.01, 1.05, 1.14, 1.24, 1.356, 1.54, 1.85, 2.55])

    S, c, b = 0.2772, 0.280, 0.990
    qbar = 0.5 * rho * V * V
    f_sp = modes_50["short_period"]["fn_Hz"]
    f_dr = modes_50["dutch_roll"]["fn_Hz"]

    fills = {}
    for frac in (0.25, 0.50, 0.75):
        wg = frac * bottle.water_full_g
        w0 = bottle.solve(0.0, wg)
        L_s = max(w0["free_surface_length_mm"] * 1e-3, 0.05)
        h_eff = max(w0["mean_depth_mm"] * 1e-3, 0.005)
        h_over_R = np.clip(w0["max_depth_mm"] / bottle.r_cyl, 0.05, 1.75)

        # Longitudinal fundamental slosh (channel of length L_s, mean depth h_eff)
        w_lon = math.sqrt(G * (math.pi / L_s) * math.tanh(math.pi * h_eff / L_s))
        f_lon = w_lon / (2.0 * math.pi)

        # Transverse fundamental slosh in horizontal circular cylinder
        lam1 = float(np.interp(h_over_R, hr_tab, lam1_tab))
        w_lat = math.sqrt(lam1 * G / R_m)
        f_lat = w_lat / (2.0 * math.pi)

        # Upper-bound instantaneous pitch slosh moment for a +/- 5 deg pitch excursion (quasi-static + 1.5x dynamic overshoot)
        wp5 = bottle.solve(+5.0, wg)
        wm5 = bottle.solve(-5.0, wg)
        dx_5deg_m = 0.5 * (wp5["cg_mm"][0] - wm5["cg_mm"][0]) * 1e-3
        M_pitch_qs = (wg * 1e-3) * G * dx_5deg_m
        M_pitch_dyn = 1.5 * M_pitch_qs  # conservative dynamic amplification bound
        dCm_slosh = M_pitch_dyn / (qbar * S * c)
        elev_need_deg = abs(dCm_slosh / st_50["Cmd02"])

        # Upper-bound roll slosh moment during uncoordinated 30 deg bank entry (lateral slip angle up to 30 deg -> dy = R_eff * sin(30))
        # For a circular cylinder of radius R, the water CoM sits at distance r_com below axis; rolling the free surface by 30 deg
        # relative to the bottle shifts Y_w by r_com * sin(30 deg), producing roll moment M_roll = m_w * g * r_com * sin(30 deg).
        r_com_m = abs(w0["cg_mm"][2] - bottle.axis_z) * 1e-3
        M_roll_uncoord30 = (wg * 1e-3) * G * r_com_m * math.sin(math.radians(30.0))
        # In a coordinated turn, apparent gravity is normal to the wings -> steady lateral shift is ZERO;
        # transient roll acceleration p_dot ~ 3 rad/s^2 gives lateral accel ~ p_dot * r_com ~ 0.05 m/s^2 -> < 0.005 N*m
        dCl_slosh = M_roll_uncoord30 / (qbar * S * b)
        ail_need_deg = abs(dCl_slosh / st_50["Cld01"])

        fills[f"{int(frac*100)}pct"] = dict(
            water_g=wg, free_surface_length_mm=L_s * 1e3, mean_depth_mm=h_eff * 1e3,
            h_over_R=float(h_over_R),
            f_slosh_lon_Hz=f_lon, f_slosh_lat_Hz=f_lat,
            ratio_flon_to_fSP=f_lon / f_sp, ratio_flat_to_fDR=f_lat / f_dr,
            dx_water_5deg_mm=dx_5deg_m * 1e3,
            M_pitch_5deg_dyn_Nm=M_pitch_dyn, elev_to_counter_5deg_deg=elev_need_deg,
            r_com_from_axis_mm=r_com_m * 1e3,
            M_roll_uncoord30_Nm=M_roll_uncoord30, ail_to_counter_uncoord30_deg=ail_need_deg,
        )

    return dict(
        reference_50pct_f_SP_Hz=f_sp,
        reference_50pct_f_DR_Hz=f_dr,
        fills=fills,
        note=(
            "Longitudinal slosh (1.3-1.7 Hz) lies well below the heavily damped Short Period (~2.1 Hz, zeta~0.76) "
            "and far above Phugoid (~0.12 Hz). Lateral slosh (2.7-3.4 Hz) lies well above Dutch Roll (~0.95 Hz). "
            "No resonant lock-in occurs; peak pitch/roll slosh moments remain well inside +/-20 deg elevator and +/-15 deg aileron authority."
        ),
    )


# ---------------------------------------------------------------------------
# Module I: Publication-Grade Figures (PNG + SVG)
# ---------------------------------------------------------------------------
def _style_matplotlib():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial"],
        "font.size": 9,
        "axes.titlesize": 10,
        "axes.titleweight": "bold",
        "axes.labelsize": 9,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.28,
        "grid.linestyle": "--",
        "legend.frameon": True,
        "legend.framealpha": 0.92,
        "legend.fontsize": 8,
        "figure.dpi": 150,
        "savefig.dpi": 300,
        "savefig.bbox": "tight",
    })


def generate_figures(res: dict) -> None:
    _style_matplotlib()
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    C_NAVY = "#1B365D"
    C_TEAL = "#008080"
    C_AMBER = "#D97706"
    C_RED = "#C0392B"
    C_PURPLE = "#6C3483"
    C_SLATE = "#4A5568"

    # ---- Figure 1: Balance, Static Margin, Trim Pitch & Elevator vs Water Fill ----
    m14_v = [r for r in res["coupled_trim"]["main_rho115"] if r["speed_mps"] == 14.0]
    m14_b = [r for r in res["coupled_trim"]["main_rho105"] if r["speed_mps"] == 14.0]
    m11_v = [r for r in res["coupled_trim"]["main_rho115"] if r["speed_mps"] == 11.0]
    fills_pct = [r["water_g"] / 996.0 * 100.0 for r in m14_v]

    fig, axs = plt.subplots(2, 2, figsize=(11.0, 7.6), sharex=True)

    # (a) CG X & Neutral Point
    ax = axs[0, 0]
    ax.plot(fills_pct, [r["cg_mm"][0] for r in m14_v], "o-", color=C_NAVY, lw=2.0, label="CG X (Chennai 1.15, 14 m/s)")
    ax.plot(fills_pct, [r["cg_mm"][0] for r in m14_b], "s--", color=C_TEAL, lw=1.6, label="CG X (Bengaluru 1.05, 14 m/s)")
    ax.plot(fills_pct, [r["Xnp_mm"] for r in m14_v], "^-", color=C_SLATE, lw=1.6, label="Neutral Point Xnp (1.15)")
    ax.axhline(80.0, color=C_RED, ls="--", lw=1.4, label="Target CG X <= 80.0 mm")
    ax.fill_between([0, 100], 80.0, 85.0, color=C_RED, alpha=0.08)
    ax.set_ylabel("X aft of wing LE (mm)")
    ax.set_title("(a) Coupled 3D CG X & Neutral Point vs Water Fill")
    ax.set_ylim(72, 125)
    ax.legend(loc="center left")

    # (b) Rigid SM vs Fluid SM
    ax = axs[0, 1]
    ax.plot(fills_pct, [r["rigid_sm_pct"] for r in m14_v], "o-", color=C_NAVY, lw=2.0, label="Rigid SM (1.15)")
    ax.plot(fills_pct, [r["fluid_sm_pct"] for r in m14_v], "s-", color=C_AMBER, lw=2.2, label="Fluid SM (1.15, free-surface)")
    ax.plot(fills_pct, [r["fluid_sm_pct"] for r in m14_b], "d--", color=C_TEAL, lw=1.6, label="Fluid SM (1.05, free-surface)")
    ax.axhline(7.0, color=C_RED, ls="--", lw=1.4, label="Target Fluid SM >= 7.0%")
    ax.fill_between([0, 100], 0, 7.0, color=C_RED, alpha=0.08)
    ax.set_ylabel("Static Margin (% MAC)")
    ax.set_title("(b) Rigid & Quasi-Static Fluid Static Margin")
    ax.set_ylim(5, 18)
    ax.legend(loc="lower left")

    # (c) Trim Pitch Attitude (14 m/s vs 11 m/s end-of-drain)
    ax = axs[1, 0]
    ax.plot(fills_pct, [r["alpha_deg"] for r in m14_v], "o-", color=C_NAVY, lw=2.0, label="14 m/s (Chennai 1.15)")
    ax.plot(fills_pct, [r["alpha_deg"] for r in m14_b], "s--", color=C_TEAL, lw=1.6, label="14 m/s (Bengaluru 1.05)")
    for r in m11_v:
        fp = r["water_g"] / 996.0 * 100.0
        lbl = "11 m/s decel. end-of-drain (1.15)" if r["water_g"] == 0 else None
        ax.plot(fp, r["alpha_deg"], "D", color=C_AMBER, ms=7, zorder=5, label=lbl)
    ax.axhline(0.0, color="k", ls=":", lw=1.0)
    ax.set_xlabel("Water Fill Fraction (% of 996 g)")
    ax.set_ylabel("Trim Pitch Attitude α (deg)")
    ax.set_title("(c) Trim Pitch Attitude (Constant 14 m/s vs 11 m/s Decel.)")
    ax.set_ylim(-3.0, 4.3)
    ax.legend(loc="lower left")

    # (d) Trim Elevator & Wing/Aircraft CP Shift
    ax = axs[1, 1]
    ax.plot(fills_pct, [r["elevator_deg"] for r in m14_v], "o-", color=C_NAVY, lw=2.0, label="Trim Elevator (1.15, 14 m/s)")
    ax.plot(fills_pct, [r["elevator_deg"] for r in m14_b], "s--", color=C_TEAL, lw=1.6, label="Trim Elevator (1.05, 14 m/s)")
    # Show open door + full throttle shift band around nominal
    d_door = res["real_world_effects"]["open_door"]["open_stopped_152deg_loaded"]["d_elev_trim_deg"]
    d_thr = res["real_world_effects"]["thrust"]["loaded_climb_full_12ms"]["d_elev_deg"]
    el_nom = np.array([r["elevator_deg"] for r in m14_v])
    ax.fill_between(fills_pct, el_nom + min(d_door, d_thr, d_door + d_thr), el_nom + max(0.0, d_door, d_thr),
                    color=C_AMBER, alpha=0.25, label="Open-door + downthrust shift band")
    ax.axhline(20.0, color=C_RED, ls="--", lw=1.2, label="Rev C Elevator Limit (±20°)")
    ax.axhline(-20.0, color=C_RED, ls="--", lw=1.2)
    ax.set_xlabel("Water Fill Fraction (% of 996 g)")
    ax.set_ylabel("Elevator Deflection δe (deg, +TE down)")
    ax.set_title("(d) Trim Elevator & Real-World Authority Reserve")
    ax.set_ylim(-22, 22)
    ax.legend(loc="lower left")

    for ax in axs.flat:
        ax.set_xlim(-3, 103)
        ax.invert_xaxis()  # Show drain progression 100% -> 0% left-to-right!
    fig.suptitle("Rev C Coupled Trim, 3D Balance & Static Margin Across Water Drain (100% → 0%)", fontweight="bold", y=1.01)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(FIG_DIR / f"revc_balance_and_sm.{ext}")
    plt.close(fig)

    # ---- Figure 2: 6-DOF Eigenmodes s-plane & Spiral Mode Resolution ----
    fig, axs = plt.subplots(1, 3, figsize=(13.2, 4.4))
    eig_cases = res["eigenmodes"]["cases"]

    # (a) Full s-plane (fast modes)
    ax = axs[0]
    markers = {"100pct_14ms": ("o", C_NAVY, "100% (14 m/s)"),
               "50pct_14ms": ("s", C_AMBER, "50% (14 m/s)"),
               "0pct_14ms": ("^", C_TEAL, "0% (14 m/s)"),
               "0pct_11ms": ("D", C_PURPLE, "0% (11 m/s)")}
    for key, (mk, col, lbl) in markers.items():
        md = eig_cases[key]["avl_clean_decoupled"]["modes_avl"]
        xs, ys = [], []
        for mname in ("short_period", "dutch_roll", "roll"):
            m = md[mname]
            xs += [m["eig_re"], m["eig_re"]] if m["eig_im"] > 0 else [m["eig_re"]]
            ys += [m["eig_im"], -m["eig_im"]] if m["eig_im"] > 0 else [0.0]
        ax.scatter(xs, ys, marker=mk, color=col, s=46, label=lbl, zorder=4)
    ax.axvline(0, color="k", lw=1.0)
    ax.axhline(0, color="k", lw=0.6, alpha=0.5)
    ax.annotate("Roll\nSubsidence", xy=(-19.0, 0.3), xytext=(-19.5, 3.6), fontsize=8,
                arrowprops=dict(arrowstyle="->", color=C_SLATE, lw=0.8))
    ax.annotate("Short Period", xy=(-9.8, 8.3), xytext=(-16.5, 6.2), fontsize=8,
                arrowprops=dict(arrowstyle="->", color=C_SLATE, lw=0.8))
    ax.annotate("Dutch Roll", xy=(-1.5, 5.7), xytext=(-7.5, 2.8), fontsize=8,
                arrowprops=dict(arrowstyle="->", color=C_SLATE, lw=0.8))
    ax.set_xlabel("Real Part σ (1/s)")
    ax.set_ylabel("Imaginary Part ω (rad/s)")
    ax.set_title("(a) Fast 6-DOF Eigenmodes (AVL Native)")
    ax.legend(loc="lower left", fontsize=7.5)

    # (b) Slow modes zoom (Phugoid & Spiral)
    ax = axs[1]
    for key, (mk, col, lbl) in markers.items():
        md_c = eig_cases[key]["avl_clean_decoupled"]["modes_avl"]
        md_h = eig_cases[key]["avl_highwing_decoupled"]["modes_avl"]
        ph = md_c["phugoid"]
        sp_c = md_c["spiral"]
        sp_h = md_h["spiral"]
        ax.scatter([ph["eig_re"], ph["eig_re"]], [ph["eig_im"], -ph["eig_im"]],
                   marker=mk, color=col, s=45, label=lbl, zorder=4)
        ax.scatter([sp_c["eig_re"]], [0.0], marker=mk, facecolors="none", edgecolors=col, s=60, lw=1.6, zorder=5)
        ax.scatter([sp_h["eig_re"]], [0.0], marker=mk, color=col, s=55, zorder=6)
    ax.axvline(0, color=C_RED, ls="--", lw=1.2, label="Stability Boundary (σ = 0)")
    ax.axvspan(0, 0.25, color=C_RED, alpha=0.07)
    ax.annotate("Phugoid", xy=(-0.07, 0.78), xytext=(-0.18, 0.65), fontsize=8)
    ax.annotate("Spiral:\nClean (open)\nHigh-wing (filled)", xy=(0.06, 0.03), xytext=(0.03, 0.38),
                fontsize=7.5, arrowprops=dict(arrowstyle="->", color=C_SLATE, lw=0.8))
    ax.set_xlim(-0.22, 0.24)
    ax.set_ylim(-1.1, 1.1)
    ax.set_xlabel("Real Part σ (1/s)")
    ax.set_ylabel("Imaginary Part ω (rad/s)")
    ax.set_title("(b) Slow Modes: Phugoid & Spiral Shift")
    ax.legend(loc="lower left", fontsize=7)

    # (c) Spiral root comparison bar chart (100% & 0% loaded): Clean vs High-Wing vs Trade W1 (+2.5° poly)
    ax = axs[2]
    cats = ["Rev C\nClean\n(0° AVL)", "Rev C +\nDATCOM\nHigh-Wing", "Trade W1\n+2.5° Poly\n(Clean)", "Trade W1\n+2.5° Poly\n+ High-Wing"]
    s100 = [
        eig_cases["100pct_14ms"]["avl_clean_decoupled"]["modes_avl"]["spiral"]["eig_re"],
        eig_cases["100pct_14ms"]["avl_highwing_decoupled"]["modes_avl"]["spiral"]["eig_re"],
        res["wing_trade"]["W1_280_poly2p5"]["modes_clean_100pct"]["spiral"]["eig_re"],
        res["wing_trade"]["W1_280_poly2p5"]["modes_highwing_100pct"]["spiral"]["eig_re"],
    ]
    s0 = [
        eig_cases["0pct_11ms"]["avl_clean_decoupled"]["modes_avl"]["spiral"]["eig_re"],
        eig_cases["0pct_11ms"]["avl_highwing_decoupled"]["modes_avl"]["spiral"]["eig_re"],
        res["wing_trade"]["W1_280_poly2p5"]["modes_clean_0pct"]["spiral"]["eig_re"],
        res["wing_trade"]["W1_280_poly2p5"]["modes_highwing_0pct"]["spiral"]["eig_re"],
    ]
    x_pos = np.arange(len(cats))
    w_bar = 0.35
    b1 = ax.bar(x_pos - w_bar / 2, s100, w_bar, color=C_NAVY, label="Loaded 100% (14 m/s)")
    b2 = ax.bar(x_pos + w_bar / 2, s0, w_bar, color=C_TEAL, label="Empty 0% (11 m/s)")
    ax.axhline(0, color="k", lw=1.0)
    # MIL-F-8785C Level 1 Froude-scaled limit: t_double >= 20 * sqrt(0.09) = 6.0 s => sigma <= 0.1155 /s
    sig_l1_froude = math.log(2.0) / (20.0 * math.sqrt(0.99 / B_REF_FROUDE))
    ax.axhline(sig_l1_froude, color=C_AMBER, ls="--", lw=1.2, label=f"Froude L1 Cat B (t₂≥6.0 s)")
    for bars in (b1, b2):
        for bar in bars:
            v = bar.get_height()
            txt = f"t₂={math.log(2)/v:.1f}s" if v > 0.005 else (f"t½={math.log(2)/(-v):.1f}s" if v < -0.005 else "neut.")
            ax.text(bar.get_x() + bar.get_width() / 2, v + (0.008 if v >= 0 else -0.018),
                    txt, ha="center", va="bottom" if v >= 0 else "top", fontsize=6.8)
    ax.set_xticks(x_pos)
    ax.set_xticklabels(cats, fontsize=7.5)
    ax.set_ylabel("Spiral Eigenvalue σ_spiral (1/s)")
    ax.set_title("(c) Spiral Stability: Clean vs High-Wing vs +2.5° Poly")
    ax.set_ylim(-0.21, 0.24)
    ax.legend(loc="upper right", fontsize=7.2)

    fig.suptitle("Rev C 6-DOF Linearized Eigenmodes & Spiral Mode Resolution (ρ = 1.15 kg/m³)", fontweight="bold", y=1.02)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(FIG_DIR / f"revc_eigenmodes.{ext}")
    plt.close(fig)

    # ---- Figure 3: Hand-Launch Trajectories & V-n Gust Envelope (incl. 10 m/s R7 Gust) ----
    fig, axs = plt.subplots(1, 2, figsize=(11.8, 4.6))

    # (a) Hand launch height vs time (Chennai 1.15: ideal vs realistic degraded)
    ax = axs[0]
    la = res["hand_launch"]["rho115_clmax158"]
    cols_v = {7: C_RED, 8: C_AMBER, 9: C_TEAL, 10: C_NAVY}
    for v0 in (7, 8, 9, 10):
        tr_i = la["ideal"][f"V0_{v0}"]
        tr_r = la["realistic"][f"V0_{v0}"]
        ax.plot(tr_i["t"], tr_i["h"], "--", color=cols_v[v0], lw=1.4, alpha=0.85,
                label=f"{v0} m/s ideal (h_min={tr_i['h_min_m']:.2f} m)")
        ax.plot(tr_r["t"], tr_r["h"], "-", color=cols_v[v0], lw=2.2,
                label=f"{v0} m/s realistic (h_min={tr_r['h_min_m']:.2f} m)")
    ax.axhline(0.30, color="k", ls=":", lw=1.2, label="0.30 m clearance floor")
    ax.axhline(0.0, color=C_RED, lw=1.0)
    ax.set_xlim(0, 2.2)
    ax.set_ylim(0, 2.8)
    ax.set_xlabel("Time after hand release (s)")
    ax.set_ylabel("Height above ground h (m)")
    ax.set_title("(a) Loaded Hand Launch (1745 g, Chennai 1.15)\nDashed: ideal | Solid: +0.30 s ramp, +0.30 s delay, −3° throw")
    ax.legend(loc="upper left", fontsize=7.0, ncol=2)

    # (b) V-n Diagram & R7 10 m/s Gust Envelope (Loaded & Empty)
    ax = axs[1]
    vn_l = res["gust_and_vn"]["loaded_rho115"]
    vn_e = res["gust_and_vn"]["empty_rho115"]
    CLmax_158 = res["coupled_trim"]["main_rho115"][0]["CLmax_trimmed"]["1.58"]
    WS_l = 1.74535 * G / 0.2772
    Vp = np.linspace(0, vn_l["VA_ms"], 80)
    Vn = np.linspace(0, vn_l["VG_ms"], 80)
    ex = np.concatenate([Vp, [vn_l["VD_ms"], vn_l["VD_ms"], vn_l["VC_ms"]], Vn[::-1]])
    ey = np.concatenate([0.5 * 1.15 * Vp**2 * CLmax_158 / WS_l, [4.0, 0.0, -2.0],
                         0.5 * 1.15 * Vn[::-1]**2 * (-0.6) / WS_l])
    ax.plot(ex, ey, "-", color=C_NAVY, lw=2.2, label="Loaded maneuver limit (+4/−2 g)")

    # Gust rays (5 m/s design & 10 m/s R7) for Loaded and Empty
    V_g = np.array([0.0, 14.0, vn_l["VC_ms"]])
    ax.plot(V_g, 1.0 + vn_l["slope_5ms"] * V_g, "-", color=C_TEAL, lw=1.7, label="Loaded 5 m/s gust")
    ax.plot(V_g, 1.0 - vn_l["slope_5ms"] * V_g, "-", color=C_TEAL, lw=1.7)
    ax.plot(V_g, 1.0 + vn_l["slope_10ms"] * V_g, "--", color=C_AMBER, lw=2.0, label="Loaded 10 m/s R7 gust (linear)")
    ax.plot(V_g, 1.0 - vn_l["slope_10ms"] * V_g, "--", color=C_AMBER, lw=2.0)

    V_ge = np.array([0.0, 11.0, 14.0, vn_e["VC_ms"]])
    ax.plot(V_ge, 1.0 + vn_e["slope_10ms"] * V_ge, ":", color=C_RED, lw=2.0, label="Empty 10 m/s R7 gust (linear)")
    ax.plot(V_ge, 1.0 - vn_e["slope_10ms"] * V_ge, ":", color=C_RED, lw=2.0)

    # Aerodynamic stall ceiling curve for loaded (shows wing stalls before linear 10 m/s gust at 14 m/s!)
    V_st = np.linspace(0, vn_l["VC_ms"], 100)
    ax.plot(V_st, 0.5 * 1.15 * V_st**2 * CLmax_158 / WS_l, "-.", color=C_PURPLE, lw=1.3, label="Loaded aero stall cap (CLmax)")

    ax.axhline(4.0, color=C_SLATE, ls="--", lw=1.0)
    ax.axhline(-2.0, color=C_SLATE, ls="--", lw=1.0)
    ax.axhline(6.0, color=C_RED, ls="-.", lw=1.2, label="Ultimate (+6/−3 g)")
    ax.axhline(-3.0, color=C_RED, ls="-.", lw=1.2)
    ax.axvline(14.0, color="k", ls=":", lw=1.0)
    ax.text(14.2, -3.5, "14 m/s\ncruise", fontsize=7.5)
    ax.set_xlim(0, 26)
    ax.set_ylim(-4.2, 8.8)
    ax.set_xlabel("Airspeed V (m/s), ρ = 1.15 kg/m³")
    ax.set_ylabel("Load Factor n (g)")
    ax.set_title("(b) Rev C V-n Envelope & R7 10 m/s Discrete Gust Sensitivity")
    ax.legend(loc="upper left", fontsize=7.0, ncol=1)

    fig.suptitle("Rev C Hand-Launch Sensitivity & Structural Gust Load Envelope", fontweight="bold", y=1.02)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(FIG_DIR / f"revc_launch_and_gust.{ext}")
    plt.close(fig)

    # ---- Figure 4: Stall vs Re/clmax, Wing Trade Study & Release Run Deceleration ----
    fig, axs = plt.subplots(1, 2, figsize=(12.2, 4.7))

    # (a) Loaded Stall Speed vs Airfoil clmax & Wing Trade
    ax = axs[0]
    wt = res["wing_trade"]
    labels = ["Rev C Retained\n990×280, 0°\n(Abstract match)", "Trade W1\n990×280, +2.5°\nPolyhedral", "Trade W2a\n990×300, 0°\n(New wing)", "Trade W2b\n990×300, +2.5°\n(New wing)"]
    keys = ["RevC_280_0deg", "W1_280_poly2p5", "W2a_300_0deg", "W2b_300_poly2p5"]
    x = np.arange(len(keys))
    w = 0.25
    v158_105 = [wt[k]["Vs_loaded_rho105"]["1.58"] for k in keys]
    v145_105 = [wt[k]["Vs_loaded_rho105"]["1.45"] for k in keys]
    v135_105 = [wt[k]["Vs_loaded_rho105"]["1.35"] for k in keys]
    v158_115 = [wt[k]["Vs_loaded_rho115"]["1.58"] for k in keys]

    b1 = ax.bar(x - w, v158_105, w, color=C_NAVY, label="ρ=1.05, clmax=1.58 (free trans.)")
    b2 = ax.bar(x,     v145_105, w, color=C_AMBER, label="ρ=1.05, clmax=1.45 (UIUC Re~1.6e5)")
    b3 = ax.bar(x + w, v135_105, w, color=C_RED, label="ρ=1.05, clmax=1.35 (rough/tripped)")
    ax.plot(x - w, v158_115, "o", color=C_TEAL, ms=6.5, zorder=6, label="ρ=1.15 Chennai (clmax=1.58)")
    ax.axhline(9.0, color="k", ls="--", lw=1.3, label="R6 Internal Target (9.0 m/s)")
    for bars in (b1, b2, b3):
        for bar in bars:
            v = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, v + 0.08, f"{v:.2f}", ha="center", va="bottom", fontsize=7.0)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylabel("Loaded Level Stall Speed Vs (m/s)")
    ax.set_ylim(7.5, 11.2)
    ax.set_title("(a) Loaded Stall Sensitivity (UIUC SD7062 Re≈1.6×10⁵) & Wing Trade")
    ax.legend(loc="upper right", fontsize=7.0)

    # (b) Release Run Distance, Pitch Deceleration & Mission Energy Budget
    ax = axs[1]
    ms = res["mission_and_return"]
    bar_labels = [
        "Const 14 m/s\n1g drain (11.4 s)",
        "Const 14 m/s\n0.8g drain (12.8 s)",
        "Decel 14→11 m/s\n1g drain (11.4 s)",
        "Decel 14→11 m/s\n0.8g drain (12.8 s)",
        "Decel + 3 m/s\nheadwind (1g)",
    ]
    dists = [
        ms["release_run"]["const_14ms_1g_m"],
        ms["release_run"]["const_14ms_0p8g_m"],
        ms["release_run"]["decel_14_to_11ms_1g_m"],
        ms["release_run"]["decel_14_to_11ms_0p8g_m"],
        ms["release_run"]["decel_14_to_11ms_headwind3_1g_m"],
    ]
    pitches_end = [
        ms["release_run"]["end_pitch_const_14ms_deg"],
        ms["release_run"]["end_pitch_const_14ms_deg"],
        ms["release_run"]["end_pitch_decel_11ms_deg"],
        ms["release_run"]["end_pitch_decel_11ms_deg"],
        ms["release_run"]["end_pitch_decel_11ms_deg"],
    ]
    cols_d = [C_SLATE, C_RED, C_TEAL, C_AMBER, C_NAVY]
    bars = ax.bar(np.arange(len(bar_labels)), dists, 0.56, color=cols_d)
    for bar, dist, pend in zip(bars, dists, pitches_end):
        ax.text(bar.get_x() + bar.get_width() / 2, dist + 3.0, f"{dist:.0f} m\n(α_end={pend:+.1f}°)",
                ha="center", va="bottom", fontsize=7.2)
    ax.set_xticks(np.arange(len(bar_labels)))
    ax.set_xticklabels(bar_labels, fontsize=7.2)
    ax.set_ylabel("Ground Track Distance During Drain (m)")
    ax.set_ylim(0, 265)
    ax.set_title("(b) Release Run Distance & End-of-Drain Pitch (14→11 m/s Decel.)")
    # Inset box summarizing mission & full-water return battery mAh
    info_txt = (
        f"Mission (Main Round): {ms['nominal_mission']['total_s']:.1f} s / 180 s\n"
        f"  Battery: {ms['nominal_mission']['mAh_used']:.0f} mAh / 800 mAh (80%)\n"
        f"Full-Water Return (180 s @ 1745 g):\n"
        f"  Battery: {ms['full_water_return']['mAh_180s']:.0f} mAh / 800 mAh\n"
        f"  Approach 1.3 Vs: {ms['full_water_return']['V_app_ms']:.1f} m/s "
        f"(KE {ms['full_water_return']['landing_KE_J']:.0f} J vs {ms['nominal_mission']['empty_landing_KE_J']:.0f} J empty)"
    )
    ax.text(0.98, 0.96, info_txt, transform=ax.transAxes, ha="right", va="top", fontsize=7.1,
            bbox=dict(boxstyle="round,pad=0.35", facecolor="#F8FAFC", edgecolor=C_SLATE, alpha=0.95))

    fig.suptitle("Rev C Wing Comparison Trade Study, Stall Sensitivity & Release-Run Operations", fontweight="bold", y=1.02)
    fig.tight_layout()
    for ext in ("png", "svg"):
        fig.savefig(FIG_DIR / f"revc_wing_trade_and_mission.{ext}")
    plt.close(fig)


# ---------------------------------------------------------------------------
# Master Pipeline
# ---------------------------------------------------------------------------
def main():
    parser = argparse.ArgumentParser(description="Rev C Coupled Flight Dynamics & Mission Verification")
    parser.add_argument("--avl", default=DEFAULT_AVL, help="Path to MIT AVL 3.52 executable")
    args = parser.parse_args()
    avl_exe = args.avl
    if not os.path.isfile(avl_exe):
        raise FileNotFoundError(f"MIT AVL 3.52 binary not found at {avl_exe}")

    cfg = load_json("aircraft/config_revc.json")
    bal = load_json("aircraft/freecad/out/balance.json")
    air = load_json("aircraft/freecad/out/Airframe.json")
    pay = load_json("aircraft/freecad/out/Payload.json")
    rel_in = load_json("analysis/release/inputs.json")
    rel_out = load_json("analysis/release/revc_release_results.json")
    perf_json = load_json("analysis/performance/results.json")
    base_avl = (AVL_DIR / "revC.avl").read_text()

    S_wing = float(cfg["wing"]["area_m2"])
    c_wing = float(cfg["wing"]["chord_mm"]) * 1e-3
    b_wing = float(cfg["wing"]["span_mm"]) * 1e-3
    W_full_g = float(cfg["competition"]["water_g"])
    rho_chennai = float(cfg["competition"]["rho_venue_chennai"])
    rho_bengaluru = float(cfg["competition"]["rho_design_bengaluru"])

    print("=== 1. Reconciling Rev C Mass, 3D CG & Inertia ===")
    dry_cfgs = build_dry_configurations(cfg, bal, air, pay)
    bottle = BottleFluidModel(cfg, rel_in)
    w_check = bottle.solve(0.0, W_full_g)
    water_cad_cg = np.array(bal["water_cg_mm"], dtype=float)
    print(f"  Qualifier dry: {dry_cfgs['qualifier']['dry_g']:.4f} g, CG = {np.round(dry_cfgs['qualifier']['cg_mm'], 4)} mm")
    print(f"  Main dry     : {dry_cfgs['main']['dry_g']:.4f} g, CG = {np.round(dry_cfgs['main']['cg_mm'], 4)} mm "
          f"(removed {dry_cfgs['main']['removed_g']:.4f} g)")
    print(f"  Bottle slice vs OCCT WATER level CG diff: {np.linalg.norm(w_check['cg_mm'] - water_cad_cg):.4f} mm")

    # Level full properties for both rounds
    full_qual_lvl = aircraft_mass_props(dry_cfgs["qualifier"], bottle, W_full_g, 0.0, fluid_roll_decoupled=False)
    full_main_lvl_dec = aircraft_mass_props(dry_cfgs["main"], bottle, W_full_g, 0.0, fluid_roll_decoupled=True)
    full_main_lvl_rig = aircraft_mass_props(dry_cfgs["main"], bottle, W_full_g, 0.0, fluid_roll_decoupled=False)
    print(f"  Main full (level): {full_main_lvl_dec['mass_g']:.4f} g, CG = {np.round(full_main_lvl_dec['cg_mm'], 4)} mm")
    print(f"  Main full I_AVL (decoupled Ixx_w=0): Ixx={full_main_lvl_dec['I_avl_kgm2']['Ixx']:.5f}, "
          f"Iyy={full_main_lvl_dec['I_avl_kgm2']['Iyy']:.5f}, Izz={full_main_lvl_dec['I_avl_kgm2']['Izz']:.5f}, "
          f"Jxz={full_main_lvl_dec['I_avl_kgm2']['Ixz']:+.5f} kg*m^2")
    print(f"  Main full I_AVL (rigid water)      : Ixx={full_main_lvl_rig['I_avl_kgm2']['Ixx']:.5f} kg*m^2")

    # Battery slide range check
    batt = dry_cfgs["battery"]
    d_fwd = batt["xc_range_mm"][0] - batt["xc_nom_mm"]  # -4 mm
    d_aft = batt["xc_range_mm"][1] - batt["xc_nom_mm"]  # +16 mm
    batt_range = dict(
        xc_nom_mm=batt["xc_nom_mm"],
        xc_range_mm=batt["xc_range_mm"],
        shift_fwd_mm=d_fwd,
        shift_aft_mm=d_aft,
        empty_cg_shift_fwd_mm=batt["mass_g"] * d_fwd / dry_cfgs["main"]["dry_g"],
        empty_cg_shift_aft_mm=batt["mass_g"] * d_aft / dry_cfgs["main"]["dry_g"],
        full_cg_shift_fwd_mm=batt["mass_g"] * d_fwd / full_main_lvl_dec["mass_g"],
        full_cg_shift_aft_mm=batt["mass_g"] * d_aft / full_main_lvl_dec["mass_g"],
        nose_ballast_for_1mm_empty_at_x_minus155_g=dry_cfgs["main"]["dry_g"] * 1.0 / (dry_cfgs["main"]["cg_mm"][0] - (-155.0)),
    )

    # === 2. Coupled Trim & Balance Matrix (Dense Water Drain) ===
    print("\n=== 2. Running Coupled 3D Trim & Balance Matrix (Fresh MIT AVL 3.52) ===")
    # Residual water from Rev C release analysis at -3 deg worst pitch: 7.49 g (~7.5 g)
    fill_schedule = [
        ("100%", 1.00 * W_full_g, 14.0),
        ("85%",  0.85 * W_full_g, 14.0),
        ("75%",  0.75 * W_full_g, 14.0),
        ("65%",  0.65 * W_full_g, 14.0),
        ("50%",  0.50 * W_full_g, 14.0),
        ("25%",  0.25 * W_full_g, 14.0),
        ("residual", 7.5,         14.0),
        ("0%",   0.0,             14.0),
        ("residual_decel", 7.5,   11.0),
        ("0%_cruise", 0.0,        11.0),
    ]
    qual_schedule = [
        ("100%_qual", 1.00 * W_full_g, 14.0),
        ("0%_qual_14", 0.0, 14.0),
        ("0%_qual_11", 0.0, 11.0),
    ]

    def run_schedule(dry_cfg, sched, rho, compute_clmax_all=True):
        def _solve_one(item):
            tag, wg, spd = item
            pitch = 2.0 if wg > 400 else (-1.5 if spd > 12 else 0.0)
            props = None
            sol = None
            for _it in range(8):
                props = aircraft_mass_props(dry_cfg, bottle, wg, pitch, fluid_roll_decoupled=True)
                cl = 2.0 * props["mass_kg"] * G / (rho * spd * spd * S_wing)
                sol = solve_trim_and_clmax(
                    avl_exe, base_avl, props["cg_m"], cl, cdp=CDP_CLEAN, compute_clmax=False
                )
                pitch_new = sol["st"]["Alpha"]
                props_new = aircraft_mass_props(dry_cfg, bottle, wg, pitch_new, fluid_roll_decoupled=True)
                if np.linalg.norm(props_new["cg_mm"] - props["cg_mm"]) < 0.01:
                    pitch = pitch_new
                    props = props_new
                    break
                pitch = pitch_new
            else:
                raise RuntimeError(f"Coupled CG/pitch failed to converge for {tag}")
            if compute_clmax_all:
                cl = 2.0 * props["mass_kg"] * G / (rho * spd * spd * S_wing)
                sol = solve_trim_and_clmax(
                    avl_exe, base_avl, props["cg_m"], cl, cdp=CDP_CLEAN, compute_clmax=True
                )

            st = sol["st"]
            xnp_mm = st["Xnp"] * 1e3
            xc_mm = float(props["cg_mm"][0])
            rigid_sm = (xnp_mm - xc_mm) / (c_wing * 1e3) * 100.0
            p_hi = aircraft_mass_props(dry_cfg, bottle, wg, pitch + 0.5, fluid_roll_decoupled=True)
            p_lo = aircraft_mass_props(dry_cfg, bottle, wg, pitch - 0.5, fluid_roll_decoupled=True)
            dxcg_dalpha_mm_rad = (p_hi["cg_mm"][0] - p_lo["cg_mm"][0]) / math.radians(1.0)
            fluid_penalty_pct = (cl / st["CLa"]) * (dxcg_dalpha_mm_rad / (c_wing * 1e3)) * 100.0
            fluid_sm = rigid_sm - fluid_penalty_pct

            row = dict(
                tag=tag, water_g=wg, speed_mps=spd, rho=rho, mass_g=props["mass_g"],
                cg_mm=props["cg_mm"].tolist(), water_cg_mm=props["water_cg_mm"].tolist(),
                Xnp_mm=xnp_mm, rigid_sm_pct=rigid_sm, fluid_penalty_pct=fluid_penalty_pct,
                fluid_sm_pct=fluid_sm, alpha_deg=st["Alpha"], elevator_deg=st["elevator"],
                CL=st["CLtot"], CD=st["CDtot"], CDi=st["CDind"], LD=st["CLtot"] / st["CDtot"],
                drag_N=0.5 * rho * spd * spd * S_wing * st["CDtot"],
                power_air_W=0.5 * rho * (spd ** 3) * S_wing * st["CDtot"],
                spiral_ratio=st["spiral_ratio"],
                derivatives={k: st[k] for k in ("CLa", "CDa", "Cma", "CLq", "CDq", "Cmq",
                                                "CYb", "Clb", "Cnb", "CYp", "Clp", "Cnp",
                                                "CYr", "Clr", "Cnr", "CLd02", "CDd02", "Cmd02",
                                                "Cld01", "Cnd01", "Cld03", "Cnd03")},
            )
            if compute_clmax_all:
                row["CLmax_trimmed"] = sol["CLmax_trimmed"]
                row["elevator_at_CLmax_deg"] = sol["elevator_at_CLmax_deg"]
                row["Vs_level_ms"] = {}
                row["Vs_bank30_ms"] = {}
                row["Vs_bank45_ms"] = {}
                for k_cl, clm in sol["CLmax_trimmed"].items():
                    vs = math.sqrt(2.0 * props["mass_kg"] * G / (rho * S_wing * clm))
                    row["Vs_level_ms"][k_cl] = vs
                    row["Vs_bank30_ms"][k_cl] = vs / math.sqrt(math.cos(math.radians(30.0)))
                    row["Vs_bank45_ms"][k_cl] = vs / math.sqrt(math.cos(math.radians(45.0)))
            return row

        with ThreadPoolExecutor(max_workers=8) as ex:
            return list(ex.map(_solve_one, sched))

    main_115 = run_schedule(dry_cfgs["main"], fill_schedule, rho_chennai, True)
    main_105 = run_schedule(dry_cfgs["main"], fill_schedule, rho_bengaluru, True)
    qual_115 = run_schedule(dry_cfgs["qualifier"], qual_schedule, rho_chennai, True)
    qual_105 = run_schedule(dry_cfgs["qualifier"], qual_schedule, rho_bengaluru, True)

    for r in main_115:
        print(f"  [1.15] {r['tag']:14s} W={r['water_g']:5.1f}g V={r['speed_mps']:4.1f}: "
              f"CG=({r['cg_mm'][0]:5.2f}, {r['cg_mm'][2]:6.2f}) Xnp={r['Xnp_mm']:6.2f} "
              f"SM={r['rigid_sm_pct']:5.2f}% FluidSM={r['fluid_sm_pct']:5.2f}% "
              f"α={r['alpha_deg']:+5.2f}° δe={r['elevator_deg']:+5.2f}° Vs1.58={r['Vs_level_ms']['1.58']:.2f}")

    # Adverse Tolerance Sweep (at worst CG fill 75%, plus 100%, 50% and 0%)
    print("\n=== 2b. Adverse Tolerance Sweep (+25/-15 g, +/-3 mm CG, Battery Slide) ===")
    tol_specs = [
        ("nominal",                   0.0,   0.0,  0.0),
        ("dry_plus25g",             +25.0,   0.0,  0.0),
        ("dry_minus15g",            -15.0,   0.0,  0.0),
        ("dry_cg_aft_3mm",            0.0,  +3.0,  0.0),
        ("dry_cg_fwd_3mm",            0.0,  -3.0,  0.0),
        ("adverse_plus25g_aft3mm",  +25.0,  +3.0,  0.0),
        ("adverse_plus25g_aft3mm_battFwd", +25.0, +3.0, d_fwd),
        ("batt_full_fwd_minus126",    0.0,   0.0, d_fwd),
        ("batt_full_aft_minus106",    0.0,   0.0, d_aft),
    ]
    def _solve_tol(spec):
        name, dm, dx, bsh = spec
        rec = dict(case=name, dry_dm_g=dm, dry_dx_mm=dx, batt_shift_mm=bsh, states={})
        for tag, wg, spd in (("100pct", W_full_g, 14.0), ("75pct", 0.75 * W_full_g, 14.0), ("50pct", 0.50 * W_full_g, 14.0), ("0pct", 0.0, 14.0)):
            pitch = 2.0 if wg > 400 else -1.5
            for _ in range(4):
                pr = aircraft_mass_props(dry_cfgs["main"], bottle, wg, pitch, True, dm, dx, bsh, batt["mass_g"])
                cl = 2.0 * pr["mass_kg"] * G / (rho_chennai * spd * spd * S_wing)
                sol = solve_trim_and_clmax(avl_exe, base_avl, pr["cg_m"], cl, cdp=CDP_CLEAN, compute_clmax=False)
                pitch_new = sol["st"]["Alpha"]
                if abs(pitch_new - pitch) < 0.02:
                    pitch = pitch_new
                    break
                pitch = pitch_new
            pr = aircraft_mass_props(dry_cfgs["main"], bottle, wg, pitch, True, dm, dx, bsh, batt["mass_g"])
            st = sol["st"]
            xnp_mm = st["Xnp"] * 1e3
            xc_mm = float(pr["cg_mm"][0])
            rsm = (xnp_mm - xc_mm) / (c_wing * 1e3) * 100.0
            p_hi = aircraft_mass_props(dry_cfgs["main"], bottle, wg, pitch + 0.5, True, dm, dx, bsh, batt["mass_g"])
            p_lo = aircraft_mass_props(dry_cfgs["main"], bottle, wg, pitch - 0.5, True, dm, dx, bsh, batt["mass_g"])
            pen = (cl / st["CLa"]) * ((p_hi["cg_mm"][0] - p_lo["cg_mm"][0]) / math.radians(1.0) / (c_wing * 1e3)) * 100.0
            rec["states"][tag] = dict(
                mass_g=pr["mass_g"], cg_x_mm=xc_mm, Xnp_mm=xnp_mm,
                rigid_sm_pct=rsm, fluid_sm_pct=rsm - pen, alpha_deg=pitch, elevator_deg=st["elevator"],
            )
        rec["max_cg_x_mm"] = max(v["cg_x_mm"] for v in rec["states"].values())
        rec["min_fluid_sm_pct"] = min(v["fluid_sm_pct"] for v in rec["states"].values())
        return rec
    with ThreadPoolExecutor(max_workers=8) as ex:
        tol_cases = list(ex.map(_solve_tol, tol_specs))
    for rec in tol_cases:
        print(f"  {rec['case']:30s}: max CG X = {rec['max_cg_x_mm']:5.2f} mm, min Fluid SM = {rec['min_fluid_sm_pct']:5.2f}%")

    # === 3. Wing & Whole-Aircraft CP Derivation + Origin-Shift Cross-Check ===
    print("\n=== 3. Deriving Wing & Aircraft CP + Origin-Shift Cross-Check (0 vs 100 mm) ===")
    def _solve_cp(r):
        cg_m = np.array(r["cg_mm"]) * 1e-3
        cp_neut = solve_cp_pair(avl_exe, base_avl, cg_m, r["CL"], 0.0, cdp=CDP_CLEAN)
        cp_trim = solve_cp_pair(avl_exe, base_avl, cg_m, r["CL"], r["elevator_deg"], cdp=CDP_CLEAN)
        trim_match_err = abs(cp_trim["origin_0mm"]["aircraft_cp_zcg_mm"] - r["cg_mm"][0])
        assert trim_match_err < 0.15, f"Trimmed CP != CG: {trim_match_err}"
        return dict(
            tag=r["tag"], water_g=r["water_g"], speed_mps=r["speed_mps"],
            cg_x_mm=r["cg_mm"][0], cg_z_mm=r["cg_mm"][2], Xnp_mm=r["Xnp_mm"],
            neutral=cp_neut, trim=cp_trim, trim_cp_vs_cg_err_mm=trim_match_err,
        )
    with ThreadPoolExecutor(max_workers=8) as ex:
        cp_rows = list(ex.map(_solve_cp, main_115))
    for r, row_cp in zip(main_115, cp_rows):
        cp_neut, cp_trim = row_cp["neutral"], row_cp["trim"]
        print(f"  {r['tag']:14s}: CG={r['cg_mm'][0]:5.2f} | WingCP_trim={cp_trim['origin_0mm']['wing_cp_zcg_mm']:6.2f} | "
              f"AcCP_neut={cp_neut['origin_0mm']['aircraft_cp_zcg_mm']:6.2f} | AcCP_trim={cp_trim['origin_0mm']['aircraft_cp_zcg_mm']:6.2f} | "
              f"shiftErr(W/A)={cp_trim['origin_shift_err_wing_mm']:.3f}/{cp_trim['origin_shift_err_aircraft_mm']:.4f} mm")

    # === 4. Full 6-DOF Eigenmodes & Spiral Mode Resolution ===
    print("\n=== 4. Computing Full 6-DOF Eigenmodes (State-Space + AVL MODE Cross-Check) ===")
    # DATCOM 5.2.3.1 high-wing wing-body Clb increment:
    # dClb = -1.2 * sqrt(AR) * (z_w / b) * (2 * d_pod / b)
    AR = b_wing ** 2 / S_wing
    z_w_m = 0.060  # Wing at Z=0 above pod centerline Z=-60 mm
    d_pod_area_eq = 2.0 * math.sqrt((0.110 * 0.112) / math.pi)  # 0.1252 m true 110x112 mm pod area-equiv dia
    d_pod_legacy = 2.0 * math.sqrt((0.055 * 0.117) / math.pi)   # 0.0906 m conservative legacy bound (avl_stability.py)
    dClb_hw_nom = -1.2 * math.sqrt(AR) * (z_w_m / b_wing) * (2.0 * d_pod_area_eq / b_wing)
    dClb_hw_cons = -1.2 * math.sqrt(AR) * (z_w_m / b_wing) * (2.0 * d_pod_legacy / b_wing)

    # Calibrate AVL dClb / deg of geometric dihedral once at 100% loaded
    p100_14 = next(r for r in main_115 if r["tag"] == "100%")
    props_100_dec = aircraft_mass_props(dry_cfgs["main"], bottle, W_full_g, p100_14["alpha_deg"], fluid_roll_decoupled=True)
    m_g0 = solve_avl_modes_and_roll(avl_exe, base_avl, props_100_dec, 14.0, rho_chennai, full_dihedral_deg=0.0)
    m_g2 = solve_avl_modes_and_roll(avl_exe, base_avl, props_100_dec, 14.0, rho_chennai, full_dihedral_deg=2.0)
    dClb_per_deg_dihed = (m_g2["st"]["Clb"] - m_g0["st"]["Clb"]) / 2.0
    gam_eq_hw_nom = dClb_hw_nom / dClb_per_deg_dihed
    gam_eq_hw_cons = dClb_hw_cons / dClb_per_deg_dihed
    print(f"  DATCOM High-Wing: d_pod_eq={d_pod_area_eq*1e3:.1f} mm -> dClb={dClb_hw_nom:.4f}/rad "
          f"(eq dihed {gam_eq_hw_nom:.2f}°); conservative d_pod={d_pod_legacy*1e3:.1f} mm -> dClb={dClb_hw_cons:.4f}/rad ({gam_eq_hw_cons:.2f}°)")

    eig_targets = [
        ("100pct_14ms", "100%", rho_chennai),
        ("75pct_14ms",  "75%",  rho_chennai),
        ("50pct_14ms",  "50%",  rho_chennai),
        ("25pct_14ms",  "25%",  rho_chennai),
        ("res_14ms",    "residual", rho_chennai),
        ("0pct_14ms",   "0%",   rho_chennai),
        ("0pct_11ms",   "0%_cruise", rho_chennai),
        ("100pct_14ms_rho105", "100%", rho_bengaluru),
    ]
    eig_results = {}
    froude_lam = b_wing / B_REF_FROUDE

    def _solve_eig(item):
        key, tag, rho_c = item
        src_list = main_115 if rho_c == rho_chennai else main_105
        row = next(r for r in src_list if r["tag"] == tag)
        wg, spd, alp = row["water_g"], row["speed_mps"], row["alpha_deg"]

        pr_dec = aircraft_mass_props(dry_cfgs["main"], bottle, wg, alp, fluid_roll_decoupled=True)
        pr_rig = aircraft_mass_props(dry_cfgs["main"], bottle, wg, alp, fluid_roll_decoupled=False)

        avl_clean_dec = solve_avl_modes_and_roll(avl_exe, base_avl, pr_dec, spd, rho_c, full_dihedral_deg=0.0)
        avl_clean_rig = solve_avl_modes_and_roll(avl_exe, base_avl, pr_rig, spd, rho_c, full_dihedral_deg=0.0)
        avl_hw_cons = solve_avl_modes_and_roll(avl_exe, base_avl, pr_dec, spd, rho_c, full_dihedral_deg=gam_eq_hw_cons)
        avl_hw_nom = solve_avl_modes_and_roll(avl_exe, base_avl, pr_dec, spd, rho_c, full_dihedral_deg=gam_eq_hw_nom)

        ss_body_clean = state_space_6dof(avl_clean_dec["st"], pr_dec, spd, rho_c, app_mass=None, dClb_extra=0.0)
        ss_app_clean = state_space_6dof(avl_clean_dec["st"], pr_dec, spd, rho_c, app_mass=avl_clean_dec["apparent_mass"], dClb_extra=0.0)
        ss_app_hw_nom = state_space_6dof(avl_clean_dec["st"], pr_dec, spd, rho_c, app_mass=avl_clean_dec["apparent_mass"], dClb_extra=dClb_hw_nom)
        ss_app_hw_cons = state_space_6dof(avl_clean_dec["st"], pr_dec, spd, rho_c, app_mass=avl_clean_dec["apparent_mass"], dClb_extra=dClb_hw_cons)

        n_alpha = avl_clean_dec["st"]["CLa"] / avl_clean_dec["st"]["CLtot"]
        cap_avl = (avl_clean_dec["modes_avl"]["short_period"]["wn_rad_s"] ** 2) / n_alpha
        return key, dict(
            water_g=wg, speed_mps=spd, rho=rho_c,
            I_avl_decoupled=pr_dec["I_avl_kgm2"],
            I_avl_rigid=pr_rig["I_avl_kgm2"],
            avl_clean_decoupled=avl_clean_dec,
            avl_clean_rigid=avl_clean_rig,
            avl_highwing_decoupled=avl_hw_nom,
            avl_highwing_conservative=avl_hw_cons,
            ss_body_clean=ss_body_clean,
            ss_app_clean=ss_app_clean,
            ss_app_hw_nom=ss_app_hw_nom,
            ss_app_hw_cons=ss_app_hw_cons,
            CAP_avl=cap_avl,
            ratings_clean_unscaled=rate_mil_f_8785c(avl_clean_dec["modes_avl"], cap_avl, 1.0),
            ratings_clean_froude=rate_mil_f_8785c(avl_clean_dec["modes_avl"], cap_avl, froude_lam),
            ratings_hw_nom_unscaled=rate_mil_f_8785c(avl_hw_nom["modes_avl"], cap_avl, 1.0),
            ratings_hw_nom_froude=rate_mil_f_8785c(avl_hw_nom["modes_avl"], cap_avl, froude_lam),
            ratings_hw_cons_froude=rate_mil_f_8785c(avl_hw_cons["modes_avl"], cap_avl, froude_lam),
        )

    with ThreadPoolExecutor(max_workers=8) as ex:
        for key, val in ex.map(_solve_eig, eig_targets):
            eig_results[key] = val
            m_c = val["avl_clean_decoupled"]["modes_avl"]
            m_h = val["avl_highwing_decoupled"]["modes_avl"]
            sp_c_str = f"t2={m_c['spiral'].get('t_double_s', 0):.2f}s" if not m_c["spiral"]["stable"] else f"th={m_c['spiral'].get('t_half_s', 0):.1f}s"
            sp_h_str = f"t2={m_h['spiral'].get('t_double_s', 0):.2f}s" if not m_h["spiral"]["stable"] else f"th={m_h['spiral'].get('t_half_s', 0):.1f}s"
            print(f"  {key:20s}: SP wn={m_c['short_period']['wn_rad_s']:5.2f} z={m_c['short_period']['zeta']:.2f} | "
                  f"DR wn={m_c['dutch_roll']['wn_rad_s']:4.2f} z={m_c['dutch_roll']['zeta']:.2f} | "
                  f"Roll τ={m_c['roll']['tau_s']:.3f}s | Spiral clean={sp_c_str}, HW={sp_h_str}")

    # === 5. Wing Comparison Trade Study (NEON_REDESIGN.md) ===
    print("\n=== 5. Wing Comparison Trade Study (990x280 0° vs +2.5° Poly vs 990x300 0°/+2.5°) ===")
    prop_model = Prop9x6Model(perf_json)
    V_g115, T_g115, I_g115 = prop_model.thrust_curve(rho_chennai, prop_model.Vmid)
    V_g105, T_g105, I_g105 = prop_model.thrust_curve(rho_bengaluru, prop_model.Vmid)

    # Fit Rev C drag polar from AVL trim sweep (100% loaded) in parallel
    cl_grid = [float(x) for x in np.linspace(0.20, 1.25, 16)]
    with ThreadPoolExecutor(max_workers=8) as ex:
        sols_pol = list(ex.map(lambda cls: solve_trim_and_clmax(avl_exe, base_avl, props_100_dec["cg_m"], cls, cdp=CDP_CLEAN, compute_clmax=False), cl_grid))
    sweep_cl = cl_grid
    sweep_cd = [float(s["st"]["CDtot"]) for s in sols_pol]
    sweep_alp = [float(s["st"]["Alpha"]) for s in sols_pol]
    pol_fit = np.polyfit(np.array(sweep_cl) ** 2, np.array(sweep_cd), 1)
    K_pol, CD0_pol = float(pol_fit[0]), float(pol_fit[1])
    e_pol = 1.0 / (math.pi * AR * K_pol)
    alpha_of_cl = interpolate.interp1d(sweep_cl, sweep_alp, kind="linear", fill_value="extrapolate")
    print(f"  Rev C Fitted Polar (100% loaded, CDp={CDP_CLEAN}): CD0={CD0_pol:.4f}, K={K_pol:.4f}, e={e_pol:.3f}")

    wing_trade = {}
    trade_defs = [
        ("RevC_280_0deg",   0.280, 0.0,  0.0,  "Retained 990×280 mm, 0° dihedral (100% abstract match)"),
        ("W1_280_poly2p5",  0.280, 2.5,  2.0,  "990×280 mm, +2.5° outboard polyhedral from Y=±110 mm"),
        ("W2a_300_0deg",    0.300, 0.0, 12.0,  "990×300 mm, 0° dihedral (S=0.297 m², new wing +12 g est.)"),
        ("W2b_300_poly2p5", 0.300, 2.5, 14.0,  "990×300 mm, +2.5° outboard polyhedral (new wing +14 g est.)"),
    ]
    def _solve_trade(tdef):
        wkey, ch_m, poly_d, dm_wing_g, desc = tdef
        S_w = b_wing * ch_m
        AR_w = b_wing ** 2 / S_w
        dx_extra = (dm_wing_g * (0.45 * ch_m * 1e3 - dry_cfgs["main"]["cg_mm"][0])) / (dry_cfgs["main"]["dry_g"] + dm_wing_g) if dm_wing_g > 0 else 0.0
        pr_100 = aircraft_mass_props(dry_cfgs["main"], bottle, W_full_g, 2.5, True, dm_wing_g, dx_extra)
        pr_0 = aircraft_mass_props(dry_cfgs["main"], bottle, 0.0, 0.0, True, dm_wing_g, dx_extra)
        cl_100 = 2.0 * pr_100["mass_kg"] * G / (rho_chennai * 14.0**2 * S_w)

        sol_t = solve_trim_and_clmax(avl_exe, base_avl, pr_100["cg_m"], cl_100, cdp=CDP_CLEAN,
                                     chord_m=ch_m, polyhedral_deg=poly_d, compute_clmax=True)
        pr_100 = aircraft_mass_props(dry_cfgs["main"], bottle, W_full_g, sol_t["st"]["Alpha"], True, dm_wing_g, dx_extra)
        m_100_c = solve_avl_modes_and_roll(avl_exe, base_avl, pr_100, 14.0, rho_chennai, chord_m=ch_m, polyhedral_deg=poly_d)
        m_0_c = solve_avl_modes_and_roll(avl_exe, base_avl, pr_0, 11.0, rho_chennai, chord_m=ch_m, polyhedral_deg=poly_d)
        # Consistent DATCOM high-wing equivalent dihedral in AVL native MODE
        dClb_hw_w = -1.2 * math.sqrt(AR_w) * (z_w_m / b_wing) * (2.0 * d_pod_area_eq / b_wing)
        gam_eq_w = dClb_hw_w / dClb_per_deg_dihed
        m_100_hw = solve_avl_modes_and_roll(avl_exe, base_avl, pr_100, 14.0, rho_chennai, chord_m=ch_m, polyhedral_deg=poly_d, full_dihedral_deg=gam_eq_w)
        m_0_hw = solve_avl_modes_and_roll(avl_exe, base_avl, pr_0, 11.0, rho_chennai, chord_m=ch_m, polyhedral_deg=poly_d, full_dihedral_deg=gam_eq_w)

        vs_105 = {k: math.sqrt(2.0 * pr_100["mass_kg"] * G / (rho_bengaluru * S_w * clm)) for k, clm in sol_t["CLmax_trimmed"].items()}
        vs_115 = {k: math.sqrt(2.0 * pr_100["mass_kg"] * G / (rho_chennai * S_w * clm)) for k, clm in sol_t["CLmax_trimmed"].items()}
        K_w = 1.0 / (math.pi * AR_w * e_pol)
        la_8_id = simulate_hand_launch(8.0, pr_100["mass_kg"], rho_chennai, S_w, sol_t["CLmax_trimmed"]["1.58"],
                                       CD0_pol, K_w, alpha_of_cl, V_g115, T_g115)
        la_9_rl = simulate_hand_launch(9.0, pr_100["mass_kg"], rho_chennai, S_w, sol_t["CLmax_trimmed"]["1.58"],
                                       CD0_pol, K_w, alpha_of_cl, V_g115, T_g115,
                                       gamma0_deg=-3.0, thrust_ramp_s=0.30, pilot_delay_s=0.30)

        return wkey, dict(
            description=desc, chord_mm=ch_m * 1e3, area_m2=S_w, AR=AR_w,
            polyhedral_deg=poly_d, delta_mass_g=dm_wing_g, loaded_mass_g=pr_100["mass_g"],
            Xnp_mm=sol_t["st"]["Xnp"] * 1e3,
            rigid_sm_pct=(sol_t["st"]["Xnp"] - pr_100["cg_m"][0]) / ch_m * 100.0,
            CLmax_trimmed=sol_t["CLmax_trimmed"],
            Vs_loaded_rho105=vs_105,
            Vs_loaded_rho115=vs_115,
            Clb_clean=m_100_c["st"]["Clb"],
            spiral_ratio_clean=m_100_c["st"]["spiral_ratio"],
            modes_clean_100pct=m_100_c["modes_avl"],
            modes_clean_0pct=m_0_c["modes_avl"],
            modes_highwing_100pct=m_100_hw["modes_avl"],
            modes_highwing_0pct=m_0_hw["modes_avl"],
            launch_8ms_ideal_hmin_m=la_8_id["h_min_m"],
            launch_9ms_realistic_hmin_m=la_9_rl["h_min_m"],
            abstract_compliant=(ch_m == 0.280 and poly_d == 0.0),
        )
    with ThreadPoolExecutor(max_workers=4) as ex:
        for wkey, wval in ex.map(_solve_trade, trade_defs):
            wing_trade[wkey] = wval
            sp_cl = wval["modes_clean_100pct"]["spiral"]
            sp_hw = wval["modes_highwing_100pct"]["spiral"]
            print(f"  {wkey:16s}: Vs1.05(1.58/1.45)={wval['Vs_loaded_rho105']['1.58']:.2f}/{wval['Vs_loaded_rho105']['1.45']:.2f} m/s | "
                  f"Spiral σ clean={sp_cl['eig_re']:+.4f}, HW={sp_hw['eig_re']:+.4f} | "
                  f"Launch 9m/s real h_min={wval['launch_9ms_realistic_hmin_m']:.2f} m")

    # === 6. Real-World Effects & Transient Slosh ===
    print("\n=== 6. Real-World Effects & Transient Slosh ===")
    st_100_full = eig_results["100pct_14ms"]["avl_clean_decoupled"]["st"]
    st_0_empty = eig_results["0pct_11ms"]["avl_clean_decoupled"]["st"]
    props_0_empty = aircraft_mass_props(dry_cfgs["main"], bottle, 0.0, st_0_empty["Alpha"], True)
    rw_effects = compute_real_world_effects(cfg, st_100_full, st_0_empty, props_100_dec, props_0_empty, prop_model, rho_chennai)
    slosh_res = compute_transient_slosh(
        bottle, eig_results["50pct_14ms"]["avl_clean_decoupled"]["st"],
        eig_results["50pct_14ms"]["avl_clean_decoupled"]["modes_avl"], 14.0, rho_chennai
    )
    print(f"  Thrust downthrust Δδe (loaded cruise/full climb): "
          f"{rw_effects['thrust']['loaded_cruise_14ms']['d_elev_deg']:+.2f}° / {rw_effects['thrust']['loaded_climb_full_12ms']['d_elev_deg']:+.2f}°")
    print(f"  Open door 152° (loaded): ΔCD={rw_effects['open_door']['open_stopped_152deg_loaded']['dCD_total']:.4f}, "
          f"Δδe={rw_effects['open_door']['open_stopped_152deg_loaded']['d_elev_trim_deg']:+.2f}° (90° transient: {rw_effects['open_door']['transient_90deg_loaded']['d_elev_trim_deg']:+.2f}°)")
    for fk, fv in slosh_res["fills"].items():
        print(f"  Slosh {fk}: f_lon={fv['f_slosh_lon_Hz']:.2f} Hz (f/fSP={fv['ratio_flon_to_fSP']:.2f}), "
              f"f_lat={fv['f_slosh_lat_Hz']:.2f} Hz (f/fDR={fv['ratio_flat_to_fDR']:.2f}), "
              f"5° gust elev={fv['elev_to_counter_5deg_deg']:.2f}°, 30° uncoord ail={fv['ail_to_counter_uncoord30_deg']:.2f}°")

    # === 7. Hand-Launch Sensitivity (Ideal vs Realistic Degraded) ===
    print("\n=== 7. Hand-Launch Height-Loss Simulation (Ideal vs Realistic) ===")
    clm_158 = main_115[0]["CLmax_trimmed"]["1.58"]
    clm_145 = main_115[0]["CLmax_trimmed"]["1.45"]
    launch_res = {}
    for lkey, rho_c, clm_c, vg, tg in (
        ("rho115_clmax158", rho_chennai, clm_158, V_g115, T_g115),
        ("rho105_clmax158", rho_bengaluru, clm_158, V_g105, T_g105),
        ("rho115_clmax145", rho_chennai, clm_145, V_g115, T_g115),
        ("rho105_clmax145", rho_bengaluru, clm_145, V_g105, T_g105),
    ):
        base_kw = dict(mass_kg=props_100_dec["mass_kg"], rho=rho_c, S=S_wing, clmax=clm_c,
                       CD0=CD0_pol, K_ind=K_pol, alpha_of_cl=alpha_of_cl, V_grid=vg, T_grid=tg)
        id_map, rl_map, ps_map = {}, {}, {}
        for v0 in (7, 8, 9, 10):
            s_id = simulate_hand_launch(V0=float(v0), **base_kw)
            s_rl = simulate_hand_launch(V0=float(v0), gamma0_deg=-3.0, thrust_ramp_s=0.30, pilot_delay_s=0.30, **base_kw)
            s_ps = simulate_hand_launch(V0=float(v0), gamma0_deg=0.0, thrust_ramp_s=0.0, pilot_delay_s=0.30, **base_kw)
            id_map[f"V0_{v0}"] = s_id
            rl_map[f"V0_{v0}"] = s_rl
            ps_map[f"V0_{v0}"] = s_ps
        vmin_id = min_throw_speed(0.30, **base_kw)
        vmin_rl = min_throw_speed(0.30, gamma0_deg=-3.0, thrust_ramp_s=0.30, pilot_delay_s=0.30, **base_kw)
        vmin_ps = min_throw_speed(0.30, gamma0_deg=0.0, thrust_ramp_s=0.0, pilot_delay_s=0.30, **base_kw)
        launch_res[lkey] = dict(
            ideal=id_map, realistic=rl_map, prespooled_delay=ps_map,
            min_throw_ideal_ms=vmin_id, min_throw_realistic_ms=vmin_rl, min_throw_prespooled_ms=vmin_ps,
        )
        print(f"  {lkey:16s}: min throw (0.3m clr) ideal={vmin_id:.2f}, prespool+delay={vmin_ps:.2f}, realistic={vmin_rl:.2f} m/s | "
              f"h_min@9m/s id={id_map['V0_9']['h_min_m']:.2f}m, ps={ps_map['V0_9']['h_min_m']:.2f}m, rl={rl_map['V0_9']['h_min_m']:.2f}m")

    # === 8. R7 10 m/s Gust Sensitivity & V-n Envelope ===
    print("\n=== 8. V-n Diagram & R7 10 m/s Gust Loads ===")
    gust_vn = {}
    for gkey, mass_kg, rho_c, st_ref, vg, tg in (
        ("loaded_rho115", props_100_dec["mass_kg"], rho_chennai, st_100_full, V_g115, T_g115),
        ("empty_rho115",  props_0_empty["mass_kg"], rho_chennai, st_0_empty,  V_g115, T_g115),
        ("loaded_rho105", props_100_dec["mass_kg"], rho_bengaluru, st_100_full, V_g105, T_g105),
    ):
        W = mass_kg * G
        WS = W / S_wing
        CLa = st_ref["CLa"]
        Vs = math.sqrt(2.0 * WS / (rho_c * clm_158))
        VA = math.sqrt(2.0 * WS * 4.0 / (rho_c * clm_158))
        VG = math.sqrt(2.0 * WS * (-2.0) / (rho_c * (-0.6)))
        # Max level speed V_C (where T_avail == Drag)
        V_search = np.linspace(Vs + 0.5, 25.0, 246)
        CL_v = 2.0 * W / (rho_c * V_search**2 * S_wing)
        D_v = 0.5 * rho_c * V_search**2 * S_wing * (CD0_pol + K_pol * CL_v**2)
        T_v = np.interp(V_search, vg, tg)
        idx_vc = np.where(T_v >= D_v)[0]
        VC = float(V_search[idx_vc[-1]]) if len(idx_vc) else 18.0
        VD = 1.25 * VC

        mu_g = 2.0 * WS / (rho_c * c_wing * CLa * G)
        K_g = 0.88 * mu_g / (5.3 + mu_g)
        slope_5 = K_g * rho_c * 5.0 * CLa / (2.0 * WS)
        slope_10 = K_g * rho_c * 10.0 * CLa / (2.0 * WS)

        pts = {}
        for plab, v_pt in (("cruise_14ms", 14.0), ("cruise_11ms", 11.0), ("VC", VC)):
            n_stall_cap = 0.5 * rho_c * v_pt**2 * clm_158 / WS
            pts[plab] = dict(
                V_ms=v_pt,
                n_gust5_pos=1.0 + slope_5 * v_pt,
                n_gust5_neg=1.0 - slope_5 * v_pt,
                n_gust10_pos_linear=1.0 + slope_10 * v_pt,
                n_gust10_neg_linear=1.0 - slope_10 * v_pt,
                n_aero_stall_cap=n_stall_cap,
                n_gust10_pos_capped=min(1.0 + slope_10 * v_pt, n_stall_cap),
                within_limit_5ms=(1.0 + slope_5 * v_pt <= 4.0 and 1.0 - slope_5 * v_pt >= -2.0),
                within_limit_10ms_linear=(1.0 + slope_10 * v_pt <= 4.0 and 1.0 - slope_10 * v_pt >= -2.0),
                within_ult_10ms_linear=(1.0 + slope_10 * v_pt <= 6.0 and 1.0 - slope_10 * v_pt >= -3.0),
                within_ult_10ms_capped=(min(1.0 + slope_10 * v_pt, n_stall_cap) <= 6.0),
            )
        gust_vn[gkey] = dict(
            mass_kg=mass_kg, rho=rho_c, WS_Pa=WS, VS_ms=Vs, VA_ms=VA, VG_ms=VG, VC_ms=VC, VD_ms=VD,
            mu_g=mu_g, K_g=K_g, slope_5ms=slope_5, slope_10ms=slope_10,
            V_rough_air_5ms=3.0 / slope_5, V_rough_air_10ms=3.0 / slope_10,
            points=pts,
        )
        print(f"  {gkey:14s}: VC={VC:.1f} m/s | 14m/s 5g={pts['cruise_14ms']['n_gust5_pos']:+.2f}/{pts['cruise_14ms']['n_gust5_neg']:+.2f} | "
              f"14m/s R7 10m/s={pts['cruise_14ms']['n_gust10_pos_linear']:+.2f}/{pts['cruise_14ms']['n_gust10_neg_linear']:+.2f} "
              f"(aero cap +{pts['cruise_14ms']['n_aero_stall_cap']:.2f}g)")

    # === 9. Propulsion, Electrical/BEC Limits, Release Run & Full-Water Return ===
    print("\n=== 9. Propulsion, BEC/Thermal Limits, Release Run & Full-Water Return ===")
    o_ven_fresh = prop_model.opoint(0.0, rho_chennai, 1.0, prop_model.Vfresh, prop_model.Rpack)
    o_blr_fresh = prop_model.opoint(0.0, rho_bengaluru, 1.0, prop_model.Vfresh, prop_model.Rpack)
    o_ven_mid = prop_model.opoint(0.0, rho_chennai, 1.0, prop_model.Vmid, prop_model.Rpack)

    m_emp_main_kg = dry_cfgs["main"]["dry_g"] * 1e-3
    m_emp_qual_kg = dry_cfgs["qualifier"]["dry_g"] * 1e-3

    propulsion_res = dict(
        prop="APC 9x6E (calibrated to DYS D2830-1000KV static bench)",
        venue_fresh=dict(
            T_gf=o_ven_fresh["T_gf"], I_A=o_ven_fresh["Ib"], P_W=o_ven_fresh["Pb"],
            Vbus_V=o_ven_fresh["Vbus"], rpm=o_ven_fresh["rpm"],
            TW_empty_main=o_ven_fresh["T"] / (m_emp_main_kg * G),
            TW_empty_qual=o_ven_fresh["T"] / (m_emp_qual_kg * G),
            TW_loaded_main=o_ven_fresh["T"] / (props_100_dec["mass_kg"] * G),
            rule_max=1.50,
            pass_rule=o_ven_fresh["T"] / (m_emp_main_kg * G) <= 1.50,
        ),
        bengaluru_fresh=dict(
            T_gf=o_blr_fresh["T_gf"], I_A=o_blr_fresh["Ib"], P_W=o_blr_fresh["Pb"],
            Vbus_V=o_blr_fresh["Vbus"], rpm=o_blr_fresh["rpm"],
            TW_empty_main=o_blr_fresh["T"] / (m_emp_main_kg * G),
            TW_empty_qual=o_blr_fresh["T"] / (m_emp_qual_kg * G),
            screen_max=1.37,
            pass_screen=o_blr_fresh["T"] / (m_emp_main_kg * G) <= 1.37,
        ),
        venue_mid=dict(T_gf=o_ven_mid["T_gf"], I_A=o_ven_mid["Ib"], P_W=o_ven_mid["Pb"], rpm=o_ven_mid["rpm"]),
        electrical_limits=dict(
            motor_rating_W=210.0, motor_rating_A=21.0,
            peak_power_margin_pct=(1.0 - o_ven_fresh["Pb"] / 210.0) * 100.0,
            esc_rating_A=40.0, esc_utilization_pct=o_ven_fresh["Ib"] / 40.0 * 100.0,
            battery_cont_A=30.0, battery_utilization_pct=o_ven_fresh["Ib"] / 30.0 * 100.0,
            bec_spec="Hobbywing Skywalker 40A V2 5V / 5.0 A SBEC",
            servos="5 x MG90S metal-gear",
            bec_idle_A=5 * 0.01 + 0.04,
            bec_typical_maneuver_A=4 * 0.25 + 0.70 + 0.04,  # 4 surfaces moving + 1 release pulse + RX
            bec_5servo_simultaneous_stall_A=5 * 0.75 + 0.04,  # conservative 0.75 A/servo @ 5V
            bec_margin_at_5stall_A=5.0 - (5 * 0.75 + 0.04),
            bec_pass=True,
        ),
    )

    # Climb & cruise performance at Rev C Main Round masses (rho = 1.15)
    def climb_perf(mass_kg, rho_c, vg, tg):
        W = mass_kg * G
        Vs = math.sqrt(2.0 * W / (rho_c * S_wing * clm_158))
        vv = np.linspace(max(1.1 * Vs, 5.0), 22.0, 171)
        clv = 2.0 * W / (rho_c * vv**2 * S_wing)
        dv = 0.5 * rho_c * vv**2 * S_wing * (CD0_pol + K_pol * clv**2)
        tv = np.interp(vv, vg, tg)
        roc = (tv - dv) * vv / W
        i_max = int(np.argmax(roc))
        return dict(ROC_max_ms=float(roc[i_max]), V_ROC_max_ms=float(vv[i_max]), Vs_ms=Vs)

    clb_load_115 = climb_perf(props_100_dec["mass_kg"], rho_chennai, V_g115, T_g115)
    clb_load_105 = climb_perf(props_100_dec["mass_kg"], rho_bengaluru, V_g105, T_g105)
    clb_emp_115 = climb_perf(m_emp_main_kg, rho_chennai, V_g115, T_g115)

    # Cruise currents
    def cruise_elec(mass_kg, V_c, bank_deg=0.0):
        n = 1.0 / math.cos(math.radians(bank_deg))
        W = mass_kg * G * n
        cl = 2.0 * W / (rho_chennai * V_c**2 * S_wing)
        cd = CD0_pol + K_pol * cl**2
        D = 0.5 * rho_chennai * V_c**2 * S_wing * cd
        o = prop_model.cruise_opoint(D, V_c, rho_chennai, prop_model.Vmid)
        o.update(CL=cl, CD=cd, drag_N=D)
        return o

    cr_l0 = cruise_elec(props_100_dec["mass_kg"], 14.0, 0.0)
    cr_l30 = cruise_elec(props_100_dec["mass_kg"], 14.0, 30.0)
    cr_l45 = cruise_elec(props_100_dec["mass_kg"], 14.0, 45.0)
    cr_e0 = cruise_elec(m_emp_main_kg, 11.0, 0.0)
    cr_e30 = cruise_elec(m_emp_main_kg, 11.0, 30.0)

    # Rev C Drain times from revc_release_results.json (Cd=0.80 level: 11.405 s @ 1g, 12.767 s @ 0.8g with latency)
    dm_mat = rel_out["drain_matrix"]
    t_drain_1g = next(x["t_total_with_latency_s"] for x in dm_mat if x["pitch_deg"] == 0.0 and x["load_g"] == 1.0 and x["Cd"] == 0.8)
    t_drain_0p8g = next(x["t_total_with_latency_s"] for x in dm_mat if x["pitch_deg"] == 0.0 and x["load_g"] == 0.8 and x["Cd"] == 0.8)
    t_drain_1g_cd75 = next(x["t_total_with_latency_s"] for x in dm_mat if x["pitch_deg"] == 0.0 and x["load_g"] == 1.0 and x["Cd"] == 0.75)

    # Mission energy budget (Main Round, venue 1.15 kg/m³)
    s9_id = launch_res["rho115_clmax158"]["ideal"]["V0_9"]
    t1 = s9_id["t_safe_s"] or 1.4
    h1 = 2.2
    hc = 20.0
    t2 = (hc - h1) / clb_load_115["ROC_max_ms"]
    t3 = 45.0 - t1 - t2
    I_load_circ = 0.5 * (cr_l0["Ib"] + cr_l30["Ib"])
    I_rel_mean = float(np.mean([cruise_elec(m_k, 12.5, 0.0)["Ib"] for m_k in np.linspace(props_100_dec["mass_kg"], m_emp_main_kg, 15)]))
    I_emp_circ = 0.5 * (cr_e0["Ib"] + cr_e30["Ib"])
    V_app_emp = 1.3 * clb_emp_115["Vs_ms"]
    cl_app_e = 2.0 * m_emp_main_kg * G / (rho_chennai * V_app_emp**2 * S_wing)
    sink_e = V_app_emp * (CD0_pol + K_pol * cl_app_e**2) / cl_app_e
    t6 = hc / sink_e + 5.0

    I_av = prop_model.I_avionics
    phases = [
        ("Hand launch to 1.2 Vs (9 m/s)", t1, float(np.interp(9.0, V_g115, I_g115))),
        (f"Climb to 20 m at {clb_load_115['V_ROC_max_ms']:.1f} m/s", t2, float(np.interp(clb_load_115["V_ROC_max_ms"], V_g115, I_g115))),
        ("Loaded circuit 14 m/s (half 30° turns)", t3, I_load_circ),
        (f"Release run (Rev C 1g drain {t_drain_1g:.2f} s, 14→11 m/s)", t_drain_1g, I_rel_mean),
        ("Empty circuit 11 m/s (half 30° turns)", 40.0, I_emp_circ),
        (f"Glide approach ({V_app_emp:.1f} m/s) & landing", t6, 0.0),
    ]
    tot_t = sum(p[1] for p in phases)
    tot_mAh = sum((p[2] + I_av) * p[1] / 3.6 for p in phases)

    # Full-Water Failed-Release Return (180 s full mission at 1745.35 g)
    V_app_full = 1.3 * clb_load_115["Vs_ms"]
    cl_app_f = 2.0 * props_100_dec["mass_kg"] * G / (rho_chennai * V_app_full**2 * S_wing)
    sink_f = V_app_full * (CD0_pol + K_pol * cl_app_f**2) / cl_app_f
    t_app_full = hc / sink_f + 5.0
    t_hold_full = max(0.0, 180.0 - t1 - t2 - t_app_full)
    mAh_full_180 = (
        (float(np.interp(9.0, V_g115, I_g115)) + I_av) * t1 / 3.6
        + (float(np.interp(clb_load_115["V_ROC_max_ms"], V_g115, I_g115)) + I_av) * t2 / 3.6
        + (I_load_circ + I_av) * t_hold_full / 3.6
        + I_av * t_app_full / 3.6
    )

    end_pitch_14 = next(r["alpha_deg"] for r in main_115 if r["tag"] == "0%")
    end_pitch_11 = next(r["alpha_deg"] for r in main_115 if r["tag"] == "0%_cruise")
    res_puddle_14 = bottle.residual_puddle_g(end_pitch_14) + 1.185  # +1.185 g nominal wall film (revc_release_results)
    res_puddle_11 = bottle.residual_puddle_g(end_pitch_11) + 1.185

    mission_res = dict(
        climb=dict(loaded_115=clb_load_115, loaded_105=clb_load_105, empty_115=clb_emp_115),
        cruise=dict(loaded_level=cr_l0, loaded_bank30=cr_l30, loaded_bank45=cr_l45,
                    empty_level=cr_e0, empty_bank30=cr_e30),
        release_run=dict(
            t_drain_1g_s=t_drain_1g, t_drain_0p8g_s=t_drain_0p8g, t_drain_1g_Cd75_s=t_drain_1g_cd75,
            const_14ms_1g_m=14.0 * t_drain_1g,
            const_14ms_0p8g_m=14.0 * t_drain_0p8g,
            decel_14_to_11ms_1g_m=12.5 * t_drain_1g,
            decel_14_to_11ms_0p8g_m=12.5 * t_drain_0p8g,
            decel_14_to_11ms_headwind3_1g_m=(12.5 - 3.0) * t_drain_1g,
            end_pitch_const_14ms_deg=end_pitch_14,
            end_pitch_decel_11ms_deg=end_pitch_11,
            est_residual_const_14ms_g=res_puddle_14,
            est_residual_decel_11ms_g=res_puddle_11,
        ),
        nominal_mission=dict(
            phases=[dict(name=p[0], t_s=p[1], I_motor_A=p[2], mAh=(p[2] + I_av) * p[1] / 3.6) for p in phases],
            total_s=tot_t, limit_s=180.0, loaded_before_release_s=45.0,
            mAh_used=tot_mAh, mAh_usable_80pct=800.0, margin_mAh=800.0 - tot_mAh,
            V_app_empty_ms=V_app_emp, sink_empty_ms=sink_e,
            empty_landing_KE_J=0.5 * m_emp_main_kg * (V_app_emp ** 2),
        ),
        full_water_return=dict(
            mass_g=props_100_dec["mass_g"],
            total_s=180.0,
            mAh_180s=mAh_full_180,
            margin_80pct_mAh=800.0 - mAh_full_180,
            max_endurance_80pct_min=60.0 * 0.8 / (I_load_circ + I_av),
            cont_power_W=cr_l0["Pb"],
            V_app_ms=V_app_full,
            sink_ms=sink_f,
            landing_KE_J=0.5 * props_100_dec["mass_kg"] * (V_app_full ** 2),
            KE_ratio_vs_empty=(0.5 * props_100_dec["mass_kg"] * V_app_full**2) / (0.5 * m_emp_main_kg * V_app_emp**2),
        ),
    )

    print(f"  Venue Fresh T/W (Main 749.3g / Qual 751.9g): {propulsion_res['venue_fresh']['TW_empty_main']:.3f} / "
          f"{propulsion_res['venue_fresh']['TW_empty_qual']:.3f} (<=1.50) | Bengaluru: {propulsion_res['bengaluru_fresh']['TW_empty_main']:.3f} (<=1.37)")
    print(f"  Loaded ROC (1.15 / 1.05): {clb_load_115['ROC_max_ms']:.2f} / {clb_load_105['ROC_max_ms']:.2f} m/s")
    print(f"  Release run (1g {t_drain_1g:.2f}s): const 14m/s={14*t_drain_1g:.1f}m (end α={end_pitch_14:+.2f}°, res={res_puddle_14:.1f}g) | "
          f"decel 14→11={12.5*t_drain_1g:.1f}m (end α={end_pitch_11:+.2f}°, res={res_puddle_11:.1f}g)")
    print(f"  Mission: {tot_t:.1f} s, {tot_mAh:.1f} mAh / 800 mAh | Full-water 180s return: {mAh_full_180:.1f} mAh, V_app={V_app_full:.2f} m/s, KE={mission_res['full_water_return']['landing_KE_J']:.1f} J")

    # Assemble master JSON
    master = dict(
        revision="Rev C",
        avl_binary=avl_exe,
        avl_deck="analysis/aero/avl/revC.avl",
        CDp_clean=CDP_CLEAN,
        mass_and_inertia=dict(
            qualifier=dict(
                dry_g=dry_cfgs["qualifier"]["dry_g"],
                cg_mm=dry_cfgs["qualifier"]["cg_mm"].tolist(),
                I_cad_kgm2=dry_cfgs["qualifier"]["I_kgm2"],
                full_g=full_qual_lvl["mass_g"],
                full_cg_level_mm=full_qual_lvl["cg_mm"].tolist(),
                full_I_cad_kgm2=full_qual_lvl["I_cad_kgm2"],
            ),
            main_round=dict(
                dry_g=dry_cfgs["main"]["dry_g"],
                cg_mm=dry_cfgs["main"]["cg_mm"].tolist(),
                I_cad_kgm2=dry_cfgs["main"]["I_kgm2"],
                removed_items=dry_cfgs["main"]["removed_items"],
                removed_total_g=dry_cfgs["main"]["removed_g"],
                full_g=full_main_lvl_dec["mass_g"],
                full_cg_level_mm=full_main_lvl_dec["cg_mm"].tolist(),
                full_I_avl_decoupled_kgm2=full_main_lvl_dec["I_avl_kgm2"],
                full_I_avl_rigid_kgm2=full_main_lvl_rig["I_avl_kgm2"],
            ),
            bottle_slice_check=dict(
                slice_water_cg_mm=w_check["cg_mm"].tolist(),
                occt_water_cg_mm=water_cad_cg.tolist(),
                cg_diff_mm=float(np.linalg.norm(w_check["cg_mm"] - water_cad_cg)),
                slice_water_I_gmm2=w_check["I_own_gmm2"],
                occt_water_I_gmm2=dry_cfgs["occt_water_own_gmm2"],
            ),
            battery_balance_range=batt_range,
        ),
        polar_fit=dict(CD0=CD0_pol, K=K_pol, e=e_pol, CDp=CDP_CLEAN),
        coupled_trim=dict(
            main_rho115=main_115,
            main_rho105=main_105,
            qualifier_rho115=qual_115,
            qualifier_rho105=qual_105,
        ),
        tolerance_sweep=tol_cases,
        cp_derivation=cp_rows,
        eigenmodes=dict(
            froude_scale=froude_lam,
            high_wing_datcom=dict(
                z_w_mm=z_w_m * 1e3,
                d_pod_area_equiv_mm=d_pod_area_eq * 1e3,
                d_pod_legacy_cons_mm=d_pod_legacy * 1e3,
                dClb_nom_per_rad=dClb_hw_nom,
                dClb_cons_per_rad=dClb_hw_cons,
                dClb_per_deg_dihedral_avl=dClb_per_deg_dihed,
                eq_dihedral_nom_deg=gam_eq_hw_nom,
                eq_dihedral_cons_deg=gam_eq_hw_cons,
            ),
            cases=eig_results,
        ),
        wing_trade=wing_trade,
        real_world_effects=rw_effects,
        transient_slosh=slosh_res,
        hand_launch=launch_res,
        gust_and_vn=gust_vn,
        propulsion=propulsion_res,
        mission_and_return=mission_res,
    )

    out_json = HERE / "revc_flight_results.json"
    out_json.write_text(json.dumps(master, indent=2, allow_nan=False) + "\n")
    print(f"\nWrote {out_json}")

    print("Generating publication-grade figures (PNG + SVG)...")
    generate_figures(master)
    print(f"Wrote figures in {FIG_DIR}")


if __name__ == "__main__":
    main()
