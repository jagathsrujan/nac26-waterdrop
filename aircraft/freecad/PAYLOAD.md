# Rev B reservoir | FreeCAD verification

**Hold for sealing and physical validation.** The closed outlet seat is 2.000 mm above the flap. The uncompressed gasket is also 2.0 mm thick. The FreeCAD dimension chain therefore provides **zero nominal squeeze**. The archived [release calculations](../../analysis/release/results.json) assume 0.4 mm squeeze for a 5.22 N nominal preload. Their 2.71 nominal seal margin at 10 g cannot be credited here. Even that study reports 0.62 at minimum preload. Resolve the gap, material compression curve and tolerances together. Recalculate pin pull, servo reserve and seal force, then repeat the wet tests before accepting the revision.

## Reproduce

Run [verify_payload.py](verify_payload.py) with the same FreeCAD Python environment used for the build, NumPy installed and assertions enabled. It constructs [payload.py](payload.py) independently, reads the archived drain cases and includes the saved Airframe.FCStd in the sweep when available. Rebuild that file before repeating the integrated check after airframe edits.

## Geometry and installation

| Check | Result on 20 December 2026 |
|---|---|
| Closed assembly | 23 hardware solids and one water solid valid. No pairwise internal intersection above 0.001 mm³. |
| Cavity | 1,011.592 mL within the estimated bottle profile after flange displacement, excluding water in port passages. About 11.6 mL spare. |
| Water | 1,000.000 mL at level attitude, estimated 996 g. Centroid X 79.982 mm, Z −60.430 mm in wing coordinates. |
| Hardware | Estimated 42.079 g, including the 0.717 g removable safety pin. Release servo, wooden saddles and front stop belong to the airframe mass ledger. |
| Vent | Six Ø2 mm circular passages give 18.85 mm² before flap restrictions. The centre stem hole contributes no credited vent area. |
| Outlet | Ø14 mm bore with a 2 mm mouth fillet. Actual discharge coefficient remains unknown. |
| Door | With safety pin removed and latch withdrawn 12 mm, no sampled flap or EVA overlap above 0.001 mm³ through 150° in 5° increments against plate, inner flange, nut, latch, reference floor and saved airframe. This discrete check does not establish continuous clearance or stop strength. |
| Servo | A ±45° sweep gives 12.728 mm ideal axial travel for 12 mm requested. Check the 2.636 mm transverse excursion, backlash, retaining bends and connector flex against the real installation. |

The model uses [reservoir dimensions and estimated densities](../lib/res_params.py), [rev B overrides](../model/scripts/revb_params.py) and the actual model base station. Estimated dry masses use full material density for solids, 20 g bottle and 2 g original cap as a provisional split of the 22 g estimate, and 1.5 g per strap. Weigh all components, including fasteners and flag. The servo shaft is counted in the bought servo. Threads, cap engagement, saddle contours, shoulder, pockets, shaft, snap and wire ends are simplified. The strap solids represent upper wraps only. Check the real lower routing and bridge openings with the actual strap. The flag and ground funnel are outside this flight assembly. No shop STL or DXF was replaced by this check.

## Drain verification

The independent calculation integrates time over water volume using 0.25 mm axial slices and a 0.025 mm level grid. It follows the [MATLAB study](../../analysis/release/release_analysis.m) for the 50 Pa assumed vent opening pressure, vent loss, free-surface weir and flow coefficients. It reproduces all 12 standard cases within 0.01 s and 0.01 g of archived puddle masses. Both calculations idealize the inner profile and omit fitting displacement in the flow calculation. These are predictions with shared assumptions.

| Rounded entry, assumed Cd 0.8 | Time to within 2 g of remaining puddle | Puddle before estimated wall film |
|---|---:|---:|
| 1 g, level | 14.26 s | 2.79 g |
| 1 g, 3° nose up | 12.94 s | 5.38 g |
| 0.8 g, level | **16.18 s** | 2.79 g |
| 0.8 g, 3° nose up | 14.71 s | 5.38 g |

The 0.8 g level case misses the 15 s design target. A sharp-entry coefficient of 0.6 also gives 17.15 s at 1 g level. Wall film adds about 1.2 g in the archived estimate. These times exclude command and door delays. Check the fitted reservoir with the [wet test plan](../../BUILD_PLAN.md), including 1 L capacity, retention, no leakage, measured drain time, residual, power-loss behaviour and repeatable reset. The model cannot establish leak tightness, flight loads or release reliability.
