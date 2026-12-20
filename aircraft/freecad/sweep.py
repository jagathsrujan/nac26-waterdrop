"""Exercise the expressions in each saved assembly: individual deflections AND simultaneous extremes."""
import FreeCAD as App
import itertools
import json
from build import OUT
from controls import axes

ANGLES = {
    'Aileron-R': [-15, -10, -5, 5, 10, 15],
    'Aileron-L': [-15, -10, -5, 5, 10, 15],
    'Elevator': [-20, -15, -10, 10, 15, 20],
    'Rudder': [-25, -20, -10, 10, 20, 25],
    'Door': [60],
}

SKIP_PREFIX = ('HINGE-', 'ROD-END-', 'PUSHROD-', 'ZBEND-')


def run(system):
    d = App.openDocument(str(OUT / (system + '.FCStd')))
    controls = d.Controls
    parts = {o.PartID: o for o in d.Objects if hasattr(o, 'PartID')}
    assert all(o.Shape.isValid() for o in parts.values())
    report = {}
    groups = {}

    for key, (centre, axis) in axes.items():
        var = key.replace('-', '')
        if var not in controls.PropertiesList:
            continue
        group = [o for o in parts.values() if hasattr(o, 'Neutral') and var in o.ExpressionEngine[0][1]]
        assert group, key
        groups[key] = group
        fixed = [(n, o.Shape, o.Shape.BoundBox) for n, o in parts.items() if o not in group
                 and not n.startswith(SKIP_PREFIX)]
        results = {}
        for deg in ANGLES[key]:
            setattr(controls, var, deg)
            d.recompute()
            moved = App.Placement(App.Vector(), App.Rotation(axis, deg), centre)
            hits = []
            for o in group:
                assert 'Invalid' not in o.State
                expected = moved.multiply(o.Neutral)
                assert (o.Placement.Base - expected.Base).Length < .0001 and o.Placement.Rotation.isSame(expected.Rotation, 1e-6)
                if system != 'Airframe':
                    continue
                s = o.Shape
                bb = s.BoundBox
                for n, t, b in fixed:
                    if not bb.intersect(b):
                        continue
                    vol = sum(abs(q.Volume) for q in s.common(t).Solids)
                    if vol > .001:
                        hits.append([o.PartID, n, round(vol, 5)])
            if system == 'Airframe':
                results[deg] = hits
        setattr(controls, var, 0.)
        d.recompute()
        report[key] = {'moving_parts': len(group), 'airframe_overlaps_mm3': results}
        print(system, key, len(group), [len(h) for h in results.values()], flush=True)

    # Simultaneous extreme deflections (all combinations of roll + pitch + yaw extremes)
    if system == 'Airframe':
        all_moving = {o.PartID: key for key, grp in groups.items() for o in grp}
        fixed_all = [(n, o.Shape, o.Shape.BoundBox) for n, o in parts.items()
                     if n not in all_moving and not n.startswith(SKIP_PREFIX)]
        sim_results = {}
        combos = [
            (ar, al, ev, rd)
            for (ar, al) in ((15, -15), (-15, 15))
            for ev in (-20, 20)
            for rd in (-25, 25)
        ]
        for ar, al, ev, rd in combos:
            controls.AileronR = ar
            controls.AileronL = al
            controls.Elevator = ev
            controls.Rudder = rd
            d.recompute()
            hits = []
            moving_items = [(key, o.PartID, o.Shape, o.Shape.BoundBox) for key, grp in groups.items() for o in grp]
            # Check moving vs fixed
            for _k, mn, s, bb in moving_items:
                for fn, t, b in fixed_all:
                    if not bb.intersect(b):
                        continue
                    vol = sum(abs(q.Volume) for q in s.common(t).Solids)
                    if vol > .001:
                        hits.append([mn, fn, round(vol, 5)])
            # Check moving vs other moving groups (e.g. Elevator <-> Rudder)
            for (k1, n1, s1, b1), (k2, n2, s2, b2) in itertools.combinations(moving_items, 2):
                if k1 == k2 or not b1.intersect(b2):
                    continue
                vol = sum(abs(q.Volume) for q in s1.common(s2).Solids)
                if vol > .001:
                    hits.append([n1, n2, round(vol, 5)])
            label = f'ailR={ar:+d},ailL={al:+d},elev={ev:+d},rud={rd:+d}'
            sim_results[label] = hits
            print(system, 'SIM', label, len(hits), hits[:4], flush=True)
        for var in ('AileronR', 'AileronL', 'Elevator', 'Rudder'):
            setattr(controls, var, 0.)
        d.recompute()
        report['SimultaneousExtremes'] = sim_results

    App.closeDocument(d.Name)
    if system == 'Airframe':
        (OUT / 'sweep.json').write_text(json.dumps(report, indent=1) + '\n')


if __name__ == '__main__':
    import sys
    for system in sys.argv[1:]:
        run(system)
