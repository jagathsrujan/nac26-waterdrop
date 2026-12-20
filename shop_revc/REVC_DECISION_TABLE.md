# Rev C Engineering Scorecard & Dated Release Decision Table

**Date:** 20 December 2026 · **Competition:** Boeing NAC 2026–27 Zonal Round, IIT Madras (3–4 January 2027) · **Branch:** `abstract-v1` (private)

---

## 1. Dated Release Decision Table (20 December 2026)

| Gate / Activity | Decision | Scope Covered | Blocking Evidence Required to Clear Hold |
|---|---|---|---|
| **1. Prototype & First-Article Fabrication** | **APPROVED NOW** | Kerf coupons (`shop_revc/laser/kerf_coupons/`), PETG reservoir test article (`shop_revc/print/reservoir/`), sacrificial witness coupons `PT-1` (`FS` stub) & `PT-2` (`PAD-S2` floor) | None — safe to start immediately on 21 Dec |
| **2. Full Airframe Laser Cutting & Pod Closure** | **CONDITIONAL HOLD** | 44 balsa + 1 birch sheets (`shop_revc/laser/`) & airframe PETG prints (`shop_revc/print/airframe/`) | Pass Stage 0 (caliper kerf fit + real bottle neck `≥ 20.6 mm` + balsa density `≥ 0.12 g/cm³`), Stage 1 (`WT-1..WT-6` zero leak & `≤ 15 s` / `< 10 g`), and Stage 2 (`PT-1` `152.9 N` & `PT-2` `75 N`) |
| **3. Powered Ground Testing** | **HOLD** | Restrained `9 × 6E` static thrust test, full-power thermal & BEC load check | Complete airframe build, measured empty/full mass & CG `≤ 80.0 mm`, prop-off radio/directions/throws/failsafe sign-off |
| **4. Flight Operations (Empty -> Partial -> Full -> Drop)** | **HOLD** | Progressive pilot-supervised test flights at authorized site | Clear Gate 3 (`T/W ≤ 1.50` venue / `≤ 1.37` Blr, zero leaks, zero structural play), pilot approval of pre-spooled launch SOP & `11 m/s` empty gust speed cap |

---

## 2. Rev B → Rev C Complete Engineering Scorecard

| Item / Parameter | Rev B Baseline | Rev C Redesign | Requirement | Units | Evidence Path | Uncertainty / Estimate Label | Verdict |
|---|---|---|---|---|---|---|---|
| **Neutral airframe overlaps** | `12` pairs (`0.537 mm³` max) | **`0`** pairs (1,465 tested) | `0` | pairs | `aircraft/freecad/out/Airframe_check.json` | Exact OCCT geometry | **PASS** |
| **Airframe–Payload overlaps** | `0` pairs | **`0`** pairs (119 tested) | `0` | pairs | `aircraft/freecad/out/Aircraft_check.json` | Exact OCCT geometry | **PASS** |
| **Disconnected multi-solid parts** | `2` (`NOSE-RING`, `SERVO-MOUNT`) + 5-pc tangent `TAILBLOCK` | **`0`** (all 401 parts = 1 solid each) | `0` | parts | `aircraft/freecad/out/Airframe_solids.json` | Exact OCCT geometry | **PASS** |
| **`BH` / `EF` left-side tabs** | **Missing (asymmetric!)** | **Restored (`0.000 mm` asym)** | Symmetric | mm | `shop_revc/SHOP_AUDIT.json` | Exact OCCT + Shapely DXF | **PASS** |
| **Control throw sweeps** | Tail bound at `±20°`; no simultaneous check | **`0` hits** (`±15°/±20°/±25°` + 8 simultaneous + pushrods) | Bind-free | deg | `aircraft/freecad/out/sweep.json` | Rigid CAD + hand bevels req. | **PASS** |
| **Airframe STEP OCCT check** | Compound fail | **377/377 STEP solids PASS** | Valid | solids | `aircraft/freecad/out/Airframe_solids.json` | Native `.FCStd` authoritative for STL | **PASS** |
| **Outlet gasket squeeze (nom)** | **`0.000 mm` (FAIL)** | **`0.90 mm` CAD (`0.80 mm` as-built; `30%` on 3.0 mm EVA)** | Positive seal | mm | `analysis/release/revc_release_results.json` | Foam curve ISO 7214 est.; verify coupon | **PASS (Design)** |
| **Outlet 10 g seal contact pressure** | `8.64 kPa` (1.02× 10 g; fails 15 g) | **`41.4 kPa` EV45 nom (`4.86×` 10 g, `3.24×` 15 g)** | `> 12.8 kPa` | kPa | `analysis/release/revc_release_results.json` | `P7s` 0.2/0.4 shims cover WC tol | **PASS (Design)** |
| **Umbrella vent crack / overlap** | `240–960 Pa` (glugs!) / `0.25 mm` | **`7.4–11.5 Pa` (`< 20 Pa` full lift) / `1.05 mm`** | `< 50 Pa` | Pa / mm | `analysis/release/revc_release_results.json` | Roark plate est.; verify `WT-4` | **PASS (Design)** |
| **Drain time (`0.8 g` level + latency)** | **`16.18 s` (FAIL, excl. latency)** | **`12.77 s` (`Cd 0.80`) / `13.29 s` (`0.75`) / `14.60 s` (`0.65`)** | `≤ 15.0` | s | `analysis/release/revc_release_results.json` | `Cd` est. `0.65–0.80`; verify `WT-5` | **PASS (Design)** |
| **Residual water (`-3° / 0° / +3°`, w/ film)** | `9.82 / 3.98 / 6.57 g` | **`7.49 / 1.94 / 4.83 g`** (`[-3.75°, +5.5°] < 10 g`) | `< 10.0` | g | `analysis/release/revc_release_results.json` | `1.19 g` film est.; verify `WT-5` | **PASS (Design)** |
| **Latch pin jamming index `J_max`** | `1.17–1.95` (self-lock jam!) | **`0.079–0.131`** (`7.6–12.7×` below jam) | `< 1.0` | — | `analysis/release/revc_release_results.json` | `μ = 0.3–0.5` est.; verify `WT-6` | **PASS (Design)** |
| **Door open contact** | Hit bare balsa `FL-M3` at `157°` | **Stops on underside birch `FLAPSTOP` at `152°`** | `≥ 150°`, no balsa | deg | `aircraft/freecad/out/installed.json` | Exact OCCT sweep | **PASS** |
| **Front Stop `FS` (10 g ult `152.9 N`, realistic 3-sided BC)** | `2-ply`: `FoS_L=1.17`, **`FoS_T=0.70` (FAIL)**, `δ=1.64 mm` | **`3-ply` `R3`+pad: `FoS_L=1.89`, `FoS_T=1.99`, `FoS_s=1.93`, `δ=0.42 mm`** | `FoS ≥ 1.0` | — | `analysis/structure/revc_cases/revc_fea_results.json` | 115k C3D10 `<0.001%` RF err; req. `PT-1` | **PASS (FEA)** |
| **Wing D-box (`n = 6` ult `51.4 N`)** | Bare web `1.37` | **Cap `5.73`, balsa `2.62`, web `2.20`, buckle `2.54`** | `FoS ≥ 1.0` | — | `analysis/structure/revc_cases/revc_fea_results.json` | 59.6k C3D10 + exact hand match | **PASS (FEA)** |
| **Pod sides (grip `30 N` / solid `15 N`)** | Grip `1.87` / solid `1.17` | **Grip `2.64` / solid `1.55–1.81`** (compliant BC) | `FoS ≥ 1.0` | — | `analysis/structure/revc_cases/revc_fea_results.json` | Explicit veneer C3D10 | **PASS (FEA)** |
| **Rear saddle `S2` & strap bridges** | `S2` missed shoulder `1.4–7.1 mm`; balsa `18 mm` bridges | **`S2` on straight cyl (`FoS 9.69`); birch `22×4 mm` bridges (`FoS 3.22`)** | `FoS ≥ 1.0` | — | `analysis/structure/REVC_STRUCTURES.md` | Check `PAD-S2` crush in `PT-2` | **PASS (Design)** |
| **Reconciled empty / full mass** | `707.5 / 1703.5 g` (missing wiring/bands/hw) | **`749.4 / 1745.4 g`** (Main) / **`751.9 / 1747.9 g`** (Qual) | Single ledger | g | `aircraft/freecad/out/balance.json` | All estimates until weighed | **PASS (Ledger)** |
| **Level CG X (empty / full) & min Fluid SM** | `80.40 / 80.16 mm` (missed `≤80`); SM `10.75%` | **`77.64 / 78.98 mm`** (`80.34 mm` 75% peak); **min Fluid SM `11.97%`** | `X ≤ 80`, `SM ≥ 7%` | mm / % | `analysis/freecad_flight/revc_flight_results.json` | `11.33%` SM under `+25 g / +3 mm` | **PASS (Minor 75% peak)** |
| **Spiral eigenmode** | `ratio 0.23`, unverified | Clean `t_2 = 4.30 s`; **high-wing DATCOM stable `t_1/2 = 31.2 s` (Froude L1)** | Controllable | s | `analysis/freecad_flight/revc_flight_results.json` | Verify in Flight 1; `+2.5°` fallback | **CONDITIONAL PASS** |
| **Loaded stall (`ρ = 1.15` venue / `1.05` Blr)** | `8.83 / 9.24 m/s` (missed R6 at 1.05) | **`8.99 m/s` Chennai / `9.40 m/s` Blr** (`9.37 / 9.81` at rough `clmax=1.45`) | R6 `≤ 9.0` @ 1.05 | m/s | `analysis/freecad_flight/revc_flight_results.json` | **R6 at 1.05 formally flagged**; venue met at `1.58` | **FLAGGED (R6 @ 1.05)** |
| **Empty T/W (`9×6E` fresh)** | `1.175` / `1.109` | **`1.109` Chennai / `1.047` Blr** | `≤ 1.50` / `≤ 1.37` | — | `analysis/freecad_flight/revc_flight_results.json` | Model est.; measure on thrust stand | **PASS (Model)** |
| **Hand launch (`h0=1.8 m`)** | `7.3 m/s` ideal (zero delay) | **`7.82 m/s` pre-spooled** (`8.74 m/s` w/ `0.3s` ramp + `0.3s` delay) | Safe launch | m/s | `analysis/freecad_flight/revc_flight_results.json` | **Mandatory pre-spooled launch SOP** | **PASS w/ SOP** |
| **R7 `10 m/s` gust & V-n** | Unanalyzed (`5 m/s` only) | Loaded `14 m/s` safe (`+2.43 g`); **enforce `11 m/s` empty cap** (`+3.49/-2.65 g`) | `< +6/-3 g` ult | g | `analysis/freecad_flight/revc_flight_results.json` | **Mandatory `11 m/s` empty cap** | **PASS w/ SOP** |
| **Release run distance** | `~200–226 m` at `14 m/s` | **`143 m` (`14→11 m/s` decel)** / `108 m` in `3 m/s` headwind (`~2 g` res.) | Fit field | m | `analysis/freecad_flight/revc_flight_results.json` | Confirm IIT Madras field boundary | **PASS (Confirm field)** |

---

## 3. Missing Inputs Only the Team / Workshop Can Supply

1. **Official organizer confirmations:** Exact IIT Madras flying-field length/boundaries, whether T/W ballast (if ever needed) counts in empty weight (`Q4`), whether other UVCE teams enter (`Q5`, 2.5% uniqueness rule), water-fill procedure/funnel rules (`Q9`), and confirmation of Qualifier safety-pin handling.
2. **Physical measurements:** Actual 1 L Bisleri bottle OD, straight-body length, punt depth, and neck ID; weighed masses of all bought electronics/prop/stock sheets; actual EVA/silicone foam compression-deflection coupon measurement.
3. **Workshop & field schedule:** Confirmed laser-cutter slot, Bambu P1S print availability, pilot schedule, and authorized test-field access between 21 Dec 2026 and 1 Jan 2027.
