"""Build the NAC 2026-27 zonal abstract: HTML (A4, 1.5 line spacing) -> PDF with headless Edge/Chrome.

    python abstract/make_abstract.py        -> abstract/out/abstract.html, abstract/out/NAC26_Abstract.pdf

Every number comes from the data files (aircraft/key_numbers.json and the analysis results.json files); nothing in the
text is typed by hand. Worked equations (MathML) substitute the same data values and are checked against the stored
results (check()). Figures, tables and equations are numbered in a first pass, so the text can refer to them by
number in the second pass. Team details are placeholders. Figures are copied to abstract/fig/ and listed in
abstract/fig/CAPTIONS.md. Colours: UVCE emblem palette (abstract.css, style/figstyle.py).
"""
import csv
import html
import json
import math
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(HERE, "out")
FIG = os.path.join(HERE, "fig")
os.makedirs(OUT, exist_ok=True); os.makedirs(FIG, exist_ok=True)
J = lambda *p: json.load(open(os.path.join(REPO, *p), encoding="utf-8"))

K = J("aircraft", "key_numbers.json")
P = J("analysis", "performance", "results.json")
S = J("analysis", "aero", "stability.json")
RL = J("analysis", "release", "results.json")
RI = J("analysis", "release", "inputs.json")
CG = J("analysis", "cg", "results.json")
MF = J("analysis", "manufacturing", "results.json")
CFD = J("analysis", "aero", "cfd", "results", "summary.json")
OPT = J("analysis", "release", "release_options.json")   # release / container concept study (D-034, D-035)
ANALYSIS_URL = "https://jagathsrujan.github.io/nac26-waterdrop/analysis/"   # GitHub Pages (planned)
INSTITUTION = "University of Visvesvaraya College of Engineering (UVCE), Bengaluru"
G0 = 9.81            # standard gravity, m/s^2 (constant)

dim, mass, aero = K["dimensions"], K["mass"], K["aero"]
Ld, Em = S["cases"]["loaded"], S["cases"]["empty"]
perfL, perfE = P["performance"]["loaded_rho115"], P["performance"]["empty_rho115"]
crL, crE = P["cruise"]["loaded"], P["cruise"]["empty"]
mi_ = P["mission"]; la = P["launch"]; vn = P["vn"]
dr = RL["drain"]; sv = RL["servo"]; fo = RL["forces"]; cgr = RL["cg_release"]; door = RL["door"]
f0 = lambda x: "%.0f" % x
f1 = lambda x: "%.1f" % x
f2 = lambda x: "%.2f" % x
f3 = lambda x: "%.3f" % x
f4 = lambda x: "%.4f" % x
E = html.escape
WARN = []
pm = lambda x, fmt="%+.1f": (fmt % x).replace("-", "−")   # signed number with a real minus sign


def check(name, calc, stored, tol=0.01):
    """A worked equation must reproduce the stored analysis result (relative tolerance)."""
    if abs(calc - stored) > tol * max(abs(stored), 1e-9):
        WARN.append("%s: equation gives %.4g, data file has %.4g" % (name, calc, stored))


def tw(prop):
    for r in (P["TW_table"] if isinstance(P["TW_table"], list) else []):
        if r.get("prop") == prop or r.get("name") == prop:
            return r
    return {}


TW96 = tw("p9x6") or tw("9x6")
TW105 = tw("p10x5") or tw("10x5")
CAL = {r["prop"]: r for r in P["calibration"]["measured"]}
FEA = {c["case"]: c for c in K["structure"]["cases"]}


def fea_case(*words):
    for c in K["structure"]["cases"]:
        if all(w in c["case"] for w in words):
            return c
    return {"min_margin": float("nan"), "case": "", "at": ""}


stop14 = fea_case("Front stop", "2 x 1.5", "14 mm")
stop22 = fea_case("Front stop", "22 mm")
hexpod = fea_case("hex cells")
nominal_drain = next(c for c in dr["cases"] if abs(c["t_drain_s"] - dr["nominal_t_s"]) < 1e-6)
recess_mm = RI["latch"]["lug_bottom_z"] - RI["belly"]["z"]
import re  # noqa: E402
cfd_panel = re.search(r"(\d+) x (\d+) mm", CFD["case"]).groups()
motor_W = re.search(r"(\d+) W", next(b["model"] for b in K["bought"] if b["part"] == "Motor")).group(1)
water_share = 100 * mass["water_g"] / mass["loaded_g"]
fea_min_built = min(c["min_margin"] for c in K["structure"]["cases"] if c.get("status", "built") == "built")
vent = RI["vent"]
servo_g = RI["servo"]["mass_g"]

# ---------------------------------------------------------------- symbols (HTML) and MathML helpers
def s_(b, sub="", sup=""):
    return "<i>%s</i>%s%s" % (b, "<sub>%s</sub>" % sub if sub else "", "<sup>%s</sup>" % sup if sup else "")


def mi(s): return "<mi>%s</mi>" % s
def mn(s): return "<mn>%s</mn>" % s
def mo(s): return "<mo>%s</mo>" % s
def mt(s): return "<mtext>%s</mtext>" % s
def mr(*a): return "<mrow>%s</mrow>" % "".join(a)
def fr(a, b): return "<mfrac>%s%s</mfrac>" % (mr(a), mr(b))
def sq(*a): return "<msqrt>%s</msqrt>" % "".join(a)
def sb(b, s): return '<msub><mi>%s</mi><mi mathvariant="normal">%s</mi></msub>' % (b, s)
def sp(b, p): return "<msup>%s<mn>%s</mn></msup>" % (mr(b), p)
def U(u): return '<mspace width="0.18em"/><mtext>%s</mtext>' % u
def Q(v, u=""): return mn(v) + (U(u) if u else "")
def par(*a): return mo("(") + "".join(a) + mo(")")
X, EQ, MINUS, SEP = mo("×"), mo("="), mo("−"), '<mspace width="1.6em"/>'


def sci(x, nd=2):
    """x as a × 10^n in MathML."""
    e = int(math.floor(math.log10(abs(x))))
    return mr(mn(("%." + str(nd) + "f") % (x / 10 ** e)), X, sp(mn("10"), "−%d" % -e if e < 0 else "%d" % e))


m_e, m_w, Wt, Sw, rho = sb("m", "e"), sb("m", "w"), mi("W"), mi("S"), mi("ρ")
CLmax, CL, CD0 = sb("C", "L,max"), sb("C", "L"), sb("C", "D0")


# ---------------------------------------------------------------- numbering (two passes)
class Doc:
    def __init__(self, prev):
        self.prev, self.num, self.n, self.figs = prev or {}, {}, {"fig": 0, "tab": 0, "eq": 0}, []
        self.sections = []

    def new(self, kind, key):
        self.n[kind] += 1
        self.num[(kind, key)] = self.n[kind]
        return self.n[kind]

    def r(self, kind, key):
        return str(self.prev.get((kind, key), "?"))


D = None


PAGES = {}            # section title -> page, read back from the previous PDF build


def H2(title):
    D.sections.append(title)
    return "<h2>%s</h2>" % title


def toc():
    items = [t for t in D.prev.get("sections", [])] + ["References"]
    li = "".join('<li><span class="t">%s</span><span class="dots"></span><span class="pg">%s</span></li>'
                 % (E(t), PAGES.get(t, "")) for t in items)
    return '<h2 class="plain">Contents</h2><ul class="toc">%s</ul>' % li


def fig_(key):
    return "Figure " + D.r("fig", key)


def tab_(key):
    return "Table " + D.r("tab", key)


def eq_(key):
    return "Eq. (" + D.r("eq", key) + ")"


def F(key, src, cap="", width="100%", cls=""):
    s = os.path.join(REPO, src)
    if not os.path.exists(s):
        return '<p class="missing">[figure %s not available: %s]</p>' % (E(key), E(src))
    ext = os.path.splitext(s)[1]
    shutil.copyfile(s, os.path.join(FIG, key + ext))
    n = D.new("fig", key)
    D.figs.append((n, key, src, cap))
    return ('<figure class="%s" style="width:%s"><img src="../fig/%s%s"><figcaption><span class="lab">Figure %d.</span> %s'
            '</figcaption></figure>' % (cls, width, key, ext, n, cap))


def F3(key, srcs, cap):
    """One numbered figure with three images side by side, labelled (a), (b), (c)."""
    cells = []
    for i, src in enumerate(srcs):
        sp = os.path.join(REPO, src)
        if not os.path.exists(sp):
            return '<p class="missing">[figure %s not available: %s]</p>' % (E(key), E(src))
        name = "%s_%s%s" % (key, "abc"[i], os.path.splitext(sp)[1])
        shutil.copyfile(sp, os.path.join(FIG, name))
        cells.append('<div><img src="../fig/%s"><span class="sub">(%s)</span></div>' % (name, "abc"[i]))
    n = D.new("fig", key)
    D.figs.append((n, key, ", ".join(srcs), cap))
    return ('<figure class="row3"><div class="imgs">%s</div><figcaption><span class="lab">Figure %d.</span> %s'
            '</figcaption></figure>' % ("".join(cells), n, cap))


def F2(a, b):
    return '<div class="two">%s%s</div>' % (F(*a, width="49%"), F(*b, width="49%"))


def T(key, cap, head, rows, cls="", num=(), total=()):
    """Engineering table: caption above, rules top / below the head / bottom, numeric columns right-aligned."""
    n = D.new("tab", key) if key else None
    cl = lambda i: ' class="n"' if i in num else ""
    h = "".join("<th%s>%s</th>" % (cl(i), x) for i, x in enumerate(head))
    b = "".join('<tr%s>%s</tr>' % (' class="total"' if j in total else "",
                                   "".join("<td%s>%s</td>" % (cl(i), x) for i, x in enumerate(r)))
                for j, r in enumerate(rows))
    c = '<caption><span class="lab">Table %d.</span> %s</caption>' % (n, cap) if n else ""
    if len(rows) <= 5:
        cls += " keep"                     # short tables never split across pages
    return '<table class="%s">%s<thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (cls, c, h, b)


def EQN(key, *parts):
    n = D.new("eq", key)
    return ('<div class="eq"><math displaystyle="true">%s</math><span class="eqno">(%d)</span></div>'
            % (mr(*parts), n))


# ---------------------------------------------------------------- score-sensitivity figure (from the key numbers)
sys.path.insert(0, os.path.join(HERE, "style"))
import figstyle as FS  # noqa: E402
import numpy as np  # noqa: E402
FS.apply()
fsc, ax = FS.fig(w=FS.W_HALF, h=2.25)
me = np.linspace(550, 900, 50)
ax.plot(me, 100 * mass["water_g"] / me, color=FS.C[1])
ax.plot([mass["empty_g"]], [K["score"]["qualifier"]], "o", color=FS.C[0], ms=6, zorder=3)
ax.annotate("our estimate: %.1f g, score %.1f" % (mass["empty_g"], K["score"]["qualifier"]),
            (mass["empty_g"], K["score"]["qualifier"]), xytext=(8, 6), textcoords="offset points", fontsize=8,
            color=FS.INK)
ax.set_xlabel("empty mass (g)"); ax.set_ylabel("score")
FS.save(fsc, os.path.join(FIG, "_score_sens"), svg=False)
dSdm = 100 * mass["water_g"] / mass["empty_g"] ** 2

# QR code for the analysis page
try:
    import qrcode
    qrcode.make(ANALYSIS_URL, box_size=6, border=1).save(os.path.join(FIG, "_qr.png"))
    QR = '<img class="qr" src="../fig/_qr.png">'
except Exception:
    QR = ""

# components (Robu.in placeholders)
comp = list(csv.DictReader(open(os.path.join(HERE, "research", "components_robu.csv"), encoding="utf-8")))


def cpick(item, prod_sub=""):
    for r in comp:
        if r["item"] == item and prod_sub.lower() in r["product"].lower():
            return r
    return {"product": "n/a", "price_inr": "n/a", "mass_g": "n/a", "url": ""}


mot = cpick("motor"); esc = cpick("ESC"); lipo = cpick("LiPo"); srv = cpick("servo"); rad = cpick("transmitter + receiver")

# structure cases (built design only)
fea_rows = [(E(c["case"].split(",")[0] + "," + ",".join(c["case"].split(",")[1:3])), f2(c["min_margin"]), E(c["at"]))
            for c in K["structure"]["cases"] if c.get("status", "built") == "built"]

css = open(os.path.join(HERE, "abstract.css"), encoding="utf-8").read()

# ---------------------------------------------------------------- derived values used by the equations
W_L = mass["loaded_g"] / 1000 * G0
W_E = mass["empty_g"] / 1000 * G0
S_w = dim["wing_area_m2"]; b_m = dim["span_mm"] / 1000; c_m = dim["chord_mm"] / 1000
rho_v = perfL["rho"]
CLmax_v = P["inputs"]["CLmax_trimmed"]
CLs = math.sqrt(P["polar"]["CD0"] / P["polar"]["K"])
x_np = aero["neutral_point_x_mm"]
SM_L = 100 * (x_np - mass["cg_loaded_x_mm"]) / dim["chord_mm"]
SM_E = 100 * (x_np - mass["cg_empty_x_mm"]) / dim["chord_mm"]
x_load = (mass["empty_g"] * mass["cg_empty_x_mm"] + mass["water_g"] * mass["water_centroid_x_mm"]) / mass["loaded_g"]
hyd10 = fo["hydro"][-1]
h0 = fo["head_mm"] / 1000
rho_w = RL["inputs"]["rho_w"]
p10 = hyd10["n"] * rho_w * G0 * h0
A_o = math.pi / 4 * (RI["outlet"]["bore_d"] / 1000) ** 2
V_w = mass["water_g"] / rho_w / 1000                      # m^3
v_out = math.sqrt(2 * G0 * h0)
t_hand = 2 * V_w / (nominal_drain["Cd"] * A_o * v_out)
T0_kg = TW96["venue_fresh_g"] / 1000

check("score", 100 * mass["water_g"] / mass["empty_g"], K["score"]["qualifier"])
check("wing area", b_m * c_m, S_w)
check("aspect ratio", b_m ** 2 / S_w, dim["aspect_ratio"])
check("Vh", dim["stab_area_m2"] * dim["tail_arm_h_mm"] / 1000 / (S_w * c_m), dim["Vh"])
check("Vv", dim["fin_area_m2"] * dim["tail_arm_v_mm"] / 1000 / (S_w * b_m), dim["Vv"], 0.02)
check("stall loaded", math.sqrt(2 * W_L / (rho_v * S_w * CLmax_v)), perfL["Vs"])
check("stall empty", math.sqrt(2 * W_E / (rho_v * S_w * CLmax_v)), perfE["Vs"])
check("CL best L/D", CLs, perfL["CL_best_LD"])
check("V best L/D", math.sqrt(2 * W_L / (rho_v * S_w * CLs)), perfL["V_best_LD"])
check("cruise CL", 2 * W_L / (rho_v * crL["V_rec"] ** 2 * S_w), crL["CL"])
check("cruise drag", W_L / crL["LD"], crL["drag_N"])
check("cruise power", crL["drag_N"] * crL["V_rec"], crL["P_air_W"])
check("static margin", SM_L, aero["static_margin_pct"], 0.02)
check("T/W", T0_kg / (mass["empty_g"] / 1000), TW96["venue_fresh_TW"])
check("loaded CG", x_load, mass["cg_loaded_x_mm"], 0.002)
check("10 g pressure", p10 / 1000, hyd10["pressure_kPa"])
check("seal margin", fo["seal_holds_to_kPa_recommended"] / hyd10["pressure_kPa"], fo["seal_margin_10g"], 0.02)


# ================================================================ document
def build(prev):
    global D
    D = Doc(prev)
    H = []
    A = H.append
    A('<!doctype html><html><head><meta charset="utf-8"><title>NAC 2026-27 Design Abstract, UVCE</title>'
      '<style>%s</style></head><body>' % css)

    # ---------- cover ----------
    keydata = T(None, "", ["", ""], [
        ("Span / chord", "%s / %s mm" % (f0(dim["span_mm"]), f0(dim["chord_mm"]))),
        ("Wing area / aspect ratio", "%s m² / %s" % (f4(S_w), f2(dim["aspect_ratio"]))),
        ("Length / height", "%s / %s mm" % (f0(dim["overall_length_mm"]), f0(dim["overall_height_mm"]))),
        ("Empty / loaded mass", "%s / %s g (est.)" % (f1(mass["empty_g"]), f1(mass["loaded_g"]))),
        ("Est. flight speed", "%s m/s loaded, %s m/s empty" % (f0(crL["V_rec"]), f0(crE["V_rec"]))),
        ("Stall speed (venue)", "%s / %s m/s" % (f2(perfL["Vs"]), f2(perfE["Vs"]))),
        ("T/W without payload", "%s (rule ≤ 1.5)" % f2(TW96["venue_fresh_TW"])),
        ("Static margin, loaded", "%s %% MAC" % f1(aero["static_margin_pct"])),
        ("Predicted score", "%s (qualifier)" % f1(K["score"]["qualifier"]))], "kv")
    A('''<section class="cover">
<div class="masthead"><img class="emblem" src="../brand/uvce_emblem.png">
<div><div class="inst">University of Visvesvaraya College of Engineering</div>
<div class="inst2">UVCE, Bengaluru</div></div></div>
<div class="kicker">Boeing · IITs · KIIT National Aeromodelling Competition 2026-27</div>
<h1 class="title">Abstract for the Zonal Round at IIT Madras</h1>
<div class="subtitle">Aerial Firefighting Challenge: design of our water-drop aircraft, revision B</div>
<h2 class="plain">Team details</h2>
<table class="team">
<tr><th>Team name</th><td>[Team name]</td><th>Zone</th><td>IIT Madras</td></tr>
<tr><th>Institution</th><td colspan="3">%s</td></tr>
<tr><th>Pilot (flyer)</th><td>[Name]</td><th>Faculty mentor</th><td>[Name]</td></tr>
</table>
<table class="members"><thead><tr><th>No.</th><th>Name</th><th>Phone</th><th>E-mail</th><th>College</th><th>Branch</th><th>Year</th></tr></thead>
<tbody>%s</tbody></table>
<div class="cover-grid"><div>%s</div>
<div class="keybox"><h3>Key data</h3>%s<div class="qrrow"><p class="link">Detailed analysis (data, scripts, figures):<br><a href="%s">%s</a></p>%s</div></div></div>
''' % (
        E(INSTITUTION),
        "".join("<tr><td>%d</td><td>[Name]</td><td>[+91 …]</td><td>[e-mail]</td><td>UVCE</td><td>[Branch]</td><td>[Year]</td></tr>"
                % i for i in range(1, 5)),
        F("cover_iso", "aircraft/model/img/aircraft_iso.png",
          "Our aircraft in CAD: laser-cut balsa high wing on a balsa pod, twin carbon booms and a cruciform tail. "
          "The 1 L bottle lies inside the pod, on the centre of gravity."),
        keydata, ANALYSIS_URL, ANALYSIS_URL, QR))
    A(toc() + "</section>")

    # ---------- 1 summary ----------
    A(H2("1. Summary and rules compliance"))
    A('''<p>This abstract describes the aircraft we designed for the Aerial Firefighting Challenge. The aircraft has to
carry 1 L of water in a sealed reservoir and release it over the drop zone when the pilot flips one switch. The score
is the water carried divided by the empty mass of the aircraft (%s), so the empty mass ended up driving almost every
decision we made. At our present mass, each extra gram costs about %s points (%s).</p>''' % (eq_("score"), f2(dSdm), eq_("dscore")))
    A(EQN("score", mt("score"), EQ, fr(mr(mn("100"), mo("&#8290;"), m_w), m_e), EQ,
          fr(mr(mn("100"), X, Q(f1(mass["water_g"]), "g")), Q(f1(mass["empty_g"]), "g")), EQ, mn(f1(K["score"]["qualifier"]))))
    A(EQN("dscore", fr(mt("d(score)"), mr(mi("d"), m_e)), EQ, MINUS, fr(mr(mn("100"), m_w), sp(m_e, "2")), EQ, MINUS,
          fr(mr(mn("100"), X, Q(f1(mass["water_g"]), "g")), sp(par(Q(f1(mass["empty_g"]), "g")), "2")), EQ, MINUS,
          Q(f2(dSdm), "points per gram")))
    A('''<p>We call the design rev B (the second full layout). It has a built-up balsa high wing with the SD7062 airfoil,
%s × %s mm, on a balsa box pod. A standard 1 L PET bottle lies inside the pod with its water centre on the aircraft's
centre of gravity (CG), so the CG moves only %s mm while the water runs out. To drop the water, one servo pulls a
latch pin and a rear-hinged trap door falls open; the bottle empties in about %s s through a vented cap. From the CAD
bodies and catalogue masses we estimate the empty mass at %s g, which gives a predicted qualifier score of %s.
Nothing has been weighed yet, so both numbers will change once the first aircraft is built.</p>''' % (
        f0(dim["span_mm"]), f0(dim["chord_mm"]), f1(cgr["cg_travel_mm"]), f1(dr["nominal_t_s"]), f1(mass["empty_g"]),
        f1(K["score"]["qualifier"])))
    A('''<p>We used AVL and XFOIL for the aerodynamics, MATLAB for performance, release and CG calculations, and
SOLIDWORKS Simulation and Flow Simulation for the structure and a CFD check. The scripts and the full results are on
our analysis page (link and QR code on the cover). %s lists each rule of the problem statement next to our value and
the margin we have.</p>''' % tab_("rules"))
    twm = 100 * (1.5 / TW96["venue_fresh_TW"] - 1)
    A(T("rules", "Rules of the problem statement and how rev B meets them.",
        ["Rule (problem statement)", "Rev B", "Margin or evidence", "Section"], [
        ("Fixed-wing RC aircraft designed and built by the team (no RTF, ARF or BNF kits)", "our own design, laser-cut kit and printed jigs", "CAD, build photos", "3, 9"),
        ("Wingspan ≤ 1 m", "%s mm" % f0(dim["span_mm"]), "%s mm" % f0(1000 - dim["span_mm"]), "3"),
        ("Propeller ≤ 13 in, not metal", "%s in, plastic" % f0(dim["prop_in"]), "%s in" % f0(13 - dim["prop_in"]), "6"),
        ("Thrust-to-weight ratio ≤ 1.5 without payload", "%s (fresh pack, venue air)" % f2(TW96["venue_fresh_TW"]), "%s %%" % f0(twm), "6"),
        ("Electric motor only", "brushless outrunner, 1000 KV", "met", "6"),
        ("No gyro, FPV or programming; 2.4 GHz, receiver mode only", "plain 6-channel PWM receiver", "no mixes, no timers", "6, 10"),
        ("Release by the pilot on one channel, no automation", "one switch, one servo", "command chain in 7.3", "7"),
        ("Sealed, securely mounted, removable reservoir inside the aircraft, counted in the empty mass", "1 L PET bottle in two saddles with straps and a front stop", "included: %s g" % f1(mass["groups_g"]["Reservoir"]), "7"),
        ("At least 30 s of loaded flight; at most 3 min from take-off to landing", "%s s loaded, %s s in total" % (f0(mi_["loaded_before_release_s"]), f0(mi_["total_s"])), "%s s spare" % f0(mi_["limit_s"] - mi_["total_s"]), "4"),
        ("No visible leakage before the commanded release", "gasketed outlet, latched door, vented cap, safety pin", "seal margin %s at 10 g" % f1(fo["seal_margin_10g"]), "7.4"),
        ], "comp"))
    nom = [
        (s_("AR"), "aspect ratio", "–"), (s_("b"), "wing span", "m"), (s_("c"), "wing chord (= MAC)", "m"),
        (s_("C", "L") + ", " + s_("C", "L,max"), "lift coefficient, trimmed maximum", "–"),
        (s_("C", "D0") + ", " + s_("K"), "drag polar: zero-lift drag, induced factor", "–"),
        (s_("C", "d"), "discharge coefficient of the outlet", "–"), (s_("D"), "drag", "N"),
        (s_("g"), "gravitational acceleration (9.81)", "m/s²"), (s_("h", "0"), "water head above the outlet", "m"),
        (s_("L") + "/" + s_("D"), "lift-to-drag ratio", "–"),
        (s_("m", "e") + ", " + s_("m", "w"), "empty mass, water mass", "g"), (s_("n"), "load factor", "–"),
        (s_("P") + ", " + s_("p"), "power, pressure", "W, Pa"), (s_("S"), "wing area", "m²"),
        (s_("S", "h") + ", " + s_("S", "v"), "horizontal, vertical tail area", "m²"),
        (s_("l", "h") + ", " + s_("l", "v"), "tail arms", "m"),
        ("SM", "static margin", "% MAC"), (s_("T", "0"), "static thrust", "N"),
        (s_("V") + ", " + s_("V", "s"), "airspeed, stall speed", "m/s"),
        (s_("V", "H") + ", " + s_("V", "V"), "tail volume coefficients", "–"), (s_("W"), "weight", "N"),
        (s_("x", "cg") + ", " + s_("x", "np"), "CG, neutral point (aft of wing LE)", "mm"),
        ("ρ, ρ<sub>w</sub>", "density of air, of water", "kg/m³"),
    ]
    half = (len(nom) + 1) // 2
    rows = [a + (b if b else ("", "", "")) for a, b in zip(nom[:half], nom[half:] + [None])]
    A(T("nom", "Nomenclature.", ["Symbol", "Meaning", "Unit", "Symbol", "Meaning", "Unit"], rows, "nom"))

    # ---------- 2 plane configuration ----------
    A(H2("2. Plane configuration and how it helps in the competition"))
    A(F("mission", "analysis/performance/fig/mission_timeline.png",
        "Planned mission for the 10 × 5 and 9 × 6 propellers: (a) height, climb to %s m and release about %s m "
        "out; (b) charge used, %s mAh of the %s mAh we allow ourselves." % (
            f0(mi_["circuit_height_m"]), f0(mi_["release_zone_m"]), f0(mi_["mAh_used"]), f0(mi_["mAh_available_80pct"])),
        width="50%", cls="right"))
    A('''<p>Since the score drops by about %s points for every gram (%s), we looked for the lightest structure that can
still survive a hand launch and a belly landing with 1 kg of water on board. %s shows the flight we plan: a hand
launch, a climb to %s m, at least 30 s of loaded flight, the release over the zone about %s m out, and the landing
after %s s.</p>''' % (f2(dSdm), eq_("dscore"), fig_("mission"), f0(mi_["circuit_height_m"]), f0(mi_["release_zone_m"]),
                      f0(mi_["total_s"])))
    A('''<p>We put the wing on top of the pod. The bottle can then sit directly under the wing on the CG, and it lifts
out through the top for the weigh-in. The wing is held on with rubber bands, so in a crash it knocks off instead of
breaking. For the fuselage we first designed a 3-D printed pod, but a printed pod strong enough for the landing and
launch loads came out at 150 g or more. We changed to a balsa box with two carbon booms to the tail. The booms give a
%s mm tail arm, which lets the tail surfaces stay small (Section 3). The cruciform tail sits above the wing wake, the
motor pulls from the front where it is well clear of the water jet, and since the aircraft is hand-launched there is
no undercarriage to carry.</p>''' % f0(dim["tail_arm_h_mm"]))
    A('''<p>We also cut down the material list. An earlier version used 21 different sheet types. Rev B uses one 1.5 mm
balsa stock and one 1.5 mm birch-ply stock, glued in layers where a part has to be thicker. Only two items have to be
bought, and the laser-cut parts locate themselves with tabs and slots, so the build needs almost no measuring. %s
lists the options we compared and why we chose each one; the D- and M- numbers refer to our decision log.</p>''' % tab_("choices"))
    A(T("choices", "Main design choices.", ["Item", "Options we studied", "Chosen, and why", "Decision"], [
        ("Wing structure", "foam-block (XPS) wing; built-up balsa", "built-up balsa: the lightest wing we found that carries the n = 6 ultimate load and can be repaired", "D-003, D-024 to D-032"),
        ("Fuselage", "3-D printed PLA or ASA pod; balsa box", "balsa box: a printed pod for the same loads weighed 150 g or more", "D-052 to D-068"),
        ("Reservoir", "custom tank; bottle upright; bottle along the pod", "1 L PET bottle along the pod, neck aft: sealed, light, water centre on the CG", "D-035, D-037"),
        ("Release", "valve or butterfly; side door; rear-hinged trap door with pin latch", "trap door with a pin: one servo pulls one pin and the door trails open, out of the stream", "D-034, D-040"),
        ("Wood stock", "21 sheet types; one balsa and one ply stock", "one 1.5 mm balsa and one 1.5 mm birch ply, laminated: same mass, two items to buy", "P1"),
        ("Propeller", "10 × 5; 9 × 6; 9 × 5", "9 × 6: T/W %s keeps clear of the 1.5 limit and the motor stays inside its rating" % f2(TW96["venue_fresh_TW"]), "M5-2"),
        ], "kv3"))

    # ---------- 3 model details ----------
    A(H2("3. Model details: dimensions and wing area"))
    A(F("threeview", "abstract/fig/three_view.svg",
        "Three-view with the main dimensions in mm and the principal data. CG and neutral point (NP) are marked on the top view.",
        width="90%"))
    A('''<p>%s gives the three-view. The wing is a plain rectangle without taper or twist, so nearly all ribs are the
same part, and it stalls at the root first, which keeps the ailerons working near the stall (Section 4.4). The wing
area and aspect ratio follow from the span and chord:</p>''' % fig_("threeview"))
    A(EQN("area", Sw, EQ, mi("b"), mo("&#8290;"), mi("c"), EQ, Q(f3(b_m), "m"), X, Q(f3(c_m), "m"), EQ, Q(f4(S_w), "m²"),
          ",", SEP, mi("AR"), EQ, fr(sp(mi("b"), "2"), Sw), EQ, fr(sp(par(Q(f3(b_m), "m")), "2"), Q(f4(S_w), "m²")), EQ,
          mn(f2(dim["aspect_ratio"]))))
    A('''<p>With the full bottle the wing loading follows from %s; empty, it is %s N/m². This is low for a model that carries a
kilogram of water, and it is what gives the low stall speed in Section 4.3.</p>''' % (eq_("ws"), f1(W_E / S_w)))
    A(EQN("ws", fr(Wt, Sw), EQ, fr(mr(mi("m"), mo("&#8290;"), mi("g")), Sw), EQ,
          fr(mr(Q(f3(mass["loaded_g"] / 1000), "kg"), X, Q(f2(G0), "m/s²")), Q(f4(S_w), "m²")), EQ, Q(f1(W_L / S_w), "N/m²")))
    A('''<p>We sized the tail with the usual volume coefficients, %s and %s. Both are close to the typical values that
Raymer gives for sailplanes and home-built aircraft (about 0.5 for the horizontal tail and 0.02 to 0.04 for the fin).
AVL confirms the result: the aircraft is statically stable in pitch and yaw and the Dutch roll is well damped.</p>''' % (
        eq_("vh"), eq_("vv")))
    A(EQN("vh", sb("V", "H"), EQ, fr(mr(sb("S", "h"), mo("&#8290;"), sb("l", "h")), mr(Sw, mo("&#8290;"), mi("c"))), EQ,
          fr(mr(Q(f4(dim["stab_area_m2"]), "m²"), X, Q(f3(dim["tail_arm_h_mm"] / 1000), "m")),
             mr(Q(f4(S_w), "m²"), X, Q(f3(c_m), "m"))), EQ, mn(f3(dim["Vh"]))))
    A(EQN("vv", sb("V", "V"), EQ, fr(mr(sb("S", "v"), mo("&#8290;"), sb("l", "v")), mr(Sw, mo("&#8290;"), mi("b"))), EQ,
          fr(mr(Q(f4(dim["fin_area_m2"]), "m²"), X, Q(f4(dim["tail_arm_v_mm"] / 1000), "m")),
             mr(Q(f4(S_w), "m²"), X, Q(f3(b_m), "m"))), EQ, mn(f3(dim["Vv"]))))

    # ---------- 4 aerodynamics ----------
    A(H2("4. Aerodynamics, stability and estimated flight speed"))
    A('<h3>4.1 Airfoil</h3>')
    A('''<p>We compared six low-Reynolds-number airfoils in XFOIL 6.99 at Re 1.5 to 3 × 10⁵ (%s). Each one was scored on
stall speed, cruise drag, pitching moment, stall behaviour and the spar depth it allows. SD7062 came first under every
weighting we tried: it is 14 %% thick, stalls gently and has a pitching moment of only about −0.09. The high-lift S1223
would have given a lower stall speed, but its drag and nose-down moment were too high for us.</p>''' % fig_("polars"))
    A(F("polars", "analysis/aero/fig/airfoil_polars.png",
        "XFOIL polars of the six candidate airfoils at Re 2 × 10⁵, Ncrit 9: (a) lift curve, (b) drag polar with our "
        "loaded cruise cl, (c) pitching moment about the quarter chord.", width="82%"))
    A('<h3>4.2 Lift, drag and static stability</h3>')
    A('''<p>For the whole aircraft we used AVL 3.52 (vortex lattice) with the CAD planform and the SD7062 camber line. It
gives a lift-curve slope of %s per radian, within %s %% of our hand estimate, and a trimmed maximum lift coefficient of
%s. We added the parasite drag of the pod, booms and tail to the AVL induced drag and fitted the polar
%s = %s + %s %s, which gives a best lift-to-drag ratio of %s. The neutral point is %s mm behind the wing leading
edge. With the loaded CG at %s mm, %s gives the static margin; empty, it is %s %%. We kept the margin between 5 and
15 %% of the chord so that the aircraft is stable but still easy to rotate at the launch.</p>''' % (
        f2(Ld["derivatives"]["CLa"]), f1(abs(P["sanity"]["CLa_diff_pct"])), f2(CLmax_v), s_("C", "D"), f4(P["polar"]["CD0"]),
        f4(P["polar"]["K"]), s_("C", "L", "2"), f1(perfL["LD_max"]), f1(x_np), f1(mass["cg_loaded_x_mm"]), eq_("sm"), f1(SM_E)))
    A(EQN("sm", mi("SM"), EQ, fr(mr(sb("x", "np"), MINUS, sb("x", "cg")), mi("c")), EQ,
          fr(mr(Q(f1(x_np), "mm"), MINUS, Q(f1(mass["cg_loaded_x_mm"]), "mm")), Q(f0(dim["chord_mm"]), "mm")), EQ,
          Q(f1(SM_L), "%")))
    A('<h3>4.3 Stall speed and estimated flight speed</h3>')
    A('''<p>The competition is at Chennai, where we take the air density as %s kg/m³. The stall speed follows from the
weight, the wing area and the trimmed maximum lift coefficient, %s. Empty, the same formula gives %s m/s.</p>''' % (
        f2(rho_v), eq_("vs"), f2(perfE["Vs"])))
    A(EQN("vs", sb("V", "s"), EQ, sq(fr(mr(mn("2"), mo("&#8290;"), Wt), mr(rho, mo("&#8290;"), Sw, mo("&#8290;"), CLmax))), EQ,
          sq(fr(mr(mn("2"), X, Q(f2(W_L), "N")), mr(Q(f2(rho_v), "kg/m³"), X, Q(f4(S_w), "m²"), X, mn(f3(CLmax_v))))), EQ,
          Q(f2(perfL["Vs"]), "m/s")))
    A('''<p>The speed for the best lift-to-drag ratio comes from the drag polar: the lift coefficient there follows from
%s and the speed from %s.</p>''' % (eq_("clstar"), eq_("vmd")))
    A(EQN("clstar", sb("C", "L*"), EQ, sq(fr(CD0, mi("K"))), EQ, sq(fr(mn(f4(P["polar"]["CD0"])), mn(f4(P["polar"]["K"])))),
          EQ, mn(f3(CLs))))
    A(EQN("vmd", sb("V", "md"), EQ, sq(fr(mr(mn("2"), mo("&#8290;"), Wt), mr(rho, mo("&#8290;"), Sw, mo("&#8290;"), sb("C", "L*")))), EQ,
          sq(fr(mr(mn("2"), X, Q(f2(W_L), "N")), mr(Q(f2(rho_v), "kg/m³"), X, Q(f4(S_w), "m²"), X, mn(f3(CLs))))), EQ,
          Q(f1(perfL["V_best_LD"]), "m/s")))
    t45 = P["turns"]["loaded_bank45"]
    A('''<p>We chose to cruise at %s m/s loaded, slightly above the best L/D speed and %s times the stall speed. In a
45° banked turn the stall speed rises to %s m/s, so %s m/s still leaves a margin of %s %% for turns near the ground.
Empty, we cruise at %s m/s. At %s m/s loaded, the lift coefficient, drag and power are given by %s and %s; the motor
supplies this at about %s %% throttle and %s A. %s lists the speeds and %s shows the power curves.</p>''' % (
        f0(crL["V_rec"]), f2(crL["V_over_Vs"]), f1(t45["Vs_turn"]), f0(crL["V_rec"]),
        f0(100 * (crL["V_rec"] / t45["Vs_turn"] - 1)), f0(crE["V_rec"]), f0(crL["V_rec"]), eq_("clc"), eq_("dp"),
        f0(100 * crL["throttle"]), f1(crL["I_batt_A"]), tab_("speeds"), fig_("power")))
    A(EQN("clc", CL, EQ, fr(mr(mn("2"), mo("&#8290;"), Wt), mr(rho, mo("&#8290;"), sp(mi("V"), "2"), mo("&#8290;"), Sw)), EQ,
          fr(mr(mn("2"), X, Q(f2(W_L), "N")), mr(Q(f2(rho_v), "kg/m³"), X, sp(par(Q(f0(crL["V_rec"]), "m/s")), "2"), X, Q(f4(S_w), "m²"))),
          EQ, mn(f3(crL["CL"])), ",", SEP, fr(mi("L"), mi("D")), EQ, fr(CL, mr(CD0, mo("+"), mi("K"), mo("&#8290;"), sp(CL, "2"))),
          EQ, mn(f2(crL["LD"]))))
    A(EQN("dp", mi("D"), EQ, fr(Wt, mr(mi("L"), mo("/"), mi("D"))), EQ, fr(Q(f2(W_L), "N"), mn(f2(crL["LD"]))), EQ,
          Q(f2(crL["drag_N"]), "N"), ",", SEP, mi("P"), EQ, mi("D"), mo("&#8290;"), mi("V"), EQ,
          Q(f2(crL["drag_N"]), "N"), X, Q(f0(crL["V_rec"]), "m/s"), EQ, Q(f1(crL["P_air_W"]), "W")))
    A(T("speeds", "Speeds and performance at the venue (ρ = %s kg/m³)." % f2(rho_v),
        ["Quantity", "Unit", "Loaded, %s g" % f0(mass["loaded_g"]), "Empty, %s g" % f0(mass["empty_g"]), "Source"], [
        ("Stall speed, trimmed C<sub>L,max</sub> %s" % f2(CLmax_v), "m/s", f2(perfL["Vs"]), f2(perfE["Vs"]), eq_("vs")),
        ("Best L/D speed", "m/s", f1(perfL["V_best_LD"]), f1(perfE["V_best_LD"]), eq_("vmd")),
        ("Estimated flight (cruise) speed", "m/s", f1(crL["V_rec"]), f1(crE["V_rec"]), "chosen"),
        ("Cruise speed / stall speed", "–", f2(crL["V_over_Vs"]), f2(crE["V_over_Vs"]), ""),
        ("Lift-to-drag ratio at cruise", "–", f1(crL["LD"]), f1(crE["LD"]), eq_("clc")),
        ("Battery current at cruise", "A", f1(crL["I_batt_A"]), f1(crE["I_batt_A"]), "motor model"),
        ("Maximum level speed", "m/s", f1(perfL["V_max_level"]), f1(perfE["V_max_level"]), "motor model"),
        ("Maximum rate of climb", "m/s", f2(perfL["ROC_max"]), f2(perfE["ROC_max"]), "motor model"),
        ("Minimum hand-launch throw speed", "m/s", f1(la["min_throw_rho115"]), "–", "launch simulation"),
        ], "speeds", num=(2, 3)))
    A(F("power", "analysis/performance/fig/power_vs_speed.png",
        "Power required and power available with the 9 × 6 propeller, (a) loaded and (b) empty. Loaded, there is "
        "spare power for climbing from just above the stall up to %s m/s." % f1(perfL["V_max_level"]), width="72%"))
    md = Ld["modes"]
    hw = Ld["high_wing"]["modes"]["spiral"]
    A('<h3>4.4 Dynamic stability and hand launch</h3>')
    A('''<p>We ran the AVL eigenmodes with the inertias from the CAD model. The short period has a damping ratio of %s,
the phugoid %s with a period of %s s, the Dutch roll %s, and the roll mode has a time constant of %s s. After Froude
scaling to full size these all fall in Level 1 flying qualities. Because the wing has no dihedral, the spiral mode is
slowly divergent. For the bare wing it doubles in %s s; with the stabilising effect of the high wing (about %s° of
effective dihedral) this becomes %s s, which a pilot corrects without noticing. Full aileron gives a roll rate of
pb/2V = %s, and trimming at the maximum lift coefficient needs %s° of the %s° elevator travel. %s shows the lift
along the span.</p>''' % (
        f2(md["short_period"]["zeta"]), f2(md["phugoid"]["zeta"]), f1(md["phugoid"]["period_s"]), f2(md["dutch_roll"]["zeta"]),
        f2(md["roll"]["tau_s"]), f1(md["spiral"]["t_double_s"]), f1(Ld["high_wing"]["equivalent_dihedral_deg"]),
        f0(hw["t_double_s"]), f2(Ld["roll"]["pb2V"]), pm(Ld["elevator_at_CLmax_deg"], "%.1f"), f0(S["throws_deg_estimate"]["elevator"]), fig_("span")))
    A('''<p>The hand launch worried us most, since the loaded aircraft weighs %s kg. We simulated the first seconds
after the throw at full throttle (%s). With the 9 × 6 propeller a throw of %s m/s is enough to reach climb speed
without losing more than the 0.3 m clearance we allow. We will practise throws with a dummy of the same mass before
the first flight.</p>''' % (f1(mass["loaded_g"] / 1000), fig_("launch"), f1(la["min_throw_rho115"])))
    A(F2(("span", "analysis/aero/fig/spanwise_loading.png",
           "Lift along the span from AVL at cruise and at the trimmed maximum: (a) section lift coefficient, "
           "(b) span loading. The rectangular wing reaches the section maximum at the root first."),
          ("launch", "analysis/performance/fig/hand_launch.png",
           "Height after a hand launch, loaded, at full throttle, for throws of 6 to 10 m/s with (a) the 10 × 5 and "
           "(b) the 9 × 6 propeller.")))
    A('<h3>4.5 Checking the tools</h3>')
    A('''<p>We did not want to rely on one program, so each tool was checked against something independent (%s). As a
CFD check we drove SOLIDWORKS Flow Simulation 2026 through its API (finite volume, k-ε turbulence model with wall
functions, %s iterations, goals converged) on a %s × %s mm SD7062 wing panel at α = 3° and %s m/s. It gives
C<sub>L</sub> = %s against %s from AVL for the same panel (%s %%), and C<sub>D</sub> = %s against %s from AVL
induced drag plus XFOIL profile drag. We think the lower CFD lift comes from laminar separation at this low Reynolds
number and mesh level. For the design we keep the AVL and XFOIL values and will check the maximum lift in the throw
and flight tests. Pressure and velocity plots are on the analysis page.</p>''' % (
        tab_("tools"), CFD["iterations"], cfd_panel[0], cfd_panel[1], f0(crL["V_rec"]), f3(CFD["CL_cfd"]), f3(CFD["CL_avl"]), pm(CFD["CL_diff_pct"], "%+.0f"), f3(CFD["CD_cfd"]),
        f3(CFD["CD_avl_plus_profile"] or CFD["CDi_avl"])))
    A(T("tools", "How we checked each analysis tool.", ["Tool, used for", "Checked against", "Agreement"], [
        ("AVL 3.52 vortex lattice: lift, stability, trim", "finite-wing lift slope (Helmbold) and Oswald factor (Raymer)",
         "lift slope %s %%; e %.2f against %.2f" % (pm(P["sanity"]["CLa_diff_pct"]), P["sanity"]["e_avl_trefftz_loaded"], P["sanity"]["e_raymer"])),
        ("XFOIL 6.99: section polars", "UIUC wind-tunnel data for SD7062 (Selig et al.)",
         "c<sub>l,max</sub> %s at Re 1.5 × 10⁵ against 1.63 measured at 2 × 10⁵" % f2(P["sanity"]["clmax_xfoil_150k"])),
        ("MATLAB propulsion model", "DYS static thrust tests, 10 × 5 and 9 × 6",
         "matches both points (%s g, %s g)" % (f0(CAL["10x5"]["T_g"]), f0(CAL["9x6"]["T_g"]))),
        ("SOLIDWORKS Simulation (FEA)", "cantilever beam, hand solution", "tip deflection −0.9 %"),
        ("SOLIDWORKS Flow Simulation (CFD)", "AVL and XFOIL on the same wing panel", "C<sub>L</sub> %s %%" % pm(CFD["CL_diff_pct"], "%+.0f")),
        ], "kv3"))

    # ---------- 5 structure and materials ----------
    A(H2("5. Construction materials and structure"))
    A('''<p>We limited ourselves to one stock of each wood and to generic local balsa, since we cannot rely on buying
light, sorted sheets. For strength we use the values of balsa at 0.12 g/cm³ and for mass the values at 0.14 g/cm³, so
the estimate errs on the heavy and weak side. %s lists the values and their sources.</p>''' % tab_("materials"))
    A(T("materials", "Materials and the design values we used.", ["Material (one stock each)", "Design values", "Source"], [
        ("Balsa 1.5 mm, generic local grade", "strength at 0.12 g/cm³ (E ≈ 2.4 GPa, MOR ≈ 15 MPa, shear ≈ 1.5 MPa); mass at 0.14 g/cm³", "USDA Wood Handbook FPL-GTR-190, scaled by density"),
        ("Birch plywood 1.5 mm (3-ply)", "bending strength 65.9 MPa, E 16.5 GPa, 0.65 to 0.68 g/cm³", "Handbook of Finnish Plywood"),
        ("Carbon tube 10 × 8 mm, carbon strip spar caps", "E ≥ 100 GPa (estimate, to be checked with a bend test)", "supplier datasheets"),
        ("PETG (servo frames, hatches)", "survives 45 to 60 °C in the sun; PLA only for jigs", "BCN3D and Prusament data sheets"),
        ], "kv3"))
    A('''<p>The load set uses limit loads, with ultimate = 1.5 × limit: manoeuvres at n = +4 / −2; a belly landing at
10 g with full water; a nose-in landing at 10 g plus 5 g downwards; a hand launch at 5 g with a 20 N finger squeeze;
motor thrust 12 N with 0.3 N·m torque; and a 50 N preload from the wing bands. The V-n diagram with 5 m/s gusts
(%s) stays inside these limits for the loaded aircraft. Empty, the gust lines cross the limit above the rough-air
speed of %s m/s, so we stay below that speed when flying empty in gusty air. We analysed every built part in
SOLIDWORKS Simulation with orthotropic laminate properties; %s gives the smallest margin (allowable stress divided by
the stress at ultimate load) for each case.</p>''' % (fig_("vn"), f1(vn["empty"]["V_rough_air"]), tab_("fea")))
    A(T("fea", "Smallest FEA margins of the built parts at ultimate load.", ["FEA case (ultimate load)", "Min. margin", "Where"],
        fea_rows, "kv3", num=(1,)))
    A('''<p>Two parts changed because of these results. The birch front stop that holds the bottle in a nose-in landing
first had 14 mm spokes and a margin of only %s; with 22 mm spokes it reaches %s (%s). We also tried hexagonal
lightening cells in the pod sides, but the margin under a thumb press dropped to %s, so the sides stay solid.</p>''' % (
        f2(stop14["min_margin"]), f2(stop22["min_margin"]), fig_("fea_stop"), f2(hexpod["min_margin"])))
    A(F2(("fea_wing", "analysis/structure/cases/wingbox_n6_Stress1.png",
           "Wing box at n = 6 (ultimate). The highest stress is in the front shear web; margin %s." % f2(K["structure"]["cases"][0]["min_margin"])),
          ("fea_stop", "analysis/structure/cases/front_stop_nose_in_s22_Stress1.png",
           "Birch front stop with 22 mm spokes under the 10 g nose-in load of the full bottle; margin %s." % f2(stop22["min_margin"]))))
    A(F2(("vn", "analysis/performance/fig/vn_diagram.png",
           "V-n diagrams, (a) loaded and (b) empty, with the 5 m/s gust lines and the ultimate capacity of the wing box."),
          ("wingstruct", "aircraft/model/img/wing_structure_iso.png",
           "Wing structure in CAD: ribs on a spar with carbon caps, sheeted leading-edge D-box and servo bays.")))

    # ---------- 6 electronics ----------
    A(H2("6. Electronics and propulsion"))
    A('''<p>%s lists the electronics. The parts are placeholders from Robu.in that we may still change; the masses are
catalogue values. The radio is a FlySky FS-i6 with the FS-iA6B receiver, set so that on signal loss the motor stops
and the control surfaces go to neutral.</p>''' % tab_("elec"))
    A(T("elec", "Electronics and propulsion parts (Robu.in placeholders, catalogue masses).",
        ["Item", "Selected part", "Mass (g)", "Price (₹)"], [
        ("Motor", E(mot["product"]), mot["mass_g"], mot["price_inr"]),
        ("Propeller", "APC 9 × 6E type, plastic (decision M5-2)", "14 (est.)", "n/a"),
        ("ESC", E(esc["product"]), esc["mass_g"], esc["price_inr"]),
        ("Battery", E(lipo["product"]), lipo["mass_g"], lipo["price_inr"]),
        ("Servos: 2 aileron, elevator, rudder, release", E(srv["product"]) + " × 5", "%s each" % f1(servo_g), srv["price_inr"]),
        ("Radio and receiver", E(rad["product"]), E(rad["mass_g"]), rad["price_inr"]),
        ], "kv3", num=(2, 3)))
    A('''<p>The rules limit the static thrust to 1.5 times the empty weight. We calibrated our motor and propeller model
with the maker's static thrust tests (10 × 5: %s g at %s A; 9 × 6: %s g at %s A, both at about %s V). We first planned
a 10 × 5 propeller, but it gave T/W = %s and ran the motor above its %s W rating, so we changed to the 9 × 6. With a
fresh pack in the venue air it gives %s g of static thrust, and with our %s g empty mass:</p>''' % (
        f0(CAL["10x5"]["T_g"]), f1(CAL["10x5"]["I"]), f0(CAL["9x6"]["T_g"]), f1(CAL["9x6"]["I"]), f1(CAL["10x5"]["V"]),
        f2(TW105["venue_fresh_TW"]), motor_W, f0(TW96["venue_fresh_g"]), f1(mass["empty_g"])))
    A(EQN("tw", fr(mi("T"), mi("W")), EQ, fr(sb("T", "0"), mr(m_e, mo("&#8290;"), mi("g"))), EQ,
          fr(mr(Q(f3(T0_kg), "kg"), X, Q(f2(G0), "m/s²")), mr(Q(f3(mass["empty_g"] / 1000), "kg"), X, Q(f2(G0), "m/s²"))), EQ,
          fr(Q(f2(T0_kg * G0), "N"), Q(f2(W_E), "N")), EQ, mn(f2(TW96["venue_fresh_TW"])), mo("≤"), mn("1.5")))
    A('''<p>The loaded aircraft still climbs at %s m/s (%s). We will measure the static thrust on a scale with a fresh
pack before the event. No throttle limit or programming is used to meet the rule.</p>''' % (f2(perfL["ROC_max"]), fig_("prop")))
    A(F("prop", "analysis/performance/fig/propulsion.png",
        "Full-throttle (a) thrust and drag and (b) battery current against airspeed for the 10 × 5 and 9 × 6 "
        "propellers. The dots are the static thrust with a fresh pack; the dashed line is the T/W = 1.5 limit.", width="70%"))

    # ---------- 7 dropping mechanism ----------
    A(H2("7. Dropping mechanism: reservoir, mounting, release and leakage prevention"))
    A('<h3>7.1 Reservoir</h3>')
    A(F3("reservoir", ["aircraft/model/img/reservoir_iso.png", "aircraft/model/img/reservoir_below.png",
                       "aircraft/model/img/reservoir_in_pod.png"],
         "The water system in the CAD model (Fusion), bottle shown see-through: (a) from above, with the birch front "
         "stop, the saddles and the fill unit; (b) from below, with the outlet plate over the door and the release "
         "servo; (c) in the pod floor and formers, with the pod sides and top removed."))
    A(F("unit", "analysis/release/fig/release_unit_annotated.png", width="48%", cls="right",
        cap="Release unit, exploded: flange, gaskets, rear-hinged door, latch pin, servo, safety pin and vented cap. "
            "Parts that stay in the pod are marked."))
    A('''<p>The reservoir is a standard 1 L PET water bottle (inner volume %s mL, so %s mL of air above 1 L). It lies
along the pod with the neck aft and its water centre at X = %s mm, which is the CG of the empty aircraft (%s). A
moulded oval flange through the bottle wall holds a Ø%s mm outlet with a rounded entry and an outer gasket (%s). A
fill unit on top of the bottle at its front end carries the fill port and the one-way vent, and the normal screw cap
closes the neck. The reservoir and release parts weigh %s g and are counted in the empty mass. The bottle is filled
in place through the magnetic nose hatch.</p>''' % (
        f0(RL["bottle"]["inner_volume_ml"]), f0(RL["bottle"]["ullage_ml"]), f0(mass["water_centroid_x_mm"]),
        fig_("reservoir"), f0(RI["outlet"]["bore_d"]), fig_("unit"), f1(mass["groups_g"]["Reservoir"])))
    A('<h3>7.2 Mounting</h3>')
    A('''<p>Two laser-cut saddles and two straps hold the bottle. A crossed birch-ply front stop takes the 10 g nose-in
load (FEA margin %s, Section 5), so no load passes through the outlet, which sits %s mm inside the belly. With the wing
off, the straps open and the bottle lifts straight up for weighing before and after the flight.</p>''' % (
        f2(stop22["min_margin"]), f1(recess_mm)))
    A('<h3>7.3 How the release works</h3>')
    A(F("states", "analysis/release/fig/release_states.png", width="47%", cls="right",
        cap="The four states of the release: (1) on the ground the safety pin with its red flag is in; (2) armed in "
            "flight, the latch pin holds the door; (3) the pilot flips the switch, the servo pulls the pin, the door "
            "swings to its %s° stop and the vent lets air in; (4) empty." % f0(door["stop_deg"])))
    A('''<p>We kept the release as simple as we could. One switch on the transmitter drives one receiver channel and one
servo, with no timer, mixer or program in between. %s shows the states; step by step:</p>''' % (
        fig_("states")))
    A('''<ol class="steps">
<li>On the ground and in the qualifier round, a second pin with a red flag goes through the same lugs as the latch
pin. The door cannot open then, even if the servo twitches when the receiver is powered up.</li>
<li>Just before the main-round launch we pull the safety pin and show it to the judge. Now only the latch pin holds the
door. It passes through a tab on the front edge of the door, so the water load goes into this steel pin and the rear
hinge and never into the servo.</li>
<li>Over the drop zone the pilot flips the switch. The servo arm (%s mm) pulls the pin %s mm, of which %s mm are needed
to clear the tab, and the pin is out after %s s.</li>
<li>The water pressure and the airflow swing the door about its rear hinge to the %s° stop in %s s. Because the hinge
is at the rear, the door trails behind the outlet, out of the water stream.</li>
<li>As the water runs out, the pressure in the bottle drops below the outside pressure, the umbrella flap of the vent
lifts and air comes in, so the water leaves in one steady stream instead of glugging.</li>
</ol>''' % (f0(sv["arm_mm"]), f1(sv["travel_avail_mm"]), f1(sv["travel_need_mm"]), f2(sv["time_to_unlatch_s"]),
            f0(door["stop_deg"]), f2(door["t_to_stop_s"])))
    A('''<p>From the switch to a fully open door takes %s s, which is %s m of flight at %s m/s, so the water starts to
fall over the zone. The servo can pull %s times the force the pin needs, and still %s times with its torque halved and
the worst friction we expect.</p>''' % (
        f2(door["command_to_open_s"]), f1(door["distance_at_14ms_m"]), f0(crL["V_rec"]), f1(sv["margin_start_nom"]),
        f1(sv["margin_derated50_worst"])))
    A(F("drain", "analysis/release/fig/release_drain_mass_time.png", width="48%", cls="right",
        cap="Water left in the bottle against time for the drain cases (rounded entry, M5-1 vent), with the 15 s and "
            "10 g limits."))
    A('''<p>Without a vent the flow glugs and the bottle takes %s s to empty. Our vent is %s holes of Ø%s mm under a
low-pressure umbrella flap (%s mm² open). Even with this vent, a sharp-edged outlet bore gave %s s in our drain model,
above the %s s we had set ourselves. Rounding the bore entry raises the discharge coefficient from about %s to %s, and
the model now gives %s s at 1 g (%s). If the aircraft is at 0.8 g during the drop it takes %s s, so the pilot should
hold level flight. The bottle then holds %s g at 0° pitch and %s g at 3°, under our %s g limit. As a hand check we
treat the bottle as a straight-sided tank with the same volume and starting head (<i>h</i><sub>0</sub> = %s mm,
outflow speed √(2gh<sub>0</sub>) = %s m/s at the start):</p>''' % (
        f1(RL["vent"]["no_vent_t_s"]), vent["holes"], f0(vent["hole_d"]), f1(dr["vent_area_mm2"]),
        f1(dr["before_sharp_entry_nominal_t_s"]), f0(dr["limit_s"]), f1(RL["inputs"]["Cd_range"][0]),
        f1(nominal_drain["Cd"]), f1(dr["nominal_t_s"]), fig_("drain"), f1(dr["worst_t_s"]),
        f1(RL["residual"]["at"]["p0"]), f1(RL["residual"]["at"]["p3"]), f0(dr["residual_limit_g"]), f1(fo["head_mm"]), f2(v_out)))
    A(EQN("drain", mi("t"), mo("≈"), fr(mr(mn("2"), mo("&#8290;"), sb("V", "w")),
                                     mr(sb("C", "d"), mo("&#8290;"), sb("A", "o"), mo("&#8290;"), sq(mn("2"), mi("g"), sb("h", "0")))), EQ,
          fr(mr(mn("2"), X, sci(V_w), U("m³")), mr(mn(f1(nominal_drain["Cd"])), X, sci(A_o), U("m²"), X, Q(f2(v_out), "m/s"))),
          EQ, Q(f1(t_hand), "s")))
    A('''<p>The hand value is shorter than the model because it leaves out the pressure drop across the vent and the
slow trickle of the last few grams. We design with the model value and will time the real drain on the bench.</p>''')

    # ---------- 7.4 why this release ----------
    V = {v["name"]: v for v in OPT["valves"]}
    vs = [v for v in OPT["valves"] if v["score"] is not None]
    best, nxt = vs[0], sorted({v["score"] for v in vs[1:]}, reverse=True)[0]
    w = OPT["criteria_weights"]
    bt, po = OPT["containers"]["bottle"], OPT["containers"]["pouch"]
    A('<h3>7.4 Why a pin-latched trap door and a bottle</h3>')
    A(F("margins", "analysis/release/fig/release_margins.png", width="48%", cls="right",
        cap="Release and seal margins (capability divided by demand). Every item is at least 1 with the M5-1 vent, the "
            "rounded bore and 0.4 mm gasket squeeze; the red bars are the options we dropped."))
    A(F("vent", "analysis/release/fig/release_vent_check.png", width="48%", cls="right",
        cap="Drain time against vent area for four opening pressures of the vent flap. Above about %s mm² of open area "
            "the vent no longer slows the drain." % f1(RL["vent"]["area_for_5pct_loss_mm2"])))
    A('''<p>Before choosing, we compared seven ways to open the outlet with one servo, and two more ideas we ruled out
early (%s). We scored each concept from 1 to 5 on what matters in this competition and weighted the scores: no leak
until the command (%d), mass (%d), opening every time (%d), full bore (%d), simplicity and cost (%d), re-arming in
under 2 minutes (%d) and staying open after the landing (%d). The pin-latched trap door came first with %d of 100; the
next best scored %d. The main reason is the leak case. A leak before the release scores zero, and in the trap door the
water load sits on a steel pin and the hinge, so the servo never holds the water back and a twitch cannot open it.
The door also clears the whole Ø%s mm bore, with nothing left in the stream, and the servo only pulls one pin in a
straight line, which still works when everything is wet. These scores are our own judgement from the concept stage,
not test results; the 20-cycle bench test with a full bottle will check the choice.</p>''' % (
        tab_("options"), w["leak_tight"], w["mass"], w["opens_every_time"], w["full_bore"], w["simple_cheap"],
        w["rearm_120s"], w["open_after_landing"], best["score"], nxt, f0(RI["outlet"]["bore_d"])))
    A('''<p>We also looked at a 1 L spout pouch in place of the bottle. On paper the pouch is lighter (about %d g against
%d g for the bottle, both estimates) and, because it collapses as it empties, it needs no vent. We still chose the
bottle. A soft pouch needs a cradle to hold it, which takes back part of the saving, and it is harder to hold and seal
in a 10 g landing. The stock spouts we could find are %d or %d mm, which drained in %s s and %s s in our concept
estimate, and folds in the pouch can close before it is empty and trap water, which counts against the score. Pouches
are sold in lots of 100 or more, and we could not be sure of delivery before 10 December. A bottle costs ₹%s in any
shop, is rigid, and has a shape we can measure and model exactly.</p>''' % (
        po["mass_g_est"], bt["mass_g_est"], po["spout_mm"][0], po["spout_mm"][1], f0(po["drain_s_concept"][0]),
        f1(po["drain_s_concept"][1]), bt["cost_inr"].replace("-", " to ")))
    A(T("options", "Release mechanisms and containers we compared (concept study; scores are our judgement, not tests).",
        ["Option", "Score /100", "Result"],
        [(E(v["name"]), str(v["score"]) if v["score"] is not None else "ruled out",
          E(v["verdict"]).replace("-", "–") if v["score"] is None or v is not best else E(v["verdict"]))
         for v in OPT["valves"]] +
        [(E(po["name"]), "–",
          "lighter, needs no vent; but needs a cradle, slow stock spouts, folds can trap water, supply risk")],
        "opts", num=(1,)))
    A('<h3>7.5 Leakage prevention</h3>')
    A('''<p>Any visible leak before the commanded release scores zero, so we gave every leak path a closure and a test
(%s). The worst load on the door seal is a 10 g belly landing with a full bottle. The water pressure at the outlet
is then given by %s. The gasket at 0.4 mm squeeze holds %s kPa, which gives the margin in %s.</p>''' % (
        tab_("leaks"), eq_("p10"), f0(fo["seal_holds_to_kPa_recommended"]), eq_("seal")))
    A(EQN("p10", mi("p"), EQ, mi("n"), mo("&#8290;"), sb("ρ", "w"), mo("&#8290;"), mi("g"), mo("&#8290;"), sb("h", "0"), EQ,
          mn("%d" % hyd10["n"]), X, Q(f0(rho_w), "kg/m³"), X, Q(f2(G0), "m/s²"), X, Q(f4(h0), "m"), EQ, Q(f2(p10 / 1000), "kPa")))
    A(EQN("seal", mt("seal margin"), EQ, fr(sb("p", "seal"), mi("p")), EQ,
          fr(Q(f0(fo["seal_holds_to_kPa_recommended"]), "kPa"), Q(f2(hyd10["pressure_kPa"]), "kPa")), EQ, mn(f1(fo["seal_margin_10g"]))))
    A(T("leaks", "Leak paths, how each is closed, and the test.", ["Leak path", "How it is closed", "Test"], [
        ("Outlet and door", "door gasket at 0.4 mm squeeze, preload %s N, holds %s kPa; margin %s at a 10 g belly landing (%s at ultimate load)" % (
            f1(fo["preload_recommended_N"]), f0(fo["seal_holds_to_kPa_recommended"]), f1(fo["seal_margin_10g"]), f1(fo["seal_margin_10g_ult"])),
         "T1: tilt 90° four ways; T3: 10 g drop"),
        ("Flange through the bottle wall", "moulded flange, outer gasket, clamp nut", "T2: 30 min standing, dry tissue"),
        ("Cap and vent", "seal ring in the cap; the umbrella flap closes under inside pressure", "T4: squeeze bottle to 5 kPa"),
        ("Door opened by mistake", "latch pin plus a second safety pin with a red flag, pulled only just before the main-round launch", "pre-flight checklist"),
        ("Sun soak (warm water expands)", "fill late and keep in the shade; the thin PET wall flexes", "T5: 30 min in the sun"),
        ], "kv3"))

    # ---------- 8 CG ----------
    cgrange = CG["range"]
    A(H2("8. Weight build-up and centre-of-gravity management"))
    A(T("mass", "Mass build-up (estimate, nothing weighed yet).", ["Group", "Mass (g)"],
        [(E(k), f1(v)) for k, v in mass["groups_g"].items()] +
        [("Empty aircraft, reservoir and release included", f1(mass["empty_g"])),
         ("Water, 1000 mL", f1(mass["water_g"])), ("Loaded aircraft", f1(mass["loaded_g"]))],
        "mass", num=(1,), total=(len(mass["groups_g"]), len(mass["groups_g"]) + 2)))
    A('''<p>The masses in %s come from the CAD bodies at our design densities plus catalogue masses for the
electronics. Since the water is about %s %% of the loaded mass, we placed its centre on the empty CG. The loaded CG
then follows from the moment sum in %s.</p>''' % (tab_("mass"), f0(water_share), eq_("cg")))
    A(EQN("cg", sb("x", "cg,loaded"), EQ, fr(mr(m_e, mo("&#8290;"), sb("x", "e"), mo("+"), m_w, mo("&#8290;"), sb("x", "w")),
                                             mr(m_e, mo("+"), m_w)), EQ,
          fr(mr(Q(f1(mass["empty_g"]), "g"), X, Q(f1(mass["cg_empty_x_mm"]), "mm"), mo("+"), Q(f1(mass["water_g"]), "g"), X,
                Q(f1(mass["water_centroid_x_mm"]), "mm")), Q(f1(mass["loaded_g"]), "g")), EQ, Q(f1(mass["cg_loaded_x_mm"]), "mm")))
    A('''<p>The CG is at X = %s mm empty and %s mm loaded. During the drain it moves from %s mm to at most %s mm and ends
at %s mm (%s). All of these lie inside the band we allow, X = %s to %s mm, which corresponds to a static margin of 15
to 5 %%. The lowest static margin during the drain is %s %%, or %s %% if we allow for the free surface of the moving
water. The first slosh mode (about %s Hz when half full) is well away from the short-period frequency, so we do not
need baffles. For trimming, the battery slides on its tray: 10 mm of travel moves the empty CG by %s mm. Before
every flight we balance the aircraft on two fingertips at the CG marks under the wing (%s).</p>''' % (
        f1(mass["cg_empty_x_mm"]), f1(mass["cg_loaded_x_mm"]), f1(cgr["x_cg_start"]), f1(cgr["x_cg_max"]), f1(cgr["x_cg_end"]),
        fig_("cgtime"), f1(cgrange["x_fwd_SM15"]), f1(cgrange["x_aft_SM5"]), f1(cgr["SM_min_pct"]), f1(cgr["SM_eff_min_pct"]),
        f1(RL["slosh"]["f_long_half_Hz"]), f2(CG["battery"]["dx_cg_per_10mm_empty"]), fig_("cgside")))
    A(F2(("cgside", "analysis/cg/fig/cg_side_view.png",
           "Side view with the main masses (circle area proportional to mass), the empty, loaded and mid-drain CG and "
           "the allowed CG band; X is measured aft of the wing leading edge."),
          ("cgtime", "analysis/release/fig/release_cg_time.png",
           "Aircraft CG and water centre during the drain. The CG moves %s mm at most." % f1(cgr["cg_travel_mm"]))))

    # ---------- 9 manufacturing ----------
    lt = MF["laser"]["total"]; pt = MF["prints"]["total"]; co = MF["cost"]
    A(H2("9. Manufacturing and photographs of the model"))
    A(F("gantt", "analysis/manufacturing/fig/build_gantt.png",
        "Build schedule for (a) a team of two and (b) a team of four, about %s hours of work in total." % f0(MF["build"]["total_labour_h"]),
        width="50%", cls="right"))
    A('''<p>Every wooden part is its own flat component in the CAD model, so the laser files come straight from it: %d
parts on %d sheets, %s m of cutting, about %s h on a workshop laser. Each part has its name engraved on it. Tabs and
slots make the parts self-locating, and printed jigs on a pinned base hold the pod and wing parts square, so nothing
has to be measured during the build (%s). We print %d pieces: %s kg of PLA for jigs and %s g of PETG for flight parts,
about %s h of printing. We estimate about %s hours of work, or %s working days for a team of two (%s). The estimated
cost is ₹%s including %s %% contingency, with Robu.in placeholder prices.</p>''' % (
        lt["parts"], lt["sheets"], f0(lt["cut_m"]), f1(lt["time_h_fast_nom_slow"][1]), fig_("flow"), pt["pieces"],
        f2(pt["filament_PLA_g"] / 1000), f0(pt["filament_PETG_g"]), f0(pt["print_h"]), f0(MF["build"]["total_labour_h"]),
        MF["build"]["team2"]["calendar_days"], fig_("gantt"), "{:,}".format(co["total_inr"]), co["contingency_pct"]))
    A(F2(("flow", "analysis/manufacturing/fig/build_process_flow.png",
           "Build process for the laser-cut balsa kit on printed jigs (stages 1 to 9), with the quality check that closes each stage."),
          ("jig", "aircraft/model/img/jig_base_iso.png",
           "Printed jigs on the pinned jig base (CAD): pod formers and sides drop onto the pins.")))
    A('<p>The photographs below will show the real aircraft being built; the renders above are from CAD.</p>')
    A('<div class="photos">%s</div>' % "".join('<div class="photo">%s (to be inserted)</div>' % t for t in (
        "Photo 1: laser-cut parts laid out, names engraved", "Photo 2: pod sides laminated on the jig base",
        "Photo 3: bottle in its saddles with the release unit", "Photo 4: wing ribs on the spar in the cradles")))

    # ---------- 10 safe operation ----------
    A(H2("10. Safe operation, risks and tests"))
    A('''<p>One team member reads the checklist in %s aloud before every flight, and another does each step. %s lists
the risks we see and what we do about them.</p>''' % (tab_("check"), tab_("risks")))
    A(T("check", "Pre-flight checklist.", ["Step", "Done"], [
        ("Battery at 12.4 V or more; LiPo kept in a fire-safe bag until fitted; CG on the marks", "☐"),
        ("Range check (receiver mode, no mixes); failsafe test: switch the transmitter off, the motor stops and the surfaces go to neutral", "☐"),
        ("All five servos move the right way; release servo latches; door closed; safety pin with red flag in", "☐"),
        ("Reservoir filled by the organisers, cap tight, outside dry; judges inspect the reservoir, mounting and release", "☐"),
        ("Wing bands (8 per side) and booms checked; propeller and spinner tight; take-off zone clear", "☐"),
        ("Main round only: remove the safety pin, show it to the judge, then launch", "☐"),
        ], "check"))
    A(T("risks", "Risks and how we reduce them.", ["Risk", "Effect", "What we do"], [
        ("Weak hand launch at %s kg" % f1(mass["loaded_g"] / 1000), "stall, crash", "practise throws of %s m/s or more with a dummy of the same mass; full throttle; launch into the wind" % f1(la["min_throw_rho115"])),
        ("Leak before the release", "zero score", "gasket margin %s, safety pin, tests T1 to T5" % f1(fo["seal_margin_10g"])),
        ("Release does not open", "no main-round score", "servo margin %s, pin travel margin %s, 20-cycle bench test" % (f1(sv["margin_derated50_worst"]), f2(sv["travel_margin"]))),
        ("Signal loss", "fly-away", "failsafe cuts the throttle; we stay clear of the organisers' area; the safety pilot may take over"),
        ("Hard landing", "damage", "FEA margins of at least %s; laser kit and jigs for repairs; spare parts carried" % f1(fea_min_built)),
        ], "kv3"))
    A('''<p>Before the zonal round we will do a throw test with a %s kg dummy, measure the static thrust with a fresh
pack (T/W ≤ 1.5), run the leak tests T1 to T5, run the release 20 times on the bench with a full bottle (drain time
and water left), and check the CG empty and loaded. The first flights will be empty, then with 500 mL, then with the
full 1 L.</p>''' % f1(mass["loaded_g"] / 1000))

    # ---------- 11 team + references ----------
    A(H2("11. Level of team expertise"))
    A('<p>[Team members and their roles (design, build, pilot, analysis); RC aircraft built and flown before; '
      'competitions entered. To be completed by the team.]</p>')
    A('<h2 class="refs">References</h2><ol class="refs">%s</ol>' % "".join("<li>%s</li>" % r for r in [
        "Boeing, IITs and KIIT, <i>National Aeromodelling Competition 2026-27, Zonal Round Problem Statement</i>.",
        "M. Drela, H. Youngren, <i>AVL 3.52</i>, MIT, 2025; M. Drela, <i>XFOIL 6.99</i>, MIT.",
        "C. A. Lyon, A. P. Broeren, P. Giguère, A. Gopalarathnam, M. S. Selig, <i>Summary of Low-Speed Airfoil Data</i>, vol. 3, SoarTech, 1998.",
        "Forest Products Laboratory, <i>Wood Handbook</i>, FPL-GTR-190, USDA, 2010; <i>Handbook of Finnish Plywood</i>, 2002.",
        "D. P. Raymer, <i>Aircraft Design: A Conceptual Approach</i>, 6th ed., AIAA, 2018; R. C. Nelson, <i>Flight Stability and Automatic Control</i>, 1998.",
        "14 CFR Part 23, §§ 23.333, 23.341 (V-n and gust loads); MIL-F-8785C flying qualities.",
        "UIUC Propeller Data Site, APC Thin Electric 10 × 5 and 9 × 6; DYS D2830 test sheet.",
        "D. Legendre, “Fluid dynamics of airtanker firefighting,” <i>Annu. Rev. Fluid Mech.</i> 56, 2024; Air Tractor AT-802F FRDS brochure.",
        "H. N. Abramson (ed.), <i>The Dynamic Behavior of Liquids in Moving Containers</i>, NASA SP-106, 1966.",
        "Dassault Systèmes, <i>SOLIDWORKS Simulation and Flow Simulation 2026</i> technical reference.",
        "Our analysis page with all data and scripts: %s" % ANALYSIS_URL]))
    A('</body></html>')
    return "\n".join(H), D


def to_pdf(doc_html):
    open(os.path.join(OUT, "abstract.html"), "w", encoding="utf-8").write(doc_html)
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                    "--print-to-pdf=" + pdf, src], check=True, timeout=180, capture_output=True)


def read_pages(titles):
    """First page (after the cover) on which each section title appears."""
    from pypdf import PdfReader
    import unicodedata
    txt = [" ".join(unicodedata.normalize("NFKC", pg.extract_text()).split()) for pg in PdfReader(pdf).pages]
    return {t: next((str(i + 1) for i in range(1, len(txt)) if " ".join(t.split()) in txt[i]), "") for t in titles}


browsers = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "google-chrome", "chromium", "msedge",
]
exe = next((path for browser in browsers if (path := shutil.which(browser))), None)
if exe is None:
    sys.exit("Install Chrome, Chromium or Edge to build the abstract PDF.")
pdf = os.path.join(OUT, "NAC26_Abstract.pdf")
src = (Path(OUT) / "abstract.html").as_uri()

html1, d1 = build(None)
prev = dict(d1.num); prev["sections"] = d1.sections
html2, d2 = build(prev)
assert d1.num == d2.num, "numbering changed between passes"
for _ in range(3):                         # contents page numbers: build, read back, rebuild until stable
    to_pdf(html2)
    got = read_pages(d2.sections + ["References"])
    if got == PAGES:
        break
    from pypdf import PdfReader as _R
    if "Contents" in _R(pdf).pages[1].extract_text():
        WARN.append("contents list runs over the cover page")
    PAGES.clear(); PAGES.update(got)
    html2, d2 = build(prev)
for tag in ("Figure ?", "Table ?", "Eq. (?)"):
    if tag in html2:
        WARN.append("unresolved reference: " + tag)

# captions list
with open(os.path.join(FIG, "CAPTIONS.md"), "w", encoding="utf-8") as fc:
    fc.write("# Figures used in the abstract (generated by make_abstract.py)\n\n| Fig. | File | Source | Caption |\n|---|---|---|---|\n")
    for n, k, src, cap in d2.figs:
        fc.write("| %d | `fig/%s%s` | `%s` | %s |\n" % (n, k, os.path.splitext(src.split(", ")[0])[1], src, cap))

# ---------------------------------------------------------------- checks
for w in WARN:
    print("CHECK:", w)
print("equations %d, figures %d, tables %d" % (d2.n["eq"], d2.n["fig"], d2.n["tab"]))
try:
    from pypdf import PdfReader
    n = len(PdfReader(pdf).pages)
    w, h = [float(x) for x in PdfReader(pdf).pages[0].mediabox[2:]]
    print("PDF %s: %d pages, %.0f x %.0f pt (A4 = 595 x 842)%s" % (pdf, n, w, h, "  ** OVER 15 PAGES **" if n > 15 else ""))
except Exception as e:
    print("PDF written; page check failed:", e)
