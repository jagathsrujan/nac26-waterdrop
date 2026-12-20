# Rev B | Build and verification plan for 3–4 January 2027

**20 December 2026 · HOLD production cutting and final reservoir printing.** Aim for a tested aircraft by 31 December. Reserve 1 January for repairs and retesting, 2 January for travel. These are proposed dates. Parts on hand, shop availability, travel and field access are unconfirmed. Move the whole schedule earlier if travel starts sooner. A missed check stays open even if the date passes.

Use the [sign-off log](BUILD_LOG.csv) with this plan. Appoint a build lead, a water-system lead and an experienced RC pilot responsible for flight readiness. One person can cover multiple roles. Record actual measurements, file revision, photos and reviewer for each check. If a part changes, repeat the affected checks. Keep already-made parts labelled by revision until inspected.

## 21 December | Start three jobs in parallel

- [ ] **Build lead** — confirm the latest organizer instructions, round order, reporting time, field restrictions and permitted tests against the selection email and rulebook. [RULES.md](RULES.md) is a working summary. Book laser, printer, Fusion access, a backup slot and a permitted test field with the pilot now.
- [ ] **Parts lead** — inventory bought, cut and printed items before ordering. Confirm supplier delivery dates. Weigh parts including leads and connectors. Measure the actual bottle profile, saddle spacing, motor mount, battery envelope and travel, servo horn sweep, boom diameters and receiver plugs against the model. Include the actual strap, gasket, vent flap, pins, fasteners and wiring in the fit check.
- [ ] **Water lead** — make a removable bench mock-up with the real bottle and a scrap floor opening. Check 1 L capacity with fittings installed, hatch access, removal for weighing, door clearance, latch alignment, vent orientation and separation from electronics. Start with paper templates and fit samples. Keep the aircraft dry.

Use [fixed masses](aircraft/FIXED_MASSES.md) and [key numbers](KEY_NUMBERS.md) for the intended configuration. Check DYS D2830 1000 KV, 3.17 mm adapter fit, 9 × 6E plastic prop, Skywalker 40A V2, 3S 1000 mAh pack, five MG90S servos, FS-iA6B and compatible transmitter. Verify actual component compatibility and ratings before use. Include extensions, spare props, spare servo, seals, pins and repair stock. Reserve 1.5 mm medium balsa and 1.5 mm birch ply. Confirm quantities after nesting.

## 21–22 December | Resolve the file conflicts before cutting

| ID | What is in the current files | Evidence required to clear the hold |
|---|---|---|
| A | In the [birch DXF](build-kit/laser/birch-ply_1.5mm_sheet01.dxf), FS-1 window edges at X 51 and 65 leave 14 mm. The [structural cases](KEY_NUMBERS.md) give the 14 mm option a margin of 0.86. | Measure 22 mm spokes on both FS layers in the final shop files. Check crossed grain, corner radii and actual thickness. The revised along-grain margin is 1.13, with a conservative across-grain value of 0.28. Require a mount review and representative test. |
| B | [Balsa sheet 33](build-kit/laser/balsa-medium_1.5mm_sheet33.dxf) has 42 six-vertex CUT contours on side parts. [Rev B parameters](aircraft/model/scripts/revb_params.py) disable side hexes. | Inspect every RO, RI, LO and LI panel for solid skins with required functional openings intact. Check mating tabs, grip reinforcement and grain direction. |
| C | [P11d cap](build-kit/print/reservoir/P11d_fill_cap.stl) has a 0.75 mm radius ring at (3, 0) mm. The source STL in aircraft/print_extra is identical. | Verify six Ø2 mm peripheral vents, working one-way flap, Ø14 mm outlet with 2 mm entry radius and assembled gasket squeeze 0.4 mm against [release parameters](aircraft/lib/res_params.py). Check the printed parts too. The bore and squeeze are unverified. |
| D | [BOM source](tools/build_kit/bom.py) and [step 24 source](tools/build_kit/steps.py) still specify 10 × 5. BOM receiver selection is stale. | Align generator inputs, shopping list, prop clearance, radio and performance model to the actual configuration. Recheck current draw and thrust for any substitution. |
| E | CG analysis uses 702.4 g empty. The current 708 g estimate includes manual allowances. Estimated empty/full CG of 82.1/80.9 mm is aft of the guide’s 80 mm target. | Update mass and moments with real components, film, glue and wiring. Verify battery travel can trim both states before fixing tray and stops. Review the intermediate drain path and forward control authority with the pilot. |

**Release procedure**

1. Resolve the Fusion rebuild stop after AIL-TE-R on the Windows PC. Check bodies, interference, fits and save views. Export fresh exact loops with aircraft/model/scripts/laser_loops.py in Fusion before running laser.py. Existing loops can carry old geometry into a new nest. Regenerate reservoir meshes separately. Copying the same STL will retain the old vent.
2. Update mass_summary.py outputs and regenerate key numbers. Confirm manual allowances disappear. Reconcile AVL, stability, release, CG and performance results on the same mass, CG and lift assumptions. Recheck [R6, R7 and R21](aircraft/REQUIREMENTS.md). Loaded stall is estimated at 9.22 m/s against the internal 9.0 m/s target at 1.05 kg/m³. Resolve by redesign or document a reviewed operating restriction and test decision before committing the wing. Gust capability remains unverified.
3. Rebuild the kit with tools/build_kit/make_build_kit.py. Inspect the final DXFs and slicer sections independently against A–E. Check part counts, duplicates, units, sheet sizes and layer assignments. Label one approved folder with date and revision. Withdraw old copies from the shop.
4. Cut only [kerf coupons](build-kit/laser/kerf-test/) and representative slot/tab samples in actual stock first. Verify 1:1 scale with calipers, firm fit without crushing, grain, clean edges and glue adhesion on scrap. Engrave labels, cut inner features before outlines and exclude SHEET. Check one former and a mating floor sample before releasing the batch.

## 22–23 December | Prove the water system before closing the pod

- [ ] With propulsion disconnected, test the complete outlet on a tray with dry paper under the seals. Fit the safety pin for handling. Fill with 1 L, hold for a proposed five minutes and tilt through expected attitudes. Require zero visible leaks and no unintended opening. Inspect cap, flange, door and bottle wall separately.
- [ ] Secure the rig. With the motor disconnected, check lock, unlock, reset and single-channel release. Run three consecutive full cycles each at 0° and 3° pitch as a proposed repeatability check. Record dry assembled mass, full mass, time from command, mass at 15 s and final mass. Residual equals final minus dry mass, with the same hardware and dry exterior. Use video or a collection scale to time drainage to within 2 g of final residual. Require ≤15 s and <10 g final residual on every run. Investigate binding, vent restriction or seal drag and repeat after changes. Level bench tests cannot clear the predicted 16.2 s at 0.8 g.
- [ ] Review the [front-stop analysis](analysis/structure/margins.md) with the team’s structural reviewer. Agree a guarded fixture, load directions, acceptance criteria and test method for a representative bonded mount using actual stock before testing. Check the nose-in and belly load paths separately. Reject cracks, delamination, slip, permanent set, leakage or valve contact. Repeat leak and removal checks. A static fit check cannot establish impact strength. Keep the flight article out of destructive tests.

## 23–28 December | Build only the assemblies that passed review

Use the corrected [24-step guide](build-kit/BUILD_GUIDE.md). Follow adhesive cure times. Photograph internal joints with a scale before covering them.

| Target | Work | Stop and inspect before proceeding |
|---|---|---|
| 23–24 Dec | Sort and weigh cut parts. Laminate sides, stop and formers flat. Prepare jigs and dry-fit pod, steps 1–8. | Match left/right panels, crossed plies, centreline, diagonals, tab fit and bottle clearance. |
| 24–26 Dec | Pod, firewall, boom cradles, hatch and saddles, steps 9–12. Build wing on cradles in parallel, steps 13–19. | Dry-fit motor, battery, receiver, plumbing and wiring. Inspect spars, web bonds, servo access and leads before top sheeting. Check parallel booms, symmetric wing and zero unintended twist. |
| 26–27 Dec | Tail, trial assembly and alignment, step 20. | Measure span ≤1,000 mm, intended 990 mm. Check 3° wing incidence against the design datum, tail square to wing, equal tip-to-tail diagonals, control clearance and wing retention. Weigh each assembly and review CG before covering. |
| 27–28 Dec | Cover, hinge, install linkages and electronics, steps 21–24. | Recheck warps after shrinking film. Verify neutral, secure hinges, no binding at full travel, protected wiring and repeatable battery location. Repeat installed leak, drain and removal checks with electronics isolated. |

## 29 December–2 January | Ground checks, flights and travel

- [ ] **29 Dec, ground** — weigh complete aircraft empty with reservoir and release, then full. Measure CG aft of the wing leading edge empty, partially filled and full. Resolve any aft-of-80 mm reading or unapproved forward balance before flight. Confirm calculated static margin ≥7% throughout. Mark battery position and secure it.
- [ ] **Prop removed** — verify radio setup, all control directions, neutral, measured throws against reviewed settings, simultaneous servo loads, range and failsafe per equipment manuals. Require throttle off and release retained on signal loss. Confirm receiver-only operation, no stabilization or automatic release. Use the [BMFA model checks](https://handbook.bmfa.org/13-general-model-safety) as supplementary guidance.
- [ ] **Power test** — experienced operator, suitable restrained thrust stand and clear propeller area. Record fresh-pack static thrust, current, voltage and temperature against component limits. Divide thrust in gram-force by measured empty mass in grams. Check venue T/W ≤1.5. The project uses ≤1.37 in Bengaluru as a screening value. Recheck at the venue. Resolve excess per organizer rules and repeat weight and CG checks.
- [ ] **30 Dec, first flights** — pilot signs off field permission, weather, launch and abort plan, clear flight area and crew roles. Start empty with reservoir installed. Land, inspect and log trim, controllability, battery use, joints and fasteners. Progress through reviewed partial fills only after checking CG and slosh for each. Stop on instability, damage, leaks, radio issues or inadequate launch control.
- [ ] **31 Dec, rehearsal** — progress to full-load flight and landing with water retained. Inspect again. Separately rehearse the pilot-commanded drop only at a permitted clear site after ≥30 s full-load flight, starting over the marked zone. Land within 3 min. Record remaining water, pitch change, battery use and post-landing inspection. Rehearse weighing and removal.
- [ ] **1 Jan** — weather or repair buffer. Retest every affected function. Pack tools, spare hardware, seals, matched props, charged radio equipment, battery transport provisions, registration and evidence. Confirm qualifier and main-round safety-pin procedures separately.
- [ ] **2 Jan and after transport** — inspect for warps, loose joints, water damage and linkage shifts. Repeat assembly, CG, radio, retention and leak checks before presenting for inspection.

If time slips, defer presentation work and cosmetic finishing. Keep the verification sequence. An unresolved mount, control, leak, balance or propulsion issue blocks flight. Contact the organizers about available options if the aircraft cannot be cleared.
