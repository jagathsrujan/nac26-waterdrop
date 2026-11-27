# Design history — how the aircraft got to rev B

Condensed 2026-11-27 from the stage plans, notebooks and studies of the old repository (tag
[`archive/pre-migration-2026-11-27`](https://github.com/jagathsrujan/water-drop-rc-wing/tree/archive/pre-migration-2026-11-27/design):
`01_weather_design_inputs.md`, `02_wing_plan.md`, `03_reservoir_plan.md`, `04_fuselage_plan.md`, `WING_DESIGNS.md`,
`logs/`, `studies/`, `OPTIMIZATION_PLAN.md`). Decisions are in [`DECISIONS.md`](DECISIONS.md); the current numbers
are in [`../KEY_NUMBERS.md`](../KEY_NUMBERS.md). Masses below are the estimates of each stage, not weighed.

## The approach

The score is water mass × 100 / empty mass, and the same aircraft must survive every flight (repairs only). So
every stage asked one question: **what is the lightest part that still meets the loads and the rules?** Each stage
was a short plan, a check of the options with numbers, a decision by the team (`DECISIONS.md`), a CAD model with
automatic checks (fit, clearance, mass), and pictures. Bought parts count at their catalogue mass; no part got a
mass budget (D-047), because a budget hides further savings.

## 1. Design inputs (stage 1, 2026-11-21)

Test flights in Bengaluru in December, the zonal at IIT Madras (Chennai) in January. Eleven seasons of airport
weather reports (METAR: VOMM, VOBG, VOBL, Iowa Environmental Mesonet) and reanalysis data (Open-Meteo) gave:

| | Bengaluru, December | Chennai, January |
|---|---|---|
| Field elevation | 890–915 m | ≈ 10 m |
| Afternoon temperature, mean / 95th percentile max | 26.5 °C / 29 °C | 29.5 °C / 32 °C |
| **Design air density** (hot afternoon, low) | **1.05 kg/m³** | **1.15 kg/m³** |
| Mean wind at 10 m, 12:00–16:00 / 90th percentile | 3.3–3.8 / 5.1–5.7 m/s | 4.1–4.7 / 6.2 m/s |
| Design gust at 10 m *(estimate)* | 8–9 m/s | 9–10 m/s |
| Main wind direction | east, north-east | east, north-east |

Surfaces in the sun reach 45–60 °C *(estimate)*, so PLA is not used on the competition aircraft (PETG, balsa,
carbon instead). The wing is sized at the thinner Bengaluru air; the venue air is 10 % denser.

## 2. Wing (stage 2, 2026-11-21 … 22)

- **Airfoil:** SD7062 against Clark Y, MH 114, NACA 6412 and the high-lift E423 / S1223 / CH10 (NeuralFoil,
  Re 180 000). The high-lift sections have 4–7 times the drag in cruise and after the release and 3 times the
  pitching moment; SD7062 has low drag over the whole CL range, a very gentle stall and a 14 % thick section for a deep
  spar (D-001).
- **Planform:** span 990 mm (10 mm under the rule for build tolerance), chord 280 mm, rectangular, no twist, no
  dihedral: the chord sweep traded score (−1.4 % per 20 mm of chord) against the loaded stall speed for a hand
  launch (D-002, D-012).
- **Build:** built-up balsa (137 g estimate) against LW-PLA print (176 g), hot-wire XPS (208 g) and PLA (410 g)
  (D-003). Two later studies confirmed it:
  - *Printed instead of balsa* (same geometry): 3–6 times heavier (469–1002 g), −35 to −59 % score. A wing
    redesigned for printing is still ≈ 191 g (−5.6 %), and its skins dent as easily as the balsa D-box. Printers are
    used for hard points and zero-mass jigs instead.
  - *Foam-block wing* (rev B wing, XPS blocks + printed LE / TE, modelled in full): 247.7 g against 156.6 g, −13.3 %
    score, above the stall-speed limit and weak in the sun. Not adopted.
- **Wing rev A CAD** (FreeCAD, stages A–C): ribs with lightening holes, carbon-capped spar, false spar, sheeted
  D-box, ailerons with CA hinges, MG90S servos in printed PETG frames, band rub plates; 21 laser sheets; 156.6 g.
- **Lift performance:** wing CLmax 1.35 *(estimate, 0.85 × section)*; loaded stall 8.9 / 8.5 m/s (Bengaluru /
  Chennai), 9.2 / 8.8 m/s with the tail download.

## 3. Water reservoir (stage 3, 2026-11-22)

- The reservoir was designed **before** the fuselage (D-033): it holds 63 % of the loaded mass, so it sets the CG
  and the pod shape.
- Container: a 1 L Bisleri PET bottle (light, sealed, replaceable) (D-035), lying horizontally along the pod, neck
  aft, with the water centroid at X 80, the empty-aircraft CG: **the CG does not move when the water is released**
  (D-037).
- Release: valve concepts compared on a 3D page; chosen the pin-latched trap door (V2), hinged at its rear edge,
  on a bulkhead unit at the bottle bottom, pulled by one servo on one channel (D-034, D-040, D-041). Outlet Ø14 bore:
  drain ≈ 11.5 s, under 10 g left at 0–3° pitch (D-045).
- Leakage: oval saddle flange through the bottle wall with an outer gasket (D-042), valve recessed 3.5 mm above the
  belly so a landing cannot load it (D-051), passive one-way vent in the fill cap (D-043, D-050), a second safety pin
  with a red flag so the flap cannot open in the qualifier or on the ground (D-044).
- Filled in place through the cap under the magnet nose hatch (D-049, D-056); lifted out through the top with the
  wing off for the weigh-in (D-046). Reservoir 47.5 g without the servo (rev A.2).

## 4. Fuselage and tail (stage 4, 2026-11-22 … 23)

- **Concept:** a printed pod with twin carbon tube booms (concept U, D-052) was modelled first (rev A: 120.9 g in
  ASA-Aero, 211.3 g in PLA, without internal structure). Twin Ø10 / 8 tubes (D-063), tractor motor, cruciform
  built-up balsa tail with the stabiliser at Z +45 to stay out of the wing wake (D-055, D-057).
- **Load set** (D-064): belly landing 10 g, nose-in 10 g, hand launch 5 g with a finger squeeze, motor, band
  preload, 3 g flight, tail loads; ultimate = 1.5 × limit.
- **Balsa box pod (rev B):** a flat-panel balsa box with ply formers was modelled for comparison (D-067), then
  re-designed for balsa construction (cross-laminated sides, formers that drop into floor slots, keels) and adopted
  with four mass trims (D-068): 131 g, empty ≈ 687 g, score ≈ 145. A printed pod made strong enough for the load
  set would be ≥ 150 g.
- **Assembly aids** (D-069): tabs and slots on every laser part; removable printed jigs.
- Wing hold-down by rubber bands over carbon side stubs (D-053); hand-launch grip under the belly at the CG (D-054).

## 5. Rev B in Fusion (2026-11-24)

The whole aircraft was remodelled in Autodesk Fusion for laser cutting, built live through a local bridge from the
same parameter files: every part is its own flat component with its name engraved, so the laser files, the cut
list, the mass table, the 3D build game and the BOM all come from one model. Added: aileron and tail linkages,
CA hinges, a moving assembly, 37 printed jigs on a pinned, printed jig base, dovetail and slot fits. Empty ≈ 721 g,
score ≈ 138.

## 6. Optimisation (P1–P3, 2026-11-26)

- **P1 — one balsa stock.** 21 wood line items were reduced to two: **1.5 mm medium balsa** (thicker parts laminated
  from it, triangle longerons become L sections) and **one 1.5 mm birch ply sheet**. 1.5 mm keeps the mass (2 mm
  adds 45 g; 1 mm needs 139 laminated parts and 33 g of glue; 3 mm cannot wrap the D-box). Balsa is designed at the
  generic local grade (strength at 0.12, mass at 0.14 g/cm³); sheet density matters about five times more than any
  other choice (±0.02 g/cm³ = ±29 g).
- **P2 — lightening.** Ranked list with grams and stress margins (MATLAB hand checks, cited material data): one-layer
  tip ribs, hex cells in the pod sides, windows in the hatch, trays, floor and deck; strength fixes for the front
  stop (crossed birch, wider spokes), floor pads and the wing root web; receiver and battery forward for the CG; a
  bookkeeping fix (two printed parts had been counted as steel). −19.9 g. Lighter booms were deferred.
- **P3 — implemented** in the Fusion model: 226 laser parts on 44 balsa sheets + 1 birch sheet; **702.6 g empty,
  score 141.8**, CG X 82.4.

## 7. Analysis (P4–P6, 2026-11-26 … 27)

- **Tools** (P4): Ansys (licence rejected) and Flow5 / XFLR5 (not installed) were not usable; AVL 3.52 for the
  aerodynamics, SOLIDWORKS Simulation for the FEA (benchmark against beam theory within 1 %), SOLIDWORKS Flow
  Simulation for the CFD, MATLAB for hand calculations.
- **Aerodynamics** (P5, AVL from the part data): static margin 12.6 % MAC, trimmed CLmax 1.35, loaded stall 9.22 m/s
  (Bengaluru) / 8.81 m/s (Chennai), best loaded L/D ≈ 11 at 14 m/s. CFD geometry prepared; no CFD solved yet.
- **Structure** (P6): wing box at n = 6, the grip-zone pod side, the pod side outside the grip zone and the front
  stop under the nose-in load. Two cases are below a margin of 1.0 (`KEY_NUMBERS.md`): open for the next stage.

## 8. Lessons that shaped the design

- Weigh the material: balsa density is the biggest single lever on the score.
- Design the payload first; put the water on the CG.
- Print the hard points and the jigs, not the structure.
- Keep one model as the source of every file, and check fits and masses automatically after every change.
