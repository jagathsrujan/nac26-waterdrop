# Technical references and design benchmarks (abstract support)

NAC 2026-27 Aerial Firefighting Challenge, rev B. Compiled 2026-12-01 from web research. The reference numbers in
square brackets point to the list at the end.

**Tags used in the tables**
- **[V]**: verified in the source text (data file, datasheet or PDF that we read).
- **[S]**: taken from a search summary or a secondary page. We did not read the primary text, so check it before quoting.
- **[E]**: our own estimate or calculation from the sourced numbers.
- **[U]**: uncertain, or quoted from memory of a textbook. Check it against the book or edition before you cite it.

Aircraft numbers used for the checks: W = 1.70 kg loaded / 0.703 kg empty, S = 0.2772 m², c = 0.28 m, AR = 3.54,
V = 14 m/s (`KEY_NUMBERS.md`).

---

## 1. SD7062 airfoil (UIUC low-speed airfoil tests)

Test model: SD7062 (B), a refurbished Princeton model with a 12 in chord. Builders K. Widiner and M. Allen. Tested
in the UIUC low-turbulence subsonic tunnel, published in *Summary of Low-Speed Airfoil Data* Vol. 3 [1] (figures
5.169 to 5.174). The tabulated data are the ASCII files `LIFT03.TXT`, `DRAG03.TXT` and `COORD03.TXT` [2]. The airfoil
is also in SoarTech 8 [4] [5]. Coordinates are in the UIUC database [3].

| Quantity | Value | Condition | Source |
|---|---|---|---|
| Max thickness / camber | 14.0 % at x/c ≈ 0.27 / 4.0 % at x/c ≈ 0.39 | from the 61-point `sd7062.dat` | [3] [E] |
| Cl,max (clean) | **1.63** at α ≈ 15.6° | Re 201 300 | [2] [V] |
| Stall behaviour | Cl stays ≥ 1.62 up to α 18.5°, then drops **abruptly** to 1.04 at α 19.4°. **Hysteresis:** on decreasing α the flow stays separated down to α ≈ 12.5° and reattaches by 11.8° | Re 200k | [2] [V] |
| Cl,max (clean) | **1.66** at α ≈ 16.9°, gentle stall (Cl 1.64 at 19.5°), no hysteresis loop in the run | Re 301 300 | [2] [V] |
| Cl,max (clean) | 1.52 at α 13.6°, abrupt drop to ≈ 0.90 with hysteresis | Re 100 400 | [1] [2] [V] |
| Cl,max (clean) | 1.66 in the lift file; the book text gives 1.68 | Re 400k | [1] [2] [V] |
| Lift-curve slope (2-D) | 5.5 /rad (200k), 6.1 /rad (300k) | linear fit, α −0.65° to 7.3° | [2] [E] |
| Zero-lift angle | −4.5° (200k), −4.25° (300k) | interpolated | [2] [E] |
| Cm,c/4 | −0.09 (200k), −0.10 (300k) at Cl 0.4–0.6; rises to about −0.06 near Cl,max | | [2] [V] |
| Cd,min (clean) | **0.0125** at Cl 0.55 (Cd 0.0125–0.0132 for Cl 0.26–0.72) | Re 199 800 | [2] [V] |
| Cd,min (clean) | **0.0103** at Cl 0.38; 0.0105 at Cl 0.58; 0.0123 at Cl 0.93 | Re 299 500 | [2] [V] |
| (Cl/Cd)max | ≈ 64 at Cl 1.16–1.31 (200k); ≈ 79 at Cl ≈ 1.23 (300k) | from the tabulated polar | [2] [E] |
| Low-Re limit | At Re 60k the flow separates early on the upper surface, so the airfoil is a poor choice below Re 100k (Cd ≈ 0.03–0.16) | | [1] [V] |
| Tripped (zig-zag type C, 2 % upper / 5 % lower, h/c 0.19 %) | Cd,min 0.0152 (200k), 0.0135 (300k). Cl,max falls to ≈ 1.2 (book: 1.52 → 1.22 at 100k, 1.68 → 1.19 at 400k) | "dirty" surface proxy | [1] [2] [V] |
| XFOIL transition setting | Ncrit 9 for an average wind tunnel (the e⁹ method), 10–12 for a clean tunnel, 11–13 for a motorglider, 12–14 for a sailplane, 4–8 for a dirty tunnel | XFOIL documentation | [7] [V] |
| XFOIL accuracy | Integral boundary layer plus eᴺ transition models laminar separation bubbles well at Ncrit 9 (UIUC experience). Accuracy degrades near and past stall, where XFOIL tends to over-predict lift and under-predict drag. At Re ≈ 60k it is optimistic (bubble predicted too small) | | [6] [7] [8] [S] |
| Our operating point | Re ≈ 2.2–2.4 × 10⁵ at 14 m/s (μ ≈ 1.85 × 10⁻⁵ Pa·s). Loaded cruise CL 0.53 (ρ 1.15) / 0.58 (ρ 1.05); empty 0.22–0.24 | | [E] |

**How to use this in the abstract.**
- Cite Vol. 3 [1] for the section data. At the loaded cruise CL of about 0.55 the section sits in the middle of the
  low-drag bucket (Cd ≈ 0.0105–0.0125).
- The 2-D Cl,max of 1.63 at Re 2 × 10⁵ supports the AVL trimmed CL,max of 1.35 (a 3-D wing reaches about 80–85 % of
  the 2-D value).
- Mention the abrupt stall with hysteresis at Re 2 × 10⁵ as the reason for the hand-launch speed margin. Once
  stalled, the wing does not recover until α falls about 7° below the stall angle.
- Use the tripped polar as a pessimistic bound for a built-up, film-covered balsa wing.
- Validate XFOIL (Ncrit 9) against these points before using it for the tail sections.

---

## 2. Material properties

### 2a. Balsa, USDA Wood Handbook FPL-GTR-190 (2010), Ch. 5 [9]

| Property (balsa, *Ochroma pyramidale*) | Value | Condition | Source |
|---|---|---|---|
| Specific gravity | 0.16 | oven-dry weight and green volume | Table 5-5b [V] |
| MOR (bending) | 3,140 lbf/in² = **21.6 MPa** | 12 % moisture content | Table 5-5b [V], SI conversion [E] |
| MOE (bending) | 0.49 × 10⁶ lbf/in² = **3.38 GPa** | 12 % MC | [V] |
| Work to maximum load | 2.1 in·lbf/in³ = 14 kJ/m³ | 12 % MC | [V] |
| Compression parallel to grain | 2,160 lbf/in² = **14.9 MPa** | 12 % MC | [V] |
| Shear parallel to grain | 300 lbf/in² = **2.07 MPa** | 12 % MC | [V] |
| Elastic ratios E_T/E_L, E_R/E_L, G_LR/E_L, G_LT/E_L, G_RT/E_L | 0.015, 0.046, 0.054, 0.037, 0.005 | about 12 % MC | Table 5-1 [V]¹ |
| Poisson's ratios μ_LR, μ_LT, μ_RT, μ_TR, μ_RL, μ_TL | 0.229, 0.488, 0.665, 0.231, 0.018, 0.009 | about 12 % MC | Table 5-2 [V]¹ |
| Handbook values scaled linearly to the design density 0.12 g/cm³ (reference air-dry density ≈ 0.17 ± 0.02) | E ≈ **2.4 GPa** (2.1–2.5), MOR ≈ **15 MPa** (14–16), compression ≈ **10.5 MPa** (9.4–11.2), shear ≈ **1.5 MPa** (1.3–1.6) | linear in density (axial and bending), per [10] | [E] |
| Handbook hardwood specific-gravity regression at G = 0.12 (Table 5-11a, 12 % MC) | MOR = 171,300 G^1.13 kPa → 15.6 MPa; MOE = 16,500 G^0.7 MPa → 3.7 GPa; compression = 76,000 G^0.89 kPa → 11.5 MPa; shear = 21,900 G^1.13 kPa → 2.0 MPa | regression fitted to US hardwoods, extrapolated (the MOE comes out too high) | [9] [V], values [E] |
| Cell-wall model (upper bound) | E_axial ≈ E_s ρ/ρ_s, with E_s = 35 GPa and ρ_s = 1500 kg/m³ → 2.8 GPa at 120 kg/m³ | Gibson–Ashby model | [11] [V] |
| Density range of balsa | 60–380 kg/m³. Axial and bending modulus and strength rise linearly with density | | [10] [S] |
| Plantation balsa from Papua New Guinea, medium-density class | MOE 2,037 MPa, MOR 16.6 MPa (mean) | ASTM D143 | [12] [S] |

¹ The PDF text extraction shifted the first columns by one row. The values above are re-aligned, so check them in the
printed table. The 2021 edition of the handbook (believed to be FPL-GTR-282) was not checked for changes [U].

### 2b. Birch and birch plywood

| Property | Value | Condition | Source |
|---|---|---|---|
| Yellow birch (solid), 12 % MC | SG 0.62; MOR 114 MPa; MOE 13.9 GPa; compression parallel 56.3 MPa; compression perpendicular 6.7 MPa; shear 13.0 MPa; tension perpendicular 6.3 MPa | Table 5-3a | [9] [V] |
| Paper birch (solid), 12 % MC | SG 0.55; MOR 85 MPa; MOE 11.0 GPa; compression parallel 39.2 MPa; shear 8.3 MPa | Table 5-3a | [9] [V] |
| Finnish birch plywood, density | mean 680, characteristic 630 kg/m³ | RH 65 % | [13] Table 3-1 [V] |
| Finnish birch plywood, 4 mm 3-ply (the closest proxy for 1.5 mm 3-ply model ply: same 3 equal plies) | Characteristic strength (MPa): f_m 65.9 parallel / 10.6 perpendicular to the face grain; f_c 31.8 / 20.2; f_t 45.8 / 29.2. Mean modulus (MPa): E_m 16,471 / 1,029; E_t,c 10,694 / 6,806 | EN / Eurocode 5 values. Characteristic = 5th percentile, so means are higher | [13] Table 3-2 [V] |
| Same, shear | panel shear f_v 9.5 MPa, G_v 620 MPa; planar (rolling) shear f_r 2.77 MPa, G_r 169 MPa | | [13] Table 3-7 [V] |
| "Birch Model Ply" (Finnish birch, cross-banded) | average density 700 kg/m³; EN 636-2; EN 314-2 Class 3 glue bond; sheets 0.4–5 mm including 1.5 mm; no strength values given | datasheet | [14] [V] |

### 2c. Carbon tubes and strips

| Product | Values | Basis | Source |
|---|---|---|---|
| Pultruded carbon tube (Goodwinds) | tensile strength 1.65 GPa; tensile modulus 134 GPa; shear 41.3 MPa; strain 1.40 %; flexural strength 1.37 GPa; flexural modulus 127 GPa; fibre volume 60 %; density 1.5 g/cm³; Tg 100 °C | **minimum** properties | [15] [V] |
| Pultruded carbon rod < 4 mm (Goodwinds, standard modulus) | tensile strength 2.34 GPa; modulus 134 GPa; compressive strength 1.90 GPa; compressive modulus 131 GPa; fibre volume 65 %; Tg 100 °C | minimum | [15] [V] |
| Roll-wrapped unidirectional tube, 0°/90° (ACP Composites) | tensile strength 275 ksi = 1.90 GPa; modulus 17 Msi = 117 GPa; compressive strength 132 ksi = 0.91 GPa; compressive modulus 14.5 Msi = 100 GPa; fibre volume 58 %; 1.52 g/cm³; Tg 100 °C | "guide only" | [16] [V] |
| Roll-wrapped tube, Toray T700 prepreg (Easy Composites) | 750 MPa and 90 GPa lengthways; 19 GPa at 90° | product page no longer online | [17] [S] |
| Pultruded strip and rod (Easy Composites, data sheet CFP v1.0) | tensile 400–500 MPa; modulus **28–40 GPa** lengthways; compression 200–320 MPa; density 1.30–1.50 g/cm³; maximum service temperature 80 °C | "typical" values | [18] [V] |

> The Easy Composites strip modulus (28–40 GPa) is about one-third of normal unidirectional carbon (110–140 GPa).
> Treat it as unreliable. Do not size the spar caps on it, and do not size them on 134 GPa without a check either.
> A 3-point bend test of one strip gives E in ten minutes [E].

### 2d. PET bottle, PETG and adhesives

| Property | Value | Condition | Source |
|---|---|---|---|
| Biaxially oriented PET film (Mylar A, 50–125 µm), proxy for the bottle wall | tensile strength 180–210 MPa; modulus 3.6–4.1 GPa | ASTM D882, typical values | [19] [S] |
| Burst pressure, pressure-rated (carbonated-drink) PET bottles | **1.9–2.3 MPa**, 21 bottles, little scatter; matches Svensson's thin-shell theory | carbonated-drink bottle | [20] [V] (abstract) |
| Hoop stress of the bottle wall | σ = pD/(2t) | thin wall | standard |
| PETG, BCN3D | SG 1.27; tensile yield 50.4 MPa; modulus 2,020 MPa; flexural modulus 2,050 MPa; flexural strength 69 MPa; strain at yield / break 5.9 / 22.7 %; **HDT 70 °C** (ASTM D648, load not stated); Charpy 8.1 kJ/m² | resin test bars (printed parts are weaker, especially across layers) | [21] [V] |
| PETG, Prusament PETG V0 (flame-retardant grade) | HDT 74 °C at 0.45 MPa, 68 °C at 1.8 MPa; tensile yield 39.4 MPa; modulus 1.7–1.8 GPa | ISO 75 / ISO 527 | [22] [S] |
| PETG copolyester (Eastman Eastar 6763) | Tg ≈ 80 °C | amorphous | [23] [S] |
| Glue joints on balsa | A good wood bond fails in the wood, not in the glue line. Indicative lap shear (aluminium to aluminium, student lab): CA 3.2 ± 0.8 MPa, epoxy 5.6 ± 1.7 MPa. Both are above balsa shear (≈ 1.5–2 MPa), so balsa joints are sized on wood shear; use epoxy at the hard points | | [9] Ch. 10 [S], [24] [S] |

**How to use this in the abstract.**
- State the balsa design values as "Wood Handbook [9] balsa values scaled linearly to 0.12 g/cm³ (estimate)". This
  matches the project rule: design strength at density 0.12, mass at 0.14 g/cm³.
- Cite [13] for the birch-ply hard points, and use characteristic (5th-percentile) values as allowables.
- Take the carbon modulus from the actual supplier, or from a bend test. The datasheets disagree by 3–4×.
- PETG parts near the ESC or motor, or parked in the Chennai sun (around 50–60 °C on dark surfaces [U]), stay below
  the HDT of about 70 °C, but keep loaded PETG parts out of the hot zones.

---

## 3. Real aerial-firefighting drop systems (benchmarks)

| System | Tank and door | Release | Height / coverage | Source |
|---|---|---|---|---|
| **Canadair CL-415 / DHC-515** (scooper) | 6,137 L water in 4 tanks with 4 independently openable doors; 680 L foam (DHC-515). Operating empty weight 12,995 kg, so water / empty ≈ 0.47 | The door actuators are pre-loaded springs, and a stack of rubber discs damps the door. The latch release setting was **raised to hold at 2.2 g, to stop weeping in manoeuvres**. A manual emergency release handle is fitted. Drop count and intervals are preset, and one button starts four closely spaced drops. The doors re-close about 5 s after a full dump. The overfill / air-relief ducts were enlarged. Scooping takes 12 s for a full load (≈ 500 kg/s). The pilot feels a sudden "updraft" when the load goes | Typical drop height about 30 m. Salvo (all doors) or "trainal" (sequence): ground pattern about 120 m (salvo) to 330 m (4-tank sequence) | [25] [V], [26] [V], [27] [V] (4 doors), pattern [28] [S] |
| **Air Tractor AT-802F, Gen III FRDS** (single-engine air tanker) | 820 US gal (3,104 L) fibreglass hopper; empty weight 7,050 lb (3,198 kg), so water / empty ≈ 0.97 | Computer-controlled rotary-actuated firegate doors give a **constant flow rate**. The pilot sets the gallons, the coverage level and a ground-speed adjustment; an accelerometer adjusts the doors automatically. **274 in² (0.18 m²) vent door.** Gen III is all-electric, 127 kg lighter than its predecessor, with 25 % more flow | Working speed 104–108 kt | [29] [V] |
| **C-130 with MAFFS II** | Up to 3,000 US gal (≈ 11,360 L), pressurised | Whole load in under 5 s (≈ 2,270 L/s) | Drop from about 150 ft; line about ¼ mile × 100 ft | [30] [S] |
| Coverage level (USFS / NWCG) | Gallons per 100 ft². Level 1 = **0.41 L/m²**. Standard levels 0.5, 1, 2, 3, 4, 6, 8, 10; most fuels need 1–6 | | | [31] [S] |
| Drop-pattern research | Ground distribution is close to Gaussian; pressurised systems spread wider and so give lower coverage [32]. Review of airtanker fluid dynamics [33]. VOF CFD of CL-415 and Dash-8 drops [34]. Release height is the dominant parameter; only drops of initial radius ≈ 150 µm–3 mm reach the ground [35] | | | [32]–[34] [S], [35] [V] |

**How to use this in the abstract.**
- Our door copies the CL-415 idea at model scale: a gravity-dumped trap door held by a preloaded latch, with a
  manual safety (our safety pin).
- The CL-415's 2.2 g latch preload is the direct lesson for the NAC zero-score leakage rule. Size the latch and the
  gasket for the water head at the manoeuvre load factor (n ≈ 2–3), not at 1 g.
- The AT-802F vent door is the full-scale counterpart of our passive cap vent. Air must come in as fast as water
  goes out.
- Payload fraction (water / empty mass): DHC-515 0.47, AT-802F 0.97, ours 1.42.
- Gravity outflow falls with √h as the tank empties. The AT-802F opens its doors progressively to hold the flow
  constant; ours runs at a falling rate, which is acceptable because the rules only require the release to *begin*
  over the zone.

---

## 4. Orifice discharge, drain time and venting

| Item | Value / formula | Source |
|---|---|---|
| Outflow (Torricelli) | Q = C_d · a · √(2 n g h), where n is the load factor and h the head above the outlet | standard |
| Sharp-edged orifice, fully contracted | contraction coefficient C_c ≈ **0.61**, so C_d ≈ 0.60–0.62 | [36] Ch. 2 [V] |
| Round-hole drain of a water tank | C_d of the order of 0.65 | [37] [S] |
| Short tube (L/d ≈ 2–3) / well-rounded entry / re-entrant (Borda, running free) | ≈ 0.8 / ≈ 0.95–0.98 / 0.5 | textbook values [U]; Borda [S] |
| Drain time of a horizontal cylinder (bottle lying flat, outlet at the bottom) | T = 4 L D^{3/2} / (3 C_d a √(2 n g)) | derived [E] |
| **Our case**: 1 L bottle, D ≈ 80 mm, L ≈ 200 mm (assumed); Ø14 mm outlet | initial Q ≈ 0.12–0.15 L/s; **T ≈ 11–15 s at 1 g** (C_d 0.8–0.6); ≈ 8–10 s at 2 g | [E]. Agrees with the design target "drain ≤ 15 s" |
| Unvented bottle (glugging) | Emptying time T_e/T_e0 = (D₀/d)^{5/2}, with T_e0 ≈ 3.0 L/√(gD₀) | [38] [V] |
| Vented (perforated) bottle | A vent turns glugging into jetting. Small vents can make emptying **slower** (+25 % up to about +100 %) before larger vents speed it up. Loss coefficients: perforation 1.2, neck 0.5 | [39] [V] |
| Vent sizing check (our estimate) | Vent pressure drop Δp ≈ ½ ρ_air (Q / (C_d,v A_v))² must stay well below the head ρgh ≈ 785 Pa (h = 80 mm). Ø4 mm → 184 Pa; Ø6 mm → 36 Pa; Ø8 mm → 12 Pa | [E] |
| **One-way vent cracking pressure** | Miniature duckbill valves crack at ≤ 25 mbar; Beswick duckbill at about 0.5 psig (≈ 34 mbar). The available head at 1 g is only **≈ 7.8 mbar** | [40] [S], [E] |
| Liquid slosh | Equivalent pendulum / spring-mass models [41][42]. Treating the liquid as a frozen mass can hide instabilities [43] | [41] [42] [43] [S] |

**How to use this in the abstract.**
- Give the drain estimate with its formula and C_d range, and say it will be confirmed by a bench drain test.
- **Check the vent valve.** A stock duckbill (25–35 mbar to open) would not open under the 8 mbar head. The bottle
  would then drain only by glugging through the outlet, or barely at all. Use a valve that opens at a pressure well
  below about 2 mbar (a light flap or umbrella valve), and bench-test it.
- Before the release the full, sealed bottle has no free surface, so it cannot slosh. The water centroid sits at the
  CG (1.4 mm CG shift), so the ~10 s drain mainly changes the mass. Expect a balloon or pitch-up at release, as
  CL-415 pilots report [26].

---

## 5. Design-method references and typical guidance

| Topic | Guidance | Source |
|---|---|---|
| Tail volume, statistics | Horizontal 0.5–1.0, vertical 0.03–0.08 depending on aircraft category. Average lever arm 46 % (horizontal) / 42 % (vertical) of fuselage length | Scholz 2021 [44] [V] |
| Tail volume, Raymer Table 6.4 | sailplane 0.50 / 0.02; homebuilt 0.50 / 0.04; GA single-engine 0.70 / 0.04; agricultural 0.50 / 0.04 (horizontal / vertical) | [45] [U] (from memory) |
| Tail volume, RC practice | Vh ≈ 0.35–0.6, Vv ≈ 0.02–0.05. **Ours: 0.508 / 0.037** | [48] [49] [U] |
| Static margin | Typically 5–15 % MAC. **Ours: 12.6 %** | [45] [47] [U] |
| Aileron sizing | aileron area 5–10 % of wing area; span 20–30 % of the wing span per aileron; chord 15–30 % of the wing chord; up to ±30° deflection | Sadraey [46] [U], Raymer [45] [U] |
| Limit manoeuvre load factor (14 CFR 23.337) | Normal category n = 2.1 + 24,000/(W + 10,000) (W in lb), capped at 3.8; utility 4.4; acrobatic 6.0. Negative limit 0.4× positive (0.5× for acrobatic) | [50] [V] |
| Gust (14 CFR 23.333(c), 23.341) | U_de = 50 ft/s at V_C and 25 ft/s at V_D. n = 1 + K_g U_de V a / (498 W/S) in US units; in SI Δn = ρ₀ U_de V a K_g / (2 W/S). K_g = 0.88μ/(5.3 + μ), μ = 2(W/S)/(ρ c a g). Factor of safety 1.5 (23.303) | [50] [V]; 1.5 [U] |
| Our gust check | μ ≈ 10.4, K_g ≈ 0.58, a ≈ 3.7 /rad. At 14 m/s: Δn = 0.9 / 1.4 / 2.1 for 3 / 5 / 7.5 m/s gusts. Lift limit at 14 m/s: n_max ≈ (14/9.3)² ≈ 2.3 loaded, so the envelope is stall-bounded | [E] |
| AVL | Extended vortex lattice plus slender-body fuselage. Inviscid, with a parabolic profile-drag polar and Prandtl–Glauert correction; linear, so it does not predict stall. Version 3.52 (2025) | [51] [V] |
| Hand-launch benchmark | AeroVironment RQ-11B Raven: 1.9 kg, 1.4 m span, hand-launched, cruise 32 km/h, dash 81 km/h. About 13 m/s is reported as a practical upper limit for hand launch [U] | [52] [S], [53] [S] |
| **Our launch speeds** | Loaded stall 9.0–9.8 m/s for CL,max 1.2–1.35 and ρ 1.05–1.15; empty stall 5.8–6.3 m/s. Launch at ≥ 1.1 V_s ≈ 10–11 m/s is at the top of what a person reaches with a run, so the launch relies on static thrust | [E] |
| Discretisation error in CFD and FEA | Three grids, refinement ratio > 1.3, Richardson extrapolation; report the observed order and the grid convergence index (GCI) | Celik et al. [54] [S] |
| SOLIDWORKS Flow validation | The vendor's airfoil case is RAE 2822 at Re ≈ 6 × 10⁶ (transonic), not low Re. Validate our own setup against the SD7062 UIUC data at Re 2 × 10⁵ | [55] [V] |

**Books to cite for the method:** Raymer [45], Anderson [56][57], Etkin & Reid [58], Nelson [47], Sadraey [46], Drela
(AVL [51], XFOIL [6][7]), Lennon [48], Simons [49]. Check the edition and page of every value tagged [U] before you
cite it.

---

## 6. Weather and air density: Chennai (January) and Bengaluru (December)

| Quantity | Chennai, January | Bengaluru, December | Source |
|---|---|---|---|
| Station elevation | 14–15 m (Meenambakkam) | 917 m (JMA) / 937 m (IMD radiosonde station) | [59] [60] [61] [V] |
| Mean daily min / max temperature | 21.5 / 29.7 °C (1991–2020) | — | [59] [V] |
| Monthly mean temperature | 25.4 °C | 21.7 °C | [60] [V] |
| Station pressure at 0530 IST, mean (range) | **1011.1 hPa** (1004–1017) | **911.3 hPa** (905–915) | [61] [62] [V] |
| Low-level wind at 0530 IST | 1000 hPa level: from 22° (NNE), mean speed 2.7 m/s; 925 hPa: 3.7 m/s | surface: from about 81° (E), ≈ 2.6–2.8 m/s; 925 hPa ≈ 5.6 m/s | [61] [62] [V]² |
| Rain | 16.2 mm in about 0.9 rainy days | dry season | [59] [V] |
| **Air density**, humid (dew point ≈ 20 °C Chennai, ≈ 15 °C Bengaluru) | 1.186 (21 °C dawn); 1.169 (25.6 °C); **1.153 (29.7 °C)**; 1.144 (32 °C) kg/m³ | 1.087 (16.8 °C dawn); 1.069 (21.7 °C); **1.050 (27 °C)** kg/m³ | [E] |
| Density altitude | ≈ 340–710 m | ≈ 1,230–1,580 m | [E] |

² The column alignment in the radiosonde tables is approximate in the text extraction. The dawn (0530 IST) winds
are lower than daytime winds; Chennai has an afternoon sea breeze [U].

**How to use this in the abstract.** Design at ρ = 1.05 kg/m³ (Bengaluru testing, afternoon), which is the worst
case, and quote performance at the venue with ρ = 1.15 kg/m³ (Chennai, January afternoon). Both values come from
measured IMD station pressures and normal temperatures, and include humidity. Fly early in the day for the calmest
air and the highest density.

---

## References (IEEE style)

[1] C. A. Lyon, A. P. Broeren, P. Giguère, A. Gopalarathnam, and M. S. Selig, *Summary of Low-Speed Airfoil Data*,
vol. 3. Virginia Beach, VA, USA: SoarTech Publications, 1998. [Online]. Available:
https://m-selig.ae.illinois.edu/uiuc_lsat/Low-Speed-Airfoil-Data-V3.pdf

[2] M. S. Selig *et al.*, "UIUC LSAT Volume 3 data files (LIFT03.TXT, DRAG03.TXT, COORD03.TXT)," Univ. of Illinois
at Urbana-Champaign, 1997. [Online]. Available: https://m-selig.ae.illinois.edu/pd/pub/lsat/volume03/

[3] UIUC Applied Aerodynamics Group, "UIUC Airfoil Coordinates Database: sd7062.dat." [Online]. Available:
https://m-selig.ae.illinois.edu/ads/coord/sd7062.dat

[4] M. S. Selig, J. F. Donovan, and D. B. Fraser, *Airfoils at Low Speeds* (SoarTech 8). Virginia Beach, VA, USA:
H. A. Stokely, 1989. [Online]. Available: https://m-selig.ae.illinois.edu/uiuc_lsat/Airfoils-at-Low-Speeds.pdf

[5] UIUC LSAT, "Airfoils tested (index by volume)." [Online]. Available:
https://m-selig.ae.illinois.edu/uiuc_lsat_airfoilsTested.html

[6] M. Drela, "XFOIL: An analysis and design system for low Reynolds number airfoils," in *Low Reynolds Number
Aerodynamics* (Lecture Notes in Engineering, vol. 54), T. J. Mueller, Ed. Berlin, Germany: Springer, 1989,
doi: 10.1007/978-3-642-84010-4_1.

[7] M. Drela and H. Youngren, "XFOIL 6.99 user documentation (xfoil_doc.txt)," MIT, 2001–2026. [Online]. Available:
https://web.mit.edu/drela/Public/web/xfoil/xfoil_doc.txt

[8] M. S. Selig, A. Gopalarathnam, P. Giguère, and C. A. Lyon, "Systematic airfoil design studies at low Reynolds
numbers," in *Fixed and Flapping Wing Aerodynamics for Micro Air Vehicle Applications* (Progress in Astronautics and
Aeronautics, vol. 195), T. J. Mueller, Ed. Reston, VA, USA: AIAA, 2001. [Online]. Available:
https://m-selig.web.engr.illinois.edu/pubs/SeligGopalarathnamGiguereLyon-2001-AIAA-Fixed-and-Flapping-Wing-MAVs-HiRes.pdf

[9] Forest Products Laboratory, *Wood Handbook—Wood as an Engineering Material*, Gen. Tech. Rep. FPL-GTR-190.
Madison, WI, USA: USDA Forest Service, 2010; Ch. 5: D. E. Kretschmann, "Mechanical properties of wood." [Online].
Available: https://research.fs.usda.gov/treesearch/37427

[10] M. Borrega and L. J. Gibson, "Mechanics of balsa (*Ochroma pyramidale*) wood," *Mech. Mater.*, vol. 84,
pp. 75–90, 2015, doi: 10.1016/j.mechmat.2015.01.014. [Online]. Available: https://dspace.mit.edu/handle/1721.1/108580

[11] L. J. Gibson, "3.054 Cellular Solids, Lecture 6: Wood," MIT OpenCourseWare, 2015 (after K. E. Easterling,
R. Harrysson, L. J. Gibson, and M. F. Ashby, *Proc. R. Soc. Lond. A*, vol. 383, pp. 31–41, 1982). [Online]. Available:
https://ocw.mit.edu/courses/3-054-cellular-solids-structure-properties-and-applications-spring-2015/

[12] N. Kotlarewski, B. Belleville, B. K. Gusamo, and B. Ozarska, "Mechanical properties of Papua New Guinea balsa
wood," *Eur. J. Wood Wood Prod.*, vol. 74, pp. 83–89, 2016, doi: 10.1007/s00107-015-0983-0.

[13] Finnish Forest Industries Federation, *Handbook of Finnish Plywood*. Lahti, Finland: Kirjapaino Markprint, 2002,
ISBN 952-9506-63-5. [Online]. Available: https://koskisen.fi/wp-content/uploads/materials/Handbook-of-Finnish-Plywood.pdf

[14] Plytech, "Birch Model Ply—product datasheet," Auckland, New Zealand. [Online]. Available:
https://harmenk.squarespace.com/s/Birch-Model-Ply-Datasheet.pdf

[15] Goodwinds / Aircraft Spruce, "Carbon rods and tubes—minimum properties," 2019. [Online]. Available:
https://www.aircraftspruce.com/catalog/pdf/Goodwinds%20RodsTubes%20Specs.pdf

[16] ACP Composites, "Carbon fiber uni roll-wrapped tubes." [Online]. Available:
https://acpcomposites.com/shop/brands/acp-composites/carbon-fiber-uni-roll-wrapped-tubes

[17] Easy Composites, "Roll wrapped carbon fibre tube" (product page; no longer online). [Online]. Available:
https://www.easycomposites.co.uk/50-3mm-roll-wrapped-carbon-fibre-tube

[18] Easy Composites, "Technical datasheet CFP—Carbon fibre pultrusions," v1.0, Sep. 2024. [Online]. Available:
https://media.easycomposites.eu/datasheets/EC-TDS-Carbon-Fibre-Pultrusions.pdf

[19] Mylar Specialty Films, "Mylar A—typical properties." [Online]. Available:
https://mylar.com/wp-content/uploads/2025/08/mylar_a-1.pdf

[20] T. Fukuda, K. Ozaki, M. Yamabe, M. Iizaka, and T. Hayakawa, "A study on structural behavior and strength of
pressure PET bottle under internal pressure," *J. High Press. Inst. Jpn.*, vol. 49, no. 3, pp. 118–123, 2011,
doi: 10.11181/hpi.49.118.

[21] BCN3D Technologies, "Technical data sheet PET-G," 2018. [Online]. Available:
https://www.bcn3d.com/wp-content/uploads/2019/09/TDS_BCN3D_Filaments_PETG.pdf

[22] Prusa Polymers, "Prusament PETG V0—technical data sheet," Aug. 2023. [Online]. Available:
https://cdn.shopify.com/s/files/1/1745/6181/files/prusament-petg-v0-technical-data-sheet.pdf

[23] Eastman Chemical Co., "Eastar copolyester 6763" (datasheet listing). [Online]. Available:
https://plastics.ulprospector.com/plastics/en/datasheet/4500/eastar-6763

[24] R. Ballingham, "Lab report 4: Instron adhesive testing" (student lab report, low-reliability source).
[Online]. Available: https://www.slideshare.net/RylandBallingham/labreport4-70413430

[25] De Havilland Aircraft of Canada, "De Havilland Canadair 515—specifications," spec sheet v14, Jan. 2025.
[Online]. Available: https://dehavilland.com/wp-content/uploads/2025/01/DHC-515_Spec_Sheet_v14_DIGITAL.pdf

[26] FlightGlobal, "CL-415—fighting fit," *Flight International*, Oct. 11, 1995. [Online]. Available:
https://www.flightglobal.com/cl-415-fighting-fit/14277.article

[27] Airport Technology, "Bombardier 415 Superscooper amphibious aircraft." [Online]. Available:
https://www.airport-technology.com/projects/bombardier_415/

[28] Library and Archives Canada, "Canadair 415 waterbomber" (archived web page). [Online]. Available:
https://epe.lac-bac.gc.ca/100/205/301/ic/cdc/canadair/english/415_waterbomber.htm

[29] Air Tractor Inc., "AT-802F brochure," 2022. [Online]. Available:
https://agaviationafrica.com/wp-content/uploads/2023/07/Air-Tractor_802F-Brochure_2022.pdf

[30] USDA Forest Service, "Modular Airborne FireFighting Systems (MAFFS)." [Online]. Available:
https://www.fs.usda.gov/managing-land/fire/planes/maffs

[31] USDA Forest Service, Wildland Fire Chemical Systems, "Coverage levels—user information." [Online]. Available:
https://www.fs.usda.gov/t-d/programs/wfcs/retardants/current/gen/userinfo6.htm

[32] D. Legendre, R. Becker, E. Alméras, and A. Chassagne, "Air tanker drop patterns," *Int. J. Wildland Fire*,
vol. 23, no. 2, pp. 272–280, 2014, doi: 10.1071/WF13029.

[33] D. Legendre, "Fluid dynamics of airtanker firefighting," *Annu. Rev. Fluid Mech.*, vol. 56, pp. 577–603, 2024,
doi: 10.1146/annurev-fluid-121021-041642.

[34] C. Calbrix, A. Stoukov, A. Cadiere, B. Roig, and D. Legendre, "Numerical simulation of aerial liquid drops of
Canadair CL-415 and Dash-8 airtankers," *Int. J. Wildland Fire*, vol. 32, no. 11, pp. 1515–1528, 2023,
doi: 10.1071/WF22147.

[35] F. Denner, "Water droplet dynamics and evaporation in airtanker firefighting," arXiv:2603.11855, Mar. 2026.
[Online]. Available: https://arxiv.org/abs/2603.11855

[36] U.S. Bureau of Reclamation, *Water Measurement Manual*, 3rd ed., 2001, Ch. 2 and Ch. 9. [Online]. Available:
https://www.usbr.gov/tsc/techreferences/mands/wmm/chap02_08.html

[37] A. Hicks and W. Slaton, "Determining the coefficient of discharge for a draining container," *Phys. Teach.*,
vol. 52, no. 1, p. 43, 2014, doi: 10.1119/1.4849155 (DOI not verified).

[38] C. Clanet and G. Searby, "On the glug-glug of ideal bottles," *J. Fluid Mech.*, vol. 510, pp. 145–168, 2004,
doi: 10.1017/S002211200400936X.

[39] C. Schwefler, P. Nienaber, and H. C. Mayer, "The emptying of a perforated bottle: Influence of perforation size
on emptying time and the physical nature of the process," *Fluids*, vol. 8, no. 8, art. 225, 2023,
doi: 10.3390/fluids8080225.

[40] Beswick Engineering, "Duckbill check valve CKV series" (datasheet). [Online]. Available:
https://www.beswick.com/catalog/product-detail/CKV-M3

[41] H. N. Abramson, Ed., *The Dynamic Behavior of Liquids in Moving Containers*, NASA SP-106. Washington, DC, USA:
NASA, 1966. [Online]. Available: https://ntrs.nasa.gov/citations/19670006555

[42] E. W. Graham and A. M. Rodriquez, "The characteristics of fuel motion which affect airplane dynamics,"
*J. Appl. Mech.*, vol. 19, no. 3, pp. 381–388, 1952, doi: 10.1115/1.4010515.

[43] M. Pizzoli, "Investigation of sloshing effects on flexible aircraft stability and response," *Aerotec. Missili
Spaz.*, vol. 99, no. 4, pp. 297–308, 2020, doi: 10.1007/s42496-020-00064-0.

[44] D. Scholz, "Empennage sizing with the tail volume complemented with a method for dorsal fin layout," *INCAS
Bull.*, vol. 13, no. 3, pp. 149–164, 2021, doi: 10.13111/2066-8201.2021.13.3.13.

[45] D. P. Raymer, *Aircraft Design: A Conceptual Approach*, 6th ed. Reston, VA, USA: AIAA, 2018.

[46] M. H. Sadraey, *Aircraft Design: A Systems Engineering Approach*. Chichester, U.K.: Wiley, 2012.

[47] R. C. Nelson, *Flight Stability and Automatic Control*, 2nd ed. New York, NY, USA: McGraw-Hill, 1998.

[48] A. Lennon, *Basics of R/C Model Aircraft Design*. Ridgefield, CT, USA: Air Age, 1996.

[49] M. Simons, *Model Aircraft Aerodynamics*, 4th ed. Hemel Hempstead, U.K.: Nexus Special Interests, 1999.

[50] *Code of Federal Regulations*, Title 14, Part 23, §§ 23.303, 23.333, 23.337, 23.341 (1-1-11 ed.). Washington,
DC, USA: U.S. GPO, 2011. [Online]. Available: https://www.govinfo.gov/content/pkg/CFR-2011-title14-vol1/pdf/CFR-2011-title14-vol1-part23.pdf

[51] M. Drela and H. Youngren, "AVL (Athena Vortex Lattice) 3.52," MIT, Sep. 2025. [Online]. Available:
https://web.mit.edu/drela/Public/web/avl/

[52] AeroVironment, "Raven RQ-11B datasheet," 2021. [Online]. Available:
https://www.avinc.com/images/uploads/product_docs/Raven_Datasheet_07122021.pdf

[53] Small-UAV design report giving about 13 m/s as the hand-launch limit (not opened, author and title not
verified). [Online]. Available: https://core.ac.uk/download/32571433.pdf

[54] I. B. Celik, U. Ghia, P. J. Roache, and C. J. Freitas, "Procedure for estimation and reporting of uncertainty
due to discretization in CFD applications," *J. Fluids Eng.*, vol. 130, no. 7, art. 078001, 2008,
doi: 10.1115/1.2960953.

[55] A. V. Ivanov, T. V. Trebunskikh, and V. V. Platonovich, "Validation methodology for modern CAD-embedded CFD code:
From fundamental tests to industrial benchmarks," SOLIDWORKS white paper. [Online]. Available:
https://www.solidworks.com/sw/docs/Flow_Validation_Methodology-Whitepaper.pdf

[56] J. D. Anderson Jr., *Introduction to Flight*, 9th ed. New York, NY, USA: McGraw-Hill, 2021 (year [U]).

[57] J. D. Anderson Jr., *Aircraft Performance and Design*. Boston, MA, USA: McGraw-Hill, 1999.

[58] B. Etkin and L. D. Reid, *Dynamics of Flight: Stability and Control*, 3rd ed. New York, NY, USA: Wiley, 1996.

[59] India Meteorological Department, RMC Chennai, "Chennai (Meenambakkam): climatological table 1991–2020 and
extreme weather events." [Online]. Available: https://mausam.imd.gov.in/chennai/mcdata/extreme_meenambakkam.pdf

[60] Japan Meteorological Agency, Tokyo Climate Center, "Monthly normals: Chennai/Minambakkam (43279) and
Bangalore (43295)." [Online]. Available:
https://ds.data.jma.go.jp/gmd/tcc/tcc/products/climate/normal/parts/NrmMonth_e.php?stn=43279

[61] India Meteorological Department, CDMS Pune, *Monthly Normals of Radiosonde and Radiowind (1981–2010)…—Chennai*,
Sep. 2020. [Online]. Available: https://imdpune.gov.in/library/public/CHE_43279_L.pdf

[62] India Meteorological Department, CDMS Pune, *Monthly Normals of Radiosonde and Radiowind (1981–2010)…—Bengaluru*,
Sep. 2020. [Online]. Available: https://imdpune.gov.in/library/public/BNG_43295.pdf
