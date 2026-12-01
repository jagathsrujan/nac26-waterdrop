"""Shared figure style for every plot in the abstract and the analysis webpage (Python / matplotlib).

    import sys; sys.path.insert(0, r"<repo>/abstract/style"); import figstyle as FS
    FS.apply()                      # once, before plotting
    fig, ax = FS.fig(w=FS.W_FULL)   # or FS.W_HALF for a half-width figure
    ax.plot(x, y, color=FS.C[0], lw=FS.LW)
    FS.save(fig, "path/without_ext")   # writes .png (300 dpi) and .svg

Rules (dataviz skill): categorical colours in fixed order C[0], C[1], ...; one y-axis per chart (no twin axes);
2 px lines; recessive grid; legend when there are >= 2 series; text in ink colours, never the series colour;
limit lines (rule limits, allowables) in INK2 dashed; status colours only for pass / fail.
The MATLAB twin is figstyle.m (same values).
"""
import matplotlib as mpl
import matplotlib.pyplot as plt

# categorical palette, light surface (validated reference palette): blue, orange, aqua, yellow, magenta, green, violet, red
C = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#6250d6", "#e34948"]
INK = "#0b0b0b"        # primary text
INK2 = "#52514e"       # secondary text, axes, limit lines
GRID = "#e4e3df"
SURFACE = "#ffffff"
GOOD, WARN, BAD = "#0a7d32", "#b86e00", "#c62828"   # status only (pass / caution / fail), always with a label
SEQ = "Blues"          # sequential colormap (one hue)
DIV = "RdBu_r"         # diverging colormap (two hues, neutral midpoint)

W_FULL = 6.3           # inches: full text width of the A4 abstract (160 mm)
W_HALF = 3.1           # half width (two figures side by side)
H_STD = 2.6
LW = 1.6               # data lines
DPI = 300


def apply():
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.size": 8.5,
        "axes.titlesize": 9,
        "axes.titleweight": "bold",
        "axes.labelsize": 8.5,
        "axes.edgecolor": INK2,
        "axes.labelcolor": INK,
        "axes.linewidth": 0.6,
        "axes.grid": True,
        "axes.axisbelow": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.prop_cycle": mpl.cycler(color=C),
        "grid.color": GRID,
        "grid.linewidth": 0.5,
        "xtick.color": INK2,
        "ytick.color": INK2,
        "xtick.labelsize": 7.5,
        "ytick.labelsize": 7.5,
        "legend.fontsize": 7.5,
        "legend.frameon": False,
        "lines.linewidth": LW,
        "lines.markersize": 4,
        "figure.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "savefig.dpi": DPI,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.03,
        "svg.fonttype": "none",
    })


def fig(w=W_FULL, h=H_STD, ncols=1, nrows=1, **kw):
    apply()
    f, ax = plt.subplots(nrows, ncols, figsize=(w, h), constrained_layout=True, **kw)
    return f, ax


def limit_line(ax, y=None, x=None, label=None):
    """Rule limit / allowable as a dashed secondary-ink line with a text label."""
    if y is not None:
        ax.axhline(y, color=INK2, lw=0.9, ls="--")
        if label:
            ax.annotate(label, xy=(1, y), xycoords=("axes fraction", "data"), ha="right", va="bottom",
                        fontsize=7, color=INK2)
    if x is not None:
        ax.axvline(x, color=INK2, lw=0.9, ls="--")
        if label:
            ax.annotate(label, xy=(x, 1), xycoords=("data", "axes fraction"), ha="left", va="top", rotation=90,
                        fontsize=7, color=INK2)


def save(f, path_no_ext, svg=True):
    f.savefig(path_no_ext + ".png")
    if svg:
        f.savefig(path_no_ext + ".svg")
    plt.close(f)
