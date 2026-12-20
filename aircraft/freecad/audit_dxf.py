"""Read back the nested R12 polyline files written by profiles.py. Requires Shapely 2."""
from pathlib import Path
import json
import re
from shapely.geometry import Polygon,box

folder=Path(__file__).resolve().parent/'review_dxf'
sheets=json.loads((folder/'nesting.json').read_text())
parts={}
checks={}
for sheet in sheets:
    raw=(folder/sheet['file']).read_text()
    assert '$INSUNITS\n70\n4\n' in raw
    boundary=box(0,0,*sheet['sheet'])
    objects=[]
    for loop in raw.split('POLYLINE\n8\nCUT\n')[1:]:
        assert loop.startswith('66\n1\n70\n1\n')
        xy=re.findall(r'VERTEX\n8\nCUT\n10\n(.*)\n20\n(.*)\n',loop)
        poly=Polygon([(float(x),float(y)) for x,y in xy])
        assert poly.is_valid and boundary.contains(poly),(sheet['file'],poly.bounds)
        if objects and objects[-1][0].contains(poly):
            assert all(poly.disjoint(other) for other in objects[-1][1:])
            objects[-1].append(poly)
        else:
            assert all(poly.disjoint(r[0]) for r in objects)
            objects.append([poly])
    for item,polys in zip(sheet['parts'],objects,strict=True):
        key=item['name']
        assert key not in parts
        parts[key]=len(polys)
        if key.startswith(('RI-','RO-','LI-','LO-')):
            assert all(len(poly.exterior.coords)!=7 for poly in polys[1:]),key
        if key in ('FS-1','FS-2'):
            windows=[poly.bounds for poly in polys[1:] if len(poly.exterior.coords)<60]
            if len(windows)!=4:
                windows=[poly.bounds for poly in polys[1:] if poly.area!=max(q.area for q in polys[1:])]
            assert len(windows)==4
            widths=[]
            for k in (0,1):
                right=sorted(w[k] for w in windows)[2]
                left=sorted(w[k+2] for w in windows)[1]
                widths.append(round(right-left,4))
            checks[key]=widths
            assert widths==[22,22],(key,widths)
assert len(parts)==226 and len(sheets)==45 and len(checks)==2
print(len(parts),'parts',len(sheets),'sheets',sum(parts.values()),'closed loops',checks)
