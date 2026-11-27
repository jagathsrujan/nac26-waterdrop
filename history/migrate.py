"""Copy the kept files of the old water-drop-rc-wing repo (tag archive/pre-migration-2026-11-27) into the new layout.

    python migrate.py <extracted tag dir> <new repo dir>

Every file of the tag must match a KEEP rule (copied, path rewritten) or a DROP rule (left in the archive, reason
recorded); an unsorted file stops the run. Path strings in copied text files are rewritten old -> new with the same
rules. Writes history/MIGRATION_MANIFEST.md in the new repo."""
import collections
import os
import re
import shutil
import sys

SRC, DST = sys.argv[1], sys.argv[2]
TAG = "archive/pre-migration-2026-11-27"
OLD_URL = "https://github.com/jagathsrujan/water-drop-rc-wing/tree/" + TAG

# (old path or folder prefix, new path) -- most specific first
KEEP = [
    # the rev B model (single source of truth)
    ("design/cad_fusion_revB/", "aircraft/model/"),
    # the old FreeCAD parameter modules the model still imports (traced: wing_params, fus_params, bal_params, res_params, dxf_io)
    ("design/cad/scripts/wing_params.py", "aircraft/lib/wing_params.py"),
    ("design/cad/scripts/dxf_io.py", "aircraft/lib/dxf_io.py"),
    ("design/cad_fuselage/scripts/fus_params.py", "aircraft/lib/fus_params.py"),
    ("design/cad_fuselage_balsa/scripts/bal_params.py", "aircraft/lib/bal_params.py"),
    ("design/cad_reservoir/scripts/res_params.py", "aircraft/lib/res_params.py"),
    ("design/cad_reservoir/result_stageA.json", "aircraft/lib/data/result_stageA.json"),
    # printed parts the build kit still ships (reservoir rev A.2, wing band rub plates)
    ("design/cad_reservoir/stl/print_orientation.txt", "aircraft/print_extra/reservoir/print_orientation.txt"),
    ("design/cad_reservoir/stl/P12", None),                      # laser saddles replaced them (bom.py skips P12)
    ("design/cad_reservoir/stl/", "aircraft/print_extra/reservoir/"),
    ("design/cad/stl/RubPlate_LE.stl", "aircraft/print_extra/wing/RubPlate_LE.stl"),
    ("design/cad/stl/RubPlate_TE.stl", "aircraft/print_extra/wing/RubPlate_TE.stl"),
    ("design/FIXED_MASSES.md", "aircraft/FIXED_MASSES.md"),
    ("bom/BOM_Electronics_Robu.md", "aircraft/BOM_Electronics.md"),
    # to be condensed in M3 (copied now so references keep working)
    ("design/DESIGN_BRIEF.md", "aircraft/REQUIREMENTS.md"),
    ("design/DECISIONS.md", "history/DECISIONS.md"),
    # analysis
    ("design/simulation/P4_tool_choice.md", "analysis/TOOLS.md"),
    ("design/simulation/aero/", "analysis/aero/"),
    ("design/simulation/structure/", "analysis/structure/"),
    ("design/simulation/p4/", "analysis/tool_benchmark/"),
    ("design/optimisation/", "analysis/optimisation/"),
    ("design/aero/", "analysis/airfoil/"),
    ("design/calc/", "analysis/sizing/"),
    # tools, build kit, website parts that are rev B
    ("tools/build_kit/", "tools/build_kit/"),
    ("tools/fusion_bridge/", "tools/fusion_bridge/"),
    ("build-kit/", "build-kit/"),
    ("docs/build-game/", "docs/build-game/"),
    ("docs/bom/", "docs/bom/"),
    ("docs/downloads/", "docs/downloads/"),
    ("docs/.nojekyll", "docs/.nojekyll"),
    # rewritten in M3
    ("README.md", "README.md"),
    ("ASK_AN_AGENT.md", "ASK_AN_AGENT.md"),
    ("CLAUDE.md", "CLAUDE.md"),
    ("NEW_WORKSPACE_PLAN.md", "history/NEW_WORKSPACE_PLAN.md"),
]

DROP = [
    ("design/cad_reservoir/stl/P12", "P12 saddles replaced by the laser saddles S1a..S2d"),
    ("design/cad/", "wing rev A FreeCAD model; the rev B wing is in aircraft/model (wing_params, dxf_io and the rub plates kept)"),
    ("design/cad_revB/", "foam-block wing, studied and not adopted"),
    ("design/cad_fuselage/", "printed pod rev A, superseded (fus_params kept)"),
    ("design/cad_fuselage_balsa/", "FreeCAD balsa pod rev B, replaced by the Fusion model (bal_params kept)"),
    ("design/cad_reservoir/", "FreeCAD reservoir model; reservoir parts are in the Fusion model (res_params, stage A result, STL kept)"),
    ("design/logs/", "engineering notebooks; condensed into history/DESIGN_HISTORY.md (M3)"),
    ("design/studies/", "superseded studies; condensed into history/DESIGN_HISTORY.md (M3)"),
    ("design/0", "stage plans 01-04; condensed into history/DESIGN_HISTORY.md (M3)"),
    ("design/WING_DESIGNS.md", "wing options study; condensed into history/DESIGN_HISTORY.md (M3)"),
    ("design/OPTIMIZATION_PLAN.md", "P1-P7 plan; P1-P6 done, P7 becomes abstract/ (M3)"),
    ("design/video/", "rev A wing build video scripts"),
    ("design/weather_scripts/", "weather download scripts; design inputs kept as numbers in the history (M3)"),
    ("bom/", "rev A wing shopping lists; replaced by the generated build-kit BOM"),
    ("docs/REPORT.md", "rev A wing report"),
    ("docs/img/", "rev A wing website pictures"),
    ("docs/media/", "rev A wing build video (45 MB)"),
    ("docs/index.html", "rev A wing web page; a new landing page is written in M3"),
    ("docs/style.css", "style of the rev A wing web page"),
    ("tools/build_site.py", "generator of the rev A wing web page"),
    ("tools/bom_data.py", "rev A wing BOM data for the old web page"),
    ("tools/site_style.css", "style of the rev A wing web page"),
    (".gitignore", "replaced by a new .gitignore"),
]

TEXT = {".py", ".md", ".ps1", ".cs", ".m", ".json", ".txt", ".csv", ".html", ".js", ".manifest", ".css"}
# path strings rewritten inside text files (forward and back slashes)
REWRITE = sorted([(o.rstrip("/"), n.rstrip("/")) for o, n in KEEP if n and o != n], key=lambda r: -len(r[0]))
ABS_OLD = [r"C:\\Projects\\water-drop-rc-wing\\.claude\\worktrees\\optimisation-490645",
           r"C:\Projects\water-drop-rc-wing\.claude\worktrees\optimisation-490645",
           "C:/Projects/water-drop-rc-wing/.claude/worktrees/optimisation-490645",
           r"C:\\Projects\\water-drop-rc-wing", r"C:\Projects\water-drop-rc-wing", "C:/Projects/water-drop-rc-wing"]


def rule(path, rules):
    for r in rules:
        if path == r[0] or (r[0].endswith("/") and path.startswith(r[0])) or (not r[0].endswith("/") and path.startswith(r[0]) and "/" not in path[len(r[0]):] and not os.path.splitext(r[0])[1]):
            return r
    return None


def rewrite(text):
    for o, n in REWRITE:
        for a, b in ((o, n), (o.replace("/", "\\\\"), n.replace("/", "\\\\")), (o.replace("/", "\\"), n.replace("/", "\\"))):
            text = re.sub(r"(?<![\w.-])" + re.escape(a) + r"(?![\w-])", lambda m: b, text)
    dst_fwd = DST.replace("\\", "/")
    for a in ABS_OLD:
        sep = "\\\\" if "\\\\" in a else ("\\" if "\\" in a else "/")
        text = text.replace(a, dst_fwd.replace("/", sep))
    return text


files = []
for root, _, fs in os.walk(SRC):
    for f in fs:
        files.append(os.path.relpath(os.path.join(root, f), SRC).replace("\\", "/"))
files.sort()

copied, dropped, unsorted = [], collections.defaultdict(list), []
for p in files:
    k = rule(p, KEEP)
    if k and k[1] is None:
        k = None
    if k:
        new = k[1] + p[len(k[0]):] if k[0].endswith("/") else k[1]
        copied.append((p, new))
        continue
    d = rule(p, DROP)
    if d:
        dropped[d[1]].append(p)
    else:
        unsorted.append(p)
if unsorted:
    sys.exit("UNSORTED files (add a KEEP or DROP rule):\n  " + "\n  ".join(unsorted))

for old, new in copied:
    s, t = os.path.join(SRC, old), os.path.join(DST, new)
    os.makedirs(os.path.dirname(t), exist_ok=True)
    if os.path.splitext(old)[1].lower() in TEXT:
        raw = open(s, "rb").read()
        try:
            txt = raw.decode("utf-8")
        except UnicodeDecodeError:
            shutil.copy2(s, t)
            continue
        out = rewrite(txt)
        open(t, "wb").write(out.encode("utf-8"))
    else:
        shutil.copy2(s, t)


def size(paths, base):
    return sum(os.path.getsize(os.path.join(base, p)) for p in paths)


lines = ["# Migration manifest", "",
         "Made by `history/migrate.py` from the old repository at tag [`%s`](%s) (commit bad9418)." % (TAG, OLD_URL),
         "Everything not copied is still there, at that tag.", "",
         "## Copied (%d files, %.1f MB)" % (len(copied), size([c[0] for c in copied], SRC) / 1e6), "",
         "| Old path | New path | Files |", "|---|---|---|"]
groups = collections.OrderedDict()
for old, new in copied:
    k = rule(old, KEEP)
    groups.setdefault((k[0], k[1]), 0)
    groups[(k[0], k[1])] += 1
for (o, n), c in groups.items():
    lines.append("| `%s` | `%s` | %d |" % (o, n, c))
nd = sum(len(v) for v in dropped.values())
lines += ["", "## Left in the archive (%d files, %.1f MB)" % (nd, sum(size(v, SRC) for v in dropped.values()) / 1e6), "",
          "| Reason | Files | MB | Examples |", "|---|---|---|---|"]
for reason, ps in dropped.items():
    lines.append("| %s | %d | %.1f | %s |" % (reason, len(ps), size(ps, SRC) / 1e6, ", ".join("`%s`" % x for x in ps[:2])))
lines += ["", "Also not carried over (never committed): SOLIDWORKS solver scratch (`*.CWR`, `*.gsz`, ...), `__pycache__`,"
          " Fluent logs, the user's uncommitted edit of `design/cad_fuselage_balsa/Fuselage_revB_balsa.FCStd`.", ""]
os.makedirs(os.path.join(DST, "history"), exist_ok=True)
open(os.path.join(DST, "history", "MIGRATION_MANIFEST.md"), "w", encoding="utf-8").write("\n".join(lines))
print("copied %d, dropped %d, manifest written" % (len(copied), nd))
