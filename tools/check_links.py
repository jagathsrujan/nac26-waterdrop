"""Find references to files that do not exist: markdown links, and repository paths in back-ticks or in code comments.

    python tools/check_links.py          exit 1 if anything is broken

Checks .md, .py, .ps1, .cs, .m files (not generated data). A path counts when it starts with a top-level folder of
this repository (or the old layout's `design/`, `bom/`), or is a relative markdown link. Links to http(s) are skipped."""
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOP = ("aircraft/", "analysis/", "build-kit/", "docs/", "history/", "tools/", "abstract/", "design/", "bom/")
SKIP_DIRS = {".git", "__pycache__", "build-game", "laser", "print"}
SKIP_FILES = {"tools/check_links.py", "history/migrate.py", "history/MIGRATION_MANIFEST.md", "history/NEW_WORKSPACE_PLAN.md"}
EXT = (".md", ".py", ".ps1", ".cs", ".m")
MD_LINK = re.compile(r"\]\(([^)\s]+)\)")
PATHISH = re.compile(r"(?<![\w./-])((?:%s)[\w./*<>-]*)" % "|".join(re.escape(t) for t in TOP))


def exists(base_dir, target):
    t = target.split("#")[0].rstrip(".,;:")
    if not t or "*" in t or "<" in t:
        return True
    for root in (base_dir, REPO):
        if os.path.exists(os.path.normpath(os.path.join(root, t))):
            return True
    return False


bad = []
for root, dirs, files in os.walk(REPO):
    dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
    for f in files:
        if not f.endswith(EXT):
            continue
        p = os.path.join(root, f)
        rel = os.path.relpath(p, REPO).replace("\\", "/")
        if rel in SKIP_FILES:
            continue
        for n, line in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
            refs = []
            if f.endswith(".md"):
                refs += [m for m in MD_LINK.findall(line) if not m.startswith(("http:", "https:", "mailto:"))]
            refs += PATHISH.findall(line)
            if "archive" in line:          # old-layout paths in the archived repository
                refs = [r for r in refs if not r.startswith(("design/", "bom/"))]
            for r in refs:
                if not exists(root, r):
                    bad.append((rel, n, r))
for rel, n, r in bad:
    print("%s:%d  %s" % (rel, n, r))
print("%d broken reference(s)" % len(bad))
sys.exit(1 if bad else 0)
