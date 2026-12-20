# Water-drop RC aircraft — NAC 2026-27

**Current design review · 20 December 2026** — [FreeCAD aircraft, airframe and payload](aircraft/freecad/README.md) · [Flight review](analysis/freecad_flight/README.md) · [Build plan](BUILD_PLAN.md).
Production cutting, final printing and flight remain on hold. The older kit and abstract use the archived geometry and estimates.

A hand-launched electric model aircraft that carries **1 litre of water** in a sealed, removable bottle and drops it
on one command from the pilot. Built for the **Boeing National Aeromodelling Competition 2026-27, zonal round
(IIT Madras zone)**. The score is the water mass × 100 / the empty mass, so the aircraft is as light as it can be
while still surviving every flight.

The current design, **rev B**, is a laser-cut balsa aircraft: about **708 g empty, score about 141** (estimates until
the parts are weighed; all numbers in [`KEY_NUMBERS.md`](KEY_NUMBERS.md)).

![Rev B: balsa wing, balsa pod, twin carbon booms, cruciform tail](aircraft/freecad/views/Aircraft_iso.png)

## Start here

| I want to… | Go to |
|---|---|
| Know the numbers (dimensions, mass, score, speeds, margins) | [`KEY_NUMBERS.md`](KEY_NUMBERS.md) |
| Check the design against the rules | [`RULES.md`](RULES.md), [`aircraft/REQUIREMENTS.md`](aircraft/REQUIREMENTS.md) |
| Know why it is built this way | [`history/DESIGN_HISTORY.md`](history/DESIGN_HISTORY.md), [`history/DECISIONS.md`](history/DECISIONS.md) |
| Inspect the FreeCAD assembly | [Aircraft.FCStd](aircraft/freecad/out/Aircraft.FCStd) |
| Understand the archived model | [`aircraft/model/README.md`](aircraft/model/README.md) |
| Consult the older build guide | [`build-kit/`](build-kit/) (laser DXF, STL, BOM PDF, build guide) and the 3D build game, [`docs/build-game/index.html`](docs/build-game/index.html) (works offline) |
| See the analysis | [`analysis/`](analysis/): aerodynamics (AVL), structure (FEA), optimisation; [`analysis/TOOLS.md`](analysis/TOOLS.md) |
| Ask a coding agent about the build | [`ASK_AN_AGENT.md`](ASK_AN_AGENT.md) |
| Continue the work with any coding agent | [`AGENTS.md`](AGENTS.md) (rules, setup), then [`HANDOFF.md`](HANDOFF.md) (status, next steps) |
| Read the abstract | [`abstract/out/NAC26_Abstract.pdf`](abstract/out/NAC26_Abstract.pdf), built by `python abstract/make_abstract.py` |
| See the plan for the abstract | [`history/NEW_WORKSPACE_PLAN.md`](history/NEW_WORKSPACE_PLAN.md) |

## The aircraft

| Part | What it is |
|---|---|
| **Wing** | 990 mm span, 280 mm chord, SD7062. Laser-cut balsa ribs, carbon-capped spar, sheeted D-box. MG90S servo in each wing for the ailerons. On top of the pod on rubber bands at +3°. |
| **Pod** | Laser-cut balsa box laminated from one 1.5 mm balsa stock, birch-ply grip zone and 22 mm front-stop spokes, solid sides; open at the top so the bottle lifts out. |
| **Water reservoir** | A 1 L PET bottle lying along the pod on the CG, in laser-cut saddles, with a flanged outlet and a trap door that one servo opens. Filled in place under the nose hatch. |
| **Tail** | Two Ø10 carbon tubes to a cruciform built-up balsa tail (fin, stabiliser, elevator, rudder). |
| **Electronics** | DYS D2830 1000 KV motor, 9 × 6 prop, 40 A ESC, 3S 1000 mAh battery, 5 × MG90S servos. |
| **Jigs** | Printed PLA jigs on a pinned, printed jig base: every pod part drops onto pins, no measuring. |

| | |
|---|---|
| ![Pod](aircraft/model/img/pod_iso.png) | ![Wing structure](aircraft/model/img/wing_structure_iso.png) |
| ![Jig base](aircraft/model/img/jig_base_iso.png) | ![Tail](aircraft/model/img/tail_iso.png) |

## Folders

| Folder | Contents |
|---|---|
| [`aircraft/`](aircraft/) | The model ([`model/`](aircraft/model/)), its parameter library ([`lib/`](aircraft/lib/)), printed parts kept from the earlier models, bought parts and their masses, requirements |
| [`analysis/`](analysis/) | Aerodynamics, structure, optimisation, airfoil and sizing studies, with their scripts and results |
| [`build-kit/`](build-kit/) | Generated: only what a builder needs |
| [`docs/`](docs/) | Generated: 3D build game, BOM checklist, build-kit zip |
| [`history/`](history/) | Design history, decisions, how this workspace was made from the old one |
| [`tools/`](tools/) | Build-kit generator, Fusion bridge, key-numbers generator |
| [`abstract/`](abstract/) | The competition abstract: generator, figures, output PDF and the analysis webpage source |

## Rebuilding the model

Use the [FreeCAD procedure](aircraft/freecad/README.md#rebuild) for the current review. Shared parameters remain under aircraft/lib and aircraft/model/scripts. The pictures of the individual components above are archival.

## Regenerating the archived kit and abstract inputs

```powershell
python tools/make_key_numbers.py
```

```powershell
python tools/build_kit/make_build_kit.py
```

Plain Python 3 (Chrome or Edge for the BOM PDF). The archived model used Fusion through
[`tools/fusion_bridge/`](tools/fusion_bridge/) (see [`aircraft/model/README.md`](aircraft/model/README.md)).

The earlier work (wing rev A, the foam-block wing, the printed pod, the reservoir model, the stage notebooks) is in
the old repository at tag [`archive/pre-migration-2026-11-27`](https://github.com/jagathsrujan/water-drop-rc-wing/tree/archive/pre-migration-2026-11-27).
