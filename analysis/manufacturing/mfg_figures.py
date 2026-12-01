"""Manufacturing figures: build process flow and build-schedule Gantt (drawing only; numbers from results.json).

    python analysis/manufacturing/mfg_figures.py  ->  fig/build_process_flow.(png|svg), fig/build_gantt.(png|svg)
"""
import json
import os
import sys

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "abstract", "style"))
import figstyle as FS  # noqa: E402

R = json.load(open(os.path.join(HERE, "results.json")))
FIG = os.path.join(HERE, "fig")
os.makedirs(FIG, exist_ok=True)


def box(ax, x, y, w, h, title, sub, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.004,rounding_size=0.012", fc=fc, ec=FS.INK, lw=0.7))
    ax.text(x + w / 2, y + h - 0.012, title, ha="center", va="top", fontsize=6.6, fontweight="bold", color=FS.INK)
    ax.text(x + w / 2, y + h - 0.06, sub, ha="center", va="top", fontsize=5.8, color=FS.INK2, linespacing=1.25)


def arrow(ax, p, q):
    ax.annotate("", xy=q, xytext=p, arrowprops=dict(arrowstyle="-|>", color=FS.INK, lw=0.7, shrinkA=0, shrinkB=0))


def flow():
    FS.apply()
    f, ax = plt.subplots(figsize=(FS.W_FULL, 3.6))
    L, P = R["laser"]["total"], R["prints"]["total"]
    w, h = 0.18, 0.25
    pod, wing, tail, mach, sysc = "#d8e6f3", "#fbe1d6", "#d6f0e6", "#eceae6", "#fbeec8"
    c1, c2, c3, c4, c5 = 0.0, 0.205, 0.41, 0.615, 0.82
    yt, ym, yb = 0.66, 0.36, 0.06
    B = {
        "laser": (c1, yt, "1 Laser cutting", "%d sheets, %d parts\n%.0f m cut, ≈ %.1f h (est.)\nQC: kerf test first,\nparts vs. cut list" % (L["sheets"], L["parts"], L["cut_m"], L["time_h_fast_nom_slow"][1]), mach),
        "print": (c1, yb, "1b 3-D printing", "%d pieces: %.1f kg PLA\njigs, %d g PETG parts\n≈ %.0f h printer time\nQC: pins fit jig base" % (P["pieces"], P["filament_PLA_g"] / 1000, P["filament_PETG_g"], P["print_h"]), mach),
        "lam": (c2, yt, "2 Lamination", "sides 2 × 1.5 crossed,\nformers 3-4 × 1.5, PVA\nunder weights overnight\nQC: flat, no dry spots", pod),
        "wing": (c2, ym, "4 Wing on cradles", "WC1-WC5: caps, ribs,\nfalse spar, D-box\nQC: twist < 0.5°,\nspan 990 ± 2 mm", wing),
        "tail": (c2, yb, "5 Tail", "fin + stab on TJ1/TJ2,\nbooms on J4 cradles\nQC: stab parallel to\nthe wing, fin square", tail),
        "pod": (c3, yt, "3 Pod on jig base", "pinned base, formers\nin slots, sides on tabs\nQC: square on J2,\nseat sanded with J5", pod),
        "cov": (c3, ym, "6 Covering, hinges", "film, skids; CA\nhinges after covering\nQC: no wrinkles,\nhinge pull test", wing),
        "res": (c4, yt, "8 Reservoir, release", "saddles, straps, outlet\nstack, door, pins\nQC: leak, tilt, pull\nand drain bench tests", sysc),
        "elec": (c4, ym, "7 Systems", "linkages, servos, motor,\nESC, receiver, release\nQC: throws, failsafe,\nprop direction", sysc),
        "chk": (c5, ym, "9 Checks", "CG X %.0f ± 4 (loaded),\nweigh, drop test,\nrange check,\npre-flight list" % R.get("_cg_target", 81), sysc),
    }
    for k, (x, y, t, s_, c) in B.items():
        box(ax, x, y, w, h, t, s_, c)

    def side_(k, where, fr=0.5):
        x, y = B[k][0], B[k][1]
        return {"r": (x + w, y + h * fr), "l": (x, y + h * fr), "t": (x + w * fr, y + h), "b": (x + w * fr, y)}[where]
    for p_, q_ in ((side_("laser", "r"), side_("lam", "l")), (side_("laser", "b", 0.5), side_("wing", "l", 0.75)),
                   (side_("print", "r", 0.6), side_("tail", "l")), (side_("print", "t", 0.5), side_("wing", "l", 0.3)),
                   (side_("lam", "r"), side_("pod", "l")), (side_("pod", "b", 0.5), side_("cov", "t", 0.5)),
                   (side_("wing", "r"), side_("cov", "l")), (side_("tail", "r"), side_("cov", "b", 0.3)),
                   (side_("pod", "r"), side_("res", "l")), (side_("cov", "r"), side_("elec", "l")),
                   (side_("elec", "r"), side_("chk", "l")), (side_("res", "r"), side_("chk", "t", 0.5))):
        arrow(ax, p_, q_)
    ax.text(0.0, 0.985, "Build process: laser-cut balsa kit on printed jigs (stages 1-9, quality check in every box)",
            fontsize=7.5, fontweight="bold", color=FS.INK, va="top")
    ax.text(c3, 0.2, "1b also feeds the J1-J5 pod jigs and the PETG parts\nto stages 3 and 8; the tail's laminated parts come\n"
            "from stage 2. Stages 2-5 run in parallel with 3-4 builders.", fontsize=5.8, color=FS.INK2, va="center")
    ax.set_xlim(0, 1.0); ax.set_ylim(0, 1.0); ax.axis("off")
    FS.save(f, os.path.join(FIG, "build_process_flow"))


def gantt():
    FS.apply()
    b = R["build"]; names = b["task_names"]
    stream = ["mach", "mach", "mach", "pod", "pod", "wing", "wing", "tail", "sys", "wing", "sys", "sys", "chk"]
    col = {"mach": FS.INK2, "pod": FS.C[0], "wing": FS.C[1], "tail": FS.C[2], "sys": FS.C[3], "chk": FS.C[4]}
    lab = {"mach": "shop / machine", "pod": "pod", "wing": "wing, covering", "tail": "tail", "sys": "systems, reservoir", "chk": "checks"}
    f, axs = plt.subplots(2, 1, figsize=(FS.W_FULL, 4.6), sharex=True, constrained_layout=True)
    for ax, n in zip(axs, (2, 4)):
        t = b["team%d" % n]
        for i, nm in enumerate(names):
            s, e = t["start_day"][i], t["end_day"][i]
            ax.barh(i, e - s, left=s, height=0.62, color=col[stream[i]], edgecolor="none")
        ax.set_yticks(range(len(names)))
        ax.set_yticklabels(names, fontsize=6.3)
        ax.invert_yaxis()
        ax.grid(axis="y", visible=False)
        ax.set_title("Team of %d: %d working days (4 h per person per day, est.)" % (n, t["calendar_days"]), loc="left",
                     fontsize=7.5)
    axs[1].set_xlabel("Working day")
    hs = [plt.Rectangle((0, 0), 1, 1, color=col[k]) for k in col]
    f.legend(hs, [lab[k] for k in col], fontsize=6.3, ncol=6, loc="outside lower center")
    FS.save(f, os.path.join(FIG, "build_gantt"))


if __name__ == "__main__":
    cg = json.load(open(os.path.join(REPO, "analysis", "cg", "results.json")))
    R["_cg_target"] = cg["check"]["mark_target_loaded"]
    flow()
    gantt()
    print("figures written")
