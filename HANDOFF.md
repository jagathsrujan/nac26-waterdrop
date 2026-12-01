# Hand-off — NAC 2026-27 abstract (for the next agent: Claude Code, Codex, …)

Kept current by the working session; last update: 2026-12-01 ~22:20 IST. Branch `abstract-v1` (main untouched).
Read `CLAUDE.md` (workspace rules) and `KEY_NUMBERS.md` first. Every number in the abstract must come from
`aircraft/key_numbers.json` or an analysis `results.json` — never typed by hand.

## Goal
A competition **abstract PDF** for the Boeing NAC 2026-27 zonal round (IIT Madras zone): A4, 1.5 line spacing,
**≤ 15 pages including cover and references**, covering basic design (dimensions, wing area, estimated flight speed),
reservoir, mounting, release mechanism, leakage prevention, CG management, safe operation — plus detailed CFD / FEA /
structures / manufacturing / payload-mechanism / aero analysis. The PDF links (URL + QR) to a **detailed-analysis
webpage hosted on GitHub Pages** (user's choice). Components: Robu.in placeholders (user will change them later).
Rulebook text: `C:\Projects\water-drop-rc-wing\59c2d6ac-19d1-4625-8aea-40c3a1c44cb7.pdf` (not committed).

## User decisions (2026-12-01)
| Topic | Decision |
|---|---|
| Page limit | strict 15 pages + link to a detailed-analysis webpage |
| Wing chord | keep 280 mm (loaded stall 8.81 m/s at the Chennai venue) |
| Photos | labelled placeholder frames for 2–4 construction photos + CAD renders marked as CAD |
| Git | branch `abstract-v1`; nothing on `main` |
| Propeller | **9 × 6** (was 10 × 5) — T/W ≈ 1.18 fresh pack (rule ≤ 1.5) — decision M5-2 |
| Drain fix | vent 6 × Ø2.0 holes under a ≤ 50 Pa umbrella flap, rounded Ø14 bore entry, 0.4 mm gasket squeeze — M5-1 |
| Dihedral | keep 0° — M5-3 |
| Webpage | GitHub Pages (ask the user before pushing to a public repo) |
| Radio | FlySky FS-i6 + FS-iA6B (14.9 g) — M5-4 |

## Done (evidence in the repo)
- Research: `abstract/research/FORMAT_RESEARCH.md` (template headings, judge checks), `COMPONENTS_ROBU.md` +
  `components_robu.csv` (prices, masses, DYS thrust data, budget), `TECH_REFERENCES.md` (62 refs).
- Aero / stability: `analysis/aero/` — airfoil selection (`airfoil_decision.md`, `fig/airfoil_polars.png`), AVL
  stability + modes (`stability.json`, `fig/modes.png`, `fig/spanwise_loading.png`, `fig/trim_vs_speed.png`).
- Performance (MATLAB): `analysis/performance/performance.m` → `results.json`, `fig/*.png` (power, propulsion with the
  DYS-calibrated motor model, climb, hand launch, mission timeline, V-n with limit +4/−2). Baseline prop 9 × 6.
  Headlines: est. flight speed 14 m/s loaded, T/W 1.14–1.18, loaded climb 2.0 m/s, min throw 7.3 m/s, mission 125 s /
  132 mAh, static margin ~12–14 %.
- Release / CG / manufacturing (MATLAB + Python): `analysis/release/` (drain 14.3 s at 1 g after M5-1, residual
  2.8/5.4/9.5 g at 0/3/5°, servo margin ≥ 3.4, 17 figures incl. `release_states.png`, `release_unit_annotated.png`,
  `release_command_chain.png`), `analysis/cg/` (`cg_side_view.png`), `analysis/manufacturing/` (226 parts, 45 sheets,
  ~3.5 h laser, ~60 h build, Gantt + process flow, cost ≈ ₹49.9k incl. contingency).
  NOTE: `analysis/release/README.md` still describes the pre-M5-1 drain (18.1 s) — update its headline from
  `analysis/release/results.json` (rerun `release_analysis.m` already done with M5-1 values).
- FEA: `analysis/structure/` (SOLIDWORKS Simulation cases + plots; every built part margin ≥ 1.0) — from earlier work.
- CFD: SOLIDWORKS Flow Simulation driven through its API: `analysis/aero/cfd/` (`SwCfd.cs`, `run_cfd.ps1`,
  `cfd_cases.py`, `cfd_post.py`). Works: project clone, flow conditions, surface force goals (codes 8 Fx, 9 Fy, 23 Mz),
  solve, goal read-back. Does NOT work through the API: symmetry plane, field interpolation (returns 0), cut-plot
  images; mirrored / mid-plane full-span bodies fail the Flow Simulation rebuild. Result kept: isolated half-span
  panel at α 3°: CL 0.250 (AVL same panel 0.305), CD 0.043 (`results/summary.json`). Flow pictures need the
  Flow Simulation GUI (user approved GUI control on 2026-12-01; in progress).
- 3-view: `abstract/figs/three_view.py` → `abstract/fig/three_view.png`.
- Decisions M5-1…M5-4 in `history/DECISIONS.md`; parameters in `aircraft/lib/res_params.py`, `fus_params.py`;
  `KEY_NUMBERS.md` regenerated (empty 703.8 g, score 141.5 — before the Fusion rebuild).

- **Abstract v1 built**: `python abstract/make_abstract.py` → `abstract/out/NAC26_Abstract.pdf` (12 pages A4, 1.5
  spacing, Calibri 11) + `abstract/out/abstract.html`, styles in `abstract/abstract.css`, figures copied to
  `abstract/fig/` with `CAPTIONS.md`. All numbers pulled from the JSON results. Placeholders: team details, team
  expertise (§11), four construction-photo frames (§9). Renders are from the 2026-11-27 Fusion export until the
  rebuild finishes — rerun `make_abstract.py` after it.
- **Analysis webpage built**: `python abstract/make_webpage.py` → `docs/analysis/index.html` (+ `img/`, 81 figures,
  all READMEs). Planned URL in the PDF: https://jagathsrujan.github.io/nac26-waterdrop/analysis/ — needs a public repo
  (or a separate public Pages repo) and the user's OK to push.

## In progress / not done — next steps in order
1. **Fusion rebuild** — two fast rebuilds on 2026-12-01 stopped (Fusion closed) right after wing part `AIL-TE-R`
   (125 wing parts); try `build_all.py` in slow mode or build the wing group alone to find the crash. Until then
   `tools/make_key_numbers.py` adds the pending M4 masses by hand (`PENDING`, +4.2 g → empty 708.0 g). Changes: (M4 solid pod sides, 22 mm front-stop spokes, 9 in prop disc): `python tools/fusion_bridge/fx.py
   tools/fusion_bridge/rebuild_all.py` (Fusion open with the ClaudeBridge add-in; ~1.5 h). Then
   `python aircraft/model/scripts/mass_summary.py`, `python tools/make_key_numbers.py`,
   `python tools/build_kit/make_build_kit.py`. Re-export renders (`export_views.py` runs inside the rebuild).
2. **CFD pictures** (blocked 2026-12-01: the computer-use tool got stuck after the PC restart — restart the Claude
   app, then) in the Flow Simulation GUI on `C:\Projects\waterdrop-cfd\aircraft_half.SLDPRT` (half model, Z = 0
   symmetry): wizard (external, air, 100 kPa, 30 °C, Vx 14 m/s), domain Z-min symmetry, global goals Fx/Fy/Mz, run,
   cut plot (pressure + streamlines) at mid-semi-span, surface pressure, flow trajectories → PNGs into
   `analysis/aero/cfd/fig/`.
3. **Abstract** (`abstract/`): HTML + CSS (A4, 1.5 spacing, Calibri/Arial 11 pt) → PDF with headless Edge/Chrome
   (`msedge --headless --print-to-pdf`). Outline: `abstract/research/FORMAT_RESEARCH.md` §1 (template headings:
   team details, model details, plane configuration, electronics & materials, dropping mechanism, team expertise,
   photographs) + `abstract/OUTLINE.md`. Figures: collect into `abstract/fig/` with `CAPTIONS.md`. Team names,
   college and zone are placeholders. Check page count ≤ 15 with `pypdf`.
4. **Analysis webpage**: static HTML in `docs/analysis/index.html` with all tables/figures; GitHub Pages URL in the
   PDF (+ QR via `qrcode`). Pushing to a public repo needs the user's OK.
5. Update `abstract/REQUIREMENTS_MATRIX.md`, `aircraft/REQUIREMENTS.md` (R3 met with 9 × 6, R16 met 14.3 s, R26
   receiver selected), `RULES.md` T/W row; commit.

## Tools and quirks
- MATLAB via the `matlab` MCP (`run_matlab_file`); never `restoredefaultpath`. Python 3.13 (numpy, matplotlib,
  pypdf, qrcode). AVL at `tools/avl/avl352.exe`; XFOIL at `tools/xfoil/` (not committed).
- SOLIDWORKS 2026 API from PowerShell `Add-Type` C# (FEA: `analysis/structure/run_fea.ps1`; CFD:
  `analysis/aero/cfd/run_cfd.ps1`, interop DLLs made by `cfd_interop.ps1` in `%LOCALAPPDATA%\nac26-cfd`).
- Figure style: `abstract/style/figstyle.py` / `figstyle.m` (same palette, one y-axis per chart).
- Do not touch `C:\Projects\water-drop-rc-wing\design\cad_fuselage_balsa\Fuselage_revB_balsa.FCStd`.
