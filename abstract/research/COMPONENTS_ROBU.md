# Components, propulsion data and budget (Robu.in placeholders)

Research date: 1 Dec 2026. Prices are the listed prices incl. GST on the day. Stock is "today" (1 Dec 2026).
Robu.in is the main source. Where Robu does not stock an item, the shop is named (FlyingMachines.in, an Indian RC
hobby shop, or Amazon.in). Numbers marked **(est.)** are inferred, not read from a listing or a datasheet.
Machine-readable list: `components_robu.csv` (same folder).

---

## (a) Propulsion: DYS D2830 1000 KV on 3S

### Motor data

| Quantity | DYS D2830-11 1000 KV (original; spec on Robu) | DYS D2830-1000KV **EVO** (DYS test sheet) |
|---|---|---|
| Kv | 1000 rpm/V | 1000 rpm/V (test fit gives **938 rpm/V** effective, incl. ESC/lead drop (est.)) |
| Mass | **52 g** (DYS sheet, Robu, xyzhobby) | **69.4 g incl. 85 mm leads** |
| Rm | 127 mΩ (Robu listing) | 92.8 mΩ phase-to-phase |
| Io | 0.4 A @ 11.1 V (eCalc user data, ±10 %) | 0.86 A |
| Max current | ESC 30 A recommended; no figure given | 16.8 A (60 s) |
| Max power | 210 W | 196.6 W |
| Max pull | 890 g (prop not stated; DYS lists 2S 10x7 / 3S 8x4) | 953 g (3S, 10x5) |
| Build | 28 × 30 mm, Ø3.17 mm shaft, 7.4–15 V (2–4S) | 28 × 30 mm, 12N14P, Ø3 mm shaft, 3–4S |

Which version Robu ships is not stated. The Robu spec (127 mΩ, 210 W, 10x7/8x4) matches the original D2830-11.
**Weigh the motor on arrival**: 52 g vs 69 g changes the empty mass by 17 g.

### Measured static data, 100 % throttle, 3S (DYS D2830 EVO test sheet, 15 s run, 26 °C)

| Prop | Supply V (under load) | Current A | Power W | Thrust g | rpm | g/W | Source |
|---|---|---|---|---|---|---|---|
| 10x5 | 11.70 | 16.80 | 196.6 | **953** | 8199 | 4.8 | DYS EVO sheet [1] |
| APC 9x6 | 11.76 | 13.72 | 161.3 | **820** | 8765 | 5.1 | DYS EVO sheet [1] |
| APC 8x6 (4S, 16.0 V) | 15.91 | 17.79 | 283.0 | 930 | 11581 | 3.3 | DYS EVO sheet [1] (4S, for reference) |
| 10x6 (pitch from pitch speed) | 10.58 (3S 2200 pack) | 16.85 | 176–178 | 1055 | 8123 | 6.0 | eCalc printout, Turnigy D2830-11 1000 kV [2] (calculated, not measured) |

The partial-throttle rows (40–90 %) are on the same DYS sheet. At 10x5 they run from 356 g at 3.9 A up to 902 g at 14.9 A.
No measured 10x4.5, 10x4.7 or 9x5 data were found. RCGroups review threads are blocked to automated readers (HTTP 402).

### Prediction method for props without data
- The motor was calibrated from the two measured points: V = n/Kv + I·R, Kv_eff = 938 rpm/V, R_total = 0.176 Ω,
  Io = 0.86 A. Shaft power = (n/Kv)(I − Io).
- Static prop coefficients came from the measured points. 10x5: Cp = 0.0438, Ct = 0.102. 9x6: Cp = 0.0523, Ct = 0.117.
  ρ = 1.18 kg/m³.
- Other pitches were scaled at the same diameter with Cp ∝ (P/D)^1 and Ct ∝ (P/D)^0.5 (est.). Thrust ∝ Ct·ρ·n²·D⁴ and
  power ∝ Cp·ρ·n³·D⁵. Each prop was then matched to the motor curve (calculated in MATLAB).
- Uncertainty: ±10 % (est.). Check: the model gives about 950 g for 10x6, while eCalc gives 1055 g. Prop brand also
  changes Ct (HQProp/GemFan vs APC).

### Predicted static thrust and T/W at 700 g empty mass (rule: T/W ≤ 1.5 → T ≤ 1050 g)

| Prop | Bench 11.7 V (as tested) | Fresh 3S pack, 12.6 V OCV, 60 mΩ (est.) | Nominal 11.1 V | Current, fresh pack | T/W @ 700 g (fresh pack) | Lowest empty mass that still meets T/W ≤ 1.5 |
|---|---|---|---|---|---|---|
| 10x5 | 953 g (measured) | 940 g (est.) | 874 g (est.) | 16.6 A (est.) | **1.34** | 627 g (≈690 g with +10 % margin) |
| 10x4.7 | 946 g (est.) | 938 g (est.) | 868 g (est.) | 16.1 A (est.) | 1.34 | 625 g |
| 10x4.5 | 941 g (est.) | 936 g (est.) | 863 g (est.) | 15.7 A (est.) | 1.34 | 624 g |
| 9x6 | 820 g (measured) | 822 g (est.) | 743 g (est.) | 13.7 A (est.) | **1.17** | 548 g (≈600 g with +10 %) |
| 9x5 | 785 g (est.) | 804 g (est.) | 717 g (est.) | 12.4 A (est.) | 1.15 | 536 g |
| 9x4.7 | 775 g (est.) | 796 g (est.) | 707 g (est.) | 11.9 A (est.) | 1.14 | 531 g |

**Findings**
1. **10x5 meets the rule at 700 g, but the margin is thin.** The prediction is T/W ≈ 1.34–1.36. A strong, freshly
   charged pack (lower internal resistance than assumed) or a high-thrust prop brand could push it to about
   1000–1040 g (est.), i.e. T/W 1.43–1.49.
2. **Lower pitch at 10 in does not cut static thrust.** 10x4.5 or 10x4.7 gives only about 1 % less, because the motor
   spins faster. **Diameter is the lever.** A 9 in prop gives 13–15 % less thrust.
3. **9x6 or 9x5 keeps T/W ≤ 1.5 with ≥ 20 % margin**: T/W 1.15–1.17 at 700 g, and still compliant down to about
   550–600 g empty mass. That matters if the lighter set (c) is used. Loaded thrust/weight is then about
   820/1700 = 0.48, enough for a hand launch. 10x5 gives 0.55.
4. **Recommendation:** fly 10x5 only while empty mass ≥ about 700 g. **Use a 9x6 (APC-E type) once empty mass drops
   below about 690 g**, and always confirm with a thrust-stand reading using the competition pack fully charged. Cruise
   (about 21 W to the air, about 4–5 A (est.)) is far below either prop's capability.
5. ESC and pack currents (≤ 17 A) are fine for a 30–40 A ESC and a 1000 mAh 30C pack (30 A).
6. Before relying on it, ask the organisers whether a transmitter end-point or throttle limit is accepted at the
   static test.

Flight energy check (est.): 20 s at full power (16.6 A) plus 160 s cruise at about 4.1 A uses about 0.27 Ah. That is
27 % of 1000 mAh, 32 % of 850 mAh and 45 % of 600 mAh.

**Prop stock today:** HQProp 10x5 Thin Electric is **out of stock on Robu** (₹329 for 2; 28 g for 2, so 14 g each).
The HQProp 10x4.5/10x4.7/9x4.7 slow-flyer props and the Pro-Range 1050 and 9047 props are also out of stock on Robu.
The in-stock 10x5 is the **GemFan 1050 CCW (tractor) at FlyingMachines.in, ₹140 each**. No 9x6 or 9x5 tractor prop
was found in stock in India today. Order an APC 9x6E or GemFan 9x6 when one becomes available.

Sources: [1] DYS D2830 EVO test sheet, https://cdn.shopify.com/s/files/1/0076/7098/8859/files/D2830EVO.pdf ;
[1b] DYS D2830 original spec sheet, https://cdn.shopify.com/s/files/1/0076/7098/8859/files/D2830.pdf ;
[2] eCalc printout (Turnigy D2830-11 1000 kV), https://baronerosso.it/forum/attachments/aeromodellismo-alianti/368822d1534552650-motore-per-oly-650-turnigy-d2830-11-1000kv-ecalc-propcalc.pdf ;
Robu motor page, https://robu.in/product/dys-d2830-1000-kv-2-4s-brushless-motor/ ; xyzhobby, https://xyzhobby.com/?p=14304

---

## (b) Recommended baseline electronics set (current set kept; out-of-stock items flagged)

| Item | Product (shop) | Price ₹ | Mass g | Qty | Stock 1 Dec | Notes |
|---|---|---|---|---|---|---|
| Motor | DYS D2830 1000 KV 2-4S (Robu) | 1379 | 52 | 1 | In stock | Rm 127 mΩ, 210 W, 30 A ESC; weigh it (EVO = 69 g) |
| Prop | GemFan 1050 CCW knife-edge (FlyingMachines) | 140 | 14 (est.) | 2 | In stock | Substitute for the out-of-stock HQProp 10x5 (Robu ₹329/2) |
| Prop adapter | Collet adapter supplied with the motor (est.); FlyingMachines Al adapter 3.17 mm as a spare | — | 5 | 1 | In stock (FM) | DYS drawing shows collet + cone nut |
| ESC | Hobbywing Skywalker 40A V2 (Robu) | 1829 | 36 | 1 | In stock | SBEC 5 V/5 A switch-mode, 3–4S |
| LiPo | Pro-Range 3S 1000 mAh 30C XT60 (Robu) | 1049 | 85 | 2 | **Out of stock** | 75×34 mm, 30 A cont./60 A burst; no ≤1500 mAh 3S pack is in stock on Robu today |
| Servos | TowerPro MG90S "normal quality" (Robu) | 126 | 13 | 5 | In stock | 1.8/2.2 kg·cm @4.8/6.6 V, metal gear |
| Radio | FlySky FS-i6 + FS-iA6B (Robu) | 5749 | Rx 14.9 | 1 | In stock | AFHDS 2A, 6 ch PWM, failsafe set from the Tx, plain receiver mode |
| Servo extension | SafeConnect twisted 45 cm 22AWG JR (Robu) | 102 | 7 (est.) | 3 | In stock | 2 for the ailerons + 1 for release; other lengths out of stock |
| Battery connector | Amass XT60H male + female (Robu) | 31 + 33 | 3.5 per half (est.) | 3 pairs | In stock | |
| Motor bullets | Amass 3.5 mm male + female (Robu) | 22 + 18 | 1 (est.) | 3 pairs | In stock | |
| Heat-shrink | Pro-Range 12-size kit, 850 pcs (Robu) | 521 | — | 1 | In stock | |
| LiPo checker | 1S–8S voltage checker with buzzer (Robu) | 149 | 9 (est.) | 1 | In stock | |

**Flight set:** ₹7,504 (electronics, 2 packs) + ₹5,749 (radio) = **₹13,253**.
**On-board mass:** motor 52 + prop 14 + adapter 5 + ESC 36 + LiPo 85 + servos 65 + Rx 14.9 + wiring and connectors 20 (est.)
= **292 g** (309 g if the motor is the 69 g EVO).
Channels: CH1 aileron (Y-lead or Tx mix to CH6), CH2 elevator, CH3 throttle, CH4 rudder, CH5 release (switch).

---

## (c) Lighter "increased budget" set (short)

| Item | Swap to | Price ₹ (Δ) | Mass g (Δ) | Stock | Caveat |
|---|---|---|---|---|---|
| ESC | EMAX BLHeli 20A, BEC 5 V/2 A (Robu) | 749 (−1080) | 22 (−14) | In stock | Only with a 9 in prop (13.7 A). A 2 A BEC is marginal for 5 servos. Alternative: Skywalker 30A V2, 33 g, ₹1579 |
| LiPo | Pro-Range 3S 850 mAh 30C (Robu) | 1159 (+110) | 75 (−10) | Out of stock | 25.5 A cont. Orange 600 mAh 25C is 55 g (−30), ₹1069, out of stock, and only for the 9 in prop |
| Servos | FEETECH FS90MG metal gear (Robu) | 549 (+423 each) | 12.5 (−0.5 each) | In stock | 1.8 kg·cm @4.8 V. Emax ES08MD II, 1.6/2.0 kg·cm digital, ₹1499, about 12 g (Emax spec, est.) |
| Receiver | FlySky FS-iA6 (Robu) | 1736 (extra) | 6.2 (−8.7) | In stock | 6 ch PWM AFHDS 2A. FS-A8S (1.2 g, ₹1302) has **no PWM outputs** (PPM/i-BUS/S.BUS only), so it is not usable without a decoder |
| Motor | no clearly lighter 0.9–1.0 kgf option on Robu. EMAX XA2212 980KV (₹1727, 49–55 g, 830–880 g max on 3S per listings); Sunnysky X2305 1850KV (₹1809, 25 g per ReadyMadeRC, 210 W, 8–9 in props, needs a thrust test) | — | 0 to −27 (est.) | In stock | Keep the D2830 unless the X2305 is bench-tested |

**Mass saved:** about 35 g (850 mAh pack). About 58 g with a 600 mAh pack and a 9 in prop (est.).
**Extra cost:** about +₹2,900 per aircraft.
At about 640 g empty the T/W limit is 960 g, so **the lighter set needs the 9x6/9x5 prop** (finding 3 in (a)).

---

## (d) Materials

| Item | Product (shop) | Price ₹ | Mass | Stock | Notes |
|---|---|---|---|---|---|
| Balsa 1.5 mm | Balsa sheet 915 × 102 × 1.5 mm (FlyingMachines) | 275 / sheet | 19.6 g/sheet at 0.14 g/cm³ (est.) | **Out of stock** (1 mm ₹260 and 2 mm ₹285 in stock) | Robu does not stock balsa. Amazon.in: Eoast 1 mm 100 × 1000, 4 sheets ₹1380 (in stock) |
| Birch ply 1.5 mm | 1/16 in × 12 × 12 in aircraft plywood (Baltic birch), pack of 3 (Amazon.in) | 3351 / 3 | about 95 g/sheet (est.) | Listed, stock not checked | Not stocked by Robu or FlyingMachines |
| CF tube 10×8×1000 | 3K roll-wrapped carbon tube 10 × 8 × 1000 mm (Robu) | 1209 | 44 g (est.) | In stock | EasyMech glossy 10 × 8 × 1000, ₹1185, in stock |
| CF strip (spar caps) | Pultruded 3 × 1 × 1000 mm, pack of 2 (Robu) | 489 | 4.7 g/strip (est.) | In stock | 5 × 1 × 1000 (₹569) out of stock; 5 × 1 × 200 pack of 4, ₹132, in stock |
| Covering film | MonoKote 660 mm, red, 2 m (FlyingMachines) | 1320 (1 m ₹660) | about 60–90 g/m² (est.) | In stock (red) | Yellow out of stock; Robu has no covering film |
| CA thin | Loctite 406, 20 g low-viscosity (Amazon.in) | 398 | — | Listed | Polyfix Instant LV thin CA ₹185 |
| CA medium | 20 g thin-medium CA, 100 cps (Amazon.in) | 250 (est.) | — | Listed, price not shown | |
| Epoxy | Araldite Klear 5-min, 90 g (Amazon.in) | 250 | — | Listed | Bondtite 5-min 25 g syringe ₹263 |
| 3/4 mm dowel | not found; use 3 mm CF rod × 1000 (FlyingMachines) | 275 | about 11 g (est.) | In stock | Bamboo skewers 5 mm, ₹2.5–6.5 (FlyingMachines) |
| Rubber bands | Flat rubber band premium, 150 mm (FlyingMachines) | 115 (100 mm ₹50) | — | In stock | |
| PETG | Pro-Range PETG Pro 1.75 mm, 1 kg (Robu) | 869 | — | In stock | Polymaker PETG grey ₹1299 |
| Magnets Ø6×2 | Disc magnets 6 × 2 mm, pack of 50 (Amazon.in) | 269 | 0.42 g each (est.) | Listed | Robu has none |
| Control horns + pushrods | FlyingMachines control horns × 10 + 5 × 1.5 × 350 mm rods (Amazon.in) | 399 | — | Listed | Robu Z-bend rods 1.0/1.2 mm (₹153–219 per 2) all out of stock. Amazon 1.2 mm Z-rod kit, 20 pcs, ₹2,523 |
| Hinges | Nylon pinned hinge 20 × 36 mm (FlyingMachines) | 290 | — | In stock | CA hinges not found today. 3D-printed hinges ₹140 |

Shop URLs are in the CSV. Material values (balsa density 0.14 g/cm³ for mass, 0.12 g/cm³ for strength) follow the
workspace rule. Carbon and plywood densities are estimates: CF 1.55 g/cm³, birch ply ≈ 0.68 g/cm³ (est.).

---

## (e) Project budget (INR, incl. GST, shipping excluded)

| Block | Contents | ₹ |
|---|---|---|
| Electronics (flight set) | motor, prop, ESC, 2 × 1000 mAh LiPo, 5 servos, 3 extensions, 3 XT60 pairs, 3 bullet pairs, heat-shrink kit, LiPo checker | 7,504 |
| Radio | FlySky FS-i6 + FS-iA6B | 5,749 |
| Charger | SkyRC E3 AC 2–3S (Robu) (SkyRC S65 AC 65 W, ₹4,279, if faster charging is wanted) | 1,689 |
| Materials | 10 × balsa 1.5 mm, ply 1.5 mm pack of 3, CF tube, 2 packs CF strip, MonoKote 2 m, CA × 2, epoxy, CF rod, rubber bands, PETG 1 kg, magnets, horns + pushrods, hinges | 12,658 |
| Tools / consumables | covering iron 1,500 (est.), knife + blades 400 (est.), sanding 300 (est.), solder/flux 400 (est.), 2 battery straps 112 (Robu), tape/pins 300 (est.), 10 kg scale for the thrust test 600 (est.), LiPo bag 909 (Robu, out of stock) | 4,521 |
| Spares | 1 motor 1,379; 4 props 560; 2 servos 252; 1 extra LiPo 1,049; 1 CF tube 1,209 | 4,449 |
| **Subtotal** | | **36,570** |
| Contingency 20 % | | 7,314 |
| **Total** | | **43,884** |

The lighter set (c) adds about ₹2,900 (est.) → about ₹47,400 with contingency. Using the SkyRC S65 charger instead of
the E3 adds ₹2,590 before contingency.

**Stock risks today:** the 3S 1000 mAh LiPo (all ≤1500 mAh 3S packs are out of stock on Robu), the HQProp 10x5, balsa
1.5 mm, and pushrods. Order these first or source them elsewhere.
