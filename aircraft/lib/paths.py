"""Folders of the repository, in one place. Every script puts aircraft/lib on sys.path and then calls setup().

    import paths; paths.setup()      # adds aircraft/lib and aircraft/model/scripts to sys.path
"""
import os
import sys

LIB = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(LIB))
AIRCRAFT = os.path.join(REPO, "aircraft")
MODEL = os.path.join(AIRCRAFT, "model")                  # the rev B Fusion model
SCRIPTS = os.path.join(MODEL, "scripts")                 # its part data
LIB_DATA = os.path.join(LIB, "data")
PRINT_EXTRA = os.path.join(AIRCRAFT, "print_extra")      # printed parts kept from the FreeCAD models
ANALYSIS = os.path.join(REPO, "analysis")
AIRFOIL_DAT = os.path.join(ANALYSIS, "airfoil", "airfoil_coords", "sd7062.dat")
TOOLS = os.path.join(REPO, "tools")
BUILD_KIT_TOOLS = os.path.join(TOOLS, "build_kit")


def setup(*extra):
    """Put aircraft/lib, aircraft/model/scripts and any extra folders first on sys.path (once each)."""
    for p in (*extra, SCRIPTS, LIB):
        if p in sys.path:
            sys.path.remove(p)
        sys.path.insert(0, p)
