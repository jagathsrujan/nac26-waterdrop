// Probe: connect to SOLIDWORKS Flow Simulation through its API and list the projects of a part.
using System;
using System.IO;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;

public static class SwCfdProbe
{
    public static string Run(string part)
    {
        var o = new System.Text.StringBuilder();
        try { Body(part, o); } catch (Exception e) { o.AppendLine("EXC " + e.ToString()); }
        return o.ToString();
    }

    static void Body(string part, System.Text.StringBuilder o)
    {
        var sw = (SldWorks)Marshal.GetActiveObject("SldWorks.Application");
        int err = 0, warn = 0;
        var md = (ModelDoc2)sw.OpenDoc6(part, 1, 1, "", ref err, ref warn);
        o.AppendLine("open err " + err + " warn " + warn + " doc " + (md != null));
        object fwo = sw.GetAddInObject("FloWorks.App");
        if (fwo == null)
        {
            bool ok = sw.LoadAddIn(@"C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS Flow Simulation\binCFW\FW03.dll") == 0;
            o.AppendLine("LoadAddIn " + ok);
            fwo = sw.GetAddInObject("FloWorks.App");
        }
        o.AppendLine("addin " + (fwo != null));
        var fapp = (FloWorksInterop.IApp)fwo;
        object ngp = fapp.GetNGPInterface();
        o.AppendLine("ngp " + (ngp != null));
        var api = fapp.GetAPI();
        o.AppendLine("oldapi " + (api != null));
        if (api != null) {
            var ad = api.IActiveDoc;
            o.AppendLine("old activedoc " + (ad != null ? ad.ShortDocName : "null"));
            if (ad != null && ad.IActiveProject != null) o.AppendLine("old active project " + ad.IActiveProject.ProjectName + " type " + ad.IActiveProject.ProblemType);
        }
        if (ngp == null) return;
        var app = (EFDApiInterop.IApplication)ngp;
        o.AppendLine("version " + app.GetVersion() + " templates " + app.GetProjectsTemplatesDir());
        var doc = app.GetActiveDoc();
        o.AppendLine("doc " + (doc != null ? doc.GetTitle() : "null"));
        if (doc != null)
        {
            var projs = doc.GetProjects1() as object[];
            if (projs != null)
                foreach (var p in projs)
                {
                    var pr = (EFDApiInterop.IProject)p;
                    var gs = pr.GetGeneralSettings();
                    o.AppendLine("project " + pr.GetName() + " type " + gs.GetProblemType() + " dir " + pr.GetProblemNames().GetProjectDir());
                }
        }
    }
}
