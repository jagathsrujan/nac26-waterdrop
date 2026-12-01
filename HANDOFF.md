# Hand-off — NAC 2026-27 abstract (for the next agent: Claude Code, Codex, …)

## Snapshot at 90 % usage (2026-12-02 00:02 IST, watcher session)
The 5-hour limit reached 90 % (resets 2026-12-02 about 02:40 IST). This is a snapshot of the disk while the working
session was **still editing**; the watcher did not review the content.

**Uncommitted before the snapshot commit** (branch `abstract-v1`, on top of `45abd97`):
- Modified: `abstract/abstract.css`, `abstract/make_abstract.py`, `abstract/fig/CAPTIONS.md`,
  `abstract/out/NAC26_Abstract.pdf`, `abstract/out/abstract.html`.
- New: `abstract/fig/reservoir_{a,b,c}.png`, `aircraft/model/img/reservoir_{iso,below,in_pod}.png`,
  `aircraft/model/scripts/reservoir_views_fusion.py` (a FreeCAD variant, `reservoir_views.py`, was removed while the
  snapshot was being taken), `analysis/release/release_options.json` (hand-transcribed concept study, read by
  `make_abstract.py`). Committed as `516a189`; a second commit holds the PDF/HTML rebuild that landed just after.
- What the change is: a three-view water-system figure and a rework of section 7 (sub-sections such as 7.3 "How the
  release works", 7.4 "Why a pin-latched trap door and a bottle", 7.5 "Leakage prevention").
- Page count: the 00:00 build had **16 pages** (over the limit), the 00:01 build **15** (pypdf). Rebuild and check again.

**Last 5 commits before the snapshot**
- `45abd97` HANDOFF: abstract v2 changelog and the number inconsistencies to resolve
- `1a72719` Abstract v2: team voice, worked equations, UVCE report format (15 pages)
- `11ec8eb` Figures: UVCE palette, Calibri, plain panel labels; re-plot the abstract figures
- `687a9f2` Key numbers: carry the M4 mass changes until the Fusion rebuild works (empty 708.0 g)
- `d5c0bbf` Abstract: reflow section 7, release margin and vent figures; requirement statuses (R3, R10, R16, R26)

**"Next steps in order" (below) checked against the disk**
- First: finish the section 7 / reservoir edit above, rebuild the PDF, keep it at 15 pages or fewer.
- Step 1, Fusion rebuild: **open** (`KEY_NUMBERS.md` still has the "Pending CAD update" line; the export is dated 11-27).
- Step 2, Flow Simulation GUI pictures: **no new files**. `analysis/aero/cfd/fig/` holds only `cfd_cp_span`,
  `cfd_cp_streamlines`, `cfd_wake_vortices` (from `cfd_post.py`, commit `7a86901`); check their data source there.
- Step 3, abstract: **built** (`abstract/out/NAC26_Abstract.pdf`, v2 plus the edit above); placeholders remain.
- Step 4, webpage: `docs/analysis/index.html` **exists** but is older than v2 (commit `687a9f2`): rerun
  `make_webpage.py`. Not published.
- Step 5, requirement files: updated in `d5c0bbf`; re-check after the rebuild.
- Also open: `analysis/release/README.md` still gives the old 18.1 s drain time.

**GitHub: NOT pushed.** The repo has no remote and the GitHub CLI is not installed (`gh: command not found` in Git
Bash; not on the PowerShell PATH or in the usual install folders). To push (private, this branch only), in PowerShell,
one at a time, opening a new terminal after the install:
```powershell
winget install --id GitHub.cli
```
```powershell
gh auth login
```
```powershell
gh repo create nac26-waterdrop --private --source "C:/Projects/nac26-waterdrop" --remote origin
```
```powershell
git -C "C:/Projects/nac26-waterdrop" push -u origin abstract-v1
```

Kept current by the working session; last update: 2026-12-01 ~23:59 IST (abstract v2). Branch `abstract-v1` (main untouched).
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

## Abstract v2 (2026-12-01): changelog
`python abstract/make_abstract.py` → `abstract/out/NAC26_Abstract.pdf` (**15 pages**, A4, checked with pypdf; page 15
has about a third of a page free for the team-expertise text). v1 is kept as `abstract/out/NAC26_Abstract_v1.pdf`.
`make_abstract.py` stays the only source of the PDF (no Google Doc copy, user's choice).
- **Voice:** all prose rewritten as the team ("we"), with reasons, dropped options (printed pod ≥ 150 g, 10 × 5 prop,
  14 mm front-stop spokes, hex-cell pod sides, sharp bore entry) and open points (nothing weighed, CLmax and drain to
  be tested). No em dashes or bold inside sentences; numbered sub-sections (4.1 …, 7.1 …).
- **Worked equations:** 17 numbered MathML equations (score, d(score)/dm, S and AR, W/S, V_H, V_V, SM, V_s, C_L*,
  V_md, cruise C_L and L/D, D and P, T/W, drain hand check, p at 10 g, seal margin, loaded CG). Values are inserted from
  the JSON files and `check()` warns if an equation does not reproduce the stored result (no warnings now).
  Equations, figures and tables are numbered in a first pass and referred to by number in the text.
- **Format:** UVCE cover (emblem `abstract/brand/uvce_emblem.png`, institution "University of Visvesvaraya College of
  Engineering (UVCE), Bengaluru", member college column "UVCE"), team table, key data + QR beside the link, contents
  with page numbers read back from the PDF; running header with a gold rule, "Page n of N"; nomenclature (Table 2);
  table captions above, figure captions below. Placeholders kept: team name, members, pilot, mentor, §11, 4 photos.
- **Colours (user: UVCE college colours):** dark gold `#5e3c00`/`#724700` headings, emblem gold `#b78414` rules,
  slate `#2f4a66`, greys; same palette in `abstract/style/figstyle.py` / `figstyle.m` (Calibri, light grid, no chart
  titles, "(a) …" panel labels).
- **Tables:** three rules (top, under the head, bottom), no shading, units in headers, numbers right-aligned; short
  tables never split across pages.
- **Figures re-plotted** with the new style: `performance.m`, `release_analysis.m` (MATLAB MCP), `schematics.py`,
  `cg_diagram.py`, `mfg_figures.py`, `three_view.py`, `airfoil_select.py`, `avl_stability.py --figures` (no AVL run).
  No `results.json` changed; the side-effect rewrite of `analysis/aero/airfoil_decision.*` was reverted (see below).
  CAD renders and FEA screenshots unchanged.
- Hand-typed numbers in v1 now read from data where a source exists (T/W in the design-choice table, motor rating,
  servo and receiver masses, vent holes, outlet recess, Cd, limits, FEA minimum, CFD panel size).

### Number inconsistencies found (not changed; please resolve)
1. **Static margin / neutral point:** `key_numbers.json` (run_avl.py) has NP X 116.3 mm, SM 12.6 % loaded;
   `analysis/aero/stability.json` (avl_stability.py, run at 702.4 g, CG X 81.0, 15 m/s) has NP X 119.3 mm, SM 13.7 %
   loaded / 12.3 % empty. v1 quoted both (cover and §4: 13.7 %; three-view: 12.6 %). v2 uses the key numbers
   everywhere (12.6 % loaded, 12.2 % empty from the same NP). After the Fusion rebuild, rerun `avl_stability.py` and
   `tools/make_key_numbers.py` so the two agree.
2. **Trimmed CLmax:** key numbers / performance 1.347, stability.json 1.333. v2 uses 1.347 (the value behind the stall
   speeds).
3. **Mass basis:** stability.json and `analysis/cg/results.json` are at 702.4 g (CG X 82.4); key numbers are 708.0 g
   (CG X 82.1, pending M4 parts). The CG band and drain-CG values in §8 come from the 702.4 g analysis.
4. `analysis/aero/airfoil_decision.*` was made at 703.8 g; rerunning `airfoil_select.py` raises its comparison stall
   speeds by 0.01–0.02 m/s (ranking unchanged). Reverted to keep results unchanged; regenerate after the rebuild.
5. Worst-case drain (0.8 g, rounded bore) is 16.2 s, above the D-045 target of 15 s; the abstract says so and asks for
   level flight during the drop.
6. Still typed in the text (literature or procedure values, not design results): material properties (Table 6),
   FEA cantilever check −0.9 %, UIUC SD7062 clmax 1.63, Raymer typical tail volumes (0.5 and 0.02–0.04), the prop
   mass 14 g (est.), the load set of D-064 and the checklist values.

### Follow-ups for the abstract
- Fill in team details, §11 and the 4 construction photos; rebuild and check the page count stays ≤ 15.
- `docs/analysis/` (webpage) still has the old-palette copies of the figures: rerun `python abstract/make_webpage.py`
  (and re-plot `analysis/aero/plots.py`, which hard-codes the old colours, and `cfd_post.py`).

## Tools and quirks
- MATLAB via the `matlab` MCP (`run_matlab_file`); never `restoredefaultpath`. Python 3.13 (numpy, matplotlib,
  pypdf, qrcode). AVL at `tools/avl/avl352.exe`; XFOIL at `tools/xfoil/` (not committed).
- SOLIDWORKS 2026 API from PowerShell `Add-Type` C# (FEA: `analysis/structure/run_fea.ps1`; CFD:
  `analysis/aero/cfd/run_cfd.ps1`, interop DLLs made by `cfd_interop.ps1` in `%LOCALAPPDATA%\nac26-cfd`).
- Figure style: `abstract/style/figstyle.py` / `figstyle.m` (same palette, one y-axis per chart).
- Do not touch `C:\Projects\water-drop-rc-wing\design\cad_fuselage_balsa\Fuselage_revB_balsa.FCStd`.
