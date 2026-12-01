"""CFD post-processing: figures and the check against AVL for the same geometry.

    python analysis/aero/cfd/cfd_post.py   -> fig/*.png, results/summary.json

Case: isolated rectangular half-span panel (495 x 280 mm, SD7062, set at +3 deg; AR 1.77) at 14 m/s, venue air
(100 kPa, 30 C, rho 1.149 kg/m3), solved in SOLIDWORKS Flow Simulation 2026 through the API (run_cfd.ps1 / SwCfd.cs;
784k cells, k-epsilon with laminar/turbulent wall functions, 326 iterations, goals converged). Both ends of the panel
are free, so AVL is run on exactly that panel (no symmetry) for the comparison. Pressure p is absolute static.
"""
import json
import math
import os
import re
import subprocess
import sys

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(REPO, "abstract", "style"))
import figstyle as FS  # noqa: E402

R = json.load(open(os.path.join(HERE, "results", "wing_a+0.0.json")))
P0, T0, V = R["p_pa"], R["t_k"], R["v_mps"]
RHO = P0 / (287.05 * T0)
Q = 0.5 * RHO * V ** 2
C, B = 0.280, 0.495
S = B * C
X0 = 0.250                     # SOLIDWORKS X of the wing LE (m)
gl = {k.split(" (")[1][0]: v["value"] for k, v in R["goals"].items() if "(" in k}
Fx, Fy, Mz = gl["X"], gl["Y"], R["goals"][[k for k in R["goals"] if "Torque" in k][0]]["value"]
CL_cfd, CD_cfd = Fy / (Q * S), Fx / (Q * S)
FIG = os.path.join(HERE, "fig")
os.makedirs(FIG, exist_ok=True)
FS.apply()

# ---------- sectional lift from the surface pressure ----------
cl_span = []
for line in R["cp_lines"]:
    pts = [(x, y, p) for x, y, p in line["pts"] if p is not None]
    xs = np.array([p[0] for p in pts]); ys = np.array([p[1] for p in pts]); ps = np.array([p[2] for p in pts])
    n = len(xs)
    area2 = np.sum(xs * np.roll(ys, -1) - np.roll(xs, -1) * ys)
    fx = fy = 0.0
    for i in range(n):
        j = (i + 1) % n
        dx, dy = xs[j] - xs[i], ys[j] - ys[i]
        nx, ny = (dy, -dx) if area2 > 0 else (-dy, dx)          # outward normal x segment length
        pm = 0.5 * (ps[i] + ps[j]) - P0
        fx -= pm * nx; fy -= pm * ny
    cl_span.append(dict(z=line["z"], cl=fy / (Q * C), cd_p=fx / (Q * C), x=xs, y=ys, cp=(ps - P0) / Q))

# ---------- AVL on the same isolated panel ----------
AVL = os.path.join(REPO, "tools", "avl", "avl352.exe")
wd = os.path.join(HERE, "avl_panel"); os.makedirs(wd, exist_ok=True)
open(os.path.join(wd, "panel.avl"), "w").write(
    "Isolated half-span panel (CFD check)\n0.0\n0 0 0.0\n%.5f %.3f %.3f\n0.07 0 0\n0.0\n"
    "SURFACE\nPanel\n12 1.0 24 1.0\nSECTION\n0 0 0 %.3f 3.0\nAFILE\n../../avl/sd7062.dat\n"
    "SECTION\n0 %.3f 0 %.3f 3.0\nAFILE\n../../avl/sd7062.dat\n" % (S, C, B, C, B, C))
out = subprocess.run([AVL], input="LOAD panel.avl\nOPER\nA A 0\nX\nFS\n\n\n\nQUIT\n", cwd=wd, capture_output=True,
                     text=True, timeout=60).stdout
open(os.path.join(wd, "panel_out.txt"), "w").write(out)
num = lambda k: float(re.findall(r"%s\s*=\s*([-0-9.Ee+]+)" % re.escape(k), out)[-1])
CL_avl, CDi_avl = num("CLtot"), num("CDind")
strips = []
for ln in out.splitlines():
    t = ln.split()
    if len(t) >= 10 and t[0].isdigit():
        try:
            strips.append((float(t[1]), float(t[7])))       # Yle, cl (local)
        except ValueError:
            pass
strips = sorted(strips)

# section profile drag at the panel's mean cl (XFOIL polar, Re 2.5e5) for the CD comparison
cdp = None
pol = os.path.join(REPO, "analysis", "aero", "airfoil", "polars", "SD7062_Re250k.txt")
if os.path.exists(pol):
    rows = [l.split() for l in open(pol) if re.match(r"^\s*-?\d", l)]
    a = np.array([[float(v) for v in r[:3]] for r in rows if len(r) >= 3])
    cdp = float(np.interp(CL_cfd, a[:, 1], a[:, 2]))
summary = dict(case="isolated half-span panel 495 x 280 mm, SD7062 at +3 deg, 14 m/s, rho %.3f" % RHO,
               q_Pa=Q, S_m2=S, Fx_N=Fx, Fy_N=Fy, Mz_Nm=Mz, CL_cfd=CL_cfd, CD_cfd=CD_cfd, CL_avl=CL_avl,
               CDi_avl=CDi_avl, CD_avl_plus_profile=(CDi_avl + cdp) if cdp else None, cdp_xfoil=cdp,
               CL_diff_pct=100 * (CL_cfd / CL_avl - 1), iterations=R["iterations"],
               cl_span_cfd=[(s["z"], s["cl"]) for s in cl_span], cl_span_avl=strips)
json.dump(summary, open(os.path.join(HERE, "results", "summary.json"), "w"), indent=1)
print("CL cfd %.3f avl %.3f (%+.1f %%); CD cfd %.4f, avl CDi %.4f + cdp %s" % (
    CL_cfd, CL_avl, summary["CL_diff_pct"], CD_cfd, CDi_avl, "%.4f" % cdp if cdp else "n/a"))


def grid(sl, key):
    a = np.array([np.nan if v is None else v for v in sl[key]], float).reshape(sl["nv"], sl["nu"])
    u = np.linspace(sl["u0"], sl["u1"], sl["nu"]); v = np.linspace(sl["v0"], sl["v1"], sl["nv"])
    return u, v, a


sec = cl_span[5]
# ---------- 1. pressure and streamlines, mid-panel section ----------
sl = [s for s in R["slices"] if s["axis"] == "z"][0]
u, v, p = grid(sl, "p"); _, _, vx = grid(sl, "vx"); _, _, vy = grid(sl, "vy")
cp = (p - P0) / Q
xm = (u - X0) * 1000; ym = v * 1000
f, ax = FS.fig(w=FS.W_FULL, h=2.55)
lim = np.nanmax(np.abs(cp)); lim = min(lim, 1.2)
cs = ax.contourf(xm, ym, np.clip(cp, -lim, lim), levels=np.linspace(-lim, lim, 25), cmap=FS.DIV,
                 norm=TwoSlopeNorm(0, -lim, lim))
vxs = np.nan_to_num(vx); vys = np.nan_to_num(vy)
ax.streamplot(xm, ym, vxs, vys, density=1.6, color="#333333", linewidth=0.45, arrowsize=0.5)
ax.fill((sec["x"] - X0) * 1000, sec["y"] * 1000, fc="#efe7d6", ec=FS.INK, lw=0.8, zorder=5)
ax.set_aspect("equal"); ax.set_xlim(xm[0], xm[-1]); ax.set_ylim(ym[0], ym[-1])
ax.set_xlabel("x from the leading edge (mm)"); ax.set_ylabel("z (mm)"); ax.grid(False)
cb = f.colorbar(cs, ax=ax, shrink=0.9, pad=0.01); cb.set_label("Cp"); cb.ax.tick_params(labelsize=7)
FS.save(f, os.path.join(FIG, "cfd_cp_streamlines"))

# ---------- 2. wake plane: tip vortices ----------
sw = [s for s in R["slices"] if s["axis"] == "x"][0]
u, v, vz = grid(sw, "vz"); _, _, vyw = grid(sw, "vy"); _, _, vxw = grid(sw, "vx")
zz = u * 1000; yy = v * 1000
f, ax = FS.fig(w=FS.W_FULL, h=2.1)
dvx = (vxw - V) / V
cs = ax.contourf(zz, yy, dvx, levels=np.linspace(np.nanmin(dvx), 0.02, 18), cmap="Blues_r")
st = 4
ax.quiver(zz[::st], yy[::st], vz[::st, ::st], vyw[::st, ::st], color=FS.INK, scale=60, width=0.0016)
ax.axvline(0, color=FS.INK2, lw=0.6, ls="--"); ax.axvline(B * 1000, color=FS.INK2, lw=0.6, ls="--")
ax.text(5, yy[-1] - 12, "root end", fontsize=7, color=FS.INK2); ax.text(B * 1000 + 5, yy[-1] - 12, "tip", fontsize=7, color=FS.INK2)
ax.set_aspect("equal"); ax.set_xlabel("spanwise y (mm)"); ax.set_ylabel("z (mm)"); ax.grid(False)
cb = f.colorbar(cs, ax=ax, shrink=0.9, pad=0.01); cb.set_label("(u − V)/V"); cb.ax.tick_params(labelsize=7)
FS.save(f, os.path.join(FIG, "cfd_wake_vortices"))

# ---------- 3. chordwise Cp and spanwise lift vs AVL ----------
f, ax = FS.fig(w=FS.W_FULL, h=2.5, ncols=2)
for i, k in enumerate([1, 5, 9]):
    s = cl_span[k]
    order = np.argsort(np.arctan2(s["y"] - np.mean(s["y"]), s["x"] - np.mean(s["x"])))
    ax[0].plot((s["x"] - X0) / C, s["cp"], ".", ms=2.2, color=FS.C[i], label="y = %.0f mm" % (s["z"] * 1000))
ax[0].invert_yaxis(); ax[0].set_xlabel("x / c"); ax[0].set_ylabel("Cp (inverted)"); ax[0].legend(loc="lower right")
ax[0].set_title("Surface pressure, CFD", loc="left")
ax[1].plot([s["z"] * 1000 for s in cl_span], [s["cl"] for s in cl_span], "o", color=FS.C[0], label="CFD (pressure)")
if strips:
    ax[1].plot([y * 1000 for y, _ in strips], [c for _, c in strips], "-", color=FS.C[1], label="AVL, same panel")
ax[1].set_xlabel("spanwise y (mm)"); ax[1].set_ylabel("section cl"); ax[1].set_ylim(bottom=0)
ax[1].legend(loc="lower center"); ax[1].set_title("Lift distribution", loc="left")
FS.save(f, os.path.join(FIG, "cfd_cp_span"))
print("figures in", FIG)
