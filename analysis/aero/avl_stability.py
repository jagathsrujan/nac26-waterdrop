"""Stability and control of rev B with AVL 3.52: derivative tables, neutral point, spanwise loading, trim vs speed,
dynamic modes (AVL MODE with a mass file), roll rate and elevator authority. Writes stability.json and figures.

    python analysis/aero/avl_stability.py

Pipeline (each step reads the previous step's file):
  1. this script (cruise speeds from key_numbers.json, or from performance/results.json once it exists) writes analysis/aero/geometry.json (pod, booms, tail block, motor for the drag build-up) and the
     mass model; it reads analysis/performance/drag_buildup.json if it exists (pod / boom / motor / misc. parasite
     drag, added to the AVL cases as CDp so the phugoid sees the whole drag);
  2. MATLAB analysis/performance/drag_buildup.m  ->  drag_buildup.json;
  3. this script again (final numbers);  4. MATLAB analysis/performance/performance.m.
The AVL model is analysis/aero/avl/revB.avl from make_avl.py; this script writes its own copies
(avl/revB_stab_<case>.avl) with Xref / Zref at the case CG and CDp, so run_avl.py and revB.avl are untouched.

Mass and inertia (estimate): every flying body of aircraft/model/check/bodies.json by the p2_cg.py rules (the method
behind KEY_NUMBERS.md: catalogue masses for the electronics, PETG fix, jigs out), each body a uniform solid box
filling its bounding box (own inertia m(b^2+c^2)/12 about its centre), the propeller a 254 mm rod averaged over a
turn; the film / glue / lamination lines of mass_summary.py spread over each assembly in proportion to the body
masses. Water: 996 g as a rigid solid cylinder (r 39.5 mm, axis along X at Z -60, centroid X 80: res_params.py);
a liquid in a full bottle moves with it in translation and pitch / yaw, but does not spin up in roll about the bottle
axis, so its own roll inertia (m r^2 / 2 = 0.8e-3 kg m2, ~3 % of Ixx) is an upper bound.
Control throws are not in the model data: aileron +-15 deg, elevator +-15 deg, rudder +-20 deg (estimate, usual
RC sport throws).
"""
import json
import math
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
AVL_DIR = os.path.join(HERE, "avl")
OUTD = os.path.join(AVL_DIR, "out_stab")
FIG = os.path.join(HERE, "fig")
AVL_EXE = os.environ.get("AVL_EXE") or os.path.join(ROOT, "tools", "avl", "avl352.exe")
sys.path.insert(0, os.path.join(ROOT, "abstract", "style"))
sys.path.insert(0, os.path.join(ROOT, "aircraft", "lib"))
import paths  # noqa: E402
paths.setup(os.path.join(ROOT, "analysis", "optimisation"))
import p2_cg  # noqa: E402
from revb_params import BP, FP, WP, RP  # noqa: E402
import figstyle as FS  # noqa: E402

G = 9.81
CLMAX_SECTION = 1.58       # SD7062 Re 180k (NeuralFoil), the value run_avl.py / KEY_NUMBERS use
THROW = {"aileron": 15.0, "elevator": 15.0, "rudder": 20.0}   # deg, estimate
WATER_R = 0.0395           # m, bottle inner radius (outer 40 mm, res_params GK_R_IN)
RHO_VENUE, RHO_TEST = 1.15, 1.05


# ------------------------------------------------------------------ mass model
def mass_model(loaded):
    """[(group, m kg, x, y, z m, Ixx, Iyy, Izz own about the group CG)], total m, cg (m), inertia tensor about cg."""
    items = []
    for b in p2_cg.B:
        bb = b["bb"]
        m = b["mass_g"]
        if b["material"] == "Steel" and b["name"] in ("NOSE-RING", "SERVO-MOUNT"):
            m = b["vol_mm3"] * 1.27e-3
        if b["material"] == "Electronics (lumped)":
            if b["name"] not in p2_cg.FIXED:
                continue
            m = p2_cg.FIXED[b["name"]]
        top = b["path"].split("/")[0]
        if top.startswith("Jigs") or "Jigs" in b["path"]:
            continue
        c = [0.5 * (bb[0] + bb[1]), 0.5 * (bb[2] + bb[3]), 0.5 * (bb[4] + bb[5])]
        d = [bb[1] - bb[0], bb[3] - bb[2], bb[5] - bb[4]]
        if b["name"] == "PROP-DISC":          # 2-blade prop: rod of length D, averaged over a turn
            L2 = d[1] ** 2
            own = [L2 / 12.0, L2 / 24.0, L2 / 24.0]
        else:
            own = [(d[1] ** 2 + d[2] ** 2) / 12.0, (d[0] ** 2 + d[2] ** 2) / 12.0, (d[0] ** 2 + d[1] ** 2) / 12.0]
        items.append([top, m, c, own])
    gm = {}
    for it in items:
        gm[it[0]] = gm.get(it[0], 0.0) + it[1]
    for g, extra in p2_cg.EXTRA.items():        # film / glue lines spread in proportion to the body masses
        f = (gm[g] + extra) / gm[g]
        for it in items:
            if it[0] == g:
                it[1] *= f
    groups = {}
    for g, m, c, own in items:
        groups.setdefault(g, []).append((m * 1e-3, np.array(c) * 1e-3, np.array(own) * 1e-6))
    if loaded:
        m = p2_cg.WATER * 1e-3
        L = m / (1000.0 * math.pi * WATER_R ** 2)       # rho water 1000 kg/m3 (996 g at 30 degC: 0.4 % shorter)
        own = np.array([m * WATER_R ** 2 / 2, m * (3 * WATER_R ** 2 + L ** 2) / 12, m * (3 * WATER_R ** 2 + L ** 2) / 12])
        groups["Water"] = [(m, np.array([RP.X_CG, 0.0, RP.AXIS_Z]) * 1e-3, own / m)]
    rows = []
    for g, lst in groups.items():
        M = sum(e[0] for e in lst)
        cg = sum(e[0] * e[1] for e in lst) / M
        I = np.zeros(3)
        for m, c, own in lst:
            r = c - cg
            I += m * own + m * np.array([r[1] ** 2 + r[2] ** 2, r[0] ** 2 + r[2] ** 2, r[0] ** 2 + r[1] ** 2])
        rows.append((g, M, cg, I))
    Mt = sum(r[1] for r in rows)
    cgt = sum(r[1] * r[2] for r in rows) / Mt
    T = np.zeros((3, 3))                          # inertia tensor about the total CG (products as -int x z dm)
    for g, lst in groups.items():
        for m, c, own in lst:
            r = c - cgt
            T += m * np.diag(own) + m * (np.dot(r, r) * np.eye(3) - np.outer(r, r))
    return rows, Mt, cgt, T


def write_mass(path, rows):
    L = ["# rev B mass model (avl_stability.py): one line per assembly, inertia about the assembly CG (estimate)",
         "Lunit = 1.0 m", "Munit = 1.0 kg", "Tunit = 1.0 s", "g   = 9.81", "rho = 1.15",
         "#  mass      x        y        z        Ixx        Iyy        Izz"]
    for g, M, cg, I in rows:
        L.append("# " + g)
        L.append("  %.5f  %.5f  %.5f  %.5f  %.4e  %.4e  %.4e" % (M, cg[0], cg[1], cg[2], I[0], I[1], I[2]))
    open(path, "w").write("\n".join(L) + "\n")


# ------------------------------------------------------------------ geometry export (for the drag build-up)
def interp(pts, x):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return pts[0][1] if x < pts[0][0] else pts[-1][1]


def geometry_export():
    bb = {b["name"]: b["bb"] for b in p2_cg.B}
    xs = [BP.X_FRONT + i * (BP.X_END - BP.X_FRONT) / 60.0 for i in range(61)]
    st = [dict(x=x, half_width=interp(BP.PLAN, x), z_top=interp(BP.TOP, x), z_bottom=interp(BP.BOTTOM, x),
               top_under_wing=bool(0.0 <= x <= WP.CHORD)) for x in xs]
    g = dict(generated_by="analysis/aero/avl_stability.py", units="mm",
             note="pod outer lines from bal_params PLAN / TOP / BOTTOM; the pod top between X 0 and the wing TE is "
                  "under the wing (not wetted); other parts are Fusion bounding boxes (aircraft/model/check/bodies.json)",
             pod=dict(x_front=BP.X_FRONT, x_end=BP.X_END, stations=st),
             boom=dict(n=2, bb=bb["BOOM-R"], outer_diameter=bb["BOOM-R"][3] - bb["BOOM-R"][2]),
             tail_block=dict(bb=bb["TAILBLOCK"]), motor=dict(bb=bb["MOTOR"]),
             wing=dict(span=2 * WP.HALF_SPAN, chord=WP.CHORD),
             stab=dict(span=2 * FP.STAB_HS, chord=FP.STAB_C), fin=dict(root_chord=FP.FIN_CR, tip_chord=FP.FIN_CT,
                                                                       height=FP.FIN_TIP_Z - FP.FIN_ROOT_Z))
    json.dump(g, open(os.path.join(HERE, "geometry.json"), "w"), indent=1)
    return g


# ------------------------------------------------------------------ AVL helpers
def avl(cmds, tag):
    p = subprocess.run([AVL_EXE], input="\n".join(cmds) + "\n\n\n\nQUIT\n", cwd=AVL_DIR, capture_output=True,
                       text=True, timeout=180)
    os.makedirs(OUTD, exist_ok=True)
    open(os.path.join(OUTD, tag + ".txt"), "w").write(p.stdout)
    return p.stdout


def num(txt, key, first=False):
    m = re.findall(r"(?<![A-Za-z'])%s\s*=\s*([-0-9.Ee+]+)" % re.escape(key), txt)
    return float(m[0] if first else m[-1]) if m else float("nan")


def case_avl(name, cg, cdp, dihedral_deg=0.0):
    src = open(os.path.join(AVL_DIR, "revB.avl")).read()
    src = re.sub(r"(#Xref Yref Zref  \(CG\)\n)[^\n]*", lambda m: m.group(1) + "%.4f 0.0 %.4f" % (cg[0], cg[2]), src)
    src = re.sub(r"(#CDp[^\n]*\n)[^\n]*", lambda m: m.group(1) + "%.5f" % cdp, src)
    if dihedral_deg:
        # effective dihedral: wing section Zle = y tan(G) (used for the high-wing sensitivity)
        def zle(m):
            y = float(m.group(2))
            return "%s%.4f %.4f%s" % (m.group(1), y, y * math.tan(math.radians(dihedral_deg)), m.group(4))
        head, rest = src.split("SURFACE\nStab", 1)
        head = re.sub(r"(\n0\.0 )([0-9.]+) (0\.0)( 0\.2800 )", zle, head)
        src = head + "SURFACE\nStab" + rest
    fn = "revB_stab_%s.avl" % name
    open(os.path.join(AVL_DIR, fn), "w").write(src)
    return fn


def st_block(t):
    a = t.find("Stability-axis derivatives")
    b = t.find("Neutral point", a)
    d = {k: float(v) for k, v in re.findall(r"([A-Za-z]+(?:d0\d)?)\s*=\s*([-+0-9.Ee]+)", t[a:b])}
    d["Xnp"] = num(t[b:], "Xnp")
    m = re.search(r"Clb Cnr / Clr Cnb\s*=\s*([-0-9.Ee+]+)", t)
    d["spiral_ratio"] = float(m.group(1)) if m else float("nan")
    return d


def trim_cmds(avlf, massf, V, rho):
    return ["LOAD " + avlf, "MASS " + massf, "MSET 0", "OPER", "C1", "V %.3f" % V, "D %.3f" % rho, "", "D2 PM 0"]


def modes(t):
    out = []
    lines = t.splitlines()
    for i, ln in enumerate(lines):
        m = re.match(r"\s*mode\s+(\d+):\s+([-+0-9.Ee]+)\s+([-+0-9.Ee]+)", ln)
        if not m:
            continue
        vec = {}
        for l2 in lines[i + 1:i + 5]:
            for k, re_, im in re.findall(r"(\w+)\s*:\s*([-+0-9.Ee]+)\s+([-+0-9.Ee]+)", l2):
                vec[k] = complex(float(re_), float(im))
        lon = sum(abs(vec.get(k, 0)) ** 2 for k in ("u", "w", "q", "the"))
        lat = sum(abs(vec.get(k, 0)) ** 2 for k in ("v", "p", "r", "phi"))
        out.append(dict(re=float(m.group(2)), im=float(m.group(3)), axis="lon" if lon > lat else "lat",
                        vec={k: [v.real, v.imag] for k, v in vec.items()}))
    return out


def classify(ms):
    res = {}
    lon = [m for m in ms if m["axis"] == "lon" and m["im"] >= 0]
    lat = [m for m in ms if m["axis"] == "lat" and m["im"] >= 0]
    osc = sorted([m for m in lon if m["im"] > 0], key=lambda m: -abs(complex(m["re"], m["im"])))
    real_lon = sorted([m for m in lon if m["im"] == 0], key=lambda m: m["re"])
    if len(osc) >= 2:
        res["short_period"], res["phugoid"] = osc[0], osc[1]
    elif len(osc) == 1:                           # one oscillatory longitudinal pair: decide by frequency
        if abs(complex(osc[0]["re"], osc[0]["im"])) > 2.0:
            res["short_period"] = osc[0]
            if real_lon:
                res["phugoid"] = real_lon[-1]
        else:
            res["phugoid"] = osc[0]
            if real_lon:
                res["short_period"] = real_lon[0]
    dr = [m for m in lat if m["im"] > 0]
    if dr:
        res["dutch_roll"] = dr[0]
    real_lat = sorted([m for m in lat if m["im"] == 0], key=lambda m: m["re"])
    if real_lat:
        res["roll"] = real_lat[0]
    if len(real_lat) >= 2:
        res["spiral"] = real_lat[-1]
    for k, m in res.items():
        lam = complex(m["re"], m["im"])
        wn = abs(lam)
        d = dict(eig_re=m["re"], eig_im=m["im"], wn=wn)
        if m["im"] > 0:
            d.update(zeta=-m["re"] / wn, wd=m["im"], period_s=2 * math.pi / m["im"])
        else:
            d.update(tau_s=-1.0 / m["re"] if m["re"] != 0 else float("inf"))
        if m["re"] < 0:
            d["t_half_s"] = math.log(2) / -m["re"]
        elif m["re"] > 0:
            d["t_double_s"] = math.log(2) / m["re"]
        res[k] = d
    return res


def strips(t, surface="Wing"):
    rows, on = [], False
    for line in t.splitlines():
        if "Surface #" in line:
            on = line.split("#")[1].split(None, 1)[1].strip() == surface
            continue
        if on:
            f = line.split()
            if len(f) >= 15 and f[0].isdigit():
                rows.append(dict(y=float(f[2]), chord=float(f[4]), c_cl=float(f[6]), cl=float(f[9])))
    return rows


# ------------------------------------------------------------------ MIL-F-8785C (Class I)
B_REF = 11.0    # m, span of a typical Class I light aeroplane (e.g. Cessna 172) for the Froude scaling


def rate(res, cap, lam=1.0):
    """Level 1 / 2 / 3 per MIL-F-8785C (Class I aircraft), flight-phase categories B (cruise) and C (launch, approach).
    lam < 1: Froude (dynamic) scaling to a full-size Class I aeroplane, geometric scale lam = b / B_REF: frequencies
    x sqrt(lam), times / sqrt(lam), CAP x lam; damping ratios unchanged (Foster & Bowman, AIAA 2005-1023)."""
    out = {}
    s = math.sqrt(lam)
    res = {k: dict(v) for k, v in res.items()}
    for v in res.values():
        for key in ("wn", "wd", "eig_re", "eig_im"):
            if key in v:
                v[key] *= s
        for key in ("tau_s", "t_half_s", "t_double_s", "period_s"):
            if key in v:
                v[key] /= s
    cap = cap * lam

    def lvl(conds):
        for L, ok in enumerate(conds, 1):
            if ok:
                return L
        return 4
    sp, ph, dr, ro, spi = (res.get(k) for k in ("short_period", "phugoid", "dutch_roll", "roll", "spiral"))
    if sp and "zeta" in sp:
        z = sp["zeta"]
        out["short_period_B"] = lvl([0.30 <= z <= 2.0 and 0.085 <= cap <= 3.6, 0.20 <= z <= 2.0 and 0.038 <= cap <= 10,
                                     z >= 0.15])
        out["short_period_C"] = lvl([0.35 <= z <= 1.30 and 0.16 <= cap <= 3.6, 0.25 <= z <= 2.0 and 0.05 <= cap <= 10,
                                     z >= 0.15])
    if ph:
        z = ph.get("zeta", 1.0 if ph["eig_re"] < 0 else -1.0)
        out["phugoid"] = lvl([z >= 0.04, z >= 0.0, ph.get("t_double_s", 1e9) >= 55])
    if dr:
        z, w = dr["zeta"], dr["wn"]
        out["dutch_roll_B"] = lvl([z >= 0.08 and z * w >= 0.15 and w >= 0.4, z >= 0.02 and z * w >= 0.05 and w >= 0.4,
                                   z >= 0.0 and w >= 0.4])
        out["dutch_roll_C"] = lvl([z >= 0.08 and z * w >= 0.15 and w >= 1.0, z >= 0.02 and z * w >= 0.05 and w >= 0.4,
                                   z >= 0.0 and w >= 0.4])
    if ro:
        tr = ro.get("tau_s", 99)
        out["roll_B"] = lvl([tr <= 1.4, tr <= 3.0, tr <= 10.0])
        out["roll_C"] = lvl([tr <= 1.0, tr <= 1.4, tr <= 10.0])
    if spi:
        t2 = spi.get("t_double_s", float("inf"))
        out["spiral_B"] = lvl([t2 >= 20, t2 >= 8, t2 >= 4])
        out["spiral_C"] = lvl([t2 >= 12, t2 >= 8, t2 >= 4])
    return out


def time_to_bank(p_dps, tau, phi=30.0):
    t = 0.0
    while t < 20:
        t += 0.001
        if p_dps * (t - tau * (1 - math.exp(-t / tau))) >= phi:
            return t
    return float("nan")


# ------------------------------------------------------------------ main
def main():
    K = json.load(open(os.path.join(ROOT, "aircraft", "key_numbers.json")))
    S, cref, bref = 0.2772, WP.CHORD * 1e-3, 2 * WP.HALF_SPAN * 1e-3
    geometry_export()
    dbp = os.path.join(ROOT, "analysis", "performance", "drag_buildup.json")
    cdp = json.load(open(dbp))["dCD0_parasite"] if os.path.exists(dbp) else 0.0
    if not os.path.exists(dbp):
        print("NOTE: no drag_buildup.json yet: CDp = 0 (run MATLAB drag_buildup.m, then this script again)")
    cases = {"loaded": dict(V=K["aero"]["cruise_loaded"]["V"]), "empty": dict(V=K["aero"]["cruise_empty"]["V"])}
    prp = os.path.join(ROOT, "analysis", "performance", "results.json")
    if os.path.exists(prp):                       # recommended cruise speeds of performance.m (step 4)
        PR = json.load(open(prp))
        for k in cases:
            cases[k]["V"] = PR["cruise"][k]["V_rec"]
    out = dict(generated_by="analysis/aero/avl_stability.py", avl="AVL 3.52", CDp_parasite_added=cdp,
               throws_deg_estimate=THROW, clmax_section=CLMAX_SECTION, rho_cases=RHO_VENUE, cases={})
    for name, c in cases.items():
        rows, M, cg, T = mass_model(name == "loaded")
        massf = "revB_%s.mass" % name
        write_mass(os.path.join(AVL_DIR, massf), rows)
        avlf = case_avl(name, cg, cdp)
        V = c["V"]
        W = M * G
        # 1. trimmed cruise: derivatives, total forces, strips
        t = avl(trim_cmds(avlf, massf, V, RHO_VENUE) + ["X", "ST", "", "FS", ""], "%s_cruise" % name)
        d = st_block(t)
        CL = num(t, "CLtot")
        tot = dict(alpha=num(t, "Alpha"), CL=CL, CD=num(t, "CDtot"), CDi=num(t, "CDind"), elevator=num(t, "elevator"),
                   e_trefftz=num(t, "e"))
        sm = (d["Xnp"] - cg[0]) / cref
        span_cruise = strips(t)
        stab_cruise = strips(t, "Stab")
        # 2. modes at the trimmed cruise
        tm = avl(trim_cmds(avlf, massf, V, RHO_VENUE) + ["X", "", "MODE", "N", ""], "%s_modes" % name)
        res = classify(modes(tm))
        n_alpha = d["CLa"] / CL
        cap = res["short_period"]["wn"] ** 2 / n_alpha if "short_period" in res else float("nan")
        # 3. critical-section CLmax (trimmed) and the elevator to hold it
        clm = 1.0
        for _ in range(3):
            t2 = avl(["LOAD " + avlf, "OPER", "A C %.4f" % clm, "D2 PM 0", "X", "FS", ""], "%s_clmax" % name)
            s = strips(t2)
            clm = num(t2, "CLtot") * CLMAX_SECTION / max(r["cl"] for r in s)
        t2 = avl(["LOAD " + avlf, "OPER", "A C %.4f" % clm, "D2 PM 0", "X", "FS", ""], "%s_clmax" % name)
        span_clmax, stab_clmax = strips(t2), strips(t2, "Stab")
        el_clmax = num(t2, "elevator")
        # 4. roll rate at full aileron (steady roll: roll moment 0), cruise CL, elevator trim
        t3 = avl(["LOAD " + avlf, "OPER", "A C %.4f" % CL, "D2 PM 0", "D1 D1 %.1f" % THROW["aileron"], "R RM 0", "X"],
                 "%s_roll" % name)
        pb2v = abs(num(t3, "pb/2V"))
        p_dps = math.degrees(pb2v * 2 * V / bref)
        # 5. trim sweep (alpha, elevator, CD without CDp) over CL
        sweep = []
        for cl in [0.15 + 0.05 * i for i in range(40)]:
            if cl > clm + 1e-6:
                break
            t4 = avl(["LOAD " + avlf, "OPER", "A C %.4f" % cl, "D2 PM 0", "X"], "%s_trim_CL%.2f" % (name, cl))
            sweep.append(dict(CL=cl, alpha=num(t4, "Alpha"), elevator=num(t4, "elevator"),
                              CD_avl=num(t4, "CDtot") - cdp, CDi=num(t4, "CDind"), Cm=num(t4, "Cmtot")))
        # 6. high-wing sensitivity: DATCOM wing-body dihedral effect as an equivalent geometric dihedral
        zw = -(cg[2] * 0 + RP.AXIS_Z * 1e-3)                 # wing (Z 0) above the pod axis (Z -60)
        dpod = 2 * math.sqrt(FP.Y_LIMIT * 1e-3 * (-FP.BELLY_Z * 1e-3) / math.pi)   # pod equivalent diameter
        AR = bref ** 2 / S
        dClb = -1.2 * math.sqrt(AR) * (zw / bref) * (2 * dpod / bref)             # per rad (DATCOM 5.2.1, high wing)
        # AVL's own Clb per degree of dihedral (one run at 2 deg), then the dihedral that adds the DATCOM increment
        tg = avl(trim_cmds(case_avl(name + "_g2", cg, cdp, dihedral_deg=2.0), massf, V, RHO_VENUE) + ["X", "ST", ""],
                 "%s_dihedral2" % name)
        dClb_dG = (st_block(tg)["Clb"] - d["Clb"]) / 2.0                          # per deg
        gam_eq = dClb / dClb_dG
        avlh = case_avl(name + "_hw", cg, cdp, dihedral_deg=gam_eq)
        th = avl(trim_cmds(avlh, massf, V, RHO_VENUE) + ["X", "ST", "", "", "MODE", "N", ""], "%s_highwing" % name)
        dh = st_block(th)
        resh = classify(modes(th))
        # dihedral that makes the spiral neutral (Clb Cnr = Clr Cnb), from the clean-AVL derivatives
        clb_need = d["Clr"] * d["Cnb"] / d["Cnr"]
        gam_neutral = (clb_need - d["Clb"]) / dClb_dG
        gam_neutral_hw = (clb_need - d["Clb"] - dClb) / dClb_dG
        I = T
        out["cases"][name] = dict(
            mass_kg=M, cg_m=list(cg), V=V, rho=RHO_VENUE, inertia_kgm2=dict(Ixx=I[0, 0], Iyy=I[1, 1], Izz=I[2, 2],
                                                                          Ixz=-I[0, 2]),
            radii_of_gyration=dict(Rx=math.sqrt(I[0, 0] / M) / bref, Ry=math.sqrt(I[1, 1] / M) / (2 * 0.996),
                                   Rz=math.sqrt(I[2, 2] / M) / ((bref + 0.996) / 2),
                                   note="Rx / span, Ry / length, Rz / ((span+length)/2): Roskam-style"),
            mass_groups=[dict(group=g, m_g=1e3 * m_, x_mm=1e3 * c_[0], z_mm=1e3 * c_[2]) for g, m_, c_, I_ in rows],
            trim=tot, derivatives=d, Xnp_m=d["Xnp"], static_margin_pct=100 * sm, n_alpha_per_rad=n_alpha, CAP=cap,
            modes=res, ratings=rate(res, cap), ratings_froude=rate(res, cap, bref / B_REF), froude_scale=bref / B_REF,
            CLmax_trimmed=clm, elevator_at_CLmax_deg=el_clmax,
            stab_cl_max_at_CLmax=max(abs(r["cl"]) for r in stab_clmax), elevator_up_limit_deg=-THROW["elevator"],
            roll=dict(aileron_deg=THROW["aileron"], pb2V=pb2v, p_dps=p_dps,
                      t_30deg_s=time_to_bank(p_dps, res["roll"]["tau_s"]) if "roll" in res else float("nan")),
            spanwise=dict(cruise=span_cruise, clmax=span_clmax), stab_strips=dict(cruise=stab_cruise, clmax=stab_clmax),
            trim_sweep=sweep,
            high_wing=dict(dClb_datcom_per_rad=dClb, equivalent_dihedral_deg=gam_eq, Clb=dh["Clb"],
                           spiral_ratio=dh["spiral_ratio"], modes=resh, ratings=rate(resh, cap),
                           ratings_froude=rate(resh, cap, bref / B_REF), dClb_per_deg_dihedral_avl=dClb_dG,
                           note="DATCOM wing-body Clb increment of a high wing, z_w %.0f mm above the pod axis, pod "
                                "equivalent diameter %.0f mm, modelled in AVL as an equivalent dihedral" % (
                                    1e3 * zw, 1e3 * dpod)),
            dihedral_for_neutral_spiral_deg=gam_neutral, dihedral_for_neutral_spiral_with_high_wing_deg=gam_neutral_hw)
        print("%s: m %.3f kg CG X %.1f Z %.1f mm, Ixx %.4f Iyy %.4f Izz %.4f Ixz %.4f" % (
            name, M, 1e3 * cg[0], 1e3 * cg[2], I[0, 0], I[1, 1], I[2, 2], -I[0, 2]))
        print("  trim V %.1f CL %.3f alpha %.2f elev %.2f, Xnp %.1f mm, SM %.1f %%, CLmax %.3f (elev %.1f), pb/2V %.3f" % (
            V, CL, tot["alpha"], tot["elevator"], 1e3 * d["Xnp"], 100 * sm, clm, el_clmax, pb2v))
        for k, m in res.items():
            print("  %-13s" % k, {kk: round(vv, 3) for kk, vv in m.items()})
        print("  ratings", out["cases"][name]["ratings"], "froude", out["cases"][name]["ratings_froude"], "high-wing froude", out["cases"][name]["high_wing"]["ratings_froude"], resh.get("spiral"),
              "eq dihedral %.2f" % gam_eq, "neutral-spiral dihedral %.1f / with high wing %.1f" % (gam_neutral, gam_neutral_hw))
    json.dump(out, open(os.path.join(HERE, "stability.json"), "w"), indent=1)
    figures(out, S)


def figures(out, S):
    FS.apply()
    L, E = out["cases"]["loaded"], out["cases"]["empty"]
    # spanwise loading (loaded)
    f, ax = FS.fig(w=FS.W_FULL, h=2.5, ncols=2)
    for i, (key, lab) in enumerate((("cruise", "cruise CL %.2f" % L["trim"]["CL"]),
                                    ("clmax", "trimmed CLmax %.2f" % L["CLmax_trimmed"]))):
        s = sorted(L["spanwise"][key], key=lambda r: r["y"])
        y = [1e3 * r["y"] for r in s if r["y"] > 0]
        ax[0].plot(y, [r["cl"] for r in s if r["y"] > 0], color=FS.C[i], label=lab)
        ax[1].plot(y, [r["c_cl"] / 0.28 for r in s if r["y"] > 0], color=FS.C[i], label=lab)
    FS.limit_line(ax[0], y=CLMAX_SECTION, label="section clmax %.2f" % CLMAX_SECTION)
    ax[0].set_xlabel("y (mm from the centreline)")
    ax[0].set_ylabel("section cl")
    ax[0].set_title("Section lift coefficient", loc="left")
    ax[1].set_xlabel("y (mm from the centreline)")
    ax[1].set_ylabel("c·cl / cref")
    ax[1].set_title("Span loading", loc="left")
    ax[0].set_ylim(0, 1.8)
    ax[1].set_ylim(0, 1.8)
    ax[1].legend(loc="lower left")
    FS.save(f, os.path.join(FIG, "spanwise_loading"))
    # trim alpha and elevator vs speed (venue and test densities)
    f, ax = FS.fig(w=FS.W_FULL, h=2.5, ncols=2)
    k = 0
    for case, C in (("loaded", L), ("empty", E)):
        for rho in (RHO_VENUE, RHO_TEST):
            sw = C["trim_sweep"]
            V = [math.sqrt(2 * C["mass_kg"] * G / (rho * S * r["CL"])) for r in sw]
            lab = "%s, ρ %.2f" % (case, rho)
            ax[0].plot(V, [r["alpha"] for r in sw], color=FS.C[k], label=lab)
            ax[1].plot(V, [r["elevator"] for r in sw], color=FS.C[k], label=lab)
            k += 1
    FS.limit_line(ax[1], y=-THROW["elevator"], label="full up elevator (est.)")
    ax[0].set_xlabel("airspeed (m/s)")
    ax[0].set_ylabel("trim α (deg)")
    ax[0].set_title("Trim angle of attack", loc="left")
    ax[1].set_xlabel("airspeed (m/s)")
    ax[1].set_ylabel("trim elevator (deg, + trailing edge down)")
    ax[1].set_title("Trim elevator", loc="left")
    for a in ax:
        a.set_xlim(5, 22)
    ax[0].legend(loc="upper right")
    FS.save(f, os.path.join(FIG, "trim_vs_speed"))
    # modes in the complex plane: all modes, and a zoom on the slow modes near the origin
    f, ax = FS.fig(w=FS.W_FULL, h=2.8, ncols=2)
    short = {"short_period": "SP", "phugoid": "Ph", "dutch_roll": "DR", "roll": "R", "spiral": "S"}
    for j, a in enumerate(ax):
        for i, (case, C) in enumerate((("loaded", L), ("empty", E))):
            xs, ys = [], []
            for k, m in C["modes"].items():
                if j == 1 and k not in ("phugoid", "spiral"):
                    continue
                xs += [m["eig_re"], m["eig_re"]]
                ys += [m["eig_im"], -m["eig_im"]]
                if j == 0 and k in ("phugoid", "spiral"):
                    continue
                a.annotate(short[k], (m["eig_re"], m["eig_im"]), xytext=(4, 3 if i == 0 else -9),
                           textcoords="offset points", fontsize=7, color=FS.INK)
            a.plot(xs, ys, ls="none", marker="x" if i == 0 else "o", ms=5, mfc="none", color=FS.C[i],
                   label="%s, %.0f m/s" % (case, C["V"]))
        a.axvline(0, color=FS.INK2, lw=0.8)
        a.set_xlabel("real part (1/s)")
        a.set_ylabel("imaginary part (rad/s)")
    ax[0].set_title("Dynamic modes (AVL, ρ 1.15)", loc="left")
    ax[1].set_title("Slow modes: phugoid (Ph), spiral (S)", loc="left")
    ax[0].annotate("Ph, S: right panel", (-0.5, 1.2), fontsize=7, color=FS.INK2, ha="right")
    ax[0].legend(loc="lower center")
    FS.save(f, os.path.join(FIG, "modes"))


if __name__ == "__main__":
    if "--figures" in sys.argv:      # re-plot from stability.json without running AVL
        figures(json.load(open(os.path.join(HERE, "stability.json"))), 0.2772)
    else:
        main()
