# Release mechanism, leakage and slosh — rev B reservoir

Payload-release analysis of the rev B water reservoir: a 1 L Bisleri PET bottle lying along the pod (neck aft). Water
leaves through a flanged Ø14 outlet at X 80, closed by a rear-hinged trap door. One MG90S servo pulls the door's latch
pin. A safety pin with a red flag locks the door on the ground, and a one-way vent sits in the fill cap (D-034 … D-061).
Frame: X aft from the wing LE, Z up, mm. Every number below comes from `results.json`, which `release_analysis.m`
writes. **Nothing has been built or tested yet: these are design calculations.** A value marked *(est.)* is an
estimate; sources are listed in `analysis/optimisation/references.md` [R30]–[R42].

How to run it again:
`python analysis/cg/export_masses.py`, `python analysis/release/export_inputs.py`, then `release_analysis.m` in MATLAB
(run_matlab_file), then `python analysis/release/schematics.py`.


> **Update M5-1 (user decision 2026-12-01, now the design):** vent 6 × Ø2.0 mm (18.8 mm²) under a ≤ 50 Pa umbrella flap, rounded Ø14 bore entry (Cd 0.8), door gasket squeeze 0.4 mm. Rerun of `release_analysis.m`: drain **14.3 s** at n 1 (16.2 s at n 0.8; before: 17.1 / 19.5 s), seal margin at 10 g 2.71 (× 1.5: 1.81), servo pull margin 13.0 nominal / 6.7 worst / 3.4 derated. The table below is the pre-M5-1 study; `results.json` holds the current values.

## Headline results

| Quantity | Result | Requirement | Status |
|---|---|---|---|
| Drain time to within 2 g of the final residual, n 1, level, Cd 0.6, design vent | **18.1 s** | D-045 / R16: ≤ 15 s | **not met** |
| Same, worst case (n 0.8, Cd 0.6) | 20.6 s | ≤ 15 s | **not met** |
| 95 % of the water out, n 1 / n 0.8 (Cd 0.6) | 13.5 s / 15.4 s | — | marginal |
| Water above the residual still in the bottle at 15 s, n 1, Cd 0.6 | 9–13 g (n 0.8: 58–62 g) | — | — |
| Drain time to residual + 2 g with a rounded bore entry (Cd 0.8), n 1 | 14.1–15.4 s | ≤ 15 s | marginal |
| Residual (puddle under the bore lip) at 0° / 3° / 5° pitch | 2.8 / 5.4 / 9.5 g | < 10 g at 0–3° | met (+ wall film ≈ 1.2 g est.: 4.0 / 6.6 / 10.7 g) |
| Pitch band with < 10 g residual (film included) | −3.0° to +4.5° | 0–3° | met |
| Hydrostatic pressure on the door at 1 / 3 / 10 g | 0.85 / 2.54 / **8.47 kPa** (0.19 / 0.58 / **1.92 N** on the Ø17 seal) | R14: no leak at a 10 g belly landing | see seal |
| Same pressure on the inner flange (oval face) | 0.34 / 1.02 / 3.40 N | — | — |
| Door seal squeeze margin at 10 g, design squeeze 0.2 mm | 1.36 (limit), 0.90 (× 1.5) | ≥ 1 | met at limit load only |
| Same with the recommended squeeze of **0.4 mm** | 2.71 (limit), 1.81 (× 1.5) | ≥ 1 | met |
| Servo pull margin (MG90S 1.8 kgf·cm at 4.8 V, arm R 9) | 24 nominal, **9.9 worst** (4.9 with the torque derated by 50 %) | ≥ 1 | met |
| Pin travel available / needed | 12.7 / 9.3 mm (margin 1.37) | — | met |
| Switch to door fully open | 0.21 s: unlatched after 0.16 s, door at the 157° stop 0.054 s later (3.0 m at 14 m/s) | — | — |
| Safety-pin load at a 10 g × 1.5 landing (qualifier, full water) | 5.1 N; pin, tab bearing and tab shear-out margins 367 / 116 / 67 | ≥ 1 | met |
| Loaded CG during the release (pitch 2.3°) | X 81.3 → 83.8 (max, mid-drain) → 82.7 (empty); travel 2.5 mm | inside X 74.3–96.7 | met |
| Static margin during the release | ≥ 11.6 % (rigid water); ≥ **8.5 %** with the quasi-static free-surface shift *(est.)* | R21: ≥ 7 % | met |
| First slosh mode along X (pitch) | 0.50–1.97 Hz (1.03 Hz half full) | away from the aircraft modes | see slosh |
| Aircraft modes (AVL, `analysis/aero/stability.json`) | short period 2.00–2.17 Hz (ζ 0.79–0.86); phugoid 0.113–0.118 Hz; Dutch roll 0.76–0.99 Hz | — | — |
| Baffles | **not needed** (see the slosh section) | — | — |

**Requirement that fails: D-045 / R16 "drain ≤ 15 s".** The earlier 11.5 s estimate (`analysis/sizing/reservoir_cad_calc.py`)
made three assumptions the model no longer supports: an exit 12 mm below the bottle wall (the modelled seat face is 7.3 mm
below it), no vent loss, and an end point where the outlet still runs fast. Ways to meet 15 s, from the vent check below:

1. A vent flow area of at least **16.5 mm²** (now 6 × Ø1.5 = 10.6 mm²) with an opening pressure of **≤ 50 Pa**.
2. A **rounded or chamfered bore entry** (Cd 0.6 → 0.8).
3. A pilot procedure that holds n ≈ 1 and 0–3° pitch for the whole drain, and starts the release about 0.2 s before the
   zone.

With 1 and 2 together the drain is ≈ 14 s *(est.)*. The bench drain test (T6) decides.

## Inputs and assumptions

| Input | Value | Source |
|---|---|---|
| Bottle inner profile | outer profile − 0.3 mm wall; base dome 6 × R30; neck bore Ø21 | `aircraft/lib/res_params.py` *(interp. until the bottle is measured)* |
| Bottle position | base X −25.7, axis Z −60 | Fusion model, `aircraft/model/check/bodies.json` (BOTTLE) |
| Inner volume, air left with 1000 mL | 1014 mL, 14 mL | computed from the profile |
| Water | 1000 mL = 996 g (ρ 996 kg/m³) | brief R4 |
| Outlet | Ø14 bore at X 80; flange top (lip) 1.2 mm above the inner wall (Z −98.5); seat face (bore exit) Z −107 | res_params (P2, P4) |
| Discharge coefficient | 0.6 (sharp entry, L/D ≈ 0.6) to 0.8 (rounded entry) | [R30] |
| Vent | 6 holes Ø1.5 = 10.6 mm², Cd 0.6 *(est.)*, opening pressure 50 Pa *(est.)*, swept 0–400 Pa | res_params (P11d); [R31] for a commercial ≤ 8 mbar silicone check valve |
| No-vent (glug) mode | counter-current flooding through the bore, Wallis C 0.725 | [R32] |
| End of drain | weir flow over the Ø14 bore rim, C 0.6 *(est.)* | — |
| Wall film | 20 g/m² × 0.059 m² inner area = 1.2 g *(est.; 10–40 g/m²)* | — |
| Air at the venue | ρ 1.15 kg/m³, V 14 m/s, q 112.7 Pa | KEY_NUMBERS (Chennai) |
| Door | PETG disc Ø34 (1.2 skin + ribs), 2.88 g; hinge at X 100, Z −111; latch pin at X 58, safety pin at X 54; stop at 157° | res_params, bodies.json, D-061 |
| Door gasket | EVA closed-cell foam 2 mm, Ø32, density 0.10 g/cm³ *(interp.)*; E 0.28 MPa (cited 25 % secant of a 45 kg/m³ grade [R33]) to 1.4 MPa (density-scaled, *est.*), nominal 0.5 MPa *(est.)* | [R33] |
| Gasket squeeze | 0.1 / 0.2 / 0.4 mm *(est.; set at assembly)* | — |
| PETG | E 2.0 GPa; printed tensile / shear / bearing 30 / 18 / 45 MPa *(est.)* | typical filament datasheets *(est.)* |
| Pin friction, steel on printed PETG | μs 0.3 / 0.4 / 0.5, μk 0.3 *(est.)*; PET 0.20–0.25 dynamic | [R34] |
| Release servo | MG90S: 1.8 kgf·cm (4.8 V), 2.2 kgf·cm (6 V), 0.10 s/60° (4.8 V); 1.3 × slower under load *(est.)* | [R35] |
| Release linkage | arm R 9 mm, −45° → +45° (12.7 mm pull); pin tip Y −6, tab edge Y +3.3 | res_params (T2-30, T2-31) |
| Kick spring torque | 2 N·mm *(est.)* | res_params SPRING_G (bought, not modelled) |
| Load cases | 3 g manoeuvre, 10 g belly landing (limit), ultimate = 1.5 × limit | D-064 |
| Closed-door cavity pressure | \|Cp\| 0.5 *(est.)* | — |
| Open-door normal force | CN = 1.17 sin β | [R36] |

## 1. Drain model

The bottle is cut into 0.5 mm slices along X. In each slice the water is the segment of the inner circle (base dome
removed) below the level, which is perpendicular to the apparent gravity n·g at pitch θ. The outflow is
`Q = min(orifice with vent loss, weir at the bore rim)`. The orifice term is
`Q = Cd·A·√(2(n·g·h − p_open/ρw) / (1 + 2(Cd·A)²·k/ρw))`, where `k = ρa / (2(Cd_v·A_v)²)` is the vent loss and h is
the level above the seat face. When the vent is shut, air enters through the bore (glug mode, [R32]). The water mass
is integrated in time from 1000 mL down to the undrainable volume below the lip.

| Case | t to residual + 2 g (s) | t 95 % out (s) | Residual (g) | + film (g) | Left above the residual at 15 s (g) |
|---|---|---|---|---|---|
| n 1.0, 0°, Cd 0.6 | 18.09 | 13.46 | 2.79 | 3.98 | 13.3 |
| n 1.0, 3°, Cd 0.6 | 16.82 | 13.41 | 5.38 | 6.57 | 9.6 |
| n 1.0, 5°, Cd 0.6 | 17.01 | 13.36 | 9.49 | 10.67 | 9.1 |
| n 0.8, 0°, Cd 0.6 | 20.59 | 15.38 | 2.79 | 3.98 | 62.2 |
| n 0.8, 3°, Cd 0.6 | 19.18 | 15.33 | 5.38 | 6.57 | 60.4 |
| n 0.8, 5°, Cd 0.6 | 19.40 | 15.27 | 9.49 | 10.67 | 58.2 |
| n 1.0, 0°, Cd 0.8 | 15.43 | 10.84 | 2.79 | 3.98 | 2.5 |
| n 1.0, 3°, Cd 0.8 | 14.13 | 10.80 | 5.38 | 6.57 | 1.2 |
| n 1.0, 5°, Cd 0.8 | 14.32 | 10.76 | 9.49 | 10.67 | 1.4 |
| n 0.8, 0°, Cd 0.8 | 17.53 | 12.39 | 2.79 | 3.98 | 7.2 |
| n 0.8, 3°, Cd 0.8 | 16.08 | 12.34 | 5.38 | 6.57 | 4.2 |
| n 0.8, 5°, Cd 0.8 | 16.29 | 12.29 | 9.49 | 10.67 | 4.3 |
| n 1.0, 0°, Cd 0.6, ideal vent | 15.79 | 11.19 | 2.79 | 3.98 | 2.9 |
| n 1.0, 0°, Cd 0.6, **no vent** (glug only) | 38.5 | 33.8 | 2.79 | 3.98 | 574 |

- **Residual against pitch** (`fig/release_residual_pitch`): with the nose up, water runs aft to the cylinder–shoulder
  corner (X ≈ 159), 79 mm behind the outlet. With the nose down it runs to the base (X ≈ −20), 100 mm in front. In
  level loaded cruise at 14 m/s the pod is at **+2.3°** (AVL trim). If the elevator is held, the trim CL stays the
  same as the mass drops, so the pod stays near +2°, inside the 0–3° band. If the pilot pushes the nose down to hold
  14 m/s, the empty trim is −2.7°: still inside the −3.0° … +4.5° band with < 10 g left.
- **Vent check** (`fig/release_vent_check`), n 1, 0°, Cd 0.6:

  | Vent area (mm²) | 2 | 4 | 6 | 8 | **10.6** | 13 | 16 | 20 | 30 | 40 |
  |---|---|---|---|---|---|---|---|---|---|---|
  | t (s), opening 0 Pa | 34.2 | 23.1 | 19.5 | 18.0 | 17.1 | 16.7 | 16.4 | 16.2 | 16.0 | 15.9 |
  | t (s), opening 50 Pa | 35.1 | 24.6 | 20.7 | 19.1 | **18.1** | 17.6 | 17.3 | 17.1 | 16.9 | 16.8 |
  | t (s), opening 150 Pa | 36.6 | 27.7 | 24.1 | 22.4 | 21.4 | 20.9 | 20.6 | 20.3 | 20.1 | 20.0 |
  | t (s), opening 400 Pa | 38.5 | 35.0 | 32.7 | 31.6 | 30.9 | 30.6 | 30.4 | 30.2 | 30.0 | 29.9 |

  The vent loss stays under 5 % of the flow when A_v ≥ 16.5 mm² (`2(Cd·A_o)²·k/ρw < 0.1`). At the end of the drain the
  head is only 8.5 mm of water (**83 Pa**). An umbrella valve that needs more than that to open shuts before the
  bottle is empty, and the rest glugs out slowly (no-vent case: 38.5 s). **The vent must open at ≤ 50 Pa (5 mm of
  water) — test T4.**

## 2. Forces

| Load | 1 g | 3 g | 10 g (limit) | 10 g × 1.5 |
|---|---|---|---|---|
| Pressure at the seat face (head 86.7 mm, bottle full) | 0.85 kPa | 2.54 kPa | 8.47 kPa | 12.7 kPa |
| Force on the door seal (Ø17) | 0.19 N | 0.58 N | 1.92 N | 2.88 N |
| Force on the inner flange (oval face, bore removed) | 0.34 N | 1.02 N | 3.40 N | 5.10 N |

- **Aerodynamic load at 14 m/s** (q 112.7 Pa): closed door in the recessed opening ≈ **0.05 N** *(est.)*. Open door at
  157° (23° to the flow, 8–9 mm below the belly) ≈ **0.04 N**, which holds it on the flap stop. Both are negligible
  next to the gasket preload.
- **Gasket preload.** The flap (PETG beam between the hinge and the pin, 14.3 N/mm) and the EVA face (604 mm² as modelled:
  stem end, nut and plate all at Z −107) act in series. A squeeze of 0.2 mm gives **2.6 N** (range 0.6–5.5 N over the
  foam and squeeze range). The squeeze needed to keep the seal closed at 10 g is **0.15 mm**. **Recommendation: set
  0.4 mm (5.2 N)**, which holds 23 kPa on the seal. A raised seal ring on the seat face (stem end only, 73 mm²) would
  concentrate the contact pressure at the same force.
- **Latch pin and servo.** Pin load = (preload + water + flap weight) × 20/42 (moments about the hinge, pin 42 mm from it),
  plus the kick spring: **1.4 N** nominal, 2.8 N worst. The pull is friction at the tab hole and the two lug holes,
  2·μ·N: **1.1 N** nominal, **2.8 N** worst (μ 0.5, 5.5 N preload). The MG90S gives 27.7 N at the start of the pull
  (lever R cos 45° = 6.4 mm) and at least 19.6 N along the travel. **Margins: 24 nominal, 9.9 worst, 4.9 with the
  torque halved.** The servo is not the limit, so the preload can go up for a better seal.
- **Timing.** One receiver frame (20 ms, *est.*) plus the servo turning 64° (−45° → +19°, the point where the pin clears
  the tab) is **0.16 s**. The door then swings to the stop in **0.054 s** in flight (0.066 s on the bench) — about 3 m
  of flight at 14 m/s. On the bench it settles hanging at about 90°; in flight the airflow holds it on the 157° stop.
- **Safety pin** (X 54, 46 mm from the hinge; qualifier landing with full water, 10 g × 1.5, worst preload): load
  5.1 N. Pin shear 0.82 MPa (margin 367 against 300 MPa, *est.*), tab bearing 0.39 MPa (116), tab shear-out 0.27 MPa (67).
  By hand it pulls out with ≈ 1 N.
- **Sun soak.** With only 14 mL of air in the bottle and the vent shut against outflow, warming from 30 to 45 °C
  (water expands 0.55 % [R37]) would pressurise a *rigid* bottle by **76 kPa**. This is only an upper bound: the 0.3 mm
  PET wall bulges and takes up most of the expansion. Even so, a filled aircraft left in the sun is the most likely
  leak case. Rules: fill just before the flight, keep it in the shade, and use the 0.4 mm squeeze; test T5 measures it.

## 3. CG, free surface and slosh during the release

| | Value |
|---|---|
| Water centroid, full bottle (geometry, pitch 2.3°) | X 80.5, Z −60.5 (KEY_NUMBERS uses X 80.0) |
| Aircraft CG: start → mid-drain max → empty | X 81.3 → 83.8 → 82.7 (travel 2.5 mm) |
| Static margin (rigid water): start / minimum / end | 12.5 / 11.6 / 12.0 % MAC |
| Largest quasi-static free-surface shift | −3.3 % MAC → effective minimum **8.5 %** *(est.)* (R21: ≥ 7 %) |
| First slosh mode along X (pitch), 30–980 g in the bottle | 0.50–1.97 Hz; 1.03 Hz half full |
| First slosh mode across Y (roll) | 2.3–4.3 Hz; 2.9 Hz half full |
| Short period (AVL eigenmode, loaded / empty) | 2.17 / 2.00 Hz, ζ 0.79 / 0.86 (hand estimate 2.17 / 2.14 Hz) |
| Phugoid (AVL) | 0.113 / 0.118 Hz, ζ 0.085 / 0.119 (Lanchester estimate 0.16 / 0.22 Hz) |
| Dutch roll (AVL) | 0.99 / 0.76 Hz |

- The mid-drain CG moves aft because the full bottle's centroid sits on the outlet, while a half-full bottle's centroid
  follows the free surface and the shoulder. At 2.3° nose-up the water collects toward the shoulder.
- **Free surface.** A tilt of the apparent gravity by Δα moves the water centroid by `dx/dθ` (computed from the slice
  geometry). That acts like a forward shift of the neutral point by `(CL/CLα)·(m_w/m)·(dx/dθ)/c`, with the loaded trim
  CL 0.533 and dθ/dα = 1 *(est.)*. This is a quasi-static upper bound.
- **Slosh frequencies.** These use the rectangular-tank equivalent `ω² = (π g/L)·tanh(π h/L)`, with L the free-surface
  length and h = V / free-surface area ([R38], [R39]; *est.*, about ±10 % against exact circular-canal solutions
  [R40]). The longitudinal mode reaches the short-period band (2.0–2.2 Hz) only above about 950 g of water. That is
  the first second of the drain, when the free surface is a thin film under the 14 mL air bubble and the slosh mass is
  tiny. Over the rest of the drain the mode is at 0.5–1.8 Hz, and the short period is well damped (ζ ≈ 0.8). The
  phugoid (0.11–0.12 Hz) is 4–17 times slower than the slosh, so the water follows it quasi-statically: that case is
  the free-surface effect above. The roll slosh (2.3–4.3 Hz) is well above the Dutch roll (0.8–1.0 Hz).
- **Baffles: not needed.** The bottle is sealed and commercial, and anything put inside must pass the Ø21 neck. Baffles
  would hold water back (residual) and lengthen the drain, against a quasi-static margin loss of at most 3.3 % MAC
  that lasts about 15 s. Instead the procedure is: release in steady level flight, wings level, no large elevator
  inputs until the door has stopped dripping. The flight test in M4 checks this.

## 4. Working-mechanism figures

| File (`fig/`) | Caption |
|---|---|
| `release_states.png` / `.svg` | The four states of the release, drawn to scale from the part data (side section at Y = 0 and plan view of the latch): (1) ground / safe, safety pin and red flag in; (2) armed for the main round, latch pin alone holds the door; (3) released, the servo pulls the pin 12.7 mm, the door swings to the 157° stop, air enters through the cap vent; (4) empty, only the puddle below the bore lip stays. |
| `release_unit_annotated.png` / `.svg` | Release unit exploded along Z (to scale): inner flange, bottle wall, outer gasket, base plate with lugs and knuckles, nut, door gasket, door with tab and knuckle, latch, safety and hinge pins; the parts that stay in the pod and those lifted out with the bottle. |
| `release_command_chain.png` / `.svg` | Command chain: transmitter switch → 2.4 GHz receiver channel → MG90S → arm and latch pin → door → water out, with the timing of each step and the safety pin as a mechanical lock. |
| `release_drain_mass_time.png` / `.pdf` | Water in the bottle against time after the door opens: level and nose-up pitch, n 1 and 0.8, Cd 0.6 and 0.8, ideal vent and no vent; dashed lines show the 15 s target and the 10 g residual limit. |
| `release_residual_pitch.png` / `.pdf` | Water left after the drain against pod pitch, puddle only and with the estimated wall film; release band 0–3° shaded. |
| `release_vent_check.png` / `.pdf` | Drain time against vent flow area for vent opening pressures of 0–400 Pa; design area 10.6 mm². |
| `release_margins.png` / `.pdf` | Margins of the release (capability / demand): servo pull, travel, seal squeeze, pins and tab, drain time, residual, vent area; red bars fail. |
| `release_cg_time.png` / `.pdf` | Aircraft CG and water centroid X during the drain (n 1, pitch 2.3°, Cd 0.6). |
| `release_static_margin.png` / `.pdf` | Static margin during the drain, rigid water and with the quasi-static free-surface shift; R21 7 % and the 5–15 % band dashed. |
| `release_slosh_modes.png` / `.pdf` | First slosh frequencies along X and across Y against the water in the bottle, with the AVL short-period and phugoid bands. |
| `release_door_opening.png` / `.pdf` | Door angle after the pin clears the tab, in flight at 14 m/s and on the bench. |

## 5. Leakage prevention: the seal stack

| # | Leak path | How it is closed | Check |
|---|---|---|---|
| L1 | Neck cap (original Bisleri cap at the aft end) | Factory cap and liner; not opened in use | T1 |
| L2 | Fill hole Ø13.3 in the bottle top | Fill flange (P11a) inside, gasket outside, nut; the cap screws onto the stem against a 1 mm seal ring | T1, T3 |
| L3 | Vent holes in the fill cap | Silicone umbrella flap under the cap's top wall: opens inward at ≤ 50 Pa, seals harder as the inside pressure rises | T3, T4 |
| L4 | Outlet hole Ø17.3 in the bottle bottom | Oval saddle flange (P2) inside, pressed by the water; rubber gasket Ø30 / 17.3 outside, clamped by the base plate and nut | T1, T2 |
| L5 | Bore Ø14 → seat face | Door with a 2 mm EVA face gasket, held by the latch pin; squeeze 0.4 mm (5.2 N, holds 23 kPa) | T1, T2, T5 |
| L6 | Door opened by a bump or a servo glitch | Safety pin through the same tab until the main-round launch; a second pin, so one failure cannot open it | T7 |
| L7 | Door loaded at a belly landing | Valve recessed 3.5 mm above the belly skin (D-051); 3 mm clearance round the valve; front stop takes the nose-in load | T2 |
| L8 | Wet outside before inspection (rule) | Fill with the team's funnel through the nose hatch, wipe, then a 5 min dry check on paper towel | T1 |

## 6. Test plan (bench and field; all open)

| Test | How | Accept |
|---|---|---|
| T1 Static leak | Fill with 1000 mL, cap on, safety pin in; stand on dry paper 30 min, door down | No mark on the paper; mass loss ≤ 0.2 g |
| T2 Drop | Full aircraft (or pod + reservoir at flight mass) dropped flat on the belly onto grass / foam from the height for 10 g *(to set from a skid-crush test)*; 3 drops | No drop on the paper after each; door still latched; no crack |
| T3 Tilt | Full bottle in the pod, rotated ±90° in pitch and roll, 1 min at each | No leak at the cap or the outlet |
| T4 Vent opening | Cap on a syringe with a water manometer | Opens at ≤ 5 mm of water (50 Pa); shuts against 1 kPa from the inside |
| T5 Pressure / sun | (a) 20 kPa air into the full bottle for 5 min; (b) filled aircraft 30 min in the sun, then 10 min on paper | No leak; record the bottle bulge |
| T6 Drain | Pod level and at +3°, safety pin out, switch on; weigh the bottle before and after; video | 95 % out ≤ 15 s, residual < 10 g at 0–3°; 5 runs |
| T7 Release function | 20 cycles on the transmitter switch, BEC power; then switch with the safety pin in | Opens every time ≤ 0.3 s; with the safety pin in, the door stays shut and the servo does not stall-burn (≤ 5 s) |
| T8 Failsafe | Switch the transmitter off with the release channel closed | Receiver failsafe holds the release channel at "closed" |
| T9 Weigh-in | Reservoir lifted out, weighed full and after the drain test | Water released = mass difference; matches the drain run |

## 7. FMEA — reservoir and release (severity 1 low … 5 attempt lost / safety)

| Failure mode | Effect | Cause | Sev. | Mitigation |
|---|---|---|---|---|
| Door weeps before the release | Score zero (visible leak) | Too little squeeze, foam set, warm bottle pressurised | 5 | 0.4 mm squeeze; replace the foam each event; shade and a late fill; T1, T5 |
| Door opens early in the main round | Water dropped outside the zone | Servo glitch, interference, wrong switch | 5 | Pull the safety pin only at the launch; switch with a guard; failsafe = closed (T8) |
| Door does not open | No water released | Pin seized (dirt, glue), servo stall, link broken, safety pin left in | 5 | Servo margin ≥ 9.9; pre-flight function test; red flag visible; T7 |
| Slow drain | Water still on board after the zone | Vent opening too high, small vent, n < 1 | 4 | Vent ≥ 16.5 mm² opening ≤ 50 Pa (T4); chamfered bore; release level at n ≈ 1 |
| High residual | Lower main-round score | Nose-up or nose-down attitude at the end of the drain | 3 | Hold 0–3°; residual < 10 g from −3° to +4.5° |
| Flange or gasket leak at the outlet | Leak before the release | Gasket pinched, nut loose, PET split at the hole | 5 | Hole cut with a step drill; torque by hand; T1–T3 after every rebuild |
| Vent leaks outward | Leak or water in the pod | Umbrella flap lifted or torn | 4 | Flap inspection; T4 |
| Bottle moves at landing | Valve loaded, CG shift | Strap loose, saddle crushed | 4 | Front stop (FEA margin 1.13); straps checked pre-flight; 3 mm clear round the valve |
| Door hits the prop wash or the belly | Damaged door | No stop | 2 | Flap stop at 157° (D-061) |
| Slosh couples with pitch | Pitch oscillation during the drain | Elevator inputs at 1–2 Hz | 3 | Steady level flight during the drain; short period well damped (ζ ≈ 0.8) |
| Safety pin lost in flight (qualifier) | Door relies on one pin | Flag pulled out by the airflow | 3 | Pin pushed through both lugs, flag cord tied off; the latch pin also holds |
