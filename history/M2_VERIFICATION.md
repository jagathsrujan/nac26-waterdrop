# M2 — the moved workspace gives the same results

Checked 2026-11-27, after the move from `water-drop-rc-wing` (tag `archive/pre-migration-2026-11-27`). Every tool was
run from this repository's paths and compared with the files copied from the archive.

| Check | How | Result |
|---|---|---|
| Part data | `kit_data.build_registry()` | 472 parts |
| Mass | `aircraft/model/scripts/mass_summary.py` | 692 g, score 143.9 (same) |
| Build kit | `python tools/build_kit/make_build_kit.py` | 0 check problems; game data, BOM data, guides, DXF / STL copies byte-identical (PDF and zip differ only by timestamps) |
| Laser sheets | `laser.py` | 45 sheets, nesting and cut list byte-identical |
| AVL | `make_avl.py`, then `run_avl.py --mass-empty 702.6 --xcg 81` (AVL 3.52) | `results.json`, 53 raw outputs and 4 figures byte-identical |
| FEA case files | `fea_cases.py --mass-empty 702.6` | identical, except `front_stop_nose_in.json`, which predates the `sheets` field (stale before the move; the reported result is kept) |
| Fusion (live) | `tools/fusion_bridge/check_build.py` in a new design: RO-NL, RO-NU, FL-M2, FL-M3, RI-M2G | volume and bounding box identical to `check/bodies.json` (0.000 %, 0.00 mm); built from `aircraft/model/scripts` |
| SOLIDWORKS Simulation (live) | `run_fea.ps1 cases/spar_n6.json` (n = 6, 49.99 N) | solved in 43 s. Mesh 164 774 nodes (was 164 863: the mesher is not exactly repeatable). Peak cap compression / tension, web shear and tip deflection within 0.5 %; the opposite-sign peaks at the clamped root face (a boundary artefact, not used in `margins.md`) moved up to 7 %. `margins.md` regenerates byte-identical. The committed results are kept. |

Found while checking (not caused by the move):
- `fea_cases.py` and `run_avl.py` default to 708 g empty; the reported results use 702.6 g. Use one value (M3).
- The committed `analysis/aero/avl/revB.avl` has the CG at X 81 (written by `run_avl.py --xcg 81`); `make_avl.py`
  alone writes X 80.

Not checked here: a full rebuild of the aircraft in Fusion (`build_all.py` closes every open document without saving),
Flow Simulation (no CFD run exists yet; M4).
