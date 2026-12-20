# Hand-off — NAC 2026-27 abstract (for the next agent: Claude Code, Codex, …)

## Start here (updated 2026-12-20 by Codex)
Keep this block current at the end of every session (protocol in [`AGENTS.md`](AGENTS.md)); older notes follow,
newest first.

- **Repository:** https://github.com/jagathsrujan/nac26-waterdrop (private). Work on **`abstract-v1`** (the default
  branch); `main` stays at M3 (`138d705`) until the user says otherwise. Rules and fresh-clone setup: `AGENTS.md`.
- **Neon handoff · Codex, 20 December 2026.** Renamed the brief for Neon with High reasoning and updated the review link. Engineering scope and holds are unchanged.
- **Redesign brief and reruns · Codex, 20 December 2026.** The requested next-chat instructions are in
  [NEON_REDESIGN.md](NEON_REDESIGN.md). Read the [baseline review](analysis/freecad_flight/REDESIGN_REVIEW.md)
  before changing geometry. Commit `01f098d` adds CP checks at two references, a ledger and stored-stress recheck,
  revised pitch-sign handling and the installed stop screen. Six AVL cases rerun. The first sampled door overlap is
  FL-M3 at 157°. Estimated residual including film at −3° is 9.82 g. No structural solver or physical test was run
  in this review. Production and flight remain on hold. Next address the seal, load path and assembly fits, then
  regenerate the coupled flight and manufacturing evidence. Keep the pre-existing local FreeCAD drawing edit intact.
- **Active CAD and build priority — Codex, 20 December 2026.** Selected for January 3–4 (assumed 2027).
  The user switched to FreeCAD. Start at [the FreeCAD review](aircraft/freecad/README.md) and [flight report](analysis/freecad_flight/README.md).
  Commits `d59f376` and `cdc9506` added 3 native documents, motion and geometry checks, 45 review DXFs and six AVL cases.
  This handoff also updates the build plan and check log. Legacy Fusion exports, abstract and generated kit remain archival.
  Do not use the previous Fusion rebuild steps for the current design. The local three_view.FCStd edit predates this work.
- **Next, in order.** Keep production and flight on hold. Fix zero gasket squeeze and verify pin pull, lateral travel and wet release
  at −3°, 0° and +3°. Resolve 12 airframe overlaps, multipart print gaps and mount proof test. Confirm actual inventory, masses,
  balance and pilot review of stall, launch and spiral risk. Rerun FreeCAD and flight checks, then migrate BOM, shop files,
  jig checks and build instructions. Use native CAD for review. Strict STEP checks failed. No fresh FEA, CFD or physical tests.
- **Workspace review (2026-12-20, Codex):** Reviewed through `81f58a3`. Verified the existing abstract with
  pypdf (15 A4 pages). Only this handoff changed. Preserved the pre-existing local `abstract/fig/three_view.FCStd`
  edit. The Fusion rebuild remains first, then reconcile the 702.4 g stability and CG inputs with the rebuilt
  mass before regenerating submission outputs. The current 708.0 g estimate includes manual M4 adjustments.
- **Repository history:** abstract v2.1, 15 pages (`dc38cb2`); repository put on GitHub with `AGENTS.md` (rules for every
  agent; `CLAUDE.md` imports it) and `requirements.txt`.
- **Latest abstract edit:** redrew Figure 14 as an editable exploded outlet section in `abstract/fig/unit.svg`. It
  shows the bore, bottle wall, seals, base plate, nut, door and three pins. The caption identifies what lifts out
  with the bottle. The detailed dimensioned drawing remains in `analysis/release/fig/`. Rebuilt the PDF and
  verified the figure at print size on page 10, all contents entries and the 15-page A4 limit.
- **Structural figures:** labelled the existing FEA plot (Figure 8) and drew an editable fuselage side section with
  the bottle load path (Figure 9). Table 7 now reports both the 1.13 along-grain margin and the conservative 0.28
  across-grain first-ply margin from generated key numbers. The abstract calls for a drop test of the assembled
  mount. Rebuilt with Carlito and checked 15 A4 pages, all figure and table numbers, and the contents.
- **Cover edit:** removed the design summary, QR code and unavailable analysis URL. The cover now has a
  larger centred CAD image between the team tables and contents. Rebuilt with Carlito, the font used in the previous
  PDF. Verified all 15 A4 pages, the contents page numbers and the 13 numbered tables. Add an analysis link to
  References once judges can open it. A separate working-tree change to `abstract/fig/three_view.FCStd` was left intact.
- **Table edit:** rewrote the numbered tables and cover tables with shorter captions, print-sized columns and clearer
  labels for estimates and test plans (`b0570ad`).
- **Flight evidence review:** checked the current PDF. The worked wing calculations are on page 4, aerodynamic
  calculations and simulations on pages 5–7, and the CG moment calculation and drain trace on page 13. The PDF
  reports the neutral point and static margin; a centre-of-pressure calculation and measured flight evidence are
  absent. The staged flight tests are planned on page 15, and R6 remains open at the specified air density.
- **Analysis follow-up:** a future assembly FEA can add the wing-to-pod load path and global deflection. A
  whole-airframe CFD result belongs in §4.5. The current CFD result covers an isolated half-span panel.
- **Release figure edit:** redrew Figure 15 as an editable Inkscape schematic (`abstract/fig/states.svg`) and removed
  the construction-photo block from the abstract. Construction photos are a separate upload. Rebuilt the abstract
  with `python abstract/make_abstract.py` and verified 15 A4 pages.
- **Earlier abstract backlog, after build priorities** (details under "In progress / not done" below):
  1. **Fusion rebuild** with the M4 changes — stops after wing part `AIL-TE-R`; then `mass_summary.py`,
     `tools/make_key_numbers.py`, `tools/build_kit/make_build_kit.py`, `abstract/make_abstract.py`. *User's PC.*
  2. **CFD pictures** in the Flow Simulation GUI → `analysis/aero/cfd/fig/`. *User's PC.*
  3. After 1: resolve the number inconsistencies 1–4 (rerun `avl_stability.py` and `make_key_numbers.py` so the
     static margin, CLmax and mass basis agree), then rebuild the abstract and check ≤ 15 pages.
  4. Abstract placeholders, from the user: team name, members, pilot, mentor and §11 team expertise. Collect the
     separate zip of construction photos once built (`abstract/photos/`, real build photos only).
  5. Webpage: rerun `abstract/make_webpage.py` (old-palette figures; re-plot `analysis/aero/plots.py`,
     `cfd_post.py`). The planned GitHub Pages URL returned HTTP 404 on 2026-12-07. Confirm the user's preferred
     publication setup if the team wants to link judges to the analysis.
  6. Check `abstract/REQUIREMENTS_MATRIX.md` against the v2.1 text (R3, R16, R26 and the `RULES.md` T/W row are
     already updated).
- **Runs anywhere:** 3 (AVL exe needed), 4, 5, 6. **Needs the user's Windows PC** (Fusion, SOLIDWORKS): 1, 2.
- **Blocked / waiting on the user:** team details and photos (4); public or private Pages (5).

## Release drawing and photos (2026-12-07)
- Figure 15 now has four editable side sections in named Inkscape layers, with the vent, safety pin, latch, water
  flow and open door labelled at their point of use. The analysis version remains in `analysis/release/fig/`.
- Section 9 is manufacturing only. The separate construction-photo upload remains tracked in `abstract/PHOTO_PLAN.md`.

## Abstract figures (2026-12-07): vector redraws from reviewer annotations
- Redrew Figures 2, 4–7, 10, 12 and 16–22 using source analyses, with the CG layout and build flow laid out by hand.
  The archived XFOIL, AVL, manufacturing and CG results supply the direct plots. The MATLAB trace export blocks
  were exercised with GNU Octave using the existing model routines. Verified the launch minima and level-speed
  crossings, drain-time samples and CG travel against the checked-in results.
- Regenerate these plots with `python abstract/figs/plot_annotated.py` once the relevant analyses have updated
  their `figure_data.json` traces. Rebuild the abstract with `python abstract/make_abstract.py`.
- The release-margin plot reports the full ratios, including the two sub-target cases. The drain comparison highlights
  the level rounded bore, the worst rounded-bore case, the level sharp bore and the unvented case.

## Figure 3 (2026-12-07): FreeCAD three-view
- The Draft outlines use the rev B CFD outline data and CAD envelope. TechDraw supplies the native dimensions,
  the CG and neutral-point labels and the principal data from `aircraft/key_numbers.json`. The abstract uses the
  vector export. The saved `.FCStd` was reopened in FreeCAD to verify its projections and dimensions. Run
  `abstract/figs/three_view.FCMacro` in FreeCAD after geometry or key-number updates.

## Abstract v2.1 (2026-12-02): water-system pictures and release section
Finished after the 90 % watcher snapshots (`516a189`, `82364f4`); final build **15 pages** (pypdf), page 15 about a
third empty for §11.
- **Reservoir CAD pictures** rendered in **Fusion** (user's choice over FreeCAD: sharper):
  `python tools/fusion_bridge/fx.py aircraft/model/scripts/reservoir_views_fusion.py` imports
  `aircraft/model/export/WaterDrop_revB_fusion.f3d` (2026-11-27 export, like the other renders) into a new, unsaved
  document, shows only the reservoir parts with the bottle at 45 % opacity, and writes
  `aircraft/model/img/reservoir_{iso,below,in_pod}.png` (2400 × 1500). Used as Figure 13 (a)(b)(c) in §7.1.
- **§7 reworked:** 7.3 "How the release works" (five numbered steps, data from `analysis/release/results.json`),
  7.4 "Why a pin-latched trap door and a bottle" (the concept study: V2 trap door 87/100 against six other valves,
  ball valve and dropping the reservoir ruled out, spout pouch against the bottle; Table 9), 7.5 leakage.
  The study is transcribed into `analysis/release/release_options.json` (source: old repo
  `design/logs/reservoir_log.md` §8–10 and `design/studies/release_valves.html`, 2026-11-22); its scores are the
  team's judgement at the concept stage (22 mm outlet, neck down), not tests, and the abstract says so.
- **Removed to stay within 15 pages:** the score-against-mass plot (Eq. 1–2 carry it) and the command-chain diagram
  (the step list replaces it); both stay on the analysis page. Mission, drain, margin, vent, release-unit and Gantt
  figures are floated beside the text; tables of 6+ rows may split across pages; the four photo frames are in one row.
- Fusion and FreeCAD were left open (unsaved imports of the rev B model); close them without saving.

## Goal
A competition **abstract PDF** for the Boeing NAC 2026-27 zonal round (IIT Madras zone): A4, 1.5 line spacing,
**≤ 15 pages including cover and references**, covering basic design (dimensions, wing area, estimated flight speed),
reservoir, mounting, release mechanism, leakage prevention, CG management, safe operation — plus detailed CFD / FEA /
structures / manufacturing / payload-mechanism / aero analysis. The PDF links (URL + QR) to a **detailed-analysis
webpage hosted on GitHub Pages** (user's choice). Components: Robu.in placeholders (user will change them later).
Rulebook text: `C:\Projects\water-drop-rc-wing\59c2d6ac-19d1-4625-8aea-40c3a1c44cb7.pdf` (on the user's PC only, not
in any repository; `RULES.md` is the checklist made from it).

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
- 3-view: `abstract/figs/three_view.FCMacro` → `abstract/fig/three_view.FCStd` and `abstract/fig/three_view.svg`.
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
4. **Analysis webpage**: static HTML in `docs/analysis/index.html` with all tables/figures. Pushing to a public repo
   needs the user's OK.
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
  pypdf). AVL at `tools/avl/avl352.exe`; XFOIL at `tools/xfoil/` (not committed).
- For the PDF rebuild, make Calibri or Carlito available to the browser. The current report prints in 15 pages
  with Carlito on macOS. The Arial fallback used 16 pages.
- SOLIDWORKS 2026 API from PowerShell `Add-Type` C# (FEA: `analysis/structure/run_fea.ps1`; CFD:
  `analysis/aero/cfd/run_cfd.ps1`, interop DLLs made by `cfd_interop.ps1` in `%LOCALAPPDATA%\nac26-cfd`).
- Figure style: `abstract/style/figstyle.py` / `figstyle.m` (same palette, one y-axis per chart).
- Do not touch `C:\Projects\water-drop-rc-wing\design\cad_fuselage_balsa\Fuselage_revB_balsa.FCStd`.
