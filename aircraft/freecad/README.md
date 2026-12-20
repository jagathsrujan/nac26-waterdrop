# Rev B | FreeCAD engineering review, 20 December 2026

**Hold production and flight.** Start with the [installed aircraft](out/Aircraft.FCStd), [airframe](out/Airframe.FCStd) or [removable payload](out/Payload.FCStd). Use the [payload review](PAYLOAD.md), [six flight cases](../../analysis/freecad_flight/README.md) and [build plan](../../BUILD_PLAN.md) to decide what needs retesting.

![Airframe](views/Airframe_iso.png)
![Installed reservoir and selected supports, surrounding parts hidden](views/Aircraft_detail.png)

## What changed

The build uses FreeCAD and the existing Python definitions in [aircraft/lib](../lib) and [model/scripts](../model/scripts). The geometry is script-parametric. Select individual Part features to read their part ID, material and estimated grams. For dimensions, edit the source parameters and rebuild. Changes in the standalone documents do not propagate to the combined snapshot automatically. No Fusion application, bridge or exported solid is needed. The prior F3D and STEP archive in this checkout were Git LFS pointers. The archived Fusion body ledger supplies material assignments and a comparison baseline. The archived jig and manufacturing kit remain separate.

In the tree, select **Review angles (deg)** and change one value at a time. Zero restores neutral. These rigid rotations leave rods, pins, water and flexible hinges stationary. For door inspection hide the safety pin, latch and water. The independent door test removes the safety pin and retracts the latch. Do not save a deflected document over the neutral baseline. The controls model motion for inspection and cannot establish available servo torque, travel under load or safe throws.

| Assembly | Scope | Estimated mass | X aft of wing leading edge |
|---|---|---:|---:|
| [Airframe](out/Airframe.json) | 379 features, 382 solids, includes release servo, saddles and electronics | 665.39 g | 79.88 mm |
| [Reservoir hardware](out/Payload.json) | 23 solids, includes safety pin | 42.08 g | 88.66 mm |
| [Aircraft empty](out/balance.json) | Dry, all hardware fitted | 707.47 g | 80.40 mm |
| Water at level attitude | 1,000 mL | 996 g | 79.98 mm |
| [Aircraft full](out/balance.json) | 403 features, 406 solids | 1,703.47 g | 80.16 mm |

The new estimate uses volume centroids, material densities from the project model, catalogue equipment masses from p2_cg, estimated assembly-centred film, glue and hardware from mass_summary, and [payload assumptions](PAYLOAD.md). The 22 mm front stop and solid side layers are in the solids. No extra M4 mass correction was added. Wiring, adhesives, print infill, purchased components and real bottle shape need weighing or measurement. The prior abstract and KEY_NUMBERS.md describe the earlier estimate. The new ledger is provisional until verified. See [material references](../../analysis/optimisation/references.md).

## Verification and unresolved findings

- **Migration.** The [comparison](out/fusion_comparison.json) matched all 379 installed airframe labels, grouping secondary bodies with their parent. Every measured extent fits inside the corresponding archived box to 0.05 mm. 111 tighter boxes differ on one or more faces, primarily wing parts and the 9-inch prop envelope. Bounding boxes alone cannot prove geometry equivalence. Both tip-cap offset windows had a reversed loop at the nose. The FreeCAD builder trims the crossing. Inspect the tip pieces before nesting approval.
- **Airframe.** Span 990 mm, length 996 mm. The [pair check](out/Airframe_check.json) found 12 internal overlaps above 0.001 mm³ among 1,446 candidate pairs. Inspect all listed interfaces, especially the battery against FL-N1 (0.537 mm³), rod ends, skin exits and front-stop ledges. A small overlap volume does not imply an acceptable fit. NOSE-RING and SERVO-MOUNT have separate solids with minimum gaps of 0.4 and 0.9 mm respectively. Resolve attachment before printing. The existing joint sampler found zero mismatches across 14 dovetails.
- **Motion.** The [surface screen](out/sweep.json) found no intersections above 0.001 mm³ at ±5°, ±10° and ±15° one surface at a time. It excludes hinge strips, pushrods, rod ends and Z bends. Verify physical bevels, slits, linkage travel, backlash, simultaneous movement and clearance under load.
- **Installation.** [41 internal payload pairs](out/Payload_check.json) and [139 airframe-to-payload pairs](out/Aircraft_check.json) with overlapping boxes had no volume intersections above 0.001 mm³. The sampled door sweep cleared the airframe. No tolerance stack, vibration, extraction path or dynamic hose and linkage validation is implied. The modeled seal has zero nominal squeeze. Correct that first, then repeat the pull, leak and drain tests. See [PAYLOAD.md](PAYLOAD.md).
- **Structure.** Existing [FEA](../../analysis/structure/margins.md) covers selected cases. The 22 mm stop has 1.13 along-grain margin and 0.28 conservative across-grain first-ply margin. Review the actual bonded mount and test a representative article. No fresh structural or CFD solution was run.
- **Flight.** [AVL and drain review](../../analysis/freecad_flight/README.md) uses the existing Rev B aerodynamic deck with the new masses, varying water centroid and re-trimmed conditions. Check the missed X ≤80 mm target, limited forward battery travel, loaded stall, launch sensitivity, spiral response and low-fill negative pitch before flight. Test the actual airframe and water system progressively.
- **Exchange.** All [382 airframe](out/Airframe_solids.json) and [24 payload](out/Payload_solids.json) native solids passed individual OCCT Boolean checks. ShapeForge local ECO read 406 STEP solids. PRECISION rejected the airframe compound with a face self-intersection. Individual STEP checks also flagged curve-on-surface errors on 10 payload solids. The temporary STEP files are excluded from version control. Keep them out of fabrication.

## Review cut files

[review_dxf](review_dxf/) contains 226 parts on 45 sheets, measured in mm. Readback found 856 closed CUT loops, both front stops at 22 mm in both directions and no six-sided lightening cuts in the side panels. The DXFs use through cuts only. Partial-depth hinge pockets need separate work. Engraving is on a separate layer and adds no material removal to the mass estimate. Do not mix these files with older sheet numbers in build-kit. Require independent drawing review, material measurements, kerf and first-article checks before production.

## Rebuild

Use a separate Python process with FreeCAD, FreeCADGui and NumPy. The GUI exporter uses its own window and exits after closing its documents. Tested on macOS with FreeCAD 26.3. From this folder, run with assertions enabled. Regenerate the neutral snapshots before checking them.

```sh
D=/Applications/FreeCAD.app/Contents/Resources
export PYTHONPATH="$D/lib"
FC="$D/bin/python"
"$FC" build.py Airframe --step
"$FC" build.py Payload --step
"$FC" check.py Airframe
"$FC" check.py Payload
"$FC" build.py Aircraft
"$FC" check.py Aircraft
"$FC" compare.py
"$FC" solid_check.py
"$FC" sweep.py Airframe Payload Aircraft
"$FC" verify_payload.py
"$FC" profiles.py
uv run --with shapely python audit_dxf.py
"$FC" views.py Airframe Payload Aircraft
PYTHONPATH="$D/lib:../lib" "$FC" ../model/scripts/check_joints.py
"$FC" ../../analysis/freecad_flight/verify.py
```

For fresh flight solves add `--avl /path/to/avl` to the last command. For optional STEP checks use `node "$HOME/Documents/shapeforge/src/cli.mjs" local components.json` and repeat with `--profile PRECISION`. Review all findings even when a script exits successfully. The interference and solid reports record failures for inspection.
