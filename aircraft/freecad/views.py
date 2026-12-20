"""Render native Rev C CAD views (neutral AND deployed) in an isolated FreeCAD process."""
import FreeCAD as App
import FreeCADGui as Gui
import os
import shutil
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
FOLDER = BASE / "views"
SHOP_VIEWS = BASE.parents[1] / "shop_revc" / "views"
FOLDER.mkdir(exist_ok=True)
SHOP_VIEWS.mkdir(parents=True, exist_ok=True)

Gui.showMainWindow()
Gui.getMainWindow().hide()


def look(direction, up=(0, 0, 1)):
    return App.Rotation(App.Vector(), App.Vector(*up), App.Vector(*direction), "ZYX")


def shoot(v, path, orientation):
    v.setCameraOrientation(orientation)
    v.fitAll()
    Gui.updateGui()
    v.saveImage(str(path), 1920, 1280, "White")


def _set_ctrl(doc, **vals):
    ctrl = doc.getObject("Controls")
    if ctrl is None:
        return
    for k, val in vals.items():
        if hasattr(ctrl, k):
            setattr(ctrl, k, float(val))
    doc.recompute()


def render_doc(name):
    doc = App.openDocument(str(BASE / "out" / (name + ".FCStd")))
    v = Gui.getDocument(doc.Name).activeView()
    v.setAxisCross(False)

    # Neutral views
    for key, ori in [
        ("iso", look((-1, -1, 0.72))),
        ("side", look((0, -1, 0))),
        ("top", look((0, 0, 1), (0, 1, 0))),
        ("front", look((-1, 0, 0))),
    ]:
        out = FOLDER / f"{name}_{key}.png"
        shoot(v, out, ori)
        shutil.copy2(out, SHOP_VIEWS / out.name)

    # Neutral detail view
    for o in doc.Objects:
        if not hasattr(o, "PartID"):
            continue
        if name == "Aircraft":
            o.Visibility = o.Subsystem in ("Reservoir", "Water") or o.PartID.startswith(
                ("FS-", "B1-", "B2-", "RELEASE", "SD-", "FLOOR", "PAD-", "FLAPSTOP", "S1", "S2")
            )
        elif name == "Airframe":
            o.Visibility = o.PartID.startswith(
                ("RO-", "RI-", "FS-", "B1-", "B2-", "RELEASE", "SD-", "FLOOR", "PAD-", "SERVO-MOUNT", "TRAY", "BATTERY", "ESC", "NOSE-RING", "TAILBLOCK")
            )
        else:
            o.Visibility = o.PartID.startswith(("P2-", "P3-", "P4-", "P5-", "P6-", "P7-", "P8-", "P9-", "P10-", "P14-", "LINK"))
    out_det = FOLDER / f"{name}_detail.png"
    shoot(v, out_det, look((-0.55, -1, -0.76)))
    shutil.copy2(out_det, SHOP_VIEWS / out_det.name)

    # Deployed views (never save over neutral .FCStd!)
    if name in ("Payload", "Aircraft"):
        for o in doc.Objects:
            if not hasattr(o, "PartID"):
                continue
            o.Visibility = o.PartID not in ("WATER", "P10-SAFETY", "P10-FLAG")
            if o.PartID == "P9-LATCH":
                o.Placement = App.Placement(App.Vector(0, 12.0, 0), App.Rotation()) * o.Placement
        if name == "Payload":
            _set_ctrl(doc, Door=150.0)
            out_dep = FOLDER / "Payload_deployed.png"
            shoot(v, out_dep, look((-0.65, -1, -0.45)))
            shutil.copy2(out_dep, SHOP_VIEWS / out_dep.name)
        else:
            _set_ctrl(doc, AileronR=15.0, AileronL=-15.0, Elevator=20.0, Rudder=25.0, Door=150.0)
            out_dep_iso = FOLDER / "Aircraft_deployed_iso.png"
            shoot(v, out_dep_iso, look((-1, -1, 0.55)))
            shutil.copy2(out_dep_iso, SHOP_VIEWS / out_dep_iso.name)

            # Deployed belly/door detail view
            for o in doc.Objects:
                if not hasattr(o, "PartID"):
                    continue
                o.Visibility = (
                    o.PartID not in ("WATER", "P10-SAFETY", "P10-FLAG")
                    and (
                        o.Subsystem == "Reservoir"
                        or o.PartID.startswith(("FL-M", "FLAPSTOP", "SK", "FS-", "S1", "S2", "PAD-", "SERVO-MOUNT", "RELEASE"))
                    )
                )
            out_dep_det = FOLDER / "Aircraft_deployed_detail.png"
            shoot(v, out_dep_det, look((-0.55, -1, -0.72)))
            shutil.copy2(out_dep_det, SHOP_VIEWS / out_dep_det.name)

    App.closeDocument(doc.Name)


if __name__ == "__main__":
    targets = sys.argv[1:] or ["Airframe", "Payload", "Aircraft"]
    for name in targets:
        render_doc(name)
        print("Rendered views for", name, flush=True)
    os._exit(0)
