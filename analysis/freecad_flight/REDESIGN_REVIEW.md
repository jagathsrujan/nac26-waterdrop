# Rev B pre-redesign review · 20 December 2026

**Hold final manufacture and flight.** Steady flight is plausible in the six re-trimmed AVL cases. The evidence does not establish safe launch, recovery, gust tolerance, mount strength or a reliable release. The next design should resolve the load path and seal before the team commits to the final pod and wing. The [redesign prompt](../../ASTRA_REDESIGN.md) is the working brief.

## What the balance and force checks show

I re-summed the [individual FreeCAD part records](../../aircraft/freecad/out/) and their assembly-centred allowances. In mm from the wing leading edge, X aft, Y right, Z up, the estimated dry CG is **(80.40, 1.06, −44.52)** at **707.47 g**, full **(80.16, 0.44, −53.82)** at **1,703.47 g** with the aircraft level. Both include the safety pin. These estimates use the same catalogue masses and geometry as the build. Actual components, glue, straps, wiring, film and water motion can shift the result. The smaller X at full level than in the table is expected because the table accounts for pitch.

The [six fresh trim cases](README.md) and [24 additional fixed-control AVL solves](review.json) use the existing 990 × 280 mm wing deck, 1.15 kg/m³ and the safety pin fitted. All X values below are mm aft of the wing leading edge. Each CP is the intersection of the resultant aerodynamic force line with the Z = 0 datum in side view, including modeled drag. The wing columns sum both panels in the presence of the other surfaces. The neutral-elevator case holds the same lift coefficient by changing angle of attack. It is an unbalanced comparison at that instant.

| Water g | Speed m/s | Trim CG X | Wing CP X at trim | Aircraft CP X, elevator neutral | Aircraft CP X at trim | Neutral point X |
|---:|---:|---:|---:|---:|---:|---:|
| 996 | 14 | 80.45 | 104.6 | 65.62 | 80.45 | 116.49 |
| 747 | 14 | 81.59 | 111.4 | 56.89 | 81.58 | 116.14 |
| 498 | 14 | 79.90 | 120.5 | 44.60 | 79.90 | 115.89 |
| 249 | 14 | 77.60 | 133.7 | 25.96 | 77.59 | 115.67 |
| 0 | 14 | 80.40 | 155.5 | −5.85 | 80.40 | 115.48 |
| 0 | 11 | 80.40 | 123.2 | 40.89 | 80.40 | 115.82 |

**Interpretation.** The wing's resultant moves aft as lift falls. Opposing tail and wing moments can place an equivalent aircraft force line ahead of the leading edge. A trimmed aircraft CP near CG here is a consequence of constraining pitching moment to zero about (XCG, 0, 0). It supplies a sign and trim check. For longitudinal stability use pitching-moment slope and neutral-point margin. The minimum sampled margin after the quasi-static water correction is 10.75% of chord against 7%. CG peaks aft at 75% fill in these samples. The battery already sits at the modeled forward limit. Do not choose ballast from the CP column.

**Method.** With AVL standard axes (forward and down positive), geometry X aft, and zero reference height, Xcp = Xref + Cref × Cm/CZ. Wing CZ = −CL cos α − CD sin α using the FN panel coefficients on aircraft reference area. Repeating from Xref 0 and 100 mm changed the projected CP by less than 0.09 mm for the wing and 0.006 mm for the whole aircraft. These are numerical consistency checks only. The new design needs the actual vertical CG, thrust line, propwash, open door and changing fluid state in its force and moment balance. The current deck omits those effects. [NASA Glenn on center of pressure](https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/center-of-pressure/) explains why CP varies. The [MIT AVL primer](https://web.mit.edu/drela/Public/web/avl/AVL_User_Primer.pdf) describes the model assumptions, force axes and stability analysis.

## Flight and structural decisions

- **Stall and launch.** The full-load estimate is 9.24 m/s at 1.05 kg/m³ and 8.83 m/s at 1.15 kg/m³. At the current mass and area, 9 m/s at design density needs a trimmed CLmax of about 1.418 versus the estimated 1.346. Use the [UIUC SD7062 test discussion and data](https://m-selig.ae.illinois.edu/uiuc_lsat/Low-Speed-Airfoil-Data-V3.pdf#page=67) at matched Reynolds number and surface condition before trusting extrapolated section lift. The 7 m/s launch simulation reaches ground. The spiral indicator is below unity in every case. Verify dynamic modes with real inertia and account for propulsive effects. No simulated launch speed is a flight instruction.
- **Loads.** I reloaded the archived [SOLIDWORKS results](../structure/margins.md) linearly under unchanged supports and material assumptions. At 6 g ultimate, uniform half-wing load is 50.13 N, root moment 12.37 N·m and web shear allowable/stress 1.37. With 1,038.08 g of tank hardware and water assigned conservatively to the stop, 10 g × 1.5 gives 152.75 N. Minimum along-grain ratio is 1.13 and estimated cross-grain first-ply ratio is **0.278**. The latter uses 4% of the bending allowable as a proxy. It flags cracking risk and does not predict when the complete laminated part fails. The [USDA Wood Handbook, chapter 5](https://www.fpl.fs.usda.gov/documnts/fplgtr/fplgtr190/fpl_gtr190.pdf#page=100) describes directional properties and variability. See the [project assumptions](../optimisation/references.md) for how these were applied.
- **The FE geometry differs from the cut part.** [fea_cases.py](../structure/fea_cases.py) adds 2 mm corner fillets, omits edge notches and distributes load through a 0.5 mm pad. [pod.py](../../aircraft/model/scripts/pod.py) constructs the stop windows from rectangles intersecting a circle. The [installed check](../../aircraft/freecad/out/installed.json) finds 0.50 mm minimum bottle-to-FS-2 clearance. Confirm a real pad, contact area, tab loads, grain and actual window radii before crediting the stress result. This was a reanalysis of stored stress probes, not a fresh FEA solve.

## Release and manufacturing

- [Payload verification](../../aircraft/freecad/PAYLOAD.md) reproduced all 12 archived drain cases to within 0.01 s and the installed door cleared its sampled path through 150°. The new 1° extension first found door contact with the FL-M3 floor at **157°**, consistent with the angle in D-061. The ply doubler sits on the floor. Verify local impact, rebound and tab or seal damage. The linkage still has only 0.73 mm ideal excess axial travel and 2.64 mm lateral excursion.
- **The 2 mm gasket occupies a 2 mm gap.** The model therefore provides zero nominal compression. Rebuild the dimensional chain and test the actual foam. [Rogers’ compression-force guidance](https://www.rogerscorp.com/blog/2024/the-ultimate-guide-to-compression-force-deflection-free-tool) explains why geometry and measured force-deflection data matter. Its products do not supply properties for the team's EVA.
- The Python check now follows the lower rim edge at either pitch sign. The [extended cases](../../aircraft/freecad/out/installed.json) predict **9.82 g** including estimated wall film at −3° against a target below 10 g. At level attitude the rounded outlet takes **14.26 s at 1 g** and **16.18 s at 0.8 g**, before actuation delay. At 14 m/s, nominal drain alone spans about 200 m of still-air travel. Confirm field boundaries and actual organizer scoring. Partially filled tanks need transient checks beyond equilibrium calculations, as illustrated by [NASA SP-106](https://ntrs.nasa.gov/citations/19670006556).
- I repeated the installed-pair, control-motion and DXF checks. The installed pair screen found no payload–airframe overlap above 0.001 mm³ at neutral. The [separate airframe list](../../aircraft/freecad/out/Airframe_check.json) still has 12 unresolved pairs. The 45 review sheets contain 226 parts, 856 closed CUT contours and two 22 mm stop layers. The legacy kit remains unsuitable for production. Physical range, control and failsafe checks should follow the equipment manuals and applicable local rules. The [BMFA model checklist](https://handbook.bmfa.org/13-general-model-safety) is a supplementary reference.

## Reproduce

Use the [project FreeCAD environment](../../aircraft/freecad/README.md#rebuild), Python with NumPy and AVL 3.52. This run used the executable under /tmp/nacavl, which may disappear. From the repository root, set AVL to a verified local executable, then run the following.

```sh
"$FC" analysis/freecad_flight/verify.py --avl "$AVL"
"$FC" analysis/freecad_flight/review.py "$AVL"
"$FC" aircraft/freecad/verify_payload.py
"$FC" aircraft/freecad/installed.py
"$FC" aircraft/freecad/check.py Aircraft
"$FC" aircraft/freecad/sweep.py Airframe Payload Aircraft
uv run --with shapely python aircraft/freecad/audit_dxf.py
```

This review is a dated baseline. Rerun on each revision, adapting the hard-coded Rev B geometry, material assumptions and case names before interpreting the new output.
