"""Shared figure style for every plot in the abstract and the analysis webpage (Python / matplotlib).

    import sys; sys.path.insert(0, r"<repo>/abstract/style"); import figstyle as FS
    FS.apply()                      # once, before plotting
    fig, ax = FS.fig(w=FS.W_FULL)   # or FS.W_HALF for a half-width figure
    ax.plot(x, y, color=FS.C[0], lw=FS.LW)
    FS.save(fig, "path/without_ext")   # writes .png (300 dpi) and .svg

Palette: UVCE college colours taken from the emblem (gold #b78414, dark gold #724700) with a slate blue and greys,
the same as the abstract's headings and table rules (abstract/abstract.css).
Rules: categorical colours in fixed order C[0], C[1], ...; one y-axis per chart (no twin axes); light grid;
no chart titles (the caption says what the chart is), only short panel labels "(a) ..." on multi-panel figures;
label lines directly where it fits, a small legend otherwise; text in ink colours, never the series colour;
limit lines (rule limits, allowables) in INK2 dashed; status colours only for pass / fail.
The MATLAB twin is figstyle.m (same values).
"""
import matplotlib as mpl
import matplotlib.pyplot as plt

# categorical palette (UVCE gold first): dark gold, slate blue, brick, olive, bright gold, grey, plum, teal
C = ["#8a5d00", "#2f4a66", "#b0472c", "#5b7f3a", "#d29f1c", "#8c8c8c", "#6a4c93", "#2b8a8a"]
GOLD = "#b78414"       # emblem gold: rules, accents
GOLD_DARK = "#724700"  # emblem dark gold: headings
TINT = "#f6efdc"       # pale gold fill (boxes, highlighted parts)
WATER = "#d5e5f2"      # light blue, only for water
PART = "#ecebe8"       # neutral part fill
INK = "#1a1a1a"        # primary text
INK2 = "#555555"       # secondary text, axes, limit lines
GRID = "#ebebeb"
SURFACE = "#ffffff"
GOOD, WARN, BAD = "#3f7a2e", "#b8860b", "#b0302a"   # status only (pass / caution / fail), always with a label
SEQ = "YlOrBr"         # sequential colormap (gold hue)
DIV = "BrBG"           # diverging colormap (gold / teal, neutral midpoint)
FONT = ["Calibri", "Carlito", "Arial", "DejaVu Sans"]   # same as the abstract body text

W_FULL = 6.3           # inches: full text width of the A4 abstract (160 mm)
W_HALF = 3.1           # half width (two figures side by side)
H_STD = 2.6
LW = 1.6               # data lines
DPI = 300


def apply():
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": FONT,
        "font.size": 9,
        "axes.titlesize": 8.5,
        "axes.titleweight": "normal",
        "axes.titlelocation": "left",
        "axes.titlecolor": INK,
        "axes.labelsize": 9,
        "axes.edgecolor": INK2,
        "axes.labelcolor": INK,
        "axes.linewidth": 0.6,
        "axes.grid": True,
        "axes.axisbelow": True,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.prop_cycle": mpl.cycler(color=C),
        "grid.color": GRID,
        "grid.linewidth": 0.4,
        "xtick.color": INK2,
        "ytick.color": INK2,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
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
