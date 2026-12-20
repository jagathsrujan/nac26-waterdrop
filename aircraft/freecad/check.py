"""Independent saved-document checks and pairwise volumetric interference screen."""
import FreeCAD as App
import json
import itertools
import sys
from build import read, OUT

def check(scope):
    air,ad=read('Airframe') if scope!='Payload' else ([],{})
    res,pd=read('Payload') if scope!='Airframe' else ([],{})
    parts=air+res
    if scope=='Aircraft':
        saved=App.openDocument(str(OUT/'Aircraft.FCStd'))
        table={o.PartID:o.Shape for o in saved.Objects if hasattr(o,'PartID')}
        assert len(table)==len(parts)
        for n,g,s in parts:
            t=table[n]
            assert t.isValid() and abs(s.Volume-t.Volume)<.01,n
            assert (s.BoundBox.Center-t.BoundBox.Center).Length<.0001,n
    def items(src):
        result=[]
        for n,g,s in src:
            assert s.isValid() and all(t.Volume>0 for t in s.Solids),n
            b=s.BoundBox
            result.append((n,s,[(b.XMin,b.XMax),(b.YMin,b.YMax),(b.ZMin,b.ZMax)]))
        return result
    pairs=itertools.product(items(air),items(res)) if scope=='Aircraft' else itertools.combinations(items(parts),2)
    hits=[]
    count=0
    for (i,a,u),(j,b,v) in pairs:
        if min(min(h,k)-max(l,m) for (l,h),(m,k) in zip(u,v))<=1e-5:
            continue
        count+=1
        try:
            result=a.common(b)
            vol=sum(abs(t.Volume) for t in result.Solids)
            if not result.isValid() and result.Solids:
                raise RuntimeError('invalid intersection')
        except Exception as err:
            hits.append([i,j,str(err)])
            continue
        if vol>.001:
            hits.append([i,j,round(vol,5)])
    hits.sort(key=lambda r:r[2] if isinstance(r[2],float) else 1e9, reverse=True)
    summary=dict(objects=len(parts),solids=sum(len(s.Solids) for n,g,s in parts),
                 tested_pairs=count,overlaps_mm3_or_errors=hits)
    (OUT/(scope+'_check.json')).write_text(json.dumps(summary,indent=1)+'\n')
    print(scope,count,len(hits),hits[:8])

if __name__=='__main__':
    check(sys.argv[1])
