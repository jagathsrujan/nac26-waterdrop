"""Rev C airframe and installed hardware in FreeCAD. Coordinates in mm.

Use build() for global shapes, build_with_meta() for shapes + Rev C part metadata,
and local_shape(p) for one flat part in the laser drawing frame.
Labels are DXF engravings only, not material removal.
"""
from pathlib import Path
import sys
import FreeCAD as App
import Part

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import paths
paths.setup()
import lam
import linkage
import pod
import wing
import tail
import wing_params

V = App.Vector

MAT_MAP = {
    "balsa_med": "Balsa medium",
    "balsa_light": "Balsa medium",
    "balsa_hard": "Balsa medium",
    "liteply": "Balsa medium",
    "ply": "Birch ply",
    "petg": "PETG",
    "carbon": "Carbon",
    "steel": "Steel",
    "birch": "Birch dowel",
    "pet": "PET bottle",
    "eva": "EVA",
    "elec": "Electronics (lumped)",
}


def _family(name, group):
    if group == "Wing_Aileron" and not name.startswith("HINGE-"):
        return "Aileron-R" if name.endswith("-R") else "Aileron-L"
    if name.startswith(("ELEV-", "HORN-E", "JOINER")):
        return "Elevator"
    if name.startswith(("RUDDER", "HORN-R")):
        return "Rudder"
    if group == "Electronics":
        return "Electronics"
    if group.startswith("Pod_"):
        return "Pod"
    if group.startswith("Wing_"):
        return "Wing"
    if group.startswith("Tail_"):
        return "Tail"
    raise ValueError("Unmapped airframe family for %s (%s)" % (name, group))


def _bbox_overlap(a, b, tol=1e-6):
    return (min(a.XMax, b.XMax) - max(a.XMin, b.XMin) > tol
            and min(a.YMax, b.YMax) - max(a.YMin, b.YMin) > tol
            and min(a.ZMax, b.ZMax) - max(a.ZMin, b.ZMin) > tol)


def _prism(profile, lo, hi):
    if profile[0] == "circle":
        _, x, y, r = profile
        return Part.makeCylinder(r, hi - lo, V(x, y, lo))
    points = []
    for x, y in profile:
        p = V(x, y, lo)
        if not points or (p - points[-1]).Length > 1e-6:
            points.append(p)
    if (points[0] - points[-1]).Length < 1e-6:
        points.pop()
    wire = Part.makePolygon(points + [points[0]])
    return Part.Face(wire).extrude(V(0, 0, hi - lo))


def _subtract(s, tools):
    cuts = [t for t in tools if _bbox_overlap(s.BoundBox, t.BoundBox)]
    return s.cut(cuts) if cuts else s


def _tip_window(points):
    """Trim the inverted nose of the offset window at the first crossing.

    This removes a 0.149 mm² reversed loop from the 10 mm inset. Keeping
    both lobes would leave a point contact on the inner edge of the ring.
    """
    for i, (a, b) in enumerate(zip(points, points[1:])):
        dx, dy = b[0]-a[0], b[1]-a[1]
        for j in range(i+2, len(points)-1):
            c, d = points[j:j+2]
            ex, ey = d[0]-c[0], d[1]-c[1]
            det = dx*ey - ex*dy
            if abs(det) < 1e-12:
                continue
            u, v = c[0]-a[0], c[1]-a[1]
            t, r = (u*ey-v*ex)/det, (u*dy-v*dx)/det
            if 0 < t < 1 and 0 < r < 1:
                x, y = a[0]+t*dx, a[1]+t*dy
                if any(pt[0] > x+1e-6 for pt in points[i+1:j+1]):
                    raise ValueError("Unexpected crossing in tip cap")
                return points[:i+1] + [(x, y)] + points[j+1:]
    return points


def local_shape(p):
    """Construct one lam.flat part, including slots, pockets and joins."""
    lo = p.get("z0", 0.0)
    hi = lo + p["t"]
    s = _prism(p["outline"], lo, hi)
    cutters = p["cutters"]
    if p["name"].startswith("W-TIPCAP-"):
        cutters = [_tip_window(c) for c in cutters]
    s = _subtract(s, (_prism(c, lo-1, hi+1) for c in cutters))
    if p.get("joins"):
        for profiles, a, b in p["joins"]:
            s = s.fuse([_prism(c, a, b) for c in profiles])
        s = s.removeSplitter()
    for profiles, a, b in p.get("pockets", ()):
        s = _subtract(s, (_prism(c, a, b) for c in profiles))
    for plane, profiles in p.get("plane_cuts", ()):
        if plane != "xz":
            raise ValueError(plane)
        for c in profiles:
            if isinstance(c, tuple) and c[0] == "circle":
                _, (cx, _, cz), r = c
                tool = Part.makeCylinder(r, 1200.0, V(cx, -600.0, cz), V(0, 1, 0))
            else:
                tool = _prism([(x, z) for x, _, z in c], -600, 600)
                tool.rotate(V(), V(1, 0, 0), 90)
            s = _subtract(s, [tool])
    return s


def _tube(a, b, r, inner=0.0):
    p = V(*a)
    d = V(*b) - p
    s = Part.makeCylinder(r, d.Length, p, d)
    if inner:
        s = s.cut(Part.makeCylinder(inner, d.Length, p, d))
    return s


def _plates(parts):
    for p in lam.flat(parts):
        try:
            s = local_shape(p)
            o, x, y, z = map(lambda v: V(*v), p["fr"])
            s.Placement = App.Placement(o, App.Rotation(x, y, z, "XYZ")).multiply(s.Placement)
            if p.get("fuse_tubes"):
                s = s.fuse([_tube(a, b, r, 0.0) for a, b, r in p["fuse_tubes"]]).removeSplitter()
            if p.get("cut_tubes"):
                s = s.cut([_tube(a, b, r, 0.0) for a, b, r in p["cut_tubes"]]).removeSplitter()
        except Exception as exc:
            raise RuntimeError(p["name"]) from exc
        mat = MAT_MAP[p["mat"]]
        base = p.get("base", p["name"])
        yield p["name"], p["grp"], s, dict(name=base, material=mat, path=_family(p["name"], p["grp"]))


def _hardware(items, group):
    for kind, name, *coords in items:
        if kind == "box":
            x0, x1, y0, y1, z0, z1 = coords[0]
            s = Part.makeBox(x1-x0, y1-y0, z1-z0, V(x0, y0, z0))
            mat_code = coords[1] if len(coords) > 1 else "elec"
        else:
            s = _tube(*coords[:4])
            mat_code = coords[4] if len(coords) > 4 else "elec"
        mat = MAT_MAP[mat_code]
        yield name, group, s, dict(name=name, material=mat, path=_family(name, group))


def _surfaces(module, controls, name):
    parts, hardware = module.all_parts()
    yield from _plates(parts)
    links, rods = controls()
    yield from _plates(links)
    yield from _plates([p for asm, p in linkage.hinge_parts() if asm == name])
    if name == "Wing":
        yield from _hardware(hardware, "Wing_Servo")
    else:
        rods = list(hardware) + list(rods)
    for label, a, b, r, ri, mat_code, group in rods:
        yield label, group, _tube(a, b, r, ri), dict(name=label, material=MAT_MAP[mat_code], path=_family(label, group))


PART_META = {}


def build_with_meta():
    """Yield (part label, subassembly, shape, meta_dict) in X aft, Y right, Z up."""
    PART_META.clear()
    plates, hard, servo = pod.all_parts()
    for name, group, s, meta in _plates(plates):
        PART_META[name] = meta
        yield name, group, s, meta
    for name, group, s, meta in _hardware(hard, "Pod_Hard"):
        PART_META[name] = meta
        yield name, group, s, meta
    for name, group, s, meta in _hardware(tail.electronics(servo), "Electronics"):
        PART_META[name] = meta
        yield name, group, s, meta
    for name, group, s, meta in _surfaces(wing, linkage.wing_parts, "Wing"):
        s.rotate(V(), V(0, 1, 0), getattr(wing_params, "INCIDENCE", 3.0))
        PART_META[name] = meta
        yield name, group, s, meta
    for name, group, s, meta in _surfaces(tail, linkage.tail_parts, "Tail"):
        PART_META[name] = meta
        yield name, group, s, meta


def build():
    """Yield (part label, subassembly, shape) in X aft, Y right, Z up."""
    for name, group, s, _meta in build_with_meta():
        yield name, group, s
