# Decisions — the aircraft as it is now (rev B)

Condensed 2026-11-27 from the full record (68 KB, D-001 … D-069 and the optimisation gates) in the old repository,
tag [`archive/pre-migration-2026-11-27`](https://github.com/jagathsrujan/water-drop-rc-wing/blob/archive/pre-migration-2026-11-27/design/DECISIONS.md).
Each line: what was decided, why, who. The full record has the options, numbers and how to reverse each one.
Numbers that changed later are given as they are now; `KEY_NUMBERS.md` has the current values.

## Whole aircraft

| ID | Decision | Why | By |
|---|---|---|---|
| D-047 | No fixed mass limit for any part; each stage reports its mass and score effect. Bought parts at their catalogue mass until weighed (`aircraft/FIXED_MASSES.md`) | Score = water × 100 / empty mass: lighter is always better, limits only hide that | user |
| D-064 | Design load set (limit; ultimate = 1.5 × limit): belly landing 10 g; nose-in 10 g + 5 g down; hand launch 5 g + 1 g with a 20 N finger squeeze each side; motor 12 N + 0.3 N·m; band preload 50 N; 3 g flight; tail loads | Same aircraft for every flight, repairs only (rules) | user |
| D-066 | Electronics: DYS D2830 1000 KV, HQProp 10 × 5 fixed (no folding prop), Hobbywing 40 A ESC, 3S 1000 mAh LiPo, 5 × MG90S | Robu stock; simple, robust; prop well under the 13 in rule | user |
| Fusion | Rev B remodelled in Autodesk Fusion for laser cutting (every part its own flat component, name engraved); the old FreeCAD parameter files stay the numeric source (`aircraft/lib/`) | One model that gives the laser files, jigs, BOM and build game | user |
| P1 | One balsa stock, **1.5 mm medium** (generic local grade: strength at 0.12, mass at 0.14 g/cm³); thicker parts laminated from it; one **1.5 mm birch ply** sheet; no lite-ply | Two wood items to buy instead of 21, same mass as before | user, 2026-11-26 |
| P2 | Lightening and fixes 1–12 (tip ribs one layer, hex cells in the pod sides, hatch, trays, floor and deck windows, crossed birch front stop with 14 mm spokes, floor pads, 2-layer wing root web, receiver and battery forward for the CG) | −19.9 g with the mass bookkeeping fix | user, 2026-11-26 |
| M4-1 | Front stop spokes 14 → **22 mm** (2 × 1.5 mm birch, crossed) | FEA at the nose-in ultimate load: margin 0.86 → 1.13; +0.4 g. A third sheet (1.99) costs +6.4 g and moves the nose geometry | user, 2026-11-27 |
| M4-2 | **No hex cells in the pod side laminates** (hatch, tray, floor and deck windows stay) | Under the 10 N thumb press (LC8, 15 N ultimate) a hexed side panel has FEA margin 0.15, a solid one 1.17; +3.8 g | user, 2026-11-27 |
| M4-3 | Handling rule: squeeze the pod only in the grip zone (LC3 applies there only) | A 30 N squeeze on a side outside the grip zone gives margin 0.58 even solid | D-064, D-068 |
| M5-1 | Reservoir drain fix: cap vent holes Ø1.5 → **Ø2.0** (6 holes, 18.8 mm²) under a low-pressure umbrella flap (opens ≤ 50 Pa), **rounded Ø14 bore entry** (r 2 mm, Cd ≈ 0.8), door gasket squeeze 0.2 → **0.4 mm** | Drain model: 18.1 s → **14.3 s** at 1 g (16.2 s at 0.8 g); seal margin at the 10 g belly landing 1.36 → 2.7 (ultimate 1.8); servo pull margin stays ≥ 3.4 | user, 2026-12-01 |
| M5-2 | Propeller 10 × 5 → **9 × 6** (APC-E type) | T/W ≤ 1.5 rule: DYS test 953 g (10 × 5) vs 820 g (9 × 6) at 11.7 V → T/W 1.36 → 1.17 at 702 g; a fresh pack pushed the 10 × 5 to ≈ 1.5 and over the motor's 210 W | user, 2026-12-01 |
| M5-3 | Dihedral stays 0° | AVL spiral mode slowly divergent (time to double 5 s bare wing, ≈ 53 s with the high-wing effect): pilot-held; a centre joint would add mass and FEA work | user, 2026-12-01 |
| M5-4 | Radio: FlySky FS-i6 transmitter + FS-iA6B receiver (14.9 g), plain PWM receiver mode, failsafe throttle off set from the Tx | 2.4 GHz rule, no gyro; in stock on Robu | Claude, from the component study |
| P2-13 | Booms stay 10 × 8 mm carbon (8 × 6 would save 9.4 g) | Tail stiffness not proven | user |
| P4 | Analysis tools: AVL 3.52 (aero), SOLIDWORKS Simulation (FEA), SOLIDWORKS Flow Simulation (CFD), MATLAB (hand calcs) | Installed and licensed here; Ansys licence fails, Flow5 / XFLR5 not installed | Claude, from tests (`analysis/TOOLS.md`) |
| Risk | The loaded stall speed is above R6 (9.0 m/s at ρ 1.05) — accepted for the test flights | Lighter than any stronger alternative; Chennai stall is below 9.0 | user (D-052 risk note) |

## Wing

| ID | Decision | Why | By |
|---|---|---|---|
| D-001 | Airfoil SD7062 | Low drag over the whole CL range, very gentle stall, small pitching moment, 14 % thick (deep spar) | user |
| D-002 | Rectangular, chord 280 mm, span 990 mm | Stall speed for a hand launch; 10 mm under the 1 m rule for build tolerance. Final chord after a throw test (open) | user |
| D-003 | Built-up balsa wing | Lightest wing that is still repairable | user |
| D-004 | Spar: carbon strip caps with balsa, balsa shear webs, sheeted D-box; design load factor 6 | Strength margin at the lightest mass | Claude (calc) |
| D-005 | Incidence +3° to the pod, no washout | Pod near level in loaded cruise; rectangular wing stalls at the root first | Claude (rule) |
| D-006 | Ailerons 25 % chord, ±15°, between ribs y 110 and 440 | Typical sport sizing | Claude (rule) |
| D-007 | High wing | Reservoir under the wing near the CG | user |
| D-008, D-053 | One-piece wing on rubber bands: carbon side stubs at the front (X ≈ −6), through dowel at the rear (X 295) | Wing comes off for the reservoir; bands give way in a crash | user |
| D-009 | Servo frames, hatches, horns and band rub plates printed in PETG | Exact fits; PETG survives the Chennai sun (PLA does not) | Claude, from user input |
| D-010 | MG90S metal-gear servos | 1 kg·cm needed with a factor 2; metal gears survive a hard landing | Claude (calc) |
| D-011 | Laser-cut parts from DXF | Accurate, repeatable; any laser shop can cut them | Claude (rule) |
| D-012 | Dihedral 0° | Simpler build; ailerons give the roll control | user |
| D-013 … D-022 | Detail fits: tip layout, false spar crossing, aileron end ribs, centre sheeting grain, rib holes and wire path, 4 CA hinges per aileron, servo installation | Mass and buildability; numbers in `wing_params.py` | user / Claude |

## Water reservoir and release

| ID | Decision | Why | By |
|---|---|---|---|
| D-033 | Reservoir designed before the fuselage; its envelope and CG are fuselage inputs | The water sets the CG and the pod shape | user |
| D-035 | Container: 1 L Bisleri still-water PET bottle | Light, sealed, available, replaceable | user |
| D-037 | Bottle horizontal along the pod, neck aft; water centroid at X 80 (the empty CG) | CG does not move when the water goes | user |
| D-034, D-040 | Release: pin-latched trap door (V2), hinged at its rear edge, on a bulkhead unit at the bottle bottom | One servo pulls one pin; a rear hinge lets the flap trail open out of the stream | user |
| D-041 | Release servo beside the valve, straight pin pull | Short, direct link | user |
| D-042 | Outlet: oval saddle flange through the bottle wall, Ø14 bore, gasket outside | Only form that passes the neck with a Ø14 bore | user |
| D-043, D-050 | Passive one-way vent inside the fill cap | No line or extra servo force; shuts under inside pressure | user / Claude |
| D-044, D-058 | Second safety pin with a red flag through the latch; pulled before the reservoir is lifted out and before the main-round launch | The flap cannot open on the ground or in the qualifier even if the servo moves | user |
| D-045 | Drain ≤ 15 s; less than 10 g left at 0–3° pitch | Water left in counts against the score; release near level | user |
| D-046 | Reservoir lifts out through the top with the wing off; front stop takes the nose-in load; 2 saddles, 2 straps; 3 mm clear round the valve | Removable for the weigh-in; no load into the valve | user |
| D-049, D-056 | Filled in place: lift the magnet nose hatch, open the cap, fill with the team's funnel | No removal for each fill | user |
| D-038 | No hole through the wing | Keeps the wing structure whole | Claude, confirmed by user |
| D-051 | Belly 6 mm lower so the valve is recessed 3.5 mm | Belly landing loads do not reach the valve | user |
| D-061 | Flap stop at the aft edge of the belly opening (flap stops at 157°) | Flap cannot swing into the prop wash or hit the belly | user |

## Fuselage and tail

| ID | Decision | Why | By |
|---|---|---|---|
| D-068 | Balsa box pod (rev B), twin carbon tube booms, tractor motor | Only pod that met the D-064 loads at low mass (a strong printed pod is ≥ 150 g) | user |
| D-069 | Laser parts self-locate with tabs and slots; printed PLA jigs on a pinned, printed jig base are removed after the build | Accurate build with no measuring; no jig mass in flight | Claude, asked by user |
| D-054 | Hand-launch grip: palm under the belly at the CG (X 40–120), fingers on the sides | Launch at the CG; the grip zone is reinforced with birch ply | user |
| D-059 | Local wall pocket for the release-servo arm (≥ 3 mm clearance) | The grip squeezes this wall | user |
| D-057 | Cruciform tail, stabiliser at Z ≈ +45 | Out of the wing wake in loaded cruise; clear of the ground at touchdown | user |
| D-055 | Tail surfaces built-up balsa with film | Lightest tail (≈ 14 g against 18–30 g for sheet or print) | user |
| D-063 | Boom tubes Ø10 / 8 mm carbon | Tail stiffness (2.1× the Ø8 / 6 tube) | user |

## Dropped (kept in the archive for the record)

| ID | What | Replaced by |
|---|---|---|
| D-023 | Wing mass limit 160 g | D-047 (no limits) |
| D-024 … D-032 | Foam-block (XPS) wing rev B: modelled, not adopted | balsa wing rev A, D-003 |
| D-036 | Bottle ports at the neck | D-037 (horizontal bottle, bulkhead outlet) |
| D-039 | Reservoir CAD in FreeCAD only | Fusion remodel |
| D-052 | Printed (PLA / ASA) pod, concept U | D-068 (balsa pod) |
| D-060, D-065 | Pod structure study (stage F-S) | removed by the user; D-064 load set kept |
| D-062, D-067 | Rev A printed pod build departures; balsa pod comparison | D-068 |
