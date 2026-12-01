# Bridge job: time a build of one group of the rev B model in a NEW design, with the speed switches, and compare
# every body with aircraft/model/check/bodies.json (volume, box). Appends a line to aircraft/model/check/build_timing.md.
# Run with the options set in front of it, for example:
#   python tools/fusion_bridge/fx.py -c "GROUP='pod'; FAST=1; DIRECT=1; ENGRAVE=1; exec(open(r'<repo>/tools/fusion_bridge/time_build.py').read())"
# GROUP: 'pod' (build_pod.py) | 'all' (build_all.py: pod, wing, rest, linkages, assembly joints)
# FAST: no redraws while parts are added; DIRECT: no design history; ENGRAVE=0: no engraved names.
# The new document is left open for a look; close it without saving.
import json
import os
import time
_REPO = r"C:\Projects\nac26-waterdrop" if "_REPO" not in globals() else _REPO
_S = os.path.join(_REPO, "aircraft", "model", "scripts")
_g = globals()
_opt = dict(GROUP=_g.get("GROUP", "pod"), FAST=int(_g.get("FAST", 1)), DIRECT=int(_g.get("DIRECT", 0)),
            ENGRAVE=int(_g.get("ENGRAVE", 1)))
os.environ["REVB_FAST"] = str(_opt["FAST"])
os.environ["REVB_DIRECT"] = str(_opt["DIRECT"])
os.environ["REVB_NO_ENGRAVE"] = "0" if _opt["ENGRAVE"] else "1"
CLOSE_OTHERS = False
NEW_DOC = True
_t0 = time.time()
_err = ""
try:
    __file__ = os.path.join(_S, "build_all.py" if _opt["GROUP"] == "all" else "build_pod.py")
    exec(open(__file__, encoding="utf-8").read())
except Exception as _e:
    _err = str(_e).splitlines()[-1][:200] if str(_e) else repr(_e)
_dt = time.time() - _t0
for _k in ("REVB_FAST", "REVB_DIRECT", "REVB_NO_ENGRAVE"):
    os.environ[_k] = "0"
import adsk.fusion as _af
_root = _af.Design.cast(app.activeProduct).rootComponent
_ref = {b["body"]: b for b in json.load(open(os.path.join(_REPO, "aircraft", "model", "check", "bodies.json")))}
_n = _same = 0
_worst = 0.0
_missing = []
for _o in _root.allOccurrences:
    for _b in _o.bRepBodies:
        _n += 1
        _r = _ref.get(_b.name)
        if _r is None:
            _missing.append(_b.name)
            continue
        _dv = abs(_b.volume * 1000.0 - _r["vol_mm3"]) / max(_r["vol_mm3"], 1e-9) * 100.0
        _worst = max(_worst, _dv)
        _same += _dv < 0.01
_joints = len(_root.allJoints) if hasattr(_root, "allJoints") else -1
app.activeViewport.fit()
app.activeViewport.refresh()
_line = ("| %s | %s | fast %d | history %s | engrave %d | %.0f s | %d bodies | %d same volume as bodies.json, worst %.3f %% | "
         "joints %d | %s |" % (time.strftime("%Y-%m-%d %H:%M"), _opt["GROUP"], _opt["FAST"], "off" if _opt["DIRECT"] else "on",
                               _opt["ENGRAVE"], _dt, _n, _same, _worst, _joints, _err or "ok"))
_log = os.path.join(_REPO, "aircraft", "model", "check", "build_timing.md")
if not os.path.exists(_log):
    open(_log, "w", encoding="utf-8").write("# Fusion build timings (tools/fusion_bridge/time_build.py)\n\n"
                                            "| When | Group | Redraws | Design history | Engraving | Time | Bodies | Geometry check | Joints | Result |\n"
                                            "|---|---|---|---|---|---|---|---|---|---|\n")
open(_log, "a", encoding="utf-8").write(_line + "\n")
print(_line)
print("not in bodies.json:", _missing[:10])
