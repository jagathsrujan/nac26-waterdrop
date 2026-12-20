"""Compare installed airframe extents to the archived Fusion body audit, in mm."""
import FreeCAD
import json
from build import OUT,read,ms

air,data=read('Airframe')
legacy={}
for r in ms.rows:
    if 'Jigs' in r['path'] or r['path']=='Reservoir':
        continue
    name=r['name'] if r['body'].startswith('Body') else r['body']
    legacy.setdefault(name,[]).append(r)
delta={}
assert set(legacy)=={n for n,g,s in air}
for n,g,s in air:
    b=s.optimalBoundingBox()
    limits=[b.XMin,b.XMax,b.YMin,b.YMax,b.ZMin,b.ZMax]
    old=[(min if k%2==0 else max)(r['bb'][k] for r in legacy[n]) for k in range(6)]
    diff=[round(a-b,3) for a,b in zip(limits,old)]
    if max(map(abs,diff))>.05:
        delta[n]=diff
print(len(delta),list(delta.items())[:14])
(OUT/'fusion_comparison.json').write_text(json.dumps(dict(labels=len(air),bounds_delta_over_005_mm=delta),indent=1)+'\n')
