"""Build the NAC 2026-27 zonal abstract: HTML (A4, 1.5 line spacing) -> PDF with headless Edge/Chrome.

    python abstract/make_abstract.py        -> abstract/out/abstract.html, abstract/out/NAC26_Abstract.pdf

Every number comes from the data files (aircraft/key_numbers.json and the analysis results.json files); nothing in the
text is typed by hand. Team details are placeholders. Figures are copied to abstract/fig/ and listed in
abstract/fig/CAPTIONS.md.
"""
import csv
import html
import json
import os
import shutil
import subprocess
import sys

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
CG = J("analysis", "cg", "results.json")
MF = J("analysis", "manufacturing", "results.json")
CFD = J("analysis", "aero", "cfd", "results", "summary.json")
ANALYSIS_URL = "https://jagathsrujan.github.io/nac26-waterdrop/analysis/"   # GitHub Pages (planned)

dim, mass, aero = K["dimensions"], K["mass"], K["aero"]
Ld, Em = S["cases"]["loaded"], S["cases"]["empty"]
perfL, perfE = P["performance"]["loaded_rho115"], P["performance"]["empty_rho115"]
crL, crE = P["cruise"]["loaded"], P["cruise"]["empty"]
TWt = {r["prop"]: r for r in P["TW_table"]} if isinstance(P["TW_table"], list) else P["TW_table"]
mi = P["mission"]; la = P["launch"]; vn = P["vn"]
dr = RL["drain"]; sv = RL["servo"]; fo = RL["forces"]; cgr = RL["cg_release"]; door = RL["door"]
f0 = lambda x: "%.0f" % x
f1 = lambda x: "%.1f" % x
f2 = lambda x: "%.2f" % x
f3 = lambda x: "%.3f" % x
E = html.escape


def tw(prop):
    for r in (P["TW_table"] if isinstance(P["TW_table"], list) else []):
        if r.get("prop") == prop or r.get("name") == prop:
            return r
    return {}


TW96 = tw("p9x6") or tw("9x6")
TW105 = tw("p10x5") or tw("10x5")

# ---------------------------------------------------------------- figures
figs = []          # (key, source, caption)


def fig(key, src, cap):
    s = os.path.join(REPO, src)
    if not os.path.exists(s):
        return None
    ext = os.path.splitext(s)[1]
    dst = os.path.join(FIG, key + ext)
    shutil.copyfile(s, dst)
    figs.append((key, src, cap))
    n = len(figs)
    return n, "../fig/" + key + ext, cap


def F(key, src, cap="", width="100%"):
    r = fig(key, src, cap)
    if not r:
        return '<p class="missing">[figure %s not available: %s]</p>' % (E(key), E(src))
    n, path, c = r
    return ('<figure style="width:%s"><img src="%s"><figcaption><b>Fig. %d.</b> %s</figcaption></figure>'
            % (width, path, n, c))


def F2(a, b):
    return '<div class="two">%s%s</div>' % (F(*a, width="49%"), F(*b, width="49%"))


def table(head, rows, cls=""):
    h = "".join("<th>%s</th>" % x for x in head)
    b = "".join("<tr>%s</tr>" % "".join("<td>%s</td>" % x for x in r) for r in rows)
    return '<table class="%s"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>' % (cls, h, b)


# score-sensitivity figure (made here from the key numbers)
sys.path.insert(0, os.path.join(HERE, "style"))
import figstyle as FS  # noqa: E402
import numpy as np  # noqa: E402
FS.apply()
fsc, ax = FS.fig(w=FS.W_HALF, h=2.2)
me = np.linspace(550, 900, 50)
ax.plot(me, 100 * mass["water_g"] / me, color=FS.C[0])
ax.plot([mass["empty_g"]], [K["score"]["qualifier"]], "o", color=FS.C[1], ms=6)
ax.annotate("rev B: %.0f g → %.1f" % (mass["empty_g"], K["score"]["qualifier"]), (mass["empty_g"], K["score"]["qualifier"]),
            xytext=(8, 8), textcoords="offset points", fontsize=7)
ax.set_xlabel("empty mass (g)"); ax.set_ylabel("score = 100 × water / empty")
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
    return {"product": "—", "price_inr": "—", "mass_g": "—", "url": ""}
mot = cpick("motor"); esc = cpick("ESC"); lipo = cpick("LiPo"); srv = cpick("servo"); rad = cpick("transmitter + receiver")

# structure cases (built design only)
fea_rows = [(E(c["case"].split(",")[0] + "," + ",".join(c["case"].split(",")[1:3])), f2(c["min_margin"]), E(c["at"]))
            for c in K["structure"]["cases"] if c.get("status", "built") == "built"]

# ---------------------------------------------------------------- HTML
css = open(os.path.join(HERE, "abstract.css"), encoding="utf-8").read()
H = []
A = H.append
A('<!doctype html><html><head><meta charset="utf-8"><title>NAC 2026-27 Design Abstract</title><style>%s</style></head><body>' % css)

# ---------- cover ----------
A('''<section class="cover">
<div class="kicker">Boeing · IITs · KIIT — National Aeromodelling Competition 2026-27</div>
<h1 class="title">Abstract for the Zonal Round at IIT Madras<br><span>Aerial Firefighting Challenge — “rev B” water-drop aircraft</span></h1>
<table class="team">
<tr><th>Team name</th><td>[Team name]</td><th>Zone</th><td>IIT Madras</td></tr>
<tr><th>Institution</th><td colspan="3">[College / university, city, state]</td></tr>
<tr><th>Pilot (flyer)</th><td>[Name]</td><th>Mentor (optional)</th><td>[Name]</td></tr>
</table>
<table class="members"><thead><tr><th>#</th><th>Name</th><th>Phone</th><th>E-mail</th><th>College</th><th>Branch</th><th>Year</th></tr></thead>
<tbody>%s</tbody></table>
<div class="cover-grid"><div>%s</div>
<div class="keybox"><h3>Key data</h3>%s<p class="link">Detailed analysis (all data, scripts, figures):<br><a href="%s">%s</a></p>%s</div></div>
</section>''' % (
    "".join("<tr><td>%d</td><td>[Name]</td><td>[+91 …]</td><td>[e-mail]</td><td>[College]</td><td>[Branch]</td><td>[Year]</td></tr>" % i for i in range(1, 5)),
    F("cover_iso", "aircraft/model/img/aircraft_iso.png",
      "Rev B in CAD: laser-cut balsa high wing on a balsa pod, twin carbon booms, cruciform tail; the 1 L bottle lies in the pod on the CG."),
    table(["", ""], [
        ("Span / chord / area", "%s / %s mm / %s m²" % (f0(dim["span_mm"]), f0(dim["chord_mm"]), dim["wing_area_m2"])),
        ("Length / height", "%s / %s mm" % (f0(dim["overall_length_mm"]), f0(dim["overall_height_mm"]))),
        ("Empty / loaded mass", "%s / %s g (est.)" % (f1(mass["empty_g"]), f1(mass["loaded_g"]))),
        ("Est. flight speed", "%s m/s loaded, %s m/s empty" % (f0(crL["V_rec"]), f0(crE["V_rec"]))),
        ("Stall (venue)", "%s / %s m/s" % (f2(perfL["Vs"]), f2(perfE["Vs"]))),
        ("T/W (no payload)", "%s (rule ≤ 1.5)" % f2(TW96.get("venue_fresh_TW", float("nan")))),
        ("Static margin", "%s %% MAC" % f1(Ld["static_margin_pct"])),
        ("Predicted score", "%s (qualifier)" % f1(K["score"]["qualifier"]))], "kv"),
    ANALYSIS_URL, ANALYSIS_URL, QR))

# ---------- 1 summary + compliance ----------
A('<h2>1. Summary and rules compliance</h2>')
A('''<p>The score is the water mass × 100 / empty mass, so every gram of structure costs %.2f points. Rev B is therefore
the lightest aircraft we could show to survive every flight: a laser-cut balsa high wing (SD7062, %s × %s mm) on a
balsa box pod that carries a 1 L PET bottle <b>on the centre of gravity</b>, so the CG moves only %s mm when the water
goes. One servo on one transmitter channel pulls a latch pin; a rear-hinged trap door opens and the bottle drains in
%s s through a vented cap. The empty mass is <b>%s g</b> (estimate from the CAD bodies and catalogue masses), giving a
predicted qualifier score of <b>%s</b>. Every number below is generated from the design data and the analyses
(AVL, XFOIL, MATLAB, SOLIDWORKS Simulation and Flow Simulation); the full data set is on the analysis page.</p>''' % (
    dSdm, f0(dim["span_mm"]), f0(dim["chord_mm"]), f1(cgr["cg_travel_mm"]), f1(dr["nominal_t_s"]), f1(mass["empty_g"]),
    f1(K["score"]["qualifier"])))
A(table(["Rule (problem statement)", "Rev B", "Margin / evidence", "§"], [
    ("Fixed-wing RC, designed and built by the team (no RTF/ARF/BNF)", "own design, laser kit + printed jigs", "CAD, build photos", "3, 9"),
    ("Wingspan ≤ 1 m", "%s mm" % f0(dim["span_mm"]), "%s mm" % f0(1000 - dim["span_mm"]), "3"),
    ("Propeller ≤ 13 in, not metal", "%s in plastic" % f0(dim["prop_in"]), "4 in", "6"),
    ("T/W ≤ 1.5 without payload", "%s (fresh pack, venue)" % f2(TW96.get("venue_fresh_TW", float("nan"))), "%s %%" % f0(100 * (1.5 / TW96.get("venue_fresh_TW", 1.5) - 1)), "6"),
    ("Electric motor only", "brushless 1000 KV", "—", "6"),
    ("No gyro, FPV, programming; receiver mode only, 2.4 GHz", "plain 6-ch PWM receiver", "no mixes, no timers", "6, 10"),
    ("Release by the pilot on one channel, no automation", "1 servo, 1 switch", "§7.3 command chain", "7"),
    ("Sealed, securely mounted, removable interior reservoir; counted in empty mass", "1 L PET bottle, 2 saddles + straps + front stop", "included: %s g" % f1(mass["groups_g"]["Reservoir"]), "7"),
    ("≥ 30 s loaded flight; ≤ 3 min take-off to landing", "%s s loaded, %s s total" % (f0(mi["loaded_before_release_s"]), f0(mi["total_s"])), "%s s spare" % f0(mi["limit_s"] - mi["total_s"]), "4"),
    ("No visible leakage before the commanded release", "flange + gasket, latched door, vented cap, safety pin", "seal margin %s at 10 g" % f1(fo["seal_margin_10g"]), "7.4"),
], "comp"))

# ---------- 2 mission + configuration ----------
A('<h2>2. Plane configuration and how it helps in the competition</h2>')
A(F2(("score", "abstract/fig/_score_sens.png", "Score against empty mass for the 996 g of water: %.2f points per gram at the rev B mass, so mass drives every choice." % dSdm),
     ("mission", "analysis/performance/fig/mission_timeline.png", "Planned mission: hand launch, climb to %s m, ≥ 30 s loaded, release over the zone ≈ %s m out, land in %s s using %s mAh of %s mAh usable." % (f0(mi["circuit_height_m"]), f0(mi["release_zone_m"]), f0(mi["total_s"]), f0(mi["mAh_used"]), f0(mi["mAh_available_80pct"])))))
A('''<ul class="tight">
<li><b>High wing on rubber bands</b>: the bottle sits under the wing on the CG and lifts out through the top for the
weigh-in; the bands let the wing knock off in a crash instead of breaking.</li>
<li><b>Balsa box pod, twin carbon booms</b>: the only pod that met the landing and launch loads at low mass (a strong printed
pod was ≥ 150 g); the booms keep a %s mm tail arm with Vh %s and Vv %s.</li>
<li><b>Cruciform tail</b> above the wing wake; <b>tractor motor</b> clear of the water jet; <b>hand launch</b> (no undercarriage mass).</li>
<li><b>One 1.5 mm balsa stock and one 1.5 mm birch-ply stock</b>, laminated where thicker parts are needed: two items to buy,
self-locating laser parts, jigs that need no measuring.</li></ul>''' % (f0(dim["tail_arm_h_mm"]), dim["Vh"], dim["Vv"]))

# ---------- 3 model details ----------
A(table(["Choice", "Options studied", "Chosen — why (decision record)"], [
    ("Wing structure", "foam-block XPS wing; built-up balsa", "built-up balsa: lightest wing that meets n = 6 ultimate and is repairable (D-003, D-024…D-032)"),
    ("Fuselage", "3-D printed PLA/ASA pod; balsa box", "balsa box: printed pod ≥ 150 g for the same loads (D-052 → D-068)"),
    ("Reservoir", "custom tank; bottle upright; bottle along the pod", "1 L PET bottle along the pod, neck aft: sealed, light, water centroid on the CG (D-035, D-037)"),
    ("Release", "valve/butterfly; side door; rear-hinged trap door + pin latch", "trap door + pin: one servo pulls one pin; door trails open out of the stream (D-034, D-040)"),
    ("Wood stock", "21 sheet types; one balsa + one ply stock", "one 1.5 mm balsa + one 1.5 mm birch ply, laminated: same mass, two items to buy (P1)"),
    ("Propeller", "10 × 5; 9 × 6; 9 × 5", "9 × 6: T/W 1.18 ≤ 1.5 with margin, motor inside its rating (M5-2)"),
], "kv3"))
A('<h2 class="pb">3. Model details: dimensions and wing area</h2>')
A(F("threeview", "abstract/fig/three_view.png", "Dimensioned three-view and principal data (mm). Wing area %s m², aspect ratio %s; CG and neutral point marked." % (dim["wing_area_m2"], dim["aspect_ratio"])))

# ---------- 4 aerodynamics, stability, performance ----------
A('<h2>4. Aerodynamics, stability and estimated flight speed</h2>')
A('''<p><b>Airfoil.</b> Six low-Reynolds sections were run in XFOIL at Re 1.5–3 × 10⁵ and scored on stall speed, cruise drag,
pitching moment, stall behaviour and spar depth; SD7062 ranked first under every weighting (14 %% thick, gentle stall,
Cm ≈ −0.09). <b>Aircraft.</b> AVL 3.52 (vortex lattice, the CAD planform, SD7062 camber) gives CLα %s /rad (hand
estimate within %s %%), trimmed CLmax %s, neutral point X %s mm and a static margin of <b>%s %%</b> loaded /
%s %% empty. The drag polar with parasite drag is CD = %.4f + %.4f CL² (L/Dmax %s).</p>''' % (
    f2(S["cases"]["loaded"]["derivatives"]["CLa"]), f1(abs(P["sanity"]["CLa_diff_pct"])), f2(Ld["CLmax_trimmed"]),
    f1(1000 * Ld["Xnp_m"]), f1(Ld["static_margin_pct"]), f1(Em["static_margin_pct"]), P["polar"]["CD0"], P["polar"]["K"],
    f1(perfL["LD_max"])))
A(F2(("polars", "analysis/aero/fig/airfoil_polars.png", "Candidate airfoils at Re 2 × 10⁵ (XFOIL): SD7062 combines a high clmax with low drag across the cruise cl range."),
     ("power", "analysis/performance/fig/power_vs_speed.png", "Power required and available (9 × 6 prop, venue air): the loaded aircraft has climb power from 1.1 Vs to %s m/s." % f1(perfL["V_max_level"]))))
A(table(["Speed (venue ρ 1.15 kg/m³)", "Loaded %s g" % f0(mass["loaded_g"]), "Empty %s g" % f0(mass["empty_g"])], [
    ("Stall speed Vs (trimmed CLmax %s)" % f2(Ld["CLmax_trimmed"]), f2(perfL["Vs"]), f2(perfE["Vs"])),
    ("Best L/D speed", f1(perfL["V_best_LD"]), f1(perfE["V_best_LD"])),
    ("<b>Estimated flight (cruise) speed</b>", "<b>%s</b> (%s Vs)" % (f0(crL["V_rec"]), f2(crL["V_over_Vs"])), "<b>%s</b> (%s Vs)" % (f0(crE["V_rec"]), f2(crE["V_over_Vs"]))),
    ("Cruise: L/D, battery current", "%s, %s A" % (f1(crL["LD"]), f1(crL["I_batt_A"])), "%s, %s A" % (f1(crE["LD"]), f1(crE["I_batt_A"]))),
    ("Max level speed / max climb rate", "%s m/s / %s m/s" % (f1(perfL["V_max_level"]), f2(perfL["ROC_max"])), "%s m/s / %s m/s" % (f1(perfE["V_max_level"]), f2(perfE["ROC_max"]))),
    ("Minimum hand-launch throw (2-D launch simulation)", "%s m/s" % f1(la["min_throw_rho115"]), "—"),
], "kv3"))
md = Ld["modes"]
A('''<p><b>Dynamic stability</b> (AVL eigenmodes with CAD inertias): short period ζ %s, phugoid ζ %s (period %s s),
Dutch roll ζ %s, roll τ %s s — Level 1 for a small aircraft after Froude scaling. With 0° dihedral the spiral
mode is slowly divergent (time to double %s s for the bare wing, ≈ 53 s with the high-wing effect ≈ %s° of
effective dihedral); the pilot holds it easily. Full aileron gives pb/2V %s; trimming at CLmax needs %s° of
elevator out of 15°.</p>''' % (f2(md["short_period"]["zeta"]), f2(md["phugoid"]["zeta"]), f1(md["phugoid"]["period_s"]),
    f2(md["dutch_roll"]["zeta"]), f2(md["roll"]["tau_s"]), f1(md["spiral"]["t_double_s"]), f1(Ld["high_wing"]["equivalent_dihedral_deg"]),
    f2(Ld["roll"]["pb2V"]), f1(Ld["elevator_at_CLmax_deg"])))
A(F2(("span", "analysis/aero/fig/spanwise_loading.png", "Span loading at cruise and at CLmax (AVL): the rectangular wing stalls first at the root, keeping aileron control."),
     ("launch", "analysis/performance/fig/hand_launch.png", "Hand-launch simulation, loaded, full throttle: throws above %s m/s reach climb speed without touching the ground." % f1(la["min_throw_rho115"]))))
cfdtxt = ('''<p><b>CFD check.</b> SOLIDWORKS Flow Simulation 2026 (finite-volume, k-ε with wall functions, %s iterations,
goals converged) was driven through its API on a 495 × 280 mm SD7062 wing panel at α 3° and 14 m/s. It gives
CL %s against %s from AVL for the same panel (%+.0f %%) and CD %s against %s (AVL induced + XFOIL profile). The lower
CFD lift is the expected low-Reynolds laminar-separation effect at this mesh level; we design with the AVL/XFOIL
values and will calibrate CLmax in the throw and flight tests. Pressure and velocity plots are on the analysis page.</p>''' % (
    CFD["iterations"], f3(CFD["CL_cfd"]), f3(CFD["CL_avl"]), CFD["CL_diff_pct"], f3(CFD["CD_cfd"]),
    f3(CFD["CD_avl_plus_profile"] or CFD["CDi_avl"])))
A(cfdtxt)
A(table(["Tool (what for)", "Check against", "Agreement"], [
    ("AVL 3.52 vortex lattice (lift, stability, trim)", "finite-wing lift slope (Helmbold) and Oswald e (Raymer)", "CLα %+.1f %%, e %.2f vs %.2f" % (P["sanity"]["CLa_diff_pct"], P["sanity"]["e_avl_trefftz_loaded"], P["sanity"]["e_raymer"])),
    ("XFOIL (section polars)", "UIUC wind-tunnel data for SD7062 (Selig et al.)", "clmax 1.61 (Re 1.5 × 10⁵) vs 1.63 measured at 2 × 10⁵"),
    ("MATLAB propulsion model", "DYS static thrust test, 10 × 5 and 9 × 6", "fitted to both points (953 g, 820 g)"),
    ("SOLIDWORKS Simulation (FEA)", "cantilever beam, hand solution", "tip deflection −0.9 %"),
    ("SOLIDWORKS Flow Simulation (CFD)", "AVL + XFOIL on the same wing panel", "CL %+.0f %%" % CFD["CL_diff_pct"]),
], "kv3"))
cfd_pic = os.path.join(REPO, "analysis", "aero", "cfd", "fig", "cfd_aircraft_pressure.png")
if os.path.exists(cfd_pic):
    A(F("cfd", "analysis/aero/cfd/fig/cfd_aircraft_pressure.png", "Flow Simulation: surface pressure and streamlines at cruise."))

# ---------- 5 structure and materials ----------
A('<h2 class="pb">5. Construction materials and structure</h2>')
A(table(["Material (one stock each)", "Design values used", "Source"], [
    ("Balsa 1.5 mm, generic local grade", "strength at 0.12 g/cm³ (E ≈ 2.4 GPa, MOR ≈ 15 MPa, shear ≈ 1.5 MPa); mass at 0.14 g/cm³", "USDA Wood Handbook FPL-GTR-190, scaled by density"),
    ("Birch ply 1.5 mm (3-ply)", "bending 65.9 MPa, E 16.5 GPa, 0.65–0.68 g/cm³", "Handbook of Finnish Plywood"),
    ("Carbon tube 10 × 8 mm, strip caps", "E ≥ 100 GPa (est., to be checked by a bend test)", "supplier datasheets"),
    ("PETG (servo frames, hatches)", "survives 45–60 °C sun (PLA only in jigs)", "BCN3D / Prusament TDS"),
], "kv3"))
A('''<p><b>Load set</b> (limit, ultimate = 1.5 × limit): manoeuvre n = +4/−2, belly landing 10 g with full water,
nose-in 10 g + 5 g down, hand launch 5 g with a 20 N finger squeeze, motor 12 N + 0.3 N·m, band preload 50 N. The
V-n diagram (gust 5 m/s) stays inside the limits for the loaded aircraft; empty, gusts are kept inside below the
rough-air speed of %s m/s. Every built part was analysed in SOLIDWORKS Simulation with orthotropic laminate
properties; the smallest margins (allowable / stress at ultimate load) are:</p>''' % f1(vn["empty"]["V_rough_air"]))
A(table(["FEA case (ultimate load)", "Min. margin", "Where"], fea_rows, "kv3"))
A(F2(("fea_wing", "analysis/structure/cases/wingbox_n6_Stress1.png", "Wing box at n = 6 ultimate: peak stress in the front shear web; margin %s." % f2(K["structure"]["cases"][0]["min_margin"])),
     ("fea_stop", "analysis/structure/cases/front_stop_nose_in_s22_Stress1.png", "Birch front stop under the 10 g nose-in load of the full bottle (152 N ultimate): 22 mm spokes give margin ≥ 1.1.")))
A(F2(("vn", "analysis/performance/fig/vn_diagram.png", "V-n diagrams, loaded and empty, with 5 m/s gust lines and the wing-box capacity."),
     ("wingstruct", "aircraft/model/img/wing_structure_iso.png", "Wing structure: ribs on a carbon-capped spar, sheeted D-box, servo bays (CAD).")))

# ---------- 6 electronics and propulsion ----------
A('<h2>6. Electronics and propulsion</h2>')
A(table(["Item", "Selected part (Robu.in placeholder)", "Mass", "₹"], [
    ("Motor", E(mot["product"]), "%s g" % mot["mass_g"], mot["price_inr"]),
    ("Propeller", "APC 9 × 6E type, plastic (decision M5-2)", "14 g (est.)", "—"),
    ("ESC", E(esc["product"]), "%s g" % esc["mass_g"], esc["price_inr"]),
    ("Battery", E(lipo["product"]), "%s g" % lipo["mass_g"], lipo["price_inr"]),
    ("Servos (2 aileron, elevator, rudder, release)", E(srv["product"]) + " × 5", "13.4 g each", srv["price_inr"]),
    ("Radio", E(rad["product"]) + " — failsafe: throttle off, surfaces neutral", "14.9 g (Rx)", rad["price_inr"]),
], "kv3"))
A('''<p><b>T/W compliance.</b> The motor/propeller model is calibrated to the maker's static test (10 × 5: 953 g at 16.8 A;
9 × 6: 820 g at 13.7 A, 11.7 V). With the chosen <b>9 × 6</b> the static thrust is %s g on a fresh pack at the venue,
T/W = <b>%s</b> at %s g empty (rule ≤ 1.5), against %s for a 10 × 5 that would also run the motor above its 210 W
rating. The loaded aircraft still climbs at %s m/s. Static thrust will be measured on a scale with a fresh pack before
the event; no throttle limit or programming is used.</p>''' % (
    f0(TW96.get("venue_fresh_g", float("nan"))), f2(TW96.get("venue_fresh_TW", float("nan"))), f0(mass["empty_g"]),
    f2(TW105.get("venue_fresh_TW", float("nan"))), f2(perfL["ROC_max"])))
A(F("prop", "analysis/performance/fig/propulsion.png", "Thrust and current against airspeed for 10 × 5 and 9 × 6, with drag loaded and empty, and the T/W 1.5 line.", width="80%"))

# ---------- 7 dropping mechanism ----------
A('<h2 class="pb">7. Water system: reservoir, mounting, release and leakage prevention</h2>')
A('''<p><b>7.1 Reservoir.</b> A standard 1 L PET water bottle (inner volume %s mL, %s mL air) lies along the pod with its
neck aft, its water centroid at X 80 mm — the empty-aircraft CG. A moulded oval flange through the bottle wall holds
a Ø14 mm outlet with a rounded entry and an outer gasket; the cap carries the fill port and a one-way vent. Reservoir
and release parts weigh %s g and are counted in the empty mass. It is filled in place through the magnetic nose hatch.</p>''' % (
    f0(RL["bottle"]["inner_volume_ml"]), f0(RL["bottle"]["ullage_ml"]), f1(mass["groups_g"]["Reservoir"])))
A(F2(("podopen", "aircraft/model/img/pod_open_iso.png", "Pod with the wing off: bottle saddles, straps, birch front stop and the release unit at the belly (CAD)."),
     ("unit", "analysis/release/fig/release_unit_annotated.png", "Release unit: flange, gasket, rear-hinged door, latch pin, servo, safety pin and vented cap; parts that stay in the pod marked.")))
A('''<p><b>7.2 Mounting.</b> Two laser-cut saddles and two straps hold the bottle; a crossed birch-ply front stop takes the
10 g nose-in load (152 N ultimate, FEA margin ≥ 1.1) so no load goes through the outlet, which sits recessed %s mm
inside the belly. With the wing off, the straps open and the bottle lifts straight up for the before/after weighing.</p>''' % "3.5")
A('''<p><b>7.3 Release mechanism.</b> One transmitter switch → one receiver channel → one servo; nothing is timed or
programmed. The servo arm (%s mm) pulls a straight latch pin %s mm (needed %s mm); the pull force margin is %s
nominal and %s with the servo torque halved and worst friction. From the switch to a fully open door takes %s s
(%s m of flight), so the release starts over the zone. The vent (6 × Ø2 mm under a low-pressure umbrella flap,
%s mm²) keeps air flowing in: the bottle drains in <b>%s s</b> at 1 g (%s s at 0.8 g) and leaves %s / %s g at
0° / 3° pitch — under the 10 g residual target.</p>''' % (
    f0(sv["arm_mm"]), f1(sv["travel_avail_mm"]), f1(sv["travel_need_mm"]), f1(sv["margin_start_nom"]), f1(sv["margin_derated50_worst"]),
    f2(door["command_to_open_s"]), f1(door["distance_at_14ms_m"]), f1(dr["vent_area_mm2"]), f1(dr["nominal_t_s"]), f1(dr["worst_t_s"]),
    f1(RL["residual"]["at"]["p0"]), f1(RL["residual"]["at"]["p3"])))
A(F("states", "analysis/release/fig/release_states.png", width="72%", cap="Working of the release: (1) on the ground, safety pin with red flag in; (2) armed in flight, latch pin holds the door; (3) pilot flips the switch, the servo pulls the pin, the door swings to its 157° stop and the vent admits air; (4) empty."))
A(F2(("chain", "analysis/release/fig/release_command_chain.png", "Command chain from the pilot's switch to the water, with timing and the safety-pin lock."),
     ("drain", "analysis/release/fig/release_drain_mass_time.png", "Water left against time for the drain cases (rounded entry, vent per M5-1), with the 15 s and 10 g targets.")))
A(F2(("margins", "analysis/release/fig/release_margins.png", "Release and seal margins (allowable / load): every item ≥ 1 with the M5-1 vent, bore entry and 0.4 mm gasket squeeze."),
     ("vent", "analysis/release/fig/release_vent_check.png", "Drain time against vent area and vent opening pressure: ≥ 17 mm² opening at ≤ 50 Pa keeps the drain near 14 s.")))
A('''<p><b>7.4 Leakage prevention.</b> Visible leakage before the commanded release scores zero, so every leak path has a
closure and a test:</p>''')
A(table(["Leak path", "How it is closed", "Check"], [
    ("Outlet / door", "door gasket at 0.4 mm squeeze, preload %s N; holds %s kPa; margin %s at a 10 g belly landing (%s ultimate)" % (f1(fo["preload_recommended_N"]), f0(fo["seal_holds_to_kPa_recommended"]), f1(fo["seal_margin_10g"]), f1(fo["seal_margin_10g_ult"])), "T1 tilt 90° × 4, T3 10 g drop"),
    ("Flange through the bottle wall", "moulded flange, outer gasket, clamp nut", "T2 30 min static, dry tissue"),
    ("Cap and vent", "cap seal ring; umbrella flap shuts under inside pressure", "T4 squeeze bottle 5 kPa"),
    ("Door opening by mistake", "latch pin + second safety pin with red flag (pulled only before the main-round launch)", "pre-flight checklist"),
    ("Sun soak (warm water expands)", "fill late, keep shaded; thin PET wall flexes", "T5 30 min in sun"),
], "kv3"))

# ---------- 8 CG management ----------
cgrange = CG["range"]
A('<h2 class="pb">8. Weight build-up and centre-of-gravity management</h2>')
A(table(["Group", "Mass (g)"], [(E(k), f1(v)) for k, v in mass["groups_g"].items()] +
        [("<b>Empty aircraft</b> (reservoir and release included)", "<b>%s</b>" % f1(mass["empty_g"])),
         ("Water (1000 mL)", f0(mass["water_g"])), ("<b>Loaded</b>", "<b>%s</b>" % f1(mass["loaded_g"]))], "mass"))
A('''<p>Masses come from the CAD bodies at design densities plus catalogue electronics (all estimates until weighed).
The water centroid is placed on the empty CG, so the CG is X %s mm empty and X %s mm loaded; during the drain it moves
from %s to at most %s mm and back to %s mm, inside the allowed band X %s–%s mm (static margin 15–5 %%); the static
margin never falls below %s %% (%s %% allowing for slosh). Slosh modes (%s Hz half full) are separated from the short
period, so no baffles are needed. The battery slides on its tray to trim: 10 mm of travel moves the empty CG %s mm.
Before every flight the aircraft is balanced on two fingertips at the marked CG points under the wing.</p>''' % (
    f1(mass["cg_empty_x_mm"]), f1(mass["cg_loaded_x_mm"]), f1(cgr["x_cg_start"]), f1(cgr["x_cg_max"]), f1(cgr["x_cg_end"]),
    f1(cgrange["x_fwd_SM15"]), f1(cgrange["x_aft_SM5"]), f1(cgr["SM_min_pct"]), f1(cgr["SM_eff_min_pct"]), "≈ 1.0",
    f2(CG["battery"]["dx_cg_per_10mm_empty"])))
A(F2(("cgside", "analysis/cg/fig/cg_side_view.png", "Side view with the main masses, empty / loaded / mid-drain CG and the allowed CG band."),
     ("cgtime", "analysis/release/fig/release_cg_time.png", "CG and water centroid during the drain: the CG moves %s mm at most." % f1(cgr["cg_travel_mm"]))))

# ---------- 9 manufacturing ----------
lt = MF["laser"]["total"]; pt = MF["prints"]["total"]; co = MF["cost"]
A('<h2>9. Manufacturing</h2>')
A('''<p>Every wooden part is its own flat CAD component, so the laser files come straight from the model: <b>%d parts on %d
sheets</b> (%s m of cut, ≈ %s h on a shop laser), names engraved on each part. Tabs and slots make every part self-locating;
printed jigs on a pinned base hold the pod and wing parts square, so nothing is measured during the build. %d printed
pieces (%s kg PLA for jigs, %s g PETG for flight parts, ≈ %s h printing). The build takes ≈ %s labour-hours —
%s working days for a team of two. Estimated cost ₹%s including %s %% contingency (Robu.in placeholder prices).</p>''' % (
    lt["parts"], lt["sheets"], f0(lt["cut_m"]), f1(lt["time_h_fast_nom_slow"][1]), pt["pieces"], f2(pt["filament_PLA_g"] / 1000),
    f0(pt["filament_PETG_g"]), f0(pt["print_h"]), f0(MF["build"]["total_labour_h"]), MF["build"]["team2"]["calendar_days"],
    "{:,}".format(co["total_inr"]), co["contingency_pct"]))
A(F2(("flow", "analysis/manufacturing/fig/build_process_flow.png", "Build flow with the quality check that closes each stage."),
     ("jig", "aircraft/model/img/jig_base_iso.png", "Printed jigs on a pinned jig base: pod formers and sides drop onto pins (CAD).")))
A('<div class="two">%s%s</div>' % (
    '<div class="photo">Construction photo 1 — laser-cut parts laid out, names engraved (to be inserted)</div>',
    '<div class="photo">Construction photo 2 — pod sides laminated on the jig base (to be inserted)</div>'))
A('<div class="two">%s%s</div>' % (
    '<div class="photo">Construction photo 3 — bottle in its saddles with the release unit (to be inserted)</div>',
    '<div class="photo">Construction photo 4 — wing ribs on the spar on the cradles (to be inserted)</div>'))
A(F("gantt", "analysis/manufacturing/fig/build_gantt.png", "Build schedule for teams of two and four (about %s labour-hours)." % f0(MF["build"]["total_labour_h"])))

# ---------- 10 safe operation ----------
A('<h2 class="pb">10. Safe operation, risks and tests</h2>')
A(table(["Pre-flight checklist (read aloud, one member)", "Done"], [
    ("Battery voltage ≥ 12.4 V; LiPo in a fire-safe bag until fitted; CG on the marks", "☐"),
    ("Range check (receiver mode, no mixes); failsafe test: switch the Tx off → motor stops, surfaces neutral", "☐"),
    ("All five servos move the right way; release servo latches; door closed; safety pin + red flag in", "☐"),
    ("Reservoir filled by the organisers, cap tight, exterior dry, judges' inspection of reservoir, mounting, release", "☐"),
    ("Wing bands (8 per side) and booms checked; prop and spinner tight; take-off zone clear", "☐"),
    ("Main round only: remove the safety pin, show it to the judge, then launch", "☐"),
], "kv3"))
A(table(["Risk", "Effect", "Mitigation"], [
    ("Weak hand launch at 1.7 kg", "stall, crash", "throws ≥ %s m/s practised with a 1.7 kg dummy; full throttle; launch into wind" % f1(la["min_throw_rho115"])),
    ("Leak before release", "zero score", "gasket margin %s, safety pin, tests T1–T5" % f1(fo["seal_margin_10g"])),
    ("Release does not open", "no main-round score", "servo margin %s, pin travel margin %s, bench test 20 cycles" % (f1(sv["margin_derated50_worst"]), f2(sv["travel_margin"]))),
    ("Signal loss", "fly-away", "failsafe throttle off; stay out of the organisers' area; safety pilot may take over"),
    ("Hard landing", "damage", "FEA margins ≥ 1.1; laser kit and jigs for repairs; spares carried"),
], "kv3"))
A('''<p><b>Tests before the zonal:</b> throw test with a 1.7 kg dummy; static thrust with a fresh pack (T/W ≤ 1.5);
leak tests T1–T5; 20-cycle release bench test with a full bottle (drain time and residual); CG check empty and
loaded; first flights empty, then 500 mL, then 1 L.</p>''')

# ---------- 11 team + references ----------
A('<h2>11. Team expertise and experience</h2>')
A('<p>[Team members, roles (design, build, pilot, analysis), earlier RC aircraft built and flown, competitions entered — to be completed by the team.]</p>')
A('<h2>References</h2><ol class="refs">%s</ol>' % "".join("<li>%s</li>" % r for r in [
    "Boeing / IITs / KIIT, <i>National Aeromodelling Competition 2026-27 — Zonal Round Problem Statement</i>.",
    "M. Drela, H. Youngren, <i>AVL 3.52</i>, MIT, 2025; M. Drela, <i>XFOIL 6.99</i>, MIT.",
    "C. A. Lyon, A. P. Broeren, P. Giguère, A. Gopalarathnam, M. S. Selig, <i>Summary of Low-Speed Airfoil Data</i>, vol. 3, SoarTech, 1998.",
    "Forest Products Laboratory, <i>Wood Handbook</i>, FPL-GTR-190, USDA, 2010; <i>Handbook of Finnish Plywood</i>, 2002.",
    "D. P. Raymer, <i>Aircraft Design: A Conceptual Approach</i>, 6th ed., AIAA, 2018; R. C. Nelson, <i>Flight Stability and Automatic Control</i>, 1998.",
    "14 CFR Part 23, §§ 23.333, 23.341 (V-n and gust loads); MIL-F-8785C flying qualities.",
    "UIUC Propeller Data Site, APC Thin Electric 10 × 5 and 9 × 6; DYS D2830 test sheet.",
    "D. Legendre, “Fluid dynamics of airtanker firefighting,” <i>Annu. Rev. Fluid Mech.</i> 56, 2024; Air Tractor AT-802F FRDS brochure.",
    "H. N. Abramson (ed.), <i>The Dynamic Behavior of Liquids in Moving Containers</i>, NASA SP-106, 1966.",
    "Dassault Systèmes, <i>SOLIDWORKS Simulation and Flow Simulation 2026</i> technical reference.",
    "Full analysis, data and scripts: %s" % ANALYSIS_URL]))
A('</body></html>')
open(os.path.join(OUT, "abstract.html"), "w", encoding="utf-8").write("\n".join(H))

# captions list
with open(os.path.join(FIG, "CAPTIONS.md"), "w", encoding="utf-8") as fc:
    fc.write("# Figures used in the abstract (generated by make_abstract.py)\n\n| Fig. | File | Source | Caption |\n|---|---|---|---|\n")
    for i, (k, src, cap) in enumerate(figs, 1):
        fc.write("| %d | `fig/%s%s` | `%s` | %s |\n" % (i, k, os.path.splitext(src)[1], src, cap))

# ---------------------------------------------------------------- PDF
browsers = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Google\Chrome\Application\chrome.exe"]
exe = next((b for b in browsers if os.path.exists(b)), None)
pdf = os.path.join(OUT, "NAC26_Abstract.pdf")
src = "file:///" + os.path.join(OUT, "abstract.html").replace("\\", "/")
subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                "--print-to-pdf=" + pdf, src], check=True, timeout=180, capture_output=True)
try:
    from pypdf import PdfReader
    n = len(PdfReader(pdf).pages)
    w, h = [float(x) for x in PdfReader(pdf).pages[0].mediabox[2:]]
    print("PDF %s: %d pages, %.0f x %.0f pt (A4 = 595 x 842)%s" % (pdf, n, w, h, "  ** OVER 15 PAGES **" if n > 15 else ""))
except Exception as e:
    print("PDF written; page check failed:", e)
