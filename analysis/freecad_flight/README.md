# Rev B airframe and water system | Flight review

**Hold flight approval.** These calculations screen an estimated 707.47 g dry aircraft (including removable reservoir and servo), CG 80.40 mm aft of the wing leading edge, carrying up to 996 g of water. Full mass is 1703.47 g. No measured flight data are included. The [FreeCAD assembly](../../aircraft/freecad/out/balance.json) includes the 0.72 g safety pin in every case. Removing it alone gives an estimated 706.75 g empty at X 80.43 mm. Level full CG in CAD is 80.16 mm. The table allows the water centroid to move with trim pitch.

## Coupled trim and balance

Steady states at venue density 1.15 kg/m³. Follow the first five rows down for a constant-speed release, then the final row for empty cruise. X coordinates are mm aft of the wing leading edge. Static margins are percentages of the 280 mm chord. The stall columns give m/s at design and venue densities respectively.

| Water g | m/s | CG | Neutral point | Rigid SM | Fluid SM | Pitch ° | Elevator ° | Vs 1.05 | Vs 1.15 | Spiral ratio |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 996 | 14 | 80.45 | 116.49 | 12.87 | 12.57 | +2.31 | +1.46 | 9.24 | 8.83 | 0.23 |
| 747 | 14 | 81.59 | 116.14 | 12.34 | 10.79 | +1.05 | +2.07 | 8.53 | 8.15 | 0.28 |
| 498 | 14 | 79.90 | 115.89 | 12.85 | 10.75 | -0.18 | +2.44 | 7.77 | 7.43 | 0.34 |
| 249 | 14 | 77.60 | 115.67 | 13.60 | 12.11 | -1.39 | +2.83 | 6.94 | 6.63 | 0.41 |
| 0 | 14 | 80.40 | 115.48 | 12.53 | 12.53 | -2.65 | +3.49 | 5.95 | 5.69 | 0.52 |
| 0 | 11 | 80.40 | 115.82 | 12.65 | 12.65 | -0.48 | +2.60 | 5.95 | 5.69 | 0.35 |

- **Balance.** Minimum sampled fluid margin is 10.75% against 7%. The separate guide target X ≤80 mm is missed. Reaching X 80 empty using the 85 g battery alone implies a signed shift of -3.3 mm (negative forward). The [legacy tray analysis](../cg/results.json) already puts it at the forward stop. Verify actual travel, retention, wiring and control authority before altering packaging.
- **Stability and control.** Cma < 0, Cnb > 0 and Clb < 0 at all samples is True. Trim requires +1.46° to +3.49° relative to estimated ±15° elevator travel. AVL’s spiral ratio below unity warns of spiral divergence. This derivative screen cannot establish mode time constants, pilot recovery, gust limits or sufficient control during launch and turns. Require updated inertias, dynamic analysis and pilot review.
- **Stall.** The internal loaded R6 limit of 9 m/s at 1.05 kg/m³ is missed. Holding estimated CLmax 1.346 fixed gives a maximum loaded mass of 1617 g at that target. At venue density a coordinated 30° bank raises loaded stall to 9.48 m/s. These estimates exclude gusts and surface defects.
- **Release.** At 14 m/s the final trim pitch is -2.65°, outside the existing 0–3° bench plan. The projected puddle plus estimated wall film is 8.8 g at that fixed attitude. Verify both pitch signs, vent opening, flow, changing trim and retained mass on the real hardware. The [drain model](../release/results.json) predicts 14.26 s level and 16.17 s in the worst sampled case against a 15 s goal. The trajectory here assumes successive equilibria. It excludes transient slosh, liquid momentum, vent flooding, door drag and pilot delay.

## Propulsion, launch and mission

- **9 × 6 electric propeller.** Predicted fresh-pack static thrust 831 gf at venue, 13.9 A. Empty T/W 1.175 versus 1.50, Bengaluru 1.109 versus 1.37 screening limit. Measure thrust and electrical load with the installed hardware.
- **Launch sensitivity.** Predicted minimum height from 1.8 m in still air at 7, 8 and 9 m/s is 0.00, 1.49, 1.80 m respectively. Zero means ground contact. These are simulation cases, not launch instructions. The point-mass model assumes immediate full thrust and ideal control up to 90% CLmax. No release impulse, crosswind, propwash or human variability is modelled.
- **Mission estimate.** The [performance model](../performance/results.json) uses 11.5 s to drain. Substituting the nominal level time at unchanged mean current gives 127.3 s against 180 s and 135.5 mAh against 800 mAh usable, with 45 s before release against 30 s minimum. At 14 m/s this drain spans about 200 m of still-air travel. Confirm field geometry. This energy estimate retains the original 708 g dry phase currents, excluding battery aging, thermal limits and extra manoeuvres.

## Reproduce

Run `python analysis/freecad_flight/verify.py --avl /path/to/avl` for fresh MIT AVL 3.52 solves, or omit the executable to replay [stored cases](avl_cases.json). Uses NumPy. Inputs default to aircraft/freecad/out/balance.json when present, otherwise aircraft/key_numbers.json. Supply both `--empty-g` and `--cg-mm` to override. The replay checks the geometry deck hash and mass inputs.

- The [Rev B AVL deck](../aero/avl/revB.avl) represents lifting surfaces and an approximate pod. Each case relocates Xref while keeping Zref at zero, then solves CL = 2W/(ρSV²) with zero pitching moment. Wing strip loading at CL 1 is scaled to a section limit of 1.58 as in [run_avl.py](../aero/run_avl.py). This is a low-order model with no new CFD or viscous stall solution. CAD geometry changes require deck review.
- The [bottle profile](../release/inputs.json) is integrated in 0.5 mm discs with a spherical base depression. Pitch and CG iterate to 0.01 mm. The quasi-static free-surface penalty is CL/CLa × (dCG/dpitch)/chord with a ±0.5° difference and pitch in radians. Internal fittings and bottle deformation are omitted.
- Launch uses midpoint integration at 5 ms with [9 × 6 thrust samples](../performance/figure_data.json), the loaded drag polar and archived untrimmed lift sweep, following [performance.m](../performance/performance.m). No new bench tests, time-domain six-axis simulation or structural clearance are implied.
