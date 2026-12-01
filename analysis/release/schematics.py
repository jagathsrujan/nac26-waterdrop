"""Working-mechanism schematics of the release unit, drawn from the real geometry (inputs.json = res_params placed as in
the Fusion model) and the MATLAB results (results.json). Drawing only: no analysis numbers are computed here except the
water level of a picture state (slice volume, same method as release_analysis.m).

    python analysis/release/schematics.py   ->  fig/release_states.(png|svg), fig/release_unit_annotated.(png|svg),
                                                fig/release_command_chain.(png|svg)
"""
import json
import math
import os
import sys

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle, Circle, FancyArrowPatch, FancyBboxPatch

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "abstract", "style"))
import figstyle as FS  # noqa: E402

I = json.load(open(os.path.join(HERE, "inputs.json")))
R = json.load(open(os.path.join(HERE, "results.json")))
FIG = os.path.join(HERE, "fig")
B, O, F, H, L, SV, VT, BE, SA = (I[k] for k in ("bottle", "outlet", "flap", "hinge", "latch", "servo", "vent", "belly",
                                                 "saddles"))
WATER = "#cfe3f7"      # light tint of C[0] for water areas
PART = "#e9e7e2"       # neutral part fill
PETG = "#d8e6f3"
PLY = "#ead7b7"
FLAG = FS.C[7]

prof = np.array(B["profile_outer"], float)
u = np.arange(0.25, prof[-1, 0], 0.5)
r_out = np.interp(u, prof[:, 0], prof[:, 1])
r_in = r_out - B["wall"]
r_in[u > B["neck_y"][0]] = B["neck_bore_d"] / 2
X = B["base_x"] + u
ZA = B["axis_z"]


def level_for(vol_ml):
    """water level Z (pitch 0) that holds vol_ml (segment areas of the slices)."""
    def vol(zl):
        d = np.clip(zl - ZA, -r_in, r_in)
        a = r_in ** 2 * np.arccos(-d / r_in) + d * np.sqrt(r_in ** 2 - d ** 2)
        return a.sum() * 0.5 / 1000
    lo, hi = ZA - 40, ZA + 40
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if vol(mid) < vol_ml else (lo, mid)
    return 0.5 * (lo + hi)


def rot(pts, ang_deg, c):
    """rotate points about c in the XZ plane; positive = front edge goes down (door opening)."""
    a = math.radians(ang_deg)
    p = np.asarray(pts, float) - c
    # direction (-1, 0) -> (-cos a, -sin a)
    xr = p[:, 0] * math.cos(a) - p[:, 1] * math.sin(a)
    zr = p[:, 0] * math.sin(a) + p[:, 1] * math.cos(a)
    return np.c_[xr, zr] + c


def side(ax, state, title):
    """XZ section at Y = 0. state: 1 safe, 2 armed, 3 released (draining), 4 empty."""
    # pod belly skin with the opening, floor, wing underside
    bz = BE["z"]; t = BE["t"]; h0, h1 = BE["hole"][0], BE["hole"][1]
    for xa, xb in ((-40, h0), (h1, 250)):
        ax.add_patch(Rectangle((xa, bz), xb - xa, t, fc=PLY, ec=FS.INK2, lw=0.5))
    ax.plot([0, 250], [-13, -13], color=FS.INK2, lw=0.6, ls=(0, (4, 2)))
    ax.text(246, -11.5, "wing underside", fontsize=5.5, color=FS.INK2, ha="right", va="bottom")
    # flap stop (D-061)
    fs = BE["flap_stop"]
    ax.add_patch(Rectangle((fs[0], BE["floor_z"]), fs[1] - fs[0], fs[3], fc=PLY, ec=FS.INK2, lw=0.5))
    # front stop
    st0 = B["base_x"] - SA["stop_gap"] - SA["stop_t"]
    ax.add_patch(Rectangle((st0, SA["stop_z"][0]), SA["stop_t"], SA["stop_z"][1] - SA["stop_z"][0], fc=PLY, ec=FS.INK2, lw=0.5))
    # saddles
    for yu in (SA["s1_yu"], SA["s2_yu"]):
        x0, x1 = B["base_x"] + yu[0], B["base_x"] + yu[1]
        ax.add_patch(Rectangle((x0, BE["floor_z"]), x1 - x0, ZA - 20 - BE["floor_z"], fc=PART, ec=FS.INK2, lw=0.5, zorder=1))
    # water
    if state in (1, 2, 3):
        zl = level_for(B["water_ml"] if state < 3 else 450.0)
        top = np.minimum(ZA + r_in, zl)
        ok = top > ZA - r_in
        xs = np.r_[X[ok], X[ok][::-1]]
        zs = np.r_[(ZA - r_in)[ok], top[ok][::-1]]
        ax.add_patch(Polygon(np.c_[xs, zs], closed=True, fc=WATER, ec="none", zorder=2))
        if state == 3:
            ax.plot([X[0], X[-1]], [zl, zl], color=FS.C[0], lw=0.6, zorder=3)
    if state == 4:
        lip = ZA - O["flange_top_r"]
        ax.fill_between([B["base_x"] + 6, B["base_x"] + 185], ZA - r_in.max() - 0.2, lip + 0.6, color=FS.C[0], lw=0, zorder=3)
    # bottle outline (outer)
    ax.plot(X, ZA + r_out, color=FS.INK, lw=0.8, zorder=4)
    ax.plot(X, ZA - r_out, color=FS.INK, lw=0.8, zorder=4)
    ax.plot([X[0], X[0]], [ZA - r_out[0], ZA + r_out[0]], color=FS.INK, lw=0.8, zorder=4)
    # neck cap (closed, original Bisleri cap)
    ax.add_patch(Rectangle((B["base_x"] + 241, ZA - 14.8), 16, 29.6, fc=PART, ec=FS.INK, lw=0.6, zorder=4))
    # straps (on the top of the bottle)
    for yu in (SA["strap1_yu"], SA["strap2_yu"]):
        x0, x1 = B["base_x"] + yu[0], B["base_x"] + yu[1]
        ax.add_patch(Rectangle((x0, ZA + 40), x1 - x0, 1.6, fc=FS.INK2, ec="none", zorder=4))
    # fill cap with the vent (top, X -20 .. -2)
    cx = VT["x"]
    ax.add_patch(Rectangle((cx - VT["cap_d"] / 2, VT["cap_z"][0]), VT["cap_d"], VT["cap_z"][1] - VT["cap_z"][0],
                           fc=PETG, ec=FS.INK, lw=0.6, zorder=5))
    if state == 3:
        for dx in (-4, 4):
            ax.add_patch(FancyArrowPatch((cx + dx, -2.0), (cx + dx, -17), arrowstyle="-|>", mutation_scale=6,
                                         color=FS.C[2], lw=0.9, zorder=6))
    # outlet: inner flange, stem, base plate, lugs
    xo = O["x"]
    ax.add_patch(Rectangle((xo - O["flange_l"] / 2, ZA - 39.7), O["flange_l"], 1.2, fc=PETG, ec=FS.INK, lw=0.5, zorder=5))
    for s in (-1, 1):
        ax.add_patch(Rectangle((xo + s * O["bore_d"] / 2 - (1.5 if s > 0 else 0), O["seat_z"]), 1.5,
                               (ZA - 38.5) - O["seat_z"], fc=PETG, ec=FS.INK, lw=0.4, zorder=5))
    ax.add_patch(Rectangle((xo - 16, O["seat_z"]), 32, 6.8, fc=PETG, ec=FS.INK, lw=0.5, zorder=4.5))
    ax.add_patch(Rectangle((L["lug_x"][0], L["lug_bottom_z"]), L["lug_x"][1] - L["lug_x"][0], O["seat_z"] - L["lug_bottom_z"],
                           fc=PETG, ec=FS.INK, lw=0.5, zorder=4.5))
    hc = np.array([H["x"], H["z"]])
    ax.add_patch(Circle(hc, H["knuckle_d"] / 2, fc=PETG, ec=FS.INK, lw=0.5, zorder=6))
    # servo behind the section (dashed)
    ax.add_patch(Rectangle((58.5, -105.1), 22.8, 22.7, fc="none", ec=FS.INK2, lw=0.6, ls=(0, (2, 1.5)), zorder=3))
    # door (flap + gasket + tab), rotated about the hinge
    ang = 0.0 if state in (1, 2) else F["open_angle_stop_deg"]
    flap = [(F["x_range"][0], F["z_top"]), (F["x_range"][1], F["z_top"]), (F["x_range"][1], F["z_bot"]),
            (F["x_range"][0], F["z_bot"])]
    gk = [(xo - F["gasket_d"] / 2, F["z_top"] + F["gasket_t"]), (xo + F["gasket_d"] / 2, F["z_top"] + F["gasket_t"]),
          (xo + F["gasket_d"] / 2, F["z_top"]), (xo - F["gasket_d"] / 2, F["z_top"])]
    tab = [(F["tab_x"][0], F["z_bot"]), (F["tab_x"][1], F["z_bot"]), (F["tab_x"][1], F["tab_bottom_z"]),
           (F["tab_x"][0], F["tab_bottom_z"])]
    arm = [(F["x_range"][1], F["z_top"]), (H["x"], H["z"] + 1.2), (H["x"], H["z"] - 1.2), (F["x_range"][1], F["z_bot"])]
    for poly, fc in ((flap, PETG), (tab, PETG), (arm, PETG), (gk, "#3d3d3d")):
        ax.add_patch(Polygon(rot(poly, ang, hc), closed=True, fc=fc, ec=FS.INK, lw=0.5, zorder=7))
    # pins (seen end-on): release pin, safety pin
    rp, sp = L["release_pin"], L["safety_pin"]
    if state in (1, 2):
        ax.add_patch(Circle(rp, 1.4, fc=FS.INK, ec="none", zorder=8))
    else:
        ax.add_patch(Circle(rp, 1.4, fc="white", ec=FS.INK2, lw=0.5, ls=(0, (1, 1)), zorder=8))
    if state == 1:
        ax.add_patch(Circle(sp, 1.4, fc=FLAG, ec="none", zorder=8))
    # water jet and residual note
    if state == 3:
        xs = np.linspace(0, 1, 30)
        for dx in (-5, 0, 5):
            ax.plot(xo + dx + 26 * xs ** 2, O["seat_z"] - 30 * xs, color=FS.C[0], lw=1.6, alpha=0.8, zorder=6)
        ax.annotate("", xy=(240, -128), xytext=(195, -128), arrowprops=dict(arrowstyle="-|>", color=FS.INK2, lw=0.6))
        ax.text(217, -126, "airflow 14 m/s", fontsize=5.5, color=FS.INK2, ha="center", va="bottom")
    ax.set_xlim(-40, 250)
    ax.set_ylim(-150, -2)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, loc="left", fontsize=8, fontweight="bold", color=FS.INK)


def plan(ax, state):
    """XY plan view of the latch at Z -110.5 (looking down)."""
    ax.add_patch(Rectangle((40, -55), 95, 110, fc="none", ec=FS.INK2, lw=0.5, ls=(0, (3, 2))))
    ax.text(134, 53, "pod walls\nY ±55", fontsize=5, color=FS.INK2, va="top", ha="right")
    ax.add_patch(Rectangle((40, -57), 95, 2, fc=PLY, ec="none"))
    ax.add_patch(Rectangle((40, 55), 95, 2, fc=PLY, ec="none"))
    xo = O["x"]
    # flap outline (closed = circle under the outlet; open = swung aft, foreshortened)
    if state in (1, 2):
        ax.add_patch(Circle((xo, 0), F["d"] / 2, fc=PETG, ec=FS.INK, lw=0.5))
        ax.add_patch(Rectangle((F["tab_x"][0], -F["tab_half_y"]), F["tab_x"][1] - F["tab_x"][0], 2 * F["tab_half_y"],
                               fc=PETG, ec=FS.INK, lw=0.5))
    else:
        L_ = (H["x"] - F["x_range"][0]) * math.cos(math.radians(180 - F["open_angle_stop_deg"]))
        ax.add_patch(Rectangle((H["x"], -F["d"] / 2), L_, F["d"], fc=PETG, ec=FS.INK, lw=0.5, alpha=0.7))
    for (y0, y1) in L["lug_y"]:
        ax.add_patch(Rectangle((L["lug_x"][0], y0), L["lug_x"][1] - L["lug_x"][0], y1 - y0, fc="#bcd3ea", ec=FS.INK, lw=0.5))
    ax.plot([H["x"], H["x"]], [-10, 10], color=FS.INK, lw=1.2)
    # release pin (along Y) with the eye
    dy = 0 if state in (1, 2) else 2 * SV["arm_r"] * math.sin(math.radians(45))
    y0, y1 = L["rp_tip_y"] + dy, L["rp_eng_end_y"] + dy
    xp = L["release_pin"][0]
    ax.plot([xp, xp], [y0, y1], color=FS.INK, lw=1.6, solid_capstyle="butt")
    ax.add_patch(Circle((xp, y1 + 3), 3, fc="none", ec=FS.INK, lw=0.6))
    # servo, arm, link
    ax.add_patch(Rectangle((58.5, 38.8), 22.8, 12.2, fc=PART, ec=FS.INK, lw=0.5))
    xs_, ys_ = SV["shaft_x"], SV["shaft_y"]
    a = math.radians(SV["arm_closed_deg"] if state in (1, 2) else -SV["arm_closed_deg"])
    tip = (xs_ - SV["arm_r"] * math.cos(a), ys_ + SV["arm_r"] * math.sin(a))
    ax.plot([xs_, tip[0]], [ys_, tip[1]], color=FS.C[1], lw=2.2, solid_capstyle="round")
    ax.add_patch(Circle((xs_, ys_), 1.6, fc=FS.INK, ec="none"))
    ax.plot([xp, tip[0]], [y1 + 6, tip[1]], color=FS.C[1], lw=0.8)
    # safety pin + ring + flag through the left wall
    if state == 1:
        xsp = L["safety_pin"][0]
        ax.plot([xsp, xsp], [L["sp_tip_y"], -14], color=FLAG, lw=1.6, solid_capstyle="butt")
        ax.add_patch(Circle((xsp, -18), 4, fc="none", ec=FLAG, lw=0.6))
        ax.plot([xsp, xsp], [-22, -57], color=FLAG, lw=0.6)
        ax.add_patch(Rectangle((xsp - 10, -97), 20, 40, fc=FLAG, ec="none", alpha=0.9))
        ax.text(xsp + 12, -75, "red flag outside\nthe left side", fontsize=5.5, color=FS.INK, va="center")
    ax.set_xlim(38, 137)
    ax.set_ylim(-100, 60)
    ax.set_aspect("equal")
    ax.axis("off")


def fig_states():
    FS.apply()
    f = plt.figure(figsize=(FS.W_FULL, 9.0))
    gs = f.add_gridspec(4, 2, width_ratios=[2.95, 1.0], hspace=0.12, wspace=0.02)
    r = R
    lab = [
        ("1  Ground / safe: safety pin and red flag in", "Both pins hold the door tab; a servo movement cannot open it. "
         "Bottle full (1000 mL, %d mL air)." % round(r["bottle"]["ullage_ml"])),
        ("2  Armed (main round): safety pin out, latch pin holds", "Seal squeeze %.1f mm gives %.1f N on the gasket "
         "(10 g water load %.1f N)." % (r["forces"]["recommended_squeeze_mm"], r["forces"]["preload_recommended_N"],
                                        r["forces"]["hydro"][2]["door_force_N"])),
        ("3  Released: servo pulls the pin, door swings to the 157° stop", "Unlatched %.2f s after the switch, door open "
         "%.2f s later; air enters through the cap vent (green)." % (r["servo"]["time_to_unlatch_s"], r["door"]["t_to_stop_s"])),
        ("4  Empty: puddle below the bore lip stays", "%.1f / %.1f g left at 0° / 3° pitch (+ about %.0f g wall film, est.)."
         % (r["residual"]["at"]["p0"], r["residual"]["at"]["p3"], r["drain"]["film_g_est"])),
    ]
    for k in range(4):
        a1 = f.add_subplot(gs[k, 0])
        a2 = f.add_subplot(gs[k, 1])
        side(a1, k + 1, lab[k][0])
        a1.text(-40, -149, lab[k][1], fontsize=6.3, color=FS.INK2, va="bottom")
        plan(a2, k + 1)
        if k == 0:
            a2.set_title("latch, plan view", loc="left", fontsize=7, color=FS.INK2)
            # labels on the first side view
            ann = [((B["base_x"] + 120, ZA + 20), (140, -30), "PET bottle (1 L)"),
                   ((VT["x"], -9), (25, -5), "fill cap with one-way vent"),
                   ((O["x"], ZA - 39), (110, -82), "inner flange, Ø14 bore"),
                   ((70, -90), (60, -62), "release servo (behind)"),
                   ((H["x"], H["z"]), (165, -108), "rear hinge"),
                   ((B["base_x"] - 1.5, -105), (-38, -128), "front stop"),
                   ((B["base_x"] + 37, -112), (2, -128), "saddle S1"),
                   ((L["release_pin"][0], L["release_pin"][1]), (40, -128), "latch + safety pin"),
                   ((88, F["z_bot"]), (100, -128), "door + EVA gasket"),
                   ((120, -115), (185, -128), "flap stop")]
            for xy, xt, s in ann:
                a1.annotate(s, xy=xy, xytext=xt, fontsize=5.6, color=FS.INK, ha="left", va="center",
                            arrowprops=dict(arrowstyle="-", color=FS.INK2, lw=0.4))
        if k == 0:
            for xy, s_ in (((70, 47), "servo"), ((80, -12), "door"), ((60, -30), "pins")):
                a2.text(xy[0], xy[1], s_, fontsize=5.5, color=FS.INK, ha="center", va="center")
        if k == 2:
            a2.text(86, 24, "pin pulled\n%.1f mm" % R["servo"]["travel_avail_mm"], fontsize=5.5, color=FS.INK, ha="left")
    FS.save(f, os.path.join(FIG, "release_states"))


def fig_unit():
    """Annotated, exploded stack of the outlet (XZ section) and the reservoir parts list with materials."""
    FS.apply()
    f, ax = plt.subplots(figsize=(FS.W_FULL, 3.0))
    xo = O["x"]
    gap = 12.0
    stack = [  # name, z0, z1, x0, x1, fill
        ("inner flange (PETG), oval 34 × 18.5, Ø14 bore + stem", 0, 1.2, xo - 17, xo + 17, PETG),
        ("bottle wall (PET 0.3 mm) with a Ø17.3 hole", -gap, -gap + 0.6, xo - 30, xo + 30, PART),
        ("outer gasket (rubber) Ø30 / Ø17.3", -2 * gap, -2 * gap + 1.0, xo - 15, xo + 15, "#3d3d3d"),
        ("base plate (PETG): saddle R41, 2 latch lugs, 2 hinge knuckles", -3 * gap - 6.8, -3 * gap, xo - 16, xo + 16, PETG),
        ("nut (PETG) on the flange stem", -4 * gap - 3.2, -4 * gap, xo - 11, xo + 11, PETG),
        ("door gasket (EVA foam 2 mm) Ø32", -5 * gap - 2.0, -5 * gap, xo - 16, xo + 16, "#3d3d3d"),
        ("door (PETG, 1.2 skin + ribs): latch tab, hinge knuckle", -6 * gap - 2.5, -6 * gap, xo - 17, xo + 17, PETG),
    ]
    for name, z0, z1, x0, x1, fc in stack:
        ax.add_patch(Rectangle((x0, z0), x1 - x0, z1 - z0, fc=fc, ec=FS.INK, lw=0.6))
        ax.annotate(name, xy=(x1 + 4 if "plate" in name or "door (" in name else x1, 0.5 * (z0 + z1)),
                    xytext=(xo + 40, 0.5 * (z0 + z1)), fontsize=6.3, color=FS.INK, va="center",
                    arrowprops=dict(arrowstyle="-", color=FS.INK2, lw=0.4))
    ax.add_patch(Rectangle((xo - 8.5, -7.3), 17, 7.3, fc=PETG, ec=FS.INK, lw=0.5))            # flange stem
    ax.add_patch(Rectangle((xo - 29, -3 * gap - 6.8 - 6.5), 10, 6.5, fc=PETG, ec=FS.INK, lw=0.5))   # lugs
    ax.add_patch(Circle((xo + 20, -3 * gap - 6.8 - 1.5), 2.5, fc=PETG, ec=FS.INK, lw=0.5))       # plate knuckle
    ax.add_patch(Rectangle((xo - 28.5, -6 * gap - 4.0), 14.5, 4.0, fc=PETG, ec=FS.INK, lw=0.5))   # door tab
    ax.add_patch(Circle((xo + 20, -6 * gap - 1.2), 2.5, fc=PETG, ec=FS.INK, lw=0.5))            # door knuckle
    ax.plot([xo, xo], [6, -6 * gap - 8], color=FS.INK2, lw=0.5, ls=(0, (6, 2, 1, 2)))
    zp = -6 * gap - 13
    ax.add_patch(Circle((xo - 22, zp), 1.0, fc=FS.INK))
    ax.add_patch(Circle((xo - 26, zp), 1.0, fc=FLAG))
    ax.add_patch(Circle((xo + 20, zp), 0.75, fc=FS.INK))
    for xy, zt, s_ in (((xo - 22, zp), zp + 1, "latch pin Ø2 steel (servo pulls it along Y)"),
                       ((xo - 26, zp), zp - 6, "safety pin Ø2 + red flag (out before the main round)"),
                       ((xo + 20, zp), zp - 13, "hinge pin Ø1.5 steel + kick spring")):
        ax.annotate(s_, xy=xy, xytext=(xo + 40, zt), fontsize=6.3, color=FS.INK, va="center",
                    arrowprops=dict(arrowstyle="-", color=FS.INK2, lw=0.4))
    ax.annotate("", xy=(xo - 40, 0), xytext=(xo - 40, -6 * gap), arrowprops=dict(arrowstyle="<-", color=FS.INK2, lw=0.5))
    ax.text(xo - 43, -3 * gap, "assembled\nbottom-up", fontsize=5.6, color=FS.INK2, ha="right", va="center")
    txt = ("In the pod (stays in):\n"
           "• release servo MG90S, arm R 9, link wire\n"
           "• saddles S1 / S2 (laminated balsa)\n"
           "• 2 hook-and-loop straps, 20 mm\n"
           "• front stop FS (2 × 1.5 birch)\n"
           "• flap stop (birch 1.5)\n"
           "Lifted out with the bottle:\n"
           "• bottle, fill cap with umbrella vent\n"
           "• outlet stack, door, both pins")
    ax.text(xo - 205, 2, txt, fontsize=6.3, color=FS.INK, va="top", linespacing=1.4)
    ax.text(xo - 205, 12, "Release unit, exploded along Z (section at Y = 0, to scale)", fontsize=8, fontweight="bold",
            color=FS.INK)
    ax.set_xlim(xo - 207, xo + 172)
    ax.set_ylim(zp - 17, 15)
    ax.set_aspect("equal")
    ax.axis("off")
    FS.save(f, os.path.join(FIG, "release_unit_annotated"))


def fig_chain():
    FS.apply()
    f, ax = plt.subplots(figsize=(FS.W_FULL, 2.3))
    s, d = R["servo"], R["door"]
    blocks = [
        ("Transmitter\n2-position switch", "pilot only (rule)"),
        ("2.4 GHz link\nreceiver channel", "PWM 1.0 → 2.0 ms\n≈ 20 ms frame (est.)"),
        ("Release servo\nMG90S, 5 V BEC", "−45° → +45°\n%.2f s to unlatch" % s["time_to_unlatch_s"]),
        ("Arm R 9 + link\nlatch pin Ø2", "pull %.1f mm, needs %.1f\nforce margin ≥ %.1f" % (s["travel_avail_mm"],
                                                                                        s["travel_need_mm"], s["margin_start_worst"])),
        ("Trap door\nrear hinge", "open to 157° stop\nin %.3f s" % d["t_to_stop_s"]),
        ("Water out\nØ14 bore, vented", "%.0f s to residual + 2 g\n(n 1, Cd 0.6)" % R["drain"]["nominal_t_s"]),
    ]
    n = len(blocks)
    w, h, gapx = 0.152, 0.34, 0.0145
    for i, (t1, t2) in enumerate(blocks):
        x = 0.005 + i * (w + gapx)
        ax.add_patch(FancyBboxPatch((x, 0.48), w, h, boxstyle="round,pad=0.005,rounding_size=0.02", fc=PETG if i < 5 else WATER,
                                    ec=FS.INK, lw=0.7, transform=ax.transAxes))
        ax.text(x + w / 2, 0.48 + h / 2, t1, ha="center", va="center", fontsize=6.3, color=FS.INK, transform=ax.transAxes,
                fontweight="bold")
        ax.text(x + w / 2, 0.42, t2, ha="center", va="top", fontsize=5.8, color=FS.INK2, transform=ax.transAxes)
        if i < n - 1:
            ax.annotate("", xy=(x + w + gapx - 0.002, 0.66), xytext=(x + w + 0.002, 0.66), xycoords="axes fraction",
                        arrowprops=dict(arrowstyle="-|>", color=FS.INK, lw=0.8))
    # interlock
    x3 = 0.005 + 3 * (w + gapx)
    ax.add_patch(FancyBboxPatch((x3, 0.9), w, 0.09, boxstyle="round,pad=0.004,rounding_size=0.02", fc="white", ec=FLAG,
                                lw=0.9, transform=ax.transAxes))
    ax.text(x3 + w / 2, 0.945, "safety pin + flag", ha="center", va="center", fontsize=6.3, color=FS.INK, transform=ax.transAxes)
    ax.annotate("", xy=(x3 + w / 2, 0.84), xytext=(x3 + w / 2, 0.9), xycoords="axes fraction",
                arrowprops=dict(arrowstyle="-[", color=FLAG, lw=0.9))
    ax.text(x3 - 0.01, 0.945, "mechanical lock (ground, qualifier)", ha="right", va="center", fontsize=6, color=FS.INK2,
            transform=ax.transAxes)
    tot = d["command_to_open_s"]
    ax.text(0.005, 0.08, "Switch to door fully open: %.2f s (%.1f m at 14 m/s). One channel, no mixing, timer or automation:\n"
            "the pilot's switch is the only way to open the door." % (tot, d["distance_at_14ms_m"]), fontsize=6.3, color=FS.INK,
            transform=ax.transAxes, va="bottom")
    ax.axis("off")
    FS.save(f, os.path.join(FIG, "release_command_chain"))


if __name__ == "__main__":
    fig_states()
    fig_unit()
    fig_chain()
    print("schematics written to", FIG)
