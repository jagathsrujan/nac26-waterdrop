# Bridge job: pictures of the water-reservoir system of rev B, rendered in Fusion.
#   python tools/fusion_bridge/fx.py aircraft/model/scripts/reservoir_views_fusion.py
# Opens aircraft/model/export/WaterDrop_revB_fusion.f3d (the 2026-11-27 export, same as the other renders) if no rev B
# design is active, shows only the reservoir parts (bottle, cap, fill / vent unit, outlet plate, door, door stop,
# saddles and pads, front stop, release servo), makes the bottle see-through, and saves
#   img/reservoir_iso.png      from above, front left
#   img/reservoir_below.png    from below, front right (outlet, door, release servo)
#   img/reservoir_in_pod.png   the same parts in the pod floor and formers, sides and top hidden
# Visibility and opacity are restored afterwards; the design is not saved.
import os; exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "boot.py")).read())
import time
import adsk.core as ac
import adsk.fusion as af
F = rl("fxlib")
IMG = os.path.join(MODEL, "img")
F3D = os.path.join(MODEL, "export", "WaterDrop_revB_fusion.f3d")
t0 = time.time()
app = ac.Application.get()

d = af.Design.cast(app.activeProduct) if app.activeProduct else None
if d is None or not any(o.component.name == "WaterDrop_revB" for o in d.rootComponent.occurrences):
    im = app.importManager
    im.importToNewDocument(im.createFusionArchiveImportOptions(F3D))
    d = af.Design.cast(app.activeProduct)
    print("opened %s in %.0f s" % (app.activeDocument.name, time.time() - t0))
root = d.rootComponent
F.hide_label_sketches(root)
for comp in d.allComponents:                           # no sketch, joint or construction glyphs in the pictures
    for attr in ("isSketchFolderLightBulbOn", "isConstructionFolderLightBulbOn", "isJointsFolderLightBulbOn",
                 "isOriginFolderLightBulbOn"):
        try:
            setattr(comp, attr, False)
        except Exception:
            pass

RES = ["Reservoir", "Pod_Saddles", "FS", "FLAPSTOP", "PAD-S1", "PAD-S2", "RELEASE-SERVO", "RELEASE-SERVO-TAB1",
       "RELEASE-SERVO-TAB2", "SERVO-MOUNT"]
CONTEXT = ["Pod_Floor", "Pod_Formers"]
before = {o.fullPathName: o.isLightBulbOn for o in root.allOccurrences}


def only(names):
    keep = [o.fullPathName for o in root.allOccurrences if o.component.name in names]
    for o in root.allOccurrences:
        p = o.fullPathName
        o.isLightBulbOn = any(p == k or p.startswith(k + "+") or k.startswith(p + "+") for k in keep)
    return len(keep)


bottle = [b for o in root.allOccurrences if o.component.name == "BOTTLE" for b in o.bRepBodies]
op0 = [b.opacity for b in bottle]
for b in bottle:
    b.opacity = 0.45
print("bottle bodies:", len(bottle), " reservoir groups:", only(RES))

W, H = 2400, 1500
C = (100, 0, -60)                                      # bottle centre, mm (X aft, Z up)
F.view(os.path.join(IMG, "reservoir_iso.png"), (C[0] - 700, C[1] - 900, C[2] + 600), C, w=W, h=H)
F.view(os.path.join(IMG, "reservoir_below.png"), (C[0] - 450, C[1] + 850, C[2] - 650), C, w=W, h=H)
only(RES + CONTEXT)
F.view(os.path.join(IMG, "reservoir_in_pod.png"), (C[0] - 700, C[1] - 900, C[2] + 700), C, w=W, h=H)

for o in root.allOccurrences:                           # restore
    if o.fullPathName in before:
        o.isLightBulbOn = before[o.fullPathName]
for b, op in zip(bottle, op0):
    b.opacity = op
print("views in %.0f s" % (time.time() - t0))
