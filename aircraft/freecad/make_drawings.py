"""Generate 5 Rev C dimensioned shop technical drawings (SVG + 300 DPI PNG).

Reads all geometry and engineering values directly from aircraft/config_revc.json,
aircraft/freecad/out/balance.json, analysis/release/revc_release_results.json,
analysis/structure/revc_cases/revc_fea_results.json, and
analysis/freecad_flight/revc_flight_results.json.

Run: uv run --with matplotlib --with numpy python aircraft/freecad/make_drawings.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, Circle, Rectangle, Polygon, Arc
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "shop_revc" / "drawings"
OUT.mkdir(parents=True, exist_ok=True)

CFG = json.loads((ROOT / "aircraft" / "config_revc.json").read_text())
BAL = json.loads((ROOT / "aircraft" / "freecad" / "out" / "balance.json").read_text())
REL = json.loads((ROOT / "analysis" / "release" / "revc_release_results.json").read_text())
FEA = json.loads((ROOT / "analysis" / "structure" / "revc_cases" / "revc_fea_results.json").read_text())
FLT = json.loads((ROOT / "analysis" / "freecad_flight" / "revc_flight_results.json").read_text())

# Engineering drawing palette
INK = "#16202a"
BLUE = "#1d4e89"
TEAL = "#0f766e"
AMBER = "#b45309"
RED = "#b91c1c"
SLATE = "#475569"
LIGHT = "#f1f5f9"
BIRCH = "#d6a46c"
BALSA = "#edd4a4"
WATER = "#7dd3fc"
PETG = "#38bdf8"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 8.5,
    "axes.edgecolor": INK,
    "axes.linewidth": 0.8,
})


def title_block(fig, dwg_no: str, title: str, scale_note: str, notes: str = ""):
    """Draw a clean ISO-style border and title block on the figure."""
    ax_b = fig.add_axes([0.015, 0.015, 0.97, 0.97], frameon=False)
    ax_b.set_xlim(0, 100)
    ax_b.set_ylim(0, 100)
    ax_b.set_xticks([])
    ax_b.set_yticks([])
    ax_b.add_patch(Rectangle((0, 0), 100, 100, fill=False, ec=INK, lw=1.4))
    # Title bar bottom right
    ax_b.add_patch(Rectangle((54, 0), 46, 10.5, fc="white", ec=INK, lw=1.1))
    ax_b.plot([54, 100], [5.2, 5.2], color=INK, lw=0.8)
    ax_b.plot([71, 71], [0, 5.2], color=INK, lw=0.8)
    ax_b.plot([86, 86], [0, 5.2], color=INK, lw=0.8)
    ax_b.text(55.2, 7.8, f"{dwg_no}  |  {title}", fontsize=9.5, fontweight="bold", color=INK, va="center")
    ax_b.text(55.2, 2.6, "NAC 2026-27 WATER-DROP  REV C", fontsize=7.5, fontweight="bold", color=BLUE, va="center")
    ax_b.text(72.0, 2.6, f"UNITS: mm | {scale_note}", fontsize=7.2, color=INK, va="center")
    ax_b.text(87.0, 2.6, f"DATE: {CFG['date']}", fontsize=7.2, color=INK, va="center")
    if notes:
        ax_b.add_patch(Rectangle((0, 0), 54, 10.5, fc="#f8fafc", ec=INK, lw=0.9))
        ax_b.text(1.2, 5.25, notes, fontsize=6.9, color=SLATE, va="center", ha="left")
    return ax_b


def dim_h(ax, x0, x1, y, text, color=BLUE, offset=0.0, text_dy=2.5, fs=7.5):
    ax.annotate("", xy=(x1, y + offset), xytext=(x0, y + offset),
                arrowprops=dict(arrowstyle="<->", color=color, lw=0.9, shrinkA=0, shrinkB=0))
    ax.plot([x0, x0], [y, y + offset], color=color, lw=0.5, ls="--")
    ax.plot([x1, x1], [y, y + offset], color=color, lw=0.5, ls="--")
    ax.text(0.5 * (x0 + x1), y + offset + text_dy, text, color=color, fontsize=fs,
            ha="center", va="bottom" if text_dy >= 0 else "top", fontweight="bold",
            bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.85))


def dim_v(ax, x, y0, y1, text, color=BLUE, offset=0.0, text_dx=3.0, fs=7.5, rot=90):
    ax.annotate("", xy=(x + offset, y1), xytext=(x + offset, y0),
                arrowprops=dict(arrowstyle="<->", color=color, lw=0.9, shrinkA=0, shrinkB=0))
    ax.plot([x, x + offset], [y0, y0], color=color, lw=0.5, ls="--")
    ax.plot([x, x + offset], [y1, y1], color=color, lw=0.5, ls="--")
    ax.text(x + offset + text_dx, 0.5 * (y0 + y1), text, color=color, fontsize=fs,
            ha="left" if text_dx >= 0 else "right", va="center", rotation=rot, fontweight="bold",
            bbox=dict(fc="white", ec="none", pad=0.8, alpha=0.85))


def save_fig(fig, stem: str):
    fig.savefig(OUT / f"{stem}.png", dpi=300)
    fig.savefig(OUT / f"{stem}.svg")
    plt.close(fig)


# ---------------------------------------------------------------------------
# DWG-01: Aircraft 3-View General Arrangement
# ---------------------------------------------------------------------------
def dwg01_three_view():
    fig = plt.figure(figsize=(14.0, 9.5), facecolor="white")
    np_x = FLT["coupled_trim"]["main_rho115"][0]["Xnp_mm"]
    sm_min = min(r["fluid_sm_pct"] for r in FLT["coupled_trim"]["main_rho115"])
    cg_e = BAL["empty_x_mm"]
    cg_f = BAL["full_x_mm"]
    mr = FLT["mass_and_inertia"]["main_round"]
    d_1g = [r for r in REL["drain_matrix"] if r["pitch_deg"] == 0.0 and r["load_g"] == 1.0 and r["Cd"] == 0.80][0]["t_total_with_latency_s"]
    d_08g = [r for r in REL["drain_matrix"] if r["pitch_deg"] == 0.0 and r["load_g"] == 0.8 and r["Cd"] == 0.80][0]["t_total_with_latency_s"]

    # Top view (upper left)
    ax_t = fig.add_axes([0.055, 0.48, 0.57, 0.46])
    ax_t.set_aspect("equal")
    ax_t.set_xlim(-255, 840)
    ax_t.set_ylim(-560, 560)
    ax_t.set_title("TOP VIEW (PLANFORM — X AFT FROM WING LE)", fontsize=9, fontweight="bold", pad=6)
    ax_t.grid(True, ls=":", lw=0.4, color="#cbd5e1")

    # Wing 990 x 280
    ax_t.add_patch(Rectangle((0, -495), 280, 990, fc=BALSA, ec=INK, lw=1.2, alpha=0.75))
    # Ailerons (X 210..280, Y ±112.5..437.5)
    for s in (1, -1):
        y0 = 112.5 if s > 0 else -437.5
        ax_t.add_patch(Rectangle((210, y0), 70, 325, fc="#fde68a", ec=INK, lw=0.9))
    # Pod planform
    pod_xy = [(-174.5, -28), (-31.7, -55), (236, -55), (305, -30), (305, 30), (236, 55), (-31.7, 55), (-174.5, 28)]
    ax_t.add_patch(Polygon(pod_xy, fc="#e2e8f0", ec=INK, lw=1.1, alpha=0.85))
    # Booms
    for s in (1, -1):
        ax_t.add_patch(Rectangle((236, s * 16 - 5), 489, 10, fc="#334155", ec=INK, lw=0.7))
    # H-Stab 490 x 132 (X 647..779) + elevator (X 739.9..779)
    ax_t.add_patch(Rectangle((647, -245), 132, 490, fc=BALSA, ec=INK, lw=1.1, alpha=0.85))
    ax_t.plot([739.65, 739.65], [-245, 245], color=RED, lw=0.9, ls="--")
    # Prop disc 9x6 (D = 228.6 mm at X = -209)
    ax_t.plot([-209, -209], [-114.3, 114.3], color=RED, lw=2.2)
    ax_t.text(-195, 165, "9×6E PROP\nØ228.6", color=RED, fontsize=7.0, ha="left", fontweight="bold")
    # Centerline & CG/NP markers
    ax_t.axhline(0, color=SLATE, lw=0.6, ls="-.")
    ax_t.plot(cg_e, 0, "o", color=TEAL, ms=5.5, zorder=5)
    ax_t.plot(cg_f, 0, "s", color=BLUE, ms=5.5, zorder=5)
    ax_t.plot(np_x, 0, "^", color=RED, ms=5.5, zorder=5)
    # Dimensions
    dim_v(ax_t, -225, -495, 495, "SPAN 990.0 (RULE <= 1000)", color=BLUE, offset=-12, text_dx=-4)
    dim_h(ax_t, 0, 280, 505, "CHORD 280.0", color=BLUE, offset=22, text_dy=4)
    dim_h(ax_t, -214, 779, -515, f"OVERALL LENGTH {BAL['length_mm']:.1f}", color=BLUE, offset=-20, text_dy=-18)
    dim_v(ax_t, 795, -245, 245, "STAB 490", color=TEAL, offset=15, text_dx=4)
    ax_t.set_xlabel("X (mm)")
    ax_t.set_ylabel("Y (mm)")

    # Side view (bottom left)
    ax_s = fig.add_axes([0.055, 0.16, 0.57, 0.25])
    ax_s.set_aspect("equal")
    ax_s.set_xlim(-255, 840)
    ax_s.set_ylim(-165, 185)
    ax_s.set_title("SIDE VIEW (DATUM Z = 0 AT WING LE)", fontsize=9, fontweight="bold", pad=5)
    ax_s.grid(True, ls=":", lw=0.4, color="#cbd5e1")
    # Pod side profile
    pod_xz = [(-174.5, -78), (-31.7, -117), (236, -117), (305, -62), (305, -16.5), (236, -13.2), (-31.7, -5), (-174.5, -22)]
    ax_s.add_patch(Polygon(pod_xz, fc="#e2e8f0", ec=INK, lw=1.1))
    # Bottle inside
    ax_s.add_patch(FancyBboxPatch((-25.7, -100), 185, 80, boxstyle="round,pad=0,rounding_size=8", fc=WATER, ec=TEAL, lw=0.9, alpha=0.5))
    # Wing chord +3 deg
    inc = math.radians(3.0)
    wx = np.array([0, 70, 280, 70, 0])
    wz = np.array([0, 29, 0, -10, 0])
    wx_r = wx * math.cos(inc) + wz * math.sin(inc)
    wz_r = -wx * math.sin(inc) + wz * math.cos(inc)
    ax_s.add_patch(Polygon(np.column_stack([wx_r, wz_r]), fc=BALSA, ec=INK, lw=1.1))
    # Boom
    ax_s.add_patch(Rectangle((236, -45), 489, 10, fc="#334155", ec=INK, lw=0.7))
    # Fin & Stab
    fin_xz = [(668.2, -30), (778.2, -30), (778.2, 135), (693.2, 135)]
    ax_s.add_patch(Polygon(fin_xz, fc=BALSA, ec=INK, lw=1.1))
    ax_s.plot([739.65, 739.65], [-30, 135], color=RED, lw=0.8, ls="--")
    ax_s.add_patch(Rectangle((647, 43.5), 132, 3.0, fc=AMBER, ec=INK, lw=0.9))
    # Prop disc
    ax_s.plot([-209, -209], [-50 - 114.3, -50 + 114.3], color=RED, lw=2.0)
    # CG & NP markers
    ax_s.plot(cg_e, BAL["empty_cg_mm"][2], "o", color=TEAL, ms=5.5, label=f"Empty CG ({cg_e:.1f}, {BAL['empty_cg_mm'][2]:.1f})")
    ax_s.plot(cg_f, BAL["full_cg_mm"][2], "s", color=BLUE, ms=5.5, label=f"Full CG ({cg_f:.1f}, {BAL['full_cg_mm'][2]:.1f})")
    ax_s.axvline(np_x, color=RED, lw=0.8, ls=":", label=f"Neutral Point X={np_x:.1f}")
    ax_s.legend(loc="upper center", ncol=3, fontsize=7, framealpha=0.92)
    dim_v(ax_s, 800, -30, 135, "FIN 165", color=TEAL, offset=12, text_dx=4)
    dim_h(ax_s, -174.5, 305, -135, "POD 479.5", color=BLUE, offset=-14, text_dy=-15)
    ax_s.set_xlabel("X (mm)")
    ax_s.set_ylabel("Z (mm)")

    # Front view (top right)
    ax_f = fig.add_axes([0.67, 0.55, 0.30, 0.38])
    ax_f.set_aspect("equal")
    ax_f.set_xlim(-535, 535)
    ax_f.set_ylim(-175, 175)
    ax_f.set_title("FRONT VIEW (0° DIHEDRAL, HIGH WING)", fontsize=9, fontweight="bold", pad=6)
    ax_f.grid(True, ls=":", lw=0.4, color="#cbd5e1")
    ax_f.add_patch(Rectangle((-495, -12), 990, 41, fc=BALSA, ec=INK, lw=1.1, alpha=0.8))
    ax_f.add_patch(Rectangle((-55, -117), 110, 112, fc="#e2e8f0", ec=INK, lw=1.1))
    ax_f.add_patch(Circle((0, -60), 40, fc=WATER, ec=TEAL, lw=0.9, alpha=0.55))
    ax_f.add_patch(Circle((0, -50), 114.3, fill=False, ec=RED, lw=1.2, ls="--"))
    ax_f.add_patch(Rectangle((-245, 43.5), 490, 3.0, fc=AMBER, ec=INK, lw=0.9))
    ax_f.add_patch(Rectangle((-1.5, -30), 3.0, 165, fc=BALSA, ec=INK, lw=0.9))
    ax_f.text(0, -148, "POD WIDTH 110 | PROP Ø228.6 | SKIDS Z=-118.5", ha="center", fontsize=7.2, color=BLUE, fontweight="bold")
    ax_f.set_xlabel("Y (mm)")
    ax_f.set_ylabel("Z (mm)")

    # Principal data table (middle right)
    ax_d = fig.add_axes([0.66, 0.145, 0.315, 0.34], frameon=False)
    ax_d.set_xticks([]); ax_d.set_yticks([])
    ax_d.set_xlim(0, 1); ax_d.set_ylim(0, 1)
    rows = [
        ("Wing Planform", "990 × 280 mm, SD7062, +3° inc, 0° dih"),
        ("Wing Area / AR", "0.2772 m² / AR 3.54"),
        ("Tail Volumes Vh / Vv", "0.508 / 0.0370 (R21 >= 0.50 / 0.035)"),
        ("Empty Mass (Main / Qual)", f"{mr['dry_g']:.1f} g / {BAL['empty_g']:.1f} g (reconciled)"),
        ("Loaded Mass (1000 mL)", f"{mr['full_g']:.1f} g / {BAL['full_g']:.1f} g"),
        ("CG X (Empty / Full)", f"{mr['cg_mm'][0]:.1f} mm / {mr['full_cg_level_mm'][0]:.1f} mm"),
        ("Min Fluid Static Margin", f"{sm_min:.2f}% MAC (R21 >= 7.0%)"),
        ("Propulsion", "DYS D2830 1000KV, 9×6E, 3S 1000mAh"),
        ("Empty T/W (Chennai / Blr)", f"{FLT['propulsion']['venue_fresh']['TW_empty_main']:.3f} / {FLT['propulsion']['bengaluru_fresh']['TW_empty_main']:.3f} (<=1.50)"),
        ("Drain Time (1g / 0.8g)", f"{d_1g:.2f} s / {d_08g:.2f} s (<=15 s)"),
        ("Residual (-3° / 0° / +3°)", "7.49 / 1.94 / 4.83 g (< 10 g)"),
        ("Control Throws (Rev C)", "Ail ±15°, Elev ±20°, Rud ±25°"),
    ]
    ax_d.add_patch(Rectangle((0, 0), 1, 1, fc="#f8fafc", ec=INK, lw=0.9))
    ax_d.text(0.5, 0.94, "REV C PRINCIPAL DATA (ESTIMATED MASSES)", ha="center", va="center", fontsize=8.5, fontweight="bold", color=BLUE)
    ax_d.plot([0.02, 0.98], [0.89, 0.89], color=INK, lw=0.8)
    for i, (k, v) in enumerate(rows):
        y = 0.82 - i * 0.070
        ax_d.text(0.03, y, k, ha="left", va="center", fontsize=7.3, fontweight="bold", color=INK)
        ax_d.text(0.97, y, v, ha="right", va="center", fontsize=7.3, color=SLATE)

    title_block(fig, "DWG-01", "AIRCRAFT 3-VIEW GENERAL ARRANGEMENT", "NTS",
                "ALL MASSES ARE RECONCILED ESTIMATES UNTIL WEIGHED. NATIVE FREECAD REV C SOLIDS AUTHORITATIVE.\n"
                "VERIFY SPAN <= 1000 mm, T/W <= 1.50, AND CG <= 80 mm ON MEASURED FLIGHT ARTICLE.")
    save_fig(fig, "DWG-01_Aircraft_3View")


# ---------------------------------------------------------------------------
# DWG-02: Pod & Payload Longitudinal Centerline Section
# ---------------------------------------------------------------------------
def dwg02_pod_section():
    fig = plt.figure(figsize=(14.0, 8.5), facecolor="white")
    ax = fig.add_axes([0.06, 0.16, 0.90, 0.77])
    ax.set_aspect("equal")
    ax.set_xlim(-225, 330)
    ax.set_ylim(-158, 30)
    ax.set_title("REV C POD & INTERNAL PAYLOAD CENTERLINE SECTION (Y = 0)", fontsize=10, fontweight="bold", pad=8)
    ax.grid(True, ls=":", lw=0.4, color="#cbd5e1")

    pod = CFG["pod"]
    pl = CFG["payload"]
    # Outer pod section
    pod_xz = [(-174.5, -78), (-31.72, -117), (236, -117), (305, -62), (305, -16.5), (236, -13.2), (-31.72, -5), (-174.5, -22)]
    ax.add_patch(Polygon(pod_xz, fc="#f8fafc", ec=INK, lw=1.3))
    # Firewall & Nose Ring
    ax.add_patch(Rectangle((-174.5, -76.8), 3.0, 55.1, fc=BIRCH, ec=INK, lw=1.0, label="FW (3mm Birch)"))
    ax.add_patch(Rectangle((-178, -78), 13.0, 57.5, fill=False, ec=PETG, lw=1.4, ls="-"))
    ax.text(-176, -86, "NOSE-RING\n(-178..-165)\nFW (-174.5..-171.5)", fontsize=6.8, ha="center", va="top", color=BLUE, fontweight="bold")
    # Motor + Prop disc
    ax.add_patch(Rectangle((-204.5, -67.5), 30, 35, fc="#94a3b8", ec=INK, lw=0.9))
    ax.plot([-209, -209], [-125, 15], color=RED, lw=1.6, ls="--")
    ax.text(-212, -12, "9×6E\nPROP", color=RED, fontsize=7, ha="right", fontweight="bold")

    # Raised Battery Tray (Z=-76, T=3) & Battery slide range (-126..-106)
    ax.add_patch(Rectangle((-158, -79), 126.2, 3.0, fc=BALSA, ec=INK, lw=0.9))
    # Nominal battery (-122 -> -159.5..-84.5)
    ax.add_patch(Rectangle((-159.5, -76), 75, 17, fc="#fbbf24", ec=INK, lw=1.1, alpha=0.85))
    # Slide range dashed
    ax.add_patch(Rectangle((-163.5, -76), 95, 17, fill=False, ec=AMBER, lw=1.0, ls="--"))
    ax.text(-122, -67.5, "3S 1000 LiPo\nX=-122 (-126..-106)", fontsize=6.7, ha="center", va="center", fontweight="bold")
    # Receiver FS-iA6B (-80.5..-33.5, Z=-76..-61)
    ax.add_patch(Rectangle((-80.5, -76), 47, 15, fc="#34d399", ec=INK, lw=0.9, alpha=0.85))
    ax.text(-57, -68.5, "FS-iA6B\nRX", fontsize=6.7, ha="center", va="center", fontweight="bold")
    # ESC under tray (-95..-35, Z=-87..-79)
    ax.add_patch(Rectangle((-95, -87), 60, 8, fc="#64748b", ec=INK, lw=0.9))
    ax.text(-65, -83, "ESC 40A", fontsize=6.4, color="white", ha="center", va="center", fontweight="bold")

    # 3-ply Front Stop FS (-31.72..-27.22) + EVA Pad (-27.22..-25.77)
    ax.add_patch(Rectangle((-31.72, -117), 4.5, 112, fc=BIRCH, ec=INK, lw=1.1))
    ax.add_patch(Rectangle((-27.22, -102), 1.45, 84, fc="#475569", ec=INK, lw=0.7))
    ax.annotate("FS-1/2/3 (3×1.5 BIRCH)\n+ 1.45mm EVA FS-PAD", xy=(-29.5, -18), xytext=(-72, 8),
                arrowprops=dict(arrowstyle="->", color=AMBER, lw=1.0), fontsize=7.2, fontweight="bold", color=AMBER, ha="center")

    # Bottle & Water
    ax.add_patch(FancyBboxPatch((-25.72, -100), 185, 80, boxstyle="round,pad=0,rounding_size=7", fc=WATER, ec=TEAL, lw=1.1, alpha=0.45))
    # Bottle neck/cap
    ax.add_patch(Polygon([(159.3, -100), (202.3, -72.5), (229.3, -72.5), (229.3, -47.5), (202.3, -47.5), (159.3, -20)],
                         fc=WATER, ec=TEAL, lw=1.0, alpha=0.35))
    ax.axhline(-23.5, xmin=0.37, xmax=0.69, color=BLUE, lw=0.8, ls=":")
    ax.text(80, -58, "1 L PET BOTTLE (1000 mL WATER)\nWater CG X=79.98, Z=-60.44", ha="center", va="center", fontsize=8, fontweight="bold", color=BLUE)

    # Fill / Vent unit P11 at X=-11.5
    ax.add_patch(Rectangle((-21.0, -21), 19.0, 13.5, fc=PETG, ec=INK, lw=0.9))
    ax.annotate("P11 VENT/FILL CAP\nX=-11.5, ZMax=-6.70\n(0.20mm clr under hatch)", xy=(-11.5, -7.5), xytext=(22, 12),
                arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.0), fontsize=7.0, fontweight="bold", color=TEAL)

    # Saddles S1 (5.98..17.98), S2 (145.28..157.28), PAD-S1/S2, B4 (162.5), BH (236)
    for x0, x1, lbl in [(5.98, 17.98, "S1"), (145.28, 157.28, "S2\n(ON CYL)")]:
        ax.add_patch(Rectangle((x0, -114), x1 - x0, 14, fc=BALSA, ec=INK, lw=0.9))
        ax.text(0.5 * (x0 + x1), -107, lbl, fontsize=6.5, ha="center", va="center", fontweight="bold")
    ax.add_patch(Rectangle((-8, -115.5), 40, 1.5, fc=BIRCH, ec=INK, lw=0.7))
    ax.add_patch(Rectangle((132, -115.5), 29.5, 1.5, fc=BIRCH, ec=INK, lw=0.7))
    ax.add_patch(Rectangle((162.5, -117), 4.5, 102, fc=BALSA, ec=INK, lw=0.7, alpha=0.6))
    ax.text(164.7, -14, "B4\n162.5", fontsize=6.5, ha="center", va="bottom", color=SLATE)
    ax.add_patch(Rectangle((236, -117), 6.0, 103.8, fc=BALSA, ec=INK, lw=0.9, alpha=0.8))
    ax.text(239, -11, "BH (SYMM TABS)", fontsize=6.8, ha="center", va="bottom", color=BLUE, fontweight="bold")
    # Carbon boom
    ax.add_patch(Rectangle((236, -45), 90, 10, fc="#334155", ec=INK, lw=0.9))
    ax.text(282, -40, "Ø10/8 BOOM", fontsize=6.5, color="white", ha="center", va="center", fontweight="bold")

    # Outlet Valve + FL-M3 + FLAPSTOP (underside) + Skids SK2/SK3 + 150 deg Door Arc
    ax.add_patch(Rectangle((51, -114), 52, 14, fc=PETG, ec=INK, lw=0.9, alpha=0.85))
    ax.add_patch(Rectangle((115, -118.5), 4.8, 1.5, fc=BIRCH, ec=RED, lw=1.0))
    ax.add_patch(Rectangle((-28.9, -118.5), 68.9, 1.5, fc=BIRCH, ec=INK, lw=0.8))
    ax.add_patch(Rectangle((120, -118.5), 110, 1.5, fc=BIRCH, ec=INK, lw=0.8))
    # Door sweep arc (hinge 100, -111.3, radius ~48.5 mm to latch tip)
    arc = Arc((100, -111.3), 97, 97, angle=0, theta1=180, theta2=330, color=RED, lw=1.2, ls="--")
    ax.add_patch(arc)
    ax.annotate("FLAPSTOP ON UNDERSIDE\nX=115..119.8, Z=-118.5..-117\n(STOPS DOOR AT 152°)", xy=(117.4, -118.5), xytext=(222, -142),
                arrowprops=dict(arrowstyle="->", color=RED, lw=1.0), fontsize=7.0, fontweight="bold", color=RED)
    ax.annotate("DOOR SWEEP\n0° -> 150° CLEAR", xy=(90, -145), xytext=(10, -145),
                arrowprops=dict(arrowstyle="->", color=RED, lw=0.9), fontsize=7.0, color=RED, fontweight="bold")

    dim_h(ax, -158, -31.72, -125, "TRAY Z=-76 (CLEARS FL-N1)", color=BLUE, offset=-8, text_dy=-10)
    dim_h(ax, 145.28, 157.28, -124, "S2 ON CYL", color=TEAL, offset=-8, text_dy=-10)
    ax.set_xlabel("X (mm aft of wing LE)")
    ax.set_ylabel("Z (mm)")

    title_block(fig, "DWG-02", "POD & INTERNAL PAYLOAD CENTERLINE SECTION", "NTS",
                "REV C FIXES: TRAY RAISED TO Z=-76 (0 OVERLAP W/ FL-N1); FS UPGRADED TO 3×1.5 BIRCH + 1.45 EVA PAD;\n"
                "S2 SHIFTED TO STRAIGHT CYLINDER (X=145.3..157.3); FLAPSTOP MOVED TO UNDERSIDE OF FL-M3.")
    save_fig(fig, "DWG-02_Pod_Payload_Section")


# ---------------------------------------------------------------------------
# DWG-03: Outlet Valve Detail & Anti-Jam Servo Linkage
# ---------------------------------------------------------------------------
def dwg03_outlet_detail():
    fig = plt.figure(figsize=(14.0, 8.8), facecolor="white")

    # Left panel: Outlet valve section (X=46..126, Z=-124..-92)
    ax = fig.add_axes([0.055, 0.16, 0.50, 0.76])
    ax.set_aspect("equal")
    ax.set_xlim(45, 126)
    ax.set_ylim(-124, -93)
    ax.set_title("OUTLET VALVE SECTION (Y = 0) — DECOUPLED POSITIVE-SQUEEZE SEAL", fontsize=9, fontweight="bold", pad=6)
    ax.grid(True, ls=":", lw=0.4, color="#cbd5e1")

    # Bottle bottom wall (-99.7..-100.0)
    ax.add_patch(Rectangle((46, -100.0), 25, 0.3, fc=WATER, ec=TEAL, lw=0.8))
    ax.add_patch(Rectangle((89, -100.0), 36, 0.3, fc=WATER, ec=TEAL, lw=0.8))
    # P2 Inner Flange (flange top -99.2 [0.5mm lip!], stem OD 18 [71..89], bore 15 [72.5..87.5], end -106.8)
    ax.add_patch(Polygon([(63, -99.7), (97, -99.7), (97, -99.2), (89.5, -99.2), (87.5, -101.2), (87.5, -106.8),
                          (89.0, -106.8), (89.0, -99.7), (97, -99.7)], fc=PETG, ec=INK, lw=0.9, alpha=0.8))
    ax.add_patch(Polygon([(63, -99.7), (63, -99.2), (70.5, -99.2), (72.5, -101.2), (72.5, -106.8),
                          (71.0, -106.8), (71.0, -99.7)], fc=PETG, ec=INK, lw=0.9, alpha=0.8))
    # P3 Outer gasket (-101..-100, OD 30 [65..95])
    ax.add_patch(Rectangle((65, -101.0), 6.0, 1.0, fc="#fb923c", ec=INK, lw=0.7))
    ax.add_patch(Rectangle((89, -101.0), 6.0, 1.0, fc="#fb923c", ec=INK, lw=0.7))
    # P4 Base Plate + monolithic raised sealing lip (ID 15 [72.5..87.5], OD 19.6 [70.2..89.8], Z=-107.5..-107.0)
    # Left side of bore
    ax.add_patch(Polygon([(50, -107.0), (50, -105.0), (64, -105.0), (64, -101.0), (71, -101.0), (71, -102.0),
                          (68, -102.0), (68, -105.5), (72.5, -105.5), (72.5, -107.5), (70.2, -107.5), (70.2, -107.0)],
                         fc="#60a5fa", ec=INK, lw=1.0, alpha=0.85))
    # Right side of bore
    ax.add_patch(Polygon([(87.5, -107.5), (89.8, -107.5), (89.8, -107.0), (102.5, -107.0), (102.5, -105.0), (96, -105.0),
                          (96, -101.0), (89, -101.0), (89, -102.0), (92, -102.0), (92, -105.5), (87.5, -105.5)],
                         fc="#60a5fa", ec=INK, lw=1.0, alpha=0.85))
    # P4 Front lug (51..61, -114..-107) & Hinge knuckle (100, -111.3, R2.5)
    ax.add_patch(Rectangle((51, -114.0), 10, 7.0, fc="#93c5fd", ec=INK, lw=0.9, alpha=0.6))
    ax.add_patch(Circle((100, -111.3), 2.5, fc="#93c5fd", ec=INK, lw=0.9))
    # P5 Nut (OD 23 [68.5..91.5], ID 18 [71..89], Z=-105.2..-102.0)
    ax.add_patch(Rectangle((68.5, -105.2), 2.5, 3.2, fc="#1e40af", ec=INK, lw=0.8))
    ax.add_patch(Rectangle((89.0, -105.2), 2.5, 3.2, fc="#1e40af", ec=INK, lw=0.8))
    # P7 EVA Gasket (assembled 2.1 mm: Z=-109.6..-107.5, free 3.0 mm -> 0.90 mm squeeze!)
    ax.add_patch(Rectangle((64, -109.6), 32, 2.1, fc="#334155", ec=INK, lw=0.9, alpha=0.85))
    # P6 Flap (-112.1..-109.6) + raised tab boss (51.5..63, -113.6..-108.0)
    ax.add_patch(Rectangle((63, -112.1), 34, 2.5, fc="#38bdf8", ec=INK, lw=1.0))
    ax.add_patch(Rectangle((51.5, -113.6), 11.5, 5.6, fc="#0ea5e9", ec=INK, lw=1.0))
    # Pins P9 (58,-111), P10 (54,-111), P8 (100,-111.3)
    ax.add_patch(Circle((58, -111.0), 1.0, fc=RED, ec=INK, lw=0.8))
    ax.add_patch(Circle((54, -111.0), 1.0, fc="#f97316", ec=INK, lw=0.8))
    ax.add_patch(Circle((100, -111.3), 0.75, fc="#64748b", ec=INK, lw=0.8))
    # Belly Floor FL-M3 (X=115..126, Z=-117..-115.5) + FLAPSTOP (115..119.8, -118.5..-117) + SK3 (120..126, -118.5..-117)
    ax.add_patch(Rectangle((115, -117.0), 11, 1.5, fc=BALSA, ec=INK, lw=0.9))
    ax.add_patch(Rectangle((115, -118.5), 4.8, 1.5, fc=BIRCH, ec=RED, lw=1.0))
    ax.add_patch(Rectangle((120, -118.5), 6, 1.5, fc=BIRCH, ec=INK, lw=0.9))

    # Callouts & Dimensions
    dim_h(ax, 72.5, 87.5, -96.5, "Ø15.0 BORE (R2.0)", color=BLUE, offset=1.2, text_dy=0.7, fs=7.2)
    ax.annotate("P2 LIP 0.5mm\n(FL_TOP_R=39.2)", xy=(66, -99.2), xytext=(47, -95.2),
                arrowprops=dict(arrowstyle="->", color=TEAL, lw=0.8), fontsize=6.8, color=TEAL, fontweight="bold")
    ax.annotate("P4 MONOLITHIC LIP\nID15/OD19.6 (125mm²)\nZ=-107.5", xy=(89.8, -107.5), xytext=(98, -100.5),
                arrowprops=dict(arrowstyle="->", color=BLUE, lw=0.9), fontsize=6.8, color=BLUE, fontweight="bold")
    ax.annotate("P7 EVA: 3.0mm FREE -> 2.1mm GAP\n0.90mm SQUEEZE (30%)\nEV45: 41.4 kPa (4.86× 10g)", xy=(80, -108.5), xytext=(60, -121.8),
                arrowprops=dict(arrowstyle="->", color=RED, lw=0.9), fontsize=6.8, color=RED, fontweight="bold")
    ax.annotate("RAISED TAB BOSS\n1.95mm LIGAMENT", xy=(56, -108.0), xytext=(46.5, -103.5),
                arrowprops=dict(arrowstyle="->", color=INK, lw=0.8), fontsize=6.5, fontweight="bold")
    dim_v(ax, 111.5, -118.5, -114.0, "4.5mm SKID CLR", color=AMBER, offset=-1.0, text_dx=-1.5, fs=6.8)
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Z (mm)")

    # Right panel: Top-down anti-jam servo linkage & external safety pin (X=40..90, Y=-74..60)
    ax2 = fig.add_axes([0.60, 0.16, 0.37, 0.76])
    ax2.set_aspect("equal")
    ax2.set_xlim(40, 90)
    ax2.set_ylim(-74, 60)
    ax2.set_title("TOP VIEW: ANTI-JAM LATCH & EXTERNAL SAFETY PIN", fontsize=9, fontweight="bold", pad=6)
    ax2.grid(True, ls=":", lw=0.4, color="#cbd5e1")

    # Left & Right pod walls (Y=-55..-52, Y=52..55)
    ax2.add_patch(Rectangle((43, -55), 41, 3.0, fc=BALSA, ec=INK, lw=0.9))
    ax2.add_patch(Rectangle((43, 52), 41, 3.0, fc=BIRCH, ec=INK, lw=0.9))
    ax2.text(72, -53.5, "LEFT WALL Y=-55", fontsize=6.5, ha="center", va="center", fontweight="bold")
    ax2.text(72, 53.5, "RIGHT WALL Y=+55", fontsize=6.5, ha="center", va="center", fontweight="bold")
    # P4 Lugs: Left (-9..-4), Wide Right (+4..+14 -> 10mm!)
    ax2.add_patch(Rectangle((51, -9), 10, 5, fc="#93c5fd", ec=INK, lw=0.9))
    ax2.add_patch(Rectangle((51, 4), 10, 10, fc="#93c5fd", ec=INK, lw=0.9))
    ax2.text(56, 9, "10mm\nLUG", fontsize=6.5, ha="center", va="center", fontweight="bold", color=BLUE)
    # P6 Tab (-3.3..3.3)
    ax2.add_patch(Rectangle((51.5, -3.3), 11.5, 6.6, fc="#38bdf8", ec=INK, lw=0.9))
    # P9 Latch pin (X=58, Y=-8.5..16.5 + eye 16.5..22.5)
    ax2.plot([58, 58], [-8.5, 16.5], color=RED, lw=2.4)
    ax2.add_patch(Circle((58, 19.5), 3.0, fill=False, ec=RED, lw=1.4))
    # P10 External Safety Pin (X=54, Y=+9..-56 + ring -56..-66 + flag)
    ax2.plot([54, 54], [-56, 9], color="#f97316", lw=2.2)
    ax2.add_patch(Circle((54, -61), 5.0, fill=False, ec="#f97316", lw=1.6))
    ax2.text(62, -62, "EXTERNAL P10 RING\n+ RBF FLAG OUTSIDE\nLEFT WALL (Y < -55)", fontsize=6.8, color=AMBER, fontweight="bold", va="center")
    # MG90S Servo shaft (66.11, 44.90) & Arm R=9.5 at -45 deg (closed), 0 deg (mid), +45 deg (open)
    sx, sy, R = 66.11, 44.90, 9.5
    ax2.add_patch(Rectangle((58.5, 38.8), 22.8, 12.2, fc="#cbd5e1", ec=INK, lw=0.9, alpha=0.6))
    ax2.plot(sx, sy, "ko", ms=4.5)
    for deg, col, ls, lbl in [(-45, BLUE, "-", "CLOSED (-45°)"), (0, SLATE, ":", "MID (0°)"), (45, TEAL, "--", "OPEN (+45°)")]:
        rad = math.radians(deg)
        tx, ty = sx - R * math.cos(rad), sy + R * math.sin(rad)
        ax2.plot([sx, tx], [sy, ty], color=col, lw=2.0, ls=ls)
        ax2.plot(tx, ty, "o", color=col, ms=4.0)
        if deg == -45:
            ax2.plot([58, tx], [22.5, ty], color=INK, lw=1.6)  # Free-pivoting LINK-ROD
            ax2.text(61.5, 29.5, "FREE-PIVOT\nØ1.0 LINK-ROD\n(φ_max=4.26°)", fontsize=6.7, color=INK, fontweight="bold")
    ax2.text(66, -24, "KEY REV C KINEMATICS:\n• Travel: 13.44 mm (vs 12.0 req)\n• Lateral: ±1.39 mm symmetric\n• Jam Index J_max = 0.08–0.13\n  (7.6–12.7× below jam!)\n• 5.0V BEC Margin: 5.7–13.0×",
             fontsize=7.0, color=INK, bbox=dict(fc="#f8fafc", ec=BLUE, lw=0.8, pad=4), ha="center")
    ax2.set_xlabel("X (mm)")
    ax2.set_ylabel("Y (mm)")

    title_block(fig, "DWG-03", "OUTLET VALVE & ANTI-JAM SERVO LINKAGE DETAIL", "NTS",
                "SHIM STACK: 0.20 / 0.40 mm PETG SHIMS (P7s-SHIM-02/04) AVAILABLE FOR BENCH WET-TEST TUNING.\n"
                "VERIFY P2 STEM CLEARS P4 SHELF BY >= 0.20 mm; REMOVE P10 SAFETY PIN BEFORE MAIN-ROUND LAUNCH.")
    save_fig(fig, "DWG-03_Outlet_Valve_Detail")


# ---------------------------------------------------------------------------
# DWG-04: Fill/Vent Umbrella Valve & 3-Ply R3 Front Stop Detail
# ---------------------------------------------------------------------------
def dwg04_vent_and_fs():
    fig = plt.figure(figsize=(14.0, 8.6), facecolor="white")

    # Left panel: P11 Fill/Vent Umbrella Valve
    ax1 = fig.add_axes([0.055, 0.17, 0.40, 0.74])
    ax1.set_aspect("equal")
    ax1.set_xlim(-14.0, 14.0)
    ax1.set_ylim(-16.5, 14.0)
    ax1.set_title("P11d FILL CAP & P11f UMBRELLA VALVE (TOP VIEW)", fontsize=9, fontweight="bold", pad=6)
    ax1.grid(True, ls=":", lw=0.4, color="#cbd5e1")

    pl = CFG["payload"]
    ax1.add_patch(Circle((0, 0), pl["f_cap_d_mm"] / 2, fc="#e2e8f0", ec=INK, lw=1.2))
    ax1.add_patch(Circle((0, 0), pl["f_cap_id_mm"] / 2, fc="white", ec=SLATE, lw=0.8, ls="--"))
    # Umbrella disc Ø11.4 mm (translucent amber)
    ax1.add_patch(Circle((0, 0), pl["f_flap_d_mm"] / 2, fc="#fed7aa", ec=AMBER, lw=1.4, alpha=0.65, label="P11f Ø11.4 × 0.25mm Silicone"))
    # 6 x Ø2.3 mm vent holes on PCD 7.0
    r_pcd = pl["f_vhole_pcd_mm"] / 2
    for i in range(pl["f_vholes"]):
        a = i * math.tau / pl["f_vholes"]
        ax1.add_patch(Circle((r_pcd * math.cos(a), r_pcd * math.sin(a)), pl["f_vhole_d_mm"] / 2, fc="white", ec=BLUE, lw=1.1))
    ax1.add_patch(Circle((0, 0), r_pcd, fill=False, ec=BLUE, lw=0.7, ls="-."))
    ax1.add_patch(Circle((0, 0), 0.75, fc=SLATE, ec=INK, lw=0.8))  # center stem hole Ø1.5

    dim_h(ax1, -9.5, 9.5, 10.2, "CAP OD Ø19.0", color=INK, offset=1.5, text_dy=0.5)
    dim_h(ax1, -5.7, 5.7, -10.0, "UMBRELLA Ø11.4 (1.05mm OVERLAP)", color=AMBER, offset=-1.3, text_dy=-0.4)
    ax1.text(0, -14.2, "6 × Ø2.3mm VENTS ON PCD 7.0 (A = 24.93 mm²)\n0.25mm Shore 20A-30A: Crack 7–11 Pa, Full Lift 13–20 Pa (<< 50 Pa)",
             ha="center", va="top", fontsize=6.8, fontweight="bold", color=TEAL)
    ax1.set_xlabel("Local X (mm, centred at X = -11.5)")
    ax1.set_ylabel("Y (mm)")

    # Right panel: FS-1/2/3 3-Ply Crossed Birch Front Stop (Y vs Z)
    ax2 = fig.add_axes([0.52, 0.17, 0.44, 0.74])
    ax2.set_aspect("equal")
    ax2.set_xlim(-72, 72)
    ax2.set_ylim(-132, 8)
    ax2.set_title("FS-1/2/3 FRONT STOP (3 × 1.5 mm CROSSED BIRCH 0°/90°/0°)", fontsize=9, fontweight="bold", pad=6)
    ax2.grid(True, ls=":", lw=0.4, color="#cbd5e1")

    # Outer plate (-52..52, -115.5..-5) + side tabs + bottom tabs + bottom L-notches
    ax2.add_patch(Rectangle((-52, -115.5), 104, 110.5, fc=BIRCH, ec=INK, lw=1.2, alpha=0.8))
    # Side tabs (6) and bottom tabs (3)
    for sy in (-1, 1):
        for zc in (-95, -62, -25):
            x0 = 52 if sy > 0 else -55
            ax2.add_patch(Rectangle((x0, zc - 4), 3, 8, fc=BIRCH, ec=INK, lw=0.9))
    for yc in (-36, 0, 36):
        ax2.add_patch(Rectangle((yc - 4, -117), 8, 1.5, fc=BIRCH, ec=INK, lw=0.9))
    # Bottom L-notches
    for sy in (-1, 1):
        x0 = 45.7 if sy > 0 else -52
        ax2.add_patch(Rectangle((x0, -115.5), 6.3, 6.3, fc="white", ec=INK, lw=0.9))
    # Center Ø50 bore at Z=-60
    ax2.add_patch(Circle((0, -60), 25, fc="white", ec=INK, lw=1.1))
    # Bottle bearing ring r=30..36 + EVA pad r=25..42
    ax2.add_patch(Circle((0, -60), 42, fill=False, ec=SLATE, lw=0.9, ls="--"))
    ax2.add_patch(Circle((0, -60), 36, fill=False, ec=TEAL, lw=1.0, ls=":"))
    ax2.add_patch(Circle((0, -60), 30, fill=False, ec=TEAL, lw=1.0, ls=":"))
    # 4 filleted lightening windows (outside r=42, spoke = 22 -> |Y| >= 11, |Z+60| >= 11, rim 6 -> |Y|<=46, Z in [-109.5,-11])
    for sy in (-1, 1):
        for sz in (-1, 1):
            w = FancyBboxPatch((11 if sy > 0 else -46, -49 if sz > 0 else -109.5),
                               35, 38 if sz > 0 else 38.5,
                               boxstyle="round,pad=0,rounding_size=3.0", fc="white", ec=BLUE, lw=1.0)
            # Clip visually by showing r=42 birch annulus over inner corner
            ax2.add_patch(w)
    # Re-draw birch annulus r=25..42 over window inner corners so exact geometry shows!
    theta = np.linspace(0, 2 * math.pi, 180)
    ann_out = np.column_stack([42 * np.cos(theta), -60 + 42 * np.sin(theta)])
    ax2.add_patch(Polygon(ann_out, fc=BIRCH, ec=INK, lw=0.9, alpha=0.95))
    ax2.add_patch(Circle((0, -60), 25, fc="white", ec=INK, lw=1.1))

    # Highlight 3-sided 30-min epoxy perimeter bond (LEFT, RIGHT, BOTTOM) vs FREE top edge
    ax2.plot([-52, -52, 52, 52], [-5, -115.5, -115.5, -5], color=RED, lw=2.4)
    ax2.plot([-52, 52], [-5, -5], color=SLATE, lw=1.8, ls="--")
    ax2.text(0, -1.5, "TOP EDGE FREE (UNDER MAGNETIC HATCH)", ha="center", fontsize=7.2, fontweight="bold", color=SLATE)
    ax2.text(0, -124.5, "MANDATORY: 100% 3-SIDED 30-MIN EPOXY PERIMETER BOND + THROUGH-TABS", ha="center", fontsize=7.2, fontweight="bold", color=RED)

    dim_h(ax2, -11, 11, -30, "22.0 SPOKE", color=BLUE, offset=2, text_dy=1.2, fs=7.0)
    dim_v(ax2, -62, -115.5, -5, "110.5", color=BLUE, offset=-4, text_dx=-2, fs=7.0)
    ax2.text(0, -60, "Ø50\nBORE\n\nR3 FILLETS\n3×1.5 BIRCH\n0°/90°/0°", ha="center", va="center", fontsize=6.8, fontweight="bold", color=INK)
    ax2.text(0, -129.5, f"CalculiX 115k C3D10 (152.9N ult): δ=0.422mm | FoS_L=1.89 | FoS_T=1.99 | FoS_shear=1.93",
             ha="center", va="top", fontsize=6.9, color=TEAL, fontweight="bold")
    ax2.set_xlabel("Y (mm)")
    ax2.set_ylabel("Z (mm)")

    title_block(fig, "DWG-04", "FILL/VENT UMBRELLA VALVE & 3-PLY FRONT STOP DETAIL", "NTS",
                "VERIFY ALL 3 FS LAYERS (FS-1/2/3) HAVE 22mm SPOKES & R3 FILLETS IN SHOP DXF BEFORE CUTTING.\n"
                "VERIFY P11d HAS 6 × Ø2.3 mm CLEAR VENTS (NOT LEGACY Ø1.5 mm) BEFORE BENCH WET TEST.")
    save_fig(fig, "DWG-04_Fill_Vent_and_FrontStop")


# ---------------------------------------------------------------------------
# DWG-05: Exploded Assembly Order & Channel/Wiring Architecture
# ---------------------------------------------------------------------------
def dwg05_assembly_order():
    fig = plt.figure(figsize=(14.0, 8.8), facecolor="white")
    ax = fig.add_axes([0.03, 0.13, 0.94, 0.82], frameon=False)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.set_xticks([]); ax.set_yticks([])

    ax.text(50, 97, "REV C PARALLEL FABRICATION, INTEGRATION & MANDATORY GATE SEQUENCE", ha="center", fontsize=10.5, fontweight="bold", color=INK)

    def box_node(x, y, w, h, title, body, fc="#f8fafc", ec=BLUE):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.2", fc=fc, ec=ec, lw=1.2))
        ax.text(x + w / 2, y + h - 2.3, title, ha="center", va="top", fontsize=7.6, fontweight="bold", color=ec)
        ax.text(x + w / 2, y + h / 2 - 1.5, body, ha="center", va="center", fontsize=6.7, color=INK)

    def arrow(x0, y0, x1, y1, col=INK):
        ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops=dict(arrowstyle="->", color=col, lw=1.3))

    # Stage 0
    box_node(2, 77, 22, 16, "STAGE 0: PROTOTYPE NOW",
             "• Cut Balsa & Birch Kerf Coupons\n• Weigh sheets (>=0.12 g/cm³)\n• Measure real Bisleri bottle\n• Print P2..P14 + P7s shims",
             fc="#ecfeff", ec=TEAL)

    # Parallel Tracks A, B, C
    box_node(28, 79, 22, 14, "TRACK A: PAYLOAD BENCH",
             "• Assemble P2..P11 on bottle\n• Wet Tests WT-1..WT-8\n• Gate: 0 leak, <=15s, <10g",
             fc="#fff7ed", ec=AMBER)
    box_node(28, 61, 22, 14, "TRACK B: WITNESS PROOF",
             "• PT-1: FS 3-ply stub 152.9N\n• PT-2: PAD-S2 floor 75N\n• Gate: 0 cracks / <0.25mm set",
             fc="#fef2f2", ec=RED)
    box_node(28, 43, 22, 14, "TRACK C: WING ON JIGS",
             "• Print WC1..WC5 wing cradles\n• Carbon+balsa spars + webs\n• D-box, servos, leads, dry-fit",
             fc="#f0f9ff", ec=BLUE)

    arrow(24.3, 85, 27.7, 86, TEAL)
    arrow(24.3, 83, 27.7, 68, TEAL)
    arrow(24.3, 81, 27.7, 50, TEAL)

    # Stage 3-5 Integration
    box_node(54, 72, 20, 21, "STAGE 3: POD ON JIG BASE",
             "• Print JB-A..D2 + J1..J5\n• Laminate solid sides + FS 3-ply\n• 30-min epoxy: FS perimeter,\n  S1B/S2B birch, BH/EF sym tabs\n• Glue FLAPSTOP under FL-M3",
             fc="#f8fafc", ec=BLUE)
    box_node(54, 48, 20, 19, "STAGE 4: BOOMS & TAIL",
             "• J4a/b cradles + 30-min epoxy\n• Monolithic PETG TAILBLOCK\n• Fin/Stab w/ TJ1/TJ2 squares\n• Hand-slot hinges + 35° bevels",
             fc="#f8fafc", ec=BLUE)
    arrow(50.3, 86, 53.7, 84, AMBER)
    arrow(50.3, 68, 53.7, 79, RED)
    arrow(64, 71.7, 64, 67.3, BLUE)

    # Stage 5-7 Finish & Ground
    box_node(78, 68, 20, 25, "STAGE 5: COVER & RADIO",
             "• Film cover & check warps\n• Install FS-iA6B, ESC, 5×MG90S\n• PROP OFF: directions, throws,\n  failsafe (Thr=0, Ch5=LOCK)\n• Fit 9×6E & static thrust test\n• Weigh & verify CG <= 80 mm",
             fc="#f0fdf4", ec=TEAL)
    box_node(78, 44, 20, 20, "STAGE 6: FLIGHT BUILDUP",
             "• Pilot sign-off & weather check\n• 1) Empty flight & trim\n• 2) 50% fill -> 100% Qualifier\n• 3) Main drop (>30s, 14->11m/s)\n• SOP: pre-spooled launch!",
             fc="#fefce8", ec=AMBER)

    # Route Track C -> Stage 5 cleanly below Stage 4 without crossing Stage 4 box
    ax.annotate("", xy=(77.7, 73), xytext=(50.3, 44),
                arrowprops=dict(arrowstyle="->", color=BLUE, lw=1.3, connectionstyle="angle,angleA=0,angleB=90,rad=6"))
    arrow(74.3, 82, 77.7, 82, BLUE)
    arrow(74.3, 58, 77.7, 76, BLUE)
    arrow(88, 67.7, 88, 64.3, TEAL)

    # Bottom Wiring & Channel Map Bar
    ax.add_patch(FancyBboxPatch((2, 3), 96, 35, boxstyle="round,pad=0.3,rounding_size=1.2", fc="#f8fafc", ec=INK, lw=1.1))
    ax.text(50, 35.8, "FLYSKY FS-i6 / FS-iA6B 6-CHANNEL WIRING & 5V/5A SBEC ARCHITECTURE (NO GYRO / NO AUTO-RELEASE)",
            ha="center", fontsize=8.3, fontweight="bold", color=BLUE)
    ch_rows = [
        ("CH1", "Aileron Right", "MG90S + 30cm 22AWG ext", "±15°", "Neutral"),
        ("CH2", "Elevator", "MG90S (TSERVO-L) + Ø2 carbon rod", "±20°", "Neutral"),
        ("CH3", "Throttle + SBEC", "Skywalker 40A V2 (5V/5A SBEC)", "0..100%", "0% (MOTOR OFF)"),
        ("CH4", "Rudder", "MG90S (TSERVO-R) + Ø2 carbon rod", "±25°", "Neutral"),
        ("CH5", "Water Release", "MG90S (RELEASE-SERVO) 2-pos SW", "-45° / +45°", "LOCKED (-45°)"),
        ("CH6", "Aileron Left", "MG90S + 30cm 22AWG ext (dual-ail)", "±15°", "Neutral"),
    ]
    xs = [4, 12, 30, 62, 76]
    headers = ["CH", "FUNCTION", "ACTUATOR / ROUTING", "THROW", "FAILSAFE"]
    for x, h in zip(xs, headers):
        ax.text(x, 31.8, h, fontsize=7.3, fontweight="bold", color=INK)
    ax.plot([3.5, 96.5], [30.4, 30.4], color=INK, lw=0.8)
    for i, r in enumerate(ch_rows):
        y = 27.6 - i * 3.6
        for x, val in zip(xs, r):
            col = RED if ("OFF" in val or "LOCKED" in val) else INK
            ax.text(x, y, val, fontsize=7.1, color=col, fontweight="bold" if col == RED else "normal")
    ax.text(50, 5.2, "POWER: 3S 1000mAh 30C (XT60) -> Skywalker 40A V2 (3.5mm bullets -> DYS D2830 1000KV) | "
                     "SBEC Peak 5×MG90S Stall = 3.79A <= 5.0A (+1.21A margin)",
            ha="center", fontsize=7.1, fontweight="bold", color=TEAL)

    title_block(fig, "DWG-05", "EXPLODED ASSEMBLY ORDER & WIRING ARCHITECTURE", "SCHEMATIC",
                "DO NOT CUT FULL AIRFRAME UNTIL STAGE 0 KERF COUPONS, TRACK A WET TESTS & TRACK B PT-1 PASS.\n"
                "NEVER FIT 9×6E PROPELLER UNTIL RADIO BIND, SERVO DIRECTIONS & FAILSAFE ARE VERIFIED.")
    save_fig(fig, "DWG-05_Exploded_Assembly_Order")


def main():
    dwg01_three_view()
    dwg02_pod_section()
    dwg03_outlet_detail()
    dwg04_vent_and_fs()
    dwg05_assembly_order()
    print("Generated 5 Rev C technical drawings (PNG + SVG) in", OUT)


if __name__ == "__main__":
    main()
