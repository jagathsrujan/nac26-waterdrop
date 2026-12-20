"""Generate review DXFs from native Rev C FreeCAD solids. Never reuse legacy loop files."""
import FreeCAD
from pathlib import Path
import airframe
import laser

OUT = Path(__file__).resolve().parent / "review_dxf"


def profile(p):
    shape = airframe.local_shape(dict(p, pockets=[])).removeSplitter()
    if len(shape.Solids) != 1 or not shape.isValid():
        raise ValueError(p["name"])
    z = shape.BoundBox.ZMin
    face, = [f for f in shape.Faces if abs(f.BoundBox.ZMax - z) < 1e-4]
    loops = []
    for wire in face.Wires:
        pts = wire.discretize(Deflection=0.015)
        assert (pts[-1] - pts[0]).Length < 1e-4
        xy = [(round(q.x, 4), round(q.y, 4)) for q in pts[:-1]]
        dedup = []
        for pt in xy:
            if not dedup or abs(pt[0] - dedup[-1][0]) + abs(pt[1] - dedup[-1][1]) > 1e-4:
                dedup.append(pt)
        if len(dedup) >= 2 and abs(dedup[0][0] - dedup[-1][0]) + abs(dedup[0][1] - dedup[-1][1]) < 1e-4:
            dedup.pop()
        assert len(dedup) >= 3
        loops.append(dict(outer=wire.isSame(face.OuterWire), pts=dedup))
    area = sum(
        (1 if lp["outer"] else -1)
        * abs(sum(a * d - b * c for (a, b), (c, d) in zip(lp["pts"], lp["pts"][1:] + lp["pts"][:1])))
        / 2
        for lp in loops
    )
    if abs(area - face.Area) > max(0.5, face.Area * 0.004):
        raise ValueError((p["name"], area, face.Area))
    return loops


def main():
    laser.OUT = str(OUT)
    laser.LOOPS.clear()
    for p in laser.laser_parts():
        try:
            laser.LOOPS[p["name"]] = profile(p)
        except Exception as err:
            raise RuntimeError(p["name"]) from err
    errors, sheets = laser.nest()
    ids = [p["name"] for s in sheets for p in s["parts"]]
    assert not any("DOES NOT FIT" in line for line in errors) and sorted(ids) == sorted(laser.LOOPS), errors
    for name, loops in laser.LOOPS.items():
        if name.startswith(("RO-", "RI-", "LO-", "LI-")):
            assert not any(len(lp["pts"]) == 6 and not lp["outer"] for lp in loops), name
        if name in ("FS-1", "FS-2", "FS-3"):
            windows = [lp["pts"] for lp in loops if not lp["outer"] and all(x > 0 for x, y in lp["pts"])]
            assert len(windows) == 2 and all(abs(min(x for x, y in pts) - 11.0) < 0.02 for pts in windows), name
    print(len(ids), "parts", len(sheets), "sheets")


if __name__ == "__main__":
    main()
