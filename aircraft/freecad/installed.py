"""Inspect fitted Rev C release parts on saved neutral CAD and extend drain checks across attitudes."""
import FreeCAD
import json
from pathlib import Path

import verify_payload as test
from build import OUT, read
from payload import p, V, Y, box


def inspect():
    air, _ = read("Airframe")
    tank, _ = read("Payload")
    parts = {n: s for n, g, s in air + tank}
    air_names = {n for n, g, s in air}
    is_revc_airframe = "FS-3" in air_names

    def distance(a, b):
        return round(parts[a].distToShape(parts[b])[0], 4)

    stop_names = [a for a in ("FS-1", "FS-2", "FS-3") if a in parts]
    gaps = {a: distance(a, "BOTTLE") for a in stop_names}

    # Check first door contact angle (150..175 deg, 1 deg steps) against Rev C reference floor + flapstop
    ref_floor = box(-35, 235, -55, 55, p.BELLY_Z, p.FLOOR_Z).cut(box(*p.FLOOR_HOLE_RECT, -120, -110))
    ref_flapstop = box(*p.FLAPSTOP_X, -p.FLAPSTOP_HALF_Y, p.FLAPSTOP_HALF_Y, *p.FLAPSTOP_Z)
    ref_obstacles = [("REF-FLAPSTOP", ref_flapstop), ("REF-FLOOR", ref_floor)]

    ref_hits = []
    for deg in range(150, 176):
        for name in ("P6-FLAP", "P7-EVA"):
            s = parts[name].copy()
            s.rotate(V(p.HINGE_X, 0, p.HINGE_Z), Y, -deg)
            for oname, t in ref_obstacles:
                if s.BoundBox.intersect(t.BoundBox):
                    v = sum(abs(k.Volume) for k in s.common(t).Solids)
                    if v > 0.001:
                        ref_hits.append([deg, name, oname, round(v, 5)])
        if ref_hits:
            break

    # Also check against saved Airframe.FCStd (notes whether Airframe is Rev B or Rev C)
    af_hits = []
    for deg in range(150, 176):
        for name in ("P6-FLAP", "P7-EVA"):
            s = parts[name].copy()
            s.rotate(V(p.HINGE_X, 0, p.HINGE_Z), Y, -deg)
            for n, g, t in air:
                if s.BoundBox.intersect(t.BoundBox):
                    v = sum(abs(k.Volume) for k in s.common(t).Solids)
                    if v > 0.001:
                        af_hits.append([deg, name, n, round(v, 5)])
        if af_hits:
            break

    revc_res_path = OUT.parents[2] / "analysis" / "release" / "revc_release_results.json"
    revc_res = json.loads(revc_res_path.read_text(encoding="utf-8"))
    film = revc_res["residual_comparison"]["film_nom_g_est"]
    latency = revc_res["linkage_and_servo"]["latency_s"]["total_command_to_open_5V_s"]

    cases = []
    for pitch in (-3.0, -2.5, 0.0, 3.0):
        for load in (1.0, 0.8, 1.15):
            for cd in (0.75, 0.80):
                t, r = test.drain(pitch, load, cd, p_crack_pa=15.0)
                cases.append(dict(
                    pitch_deg=pitch,
                    load_g=load,
                    Cd=cd,
                    t_drain_s=round(t, 3),
                    t_total_s=round(t + latency, 3),
                    puddle_g=round(r, 3),
                    with_film_g=round(r + film, 3),
                ))

    summary = dict(
        payload_revision="Rev C",
        saved_airframe_is_revc=is_revc_airframe,
        stop_bottle_gap_mm=gaps,
        first_revc_ref_door_contact=ref_hits,
        first_saved_airframe_door_contact=af_hits,
        revc_drain_matrix=cases,
    )
    (OUT / "installed.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "revc_drain_matrix"}, indent=2))
    print(f"Wrote {len(cases)} drain cases to {OUT / 'installed.json'}")


if __name__ == "__main__":
    inspect()
