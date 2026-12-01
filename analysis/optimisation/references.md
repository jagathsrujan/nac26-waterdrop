# References — optimisation and simulation of the rev B water-drop aircraft

Shared by every phase (P1–P7). Each entry says what was taken from it and where. **Estimates** (values not taken
from a source or computed from one) are listed separately at the end and are marked *(estimate)* in the reports.

## Sources

**[R1]** Kretschmann, D.E. *Mechanical Properties of Wood*. Chapter 5 in: Forest Products Laboratory, *Wood
Handbook — Wood as an Engineering Material*, General Technical Report FPL-GTR-190, USDA Forest Service, Madison WI,
2010 (with 2018 errata). Read from https://research.fs.usda.gov/treesearch/37427 (2026-11-26). (The 2021 edition,
FPL-GTR-282, could not be fetched; FPL blocks automated downloads.)

| Used for | Where | Value |
|---|---|---|
| Balsa (*Ochroma pyramidale*), 12 % MC | Table 5-5a (metric), p. 5-18 | SG 0.16; MOR 21,600 kPa; MOE 3,400 MPa; work to max. load 14 kJ/m³; compression ∥ 14,900 kPa; shear ∥ 2,100 kPa |
| Same, inch-pound check | Table 5-5b, p. 5-22 | MOR 3,140 lbf/in²; MOE 0.49 × 10⁶ lbf/in²; compression ∥ 2,160; shear ∥ 300 |
| Elastic ratios, balsa | Table 5-1, p. 5-2 | E_T/E_L 0.015; E_R/E_L 0.046; G_LR/E_L 0.054; G_LT/E_L 0.037; G_RT/E_L 0.005 |
| Elastic ratios, lite-ply and birch-ply proxies | Table 5-1, p. 5-2 | eastern cottonwood E_T/E_L 0.047; yellow birch E_T/E_L 0.050 |
| Poisson's ratios, balsa | Table 5-2, p. 5-3 | ν_LR 0.229; ν_LT 0.488; ν_RT 0.665; ν_TR 0.231; ν_RL 0.018; ν_TL 0.009 |
| Lite-ply proxy: eastern cottonwood (*Populus deltoides*), 12 % MC | Table 5-3a, p. 5-4 | SG 0.40; MOR 59,000 kPa; MOE 9,400 MPa; compression ∥ 33,900; compression ⊥ 2,600; shear ∥ 6,400 kPa |
| Birch-ply proxy: paper birch (*Betula papyrifera*), 12 % MC | Table 5-3a, p. 5-4 | SG 0.55; MOR 85,000 kPa; MOE 11,000 MPa; compression ∥ 39,200; compression ⊥ 4,100; shear ∥ 8,300 kPa |
| Coefficients of variation | Table 5-6, p. 5-26 | MOR 16 %; MOE 22 %; compression ∥ 18 %; compression ⊥ 28 %; shear ∥ 14 %; SG 10 % |
| Properties vs specific gravity | Table 5-11a, p. 5-29 | hardwoods, 12 % MC: compression ⊥ = 21,600 G^2.09 kPa (and the other functions) |
| Linear scaling with SG within a species | text, p. 5-26 | "within a species … linearly … related to specific gravity; … linear analysis is suggested" |
| Strength at an angle to the grain (Hankinson) | Eq. 5-2 and list, p. 5-29 | bending Q/P = 0.04–0.10 (lowest value used for across-grain bending) |

**[R2]** Borrega, M., Gibson, L.J. *Mechanics of balsa (Ochroma pyramidale) wood*. Mechanics of Materials 84 (2015)
75–90, doi:10.1016/j.mechmat.2015.01.014. Abstract only (full text rate-limited): balsa density 60–380 kg/m³; axial
modulus and strength, and bending and torsion properties, increase **linearly** with density; radial compression is
non-linear. Used as support for the linear density scaling of [R1]; no numbers taken.

**[R3]** Easy Composites Ltd. *Technical Datasheet CFP — Carbon Fibre Pultrusions*, version 1.0, revised
20/09/2024. https://media.easycomposites.eu/datasheets/EC-TDS-Carbon-Fibre-Pultrusions.pdf. Lengthways: tensile
strength 400–500 MPa, tensile modulus 28–40 GPa, compressive strength 200–320 MPa, flexural strength 250–400 MPa;
density 1.30–1.50 g/cm³; 0.5 × 3 mm strip listed. "Typical properties", not for specification. The lower bounds are
used. (The modulus is low for a UD carbon pultrusion; it is the published value and is conservative for strength.)

**[R4]** This repository: loads D-064 (pod) and D-004 (wing, n = 6 ultimate, root moment 8.9 N·m) in
`history/DECISIONS.md`; masses and densities in `aircraft/model/mass_table.md` and `scripts/mass_summary.py`;
part geometry in `aircraft/model/scripts/` and `check/bodies.json`; earlier checks in
`archive design/cad_fuselage_balsa/strength_estimate.m`.

**[R5]** JustKraft (India), product BWS003, *Balsa wood sheet 5 × 100 × 1000 mm* —
https://justkraft.com/product/balsa-wood-sheet---5x100x1000mm---model-making-bws003 (seen 2026-11-26). Shows that
100 × 1000 mm balsa sheets are sold in India. Thickness range, grade and price not verified.

**[R6]** Roark-type plate and beam formulas, as already used in `strength_estimate.m` (annular plate, centre-loaded
plate, beams). Young, W.C., Budynas, R.G., *Roark's Formulas for Stress and Strain*, 7th ed., McGraw-Hill, 2002.
*(The formulas are standard; the exact case numbers were not re-checked in this phase.)*

**[R7]** Drela, M. *XFOIL 6.99* (subsonic airfoil development system), MIT, GPL, 2013.
https://web.mit.edu/drela/Public/web/xfoil/ (Windows build `XFOIL6.99.zip`, downloaded 2026-12-01 into `tools/xfoil/`,
not committed). Airfoil polars of the P7 selection (`analysis/aero/airfoil_select.py`), Ncrit 9. Coordinates: UIUC
Airfoil Coordinates Database (Selig), https://m-selig.ae.illinois.edu/ads/coord_database.html (SD7037 downloaded
2026-12-01; SD7062, Clark Y, E423, S1223 from the earlier study); NACA 4412 from XFOIL's generator.

**[R8]** Drela, M., Youngren, H. *AVL 3.52* (vortex-lattice code), MIT, GPL. https://web.mit.edu/drela/Public/web/avl/.
Stability derivatives, neutral point, trim, strip loads and eigenmodes (`analysis/aero/avl_stability.py`).

**[R9]** Brandt, J.B., Deters, R.W., Ananda, G.K., Dantsker, O.D., Selig, M.S. *UIUC Propeller Database*, vol. 1,
University of Illinois at Urbana-Champaign, https://m-selig.ae.illinois.edu/props/volume-1/propDB-volume-1.html. APC
Thin Electric 10 × 5 (`apce_10x5`): static `apce_10x5_static_pg0819.txt`, wind-tunnel runs `apce_10x5_kt0825_6707.txt`,
`apce_10x5_kt0826_6710.txt` (CT, CP vs J), copies in `analysis/performance/data/uiuc_apce_10x5/` (2026-12-01). Used
as the nearest data for the HQProp 10 × 5 thin electric (not in the database).

**[R10]** DYS. *D2830 out-runner brushless motor instruction* (sheet), https://cdn.shopify.com/s/files/1/0076/7098/8859/files/D2830.pdf,
and seller listings of the DYS D2830-11 1000 KV (e.g. https://xyzhobby.com/?p=14304): 1000 KV, 210 W, 52 g, 890 g
maximum thrust (prop and voltage not stated). No winding resistance or no-load current is published for the -11.

**[R11]** VXB. *D2830 EVO 1000 KV RC brushless motor* (listing), https://vxb.com/products/d2830evo-1000kv-rc-brushless-motor-2212-outrunner
(seen 2026-12-01): no-load current 0.86 A (test voltage not stated), resistance 92.8 mΩ, max current 16.8 A. Used for
the D2830-11 as an *(estimate)*: same frame size and KV, not the same winding.

**[R12]** Raymer, D.P. *Aircraft Design: A Conceptual Approach*, 6th ed., AIAA, 2018: component drag build-up
(sec. 12.5; turbulent skin friction Eq. 12.27, body form factor Eq. 12.31), Oswald efficiency of a straight wing
(Eq. 12.49).

**[R13]** MIL-F-8785C, *Military Specification: Flying Qualities of Piloted Airplanes*, US DoD, 5 November 1980:
phugoid (3.2.1.2), short-period damping and CAP (3.2.2.1), Dutch roll (Table VI), roll-mode time constant (Table VII),
spiral (Table VIII), roll performance (3.3.4). Class I limits used for the P7 mode ratings.

**[R14]** Foster, T.M., Bowman, W.J. *Dynamic stability and handling qualities of small unmanned-aerial-vehicles*,
AIAA 2005-1023, 43rd AIAA Aerospace Sciences Meeting, Reno NV, 2005. Applying MIL-F-8785C to small UAVs and dynamic
(Froude) scaling of the frequency / time criteria; used for the 'Froude' column of the P7 ratings (geometric scale
b / 11 m).

**[R15]** USAF Stability and Control DATCOM (Hoak, D.E. et al.), Flight Control Division, AFFDL, Wright-Patterson AFB,
rev. 1978, sec. 5.2.1: wing-body contribution to Clβ of a high wing, ΔClβ = −1.2 √A (z_w / b)(2 d / b) per rad.

**[R16]** 14 CFR Part 23 (before amendment 23-64, 2017): 23.333 (gust 50 / 25 ft/s at V_C / V_D), 23.335 (V_D ≥ 1.25 V_C),
23.337 (negative limit ≥ 0.4 × positive), 23.341 (gust load factor, K_g = 0.88 μ_g / (5.3 + μ_g)).

**[R17]** Helmbold, H.B. *Der unverwundene Ellipsenflügel als tragende Wirbelfläche*, Jahrbuch der deutschen
Luftfahrtforschung, 1942 (finite-wing lift slope a = 2π A / (2 + √(4 + A² / η²)), as given in DATCOM 1.2.2.1 and
Raymer Eq. 12.6).

### Release, CG and manufacturing (`analysis/release`, `analysis/cg`, `analysis/manufacturing`, 2026-12-01)

**[R30]** Lichtarowicz, A., Duggins, R.K., Markland, E. *Discharge coefficients for incompressible non-cavitating flow
through long orifices*. J. Mech. Eng. Sci. 7(2) (1965) 210–219. Sharp-entry short orifices (L/D below about 0.5–1)
discharge at Cd ≈ 0.61; Cd rises toward 0.8 once the flow reattaches or the entry is rounded. Used for the Cd range
0.6–0.8 of the Ø14 bore (L/D ≈ 0.6). Values from the paper as commonly quoted; full text not re-read here.

**[R31]** West Group Ltd, *Polystyrene bodied check valve, silicone disc, ≤ 8 mbar cracking pressure* (MedicalExpo
listing, seen 2026-12-01), https://www.medicalexpo.com/prod/the-west-group-ltd/product-299928-1086672.html. A
commercial silicone check valve opens at ≤ 800 Pa. That is an order of magnitude above the 83 Pa head left at the end of
the drain, which is why the vent opening pressure is a test item (T4). Umbrella-valve makers (Minivalve, Vernay) set
the opening pressure by the preload and the skirt design; no value was found for an Ø8.5 flap.

**[R32]** Wallis, G.B. *One-dimensional Two-phase Flow*. McGraw-Hill, 1969: counter-current flooding correlation
√j_w* + √j_a* = C, C ≈ 0.7–1.0 (0.725 for sharp-edged openings). Used for the no-vent (glug) drain estimate.

**[R33]** Zotefoams plc, *Evazote EV30 product information sheet* (PIS A034),
https://www.zotefoams.com/wp-content/uploads/2025/03/PIS-A034-Evazote-EV30.pdf: compression stress 39 kPa at 25 %,
100 kPa at 50 % (ISO 7214). Evazote EV45 CN (Knowde TDS): 71 kPa at 25 %, 144 kPa at 50 %. The 25 % secant of
EV45 (0.28 MPa) is the soft bound for the 0.10 g/cm³ (interp.) door gasket; 0.5 MPa nominal and 1.4 MPa (density
scaling) are estimates.

**[R34]** Friction of steel on PET / PETG. Röchling, *Sustadur PET technical data sheet*: dynamic coefficient of
friction 0.20 (PET, not PETG); Protolabs PET datasheet 0.20–0.25. Informal PETG values against steel (Prusa forum):
0.30–0.40 static, 0.25–0.35 dynamic. No PETG maker's datasheet gives both, so μs 0.3–0.5 and μk 0.3 are used as
estimates; the bench pull test (T7) replaces them.

**[R35]** TowerPro MG90S datasheet (AZ-Delivery copy),
https://cdn.shopify.com/s/files/1/1509/1638/files/MG90S_Micro_Servo_Datenblatt_AZ-Delivery_Vertriebs_GmbH.pdf:
stall torque 1.8 kgf·cm (4.8 V), 2.2 kgf·cm (6 V); speed 0.10 s/60° (4.8 V), 0.08 s/60° (6 V); 13.4 g.

**[R36]** Hoerner, S.F. *Fluid-Dynamic Drag*. Hoerner Fluid Dynamics, 1965: a flat disc normal to the flow has
CD ≈ 1.17. With the sine law it gives the door's normal force (estimate).

**[R37]** IAPWS-95 / standard water-density tables: 995.65 kg/m³ at 30 °C, 990.21 kg/m³ at 45 °C (thermal expansion
of the water for the sun-soak bound).

**[R38]** Abramson, H.N. (ed.) *The Dynamic Behavior of Liquids in Moving Containers*. NASA SP-106, 1966: sloshing
modes, rectangular-tank frequency ω² = (πg/L)·tanh(πh/L), low damping in smooth tanks.

**[R39]** Ibrahim, R.A. *Liquid Sloshing Dynamics: Theory and Applications*. Cambridge University Press, 2005:
horizontal cylindrical containers, equivalent-tank approximations.

**[R40]** Budiansky, B. *Sloshing of liquids in circular canals and spherical tanks*. J. Aerospace Sci. 27 (1960)
161–173; McIver, P. *Sloshing frequencies for cylindrical and spherical containers filled to an arbitrary depth*.
J. Fluid Mech. 201 (1989) 243–257. Exact frequencies of the circular cross-section; cited to bound the error of the
rectangular equivalent (about ±10 %, estimate; the tabulated values were not re-read).

**[R41]** Laser settings for 1/16 in (1.6 mm) balsa: Snapmaker forum, *Balsa wood laser settings*,
https://forum.snapmaker.com/t/balsa-wood-laser-settings/5367 (400 mm/min ≈ 6.7 mm/s at 65 % on a low-power module);
University of Maine, *Glowforge laser cutter* settings, https://umaine.edu/crosby-hall-knowledge-repository/?p=799
(balsa 1/16 in, 300 in/min ≈ 127 mm/s). The laser-time estimate takes 8–40 mm/s for a shop CO₂ laser.

**[R42]** This repository: component prices and stock in `abstract/research/components_robu.csv` and
`COMPONENTS_ROBU.md` (Robu.in, FlyingMachines.in, Amazon.in, 1 Dec 2026); AVL eigenmodes in
`analysis/aero/stability.json` (`avl_stability.py`); short-period and phugoid approximations as in Nelson, R.C.,
*Flight Stability and Automatic Control*, 2nd ed., McGraw-Hill, 1998 (ch. 4).

## Estimates (not from a source; to be replaced by a measurement or a cited value)

| Value | Used | Where it should come from |
|---|---|---|
| Design balsa density for strength 0.12 g/cm³, for mass 0.14 g/cm³ | P1 | user rule (generic local stock); weigh the sheets bought |
| Lamination glue 40 g/m² dry per interface (range 20–80) | P1 mass | weigh a 100 × 100 test laminate of 2 × 1.5 mm |
| Lite-ply 3 mm = 3 equal poplar veneers; birch 1.0 / 1.5 = 3 veneers, 3 mm = 5 | P1 laminates | the supplier's lay-up (count the veneers) |
| Birch and lite-ply veneer properties from solid-wood proxies (paper birch, eastern cottonwood) | P1 | a ply datasheet (EN 636 / EN 12369-2 values are paywalled) |
| Compression ⊥ of balsa from the hardwood SG function (extrapolated below its data range) | P1 | balsa-specific data ([R2] full text) or a coupon test |
| Nesting efficiency 55 % (laser), 85 % (strips) | P1 sheet count | the P3 re-nesting |
| Spar cap lever arm 29.5 mm (SD7062 thickness at 27 % chord minus skins and caps) | P1 | the wing part data in P6 |
| M3 X-mount screw radius 9.5 mm | P1 | the motor's mount drawing |
| Motor Rm 92.8 mΩ, I0 0.86 A for the D2830-11 (values of the D2830 EVO 1000 KV) | P7 propulsion | a bench measurement of the bought motor (no-load current, winding resistance) |
| LiPo pack resistance 60 mΩ (3 × 20 mΩ), ESC + wires 10 mΩ, ESC 97 %; 3.7 V per cell mid-discharge | P7 propulsion | a thrust-stand run with current and voltage logging |
| Propeller CT, CP of the HQProp 10 × 5 = APC 10 × 5 thin electric; CT, CP Reynolds trend extrapolated above 6708 rpm; other diameters at the same coefficients (P/D 0.5) | P7 propulsion, T/W | a static thrust test of the prop to be flown |
| Parasite drag: pod Q 1.1, base 0.12, nose face 0.15, tail block 0.6 (frontal), leakage and protuberances 10 % | P7 drag polar | the CFD run of the whole aircraft (SOLIDWORKS Flow Simulation) or a glide test |
| Control throws aileron ±15°, elevator ±15°, rudder ±20° | P7 roll rate, elevator authority | the set-up throws |
| Inertia: bodies as uniform boxes; water as a rigid cylinder | P7 modes | a swing (pendulum) test of the built aircraft |
| Design gust 5 m/s at V_C (2.5 m/s at V_D); negative CLmax −0.6 | P7 V-n | — (design choice) |
| Hand launch: release 1.8 m, level throw, CL ≤ 0.9 CLmax, 0.3 m clearance; avionics 0.5 A; mission timings | P7 launch, mission | launch and flight tests |
| Vent opening pressure 50 Pa (swept 0–400); vent hole Cd 0.6 | release drain | bench test T4 |
| Weir coefficient 0.6 at the bore rim (end of the drain) | release drain | bench drain test T6 |
| Wall film 20 g/m² (10–40) after the drain | release residual | weigh the bottle after T6 |
| EVA gasket modulus 0.5 MPa (0.28–1.4), squeeze 0.1–0.4 mm | door preload | squeeze / force test of the gasket |
| PETG E 2.0 GPa; printed tensile / shear / bearing 30 / 18 / 45 MPa | flap stiffness, tab | the filament's datasheet; a coupon |
| Steel pin shear 300 MPa | safety pin | the pin's material (music wire is far higher) |
| Kick spring 2 N·mm; cavity \|Cp\| 0.5; dε/dα 0.45; servo 1.3 × slower under load; receiver frame 20 ms | door, modes, timing | bench and flight tests |
| Laser speeds (balsa 8–40, birch 4–15, engrave 40–150 mm/s), 0.2–0.5 s per pierce, 1.5–3 min per sheet | laser time | the shop's test cut |
| Print rates 30 g/h PLA, 18 g/h PETG; 3 / 4 walls, 25 / 30 % infill | print time, filament | the slicer |
| 6 min per build-guide step and the stage factors; 4 h per person per day | build hours | the build log |
| Laser shop ₹ 15 per minute; placeholder prices in `cost.lines` | cost | shop quote |
