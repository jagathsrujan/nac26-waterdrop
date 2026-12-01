# Manufacturing — rev B build: parts, laser, prints, jigs, schedule, cost

Everything here is computed from the generated build kit, so it follows the model: the DXF sheets, `nesting.json` /
`loops.json`, the STL files, `build-kit/PRINT_LIST.md`, `MATERIALS.md`, `materials.csv`, `BUILD_GUIDE.md` and
`check/bodies.json`. Prices come from `abstract/research/components_robu.csv` (Robu.in and other Indian shops,
1 Dec 2026). The numbers come from `results.json`, which `manufacturing.m` writes. Rates marked *(est.)* are estimates,
not measurements.

How to run it again: `python analysis/manufacturing/parse_kit.py` → `manufacturing.m` (MATLAB) →
`python analysis/manufacturing/mfg_figures.py`.

## Headline numbers

| | Value |
|---|---|
| Laser parts | **226** (198 balsa 1.5 mm, 28 birch ply 1.5 mm), every part with its name engraved |
| Laser sheets | **45**: 44 balsa 100 × 300 (cut from 15 sheets of 100 × 1000) + 1 birch 300 × 300 |
| Material use of the laser sheets | balsa **40.6 %** (0.536 of 1.320 m²), birch 43.7 % (0.039 of 0.090 m²) |
| Cut / engrave length | **112.0 m** cut (balsa 105.6, birch 6.4), **10.7 m** engraved; 1135 cut loops, 2343 engrave strokes |
| Laser time *(est.)* | **3.5 h** nominal (2.2 h fast, 6.9 h slow) |
| Hand-cut strip and sheet stock | 80 pieces: 76 balsa (13.6 m from 6 sheets of 100 × 1000), 4 carbon strips |
| 3-D prints | 86 pieces: 66 PLA jig pieces (incl. 24 pins) **1.28 kg**, 19 PETG flight parts **51 g** + the funnel; **≈ 47 h** on one Bambu P1S *(est.)* |
| Flight bodies in the model | 391 |
| Build labour *(est.)* | **60 h** at 6 min per build-guide step (91 h at 9 min per step for a first build) |
| Build time | team of 2: **11** working days; team of 3: 9; team of 4: 9 (4 h per person per day, *est.*) |
| **Total cost** | **₹ 49 850** incl. 15 % contingency (₹ 42 540 without the ground equipment and tools) |

## Part counts by material and assembly (flight bodies, `bodies.json`)

| Assembly | Balsa | Birch ply | Carbon | PETG | PET (hinges, bottle) | Steel | Other | Total |
|---|---|---|---|---|---|---|---|---|
| Pod | 122 | 26 | 2 | 7 | — | — | 1 birch dowel | 158 |
| Wing + ailerons | 140 | — | 2 | 8 | 8 | 6 | 4 electronics | 168 |
| Tail + elevator + rudder | 12 | 2 | 4 | 5 | 9 | 11 | 2 servo arms | 45 |
| Reservoir | — | — | — | 4 | 1 | — | — | 5 |
| Electronics | — | — | — | — | — | — | 15 | 15 |
| **Total** | **274** | **28** | **8** | **24** | **18** | **17** | **22** | **391** |

How each part is made: 226 laser parts; 80 strip / sheet pieces (spar caps, LE, TE, D-box, cap strips, keels, longerons);
19 PETG prints (nose ring, release-servo mount, tail block, servo frames and hatches, horns, reservoir outlet stack, door,
fill unit, rub plates); bought parts (5 MG90S, motor, ESC, LiPo, receiver, hinges, wire, magnets, bands).

## Laser cutting

| Material | Sheets | Parts | Sheet area | Part area | Use | Cut | Engrave | Time fast / nominal / slow |
|---|---|---|---|---|---|---|---|---|
| Balsa medium 1.5 mm, 100 × 300 | 44 | 198 | 1.320 m² | 0.536 m² | 40.6 % | 105.6 m | 9.6 m | 122 / 194 / 382 min |
| Birch ply 1.5 mm, 300 × 300 | 1 | 28 | 0.090 m² | 0.039 m² | 43.7 % | 6.4 m | 1.1 m | 10 / 17 / 33 min |
| **Total** | **45** | **226** | 1.410 m² | 0.575 m² | 40.8 % | **112.0 m** | **10.7 m** | **2.2 / 3.5 / 6.9 h** |

Rates used *(est.)*: balsa cut 40 / 20 / 8 mm/s; birch cut 15 / 8 / 4 mm/s; engrave score 150 / 80 / 40 mm/s;
0.2 / 0.3 / 0.5 s per pierce (every cut loop and engrave stroke); 1.5 / 2 / 3 min handling per sheet. Published balsa
settings range from 6.7 mm/s (low-power machine) to about 127 mm/s (Glowforge) [R41], so the shop's own test cut sets the
real speed. Use of the sheets is low because the balsa sheets are only 100 mm wide and every part is turned to its
grain. The off-cuts are the repair stock.

## 3-D printing (Bambu P1S, *est.*)

| Group | Material | Pieces | Filament | Plates | Print time |
|---|---|---|---|---|---|
| Pod jigs J1–J5 | PLA | 12 | 474 g | 3 | 16.1 h |
| Jig base JB-A … D2 | PLA | 5 | 391 g | 4 | 13.4 h |
| Jig base pins (20 + 4 spare) | PLA | 24 | 9 g | 1 | 0.4 h |
| Wing cradles WC1–WC5 (L / R, front / rear) | PLA | 20 | 289 g | 2 | 9.8 h |
| Tail jigs TJ1 (× 4), TJ2 | PLA | 5 | 112 g | 1 | 3.8 h |
| Aircraft parts (nose ring, servo mount, tail block, frames, hatches, horns) | PETG | 9 | 26 g | 1 | 1.5 h |
| Reservoir parts (flange, base plate, nut, door, fill unit, arm, funnel) | PETG | 9 | 24 g | 1 | 1.4 h |
| Wing rub plates | PETG | 2 | 1 g | 1 | 0.2 h |
| **Total** | | **86** | **1276 g PLA + 51 g PETG** | 14 | **46.6 h** |

Filament estimate *(est.)*: shell = surface area × 3 walls (PLA, 1.26 mm) or 4 walls (PETG, 1.68 mm), plus 25 % / 30 %
infill of the rest; ρ 1.24 / 1.27 g/cm³. Print rate 30 g/h PLA, 18 g/h PETG, plus 0.1 h per plate. The model's
own jig mass (`bodies.json`, 0.3 × solid) is 599 g, so the jig filament is 0.6–1.3 kg: buy 2 kg of PLA. PLA is used
only for the jigs (it softens in the sun, R12); everything that flies is PETG.

## Jigs (all printed, removed after the build; D-069)

| Jig | Pieces | Used in build-guide stage | Purpose |
|---|---|---|---|
| JB-A, JB-B, JB-C, JB-D1, JB-D2 + 20 pins | 25 | 4–11 | Pinned, keyed jig base: the flat datum for the whole pod |
| J1a / J1b nose and tail wedges | 2 | 5 | Hold the sloped nose and tail-cone floors at their angles |
| J2 squares (1L, 1R, 2L, 2R) | 4 | 8 | Hold the sides square to the floor |
| J3 nose tapers L / R | 2 | 8 | Set the nose taper in plan |
| J4a / J4b boom cradles | 2 | 10 | Hold both booms parallel through the bulkhead and end former |
| J5a / J5b seat gauges | 2 | 11 | Sand the wing seat to the airfoil and the +3° incidence |
| WC1–WC5 wing cradles (L / R, front / rear) | 20 | 13–18 | Hold the ribs at the airfoil and set no twist |
| TJ1 squares (× 4), TJ2 stabiliser level | 5 | 20 | Fin square to the stabiliser; stabiliser level |

## Build process and schedule

`fig/build_process_flow`: laser cutting and printing → lamination → pod on the jig base / wing on the cradles / tail →
covering → systems → reservoir and release → checks.

| Task (build-guide sections) | Labour (h) | Crew | Cure overnight |
|---|---|---|---|
| Buy material, slice prints | 3.0 | 2 | — |
| Print jigs and PETG parts (printer, unattended) | machine ≈ 47 h | — | — |
| Laser cutting (shop) | machine 3.5 h + 4 h lead *(est.)* | — | — |
| Lamination: sides, thick parts (1–3) | 6.6 | 2 | yes |
| Pod on the jig base (4–11) | 10.9 | 2 | yes |
| Wing on the cradles (13–18) | 13.3 | 2 | yes |
| Ailerons (19) | 2.6 | 1 | yes |
| Tail surfaces (20) | 2.3 | 1 | yes |
| Reservoir and release unit (12 + outlet stack, door, servo) | 6.2 | 1 | — |
| Covering, skids, hinges (21–22) | 4.5 | 2 | — |
| Linkages (23) | 2.7 | 2 | — |
| Electronics, CG (24) | 2.4 | 2 | — |
| Checks: leak, drop, drain, release (`analysis/release` T1–T9) | 6.0 | 2 | yes |
| **Total labour** | **≈ 60 h** (91 h at 9 min per step) | | |

Hours *(est.)* = build-guide checkbox steps × 6 min × a stage factor: 1.5 lamination, 1.3 pod and wing, 3.0 covering,
2.0 electronics. Each person works 4 h a day. A task with a glue cure lets its successors start only the next day. The
list schedule (`schedule` in `manufacturing.m`) gives 11 working days for a team of 2 and 9 for 3–4. The critical path is
laser → lamination → pod → covering → systems → checks; with 4 people the wing and tail run beside the pod.

## Quality checks per stage

| Stage | Check | Accept |
|---|---|---|
| Laser | Kerf test (`build-kit/laser/kerf-test/`) before the first sheet; count parts against the cut list | Tab is a firm push fit; 226 / 226 parts |
| Lamination | Flat on the board, no dry spots, grain as engraved | ≤ 0.5 mm bow over 300 mm |
| Pod | Formers fully in their floor slots; J2 squares; wing seat sanded with J5 | Seat at +3° ± 0.3°; sides square ± 0.5° |
| Wing | On cradles until the D-box is closed | Twist ≤ 0.5° tip to tip; span 990 ± 2 mm |
| Tail | TJ1 / TJ2 in place while the glue cures | Stabiliser parallel to the wing ± 0.5°; fin 90° ± 1° |
| Covering, hinges | Iron at the film's temperature; CA hinges after covering | No wrinkles; each hinge holds a 10 N pull |
| Systems | Throws, servo centring, prop direction, failsafe | Throws as specified; failsafe: release channel = closed |
| Reservoir and release | T1–T9 in `analysis/release/README.md` | No leak; drain and residual as specified |
| Final | Weigh every group; CG check (`analysis/cg`); range check | Masses logged against `mass_table.md`; CG X 81 ± 4 loaded |

## Design-for-manufacture features

| Feature | Where | Count / value |
|---|---|---|
| Tabs and slots | Formers into floor slots, sides on tabs, finger joints floor–sides, saddle layers | 909 inner cut-outs, 161 of them rectangular slots |
| Kerf compensation | Slots drawn at the nominal stock; the shop sets the kerf offset from the kerf-test DXF | 1 test sheet per thickness |
| Engraved names and arrows | Every laser part: name, `< FWD` / `UP` / `< LE`, on the face that stays visible | 226 parts, 10.7 m engraved |
| Single stocks | One balsa (1.5 mm medium) and one ply (1.5 mm birch); thick parts laminated from 1.5 mm | 2 stocks (P1) |
| Pinned jig base | Printed base in 5 keyed tiles on 20 pins; all pod jigs locate on it | Removed after the build: no jig mass in flight |
| Grain-aligned nesting | Every balsa part turned to its grain on a 100 × 300 sheet; no part wider than 100 mm across the grain | 44 sheets |
| Joints bridged by the cross-laminate | Side joints in one layer covered by the other layer | all side joints |
| Self-aligning stacks | Saddle layers with floor tabs, keel notches and toothpick pins | 2 stacks |
| Printed hard points | Servo frames and mount, nose ring, tail block, outlet stack: exact fits, printed in PETG | 19 parts, 51 g |

## Cost estimate (₹, incl. GST; `components_robu.csv` 1 Dec 2026 unless marked)

| Category | ₹ | What |
|---|---|---|
| Propulsion | 1 759 | DYS D2830 1000 KV (1 379), 2 × GemFan 10×5 (280), prop adapter (100, placeholder) |
| Electronics | 4 557 | Hobbywing Skywalker 40A (1 829), 2 × Pro-Range 3S 1000 mAh (2 098), 5 × MG90S (630) |
| Radio | 5 749 | FlySky FS-i6 with FS-iA6B |
| Wiring | 1 139 | servo extensions, XT60, bullets, heat-shrink |
| Materials | 19 071 | 25 balsa sheets (6 875), birch ply 3-pack (3 351), carbon tube 10×8 (1 209) and strips (978), film (1 320), CA, epoxy, PVA, PETG (869) and 2 kg PLA (1 738, placeholder), magnets, horns, hinges, bands, wire |
| Services | 3 180 | laser cutting, 212 min at ₹ 15 / min (placeholder *est.*) |
| Spares | 1 532 | 2 MG90S, 2 props, repair balsa / ply (placeholder) |
| Ground equipment | 1 838 | charger SkyRC E3, LiPo checker |
| Tools | 4 521 | covering iron (est.), knife, sanding and solder (est.), LiPo bag, straps, thrust scale (est.) |
| **Subtotal** | **43 346** | |
| Contingency 15 % | 6 500 | |
| **Total** | **49 850** | ₹ 42 540 without the ground equipment and tools |

The line items are in `results.json` (`cost.lines`), each with its source. Prices marked "placeholder" were not captured
from a listing. Several items are out of stock on the research date (LiPo, HQProp, balsa at FlyingMachines): see
`abstract/research/COMPONENTS_ROBU.md`.

## Figures

| File (`fig/`) | Caption |
|---|---|
| `build_process_flow.png` / `.svg` | Build process of the laser-cut balsa kit on printed jigs, stages 1–9, with the quality check of each stage. |
| `build_gantt.png` / `.svg` | Build schedule for a team of 2 (11 working days) and a team of 4 (9 days), 4 h per person per day *(est.)*; shop and machine tasks in grey. |
