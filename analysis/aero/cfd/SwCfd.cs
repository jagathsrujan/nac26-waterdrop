// CFD runner: SOLIDWORKS Flow Simulation through the FloWorks API (no GUI steps).
//   powershell -File run_cfd.ps1 <case.json>   (SOLIDWORKS open)
// Case JSON (written by cfd_cases.py):
//   source      part that already holds an External / Air Flow Simulation project (made once in the wizard)
//   target      part to write: a copy of source with the half model mirrored about the centre plane (Front Plane, Z = 0)
//   insert      optional part whose bodies replace the source bodies (the aircraft outer shape)
//   p_pa, t_k   ambient pressure and temperature; v_mps flow speed; alphas_deg list (flow turned in the X-Y plane)
//   domain_m    [xmin, xmax, ymin, ymax, zmin, zmax]
//   slices      [{name, axis: "z"|"x", at, u0, u1, nu, v0, v1, nv}]  (m; z-slice: u = X, v = Y; x-slice: u = Z, v = Y)
//   cp_lines    {z: [..], offset_m, loop_mm: [[x, y], ..]}  surface points (airfoil loop in SOLIDWORKS X-Y, mm)
//   out         folder for <case>_a<alpha>.json
// Frame: SOLIDWORKS X = aircraft X + x0 (flow along +X), Y = up, Z = span. Goals are surface goals on every face:
// force X, force Y, torque Z about the SOLIDWORKS origin (old FloWorks API goal codes = EFDApi codes - 1).
using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text;
using System.Web.Script.Serialization;
using SolidWorks.Interop.sldworks;
using SolidWorks.Interop.swconst;
using FloWorksInterop;

public static class SwCfd
{
    static StringBuilder log = new StringBuilder();
    static void L(string s) { log.AppendLine(DateTime.Now.ToString("HH:mm:ss ") + s); }

    public static string Run(string casePath)
    {
        try { Body(casePath); } catch (Exception e) { L("EXC " + e.ToString()); }
        return log.ToString();
    }

    static double D(object o) { return Convert.ToDouble(o); }

    static void Body(string casePath)
    {
        var js = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
        var C = js.Deserialize<Dictionary<string, object>>(File.ReadAllText(casePath));
        var sw = (SldWorks)Marshal.GetActiveObject("SldWorks.Application");
        string target = (string)C["target"];
        int err = 0, warn = 0;
        ModelDoc2 md;
        if (!File.Exists(target))
        {
            string src = (string)C["source"];
            sw.CloseDoc(Path.GetFileName(src));
            md = (ModelDoc2)sw.OpenDoc6(src, 1, 1, "", ref err, ref warn);
            L("opened source " + src + " err " + err);
            var fm = md.FeatureManager;
            if (C.ContainsKey("insert") && C["insert"] != null)
            {
                // hide the source bodies' features, then bring in the other part's bodies
                foreach (string fn in new[] { "Boss-Extrude1" })
                    if (md.Extension.SelectByID2(fn, "BODYFEATURE", 0, 0, 0, false, 0, null, 0)) md.EditSuppress2();
                var f = ((PartDoc)md).InsertPart3((string)C["insert"], (int)swInsertPartOptions_e.swInsertPartImportSolids, "");
                L("insert part " + (f != null));
            }
            md.ForceRebuild3(false);
            // mirror every solid body about the Front Plane (Z = 0) into one full model
            md.ClearSelection2(true);
            var bodies = ((PartDoc)md).GetBodies2((int)swBodyType_e.swSolidBody, true) as object[];
            md.Extension.SelectByID2("Front Plane", "PLANE", 0, 0, 0, false, 2, null, 0);
            var sm = (SelectionMgr)md.SelectionManager;
            var sd = sm.CreateSelectData(); sd.Mark = 256;
            foreach (Body2 b in bodies) b.Select2(true, sd);
            var mf = fm.InsertMirrorFeature2(true, false, true, false, (int)swFeatureScope_e.swFeatureScope_AllBodies);
            L("mirror " + (mf != null) + " bodies before " + bodies.Length);
            md.ForceRebuild3(false);
            int e2 = 0, w2 = 0;
            md.Extension.SaveAs(target, 0, (int)swSaveAsOptions_e.swSaveAsOptions_Silent, null, ref e2, ref w2);
            L("saved as " + target + " err " + e2);
        }
        else
        {
            sw.CloseDoc(Path.GetFileName(target));
            md = (ModelDoc2)sw.OpenDoc6(target, 1, 1, "", ref err, ref warn);
            L("opened target " + target + " err " + err);
        }
        if (C.ContainsKey("blind_span_m") && C["blind_span_m"] != null)
        {
            var featb = (Feature)((PartDoc)md).FeatureByName("Boss-Extrude1");
            var defb = (ExtrudeFeatureData2)featb.GetDefinition();
            defb.AccessSelections(md, null);
            double wb = D(C["blind_span_m"]);
            if (defb.GetEndCondition(true) != (int)swEndConditions_e.swEndCondBlind || Math.Abs(defb.GetDepth(true) - wb) > 1e-6)
            {
                defb.SetEndCondition(true, (int)swEndConditions_e.swEndCondBlind);
                defb.SetDepth(true, wb);
                bool okb = featb.ModifyDefinition(defb, md, null);
                md.ForceRebuild3(false);
                int e5 = 0, w5 = 0;
                md.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent, ref e5, ref w5);
                L("extrude set blind, depth " + wb + " m: " + okb);
            }
            else defb.ReleaseSelectionAccess();
        }
        if (C.ContainsKey("midplane_span_m") && C["midplane_span_m"] != null)
        {
            // full span in one body: the wing extrude made symmetric about the centre plane (no mirror feature)
            var feat = (Feature)((PartDoc)md).FeatureByName("Boss-Extrude1");
            var def = (ExtrudeFeatureData2)feat.GetDefinition();
            def.AccessSelections(md, null);
            double want = D(C["midplane_span_m"]);
            if (def.GetEndCondition(true) != (int)swEndConditions_e.swEndCondMidPlane || Math.Abs(def.GetDepth(true) - want) > 1e-6)
            {
                def.SetEndCondition(true, (int)swEndConditions_e.swEndCondMidPlane);
                def.SetDepth(true, want);
                bool okm = feat.ModifyDefinition(def, md, null);
                md.ForceRebuild3(false);
                int e4 = 0, w4 = 0;
                md.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent, ref e4, ref w4);
                L("extrude made mid-plane, depth " + want + " m: " + okm);
            }
            else { def.ReleaseSelectionAccess(); L("extrude already mid-plane"); }
        }
        var nb = ((PartDoc)md).GetBodies2((int)swBodyType_e.swSolidBody, true) as object[];
        var bb = (double[])((Body2)nb[0]).GetBodyBox();
        L(string.Format("body box X {0:F3}..{3:F3} Y {1:F3}..{4:F3} Z {2:F3}..{5:F3}", bb[0], bb[1], bb[2], bb[3], bb[4], bb[5]));
        L("solid bodies " + nb.Length);

        var fw = (IApp)sw.GetAddInObject("FloWorks.App");
        if (fw == null)
        {
            sw.LoadAddIn(@"C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS Flow Simulation\binCFW\FW03.dll");
            fw = (IApp)sw.GetAddInObject("FloWorks.App");
        }
        var api = fw.GetAPI();
        var doc = api.IActiveDoc;
        var pr = doc.IActiveProject;
        L("project " + pr.ProjectName + " dir " + pr.GetFWProblemNames().ProjectDir);

        // domain
        var dom = (System.Collections.ArrayList)C["domain_m"];
        pr.ComputationalDomainXmin = D(dom[0]); pr.ComputationalDomainXmax = D(dom[1]);
        pr.ComputationalDomainYmin = D(dom[2]); pr.ComputationalDomainYmax = D(dom[3]);
        pr.ComputationalDomainZmin = D(dom[4]); pr.ComputationalDomainZmax = D(dom[5]);

        // goals: force X, force Y, torque Z on every face (made once)
        var have = new HashSet<string>();
        var uuids = new Dictionary<string, string>();
        var feats = pr.EnumFeatures() as Array;
        if (feats != null) foreach (var f in feats) { var fa = f as IFeatureAPI; if (fa != null) { have.Add(fa.Name_); uuids[fa.Name_] = fa.UUID_; L("has feature " + fa.Name_ + " type " + fa.Type_); } }
        bool makeGoals = !C.ContainsKey("make_goals") || Convert.ToBoolean(C["make_goals"]);
        if (C.ContainsKey("reset_goals") && Convert.ToBoolean(C["reset_goals"]))
        {
            // goals hold face references: after a geometry change delete them and make them again
            foreach (var n in new List<string>(have))
                if (n.StartsWith("SG ") || n.StartsWith("CFD "))
                {
                    bool d = false;
                    try { d = pr.DeleteFeature(uuids[n]); } catch (Exception e) { L("delete EXC " + e.Message); }
                    L("deleted goal " + n + " (" + uuids[n] + ") " + d); have.Remove(n);
                }
            makeGoals = true;
        }
        foreach (var g in new[] { new object[] { 8, "CFD Fx" }, new object[] { 9, "CFD Fy" }, new object[] { 23, "CFD Mz" } })
        {
            if (!makeGoals || have.Contains((string)g[1])) continue;
            md.ClearSelection2(true);
            var sm = (SelectionMgr)md.SelectionManager;
            var sd = sm.CreateSelectData();
            int nf = 0;
            foreach (Body2 b in ((PartDoc)md).GetBodies2((int)swBodyType_e.swSolidBody, true) as object[])
                foreach (Face2 fc in (object[])b.GetFaces()) if (((Entity)fc).Select4(true, sd)) nf++;
            var sg = pr.CreateTemplateSG();
            int nref = pr.UpdateFeatureTopolReferenciesFromSelection(0, (IFeatureAPI)sg);
            sg.GoalType = (int)g[0];
            sg.CalculateValue = 0;
            bool ch;
            sg.ApplyUIChanges(pr, out ch, true);
            L("goal code " + g[0] + " auto name '" + sg.Name_ + "' faces " + nf + " refs " + nref);
            sg.Name_ = (string)g[1];
            sg.ApplyUIChanges(pr, out ch, true);
            md.ClearSelection2(true);
        }

        var amb = pr.AmbientParameters;
        amb.GetParameter(0, "").value = D(C["p_pa"]);
        amb.GetParameter(1, "").value = D(C["t_k"]);
        bool chg;
        amb.ApplyUIChanges(pr, out chg, true);
        double V = D(C["v_mps"]);
        string outDir = (string)C["out"];
        Directory.CreateDirectory(outDir);
        string name = (string)C["name"];
        foreach (var ao in (System.Collections.ArrayList)C["alphas_deg"])
        {
            double a = D(ao), ar = a * Math.PI / 180.0;
            amb = pr.AmbientParameters;
            amb.GetParameter(100, "").value = V * Math.Cos(ar);
            amb.GetParameter(101, "").value = V * Math.Sin(ar);
            amb.GetParameter(102, "").value = 0.0;
            amb.ApplyUIChanges(pr, out chg, true);
            L(string.Format("alpha {0}: Vx {1:F3} Vy {2:F3}; solving", a, amb.GetParameter(100, "").value, amb.GetParameter(101, "").value));
            var t0 = DateTime.Now;
            if (C.ContainsKey("post_only") && Convert.ToBoolean(C["post_only"])) goto POST;
            int se = 0, sw2 = 0;
            md.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent, ref se, ref sw2);
            try
            {
                bool rb = pr.Rebuild3(true, true, false, true, true, false);   // reset domain and mesh, refresh geometry
                L("Rebuild3 " + rb);
                pr.ComputationalDomainXmin = D(dom[0]); pr.ComputationalDomainXmax = D(dom[1]);
                pr.ComputationalDomainYmin = D(dom[2]); pr.ComputationalDomainYmax = D(dom[3]);
                pr.ComputationalDomainZmin = D(dom[4]); pr.ComputationalDomainZmax = D(dom[5]);
                pr.UpdateConfigAndDataFiles(true, true);
                L(string.Format("domain now X {0:F3}..{1:F3} Y {2:F3}..{3:F3} Z {4:F3}..{5:F3}", pr.ComputationalDomainXmin,
                    pr.ComputationalDomainXmax, pr.ComputationalDomainYmin, pr.ComputationalDomainYmax, pr.ComputationalDomainZmin, pr.ComputationalDomainZmax));
            }
            catch (Exception e) { L("rebuild EXC " + e.Message); }
            bool ok = false;
            try
            {
                var cd = pr.CalculationData;
                cd.RunCapture = true; cd.RunSolver = true; cd.NewCalc = true; cd.CloseMonitor = true;
                cd.ProcessResults = true;
                try { cd.NumberOfProcessorsToUse = System.Environment.ProcessorCount; } catch (Exception) { }
                int ecode = 0;
                ok = pr.Solve2(cd, out ecode);
                L("solve2 " + ok + " code " + ecode);
            }
            catch (Exception e) { L("solve2 EXC " + e.Message); }
            if (!ok)
            {
                foreach (var args in new[] { new[] { true, true, true, false }, new[] { true, false, true, false }, new[] { false, true, true, false } })
                {
                    ok = pr.Solve(args[0], args[1], args[2], args[3]);
                    L("solve(" + string.Join(",", args) + ") " + ok);
                    if (ok) break;
                }
            }
            L("solve " + ok + " in " + (DateTime.Now - t0).TotalSeconds.ToString("F0") + " s");
            if (!ok) { string le; pr.GetLastRebuildError(out le); L("last rebuild error: " + le); return; }
          POST:
            var post = GetPost(pr);
            if (post == null) { L("no post handler"); return; }
            var res = new Dictionary<string, object>();
            res["alpha_deg"] = a; res["v_mps"] = V; res["p_pa"] = D(C["p_pa"]); res["t_k"] = D(C["t_k"]);
            res["solve_s"] = (DateTime.Now - t0).TotalSeconds;
            var goals = new Dictionary<string, object>();
            int niter = 0;
            try
            {
                var G = post.GetGoals();
                L("goals handler " + (G != null));
                int ng = G.GetGoalsCount();
                niter = G.GetIterationsCount();
                L("goals " + ng + " iterations " + niter);
                for (int i = 0; i < ng; i++)
                {
                    var gg = G.GetGoalByIndex(i);
                    if (gg == null) continue;
                    string gn = gg.GetGoalName();
                    bool svc = false; try { svc = gg.IsServiceGoal(); } catch (Exception) { }
                    double gv = double.NaN, ga = double.NaN, gp = double.NaN, gd = double.NaN;
                    try { gv = gg.GetValue(); } catch (Exception) { }
                    try { ga = gg.GetAvValue(); } catch (Exception) { }
                    try { gp = gg.GetProgress(); } catch (Exception) { }
                    try { gd = gg.GetDelta(); } catch (Exception) { }
                    L("  goal " + gn + " service " + svc + " value " + gv + " av " + ga);
                    if (svc || double.IsNaN(gv)) continue;
                    goals[gn] = new Dictionary<string, object> { { "value", gv }, { "av", ga }, { "progress", gp }, { "delta", gd } };
                }
            }
            catch (Exception e) { L("goals EXC " + e.Message); }
            res["goals"] = goals;
            res["iterations"] = niter;
            res["slices"] = Slices(post, C);
            res["cp_lines"] = CpLines(post, C);
            File.WriteAllText(Path.Combine(outDir, string.Format("{0}_a{1:+0.0;-0.0}.json", name, a)), js.Serialize(res));
            L("alpha " + a + " written; goals " + js.Serialize(goals));
        }
        int e3 = 0, w3 = 0;
        md.Save3((int)swSaveAsOptions_e.swSaveAsOptions_Silent, ref e3, ref w3);
    }

    static IPostDocApiHandler GetPost(IProjectApiHandler pr)
    {
        IPostDocApiHandler post = null;
        for (int k = 0; k < 6 && post == null; k++)
        {
            try { post = pr.GetPostDocAPI(); } catch (Exception e) { L("GetPostDocAPI EXC " + e.Message); }
            L("post try " + k + " " + (post != null));
            if (post == null) System.Threading.Thread.Sleep(3000);
        }
        if (post != null)
        {
            try { post.LoadLastResults(); L("LoadLastResults ok"); }
            catch (Exception e)
            {
                L("LoadLastResults EXC " + e.Message);
                string fld = pr.GetFWProblemNames().FLDname;
                L("fld " + fld);
                try { post.LoadResults(ref fld); L("LoadResults ok"); } catch (Exception e2) { L("LoadResults EXC " + e2.Message); }
            }
        }
        return post;
    }

    static double Interp(IPostDocApiHandler post, double x, double y, double z, int marker)
    {
        var ip = post.IGetParamInterpolator2(x, y, z);
        double v = 0;
        if (ip == null || !ip.Interpolate(marker, ref v)) return double.NaN;
        return v;
    }

    // markers: 1 pressure, 7 / 8 / 9 velocity X / Y / Z
    static List<object> Slices(IPostDocApiHandler post, Dictionary<string, object> C)
    {
        var outl = new List<object>();
        if (!C.ContainsKey("slices")) return outl;
        foreach (Dictionary<string, object> s in (System.Collections.ArrayList)C["slices"])
        {
            int nu = Convert.ToInt32(s["nu"]), nv = Convert.ToInt32(s["nv"]);
            double u0 = D(s["u0"]), u1 = D(s["u1"]), v0 = D(s["v0"]), v1 = D(s["v1"]), at = D(s["at"]);
            string ax = (string)s["axis"];
            var P = new double[nv * nu]; var U = new double[nv * nu]; var Vv = new double[nv * nu]; var W = new double[nv * nu];
            for (int j = 0; j < nv; j++)
                for (int i = 0; i < nu; i++)
                {
                    double u = u0 + (u1 - u0) * i / (nu - 1), v = v0 + (v1 - v0) * j / (nv - 1);
                    double x = ax == "z" ? u : at, y = v, z = ax == "z" ? at : u;
                    int k = j * nu + i;
                    var ip = post.IGetParamInterpolator2(x, y, z);
                    double t = 0;
                    P[k] = (ip != null && ip.Interpolate(1, ref t)) ? t : double.NaN;
                    U[k] = (ip != null && ip.Interpolate(7, ref t)) ? t : double.NaN;
                    Vv[k] = (ip != null && ip.Interpolate(8, ref t)) ? t : double.NaN;
                    W[k] = (ip != null && ip.Interpolate(9, ref t)) ? t : double.NaN;
                }
            outl.Add(new Dictionary<string, object> { { "name", s["name"] }, { "axis", ax }, { "at", at }, { "u0", u0 }, { "u1", u1 },
                { "nu", nu }, { "v0", v0 }, { "v1", v1 }, { "nv", nv }, { "p", Clean(P) }, { "vx", Clean(U) }, { "vy", Clean(Vv) }, { "vz", Clean(W) } });
        }
        return outl;
    }

    static object[] Clean(double[] a)
    {
        var o = new object[a.Length];
        for (int i = 0; i < a.Length; i++) o[i] = double.IsNaN(a[i]) ? (object)null : Math.Round(a[i], 4);
        return o;
    }

    // pressure at points offset outward from the airfoil loop, at each span station z
    static List<object> CpLines(IPostDocApiHandler post, Dictionary<string, object> C)
    {
        var outl = new List<object>();
        if (!C.ContainsKey("cp_lines")) return outl;
        var cl = (Dictionary<string, object>)C["cp_lines"];
        var loop = (System.Collections.ArrayList)cl["loop_mm"];
        double off = D(cl["offset_m"]);
        int n = loop.Count;
        var X = new double[n]; var Y = new double[n];
        for (int i = 0; i < n; i++) { var p = (System.Collections.ArrayList)loop[i]; X[i] = D(p[0]) / 1000.0; Y[i] = D(p[1]) / 1000.0; }
        double area2 = 0; for (int i = 0; i < n; i++) { int j = (i + 1) % n; area2 += X[i] * Y[j] - X[j] * Y[i]; }
        double sgn = area2 > 0 ? 1 : -1;     // outward normal of a CCW loop is (dy, -dx)
        foreach (var zo in (System.Collections.ArrayList)cl["z"])
        {
            double z = D(zo);
            var pts = new List<object>();
            for (int i = 0; i < n; i++)
            {
                int ip1 = (i + 1) % n, im1 = (i - 1 + n) % n;
                double tx = X[ip1] - X[im1], ty = Y[ip1] - Y[im1], tl = Math.Sqrt(tx * tx + ty * ty);
                if (tl == 0) continue;
                double nx = sgn * ty / tl, ny = -sgn * tx / tl;
                double px = X[i] + off * nx, py = Y[i] + off * ny;
                double p = Interp(post, px, py, z, 1);
                pts.Add(new object[] { Math.Round(X[i], 5), Math.Round(Y[i], 5), double.IsNaN(p) ? (object)null : Math.Round(p, 3) });
            }
            outl.Add(new Dictionary<string, object> { { "z", z }, { "pts", pts } });
        }
        return outl;
    }
}


