"""Inspect fitted release parts on saved neutral CAD and extend drain checks to nose-down attitudes."""
import FreeCAD
import json
import verify_payload as test
from build import OUT, read
from payload import p, V, Y


def inspect():
    air, _ = read('Airframe')
    tank, _ = read('Payload')
    parts = {n:s for n,g,s in air+tank}
    def distance(a,b):
        return parts[a].distToShape(parts[b])[0]
    gaps = {a:distance(a,'BOTTLE') for a in ['FS-1','FS-2']}
    # Measure only the rigid door and foam against airframe geometry. The latch
    # is withdrawn and the safety pin removed in the separate deployment test.
    hits=[]
    for deg in range(150,171):
        for name in ('P6-FLAP','P7-EVA'):
            s=parts[name].copy()
            s.rotate(V(p.HINGE_X,0,p.HINGE_Z),Y,-deg)
            for n,g,t in air:
                if s.BoundBox.intersect(t.BoundBox):
                    v=sum(abs(k.Volume) for k in s.common(t).Solids)
                    if v>.001:
                        hits.append([deg,name,n,round(v,5)])
        if hits:
            break
    film=json.loads((OUT.parents[2]/'analysis/release/results.json').read_text())['drain']['film_g_est']
    cases=[]
    for pitch in [-3,-2.65,0,3]:
        for load in [1,.8]:
            t,r=test.drain(pitch,load,.8)
            cases.append(dict(pitch=pitch,load=load,t_s=round(t,3),puddle_g=round(r,3),with_film_g=round(r+film,3)))
    summary=dict(stop_bottle_gap_mm=gaps,first_sampled_door_overlap=hits,rounded_bore=cases)
    (OUT/'installed.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(summary)


if __name__=='__main__':
    inspect()
