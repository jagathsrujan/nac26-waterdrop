"""Native FreeCAD document export, STEP AP214/p-curve export, and measured Rev C mass/CG/inertia audit."""
import FreeCAD as App
# Must be set BEFORE importing Part so OCCT writes STEP p-curves (write.surfacecurve.mode = 1).
App.ParamGet('User parameter:BaseApp/Preferences/Mod/Part/General').SetInt('WriteSurfaceCurveMode', 1)
App.ParamGet('User parameter:BaseApp/Preferences/Mod/Part/STEP').SetString('Scheme', 'AP214IS')

import Part
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lib"))
import paths
paths.setup()
from revc_config import CFG
import airframe

BASE = Path(__file__).resolve().parent
OUT = BASE / 'out'
OUT.mkdir(exist_ok=True)

DENSITY = {k: float(v) for k, v in CFG['materials']['densities_g_cm3'].items()}
_PROP = CFG['propulsion_and_radio']
FIXED = {
    'MOTOR': float(_PROP['motor_mass_g']),
    'COLLET': float(_PROP['prop_adapter_mass_g']),
    'PROP-DISC': float(_PROP['prop_mass_g']),
    'ESC': float(_PROP['esc_mass_g']),
    'BATTERY': float(_PROP['battery_mass_g']),
    'RECEIVER': float(_PROP['receiver_mass_g']),
    'TSERVO-R': float(_PROP['servo_mass_g']),
    'TSERVO-L': float(_PROP['servo_mass_g']),
    'RELEASE-SERVO': float(_PROP['servo_mass_g']),
    'SERVO-W-R': float(_PROP['servo_mass_g']),
    'SERVO-W-L': float(_PROP['servo_mass_g']),
}

PALETTE = {
    'Balsa medium': 'edca8f', 'Birch ply': 'bc7942', 'PETG': '16788c',
    'Carbon': '243342', 'Electronics (lumped)': '37485d', 'Steel': 'a5afb8',
    'Birch dowel': 'd4a76a', 'Water': '279dde', 'PET bottle': 'b6e1e7',
    'EVA': '344151', 'silicone': 'e88143',
}


def _inertia_tensor(solid_records, point_records, cg):
    """Compute inertia tensor about cg in g*mm^2 using I_ij = integral((r^2 delta_ij - r_i r_j) dm)."""
    gx, gy, gz = cg
    ixx = iyy = izz = ixy = ixz = iyz = 0.0
    for shape, mass_g, vol_mm3 in solid_records:
        if mass_g <= 0.0 or vol_mm3 <= 0.0:
            continue
        rho = mass_g / vol_mm3
        for t in shape.Solids:
            mt = rho * t.Volume
            ct = t.CenterOfMass
            dx, dy, dz = ct.x - gx, ct.y - gy, ct.z - gz
            M = t.MatrixOfInertia
            ixx += rho * M.A11 + mt * (dy * dy + dz * dz)
            iyy += rho * M.A22 + mt * (dx * dx + dz * dz)
            izz += rho * M.A33 + mt * (dx * dx + dy * dy)
            ixy += rho * M.A12 - mt * dx * dy
            ixz += rho * M.A13 - mt * dx * dz
            iyz += rho * M.A23 - mt * dy * dz
    for mass_g, xyz in point_records:
        if mass_g <= 0.0:
            continue
        dx, dy, dz = xyz[0] - gx, xyz[1] - gy, xyz[2] - gz
        ixx += mass_g * (dy * dy + dz * dz)
        iyy += mass_g * (dx * dx + dz * dz)
        izz += mass_g * (dx * dx + dy * dy)
        ixy -= mass_g * dx * dy
        ixz -= mass_g * dx * dz
        iyz -= mass_g * dy * dz
    return dict(Ixx=ixx, Iyy=iyy, Izz=izz, Ixy=ixy, Ixz=ixz, Iyz=iyz)


def audit(parts, system):
    rows = []
    solid_records = []
    for n, g, s in parts:
        if s.isNull() or not s.Solids or not s.isValid() or any(x.Volume <= 0 for x in s.Solids):
            raise ValueError('Invalid geometry ' + n)
        v = s.Volume
        if system == 'Airframe':
            meta = airframe.PART_META[n]
            mat = meta['material']
            m = FIXED.get(n, 0.0) if mat == 'Electronics (lumped)' else v * DENSITY[mat] / 1000.0
            family = meta['path']
            base_name = meta['name']
        else:
            import payload
            mat, m = ('Water', v * float(CFG['competition']['water_density_g_ml']) / 1000.0) if g == 'Water' else payload.mass(n, s)
            family = g
            base_name = n
        com = sum((t.CenterOfMass * t.Volume for t in s.Solids), App.Vector()) / v
        rows.append(dict(
            body=n, name=base_name, path=family, group=g, material=mat,
            vol_mm3=round(v, 4), mass_g=round(m, 5),
            xyz_mm=[round(q, 5) for q in com], solids=len(s.Solids),
        ))
        if family != 'Water':
            solid_records.append((s, m, v))

    onboard = CFG['reconciled_allowances']['onboard_items']
    if system == 'Airframe':
        allow_items = [it for it in onboard if it['group'] != 'Reservoir']
    else:
        allow_items = [it for it in onboard if it['group'] == 'Reservoir']

    extras = {}
    for it in allow_items:
        extras[it['group']] = round(extras.get(it['group'], 0.0) + float(it['mass_g']), 5)

    # Exact 3D CG (dry, excluding Water)
    dry_rows = [r for r in rows if r['path'] != 'Water']
    mass = sum(r['mass_g'] for r in dry_rows) + sum(float(it['mass_g']) for it in allow_items)
    mx = sum(r['mass_g'] * r['xyz_mm'][0] for r in dry_rows) + sum(float(it['mass_g']) * it['xyz_mm'][0] for it in allow_items)
    my = sum(r['mass_g'] * r['xyz_mm'][1] for r in dry_rows) + sum(float(it['mass_g']) * it['xyz_mm'][1] for it in allow_items)
    mz = sum(r['mass_g'] * r['xyz_mm'][2] for r in dry_rows) + sum(float(it['mass_g']) * it['xyz_mm'][2] for it in allow_items)
    cg = [mx / mass, my / mass, mz / mass]

    point_records = [(float(it['mass_g']), it['xyz_mm']) for it in allow_items]
    I_gmm2 = _inertia_tensor(solid_records, point_records, cg)
    I_kgm2 = {k: round(val * 1e-9, 8) for k, val in I_gmm2.items()}

    multi_solid = [r['body'] for r in rows if r['solids'] != 1]
    result = dict(
        revision=CFG['revision'],
        dry_g=round(mass, 5),
        x_mm=round(cg[0], 5),
        cg_mm=[round(q, 5) for q in cg],
        inertia_convention='I_ij = integral((r^2 delta_ij - r_i r_j) dm) about CG in wing frame (X aft, Y right, Z up)',
        inertia_g_mm2={k: round(val, 2) for k, val in I_gmm2.items()},
        inertia_kg_m2=I_kgm2,
        allowances_g=extras,
        allowance_items=allow_items,
        multi_solid_parts=multi_solid,
        parts=rows,
    )
    print(system, round(mass, 3), [round(q, 3) for q in cg], 'parts:', len(rows), 'multi_solid:', multi_solid, flush=True)
    (OUT / (system + '.json')).write_text(json.dumps(result, indent=1) + '\n')
    return rows


def save(system, parts, rows):
    import FreeCADGui as Gui
    Gui.showMainWindow()
    Gui.getMainWindow().hide()
    doc = App.newDocument(system)
    import controls
    controls.install(doc, system)
    groups = {}
    for (name, group, s), r in zip(parts, rows, strict=True):
        family = r['path']
        if family not in groups:
            groups[family] = doc.addObject('App::DocumentObjectGroup', 'AssemblyGroup')
            groups[family].Label = family
        o = doc.addObject('Part::Feature', 'Component')
        o.Label = name
        o.Shape = s
        groups[family].addObject(o)
        for typ, key, val in [('String', 'PartID', name), ('String', 'Stock', r['material']),
                              ('String', 'Subsystem', group), ('Float', 'EstimatedGrams', r['mass_g'])]:
            o.addProperty('App::Property' + typ, key, 'Design')
            setattr(o, key, val)
        controls.bind(o, r)
        vo = o.ViewObject
        color = PALETTE.get(r['material'], '178fa3')
        if name.startswith('P11'):
            color = 'ed8b3f'
        if name.startswith(('P9', 'P10')):
            color = 'de5031'
        vo.ShapeColor = tuple(b / 255 for b in bytes.fromhex(color))
        vo.LineColor = (.18, .19, .21)
        vo.LineWidth = 1.0
        vo.Deviation = .18
        if name == 'PROP-DISC':
            vo.Transparency = 88
        if name.startswith('BOTTLE') or name == 'P1-BOTTLE':
            vo.Transparency = 74
        if group == 'Water':
            vo.Transparency = 42
    doc.recompute()
    view = Gui.getDocument(doc.Name).activeView()
    view.viewAxonometric()
    view.fitAll()
    path = OUT / (system + '.FCStd')
    assert all('Invalid' not in o.State for o in doc.Objects)
    doc.saveAs(str(path))
    App.closeDocument(doc.Name)
    d = App.openDocument(str(path))
    objs = [o for o in d.Objects if hasattr(o, 'PartID')]
    assert len(objs) == len(rows)
    stored = {r['body']: r for r in rows}
    for o in objs:
        assert o.Shape.isValid() and abs(o.Shape.Volume - stored[o.PartID]['vol_mm3']) < .01, o.PartID
    print(system, 'verified reopened', len(objs), flush=True)
    App.closeDocument(d.Name)


def read(system):
    d = App.openDocument(str(OUT / (system + '.FCStd')))
    data = json.loads((OUT / (system + '.json')).read_text())
    shapes = {o.PartID: o.Shape.copy() for o in d.Objects if hasattr(o, 'PartID')}
    App.closeDocument(d.Name)
    return [(r['body'], r['group'], shapes[r['body']]) for r in data['parts']], data


def _combine_inertia(sub_list, cg_tot):
    """Combine subsystem inertia tensors (g*mm^2 about own CG) to total CG via parallel-axis theorem."""
    gx, gy, gz = cg_tot
    out = {k: 0.0 for k in ('Ixx', 'Iyy', 'Izz', 'Ixy', 'Ixz', 'Iyz')}
    for m, cg, I in sub_list:
        dx, dy, dz = cg[0] - gx, cg[1] - gy, cg[2] - gz
        out['Ixx'] += I['Ixx'] + m * (dy * dy + dz * dz)
        out['Iyy'] += I['Iyy'] + m * (dx * dx + dz * dz)
        out['Izz'] += I['Izz'] + m * (dx * dx + dy * dy)
        out['Ixy'] += I['Ixy'] - m * dx * dy
        out['Ixz'] += I['Ixz'] - m * dx * dz
        out['Iyz'] += I['Iyz'] - m * dy * dz
    return out


def main(system):
    if system == 'Aircraft':
        a, x = read('Airframe')
        p, y = read('Payload')
        rows = x['parts'] + y['parts']
        parts = a + p
        mx_dry = x['dry_g']
        my_dry = y['dry_g']
        m = mx_dry + my_dry
        cg_a = x.get('cg_mm', [x['x_mm'], 0.0, 0.0])
        cg_p = y.get('cg_mm', [y['x_mm'], 0.0, 0.0])
        cg_empty = [(mx_dry * cg_a[i] + my_dry * cg_p[i]) / m for i in range(3)]
        w, = [r for r in rows if r['path'] == 'Water']
        mw = w['mass_g']
        cg_w = w['xyz_mm']
        cg_full = [(m * cg_empty[i] + mw * cg_w[i]) / (m + mw) for i in range(3)]
        b = Part.makeCompound([s for _, _, s in parts]).BoundBox
        summary = dict(
            revision=CFG['revision'],
            empty_g=round(m, 4),
            empty_x_mm=round(cg_empty[0], 4),
            empty_cg_mm=[round(q, 4) for q in cg_empty],
            water_g=round(mw, 4),
            water_x_mm=round(cg_w[0], 4),
            water_cg_mm=[round(q, 4) for q in cg_w],
            full_g=round(m + mw, 4),
            full_x_mm=round(cg_full[0], 4),
            full_cg_mm=[round(q, 4) for q in cg_full],
            span_mm=round(b.YLength, 4),
            length_mm=round(b.XLength, 4),
        )
        if 'inertia_g_mm2' in x and 'inertia_g_mm2' in y:
            I_emp = _combine_inertia([(mx_dry, cg_a, x['inertia_g_mm2']), (my_dry, cg_p, y['inertia_g_mm2'])], cg_empty)
            water_shape = next(s for n, g, s in p if g == 'Water')
            I_w = _inertia_tensor([(water_shape, mw, water_shape.Volume)], [], cg_w)
            I_full = _combine_inertia([(m, cg_empty, I_emp), (mw, cg_w, I_w)], cg_full)
            summary['empty_inertia_kg_m2'] = {k: round(v * 1e-9, 8) for k, v in I_emp.items()}
            summary['full_inertia_kg_m2'] = {k: round(v * 1e-9, 8) for k, v in I_full.items()}
        print(summary, flush=True)
        (OUT / 'balance.json').write_text(json.dumps(summary, indent=2) + '\n')
    else:
        import importlib
        parts = list(importlib.import_module(system.lower()).build())
        rows = audit(parts, system)
    if '--step' in sys.argv:
        Part.makeCompound([s for _, _, s in parts]).exportStep(str(OUT / (system + '.step')))
    save(system, parts, rows)


if __name__ == '__main__':
    main(sys.argv[1])
    sys.stdout.flush()
    os._exit(0)  # avoid Qt shutdown after embedded FreeCAD has closed all documents
