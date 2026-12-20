"""Read back nested R12 DXF files (supports review_dxf/ or shop_revc/laser/). Requires Shapely 2."""
import json
import re
import sys
from pathlib import Path
from shapely.geometry import Polygon, box


def audit(folder: Path, nesting_name: str):
    sheets = json.loads((folder / nesting_name).read_text())
    parts = {}
    checks = {}
    bridges = {}
    for sheet in sheets:
        raw = (folder / sheet["file"]).read_text()
        assert "$INSUNITS\n70\n4\n" in raw
        boundary = box(0, 0, *sheet["sheet"])
        raw_polys = []
        for loop in raw.split("POLYLINE\n8\nCUT\n")[1:]:
            assert loop.startswith("66\n1\n70\n1\n")
            xy = re.findall(r"VERTEX\n8\nCUT\n10\n(.*)\n20\n(.*)\n", loop)
            poly = Polygon([(float(x), float(y)) for x, y in xy])
            assert poly.is_valid and boundary.contains(poly), (sheet["file"], poly.bounds)
            raw_polys.append(poly)
        outers = [i for i, p in enumerate(raw_polys) if not any(j != i and q.contains(p) for j, q in enumerate(raw_polys))]
        objects = []
        for oi in outers:
            o = raw_polys[oi]
            inners = [p for j, p in enumerate(raw_polys) if j != oi and o.contains(p)]
            objects.append([o] + inners)
        for i in range(len(objects)):
            for j in range(i + 1, len(objects)):
                assert objects[i][0].disjoint(objects[j][0]), sheet["file"]
        for item, polys in zip(sheet["parts"], objects, strict=True):
            key = item["name"]
            assert key not in parts
            parts[key] = len(polys)
            if key.startswith(("RI-", "RO-", "LI-", "LO-")):
                assert all(not (len(poly.exterior.coords) == 7 and poly.area < 120.0) for poly in polys[1:]), key
            if key in ("FS-1", "FS-2", "FS-3"):
                wins = sorted(polys[1:], key=lambda q: q.area)
                if len(wins) == 5:
                    wins = wins[:4]
                assert len(wins) == 4
                bnds = [w.bounds for w in wins]
                widths = []
                for k in (0, 1):
                    right = sorted(w[k] for w in bnds)[2]
                    left = sorted(w[k + 2] for w in bnds)[1]
                    widths.append(round(right - left, 3))
                checks[key] = widths
                assert widths == [22.0, 22.0], (key, widths)
                assert min(len(w.exterior.coords) - 1 for w in wins) >= 12, f"{key} missing R3 fillets"
            if key.startswith(("S1BR-", "S1BL-", "S2BR-", "S2BL-")):
                assert sheet["material"] == "birch ply", key
                diff = polys[0].envelope.difference(polys[0])
                arch = max(diff.geoms, key=lambda g: g.area) if hasattr(diff, "geoms") else diff
                ab = arch.bounds
                adims = sorted([round(ab[2] - ab[0], 2), round(ab[3] - ab[1], 2)])
                assert adims == [5.5, 22.0], (key, adims)
                bridges[key] = adims
    assert len(checks) == 3 and len(bridges) == 8, (checks, bridges)
    print(f"{folder}: {len(parts)} parts, {len(sheets)} sheets, {sum(parts.values())} closed loops, FS={checks}, bridges={len(bridges)}")


if __name__ == "__main__":
    base = Path(__file__).resolve().parent
    if len(sys.argv) > 1 and sys.argv[1] == "shop":
        audit(base.parents[1] / "shop_revc" / "laser", "nesting_revc.json")
    else:
        audit(base / "review_dxf", "nesting.json")
