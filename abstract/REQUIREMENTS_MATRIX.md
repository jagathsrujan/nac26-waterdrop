# Abstract requirements matrix

Every demand of the rulebook's *Abstract Submission* section, the section of the abstract that answers it
([`OUTLINE.md`](OUTLINE.md)), and the evidence it draws on. A demand is done when its section is written, its numbers
come from [`../KEY_NUMBERS.md`](../KEY_NUMBERS.md), and its evidence is not marked open.

| # | Rulebook demand | Section | Evidence in this repo | Evidence status |
|---|---|---|---|---|
| A1 | A4, 1.5 line spacing, standard format, ≤ 15 pages | whole document | `template/` (IIT Madras format); a page and format checker is written in M5 | open: template to download |
| A2 | Zip of 5–10 photographs of the aircraft during construction | 13 Manufacturing + `photos/` | [`PHOTO_PLAN.md`](PHOTO_PLAN.md) | open: build not started |
| A3a | Basic design: dimensions | 4 Configuration | `KEY_NUMBERS.md` (dimensions), `aircraft/model/img/aircraft_*.png` | ready |
| A3b | Wing area | 4 Configuration | `KEY_NUMBERS.md` | ready |
| A3c | Estimated flight speed | 5 Aerodynamics | `KEY_NUMBERS.md` (trim table), `analysis/aero/fig/ld_speed.png` | ready (AVL estimate) |
| A4a | Reservoir | 8 Reservoir | `history/DECISIONS.md` (D-035, D-037), `aircraft/model/img/pod_open_*.png` | ready; reservoir close-up picture to make |
| A4b | Mounting | 8 Reservoir | D-046 (saddles, straps, front stop), FEA front stop (margin 1.13, M4-1) | ready |
| A4c | Release mechanism | 9 Release | D-034, D-040, D-041, D-044; drain time 11.5 s | ready in design; bench test open |
| A5 | Leakage prevention | 10 Leakage | D-042, D-043, D-050, D-051 | design ready; leak / drop / tilt tests open |
| A6 | Centre-of-gravity management | 11 CG | `KEY_NUMBERS.md` (CG empty / loaded, 1.4 mm shift), D-037, battery trim | ready |
| A7 | Safe operation | 14 Safe operation | D-044 / D-058 safety pin, D-054 launch grip, rules checklist `RULES.md` | open: pre-flight checklist and failsafe to write |
| — | Rule compliance (span, prop, T/W, electric, no gyro, 2.4 GHz) | 1 Summary and compliance | `RULES.md`, `analysis/performance/` | ready: T/W 1.18 with the 9 × 6 |
| — | Mass and predicted score | 12 Mass budget | `KEY_NUMBERS.md` | ready (estimates; weighed values better) |
| — | Structure | 7 Structure | `analysis/structure/margins.md`, case plots | ready: every built part ≥ 1.0 (M4) |
| — | Submission ≥ 20 days before the zonal, by e-mail | — | — | open: zonal date |
