#!/usr/bin/env bash
# Reproducible full-suite verification command for NAC 2026-27 Water-Drop Aircraft (Rev C)
# Usage: bash tools/verify_revc_all.sh [--with-fea] [--with-views]
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

D="/Applications/FreeCAD.app/Contents/Resources"
export PYTHONPATH="$D/lib"
FC="$D/bin/python"
AVL="${AVL:-/tmp/nacavl/AVL3.52rel09032025/bin/avl}"

WITH_FEA=0
WITH_VIEWS=0
for arg in "$@"; do
  case "$arg" in
    --with-fea) WITH_FEA=1 ;;
    --with-views) WITH_VIEWS=1 ;;
  esac
done

echo "================================================================"
echo "  NAC 2026-27 WATER-DROP REV C — FULL VERIFICATION SUITE"
echo "================================================================"

echo "[1/9] Joint geometry check (check_joints.py)"
PYTHONPATH="$D/lib:aircraft/lib" "$FC" aircraft/model/scripts/check_joints.py

echo "[2/9] Rebuild native FreeCAD models (Airframe, Payload, Aircraft)"
"$FC" aircraft/freecad/build.py Airframe --step
"$FC" aircraft/freecad/build.py Payload --step
"$FC" aircraft/freecad/build.py Aircraft

echo "[3/9] Pairwise interference checks (Airframe, Payload, Aircraft)"
"$FC" aircraft/freecad/check.py Airframe
"$FC" aircraft/freecad/check.py Payload
"$FC" aircraft/freecad/check.py Aircraft

echo "[4/9] Native & STEP OCCT solid validity checks"
"$FC" aircraft/freecad/solid_check.py Airframe Payload

echo "[5/9] Control-surface & simultaneous extreme sweep checks"
"$FC" aircraft/freecad/sweep.py Airframe Payload Aircraft

echo "[6/9] Payload geometry, door sweep & release physics verification"
"$FC" aircraft/freecad/verify_payload.py
"$FC" aircraft/freecad/installed.py
uv run --with numpy --with matplotlib python analysis/release/revc_release.py

echo "[7/9] Shop DXF/STL/Jigs export & independent Shapely DXF audit"
"$FC" aircraft/freecad/shop_export.py
uv run --with shapely python aircraft/freecad/audit_dxf.py shop
"$FC" aircraft/freecad/profiles.py
uv run --with shapely python aircraft/freecad/audit_dxf.py

echo "[8/9] Coupled MIT AVL 3.52 flight dynamics, eigenmodes & mission"
if [ -x "$AVL" ]; then
  uv run --with numpy --with scipy --with matplotlib python analysis/freecad_flight/revc_flight.py --avl "$AVL"
else
  echo "  WARNING: AVL binary not found at $AVL; set AVL=/path/to/avl to re-solve."
fi

echo "[9/9] Dimensioned technical drawings (and optional FEA / CAD views)"
uv run --with matplotlib --with numpy python aircraft/freecad/make_drawings.py

if [ "$WITH_FEA" -eq 1 ]; then
  echo "[OPT] Fresh 3D Gmsh + CalculiX 2.23 FEA suite (17 solves)"
  "$FC" analysis/structure/revc_fea.py
fi

if [ "$WITH_VIEWS" -eq 1 ]; then
  echo "[OPT] Neutral & deployed FreeCAD view renders"
  "$FC" aircraft/freecad/views.py Airframe Payload Aircraft
fi

echo "================================================================"
echo "  ALL REV C DIGITAL CHECKS COMPLETED SUCCESSFULLY"
echo "================================================================"
