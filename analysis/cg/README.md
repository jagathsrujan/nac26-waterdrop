# CG management — rev B

CG table by group, the allowed CG range, the battery trim, the CG during the water release, and the pre-flight CG check.
Frame: X aft from the wing LE (the 280 mm chord starts at X 0), Z up, mm. The numbers come from `results.json`, which
`cg_analysis.m` writes. It reads `mass_items.json`, which `export_masses.py` makes with the method of
`analysis/optimisation/p2_cg.py` (the method behind KEY_NUMBERS). **Masses are design-density and catalogue estimates;
nothing is weighed yet.**

How to run it again: `python analysis/cg/export_masses.py` → `cg_analysis.m` (MATLAB) → `python analysis/cg/cg_diagram.py`.
The release CG comes from `analysis/release/results.json`, so run the release analysis first.

## Method

Each body of `aircraft/model/check/bodies.json` is placed at the centre of its bounding box (an estimate of its
centroid). Two PETG parts that the pod build tagged as steel are re-massed. The electronics placeholders take their
catalogue masses (`aircraft/FIXED_MASSES.md`), jigs are left out, and the film and glue lines of the mass table sit at
the centroid of their assembly. Water: 996 g. KEY_NUMBERS puts it at X 80.0. The slice geometry of the bottle
(`analysis/release`) puts the full-bottle centroid at X 80.5, Z −60.5 at the cruise pitch of 2.3°. The result checks
against KEY_NUMBERS: empty 702.4 g at X 82.4.

## CG table by group (empty aircraft)

| Group | Mass (g) | X (mm) | Z (mm) | Moment (g·mm) | Share |
|---|---|---|---|---|---|
| Electronics | 245.7 | −82.1 | −70.5 | −20 168 | 35.0 % |
| Wing | 186.9 | 103.9 | 1.0 | 19 416 | 26.6 % |
| Pod | 135.6 | 45.7 | −67.5 | 6 194 | 19.3 % |
| Tail | 75.7 | 544.6 | −27.0 | 41 237 | 10.8 % |
| Reservoir (bottle, outlet, door, fill unit) | 43.0 | 105.1 | −63.8 | 4 526 | 6.1 % |
| Ailerons R + L | 9.8 | 241.4 | −8.7 | 2 360 | 1.4 % |
| Elevator | 4.5 | 753.5 | 44.7 | 3 398 | 0.6 % |
| Rudder | 1.2 | 757.8 | 50.4 | 907 | 0.2 % |
| **Empty** | **702.4** | **82.4** | **−44.0** | | 29.4 % MAC |
| Water (1000 mL) | 996 | 80.0 (KEY_NUMBERS) / 80.5 (geometry) | −60.5 | | |
| **Loaded** | **1698.4** | **81.0** (81.3 with the geometry centroid) | −53.7 | | 28.9 % MAC |

Main items (the circles of `fig/cg_side_view`): battery 85 g at X −120; motor + collet + prop 71 g at X −194; ESC 36 g
at X −62; receiver 13.5 g at X −54; release servo 13.4 g at X 70; tail servos 26.8 g at X 217; wing servos 27.4 g at
X 133; wing structure 169 g at X 107; pod structure 136 g at X 46; tail structure 81 g at X 559; reservoir 43 g at
X 105; water 996 g at X 80.5.

## Allowed CG range

Neutral point X 116.3 (AVL, KEY_NUMBERS). MAC 280 mm (rectangular wing). CG X = 116.3 − SM × 280.

| Limit | Static margin | CG X |
|---|---|---|
| Forward | 15 % | **74.3** |
| Aft, brief R21 | 7 % | **96.7** |
| Aft, absolute | 5 % | 102.3 |
| Empty / loaded (design) | 12.1 % / 12.6 % | 82.4 / 81.0 |
| During the release (rigid water) | 12.5 → 11.6 (minimum) → 12.0 % | 81.3 → 83.8 → 82.7 |
| During the release with the quasi-static free-surface shift *(est.)* | ≥ 8.5 % | — |

All the flight states stay inside 74.3–96.7. The water centroid is at the empty CG (D-037), so the release moves the CG
by only 1.4 mm end to end and 2.5 mm at the worst point mid-drain.

## Battery trim sensitivity

| | Empty (702 g) | Loaded (1698 g) |
|---|---|---|
| CG shift per 10 mm of battery travel (85 g) | **1.21 mm** | **0.50 mm** |
| Battery slide range on the tray (bal_params) | X −120 … −68.5 (now at −120, the front end) | same |
| CG reachable with the battery alone | X 82.4 … 88.6 | X 81.0 … 83.6 |
| Battery move for CG X 80 | −19.8 mm (in front of the tray) | −19.8 mm |
| Other levers (empty) | receiver 0.19 mm per 10 mm; 1 g at the nose (X −180) −0.37 mm; 1 g in the tail (X 690) +0.86 mm | |

The battery is already at the front of its range. It can only move the CG aft, by up to 6.2 mm empty and 2.6 mm loaded.
Both stay inside the band, so no ballast is planned. If the weighed aircraft comes out tail-heavy, first move the
receiver and ESC forward, then add nose ballast (0.37 mm per gram, empty).

## Pre-flight CG check

1. Mark the wing's lower surface at Y ±80 mm (outboard of the pod) with three lines: **X 74.3** (forward limit, SM 15 %),
   **X 81** (loaded target) and **X 96.7** (aft limit, R21 SM 7 %).
2. **Empty check** (wing banded on, battery and receiver in, reservoir installed and empty, both pins in): put the
   aircraft on a CG balancer, or on two fingertips under the marks. It must balance with the pod level between X 77
   and X 85 (SM 14.0–11.2 %); the design value is X 82.4. Move the battery on its hook-and-loop strap: 10 mm moves the
   CG 1.2 mm.
3. **Loaded check** (1000 mL in, cap on): it should balance at X 81 ± 4. The CG moves 1.4 mm forward when the bottle
   is filled; a bigger move means the bottle has shifted in its saddles.
4. Record both balance points and the battery position on the flight card. Repeat after any repair or part change.

## Figures

| File (`fig/`) | Caption |
|---|---|
| `cg_side_view.png` / `.svg` | Side view of rev B: pod outline, SD7062 wing at +3°, booms and tail, bottle; main masses as circles (area ∝ mass); zoomed ruler with the empty, loaded and mid-drain CG, the neutral point, the SM 5–15 % band and the R21 aft limit. |
| `cg_battery_trim.png` / `.pdf` | CG against the battery position on the tray, empty and loaded; the SM 15 % and R21 7 % limits dashed; the battery as built dotted. |
| `../release/fig/release_cg_time.png` | CG and water centroid during the drain. |
| `../release/fig/release_static_margin.png` | Static margin during the drain, with and without the free-surface shift. |
