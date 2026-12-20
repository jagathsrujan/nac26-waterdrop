"""Native FreeCAD expressions for reviewing rigid hinge motion."""
import FreeCAD as App
import airframe
from airframe import wing,tail,wing_params
from payload import p
V=App.Vector
wing_axis=App.Rotation(V(0,1,0),getattr(wing_params,'INCIDENCE',3.)).multVec(V(wing.P.AIL_X[0],0,wing.ZH))
axes={
    'Aileron-R':(wing_axis,V(0,1,0)),
    'Aileron-L':(wing_axis,V(0,1,0)),
    'Elevator':(V(tail.XH1,0,tail.FP.STAB_Z),V(0,1,0)),
    'Rudder':(V(tail.XH1,0,0),V(0,0,1)),
    'Door':(V(p.HINGE_X,0,p.HINGE_Z),V(0,-1,0))
}
def vector(v):
    return 'vector(%0.10f;%0.10f;%0.10f)'%tuple(v)
def install(doc,system):
    settings=doc.addObject('App::VarSet','Controls')
    settings.Label='Review angles (deg)'
    for key in axes:
        if key=='Door' and system=='Airframe' or key!='Door' and system=='Payload':
            continue
        name=key.replace('-','')
        lo,hi=(0,p.OPEN_ANGLE) if key=='Door' else (-25,25)
        settings.addProperty('App::PropertyFloatConstraint',name,'Review','Degrees. Rigid sweep only. Linkages stay fixed. Remove pins before reviewing door.')
        setattr(settings,name,(0.,float(lo),float(hi),1.))
    return settings
def bind(o,r):
    key='Door' if o.PartID in ('P6-FLAP','P7-EVA') else r['path']
    if key not in axes:
        return
    origin,axis=axes[key]
    name=key.replace('-','')
    o.addProperty('App::PropertyPlacement','Neutral','Design')
    o.Neutral=o.Placement
    o.setEditorMode('Neutral',1)
    o.setExpression('Placement',f'create(<<placement>>; vector(0;0;0); rotation({vector(axis)}; Controls.{name} * 1 deg); {vector(origin)}) * Neutral')
