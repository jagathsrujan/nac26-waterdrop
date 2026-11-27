# Migration manifest

Made by `history/migrate.py` from the old repository at tag [`archive/pre-migration-2026-11-27`](https://github.com/jagathsrujan/water-drop-rc-wing/tree/archive/pre-migration-2026-11-27) (commit bad9418).
Everything not copied is still there, at that tag.

## Copied (520 files, 117.6 MB)

| Old path | New path | Files |
|---|---|---|
| `ASK_AN_AGENT.md` | `ASK_AN_AGENT.md` | 1 |
| `CLAUDE.md` | `CLAUDE.md` | 1 |
| `NEW_WORKSPACE_PLAN.md` | `history/NEW_WORKSPACE_PLAN.md` | 1 |
| `README.md` | `README.md` | 1 |
| `bom/BOM_Electronics_Robu.md` | `aircraft/BOM_Electronics.md` | 1 |
| `build-kit/` | `build-kit/` | 116 |
| `design/DECISIONS.md` | `history/DECISIONS.md` | 1 |
| `design/DESIGN_BRIEF.md` | `aircraft/REQUIREMENTS.md` | 1 |
| `design/FIXED_MASSES.md` | `aircraft/FIXED_MASSES.md` | 1 |
| `design/aero/` | `analysis/airfoil/` | 20 |
| `design/cad/scripts/dxf_io.py` | `aircraft/lib/dxf_io.py` | 1 |
| `design/cad/scripts/wing_params.py` | `aircraft/lib/wing_params.py` | 1 |
| `design/cad/stl/RubPlate_LE.stl` | `aircraft/print_extra/wing/RubPlate_LE.stl` | 1 |
| `design/cad/stl/RubPlate_TE.stl` | `aircraft/print_extra/wing/RubPlate_TE.stl` | 1 |
| `design/cad_fuselage/scripts/fus_params.py` | `aircraft/lib/fus_params.py` | 1 |
| `design/cad_fuselage_balsa/scripts/bal_params.py` | `aircraft/lib/bal_params.py` | 1 |
| `design/cad_fusion_revB/` | `aircraft/model/` | 160 |
| `design/cad_reservoir/result_stageA.json` | `aircraft/lib/data/result_stageA.json` | 1 |
| `design/cad_reservoir/scripts/res_params.py` | `aircraft/lib/res_params.py` | 1 |
| `design/cad_reservoir/stl/` | `aircraft/print_extra/reservoir/` | 9 |
| `design/cad_reservoir/stl/print_orientation.txt` | `aircraft/print_extra/reservoir/print_orientation.txt` | 1 |
| `design/calc/` | `analysis/sizing/` | 5 |
| `design/optimisation/` | `analysis/optimisation/` | 44 |
| `design/simulation/P4_tool_choice.md` | `analysis/TOOLS.md` | 1 |
| `design/simulation/aero/` | `analysis/aero/` | 75 |
| `design/simulation/p4/` | `analysis/tool_benchmark/` | 2 |
| `design/simulation/structure/` | `analysis/structure/` | 47 |
| `docs/.nojekyll` | `docs/.nojekyll` | 1 |
| `docs/bom/` | `docs/bom/` | 5 |
| `docs/build-game/` | `docs/build-game/` | 8 |
| `docs/downloads/` | `docs/downloads/` | 1 |
| `tools/build_kit/` | `tools/build_kit/` | 5 |
| `tools/fusion_bridge/` | `tools/fusion_bridge/` | 4 |

## Left in the archive (324 files, 171.7 MB)

| Reason | Files | MB | Examples |
|---|---|---|---|
| replaced by a new .gitignore | 1 | 0.0 | `.gitignore` |
| rev A wing shopping lists; replaced by the generated build-kit BOM | 3 | 0.0 | `bom/BOM_HavocHobby.md`, `bom/BOM_India.csv` |
| stage plans 01-04; condensed into history/DESIGN_HISTORY.md (M3) | 4 | 0.1 | `design/01_weather_design_inputs.md`, `design/02_wing_plan.md` |
| P1-P7 plan; P1-P6 done, P7 becomes abstract/ (M3) | 1 | 0.0 | `design/OPTIMIZATION_PLAN.md` |
| wing options study; condensed into history/DESIGN_HISTORY.md (M3) | 1 | 0.0 | `design/WING_DESIGNS.md` |
| wing rev A FreeCAD model; the rev B wing is in aircraft/model (wing_params, dxf_io and the rub plates kept) | 75 | 19.6 | `design/cad/README.md`, `design/cad/Wing_revA.FCStd` |
| printed pod rev A, superseded (fus_params kept) | 43 | 41.9 | `design/cad_fuselage/Fuselage_revA.FCStd`, `design/cad_fuselage/check_report_stageA.txt` |
| FreeCAD balsa pod rev B, replaced by the Fusion model (bal_params kept) | 37 | 35.6 | `design/cad_fuselage_balsa/Fuselage_revB_balsa.FCStd`, `design/cad_fuselage_balsa/README.md` |
| FreeCAD reservoir model; reservoir parts are in the Fusion model (res_params, stage A result, STL kept) | 32 | 2.6 | `design/cad_reservoir/README.md`, `design/cad_reservoir/Reservoir_revA.FCStd` |
| P12 saddles replaced by the laser saddles S1a..S2d | 2 | 0.1 | `design/cad_reservoir/stl/P12a_saddle1.stl`, `design/cad_reservoir/stl/P12b_saddle2.stl` |
| foam-block wing, studied and not adopted | 61 | 19.7 | `design/cad_revB/README.md`, `design/cad_revB/REVB_PLAN.md` |
| engineering notebooks; condensed into history/DESIGN_HISTORY.md (M3) | 10 | 0.2 | `design/logs/DESIGN_LOG.md`, `design/logs/fuselage_cad_log.md` |
| superseded studies; condensed into history/DESIGN_HISTORY.md (M3) | 13 | 3.0 | `design/studies/foam_block_wing.md`, `design/studies/printed_vs_balsa_calc.py` |
| rev A wing build video scripts | 4 | 0.1 | `design/video/make_video.py`, `design/video/narration.json` |
| weather download scripts; design inputs kept as numbers in the history (M3) | 3 | 0.0 | `design/weather_scripts/download.sh`, `design/weather_scripts/metar_stats.py` |
| rev A wing report | 1 | 0.0 | `docs/REPORT.md` |
| rev A wing website pictures | 25 | 2.0 | `docs/img/02_materials.jpg`, `docs/img/04_weigh.jpg` |
| rev A wing web page; a new landing page is written in M3 | 1 | 0.0 | `docs/index.html` |
| rev A wing build video (45 MB) | 3 | 46.8 | `docs/media/poster.jpg`, `docs/media/wing_build.en.vtt` |
| style of the rev A wing web page | 2 | 0.0 | `docs/style.css`, `tools/site_style.css` |
| rev A wing BOM data for the old web page | 1 | 0.0 | `tools/bom_data.py` |
| generator of the rev A wing web page | 1 | 0.0 | `tools/build_site.py` |

Also not carried over (never committed): SOLIDWORKS solver scratch (`*.CWR`, `*.gsz`, ...), `__pycache__`, Fluent logs, the user's uncommitted edit of `design/cad_fuselage_balsa/Fuselage_revB_balsa.FCStd`.
