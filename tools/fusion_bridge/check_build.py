# Bridge check: build a few pod parts in a NEW Fusion design and print each body's volume and box (mm), to compare
# with aircraft/model/check/bodies.json. Does not touch other open documents; close the new one without saving.
#   python tools/fusion_bridge/fx.py tools/fusion_bridge/check_build.py
import os, json
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCRIPTS = os.path.join(REPO, "aircraft", "model", "scripts")
__file__ = os.path.join(SCRIPTS, "check_build_job.py")    # boot.py finds the repo from this path
exec(open(os.path.join(SCRIPTS, "boot.py")).read())
G = rl("geo"); F = rl("fxlib"); POD = rl("pod")
WANT = ("RO-NL", "RO-NU", "FL-M2", "FL-M3", "RI-M2G")
F.new_design("Bridge_check")
root = F.design().rootComponent
grp = F.group(root, "Bridge_check")
parts, hard, servo = POD.all_parts()
fails = []
F.build_list(grp, [p for p in parts if p["name"] in WANT], fails)
ref = {b["body"]: b for b in json.load(open(os.path.join(REPO, "aircraft", "model", "check", "bodies.json")))}
worst = 0.0
for o in root.allOccurrences:
    for b in o.bRepBodies:
        bb = b.boundingBox
        box = [v * 10.0 for v in (bb.minPoint.x, bb.maxPoint.x, bb.minPoint.y, bb.maxPoint.y, bb.minPoint.z, bb.maxPoint.z)]
        vol = b.volume * 1000.0
        r = ref.get(b.name)
        if r is None:
            print("%-10s %10.2f mm3  (not in bodies.json)" % (b.name, vol))
            continue
        dv = (vol - r["vol_mm3"]) / r["vol_mm3"] * 100.0
        db = max(abs(x - y) for x, y in zip(box, r["bb"]))
        worst = max(worst, abs(dv))
        print("%-10s %10.2f mm3 vs %10.2f (%+.3f %%)  box diff %.2f mm" % (b.name, vol, r["vol_mm3"], dv, db))
F.app.activeViewport.fit()
print("built from", POD.__file__, "| failed:", fails, "| worst volume difference %.3f %%" % worst)
