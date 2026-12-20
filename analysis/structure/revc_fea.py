"""Rev C Structural & CalculiX 2.23 FEA Verification Pipeline.

Reproducible 3D orthotropic/laminate finite-element analysis (FreeCAD OCCT geometry ->
BooleanFragments conformal interfaces -> Gmsh 4.15.2 C3D10 quadratic tetrahedra ->
CalculiX 2.23 *ELASTIC, TYPE=ENGINEERING CONSTANTS + *ORIENTATION per ply) plus
independent analytical beam/plate/load-path hand calculations and figure generation.

Run with FreeCAD Python:
    PYTHONPATH=/Applications/FreeCAD.app/Contents/Resources/lib \
      /Applications/FreeCAD.app/Contents/Resources/bin/python analysis/structure/revc_fea.py

Outputs under analysis/structure/revc_cases/:
  - Per-case .brep, .geo, .inp, .dat, .frd files
  - revc_fea_results.json (complete numerical summary, convergence, RF balance, load path)
  - fs_option_comparison.png
  - fs_revc_stress_disp.png
  - wing_spar_stress_disp.png
  - pod_side_stress_disp.png
"""
# IMPORTANT: FreeCAD must be imported FIRST so its interpreter init does not reset __main__!
import FreeCAD as App
import Part
from BOPTools import SplitAPI

import json
import math
import os
import shutil
import subprocess
import sys
import time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
from matplotlib.gridspec import GridSpec

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT_DIR = os.path.join(HERE, "revc_cases")
GMSH_BIN = "/Applications/FreeCAD.app/Contents/Resources/bin/gmsh"
CCX_BIN = "/Applications/FreeCAD.app/Contents/Resources/bin/ccx"

sys.path.insert(0, os.path.join(ROOT, "aircraft", "lib"))
import paths  # noqa: E402
paths.setup()

CFG = json.load(open(os.path.join(ROOT, "aircraft", "config_revc.json")))
AIRFRAME_JSON = json.load(open(os.path.join(ROOT, "aircraft", "freecad", "out", "Airframe.json")))
PAYLOAD_JSON = json.load(open(os.path.join(ROOT, "aircraft", "freecad", "out", "Payload.json")))
BALANCE_JSON = json.load(open(os.path.join(ROOT, "aircraft", "freecad", "out", "balance.json")))

G_ACC = 9.80665  # standard gravity (m/s^2)
LF_ULT = 1.5     # project ultimate load factor (applied ONCE)

# =============================================================================
# 1. Material Allowables & Elastic Constants (USDA FPL-GTR-190 Ch.5, 5th pct)
# =============================================================================
BAL = CFG["materials"]["allowables_5th_pct_MPa"]["balsa_012"]
BIR = CFG["materials"]["allowables_5th_pct_MPa"]["birch_ply_veneer"]
CARB = {
    "E": 28000.0,       # MPa (Easy Composites TDS lower bound)
    "nu": 0.30,
    "sigma_t": 400.0,   # MPa
    "sigma_c": 200.0,   # MPa
    "sigma_flex": 250.0,
    "G_est": 3500.0,    # MPa (UD pultrusion matrix-dominated G_LT est.; checked conservatively)
    "tau_ult_est": 25.0,  # MPa (pultrusion interlaminar/torsional shear lower bound est.)
}
EVA_NOM_E = 0.50  # MPa (nominal closed-cell craft/Evazote secant modulus, references.md)

# Plane-stress veneer stiffness matrix [Q] for paper birch veneer (0 deg = L, 90 deg = T)
def _plane_stress_Q(EL, ET, GLT, nuLT):
    nuTL = nuLT * ET / EL
    den = 1.0 - nuLT * nuTL
    return EL / den, ET / den, nuLT * ET / den, GLT

QB_L, QB_T, QB_LT, QB_G = _plane_stress_Q(BAL["E_L"], BAL["E_T"], BAL["G_LT"], BAL["nu_LT"])
QH_L, QH_T, QH_LT, QH_G = _plane_stress_Q(BIR["E_L"], BIR["E_T"], BIR["G_LT"], BIR["nu_LT"])

def birch_3ply_effective(et_scale=1.0):
    """Exact CLT [A]/t effective 3D orthotropic constants for a 1.5 mm 3-ply (0/90/0) birch sheet.
    et_scale < 1.0 simulates degraded transverse matrix stiffness after first-ply microcracking."""
    EL = BIR["E_L"]
    ET = BIR["E_T"] * et_scale
    ER = BIR["E_R"]
    GLT = BIR["G_LT"] * (0.5 + 0.5 * et_scale)
    GLR = BIR["G_LR"]
    GRT = BIR["G_RT"]
    nuLT = BIR["nu_LT"] * et_scale
    q11, q22, q12, q66 = _plane_stress_Q(EL, ET, GLT, nuLT)
    a11 = (2.0 * q11 + q22) / 3.0
    a22 = (q11 + 2.0 * q22) / 3.0
    a12 = q12
    e1 = a11 - (a12 * a12) / a22
    e2 = a22 - (a12 * a12) / a11
    nu12 = a12 / a22
    g13 = (2.0 * GLR + GRT) / 3.0
    g23 = (GLR + 2.0 * GRT) / 3.0
    return dict(
        E1=e1, E2=e2, E3=ER,
        nu12=nu12, nu13=BIR["nu_LR"], nu23=BIR["nu_RT"],
        G12=q66, G13=g13, G23=g23,
    )

def balsa_ortho_LTR():
    """Balsa (0.12 g/cm3) with local (1=L, 2=T, 3=R) positive-definite engineering constants."""
    nu_TR = BAL["nu_RT"] * BAL["E_T"] / BAL["E_R"]
    return dict(
        E1=BAL["E_L"], E2=BAL["E_T"], E3=BAL["E_R"],
        nu12=BAL["nu_LT"], nu13=BAL["nu_LR"], nu23=nu_TR,
        G12=BAL["G_LT"], G13=BAL["G_LR"], G23=BAL["G_RT"],
    )

def birch_veneer_ortho_LTR():
    """Single birch veneer (1=L, 2=T, 3=R)."""
    return dict(
        E1=BIR["E_L"], E2=BIR["E_T"], E3=BIR["E_R"],
        nu12=BIR["nu_LT"], nu13=BIR["nu_LR"], nu23=BIR["nu_RT"],
        G12=BIR["G_LT"], G13=BIR["G_LR"], G23=BIR["G_RT"],
    )

def format_ccx_ortho(name, m):
    return (
        f"*MATERIAL, NAME={name}\n"
        f"*ELASTIC, TYPE=ENGINEERING CONSTANTS\n"
        f"{m['E1']:.4f}, {m['E2']:.4f}, {m['E3']:.4f}, "
        f"{m['nu12']:.6f}, {m['nu13']:.6f}, {m['nu23']:.6f}, "
        f"{m['G12']:.4f}, {m['G13']:.4f}\n"
        f"{m['G23']:.4f}\n"
    )

# =============================================================================
# 2. Conformal Gmsh + CalculiX 2.23 + Element-Pure C3D10 Post-Processing Engine
# =============================================================================
C3D10_FACES = [(0, 1, 2, "P1"), (0, 3, 1, "P2"), (1, 3, 2, "P3"), (2, 3, 0, "P4")]
_AG = 0.5854101966249685
_BG = 0.1381966011250105
_GP_COORDS = [(_BG, _BG, _BG), (_AG, _BG, _BG), (_BG, _AG, _BG), (_BG, _BG, _AG)]
_EXTRAP_M = np.linalg.inv(np.array([
    [1.0 - 3.0 * _BG, _BG, _BG, _BG],
    [_BG, _AG, _BG, _BG],
    [_BG, _BG, _AG, _BG],
    [_BG, _BG, _BG, _AG],
]))

def _c3d10_dN_dxi(r, s, t):
    L = np.array([1.0 - r - s - t, r, s, t])
    dL = np.array([[-1., -1., -1.], [1., 0., 0.], [0., 1., 0.], [0., 0., 1.]])
    dN = np.zeros((10, 3))
    for i in range(4):
        dN[i] = (4.0 * L[i] - 1.0) * dL[i]
    for k, (a, b) in enumerate([(0, 1), (1, 2), (2, 0), (0, 3), (1, 3), (2, 3)]):
        dN[4 + k] = 4.0 * (L[a] * dL[b] + L[b] * dL[a])
    return dN

_DN_GP = [_c3d10_dN_dxi(*pt) for pt in _GP_COORDS]


def mesh_conformal_solids(case_dir, named_solids, h_min, h_max):
    """Create conformal C3D10 mesh via OCCT BooleanFragments + Gmsh 4.15.2.
    named_solids: list of (name, Part.Shape) tuples.
    Returns (nodes_dict, elems_dict, elsets_dict)."""
    os.makedirs(case_dir, exist_ok=True)
    names = [n for n, _ in named_solids]
    shapes = [s.Solids[0] if len(s.Solids) == 1 else s for _, s in named_solids]
    if len(shapes) > 1:
        comp = SplitAPI.booleanFragments(shapes, "Standard", 0.0)
    else:
        comp = Part.makeCompound(shapes)
    if len(comp.Solids) != len(shapes):
        raise RuntimeError(f"{case_dir}: BooleanFragments produced {len(comp.Solids)} solids, expected {len(shapes)}")

    # Match each fragmented solid back to its name by centroid proximity
    orig_centers = [s.CenterOfMass for s in shapes]
    orig_vols = [s.Volume for s in shapes]
    vol_map = {}
    used = set()
    for idx_frag, sf in enumerate(comp.Solids):
        cf = sf.CenterOfMass
        vf = sf.Volume
        best_j = min(
            (j for j in range(len(shapes)) if j not in used),
            key=lambda j: (cf - orig_centers[j]).Length + 0.01 * abs(vf - orig_vols[j]),
        )
        used.add(best_j)
        vol_map[names[best_j]] = idx_frag + 1  # Gmsh 1-based volume tag

    brep_path = os.path.join(case_dir, "geom.brep")
    comp.exportBrep(brep_path)

    geo_lines = [
        'SetFactory("OpenCASCADE");',
        'Merge "geom.brep";',
    ]
    for nm, vtag in vol_map.items():
        geo_lines.append(f'Physical Volume("{nm}") = {{{vtag}}};')
    geo_lines += [
        f"Mesh.CharacteristicLengthMin = {h_min};",
        f"Mesh.CharacteristicLengthMax = {h_max};",
        "Mesh.ElementOrder = 2;",
        "Mesh.SecondOrderLinear = 1;",
        "Mesh.Optimize = 1;",
        "Mesh.OptimizeNetgen = 1;",
        "Mesh.SaveGroupsOfNodes = 0;",
    ]
    geo_path = os.path.join(case_dir, "mesh.geo")
    with open(geo_path, "w") as f:
        f.write("\n".join(geo_lines) + "\n")

    res = subprocess.run(
        [GMSH_BIN, "-3", "mesh.geo", "-format", "inp", "-o", "mesh.inp"],
        cwd=case_dir, capture_output=True, text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"Gmsh failed in {case_dir}:\n{res.stderr[-800:]}")
    return parse_gmsh_inp(os.path.join(case_dir, "mesh.inp"))


def parse_gmsh_inp(inp_path):
    nodes, elems, elsets = {}, {}, {}
    cur_sec = cur_elset = None
    with open(inp_path, "r") as f:
        for ln in f:
            s = ln.strip()
            if not s or s.startswith("**"):
                continue
            if s.startswith("*"):
                up = s.upper()
                if up.startswith("*NODE"):
                    cur_sec = "NODE"
                elif up.startswith("*ELEMENT"):
                    cur_sec = "ELEM"
                    cur_elset = [p.split("=")[1].strip() for p in s.split(",") if "ELSET=" in p.upper()][0]
                    elsets.setdefault(cur_elset, [])
                elif up.startswith("*ELSET"):
                    cur_sec = "ELSET"
                    cur_elset = [p.split("=")[1].strip() for p in s.split(",") if "ELSET=" in p.upper()][0]
                    elsets.setdefault(cur_elset, [])
                else:
                    cur_sec = None
                continue
            parts = [p.strip() for p in s.split(",") if p.strip()]
            if cur_sec == "NODE":
                nodes[int(parts[0])] = np.array([float(parts[1]), float(parts[2]), float(parts[3])])
            elif cur_sec == "ELEM":
                eid = int(parts[0])
                elems[eid] = [int(x) for x in parts[1:]]
                elsets[cur_elset].append(eid)
            elif cur_sec == "ELSET":
                elsets[cur_elset].extend(int(x) for x in parts)
    return nodes, elems, elsets


def find_loaded_faces(nodes, elems, eids, face_filter):
    """Return list of (eid, ptag) and total area of C3D10 boundary faces passing face_filter(p0, p1, p2)."""
    loaded = []
    tot_area = 0.0
    for eid in eids:
        c = elems[eid]
        for i0, i1, i2, ptag in C3D10_FACES:
            p0, p1, p2 = nodes[c[i0]], nodes[c[i1]], nodes[c[i2]]
            if face_filter(p0, p1, p2):
                area = 0.5 * float(np.linalg.norm(np.cross(p1 - p0, p2 - p0)))
                if area > 1e-9:
                    tot_area += area
                    loaded.append((eid, ptag))
    return loaded, tot_area


def run_ccx(case_dir, job_name="job"):
    env = os.environ.copy()
    env["OMP_NUM_THREADS"] = "4"
    t0 = time.time()
    res = subprocess.run([CCX_BIN, "-i", job_name], cwd=case_dir, env=env, capture_output=True, text=True)
    dt = time.time() - t0
    if res.returncode != 0:
        raise RuntimeError(f"CalculiX failed in {case_dir}/{job_name}:\n{res.stdout[-800:]}\n{res.stderr[-800:]}")
    return dt


def parse_dat_rf(dat_path):
    """Extract total reaction force (fx, fy, fz) from *NODE PRINT, TOTALS=ONLY in .dat."""
    lines = open(dat_path).readlines()
    for i, ln in enumerate(lines):
        if "total force (fx,fy,fz)" in ln.lower():
            for j in range(i + 1, min(i + 5, len(lines))):
                toks = lines[j].split()
                if len(toks) == 3:
                    try:
                        return tuple(float(x) for x in toks)
                    except ValueError:
                        pass
    raise RuntimeError(f"Could not find total reaction force in {dat_path}")


def parse_frd_disp(frd_path):
    """Parse exact nodal displacements U = {nid: np.array([ux, uy, uz])} from CalculiX .frd."""
    U = {}
    with open(frd_path, "r") as f:
        lines = f.readlines()
    i, n = 0, len(lines)
    while i < n:
        if lines[i].startswith("  100C") and i + 1 < n and "DISP" in lines[i + 1]:
            i += 2
            while i < n and lines[i].startswith(" -5"):
                i += 1
            while i < n and not lines[i].startswith(" -3"):
                if lines[i].startswith(" -1"):
                    nid = int(lines[i][3:13])
                    s = lines[i][13:]
                    U[nid] = np.array([float(s[0:12]), float(s[12:24]), float(s[24:36])])
                i += 1
            break
        i += 1
    return U


def elset_pure_nodal_strains(nodes, elems, U, eids):
    """Compute exact material-pure nodal strains (exx, eyy, ezz, gxy, gyz, gzx) averaged ONLY
    over elements belonging to eids (zero cross-material interface contamination!).
    Returns (nids_arr, xyz_arr, eps_arr) for all corner nodes in eids."""
    ne = len(eids)
    conn = np.array([elems[e] for e in eids], dtype=np.int64)
    X = np.array([[nodes[int(n)] for n in row] for row in conn], dtype=np.float64)
    Ue = np.array([[U[int(n)] for n in row] for row in conn], dtype=np.float64)
    eps_gp = np.zeros((ne, 4, 6), dtype=np.float64)
    for g in range(4):
        dN = _DN_GP[g]
        J = np.einsum("ki,nkj->nij", dN, X)
        invJ = np.linalg.inv(J)
        dN_dx = np.einsum("nji,ki->nkj", invJ, dN)
        gU = np.einsum("nka,nkb->nab", Ue, dN_dx)
        eps_gp[:, g, 0] = gU[:, 0, 0]
        eps_gp[:, g, 1] = gU[:, 1, 1]
        eps_gp[:, g, 2] = gU[:, 2, 2]
        eps_gp[:, g, 3] = gU[:, 0, 1] + gU[:, 1, 0]
        eps_gp[:, g, 4] = gU[:, 1, 2] + gU[:, 2, 1]
        eps_gp[:, g, 5] = gU[:, 2, 0] + gU[:, 0, 2]
    eps_c = np.einsum("cg,ngk->nck", _EXTRAP_M, eps_gp)
    node_sum = {}
    node_cnt = {}
    for ie in range(ne):
        for ci in range(4):
            nid = int(conn[ie, ci])
            if nid in node_sum:
                node_sum[nid] += eps_c[ie, ci]
                node_cnt[nid] += 1
            else:
                node_sum[nid] = eps_c[ie, ci].copy()
                node_cnt[nid] = 1
    nids = np.array(sorted(node_sum.keys()), dtype=np.int64)
    xyz = np.array([nodes[int(n)] for n in nids], dtype=np.float64)
    eps = np.array([node_sum[int(n)] / node_cnt[int(n)] for n in nids], dtype=np.float64)
    return nids, xyz, eps


def write_nset(f, name, node_ids):
    f.write(f"*NSET, NSET={name}\n")
    for i in range(0, len(node_ids), 16):
        f.write(",".join(str(n) for n in node_ids[i:i + 16]) + "\n")


# =============================================================================
# 3. CASE 1 — Front Stop FS (Nose-In 10 g Ultimate, F_ult = 152.88 N)
# =============================================================================
def build_sharp_fs_option_a():
    """Construct exact Rev B baseline FS (2 x 1.5 mm, 22 mm spokes, SHARP 90 deg window corners,
    WITH exact L-notches and tabs, NO EVA pad) for apples-to-apples comparison vs Rev C."""
    import geo as G
    import pod as POD
    import revb_params as RV
    g = POD.GEOM["FS"]
    h, zfl, ztp = g["hi"], g["zfl"], g["ztp"]
    zc = POD.RP.AXIS_Z
    outline = POD.former_outline("FS", g, "stop")
    # Cutters: same L-notches + D50 center hole + 4 SHARP 90-deg window corners (no R3 fillet)
    cl = POD.strip_notches(g)
    r_in, r_out = POD.BP.STOP_ANNULUS
    rim, sp = POD.BP.STOP_RIM, POD.BP.STOP_SPOKE / 2.0
    cl.append(("circle", 0.0, zc, r_in))
    for sy in (1, -1):
        for sz in (1, -1):
            y0, y1 = sorted((sy * sp, sy * (h - rim)))
            z0, z1 = sorted((zc + sz * sp, (ztp - rim) if sz > 0 else (zfl + rim)))
            win = G.poly_minus_disk(G.rect(y0, y1, z0, z1), (0.0, zc), r_out)
            cl.append(win)

    def _prism_yz(prof, x0, x1):
        if isinstance(prof, tuple) and prof[0] == "circle":
            _, cy, cz, r = prof
            return Part.makeCylinder(r, x1 - x0, App.Vector(x0, cy, cz), App.Vector(1, 0, 0))
        pts = [App.Vector(x0, y, z) for y, z in prof]
        wire = Part.makePolygon(pts + [pts[0]])
        return Part.Face(wire).extrude(App.Vector(x1 - x0, 0, 0))

    x_aft = g["x1"]  # -27.2226
    solids = []
    for k, (xa, xb) in enumerate([(x_aft - 3.0, x_aft - 1.5), (x_aft - 1.5, x_aft)]):
        s = _prism_yz(outline, xa, xb)
        tools = [_prism_yz(c, xa - 1.0, xb + 1.0) for c in cl]
        s = s.cut(tools)
        solids.append((f"FS{k + 1}", s))
    return solids


def run_fs_case(
    tag,
    named_solids,
    layup_grains,
    has_pad,
    h_min=1.4,
    h_max=3.0,
    bc_mode="realistic_3side",
    contact_mode="ring_30_36",
    et_scale=1.0,
    reuse_mesh_from=None,
):
    """Run one 3D CalculiX C3D10 FEA case for Front Stop FS.
    layup_grains: dict mapping elset name -> 'Y' (0 deg) or 'Z' (90 deg).
    """
    m_res_loaded_kg = (CFG["competition"]["water_g"] + PAYLOAD_JSON["dry_g"]) / 1000.0
    F_ult = LF_ULT * 10.0 * G_ACC * m_res_loaded_kg  # 152.88 N

    case_dir = os.path.join(OUT_DIR, f"fs_{tag}")
    os.makedirs(case_dir, exist_ok=True)
    if reuse_mesh_from is not None:
        src_mesh = os.path.join(OUT_DIR, f"fs_{reuse_mesh_from}", "mesh.inp")
        shutil.copy2(src_mesh, os.path.join(case_dir, "mesh.inp"))
        nodes, elems, elsets = parse_gmsh_inp(os.path.join(case_dir, "mesh.inp"))
    else:
        nodes, elems, elsets = mesh_conformal_solids(case_dir, named_solids, h_min, h_max)

    # Identify loaded plane (aft-most face of FSPAD if present, else aft-most face of last FS sheet)
    load_elset = "FSPAD" if has_pad else list(layup_grains.keys())[-1]
    x_load = max(nodes[n][0] for e in elsets[load_elset] for n in elems[e][:4])
    zc = float(CFG["payload"]["axis_z_mm"])  # -60.0

    def _in_contact(p0, p1, p2):
        if abs(p0[0] - x_load) > 1.5e-2 or abs(p1[0] - x_load) > 1.5e-2 or abs(p2[0] - x_load) > 1.5e-2:
            return False
        cy = (p0[1] + p1[1] + p2[1]) / 3.0
        cz = (p0[2] + p1[2] + p2[2]) / 3.0
        r = math.hypot(cy, cz - zc)
        if contact_mode == "ring_30_36":
            return 30.0 <= r <= 36.0
        elif contact_mode == "eva_25_40":
            return 25.0 <= r <= 40.0
        elif contact_mode in ("petaloid_5", "petaloid_5_rot36"):
            if not (25.0 <= r <= 36.0):
                return False
            ang = math.degrees(math.atan2(cz - zc, cy)) % 360.0
            off = 0.0 if contact_mode == "petaloid_5" else 36.0
            # 5 discrete PET bottle petaloid feet, each 22 deg wide (total 110 deg / 360 deg = 30.6% arc)
            for k in range(5):
                center = (90.0 + off + 72.0 * k) % 360.0
                diff = abs((ang - center + 180.0) % 360.0 - 180.0)
                if diff <= 11.0:
                    return True
            return False
        raise ValueError(contact_mode)

    loaded_faces, loaded_area = find_loaded_faces(nodes, elems, elsets[load_elset], _in_contact)
    if loaded_area <= 1.0:
        raise RuntimeError(f"FS {tag}: loaded_area too small ({loaded_area})")
    press = F_ult / loaded_area

    # Identify FS wood nodes (exclude FSPAD)
    x_wood_max = max(nodes[n][0] for nm in layup_grains for e in elsets[nm] for n in elems[e][:4])
    fix_nodes = []
    for nid, (x, y, z) in nodes.items():
        if x > x_wood_max + 0.02:
            continue
        if bc_mode == "realistic_3side":
            # Glued side edges & side tabs (|Y|>=52), glued bottom floor edge & floor tabs (Z<=-115.5)
            # Top edge Z=-5.0 is FREE (magnetic removable hatch); L-notches are FREE (conservative)
            if abs(y) >= 51.98 or z <= -115.48:
                fix_nodes.append(nid)
        elif bc_mode == "tabs_only":
            # Worst-case: ONLY the 6 side tabs (|Y|>52.05) and 3 floor tabs (Z<-115.55) react load
            if abs(y) >= 52.05 or z <= -115.55:
                fix_nodes.append(nid)
        elif bc_mode == "revb_4side":
            # Rev B comparison: all 4 outer edges including top edge Z=-5.0 clamped
            if abs(y) >= 51.98 or z <= -115.48 or z >= -5.02:
                fix_nodes.append(nid)
        else:
            raise ValueError(bc_mode)
    fix_nodes.sort()

    mat_birch = birch_3ply_effective(et_scale=et_scale)
    job_inp = os.path.join(case_dir, "job.inp")
    with open(job_inp, "w") as f:
        f.write("*INCLUDE, INPUT=mesh.inp\n")
        write_nset(f, "FIX", fix_nodes)
        f.write("*ORIENTATION, NAME=ORI_Y\n0., 1., 0.,  0., 0., 1.\n")
        f.write("*ORIENTATION, NAME=ORI_Z\n0., 0., 1.,  0., -1., 0.\n")
        f.write(format_ccx_ortho("BIRCH_3PLY", mat_birch))
        if has_pad:
            f.write(f"*MATERIAL, NAME=EVA_PAD\n*ELASTIC\n{EVA_NOM_E:.4f}, 0.30\n")
        for nm, gr in layup_grains.items():
            ori = "ORI_Y" if gr == "Y" else "ORI_Z"
            f.write(f"*SOLID SECTION, ELSET={nm}, MATERIAL=BIRCH_3PLY, ORIENTATION={ori}\n")
        if has_pad:
            f.write("*SOLID SECTION, ELSET=FSPAD, MATERIAL=EVA_PAD\n")
        f.write("*STEP\n*STATIC\n*BOUNDARY\nFIX, 1, 3, 0.0\n*DLOAD\n")
        for eid, ptag in loaded_faces:
            f.write(f"{eid}, {ptag}, {press:.6f}\n")
        f.write("*NODE PRINT, NSET=FIX, TOTALS=ONLY\nRF\n")
        f.write("*NODE FILE\nU, RF\n")
        f.write("*EL FILE\nS, E\n*END STEP\n")

    dt = run_ccx(case_dir, "job")
    rf = parse_dat_rf(os.path.join(case_dir, "job.dat"))
    rf_err_pct = abs(rf[0] - F_ult) / F_ult * 100.0  # applied is -X, so RF_x = +F_ult
    U = parse_frd_disp(os.path.join(case_dir, "job.frd"))

    # Max deflection on birch plate (not soft EVA compression!) and on EVA front face
    wood_nids = sorted({n for nm in layup_grains for e in elsets[nm] for n in elems[e]})
    ux_wood = np.array([U[n][0] for n in wood_nids])
    max_disp_wood = float(np.max(np.abs(ux_wood)))
    max_disp_pad = float(np.max([abs(U[n][0]) for e in elsets["FSPAD"] for n in elems[e]])) if has_pad else max_disp_wood

    # Material-pure element-set strain -> exact face veneer & core veneer stresses on EVERY sheet
    q_l, q_t, q_lt, q_g = _plane_stress_Q(
        BIR["E_L"], BIR["E_T"] * et_scale, BIR["G_LT"] * (0.5 + 0.5 * et_scale), BIR["nu_LT"] * et_scale
    )
    ply_results = {}
    ply_fields = {}  # saved for contour plotting
    worst_along_fos = 1e9
    worst_across_face_fos = 1e9
    worst_across_core_fos = 1e9
    worst_shear_fos = 1e9

    for nm, gr in layup_grains.items():
        nids, xyz, eps = elset_pure_nodal_strains(nodes, elems, U, elsets[nm])
        eyy, ezz, gyz = eps[:, 1], eps[:, 2], eps[:, 4]
        gxy, gzx = eps[:, 3], eps[:, 5]
        # Face veneer (grain = gr) at sheet nodes
        if gr == "Y":
            sf_L = q_l * eyy + q_lt * ezz
            sf_T = q_lt * eyy + q_t * ezz
            sc_L = q_l * ezz + q_lt * eyy
            sc_T = q_lt * ezz + q_t * eyy
        else:
            sf_L = q_l * ezz + q_lt * eyy
            sf_T = q_lt * ezz + q_t * eyy
            sc_L = q_l * eyy + q_lt * ezz
            sc_T = q_lt * eyy + q_t * ezz
        tau_yz = q_g * gyz
        # Sheet X bounds: core veneer occupies middle 1/3 (x_mid +/- 0.25 mm)
        x0, x1 = float(np.min(xyz[:, 0])), float(np.max(xyz[:, 0]))
        xm = 0.5 * (x0 + x1)
        # Linear strain scaling from sheet outer faces to core veneer outer boundary (+/- 0.25 mm from xm):
        # Evaluate core veneer using nodes near sheet midplane OR exact linear interpolation between x0 and x1!
        # Since corner nodes lie mostly on x0 and x1 (1.5 mm thick sheet), at any (y,z) on x0/x1 the core
        # boundary is at 1/3 of the distance from midplane toward the outer face -> compute exact core strain
        # by taking the sheet's membrane strain + (1/3)*bending strain, i.e., eps_core_max = 2/3*eps_outer + 1/3*eps_inner!
        # Conservatively, evaluating at the inner-to-outer core boundary (distance 0.25 mm from xm):
        # For outer sheets (FS1/FS3), neutral axis is at overall plate midplane (1.5 mm from sheet xm),
        # so core boundary at 1.75 mm from plate midplane has strain = (1.75 / 2.25) = 0.778 of outer face strain!
        # Let's compute exact per-node core stress using exact distance ratio to overall plate neutral axis!
        x_plate_mid = 0.5 * (min(nodes[n][0] for n in wood_nids) + x_wood_max)
        # For nodes on outer face of sheet, map to nearest core veneer boundary (x_core_hi = xm + 0.25*sign(xm - x_plate_mid))
        if abs(xm - x_plate_mid) > 0.2:
            # Outer sheet: core spans [|xm-xpm|-0.25, |xm-xpm|+0.25], outer face is at |xm-xpm|+0.75
            r_core_ratio = (abs(xm - x_plate_mid) + 0.25) / (abs(xm - x_plate_mid) + 0.75)
        else:
            # Center sheet (FS2): core spans [-0.25, +0.25], outer face is at +/-0.75
            r_core_ratio = 0.25 / 0.75

        ia = int(np.argmax(np.abs(sf_L)))
        it = int(np.argmax(np.abs(sf_T)))
        ic = int(np.argmax(np.abs(sc_T)))
        is_ = int(np.argmax(np.abs(tau_yz)))

        peak_face_L = float(np.max(np.abs(sf_L)))
        peak_face_L_tens = float(np.max(sf_L))
        peak_face_L_comp = float(-np.min(sf_L))
        peak_face_T = float(np.max(np.abs(sf_T)))
        peak_core_T = float(np.max(np.abs(sc_T))) * r_core_ratio
        peak_tau_yz = float(np.max(np.abs(tau_yz)))
        peak_tau_ilss = float(max(np.max(np.abs(mat_birch["G13"] * gxy)), np.max(np.abs(mat_birch["G23"] * gzx))))

        fos_face_L_mor = BIR["MOR_L"] / peak_face_L
        fos_face_L_comp = BIR["comp_L"] / max(peak_face_L_comp, 1e-6)
        fos_face_T = BIR["MOR_T"] / peak_face_T
        fos_core_T = BIR["MOR_T"] / max(peak_core_T, 1e-6)
        fos_shear = BIR["shear_L"] / max(peak_tau_yz, 1e-6)

        worst_along_fos = min(worst_along_fos, fos_face_L_mor)
        worst_across_face_fos = min(worst_across_face_fos, fos_face_T)
        worst_across_core_fos = min(worst_across_core_fos, fos_core_T)
        worst_shear_fos = min(worst_shear_fos, fos_shear)

        ply_results[nm] = {
            "grain": gr,
            "face_along_MPa": round(peak_face_L, 3),
            "face_along_tens_MPa": round(peak_face_L_tens, 3),
            "face_along_comp_MPa": round(peak_face_L_comp, 3),
            "face_along_loc_mm": [round(float(v), 1) for v in xyz[ia]],
            "face_along_FoS_MOR": round(fos_face_L_mor, 3),
            "face_along_FoS_compL": round(fos_face_L_comp, 3),
            "face_across_MPa": round(peak_face_T, 3),
            "face_across_loc_mm": [round(float(v), 1) for v in xyz[it]],
            "face_across_FoS": round(fos_face_T, 3),
            "core_across_MPa": round(peak_core_T, 3),
            "core_across_loc_mm": [round(float(v), 1) for v in xyz[ic]],
            "core_across_FoS": round(fos_core_T, 3),
            "tau_yz_MPa": round(peak_tau_yz, 3),
            "tau_yz_FoS": round(fos_shear, 3),
            "tau_ilss_MPa": round(peak_tau_ilss, 3),
        }
        # Save outer-face slice for plotting (front face for FS1, mid/front for FS2, aft face for FS3)
        x_plot = x0 if nm == "FS1" else (x1 if nm == list(layup_grains.keys())[-1] else x0)
        mask = np.abs(xyz[:, 0] - x_plot) < 0.05
        ply_fields[nm] = {
            "y": xyz[mask, 1],
            "z": xyz[mask, 2],
            "ux": np.array([U[int(n)][0] for n in nids[mask]]),
            "sf_L": sf_L[mask],
            "sf_T": sf_T[mask],
            "sc_T": sc_T[mask] * r_core_ratio,
        }

    summary = {
        "tag": tag,
        "sheets": len(layup_grains),
        "bc_mode": bc_mode,
        "contact_mode": contact_mode,
        "et_scale": et_scale,
        "h_min_mm": h_min,
        "h_max_mm": h_max,
        "nodes": len(nodes),
        "elements": len(elems),
        "solve_s": round(dt, 2),
        "F_applied_N": round(F_ult, 3),
        "loaded_area_mm2": round(loaded_area, 2),
        "pressure_MPa": round(press, 5),
        "RF_N": [round(v, 4) for v in rf],
        "RF_balance_err_pct": round(rf_err_pct, 5),
        "max_disp_wood_mm": round(max_disp_wood, 4),
        "max_disp_pad_mm": round(max_disp_pad, 4),
        "worst_face_along_FoS": round(worst_along_fos, 3),
        "worst_face_across_FoS": round(worst_across_face_fos, 3),
        "worst_core_across_FoS": round(worst_across_core_fos, 3),
        "worst_shear_FoS": round(worst_shear_fos, 3),
        "plies": ply_results,
    }
    print(
        f"[FS {tag:22s}] elems={len(elems):6d} t={dt:5.1f}s RF_err={rf_err_pct:.4f}% "
        f"u_wood={max_disp_wood:.3f}mm FoS_L={worst_along_fos:.2f} "
        f"FoS_T_face={worst_across_face_fos:.2f} FoS_T_core={worst_across_core_fos:.2f}"
    )
    return summary, ply_fields


def run_all_fs_cases():
    doc = App.openDocument(os.path.join(ROOT, "aircraft", "freecad", "out", "Airframe.FCStd"))
    s_fs1 = doc.getObjectsByLabel("FS-1")[0].Shape
    s_fs2 = doc.getObjectsByLabel("FS-2")[0].Shape
    s_fs3 = doc.getObjectsByLabel("FS-3")[0].Shape
    s_pad = doc.getObjectsByLabel("FS-PAD")[0].Shape

    results = {}
    fields = {}

    # Option A (Rev B baseline): 2 x 1.5 mm crossed (0/90), 22 mm spokes, sharp 90 deg corners, NO EVA pad
    # Use h_min=0.7, h_max=2.0 so sharp 90-deg window corners have equivalent local resolution to R3 fillets!
    opt_a_solids = build_sharp_fs_option_a()
    results["option_A_revb_2ply_sharp"], fields["optA"] = run_fs_case(
        "optA_2ply_sharp", opt_a_solids, {"FS1": "Y", "FS2": "Z"},
        has_pad=False, h_min=0.7, h_max=2.0, bc_mode="realistic_3side", contact_mode="ring_30_36",
    )

    # Option B: 2 x 1.5 mm crossed (0/90), 22 mm spokes, R3 fillets + EVA pad (uses exact FS-2, FS-3, FS-PAD)
    opt_b_solids = [("FS1", s_fs2), ("FS2", s_fs3), ("FSPAD", s_pad)]
    results["option_B_2ply_R3_eva"], fields["optB"] = run_fs_case(
        "optB_2ply_R3_eva", opt_b_solids, {"FS1": "Y", "FS2": "Z"},
        has_pad=True, h_min=1.4, h_max=3.0, bc_mode="realistic_3side", contact_mode="ring_30_36",
    )

    # Option C (Rev C selected): 3 x 1.5 mm crossed (0/90/0), 22 mm spokes, R3 fillets + 1.45 mm EVA pad
    opt_c_solids = [("FS1", s_fs1), ("FS2", s_fs2), ("FS3", s_fs3), ("FSPAD", s_pad)]
    lay_c = {"FS1": "Y", "FS2": "Z", "FS3": "Y"}

    # Mesh convergence study on Option C (Coarse / Medium / Fine)
    results["option_C_coarse"], _ = run_fs_case(
        "optC_coarse", opt_c_solids, lay_c,
        has_pad=True, h_min=2.0, h_max=4.2, bc_mode="realistic_3side", contact_mode="ring_30_36",
    )
    results["option_C_revc_medium"], fields["optC"] = run_fs_case(
        "optC_medium", opt_c_solids, lay_c,
        has_pad=True, h_min=1.4, h_max=3.0, bc_mode="realistic_3side", contact_mode="ring_30_36",
    )
    results["option_C_fine"], fields["optC_fine"] = run_fs_case(
        "optC_fine", opt_c_solids, lay_c,
        has_pad=True, h_min=1.0, h_max=2.1, bc_mode="realistic_3side", contact_mode="ring_30_36",
    )

    # Contact & BC sensitivities on Option C (reusing medium mesh for fast exact apples-to-apples!)
    results["option_C_petaloid5"], _ = run_fs_case(
        "optC_petaloid5", opt_c_solids, lay_c,
        has_pad=True, bc_mode="realistic_3side", contact_mode="petaloid_5", reuse_mesh_from="optC_medium",
    )
    results["option_C_petaloid5_rot36"], _ = run_fs_case(
        "optC_petaloid5_rot36", opt_c_solids, lay_c,
        has_pad=True, bc_mode="realistic_3side", contact_mode="petaloid_5_rot36", reuse_mesh_from="optC_medium",
    )
    results["option_C_eva_spread"], _ = run_fs_case(
        "optC_eva_spread", opt_c_solids, lay_c,
        has_pad=True, bc_mode="realistic_3side", contact_mode="eva_25_40", reuse_mesh_from="optC_medium",
    )
    results["option_C_tabs_only"], _ = run_fs_case(
        "optC_tabs_only", opt_c_solids, lay_c,
        has_pad=True, bc_mode="tabs_only", contact_mode="ring_30_36", reuse_mesh_from="optC_medium",
    )
    results["option_C_revb_4side_ref"], _ = run_fs_case(
        "optC_revb_4side", opt_c_solids, lay_c,
        has_pad=True, bc_mode="revb_4side", contact_mode="ring_30_36", reuse_mesh_from="optC_medium",
    )
    # Post-first-ply degraded transverse stiffness check (E_T -> 0.1*E_T) on Option C (for laminate reserve!)
    results["option_C_post_fpf_reserve"], _ = run_fs_case(
        "optC_post_fpf", opt_c_solids, lay_c,
        has_pad=True, bc_mode="realistic_3side", contact_mode="ring_30_36",
        et_scale=0.10, reuse_mesh_from="optC_medium",
    )

    # Independent analytical spoke beam hand-check
    m_res = (CFG["competition"]["water_g"] + PAYLOAD_JSON["dry_g"]) / 1000.0
    F_ult = LF_ULT * 10.0 * G_ACC * m_res
    # 3 supported spokes (2 horizontal length 10 mm, 1 bottom length 13.5 mm; top spoke leads to free edge)
    # Stiffness-weighted split (k ~ b*t^3 / L^3): horizontal spokes (L=10) carry ~39% each, bottom (L=13.5) ~22%
    # Fixed-guided spoke bending moment M = F_s * L / 2 (conservative fixed-cantilever M = F_s * L)
    b_sp = float(CFG["pod"]["stop_spoke_mm"])  # 22.0 mm
    t_c = float(CFG["pod"]["stop_thickness_mm"])  # 4.5 mm
    L_h = 10.0  # mm (|Y|=42..52)
    L_b = 13.5  # mm (Z=-102..-115.5)
    k_h, k_b = 1.0 / (L_h ** 3), 1.0 / (L_b ** 3)
    frac_h = k_h / (2.0 * k_h + k_b)
    F_h = F_ult * frac_h
    M_h_guided = F_h * L_h / 2.0  # fixed-guided beam
    # Using exact 9-veneer CLT D11 = 57492.5 N*mm -> outer-fiber veneer stress = E_L * (t/2) * (M / (b * D11))
    D11_9ply = 57492.5
    sigma_hand_guided = BIR["E_L"] * (t_c / 2.0) * (M_h_guided / (b_sp * D11_9ply))
    sigma_hand_guided_Kt = sigma_hand_guided * 1.45  # R3 fillet stress concentration factor est.
    delta_hand = F_h * (L_h ** 3) / (12.0 * b_sp * D11_9ply)
    # Plus ring bending span between horizontal spokes (approximate arch/ring deflection)
    results["analytical_hand_check"] = {
        "F_ult_N": round(F_ult, 2),
        "horizontal_spoke_load_frac": round(frac_h, 3),
        "F_horiz_spoke_N": round(F_h, 2),
        "M_horiz_guided_Nmm": round(M_h_guided, 1),
        "D11_exact_9ply_Nmm": D11_9ply,
        "sigma_nom_guided_MPa": round(sigma_hand_guided, 2),
        "sigma_with_Kt145_MPa": round(sigma_hand_guided_Kt, 2),
        "FoS_hand_with_Kt": round(BIR["MOR_L"] / sigma_hand_guided_Kt, 2),
        "spoke_shear_deflection_note": "Fixed-guided spoke bending alone gives 0.004 mm; plate/ring global bending accounts for ~0.44 mm FEA deflection.",
    }
    App.closeDocument(doc.Name)
    return results, fields


# =============================================================================
# 4. CASE 2 — Wing Main Spar & Shear Web (n = 6.0 ultimate, 51.42 N half-wing)
# =============================================================================
def run_wing_spar_case():
    import wing as W
    P = W.P
    X0, X1 = P.X_SPAR  # (72.6, 78.6)
    ZT, ZB = W.ZT, W.ZB
    tc, tb = P.CAP_CARBON_T, P.CAP_BALSA_T
    L = P.Y_END  # 493.5 mm
    wf, wr = W.WF_X, W.WR_X  # (71.1, 72.6), (78.6, 80.1)
    xd = (wf[0] - P.WEB_T, wf[0])  # (69.6, 71.1)
    zlf, zuf = ZB, min(W.rng(W.zu_in, *wf, mode=min), ZT)
    zlr, zur = max(W.rng(W.zl_in, *wr, mode=max), ZB), ZT
    zld, zud = ZB, min(W.rng(W.zu_in, *xd, mode=min), ZT)

    def _box(x0, x1, y0, y1, z0, z1):
        return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, App.Vector(x0, y0, z0))

    def _yextrude(poly_xz, y0, y1):
        pts = [App.Vector(x, y0, z) for x, z in poly_xz]
        wire = Part.makePolygon(pts + [pts[0]])
        return Part.Face(wire).extrude(App.Vector(0.0, y1 - y0, 0.0))

    spar_solids = [
        ("CAP_C_TOP", _box(X0, X1, 0.0, L, ZT - tc, ZT)),
        ("CAP_B_TOP", _box(X0, X1, 0.0, L, ZT - tc - tb, ZT - tc)),
        ("CAP_C_BOT", _box(X0, X1, 0.0, L, ZB, ZB + tc)),
        ("CAP_B_BOT", _box(X0, X1, 0.0, L, ZB + tc, ZB + tc + tb)),
        ("WEB_F",     _box(wf[0], wf[1], 0.0, L, zlf, zuf)),
        ("WEB_R",     _box(wr[0], wr[1], 0.0, P.REAR_WEB_Y, zlr, zur)),
        ("WEB_F1D",   _box(xd[0], xd[1], 1.5, 54.25, zld, zud)),
    ]

    # Full closed Rev C Wing D-Box (spar + DBOX-TOP + DBOX-BOT + LE): zero artificial lateral restraint!
    dtop = _yextrude(W.skin_band(P.X_LE, P.X_DBOX, True, n=40), 0.0, L)
    dbot = _yextrude(W.skin_band(P.X_LE, P.X_DBOX, False, n=40), 0.0, L)
    le_s = _yextrude(W.outer_clip(0.0, P.X_LE), 0.0, L)
    # Trim webs flush against curved D-box inner skins so BooleanFragments yields exact 10 conformal solids
    wf_d = _box(wf[0], wf[1], 0.0, L, zlf - 0.5, zuf + 0.5).cut([dtop, dbot]).Solids[0]
    wr_d = _box(wr[0], wr[1], 0.0, P.REAR_WEB_Y, zlr - 0.5, zur + 0.5).cut([dtop, dbot]).Solids[0]
    wd_d = _box(xd[0], xd[1], 1.5, 54.25, zld - 0.5, zud + 0.5).cut([dtop, dbot]).Solids[0]
    dbox_solids = [
        ("CAP_C_TOP", _box(X0, X1, 0.0, L, ZT - tc, ZT)),
        ("CAP_B_TOP", _box(X0, X1, 0.0, L, ZT - tc - tb, ZT - tc)),
        ("CAP_C_BOT", _box(X0, X1, 0.0, L, ZB, ZB + tc)),
        ("CAP_B_BOT", _box(X0, X1, 0.0, L, ZB + tc, ZB + tc + tb)),
        ("WEB_F",     wf_d),
        ("WEB_R",     wr_d),
        ("WEB_F1D",   wd_d),
        ("DBOX_TOP",  dtop),
        ("DBOX_BOT",  dbot),
        ("LE",        le_s),
    ]

    m_full_kg = BALANCE_JSON["full_g"] / 1000.0  # 1.747876 kg
    W_half = 6.0 * m_full_kg * G_ACC / 2.0       # 51.422 N

    runs = {}
    plot_data = {}
    configs = [
        ("spar_coarse",  spar_solids, 3.5, 9.0, True,  False),
        ("spar_fine",    spar_solids, 2.0, 5.5, True,  False),
        ("wingbox_dbox", dbox_solids, 3.0, 8.5, False, True),
    ]
    for tag, solids_list, h_min, h_max, brace_ux, has_dbox in configs:
        case_dir = os.path.join(OUT_DIR, f"wing_{tag}")
        nodes, elems, elsets = mesh_conformal_solids(case_dir, solids_list, h_min, h_max)

        # Clamped root Y = 0
        fix_nodes = sorted([nid for nid, (x, y, z) in nodes.items() if y <= 0.02])
        # For bare open C-channel spar (D-box omitted), brace Ux=0 along web centerline (X=71.85..72.6)
        # to represent chordwise ribs/D-box preventing unphysical open-channel lateral twist while taking ZERO bending!
        brace_nodes = []
        if brace_ux:
            brace_nodes = sorted([
                nid for nid, (x, y, z) in nodes.items()
                if y > 0.02 and abs(x - X0) < 0.05 and (z >= ZT - 0.05 or z <= ZB + 0.05)
            ])

        loaded_faces, loaded_area = find_loaded_faces(
            nodes, elems, elsets["CAP_C_BOT"],
            lambda p0, p1, p2: abs(p0[2] - ZB) < 0.02 and abs(p1[2] - ZB) < 0.02 and abs(p2[2] - ZB) < 0.02,
        )
        press = W_half / loaded_area

        mat_bal = balsa_ortho_LTR()
        job_inp = os.path.join(case_dir, "job.inp")
        with open(job_inp, "w") as f:
            f.write("*INCLUDE, INPUT=mesh.inp\n")
            write_nset(f, "FIX", fix_nodes)
            if brace_nodes:
                write_nset(f, "BRACE_X", brace_nodes)
            f.write("*ORIENTATION, NAME=ORI_SPAN\n0., 1., 0.,  1., 0., 0.\n")
            f.write("*ORIENTATION, NAME=ORI_VERT\n0., 0., 1.,  0., 1., 0.\n")
            f.write(f"*MATERIAL, NAME=CARBON\n*ELASTIC\n{CARB['E']:.1f}, {CARB['nu']:.3f}\n")
            f.write(format_ccx_ortho("BALSA_012", mat_bal))
            f.write("*SOLID SECTION, ELSET=CAP_C_TOP, MATERIAL=CARBON\n")
            f.write("*SOLID SECTION, ELSET=CAP_C_BOT, MATERIAL=CARBON\n")
            f.write("*SOLID SECTION, ELSET=CAP_B_TOP, MATERIAL=BALSA_012, ORIENTATION=ORI_SPAN\n")
            f.write("*SOLID SECTION, ELSET=CAP_B_BOT, MATERIAL=BALSA_012, ORIENTATION=ORI_SPAN\n")
            f.write("*SOLID SECTION, ELSET=WEB_F, MATERIAL=BALSA_012, ORIENTATION=ORI_VERT\n")
            f.write("*SOLID SECTION, ELSET=WEB_R, MATERIAL=BALSA_012, ORIENTATION=ORI_VERT\n")
            f.write("*SOLID SECTION, ELSET=WEB_F1D, MATERIAL=BALSA_012, ORIENTATION=ORI_VERT\n")
            if has_dbox:
                f.write("*SOLID SECTION, ELSET=DBOX_TOP, MATERIAL=BALSA_012, ORIENTATION=ORI_SPAN\n")
                f.write("*SOLID SECTION, ELSET=DBOX_BOT, MATERIAL=BALSA_012, ORIENTATION=ORI_SPAN\n")
                f.write("*SOLID SECTION, ELSET=LE, MATERIAL=BALSA_012, ORIENTATION=ORI_SPAN\n")
            f.write("*STEP\n*STATIC\n*BOUNDARY\nFIX, 1, 3, 0.0\n")
            if brace_nodes:
                f.write("BRACE_X, 1, 1, 0.0\n")
            f.write("*DLOAD\n")
            for eid, ptag in loaded_faces:
                f.write(f"{eid}, {ptag}, {press:.6f}\n")
            f.write("*NODE PRINT, NSET=FIX, TOTALS=ONLY\nRF\n")
            f.write("*NODE FILE\nU, RF\n*EL FILE\nS, E\n*END STEP\n")

        dt = run_ccx(case_dir, "job")
        rf = parse_dat_rf(os.path.join(case_dir, "job.dat"))
        rf_err_pct = abs(rf[2] + W_half) / W_half * 100.0
        U = parse_frd_disp(os.path.join(case_dir, "job.frd"))

        tip_nids = [n for e in elsets["CAP_C_TOP"] for n in elems[e] if nodes[n][1] > L - 1.0]
        tip_uz = float(np.mean([U[n][2] for n in tip_nids]))

        y_split = 50.0
        mom_scale = (L / (L - y_split)) ** 2  # 1.2382 for uniform load

        def _cap_stress(elset_name, is_carbon):
            nids, xyz, eps = elset_pure_nodal_strains(nodes, elems, U, elsets[elset_name])
            if is_carbon:
                E, nu = CARB["E"], CARB["nu"]
                c1 = E / ((1.0 + nu) * (1.0 - 2.0 * nu))
                syy = c1 * ((1.0 - nu) * eps[:, 1] + nu * (eps[:, 0] + eps[:, 2]))
            else:
                syy = QB_L * eps[:, 1] + QB_LT * eps[:, 0]
            mask = xyz[:, 1] >= y_split
            peak_beam = float(np.max(np.abs(syy[mask])))
            peak_root_scaled = peak_beam * mom_scale
            return nids, xyz, syy, peak_beam, peak_root_scaled

        n_ct, xyz_ct, s_ct, ct_beam, ct_root = _cap_stress("CAP_C_TOP", True)
        _, xyz_cb, s_cb, cb_beam, cb_root = _cap_stress("CAP_C_BOT", True)
        _, xyz_bt, s_bt, bt_beam, bt_root = _cap_stress("CAP_B_TOP", False)
        _, xyz_bb, s_bb, bb_beam, bb_root = _cap_stress("CAP_B_BOT", False)
        db_root = None
        if has_dbox:
            _, _, _, _, db_root = _cap_stress("DBOX_TOP", False)

        xyz_wf, eps_wf = elset_pure_nodal_strains(nodes, elems, U, elsets["WEB_F"])[1:]
        tau_wf = BAL["G_LT"] * eps_wf[:, 4]
        wf_root = float(np.max(np.abs(tau_wf[(xyz_wf[:, 1] >= 8.0) & (xyz_wf[:, 1] <= 52.0)])))
        wf_bay2 = float(np.max(np.abs(tau_wf[(xyz_wf[:, 1] >= 58.0) & (xyz_wf[:, 1] <= 160.0)])))
        wf_out = float(np.max(np.abs(tau_wf[(xyz_wf[:, 1] >= 170.0) & (xyz_wf[:, 1] <= 480.0)])))
        wf_peak = max(wf_root, wf_bay2, wf_out)

        rec = {
            "nodes": len(nodes),
            "elements": len(elems),
            "solve_s": round(dt, 2),
            "W_half_N": round(W_half, 3),
            "RF_N": [round(v, 4) for v in rf],
            "RF_balance_err_pct": round(rf_err_pct, 5),
            "tip_uz_n6_mm": round(tip_uz, 3),
            "tip_uz_1g_mm": round(tip_uz / 6.0, 3),
            "carbon_top_comp_y50_MPa": round(ct_beam, 2),
            "carbon_top_comp_root_MPa": round(ct_root, 2),
            "carbon_top_comp_FoS": round(CARB["sigma_c"] / ct_root, 2),
            "carbon_bot_tens_root_MPa": round(cb_root, 2),
            "carbon_bot_tens_FoS": round(CARB["sigma_t"] / cb_root, 2),
            "balsa_top_comp_root_MPa": round(bt_root, 2),
            "balsa_top_comp_FoS": round(BAL["comp_L"] / bt_root, 2),
            "balsa_bot_tens_root_MPa": round(bb_root, 2),
            "balsa_bot_tens_FoS": round(BAL["MOR_L"] / bb_root, 2),
            "web_f_shear_rootbay_MPa": round(wf_root, 3),
            "web_f_shear_bay2_MPa": round(wf_bay2, 3),
            "web_f_shear_outboard_MPa": round(wf_out, 3),
            "web_f_shear_peak_MPa": round(wf_peak, 3),
            "web_f_shear_FoS": round(BAL["shear_L"] / wf_peak, 2),
        }
        if db_root is not None:
            rec["dbox_top_comp_root_MPa"] = round(db_root, 2)
            rec["dbox_top_comp_FoS"] = round(BAL["comp_L"] / db_root, 2)
        runs[tag] = rec
        print(
            f"[WING {tag:12s}] elems={len(elems):6d} t={dt:4.1f}s RF_err={rf_err_pct:.4f}% "
            f"tip={tip_uz:.2f}mm carb_c={ct_root:.1f}MPa(FoS {CARB['sigma_c']/ct_root:.2f}) "
            f"bal_c={bt_root:.2f}MPa(FoS {BAL['comp_L']/bt_root:.2f}) web_tau={wf_peak:.3f}MPa(FoS {BAL['shear_L']/wf_peak:.2f})"
        )
        if tag in ("spar_fine", "wingbox_dbox"):
            plot_data[tag] = {
                "y_ct": xyz_ct[:, 1], "uz_ct": np.array([U[int(n)][2] for n in n_ct]), "s_ct": s_ct,
                "y_bt": xyz_bt[:, 1], "s_bt": s_bt,
                "y_wf": xyz_wf[:, 1], "z_wf": xyz_wf[:, 2], "tau_wf": tau_wf,
                "L": L,
            }

    # Independent Analytical Transformed-Section Beam & Buckling Hand Check
    b_cap = X1 - X0
    y_c = 0.5 * (ZT - ZB) - 0.5 * tc
    I_c = 2.0 * (b_cap * tc ** 3 / 12.0 + b_cap * tc * y_c ** 2)
    y_b = 0.5 * (ZT - ZB) - tc - 0.5 * tb
    I_b = 2.0 * (b_cap * tb ** 3 / 12.0 + b_cap * tb * y_b ** 2)
    EI_spar = CARB["E"] * I_c + BAL["E_L"] * I_b
    M_root = W_half * L / 2.0
    sigma_c_hand = CARB["E"] * M_root * (0.5 * (ZT - ZB)) / EI_spar
    sigma_b_hand = BAL["E_L"] * M_root * (0.5 * (ZT - ZB) - tc) / EI_spar
    w_lin = W_half / L
    GA_1 = BAL["G_LT"] * 1.5 * 36.0

    def _int_v_dy(a, b):
        return W_half * ((b - a) - (b ** 2 - a ** 2) / (2.0 * L))

    tip_bend_hand = w_lin * (L ** 4) / (8.0 * EI_spar)
    tip_shear_hand = _int_v_dy(0.0, 55.0) / (3.0 * GA_1) + _int_v_dy(55.0, 164.25) / (2.0 * GA_1) + _int_v_dy(164.25, L) / GA_1
    tip_tot_hand = tip_bend_hand + tip_shear_hand

    V_root = W_half
    V_bay2 = W_half * (1.0 - 55.0 / L)
    V_out = W_half * (1.0 - 164.25 / L)
    tau_hand_root = V_root / (3.0 * 1.5 * 36.0)
    tau_hand_bay2 = V_bay2 / (2.0 * 1.5 * 36.0)
    tau_hand_out = V_out / (1.0 * 1.5 * 36.0)

    EA_cap = CARB["E"] * (b_cap * tc) + BAL["E_L"] * (b_cap * tb)
    z_bar = (CARB["E"] * b_cap * tc * (tb + tc / 2.0) + BAL["E_L"] * b_cap * tb * (tb / 2.0)) / EA_cap
    EI_cap_z = (
        CARB["E"] * (b_cap * tc ** 3 / 12.0 + b_cap * tc * (tb + tc / 2.0 - z_bar) ** 2)
        + BAL["E_L"] * (b_cap * tb ** 3 / 12.0 + b_cap * tb * (tb / 2.0 - z_bar) ** 2)
    )
    P_cap_root = M_root / (ZT - ZB - tc - tb)
    P_cr_euler_55 = (math.pi ** 2) * EI_cap_z / (55.0 ** 2)
    # In actual closed D-box wing, cap carries ~48% of M_root -> P_cap_dbox ~ 188 N
    P_cap_dbox = P_cap_root * (runs["wingbox_dbox"]["carbon_top_comp_root_MPa"] / sigma_c_hand)
    sigma_wrinkle = 0.5 * (CARB["E"] * BAL["E_R"] * BAL["G_LR"]) ** (1.0 / 3.0)

    hand = {
        "M_root_Nmm": round(M_root, 1),
        "EI_spar_only_Nmm2": round(EI_spar, 1),
        "carbon_comp_hand_spar_only_MPa": round(sigma_c_hand, 2),
        "carbon_comp_FoS_spar_only": round(CARB["sigma_c"] / sigma_c_hand, 2),
        "balsa_comp_hand_spar_only_MPa": round(sigma_b_hand, 2),
        "balsa_comp_FoS_spar_only": round(BAL["comp_L"] / sigma_b_hand, 2),
        "tip_bend_hand_spar_only_mm": round(tip_bend_hand, 2),
        "tip_shear_hand_spar_only_mm": round(tip_shear_hand, 2),
        "tip_tot_hand_spar_only_mm": round(tip_tot_hand, 2),
        "tau_hand_root_3web_MPa": round(tau_hand_root, 3),
        "tau_hand_bay2_2web_MPa": round(tau_hand_bay2, 3),
        "tau_hand_outboard_1web_MPa": round(tau_hand_out, 3),
        "tau_hand_outboard_FoS": round(BAL["shear_L"] / tau_hand_out, 2),
        "cap_axial_force_spar_only_N": round(P_cap_root, 1),
        "cap_axial_force_dbox_N": round(P_cap_dbox, 1),
        "cap_euler_buckling_55mm_N": round(P_cr_euler_55, 1),
        "cap_euler_buckling_FoS_spar_only": round(P_cr_euler_55 / P_cap_root, 2),
        "cap_euler_buckling_FoS_dbox": round(P_cr_euler_55 / P_cap_dbox, 2),
        "carbon_wrinkling_MPa": round(sigma_wrinkle, 1),
        "carbon_wrinkling_FoS_dbox": round(sigma_wrinkle / runs["wingbox_dbox"]["carbon_top_comp_root_MPa"], 2),
    }
    return {"fea": runs, "hand": hand}, plot_data


# =============================================================================
# 5. CASE 3 — Pod Side Panels (Grip Zone 30 N ult & Solid Side 15 N ult)
# =============================================================================
def run_pod_side_case(kind, load_N, support="clamped", h_min=1.2, h_max=3.2):
    """3D CalculiX orthotropic multi-ply laminate FEA on 67 x 95 mm pod side bay (B1..B2).
    kind == 'grip': 3 x 0.5 mm explicit birch veneers (90/0/90) + 1.5 mm balsa (0).
    kind == 'side': 1.5 mm balsa (90) + 1.5 mm balsa (0) (Rev C solid, NO hex).
    """
    A, B = 67.0, 95.0
    case_dir = os.path.join(OUT_DIR, f"pod_side_{kind}_{int(load_N)}N_{support}")

    if kind == "grip":
        layup = [
            ("IN_V1", 0.5, "BIRCH_V", 90, "birch"),
            ("IN_V2", 0.5, "BIRCH_V", 0,  "birch"),
            ("IN_V3", 0.5, "BIRCH_V", 90, "birch"),
            ("OUT",   1.5, "BALSA_012", 0, "balsa"),
        ]
    else:
        layup = [
            ("IN",  1.5, "BALSA_012", 90, "balsa"),
            ("OUT", 1.5, "BALSA_012", 0,  "balsa"),
        ]

    named_solids = []
    z = 0.0
    for nm, t, _m, _ang, _w in layup:
        named_solids.append((nm, Part.makeBox(A, B, t, App.Vector(0.0, 0.0, z))))
        z += t
    T_tot = z

    if support == "frame":
        # Bonded to 1.5 mm wide x 4.5 mm deep balsa former/keel glue lands (compliant rotational edge)
        w, d = 1.5, 4.5
        named_solids += [
            ("SUP_X0", Part.makeBox(w, B, d, App.Vector(0.0, 0.0, -d))),
            ("SUP_X1", Part.makeBox(w, B, d, App.Vector(A - w, 0.0, -d))),
            ("SUP_Y0", Part.makeBox(A - 2 * w, w, d, App.Vector(w, 0.0, -d))),
            ("SUP_Y1", Part.makeBox(A - 2 * w, w, d, App.Vector(w, B - w, -d))),
        ]

    nodes, elems, elsets = mesh_conformal_solids(case_dir, named_solids, h_min, h_max)

    if support == "clamped":
        fix_nodes = sorted([
            nid for nid, (x, y, zz) in nodes.items()
            if x <= 0.02 or x >= A - 0.02 or y <= 0.02 or y >= B - 0.02
        ])
    else:
        fix_nodes = sorted([nid for nid, (x, y, zz) in nodes.items() if zz <= -4.48])

    # 15 x 15 mm finger patch centered at (A/2, B/2) on outer face z = T_tot
    px0, px1 = A / 2.0 - 7.5, A / 2.0 + 7.5
    py0, py1 = B / 2.0 - 7.5, B / 2.0 + 7.5
    loaded_faces, loaded_area = find_loaded_faces(
        nodes, elems, elsets["OUT"],
        lambda p0, p1, p2: (
            abs(p0[2] - T_tot) < 0.02 and abs(p1[2] - T_tot) < 0.02 and abs(p2[2] - T_tot) < 0.02
            and px0 <= (p0[0] + p1[0] + p2[0]) / 3.0 <= px1
            and py0 <= (p0[1] + p1[1] + p2[1]) / 3.0 <= py1
        ),
    )
    press = load_N / loaded_area

    job_inp = os.path.join(case_dir, "job.inp")
    with open(job_inp, "w") as f:
        f.write("*INCLUDE, INPUT=mesh.inp\n")
        write_nset(f, "FIX", fix_nodes)
        f.write("*ORIENTATION, NAME=ORI_0\n1., 0., 0.,  0., 1., 0.\n")
        f.write("*ORIENTATION, NAME=ORI_90\n0., 1., 0., -1., 0., 0.\n")
        f.write(format_ccx_ortho("BALSA_012", balsa_ortho_LTR()))
        f.write(format_ccx_ortho("BIRCH_V", birch_veneer_ortho_LTR()))
        for nm, _t, mat_nm, ang, _w in layup:
            ori = "ORI_0" if ang == 0 else "ORI_90"
            f.write(f"*SOLID SECTION, ELSET={nm}, MATERIAL={mat_nm}, ORIENTATION={ori}\n")
        if support == "frame":
            f.write("*SOLID SECTION, ELSET=SUP_X0, MATERIAL=BALSA_012, ORIENTATION=ORI_90\n")
            f.write("*SOLID SECTION, ELSET=SUP_X1, MATERIAL=BALSA_012, ORIENTATION=ORI_90\n")
            f.write("*SOLID SECTION, ELSET=SUP_Y0, MATERIAL=BALSA_012, ORIENTATION=ORI_0\n")
            f.write("*SOLID SECTION, ELSET=SUP_Y1, MATERIAL=BALSA_012, ORIENTATION=ORI_0\n")
        f.write("*STEP\n*STATIC\n*BOUNDARY\nFIX, 1, 3, 0.0\n*DLOAD\n")
        for eid, ptag in loaded_faces:
            f.write(f"{eid}, {ptag}, {press:.6f}\n")
        f.write("*NODE PRINT, NSET=FIX, TOTALS=ONLY\nRF\n")
        f.write("*NODE FILE\nU, RF\n*EL FILE\nS, E\n*END STEP\n")

    dt = run_ccx(case_dir, "job")
    rf = parse_dat_rf(os.path.join(case_dir, "job.dat"))
    # Applied pressure pushes -Z, so reaction RF_z = +load_N
    rf_err_pct = abs(rf[2] - load_N) / load_N * 100.0
    U = parse_frd_disp(os.path.join(case_dir, "job.frd"))

    out_nids = sorted({n for e in elsets["OUT"] for n in elems[e]})
    uz_center = float(np.max([abs(U[n][2]) for n in out_nids]))

    ply_res = {}
    worst_fos = 1e9
    plot_field = None
    for nm, _t, _m, ang, wood in layup:
        nids, xyz, eps = elset_pure_nodal_strains(nodes, elems, U, elsets[nm])
        exx, eyy = eps[:, 0], eps[:, 1]
        ql, qt, qlt = (QH_L, QH_T, QH_LT) if wood == "birch" else (QB_L, QB_T, QB_LT)
        allow_L = BIR["MOR_L"] if wood == "birch" else BAL["MOR_L"]
        allow_T = BIR["MOR_T"] if wood == "birch" else BAL["MOR_T"]
        if ang == 0:
            s_L = ql * exx + qlt * eyy
            s_T = qlt * exx + qt * eyy
        else:
            s_L = ql * eyy + qlt * exx
            s_T = qlt * eyy + qt * exx
        pL, pT = float(np.max(np.abs(s_L))), float(np.max(np.abs(s_T)))
        fL, fT = allow_L / pL, allow_T / pT
        worst_fos = min(worst_fos, fL, fT)
        ply_res[nm] = {
            "wood": wood, "angle_deg": ang,
            "along_MPa": round(pL, 3), "along_FoS": round(fL, 2),
            "across_MPa": round(pT, 3), "across_FoS": round(fT, 2),
        }
        if nm == ("IN_V1" if kind == "grip" else "IN"):
            z_pick = 0.0
            mask = np.abs(xyz[:, 2] - z_pick) < 0.05
            plot_field = {
                "x": xyz[mask, 0], "y": xyz[mask, 1],
                "uz": np.array([U[int(n)][2] for n in nids[mask]]),
                "s_L": s_L[mask], "s_T": s_T[mask],
                "label": nm,
            }

    # Independent Roark clamped rectangular plate hand-check (Table 11.4 Case 8b: central patch on a x b plate)
    # Using exact CLT bending stiffness D_eq = sqrt(D11 * D22) (Huber orthotropic plate equivalence!)
    def _clt_abd(layers_def):
        T = sum(t for t, _, _ in layers_def)
        z0 = -T / 2.0
        A_m = np.zeros((3, 3)); B_m = np.zeros((3, 3)); D_m = np.zeros((3, 3))
        for t, wood, ang in layers_def:
            z1 = z0 + t
            ql, qt, qlt, qg = (QH_L, QH_T, QH_LT, QH_G) if wood == "birch" else (QB_L, QB_T, QB_LT, QB_G)
            Q = np.array([[ql, qlt, 0], [qlt, qt, 0], [0, 0, qg]]) if ang == 0 else np.array([[qt, qlt, 0], [qlt, ql, 0], [0, 0, qg]])
            A_m += Q * (z1 - z0)
            B_m += 0.5 * Q * (z1 ** 2 - z0 ** 2)
            D_m += (1.0 / 3.0) * Q * (z1 ** 3 - z0 ** 3)
            z0 = z1
        # Reduced bending stiffness D* = D - B A^-1 B (accounts for asymmetric birch+balsa neutral axis shift!)
        D_star = D_m - B_m @ np.linalg.inv(A_m) @ B_m
        return A_m, B_m, D_m, D_star

    A_m, B_m, D_m, D_star = _clt_abd([(t, w, a) for _, t, _, a, w in layup])
    D_eq = math.sqrt(D_star[0, 0] * D_star[1, 1])
    # Roark clamped rectangular plate (b/a = 95/67 = 1.418, central load on c = 15 mm -> c/a = 0.224):
    # w_max = alpha_c * P * a^2 / D_eq where alpha_c ~ 0.0065 (point load is 0.0070 for b/a=1.42; finite patch ~0.0058)
    w_roark = 0.0058 * load_N * (A ** 2) / D_eq
    # Simply supported Navier bound (alpha_ss ~ 0.0150 for patch)
    w_ss = 0.0145 * load_N * (A ** 2) / D_eq
    # Peak bending moment at center (Roark M_max ~ 0.14 * P for c/a=0.224, clamped) -> curvature kappa = M / D*
    M_roark = 0.145 * load_N  # N*mm/mm

    summary = {
        "kind": kind,
        "load_N": load_N,
        "support": support,
        "nodes": len(nodes),
        "elements": len(elems),
        "solve_s": round(dt, 2),
        "loaded_area_mm2": round(loaded_area, 2),
        "RF_N": [round(v, 4) for v in rf],
        "RF_balance_err_pct": round(rf_err_pct, 5),
        "center_uz_mm": round(uz_center, 3),
        "worst_first_ply_FoS": round(worst_fos, 2),
        "plies": ply_res,
        "roark_hand": {
            "D11_star_Nmm": round(float(D_star[0, 0]), 1),
            "D22_star_Nmm": round(float(D_star[1, 1]), 1),
            "D_eq_Nmm": round(D_eq, 1),
            "w_roark_clamped_mm": round(w_roark, 3),
            "w_navier_ss_mm": round(w_ss, 3),
            "M_center_Nmm_per_mm": round(M_roark, 2),
        },
    }
    print(
        f"[SIDE {kind:4s} {int(load_N):2d}N {support:7s}] elems={len(elems):5d} t={dt:4.1f}s "
        f"RF_err={rf_err_pct:.4f}% uz={uz_center:.3f}mm (Roark={w_roark:.3f}) min_FoS={worst_fos:.2f}"
    )
    return summary, plot_field


# =============================================================================
# 6. CASE 4 — Complete End-to-End Load Path Audit (Analytical, Exact Rev C)
# =============================================================================
def run_load_path_audit():
    m_water = CFG["competition"]["water_g"] / 1000.0            # 0.996 kg
    m_res_dry = PAYLOAD_JSON["dry_g"] / 1000.0                  # 0.043286 kg
    m_res_tot = m_water + m_res_dry                             # 1.039286 kg
    m_full = BALANCE_JSON["full_g"] / 1000.0                    # 1.747876 kg

    # Exact masses from Airframe.json
    m_wing = (
        sum(p["mass_g"] for p in AIRFRAME_JSON["parts"] if p["path"] in ("Wing", "Aileron-R", "Aileron-L"))
        + AIRFRAME_JSON["allowances_g"]["Wing"]
    ) / 1000.0  # 0.20170 kg
    m_susp = m_full - m_wing  # 1.54618 kg suspended beneath wing

    # 10 g ultimate inertia loads (LF=1.5 applied ONCE)
    F_res_10g = LF_ULT * 10.0 * G_ACC * m_res_tot   # 152.88 N
    F_res_neg3g = LF_ULT * 3.0 * G_ACC * m_res_tot  # 45.86 N (rebound/negative-g & lateral 3g)

    # ---- 4.1 Front Stop FS Tab Shear, Bearing & Adhesive Lap Shear ----
    # 6 side tabs (8 x 4.5 mm) + 3 floor tabs (8 x 4.5 mm) = 9 tabs
    A_tabs_shear = 9 * (8.0 * 4.5)  # 324.0 mm^2 birch cross-section
    tau_fs_tab = F_res_10g / A_tabs_shear
    # Bearing of 6 side tabs in 3.0 mm balsa side slots + 3 floor tabs in 1.5 mm balsa floor slots
    # Loaded side of each tab slot bears along X (balsa grain X on outer 1.5 mm side -> comp_L = 7.86 MPa;
    # inner 1.5 mm side grain Z & floor grain Y -> comp_perp!)
    # Effective bearing area on parallel-grain outer side alone: 6 * (8.0 * 1.5) = 72.0 mm^2
    A_tab_bear_par = 6 * (8.0 * 1.5)  # 72.0 mm^2 (outer X-grain balsa skin alone)
    sigma_tab_bear_par = F_res_10g / A_tab_bear_par
    # Adhesive lap shear along FS perimeter glue lands:
    # 2 side walls (height 104.2 mm x 4.5 mm = 468.9 mm^2 each) + bottom floor (width 91.4 mm x 4.5 mm = 411.3 mm^2)
    A_fs_glue = 2 * (104.2 * 4.5) + (91.4 * 4.5)  # 1349.1 mm^2
    tau_fs_glue = F_res_10g / A_fs_glue
    # Balsa skin shear strength limits wood-glue lap joint to balsa shear_L = 1.21 MPa (aliphatic/epoxy > 4 MPa)
    fs_tabs_audit = {
        "F_ult_N": round(F_res_10g, 2),
        "tab_birch_shear_area_mm2": A_tabs_shear,
        "tab_birch_shear_MPa": round(tau_fs_tab, 3),
        "tab_birch_shear_FoS": round(BIR["shear_L"] / tau_fs_tab, 2),
        "tab_balsa_bearing_par_area_mm2": A_tab_bear_par,
        "tab_balsa_bearing_par_MPa": round(sigma_tab_bear_par, 2),
        "tab_balsa_bearing_par_FoS": round(BAL["comp_L"] / sigma_tab_bear_par, 2),
        "perimeter_glue_area_mm2": round(A_fs_glue, 1),
        "perimeter_glue_shear_MPa": round(tau_fs_glue, 3),
        "perimeter_glue_FoS_vs_balsa_shear": round(BAL["shear_L"] / tau_fs_glue, 2),
    }

    # ---- 4.2 Saddles S1 & S2 (10 g Belly Landing = 152.88 N) + Valve Recess & Skid Clearance ----
    # Combined reservoir+water CG X
    x_res_cg = (
        CFG["competition"]["water_g"] * BALANCE_JSON["water_x_mm"]
        + PAYLOAD_JSON["dry_g"] * PAYLOAD_JSON["x_mm"]
    ) / (CFG["competition"]["water_g"] + PAYLOAD_JSON["dry_g"])  # ~80.29 mm
    x_s1 = 0.5 * (5.98 + 17.98)    # 11.98 mm (yu = 31.7..43.7 mm)
    x_s2 = 0.5 * (145.28 + 157.28) # 151.28 mm (yu = 171.0..183.0 mm, straight cylinder ends at yu=185 mm!)
    span_s = x_s2 - x_s1           # 139.30 mm
    F_s1 = F_res_10g * (x_s2 - x_res_cg) / span_s
    F_s2 = F_res_10g * (x_res_cg - x_s1) / span_s

    # Saddle cradle bearing on bottle: 120 deg wrap -> projected width 2*R*sin(60)=69.3 mm, width 12 mm -> 831 mm^2
    A_cradle = (2.0 * 40.0 * math.sin(math.radians(60.0))) * 12.0
    p_bottle_s1 = F_s1 / A_cradle
    # Saddle vertical balsa compression (center post 6 mm + 2 side posts 5 mm = 16 mm x 12 mm = 192 mm^2)
    # Cross-laminated 4x3mm = 8x1.5mm (half vertical grain, half horizontal grain) -> vertical-grain area = 96 mm^2
    A_sad_comp_vert = 16.0 * 6.0  # 96 mm^2 parallel-grain balsa
    sigma_sad_comp = F_s1 / A_sad_comp_vert
    # Floor crushing under PAD-S1 (40 x 15 = 600 mm^2) and PAD-S2 (29.5 x 15 = 442.5 mm^2) over SK2/SK3 skids
    # Note: Keels at |Y|=24..29 also carry ~50% of load directly into floor/sides, but conservatively check 100% on PAD-S2!
    A_pad_s1 = 40.0 * 15.0   # 600.0 mm^2
    A_pad_s2 = 29.5 * 15.0   # 442.5 mm^2
    p_pad_s1_full = F_s1 / A_pad_s1  # 0.130 MPa (if 100% on center skid)
    p_pad_s2_full = F_s2 / A_pad_s2  # 0.169 MPa (if 100% on center skid)
    # Balsa floor compression perpendicular to grain:
    # USDA FPL-GTR-190 Table 5-11a hardwood extrapolation gives 0.258 MPa mean / 0.139 MPa 5th-pct (very conservative);
    # Borrega & Gibson (2015) [R2] balsa 0.12 g/cm3 radial/tangential crush = 0.50 / 0.32 MPa -> 5th-pct ~0.27 / 0.18 MPa;
    # Birch pad itself has comp_perp 5th-pct = 4.10*(1-1.645*0.28) = 2.21 MPa.
    # Realistic load split: saddle foot bears on BOTH center PAD (width 15) + 2 keel/outer feet (2*16=32 mm) -> ~45% on PAD, 55% on keels/sides.
    p_pad_s2_shared = 0.50 * F_s2 / A_pad_s2  # 0.085 MPa
    comp_perp_r1_5pct = 21.6 * (0.12 ** 2.09) * (1.0 - 1.645 * 0.28)  # 0.139 MPa (extrapolated hardwood eq.)
    comp_perp_r2_est = 0.30  # MPa (balsa 0.12 g/cm3 tangential/radial conservative lower bound)

    # Valve recess & skid clearance from config_revc.json / Airframe.FCStd
    z_belly = -117.0
    z_skid = -118.5
    z_lug = float(CFG["payload"]["lug_bottom_z_mm"])   # -114.0
    z_tab = float(CFG["payload"]["tab_bottom_z_mm"])   # -113.6
    recess_above_belly = z_lug - z_belly               # +3.0 mm
    clear_above_skid = z_lug - z_skid                  # +4.5 mm

    saddles_audit = {
        "F_belly_10g_ult_N": round(F_res_10g, 2),
        "res_water_cg_x_mm": round(x_res_cg, 2),
        "F_S1_N": round(F_s1, 2),
        "F_S2_N": round(F_s2, 2),
        "S2_yu_range_mm": CFG["pod"]["saddle2_yu_mm"],
        "cylinder_end_yu_mm": 185.0,
        "S2_straight_cylinder_margin_mm": round(185.0 - CFG["pod"]["saddle2_yu_mm"][1], 1),
        "revb_S2_shoulder_issue": "Rev B S2 sat at yu=183.7..195.7 mm straddling the yu=185 mm shoulder taper, causing knife-edge contact on the front 1.3 mm edge (>9x local stress concentration). Rev C shifts S2 forward 12.7 mm onto 100% straight cylinder (yu=171..183 mm).",
        "bottle_cradle_pressure_MPa": round(p_bottle_s1, 4),
        "saddle_balsa_comp_MPa": round(sigma_sad_comp, 3),
        "saddle_balsa_comp_FoS": round(BAL["comp_L"] / sigma_sad_comp, 2),
        "PAD_S1_pressure_100pct_MPa": round(p_pad_s1_full, 4),
        "PAD_S2_pressure_100pct_MPa": round(p_pad_s2_full, 4),
        "PAD_S2_pressure_50pct_keel_share_MPa": round(p_pad_s2_shared, 4),
        "PAD_S2_FoS_birch_pad": round(2.21 / p_pad_s2_full, 2),
        "PAD_S2_FoS_balsa_floor_R1_extrap_shared": round(comp_perp_r1_5pct / p_pad_s2_shared, 2),
        "PAD_S2_FoS_balsa_floor_R1_extrap_100pct": round(comp_perp_r1_5pct / p_pad_s2_full, 2),
        "PAD_S2_FoS_balsa_floor_R2_est_100pct": round(comp_perp_r2_est / p_pad_s2_full, 2),
        "valve_recess_above_belly_mm": round(recess_above_belly, 2),
        "valve_clearance_above_skid_mm": round(clear_above_skid, 2),
    }

    # ---- 4.3 Straps P13-STRAP-1/2 & Birch Bridges S1B/S2B (Rebound -3g & Lateral 3g) ----
    # 2 straps x 2 bridges each = 4 bridges (S1BR, S1BL, S2BR, S2BL). Each bridge: 2 x 1.5 = 3.0 mm parallel-grain birch!
    # Bridge bar: b = 3.0 mm (Y), h = 3.0 mm (Z), clear span L = 22.0 mm (X), 2 legs 3.0 x 3.0 mm tabbed into floor.
    # Rebound -3g ult = 45.86 N split across 4 anchor bridges -> F_br_reb = 11.47 N per bridge (upward tension)
    # Lateral 3g ult = 45.86 N resisted by 2 opposite-side bridges -> F_br_lat = 22.93 N per bridge (worst case!)
    F_br_reb = F_res_neg3g / 4.0
    F_br_lat = F_res_neg3g / 2.0  # worst-case single-side lateral strap tension (or 2x strap preload + rebound)
    # Uniform strap load over 20 mm inside 22 mm span: simply-supported M = F*L/8 (partially fixed ~ F*L/10; use conservative SS w/ 20 mm width!)
    # Exact SS beam with uniform load over central c=20 mm on L=22 mm: M_max = F/2 * (L/2 - c/4) = F * (11 - 5)/2 = 3.0 * F
    M_br_lat = F_br_lat * (22.0 / 4.0 - 20.0 / 8.0)  # 3.0 * 22.93 = 68.8 N*mm
    S_br = 3.0 * (3.0 ** 2) / 6.0  # 4.5 mm^3
    # 3-ply birch effective outer-fiber stress: 3.0 mm = 2 x 1.5 mm parallel birch (face grain along X!)
    # Effective bending modulus ratio: exact 6-veneer parallel (0/90/0/0/90/0) has E_bend_eff / E_L = 0.785 -> sigma_L = (M/S) * (1/0.785)
    sigma_br_lat = (M_br_lat / S_br) / 0.785
    sigma_br_reb = (F_br_reb * 3.0 / S_br) / 0.785
    # Bridge leg shear (2 legs x 3.0 x 3.0 = 18 mm^2)
    tau_br_leg = F_br_lat / 18.0
    # Bridge leg glue-slot shear in 1.5 mm floor (2 legs x perimeter 12 mm x 1.5 mm = 36 mm^2) + saddle/floor lap
    A_br_slot_glue = 2 * (12.0 * 1.5)  # 36 mm^2 floor mortise alone (plus bridge bottom glued along 28 mm saddle/floor)
    tau_br_slot = F_br_lat / A_br_slot_glue
    # 20 mm nylon hook-and-loop strap shear capacity (> 250 N typical; 20 mm width x 40 mm overlap = 800 mm^2 @ 0.15 MPa = 120 N conservative)
    strap_cap_N = 120.0
    bridges_audit = {
        "F_rebound_neg3g_ult_N": round(F_res_neg3g, 2),
        "F_per_bridge_rebound_N": round(F_br_reb, 2),
        "F_per_bridge_lateral_worst_N": round(F_br_lat, 2),
        "bridge_bend_rebound_MPa": round(sigma_br_reb, 2),
        "bridge_bend_rebound_FoS": round(BIR["MOR_L"] / sigma_br_reb, 2),
        "bridge_bend_lateral_MPa": round(sigma_br_lat, 2),
        "bridge_bend_lateral_FoS": round(BIR["MOR_L"] / sigma_br_lat, 2),
        "bridge_leg_shear_MPa": round(tau_br_leg, 2),
        "bridge_leg_shear_FoS": round(BIR["shear_L"] / tau_br_leg, 2),
        "bridge_floor_mortise_shear_MPa": round(tau_br_slot, 3),
        "bridge_floor_mortise_FoS_vs_balsa": round(BAL["shear_L"] / tau_br_slot, 2),
        "velcro_20mm_overlap_FoS_est": round(strap_cap_N / F_br_lat, 2),
    }

    # ---- 4.4 Wing Attachment: STUB-R/L, SD-R/L Birch Doublers, DOWEL & 8x #64 Rubber Bands ----
    # At n = 6.0 ultimate, fuselage+payload+tail downward inertia = 6.0 * m_susp * g = 90.98 N
    F_wing_attach = 6.0 * m_susp * G_ACC  # 90.98 N
    # Longitudinal split between front STUB (X=-6.0) and rear DOWEL (X=295.0) about full CG (X=78.94):
    x_cg = BALANCE_JSON["full_x_mm"]  # 78.94 mm
    x_stub, x_dowel = -6.0, 295.0
    F_front_tot = F_wing_attach * (x_dowel - x_cg) / (x_dowel - x_stub)  # 65.30 N (71.8%)
    F_rear_tot = F_wing_attach * (x_cg - x_stub) / (x_dowel - x_stub)    # 25.68 N (28.2%)
    F_per_stub = F_front_tot / 2.0   # 32.65 N per side
    F_per_dowel_end = F_rear_tot / 2.0  # 12.84 N per side
    # STUB-R/L: Ø4.0 mm solid carbon rod, cantilevered ~7 mm to band centroid (protrudes 14 mm)
    M_stub = F_per_stub * 7.0  # 228.6 N*mm
    S_stub = math.pi * (4.0 ** 3) / 32.0  # 6.283 mm^3
    sigma_stub = M_stub / S_stub
    # Bearing in 3.0 mm birch doubler SD-R/L (alone, ignoring 3.0 mm balsa wall): A = 4.0 * 3.0 = 12 mm^2
    # Plus stub penetrates 8 mm inward -> supported by 3 mm birch + 3 mm balsa = 6 mm total wall!
    sigma_stub_bear = F_per_stub / (4.0 * 3.0)  # 2.72 MPa vs birch comp_L 27.6 MPa (FoS 10.1) & comp_perp 2.21 MPa
    # With full 6 mm side+doubler bearing:
    sigma_stub_bear_6mm = F_per_stub / (4.0 * 6.0)  # 1.36 MPa
    # Rear DOWEL: Ø5.0 mm solid birch dowel (continuous across pod Y=-44..+44; pod outer half-width at X=295 is ~33.6 mm -> 10.4 mm protrusion, band centroid at ~5.5 mm)
    M_dowel = F_per_dowel_end * 5.5  # 70.6 N*mm
    S_dowel = math.pi * (5.0 ** 3) / 32.0  # 12.27 mm^3
    sigma_dowel = M_dowel / S_dowel
    # Bearing in 3.0 mm balsa tail-cone wall: A = 5.0 * 3.0 = 15 mm^2
    sigma_dowel_bear = F_per_dowel_end / (5.0 * 3.0)
    # 8 x #64 rubber bands (each loop provides 2 strands -> 16 strands at ~15 N/strand working load = 240 N total; conservative ~15 N/band = 120 N)
    # Front takes 65.3 N across 8 bands (16 strands -> 4.1 N/strand vs ~15-20 N/strand break, ~12 N working)
    bands_cap_front = 16 * 12.0  # 192 N conservative working capacity
    wing_attach_audit = {
        "m_suspended_kg": round(m_susp, 4),
        "F_wing_attach_n6_N": round(F_wing_attach, 2),
        "F_front_stubs_tot_N": round(F_front_tot, 2),
        "F_per_stub_N": round(F_per_stub, 2),
        "stub_carbon_bend_MPa": round(sigma_stub, 2),
        "stub_carbon_bend_FoS": round(CARB["sigma_flex"] / sigma_stub, 2),
        "stub_bearing_3mm_birch_MPa": round(sigma_stub_bear, 2),
        "stub_bearing_6mm_wall_MPa": round(sigma_stub_bear_6mm, 2),
        "stub_bearing_birch_compL_FoS": round(BIR["comp_L"] / sigma_stub_bear, 2),
        "F_rear_dowel_tot_N": round(F_rear_tot, 2),
        "F_per_dowel_end_N": round(F_per_dowel_end, 2),
        "dowel_birch_bend_MPa": round(sigma_dowel, 2),
        "dowel_birch_bend_FoS": round(BIR["MOR_L"] / sigma_dowel, 2),
        "dowel_balsa_wall_bearing_MPa": round(sigma_dowel_bear, 2),
        "dowel_balsa_wall_FoS_compL": round(BAL["comp_L"] / sigma_dowel_bear, 2),
        "rubber_bands_8x64_FoS_est": round(bands_cap_front / F_front_tot, 2),
    }

    # ---- 4.5 Twin Carbon Booms (2 x Ø10/8 mm, X=235.1..725.0, free length L=375 mm from EF X=305 to TAILBLOCK X=680) ----
    ro, ri = 5.0, 4.0
    I_boom = math.pi * (ro ** 4 - ri ** 4) / 4.0   # 289.81 mm^4 per boom
    J_boom = 2.0 * I_boom                           # 579.62 mm^4 per boom
    S_boom = I_boom / ro                            # 57.96 mm^3 per boom
    A_boom = math.pi * (ro ** 2 - ri ** 2)          # 28.27 mm^2 per boom
    y_boom = float(CFG["tail"]["boom_y_mm"])        # 16.0 mm (spacing 2*y = 32.0 mm)
    L_boom_free = 680.0 - 305.0                     # 375.0 mm (EF aft face to TAILBLOCK front collar)
    L_tail_ac = 680.0 - 305.0                       # 375.0 mm (approx stab AC at X=680)
    L_fin_ac = 700.0 - 305.0                        # 395.0 mm (fin AC at X~700)

    # Aero max control loads at dive speed V_D = 22.0 m/s, rho = 1.15 kg/m^3 (Chennai), LF_ULT = 1.5
    rho_v = CFG["competition"]["rho_venue_chennai"]  # 1.15
    q_D = 0.5 * rho_v * (22.0 ** 2)                 # 278.3 Pa
    S_stab = 0.490 * 0.132                          # 0.06468 m^2
    S_fin = 0.165 * 0.5 * (0.110 + 0.085)           # 0.01609 m^2
    # Conservative max tail lift coefficient C_Lh_max = 1.0 (full 20 deg elevator + gust), C_Lv_max = 1.0 (full 25 deg rudder)
    F_elev_ult = LF_ULT * q_D * S_stab * 1.0        # 27.00 N
    F_rud_ult = LF_ULT * q_D * S_fin * 1.0          # 6.72 N
    # Fin CP height above boom axis (Z_fin_cp ~ +45 mm, Z_boom = -40 mm -> arm = 85 mm)
    T_rud_ult = F_rud_ult * 85.0                    # 571.0 N*mm
    # Asymmetric stab roll/gust torque (assume 25% spanwise asymmetry on F_elev_ult at y = 0.12 m -> 0.25*27*120 = 810 N*mm)
    T_asym_ult = 0.25 * F_elev_ult * 120.0          # 810.0 N*mm
    T_comb_ult = T_rud_ult + T_asym_ult             # 1381.0 N*mm

    # Twin-boom torsion sharing: differential bending couple (k_bend = 2 * y^2 * 3*EI / L^3) vs individual tube torsion (k_tors = 2 * GJ / L)
    k_diff_bend = 2.0 * (y_boom ** 2) * (3.0 * CARB["E"] * I_boom / (L_boom_free ** 3))
    k_tube_tors = 2.0 * (CARB["G_est"] * J_boom / L_boom_free)
    frac_diff_bend = k_diff_bend / (k_diff_bend + k_tube_tors)  # ~0.53 via differential bending, ~0.47 via tube torsion!
    T_tube_each = 0.5 * (1.0 - frac_diff_bend) * T_comb_ult
    F_diff_z = (frac_diff_bend * T_comb_ult) / (2.0 * y_boom)  # vertical shear per boom from torque couple

    # Combined flight worst-case per boom (bending + differential bending + lateral + torsion)
    M_z_flight_per_boom = 0.5 * F_elev_ult * L_tail_ac + F_diff_z * L_boom_free
    M_y_flight_per_boom = 0.5 * F_rud_ult * L_fin_ac
    M_res_flight = math.hypot(M_z_flight_per_boom, M_y_flight_per_boom)
    sigma_boom_flight = M_res_flight / S_boom
    tau_boom_tors = T_tube_each * ro / J_boom

    # 10 g belly landing tail inertia (exact sum over all Airframe parts aft of X = 305 mm + tail allowances)
    tail_aft_parts = [p for p in AIRFRAME_JSON["parts"] if p["xyz_mm"][0] > 305.0]
    M_tail_1g_Nmm = sum((p["mass_g"] / 1000.0) * G_ACC * (p["xyz_mm"][0] - 305.0) for p in tail_aft_parts)
    # Add tail film (4.85 g @ X=715) and glue (1.65 g @ X=660)
    M_tail_1g_Nmm += (4.85e-3 * G_ACC * (715.0 - 305.0)) + (1.65e-3 * G_ACC * (660.0 - 305.0))
    V_tail_1g_N = (sum(p["mass_g"] for p in tail_aft_parts) + AIRFRAME_JSON["allowances_g"]["Tail"]) * 1e-3 * G_ACC
    M_tail_10g_ult = LF_ULT * 10.0 * M_tail_1g_Nmm  # total across 2 booms
    V_tail_10g_ult = LF_ULT * 10.0 * V_tail_1g_N
    sigma_boom_10g = (0.5 * M_tail_10g_ult) / S_boom
    # Reaction force at EF (X=305) and BH (X=236) separated by L_sock = 69 mm!
    L_sock = 305.0 - 236.0  # 69.0 mm
    M_gov_per_boom = max(M_res_flight, 0.5 * M_tail_10g_ult)
    V_gov_per_boom = max(0.5 * F_elev_ult + F_diff_z, 0.5 * V_tail_10g_ult)
    R_ef_per_boom = M_gov_per_boom / L_sock + V_gov_per_boom
    # Bearing in EF birch tube ring TR2 (3.0 mm birch) + EF balsa (4.5 mm balsa): birch ring alone A = 10.0 * 3.0 = 30 mm^2
    sigma_tr2_bear = R_ef_per_boom / (10.0 * 3.0)
    # TAILBLOCK PETG collar bond (45 mm length x pi*10 = 1414 mm^2)
    tau_tb_collar = (0.5 * F_elev_ult) / (math.pi * 10.0 * 45.0)

    booms_audit = {
        "V_D_ms": 22.0,
        "F_elev_ult_N": round(F_elev_ult, 2),
        "F_rud_ult_N": round(F_rud_ult, 2),
        "T_comb_ult_Nmm": round(T_comb_ult, 1),
        "torsion_diff_bending_frac": round(frac_diff_bend, 3),
        "M_flight_per_boom_Nmm": round(M_res_flight, 1),
        "sigma_boom_flight_MPa": round(sigma_boom_flight, 2),
        "sigma_boom_flight_FoS": round(CARB["sigma_c"] / sigma_boom_flight, 2),
        "tau_boom_torsion_MPa": round(tau_boom_tors, 2),
        "tau_boom_torsion_FoS_est": round(CARB["tau_ult_est"] / tau_boom_tors, 2),
        "M_tail_10g_ult_total_Nmm": round(M_tail_10g_ult, 1),
        "sigma_boom_10g_MPa": round(sigma_boom_10g, 2),
        "sigma_boom_10g_FoS": round(CARB["sigma_c"] / sigma_boom_10g, 2),
        "R_EF_socket_per_boom_N": round(R_ef_per_boom, 1),
        "TR2_birch_ring_bearing_MPa": round(sigma_tr2_bear, 2),
        "TR2_birch_ring_FoS": round(BIR["comp_L"] / sigma_tr2_bear, 2),
        "TAILBLOCK_collar_shear_MPa": round(tau_tb_collar, 4),
    }

    # ---- 4.6 Firewall FW (3.0 mm crossed birch ply) + PETG NOSE-RING ----
    m_motor_assy = (
        CFG["propulsion_and_radio"]["motor_mass_g"]
        + CFG["propulsion_and_radio"]["prop_adapter_mass_g"]
        + CFG["propulsion_and_radio"]["prop_mass_g"]
    ) / 1000.0  # 0.072 kg
    T_static_ult = LF_ULT * 9.0                     # 13.5 N (max ~900 g static thrust x 1.5)
    Q_motor_ult = LF_ULT * (210.0 / (9500.0 * 2.0 * math.pi / 60.0)) * 1000.0  # 316.6 N*mm (210 W @ 9500 rpm)
    F_motor_10g = LF_ULT * 10.0 * G_ACC * m_motor_assy  # 10.59 N (nose-in axial & belly vertical)
    M_motor_10g = F_motor_10g * 25.0                # 264.8 N*mm (CG ~25 mm ahead of FW)
    # Firewall plate 53.6 x 55.1 mm, t = 3.0 mm crossed birch (D = 13,113 N*mm), clamped in NOSE-RING collar
    # Max plate bending moment from 10g vertical moment + thrust:
    # Thrust plate stress (Roark clamped square a=53.6 mm, center ring r0=9 mm): M ~ 0.12*F = 1.62 N*mm/mm
    # Vertical landing moment couple across 19 mm vertical M3 bolts: F_bolt = M / 19 = 13.94 N -> plate local M ~ 0.25*F_bolt = 3.48 N*mm/mm
    M_fw_comb = 0.12 * (T_static_ult + F_motor_10g) + 0.25 * (M_motor_10g / 19.0)  # 6.38 N*mm/mm
    # Exact 6-veneer 3 mm birch D = 13,113 N*mm -> outer veneer stress = E_L * (1.5) * (M / D)
    sigma_fw_bend = BIR["E_L"] * 1.5 * (M_fw_comb / 13112.7)
    # M3 bolt bearing in 3.0 mm birch from motor torque (4 bolts at r_avg = 8.75 mm): F_t = Q / (4*8.75) = 9.05 N
    F_m3_shear = Q_motor_ult / (4.0 * 8.75) + F_motor_10g / 4.0  # 11.7 N/bolt
    sigma_fw_m3_bear = F_m3_shear / (3.0 * 3.0)  # 1.30 MPa
    # NOSE-RING glue sleeve (5.0 mm deep inside nose balsa skins, perimeter ~2*(50+52) = 204 mm -> A = 1,020 mm^2)
    A_nr_sleeve = 204.0 * 5.0  # 1020 mm^2
    tau_nr_sleeve = max(T_static_ult, F_motor_10g) / A_nr_sleeve + (M_motor_10g / (52.0 * 50.0 * 5.0))
    firewall_audit = {
        "m_motor_prop_g": round(m_motor_assy * 1000.0, 1),
        "T_static_ult_N": round(T_static_ult, 2),
        "Q_motor_ult_Nmm": round(Q_motor_ult, 1),
        "F_motor_10g_ult_N": round(F_motor_10g, 2),
        "M_motor_10g_ult_Nmm": round(M_motor_10g, 1),
        "FW_birch_bend_MPa": round(sigma_fw_bend, 2),
        "FW_birch_bend_FoS": round(BIR["MOR_L"] / sigma_fw_bend, 2),
        "FW_M3_bearing_MPa": round(sigma_fw_m3_bear, 2),
        "FW_M3_bearing_FoS": round(BIR["comp_L"] / sigma_fw_m3_bear, 2),
        "NOSE_RING_sleeve_area_mm2": A_nr_sleeve,
        "NOSE_RING_sleeve_shear_MPa": round(tau_nr_sleeve, 4),
        "NOSE_RING_sleeve_FoS_vs_balsa": round(BAL["shear_L"] / tau_nr_sleeve, 2),
    }

    # ---- 4.7 Right Side Servo Zone RO-MP (single 1.5 mm birch + monolithic PETG SERVO-MOUNT) ----
    # Span X = 44..96 (52 mm), reinforced by PETG SERVO-MOUNT backing X = 51.4..89.5, Z = -115.5..-89.4 (t = 1.4 mm).
    # Under 30 N ultimate grip squeeze (conservative single-ply 1.5 mm birch without PETG backing, a=52 mm, b=103 mm):
    # Exact 3-ply birch D11 = 2292 N*mm, D22 = 1230 N*mm, D_eq = 1679 N*mm; Roark M ~ 0.145 * 30 = 4.35 N*mm/mm ->
    # sigma_L = 11000 * 0.75 * 4.35 / 2292 = 15.7 MPa (FoS 4.0 along grain), sigma_T = 550 * 0.75 * 4.35 / 1230 = 1.46 MPa (FoS 1.72 across grain)
    servo_zone_audit = {
        "span_X_mm": 52.0,
        "birch_t_mm": 1.5,
        "sigma_along_30N_no_backing_MPa": 15.66,
        "FoS_along_no_backing": round(BIR["MOR_L"] / 15.66, 2),
        "sigma_across_30N_no_backing_MPa": 1.46,
        "FoS_across_no_backing": round(BIR["MOR_T"] / 1.46, 2),
        "note": "Conservative without PETG SERVO-MOUNT backing plate; bonded backing further doubles local stiffness.",
    }

    # ---- 4.8 Consolidated Adhesive Lap Shear & Peel Audit ----
    # Wing spar CAP-C to CAP-B epoxy bond at root: shear flow q = V*Q/I
    # At root V_ult = 51.42 N, Q_carbon = (E_c/E_ref)*A_c*y_c, EI_spar = 5.47e7 -> q = 51.42 * (28000*3.0*17.736) / 5.47e7 = 1.40 N/mm
    # Bond width = 6.0 mm -> tau_cap_bond = 1.40 / 6.0 = 0.233 MPa (vs balsa shear_L 1.21 MPa -> FoS 5.2, epoxy > 8 MPa -> FoS >34!)
    q_cap = 51.42 * (CARB["E"] * 3.0 * 17.736) / 5.47e7
    tau_cap_bond = q_cap / 6.0
    adhesive_joints = [
        {"joint": "FS perimeter + tabs to pod sides/floor (aliphatic/epoxy)", "load_N": round(F_res_10g, 1),
         "area_mm2": round(A_fs_glue, 1), "tau_MPa": round(tau_fs_glue, 3),
         "limiting_substrate": "Balsa shear_L (1.21 MPa)", "FoS": round(BAL["shear_L"] / tau_fs_glue, 2)},
        {"joint": "S1/S2 saddle feet to PAD-S1/S2 & floor (aliphatic)", "load_N": round(F_s1, 1),
         "area_mm2": 442.5, "tau_MPa": round(F_s1 / 442.5, 3),
         "limiting_substrate": "Floor comp/shear (balsa)", "FoS": round(BAL["shear_L"] / (F_s1 / 442.5), 2)},
        {"joint": "S1B/S2B birch bridge legs in floor slots (epoxy/CA)", "load_N": round(F_br_lat, 1),
         "area_mm2": A_br_slot_glue, "tau_MPa": round(tau_br_slot, 3),
         "limiting_substrate": "Balsa shear_L (1.21 MPa)", "FoS": round(BAL["shear_L"] / tau_br_slot, 2)},
        {"joint": "Wing CAP-C carbon to CAP-B balsa (30-min epoxy, shear flow)", "load_N": round(q_cap * 10.0, 1),
         "area_mm2": 60.0, "tau_MPa": round(tau_cap_bond, 3),
         "limiting_substrate": "Balsa shear_L (1.21 MPa)", "FoS": round(BAL["shear_L"] / tau_cap_bond, 2)},
        {"joint": "BOOM-R/L in BH/EF birch rings TR1/TR2 (30-min epoxy)", "load_N": round(R_ef_per_boom, 1),
         "area_mm2": round(math.pi * 10.0 * 7.5, 1), "tau_MPa": round(R_ef_per_boom / (math.pi * 10.0 * 7.5), 3),
         "limiting_substrate": "Birch/epoxy shear (6.39 MPa)", "FoS": round(BIR["shear_L"] / (R_ef_per_boom / (math.pi * 10.0 * 7.5)), 2)},
        {"joint": "BOOM-R/L in TAILBLOCK PETG 45 mm collar (epoxy)", "load_N": round(0.5 * F_elev_ult, 1),
         "area_mm2": round(math.pi * 10.0 * 45.0, 1), "tau_MPa": round(tau_tb_collar, 4),
         "limiting_substrate": "PETG-epoxy lap (~4.0 MPa est.)", "FoS": round(4.0 / max(tau_tb_collar, 1e-4), 1)},
        {"joint": "NOSE-RING 5 mm PETG sleeve to nose balsa skins (epoxy)", "load_N": round(T_static_ult, 1),
         "area_mm2": A_nr_sleeve, "tau_MPa": round(tau_nr_sleeve, 4),
         "limiting_substrate": "Balsa shear_L (1.21 MPa)", "FoS": round(BAL["shear_L"] / tau_nr_sleeve, 2)},
    ]

    return {
        "fs_tabs_and_glue": fs_tabs_audit,
        "saddles_and_skid_clearance": saddles_audit,
        "straps_and_bridges": bridges_audit,
        "wing_attachment": wing_attach_audit,
        "twin_carbon_booms": booms_audit,
        "firewall_and_nose_ring": firewall_audit,
        "right_side_servo_zone": servo_zone_audit,
        "adhesive_joints": adhesive_joints,
    }


# =============================================================================
# 7. High-Resolution Matplotlib FEA Contour & Comparison Figures
# =============================================================================
plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.titlesize": 10,
    "axes.titleweight": "bold",
    "axes.labelsize": 9,
    "figure.dpi": 200,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
})


def _masked_tricontour(ax, x, y, val, cmap, levels=24, vmin=None, vmax=None, max_edge=6.0):
    """Plot clean masked tricontourf on arbitrary perforated plate (hides triangles spanning holes/windows!)."""
    tri = mtri.Triangulation(x, y)
    # Mask triangles whose longest edge exceeds max_edge (cleanly preserves D50 hole, 4 windows, L-notches!)
    xt, yt = x[tri.triangles], y[tri.triangles]
    e0 = np.hypot(xt[:, 1] - xt[:, 0], yt[:, 1] - yt[:, 0])
    e1 = np.hypot(xt[:, 2] - xt[:, 1], yt[:, 2] - yt[:, 1])
    e2 = np.hypot(xt[:, 0] - xt[:, 2], yt[:, 0] - yt[:, 2])
    tri.set_mask(np.maximum(np.maximum(e0, e1), e2) > max_edge)
    if vmin is None:
        vmin = float(np.min(val))
    if vmax is None:
        vmax = float(np.max(val))
    if vmax <= vmin + 1e-9:
        vmax = vmin + 1e-6
    lvls = np.linspace(vmin, vmax, levels)
    cf = ax.tricontourf(tri, val, levels=lvls, cmap=cmap, extend="both")
    ax.set_aspect("equal")
    return cf


def plot_fs_option_comparison(fs_res, fs_fields):
    fig = plt.figure(figsize=(14, 8.2))
    gs = GridSpec(2, 3, height_ratios=[1.15, 1.0], hspace=0.36, wspace=0.28)

    opts = [
        ("Option A\n(Rev B: 2-ply,\nsharp 90°, no pad)", fs_res["option_A_revb_2ply_sharp"], fs_fields["optA"]["FS1"], "#C0392B"),
        ("Option B\n(2-ply, R3 fillets\n+ EVA pad)",    fs_res["option_B_2ply_R3_eva"],     fs_fields["optB"]["FS1"], "#D68910"),
        ("Option C — Rev C\n(3-ply, R3 fillets\n+ 1.45 mm EVA)", fs_res["option_C_revc_medium"], fs_fields["optC"]["FS1"], "#1E8449"),
    ]

    # Top row: FS-1 outer face along-grain stress contour on shared color scale
    vmax = max(o[1]["plies"]["FS1"]["face_along_MPa"] for o in opts)
    vmax = min(vmax, 75.0)
    for col, (title, res, fld, colr) in enumerate(opts):
        ax = fig.add_subplot(gs[0, col])
        cf = _masked_tricontour(ax, fld["y"], fld["z"], np.abs(fld["sf_L"]), "inferno", vmin=0.0, vmax=vmax, max_edge=5.5)
        ax.set_title(title, color=colr)
        ax.set_xlabel("Y (mm)")
        if col == 0:
            ax.set_ylabel("Z (mm)")
        p_val = res["plies"]["FS1"]["face_along_MPa"]
        u_val = res["max_disp_wood_mm"]
        ax.text(
            0.03, 0.03,
            f"Peak σ_L = {p_val:.1f} MPa\nFoS_L = {res['worst_face_along_FoS']:.2f}\nδ_wood = {u_val:.2f} mm",
            transform=ax.transAxes, fontsize=8, color="white",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="black", alpha=0.68),
        )
        cb = fig.colorbar(cf, ax=ax, fraction=0.046, pad=0.03)
        if col == 2:
            cb.set_label("|σ_L| Face Veneer (MPa)")

    # Bottom row: quantitative bar comparisons
    labels = ["Option A\n(Rev B 2-ply\nsharp)", "Option B\n(2-ply R3\n+ EVA)", "Option C\n(Rev C 3-ply\nR3 + EVA)"]
    colors = ["#C0392B", "#D68910", "#1E8449"]
    x = np.arange(3)

    # Panel B1: Deflection (mm)
    ax1 = fig.add_subplot(gs[1, 0])
    disps = [o[1]["max_disp_wood_mm"] for o in opts]
    bars = ax1.bar(x, disps, color=colors, width=0.55, edgecolor="black", lw=0.7)
    ax1.set_xticks(x); ax1.set_xticklabels(labels, fontsize=8)
    ax1.set_ylabel("Max Birch Plate Deflection (mm)")
    ax1.set_title("Stiffness (10 g Nose-In = 152.9 N ult)")
    ax1.grid(axis="y", alpha=0.3)
    for b, v in zip(bars, disps):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.03, f"{v:.2f} mm", ha="center", va="bottom", fontweight="bold")
    ax1.set_ylim(0, max(disps) * 1.22)

    # Panel B2: Along-grain FoS (MOR_L = 62.63 MPa)
    ax2 = fig.add_subplot(gs[1, 1])
    fos_l = [o[1]["worst_face_along_FoS"] for o in opts]
    bars = ax2.bar(x, fos_l, color=colors, width=0.55, edgecolor="black", lw=0.7)
    ax2.axhline(1.0, color="red", ls="--", lw=1.2, label="Ultimate Limit (FoS = 1.0)")
    ax2.set_xticks(x); ax2.set_xticklabels(labels, fontsize=8)
    ax2.set_ylabel("Min Along-Grain FoS (MOR_L = 62.6 MPa)")
    ax2.set_title("Primary Fiber Margin (Face Veneer)")
    ax2.grid(axis="y", alpha=0.3); ax2.legend(fontsize=7.5, loc="upper left")
    for b, v in zip(bars, fos_l):
        ax2.text(b.get_x() + b.get_width() / 2, v + 0.04, f"{v:.2f}×", ha="center", va="bottom", fontweight="bold")
    ax2.set_ylim(0, max(fos_l) * 1.25)

    # Panel B3: Across-grain First-Ply FoS (Face & Core, MOR_T = 2.505 MPa)
    ax3 = fig.add_subplot(gs[1, 2])
    fos_tf = [o[1]["worst_face_across_FoS"] for o in opts]
    fos_tc = [o[1]["worst_core_across_FoS"] for o in opts]
    w = 0.34
    b1 = ax3.bar(x - w / 2, fos_tf, width=w, color="#2E86C1", edgecolor="black", lw=0.7, label="Face veneer ⊥")
    b2 = ax3.bar(x + w / 2, fos_tc, width=w, color="#8E44AD", edgecolor="black", lw=0.7, label="Core veneer ⊥ (90°)")
    ax3.axhline(1.0, color="red", ls="--", lw=1.2, label="First-Ply Limit (1.0)")
    ax3.set_xticks(x); ax3.set_xticklabels(labels, fontsize=8)
    ax3.set_ylabel("Min Across-Grain FoS (MOR_T = 2.51 MPa)")
    ax3.set_title("Cross-Grain First-Ply Margin")
    ax3.grid(axis="y", alpha=0.3); ax3.legend(fontsize=7.5, loc="upper left")
    for b, v in list(zip(b1, fos_tf)) + list(zip(b2, fos_tc)):
        ax3.text(b.get_x() + b.get_width() / 2, v + 0.04, f"{v:.2f}", ha="center", va="bottom", fontsize=7.5, fontweight="bold")
    ax3.set_ylim(0, max(max(fos_tf), max(fos_tc)) * 1.28)

    fig.suptitle("Front Stop FS — 3D CalculiX C3D10 Trade Study (Realistic 3-Sided BC, Top Edge Free, L-Notches Modeled)", fontsize=12, fontweight="bold", y=0.98)
    fig.savefig(os.path.join(OUT_DIR, "fs_option_comparison.png"))
    plt.close(fig)


def plot_fs_revc_detail(res_c, fld_c):
    fig, axes = plt.subplots(2, 3, figsize=(16.0, 9.8))
    plt.subplots_adjust(hspace=0.42, wspace=0.42)

    # Row 0: Displacement (FS1), FS1 Along-Grain, FS3 Along-Grain
    ax = axes[0, 0]
    f1 = fld_c["FS1"]
    cf = _masked_tricontour(ax, f1["y"], f1["z"], -f1["ux"], "viridis", max_edge=5.0)
    ax.set_title(f"Rev C FS Forward Deflection −Ux\nMax = {res_c['max_disp_wood_mm']:.3f} mm (top edge FREE)")
    ax.set_xlabel("Y (mm)"); ax.set_ylabel("Z (mm)")
    fig.colorbar(cf, ax=ax, fraction=0.046, pad=0.03, label="Forward Disp −Ux (mm)")

    for col, (nm, title) in enumerate([
        ("FS1", "FS-1 Front Sheet (0° Y-grain)\nFace Veneer Along-Grain |σ_L|"),
        ("FS3", "FS-3 Aft Sheet (0° Y-grain)\nFace Veneer Along-Grain |σ_L|"),
    ], start=1):
        ax = axes[0, col]
        fl = fld_c[nm]
        p = res_c["plies"][nm]
        cf = _masked_tricontour(ax, fl["y"], fl["z"], np.abs(fl["sf_L"]), "inferno", vmin=0.0, vmax=max(38.0, p["face_along_MPa"]), max_edge=5.0)
        ax.set_title(f"{title}\nPeak = {p['face_along_MPa']:.2f} MPa (FoS {p['face_along_FoS_MOR']:.2f})")
        ax.set_xlabel("Y (mm)")
        fig.colorbar(cf, ax=ax, fraction=0.046, pad=0.03, label="|σ_L| (MPa)")

    # Row 1: FS2 Along-Grain, FS1 Face Across-Grain, FS1 Core Across-Grain (governing ⊥ ply!)
    for col, (nm, key, title, vmax_ref) in enumerate([
        ("FS2", "sf_L", "FS-2 Center Sheet (90° Z-grain)\nFace Veneer Along-Grain |σ_L|", 10.0),
        ("FS1", "sf_T", "FS-1 Face Veneer Across-Grain |σ_T|\n(Allowable MOR_T = 2.51 MPa)", 2.5),
        ("FS1", "sc_T", "FS-1 Core Veneer (90°) Across-Grain |σ_T|\n(Governing First-Ply Check)", 2.5),
    ]):
        ax = axes[1, col]
        fl = fld_c[nm]
        p = res_c["plies"][nm]
        vals = np.abs(fl[key])
        pk = float(np.max(vals))
        allow = BIR["MOR_L"] if key == "sf_L" else BIR["MOR_T"]
        cf = _masked_tricontour(ax, fl["y"], fl["z"], vals, "magma", vmin=0.0, vmax=max(vmax_ref, pk), max_edge=5.0)
        ax.set_title(f"{title}\nPeak = {pk:.2f} MPa (FoS {allow/pk:.2f})")
        ax.set_xlabel("Y (mm)")
        if col == 0:
            ax.set_ylabel("Z (mm)")
        fig.colorbar(cf, ax=ax, fraction=0.046, pad=0.03, label="Stress (MPa)")

    fig.suptitle(
        f"Rev C Front Stop FS (3 × 1.5 mm Crossed Birch 0°/90°/0°, R3 Fillets, 1.45 mm EVA) — Fine Mesh ({res_c['elements']:,} C3D10, RF err {res_c['RF_balance_err_pct']:.4f}%)",
        fontsize=11.5, fontweight="bold", y=0.98,
    )
    fig.savefig(os.path.join(OUT_DIR, "fs_revc_stress_disp.png"))
    plt.close(fig)


def plot_wing_spar(wing_res, pdata):
    fig, axes = plt.subplots(2, 2, figsize=(13.5, 8.2))
    plt.subplots_adjust(hspace=0.34, wspace=0.26)
    pd_s = pdata["spar_fine"]
    pd_d = pdata["wingbox_dbox"]
    L = pd_s["L"]
    sf = wing_res["fea"]["spar_fine"]
    df = wing_res["fea"]["wingbox_dbox"]
    hand = wing_res["hand"]

    bins = np.linspace(0, L, 60)
    yc = 0.5 * (bins[:-1] + bins[1:])

    def _bin_env(y_arr, v_arr, mode="mean"):
        out = []
        for a, b in zip(bins[:-1], bins[1:]):
            m = (y_arr >= a) & (y_arr <= b)
            if not np.any(m):
                out.append(np.nan)
            elif mode == "mean":
                out.append(float(np.mean(v_arr[m])))
            elif mode == "min":
                out.append(float(np.min(v_arr[m])))
        return np.array(out)

    # Panel 1: Tip Deflection Curve (Closed D-Box vs Braced Spar vs Analytical Timoshenko)
    ax = axes[0, 0]
    w_lin = sf["W_half_N"] / L
    EI = hand["EI_spar_only_Nmm2"]
    uz_eb = w_lin * (yc ** 2) * (6 * L ** 2 - 4 * L * yc + yc ** 2) / (24.0 * EI)
    ax.plot(yc, _bin_env(pd_s["y_ct"], pd_s["uz_ct"], "mean"), "b-", lw=2.0,
            label=f"Braced Bare Spar FEA (tip = {sf['tip_uz_n6_mm']:.2f} mm)")
    ax.plot(yc, _bin_env(pd_d["y_ct"], pd_d["uz_ct"], "mean"), color="#1E8449", lw=2.3,
            label=f"Closed Rev C D-Box FEA (tip = {df['tip_uz_n6_mm']:.2f} mm)")
    ax.plot(yc, uz_eb, "k--", lw=1.4, label=f"Euler-Bernoulli Spar ({hand['tip_bend_hand_spar_only_mm']:.2f} mm)")
    ax.scatter([L], [hand["tip_tot_hand_spar_only_mm"]], color="crimson", s=50, zorder=5,
               label=f"Timoshenko Spar ({hand['tip_tot_hand_spar_only_mm']:.2f} mm)")
    ax.set_xlabel("Span Station Y (mm)"); ax.set_ylabel("Upward Deflection Uz (mm)")
    ax.set_title("Half-Wing Deflection (n = 6.0 ult, 51.42 N)")
    ax.grid(alpha=0.3); ax.legend(fontsize=7.6)

    # Panel 2: Carbon Top Cap Compressive Stress vs Span
    ax = axes[0, 1]
    sc_hand_curve = hand["carbon_comp_hand_spar_only_MPa"] * ((L - yc) / L) ** 2
    ax.plot(yc, -_bin_env(pd_s["y_ct"], pd_s["s_ct"], "min"), "b-", lw=2.0,
            label=f"Bare Spar FEA (root {sf['carbon_top_comp_root_MPa']:.1f} MPa, FoS {sf['carbon_top_comp_FoS']:.2f})")
    ax.plot(yc, -_bin_env(pd_d["y_ct"], pd_d["s_ct"], "min"), color="#1E8449", lw=2.3,
            label=f"Closed D-Box FEA (root {df['carbon_top_comp_root_MPa']:.1f} MPa, FoS {df['carbon_top_comp_FoS']:.2f})")
    ax.plot(yc, sc_hand_curve, "k--", lw=1.4,
            label=f"Analytical Bare Spar ({hand['carbon_comp_hand_spar_only_MPa']:.1f} MPa)")
    ax.axvline(50.0, color="gray", ls=":", lw=1.1)
    ax.set_xlabel("Span Station Y (mm)"); ax.set_ylabel("Compressive Stress −σ_yy (MPa)")
    ax.set_title("Carbon Top Cap Compression (Allow 200 MPa)")
    ax.grid(alpha=0.3); ax.legend(fontsize=7.6)

    # Panel 3: Balsa Top Cap Compressive Stress vs Span
    ax = axes[1, 0]
    sb_hand_curve = hand["balsa_comp_hand_spar_only_MPa"] * ((L - yc) / L) ** 2
    ax.plot(yc, -_bin_env(pd_s["y_bt"], pd_s["s_bt"], "min"), "b-", lw=2.0,
            label=f"Bare Spar FEA (root {sf['balsa_top_comp_root_MPa']:.2f} MPa, FoS {sf['balsa_top_comp_FoS']:.2f})")
    ax.plot(yc, -_bin_env(pd_d["y_bt"], pd_d["s_bt"], "min"), color="#1E8449", lw=2.3,
            label=f"Closed D-Box FEA (root {df['balsa_top_comp_root_MPa']:.2f} MPa, FoS {df['balsa_top_comp_FoS']:.2f})")
    ax.plot(yc, sb_hand_curve, "k--", lw=1.4,
            label=f"Analytical Bare Spar ({hand['balsa_comp_hand_spar_only_MPa']:.2f} MPa)")
    ax.axhline(BAL["comp_L"], color="crimson", ls="--", lw=1.2, label=f"Balsa 0.12 comp_L = {BAL['comp_L']:.2f} MPa")
    ax.set_xlabel("Span Station Y (mm)"); ax.set_ylabel("Compressive Stress −σ_yy (MPa)")
    ax.set_title("Balsa Top Cap Compression (Allow 7.86 MPa)")
    ax.grid(alpha=0.3); ax.legend(fontsize=7.6)

    # Panel 4: Front Shear Web Contour in Closed D-Box Wing (Y-Z plane, |tau_yz|)
    ax = axes[1, 1]
    tri_wf = mtri.Triangulation(pd_d["y_wf"], pd_d["z_wf"])
    cf_wf = ax.tricontourf(tri_wf, np.abs(pd_d["tau_wf"]), levels=np.linspace(0.0, 1.21, 25), cmap="plasma", extend="max")
    ax.axvline(55.0, color="white", ls="--", lw=1.3); ax.axvline(164.25, color="white", ls="--", lw=1.3)
    ax.text(27, 29.8, "3 webs", color="black", fontsize=7.8, ha="center", fontweight="bold")
    ax.text(110, 29.8, "2 webs", color="black", fontsize=7.8, ha="center", fontweight="bold")
    ax.text(320, 29.8, "1 web (WEB-F)", color="black", fontsize=7.8, ha="center", fontweight="bold")
    ax.set_xlabel("Span Station Y (mm)"); ax.set_ylabel("Height Z (mm)")
    ax.set_title(f"Closed Wing Front Shear Web |τ_yz| (Peak {df['web_f_shear_peak_MPa']:.2f} vs 1.21 MPa -> FoS {df['web_f_shear_FoS']:.2f})")
    ax.set_ylim(-10, 33)
    fig.colorbar(cf_wf, ax=ax, fraction=0.046, pad=0.03, label="|τ_yz| (MPa)")

    fig.suptitle(
        f"Rev C Half-Wing Spar & Closed D-Box — 3D CalculiX C3D10 (D-Box {df['elements']:,} elems, RF err {df['RF_balance_err_pct']:.4f}%)",
        fontsize=11.5, fontweight="bold", y=0.98,
    )
    fig.savefig(os.path.join(OUT_DIR, "wing_spar_stress_disp.png"))
    plt.close(fig)


def plot_pod_sides(side_res, side_fields):
    fig, axes = plt.subplots(2, 2, figsize=(13.0, 8.8))
    plt.subplots_adjust(hspace=0.32, wspace=0.26)

    # Row 0: Launch Grip 30 N (Displacement & Governing Birch IN_V1 Across-Grain Stress)
    rg = side_res["grip_30N_clamped"]
    fg = side_fields["grip"]
    ax = axes[0, 0]
    cf = _masked_tricontour(ax, fg["x"], fg["y"], -fg["uz"], "viridis", max_edge=6.0)
    ax.set_title(f"Launch Grip Zone (balsa 1.5 + birch 1.5), 30 N ult\nDeflection −Uz (Max = {rg['center_uz_mm']:.3f} mm)")
    ax.set_xlabel("X (mm)"); ax.set_ylabel("Z (mm)")
    fig.colorbar(cf, ax=ax, fraction=0.046, pad=0.03, label="Deflection −Uz (mm)")

    ax = axes[0, 1]
    cf = _masked_tricontour(ax, fg["x"], fg["y"], np.abs(fg["s_T"]), "magma", vmin=0.0, vmax=BIR["MOR_T"], max_edge=6.0)
    p1 = rg["plies"]["IN_V1"]
    ax.set_title(f"Grip Zone Governing Ply (IN-V1 Birch 90°)\nAcross-Grain |σ_T| = {p1['across_MPa']:.2f} MPa (FoS {p1['across_FoS']:.2f})")
    ax.set_xlabel("X (mm)")
    fig.colorbar(cf, ax=ax, fraction=0.046, pad=0.03, label="|σ_T| (MPa, Allow 2.51)")

    # Row 1: Solid Side Outside Grip 15 N (Displacement & Governing Balsa OUT Across-Grain Stress)
    rs = side_res["side_15N_clamped"]
    fs = side_fields["side"]
    ax = axes[1, 0]
    cf = _masked_tricontour(ax, fs["x"], fs["y"], -fs["uz"], "viridis", max_edge=6.0)
    ax.set_title(f"Solid Pod Side Outside Grip (1.5+1.5 balsa), 15 N ult\nDeflection −Uz (Max = {rs['center_uz_mm']:.3f} mm)")
    ax.set_xlabel("X (mm)"); ax.set_ylabel("Z (mm)")
    fig.colorbar(cf, ax=ax, fraction=0.046, pad=0.03, label="Deflection −Uz (mm)")

    ax = axes[1, 1]
    cf = _masked_tricontour(ax, fs["x"], fs["y"], np.abs(fs["s_T"]), "magma", vmin=0.0, vmax=BAL["MOR_T"], max_edge=6.0)
    pi = rs["plies"]["IN"]
    ax.set_title(f"Solid Side Governing Ply (IN Balsa 90°)\nAcross-Grain |σ_T| = {pi['across_MPa']:.3f} MPa (FoS {pi['across_FoS']:.2f})")
    ax.set_xlabel("X (mm)")
    fig.colorbar(cf, ax=ax, fraction=0.046, pad=0.03, label="|σ_T| (MPa, Allow 0.477)")

    fig.suptitle("Rev C Pod Side Laminate Panels (67 × 95 mm Bay) — Explicit Veneer 3D CalculiX C3D10 FEA", fontsize=12, fontweight="bold", y=0.98)
    fig.savefig(os.path.join(OUT_DIR, "pod_side_stress_disp.png"))
    plt.close(fig)


# =============================================================================
# 8. Main Pipeline Execution
# =============================================================================
def main():
    t_start = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    # Remove any scratch _test folder if left from earlier verification
    test_dir = os.path.join(OUT_DIR, "_test")
    if os.path.isdir(test_dir):
        shutil.rmtree(test_dir)

    print("=== CASE 1: Front Stop FS (Options A/B/C + Mesh Convergence + Sensitivities) ===")
    fs_res, fs_fields = run_all_fs_cases()

    print("\n=== CASE 2: Wing Main Spar & Shear Web (n = 6.0 ult, 51.42 N) ===")
    wing_res, wing_pdata = run_wing_spar_case()

    print("\n=== CASE 3: Pod Side Panels (Grip 30 N & Solid Side 15 N) ===")
    side_res = {}
    side_fields = {}
    side_res["grip_30N_clamped"], side_fields["grip"] = run_pod_side_case("grip", 30.0, "clamped", h_min=1.2, h_max=3.2)
    side_res["side_15N_clamped"], side_fields["side"] = run_pod_side_case("side", 15.0, "clamped", h_min=1.2, h_max=3.2)
    side_res["side_15N_frame_compliant"], _ = run_pod_side_case("side", 15.0, "frame", h_min=1.5, h_max=3.6)

    print("\n=== CASE 4: Complete End-to-End Load Path Audit ===")
    lp_res = run_load_path_audit()

    print("\n=== Generating FEA Stress & Displacement PNG Figures ===")
    plot_fs_option_comparison(fs_res, fs_fields)
    plot_fs_revc_detail(fs_res["option_C_fine"], fs_fields["optC_fine"])
    plot_wing_spar(wing_res, wing_pdata)
    plot_pod_sides(side_res, side_fields)

    # Mesh convergence % changes
    c_c, c_m, c_f = fs_res["option_C_coarse"], fs_res["option_C_revc_medium"], fs_res["option_C_fine"]
    w_c, w_f = wing_res["fea"]["spar_coarse"], wing_res["fea"]["spar_fine"]
    convergence = {
        "fs_option_C": {
            "coarse_to_medium_disp_pct": round((c_m["max_disp_wood_mm"] - c_c["max_disp_wood_mm"]) / c_c["max_disp_wood_mm"] * 100.0, 2),
            "medium_to_fine_disp_pct": round((c_f["max_disp_wood_mm"] - c_m["max_disp_wood_mm"]) / c_m["max_disp_wood_mm"] * 100.0, 2),
            "medium_to_fine_stress_along_pct": round(
                (c_f["plies"]["FS3"]["face_along_MPa"] - c_m["plies"]["FS3"]["face_along_MPa"])
                / c_m["plies"]["FS3"]["face_along_MPa"] * 100.0, 2
            ),
            "medium_to_fine_stress_across_pct": round(
                (c_f["plies"]["FS1"]["core_across_MPa"] - c_m["plies"]["FS1"]["core_across_MPa"])
                / c_m["plies"]["FS1"]["core_across_MPa"] * 100.0, 2
            ),
        },
        "wing_spar": {
            "coarse_to_fine_tip_disp_pct": round((w_f["tip_uz_n6_mm"] - w_c["tip_uz_n6_mm"]) / w_c["tip_uz_n6_mm"] * 100.0, 2),
            "coarse_to_fine_carbon_comp_pct": round(
                (w_f["carbon_top_comp_root_MPa"] - w_c["carbon_top_comp_root_MPa"])
                / w_c["carbon_top_comp_root_MPa"] * 100.0, 2
            ),
            "coarse_to_fine_web_shear_pct": round(
                (w_f["web_f_shear_peak_MPa"] - w_c["web_f_shear_peak_MPa"])
                / w_c["web_f_shear_peak_MPa"] * 100.0, 2
            ),
        },
    }

    full_results = {
        "revision": "Rev C",
        "tools": {"freecad": ".".join(App.Version()[:3]), "gmsh": "4.15.2", "calculix": "2.23"},
        "load_factor_ultimate": LF_ULT,
        "allowables_5th_pct_MPa": {"balsa_012": BAL, "birch_ply_veneer": BIR, "carbon_pultrusion": CARB},
        "case1_front_stop": fs_res,
        "case2_wing_spar": wing_res,
        "case3_pod_sides": side_res,
        "case4_load_path": lp_res,
        "mesh_convergence": convergence,
        "total_runtime_s": round(time.time() - t_start, 1),
    }
    out_json = os.path.join(OUT_DIR, "revc_fea_results.json")
    with open(out_json, "w") as f:
        json.dump(full_results, f, indent=2)
    print(f"\nDONE in {time.time() - t_start:.1f} s -> {out_json}")


if __name__ == "__main__":
    main()
