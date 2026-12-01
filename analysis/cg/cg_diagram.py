"""Side-view CG diagram of rev B (drawing only; the numbers come from cg_analysis.m -> results.json).

    python analysis/cg/cg_diagram.py   ->  fig/cg_side_view.(png|svg)

Outline: pod TOP / BOTTOM lines (bal_params via mass_items.json), the SD7062 wing section at +3 deg incidence, booms,
tail and propeller from the Fusion bounding boxes; main masses as circles (area ~ mass) at their centroids.
"""
import json
import math
import os
import sys

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "abstract", "style"))
import figstyle as FS  # noqa: E402

MI = json.load(open(os.path.join(HERE, "mass_items.json")))
R = json.load(open(os.path.join(HERE, "results.json")))
BOD = {b["name"]: b for b in json.load(open(os.path.join(REPO, "aircraft", "model", "check", "bodies.json")))}
REL = json.load(open(os.path.join(REPO, "analysis", "release", "inputs.json")))


def bb(name):
    return BOD[name]["bb"]


def ruler(f, R):
    """zoomed CG ruler X 60-125 under the side view."""
    rg = R["range"]
    ax = f.add_axes([0.06, 0.09, 0.9, 0.15])
    ax.add_patch(Rectangle((rg["x_fwd_SM15"], -1), rg["x_aft_SM5"] - rg["x_fwd_SM15"], 2, fc=FS.GRID, ec="none"))
    ax.text(60.5, 2.3, "shaded: allowed band, static margin 15 %% to 5 %%: X %.1f to %.1f"
            % (rg["x_fwd_SM15"], rg["x_aft_SM5"]), fontsize=6, color=FS.INK2, ha="left", va="center")
    ax.plot([rg["x_aft_R21_SM7"]] * 2, [-1.2, 1.2], color=FS.INK2, lw=0.9, ls="--")
    ax.text(rg["x_aft_R21_SM7"] + 0.4, 1.3, "R21 aft limit (SM 7 %%) %.1f" % rg["x_aft_R21_SM7"], fontsize=5.8, color=FS.INK2, va="bottom")
    marks = [(R["empty"]["x_cg"], "empty %.1f" % R["empty"]["x_cg"], FS.C[6], 1.3, "left"),
             (R["loaded"]["x_cg_water_at_80"], "loaded %.1f" % R["loaded"]["x_cg_water_at_80"], FS.C[0], 1.3, "right"),
             (R["release"]["x_cg_max"], "mid-drain max %.1f" % R["release"]["x_cg_max"], FS.C[2], -1.4, "left")]
    for xm, s_, col, yt, ha in marks:
        ax.plot([xm], [0], marker="o", ms=6, mfc=col, mec="white", zorder=5)
        ax.text(xm + (0.3 if ha == "left" else -0.3), yt, s_, fontsize=6, color=FS.INK, ha=ha, va="center")
    ax.plot([rg["x_np"]], [0], marker="^", ms=7, mfc=FS.INK, mec="white", zorder=5)
    ax.text(rg["x_np"], 1.3, "neutral point %.1f" % rg["x_np"], fontsize=6, color=FS.INK, ha="center", va="center")
    ax.set_xlim(60, 125); ax.set_ylim(-2.4, 2.9)
    ax.set_yticks([]); ax.grid(False)
    for sp in ("left", "right", "top"):
        ax.spines[sp].set_visible(False)
    ax.set_xlabel("CG X from the wing LE (mm), zoomed", fontsize=7)


def main():
    FS.apply()
    f = plt.figure(figsize=(FS.W_FULL, 3.75))
    ax = f.add_axes([0.0, 0.25, 1.0, 0.75])
    po = MI["pod_outline"]
    top = np.array(po["top"]); bot = np.array(po["bottom"])
    ax.fill(np.r_[top[:, 0], bot[::-1, 0]], np.r_[top[:, 1], bot[::-1, 1]], fc="#f3f2ef", ec=FS.INK, lw=0.7, zorder=1)
    # wing section (SD7062, +3 deg incidence, LE at X 0)
    dat = np.loadtxt(os.path.join(REPO, MI["airfoil_dat"]), skiprows=1)
    c = MI["wing"]["chord"]; a = math.radians(MI["wing"]["incidence_deg"])
    xw = dat[:, 0] * c; zw = dat[:, 1] * c
    lez = bb("LE")[4] + 0.5 * (bb("LE")[5] - bb("LE")[4])
    X = xw * math.cos(a) + zw * math.sin(a); Z = -xw * math.sin(a) + zw * math.cos(a) + lez
    ax.fill(X, Z, fc="#e6eef8", ec=FS.INK, lw=0.7, zorder=2)
    # booms, tail, motor, prop
    b = bb("BOOM-R"); ax.add_patch(Rectangle((b[0], b[4]), b[1] - b[0], b[5] - b[4], fc="#d9d9d9", ec=FS.INK, lw=0.5, zorder=1))
    for n in ("STAB-R", "FIN"):
        b = bb(n); ax.add_patch(Rectangle((b[0], b[4]), b[1] - b[0], max(b[5] - b[4], 3), fc="#e6eef8", ec=FS.INK, lw=0.5))
    b = bb("TAILBLOCK"); ax.add_patch(Rectangle((b[0], b[4] - 14), b[1] - b[0], b[5] - b[4] + 14, fc="#d8e6f3", ec=FS.INK, lw=0.5))
    b = bb("MOTOR"); ax.add_patch(Rectangle((b[0], b[4]), b[1] - b[0], b[5] - b[4], fc="#d9d9d9", ec=FS.INK, lw=0.5))
    b = bb("PROP-DISC"); ax.plot([b[0], b[0]], [b[4], b[5]], color=FS.INK2, lw=1.2)
    # bottle outline
    B = REL["bottle"]; prof = np.array(B["profile_outer"])
    xb = B["base_x"] + prof[:, 0]
    ax.plot(np.r_[xb, xb[::-1], xb[0]], np.r_[B["axis_z"] + prof[:, 1], B["axis_z"] - prof[::-1, 1], B["axis_z"] + prof[0, 1]],
            color=FS.C[0], lw=0.8, zorder=3)
    # masses
    items = R["items"]
    k = 0.55
    for i, it in enumerate(items):
        r = k * math.sqrt(it["mass_g"])
        col = FS.C[0] if it["item"].startswith("Water") else FS.C[1] if it["item"].endswith("structure") else FS.C[6]
        ax.add_patch(Circle((it["x"], it["z"]), r, fc=col, ec="white", lw=0.6, alpha=0.75, zorder=5))
    lab = {"Motor + collet + prop": (-215, 75), "Battery": (-120, 95), "Wing structure": (60, 95), "Wing servos": (200, 75),
           "Tail structure": (480, 75), "ESC": (-170, -140), "Pod structure": (40, -140), "Reservoir structure": (250, -140),
           "Receiver": (-70, -162), "Release servo": (140, -162), "Tail servos": (340, -162), "Water (1000 mL)": (400, -95)}
    for it in items:
        xt = lab.get(it["item"], (it["x"], it["z"] + 30))
        ax.annotate("%s %.0f g" % (it["item"], it["mass_g"]), xy=(it["x"], it["z"]), xytext=xt, fontsize=6, color=FS.INK,
                    ha="center", va="center", arrowprops=dict(arrowstyle="-", color=FS.INK2, lw=0.4), zorder=6)
    rg = R["range"]
    ax.plot([0, 0], [-120, 40], color=FS.INK2, lw=0.5, ls=":")
    ax.text(2, 42, "wing LE, X 0", fontsize=5.6, color=FS.INK2, va="bottom")
    ax.set_xlim(-260, 770)
    ax.set_ylim(-172, 140)
    ax.set_aspect("equal")
    ax.axis("off")
    ruler(f, R)
    ax.text(-258, 135, "Rev B side view: main masses (circle area ~ mass) and CG positions, X aft from the wing LE (mm)",
            fontsize=7.5, fontweight="bold", color=FS.INK, va="top")
    FS.save(f, os.path.join(HERE, "fig", "cg_side_view"))


if __name__ == "__main__":
    main()
