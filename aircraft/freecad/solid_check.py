"""Run OCCT BOP checks on individual solids, including STEP round trip."""
import FreeCAD
import Part
import json
from build import OUT,read

def inspect(system):
    parts,data=read(system)
    src=[(name,s) for name,g,shape in parts for s in shape.Solids]
    restored=Part.read(str(OUT/(system+'.step'))).Solids
    print(system,len(src),len(restored),flush=True)
    assert len(src)==len(restored)
    result=dict(count=len(src),native_errors=[],step_errors=[],changes=[])
    for (n,s),t in zip(src,restored):
        if abs(s.Volume-t.Volume)>.01 or (s.CenterOfMass-t.CenterOfMass).Length>.001:
            result['changes'].append([n,round(t.Volume-s.Volume,5)])
        for solid,label in ((s,'native_errors'),(t,'step_errors')):
            try:
                solid.check(True)
            except Exception as err:
                result[label].append([n,str(err)[:160]])
                print(label,n,str(err)[:80],flush=True)
    (OUT/(system+'_solids.json')).write_text(json.dumps(result,indent=1)+'\n')

for system in ('Payload','Airframe'):
    inspect(system)
