"""Vector artwork for the annotated abstract figures.

Run from the repository with `python abstract/figs/plot_annotated.py`. The
performance and release MATLAB analyses export their sampled traces to
figure_data.json. All other series use the checked-in polars and results.
"""
from io import StringIO
import json
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "abstract" / "fig"
sys.path.insert(0, str(ROOT / "aircraft" / "lib"))
import paths

paths.setup(str(ROOT / "analysis" / "aero"))
from airfoil_select import AIRFOILS, CL_CRUISE, POL, RE_MAIN, branch, load_polar

INK = "#17232d"
BLUE = "#174e73"
TEAL = "#087060"
GREY = "#626f7a"
RUST = "#a23e28"
RULE = "#6b7178"
GRID = "#e1e6e9"
TINT = "#edf2f5"
G = 9.81
PROP_LABELS = {"p9x6": "9 × 6", "p10x5": "10 × 5"}
PROP_LINES = {"p9x6": (BLUE, "-"), "p10x5": (GREY, "--")}
PROPS = ("p10x5", "p9x6")

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
    "font.size": 7.5,
    "text.color": INK,
    "axes.labelcolor": INK,
    "axes.labelpad": 2.2,
    "axes.titlepad": 4,
    "axes.spines.right": False,
    "axes.spines.top": False,
    "axes.edgecolor": RULE,
    "axes.linewidth": 0.55,
    "axes.axisbelow": True,
    "xtick.color": INK,
    "ytick.color": INK,
    "xtick.major.size": 2.4,
    "ytick.major.size": 2.4,
    "xtick.major.width": 0.55,
    "ytick.major.width": 0.55,
    "xtick.major.pad": 2.3,
    "ytick.major.pad": 2.3,
    "lines.linewidth": 1.24,
    "legend.frameon": False,
    "legend.fontsize": 7.0,
    "legend.handlelength": 1.6,
    "legend.handletextpad": 0.45,
    "svg.fonttype": "none",
    "svg.hashsalt": "nac26-abstract-figures",
})


def read(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def save(fig, key):
    vector = StringIO()
    fig.savefig(vector, format="svg", metadata={"Date": None})
    lines = vector.getvalue().splitlines()
    (OUT / f"{key}.svg").write_text("\n".join(line.rstrip() for line in lines) + "\n", encoding="utf-8")
    plt.close(fig)


def chart(ax, xlabel="", ylabel="", title=""):
    ax.set(xlabel=xlabel, ylabel=ylabel)
    ax.set_title(title, loc="left", fontsize=7.8, fontweight="bold")
    ax.grid(axis="y", linewidth=0.45, color=GRID)


def guide(ax, *, x=None, y=None, color=RULE):
    if x is not None:
        ax.axvline(x, color=color, lw=0.72, ls=(0, (2.2, 2.2)), zorder=1)
    if y is not None:
        ax.axhline(y, color=color, lw=0.72, ls=(0, (2.2, 2.2)), zorder=1)


def prop_curve(ax, name, x, y):
    color, style = PROP_LINES[name]
    return ax.plot(x, y, color=color, ls=style, label=PROP_LABELS[name], zorder=3)[0]


def legend(fig, handles, cols, y=0.012):
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, y),
               ncol=cols, columnspacing=0.9, borderaxespad=0)


def mission(performance):
    fig, (alt, charge) = plt.subplots(2, 1, sharex=True, figsize=(3.46, 1.91))
    fig.subplots_adjust(left=0.138, right=0.983, top=0.965, bottom=0.263, hspace=0.28)
    handles = []
    for prop in PROPS:
        phases = performance["props"][prop]["mission"]["phases"]
        seconds = np.r_[0, np.cumsum([p["t_s"] for p in phases])]
        prop_curve(alt, prop, seconds, [phases[0]["h0"]] + [p["h1"] for p in phases])
        handles.append(prop_curve(charge, prop, seconds, np.r_[0, np.cumsum([p["mAh"] for p in phases])]))
    baseline = performance["mission"]
    release, limit = baseline["loaded_before_release_s"], baseline["limit_s"]
    for ax in (alt, charge):
        guide(ax, x=release)
        guide(ax, x=limit)
    alt.set(xlim=(0, limit + 5), ylim=(0, 29), yticks=[0, 20])
    charge.set(ylim=(0, 160), yticks=[0, 75, 150], xticks=np.arange(0, limit + 1, 30))
    alt.text(release + 4, 25.5, "Release", va="center", fontsize=7)
    alt.text(limit - 3, 25.5, f"{limit} s limit", ha="right", va="center", fontsize=7)
    chart(alt, ylabel="Height (m)")
    chart(charge, "Time (s)", "Charge (mAh)")
    legend(fig, list(reversed(handles)), 2)
    save(fig, "mission")


def airfoil_polars():
    fig, axes = plt.subplots(1, 3, figsize=(5.69, 2.16))
    fig.subplots_adjust(left=0.091, right=0.992, top=0.87, bottom=0.29, wspace=0.39)
    series = [
        (BLUE, "-", 1.68), ("#727d86", "--", 1.0), (RUST, "-.", 1.02),
        (TEAL, ":", 1.13), ("#8a681a", (0, (5, 2, 1, 2)), 1.08), (INK, (0, (7, 3)), 1.02),
    ]
    handles = []
    for (name, _, _), (color, ls, width) in zip(AIRFOILS, series):
        filename = f"{name.replace(' ', '')}_Re{RE_MAIN // 1000}k.txt"
        polar = load_polar(Path(POL) / filename)
        shown = polar[(polar[:, 0] >= -6) & (polar[:, 0] <= 18)]
        attached = branch(polar)
        style = dict(color=color, ls=ls, lw=width, zorder=4 if name == "SD7062" else 3)
        handles.append(axes[0].plot(shown[:, 0], shown[:, 1], label=name, **style)[0])
        axes[1].plot(attached[:, 2] * 1e4, attached[:, 1], **style)
        axes[2].plot(shown[:, 0], shown[:, 4], **style)
    guide(axes[1], y=CL_CRUISE)
    axes[1].annotate(rf"Cruise $c_l$ {CL_CRUISE:.2f}", (392, CL_CRUISE), (392, CL_CRUISE - 0.38),
                     ha="right", va="bottom", fontsize=6.5,
                     arrowprops=dict(arrowstyle="-", color=RULE, lw=0.6, relpos=(1, 0.5)))
    axes[1].set(xlim=(0, 400), xticks=[0, 100, 200, 300, 400])
    for ax in (axes[0], axes[2]):
        ax.set(xlim=(-6.5, 18.5), xticks=[-5, 0, 5, 10, 15])
    chart(axes[0], "Angle of attack (°)", r"Section lift $c_l$", "(a) Lift")
    chart(axes[1], r"Drag $c_d \times 10^4$", r"Section lift $c_l$", "(b) Drag polar")
    chart(axes[2], "Angle of attack (°)", r"Moment $c_m$", "(c) Pitching moment")
    legend(fig, handles, 3)
    save(fig, "polars")


def drag_curve(performance, case, speed, density):
    config = performance["inputs"]
    polar = performance["polar" if case == "loaded" else "polar_empty"]
    q_area = density * speed**2 * config["S"] / 2
    lift = G * config[f"mass_{case}_kg"] / q_area
    drag = q_area * (polar["CD0"] + polar["K"] * lift**2)
    return np.where(lift <= config["CLmax_trimmed"], drag, np.nan)


def power_and_propulsion(performance, traces):
    speed = np.array(traces["p9x6"]["throttle"])[:, 0]
    config = performance["inputs"]
    fig, axes = plt.subplots(1, 2, figsize=(5.1, 2.03), sharey=True)
    fig.subplots_adjust(left=0.105, right=0.982, top=0.895, bottom=0.33, wspace=0.13)
    for i, (ax, case) in enumerate(zip(axes, ("loaded", "empty"))):
        required = [
            ax.plot(speed, drag_curve(performance, case, speed, density) * speed, color=TEAL, ls=style,
                    label=f"{site} demand")[0]
            for density, site, style in ((1.15, "Chennai", "-"), (1.05, "Bengaluru", ":"))
        ]
        available = [
            prop_curve(ax, prop, speed, speed * np.array(traces[prop]["throttle"])[:, 1])
            for prop in PROPS
        ]
        for handle in available:
            handle.set_label(f"{handle.get_label()} supply")
        cruise = performance["cruise"][case]["V_rec"]
        ax.plot(cruise, performance["cruise"][case]["P_air_W"], "o", ms=3.6,
                mfc="white", mec=TEAL, mew=0.9, zorder=5)
        chart(ax, "Airspeed (m/s)", "Air power (W)" if i == 0 else "",
              f"({'ab'[i]}) {case.title()}, {config[f'mass_{case}_kg'] * 1000:.0f} g")
        ax.set(xlim=(4, 26), xticks=[5, 10, 15, 20, 25], ylim=(0, 105), yticks=[0, 25, 50, 75, 100])
    legend(fig, list(reversed(available)) + required, 2)
    save(fig, "power")

    fig, (force, amps) = plt.subplots(1, 2, figsize=(5.0, 2.05))
    fig.subplots_adjust(left=0.102, right=0.98, top=0.89, bottom=0.32, wspace=0.27)
    static = {row["prop"]: row for row in performance["TW_table"]}
    handles = []
    for prop in PROPS:
        v, thrust, current = np.array(traces[prop]["throttle"]).T
        handles.append(prop_curve(force, prop, v, thrust))
        prop_curve(amps, prop, v, current)
        color = PROP_LINES[prop][0]
        force.plot(0, G * static[prop[1:]]["venue_fresh_g"] / 1000, "o", color=color,
                   mfc=color if prop == "p9x6" else "white", ms=4.4, clip_on=False)
    for case, ls in (("loaded", "-"), ("empty", ":")):
        handles.append(force.plot(speed, drag_curve(performance, case, speed, 1.15),
                                  color=TEAL, ls=ls, label=f"{case.title()} drag")[0])
    ratio = performance["TW"]["rule_max"]
    target = G * config["mass_empty_kg"] * ratio
    guide(force, y=target, color=RUST)
    force.text(25.6, target + 0.22, f"T/W limit {ratio:g}", ha="right", fontsize=6.7, color=RUST)
    force.set(ylim=(0, 12), yticks=[0, 3, 6, 9, 12])
    amps.set(ylim=(5, 15), yticks=[5, 10, 15])
    for ax in (force, amps):
        ax.set(xlim=(-0.65, 26), xticks=[0, 5, 10, 15, 20, 25])
    chart(force, "Airspeed (m/s)", "Force (N)", "(a) Thrust and drag")
    chart(amps, "Airspeed (m/s)", "Current (A)", "(b) Battery current")
    legend(fig, [handles[i] for i in (1, 0, 2, 3)], 2)
    save(fig, "prop")


def span_loading(stability, chord):
    fig, (lift, load) = plt.subplots(1, 2, figsize=(3.45, 1.68), sharey=True)
    fig.subplots_adjust(left=0.103, right=0.981, top=0.87, bottom=0.315, wspace=0.19)
    case = stability["cases"]["loaded"]
    handles = []
    for key, color, ls, label in (
        ("clmax", BLUE, "-", rf"Trimmed max. $C_L$ {case['CLmax_trimmed']:.2f}"),
        ("cruise", GREY, "--", rf"Cruise  $C_L$ {case['trim']['CL']:.2f}"),
    ):
        rows = sorted((r for r in case["spanwise"][key] if r["y"] > 0), key=lambda r: r["y"])
        x = [1000 * r["y"] for r in rows]
        handles.append(lift.plot(x, [r["cl"] for r in rows], color=color, ls=ls, label=label)[0])
        load.plot(x, [r["c_cl"] / chord for r in rows], color=color, ls=ls)
    cap = stability["clmax_section"]
    guide(lift, y=cap)
    lift.text(489, cap + 0.055, f"Limit {cap:.2f}", ha="right", fontsize=6.6)
    for ax in (lift, load):
        ax.set(xlim=(0, 503), ylim=(0, 1.83), xticks=[0, 100, 200, 300, 400, 500], yticks=[0, 0.5, 1, 1.5])
    chart(lift, title=r"Section lift $c_l$")
    chart(load, title=r"Span loading $c\,c_l/c_\mathrm{ref}$")
    fig.supxlabel("Span from centreline (mm)", y=0.157, size=7.5)
    legend(fig, handles, 2)
    save(fig, "span")


def launch(performance, traces):
    fig, axes = plt.subplots(1, 2, figsize=(3.45, 1.68), sharey=True)
    fig.subplots_adjust(left=0.122, right=0.983, top=0.875, bottom=0.315, wspace=0.17)
    colors = [RUST, "#906815", GREY, TEAL, BLUE]
    styles = [":", "--", "-.", "-", "-"]
    clearance = performance["launch"]["assumptions"]["clearance_m"]
    handles = []
    for i, (ax, prop) in enumerate(zip(axes, PROPS)):
        handles = []
        for row, color, ls in zip(traces[prop]["launch"], colors, styles):
            t, h = np.array(row["trace"]).T
            handles.append(ax.plot(t, h, color=color, ls=ls, label=f"{row['throw_mps']:g}")[0])
        guide(ax, y=clearance, color=RUST)
        ax.set(xlim=(0, 1.8), ylim=(0, 3), xticks=[0, 0.5, 1, 1.5], yticks=[0, 1, 2, 3])
        config = performance["props"][prop]["launch"]
        chart(ax, "", "Height (m)" if i == 0 else "",
              f"{PROP_LABELS[prop]}  ·  min {config['min_throw_rho115']:.1f} m/s")
    fig.supxlabel("Time after the throw (s)", y=0.155, size=7.5)
    fig.text(0.035, 0.031, "Throw (m/s)", fontsize=6.7)
    fig.legend(handles=handles, loc="lower right", bbox_to_anchor=(0.992, 0.008), ncol=5,
               columnspacing=0.65, handlelength=1.15, fontsize=6.7, borderaxespad=0)
    save(fig, "launch")


def load_envelope(performance):
    fig, axes = plt.subplots(1, 2, figsize=(3.45, 1.64), sharey=True)
    fig.subplots_adjust(left=0.123, right=0.978, top=0.85, bottom=0.32, wspace=0.15)
    data = performance["vn"]
    for i, (ax, case) in enumerate(zip(axes, ("loaded", "empty"))):
        p = data[case]
        xp, xn = (np.linspace(0, p[key], 81) for key in ("VA", "VG"))
        npos, nneg = p["n_plus"], p["n_minus"]
        manoeuvre, = ax.plot(np.r_[xp, p["VD"], p["VD"], p["VC"], xn[::-1]],
                             np.r_[npos * (xp / p["VA"])**2, npos, 0, nneg, nneg * (xn[::-1] / p["VG"])**2],
                             color=BLUE, label="Manoeuvre")
        for sign in ("pos", "neg"):
            gust, = ax.plot([0, p["VC"], p["VD"]], [1, p[f"n_gust_C_{sign}"], p[f"n_gust_D_{sign}"]],
                            color=TEAL, ls="--", label="Gust")
        for key in ("n_ult_plus", "n_ult_minus"):
            guide(ax, y=p[key])
        if case == "loaded":
            capacity = data["wing_box_ultimate_capacity_loaded"]
            guide(ax, y=capacity, color=RUST)
            ax.text(0.4, capacity + 0.2, f"FEA capacity {capacity:.1f}", color=RUST, fontsize=6.6)
        if p["V_rough_air"] < p["VD"]:
            speed = p["V_rough_air"]
            guide(ax, x=speed, color=RUST)
            ax.annotate(f"Rough air {speed:.1f}", (speed, 8.15), (0.5, 8.15), va="center",
                        color=RUST, fontsize=6.6,
                        arrowprops=dict(arrowstyle="-", color=RUST, lw=0.56, relpos=(1, 0.5)))
        ax.set(xlim=(0, 27), ylim=(-3.5, 10), xticks=[0, 5, 10, 15, 20, 25], yticks=[-2, 0, 2, 4, 6, 8])
        chart(ax, "", "Load factor n" if i == 0 else "", case.title())
    fig.supxlabel("Airspeed (m/s)", y=0.157, size=7.5)
    legend(fig, [manoeuvre, gust], 2)
    save(fig, "vn")


def release_plots(release, traces):
    drain = release["drain"]
    cases = drain["cases"]
    nominal = next(c for c in cases if c["t_drain_s"] == drain["nominal_t_s"])
    worst = next(c for c in cases if c["name"] == drain["worst_case"])
    sharp = next(c for c in cases if c["t_drain_s"] == drain["before_sharp_entry_nominal_t_s"])
    unvented = next(c for c in cases if c["name"].endswith("(glug)"))
    raw = {row["name"]: np.array(row["trace"]) for row in traces["drain"]}
    fig, ax = plt.subplots(figsize=(3.42, 1.72))
    fig.subplots_adjust(left=0.14, right=0.98, top=0.918, bottom=0.24)
    for case, label, color, ls in (
        (nominal, f"Rounded, {nominal['n']:g} g", BLUE, "-"),
        (worst, f"Rounded, {worst['n']:g} g", TEAL, "-."),
        (sharp, "Sharp edge", GREY, "--"),
        (unvented, "No vent", INK, ":"),
    ):
        t, water = raw[case["name"]].T
        ax.plot(t, water, color=color, ls=ls, label=label)
    guide(ax, x=drain["limit_s"], y=drain["residual_limit_g"], color=RUST)
    ax.text(drain["limit_s"] + 0.6, 630, f"{drain['limit_s']} s", color=RUST, fontsize=6.8)
    ax.text(34.4, 44, f"{drain['residual_limit_g']} g", color=RUST, fontsize=6.8)
    ax.set(xlim=(0, 40), ylim=(-45, 1050), xticks=np.arange(0, 41, 5), yticks=[0, 250, 500, 750, 1000])
    chart(ax, "Time after the door opens (s)", "Water left (g)")
    ax.legend(loc="upper right", fontsize=6.6, borderaxespad=0.24, labelspacing=0.23)
    save(fig, "drain")

    servo, seal, pin, vent = [release[key] for key in ("servo", "forces", "safety_pin", "vent")]
    margins = [
        ("Servo pull, nominal", servo["margin_start_nom"]),
        ("Servo pull, worst friction", servo["margin_start_worst"]),
        ("Servo pull, half torque", servo["margin_derated50_worst"]),
        ("Servo pull, mid-travel", servo["margin_travel_kinetic"]),
        ("Pin travel", servo["travel_margin"]),
        ("Seal, 10 g design squeeze", seal["seal_margin_10g"]),
        ("Seal, ultimate load", seal["seal_margin_10g_ult"]),
        ("Seal, minimum preload", seal["seal_margin_10g_minpreload"]),
        ("Safety pin shear", pin["pin_margin"]),
        ("Latch tab bearing", pin["tab_bearing_margin"]),
        ("Latch tab shear-out", pin["tab_shearout_margin"]),
        ("Drain to residual + 2 g", drain["limit_s"] / drain["worst_t_s"]),
        ("Drain 95% of water", drain["limit_s"] / drain["worst_t95_s"]),
        ("Residual at 0–3°", drain["residual_limit_g"] / release["residual"]["max_0_3deg_with_film_g"]),
        ("Vent flow area", drain["vent_area_mm2"] / vent["area_for_5pct_loss_mm2"]),
    ]
    fig, ax = plt.subplots(figsize=(3.42, 2.7))
    fig.subplots_adjust(left=0.433, right=0.89, top=0.9, bottom=0.15)
    labels, vals = zip(*margins)
    y = np.arange(len(vals))[::-1]
    ax.set(xscale="log", xlim=(0.5, 450), ylim=(-0.65, len(vals) - 0.2),
           yticks=y, yticklabels=labels, xlabel="Capability / demand (log scale)")
    ax.set_xticks([1, 3, 10, 30, 100, 300], ["1", "3", "10", "30", "100", "300"])
    ax.xaxis.set_minor_locator(FixedLocator([]))
    ax.tick_params(axis="y", length=0, labelsize=6.7)
    ax.spines["left"].set_visible(False)
    ax.grid(axis="y", linewidth=0.5, color=GRID)
    guide(ax, x=1, color=RUST)
    ax.text(1, len(vals) - 0.2, "Target 1", ha="center", fontsize=6.7, color=RUST)
    for yy, value in zip(y, vals):
        color = RUST if value < 1 else BLUE
        ax.plot(value, yy, marker="o" if value >= 1 else "x", ms=3.2, color=color)
        value_label = f"{value:.2f}" if value < 10 else f"{value:.0f}"
        ax.text(1.23, yy, value_label, ha="right", va="center", color=color,
                transform=ax.get_yaxis_transform(), fontsize=6.8)
    save(fig, "margins")

    fig, ax = plt.subplots(figsize=(3.42, 1.69))
    fig.subplots_adjust(left=0.135, right=0.865, top=0.895, bottom=0.24)
    for p, row, color, ls, displacement in zip(vent["p_crack_Pa"], vent["t_drain_s"],
                                               [GREY, BLUE, TEAL, INK], ["--", "-", "-.", ":"],
                                               [-0.9, 1.3, 0.9, 0]):
        ax.plot(vent["area_sweep_mm2"], row, color=color, ls=ls, marker=".", ms=2.7)
        ax.text(40.85, row[-1] + displacement, f"{p} Pa", va="center", color=color, fontsize=6.6)
    design = drain["vent_area_mm2"]
    guide(ax, x=design, y=drain["limit_s"], color=RUST)
    ax.text(design + 0.75, 36.6, f"Design {design:.1f} mm²", fontsize=6.7, color=RUST)
    ax.set(xlim=(0, 40.3), ylim=(13.75, 40), xticks=np.arange(0, 41, 10), yticks=[15, 20, 25, 30, 35, 40])
    chart(ax, "Vent flow area (mm²)", "Drain time (s)")
    save(fig, "vent")

    fig, (water, aircraft) = plt.subplots(2, 1, figsize=(3.45, 1.98), sharex=True)
    fig.subplots_adjust(left=0.157, right=0.987, top=0.89, bottom=0.215, hspace=0.44)
    t, xc, xw = np.array(traces["cg"]).T
    water.plot(t, xw, color=GREY)
    aircraft.plot(t, xc, color=BLUE)
    xmax = np.argmax(xc)
    aircraft.plot(t[xmax], xc[xmax], "o", mfc="white", mec=BLUE, ms=3.5)
    aircraft.annotate(f"{xc[xmax]:.1f} mm", (t[xmax], xc[xmax]), xytext=(18, -3),
                      textcoords="offset points", fontsize=6.7)
    water.set_title("Water centroid", loc="left", fontweight="bold", fontsize=7.5)
    aircraft.set_title("Aircraft CG", loc="left", fontweight="bold", fontsize=7.5)
    water.set(yticks=[80, 110, 140], ylim=(77, 143))
    aircraft.set(yticks=[81, 83, 85], ylim=(80.5, 85.1), xlim=(0, 18), xticks=np.arange(0, 19, 2))
    for ax in (water, aircraft):
        ax.grid(axis="y", linewidth=0.45, color=GRID)
    fig.supxlabel("Time after the door opens (s)", y=0.022, size=7.5)
    fig.supylabel("X aft of wing leading edge (mm)", x=0.016, size=7.5)
    save(fig, "cgtime")


def cg_layout(cg, key):
    fig = plt.figure(figsize=(3.45, 2.09))
    ax = fig.add_axes([0.017, 0.43, 0.967, 0.55])
    af = read("analysis/aero/cfd/aircraft.json")
    bottle = read("analysis/release/inputs.json")["bottle"]
    parts = {part["name"]: part for part in af["bodies"]}
    for name in ("POD", "WING", "FIN", "TAILBLOCK", "STAB"):
        x, z = np.array(parts[name]["loops"][0]).T
        ax.fill(x - af["x0"], z, facecolor=TINT, edgecolor=INK, lw=0.66)
    for name in ("MOTOR", "BOOM"):
        part = parts[name]
        x = part["x0"] - af["x0"]
        z, radius = part["y"], part["r"]
        ax.fill([x, x + part["length"], x + part["length"], x], [z - radius, z - radius, z + radius, z + radius],
                facecolor=TINT, edgecolor=INK, lw=0.66)
    along, r = np.array(bottle["profile_outer"]).T
    x, z = bottle["base_x"] + along, bottle["axis_z"]
    ax.plot(np.r_[x, x[::-1], x[0]], np.r_[z + r, z - r[::-1], z + r[0]], ls="--", color=GREY, lw=0.66)
    ax.plot([0, 0], [-121, 47], color=GREY, lw=0.53, ls=":")
    ax.text(0, 57, "Wing LE", fontsize=6.4, ha="center", color=GREY)
    labels = {
        "Motor + collet + prop": ("Motor & prop", (-136, 105)),
        "Battery": ("Battery", (-132, -137)),
        "Wing structure": ("Wing", (158, 92)),
        "Pod structure": ("Pod", (280, -135)),
        "Tail structure": ("Tail", (542, 88)),
        "Water (1000 mL)": ("Water", (379, 57)),
    }
    for item in sorted(cg["items"], key=lambda item: -item["mass_g"]):
        name, m, x, z = (item[k] for k in ("item", "mass_g", "x", "z"))
        color = TEAL if name.startswith("Water") else BLUE if name in labels else GREY
        ax.scatter(x, z, s=m * 0.094, color=color, linewidths=0.4, edgecolors="white", zorder=5)
        if name in labels:
            label, position = labels[name]
            ax.annotate(f"{label} {m:.0f} g", (x, z), xytext=position, ha="center", va="center", fontsize=6.2,
                        arrowprops=dict(arrowstyle="-", color=color, lw=0.55, shrinkB=3.3), zorder=6)
    ax.set(xlim=(-230, 807), ylim=(-158, 157), aspect="equal")
    ax.axis("off")

    ruler = fig.add_axes([0.27, 0.166, 0.696, 0.26])
    edges = cg["range"]
    ruler.axvspan(edges["x_fwd_SM15"], edges["x_aft_SM5"], color=TINT, zorder=0)
    guide(ruler, x=edges["x_aft_R21_SM7"], color=RUST)
    cases = [("Loaded", key["mass"]["cg_loaded_x_mm"]), ("Empty", key["mass"]["cg_empty_x_mm"]),
             ("Mid-drain max", cg["release"]["x_cg_max"])]
    rows = np.arange(len(cases))[::-1]
    for y, (_, x) in zip(rows, cases):
        ruler.plot(x, y, "o", color=BLUE, ms=3.4)
        ruler.text(x + 1.65, y, f"{x:.1f}", va="center", fontsize=6.6)
    ruler.plot(edges["x_np"], 1, marker="^", ms=4.1, color=INK)
    ruler.text(edges["x_np"], 1.5, "Neutral\npoint", ha="center", va="bottom", fontsize=6.2)
    aft_margin = 100 * (edges["x_np"] - edges["x_aft_R21_SM7"]) / edges["mac_mm"]
    ruler.text(edges["x_aft_R21_SM7"] + 1.2, 0.05, f"{aft_margin:.0f}% aft limit", rotation=90,
               color=RUST, fontsize=6.1)
    ruler.set(xlim=(69, 124), ylim=(-0.46, 2.53), yticks=rows, yticklabels=[name for name, _ in cases],
              xticks=[70, 80, 90, 100, 110, 120], xlabel="X aft of wing leading edge (mm)")
    ruler.tick_params(axis="y", length=0, labelsize=6.5)
    ruler.spines["left"].set_visible(False)
    save(fig, "cgside")


def build_schedule(build):
    labels = ["Order stock, slice", "Print jigs and parts", "Laser-cut stock", "Laminate parts",
              "Assemble pod", "Build wing", "Build ailerons", "Build tail", "Fit reservoir",
              "Cover and hinge", "Fit linkages", "Wire and balance", "Ground checks"]
    count = len(labels)
    assert len(build["task_names"]) == count
    fig, (two, four) = plt.subplots(1, 2, figsize=(3.55, 2.57), sharey=True)
    fig.subplots_adjust(left=0.37, right=0.992, top=0.847, bottom=0.163, wspace=0.115)
    y = np.arange(count)
    last = max(build[f"team{n}"]["calendar_days"] for n in (2, 4))
    for ax, team in ((two, 2), (four, 4)):
        data = build[f"team{team}"]
        start, end = [np.array(data[key]) for key in ("start_day", "end_day")]
        ax.barh(y, end - start, left=start, height=0.53, color=BLUE)
        ax.set(xlim=(0, last + 0.1), ylim=(count - 0.52, -0.52), xticks=[0, 5, 10])
        ax.set_title(f"{team} builders\n{data['calendar_days']} days", loc="left", fontsize=7.8, fontweight="bold")
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="x", linewidth=0.5, color=GRID)
        ax.grid(axis="y", linewidth=0.4, color=GRID)
        ax.spines["left"].set_visible(False)
    two.set_yticks(y, labels, fontsize=7)
    fig.supxlabel("Working day", y=0.019, size=7.5)
    save(fig, "gantt")


def build_flow(dimensions, cg):
    fig, ax = plt.subplots(figsize=(3.45, 2.25))
    fig.subplots_adjust(left=0.012, right=0.988, top=0.99, bottom=0.015)
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")

    def block(x, y, stage, title, check, width=0.298):
        rect = plt.Rectangle((x, y), width, 0.174, facecolor="white", edgecolor=RULE, lw=0.65, zorder=3)
        ax.add_patch(rect)
        ax.text(x + 0.018, y + 0.136, stage, va="center", fontsize=6, color=BLUE, fontweight="bold", zorder=4)
        ax.text(x + 0.018, y + 0.091, title, va="center", fontsize=7.1, color=INK, fontweight="bold", zorder=4)
        ax.text(x + 0.018, y + 0.038, check, va="center", fontsize=5.9, color=GREY, zorder=4)
        return x + width / 2

    def arrow(x, start, end):
        ax.annotate("", xy=(x, end), xytext=(x, start),
                    arrowprops=dict(arrowstyle="-|>", color=RULE, lw=0.62, shrinkA=0, shrinkB=0,
                                    mutation_scale=6), zorder=2)

    def bus(y, x0, x1):
        ax.plot([x0, x1], [y, y], color=RULE, lw=0.62)

    x0, x1, x2 = (
        block(0.005, 0.814, "1", "Laser-cut kit", "Check kerf and count"),
        block(0.351, 0.814, "2", "Laminate", "Check flatness and glue"),
        block(0.696, 0.814, "1b", "Print jigs", "Check pins fit the base"),
    )
    ax.annotate("", xy=(0.351, 0.901), xytext=(0.303, 0.901),
                arrowprops=dict(arrowstyle="-|>", color=RULE, lw=0.62, shrinkA=0, shrinkB=0, mutation_scale=6))
    block(0.005, 0.545, "3", "Pod on jig", "Check formers square")
    span = dimensions["span_mm"]
    block(0.351, 0.545, "4", "Wing on cradles", f"Check {span:.0f} mm span")
    block(0.696, 0.545, "5", "Tail on jigs", "Check fin square")
    bus(0.776, x0, x2)
    for x in (x0, x1, x2):
        ax.plot([x, x], [0.814, 0.776], color=RULE, lw=0.62)
        arrow(x, 0.776, 0.719)
    block(0.005, 0.276, "6", "Cover and hinge", "Pull-test hinges")
    block(0.351, 0.276, "7", "Fit electronics", "Check throws, failsafe")
    block(0.696, 0.276, "8", "Fit reservoir", "Leak and drain tests")
    bus(0.497, x0, x2)
    for x in (x0, x1, x2):
        ax.plot([x, x], [0.545, 0.497], color=RULE, lw=0.62)
    for x in (x0, x2):
        arrow(x, 0.497, 0.45)
    ax.annotate("", xy=(0.351, 0.363), xytext=(0.303, 0.363),
                arrowprops=dict(arrowstyle="-|>", color=RULE, lw=0.62, shrinkA=0, shrinkB=0, mutation_scale=6))
    target = cg["check"]["mark_target_loaded"]
    lo, hi = cg["check"]["accept_band"]
    assert abs(target - lo) == abs(hi - target)
    block(0.19, 0.006, "9", "Weigh, balance and ground-test",
          f"Loaded CG X {target:.0f} ± {hi - target:.0f} mm. Drop and range checks.", width=0.62)
    bus(0.23, x1, x2)
    for x in (x1, x2):
        ax.plot([x, x], [0.276, 0.23], color=RULE, lw=0.62)
    arrow(x1, 0.23, 0.18)
    save(fig, "flow")


def main():
    performance = read("analysis/performance/results.json")
    perf_traces = read("analysis/performance/figure_data.json")
    release = read("analysis/release/results.json")
    release_traces = read("analysis/release/figure_data.json")
    stability = read("analysis/aero/stability.json")
    key = read("aircraft/key_numbers.json")
    mfg = read("analysis/manufacturing/results.json")
    cg = read("analysis/cg/results.json")
    mission(performance)
    airfoil_polars()
    power_and_propulsion(performance, perf_traces)
    span_loading(stability, key["dimensions"]["chord_mm"] / 1000)
    launch(performance, perf_traces)
    load_envelope(performance)
    release_plots(release, release_traces)
    cg_layout(cg, key)
    build_schedule(mfg["build"])
    build_flow(key["dimensions"], cg)


if __name__ == "__main__":
    main()
