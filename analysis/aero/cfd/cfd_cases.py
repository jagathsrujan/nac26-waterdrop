"""CFD cases for SOLIDWORKS Flow Simulation (run_cfd.ps1 + SwCfd.cs).

    python analysis/aero/cfd/cfd_cases.py            -> cases/wing.json, cases/aircraft.json
    powershell -ExecutionPolicy Bypass -File analysis/aero/cfd/run_cfd.ps1 analysis/aero/cfd/cases/wing.json

Geometry: the outer shape made by cfd_geom.py / SwCfdGeom.cs (half models, SOLIDWORKS X = aircraft X + 250 mm, Y up,
Z span). The runner mirrors it about the centre plane, so the solved model is the whole aircraft (no symmetry
condition needed). Venue air: Chennai, January: p 100.0 kPa, T 30 C -> rho 1.149 kg/m3 (analysis/optimisation/references.md).
Flow speed 14 m/s (estimated loaded cruise). alpha is the flow angle to the pod datum; the wing is set at +3 deg to it.
The solver work folder is outside git (WORK); only the result JSON (results/) and the figures (fig/) are kept.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = r"C:\Projects\waterdrop-cfd"          # SOLIDWORKS parts and Flow Simulation project folders (not in git)
X0 = 250.0
wing = json.load(open(os.path.join(HERE, "wing.json")))
loop = wing["bodies"][0]["loops"][0]
loop_ds = loop[::2] if len(loop) > 200 else loop          # ~150 points round the section is enough

common = dict(p_pa=100000.0, t_k=303.15, v_mps=14.0, out=os.path.join(HERE, "results"),
              cp_lines=dict(z=[0.0125 + 0.0495 * i for i in range(10)], offset_m=0.0015, loop_mm=loop_ds))

cases = {
    "wing": dict(common, name="wing", source=os.path.join(WORK, "wdwing.SLDPRT"),
                 target=os.path.join(WORK, "wdwing.SLDPRT"), insert=None, make_goals=False,
                 # Isolated half-span panel (root to tip, 495 x 280 mm, AR 1.77) in free air: the Flow Simulation
                 # project could not be rebuilt for a mirrored or mid-plane full-span body through the API, and the
                 # API cannot set a symmetry plane. The panel is compared with AVL for the same panel (cfd_compare.py);
                 # the whole-aircraft numbers are AVL's.
                 blind_span_m=0.495, reset_goals=True,
                 alphas_deg=[0.0, 6.0],
                 domain_m=[0.0, 1.30, -0.45, 0.45, -0.85, 0.85],
                 slices=[dict(name="mid_panel", axis="z", at=0.2475, u0=0.18, u1=0.72, nu=216, v0=-0.12, v1=0.14, nv=104),
                         dict(name="wake_x600", axis="x", at=0.60, u0=-0.20, u1=0.70, nu=180, v0=-0.15, v1=0.15, nv=60)]),
    "aircraft": dict(common, name="aircraft", source=os.path.join(WORK, "wdwing.SLDPRT"),
                     target=os.path.join(WORK, "aircraft_full.SLDPRT"), insert=os.path.join(WORK, "wdaircraft.SLDPRT"),
                     alphas_deg=[0.0],
                     domain_m=[-0.35, 1.90, -0.50, 0.55, -0.85, 0.85],
                     slices=[dict(name="centre", axis="z", at=0.0, u0=0.15, u1=1.15, nu=300, v0=-0.16, v1=0.18, nv=102),
                             dict(name="mid_semispan", axis="z", at=0.25, u0=0.18, u1=1.15, nu=290, v0=-0.12, v1=0.16, nv=84),
                             dict(name="wake_x600", axis="x", at=0.60, u0=-0.65, u1=0.65, nu=200, v0=-0.15, v1=0.15, nv=46)]),
}
os.makedirs(os.path.join(HERE, "cases"), exist_ok=True)
for k, c in cases.items():
    json.dump(c, open(os.path.join(HERE, "cases", k + ".json"), "w"), indent=1)
    print("wrote cases/%s.json" % k)
