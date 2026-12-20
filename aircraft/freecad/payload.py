"""Rev B removable reservoir and release, closed, in wing coordinates (mm).
Native analytic FreeCAD solids for integration, not tooling or thread definitions.
Airframe owns the wood saddles, front stop and release servo case.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import paths
paths.setup()
import FreeCAD as App
import Part
import math
from revb_params import RP as p, FP

V = App.Vector
X, Y, Z = V(1,0,0), V(0,1,0), V(0,0,1)
base, axis = FP.BOTTLE_BASE_X, p.AXIS_Z
xo, xf = p.OUT_X, p.FILL_X_C


def box(x0,x1,y0,y1,z0,z1):
    return Part.makeBox(x1-x0, y1-y0, z1-z0, V(x0,y0,z0))


def disc(x,d,z0,z1,y=0):
    return Part.makeCylinder(d/2,z1-z0,V(x,y,z0))


def ring(x,d,inner,z0,z1):
    return disc(x,d,z0,z1).cut(disc(x,inner,z0-1,z1+1))


def pin(pos,d,y0,y1):
    return Part.makeCylinder(d/2,y1-y0,V(pos[0],y0,pos[1]),Y)


def coax(r,a=-50,b=250):
    return Part.makeCylinder(r,b-a,V(a,0,axis),X)


def tank():
    # PET shell with a spherical punt and plain neck / cap engagement.
    def profile(w):
        stations = [(a,r-w) for a,r in p.BOTTLE_PROFILE if a < p.NECK_Y0]
        stations[0] = (w, stations[0][1])
        rn = p.NECK_BORE_D/2 if w else p.NECK_OD/2
        stations += [(p.NECK_Y0,rn),(p.NECK_Y1,rn)]
        pts = [V(base+a,0,axis+r) for a,r in [(w,0)]+stations+[(p.NECK_Y1,0),(w,0)]]
        sphere_r = (p.PUNT_H**2+p.PUNT_R**2)/(2*p.PUNT_H)
        centre = V(base+p.PUNT_H-sphere_r,0,axis)
        return Part.Face(Part.makePolygon(pts)).revolve(V(base,0,axis),X).cut(
            Part.makeSphere(sphere_r+w,centre))
    inner = profile(p.WALL)
    shell = profile(0).fuse(coax(p.RING_D/2,base+p.RING_Y0,base+p.RING_Y1)).cut(inner)
    shell = shell.cut(disc(xo,p.OUT_HOLE_D,axis-50,axis-30)).cut(disc(xf,p.FILL_HOLE_D,axis+30,axis+50))
    cap = coax(p.CAP_D/2,base+p.CAP_Y0,base+p.CAP_Y1).cut(
        coax(p.NECK_OD/2,base+p.CAP_Y0-1,base+p.NECK_Y1))
    return shell, cap, inner


def fill_cap():
    cap = disc(xf,p.F_CAP_D,p.F_CAP_Z0,p.F_CAP_Z1).cut(
        disc(xf,p.F_CAP_ID,p.F_CAP_Z0-1,p.F_CAP_Z1-p.F_CAP_WALL))
    # Centre hole is for the umbrella stem, not a seventh vent.
    cuts = [disc(xf,p.F_FLAP_STEM_D+0.1,-18,-5)]
    for n,d,r in ((p.F_FLUTES,p.F_FLUTE_R*2,p.F_FLUTE_AT),
                  (p.F_VHOLES,p.F_VHOLE_D,p.F_VHOLE_PCD/2)):
        for i in range(n):
            a = i*math.tau/n
            cuts.append(disc(xf+r*math.cos(a),d,-18,-5,r*math.sin(a)))
    return cap.cut(cuts)


def inlet():
    shoulder = coax(p.GK_R_OUT)
    flange = disc(xf,p.F_FL_D,-27,-18).common(coax(p.R_IN)).cut(coax(p.FL_TOP_R))
    flange = flange.fuse(disc(xf,p.F_STEM_OD,-23,p.F_STEM_TOP_Z)).cut(
        disc(xf,p.F_BORE,-30,-5)).removeSplitter()
    yield 'P11a-FILL-FLANGE', flange
    yield 'P11b-FILL-GASKET', ring(xf,p.F_GK_OD,p.F_GK_ID,-24,-16).common(shoulder).cut(coax(p.R_CYL))
    yield 'P11c-FILL-NUT', ring(xf,p.F_NUT_D,p.F_NUT_ID,-24,p.F_NUT_TOP_Z).cut(shoulder)
    yield 'P11d-FILL-CAP', fill_cap()
    z = p.F_CAP_Z1-p.F_CAP_WALL
    yield 'P11e-FILL-SEAL', ring(xf,p.F_SEAL_OD,p.F_SEAL_ID,z-p.F_SEAL_T,z)
    yield 'P11f-UMBRELLA', disc(xf,p.F_FLAP_D,z-p.F_FLAP_T,z).fuse(
        disc(xf,p.F_FLAP_STEM_D,z,p.F_CAP_Z1)).fuse(disc(xf,p.F_KNOB_D,p.F_CAP_Z1,p.F_CAP_Z1+p.F_KNOB_T))


def outlet():
    r,dx = p.FL_W/2,(p.FL_L-p.FL_W)/2
    body = box(xo-dx,xo+dx,-r,r,-102,-95)
    for s in (-1,1):
        body = body.fuse(disc(xo+s*dx,p.FL_W,-102,-95))
    body = body.common(coax(p.R_IN)).cut(coax(p.FL_TOP_R))
    body = body.fuse(disc(xo,p.STEM_OD,p.SEAT_Z,-99)).cut(disc(xo,p.BORE_D,-111,-90)).removeSplitter()
    # Fillet the curved mouth along the intersection of the bore and the saddle.
    edge = [e for e in body.Edges if e.BoundBox.ZMin > -99 and
            e.BoundBox.XMin >= xo-p.BORE_D/2-.01 and e.BoundBox.XMax <= xo+p.BORE_D/2+.01]
    yield 'P2-INNER-FLANGE', body.makeFillet(p.BORE_ENTRY_R,edge)
    yield 'P3-OUTER-GASKET', ring(xo,p.GK_OD,p.GK_ID,-105,-96).common(coax(p.GK_R_OUT)).cut(coax(p.GK_R_IN))
    z = p.SEAT_Z
    plate = disc(xo,p.PL_BODY_D,z,-94).fuse(box(*p.WEB_X,-p.WEB_Y,p.WEB_Y,z,z+p.WEB_T))
    hinge = (p.HINGE_X,p.HINGE_Z)
    for a,b in p.LUG_Y:
        plate = plate.fuse(box(*p.LUG_X,a,b,p.LUG_BOTTOM_Z,z))
    for a,b in p.KNUCKLE_Y:
        plate = plate.fuse(box(hinge[0]-p.KNUCKLE_D/2,hinge[0]+p.KNUCKLE_D/2,a,b,hinge[1],z))
        plate = plate.fuse(pin(hinge,p.KNUCKLE_D,a,b))
    plate = plate.cut(coax(p.PL_SADDLE_R)).cut(disc(xo,p.PL_HOLE_D,-110,-94)).cut(
        disc(xo,p.POCKET_D,-110,z+p.POCKET_DEPTH))
    pinholes = [pin(hinge,p.HINGE_HOLE_D,-12,12)]+[pin(pos,p.PIN_HOLE_D,-12,12)
                                                 for pos in (p.REL_PIN_POS,p.SAF_PIN_POS)]
    yield 'P4-BASE-PLATE', plate.cut(pinholes).removeSplitter()
    yield 'P5-NUT', ring(xo,p.NUT_OD,p.NUT_ID,z+p.NUT_GAP,z+p.NUT_GAP+p.NUT_T)
    flap = disc(xo,p.FLAP_D,p.FLAP_ZBOT,p.FLAP_ZTOP)
    grid = disc(xo,p.FLAP_D-2*p.FLAP_RIM_W,p.FLAP_ZBOT-1,p.FLAP_ZTOP-p.FLAP_SKIN)
    for rect in p.FLAP_KEEP:
        grid = grid.cut(box(*rect,-114,-107))
    w,t = p.FLAP_RIB_W/2,p.FLAP_RIB_PITCH
    for i in (-1,0,1):
        grid = grid.cut(box(xo+i*t-w,xo+i*t+w,-20,20,-114,-107))
        grid = grid.cut(box(xo-20,xo+20,i*t-w,i*t+w,-114,-107))
    flap = flap.cut(grid).fuse(box(*p.TAB_X,-p.TAB_HALF_Y,p.TAB_HALF_Y,p.TAB_BOTTOM_Z,p.FLAP_ZTOP))
    k = p.FLAP_KNUCKLE_HALF_Y
    flap = flap.fuse(box(xo+12,p.HINGE_X,-k,k,p.FLAP_ZBOT,p.FLAP_ZTOP)).fuse(pin(hinge,p.KNUCKLE_D,-k,k))
    yield 'P6-FLAP', flap.cut(pinholes).removeSplitter()
    yield 'P7-EVA', disc(xo,p.FGK_D,p.FLAP_ZTOP,p.FLAP_ZTOP+p.FGK_T)
    yield 'P8-HINGE', pin(hinge,p.HP_D,*p.HP_Y)


def controls():
    for name,pos,d,y0,y1,diam,centre in [
        ('P9-LATCH',p.REL_PIN_POS,p.RP_D,p.RP_TIP_Y,p.RP_ENG_END_Y,p.RP_EYE_D,(p.RP_EYE_Y0+p.RP_EYE_Y1)/2),
        ('P10-SAFETY',p.SAF_PIN_POS,p.SP_D,p.SP_STRAIGHT_END_Y,p.SP_TIP_Y,p.SP_RING_D,(p.SP_RING_Y0+p.SP_RING_Y1)/2)]:
        eye = Part.makeTorus(diam/2,p.WIRE_D/2,V(pos[0],centre,pos[1]),Z)
        yield name,pin(pos,d,y0,y1).fuse(eye)
    sx,sy,az = p.SERVO_X_SHAFT,p.SERVO_Y_SHAFT,p.ARM_Z_CENTER
    a = math.radians(p.ARM_CLOSED_DEG)
    tx,ty = sx-p.ARM_R*math.cos(a),sy+p.ARM_R*math.sin(a)
    lo,hi = az-p.ARM_T/2,az+p.ARM_T/2
    arm = box(sx-p.ARM_R,sx,sy-p.ARM_W/2,sy+p.ARM_W/2,lo,hi)
    arm.rotate(V(sx,sy,az),Z,-p.ARM_CLOSED_DEG)
    arm = arm.fuse(disc(sx,7,lo,hi,sy)).fuse(disc(tx,p.ARM_W,lo,hi,ty))
    yield 'P14-SERVO-ARM', arm.cut(disc(sx,p.MG90S['SPLINE_D'],lo-1,hi+1,sy)).cut(
        disc(tx,p.LINK_WIRE_D+.2,lo-1,hi+1,ty)).removeSplitter()
    yield 'SERVO-SHAFT', disc(sx,p.MG90S['SPLINE_D'],lo,-105.1,sy)
    yield 'LINK-SNAP',pin(p.REL_PIN_POS,p.SNAP_D,p.SNAP_Y0+.5,p.SNAP_Y0+p.SNAP_L)
    yield 'LINK-WIRE',pin(p.REL_PIN_POS,p.LINK_WIRE_D,p.SNAP_Y0+p.SNAP_L,ty-p.ARM_W/2)
    # Upper wrap envelope only. Tails must be fitted to actual bridges.
    for i,(a,b) in enumerate([p.STRAP1_YU,p.STRAP2_YU],1):
        wrap = coax(p.R_CYL+p.STRAP_T,base+a,base+b).cut(coax(p.R_CYL))
        yield 'P13-STRAP-'+str(i), wrap.common(box(-50,220,-50,50,axis,-10))


def full_water(cavity):
    # Solve for the horizontal free surface after hardware displacement.
    level = -23.5
    for _ in range(9):
        water = cavity.common(box(-50,250,-50,50,-120,level))
        err = water.Volume - p.WATER_ML*1000
        if abs(err)<.1:
            return water
        level -= err/6200
    raise ValueError('cannot fit requested water volume')


def build():
    shell,cap,cavity = tank()
    parts = [('BOTTLE',shell),('BOTTLE-CAP',cap),*outlet(),*inlet(),*controls()]
    for name,shape in parts:
        assert shape.isValid() and len(shape.Solids) == 1, name
        yield name,'Reservoir',shape.Solids[0]
    cavity = cavity.cut([s for n,s in parts if n.startswith(('P2-','P11a-'))])
    yield 'WATER','Water',full_water(cavity).Solids[0]


def mass(name, shape):
    """Material, estimated grams. Split PET bottle/cap 20/2 g provisionally.
    Full-density prints. Shaft included in the bought servo. Safety pin fitted.
    """
    if name == 'WATER':
        return 'water', p.WATER_G
    if name == 'BOTTLE':
        return 'PET', p.BOTTLE_MASS_G - 2
    if name == 'BOTTLE-CAP':
        return 'plastic', 2.0
    if name.startswith('P13'):
        return 'hook-and-loop', p.STRAP_MASS_G
    if name == 'SERVO-SHAFT':
        return 'servo', 0.0
    if name.startswith(('P3-', 'P11b-', 'P11e-', 'P11f-')):
        mat = 'silicone'
    elif name.startswith(('P8-', 'P9-', 'P10-', 'LINK-')):
        mat = 'steel'
    else:
        mat = 'EVA' if name.startswith('P7-') else 'PETG'
    return mat, shape.Volume * p.RHO[mat] / 1000


if __name__ == '__main__':
    for n,g,s in build():
        print(n, s.isValid(),len(s.Solids),round(s.Volume,2),s.Solids[0].CenterOfMass)
