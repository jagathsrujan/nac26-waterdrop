"""Native FreeCAD document export and measured geometry audit. Run in a separate Python process."""
import FreeCAD as App
import Part
import json
import os
from pathlib import Path
import sys
import airframe
import paths
import mass_summary as ms
paths.setup(str(Path(paths.ANALYSIS)/'optimisation'))
from p2_cg import FIXED

BASE = Path(__file__).resolve().parent
OUT = BASE/'out'
OUT.mkdir(exist_ok=True)
DENSITY = {'Balsa medium':.14, 'Birch ply':.65, 'PETG':1.27, 'Carbon':1.55,
           'Steel':7.85,'Birch dowel':.70,'PET bottle':1.38}
PALETTE = {'Balsa medium':'edca8f','Birch ply':'bc7942','PETG':'16788c',
           'Carbon':'243342','Electronics (lumped)':'37485d','Steel':'a5afb8',
           'Water':'279dde','PET bottle':'b6e1e7','EVA':'344151','silicone':'e88143'}

def audit(parts,system):
    # Reuse the archived material assignments and hardware allowances, never the old volumes.
    refs = {r['body']:r for r in ms.rows if 'Jigs' not in r['path']
            and r['path']!='Reservoir' and not r['body'].startswith('Body')}
    rows = []
    for n,g,s in parts:
        if s.isNull() or not s.Solids or not s.isValid() or any(x.Volume<=0 for x in s.Solids):
            raise ValueError('Invalid geometry '+n)
        v = s.Volume
        if system=='Airframe':
            r = refs.pop(n)
            mat = r['material']
            m = FIXED.get(n,0) if mat=='Electronics (lumped)' else v*DENSITY[mat]/1000
            family = r['path'].split('/')[0]
        else:
            import payload
            mat,m = ('Water',v*.000996) if g=='Water' else payload.mass(n,s)
            family=g
        rows.append(dict(body=n,name=r['name'] if system=='Airframe' else n,
                         path=family,group=g,material=mat,vol_mm3=round(v,4),mass_g=round(m,5),
                         xyz_mm=[round(q,5) for q in sum((t.CenterOfMass*t.Volume for t in s.Solids),App.Vector())/v],solids=len(s.Solids)))
    if system=='Airframe' and refs:
        raise ValueError(list(refs))
    extras={}
    if system=='Airframe':
        old=ms.rows
        ms.rows=rows
        try:
            for family in ms.EXTRA:
                extras[family]=sum(m for _,m in ms.group(family)[2])
        finally:
            ms.rows=old
    mass=moment=0
    for family in sorted(set(r['path'] for r in rows)-{'Water'}):
        subset=[r for r in rows if r['path']==family]
        m=sum(r['mass_g'] for r in subset)
        x=sum(r['mass_g']*r['xyz_mm'][0] for r in subset)/m
        mass+=m+extras.get(family,0)
        moment+=x*(m+extras.get(family,0))
    result=dict(dry_g=mass,x_mm=moment/mass,allowances_g=extras,parts=rows)
    print(system,mass,moment/mass,len(rows),flush=True)
    (OUT/(system+'.json')).write_text(json.dumps(result,indent=1)+'\n')
    return rows

def save(system,parts,rows):
    import FreeCADGui as Gui
    Gui.showMainWindow()
    Gui.getMainWindow().hide()
    doc=App.newDocument(system)
    import controls
    controls.install(doc,system)
    groups={}
    for (name,group,s),r in zip(parts,rows,strict=True):
        family=r['path']
        if family not in groups:
            groups[family]=doc.addObject('App::DocumentObjectGroup','AssemblyGroup')
            groups[family].Label=family
        o=doc.addObject('Part::Feature','Component')
        o.Label=name
        o.Shape=s
        groups[family].addObject(o)
        for typ,key,val in [('String','PartID',name),('String','Stock',r['material']),
                            ('String','Subsystem',group),('Float','EstimatedGrams',r['mass_g'])]:
            o.addProperty('App::Property'+typ,key,'Design')
            setattr(o,key,val)
        controls.bind(o,r)
        vo=o.ViewObject
        color=PALETTE.get(r['material'],'178fa3')
        if name.startswith('P11'): color='ed8b3f'
        if name.startswith(('P9','P10')): color='de5031'
        vo.ShapeColor=tuple(b/255 for b in bytes.fromhex(color))
        vo.LineColor=(.18,.19,.21)
        vo.LineWidth=1.0
        vo.Deviation=.18
        if name=='PROP-DISC': vo.Transparency=88
        if name.startswith('BOTTLE') or name=='P1-BOTTLE': vo.Transparency=74
        if group=='Water': vo.Transparency=42
    doc.recompute()
    view=Gui.getDocument(doc.Name).activeView()
    view.viewAxonometric()
    view.fitAll()
    path=OUT/(system+'.FCStd')
    assert all('Invalid' not in o.State for o in doc.Objects)
    doc.saveAs(str(path))
    App.closeDocument(doc.Name)
    d=App.openDocument(str(path))
    objs=[o for o in d.Objects if hasattr(o,'PartID')]
    assert len(objs)==len(rows)
    stored={r['body']:r for r in rows}
    for o in objs:
        assert o.Shape.isValid() and abs(o.Shape.Volume-stored[o.PartID]['vol_mm3'])<.01,o.PartID
    print(system,'verified reopened',len(objs),flush=True)
    App.closeDocument(d.Name)

def read(system):
    d=App.openDocument(str(OUT/(system+'.FCStd')))
    data=json.loads((OUT/(system+'.json')).read_text())
    shapes={o.PartID:o.Shape.copy() for o in d.Objects if hasattr(o,'PartID')}
    App.closeDocument(d.Name)
    return [(r['body'],r['group'],shapes[r['body']]) for r in data['parts']],data

def main(system):
    if system=='Aircraft':
        a,x=read('Airframe')
        p,y=read('Payload')
        rows=x['parts']+y['parts']
        parts=a+p
        m=x['dry_g']+y['dry_g']
        moment=x['dry_g']*x['x_mm']+y['dry_g']*y['x_mm']
        w,=[r for r in rows if r['path']=='Water']
        mw=w['mass_g']
        b=Part.makeCompound([s for _,_,s in parts]).BoundBox
        summary=dict(empty_g=m,empty_x_mm=moment/m,water_g=mw,water_x_mm=w['xyz_mm'][0],
                     full_g=m+mw,full_x_mm=(moment+mw*w['xyz_mm'][0])/(m+mw),
                     span_mm=b.YLength,length_mm=b.XLength)
        print(summary,flush=True)
        (OUT/'balance.json').write_text(json.dumps(summary,indent=2)+'\n')
    else:
        import importlib
        parts=list(importlib.import_module(system.lower()).build())
        rows=audit(parts,system)
    if '--step' in sys.argv:
        Part.makeCompound([s for _,_,s in parts]).exportStep(str(OUT/(system+'.step')))
    save(system,parts,rows)

if __name__=='__main__':
    main(sys.argv[1])
    sys.stdout.flush()
    os._exit(0)  # avoid Qt shutdown after embedded FreeCAD has closed all documents
