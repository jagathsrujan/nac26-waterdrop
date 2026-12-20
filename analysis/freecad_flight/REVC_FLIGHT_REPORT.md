# NAC 2026–27 Water-Drop Aircraft — Rev C Coupled Flight Dynamics, Aerodynamics, Eigenmodes & Mission Verification Report

**Date:** 20 December 2026  
**Revision:** Rev C (reconciled FreeCAD mass/inertia ledgers + fresh MIT AVL 3.52 solves)  
**Authoritative Data:** [`revc_flight_results.json`](revc_flight_results.json) · **Reproducible Script:** [`revc_flight.py`](revc_flight.py) · **AVL Deck:** [`revC.avl`](../aero/avl/revC.avl)

---

## 1. Executive Summary & Three-Tier Readiness Verdict

This report evaluates the **Rev C** water-drop aircraft across its full operational envelope using exact 3D CG and OCCT solid inertia tensors from [`Airframe.json`](../../aircraft/freecad/out/Airframe.json), [`Payload.json`](../../aircraft/freecad/out/Payload.json), and [`balance.json`](../../aircraft/freecad/out/balance.json), paired with fresh **MIT AVL 3.52** vortex-lattice solves (`Zref = Z_CG`, `CDp = 0.0120`), independent 6-DOF state-space eigenmode verification, UIUC SD7062 matched-Reynolds stall bounds, NASA SP-106 slosh checks, realistic hand-launch simulations, R7 10 m/s gust loads, and calibrated 9×6 propulsion / mission energy budgets.

To prevent analytical trim from being conflated with airworthiness, readiness is separated strictly into three tiers:

| Tier | Verdict | Evidence Basis & Key Findings |
|---|---|---|
| **1. Steady Trim & Balance** | **PASS (analytical)** | Converged 3D coupled equilibria across all 10 Main Round fill states (`100% → 0%`) and Qualifier states at `ρ = 1.15` & `1.05 kg/m³`. Minimum Fluid SM is **`11.97%` MAC** (`11.32%` worst adverse tolerance) against the `≥ 7.0%` target. Elevator trim spans `+1.50°` to `+3.58°` (well within Rev C's `±20°` throw). Level CG is `≤ 78.98 mm`; coupled free-surface pitch shifts CG slightly to **`80.34 mm`** (`+0.34 mm` over the `80.0 mm` nominal guide) at 75–85% fill (`14 m/s`, `1.15 kg/m³`). |
| **2. Simulated Controllability** | **PASS WITH OPERATIONAL CONSTRAINTS** | All 5 dynamic modes are well-behaved once high-wing wing-body dihedral effect (`ΔClb = -0.0346 /rad` nominal, `-0.0250 /rad` conservative) is included: Froude-scaled **MIL-F-8785C Level 1** across all fill states (`spiral t_half = 9.5–31.2 s` nominal; clean `0°` AVL without wing-body interference has gentle divergence `t_double = 4.30–7.76 s`, Froude Level 2 Cat B / Level 1 Cat C). Real-world thrust/downthrust (`-0.46°` max), open door (`-0.06°` max), and slosh (`≤ 0.49°` elev, `≤ 0.29°` ail) consume `< 5%` of control throw. **Constraints:** (i) **Pre-spool throttle before hand launch** (with `0.30 s` ramp + `0.30 s` delay + `-3°` throw error, minimum throw jumps from `6.94` to `8.74 m/s` at Chennai and `9.34 m/s` at Bengaluru); (ii) **Respect empty rough-air speed (`≤ 14 m/s`)** under R7 `10 m/s` gusts; (iii) **Decelerate `14 → 11 m/s` during drain** to hold end pitch at `-0.15°` (`~2.0 g` residual) and compress ground track to `143 m` (still air). |
| **3. Physical Flight Readiness** | **HOLD — PRE-FLIGHT GATES OPEN** | **Zero physical hardware is weighed or flight-tested.** Flight release remains strictly held pending: (1) weighed dry airframe, payload, and measured 3D CG (verify `X_CG` and nose ballast if built `> +2 mm` aft); (2) bench static thrust & current check with the actual APC/GemFan 9×6 prop + D2830-1000KV + fresh 3S pack (verify `T/W ≤ 1.50` venue / `≤ 1.37` Bengaluru and BEC voltage under simultaneous servo load); (3) wet bench leak (`10 g` equivalent preload) and timed drain tests at `-3°, 0°, +3°`; (4) prop-off radio range, control sense, throw, and failsafe check (throttle cut + release locked); (5) pilot-supervised progressive flight envelope (empty glide/powered → 250 g → 500 g → 996 g retention → live release). |

---

## 2. Reconciled Rev C Mass, 3D CG, Inertia Tensor & Battery Balance Range

All mass and inertia values originate from the single-source Rev C FreeCAD build ([`config_revc.json`](../../aircraft/config_revc.json), [`Airframe.json`](../../aircraft/freecad/out/Airframe.json), [`Payload.json`](../../aircraft/freecad/out/Payload.json), [`balance.json`](../../aircraft/freecad/out/balance.json)). Coordinates are in the **wing/CAD frame** (`X` aft from wing LE, `Y` right, `Z` up, in mm).

- **Qualifier Round (`P10-SAFETY` + `P10-FLAG` retained on board):** Dry mass `751.88 g` (`708.59 g` Airframe + `43.29 g` Payload incl. `0.20 g` kick spring).
- **Main Round (`P10-SAFETY` `2.028 g` at `(54.0, -31.34, -111.0)` + `P10-FLAG` `0.500 g` at `(54.0, -96.10, -111.0)` = `2.529 g` removed before launch):** Recomputed via exact parallel-axis subtraction of OCCT solid inertia tensors (`Payload.FCStd`).

| Configuration | Mass (g) | CG X (mm) | CG Y (mm) | CG Z (mm) | $I_{xx}$ (kg·m²) | $I_{yy}$ (kg·m²) | $I_{zz}$ (kg·m²) | $J_{xz}^{\text{AVL}}$ (kg·m²) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Qualifier Empty** (pin+flag IN) | 751.88 | 77.56 | +0.90 | −43.37 | 0.01177 | 0.03827 | 0.04763 | +0.00231 |
| **Qualifier Full** (level, rigid water) | 1747.88 | 78.94 | +0.39 | −53.10 | 0.01263 | 0.04241 | 0.05166 | +0.00229 |
| **Main Round Empty** (pin+flag OUT) | **749.35** | **77.64** | **+1.05** | **−43.14** | 0.01173 | 0.03825 | 0.04759 | +0.00229 |
| **Main Round Full** (level, fluid $I_{xx,w}=0$) | **1745.35** | **78.98** | **+0.45** | **−53.03** | **0.01188** | **0.04240** | **0.05166** | **+0.00229** |
| **Main Round Full** (level, rigid water bound) | 1745.35 | 78.98 | +0.45 | −53.03 | 0.01262 | 0.04240 | 0.05166 | +0.00229 |

**Sign & Fluid Inertia Notes:**
1. **Inertia Convention Verified Against AVL 3.52:** OCCT/FreeCAD outputs $I_{xz}^{\text{CAD}} = -\int x_{\text{cad}} z_{\text{cad}}\,dm = -0.00231\text{ kg}\cdot\text{m}^2$ (nose low, tail high). In standard body axes ($X_b$ fwd, $Z_b$ down) and AVL's `.mass` file (`Ixx -Ixy -Ixz`), $J_{xz}^{\text{AVL}} = +\int x_b z_b\,dm = -I_{xz}^{\text{CAD}} = +0.00229\text{ kg}\cdot\text{m}^2$.
2. **Fluid Roll Inertia Decoupling:** An inviscid liquid inside an axisymmetric horizontal cylinder translates with the bottle during roll (retaining parallel-axis $m_w \Delta z^2$), but does not spin up instantaneously about the bottle centerline ($I_{xx,w}^{\text{own}} = 0$ vs $7.415 \times 10^{-4}\text{ kg}\cdot\text{m}^2$ rigid-cylinder upper bound, a `5.9%` difference in structural $I_{xx}$ and `< 4%` in roll subsidence time constant).
3. **Bottle Slice Model Validation:** Integrating the Rev C bottle profile with spherical punt in `0.25 mm` discs reproduces OCCT's `WATER` solid CG `(79.984, 0, -60.442) mm` to **`0.031 mm`** (`(79.990, 0, -60.473) mm`) and OCCT's water inertia tensor to `< 0.05%`.
4. **Battery Slide Adjustment Range (`BATT_XC = -126 .. -106 mm`, nominal `-122 mm`, `85 g`):**
   - Full forward (`-4 mm` to `-126 mm`): shifts CG **`-0.45 mm` empty / `-0.19 mm` full**.
   - Full aft (`+16 mm` to `-106 mm`): shifts CG **`+1.81 mm` empty / `+0.78 mm` full**.
   - Total slide trim authority: `2.27 mm` empty (`0.97 mm` full). Nose ballast sensitivity at `X = -155 mm` is **`3.22 g` per `1.0 mm` forward empty CG shift**.

---

## 3. Dense Water-Drain Coupled Trim, Balance & Adverse Tolerance Sweep

Every fill state iterates coupled quasi-static water free-surface CG `(X_CG, Z_CG)` and MIT AVL 3.52 trim attitude `α` (`Xref = X_CG, Zref = Z_CG, CDp = 0.0120`) to `< 0.01 mm` convergence.

### 3.1 Main Round Coupled Drain Matrix — Chennai Venue (`ρ = 1.15 kg/m³`)

| Fill State | Water (g) | Speed (m/s) | CG X (mm) | CG Z (mm) | Xnp (mm) | Rigid SM (%) | Fluid SM (%) | Pitch α (°) | Elev δe (°) | $L/D$ | $V_s$ (`clmax`=1.58 / 1.45 / 1.35) m/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **100%** | 996.0 | 14.0 | 79.33 | −53.02 | 121.21 | 14.96 | **14.72** | +2.50 | +1.50 | 8.99 | 8.99 / 9.37 / 9.71 |
| **85%** | 846.6 | 14.0 | **80.34** | −55.01 | 120.23 | 14.25 | **13.00** | +1.73 | +1.96 | 8.99 | 8.59 / 8.96 / 9.28 |
| **75%** | 747.0 | 14.0 | **80.34** | −55.90 | 119.56 | 14.01 | **12.47** | +1.22 | +2.19 | 8.89 | 8.32 / 8.67 / 8.98 |
| **65%** | 647.4 | 14.0 | 79.98 | −56.43 | 118.89 | 13.90 | **12.08** | +0.73 | +2.39 | 8.69 | 8.04 / 8.39 / 8.68 |
| **50%** | 498.0 | 14.0 | 78.48 | −56.49 | 117.87 | 14.07 | **11.97** | −0.01 | +2.62 | 8.18 | 7.60 / 7.92 / 8.20 |
| **25%** | 249.0 | 14.0 | 75.83 | −53.66 | 116.18 | 14.41 | **12.92** | −1.22 | +3.00 | 6.84 | 6.82 / 7.12 / 7.37 |
| **Residual** | 7.5 | 14.0 | 77.01 | −43.68 | 114.82 | 13.50 | **13.38** | −2.42 | +3.54 | 5.21 | 5.92 / 6.17 / 6.39 |
| **0%** | 0.0 | 14.0 | 77.64 | −43.14 | 114.79 | 13.27 | **13.27** | −2.46 | +3.58 | 5.15 | 5.89 / 6.14 / 6.36 |
| **Residual (decel.)** | 7.5 | 11.0 | 77.53 | −43.69 | 117.34 | 14.22 | **13.57** | **−0.09** | +2.51 | 7.33 | 5.92 / 6.17 / 6.39 |
| **0% Cruise** | 0.0 | 11.0 | 77.64 | −43.14 | 117.25 | 14.15 | **14.15** | **−0.15** | +2.55 | 7.28 | 5.89 / 6.14 / 6.36 |

**Key Coupled Balance Findings:**
- **Fluid SM Target (`≥ 7.0%`):** Passed across every fill state, density, and round (`min 11.97%` at 50% fill, `1.15 kg/m³`; `11.87%` at `1.05 kg/m³`). Including `Zref = Z_CG` shifts `Xnp` aft from `~116.3 mm` (Rev B `Zref=0`) to `114.8–121.2 mm` depending on `CL` and `Z_CG`, improving rigid and fluid margins by `~1.2–2.2%` MAC over Rev B's `Zref=0` screen.
- **Guide Target `X_CG ≤ 80.0 mm`:** Level dry (`77.64 mm`), level full (`78.98 mm`), and trimmed 100% full (`79.33 mm`) all sit inside `80.0 mm`. Dense drain sampling reveals a minor free-surface peak of **`80.34 mm` at 75–85% fill** (`14 m/s`, `1.15 kg/m³`; `80.77 mm` at `1.05 kg/m³`) because positive pitch shifts the partial liquid aft into the rear bottle cone. Fluid SM at that exact peak remains **`12.47–13.00%`** (`+5.5%` above the `7.0%` floor). Sliding the battery to `-126 mm` trims this peak to `80.12 mm`; `3 g` of nose trim weight (if desired after weighing) pulls every fill state strictly `≤ 79.9 mm`.
- **Qualifier Round (`751.88 g` dry, pin+flag IN):** Virtually identical (`100%` at `14 m/s, 1.15`: `CG X = 79.29 mm`, `Fluid SM = 14.75%`, `α = +2.52°`, `δe = +1.49°`, `Vs(1.58) = 8.99 m/s`; at `1.05`: `Vs(1.58) = 9.41 m/s`).

### 3.2 Adverse Tolerance Sweep (`1.15 kg/m³`, `14 m/s`)

| Tolerance Case | Dry Δm (g) | Dry ΔX (mm) | Batt ΔX (mm) | Max CG X across drain (mm) | Min Fluid SM (%) | Verdict vs `SM ≥ 7%` |
|---|---:|---:|---:|---:|---:|---|
| Nominal Main Round | 0 | 0.0 | 0.0 | 80.34 | 11.97 | PASS (+4.97%) |
| Dry `+25 g` | +25 | 0.0 | 0.0 | 80.37 | 11.99 | PASS (+4.99%) |
| Dry `−15 g` | −15 | 0.0 | 0.0 | 80.32 | 11.96 | PASS (+4.96%) |
| Dry CG `+3.0 mm` aft | 0 | +3.0 | 0.0 | 81.83 | 11.32 | PASS (+4.32%) |
| Dry CG `−3.0 mm` fwd | 0 | −3.0 | 0.0 | 78.85 | 12.62 | PASS (+5.62%) |
| **Combined Adverse (`+25 g` & `+3 mm` aft)** | +25 | +3.0 | 0.0 | **81.89** | **11.33** | **PASS (+4.33%)** |
| Combined Adverse + Battery Full Fwd (`-126`) | +25 | +3.0 | −4.0 | 81.67 | 11.42 | PASS (+4.42%) |
| Nominal + Battery Full Fwd (`-126`) | 0 | 0.0 | −4.0 | 80.12 | 12.07 | PASS (+5.07%) |
| Nominal + Battery Full Aft (`-106`) | 0 | 0.0 | +16.0 | 81.24 | 11.57 | PASS (+4.57%) |

![Rev C Coupled Balance, Static Margin, Trim Pitch & Elevator](fig_revc/revc_balance_and_sm.png)

---

## 4. Fresh MIT AVL 3.52 Model, Center-of-Pressure Derivation & Legacy Bug Note

### 4.1 Legacy Rev B Parser Bug Documentation
In legacy [`analysis/aero/run_avl.py`](../aero/run_avl.py#L41), `num(txt, "Cnb")` matches `r"Cnb\s*=\s*([-0-9.Ee+]+)"` and returns the **last** match (`m[-1]`). Because AVL prints `Clb Cnr / Clr Cnb = 0.2525` *after* the stability-derivative block, `run_avl.py` silently overwrote true directional stiffness `Cnb ≈ 0.052 /rad` with the dimensionless spiral ratio `0.2525` (a `4.8×` error in `analysis/aero/results.json`). Legacy Rev B scripts were left untouched to preserve baseline reproducibility; [`revc_flight.py`](revc_flight.py) strictly slices the `"Stability-axis derivatives"` block *before* `"Neutral point"` with word-boundary regexes, verifying true Rev C `Cnb = 0.0532 /rad` (loaded) and `0.0518 /rad` (empty).

### 4.2 Wing & Whole-Aircraft Center of Pressure (Origin-Shift Cross-Checked)
With AVL standard axes (`X_b` fwd, `Z_b` down), geometry `X` aft, and constant vertical reference `Zref = Z_CG`, the intersection of the aerodynamic resultant with the horizontal CG-height plane `Z = Z_CG` is:
$$X_{\text{cp}}(Z = Z_{\text{CG}}) = X_{\text{ref}} + C_{\text{ref}} \frac{C_m}{C_{Z,\text{aero}}}, \quad C_{Z,\text{aero}} = C_{Z,\text{tot}} + C_{Dp}\sin\alpha$$
Removing the reference-point-attached lumped `CDp * sin(α)` force (which AVL applies at `(Xref, Zref)` with zero moment) enforces exact origin-shift invariance between `Xref = 0.0 mm` and `Xref = 100.0 mm`:

| Fill State | Speed (m/s) | Trim CG X (mm) | Wing CP X @ trim (mm) | Aircraft CP X, δe = 0° (mm) | Aircraft CP X @ trim (mm) | Neutral Point Xnp (mm) | Shift Err Wing / Ac (mm) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 100% | 14.0 | 79.33 | 102.18 | +64.64 | 79.33 | 121.21 | 0.031 / 0.0022 |
| 85% | 14.0 | 80.34 | 105.22 | +59.24 | 80.34 | 120.23 | 0.051 / 0.0004 |
| 75% | 14.0 | 80.34 | 107.58 | +55.11 | 80.35 | 119.56 | 0.010 / 0.0018 |
| 65% | 14.0 | 79.98 | 110.34 | +50.45 | 79.98 | 118.89 | 0.116 / 0.0046 |
| 50% | 14.0 | 78.48 | 115.16 | +42.21 | 78.48 | 117.87 | 0.070 / 0.0002 |
| 25% | 14.0 | 75.83 | 126.51 | +23.64 | 75.83 | 116.18 | 0.052 / 0.0006 |
| Residual | 14.0 | 77.01 | 145.49 | −4.52 | 77.00 | 114.82 | 0.098 / 0.0031 |
| 0% | 14.0 | 77.64 | 146.21 | −5.64 | 77.64 | 114.79 | 0.032 / 0.0067 |
| Residual (decel.) | 11.0 | 77.53 | 116.67 | +41.99 | 77.53 | 117.34 | 0.019 / 0.0008 |
| 0% Cruise | 11.0 | 77.64 | 117.23 | +41.28 | 77.64 | 117.25 | 0.099 / 0.0052 |

**Critical Distinction (CP vs $X_{np}$ vs SM):** Whole-aircraft CP origin-shift error is **`≤ 0.0067 mm`** (wing `FN` table prints `Cm` to 4 decimals, yielding `≤ 0.116 mm` quantization at low `CL`). At trim, `Aircraft CP == CG X` identically (`≤ 0.01 mm` error) simply because `Cm_tot = 0` is enforced — **trimmed CP matching CG is a trim identity, never proof of stability.** With neutral elevator (`δe = 0°`), the cambered SD7062 wing's nose-down zero-lift pitching moment pushes whole-aircraft CP forward to `-5.64 mm` (ahead of the wing LE) at low `CL`. Longitudinal static stability is governed solely by $dC_m/dC_L < 0$, i.e., `CG` ahead of the **Neutral Point** ($X_{np} = 114.8\text{–}121.2\text{ mm}$), giving `Rigid SM = 13.3–15.0%` and `Fluid SM = 12.0–14.7%`.

---

## 5. UIUC SD7062 Matched-Re Stall Sensitivity & Wing Comparison Trade Study

At loaded stall (`V ≈ 9.0 m/s`, `c = 0.28 m`, `ν ≈ 1.56 × 10⁻⁵ m²/s`), the wing operates at **$Re \approx 1.6 \times 10^5$**. NeuralFoil/XFOIL free-transition polars predict `clmax = 1.58–1.61` (`CLmax_trimmed = 1.330` at `δe = -6.61°`), whereas UIUC Low-Speed Airfoil Data Vol. 3 wind-tunnel tests and rough/film-covered balsa surfaces with rubber-band rub plates motivate sensitivity checks at **`clmax = 1.45`** (`CLmax_trimmed = 1.223`, `δe = -5.20°`) and **`clmax = 1.35`** (`CLmax_trimmed = 1.140`, `δe = -4.15°`).

### 5.1 Rev C Loaded Stall Matrix (Main Round `1745.35 g`, Retained `990 × 280 mm` Wing)

| Section $c_{l,\max}$ Assumption | Trimmed $C_{L,\max}$ | Chennai `1.15` Level / 30° / 45° (m/s) | Bengaluru `1.05` Level / 30° / 45° (m/s) | Margin at `14 m/s` Level (1.15 / 1.05) |
|---|---:|---:|---:|---:|
| `1.58` (NeuralFoil/XFOIL free trans.) | 1.330 | **8.99** / 9.66 / 10.69 | **9.40** / 10.11 / 11.18 | 1.56× / 1.49× |
| **`1.45` (UIUC Re ≈ 1.6×10⁵ realistic)** | **1.223** | **9.37** / 10.07 / 11.15 | **9.81** / 10.54 / 11.66 | 1.49× / 1.43× |
| `1.35` (rough/tripped film lower bound) | 1.140 | **9.71** / 10.43 / 11.54 | **10.16** / 10.92 / 12.08 | 1.44× / 1.38× |

At `14 m/s` loaded cruise, even under the worst tripped-wing bound (`clmax = 1.35`) in a `30°` bank turn, stall margin remains `1.34×` (Chennai) and `1.28×` (Bengaluru). However, **the internal R6 target (`Vs ≤ 9.0 m/s` at Bengaluru `1.05 kg/m³`) is missed by `0.40 m/s` (`9.40 m/s` at `clmax=1.58`, `9.81 m/s` at `1.45`)** on the `1745 g` reconciled airframe (Chennai venue `1.15 kg/m³` is right on `8.99 m/s` at `clmax=1.58`).

### 5.2 Wing Comparison Trade Study (`NEON_REDESIGN.md` Requirement)

| Wing Option | Area $S$ (m²) | Loaded Mass (g) | $V_s$ `1.05` (`1.58`/`1.45`/`1.35`) m/s | $V_s$ `1.15` (`1.58`) m/s | Spiral $\sigma$ Clean / HW (1/s) | 9 m/s Real Launch $h_{\min}$ (m) | Abstract Match & Build Impact |
|---|---:|---:|---:|---:|---:|---:|---|
| **Rev C Retained (`990×280, 0°`)** | 0.2772 | 1745.3 | 9.41 / 9.81 / 10.16 | 8.99 | +0.161 / **−0.022** ($t_{1/2}$=31 s) | 0.47 | **100% abstract match; 0 extra build days** |
| **Trade W1 (`990×280, +2.5°` poly)** | 0.2772 | 1747.3 | 9.44 / 9.84 / 10.19 | 9.02 | +0.061 / **−0.128** ($t_{1/2}$=5.4 s) | 0.45 | Minor dihedral joiner mod (+0.5 day); strong spiral stability even without wing-body credit |
| **Trade W2a (`990×300, 0°`)** | 0.2970 | 1757.3 | 9.17 / 9.56 / 9.90 | 8.76 | +0.165 / **−0.010** ($t_{1/2}$=67 s) | 0.63 | **Breaks submitted abstract wing area (`0.277 m²`)**; full new wing (+2–3 days); STILL `>9.0 m/s` at `1.05`! |
| **Trade W2b (`990×300, +2.5°` poly)** | 0.2970 | 1759.3 | 9.20 / 9.59 / 9.93 | 8.79 | +0.066 / **−0.116** ($t_{1/2}$=6.0 s) | 0.61 | Breaks abstract + full wing rebuild; still `9.20 m/s` at `1.05` |

**Trade Verdict:** **Retain the `990 × 280 mm, 0°` Rev C wing.** Widening chord to `300 mm` (W2) breaks dimensional fidelity to the submitted abstract, adds 2–3 workshop days before the 3–4 January competition, and *still* only lowers `1.05 kg/m³` stall from `9.41` to `9.17 m/s` (missing R6 `9.0 m/s` regardless due to reconciled mass). Adding `+2.5°` outboard polyhedral (W1) is a viable low-risk fallback *only* if flight testing reveals noticeable spiral drift, since DATCOM high-wing interference already stabilizes the `0°` wing (Section 6).

---

## 6. Full 6-DOF Linearized Eigenmodes & Spiral Mode Resolution

### 6.1 Apparent Air Inertia Discovery & 6-DOF State-Space Cross-Check
Cross-checking our independent 4×4 longitudinal + 4×4 lateral state-space matrices against AVL 3.52's native `MODE` solver uncovered an essential light-UAV effect: **AVL automatically includes aerodynamic apparent mass and apparent inertia of displaced air** (`m_zz,app = 0.0778 kg`, `I_xx,app = 5.89 × 10⁻³ kg·m²` — **+50% of structural $I_{xx}$!** — `I_yy,app = 5.38 × 10⁻³ kg·m²`).
- Pure rigid-body 6-DOF (`I_body` only) gives `Roll τ = 0.035 s` and `Short Period ω_n = 13.79 rad/s`.
- Apparent-mass-augmented 6-DOF (`I_body + I_app`) matches AVL native `MODE` to **`0.03–0.2%`** across all fast modes (`Roll τ = 0.053 s` vs `0.053 s`; `Short Period ω_n = 12.68` vs `12.66 rad/s`; `Dutch Roll ω_n = 5.93` vs `5.93 rad/s`).
- Decoupling water roll spin inertia (`I_xx,w,own = 0`) vs rigid-water upper bound changes `Roll τ` by only `0.002 s` (`0.053 s` vs `0.055 s`).

### 6.2 6-DOF Eigenmode Table (Main Round, `ρ = 1.15 kg/m³`, Fluid-Decoupled AVL Native)

DATCOM Section 5.2.3.1 high-wing wing-body dihedral effect (`z_w = 60 mm` above pod axis):
- **Nominal area-equivalent pod diameter** (`110 × 112 mm` → `d_pod = 125.2 mm`): `ΔClb = -0.0346 /rad` (equiv. `4.08°` dihedral).
- **Conservative lower bound** (legacy `avl_stability.py` `d_pod = 90.5 mm`): `ΔClb = -0.0250 /rad` (equiv. `2.95°` dihedral).

| Case | Short Period $\omega_n$ (rad/s), $\zeta$, $T$ (s) | Phugoid $\omega_n$ (rad/s), $\zeta$, $T$ (s) | Dutch Roll $\omega_n$ (rad/s), $\zeta$, $T$ (s) | Roll $\tau$ (s), $p_{\max}$ (°/s), $t_{30°}$ (s) | Spiral Clean AVL ($0°$) | Spiral HW Cons. (`2.95°`) | Spiral HW Nom. (`4.08°`) |
|---|---|---|---|---|---|---|---|
| **100% @ 14 m/s** | 12.66, **0.76**, 0.77 | 0.784, **0.086**, 8.05 | 5.93, **0.26**, 1.10 | 0.053, 354, 0.13 | $\sigma=+0.161$ ($t_2=4.3\text{ s}$) | $\sigma=+0.030$ ($t_2=22.9\text{ s}$) | **$\sigma=-0.022$ ($t_{1/2}=31.2\text{ s}$)** |
| **75% @ 14 m/s** | 12.94, **0.78**, 0.78 | 0.747, **0.086**, 8.44 | 5.93, **0.25**, 1.09 | 0.052, 353, 0.13 | $\sigma=+0.140$ ($t_2=5.0\text{ s}$) | $\sigma=+0.014$ ($t_2=49.2\text{ s}$) | **$\sigma=-0.037$ ($t_{1/2}=18.9\text{ s}$)** |
| **50% @ 14 m/s** | 13.62, **0.80**, 0.76 | 0.716, **0.091**, 8.82 | 5.96, **0.25**, 1.09 | 0.052, 352, 0.13 | $\sigma=+0.121$ ($t_2=5.7\text{ s}$) | **$\sigma=-0.0003$ (neutral)** | **$\sigma=-0.049$ ($t_{1/2}=14.0\text{ s}$)** |
| **25% @ 14 m/s** | 14.60, **0.81**, 0.74 | 0.679, **0.107**, 9.31 | 5.99, **0.25**, 1.08 | 0.052, 351, 0.13 | $\sigma=+0.104$ ($t_2=6.7\text{ s}$) | **$\sigma=-0.014$ ($t_{1/2}=51\text{ s}$)** | **$\sigma=-0.061$ ($t_{1/2}=11.3\text{ s}$)** |
| **Res. @ 14 m/s** | 15.62, **0.85**, 0.75 | 0.614, **0.150**, 10.35 | 5.99, **0.25**, 1.08 | 0.051, 351, 0.13 | $\sigma=+0.090$ ($t_2=7.7\text{ s}$) | **$\sigma=-0.026$ ($t_{1/2}=27\text{ s}$)** | **$\sigma=-0.073$ ($t_{1/2}=9.6\text{ s}$)** |
| **0% @ 14 m/s** | 15.62, **0.85**, 0.76 | 0.609, **0.153**, 10.45 | 5.99, **0.25**, 1.09 | 0.051, 351, 0.13 | $\sigma=+0.089$ ($t_2=7.8\text{ s}$) | **$\sigma=-0.026$ ($t_{1/2}=26\text{ s}$)** | **$\sigma=-0.073$ ($t_{1/2}=9.5\text{ s}$)** |
| **0% @ 11 m/s** | 12.39, **0.84**, 0.94 | 0.794, **0.105**, 7.95 | 4.86, **0.27**, 1.34 | 0.065, 277, 0.17 | $\sigma=+0.154$ ($t_2=4.5\text{ s}$) | $\sigma=+0.006$ ($t_2=116\text{ s}$) | **$\sigma=-0.053$ ($t_{1/2}=13.2\text{ s}$)** |
| **100% @ `1.05`** | 12.04, **0.74**, 0.77 | 0.802, **0.088**, 7.86 | 5.71, **0.25**, 1.14 | 0.056, 354, 0.14 | $\sigma=+0.173$ ($t_2=4.0\text{ s}$) | $\sigma=+0.039$ ($t_2=17.8\text{ s}$) | **$\sigma=-0.015$ ($t_{1/2}=47.5\text{ s}$)** |

### 6.3 MIL-F-8785C Handling-Qualities Ratings (Unscaled & Froude-Scaled $\lambda = 0.99/11.0 = 0.090$)
- **Unscaled (full-size Class I thresholds applied raw to 1 m span):** Phugoid, Dutch Roll, and Roll Subsidence are **Level 1** across all cases; Short Period rates Level 3 solely because raw `CAP ≈ 22–38` scales as $1/\lambda$ on small UAVs (damping $\zeta = 0.74\text{–}0.85$ is dead-center optimal); Clean AVL spiral rates Level 3 (`t_2 = 4.0–7.8 s`), whereas **High-Wing Nominal & Conservative both rate Level 1 (`t_2 ≥ 17.8 s` or stable)**!
- **Froude-Scaled ($\lambda = 0.090$, Foster & Bowman AIAA 2005-1023):**
  - **Clean AVL (`0°`, no wing-body credit):** Short Period, Phugoid, Dutch Roll, and Roll are **all Level 1** (`Cat B & C`); Spiral is **Level 2 Cat B / Level 1 Cat C** loaded (`t_2 = 4.3 s` → full-scale `14.3 s`) and **Level 1** below 50% fill.
  - **With DATCOM High-Wing Effect (BOTH conservative and nominal):** **ALL 5 MODES RATE LEVEL 1 (Cat B & Cat C) ACROSS EVERY SINGLE FILL STATE AND DENSITY.**

![Rev C 6-DOF Eigenmodes & Spiral Mode Resolution](fig_revc/revc_eigenmodes.png)

---

## 7. Real-World Effects & Transient Slosh (NASA SP-106 / Ibrahim)

### 7.1 Thrust Line, `2°` Downthrust, Propwash & Open Release Door Bounds
- **Thrust Line (`Z_T = -50.0 mm`, `X_prop = -209 mm`, `2°` downthrust):**
  - *Loaded (`Z_CG = -53.0 mm`):* Thrust line sits `3.0 mm` above CG; combined with `2°` downthrust over `288 mm` forward arm, thrust produces a mild nose-down trim shift requiring **`Δδe = -0.14°` (cruise, `T = 1.89 N`)** and **`-0.46°` (full-throttle climb at `12 m/s`, `T = 4.71 N`)**.
  - *Empty (`Z_CG = -43.1 mm`):* Thrust line sits `6.9 mm` below CG, partially canceling `2°` downthrust so net trim shift is only **`-0.02°` (cruise)** and **`-0.14°` (full climb)**.
- **Propwash Over High Tail:** The `9 in` prop disc spans `Z = -164.3` to `+64.3 mm`. With `2°` downthrust and wing downwash over the `856 mm` distance to the stabilizer LE, the slipstream centerline drops `~30–45 mm`, placing the high stabilizer (`Z = +45.0 mm`) largely above the slipstream core (`η_t ≈ 1.00–1.08`), keeping trim nearly throttle-insensitive.
- **Open Release Door (`152°` stopped & `90°` transient swing, `Ø34 mm` flap `CD = 1.17`, `Z ≈ -124 mm`, plus `ΔCD_cav = 0.0010`):**
  - Stopped at `152°`: `A_proj = 4.26 cm²`, **`ΔCD = +0.0028`** (`+0.087 N` drag at `14 m/s`, `+4.6%` of loaded cruise drag), nose-down moment `ΔCm = -0.00071` → **`Δδe = -0.03°`**.
  - Worst-case `90°` transient during swing: `A_proj = 9.08 cm²`, **`ΔCD = +0.0048`** (`+0.151 N`), **`Δδe = -0.06°`**.
  - **Combined worst-case real-world trim shift (`full climb + 90° door`): `< 0.53°` vs `±20°` Rev C elevator travel (`< 3%` of throw).**

### 7.2 Transient Slosh Dynamics (NASA SP-106 / Budiansky / Ibrahim)

| Fill | Free-Surf. $L_s$ (mm) | Mean Depth $h_{\text{eff}}$ (mm) | $f_{\text{slosh,lon}}$ (Hz) | $f_{\text{lon}} / f_{\text{SP}}$ | $f_{\text{slosh,lat}}$ (Hz) | $f_{\text{lat}} / f_{\text{DR}}$ | ±5° Gust Dyn. Pitch Slosh → Δδe | 30° Uncoord. Bank Roll Slosh → Δδa |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **25%** | 183.7 | 14.5 | **0.88** | 0.41 | **2.72** | 2.87 | 0.068 N·m → **0.39°** | 0.062 N·m → **0.22°** |
| **50%** | 199.7 | 31.2 | **0.98** | 0.45 | **2.91** | 3.07 | 0.086 N·m → **0.49°** | 0.083 N·m → **0.29°** |
| **75%** | 162.7 | 50.0 | **1.44** | 0.66 | **3.25** | 3.43 | 0.070 N·m → **0.40°** | 0.065 N·m → **0.23°** |

- **No Modal Resonance:** Longitudinal slosh (`0.88–1.44 Hz`) stays cleanly separated between Phugoid (`0.11 Hz`) and heavily damped Short Period (`2.17 Hz`, `ζ = 0.80`). Transverse slosh (`2.72–3.25 Hz`) sits `~3×` above Dutch Roll (`0.95 Hz`).
- **Control Reserve:** Even with a `1.5×` dynamic slosh overshoot on a sudden `±5°` gust, required elevator is `≤ 0.49°` (`2.5%` of `±20°`); worst-case uncoordinated `30°` bank slosh requires `≤ 0.29°` aileron (`1.9%` of `±15°`; in a coordinated turn, steady lateral apparent gravity is aligned with aircraft `Z`, so lateral slosh is near zero).

---

## 8. Hand-Launch Height Loss & R7 10 m/s Gust / V-n Envelope

### 8.1 Hand-Launch Height-Loss Sensitivity (`h0 = 1.8 m`, Main Round `1745.35 g`)
Three launch fidelity levels were integrated (`dt = 5 ms` midpoint, calibrated 9×6 mid-pack `11.1 V` thrust curve, `0.90 CLmax` pull-up cap):
- **Ideal:** Instant full thrust, `γ0 = 0°`, zero pilot delay.
- **Pre-Spooled + Pilot Delay:** Full thrust held before release (`0 s` ramp), `γ0 = 0°`, `0.30 s` pilot reaction delay holding launch trim `CL = 0.55`.
- **Realistic Degraded:** `0.30 s` linear thrust ramp (`0 → 100%`) + `0.30 s` pilot reaction delay + `-3°` downward throw error.

| Site & $c_{l,\max}$ | Ideal `h_min` @ 7/8/9/10 m/s (m) | Pre-Spooled + Delay `h_min` @ 7/8/9/10 m/s (m) | Realistic Degraded `h_min` @ 7/8/9/10 m/s (m) | Min Throw (`0.30 m` clr): Ideal / Pre-Spool / Real |
|---|---|---|---|---|
| **Chennai `1.15`, `clmax=1.58`** | 0.37 / 1.42 / 1.80 / 1.80 | 0.00 / 0.46 / **1.05** / 1.45 | 0.00 / 0.00 / **0.47** / **0.94** | **6.94 / 7.82 / 8.74 m/s** |
| **Chennai `1.15`, `clmax=1.45`** | 0.00 / 1.07 / 1.74 / 1.80 | 0.00 / 0.13 / **0.88** / 1.33 | 0.00 / 0.00 / **0.19** / **0.75** | **7.39 / 8.22 / 9.15 m/s** |
| **Bengaluru `1.05`, `clmax=1.58`** | 0.00 / 0.89 / 1.72 / 1.80 | 0.00 / 0.00 / **0.75** / 1.24 | 0.00 / 0.00 / **0.05** / **0.69** | **7.52 / 8.41 / 9.34 m/s** |
| **Bengaluru `1.05`, `clmax=1.45`** | 0.00 / 0.32 / 1.44 / 1.80 | 0.00 / 0.00 / **0.46** / 1.09 | 0.00 / 0.00 / **0.00** / **0.44** | **7.99 / 8.82 / 9.76 m/s** |

**Critical Operational Takeaway:** Launching with an unspooled motor (`0.30 s` ramp) and slight downward pitch (`-3°`) costs **`~0.9–1.0 m` of altitude** and pushes minimum safe throw to `8.7–9.8 m/s` (near the limit of a vigorous standing throw). **Mandatory Launch SOP:** Pre-spool motor to `85–100%` throttle *before* release, launch level-to-`+5°` nose-up directly into any wind (`2 m/s` headwind adds `+2 m/s` airspeed for free), and use a dedicated athletic launcher targeting `≥ 9 m/s` ground throw.

### 8.2 V-n Envelope & R7 `10 m/s` Discrete Gust Loads (`ρ = 1.15 kg/m³`)

| Flight State | $V_A$ / $V_C$ / $V_D$ (m/s) | $5\text{ m/s}$ Gust @ `14 m/s` | **R7 `10 m/s` Gust @ `14 m/s` (Linear / Aero Stall Cap)** | **R7 `10 m/s` Gust @ `11 m/s`** | **R7 `10 m/s` Gust @ $V_C$** | Rough-Air Speed ($5 / 10\text{ m/s}$) |
|---|---:|---:|---:|---:|---:|---:|
| **Loaded (`1745 g`)** | 18.0 / 19.9 / 24.8 | +2.44 / −0.44 g (inside limit) | **+3.88 / −1.88 g** (aero stall caps positive at **+2.43 g**) | +3.26 / −1.26 g (cap +1.50 g) | +5.08 / −3.08 g (cap +4.89 g) | 29.2 / **14.6 m/s** |
| **Empty (`749 g`)** | 11.8 / 20.7 / 25.8 | +3.32 / −1.32 g (inside limit) | **+5.64 / −3.64 g** (exceeds limit +4/−2 g & neg ult −3 g!) | **+4.65 / −2.65 g** (cap **+3.49 g** — inside limit!) | +7.86 / −5.86 g (exceeds ult!) | 18.1 / **9.04 m/s** |

- **Loaded (`14 m/s`):** Even a severe `10 m/s` R7 vertical gust stays inside D-064 limit loads (`+3.88 / -1.88 g` linear; wing stalls aerodynamically at `+2.43 g`).
- **Empty (`749 g`):** Because wing loading drops `2.33×`, an R7 `10 m/s` gust at `14 m/s` reaches `+5.64 / -3.64 g`, and at `V_C = 20.7 m/s` reaches `+7.86 / -5.86 g` (exceeding `+6/-3 g` ultimate). **Operating empty cruise strictly at `11 m/s` (`+3.49 g` stall-capped positive, `-2.65 g` negative — inside `-3 g` ultimate)** keeps the airframe structurally protected even in severe turbulence.

![Rev C Hand-Launch Sensitivity & Structural Gust Envelope](fig_revc/revc_launch_and_gust.png)

---

## 9. 9×6 Propulsion, Electrical / BEC / Thermal Limits, Release Run & Full-Water Return

### 9.1 Calibrated 9×6 Propulsion & Electrical / BEC Margins
Using the DYS D2830-1000KV + UIUC APC 9×6E calibrated model (`820 gf / 13.72 A / 8765 rpm` at `11.76 V` bench):

| Metric | Value | Limit / Rating | Margin / Status |
|---|---:|---:|---|
| **Venue Fresh Static Thrust (`1.15 kg/m³`, `12.6 V` OCV)** | **831 gf** (`8.15 N`) | — | `8938 rpm`, `13.89 A`, `166.4 W`, `11.97 V` bus |
| **Empty T/W — Main Round (`749.35 g`) / Qualifier (`751.88 g`)** | **1.109 / 1.105** | **≤ 1.50** (Venue rule) | **PASS** (`26%` below ceiling) |
| **Bengaluru Fresh T/W (`1.05 kg/m³`, `785 gf`)** | **1.047 / 1.044** | **≤ 1.37** (R3 screen) | **PASS** (`24%` below ceiling) |
| **Loaded Climb Rate `ROC_max` (`1745 g`, mid-pack `11.1 V`)** | **1.92 m/s** (`1.15`) / **1.74 m/s** (`1.05`) | — | Best climb speed `12.5 m/s` |
| **Peak Motor Power / Current (fresh static)** | `166.4 W` / `13.89 A` | `210 W` / `21 A` (D2830-11) | **PASS** (`20.8%` power margin; cruise `52 W`) |
| **ESC Continuous Current** | `13.89 A` peak | `40 A` (Skywalker 40A V2) | **PASS** (`34.7%` utilization) |
| **Battery Discharge Rate (3S 1000 mAh 30C)** | `13.89 A` (`13.9 C`) | `30 A` (`30 C` cont.) | **PASS** (`46.3%` rating) |
| **BEC Current (`5 × MG90S` + FS-iA6B RX)** | `0.09 A` idle / `1.74 A` typical / **`3.79 A` 5-servo simultaneous stall** | **`5.0 A` @ `5 V` SBEC** | **PASS** (`+1.21 A` margin even under all-5-servo simultaneous stall) |

### 9.2 Release Run Distance, Deceleration Technique & Full-Water Return
From [`revc_release_results.json`](../release/revc_release_results.json), Rev C's `Ø15 mm` rounded bore + `0.25 mm` umbrella check valve drains in **`11.40 s` at `1 g` level** and **`12.77 s` at `0.8 g` level** (including `0.235 s` command-to-open latency, `Cd = 0.80`; `11.87 s` at `Cd = 0.75`).

- **Constant `14 m/s` Release Run:** Spans **`159.7 m` (`1 g`) to `178.7 m` (`0.8 g`)** in still air, and finishes at nose-down trim **`α = -2.46°`** (predicted residual `~6.1 g` puddle + wall film).
- **Recommended `14 → 11 m/s` Decelerated Release Run (`mean 12.5 m/s`):**
  - Compresses ground track to **`142.6 m` (`1 g`) / `159.6 m` (`0.8 g`)** in still air — and **`108.3 m`** into a `3 m/s` headwind.
  - Holds end-of-drain trim pitch near level (**`α_end = -0.15°` empty, `-0.09°` at `7.5 g` residual**), cutting predicted residual water from **`6.1 g` down to `~2.0 g`** (`0.75 g` puddle + `1.19 g` wall film)!
- **Nominal Main Round Mission (`1.15 kg/m³`):** Total duration **`123.6 s`** (vs `180 s` limit, `45 s` loaded before release vs `30 s` min), battery consumption **`134.1 mAh`** vs **`800 mAh`** usable (`83%` reserve).
- **Failed-Release Full-Water Return (`180 s` flown entirely at `1745.35 g`):**
  - Battery used over full `180 s`: **`278.0 mAh` / `800 mAh`** (`65%` reserve; max loaded endurance at 80% DoD is **`8.2 min`**; continuous cruise electrical load is `~53 W` vs `210 W` motor rating — thermally benign).
  - **Full-Water Landing Risk:** Approach at `1.3 Vs = 11.68 m/s` (sink `1.45 m/s`) carries **`119.1 J` kinetic energy** — **`5.37×` higher than an empty landing (`7.66 m/s`, `22.2 J`)**. The pilot must execute a shallow flare onto grass/level runway; full-water nose-in / belly-impact load paths must pass structural verification before loaded flight.

![Rev C Wing Comparison Trade Study, Stall Sensitivity & Release Run](fig_revc/revc_wing_trade_and_mission.png)

---

## 10. Reproducibility & Pre-Flight Sign-Off Gates

### Reproduce All Results & Figures
```sh
/Applications/FreeCAD.app/Contents/Resources/bin/python analysis/freecad_flight/revc_flight.py \
  --avl /tmp/nacavl/AVL3.52rel09032025/bin/avl
```
(Also runs identically under `uv run --with numpy --with scipy --with matplotlib python analysis/freecad_flight/revc_flight.py --avl ...`.)

### Mandatory Physical Sign-Off Gates Before Flight Approval
1. **Weigh & Balance:** Weigh complete airframe, reservoir, prop (`APC 9×6E` vs `GemFan 9×6`), and battery; confirm actual dry `X_CG` within `±2 mm` of `77.6 mm` (add small nose ballast at `X = -155 mm` at `3.22 g/mm` if aft of `79.0 mm`, ensuring `75–85%` fill CG stays `≤ 80.5 mm` and `Fluid SM ≥ 10%`).
2. **Static Propulsion & BEC Bench Test:** Measure static thrust, current, bus voltage, and BEC rail voltage on a freshly charged 3S `1000 mAh` pack with all 5 MG90S servos cycling simultaneously; verify `T/W ≤ 1.37` (Bengaluru) / `≤ 1.50` (Chennai) and BEC droop `≤ 0.2 V`.
3. **Wet Reservoir Bench Verification:** Verify leak-free seal at `10 g` equivalent head, and confirm timed drain (`< 15 s`) and residual (`< 10 g`) at `-3°, 0°, +3°` pitch attitudes.
4. **Prop-Off Radio, Throws & Failsafe:** Verify control directions, `±15°` aileron / `±20°` elevator / `±25°` rudder throws, release servo latch travel, range check, and receiver failsafe (motor OFF + release LOCKED).
5. **Progressive Flight Test Envelope:** Empty trim & stall verification → `250 g` → `500 g` → `996 g` full-load retention (pre-spooled launch into wind) → live release run (`14 → 11 m/s` deceleration) at an authorized field with `≥ 160 m` clear drop corridor.
