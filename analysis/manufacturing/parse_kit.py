"""Parse the build-kit data for the manufacturing analysis (data only; the numbers are computed in manufacturing.m).

    python analysis/manufacturing/parse_kit.py   ->  analysis/manufacturing/kit_data.json

Sources (all generated from the rev B model): aircraft/model/dxf/*.dxf (CUT / ENGRAVE layers), nesting.json and
loops.json (part outlines), build-kit/print/**/*.stl and PRINT_LIST.md (quantities), build-kit/materials.csv and
MATERIALS.md (strip stock), aircraft/model/check/bodies.json (bodies by assembly and material), build-kit/BUILD_GUIDE.md
(steps per section), abstract/research/components_robu.csv (prices, when present).
"""
import csv
import glob
import json
import math
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, "aircraft", "lib"))
import dxf_io  # noqa: E402

MODEL = os.path.join(REPO, "aircraft", "model")
KIT = os.path.join(REPO, "build-kit")


def plen(pts, closed=True):
    s = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
    if closed and len(pts) > 2:
        s += math.dist(pts[-1], pts[0])
    return s


def parea(pts):
    a = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
        a += x1 * y2 - x2 * y1
    return abs(a) / 2


def sheets():
    nest = json.load(open(os.path.join(MODEL, "dxf", "nesting.json")))
    loops = json.load(open(os.path.join(MODEL, "dxf", "loops.json")))
    out = []
    for s in nest:
        ents = dxf_io.read(os.path.join(MODEL, "dxf", s["file"]))
        cut = eng = 0.0; ncut = neng = 0
        for e in ents:
            if e[1] == "CUT":
                ncut += 1
                cut += plen(e[2]) if e[0] == "poly" else 2 * math.pi * e[2][2]
            elif e[1] == "ENGRAVE":
                neng += 1
                eng += plen(e[2], closed=False) if e[0] == "poly" else 2 * math.pi * e[2][2]
        area = 0.0; miss = []; n_in = n_slot = 0
        for p in s["parts"]:
            ls = loops.get(p["name"])
            if ls is None:
                miss.append(p["name"]); continue
            area += sum(parea(l["pts"]) * (1 if l["outer"] else -1) for l in ls)
            for l in ls:
                if not l["outer"]:
                    n_in += 1
                    if len(l["pts"]) == 4:
                        n_slot += 1
        out.append(dict(file=s["file"], material=s["material"], t=s["t"], sheet=s["sheet"], parts=len(s["parts"]),
                        names=[p["name"] for p in s["parts"]], cut_mm=cut, engrave_mm=eng, cut_loops=ncut,
                        engrave_strokes=neng, part_area_mm2=area, inner_loops=n_in, rect_slots=n_slot, missing_loops=miss))
    return out


def stl_stats(path):
    data = open(path, "rb").read()
    tris = []
    if data[:5].lower() == b"solid" and b"facet" in data[:400]:
        v = [tuple(map(float, l.split()[1:4])) for l in data.decode(errors="ignore").splitlines() if l.strip().startswith("vertex")]
        tris = [v[i:i + 3] for i in range(0, len(v), 3)]
    else:
        n = struct.unpack("<I", data[80:84])[0]
        for i in range(n):
            o = 84 + 50 * i
            f = struct.unpack("<12f", data[o:o + 48])
            tris.append((f[3:6], f[6:9], f[9:12]))
    vol = area = 0.0
    xs, ys, zs = [], [], []
    for a, b, c in tris:
        vol += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        area += 0.5 * math.sqrt((uy * vz - uz * vy) ** 2 + (uz * vx - ux * vz) ** 2 + (ux * vy - uy * vx) ** 2)
        for p in (a, b, c):
            xs.append(p[0]); ys.append(p[1]); zs.append(p[2])
    box = sorted([max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)], reverse=True)
    return abs(vol), area, box


def prints():
    qty = {}
    for ln in open(os.path.join(KIT, "PRINT_LIST.md"), encoding="utf-8"):
        m = re.match(r"\| ([^|]+) \| `print/([^`]+)` \| (\w+) \| (\d+) \|", ln)
        if m:
            q = int(m.group(4))
            if "PIN-6x11" in m.group(2):
                q = 24          # 20 + 4 spares (PRINT_LIST note)
            qty[m.group(2)] = (m.group(1).strip(), m.group(3), q)
    out = []
    for p in sorted(glob.glob(os.path.join(KIT, "print", "**", "*.stl"), recursive=True)):
        rel = os.path.relpath(p, os.path.join(KIT, "print")).replace("\\", "/")
        g, mat, q = qty.get(rel, ("?", "PETG" if not rel.startswith("jigs") else "PLA", 1))
        v, a, box = stl_stats(p)
        out.append(dict(file=rel, group=g, material=mat, qty=q, vol_mm3=v, area_mm2=a, box_mm=box,
                        ground_only="P15_funnel" in rel))
    return out


def bodies():
    B = json.load(open(os.path.join(MODEL, "check", "bodies.json")))
    agg = {}
    for b in B:
        top = b["path"].split("/")[0]
        if "Jigs" in b["path"]:
            top = "Jigs"
        k = (top, b["material"])
        agg[k] = agg.get(k, 0) + 1
    return [dict(assembly=k[0], material=k[1], bodies=v) for k, v in sorted(agg.items())]


def strips():
    rows = list(csv.DictReader(open(os.path.join(KIT, "materials.csv"), encoding="utf-8")))
    return rows


def guide():
    secs = []
    cur = None
    for ln in open(os.path.join(KIT, "BUILD_GUIDE.md"), encoding="utf-8"):
        m = re.match(r"## (\d+)\. (.+)", ln)
        if m:
            cur = dict(n=int(m.group(1)), title=m.group(2).strip(), steps=0, overnight=False)
            secs.append(cur); continue
        if cur and re.match(r"\s*\d+\. \[ \]", ln):
            cur["steps"] += 1
            if re.search(r"overnight|cure|dry", ln, re.I):
                cur["overnight"] = True
    return secs


def prices():
    p = os.path.join(REPO, "abstract", "research", "components_robu.csv")
    if not os.path.exists(p):
        return None
    out = []
    for r in csv.DictReader(open(p, encoding="utf-8")):
        s = (r["price_inr"] or "").strip()
        m = re.match(r"([\d.]+)", s)
        out.append(dict(category=r["category"], item=r["item"], product=r["product"], url=r["url"],
                        price=float(m.group(1)) if m else None, price_est=("est" in s) or not m,
                        qty=int(float(r["qty"] or 0)), stock=r["stock"], notes=r["notes"]))
    return out


if __name__ == "__main__":
    d = dict(generated_by="analysis/manufacturing/parse_kit.py", sheets=sheets(), prints=prints(), bodies=bodies(),
             materials=strips(), guide=guide(), prices=prices())
    json.dump(d, open(os.path.join(HERE, "kit_data.json"), "w"), indent=1)
    s = d["sheets"]
    print("sheets %d, parts %d, cut %.1f m, engrave %.1f m, missing loops %s" % (
        len(s), sum(x["parts"] for x in s), sum(x["cut_mm"] for x in s) / 1000, sum(x["engrave_mm"] for x in s) / 1000,
        sum((x["missing_loops"] for x in s), [])))
    print("prints %d files; guide sections %d, steps %d; prices %s" % (len(d["prints"]), len(d["guide"]),
          sum(g["steps"] for g in d["guide"]), None if d["prices"] is None else len(d["prices"])))
