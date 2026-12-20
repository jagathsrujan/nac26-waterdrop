"""Independent payload geometry and drain screen. Run in FreeCAD Python."""
import payload as u
from itertools import combinations
import json
from pathlib import Path
import math
import numpy as np

p = u.p


def drain(pitch, load, cd):
    """Integrate dt = dV/Q using midpoint volume quadrature and exact radial slices.
    Model assumptions mirror analysis/release/release_analysis.m. Excludes ports,
    hardware displacement and end wall on this check of the MATLAB calculations.
    """
    dx = .25
    profile = np.array(p.BOTTLE_PROFILE)
    x = np.arange(dx/2,profile[-1,0],dx)
    r = np.interp(x,*profile.T)-p.WALL
    r[x>p.NECK_Y0] = p.NECK_BORE_D/2
    R = (p.PUNT_H**2+p.PUNT_R**2)/(2*p.PUNT_H)
    rp = np.sqrt(np.maximum(0,R**2-(R-p.PUNT_H+x)**2))
    x += u.base
    c,s = math.cos(math.radians(pitch)),math.sin(math.radians(pitch))
    # Lowest edge changes with pitch, as in release_analysis.m / lipExit.
    lip = (u.axis-p.FL_TOP_R)*c-u.xo*s-p.BORE_D/2*abs(s)
    exit_z = p.SEAT_Z*c-u.xo*s
    def area(a,h):
        d = np.clip(h,-a,a)
        return a*a*np.arccos(-d/np.maximum(a,1e-10))+d*np.sqrt(np.maximum(0,a*a-d*d))
    levels = np.arange(lip,-10,.025)
    volumes = []
    for chunk in np.array_split(levels,24):
        h = (chunk[:,None]+x*s)/c-u.axis
        volumes.extend(np.sum(area(r,h)-area(rp,h),axis=1)*dx)
    rho = p.WATER_G*1000/p.WATER_ML
    residual = volumes[0]*rho*1e-6
    v = np.linspace(volumes[0]+2e6/rho,p.WATER_ML*1000,30001)
    h = np.interp((v[1:]+v[:-1])/2,volumes,levels)
    g = 9.81*load
    bore = p.BORE_D/1000
    ao = math.pi*bore*bore/4
    av = p.F_VHOLES*math.pi*(p.F_VHOLE_D/2000)**2
    # Estimated vent cracking pressure 50 Pa, air density 1.15 kg/m³, Cd vent .60.
    qv = cd*ao*np.sqrt(np.maximum(0,2*(g*(h-exit_z)/1000-50/rho))/
                      (1+1.15/rho*(cd*ao/(.60*av))**2))
    qw = .60*2/3*math.sqrt(2*g)*math.pi*bore*((h-lip)/1000)**1.5
    qg = (.725/(1+math.sqrt(1.15/rho)))**2*math.sqrt(g*bore)*ao
    q = np.minimum(qw,np.maximum(qv,np.minimum(qg,cd*ao*np.sqrt(2*g*(h-exit_z)/1000))))
    return float(np.sum(np.diff(v)*1e-9/q)), float(residual)


def verify():
    parts = {name:shape for name,group,shape in u.build()}
    assert all(a.isValid() and len(a.Solids)==1 for a in parts.values())
    overlaps = []
    for (a,A),(b,B) in combinations(parts.items(),2):
        if A.BoundBox.intersect(B.BoundBox):
            v = A.common(B).Volume
            if v>.001:
                overlaps.append((a,b,v))
    bottle = u.tank()[2].cut([parts['P2-INNER-FLANGE'],parts['P11a-FILL-FLANGE']])
    water = parts['WATER']
    print(f'{len(parts)} valid single solids. Overlap >0.001 mm³: {overlaps}')
    print(f'Cavity {bottle.Volume/1000:.3f} mL, water {water.Volume/1000:.4f} mL, '
          f'X {water.CenterOfMass.x:.3f}, Z {water.CenterOfMass.z:.3f} mm')
    assert abs(water.Volume-1000*p.WATER_ML)<.1 and not overlaps
    dry = sum(u.mass(k,s)[1] for k,s in parts.items() if k!='WATER')
    print(f'Hardware {dry:.3f} g, safety pin {u.mass("P10-SAFETY",parts["P10-SAFETY"])[1]:.3f} g')
    vents = [f for f in parts['P11d-FILL-CAP'].Faces if isinstance(f.Surface,u.Part.Cylinder)
             and abs(f.Surface.Radius-p.F_VHOLE_D/2)<1e-5 and
             abs(math.hypot(f.Surface.Center.x-u.xf,f.Surface.Center.y)-p.F_VHOLE_PCD/2)<1e-5]
    assert len(vents)==p.F_VHOLES
    print(f'{len(vents)} vents, nominal area {len(vents)*math.pi*(p.F_VHOLE_D/2)**2:.2f} mm²')
    # Flap knuckle sits higher than its central planar face, measure at the seat instead.
    gap = parts['P2-INNER-FLANGE'].distToShape(parts['P6-FLAP'])[0]
    print(f'Seat gap {gap:.3f} mm, squeeze {p.FGK_T-gap:.3f} mm, target {p.GASKET_SQUEEZE} mm')
    throw = 2*p.ARM_R*math.sin(math.radians(abs(p.ARM_CLOSED_DEG)))
    print(f'Arm travel {throw:.3f} mm, requested {p.RP_RETRACT} mm, '
          f'lateral motion {p.ARM_R*(1-math.cos(math.radians(p.ARM_CLOSED_DEG))):.3f} mm')
    floor = u.box(-35,235,-55,55,p.BELLY_Z,p.FLOOR_Z).cut(u.box(*p.FLOOR_HOLE_RECT,-120,-110))
    latch = parts['P9-LATCH'].copy()
    latch.translate(u.Y*p.RP_RETRACT)
    obstacles = [floor,latch,parts['P4-BASE-PLATE'],parts['P2-INNER-FLANGE'],parts['P5-NUT']]
    saved = Path(__file__).resolve().parent/'out'/'Airframe.FCStd'
    if saved.exists():
        doc = u.App.openDocument(str(saved))
        obstacles += [o.Shape for o in doc.Objects if hasattr(o,'PartID')]
        print('Including saved airframe in door sweep')
    for deg in range(0,int(p.OPEN_ANGLE)+1,5):
        for name in ['P6-FLAP','P7-EVA']:
            shape = parts[name].copy()
            shape.rotate(u.V(p.HINGE_X,0,p.HINGE_Z),u.Y,-deg)
            for other in obstacles:
                if shape.BoundBox.intersect(other.BoundBox):
                    assert shape.common(other).Volume < .001,(name,deg)
    print(f'Sampled flap rotation to {p.OPEN_ANGLE} deg clear')
    archived = json.loads((Path(u.paths.ANALYSIS)/'release'/'results.json').read_text())
    for case in archived['drain']['cases'][:12]:
        t,r = drain(case['pitch_deg'],case['n'],case['Cd'])
        print(case['name'],f'{t:.3f} s ({t-case["t_drain_s"]:+.3f} vs archived), {r:.3f} g puddle')
        assert abs(t-case['t_drain_s'])<.08 and abs(r-case['residual_puddle_g'])<.05


if __name__ == '__main__':
    verify()
