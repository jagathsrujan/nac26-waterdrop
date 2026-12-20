"""Rev B screening. Python 3.11+, numpy, and optional MIT AVL 3.52."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "aircraft" / "lib"))
import paths
paths.setup(paths.ANALYSIS + "/aero")
import run_avl as avl

def load(path):
    return json.loads((Path(paths.REPO) / path).read_text())

K = load("aircraft/key_numbers.json")
P = load("analysis/performance/results.json")
R = load("analysis/release/results.json")
B = load("analysis/release/inputs.json")["bottle"]
A = Path(avl.AVL_DIR)
S = K["dimensions"]["wing_area_m2"]
C = K["dimensions"]["chord_mm"]
W = K["mass"]["water_g"]
G = 9.81
rho = 1.15
assert (S, C, W) == (0.2772, 280, 996)
assert P["baseline_prop"] == "9x6", P["baseline_prop"]

def water(pitch, grams):
    """Solve horizontal liquid plane in 0.5 mm axial discs, subtract spherical punt."""
    u = np.arange(.25, B["length"], .5)
    x = B["base_x"] + u
    r = np.interp(u, *np.array(B["profile_outer"]).T) - B["wall"]
    r[u > B["neck_y"][0]] = B["neck_bore_d"]/2
    h = B["punt_h"]
    rs = (B["punt_r"]**2+h*h)/(2*h)
    rp = np.sqrt(np.maximum(0, rs**2-(rs-h+u)**2))
    def segment(radius, d):
        t = np.clip(d/np.maximum(radius, 1e-10), -1, 1)
        return radius**2*(np.arccos(-t)+t*np.sqrt(1-t*t))
    if grams is None:
        outlet = load("analysis/release/inputs.json")["outlet"]
        xl = outlet["x"] + math.copysign(outlet["bore_d"]/2, pitch)
        d = (x-xl)*math.tan(math.radians(pitch))-outlet["flange_top_r"]
        return float((segment(r,d)-segment(rp,d)).sum()*.5*W/1e6)
    if not grams:
        return 0.
    lo, hi = -120., 120.
    shift = x*math.tan(math.radians(pitch))
    for _ in range(32):
        z = (lo+hi)/2
        area = segment(r, z+shift)-segment(rp, z+shift)
        mass = area.sum()*.5*W/1e6
        if mass < grams:
            lo = z
        else:
            hi = z
    assert abs(mass-grams) < .001
    return float(x@area / area.sum())

def solve(exe, cg, cl):
    # Change only Xref. Keep prior zref=0 so comparisons use identical conventions.
    with tempfile.TemporaryDirectory() as d:
        for name in ["sd7062.dat", "revB_pod.dat"]:
            (Path(d)/name).write_bytes((A/name).read_bytes())
        deck = (A/"revB.avl").read_text().splitlines()
        assert deck[7].startswith("#Xref")
        deck[8] = f"{cg/1000:.8f} 0 0"
        (Path(d)/"case.avl").write_text("\n".join(deck)+"\n")
        cmd = f"LOAD case.avl\nOPER\nA C {cl:.7f}\nD2 PM 0\nX\nST\n\nA C 1\nX\nFS\n\n\nQUIT\n"
        out = subprocess.run([exe], input=cmd, capture_output=True, text=True,
                             cwd=d, timeout=120, check=True).stdout
    st = out.split("Neutral point")[0]
    data = {k: avl.num(st,k) for k in ["Alpha","CLtot","elevator","Cma","CLa","Cnb","Clb","Clp","Cmq","Cnr","Cmtot"]}
    data["np_mm"] = avl.num(out,"Xnp")*1000
    data["spiral_ratio"] = avl.num(out,"Clb Cnr / Clr Cnb")
    sections = []
    for chunk in out.split("Surface #")[1:]:
        if "Wing" in chunk.splitlines()[0]:
            for line in chunk.splitlines():
                a = line.split()
                if len(a)>=15 and a[0].isdigit():
                    sections.append(float(a[9]))
    data["clmax"] = avl.CLMAX_SECTION/max(sections)
    assert all(math.isfinite(v) for v in data.values()),data
    assert abs(data["CLtot"]-cl)<.0001 and abs(data["Cmtot"])<.0001
    assert abs(avl.num(out,"CLtot")-1)<.0001
    return data

def launch(speed, mass, clmax):
    # Independent midpoint integration, venue 9x6 mid-pack curve.
    v,t,_ = np.array(load("analysis/performance/figure_data.json")["p9x6"]["throttle"]).T
    pairs = sorted((p["CL"],p["alpha"]) for p in load("analysis/aero/results.json")["sweep"])
    pol = P["polar"]
    def rate(y):
        _,s,gam = y
        qs = .5*rho*s*s*S
        cl = min(.9*clmax, mass*G/qs)
        a = math.radians(np.interp(cl,*zip(*pairs)))
        if cl > pairs[-1][0]:
            c1,b1 = pairs[-2]
            c2,b2 = pairs[-1]
            a = math.radians(b2+(cl-c2)*(b2-b1)/(c2-c1))
        thrust = np.interp(s,v,t)
        return np.array([s*math.sin(gam),
            (thrust*math.cos(a)-qs*(pol["CD0"]+pol["K"]*cl**2))/mass-G*math.sin(gam),
            ((qs*cl+thrust*math.sin(a))/mass-G*math.cos(gam))/s])
    state = np.array([1.8,speed,0.])
    low,dt = state[0],.005
    for _ in range(1200):
        state += dt*rate(state+dt*.5*rate(state))
        low = min(low,state[0])
        if low <= 0:
            return 0.
        if state[1]>=1.2*math.sqrt(2*mass*G/(rho*S*clmax)) and state[2]>=0:
            return float(low)
    raise RuntimeError("Launch trajectory did not recover")

def main():
    arg = argparse.ArgumentParser()
    arg.add_argument("--avl", help="AVL 3.52 executable. Omit to replay stored derivatives.")
    arg.add_argument("--empty-g", type=float)
    arg.add_argument("--cg-mm", type=float)
    opt = arg.parse_args()
    m, x = opt.empty_g, opt.cg_mm
    balance = Path(paths.AIRCRAFT)/"freecad"/"out"/"balance.json"
    if opt.empty_g is None and opt.cg_mm is None and balance.exists():
        data = json.loads(balance.read_text())
        m, x = data["empty_g"], data["empty_x_mm"]
        assert abs(data["water_g"]-W)<.01 and abs(data["span_mm"]-990)<.1
    elif opt.empty_g is None and opt.cg_mm is None:
        m, x = K["mass"]["empty_g"], K["mass"]["cg_empty_x_mm"]
    elif m is None or x is None:
        arg.error("Supply --empty-g and --cg-mm together")
    assert m>0 and math.isfinite(x)
    cache = HERE/"avl_cases.json"
    deck_hash = hashlib.sha256(b"".join((A/n).read_bytes() for n in
        ("revB.avl","revB_pod.dat","sd7062.dat"))).hexdigest()
    inputs = dict(empty_g=m, cg_mm=x, deck_sha256=deck_hash)
    if not opt.avl:
        old = json.loads(cache.read_text())
        if old["inputs"] != inputs:
            raise ValueError("Inputs changed, supply --avl")
    rows = []
    def cg(g, angle):
        return (x*m+g*water(angle,g))/(m+g)

    for i,(f,speed) in enumerate([(1,14),(.75,14),(.5,14),(.25,14),(0,14),(0,11)]):
        g = f*W
        mass = (m+g)/1000
        cl = 2*mass*G/(rho*S*speed**2)
        # Iterate the trim angle and free-surface attitude to consistency.
        pitch = 2.3
        for _ in range(5):
            xc = cg(g,pitch)
            if opt.avl:
                a = solve(opt.avl,xc,cl)
            else:
                stored = old["rows"][i]
                a = stored["avl"]
                assert abs(cl-a["CLtot"])<.0001 and g==stored["water_g"]
            pitch = a["Alpha"]
            if abs(cg(g,pitch)-xc)<.01:
                break
        else:
            raise ValueError("CG and pitch failed to converge")
        # Use final solved attitude for mass moments in both replay and fresh runs.
        xc = cg(g,pitch)
        sm = (a["np_mm"]-xc)*100/C
        penalty = cl/a["CLa"]*(cg(g,pitch+.5)-cg(g,pitch-.5))/math.radians(1)*100/C
        stall = lambda density: math.sqrt(2*mass*G/(density*S*a["clmax"]))
        rows.append(dict(water_g=g, speed_mps=speed, cg_mm=xc, avl=a, sm=sm,
                         effective_sm=sm-penalty, vs105=stall(1.05), vs115=stall(rho)))
    if opt.avl:
        cache.write_text(json.dumps(dict(inputs=inputs,rows=rows), indent=2,allow_nan=False)+"\n")
    report(m,x,rows)

def report(m,x,rows):
    p = next(v for v in P["TW_table"] if v["prop"]=="9x6")
    mission = P["mission"]
    release = mission["phases"][3]
    drain = R["drain"]
    dt = drain["nominal_t_s"]-release["t_s"]
    duration = mission["total_s"]+dt
    used = mission["mAh_used"]+dt*(release["I_motor_batt_A"]+P["inputs"]["motor"]["I_avionics"])/3.6
    full,aft = rows[0],rows[4]
    launches = [launch(v,(m+W)/1000,full["avl"]["clmax"]) for v in (7,8,9)]
    battery = load("analysis/cg/results.json")["battery"]
    dx = (80-x)*m/battery["mass_g"]
    table = []
    for r in rows:
        a = r["avl"]
        table.append(f'| {r["water_g"]:.0f} | {r["speed_mps"]} | {r["cg_mm"]:.2f} | {a["np_mm"]:.2f} | '
                     f'{r["sm"]:.2f} | {r["effective_sm"]:.2f} | {a["Alpha"]:+.2f} | {a["elevator"]:+.2f} | '
                     f'{r["vs105"]:.2f} | {r["vs115"]:.2f} | {a["spiral_ratio"]:.2f} |')
    mass_limit = 1000*1.05*S*9**2*full["avl"]["clmax"]/(2*G)
    attitude = aft["avl"]["Alpha"]
    residual = water(attitude,None)+drain["film_g_est"]
    to = p["venue_fresh_g"]/m
    thr = p["bengaluru_fresh_g"]/m
    angles = [r["avl"]["elevator"] for r in rows]
    sig = all(r["avl"]["Cma"]<0 and r["avl"]["Cnb"]>0 and r["avl"]["Clb"]<0 for r in rows)
    note = ""
    folder = Path(paths.AIRCRAFT)/"freecad"/"out"
    if (folder/"balance.json").exists():
        bal = json.loads((folder/"balance.json").read_text())
        if m == bal["empty_g"] and x == bal["empty_x_mm"]:
            payload = json.loads((folder/"Payload.json").read_text())
            pin = next(r for r in payload["parts"] if r["body"]=="P10-SAFETY")
            mp = pin["mass_g"]
            xp = (m*x-mp*pin["xyz_mm"][0])/(m-mp)
            note = (f"The [FreeCAD assembly](../../aircraft/freecad/out/balance.json) includes the {mp:.2f} g safety pin "
                    f"in every case. Removing it alone gives an estimated {m-mp:.2f} g empty at X {xp:.2f} mm. "
                    f"Level full CG in CAD is {bal['full_x_mm']:.2f} mm. The table allows the water centroid to move with trim pitch.")
    guide = f"""# Rev B airframe and water system | Flight review

**Hold flight approval.** These calculations screen an estimated {m:.2f} g dry aircraft (including removable reservoir and servo), CG {x:.2f} mm aft of the wing leading edge, carrying up to {W:.0f} g of water. Full mass is {m+W:.2f} g. No measured flight data are included. {note}

## Coupled trim and balance

Steady states at venue density 1.15 kg/m³. Follow the first five rows down for a constant-speed release, then the final row for empty cruise. X coordinates are mm aft of the wing leading edge. Static margins are percentages of the 280 mm chord. The stall columns give m/s at design and venue densities respectively.

| Water g | m/s | CG | Neutral point | Rigid SM | Fluid SM | Pitch ° | Elevator ° | Vs 1.05 | Vs 1.15 | Spiral ratio |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(table)}

- **Balance.** Minimum sampled fluid margin is {min(r['effective_sm'] for r in rows):.2f}% against 7%. The separate guide target X ≤80 mm is {'missed' if max(r['cg_mm'] for r in rows)>80 else 'met at these samples'}. Reaching X 80 empty using the {battery['mass_g']} g battery alone implies a signed shift of {dx:+.1f} mm (negative forward). The [legacy tray analysis](../cg/results.json) already puts it at the forward stop. Verify actual travel, retention, wiring and control authority before altering packaging.
- **Stability and control.** Cma < 0, Cnb > 0 and Clb < 0 at all samples is {sig}. Trim requires {min(angles):+.2f}° to {max(angles):+.2f}° relative to estimated ±15° elevator travel. AVL’s spiral ratio below unity warns of spiral divergence. This derivative screen cannot establish mode time constants, pilot recovery, gust limits or sufficient control during launch and turns. Require updated inertias, dynamic analysis and pilot review.
- **Stall.** The internal loaded R6 limit of 9 m/s at 1.05 kg/m³ is {'missed' if full['vs105']>9 else 'met in this model'}. Holding estimated CLmax {full['avl']['clmax']:.3f} fixed gives a maximum loaded mass of {mass_limit:.0f} g at that target. At venue density a coordinated 30° bank raises loaded stall to {full['vs115']/math.sqrt(math.cos(math.pi/6)):.2f} m/s. These estimates exclude gusts and surface defects.
- **Release.** At 14 m/s the final trim pitch is {attitude:+.2f}°, outside the existing 0–3° bench plan. The projected puddle plus estimated wall film is {residual:.1f} g at that fixed attitude. Verify both pitch signs, vent opening, flow, changing trim and retained mass on the real hardware. The [drain model](../release/results.json) predicts {drain['nominal_t_s']:.2f} s level and {drain['worst_t_s']:.2f} s in the worst sampled case against a 15 s goal. The trajectory here assumes successive equilibria. It excludes transient slosh, liquid momentum, vent flooding, door drag and pilot delay.

## Propulsion, launch and mission

- **9 × 6 electric propeller.** Predicted fresh-pack static thrust {p['venue_fresh_g']:.0f} gf at venue, {p['venue_fresh_A']:.1f} A. Empty T/W {to:.3f} versus 1.50, Bengaluru {thr:.3f} versus 1.37 screening limit. Measure thrust and electrical load with the installed hardware.
- **Launch sensitivity.** Predicted minimum height from 1.8 m in still air at 7, 8 and 9 m/s is {', '.join(f'{y:.2f}' for y in launches)} m respectively. Zero means ground contact. These are simulation cases, not launch instructions. The point-mass model assumes immediate full thrust and ideal control up to 90% CLmax. No release impulse, crosswind, propwash or human variability is modelled.
- **Mission estimate.** The [performance model](../performance/results.json) uses {release['t_s']:.1f} s to drain. Substituting the nominal level time at unchanged mean current gives {duration:.1f} s against 180 s and {used:.1f} mAh against {mission['mAh_available_80pct']:.0f} mAh usable, with {mission['loaded_before_release_s']} s before release against 30 s minimum. At 14 m/s this drain spans about {14*drain['nominal_t_s']:.0f} m of still-air travel. Confirm field geometry. This energy estimate retains the original {P['inputs']['mass_empty_kg']*1000:.0f} g dry phase currents, excluding battery aging, thermal limits and extra manoeuvres.

## Reproduce

Run `python analysis/freecad_flight/verify.py --avl /path/to/avl` for fresh MIT AVL 3.52 solves, or omit the executable to replay [stored cases](avl_cases.json). Uses NumPy. Inputs default to aircraft/freecad/out/balance.json when present, otherwise aircraft/key_numbers.json. Supply both `--empty-g` and `--cg-mm` to override. The replay checks the geometry deck hash and mass inputs.

- The [Rev B AVL deck](../aero/avl/revB.avl) represents lifting surfaces and an approximate pod. Each case relocates Xref while keeping Zref at zero, then solves CL = 2W/(ρSV²) with zero pitching moment. Wing strip loading at CL 1 is scaled to a section limit of {avl.CLMAX_SECTION} as in [run_avl.py](../aero/run_avl.py). This is a low-order model with no new CFD or viscous stall solution. CAD geometry changes require deck review.
- The [bottle profile](../release/inputs.json) is integrated in 0.5 mm discs with a spherical base depression. Pitch and CG iterate to 0.01 mm. The quasi-static free-surface penalty is CL/CLa × (dCG/dpitch)/chord with a ±0.5° difference and pitch in radians. Internal fittings and bottle deformation are omitted.
- Launch uses midpoint integration at 5 ms with [9 × 6 thrust samples](../performance/figure_data.json), the loaded drag polar and archived untrimmed lift sweep, following [performance.m](../performance/performance.m). No new bench tests, time-domain six-axis simulation or structural clearance are implied.
"""
    (HERE/"README.md").write_text(guide)

if __name__ == "__main__":
    main()
