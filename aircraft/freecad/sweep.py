"""Exercise the expressions in each saved assembly, checking one surface at a time."""
import FreeCAD as App
import json
from build import OUT
from controls import axes

def run(system):
    d=App.openDocument(str(OUT/(system+'.FCStd')))
    controls=d.Controls
    parts={o.PartID:o for o in d.Objects if hasattr(o,'PartID')}
    assert all(o.Shape.isValid() for o in parts.values())
    report={}
    for key,(centre,axis) in axes.items():
        var=key.replace('-','')
        if var not in controls.PropertiesList:
            continue
        group=[o for o in parts.values() if hasattr(o,'Neutral') and var in o.ExpressionEngine[0][1]]
        assert group,key
        fixed=[(n,o.Shape,o.Shape.BoundBox) for n,o in parts.items() if o not in group
               and not n.startswith(('HINGE-','ROD-END-','PUSHROD-','ZBEND-'))]
        results={}
        for deg in ([60] if key=='Door' else [-15,-10,-5,5,10,15]):
            setattr(controls,var,deg)
            d.recompute()
            moved=App.Placement(App.Vector(),App.Rotation(axis,deg),centre)
            hits=[]
            for o in group:
                assert 'Invalid' not in o.State
                expected=moved.multiply(o.Neutral)
                assert (o.Placement.Base-expected.Base).Length<.0001 and o.Placement.Rotation.isSame(expected.Rotation,1e-6)
                if system!='Airframe':
                    continue
                s=o.Shape
                bb=s.BoundBox
                for n,t,b in fixed:
                    if not bb.intersect(b):
                        continue
                    vol=sum(abs(q.Volume) for q in s.common(t).Solids)
                    if vol>.001:
                        hits.append([o.PartID,n,round(vol,5)])
            if system=='Airframe':
                results[deg]=hits
        setattr(controls,var,0.)
        d.recompute()
        report[key]={'moving_parts':len(group),'airframe_overlaps_mm3':results}
        print(system,key,len(group),[len(h) for h in results.values()],flush=True)
    App.closeDocument(d.Name)
    if system=='Airframe':
        (OUT/'sweep.json').write_text(json.dumps(report,indent=1)+'\n')

if __name__=='__main__':
    import sys
    for system in sys.argv[1:]:
        run(system)
