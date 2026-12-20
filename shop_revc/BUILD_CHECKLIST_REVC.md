# Rev C Exploded Assembly Order, Hand Operations & Verification Checklist

**Revision:** Rev C (20 December 2026) · **Active Shop Files:** [`shop_revc/`](.) (**DO NOT** mix files from archival `build-kit/` or legacy `aircraft/print_extra/`).

> Every stage ends with an explicit **STOP / HOLD CRITERIA** gate. Do not advance if a gate fails. Log actual measurements in [`BUILD_LOG.csv`](../BUILD_LOG.csv). **No physical test has been executed yet.**

---

## Stage 0 — Prototype Now: Incoming Stock, Bottle Measure & Kerf Coupons (`APPROVED NOW`)
- [ ] **Weigh incoming balsa & birch stock:** Weigh every `1.5 mm × 100 × 300 mm` balsa sheet (`45 cm³`). Calculate `ρ = mass_g / 45`. Reserve sheets with **`ρ ≥ 0.12 g/cm³` (`≥ 5.4 g/sheet`)** for wing spar caps, shear webs, and pod floor (`FL-M1..M3`); use lighter sheets (`0.10–0.12`) only for non-critical ribs/hatch.
- [ ] **Measure actual 1 L Bisleri bottle & hardware:** Record exact bottle cylinder OD, straight-cylinder length, punt depth, neck ID (must be `≥ 20.6 mm` to pass `P2-INNER-FLANGE` Ø20.50 mm circumscribing circle), and weighed mass of every bought component in `aircraft/FIXED_MASSES.md`.
- [ ] **Cut kerf coupons FIRST:** Cut [`shop_revc/laser/kerf_coupons/kerf_coupon_balsa_1.5mm.dxf`](laser/kerf_coupons/kerf_coupon_balsa_1.5mm.dxf) and [`kerf_coupon_birch_1.5mm.dxf`](laser/kerf_coupons/kerf_coupon_birch_1.5mm.dxf). Measure the `100.0 × 20.0 mm` scale bar with calipers (require `±0.2 mm`), test `K00..K20` slots for firm push fit without crushing, and weigh a `30 × 30 mm` laminated glue coupon.
- **STOP CRITERIA:** Scale error `> 0.3 mm`; bottle neck ID `< 20.6 mm`; balsa sheets below `0.10 g/cm³`; or excessive charring/loose slots.

---

## Stage 1 — Reservoir First-Article Bench Qualification (`APPROVED NOW`, Parallel Track A)
- [ ] Print PETG reservoir parts from [`shop_revc/print/reservoir/`](print/reservoir/) (`P2`, `P4`, `P5`, `P6`, `P11a/c/d`, `P14`, `P7s-SHIM-02/04`) + PLA/PETG `P15-FILL-FUNNEL`.
- [ ] Verify with calipers: `P11d-FILL-CAP` has **`6 × Ø2.3 mm`** clear vents (NOT Ø1.5 mm!), `P2-INNER-FLANGE` has **`Ø15.0 mm` bore + smooth `R2.0 mm` bellmouth** and clears `P4` shelf by `≥ 0.20 mm`.
- [ ] Punch `P7-EVA` (`Ø32 mm` from `3.0 mm` closed-cell EVA/silicone foam), `P3`/`P11b`/`P11e` (`1.0 mm` silicone), and `P11f-UMBRELLA` (**`Ø11.4 × 0.25 mm` Shore 20A–30A silicone** — DO NOT use 0.8 mm!).
- [ ] Bend `P9-LATCH` (`Ø2.0 mm` steel), external `P10-SAFETY` (`Ø2.0 mm` steel with ring outside `Y = -55 mm` + RBF flag), and free-pivoting `Ø1.0 mm` `LINK-ROD` per `DWG-03`.
- [ ] Execute **Wet Tests `WT-1`–`WT-8`** per [`aircraft/freecad/PAYLOAD.md`](../aircraft/freecad/PAYLOAD.md) on a bench rig with motor disconnected:
  - `WT-1`: Measure 1,000 mL fill capacity & dry exterior.
  - `WT-2`: 5-min static hold + `±30°` pitch/roll tilt on dry paper (`0` visible drops).
  - `WT-3`: 10 kPa (1 m water column) hydrostatic proof seal test (fit `P7s-SHIM-02` or `04` if needed).
  - `WT-4`: Umbrella cracking pressure (`≤ 25 Pa` target, `< 50 Pa` max).
  - `WT-5`: 3× consecutive timed drains EACH at `-3°`, `0°`, `+3°` pitch (`≤ 15.0 s` and `< 10.0 g` residual on EVERY run!).
  - `WT-6`: Unlatch repeatability under loaded `4.8 V` BEC while cycling 4 other servos.
  - `WT-7/8`: Power-loss retention (failsafe) and dry-hand reset/weighing cycle.
- **STOP CRITERIA:** ANY visible drop in `WT-2`/`WT-3`, drain `> 15.0 s`, residual `≥ 10.0 g`, umbrella glugging, or servo bind/hesitation.

---

## Stage 2 — Sacrificial Witness Structural Proof Tests (`APPROVED NOW`, Parallel Track B)
- [ ] **`PT-1` (Front Stop 10 g Ultimate = `152.9 N`):** Cut & laminate a sacrificial `3 × 1.5 mm` crossed birch `FS-1/2/3` (`0°/90°/0°`, `22 mm` spokes, `R3` fillets) with `1.45 mm` EVA `FS-PAD`, bonded with **30-min epoxy around 100% of the 3 glued sides + through-tabs** into a short stub box (top edge FREE). Load smoothly to `152.9 N` via a 1 L bottle base. Require: zero cracks, zero delamination, permanent set `< 0.3 mm`.
- [ ] **`PT-2` (Rear Floor `PAD-S2` 10 g Belly = `75 N`):** Press `S2` saddle foot on `PAD-S2` (birch 1.5 mm) over `FL-M3` balsa (`ρ ≥ 0.12`) supported on skid/keels to `75 N`. Require residual indentation `< 0.25 mm` (widen `PAD-S2` from `15` to `24 mm` if soft balsa crushes).
- **STOP CRITERIA:** Cracking, bond peel, or indentation `> 0.25 mm` blocks full airframe cutting.

---

## Stage 3 — Pod Fabrication on Printed Jig Base (`CONDITIONAL HOLD` until Stages 0–2 pass)
- [ ] Print PLA jigs from [`shop_revc/print/jigs/`](print/jigs/) (`JB-A..D2`, `J1a/b`, `J2`, `J3`, `J4a/b`, `J5a/b`, `PIN-6x11`).
- [ ] Laser-cut approved [`shop_revc/laser/`](laser/) sheets (`44` balsa + `1` birch = `227` parts). Inspect `FS-1/2/3` (`22 mm` spokes + `R3` fillets), solid side panels (zero hexes), symmetric `BH`/`EF` tabs, and birch `S1BR/L`/`S2BR/L` (`22 × 4 mm` slots).
- [ ] Print PETG `NOSE-RING`, `SERVO-MOUNT`, `MOTOR-WEDGE-2DEG`.
- [ ] Laminate solid crossed pod sides (`RO/RI`, `LO/LI`), grip birch doublers, `3 × 1.5 mm` `FS-1/2/3`, `4 × 1.5 mm` `BH`, `3 × 1.5 mm` `EF`, and `2 × 1.5 mm` birch `S1B`/`S2B` flat under weights.
- [ ] Assemble pod on jig base: **30-min epoxy** on `FS` 3-sided perimeter + tabs, `S1B`/`S2B` floor mortises, `FW` into `NOSE-RING`, `PAD-S1/S2`, `Keel-L/R`, and `SERVO-MOUNT` backing plate onto `RO-MP`.
- [ ] Glue laminated `S1` & `S2` saddles (`S2` at `X = 145.3..157.3 mm` on straight cylinder) over cling-wrapped bottle.
- [ ] **After lifting pod off jig base:** Glue `1.5 mm` birch `FLAPSTOP` onto the **OUTER UNDERSIDE of `FL-M3`** (`X = 115.0..119.8 mm`, `Y = ±20 mm`, flush with `SK3` bottom at `Z = -118.5 mm` and `0.2 mm` clear of `SK3`). Verify door stops cleanly on birch at `152°`!
- [ ] Sand wing seat using `J5a/b` gauges and glue `1.0 mm` wing-seat foam tape.

---

## Stage 4 — Wing Fabrication on Cradles (Parallel with Stage 3)
- [ ] Screw PLA cradles `WC1..WC5` to a flat 1 m building board.
- [ ] Bond `0.5 mm` carbon spar caps to `3.0 mm` balsa caps with slow epoxy; assemble ribs (`W-C`, `W-55..492`), vertical-grain shear webs (`WEB-F`, `WEB-R`), false spar, D-box sheeting, and servo bays (`SERVO-FRAME-R/L`, `SERVO-HATCH-R/L`, `30 cm` leads pre-routed!).
- [ ] Check symmetry, zero unintended twist, and exact span **`990 ± 2 mm` (strictly `≤ 1,000 mm`)**.
- [ ] Glue `RUB-PLATE-LE/TE` and non-destructive `4.0 g` limit wing proof (`PT-3`: sandbag/distributed load to `34.3 N`/half-wing, verify linear recovery).

---

## Stage 5 — Booms, Tail & Hand Operations
- [ ] Pin `J4a`/`J4b` boom cradles to jig base. Dry-fit `Ø10/8` carbon booms through `BH`, `TR1`, `TR2`, `EF`, and monolithic PETG `TAILBLOCK` (`30-min epoxy`, zero twist, verify equal wing-tip-to-tail diagonals `≤ 2 mm`).
- [ ] Assemble `FIN` and `STAB-R/L` using `TJ1`/`TJ2` alignment jigs.
- [ ] **Mandatory Hand Operations (not laser-cut):**
  1. Cut `0.8 mm` CA-hinge slits centered on the `STAB`/`ELEV`, `FIN`/`RUDDER`, and `AIL-LE` lamination seams.
  2. Sand **`35°` V-bevels** on `ELEV-R/L` and `RUDDER` leading edges (`0.90 mm` hinge gap) — verify bind-free `±20°` elevator and `±25°` rudder throws!
  3. Install `HORN-E`/`HORN-R`/`AIL-HORN-R/L` and offset tail pushrod Z-bends (`1.55 mm` outboard/under horn) through angled tail-cone slots.
- [ ] Cover with iron-on film (check warps after shrinking!), install CA hinges (petroleum jelly on hinge pivot), and glue `DOWEL` (`Y = ±44 mm`) & `STUB-R/L`.

---

## Stage 6 — Electronics, Weighing, Balance & Ground Checks (`HOLD` until Stage 5 passes)
- [ ] Install `DYS D2830`, `MOTOR-WEDGE-2DEG`, `Skywalker 40A`, `FS-iA6B`, `5× MG90S`, battery tray Velcro + foam stop, and qualified reservoir.
- [ ] **Weigh complete aircraft:** Record Empty (Main pin OUT, Qualifier pin IN) and Full (`+996 g`) masses.
- [ ] **Measure 3D CG:** Verify empty, 75%, 50%, and full CG `X ≤ 80.0 mm` (slide battery `-126..-106 mm`; add nose trim ballast only if measured CG exceeds `80.0 mm`, `3.2 g` at `X = -155 mm` shifts CG `-1.0 mm`).
- [ ] **PROP OFF radio & failsafe test:** Directions, neutral, measured throws (`±15° / ±20° / ±25°`), simultaneous 5-servo sweep (zero brownout), range check, failsafe (`CH3 = 0%`, `CH5 = LOCK`), and installed leak + 3× dry-bay release check with electronics protected.
- [ ] **Restrained Static Thrust Test (`9 × 6E`, fresh 3S pack):** Record thrust (gf), peak current (`≤ 16.8 A`), voltage, motor/ESC temp. Compute `T/W = thrust_gf / measured_empty_g`. Require `T/W ≤ 1.50` (venue) / `≤ 1.37` (Bengaluru screen).
- **STOP CRITERIA:** Any CG `> 80.0 mm`, `T/W > 1.50`, radio/failsafe glitch, BEC brownout, servo bind, or water drip blocks flight.

---

## Stage 7 — Pilot-Supervised Flight Test Progression (`HOLD` until Stage 6 passes)
- [ ] Authorized flying field, calm wind (`< 4 m/s` for maiden), experienced RC pilot sign-off, abort plan.
- [ ] **Flight 1 (Empty, dry reservoir installed):** Pre-spooled launch, check pitch/roll trim, spiral behavior (verify high-wing stability vs drift), slow-flight stall check at altitude, land & inspect.
- [ ] **Flight 2 (50% water = `500 mL`, pin IN):** Verify slosh/handling, pre-spooled launch, land & inspect.
- [ ] **Flight 3 (Qualifier rehearsal — 1,000 mL, pin IN):** Pre-spooled level/`+3°` launch into wind, `≥ 45 s` flight, full-water landing at `11.5–12.0 m/s`, post-landing zero-leak & `FS`/`S2` inspection.
- [ ] **Flight 4 (Main-Round rehearsal — 1,000 mL, pin OUT):** Pre-spooled launch, `≥ 30 s` loaded flight, initiate CH5 drop over marked zone while decelerating **`14 → 11 m/s`** (`~143 m` span, `~2 g` residual), keep empty cruise **`≤ 11 m/s`** in gusts, land `≤ 180 s`, weigh removed reservoir.
- **STOP CRITERIA:** Any structural crack, loose joint, leak, inadequate launch climb, uncommanded roll/spiral divergence, or radio glitch grounds aircraft immediately until root cause is resolved and re-verified.
