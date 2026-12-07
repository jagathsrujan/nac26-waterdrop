"""Key numbers of the aircraft, from the data (never typed): KEY_NUMBERS.md and aircraft/key_numbers.json.

    python tools/make_key_numbers.py

Sources: part data (aircraft/lib/wing_params.py), the Fusion bodies (aircraft/model/check/bodies.json), the mass
sum (analysis/optimisation/p2_cg.py), the AVL model and results (analysis/aero/avl/revB.avl, results.json), the FEA
margins (analysis/structure/margins.md) and the bought parts (aircraft/FIXED_MASSES.md). The abstract takes every
number from here, so text and data cannot disagree. Run it again after any model, mass or analysis change."""
import hashlib
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "aircraft", "lib"))
import paths  # noqa: E402
paths.setup(os.path.join(REPO, "analysis", "optimisation"))
import wing_params as WP  # noqa: E402
import revb_params as RV  # noqa: E402
import p2_cg  # noqa: E402

WATER_G = 996.0          # 1000 mL at 28-30 degC (brief R4)
RULE_SPAN_MM, RULE_PROP_IN, RULE_TW = 1000.0, 13.0, 1.5


def rel(*p):
    return os.path.join(REPO, *p)


# ---------------------------------------------------------------- geometry
B = json.load(open(rel("aircraft", "model", "check", "bodies.json")))
flying = [b for b in B if not b["path"].startswith("Jigs")]


def extent(bodies, i):
    return min(b["bb"][2 * i] for b in bodies), max(b["bb"][2 * i + 1] for b in bodies)


airframe = [b for b in flying if b["name"] != "PROP-DISC"]
pod = [b for b in flying if b["path"].split("/")[0] == "Pod"]
x0, x1 = extent(airframe, 0)
z0, z1 = extent(airframe, 2)
px0, px1 = extent(pod, 0)
span = 2 * WP.HALF_SPAN
chord = WP.CHORD
S = span * chord / 1e6                                   # m2, rectangular wing
AR = (span / 1000) ** 2 / S


def avl_surfaces(path):
    """{surface: [(xle, yle, zle, chord), ...]} from an AVL file."""
    out, cur, lines = {}, None, open(path).read().splitlines()
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s == "SURFACE":
            cur = lines[i + 1].strip()
            out[cur] = []
        elif s == "SECTION" and cur:
            j = i + 1
            while lines[j].strip().startswith("#"):
                j += 1
            v = [float(t) for t in lines[j].split()[:4]]
            out[cur].append(tuple(v))
    return out


SURF = avl_surfaces(rel("analysis", "aero", "avl", "revB.avl"))
st = SURF["Stab"]
st_semi, st_c = st[-1][1] - st[0][1], st[0][3]
Sh = 2 * st_semi * st_c
fin = SURF["Fin"]
fin_h = fin[-1][2] - fin[0][2]
cr, ct = fin[0][3], fin[-1][3]
Sv = fin_h * (cr + ct) / 2
# quarter-chord of the mean aerodynamic chord: trapezoid formula
lam = ct / cr
y_mac = fin_h / 3 * (1 + 2 * lam) / (1 + lam)
x_le_mac = fin[0][0] + (fin[-1][0] - fin[0][0]) * y_mac / fin_h
c_mac_v = 2 / 3 * cr * (1 + lam + lam ** 2) / (1 + lam)
x_ac_w = 0.25 * chord / 1000
lh = st[0][0] + 0.25 * st_c - x_ac_w
lv = x_le_mac + 0.25 * c_mac_v - x_ac_w
Vh = Sh * lh / (S * chord / 1000)
Vv = Sv * lv / (S * span / 1000)

# ---------------------------------------------------------------- mass and CG
tot, mx, mz, asm = p2_cg.empty()
# Changes decided after the last Fusion export (check/bodies.json) and not yet in the CAD bodies: added here at the pod
# side / front-stop positions until the model is rebuilt (two fast rebuilds on 2026-12-01 stopped at wing part AIL-TE-R).
# The pre-M4 export is recognised by its content, not its file date: a fresh clone gives every file a new date. A
# rebuild rewrites bodies.json, the hash changes and the pending masses drop out.
PRE_M4_BODIES_SHA256 = "409e94c9e4f84997bc97647534af976ea68a27649913bb15e80d79126ad2f60c"   # 2026-11-27 export
with open(rel("aircraft", "model", "check", "bodies.json"), encoding="utf-8") as f_:
    bodies_sha = hashlib.sha256(json.dumps(json.load(f_), sort_keys=True).encode()).hexdigest()
PENDING = []
if not RV.SIDE_HEX and bodies_sha == PRE_M4_BODIES_SHA256:
    PENDING = [("Pod", 3.8, 100.0, "M4-2 solid pod side laminates (no hex cells)"),
               ("Pod", 0.4, -150.0, "M4-1 front-stop spokes 14 -> 22 mm")]
for g_, m_, x_, _ in PENDING:
    tot += m_; mx += m_ * x_
x_cg_e = mx / tot
x_cg_l = (mx + WATER_G * 80.0) / (tot + WATER_G)        # water centroid at X 80 (brief R18)
groups = {}
for k, (m, _, _) in sorted(asm.items(), key=lambda kv: -kv[1][0]):
    groups[k] = round(m + p2_cg.EXTRA.get(k, 0.0) + sum(p_[1] for p_ in PENDING if p_[0] == k), 1)
loaded = tot + WATER_G
q_score = WATER_G * 100 / tot
# main round: water released; brief R16 allows < 10 g left in the reservoir
m_best, m_worst = q_score, (WATER_G - 10) * 100 / tot
final_best = 0.25 * q_score + 0.75 * m_best
final_worst = 0.25 * q_score + 0.75 * m_worst

# ---------------------------------------------------------------- aero
A = json.load(open(rel("analysis", "aero", "results.json")))
stab = A["stab_cruise"]
trim = A["trim"]


def best_ld(site, heavy):
    rows = [t for t in trim if t["site"].startswith(site) and (t["mass_g"] > 1000) == heavy]
    return max(rows, key=lambda t: t["LD"])


cru_l = best_ld("Chennai", True)
cru_e = best_ld("Chennai", False)

# ---------------------------------------------------------------- structure
cases = []            # (case heading, smallest bold margin in its table, the row it is on)
front_stop_first_ply = {}
for ln in open(rel("analysis", "structure", "margins.md"), encoding="utf-8"):
    if ln.startswith("## "):
        cases.append([ln[3:].strip(), None, ""])
    elif ln.startswith("|") and cases:
        for v in re.findall(r"\*\*(\d+\.\d+)\*\*", ln):
            if cases[-1][1] is None or float(v) < cases[-1][1]:
                cases[-1][1], cases[-1][2] = float(v), ln.split("|")[1].strip()
    elif ln.startswith("Along the grain: margin") and cases[-1][0].startswith("Front stop FS,"):
        first_ply = re.search(r"Across the grain \([^)]*\): (\d+\.\d+)\.", ln)
        front_stop_first_ply[cases[-1][0]] = float(first_ply[1])
cases = [c for c in cases if c[1] is not None]


def built(title):
    """'built', 'option' or 'not a design case', from the model's parameters (revb_params)."""
    if "not a design case" in title:
        return "not a design case"
    if "hex cells" in title:
        return "built" if RV.SIDE_HEX else "option (not built)"
    if "outside the grip zone" in title and "solid" in title:
        return "option (not built)" if RV.SIDE_HEX else "built"
    m = re.search(r"(\d+) x 1\.5 birch.*?(\d+(?:\.\d+)?) mm spokes", title)
    if m:
        ok = int(m.group(1)) == RV.FORMER["FS"][0] and abs(float(m.group(2)) - RV.BP.STOP_SPOKE) < 1e-6
        return "built" if ok else "option (not built)"
    return "built"


for c in cases:
    c.append(built(c[0]))
below = [c for c in cases if c[1] < 1.0 and c[3] == "built"]

# ---------------------------------------------------------------- bought parts
bought = []
for ln in open(rel("aircraft", "FIXED_MASSES.md"), encoding="utf-8"):
    c = [x.strip() for x in ln.strip().strip("|").split("|")]
    if len(c) >= 8 and c[0] not in ("Part", "---") and not c[0].startswith("-"):
        bought.append(dict(part=c[0], qty=c[1], model=c[2], mass_each=c[3], weighed=c[5], status=c[7]))
prop_in = 9.0                                             # APC 9 x 6E type (FIXED_MASSES.md, M5-2; was 10 x 5, D-066)

K = dict(
    generated_by="tools/make_key_numbers.py",
    dimensions=dict(span_mm=span, chord_mm=chord, wing_area_m2=round(S, 4), aspect_ratio=round(AR, 2),
                    airfoil="SD7062", incidence_deg=3.0, dihedral_deg=0.0,
                    overall_length_mm=round(x1 - x0, 1), overall_height_mm=round(z1 - z0, 1),
                    pod_length_mm=round(px1 - px0, 1),
                    stab_area_m2=round(Sh, 4), stab_span_mm=round(2 * st_semi * 1000, 1), stab_chord_mm=round(st_c * 1000, 1),
                    fin_area_m2=round(Sv, 4), fin_height_mm=round(fin_h * 1000, 1),
                    tail_arm_h_mm=round(lh * 1000, 1), tail_arm_v_mm=round(lv * 1000, 1),
                    Vh=round(Vh, 3), Vv=round(Vv, 4), prop_in=prop_in),
    mass=dict(empty_g=round(tot, 1), water_g=WATER_G, loaded_g=round(loaded, 1), groups_g=groups,
              cg_empty_x_mm=round(x_cg_e, 1), cg_loaded_x_mm=round(x_cg_l, 1), water_centroid_x_mm=80.0,
              note="design densities (balsa 0.14, birch 0.65 g/cm3), catalogue electronics, receiver placeholder; "
                   "not weighed"),
    score=dict(qualifier=round(q_score, 1), main_all_released=round(m_best, 1), main_10g_left=round(m_worst, 1),
               final_best=round(final_best, 1), final_10g_left=round(final_worst, 1)),
    aero=dict(CL_alpha_per_rad=stab["CLa"], neutral_point_x_mm=round(stab["Xnp"] * 1000, 1),
              static_margin_pct=round(A["static_margin_pct"], 1), CLmax_trimmed=round(A["CLmax_trimmed"], 3),
              stall_mps={k: round(v, 2) for k, v in A["stall"].items()},
              cruise_loaded=dict(V=cru_l["V"], LD=round(cru_l["LD"], 1), power_W=round(cru_l["power_W"], 1), rho=cru_l["rho"]),
              cruise_empty=dict(V=cru_e["V"], LD=round(cru_e["LD"], 1), power_W=round(cru_e["power_W"], 1), rho=cru_e["rho"]),
              mass_used_g=A["empty_g"], xcg_used_mm=A["xcg_mm"]),
    structure=dict(cases=[dict(case=c[0], min_margin=c[1], at=c[2], status=c[3]) for c in cases],
                   front_stop_first_ply_margins=front_stop_first_ply,
                   below_1=[c[0] for c in below]),
    bought=bought,
)
json.dump(K, open(rel("aircraft", "key_numbers.json"), "w"), indent=1)

# ---------------------------------------------------------------- page
d, m, a, s = K["dimensions"], K["mass"], K["aero"], K["score"]
L = ["# Key numbers — rev B", "",
     "Generated by `tools/make_key_numbers.py` from the model and analysis data (also `aircraft/key_numbers.json`). "
     "Do not edit by hand: change the data and run it again. **Every mass is an estimate until the parts are weighed.**", "",
     "## Dimensions", "", "| | Value | Source |", "|---|---|---|",
     "| Wingspan | %.0f mm (rule ≤ %.0f) | `aircraft/lib/wing_params.py` |" % (span, RULE_SPAN_MM),
     "| Wing chord (rectangular, no taper or twist) | %.0f mm | `wing_params.py` |" % chord,
     "| Wing area | %.4f m² | span × chord |" % S,
     "| Aspect ratio | %.2f | b² / S |" % AR,
     "| Airfoil, incidence, dihedral | SD7062, +3°, 0° | D-001, D-005, D-012 |",
     "| Overall length (spinner to rudder), height | %.0f mm, %.0f mm (without the prop disc) | `check/bodies.json` |" % (d["overall_length_mm"], d["overall_height_mm"]),
     "| Pod (fuselage) length | %.0f mm | `check/bodies.json` |" % d["pod_length_mm"],
     "| Stabiliser | %.0f × %.0f mm, %.4f m² | `analysis/aero/avl/revB.avl` |" % (d["stab_span_mm"], d["stab_chord_mm"], Sh),
     "| Fin | %.0f mm high, %.4f m² | `revB.avl` |" % (d["fin_height_mm"], Sv),
     "| Tail arms (wing ¼c to tail ¼ MAC), horizontal / vertical | %.0f / %.0f mm | `revB.avl` |" % (d["tail_arm_h_mm"], d["tail_arm_v_mm"]),
     "| Tail volume Vh / Vv | %.3f / %.4f (brief R21: ≥ 0.50 / ≥ 0.035) | computed |" % (Vh, Vv),
     "| Propeller | %.0f × 6 in, plastic (rule ≤ %.0f in, not metal) | `aircraft/FIXED_MASSES.md` |" % (prop_in, RULE_PROP_IN),
     "", "## Mass and CG (frame: X aft from the wing LE)", "", "| Group | g |", "|---|---|"]
L += ["| %s | %.1f |" % (k, v) for k, v in m["groups_g"].items()]
L += ["| **Empty aircraft** (reservoir and release mechanism included, as the rules require) | **%.1f** |" % m["empty_g"],
      "| Water (1000 mL) | %.0f |" % WATER_G,
      "| Loaded | %.1f |" % m["loaded_g"], "",
      ("Pending CAD update (added by hand, rebuild the Fusion model to replace): " + "; ".join("%s +%.1f g" % (p_[3], p_[1]) for p_ in PENDING) + ".") if PENDING else "", "",
      "CG: empty X %.1f mm, loaded X %.1f mm; the water centroid is at X 80, so releasing the water moves the CG by "
      "%.1f mm. Group masses include film and glue lines; sum from `analysis/optimisation/p2_cg.py`." % (
          x_cg_e, x_cg_l, x_cg_e - x_cg_l), "",
      "## Score (rules: water × 100 / empty mass)", "", "| | Score |", "|---|---|",
      "| Qualifier (996 g carried) | %.1f |" % s["qualifier"],
      "| Main round, all water released / 10 g left in the reservoir (brief R16) | %.1f / %.1f |" % (s["main_all_released"], s["main_10g_left"]),
      "| Zonal final = 0.25 Q + 0.75 M | %.1f / %.1f |" % (s["final_best"], s["final_10g_left"]), "",
      "## Aerodynamics (AVL 3.52 + SD7062 profile drag; `analysis/aero/`)", "", "| | Value |", "|---|---|",
      "| Lift-curve slope | %.2f /rad |" % a["CL_alpha_per_rad"],
      "| Neutral point | X %.1f mm |" % a["neutral_point_x_mm"],
      "| Static margin (CG X %.0f) | %.1f %% MAC (brief R21: ≥ 7 %%) |" % (a["xcg_used_mm"], a["static_margin_pct"]),
      "| Trimmed CLmax (critical section) | %.2f |" % a["CLmax_trimmed"]]
L += ["| Stall speed, %s | %.2f m/s |" % (k, v) for k, v in a["stall_mps"].items()]
L += ["| **Estimated flight speed**, loaded (best L/D of the trim points, Chennai ρ %.2f) | **%.0f m/s**, L/D %.1f, power to the air %.0f W |" % (
          cru_l["rho"], cru_l["V"], cru_l["LD"], cru_l["power_W"]),
      "| Estimated flight speed after the release (same method) | %.0f m/s, L/D %.1f, %.0f W |" % (cru_e["V"], cru_e["LD"], cru_e["power_W"]),
      "", "AVL run at %.1f g empty. Brief R6 asks for a loaded stall ≤ 9.0 m/s at ρ 1.05: see the stall line for "
      "Bengaluru (open item in `aircraft/REQUIREMENTS.md`)." % a["mass_used_g"], "",
      "## Structure (SOLIDWORKS Simulation; `analysis/structure/margins.md`)", "",
      "Margin = allowable / stress at the ultimate load (5th-percentile allowables, generic local balsa grade); "
      "below 1.0 the stress is over the allowable. Smallest margin in each case:", "",
      "| Case | Design | Smallest margin | Where |", "|---|---|---|---|"]
L += ["| %s | %s | %s%.2f%s | %s |" % (c[0], c[3], "**" if c[1] < 1 and c[3] == "built" else "", c[1],
                                    " (below 1)**" if c[1] < 1 and c[3] == "built" else "", c[2]) for c in cases]
L += ["", "Cases below 1.0 in the table for the built design: %s. Options that were analysed and not built, and a load applied outside its "
      "zone, are listed for the record." % (", ".join(c[0].split(",")[0] for c in below) if below else "**none**"), "",
      *["The built front stop also has a conservative across-grain first-ply margin of %.2f." % front_stop_first_ply[c[0]]
        for c in cases if c[3] == "built" and c[0] in front_stop_first_ply], "",
      "## Bought parts (`aircraft/FIXED_MASSES.md`)", "", "| Part | Qty | Model | g each | Weighed | Status |", "|---|---|---|---|---|---|"]
L += ["| %s | %s | %s | %s | %s | %s |" % (b["part"], b["qty"], b["model"], b["mass_each"], b["weighed"], b["status"]) for b in bought]
PERF = rel("analysis", "performance", "results.json")
if os.path.exists(PERF):
    PR = json.load(open(PERF, encoding="utf-8"))
    pl, pe = PR["performance"]["loaded_rho115"], PR["performance"]["empty_rho115"]
    cl_, ce_ = PR["cruise"]["loaded"], PR["cruise"]["empty"]
    tw96 = next((r for r in PR["TW_table"] if r.get("prop") in ("p9x6", "9x6")), {})
    L += ["", "## Performance with parasite drag and the 9 × 6 prop (MATLAB; `analysis/performance/results.json`)", "",
          "The AVL table above has no pod/boom parasite drag; these values do, and they are the ones the abstract uses.", "",
          "| | Loaded | Empty |", "|---|---|---|",
          "| **Estimated flight speed** (≈ best L/D) | **%.0f m/s** (%.2f Vs) | %.0f m/s |" % (cl_["V_rec"], cl_["V_over_Vs"], ce_["V_rec"]),
          "| L/D at that speed, battery current | %.1f, %.1f A | %.1f, %.1f A |" % (cl_["LD"], cl_["I_batt_A"], ce_["LD"], ce_["I_batt_A"]),
          "| Max level speed, max climb rate | %.1f m/s, %.2f m/s | %.1f m/s, %.2f m/s |" % (pl["V_max_level"], pl["ROC_max"], pe["V_max_level"], pe["ROC_max"]),
          "| **T/W without payload** (9 × 6, fresh pack, venue; rule ≤ %.1f) | — | **%.2f** (static %.0f g) |" % (RULE_TW, tw96.get("venue_fresh_TW", float("nan")), tw96.get("venue_fresh_g", float("nan"))),
          "| Mission (launch to landing, ≤ 180 s) | %.0f s, %.0f mAh of 800 usable | |" % (PR["mission"]["total_s"], PR["mission"]["mAh_used"]),
          "| Minimum hand-launch throw | %.1f m/s | |" % PR["launch"]["min_throw_rho115"]]
L += ["", "## Not known yet", "",
      "- Measured static thrust with a fresh pack (rule T/W ≤ %.1f; predicted above)." % RULE_TW,
      "- Weighed masses (all values above are design-density estimates); wiring not selected.", ""]
open(rel("KEY_NUMBERS.md"), "w", encoding="utf-8").write("\n".join(L))
print("empty %.1f g, score %.1f, CG %.1f / %.1f, Vh %.3f Vv %.4f, length %.0f, pod %.0f, FEA cases below 1: %d" % (
    tot, q_score, x_cg_e, x_cg_l, Vh, Vv, d["overall_length_mm"], d["pod_length_mm"], len(below)))
