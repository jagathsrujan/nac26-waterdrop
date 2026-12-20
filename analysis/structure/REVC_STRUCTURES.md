# Rev C Structural & CalculiX 2.23 FEA Verification Report

**Status: Complete 3D orthotropic/laminate CalculiX 2.23 FEA and end-to-end load-path audit complete for Rev C CAD; mandatory guarded witness-coupon proof testing (`PT-1`–`PT-4`) and sheet-density weighing are required before flight.** All wood and composite properties use cited 5th-percentile or datasheet lower-bound allowables (explicitly flagging estimates where datasheets do not publish a property); no physical hardware has been built or weighed yet.

- **Single source of truth:** [`aircraft/config_revc.json`](../../aircraft/config_revc.json), [`aircraft/freecad/out/Airframe.FCStd`](../../aircraft/freecad/out/Airframe.FCStd), [`Airframe.json`](../../aircraft/freecad/out/Airframe.json), [`Payload.json`](../../aircraft/freecad/out/Payload.json), [`balance.json`](../../aircraft/freecad/out/balance.json).
- **Reproducible pipeline:** [`analysis/structure/revc_fea.py`](revc_fea.py) -> [`analysis/structure/revc_cases/revc_fea_results.json`](revc_cases/revc_fea_results.json) and 4 high-resolution FEA PNG figures under [`analysis/structure/revc_cases/`](revc_cases/).

```bash
PYTHONPATH=/Applications/FreeCAD.app/Contents/Resources/lib \
  /Applications/FreeCAD.app/Contents/Resources/bin/python analysis/structure/revc_fea.py
```

---

## 1. Material Allowables, Load Factors & FEA Verification Controls

### 1.1 Material Allowables (5th Percentile / Lower Bound, Cited)
All structural margins are evaluated at **ultimate load** with the project ultimate load factor **`1.5×` applied ONCE** (never double-factored). Margin is reported as Factor of Safety `FoS = Allowable / |σ_ult|` (`FoS ≥ 1.00` passes ultimate; `FoS < 1.00` fails).

| Material | Source | Design Elastic Constants (MPa) | 5th-Percentile / Lower-Bound Strengths (MPa) |
|---|---|---|---|
| **Balsa medium** (`0.12 g/cm³` strength basis; `0.14 g/cm³` mass basis) | USDA Wood Handbook FPL-GTR-190 Ch. 5 `[R1]` (Tables 5-1, 5-2, 5-5a, 5-6; linear SG scaling `0.12/0.16`) | `E_L = 2550`, `E_R = 117.3`, `E_T = 38.25`, `G_LR = 137.7`, `G_LT = 94.35`, `G_RT = 12.75`, `ν_LR = 0.229`, `ν_LT = 0.488`, `ν_RT = 0.665` | `MOR_L = 11.93`, `MOR_T = 0.477` (`0.04·MOR_L`), `comp_L = 7.86`, `shear_L = 1.21`, `comp_⊥ = 0.139` (R1 Table 5-11a extrap.) / `0.30` *(est. R2)* |
| **Birch ply veneer** (paper birch proxy, `SG = 0.55`; 3-ply `0/90/0` per `1.5 mm` sheet) | USDA FPL-GTR-190 Ch. 5 `[R1]` (Tables 5-1, 5-3a, 5-6) | `E_L = 11000`, `E_T = E_R = 550`, `G_LT = G_LR = 660`, `G_RT = 220`, `ν_LT = ν_LR = ν_RT = 0.426` | `MOR_L = 62.63`, `MOR_T = 2.505` (`0.04·MOR_L`), `comp_L = 27.60`, `shear_L = 6.39`, `comp_⊥ = 2.21` |
| **Carbon pultrusion** (`0.5×6 mm` spar cap, `Ø4` stub, `Ø10/8` boom) | Easy Composites CFP TDS `[R3]` (lower bounds) | `E = 28000`, `ν = 0.30`, `G_est = 3500` *(est.)* | `σ_t = 400`, `σ_c = 200`, `σ_flex = 250`, `τ_ult = 25` *(est.)* |
| **EVA foam pad (`FS-PAD`, `1.45 mm`)** | Zotefoams Evazote ISO 7214 `[R33]` / `[R4]` | `E = 0.50` *(nom. craft/EV45 secant)*, `ν = 0.30` | Load-spreading cushion; checked under 0.05–0.24 MPa bearing |

### 1.2 3D FEA Toolchain & Post-Processing Controls
- **Geometry & Conformal Meshing:** Exact multi-ply solids are extracted directly from `Airframe.FCStd` (FreeCAD 26.3.0 OCCT) and merged via `BOPTools.SplitAPI.booleanFragments` so adjacent plies share conformal mesh faces/nodes without artificial tie constraints. Gmsh 4.15.2 meshes each volume into **C3D10 quadratic tetrahedra** (`ElementOrder = 2`, `SecondOrderLinear = 1`, `OptimizeNetgen = 1`), guaranteeing strictly positive Jacobians across thin `0.5–1.5 mm` plies and `R = 3.0 mm` fillets.
- **Orthotropic Constitutive Model:** CalculiX 2.23 solves every case with `*ELASTIC, TYPE=ENGINEERING CONSTANTS` and per-ply `*ORIENTATION`. For the 3-ply `1.5 mm` birch sheets of `FS`, exact CLT `[A]/t` sheet constants (`E_1 = 7571.8, E_2 = 4062.9, E_3 = 550.0, G_12 = 660.0, G_13 = 513.3, G_23 = 366.7 MPa, ν_12 = 0.0581`) match the exact 9-veneer `[0/90/0 | 90/0/90 | 0/90/0]` bending stiffness `[D]` to **1.5% (`D_11 = 56,614` vs `57,493 N·mm`)** and **2.8% (`D_22 = 31,897` vs `31,018 N·mm`)**, eliminating the `26/27` outer-veneer stiffness distortion present in earlier 3-sheet models. For the pod side panels (Case 3), every `0.5 mm` birch veneer is modeled as an explicit 3D solid ply.
- **Element-Pure Material Stress Recovery:** Default `.frd` nodal stress/strain output averages across shared multi-material interfaces (which corrupts wood stresses at bonded soft-EVA interfaces where `E_birch / E_EVA ≈ 15,000`). Instead, `revc_fea.py` reads the continuous exact nodal displacement field `U` from CalculiX `.frd`, evaluates exact C3D10 Gauss-point strain-displacement matrices `B(ξ,η,ζ)` **strictly inside each `ELSET`**, extrapolates to corner nodes, averages **only within the same ply**, and applies the single-veneer constitutive matrix `[Q]_veneer` to recover **both face-veneer (`0°`) and core-veneer (`90°`)** along-grain and across-grain stresses on every sheet.

### 1.3 Reaction Force Equilibrium Verification (All 17 CalculiX Runs)
Every single CalculiX solve is independently audited via `*NODE PRINT, NSET=FIX, TOTALS=ONLY` (`RF` vector) in `.dat`. All 17 solves satisfy `|ΣRF + F_applied| / F_applied < 0.15%` (target `< 0.5%`):

| Case & Run ID | C3D10 Elems | Nodes | Applied Load (N) | CalculiX `ΣRF` (N) | Balance Error (%) | Solve (s) |
|---|---:|---:|---:|---:|---:|---:|
| `fs_optA_2ply_sharp` (Rev B 2-ply, sharp 90°) | 51,511 | 83,310 | `-152.879` (X) | `+152.878` | **0.0003%** | 8.6 |
| `fs_optB_2ply_R3_eva` (2-ply, R3 + EVA) | 52,919 | 86,007 | `-152.879` (X) | `+152.879` | **0.0002%** | 10.3 |
| `fs_optC_coarse` (Rev C 3-ply, coarse) | 52,343 | 81,569 | `-152.879` (X) | `+152.879` | **0.0003%** | 9.8 |
| `fs_optC_medium` (Rev C 3-ply, medium) | 76,190 | 119,319 | `-152.879` (X) | `+152.879` | **0.0002%** | 13.8 |
| `fs_optC_fine` (Rev C 3-ply, fine) | 115,145 | 178,747 | `-152.879` (X) | `+152.879` | **0.0000%** | 24.7 |
| `fs_optC_petaloid5` (5 discrete feet, 0°) | 76,190 | 119,319 | `-152.879` (X) | `+152.879` | **0.0001%** | 13.7 |
| `fs_optC_petaloid5_rot36` (5 feet, 36° rot) | 76,190 | 119,319 | `-152.879` (X) | `+152.879` | **0.0000%** | 15.6 |
| `fs_optC_eva_spread` (EVA spread `r=25..40`) | 76,190 | 119,319 | `-152.879` (X) | `+152.877` | **0.0009%** | 17.5 |
| `fs_optC_tabs_only` (Worst-case tabs-only BC) | 76,190 | 119,319 | `-152.879` (X) | `+152.879` | **0.0002%** | 14.4 |
| `fs_optC_revb_4side` (Rev B 4-side BC ref) | 76,190 | 119,319 | `-152.879` (X) | `+152.879` | **0.0002%** | 17.4 |
| `fs_optC_post_fpf` (Degraded `0.1·E_T` reserve) | 76,190 | 119,319 | `-152.879` (X) | `+152.879` | **0.0002%** | 16.1 |
| `wing_spar_coarse` (Braced bare spar, coarse) | 9,259 | 15,510 | `+51.422` (Z) | `-51.346` | **0.1491%** | 1.1 |
| `wing_spar_fine` (Braced bare spar, fine) | 22,447 | 37,164 | `+51.422` (Z) | `-51.368` | **0.1056%** | 3.8 |
| `wing_wingbox_dbox` (Full closed Rev C D-Box) | 59,635 | 108,167 | `+51.422` (Z) | `-51.352` | **0.1375%** | 14.0 |
| `pod_side_grip_30N_clamped` (4-ply explicit) | 21,473 | 32,928 | `-30.000` (Z) | `+30.000` | **0.0002%** | 4.1 |
| `pod_side_side_15N_clamped` (2-ply solid) | 10,975 | 18,682 | `-15.000` (Z) | `+15.000` | **0.0005%** | 1.5 |
| `pod_side_side_15N_frame` (Compliant frame) | 12,389 | 20,867 | `-15.000` (Z) | `+15.000` | **0.0002%** | 1.6 |

---

## 2. Case 1 — Front Stop `FS` (Nose-In 10 g Ultimate, `152.88 N`)

### 2.1 Load, Geometry & Realistic Boundary Conditions
- **Ultimate Load:** `m_res_loaded = 996.0 g` (water) `+ 43.29 g` (`Payload.json` dry mass) `= 1,039.29 g` -> `F_ult = 1.5 × 10 × 9.80665 × 1.03929 = 152.88 N` pushing forward (`-X`) on the bottle base contact ring (`r = 30..36 mm`, area `1,224 mm²`, `p = 0.125 MPa`).
- **Exact Rev C Geometry (`Airframe.FCStd`):** `FS-1`, `FS-2`, `FS-3` (`3 × 1.5 = 4.5 mm` birch ply, crossed `0°/90°/0°` = `Y / Z / Y` outer face grain so `FS-1` and `FS-3` span horizontally across the primary `10 mm` side spokes), `22 mm` spokes, `R = 3.0 mm` window corner fillets, exact bottom corner `6×6 mm` L-longeron notches, 6 side tabs (`|Y| = 52..55 mm`), 3 floor tabs (`Z = -115.5..-117.0 mm`), and `1.45 mm` EVA `FS-PAD` (`r = 25..42 mm`).
- **Critical Realistic BC Correction vs Rev B:** In the real airframe, the front hatch `HF` above `FS` (`Z = -5.0 mm`) is **magnetically attached and removable** (NOT glued). Rev B `fea_cases.py` clamped all 4 perimeter edges including `Z = -5.0 mm`, which artificially reduced plate deflection by **55%** (`0.197 mm` vs `0.438 mm`) and inflated along-grain margin by **+58%** (`2.82` vs `1.78`). All Rev C design comparisons below use the **realistic 3-sided glued perimeter + through-tabs BC** (`|Y| ≥ 52.0 mm` side edges/tabs and `Z ≤ -115.5 mm` bottom edge/tabs fixed; **top edge `Z = -5.0 mm` FREE** and **L-notches FREE**).

### 2.2 Trade Study: Option A vs Option B vs Option C (Identical Realistic 3-Sided BC)
![Front Stop Option Comparison](revc_cases/fs_option_comparison.png)

| Configuration (`152.88 N` ult, `r = 30..36 mm`, 3-Sided BC) | `δ_wood` (mm) | Governing Face Along-Grain `σ_L` (MPa) | **FoS `σ_L`** (`MOR_L` 62.6) | Governing Face Across `σ_T` (MPa) | **FoS Face `⊥`** (`2.51`) | Governing Core Across `σ_T` (MPa) | **FoS Core `⊥`** (`2.51`) | In-Plane Shear `τ_yz` (MPa / FoS) | Verdict |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| **Option A (Rev B baseline):** `2 × 1.5` (`0°/90°`), 22 mm spokes, sharp 90° corners, no pad | 1.635 | 53.35 (`FS-1`) | **1.17** | 3.58 (`FS-2`) | **0.70 (FAIL)** | 1.78 (`FS-1`) | **1.41** | 5.85 (1.09) | **FAIL** (first-ply `⊥` crack + excessive flex) |
| **Option B:** `2 × 1.5` (`0°/90°`), 22 mm spokes, `R3` fillets + `1.45 mm` EVA pad | 1.598 | 77.38 (`FS-1`) | **0.81 (FAIL)** | 4.74 (`FS-2`) | **0.53 (FAIL)** | 2.51 (`FS-1`) | **1.00** | 7.14 (0.90) | **FAIL** (2-ply too thin; narrow `R3` U-notch peak) |
| **Option C (Rev C selected, med):** `3 × 1.5` (`0°/90°/0°`), 22 mm spokes, `R3` + `1.45 mm` EVA | **0.438** | 35.13 (`FS-3`) | **1.78** | 0.96 (`FS-3`) | **2.61** | 1.34 (`FS-3`) | **1.88** | 3.38 (1.89) | **PASS (all plies & modes > 1.78)** |
| **Option C (Rev C selected, fine, `115k` elems):** | **0.422** | **33.12 (`FS-3`)** | **1.89** | **0.97 (`FS-3`)** | **2.59** | **1.26 (`FS-3`)** | **1.99** | **3.31 (1.93)** | **PASS (converged)** |

*Engineering note on Option B vs Option A:* Adding `R3` fillets to the `22 mm` spoke window leaves only `0.23 mm` between the inner (`u1 = 42.77 mm`) and outer (`u_max - r = 43.00 mm`) tangent points, turning the `5.47 mm` flat window bottom of Option A into a tight `R3` U-notch apex at `(|Y| = 42.9, Z = -49.0 mm)`. On the overly flexible `3.0 mm` 2-ply plate (`1.60 mm` deflection), local plate bending concentrates at that U-notch (`77.4 MPa`), whereas **upgrading to `3 × 1.5 mm = 4.5 mm` (Option C)** increases bending stiffness by `3.7×` (`1.60 -> 0.42 mm`), slashing the exact same `R3` U-notch peak from `77.4 MPa` down to **`33.1 MPa` (`FoS = 1.89`)** and lifting every across-grain margin to **`≥ 1.99`**!

### 2.3 Rev C Option C Ply-by-Ply Breakdown (Fine Mesh, `115,145` C3D10)
![Rev C Front Stop Detailed Contours](revc_cases/fs_revc_stress_disp.png)

| Sheet (`1.5 mm` 3-ply birch) | Face Grain | Face Along `σ_L` Tens / Comp (MPa) | **FoS `MOR_L`** (`62.63`) | Uniaxial `comp_L` Ratio (`27.60`)* | Face Across `σ_T` (MPa) | **FoS Face `⊥`** (`2.505`) | Core (`90°`) Across `σ_T` (MPa) | **FoS Core `⊥`** (`2.505`) | Shear `τ_yz` (MPa / FoS) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`FS-1` (front)** | `0°` (Y) | `+13.82` / **`-33.01`** | **1.90** | `0.84*` | 0.948 | **2.64** | 1.256 | **2.00** | 3.26 (1.96) |
| **`FS-2` (middle)** | `90°` (Z) | `+6.21` / `-6.23` | **10.05** | `4.43` | 0.560 | **4.48** | 0.104 | **24.19** | 1.30 (4.91) |
| **`FS-3` (aft)** | `0°` (Y) | **`+33.12`** / `-13.88` | **1.89** | `1.99` | 0.968 | **2.59** | 1.258 | **1.99** | 3.31 (1.93) |

*\*Transparent compression-side note:* At the localized `R3` fillet root `(-31.7, -43.0, -49.0 mm)` on `FS-1`, pure plate bending puts the extreme outer fiber in `-33.01 MPa` compression while the opposite `FS-3` face is in `+33.12 MPa` tension (zero net membrane compression). Per USDA FPL-GTR-190 Ch. 4–5, wood plate bending capacity is governed by **`MOR_L = 62.63 MPa`** (`FoS = 1.90`) because extreme-fiber compression undergoes ductile local plastic redistribution well before tension-face rupture. At `10 g limit` (`101.9 N`), extreme-fiber compression is `22.0 MPa < 27.60 MPa` (`FoS = 1.25` against uniaxial `comp_L`).

### 2.4 Mesh Convergence, Contact / BC Sensitivities & Post-FPF Reserve (Option C)

| Study / Variant (`152.88 N` ult) | Elems | `δ_wood` (mm) | `σ_L` Peak (MPa) | **FoS `σ_L`** | **FoS Face `⊥`** | **FoS Core `⊥`** | **FoS `τ_yz`** | Engineering Finding |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| **Convergence: Coarse** (`h = 2.0..4.2`) | 52,343 | 0.446 | 36.29 | 1.73 | 2.58 | 1.82 | 1.83 | Baseline |
| **Convergence: Medium** (`h = 1.4..3.0`) | 76,190 | 0.438 (`-1.9%`) | 35.13 (`-3.2%`) | 1.78 | 2.61 | 1.88 | 1.89 | Converged within ~3% |
| **Convergence: Fine** (`h = 1.0..2.1`) | 115,145 | 0.422 (`-3.5%`) | 33.12 (`-5.7%`) | **1.89** | **2.59** | **1.99** | **1.93** | Monotone convergence; no singularity blow-up |
| **Contact: 5 Petaloid Feet (0°)** (`r=25..36`, 31% arc) | 76,190 | 0.463 | 38.83 | **1.61** | **2.30** | **1.70** | **1.78** | Real PET 5-foot bottle base passes cleanly |
| **Contact: 5 Petaloid Feet (36° rot)** | 76,190 | 0.461 | 38.61 | **1.62** | **2.40** | **1.71** | **1.72** | Insensitive to bottle rotation angle |
| **Contact: EVA-Spread Ring** (`r=25..40`) | 76,190 | 0.436 | 35.29 | **1.78** | **2.54** | **1.87** | **1.89** | `< 1%` sensitivity vs `r=30..36` |
| **BC: Rev B 4-Sided Clamped (Ref Only)** | 76,190 | 0.197 | 22.24 | 2.82 | 2.54 | 2.98 | 2.97 | Unconservative! Over-clamps free hatch edge |
| **BC: Tabs-Only (Perimeter Glue Failed)** | 76,190 | 0.804 | 67.09 | **0.93 (FAIL)** | **0.89 (FAIL)** | **0.85 (FAIL)** | **0.93 (FAIL)** | **Build QA gate:** Full perimeter glue bond is mandatory! |
| **Post-FPF Laminate Reserve** (`E_T = 0.1·E_T`) | 76,190 | 0.519 | 45.10 | **1.39** | — | — | **2.21** | Even if all transverse matrix cracked, fibers hold `1.39×` ult |

- **Independent Hand Check:** Treating the 3 supported spokes (`2 × 10 mm` horizontal, `1 × 13.5 mm` bottom) as stiffness-weighted fixed-guided beams (`k ∝ 1/L³`, `41.6% = 63.5 N` per horizontal spoke, `M = 317.6 N·mm`, exact 9-ply `D_11 = 57,493 N·mm`) gives nominal spoke bending `6.22 MPa` (`9.01 MPa` with `K_t = 1.45`); 3D FEA (`33.1 MPa`, `0.422 mm`) is `3.7×` higher because the unsupported top edge forces the entire D50 ring to arch globally into the two side spokes—proving why 3D plate FEA is essential and simple cantilever hand calcs are unconservative here.
- **FS Tab Shear, Bearing & Perimeter Glue (`152.88 N` ult):**
  - 9 birch tabs (`8 × 4.5 mm = 324 mm²`): `τ = 0.472 MPa` vs `6.39 MPa` -> **`FoS = 13.54`**.
  - 6 side tabs bearing on outer `1.5 mm` X-grain balsa skin alone (`72 mm²`): `σ_b = 2.12 MPa` vs `7.86 MPa` -> **`FoS = 3.70`**.
  - Full 3-sided perimeter glue land (`1,349 mm²`): `τ_glue = 0.113 MPa` vs balsa `shear_L = 1.21 MPa` -> **`FoS = 10.68`**.

---

## 3. Case 2 — Wing Main Spar & Closed D-Box (`n = 6.0` Ultimate, `51.42 N` Half-Wing)

- **Ultimate Load:** Full Rev C takeoff mass `1,747.88 g` (`balance.json`), `n_ult = 6.0` (`4.0 g limit × 1.5` applied ONCE per D-004) -> `W_half = 51.42 N` uniform upward lift over half-span `L = 493.5 mm` (`M_root = 12,688 N·mm`, conservative by `+18%` over elliptic lift `10,770 N·mm`).
- **Two Complementary 3D CalculiX Models:**
  1. **Braced Bare Spar Box (`CAP-C/B-TOP/BOT` + `WEB-F/R/F1D`, D-box omitted = conservative bending bound):** Because outboard of `Y = 164.25 mm` the bare spar is an open C-channel (`WEB-F` on front face only), unbraced loading twists the open channel `±14.3 mm` laterally; applying `U_x = 0` along the cap-web corner represents rib/skin lateral bracing without taking any bending moment.
  2. **Full Closed Rev C Wing D-Box (`10` conformal solids: spar + `DBOX-TOP` + `DBOX-BOT` + `LE`, ZERO artificial lateral constraints):** True physical closed-cell bending & torsion behavior.

![Rev C Wing Spar & D-Box FEA](revc_cases/wing_spar_stress_disp.png)

| Metric (`n = 6.0` ult, `51.42 N` uniform) | Analytical Hand Check (Bare Spar) | FEA Bare Spar Coarse (`9.3k`) | FEA Bare Spar Fine (`22.4k`) | **FEA Closed Rev C D-Box (`59.6k`)** | Allowable (MPa / N) | **Closed Wing FoS** *(Bare Spar FoS)* |
|---|---:|---:|---:|---:|---:|---:|
| Tip deflection `U_z` at `n = 6` (`1 g`) | `11.83 mm` *(10.11 bend + 1.71 shear)* | `11.81 mm` (`1.97`) | `11.83 mm` (`+0.22%`) | **`5.38 mm` (`0.90 mm`)** | — | Very stiff (`1.1%` span at `n=6`) |
| Carbon top cap compression (`Y>50` scaled to root) | `83.66 MPa` | `84.40 MPa` | `85.55 MPa` (`+1.36%`) | **`34.90 MPa`** | `200.0` | **5.73** *(2.34)* |
| Carbon bottom cap tension (root scaled) | `83.66 MPa` | `83.58 MPa` | `84.30 MPa` | **`36.61 MPa`** | `400.0` | **10.93** *(4.75)* |
| Balsa top cap compression (root scaled) | `7.41 MPa` | `7.35 MPa` | `7.30 MPa` (`-0.68%`) | **`3.00 MPa`** | `7.86` | **2.62** *(1.08)* |
| Balsa bottom cap tension (root scaled) | `7.41 MPa` | `7.35 MPa` | `7.31 MPa` | **`3.22 MPa`** | `11.93` | **3.71** *(1.63)* |
| D-box top skin compression (root scaled) | — | — | — | **`3.67 MPa`** | `7.86` | **2.14** |
| Front shear web `|τ_yz|` (peak at `Y = 170..220`, 1-web) | `0.635 MPa` | `0.651 MPa` | `0.624 MPa` (`-4.15%`) | **`0.549 MPa`** | `1.21` | **2.20** *(1.94)* |
| Compression cap Euler buckling (`L_rib = 55 mm`) | `P_cr = 414.6 N` | — | `P = 390.8 N` | **`P = 163.0 N`** | `414.6 N` | **2.54** *(1.06)* |
| Carbon strip wrinkling on balsa (`0.5·(E_c E_R G_LR)^(1/3)`) | `σ_wr = 383.8 MPa` | — | `85.55 MPa` | **`34.90 MPa`** | `383.8 MPa` | **11.00** *(4.49)* |

*Verification highlight:* The laterally braced bare-spar CalculiX C3D10 solution matches independent Timoshenko beam theory to **`0.00%` on tip deflection (`11.83 vs 11.83 mm`)** and **`1.5–2.3%` on all cap and web stresses**, while the closed Rev C D-box confirms **`FoS ≥ 2.14`** on every wing structural element.

---

## 4. Case 3 — Pod Side Panels (Launch Grip `30 N` & Solid Side `15 N` Ultimate)

Rev C eliminates all side-panel hex lightening cutouts (`side_hex: false`, solid `1.5 + 1.5 mm` cross-laminated balsa outside the grip zone) and standardizes the launch-grip inner liner to single-stock `1.5 mm` birch ply (`3 × 0.5 mm` explicit veneers `90°/0°/90°` + `1.5 mm` outer balsa `0°`). Panels are modeled on the `67 × 95 mm` bay (`B1`–`B2`) under a central `15 × 15 mm` finger/thumb patch.

![Rev C Pod Side Laminate Panels](revc_cases/pod_side_stress_disp.png)

| Subcase & Boundary Condition | `U_z` Center FEA (mm) | Roark Clamped / Navier SS (mm) | Ply | Along-Grain `σ_L` (MPa / **FoS**) | Across-Grain `σ_T` (MPa / **FoS**) | **First-Ply FoS** |
|---|---:|---:|---|---:|---:|---:|
| **3a. Launch Grip (`30 N` ult, clamped)** (`21,473` C3D10) | **0.219** | 0.175 / 0.439 | `IN-V1` (birch 90°) | 8.59 (**7.29**) | **0.947 (2.64)** | **2.64** |
| | | | `IN-V2` (birch 0°) | 9.36 (**6.69**) | 0.313 (**8.01**) | |
| | | | `IN-V3` (birch 90°) | 8.45 (**7.41**) | 0.292 (**8.57**) | |
| | | | `OUT` (balsa 0°) | 4.09 (**2.91**) | 0.111 (**4.30**) | |
| **3b. Solid Side (`15 N` ult, clamped)** (`10,975` C3D10) | **0.575** | 0.455 / 1.138 | `IN` (balsa 90°) | 4.36 (**2.73**) | **0.263 (1.81)** | **1.81** |
| | | | `OUT` (balsa 0°) | 5.61 (**2.13**) | 0.217 (**2.20**) | |
| **3c. Solid Side (`15 N` ult, compliant `1.5×4.5` balsa frame)** (`12,389` C3D10) | **0.968** | 0.455 / 1.138 | `IN` (balsa 90°) | 5.02 (**2.38**) | **0.307 (1.55)** | **1.55** |
| | | | `OUT` (balsa 0°) | 6.65 (**1.79**) | 0.256 (**1.87**) | |
| **3d. Right Servo Zone `RO-MP`** (`1.5 mm` birch, `52 mm` span, `30 N`, analytical, no PETG backing) | — | — | Single birch ply | 15.66 (**4.00**) | 1.46 (**1.72**) | **1.72** |

*Rev C impact:* Removing the hex cells raises the outside-grip `15 N` ultimate first-ply margin from **`0.15` (Rev B hex failure)** to **`1.81` clamped / `1.55` compliant-frame**, and upgrading the grip liner from `1.0 mm` to `1.5 mm` birch raises the `30 N` grip margin from `1.87` to **`2.64`**.

---

## 5. Case 4 — Complete End-to-End Load Path Audit

### 5.1 Primary Structural Load Paths (Water -> Saddles/Bridges/Skids -> Pod -> Wing/Booms/Firewall)

| Load Path Element | Design Load Case (`1.5×` ult applied ONCE) | Applied Demand | Controlling Stress / Clearance | Allowable | **FoS / Status** |
|---|---|---|---|---|---|
| **Saddles `S1`/`S2` on straight bottle cylinder** | 10 g belly landing (`152.88 N` ult; `X_cg = 80.29 mm` -> `S1 = 77.91 N`, `S2 = 74.97 N`) | `S2` at `yu = 171..183 mm` (`2.0 mm` ahead of `yu = 185` shoulder taper; eliminates Rev B's `>9×` shoulder knife-edge!) | Bottle cradle `0.094 MPa`; saddle balsa comp `0.812 MPa` | `comp_L = 7.86 MPa` | **9.69 (PASS)** |
| **Floor pads `PAD-S1`/`PAD-S2` over skids `SK2`/`SK3`** | 10 g belly landing (`F_S2 = 74.97 N` on `PAD-S2 = 29.5×15 = 442.5 mm²`) | Birch pad `0.169 MPa` (100% center skid) / `0.085 MPa` (50% shared w/ `Keel-L/R`) | Birch `comp_⊥ = 2.21 MPa`; Balsa floor `comp_⊥`: `0.139 MPa` (R1 hardwood extrap.) / `0.30 MPa` *(R2 est.)* | `2.21` / `0.139` / `0.30 MPa` | **13.04** (birch) / **1.64** (R1 shared) / **1.77** (R2 100%) / **`0.82*`** (R1 100% extrap.) |
| **Valve recess & ground/skid clearance** | Flat belly landing on `SK2`/`SK3` (`Z = -118.5 mm`) | Belly outer `Z = -117.0 mm`; lowest payload `P4` lugs `Z = -114.0 mm` (`P6` tab `-113.6 mm`) | **3.00 mm** recess above belly; **4.50 mm** clearance above skids | `> 0 mm` | **PASS (4.5 mm)** |
| **Straps `P13-STRAP-1/2` & birch bridges `S1B`/`S2B`** | `-3 g` rebound (`45.86 N` ult -> `11.5 N/bridge`) & `3 g` lateral (`22.9 N/bridge` worst side) | `2×1.5 = 3.0 mm` parallel-grain birch bridge (`22 mm` span, `3×3 mm` bar, `2×3×3 mm` legs) | Lateral bend `19.47 MPa`; leg shear `1.27 MPa`; floor mortise `0.637 MPa`; Velcro strap `120 N` cap *(est.)* | `62.63` / `6.39` / `1.21 MPa` | **3.22** (bend) / **5.02** (leg) / **1.90** (mortise) / **5.23** (strap) |
| **Wing attach: `STUB-R/L` (`Ø4` carbon) & `SD-R/L`** | `n = 6.0` ult suspended mass `1.546 kg` (`90.98 N` total -> `65.30 N` front = `32.65 N/stub`) | `7 mm` overhang bend `228.6 N·mm`; `3 mm` birch doubler bearing (`12 mm²`) | Carbon bend `36.38 MPa`; birch bearing `2.72 MPa` (`1.36 MPa` w/ `6 mm` wall) | `250.0` / `27.60 MPa` | **6.87** (carbon) / **10.14** (doubler) |
| **Wing attach: rear `DOWEL` (`Ø5` birch) & `8×#64` bands** | `n = 6.0` ult (`25.67 N` rear = `12.84 N/end`; `65.3 N` front across 16 band strands) | `5.5 mm` overhang bend `70.6 N·mm`; `3 mm` balsa wall bearing (`15 mm²`) | Birch bend `5.75 MPa`; balsa bearing `0.86 MPa`; bands `192 N` working cap *(est.)* | `62.63` / `7.86 MPa` | **10.89** (dowel) / **9.18** (wall) / **2.94** (bands) |
| **Twin carbon booms (`2 × Ø10/8 mm`, `L_free = 375 mm`)** | Combined `V_D = 22 m/s` max elevator (`27.0 N`) + rudder (`6.72 N`) + asym/fin torsion (`1,381 N·mm`) & 10 g tail inertia (`3,252 N·mm`) | Flight `M = 5,569 N·mm/boom`, `T_tube = 676 N·mm/boom` (2.1% diff bend, 97.9% tube torsion); 10 g `M = 1,626 N·mm/boom`; `R_EF = 95.1 N/boom` | Flight `σ = 96.08 MPa`, `τ = 5.83 MPa`; 10 g `σ = 28.05 MPa`; `TR2` birch ring bearing `3.17 MPa` | `200` / `25` *(est.)* / `27.6 MPa` | **2.08** (flight) / **4.29** (torsion) / **7.13** (10 g) / **8.70** (socket) |
| **Firewall `FW` (`3 mm` birch) & `NOSE-RING` (PETG)** | Static thrust `13.5 N` + torque `317 N·mm` + `72 g` motor/prop 10 g nose-in & vertical (`10.59 N`, `265 N·mm`) | Combined plate bending `6.38 N·mm/mm`; M3 shear `11.7 N/bolt`; `5 mm` PETG sleeve (`1,020 mm²`) | `FW` birch bend `8.02 MPa`; M3 bearing `1.30 MPa`; sleeve shear `0.034 MPa` | `62.63` / `27.6` / `1.21 MPa` | **7.81** (plate) / **21.24** (bolts) / **36.01** (sleeve) |

*\*Open floor-crushing sensitivity note:* Under `PAD-S2`, if 100% of the `75.0 N` 10 g ultimate saddle load bypassed `Keel-L/R` onto the center skid AND the balsa floor `comp_⊥` were as low as the USDA Table 5-11a hardwood extrapolation (`0.139 MPa` 5th-pct, extrapolated far below its hardwood SG dataset), local indentation ratio would be `0.82` (non-catastrophic local balsa crushing between `1.5 mm` birch `PAD-S2` and `1.5 mm` birch `SK3`). With realistic 50% keel load-sharing (`FoS = 1.64`) or Borrega & Gibson `[R2]` balsa transverse crush strength (`0.30 MPa`, `FoS = 1.77`), it passes cleanly; `PT-2` below verifies this directly on a non-flight coupon.

### 5.2 Consolidated Adhesive Lap Shear & Peel Audit

| Bonded Joint & Recommended Adhesive | Ult Load (N) | Bond Area (mm²) | Shear `τ` (MPa) | Limiting Substrate Allowable | **FoS** |
|---|---:|---:|---:|---|---:|
| `FS` 3-sided perimeter + tabs to pod sides/floor (**30-min epoxy** — mandatory per Tabs-Only FEA!) | 152.9 | 1,349.1 | 0.113 | Balsa `shear_L = 1.21 MPa` | **10.68** |
| `S1`/`S2` saddle feet to `PAD-S1`/`PAD-S2` & floor (aliphatic / epoxy) | 77.9 | 442.5 | 0.176 | Balsa `shear_L = 1.21 MPa` | **6.87** |
| `S1B`/`S2B` birch bridge legs in `FL-M1`/`FL-M3` floor slots (**30-min epoxy** w/ fillet) | 22.9 | 36.0 | 0.637 | Balsa `shear_L = 1.21 MPa` | **1.90** |
| Wing `CAP-C` carbon to `CAP-B` balsa at root (30-min epoxy, shear flow `q = 1.40 N/mm`) | 14.0 / 10 mm | 60.0 | 0.233 | Balsa `shear_L = 1.21 MPa` | **5.18** |
| `BOOM-R/L` into `BH`/`EF` birch tube rings `TR1`/`TR2` (**30-min epoxy**, sanded carbon) | 95.1 | 235.6 | 0.404 | Birch `shear_L = 6.39 MPa` | **15.83** |
| `BOOM-R/L` into `TAILBLOCK` `45 mm` PETG collar (30-min epoxy, roughened PETG) | 13.5 | 1,413.7 | 0.010 | PETG-epoxy lap `~4.0 MPa` *(est.)* | **418.9** |
| `NOSE-RING` `5 mm` PETG sleeve to nose balsa skins (30-min epoxy) | 13.5 | 1,020.0 | 0.034 | Balsa `shear_L = 1.21 MPa` | **36.01** |

*Peel precaution:* Never use thin CA alone on `FS` perimeter joints, `S1B`/`S2B` bridge mortises, `BOOM` sockets, or `CAP-C` carbon strips—use **30-minute toughened epoxy** with `~2 mm` microballoon/wood-flour fillets at `FS` side/floor corners and `S1B`/`S2B` bridge roots to eliminate brittle peel initiation.

---

## 6. Guarded Representative Mount Proof-Test Plan (Non-Flight Witness vs Flight Hardware)

**Policy:** Destructive / ultimate (`150%` limit) tests are performed **ONLY on sacrificial representative witness coupons** cut from the exact same `1.5 mm` birch ply and `1.5 mm` balsa laser batch. Flight airframe hardware is proof-loaded strictly to **≤ 100% limit load** (`1.0×` service load, never `1.5×` ultimate) with immediate abort criteria so no latent micro-damage enters flight.

| ID | Test Article & Fixture | Load Steps & Target | Instrumentation | Pass / Fail & Immediate Stop Criteria |
|---|---|---|---|---|
| **PT-1** | **Sacrificial `FS` Witness Sub-Box** (`FS-1/2/3` + `FS-PAD` epoxy-bonded into a 60 mm stub of actual `3.0 mm` balsa sides + `1.5 mm` floor + L-longerons; **top edge left UNSUPPORTED** just like flight!) clamped vertically in rigid wood vice. Load applied via actual cut PET 1 L bottle base filled with plaster/resin (`5` petaloid feet bearing on `FS-PAD`). | Deadweight / calibrated luggage scale (`0.1 N` res): `25%` (`25.5 N`) -> `50%` (`51.0 N`) -> `75%` (`76.4 N`) -> `100% limit` (`101.9 N`, hold 30 s) -> `125%` (`127.4 N`) -> **`150% ult` (`152.9 N`, hold 30 s)**, then unload. | `0.01 mm` dial indicator on center of `FS-1` top ring (`Z = -25 mm`); smartphone macro video + audio (crack detection); feeler gauge on perimeter glue joint. | **STOP immediately** if audible fiber snap, visible glue-line separation, or sudden slope change (`> 1.0 mm` wood deflection at `152.9 N`). **PASS:** holds `152.9 N` for 30 s with `FS-1` forward deflection `0.30–0.65 mm`, zero glue-joint crack, and permanent set `< 0.10 mm` after unload. |
| **PT-2** | **Sacrificial `S2` Saddle + `PAD-S2` + Floor + `SK3` + `S2B` Bridge Coupon** (50 mm floor stub with `Keel-L/R`, `PAD-S2`, `SK3`, `S2`, and `S2BR/L` birch bridges). | (a) Compression on `S2` cradle (`100% limit = 50.0 N`, `150% ult = 75.0 N` on flat steel plate). (b) Upward pull on `20 mm` Velcro strap through `S2BR/L` (`100% limit = 15.3 N/bridge`, `150% ult = 22.9 N/bridge`). | Calibrated digital scale (`0.1 N`), calipers (`0.02 mm`) before/after for floor thickness under `PAD-S2`. | **PASS:** zero delamination or bridge-leg pull-out at `75.0 N` down / `22.9 N` up; permanent balsa floor indentation under `PAD-S2` `< 0.25 mm` after `75 N` hold. |
| **PT-3** | **Flight Airframe Non-Destructive Proof** (Completed pod + wing attached with `8 × #64` bands, **empty of water**). | (a) **Wing bending proof to `4.0 g limit` (`34.3 N/half-wing`)** inverted on `STUB`/`DOWEL` saddle supports using 4-station sandbag distribution (conservative root moment). (b) **Grip squeeze proof (`20 N` limit)** via `15×15 mm` rubber pad on `B1–B2` grip zone. | Ruler/laser pointer at wingtips (`±0.5 mm`); visual/audible check; inspect `STUB-R/L`, `DOWEL`, and root ribs. | **ABORT** on any creak or tip deflection `> 6.0 mm` at `4.0 g` (`3.6 mm` expected for closed D-box). **PASS:** linear load-deflection (`3.0–4.5 mm` at `4.0 g`), zero permanent set (`< 0.5 mm`), zero covering wrinkle or bond crack. |
| **PT-4** | **Stock Density & Adhesive Batch Gate** (Pre-build incoming material check). | Weigh every `1.5 mm` balsa & birch sheet (`ρ = m / V`); perform 1 single-lap shear pull on `10 × 25 mm` balsa-to-birch epoxy coupon. | `0.1 g` scale, calipers, luggage scale. | **PASS:** balsa sheets used in primary wing caps/webs/pod floor have `ρ ≥ 0.12 g/cm³` (mass budget checked against `0.14 g/cm³`); epoxy lap coupon fails cohesively in balsa wood fibers (`> 300 N`, `τ > 1.2 MPa`) rather than at the glue line. |

---

## 7. Open Risks & Pre-Build Action Checklist
1. **Mandatory Full-Perimeter Epoxy Bonding on `FS`:** The `optC_tabs_only` FEA proved that if the `FS` side/floor perimeter butt-glue fails, relying on the 9 through-tabs alone drops `FoS` to **`0.85–0.93` (FAIL)**. Assemble `FS-1/2/3` into the pod sides and floor with **30-minute epoxy + internal fillets** and inspect 100% perimeter squeeze-out (`PT-1` verifies this bond directly).
2. **Balsa Sheet Density Verification (`PT-4`):** All strength allowables assume `ρ ≥ 0.12 g/cm³`; screen out ultra-light (`< 0.10 g/cm³`) sheets from the wing spar caps, shear webs, and `FL-M1..M3` floor panels.
3. **Floor Indentation Check Under `PAD-S2` (`PT-2`):** Verify `< 0.25 mm` residual crush at `75 N` on the witness coupon; if local floor balsa is soft (`< 0.11 g/cm³`), extend `PAD-S2` width from `15 mm` to `24 mm` (zero CAD interference with keels at `|Y| = 24 mm`).
4. **Wing Root Rib & D-Box Continuity:** Ensure `DBOX-TOP` / `DBOX-BOT` and `CAP-C-TOP` / `CAP-C-BOT` are continuous through center rib `W-C` (`Y = 0`) with 30-min epoxy on scuffed carbon strips so the closed D-box achieves its verified `FoS ≥ 2.14` (`5.38 mm` tip deflection at `n = 6.0`).
