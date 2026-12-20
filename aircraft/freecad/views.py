"""Render native CAD views with the bundled FreeCAD Python in an isolated process."""
import FreeCAD as App
import FreeCADGui as Gui
import os
from pathlib import Path
import sys

base=Path(__file__).resolve().parent
folder=base/'views'
folder.mkdir(exist_ok=True)
Gui.showMainWindow()
Gui.getMainWindow().hide()
def views(name):
    doc=App.openDocument(str(base/'out'/(name+'.FCStd')))
    v=Gui.getDocument(doc.Name).activeView()
    v.setAxisCross(False)
    def shoot(key,orientation):
        v.setCameraOrientation(orientation)
        v.fitAll()
        Gui.updateGui()
        v.saveImage(str(folder/(name+'_'+key+'.png')),1920,1280,'White')
    def look(direction,up=(0,0,1)):
        return App.Rotation(App.Vector(),App.Vector(*up),App.Vector(*direction),'ZYX')
    shoot('iso',look((-1,-1,.72)))
    shoot('side',look((0,-1,0)))
    shoot('top',look((0,0,1),(0,1,0)))
    shoot('front',look((-1,0,0)))
    for o in doc.Objects:
        if not hasattr(o,'PartID'): continue
        if name=='Aircraft':
            o.Visibility=o.Subsystem in ('Reservoir','Water') or o.PartID.startswith(('FS-','B1-','B2-','RELEASE','SD-','FLOOR','PAD-'))
        elif name=='Airframe':
            o.Visibility=o.PartID.startswith(('RO-','RI-','FS-','B1-','B2-','RELEASE','SD-','FLOOR','PAD-','SERVO-MOUNT','TRAY','BATTERY','ESC'))
        else:
            o.Visibility=o.PartID.startswith(('P2-','P3-','P4-','P5-','P6-','P7-','P8-','P9-','P10-','P14-','LINK'))
    shoot('detail',look((-.55,-1,-.76)))
    App.closeDocument(doc.Name)
for name in sys.argv[1:]:
    views(name)
os._exit(0)
