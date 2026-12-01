"""Detailed-analysis webpage for GitHub Pages: docs/analysis/index.html (+ img/).

    python abstract/make_webpage.py

One static page that the abstract links to. It renders, in order, the key numbers and every analysis README of the
repository (aero, performance, CFD, structure, release, CG, manufacturing, components, references) and shows every
figure of each analysis folder, so a judge can check any number in the abstract against its calculation.
Plain Python + the `markdown` package; no JavaScript.
"""
import glob
import html
import json
import os
import shutil

import markdown

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
OUT = os.path.join(REPO, "docs", "analysis")
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
GH = "https://github.com/jagathsrujan/nac26-waterdrop/blob/abstract-v1/"     # source links (repo planned)

SECTIONS = [
    ("key", "Key numbers", "KEY_NUMBERS.md", []),
    ("rules", "Rules checklist and requirements", "RULES.md", []),
    ("decisions", "Design decisions", "history/DECISIONS.md", []),
    ("airfoil", "Airfoil selection", "analysis/aero/airfoil_decision.md", ["analysis/aero/fig/airfoil_*.png"]),
    ("aero", "Aerodynamics and stability (AVL)", None, ["analysis/aero/fig/*.png"]),
    ("perf", "Performance, propulsion, launch, mission, V-n (MATLAB)", "analysis/performance/README.md",
     ["analysis/performance/fig/*.png"]),
    ("cfd", "CFD (SOLIDWORKS Flow Simulation, API-driven)", None, ["analysis/aero/cfd/fig/*.png"]),
    ("fea", "Structure (SOLIDWORKS Simulation)", "analysis/structure/margins.md",
     ["analysis/structure/cases/*_Stress1.png", "analysis/structure/cases/*_Displacement1.png"]),
    ("release", "Reservoir, release and leakage", "analysis/release/README.md", ["analysis/release/fig/*.png"]),
    ("cg", "Weight and balance, CG management", "analysis/cg/README.md", ["analysis/cg/fig/*.png"]),
    ("mfg", "Manufacturing, build plan and cost", "analysis/manufacturing/README.md",
     ["analysis/manufacturing/fig/*.png", "aircraft/model/img/*.png"]),
    ("components", "Components (Robu.in placeholders) and budget", "abstract/research/COMPONENTS_ROBU.md", []),
    ("refs", "References", "analysis/optimisation/references.md", []),
]


def md_to_html(path):
    txt = open(os.path.join(REPO, path), encoding="utf-8").read()
    return markdown.markdown(txt, extensions=["tables", "fenced_code"])


def cfd_block():
    p = os.path.join(REPO, "analysis", "aero", "cfd", "results", "summary.json")
    if not os.path.exists(p):
        return ""
    c = json.load(open(p))
    rows = [("Case", c["case"]), ("Lift / drag force (N)", "%.3f / %.3f" % (c["Fy_N"], c["Fx_N"])),
            ("CL: CFD / AVL (same panel)", "%.3f / %.3f (%+.1f %%)" % (c["CL_cfd"], c["CL_avl"], c["CL_diff_pct"])),
            ("CD: CFD / AVL induced + XFOIL profile", "%.4f / %.4f" % (c["CD_cfd"], c["CD_avl_plus_profile"] or c["CDi_avl"])),
            ("Iterations (goals converged)", str(c["iterations"]))]
    t = "".join("<tr><th>%s</th><td>%s</td></tr>" % (html.escape(a), html.escape(b)) for a, b in rows)
    return ("<p>Flow Simulation 2026 was scripted through its API (<code>analysis/aero/cfd/SwCfd.cs</code>, "
            "<code>run_cfd.ps1</code>): project clone, flow conditions, surface force goals, solve and goal read-back. "
            "The API cannot set a symmetry plane, so the check case is an isolated wing panel with both ends free, "
            "compared with AVL for exactly that panel.</p><table>%s</table>" % t)


def aero_block():
    s = json.load(open(os.path.join(REPO, "analysis", "aero", "stability.json")))
    out = []
    for case in ("loaded", "empty"):
        c = s["cases"][case]
        m = c["modes"]
        out.append("<tr><th>%s (%.0f m/s)</th><td>SM %.1f %%</td><td>short period ζ %.2f</td><td>phugoid ζ %.3f, T %.1f s</td>"
                   "<td>Dutch roll ζ %.2f</td><td>roll τ %.3f s</td><td>spiral t2 %.1f s</td></tr>" % (
                       case, c["V"], c["static_margin_pct"], m["short_period"]["zeta"], m["phugoid"]["zeta"],
                       m["phugoid"]["period_s"], m["dutch_roll"]["zeta"], m["roll"]["tau_s"], m["spiral"]["t_double_s"]))
    d = s["cases"]["loaded"]["derivatives"]
    der = ", ".join("%s %.3f" % (k, d[k]) for k in ("CLa", "Cma", "CYb", "Clb", "Cnb", "Clp", "Cmq", "Cnr") if k in d)
    return "<table>%s</table><p>Loaded-cruise derivatives (per rad): %s.</p>" % ("".join(out), html.escape(der))


body, nav, n = [], [], 0
for key, title, src, globs in SECTIONS:
    nav.append('<a href="#%s">%s</a>' % (key, html.escape(title)))
    body.append('<section id="%s"><h2>%s</h2>' % (key, html.escape(title)))
    if src:
        body.append('<p class="src">Source: <a href="%s%s"><code>%s</code></a></p>' % (GH, src, src))
        body.append('<div class="md">%s</div>' % md_to_html(src))
    if key == "cfd":
        body.append(cfd_block())
    if key == "aero":
        body.append(aero_block())
    files = []
    for g in globs:
        files += sorted(glob.glob(os.path.join(REPO, g)))
    seen = set()
    grid = []
    for f in files:
        b = os.path.basename(f)
        if b in seen or "Quality" in b:
            continue
        seen.add(b)
        dst = key + "_" + b
        shutil.copyfile(f, os.path.join(IMG, dst))
        n += 1
        rel = os.path.relpath(f, REPO).replace("\\", "/")
        grid.append('<figure><a href="img/%s"><img loading="lazy" src="img/%s"></a><figcaption>%s</figcaption></figure>'
                    % (dst, dst, html.escape(rel)))
    if grid:
        body.append('<div class="grid">%s</div>' % "".join(grid))
    body.append("</section>")

page = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Rev B water-drop aircraft — detailed analysis (NAC 2026-27)</title>
<style>
:root{--ink:#0b0b0b;--ink2:#52514e;--line:#d9dde4;--acc:#2a78d6;--bg:#fcfcfb}
body{margin:0;font:15px/1.55 system-ui,-apple-system,Segoe UI,Calibri,Arial,sans-serif;color:var(--ink);background:var(--bg)}
header{padding:28px 6vw 18px;border-bottom:1px solid var(--line);background:#fff}
header h1{margin:0 0 6px;font-size:26px} header p{margin:0;color:var(--ink2);max-width:70ch}
nav{position:sticky;top:0;z-index:2;background:#fff;border-bottom:1px solid var(--line);padding:8px 6vw;display:flex;flex-wrap:wrap;gap:6px 14px;font-size:13px}
nav a{color:var(--acc);text-decoration:none} main{padding:8px 6vw 60px;max-width:1300px}
section{margin:30px 0;padding-top:6px} h2{font-size:21px;border-bottom:2px solid var(--acc);padding-bottom:4px}
.src{font-size:13px;color:var(--ink2)} .md{max-width:100ch;overflow-x:auto}
table{border-collapse:collapse;margin:10px 0;font-size:13px} th,td{border:1px solid var(--line);padding:3px 7px;text-align:left;vertical-align:top}
th{background:#eef3fb} code{font-size:12.5px}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:14px;margin-top:14px}
figure{margin:0;background:#fff;border:1px solid var(--line);border-radius:6px;padding:8px}
figure img{width:100%;height:auto;display:block} figcaption{font-size:12px;color:var(--ink2);margin-top:4px;word-break:break-all}
footer{padding:20px 6vw;color:var(--ink2);font-size:13px;border-top:1px solid var(--line)}
</style></head><body>
<header><h1>Rev B water-drop aircraft — detailed analysis</h1>
<p>Boeing National Aeromodelling Competition 2026-27, zonal round (IIT Madras zone), Aerial Firefighting Challenge.
This page holds the full data behind the 15-page design abstract: every number, table and figure, generated from the
same CAD parameter files and analysis scripts. Masses are design estimates until the parts are weighed.</p></header>
<nav>@@NAV@@</nav><main>@@BODY@@</main>
<footer>Generated by <code>abstract/make_webpage.py</code> from branch <code>abstract-v1</code>. @@N@@ figures.</footer>
</body></html>""".replace("@@NAV@@", "".join(nav)).replace("@@BODY@@", "".join(body)).replace("@@N@@", str(n))
open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write(page)
print("wrote docs/analysis/index.html with %d figures" % n)
