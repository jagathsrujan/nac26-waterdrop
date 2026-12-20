"""Run OCCT BOP checks on individual solids, including STEP round trip and single-solid verification."""
import FreeCAD as App
App.ParamGet('User parameter:BaseApp/Preferences/Mod/Part/General').SetInt('WriteSurfaceCurveMode', 1)
App.ParamGet('User parameter:BaseApp/Preferences/Mod/Part/STEP').SetString('Scheme', 'AP214IS')

import Part
import json
import sys
from build import OUT, read


def inspect(system):
    parts, data = read(system)
    multi = [[name, len(shape.Solids)] for name, g, shape in parts if len(shape.Solids) != 1]
    src = [(name, s) for name, g, shape in parts for s in shape.Solids]
    step_path = OUT / (system + '.step')
    restored = Part.read(str(step_path)).Solids
    print(system, 'parts:', len(parts), 'solids:', len(src), 'step_solids:', len(restored), 'multi:', multi, flush=True)
    assert len(src) == len(restored), (len(src), len(restored))
    result = dict(
        parts=len(parts),
        count=len(src),
        multi_solid_parts=multi,
        native_errors=[],
        step_errors=[],
        changes=[],
    )
    for (n, s), t in zip(src, restored):
        if abs(s.Volume - t.Volume) > .01 or (s.CenterOfMass - t.CenterOfMass).Length > .001:
            result['changes'].append([n, round(t.Volume - s.Volume, 5)])
        for solid, label in ((s, 'native_errors'), (t, 'step_errors')):
            try:
                solid.check(True)
            except Exception as err:
                result[label].append([n, str(err)[:160]])
                print(label, n, str(err)[:80], flush=True)
    (OUT / (system + '_solids.json')).write_text(json.dumps(result, indent=1) + '\n')
    print(system, 'native_errors:', len(result['native_errors']),
          'step_errors:', len(result['step_errors']),
          'changes:', len(result['changes']), flush=True)


if __name__ == '__main__':
    systems = sys.argv[1:] or ['Payload', 'Airframe']
    for system in systems:
        inspect(system)
