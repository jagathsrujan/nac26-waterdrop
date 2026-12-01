// Probe 3: copy the wing project, add a surface force goal on all faces through the FloWorks API, list the features.
using System;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;
using FloWorksInterop;

public static class SwCfdProbe3
{
    public static string Run(string part)
    {
        var o = new System.Text.StringBuilder();
        try { Body(part, o); } catch (Exception e) { o.AppendLine("EXC " + e.ToString()); }
        return o.ToString();
    }

    static void ListFeatures(IProjectApiHandler pr, System.Text.StringBuilder o)
    {
        var feats = pr.EnumFeatures() as Array;
        o.AppendLine("  features: " + (feats == null ? "null" : feats.Length.ToString()));
        if (feats != null)
            foreach (var f in feats)
            {
                var fa = f as IFeatureAPI;
                if (fa != null) o.AppendLine("   - " + fa.Name_ + " type " + fa.Type_);
                else o.AppendLine("   - " + Microsoft.VisualBasic.Information.TypeName(f));
            }
    }

    static void Body(string part, System.Text.StringBuilder o)
    {
        var sw = (SldWorks)Marshal.GetActiveObject("SldWorks.Application");
        int err = 0, warn = 0;
        var md = (ModelDoc2)sw.OpenDoc6(part, 1, 1, "", ref err, ref warn);
        var fw = (IApp)sw.GetAddInObject("FloWorks.App");
        if (fw == null) { sw.LoadAddIn(@"C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS Flow Simulation\binCFW\FW03.dll"); fw = (IApp)sw.GetAddInObject("FloWorks.App"); }
        var api = fw.GetAPI();
        var doc = api.IActiveDoc;
        var src = doc.IActiveProject;
        o.AppendLine("source " + src.ProjectName);
        ListFeatures(src, o);
        var projs = doc.Projects as Array;
        o.AppendLine("projects " + (projs == null ? 0 : projs.Length));
        // template copy of the source project, then add it under a new name
        var t = doc.CreateTemplateProject(src);
        o.AppendLine("template " + (t != null) + " name " + (t != null ? t.ProjectName : ""));
        string cfg = md.ConfigurationManager.ActiveConfiguration.Name;
        doc.AddProject(t, "probe3", cfg, true);
        var pr = doc.IActiveProject;
        o.AppendLine("active now " + pr.ProjectName);
        // select all faces of every solid body
        md.ClearSelection2(true);
        var bodies = ((PartDoc)md).GetBodies2((int)swBodyType_e.swSolidBody, true) as object[];
        int nf = 0;
        var sm = (SelectionMgr)md.SelectionManager;
        var sd = sm.CreateSelectData();
        foreach (Body2 b in bodies)
            foreach (Face2 f in (object[])b.GetFaces())
            {
                if (((Entity)f).Select4(true, sd)) nf++;
            }
        o.AppendLine("faces selected " + nf + " of bodies " + bodies.Length);
        var sg = pr.CreateTemplateSG();
        o.AppendLine("SG " + (sg != null) + " goaltype " + sg.GoalType + " calc " + sg.CalculateValue);
        int nref = -1;
        for (int k = 0; k < 4 && nref <= 0; k++)
        {
            try { nref = pr.UpdateFeatureTopolReferenciesFromSelection(k, (IFeatureAPI)sg); o.AppendLine("UpdateRefs(" + k + ") -> " + nref); }
            catch (Exception e) { o.AppendLine("UpdateRefs(" + k + ") EXC " + e.Message); }
        }
        sg.GoalType = 9;          // efdXForceGoal in EFDApi numbering; checked below
        sg.Name_ = "SG Force X";
        bool changed = false;
        try { sg.ApplyUIChanges(pr, out changed, true); o.AppendLine("apply ok changed " + changed); }
        catch (Exception e) { o.AppendLine("apply EXC " + e.Message); }
        var refs = sg.GetReferencesNames() as Array;
        o.AppendLine("refs " + (refs == null ? 0 : refs.Length));
        ListFeatures(pr, o);
        md.ClearSelection2(true);
    }
}
