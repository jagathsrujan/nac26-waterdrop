# Requirements — rev B, with what is met and what is open

Condensed 2026-11-27 from the design brief (R1–R26: archive copy `design/DESIGN_BRIEF.md` in the old repository at tag
[`archive/pre-migration-2026-11-27`](https://github.com/jagathsrujan/water-drop-rc-wing/blob/archive/pre-migration-2026-11-27/design/DESIGN_BRIEF.md),
which keeps the full reasons and change log). Rules: [`../RULES.md`](../RULES.md). Values: [`../KEY_NUMBERS.md`](../KEY_NUMBERS.md).
Status: **met** (shown by the model or an analysis), **design** (built into the design, test still to do), **open**,
**not met**.

Frame: origin at the wing leading edge on the centreline; X aft, Y right wing, Z up; mm.

## Requirements

| ID | Requirement | Now | Status |
|---|---|---|---|
| R1 | Wingspan ≤ 1.00 m (design 0.99 m) | 990 mm | met |
| R2 | Propeller ≤ 13 in, not metal | APC 9 × 6E plastic (Rev C / M5-2) | met |
| R3 | T/W without payload ≤ 1.5 at the venue (≤ 1.37 measured in Bengaluru, denser air in Chennai) | 9 × 6E prop (Rev C at 749.4 / 751.9 g): 1.109 venue / 1.047 Bengaluru, fresh pack (DYS-calibrated model) | met by analysis (static-thrust test open) |
| R4 | Payload 1000 mL water (996 g at 28–30 °C) | 996 g used everywhere (1011.8 mL cavity, 11.8 mL spare) | met |
| R5 | Hand launch | palm grip under belly at CG; pre-spooled launch SOP (`7.82 m/s` min throw Chennai, `8.41 m/s` Bengaluru) | design (flight test open) |
| R6 | Loaded stall ≤ 9.0 m/s at ρ 1.05 kg/m³ | Rev C reconciled `1745 g`: `9.40 m/s` Bengaluru (`ρ=1.05`, `clmax=1.58`), **`8.99 m/s` Chennai venue (`ρ=1.15`)**; rough-wing `clmax=1.45` sensitivity `9.37 m/s` venue | **flagged / waived for 1.05** (`990×280` retained to match submitted abstract; meets venue `≤9.0` at nominal `clmax`) |
| R7 | Controlled flight in 6 m/s mean wind, 10 m/s gusts (10 m height) | Loaded 14 m/s within limit (`+2.43 g` stall-capped); **enforce `11 m/s` empty cruise cap** in 10 m/s gusts (`+3.49 / -2.65 g`) | met by analysis (speed cap SOP) |
| R8 | Survives a hard landing ("light but robust"); design loads D-064 | Fresh 3D CalculiX 2.23 FEA (17 solves, all `<0.15%` RF err): Rev C `3×1.5` birch `FS` (`FoS_L=1.89, FoS_T_core=1.99, FoS_shear=1.93`), closed wing D-box (`web 2.20, cap 5.73`), grip (`2.64`), solid side (`1.55–1.81`), saddles (`9.69`), birch bridges (`3.22`) | met (CalculiX FEA; witness proof tests PT-1..PT-4 open) |
| R9 | Ailerons only on the wing | ailerons | met |
| R10 | Take-off to landing ≤ 3 min; ≥ 30 s before the release | mission 125 s, 45 s loaded, 132 mAh of 800 mAh usable (`analysis/performance/`) | met by analysis |
| R11 | No gyro, no programming, release on one channel | one servo, one channel | design |
| R12 | Heat: shade 32 °C, sun 45–60 °C | balsa, birch ply, carbon, PETG on the aircraft; PLA only in the jigs | met |
| R13 | Reservoir sealed, mounted, removable, interior; 1 L Bisleri bottle horizontal, neck aft; filled in place | as modelled | design |
| R14 | Zero visible leakage at inspection, in flight and at a belly landing with full water (10 g, 98 N) | Rev C decoupled P4 raised lip (`125 mm²`) + `3.0→2.1 mm` EVA squeeze (`41.4 kPa`, `2.58×` 10 g force, `4.86×` pressure) + `0.25 mm` umbrella (`1.05 mm` overlap) | design (wet tests WT-1..WT-8 open) |
| R15 | Release: one channel, pilot only; pin-latched trap door, rear hinge; passive vent; safety pin with a flag | Rev C anti-jam free-pivoting link (`J ≤ 0.13`, `5.5–13×` 4.8–5.0 V MG90S margin), external safety pin + RBF flag outside `Y=-55`, underside birch `FLAPSTOP` (`152°`) | design (bench test open) |
| R16 | Less than 10 g left at 0–3° pitch; drain ≤ 15 s | Rev C Ø15 R2 bore + 0.5 mm lip + `6×Ø2.3` (`24.9 mm²`) vent: **`11.40 s` (1 g) / `12.77 s` (0.8 g) incl. 0.23 s latency**; residual **`1.94 / 4.83 / 7.49 g`** at `0 / +3 / -3°` (incl. 1.19 g film) | met by analysis (wet tests open) |
| R17 | Reservoir as light as possible; report its mass | Rev C `40.76 g` Main Round (pin OUT, incl. spring) / `43.29 g` Qualifier (pin+flag IN) | met (report) |
| R18 | Water centroid at the empty CG in X (X ≈ 80); width ≤ 110 at the wing saddle | Water X `79.98 mm`, Rev C empty CG X `77.64 mm` (Main) / `77.56 mm` (Qual): release shifts CG `1.34 mm` | met |
| R19 | No mass limits; bought parts at catalogue mass until weighed | `FIXED_MASSES.md` + `aircraft/config_revc.json` (single reconciled ledger) | met |
| R20 | Fuselage–reservoir interface (belly, floor, saddles, front stop, servo wall, flag hole) | Rev C FreeCAD check: **0 airframe overlaps** (1,465 pairs), **0 airframe–payload overlaps** (119 pairs), **0 sweep collisions** (all individual + 8 simultaneous extremes + 150° door) | met |
| R21 | Vh ≥ 0.50, Vv ≥ 0.035, static margin ≥ 7 % with the CG at X ≤ 80 | Vh `0.508`, Vv `0.0370`, min Fluid SM **`11.97%`** (`11.33%` worst tol), level CG `77.64 / 78.98 mm` (minor `80.34 mm` free-surface peak at 75–85% fill) | met (75–85% peak noted) |
| R22 | Conventional tail control: elevator + rudder | cruciform tail, 0.90 mm gap + 35° bevels, ±20° elev / ±25° rud verified | met |
| R23 | Belly landing with full water without load into the valve; prop may strike (spares) | Valve recessed `3.0 mm` above belly (`4.5 mm` above skids); Rev C `3×1.5` birch `FS` CalculiX `FoS_L=1.89, FoS_T_core=1.99` | met (CalculiX FEA; witness tests open) |
| R24 | Reservoir comes out up through the top with the wing off; fill with the nose hatch off | as modelled (`P11` cap `XMax=-2.05`, `ZMax=-6.70` under hatch) | met |
| R25 | Parts flown at the zonal meet R12 | balsa, birch ply, carbon, PETG on aircraft; PLA only in jigs | met |
| R26 | Electronics positions trim the CG | Rev C raised `TRAY_Z=-76 mm`, `BATT_XC=-122 mm` (`-126..-106 mm` slide), `FS-iA6B` on tray, reconciled wiring in `config_revc.json` | met |

## Open questions

| ID | Question | Owner | Status |
|---|---|---|---|
| Q1 | Zonal date (sets the abstract deadline: date − 20 days) | team | open |
| Q4 | Does T/W ballast count in the empty weight? | organizers | open |
| Q5 | Do other teams from our college enter? (2.5 % rule on span, chord, fuselage length) | team | open |
| Q6 | Throw test: heaviest aircraft the team has hand-launched, or a 1.5 kg dummy throw with video | team | open |
| Q7 | Must the release only begin over the zone? | rulebook 2026-27: judges confirm that the release **begins** in the zone | closed |
| Q8 | Is the reservoir weighed with the parts that stay in the aircraft? | rulebook: water released = reservoir mass before − after the attempt, so it does not matter | closed |
| Q9 | How is the water supplied, and how long to fill? May the team use its own funnel? | organizers (rulebook: they supply and measure the water) | open |

## Constraints and assumptions

- Manufacture: Bambu printer, laser cutter (own or a shop), balsa and hand tools. The team has built and flown RC
  aircraft before.
- Air density: 1.05 kg/m³ (Bengaluru tests, December), 1.15 kg/m³ (Chennai venue, January).
- Balsa: generic local grade; design strength at 0.12 g/cm³, mass at 0.14 g/cm³; no sorted light sheets.
- Build only what the abstract photos need before selection, at minimum cost (team, 2026-11-22: exams, limited
  funds); the full aircraft after selection.
