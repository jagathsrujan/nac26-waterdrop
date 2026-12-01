// Probe 2: inspect a Flow Simulation project through the FloWorks API (ambient parameters, features, domain).
using System;
using System.Runtime.InteropServices;
using SolidWorks.Interop.sldworks;
using FloWorksInterop;

public static class SwCfdProbe2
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
        sw.OpenDoc6(part, 1, 1, "", ref err, ref warn);
        var api = ((IApp)sw.GetAddInObject("FloWorks.App")).GetAPI();
        var doc = api.IActiveDoc;
        var pr = doc.IActiveProject;
        o.AppendLine("project " + pr.ProjectName + " type " + pr.ProblemType + " uuid " + pr.ProjectUUID);
        o.AppendLine(string.Format("domain X {0}..{1} Y {2}..{3} Z {4}..{5}", pr.ComputationalDomainXmin, pr.ComputationalDomainXmax,
            pr.ComputationalDomainYmin, pr.ComputationalDomainYmax, pr.ComputationalDomainZmin, pr.ComputationalDomainZmax));
        var amb = pr.AmbientParameters;
        object arr;
        amb.GetOrderParametersArray(out arr);
        var ids = arr as Array;
        if (ids != null)
            foreach (var id in ids)
            {
                try
                {
                    var p = amb.GetParameter(Convert.ToInt32(id), "");
                    o.AppendLine("  ambient param " + id + " = " + p.value + " unit " + p.UnitID + " type " + p.Type);
                }
                catch (Exception e) { o.AppendLine("  ambient param " + id + " EXC " + e.Message); }
            }
        var feats = pr.EnumFeatures() as Array;
        if (feats != null)
            foreach (var f in feats)
            {
                var fa = f as IFeatureAPI;
                o.AppendLine("  feature " + (fa != null ? fa.Name_ + " type " + fa.Type_ : f.GetType().Name));
            }
        var gm = pr.GlobalMeshSettings;
        gm.GetOrderParametersArray(out arr);
        ids = arr as Array;
        if (ids != null)
            foreach (var id in ids)
            {
                try { var p = gm.GetParameter(Convert.ToInt32(id), ""); o.AppendLine("  mesh param " + id + " = " + p.value); }
                catch (Exception e) { o.AppendLine("  mesh param " + id + " EXC " + e.Message); }
            }
        var names = pr.GetFWProblemNames();
        o.AppendLine("names " + names.GetType().Name);
        object conv = pr.GetConvergenceOptions();
        o.AppendLine("conv " + (conv == null ? "null" : conv.GetType().Name));
    }
}
