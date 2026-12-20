"""Rev B airframe and installed hardware in FreeCAD. Coordinates in mm.

Use build() for global shapes and local_shape(p) for one flat part in the
laser drawing frame. Labels are DXF engravings only, not material removal.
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
    cuts = [t for t in tools if s.BoundBox.intersect(t.BoundBox)]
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
    for profiles, a, b in p.get("joins", ()):
        s = s.fuse([_prism(c, a, b) for c in profiles])
    for profiles, a, b in p.get("pockets", ()):
        s = _subtract(s, (_prism(c, a, b) for c in profiles))
    for plane, profiles in p.get("plane_cuts", ()):
        if plane != "xz":
            raise ValueError(plane)
        for c in profiles:
            tool = _prism([(x, z) for x, _, z in c], -600, 600)
            tool.rotate(V(), V(1, 0, 0), 90)
            s = _subtract(s, [tool])
    return s


def _plates(parts):
    for p in lam.flat(parts):
        try:
            s = local_shape(p)
            o, x, y, z = map(lambda v: V(*v), p["fr"])
            s.Placement = App.Placement(o, App.Rotation(x, y, z, "XYZ")).multiply(s.Placement)
        except Exception as exc:
            raise RuntimeError(p["name"]) from exc
        yield p["name"], p["grp"], s


def _tube(a, b, r, inner):
    p = V(*a)
    d = V(*b) - p
    s = Part.makeCylinder(r, d.Length, p, d)
    if inner:
        s = s.cut(Part.makeCylinder(inner, d.Length, p, d))
    return s


def _hardware(items, group):
    for kind, name, *coords in items:
        if kind == "box":
            x0, x1, y0, y1, z0, z1 = coords[0]
            s = Part.makeBox(x1-x0, y1-y0, z1-z0, V(x0, y0, z0))
        else:
            s = _tube(*coords[:4])
        yield name, group, s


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
    for label, a, b, r, ri, mat, group in rods:
        yield label, group, _tube(a, b, r, ri)


def build():
    """Yield (part label, subassembly, shape) in X aft, Y right, Z up."""
    plates, hard, servo = pod.all_parts()
    yield from _plates(plates)
    yield from _hardware(hard, "Pod_Hard")
    yield from _hardware(tail.electronics(servo), "Electronics")
    for label, group, s in _surfaces(wing, linkage.wing_parts, "Wing"):
        s.rotate(V(), V(0, 1, 0), getattr(wing_params, "INCIDENCE", 3.0))
        yield label, group, s
    yield from _surfaces(tail, linkage.tail_parts, "Tail")
