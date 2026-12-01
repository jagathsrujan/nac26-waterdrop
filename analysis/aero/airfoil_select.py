"""Airfoil selection for the rev B wing: SD7062 against five candidates with XFOIL 6.99 (Drela, MIT, GPL).

    python -I analysis/aero/airfoil_select.py [--rerun]

XFOIL 6.99 for Windows (https://web.mit.edu/drela/Public/web/xfoil/XFOIL6.99.zip) is kept in tools/xfoil/ (not
committed). The polars are cached in analysis/aero/airfoil/polars/ and only re-run with --rerun or when missing.

Candidates (coordinates): SD7062, Clark Y, E423, S1223 (UIUC Airfoil Coordinates Database, copies in
analysis/airfoil/airfoil_coords/), SD7037 (UIUC, analysis/aero/airfoil/coords_uiuc/), NACA 4412 (XFOIL's own
NACA generator). Cases: Re 150k, 200k, 250k, 300k (chord 0.28 m: 9 m/s loaded stall in Bengaluru to 17 m/s at the
venue), Ncrit 9 (clean air), free transition, 160 panels (XFOIL default PANE), alpha -8 .. 20 deg in 0.5 deg steps.

Outputs: airfoil/polars/*.txt (raw XFOIL polars), airfoil/airfoil_metrics.csv (every number per airfoil and Re),
airfoil_decision.csv / airfoil_decision.md (weighted decision matrix), fig/airfoil_polars.(png|svg) and
fig/airfoil_shapes.(png|svg).

Fixed planform (990 x 280 mm, rule span and hand-launch chord): the comparison asks which SECTION is best for this
wing, not which wing would be best for each section.
"""
import csv
import json
import math
import os
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "abstract", "style"))
import figstyle as FS  # noqa: E402

XFOIL = os.path.join(ROOT, "tools", "xfoil", "xfoil.exe")
WORK = os.path.join(HERE, "airfoil")
POL = os.path.join(WORK, "polars")
FIG = os.path.join(HERE, "fig")
OLD = os.path.join(ROOT, "analysis", "airfoil", "airfoil_coords")
UIUC = os.path.join(WORK, "coords_uiuc")

AIRFOILS = [  # name, source (file or "NACA xxxx"), note
    ("SD7062", os.path.join(OLD, "sd7062.dat"), "current design (D-001)"),
    ("Clark Y", os.path.join(OLD, "clarky.dat"), "flat-bottom classic"),
    ("NACA 4412", "NACA 4412", "4-digit, moderate camber"),
    ("SD7037", os.path.join(UIUC, "sd7037.dat"), "low-drag sailplane section"),
    ("E423", os.path.join(OLD, "e423.dat"), "high-lift"),
    ("S1223", os.path.join(OLD, "s1223.dat"), "high-lift, heavy-lift contest section"),
]
RES = [150000, 200000, 250000, 300000]
NCRIT = 9.0
CHORD_MM = 280.0
X_SPAR = 0.27            # main spar at 27 % chord (references.md estimates: spar cap lever arm at 27 % chord)
X_HINGE = 0.75           # aileron hinge x/c (make_avl.py)
LT_OVER_C = 610.0 / 280.0  # horizontal tail arm / chord (KEY_NUMBERS: 610 mm)

# operating points (Chennai venue rho 1.15, nu 1.63e-5 m2/s at 32 degC: Sutherland mu 1.87e-5 / rho)
CL_CRUISE, RE_CRUISE = 0.55, 250000      # loaded cruise 14 m/s: CL 0.53 (wing), centre sections ~0.55
CL_EMPTY, RE_EMPTY = 0.45, 150000        # after the release, 10 m/s: CL 0.43, Re 172k (150k: conservative)
RE_STALL = 150000                         # loaded stall 8.8-9.2 m/s -> Re 145-155k
RE_MAIN = 200000                          # figure Re

# decision-matrix weights (sum 1): the brief's five criteria
WEIGHTS = {"stall": 0.25, "cruise_drag": 0.25, "cm": 0.15, "gentle": 0.15, "build": 0.20}
ALT_WEIGHTS = {"equal": {k: 0.2 for k in WEIGHTS},
               "stall-first": {"stall": 0.40, "cruise_drag": 0.20, "cm": 0.10, "gentle": 0.15, "build": 0.15},
               "drag-first": {"stall": 0.15, "cruise_drag": 0.40, "cm": 0.15, "gentle": 0.10, "build": 0.20}}


def selig(name, src):
    """coordinates in Selig order (TE -> upper -> LE -> lower -> TE) as an (n, 2) array; Lednicer files converted."""
    rows = []
    for line in open(src).read().splitlines()[1:]:
        f = line.split()
        if len(f) >= 2:
            try:
                rows.append((float(f[0]), float(f[1])))
            except ValueError:
                pass
    if rows and rows[0][0] > 2.0:                      # Lednicer: first row is the point counts
        nu, nl = int(rows[0][0]), int(rows[0][1])
        up, lo = rows[1:1 + nu], rows[1 + nu:1 + nu + nl]
        rows = list(reversed(up)) + lo[1:]
    return np.array(rows)


def naca4(code, n=100):
    m, p, t = int(code[0]) / 100.0, int(code[1]) / 10.0, int(code[2:]) / 100.0
    b = np.linspace(0, math.pi, n)
    x = 0.5 * (1 - np.cos(b))
    yt = 5 * t * (0.2969 * np.sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4)
    yc = np.where(x < p, m / p ** 2 * (2 * p * x - x ** 2), m / (1 - p) ** 2 * ((1 - 2 * p) + 2 * p * x - x ** 2))
    dyc = np.where(x < p, 2 * m / p ** 2 * (p - x), 2 * m / (1 - p) ** 2 * (p - x))
    th = np.arctan(dyc)
    xu, yu = x - yt * np.sin(th), yc + yt * np.cos(th)
    xl, yl = x + yt * np.sin(th), yc - yt * np.cos(th)
    return np.vstack([np.column_stack([xu[::-1], yu[::-1]]), np.column_stack([xl[1:], yl[1:]])])


def coords(name, src):
    return naca4(src.split()[1]) if src.startswith("NACA") else selig(name, src)


def geometry(xy):
    """t/c, x of max t, camber, spar depth, hinge depth, lower-surface undercamber (all in chord fractions)."""
    i0 = int(np.argmin(xy[:, 0]))
    up, lo = xy[:i0 + 1][::-1], xy[i0:]
    xs = 0.5 * (1 - np.cos(np.linspace(0, math.pi, 401)))
    yu = np.interp(xs, up[:, 0], up[:, 1])
    yl = np.interp(xs, lo[:, 0], lo[:, 1])
    t, c = yu - yl, 0.5 * (yu + yl)
    k = int(np.argmax(t))
    aft = xs > 0.2
    return dict(tc=t[k], x_tc=xs[k], camber=c.max(), x_camber=xs[int(np.argmax(c))],
                spar_mm=float(np.interp(X_SPAR, xs, t)) * CHORD_MM, hinge_mm=float(np.interp(X_HINGE, xs, t)) * CHORD_MM,
                undercamber=max(0.0, float(yl[aft].max())))


def run_xfoil(name, src, re):
    tag = "%s_Re%dk" % (name.replace(" ", ""), re // 1000)
    out = os.path.join(POL, tag + ".txt")
    up, dn = out + ".up", out + ".dn"
    for f in (up, dn):
        if os.path.exists(f):
            os.remove(f)
    if src.startswith("NACA"):
        load = [src]
    else:
        dat = os.path.join(POL, name.replace(" ", "") + ".dat")
        xy = coords(name, src)
        open(dat, "w").write(name + "\n" + "\n".join("%.6f %.6f" % (x, y) for x, y in xy) + "\n")
        load = ["LOAD " + os.path.basename(dat)]
    head = ["PLOP", "G F", ""] + load + ["PANE", "OPER", "VISC %d" % re, "VPAR", "N %.1f" % NCRIT, "", "ITER 200"]
    for fn, seq in ((up, "ASEQ 0 20 0.5"), (dn, "ASEQ -0.5 -8 -0.5")):
        cmds = head + ["PACC", os.path.basename(fn), "", seq, "PACC", "", "QUIT"]
        try:        # one process per sweep; a sweep that hangs (XFOIL loops on some post-stall points) keeps its points
            subprocess.run([XFOIL], input="\n".join(cmds) + "\n", cwd=POL, capture_output=True, text=True, timeout=90)
        except subprocess.TimeoutExpired:
            print("  XFOIL timeout:", name, re, seq, "(points so far kept)")
    rows = []
    for f in (dn, up):
        if os.path.exists(f):
            rows += parse_polar(f)
            os.remove(f)
    rows.sort(key=lambda r: r[0])
    with open(out, "w") as fh:
        fh.write("# XFOIL 6.99, %s, Re %d, Ncrit %.0f, free transition\n# alpha CL CD CDp CM Top_Xtr Bot_Xtr\n" % (
            name, re, NCRIT))
        seen = set()
        for r in rows:
            if r[0] in seen:
                continue
            seen.add(r[0])
            fh.write(" ".join("%.5f" % v for v in r) + "\n")
    return out


def parse_polar(path):
    rows, go = [], False
    for line in open(path):
        if line.strip().startswith("------"):
            go = True
            continue
        if go:
            f = line.split()
            if len(f) >= 7:
                rows.append([float(v) for v in f[:7]])
    return rows


def load_polar(path):
    a = np.loadtxt(path, comments="#")
    return a[np.argsort(a[:, 0])]


def branch(p):
    """attached (pre-stall) branch: from the lowest-alpha point where CL rises monotonically up to CLmax."""
    k = int(np.argmax(p[:, 1]))
    i = k
    while i > 0 and p[i - 1, 1] < p[i, 1] + 0.03:     # small laminar-bubble wiggles (< 0.03 in cl) do not end it
        i -= 1
    b = p[i:k + 1]
    keep, top = [], -9.0                               # monotonic cl for interpolation: running-maximum filter
    for r in b:
        if r[1] > top + 1e-4:
            keep.append(r)
            top = r[1]
    return np.array(keep)


def metrics(p):
    b = branch(p)
    k = int(np.argmax(p[:, 1]))
    clmax, a_clmax = p[k, 1], p[k, 0]
    after = p[(p[:, 0] > a_clmax) & (p[:, 0] <= a_clmax + 2.0 + 1e-9)]
    drop2 = clmax - after[-1, 1] if len(after) and after[-1, 0] >= a_clmax + 1.5 else float("nan")
    plateau = b[b[:, 1] >= 0.95 * clmax]
    width95 = (a_clmax - plateau[0, 0]) if len(plateau) else 0.0
    if len(after):                                   # include post-peak points still above 95 %
        post = after[after[:, 1] >= 0.95 * clmax]
        width95 += (post[-1, 0] - a_clmax) if len(post) else 0.0

    def at(cl, col):
        if cl < b[0, 1] or cl > b[-1, 1]:
            return float("nan")
        return float(np.interp(cl, b[:, 1], b[:, col]))
    e = b[:, 1] > 0
    f15 = b[e, 1] ** 1.5 / b[e, 2]
    ld = b[e, 1] / b[e, 2]
    a0 = float(np.interp(0.0, b[:, 1], b[:, 0])) if b[0, 1] < 0 < b[-1, 1] else float("nan")
    lin = b[(b[:, 0] >= -2) & (b[:, 0] <= 4)] if b[0, 1] < 0.8 else b[: max(3, len(b) // 3)]
    slope = np.polyfit(np.radians(lin[:, 0]), lin[:, 1], 1)[0] if len(lin) >= 3 else float("nan")
    return dict(clmax=clmax, a_clmax=a_clmax, drop2=drop2, width95=width95, alpha0=a0, cla=slope,
                f15max=float(f15.max()), cl_f15=float(b[e, 1][np.argmax(f15)]), ldmax=float(ld.max()),
                cl_ldmax=float(b[e, 1][np.argmax(ld)]), cl_min_branch=float(b[0, 1]),
                cd_cruise=at(CL_CRUISE, 2), cm_cruise=at(CL_CRUISE, 4), cd_empty=at(CL_EMPTY, 2), cm_empty=at(CL_EMPTY, 4))


def cd_at(p, cl):
    b = branch(p)
    if cl < b[0, 1]:                       # high-lift sections below their attached branch: lowest-CL point (optimistic)
        return float(b[0, 2]), True
    return float(np.interp(cl, b[:, 1], b[:, 2])), False


def main():
    os.makedirs(POL, exist_ok=True)
    os.makedirs(FIG, exist_ok=True)
    rerun = "--rerun" in sys.argv
    K = json.load(open(os.path.join(ROOT, "aircraft", "key_numbers.json")))
    A = json.load(open(os.path.join(HERE, "results.json")))
    k_wing = A["CLmax_trimmed"] / 1.58                  # AVL trimmed CLmax / section clmax used by run_avl.py (SD7062)
    S = K["dimensions"]["wing_area_m2"]
    W = K["mass"]["loaded_g"] / 1000.0 * 9.81
    rows, geo, polars = [], {}, {}
    for name, src, note in AIRFOILS:
        geo[name] = geometry(coords(name, src))
        for re in RES:
            path = os.path.join(POL, "%s_Re%dk.txt" % (name.replace(" ", ""), re // 1000))
            if rerun or not os.path.exists(path):
                print("XFOIL", name, re)
                run_xfoil(name, src, re)
            p = load_polar(path)
            polars[(name, re)] = p
            m = metrics(p)
            rows.append(dict(airfoil=name, Re=re, n_points=len(p), **m))
    with open(os.path.join(WORK, "airfoil_metrics.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 5) if isinstance(v, float) else v) for k, v in r.items()})

    # ---- decision matrix ----
    R = {(r["airfoil"], r["Re"]): r for r in rows}
    cm_ref = R[("SD7062", RE_CRUISE)]["cm_cruise"]
    D = []
    for name, src, note in AIRFOILS:
        st, cr, em, mid = R[(name, RE_STALL)], R[(name, RE_CRUISE)], R[(name, RE_EMPTY)], R[(name, RE_MAIN)]
        cdc, flag_c = cd_at(polars[(name, RE_CRUISE)], CL_CRUISE)
        cde, flag_e = cd_at(polars[(name, RE_EMPTY)], CL_EMPTY)
        b = branch(polars[(name, RE_CRUISE)])
        cmc = float(np.interp(max(CL_CRUISE, b[0, 1]), b[:, 1], b[:, 4]))
        # trimmed wing CLmax: AVL ratio for SD7062, plus the extra tail download of a more negative Cm (c / lt)
        clw = k_wing * st["clmax"] + (cmc - cm_ref) / LT_OVER_C
        vs = math.sqrt(2 * W / (1.05 * S * clw))
        g = geo[name]
        gentle = st["drop2"] if not math.isnan(st["drop2"]) else 0.0
        D.append(dict(airfoil=name, note=note, tc_pct=100 * g["tc"], spar_mm=g["spar_mm"], hinge_mm=g["hinge_mm"],
                      undercamber_pct=100 * g["undercamber"], clmax_150k=st["clmax"], clmax_250k=cr["clmax"],
                      a_clmax=st["a_clmax"], drop2_150k=st["drop2"], width95_150k=st["width95"],
                      CLmax_wing_trim=clw, Vs_loaded_105=vs, cd_cruise=cdc, cd_cruise_below_branch=flag_c,
                      cd_empty=cde, cd_empty_below_branch=flag_e, cm_cruise=cmc,
                      f15max_200k=mid["f15max"], cl_f15_200k=mid["cl_f15"], ldmax_200k=mid["ldmax"],
                      cl_ldmax_200k=mid["cl_ldmax"], alpha0_200k=mid["alpha0"], gentle=gentle))

    def norm(vals, best_high):
        lo, hi = min(vals), max(vals)
        if hi - lo < 1e-12:
            return [10.0] * len(vals)
        return [10.0 * ((v - lo) / (hi - lo) if best_high else (hi - v) / (hi - lo)) for v in vals]
    crit = {"stall": norm([d["Vs_loaded_105"] for d in D], False),
            "cruise_drag": norm([d["cd_cruise"] for d in D], False),
            "cm": norm([abs(d["cm_cruise"]) for d in D], False),
            "gentle": norm([d["gentle"] for d in D], False),
            "build": [0.6 * a + 0.4 * b for a, b in zip(norm([d["spar_mm"] for d in D], True),
                                                         norm([d["undercamber_pct"] for d in D], False))]}
    for i, d in enumerate(D):
        for k in WEIGHTS:
            d["score_" + k] = crit[k][i]
        d["total"] = sum(WEIGHTS[k] * crit[k][i] for k in WEIGHTS)
        for lab, wts in ALT_WEIGHTS.items():
            d["total_" + lab] = sum(wts[k] * crit[k][i] for k in wts)
    order = sorted(range(len(D)), key=lambda i: -D[i]["total"])
    for r, i in enumerate(order):
        D[i]["rank"] = r + 1
    for lab in ALT_WEIGHTS:
        o = sorted(range(len(D)), key=lambda i: -D[i]["total_" + lab])
        for r, i in enumerate(o):
            D[i]["rank_" + lab] = r + 1
    with open(os.path.join(HERE, "airfoil_decision.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(D[0].keys()))
        w.writeheader()
        for d in D:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in d.items()})
    write_md(D, order)
    json.dump({"weights": WEIGHTS, "alt_weights": ALT_WEIGHTS, "k_wing": k_wing, "decision": D},
              open(os.path.join(WORK, "airfoil_decision.json"), "w"), indent=1)
    plots(polars, geo)
    for i in order:
        d = D[i]
        print("%d %-9s total %.2f  Vs %.2f  cd %.4f  cm %.3f  drop %.3f  spar %.1f mm  F15 %.0f" % (
            d["rank"], d["airfoil"], d["total"], d["Vs_loaded_105"], d["cd_cruise"], d["cm_cruise"], d["gentle"],
            d["spar_mm"], d["f15max_200k"]))


def write_md(D, order):
    L = ["# Airfoil selection — decision matrix (generated by `airfoil_select.py`)", "",
         "XFOIL 6.99, Ncrit 9, free transition. Fixed planform 990 × 280 mm. Stall Re %dk, loaded cruise cl %.2f at "
         "Re %dk, after the release cl %.2f at Re %dk, figures at Re %dk." % (
             RE_STALL // 1000, CL_CRUISE, RE_CRUISE // 1000, CL_EMPTY, RE_EMPTY // 1000, RE_MAIN // 1000), "",
         "## Section data", "",
         "| Airfoil | t/c % | spar depth at 27 % c (mm) | undercamber %c | clmax Re 150k (α) | clmax Re 250k | CL drop 2° after clmax | "
         "cd at cl 0.55 (Re 250k) | cd at cl 0.45 (Re 150k) | cm at cl 0.55 | (cl^1.5/cd)max Re 200k (cl) | (l/d)max Re 200k |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for d in D:
        star_c = "*" if d["cd_cruise_below_branch"] else ""
        star_e = "*" if d["cd_empty_below_branch"] else ""
        L.append("| %s | %.1f | %.1f | %.2f | %.2f (%.1f°) | %.2f | %s | %.4f%s | %.4f%s | %.3f | %.0f (%.2f) | %.0f |" % (
            d["airfoil"], d["tc_pct"], d["spar_mm"], d["undercamber_pct"], d["clmax_150k"], d["a_clmax"],
            d["clmax_250k"], "%.3f" % d["drop2_150k"] if not math.isnan(d["drop2_150k"]) else "n/c",
            d["cd_cruise"], star_c, d["cd_empty"], star_e, d["cm_cruise"], d["f15max_200k"], d["cl_f15_200k"],
            d["ldmax_200k"]))
    L += ["", "\\* below the section's attached-flow branch (the cruise cl is under its lowest converged attached cl): the "
          "lowest-cl drag is used, which flatters the section.", "n/c: XFOIL did not converge 2° past clmax.", "",
          "## Weighted decision matrix (0 = worst, 10 = best of the six, linear between them)", "",
          "Weights: stall speed %.2f (trimmed wing CLmax → loaded stall at ρ 1.05), cruise drag %.2f (cd at the loaded "
          "cruise cl), Cm / trim drag %.2f (|cm| at cruise: tail download and trim drag), stall gentleness %.2f (CL drop "
          "in the 2° after clmax at Re 150k), buildability %.2f (0.6 × spar depth + 0.4 × flat lower surface for film and "
          "building on a flat board)." % tuple(WEIGHTS[k] for k in ("stall", "cruise_drag", "cm", "gentle", "build")), "",
          "| Rank | Airfoil | Vs loaded ρ 1.05 (m/s) | stall | cruise drag | Cm | gentle | build | **total** | rank, equal weights | rank, stall-first | rank, drag-first |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for i in order:
        d = D[i]
        L.append("| %d | %s | %.2f | %.1f | %.1f | %.1f | %.1f | %.1f | **%.2f** | %d | %d | %d |" % (
            d["rank"], d["airfoil"], d["Vs_loaded_105"], d["score_stall"], d["score_cruise_drag"], d["score_cm"],
            d["score_gentle"], d["score_build"], d["total"], d["rank_equal"], d["rank_stall-first"], d["rank_drag-first"]))
    L += ["", "Stall speed here is for the comparison only (XFOIL clmax × the AVL wing / section ratio, plus the extra "
          "tail download of a more negative cm). The abstract's stall speeds come from AVL (`KEY_NUMBERS.md`).", ""]
    open(os.path.join(HERE, "airfoil_decision.md"), "w", encoding="utf-8").write("\n".join(L))


def plots(polars, geo):
    FS.apply()
    import matplotlib.pyplot as plt
    f, ax = FS.fig(w=FS.W_FULL, h=2.7, ncols=3)
    for i, (name, src, note) in enumerate(AIRFOILS):
        p = polars[(name, RE_MAIN)]
        p = p[(p[:, 0] >= -6) & (p[:, 0] <= 18)]
        col = FS.C[i]
        lw = FS.LW if name == "SD7062" else 1.1
        ax[0].plot(p[:, 0], p[:, 1], color=col, lw=lw, label=name)
        b = branch(polars[(name, RE_MAIN)])
        ax[1].plot(b[:, 2] * 1e4, b[:, 1], color=col, lw=lw)
        ax[2].plot(p[:, 0], p[:, 4], color=col, lw=lw)
    ax[0].set_xlabel("α (deg)")
    ax[0].set_ylabel("section lift coefficient cl")
    ax[0].set_title("Lift curve", loc="left")
    ax[1].set_xlabel("cd × 10⁴")
    ax[1].set_ylabel("cl")
    ax[1].set_xlim(0, 400)
    ax[1].set_title("Drag polar (attached branch)", loc="left")
    ax[1].axhline(CL_CRUISE, color=FS.INK2, lw=0.9, ls="--")
    ax[1].annotate("loaded cruise cl %.2f" % CL_CRUISE, xy=(395, CL_CRUISE), ha="right", va="bottom", fontsize=7,
                   color=FS.INK2)
    ax[2].set_xlabel("α (deg)")
    ax[2].set_ylabel("cm about c/4")
    ax[2].set_title("Pitching moment", loc="left")
    h, lab = ax[0].get_legend_handles_labels()
    f.legend(h, lab, loc="outside lower center", ncol=6, frameon=False)
    f.suptitle("XFOIL 6.99, Re %dk, Ncrit 9" % (RE_MAIN // 1000), fontsize=8, color=FS.INK2, x=0.99, ha="right")
    FS.save(f, os.path.join(FIG, "airfoil_polars"))

    f, ax = FS.fig(w=FS.W_FULL, h=2.4)
    for i, (name, src, note) in enumerate(AIRFOILS):
        xy = coords(name, src)
        off = -0.13 * i
        ax.plot(xy[:, 0], xy[:, 1] + off, color=FS.C[i], lw=1.2)
        g = geo[name]
        ax.annotate("%s  t/c %.1f %%, spar depth %.0f mm" % (name, 100 * g["tc"], g["spar_mm"]), xy=(1.03, off),
                    va="center", fontsize=7, color=FS.INK)
    ax.axvline(X_SPAR, color=FS.INK2, lw=0.8, ls="--")
    ax.annotate("spar 27 % c", xy=(X_SPAR, 0.11), fontsize=7, color=FS.INK2, ha="left")
    ax.set_aspect("equal")
    ax.set_xlim(-0.02, 1.62)
    ax.set_yticks([])
    ax.grid(False)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("x / c")
    ax.set_title("Candidate sections (to scale)", loc="left")
    FS.save(f, os.path.join(FIG, "airfoil_shapes"))
    plt.close("all")


if __name__ == "__main__":
    main()
