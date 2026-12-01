"""Dimensioned 3-view of rev B for the abstract (top, side, front), drawn from the outer-shape data the CFD and AVL
models use (analysis/aero/cfd/aircraft.json, made by cfd_geom.py from the CAD parameter files) and the numbers in
aircraft/key_numbers.json. All dimensions mm; frame X aft from the wing leading edge, Y right, Z up.

    python abstract/figs/three_view.py   -> abstract/fig/three_view.png / .svg
"""
import json
import os
import sys

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, Polygon, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "abstract", "style"))
import figstyle as FS  # noqa: E402

K = json.load(open(os.path.join(REPO, "aircraft", "key_numbers.json")))
A = json.load(open(os.path.join(REPO, "analysis", "aero", "cfd", "aircraft.json")))
X0 = A["x0"]
B = {b["name"]: b for b in A["bodies"]}
sys.path.insert(0, os.path.join(REPO, "aircraft", "lib"))
import paths  # noqa: E402
paths.setup()
from revb_params import FP  # noqa: E402

dim = K["dimensions"]
span, chord = dim["span_mm"], dim["chord_mm"]
PROP_D, PROP_X = FP.PROP_D, FP.PROP_X
xcg = K["mass"]["cg_loaded_x_mm"]
xnp = K["aero"]["neutral_point_x_mm"]

FILL = "#efe7d6"      # balsa
FILL2 = "#d9d4c7"
EDGE = FS.INK
DIMC = FS.INK2


def shift(loop):
    return [(x - X0, y) for x, y in loop]


wing_sec = shift(B["WING"]["loops"][0])
pod_side = shift(B["POD"]["loops"][0])
plan = shift(B["POD-PLAN"]["loops"][0])
# plan half-width line from the cut-top loop (inner boundary: |y| < 60)
half = [(x, -y) for x, y in plan if -y < 60]
motor = B["MOTOR"]; boom = B["BOOM"]; stab = B["STAB"]; fin = B["FIN"]; tb = B["TAILBLOCK"]
mx0, mlen, mr, mz = motor["x0"] - X0, motor["length"], motor["r"], motor["y"]
bx0, blen, by, bz, br = boom["x0"] - X0, boom["length"], boom["z"], boom["y"], boom["r"]
sx = [p[0] - X0 for p in stab["loops"][0]]; sz = [p[1] for p in stab["loops"][0]]
s_span = 2 * stab["depth"]
fin_loop = shift(fin["loops"][0])
tbx = [p[0] - X0 for p in tb["loops"][0]]; tbz = [p[1] for p in tb["loops"][0]]


def dline(ax, p0, p1, text, off=0.0, horiz=True, fs=6.8, tpos=0.5, rot=None):
    """dimension line with arrows between p0 and p1, offset perpendicular by off"""
    (x0, y0), (x1, y1) = p0, p1
    if horiz:
        y0 = y1 = y0 + off
    else:
        x0 = x1 = x0 + off
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="<|-|>", color=DIMC, lw=0.6, shrinkA=0, shrinkB=0, mutation_scale=6))
    tx, ty = x0 + (x1 - x0) * tpos, y0 + (y1 - y0) * tpos
    r = (0 if horiz else 90) if rot is None else rot
    ax.text(tx, ty, text, ha="center", va="center", fontsize=fs, color=FS.INK, rotation=r,
            bbox=dict(boxstyle="square,pad=0.12", fc="white", ec="none"))


def ext(ax, x0, y0, x1, y1):
    ax.plot([x0, x1], [y0, y1], color=DIMC, lw=0.35, ls=(0, (2, 2)))


def cg_mark(ax, x, y, r=11, label=None, col=FS.INK):
    ax.add_patch(Circle((x, y), r, fc="white", ec=col, lw=0.8, zorder=6))
    ax.add_patch(Polygon([(x, y), (x + r, y), (x + r * 0.0, y + r)], closed=False, fc=col, ec=col, zorder=7))
    ax.add_patch(Polygon([(x, y), (x - r, y), (x, y - r)], closed=False, fc=col, ec=col, zorder=7))
    if label:
        ax.text(x + r + 4, y + r + 2, label, fontsize=6.3, color=FS.INK, zorder=8)


FS.apply()
fig = plt.figure(figsize=(FS.W_FULL, 7.0))
gs = fig.add_gridspec(2, 2, width_ratios=[1.32, 1.0], height_ratios=[1.45, 0.85], wspace=0.04, hspace=0.02)
axT = fig.add_subplot(gs[0, 0]); axS = fig.add_subplot(gs[1, 0]); axF = fig.add_subplot(gs[1, 1]); axD = fig.add_subplot(gs[0, 1])
for ax in (axT, axS, axF, axD):
    ax.set_aspect("equal"); ax.axis("off")

# ---------------- top view (X right, Y up) ----------------
ax = axT
ax.add_patch(Rectangle((0, -span / 2), chord, span, fc=FILL, ec=EDGE, lw=0.8))
ail_y0, ail_y1, ail_c = 110, 440, 0.25 * chord
for sgn in (1, -1):
    ys = sorted([sgn * ail_y0, sgn * ail_y1])
    ax.add_patch(Rectangle((chord - ail_c, ys[0]), ail_c, ys[1] - ys[0], fc=FILL2, ec=EDGE, lw=0.5))
px = [p[0] for p in half]; pw = [p[1] for p in half]
outline = list(zip(px, pw)) + [(x, -w) for x, w in reversed(list(zip(px, pw)))]
ax.add_patch(Polygon(outline, closed=True, fc=FILL2, ec=EDGE, lw=0.7, zorder=1))
ax.add_patch(Rectangle((mx0, -mr), mlen, 2 * mr, fc="#bfbfbf", ec=EDGE, lw=0.6))
ax.plot([PROP_X, PROP_X], [-PROP_D / 2, PROP_D / 2], color=EDGE, lw=1.6, solid_capstyle="round")
for s in (1, -1):
    ax.add_patch(Rectangle((bx0, s * by - br), blen, 2 * br, fc="#555555", ec=EDGE, lw=0.4))
ax.add_patch(Rectangle((min(sx), -s_span / 2), max(sx) - min(sx), s_span, fc=FILL, ec=EDGE, lw=0.8, zorder=3))
ax.add_patch(Rectangle((min(sx) + 0.62 * (max(sx) - min(sx)), -s_span / 2), 0.38 * (max(sx) - min(sx)), s_span,
                       fc=FILL2, ec=EDGE, lw=0.5, zorder=3))
ax.add_patch(Rectangle((fin_loop[0][0], -1.5), fin_loop[1][0] - fin_loop[0][0], 3, fc="#8a8a8a", ec=EDGE, lw=0.4, zorder=4))
cg_mark(axT, xcg, 0, label="CG")
ax.plot([xnp], [0], marker="x", color=FS.C[7], ms=5, mew=1.2, zorder=8)
ax.text(xnp + 8, -30, "NP", fontsize=6.3, color=FS.INK)
# dims
dline(ax, (0, span / 2), (0, -span / 2), "%.0f span" % span, off=-55, horiz=False)
ext(ax, -60, span / 2, 0, span / 2); ext(ax, -60, -span / 2, 0, -span / 2)
dline(ax, (0, span / 2), (chord, span / 2), "%.0f" % chord, off=40)
ext(ax, 0, span / 2, 0, span / 2 + 45); ext(ax, chord, span / 2, chord, span / 2 + 45)
dline(ax, (min(sx), s_span / 2), (min(sx), -s_span / 2), "%.0f" % (2 * stab["depth"]), off=-30, horiz=False)
dline(ax, (min(sx), s_span / 2), (max(sx), s_span / 2), "%.0f" % (max(sx) - min(sx)), off=35)
x14w, x14t = 0.25 * chord, min(sx) + 0.25 * (max(sx) - min(sx))
dline(ax, (x14w, -span / 2), (x14t, -span / 2), "tail arm %.0f (¼c to ¼c)" % dim["tail_arm_h_mm"], off=-45)
ext(ax, x14w, -span / 2 - 50, x14w, 0); ext(ax, x14t, -span / 2 - 50, x14t, -s_span / 2)
dline(ax, (PROP_X, span / 2 + 95), (max(sx), span / 2 + 95), "overall length %.0f" % dim["overall_length_mm"])
ax.set_xlim(-300, 820); ax.set_ylim(-span / 2 - 110, span / 2 + 120)
ax.set_title("Top view", loc="left", fontsize=8, pad=1)

# ---------------- side view (X right, Z up) ----------------
ax = axS
ax.add_patch(Polygon(pod_side, closed=True, fc=FILL2, ec=EDGE, lw=0.7))
ax.add_patch(Polygon(wing_sec, closed=True, fc=FILL, ec=EDGE, lw=0.8, zorder=3))
ax.add_patch(Rectangle((mx0, mz - mr), mlen, 2 * mr, fc="#bfbfbf", ec=EDGE, lw=0.6))
ax.plot([PROP_X, PROP_X], [mz - PROP_D / 2, mz + PROP_D / 2], color=EDGE, lw=1.6, solid_capstyle="round")
ax.add_patch(Rectangle((bx0, bz - br), blen, 2 * br, fc="#555555", ec=EDGE, lw=0.4))
ax.add_patch(Polygon(list(zip(tbx, tbz)), closed=True, fc="#8a8a8a", ec=EDGE, lw=0.4))
ax.add_patch(Polygon(fin_loop, closed=True, fc=FILL, ec=EDGE, lw=0.8))
ax.add_patch(Rectangle((min(sx), min(sz)), max(sx) - min(sx), max(sz) - min(sz), fc=EDGE, ec=EDGE, lw=0.4, zorder=4))
# reservoir (bottle) dashed
ax.add_patch(Ellipse((80, -60), 300, 84, fc="none", ec=FS.C[0], lw=0.8, ls="--", zorder=5))
ax.text(-75, -60, "1 L water", fontsize=6.0, color=FS.C[0], va="center")
cg_mark(ax, xcg, -60, label="CG (loaded, X %.0f)" % xcg)
zmin = min(p[1] for p in pod_side); zmax = max(p[1] for p in fin_loop)
dline(ax, (max(sx) + 30, zmin), (max(sx) + 30, zmax), "%.0f" % dim["overall_height_mm"], off=0, horiz=False)
ext(ax, 0, zmin, max(sx) + 35, zmin); ext(ax, fin_loop[2][0], zmax, max(sx) + 35, zmax)
dline(ax, (PROP_X - 25, mz - PROP_D / 2), (PROP_X - 25, mz + PROP_D / 2), "Ø%.0f (9 in)" % PROP_D, horiz=False)
dline(ax, (pod_side[0][0], zmin - 28), (max(p[0] for p in pod_side), zmin - 28), "pod %.0f" % dim["pod_length_mm"])
ax.text(140, 42, "+%.0f° incidence" % dim["incidence_deg"], fontsize=6.3, color=FS.INK)
ax.set_xlim(-300, 870); ax.set_ylim(zmin - 60, zmax + 25)
ax.set_title("Side view", loc="left", fontsize=8, pad=1)

# ---------------- front view (Y right, Z up) ----------------
ax = axF
ws_lo = min(p[1] for p in wing_sec); ws_hi = max(p[1] for p in wing_sec)
ax.add_patch(Rectangle((-span / 2, ws_lo), span, ws_hi - ws_lo, fc=FILL, ec=EDGE, lw=0.7, zorder=3))
pw_max = max(pw)
ax.add_patch(Rectangle((-pw_max, zmin), 2 * pw_max, max(p[1] for p in pod_side) - zmin, fc=FILL2, ec=EDGE, lw=0.7))
ax.add_patch(Circle((0, mz), PROP_D / 2, fc="none", ec=EDGE, lw=0.6, ls=(0, (3, 2))))
ax.add_patch(Rectangle((-s_span / 2, min(sz)), s_span, 3, fc=EDGE, ec=EDGE, lw=0.4, zorder=4))
ax.add_patch(Rectangle((-1.5, -31.6), 3, 135 + 31.6, fc="#8a8a8a", ec=EDGE, lw=0.4, zorder=4))
for s in (1, -1):
    ax.add_patch(Circle((s * by, bz), br, fc="#555555", ec=EDGE, lw=0.4, zorder=5))
dline(ax, (-span / 2, zmin - 25), (span / 2, zmin - 25), "%.0f" % span)
dline(ax, (s_span / 2 + 25, min(sz)), (s_span / 2 + 25, 135), "fin %.0f" % dim["fin_height_mm"], horiz=False)
ax.text(0, zmax + 12, "0° dihedral", fontsize=6.3, ha="center", color=FS.INK)
ax.set_xlim(-span / 2 - 20, span / 2 + 20); ax.set_ylim(zmin - 60, zmax + 25)
ax.set_title("Front view", loc="left", fontsize=8, pad=1)

# ---------------- data table ----------------
ax = axD
rows = [("Wing span / chord", "%.0f / %.0f mm" % (span, chord)),
        ("Wing area / AR", "%.4f m² / %.2f" % (dim["wing_area_m2"], dim["aspect_ratio"])),
        ("Airfoil", "%s, +%.0f°, 0° dihedral" % (dim["airfoil"], dim["incidence_deg"])),
        ("Overall length / height", "%.0f / %.0f mm" % (dim["overall_length_mm"], dim["overall_height_mm"])),
        ("Pod length", "%.0f mm" % dim["pod_length_mm"]),
        ("Stabiliser", "%.0f × %.0f mm, %.4f m²" % (dim["stab_span_mm"], dim["stab_chord_mm"], dim["stab_area_m2"])),
        ("Fin", "%.0f mm high, %.4f m²" % (dim["fin_height_mm"], dim["fin_area_m2"])),
        ("Tail volume Vh / Vv", "%.3f / %.4f" % (dim["Vh"], dim["Vv"])),
        ("Propeller", "%.0f in, plastic" % dim["prop_in"]),
        ("Empty / loaded mass", "%.1f / %.1f g (est.)" % (K["mass"]["empty_g"], K["mass"]["loaded_g"])),
        ("CG empty / loaded", "X %.1f / %.1f mm" % (K["mass"]["cg_empty_x_mm"], K["mass"]["cg_loaded_x_mm"])),
        ("Neutral point / SM", "X %.1f mm / %.1f %% MAC" % (xnp, K["aero"]["static_margin_pct"])),
        ("Wing loading, loaded", "%.1f N/m²" % (K["mass"]["loaded_g"] * 9.81e-3 / dim["wing_area_m2"]))]
y = 0.98
ax.text(0.0, 1.0, "Principal data (rev B)", fontsize=8.5, fontweight="bold", color=FS.GOLD_DARK, va="top", transform=ax.transAxes)
for k, v in rows:
    y -= 0.062
    ax.text(0.0, y, k, fontsize=6.8, color=FS.INK2, va="top", transform=ax.transAxes)
    ax.text(1.0, y, v, fontsize=6.8, color=FS.INK, va="top", ha="right", transform=ax.transAxes)
ax.text(0.0, 0.02, "All dimensions in mm. X aft from the wing LE.\nCG ◐ loaded; NP × neutral point.",
        fontsize=6.2, color=FS.INK2, transform=ax.transAxes)
out = os.path.join(REPO, "abstract", "fig", "three_view")
os.makedirs(os.path.dirname(out), exist_ok=True)
FS.save(fig, out)
print("wrote", out + ".png")
