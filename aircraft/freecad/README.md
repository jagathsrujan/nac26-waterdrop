# Rev C | FreeCAD Engineering & Manufacturing Package — 20 December 2026

**Status:** Digital engineering complete & verified (**0 overlaps, 0 multi-solid parts, 17 CalculiX FEA solves passing, fresh MIT AVL 3.52 + 6-DOF eigenmodes complete, 45 DXFs + 66 watertight STLs + 5 drawings audited**). **Prototype fabrication (kerf coupons, reservoir bench rig, witness coupons) APPROVED NOW; full production cutting & flight remain ON HOLD pending physical gate sign-offs** (see [`shop_revc/REVC_DECISION_TABLE.md`](../../shop_revc/REVC_DECISION_TABLE.md)).

Start with the native FreeCAD Rev C models:
- [`out/Aircraft.FCStd`](out/Aircraft.FCStd) — integrated 401-solid aircraft (`749.35 g` Main / `751.88 g` Qualifier empty; `1,745.35 / 1,747.88 g` full)
- [`out/Airframe.FCStd`](out/Airframe.FCStd) — 377 valid single-solid airframe (`708.59 g` reconciled dry at `CG X = 76.96 mm`)
- [`out/Payload.FCStd`](out/Payload.FCStd) — 24 valid single-solid removable reservoir (`40.76 g` Main / `43.29 g` Qualifier dry + `1,000.0 mL` water)

![Rev C Deployed Aircraft Detail](views/Aircraft_deployed_detail.png)
![Rev C Deployed Payload](views/Payload_deployed.png)

## Single Source of Truth & Verification Reports
- **Configuration:** [`aircraft/config_revc.json`](../config_revc.json) (`aircraft/lib/revc_config.py`) — feeds CAD, mass/inertia ledger, FEA, AVL, release physics, shop DXF/STL export, and technical drawings. Archival Rev B baseline snapshots preserved untouched in [`analysis/revB_baseline/`](../../analysis/revB_baseline/).
- **Payload & Release:** [`PAYLOAD.md`](PAYLOAD.md) & [`analysis/release/revc_release_results.json`](../../analysis/release/revc_release_results.json)
- **Structures & 3D CalculiX FEA:** [`analysis/structure/REVC_STRUCTURES.md`](../../analysis/structure/REVC_STRUCTURES.md) & [`analysis/structure/revc_cases/revc_fea_results.json`](../../analysis/structure/revc_cases/revc_fea_results.json)
- **Flight Dynamics & MIT AVL 3.52:** [`analysis/freecad_flight/REVC_FLIGHT_REPORT.md`](../../analysis/freecad_flight/REVC_FLIGHT_REPORT.md) & [`analysis/freecad_flight/revc_flight_results.json`](../../analysis/freecad_flight/revc_flight_results.json)
- **Shop-Approved Package (`shop_revc/`):**
  - Laser DXFs + Kerf Coupons: [`shop_revc/laser/`](../../shop_revc/laser/) (`227` parts on `45` sheets, `858` closed loops, inner-before-outer, grain arrows, `FS-1/2/3` `22 mm` + `R3`, zero side hexes, symmetric `BH`/`EF`, birch `S1B/S2B` `22×4 mm`)
  - Watertight STLs: [`shop_revc/print/`](../../shop_revc/print/) (`12` airframe PETG + `11` reservoir PETG/shims/funnel + `43` PLA jigs)
  - Technical Drawings: [`shop_revc/drawings/`](../../shop_revc/drawings/) (`DWG-01`–`DWG-05` in SVG + PNG)
  - BOM, Wiring, Checklist & Decision Table: [`BOM_REVC.md`](../../shop_revc/BOM_REVC.md), [`WIRING_AND_CHANNELS.md`](../../shop_revc/WIRING_AND_CHANNELS.md), [`BUILD_CHECKLIST_REVC.md`](../../shop_revc/BUILD_CHECKLIST_REVC.md), [`REVC_DECISION_TABLE.md`](../../shop_revc/REVC_DECISION_TABLE.md), [`SHOP_AUDIT.json`](../../shop_revc/SHOP_AUDIT.json)

## Reproduce Everything
Run the single master verification script from the repository root:

```sh
bash tools/verify_revc_all.sh              # full CAD + checks + payload + shop + AVL + drawings
bash tools/verify_revc_all.sh --with-fea   # also re-solves all 17 3D CalculiX 2.23 FEA cases
bash tools/verify_revc_all.sh --with-views # also re-renders neutral + deployed CAD views
```
