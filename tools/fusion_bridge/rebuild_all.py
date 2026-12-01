# Bridge job: rebuild the whole rev B model in a NEW Fusion design and regenerate everything that comes from Fusion,
# leaving the other open documents alone (build_all.py on its own closes them without saving). Fast: no redraws
# while parts are added (set SLOW = True in a wrapper to watch it build):
#   aircraft, jigs and jig base -> check_model (bodies.json, interference) -> laser_loops (dxf/loops.json)
#   -> export_views (img/, export/ STEP + f3d)
#   python tools/fusion_bridge/fx.py tools/fusion_bridge/rebuild_all.py
# Then, in plain Python: aircraft/model/scripts/laser.py, dxf_preview.py, mass_summary.py, tools/make_key_numbers.py,
# tools/build_kit/make_build_kit.py.
import os
import time
_REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_S = os.path.join(_REPO, "aircraft", "model", "scripts")
_t = time.time()
CLOSE_OTHERS = False
DO_INTERFERENCE = True
# fast build: no viewport redraws or fits while parts are added (fxlib.fast); the pictures in export_views still redraw
os.environ["REVB_FAST"] = "0" if globals().get("SLOW") else "1"
try:
    for _job in ("build_all.py", "build_jigs.py", "build_jig_base.py", "check_model.py", "laser_loops.py", "export_views.py"):
        _t1 = time.time()
        __file__ = os.path.join(_S, _job)
        exec(open(__file__, encoding="utf-8").read())
        print("== %s done in %.0f s" % (_job, time.time() - _t1))
finally:
    os.environ["REVB_FAST"] = "0"
    app.activeViewport.fit()
    app.activeViewport.refresh()
print("REBUILD DONE in %.0f s" % (time.time() - _t))
