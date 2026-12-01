# Rules checklist — NAC 2026-27, zonal round (IIT Madras zone)

From the *National Aeromodelling Competition 2026-27 — Zonal Round Problem Statement* (Boeing, IITs, KIIT). The PDF
is not in this repository (`.gitignore`); keep your copy next to it. This is a summary for checking the design: the
PDF governs. Status: **met** (shown by the design or analysis), **open** (not shown yet), **op** (operational: done
on the day). Numbers: `KEY_NUMBERS.md`.

## Mission and scoring

| Rule | How we meet it | Status |
|---|---|---|
| Carry 1000 mL of water (supplied and measured by the organizers); in the main round release as much as possible over the fire zone ≈ 40 m from take-off | 1 L PET bottle reservoir, trap door on one channel; drain ≤ 15 s, < 10 g left (D-034, D-045) | met in design; bench test open |
| Qualifier score = water carried (g) × 100 / empty mass (g) | Lightest structure that meets the loads; empty 702.6 g → 141.8 | estimate (not weighed) |
| Main-round score = water released (g) × 100 / empty mass (g); release weighed as the reservoir mass before minus after | Reservoir lifts out for weighing (D-046); residual < 10 g | met in design |
| Final = 0.25 × qualifier + 0.75 × main round; top 3 go to the finals | — | — |
| Two attempts per round, best one counts | Spares carried (motor, prop, battery, servos) | op |

## Flight

| Rule | How we meet it | Status |
|---|---|---|
| At least 30 s of safe flight with the full 1000 mL (both rounds; release only after 30 s) | Static margin 12.6 %, loaded cruise 14 m/s at L/D ≈ 11 | met by analysis |
| Take-off to landing ≤ 3 min | Mission 125 s using 132 of 800 mAh usable | met by analysis |
| Release begins over the marked zone, commanded by the pilot on **one transmitter channel**; no automatic or programmed release | One servo pulls the latch pin (D-041); safety pin out before the main-round launch (D-044) | met in design |
| Leakage visible before the commanded release (or before landing in the qualifier) scores zero for the attempt | Sealed bottle, flange + gasket outlet, recessed valve, one-way vent in the cap (D-042, D-043, D-051) | met in design; leak, drop and tilt tests open |
| Reservoir sealed, securely mounted, removable, inside the aircraft; its exterior dry at inspection | Bottle in saddles with 2 straps, lifts out through the top (D-046); filled in place (D-049) | met in design |
| Reservoir and release mechanism count in the empty mass | Included in every mass table (reservoir group in `KEY_NUMBERS.md`) | met |
| Judges inspect reservoir, mounting and release before take-off | Pre-flight checklist (abstract, safe operation) | op |
| Stay inside the flying zone; never over the organizers' area | Pilot briefing | op |
| Organizers' safety pilot may take over | — | op |

## Aircraft

| Rule | How we meet it | Status |
|---|---|---|
| Fixed-wing RC aircraft designed and built by the team; no RTF / ARF / BNF | Own design, laser-cut balsa kit and printed jigs | met |
| Wingspan ≤ 1 m | 990 mm | met |
| Propeller ≤ 13 in, not metal | APC 9 × 6E type, plastic (M5-2) | met |
| Electric motors only | DYS D2830 brushless | met |
| **T/W ≤ 1.5 without payload** (excess thrust is neutralised with ballast at the CG) | 9 × 6 prop: T/W 1.18 (fresh pack, venue), model fitted to the DYS static test | met by analysis; static-thrust test open |
| No gyros, no programming of any mission step, no FPV or flying aids | Plain receiver in receiver mode, no stabiliser | met in design (receiver not selected yet) |
| 2.4 GHz radio; receiver in "receiver mode only" | 2.4 GHz set | open (receiver selection) |
| Hand launch or powered take-off | Hand launch, palm grip under the belly at the CG (D-054) | met |
| Same aircraft in every round; repairs allowed, no replacement aircraft; must match the abstract | Design for repair (laser kit, jigs); spare parts | op |
| Servos, motors etc. checked by the organizers before the competition | Pre-flight checklist | op |
| No sharing of parts with other teams | — | op |

## Team and entry

| Rule | Status |
|---|---|
| 2–4 students (school / UG / PG), all from colleges in the same zone; one team per person; a mentor may come but not help | open (team list) |
| Bona fide certificate signed by HoD / Dean / Principal, college ID card | open |
| Zone by college location: Tamil Nadu, Karnataka, Kerala, Andhra Pradesh, Lakshadweep, Andaman & Nicobar → **IIT Madras** | to confirm (college location) |
| Teams from the same college: wingspan, chord and fuselage length must differ by ≥ 2.5 % | open (brief Q5: other teams from our college?) |
| Reimbursement INR 5000 for the top 30 qualifiers: bank account of a registered team member, name must match | op |

## Abstract (to be selected for the zonal)

| Rule | Where in this repo | Status |
|---|---|---|
| A4, 1.5 line spacing, standard formatting, **≤ 15 pages**, in the standard format from the IIT website | `abstract/` (template from the IIT Madras site: to download) | open |
| Must cover: basic design (dimensions, wing area, estimated flight speed), reservoir, mounting, release mechanism, leakage prevention, CG management, safe operation | `abstract/REQUIREMENTS_MATRIX.md` (M5) | open |
| Zip of **5 to 10 photographs** of the aircraft **during construction** | `abstract/photos/` (needs the build to start) | open |
| Sent by e-mail ≥ 20 days before the competition; shortlist 15 days before | zonal date not known (brief Q1) | open |
