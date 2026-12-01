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
| R2 | Propeller ≤ 13 in, not metal | 10 × 5 in plastic | met |
| R3 | T/W without payload ≤ 1.5 at the venue (≤ 1.37 measured in Bengaluru, denser air in Chennai) | 9 × 6 prop (M5-2): 1.18 venue / 1.11 Bengaluru, fresh pack (motor model fitted to the DYS test) | met by analysis (static-thrust test open) |
| R4 | Payload 1000 mL water (996 g at 28–30 °C) | 996 g used everywhere | met |
| R5 | Hand launch | palm grip under the belly at the CG (D-054) | design |
| R6 | Loaded stall ≤ 9.0 m/s at ρ 1.05 kg/m³ | 9.22 m/s (AVL, trimmed CLmax 1.35); 8.81 m/s at the venue (ρ 1.15) | **not met** (accepted for the test flights; decide before the zonal) |
| R7 | Controlled flight in 6 m/s mean wind, 10 m/s gusts (10 m height) | loaded cruise 14 m/s; gust response not analysed | open |
| R8 | Survives a hard landing ("light but robust"); design loads D-064 | FEA, every built part ≥ 1.0: wing box 1.37, grip zone 1.87, side outside the grip zone 1.17 (solid, M4-2), front stop 1.13 (22 mm spokes, M4-1) | met (FEA; drop test open) |
| R9 | Ailerons only on the wing | ailerons | met |
| R10 | Take-off to landing ≤ 3 min; ≥ 30 s before the release | mission 125 s, 45 s loaded, 132 mAh of 800 mAh usable (`analysis/performance/`) | met by analysis |
| R11 | No gyro, no programming, release on one channel | one servo, one channel | design |
| R12 | Heat: shade 32 °C, sun 45–60 °C | balsa, birch ply, carbon, PETG on the aircraft; PLA only in the jigs | met |
| R13 | Reservoir sealed, mounted, removable, interior; 1 L Bisleri bottle horizontal, neck aft; filled in place | as modelled | design |
| R14 | Zero visible leakage at inspection, in flight and at a belly landing with full water (10 g, 98 N) | flange + gasket, recessed valve, vent in the cap | design (leak, drop tests open) |
| R15 | Release: one channel, pilot only; pin-latched trap door, rear hinge; passive vent; safety pin with a flag | as modelled | design (bench test open) |
| R16 | Less than 10 g left at 0–3° pitch; drain ≤ 15 s | 14.3 s at 1 g (16.2 s at 0.8 g) after M5-1; residual 2.8 / 5.4 g at 0 / 3° | design (drain test open) |
| R17 | Reservoir as light as possible; report its mass | 43.0 g reservoir group (model) | met (report) |
| R18 | Water centroid at the empty CG in X (X ≈ 80); width ≤ 110 at the wing saddle | water X 80, empty CG X 82.4: the CG moves 1.4 mm at release | met |
| R19 | No mass limits; bought parts at catalogue mass until weighed | `FIXED_MASSES.md` | met |
| R20 | Fuselage–reservoir interface (belly, floor, saddles, front stop, servo wall, flag hole) | Fusion interference check: contacts only | met |
| R21 | Vh ≥ 0.50, Vv ≥ 0.035, static margin ≥ 7 % with the CG at X ≤ 80 | Vh 0.508, Vv 0.037, static margin 12.6 % (CG X 81) | met |
| R22 | Conventional tail control: elevator + rudder | cruciform tail | met |
| R23 | Belly landing with full water without load into the valve; prop may strike (spares) | valve recessed 3.5 mm; front stop margin 1.13 at the nose-in load (M4-1) | met (FEA; drop test open) |
| R24 | Reservoir comes out up through the top with the wing off; fill with the nose hatch off | as modelled | met |
| R25 | Parts flown at the zonal meet R12 | see R12 | met |
| R26 | Electronics positions trim the CG | battery and receiver forward (P2-12); receiver FS-iA6B (M5-4); battery trim 1.2 mm CG per 10 mm | met (wiring not selected) |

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
