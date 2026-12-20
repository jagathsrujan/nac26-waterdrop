# Rev C Bill of Materials (BOM) & Reconciled Mass Ledger — 20 December 2026

Single source of truth: [`aircraft/config_revc.json`](../aircraft/config_revc.json), [`aircraft/freecad/out/Airframe.json`](../aircraft/freecad/out/Airframe.json), [`aircraft/freecad/out/Payload.json`](../aircraft/freecad/out/Payload.json), and [`aircraft/freecad/out/balance.json`](../aircraft/freecad/out/balance.json).

> **Important:** All masses below are reconciled analytical/catalogue estimates until each part is weighed on a 0.1 g scale. **Every on-board item is counted exactly once** (legacy double-counts of CA hinges, tail steel rod ends, and overlapping lamination glue have been removed; previously missing wiring, rubber bands, rub plates, motor screws/wedge, battery strap, foam tape, and door kick spring are explicitly included). Ground-only equipment is listed separately.

---

## 1. Reconciled Mass Summary (Rev C vs Rev B)

| Mass Group | Rev B FreeCAD (g) | Rev C Reconciled (g) | Delta (g) | Notes |
|---|---:|---:|---:|---|
| Pod (wood + PETG + EVA pad + reconciled glue/film/hw) | 139.8 *(legacy)* | **158.93** | — | Includes 3-ply birch FS (`+6.5 g`), `FS-PAD`, birch `S1B/S2B`, monolithic `NOSE-RING` & `SERVO-MOUNT`, motor screws/wedge (`3.2 g`), battery strap (`2.5 g`), servo screws (`1.5 g`), foam tape (`1.8 g`) |
| Wing + Ailerons (wood + carbon + PETG + film/glue/bands/rub plates) | 196.7 *(legacy)* | **201.69** | — | Includes `8×#64` rubber bands (`7.2 g`), PETG rub plates (`1.6 g`), film (`29.2 g`), glue (`8.0 g`); double-counted CA hinges removed |
| Tail + Elevator + Rudder (wood + booms + monolithic PETG `TAILBLOCK` + film/glue) | 81.4 *(legacy)* | **81.85** | — | Includes monolithic `TAILBLOCK` (`13.46 g`), film (`4.85 g`), glue (`1.65 g`); double-counted steel rod ends removed |
| Electronics & Wiring (motor, collet, 9×6E prop, ESC, 3S 1000, RX, 5×MG90S, wiring) | 247.1 *(0 g wiring)* | **266.10** | +19.0 | Adds `18.0 g` reconciled wiring/extensions/XT60/bullets + `1.0 g` 9×6E prop estimate (`15.0 g`) |
| **Airframe Dry Subtotal** | **665.39** | **708.59** | **+43.20** | **377 valid single solids** (`CG X = 76.96 mm, Y = +1.08 mm, Z = -41.64 mm`) |
| Removable Reservoir — **Main Round (pin + flag OUT)** | 41.36 | **40.76** | −0.60 | 21 flight solids (`40.56 g`) + `0.20 g` kick spring; `P10-SAFETY` (`2.03 g`) & `P10-FLAG` (`0.50 g`) removed before launch |
| Removable Reservoir — **Qualifier (pin + flag IN)** | 42.08 | **43.29** | +1.21 | Adds external `P10-SAFETY` (`2.03 g`) + `P10-FLAG` (`0.50 g`) retained in Qualifier |
| **Empty Aircraft — Main Round (Pin OUT)** | **706.75** | **749.35** | **+42.60** | **CG `(77.64, +1.05, −43.14) mm`** |
| **Empty Aircraft — Qualifier (Pin IN)** | **707.47** | **751.88** | **+44.41** | **CG `(77.56, +0.90, −43.37) mm`** |
| Water Payload (1,000 mL at 28–30 °C) | 996.00 | **996.00** | 0.00 | Cavity `1,011.79 mL` (`11.79 mL` spare ullage), CG `(79.98, 0.00, −60.44) mm` |
| **Full Loaded Aircraft — Main / Qualifier** | **1,702.75 / 1,703.47** | **1,745.35 / 1,747.88** | **+42.6 / +44.4** | **Full CG X = `78.98 / 78.94 mm`** (≤ 80 mm target met) |

---

## 2. Bought Electronics, Propulsion & Radio (On-Board + Recommended Spares)

| Item | Model / Specification | Flight Qty | Unit Mass (g) | Flight Mass (g) | Recommended Spares | Notes |
|---|---|---:|---:|---:|---:|---|
| Brushless Motor | DYS D2830-11 1000 KV, 210 W, Ø3.175 mm shaft | 1 | 52.0 | 52.0 | 1 | Mount on `FW` with 4× M3×8 + `MOTOR-WEDGE-2DEG` |
| Prop Adapter | A2212 collet type, Ø3.17 mm | 1 | 5.0 | 5.0 | 2 | Verify tight grip before static thrust test |
| Propeller | **APC 9 × 6E** (or GemFan 9 × 6) fixed plastic | 1 | 15.0 *(est.)* | 15.0 | 4 | **Rev C / M5-2** (NO 10×5!); non-metal, ≤13 in |
| ESC | Hobbywing Skywalker 40A V2 (5 V / 5 A SBEC) | 1 | 36.0 | 36.0 | 1 | Program brake **ON** for belly landings |
| Flight Battery | Pro-Range 3S 1000 mAh 30C LiPo, XT60 (`75×34×17 mm`) | 1 | 85.0 | 85.0 | 2 | Slides on raised tray `Z=-76 mm`, `X=-126..-106 mm` |
| Receiver | **FlySky FS-iA6B** 6-ch PWM (`47.0×26.2×15.0 mm`) | 1 | 14.9 | 14.9 | 1 | Receiver mode only; failsafe Ch3=0%, Ch5=LOCK |
| Servos | **MG90S** metal gear (2× Ail, 1× Elev, 1× Rud, 1× Release) | 5 | 13.4 | 67.0 | 2 | Peak 5× stall `3.79 A ≤ 5.0 A` SBEC |
| Power Wiring | XT60 male + 3× 3.5 mm bullets + 16 AWG + heat-shrink | 1 set | 6.0 *(est.)* | 6.0 | 1 set | Strain-relieved at ESC & battery lead |
| Wing Servo Extensions | 30 cm, 22 AWG JR/Futaba leads + locking clips | 2 | 4.0 *(est.)* | 8.0 | 2 | Through rib-110 wire hole & bottom exit |
| Tail/Release Lead Routing | 22 AWG trim/sleeving + micro zip-ties | 1 set | 4.0 *(est.)* | 4.0 | 1 set | Keep completely clear of bottle extraction path |

---

## 3. Wood, Carbon, Metals, Seals & Consumables (Strict Single-Stock Rule)

| Category | Specification | Qty (Flight) | Spares / Order Qty | Notes |
|---|---|---:|---:|---|
| Balsa Sheet (Laser) | **1.5 mm local medium balsa**, `100 × 300 mm` | 44 sheets | 55 sheets (+25%) | **Weigh every sheet; reserve `≥ 0.12 g/cm³` for spars/webs/floor** |
| Birch Ply Sheet (Laser) | **1.5 mm birch aircraft ply**, `300 × 300 mm` | 1 sheet | 2 sheets | Contains `FS-1/2/3`, all 8 `S1B/S2B` bridges, `FLAPSTOP`, `PAD-S1/S2`, `FW`, `HORN-E/R` |
| Strip / Sheet Stock | `1.5 mm` balsa strip/sheeting (LE, DBOX, caps, longerons, keels) | per `cut_list_revc.md` | +30% | See `shop_revc/laser/cut_list_revc.md` |
| Carbon Spar Caps | Pultruded `0.5 × 3.0 mm` (or `0.5 × 6.0 mm`) UD carbon strip | 4 × 990 mm | +2 strips | Bond to balsa spar caps with slow epoxy |
| Twin Carbon Booms | Pultruded `Ø10.0 OD / Ø8.0 ID` carbon tube | 2 × 490 mm | 2 × 500 mm | Bond into `BH`/`TR1`/`TR2`/`EF` & `TAILBLOCK` with 30-min epoxy |
| Front Wing Stubs | `Ø4.0 mm` carbon rod (`22 mm` each) | 2 × 22 mm | 1 × 150 mm | Through `SD-R/L` 3 mm birch doublers |
| Rear Wing Dowel | `Ø5.0 mm` birch dowel (`88 mm`, `Y = ±44 mm`) | 1 × 88 mm | 1 × 200 mm | `10.4 mm` band overhang each side |
| Tail Pushrods | `Ø2.0 mm` carbon rod (`~520 mm` × 2) | 2 | 2 spare | Joined to Ø1.2 mm steel Z-bends w/ heat-shrink + CA |
| Piano Wire (Linkages) | `Ø1.2 mm` (ailerons + tail ends), `Ø1.0 mm` (`LINK-ROD`), `Ø1.5 mm` (`JOINER`), `Ø2.0 mm` (`P9-LATCH`, `P10-SAFETY`), `Ø1.5 mm` (`P8-HINGE`) | 1 set | +1 m each | Free-pivoting `Ø1.0 mm` `LINK-ROD` (NO rigid `LINK-SNAP`!) |
| Reservoir Bottle | 1 L Bisleri PET bottle (measure real profile before build!) | 1 | 3 | Verify neck ID ≥ 21.0 mm (`P2` circumscribing Ø = `20.50 mm`) |
| Door Gasket (`P7-EVA`) | **3.0 mm closed-cell EVA / silicone sponge** (Evazote EV45/EV30 equiv.), Ø32 mm | 1 | 6 | Compresses `0.90 mm` to `2.10 mm` gap; test coupon curve! |
| Front-Stop Pad (`FS-PAD`) | `1.5 mm` closed-cell EVA foam ring (`r = 25..42 mm`) | 1 | 3 | Cushions bottle base against `FS-3` |
| Outer & Cap Gaskets (`P3`, `P11b`, `P11e`) | `1.0 mm` soft silicone rubber sheet (Shore 30A–40A) | 1 set | 3 sets | Punched cleanly; verify zero nicking |
| Umbrella Diaphragm (`P11f`) | **`0.25 mm` Shore 20A–30A silicone sheet**, Ø11.4 mm + Ø1.4 mm stem | 1 | 6 | **DO NOT use 0.8 mm sheet!** Must crack `< 15 Pa` |
| Door Kick Spring | Small torsion spring (`~2 N·mm`, `0.20 g`) on `P8-HINGE` | 1 | 3 | Initiates opening past dead-center |
| Velcro Straps (`P13` + Battery) | `20 mm` hook-and-loop strap (`P13-STRAP-1/2` + battery) | 1.2 m | 2 m | Threads cleanly through `22 × 4 mm` birch bridges |
| Wing Retention & Fasteners | `8× #64` rubber bands; `4× M3×8` + washers; `10× M2` screws; `8× Ø6×2` N52 magnets; `17×` CA hinges (`20 mm`) | 1 set | 2× spares | Verify band tension before every flight |
| Adhesives & Covering | 30-min epoxy (Araldite Standard), 5-min epoxy, thin/med CA, PVA wood glue, covering film (`~1.0 m²` incl. waste) | 1 set | — | **30-min epoxy mandatory** on `FS` 3-sided perimeter, `S1B/S2B`, booms, spars |

---

## 4. 3D-Printed Parts (`shop_revc/print/` — Exported Directly from Native Rev C Solids)

| Bucket | Material | Parts Included | Flight Mass (g) | Notes |
|---|---|---|---:|---|
| Airframe (`shop_revc/print/airframe/`) | **PETG** | `NOSE-RING` (1 solid), `SERVO-MOUNT` (1 solid), `TAILBLOCK` (1 solid), `SERVO-FRAME-R/L`, `SERVO-HATCH-R/L`, `AIL-HORN-R/L`, `RUB-PLATE-LE/TE`, `MOTOR-WEDGE-2DEG` | ~32.5 | Print 1 spare set of `AIL-HORN`, `SERVO-MOUNT`, `NOSE-RING` |
| Reservoir (`shop_revc/print/reservoir/`) | **PETG** | `P2-INNER-FLANGE` (Ø15 R2), `P4-BASE-PLATE` (raised lip), `P5-NUT`, `P6-FLAP` (raised tab boss), `P11a-FILL-FLANGE`, `P11c-FILL-NUT`, `P11d-FILL-CAP` (6×Ø2.3), `P14-SERVO-ARM`, `P7s-SHIM-02` (`0.2 mm`), `P7s-SHIM-04` (`0.4 mm`) | ~14.7 | Print 2 complete spare sets for bench wet tests & competition spares |

---

## 5. Ground-Only Equipment (Excluded from Main-Round Flight Mass)

| Item | File / Spec | Purpose |
|---|---|---|
| `P10-SAFETY` + `P10-FLAG` (`2.53 g`) | `Payload.FCStd` | Ground handling safety & **Qualifier round** retention; **REMOVED before Main-Round launch** |
| `P15-FILL-FUNNEL` (PLA/PETG) | `shop_revc/print/reservoir/P15-FILL-FUNNEL.stl` | Ground fill funnel (`Ø9.0 mm` spout into `Ø11.8 mm` bore w/ `1.4 mm` bleed annulus) |
| Assembly Jigs & Jig Base (PLA) | `shop_revc/print/jigs/*.stl` | `JB-A..D2`, `J1a/b`, `J2`, `J3`, `J4a/b`, `J5a/b`, `TJ1`, `TJ2`, `WC1..5`, `PIN-6x11` |
| Transmitter & Ground Support | FlySky FS-i6, 3S balance charger, 0.1 g digital scale, calipers, manometer/tray for wet test | Competition ground operations |
