"""Rev B center-of-pressure check, mass reconciliation and linear re-load of existing FEA."""
from pathlib import Path
import sys
import math
import json
import subprocess
import tempfile
import hashlib
import verify as flight

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'structure'))
import margins
CAD = Path(flight.paths.AIRCRAFT) / 'freecad' / 'out'


def read(file):
    return json.loads(file.read_text())


def ledger():
    air, tank = [read(CAD/(k+'.json')) for k in ('Airframe', 'Payload')]
    rows = air['parts'] + tank['parts']
    water, = [r for r in rows if r['path']=='Water']
    dry = [r for r in rows if r['path']!='Water']
    def centroid(parts):
        m = sum(r['mass_g'] for r in parts)
        return m, [sum(r['mass_g']*r['xyz_mm'][i] for r in parts)/m for i in range(3)]
    for group,add in air['allowances_g'].items():
        _,xyz = centroid([r for r in air['parts'] if r['path']==group])
        dry.append(dict(xyz_mm=xyz,mass_g=add))
    out = {}
    b = read(CAD/'balance.json')
    for key,ps in [('empty',dry), ('full',dry+[water])]:
        m,xyz = centroid(ps)
        assert abs(m-b[key+'_g']) < .001 and abs(xyz[0]-b[key+'_x_mm']) < .001
        out[key] = dict(grams=m, xyz_mm=xyz)
    return out, tank['dry_g']+water['mass_g']


def structure(full_g, supported_g):
    def case(name):
        return read(Path(margins.C)/(name+'.json'))['hand'], margins.load(name)
    wh,w = case('wingbox_n6')
    wing = full_g*.001*9.81*6/2
    shear = margins.peak(margins.probe(w,'front web TYZ'))*wing/wh['load_N']
    h,f = case('front_stop_nose_in_s22')
    force = supported_g*.001*9.81*10*1.5
    ratios = []
    for layer,axes in [(1,'XY'),(2,'YX')]:
        def stress(axis):
            probe, = [p for p in f['probes'] if p['label'].startswith(f'S{layer} face') and 'S'+axis in p['label']]
            return margins.peak(probe)*force/h['load_N']
        ratios.append(dict(along=h['f_along_MPa']*h['E_face']/h['E_L']/stress(axes[0]),
                           across=h['f_across_MPa']*h['E_cross']/h['E_T']/stress(axes[1])))
    return dict(half_wing_N=wing, root_Nm=wing*wh['L_mm']/2000, web_ratio=margins.BAL['s']/shear,
                stop_N=force, stop_ratios=ratios)


def solve(exe, ref, cl, elevator):
    # Same control deflection at both moment origins. AVL standard axes X forward, Z down.
    with tempfile.TemporaryDirectory() as folder:
        deck=(flight.A/'revB.avl').read_text().splitlines()
        assert deck[7].startswith('#Xref') and float(deck[6].split()[1])*1000==flight.C
        deck[8]=f'{ref/1000:.7f} 0 0'
        (Path(folder)/'probe.avl').write_text('\n'.join(deck)+'\n')
        for f in ['sd7062.dat','revB_pod.dat']:
            (Path(folder)/f).write_bytes((flight.A/f).read_bytes())
        commands=f'LOAD probe.avl\nOPER\nA C {cl:.8f}\nD2 D2 {elevator:.7f}\nX\nFN\n\n\nQUIT\n'
        text=subprocess.run([exe],cwd=folder,input=commands,text=True,capture_output=True,check=True,timeout=60).stdout
    top=text.split('Vortex Lattice Output -- Total Forces')[-1].split('aileron')[0]
    assert 'X fwd, Z down' in top
    a={k:flight.avl.num(top,k) for k in ['Alpha','Cmtot','CZtot','CLtot','Xref']}
    assert abs(a['Xref']*1000-ref)<.001 and abs(cl-a['CLtot'])<.00002
    assert abs(flight.avl.num(text.split('Vortex Lattice Output -- Total Forces')[-1].split('rudder')[0],'elevator')-elevator)<.00002
    lines=text.split('Surface Forces (referred to Sref')[1].split('Surface Forces (referred to Ssurf')[0]
    wings=[list(map(float,line.split()[2:5])) for line in lines.splitlines() if 'Wing' in line]
    assert len(wings)==2
    lift,drag,cm=map(sum,zip(*wings))
    angle=math.radians(a['Alpha'])
    cz=-(lift*math.cos(angle)+drag*math.sin(angle))
    assert min(abs(cz),abs(a['CZtot']))>.05
    return dict(**a,elevator_deg=elevator,wing_Cm=cm,wing_CZ=cz,
                wing_mm=ref+flight.C*cm/cz,aircraft_mm=ref+flight.C*a['Cmtot']/a['CZtot'])


def main(exe):
    cases=read(HERE/'avl_cases.json')
    digest=hashlib.sha256(b''.join((flight.A/f).read_bytes() for f in ['revB.avl','revB_pod.dat','sd7062.dat'])).hexdigest()
    assert digest==cases['inputs']['deck_sha256']
    cg,supported=ledger()
    assert abs(cg['empty']['grams']-cases['inputs']['empty_g'])<.001
    assert abs(cg['empty']['xyz_mm'][0]-cases['inputs']['cg_mm'])<.001
    output=dict(cg=cg,linear_load_screen=structure(cg['full']['grams'],supported),cases=[])
    print(output,flush=True)
    for r in cases['rows']:
        row=dict(water_g=r['water_g'],speed=r['speed_mps'],cg_mm=r['cg_mm'],np_mm=r['avl']['np_mm'])
        for label,e in [('neutral',0),('trim',r['avl']['elevator'])]:
            a,b=[solve(exe,x,r['avl']['CLtot'],e) for x in (0,100)]
            errors={k:abs(a[k]-b[k]) for k in ['wing_mm','aircraft_mm']}
            print(row['water_g'],label,a['wing_mm'],a['aircraft_mm'],errors,flush=True)
            assert errors['wing_mm']<.35 and errors['aircraft_mm']<.05
            if label=='trim':
                assert abs(a['aircraft_mm']-r['cg_mm'])<.06
            row[label]=dict(origin=a,shifted=b)
        output['cases'].append(row)
    (HERE/'review.json').write_text(json.dumps(output,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    main(sys.argv[1])
