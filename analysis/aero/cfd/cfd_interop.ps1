# Make .NET interop assemblies for the SOLIDWORKS Flow Simulation API (EFDApi.tlb, floworks.tlb) with TypeLibConverter
# (no tlbimp on this PC). Output: $env:LOCALAPPDATA\nac26-cfd\EFDApiInterop.dll, FloWorksInterop.dll (made once).
#   . .\cfd_interop.ps1 ; $cfdRefs  -> the reference list for Add-Type
$fs = 'C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS Flow Simulation\binCFW'
$out = Join-Path $env:LOCALAPPDATA 'nac26-cfd'
New-Item -ItemType Directory -Force $out | Out-Null
if (-not ([System.Management.Automation.PSTypeName]'TlbConvCfd').Type) {
    Add-Type -TypeDefinition @'
using System;
using System.Reflection;
using System.Runtime.InteropServices;
public class TlbConvCfd {
  [DllImport("oleaut32.dll", CharSet = CharSet.Unicode, PreserveSig = false)]
  static extern void LoadTypeLibEx(string file, int kind, [MarshalAs(UnmanagedType.Interface)] out object tlb);
  class Sink : ITypeLibImporterNotifySink {
    public void ReportEvent(ImporterEventKind k, int c, string m) {}
    public Assembly ResolveRef(object t) { return null; }
  }
  public static void Convert(string tlb, string dir, string name) {
    string cwd = Environment.CurrentDirectory;
    Environment.CurrentDirectory = dir;
    try {
      object tl; LoadTypeLibEx(tlb, 2, out tl);
      var ab = new TypeLibConverter().ConvertTypeLibToAssembly(tl, name + ".dll", 0, new Sink(), null, null, name, null);
      ab.Save(name + ".dll");
    } finally { Environment.CurrentDirectory = cwd; }
  }
}
'@
}
foreach ($p in @(@('EFDApi.tlb', 'EFDApiInterop'), @('floworks.tlb', 'FloWorksInterop'))) {
    $dll = Join-Path $out ($p[1] + '.dll')
    if (-not (Test-Path $dll)) { [TlbConvCfd]::Convert((Join-Path $fs $p[0]), $out, $p[1]) }
}
$api = 'C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\api\redist'
$cfdRefs = @("$api\SolidWorks.Interop.sldworks.dll", "$api\SolidWorks.Interop.swconst.dll",
             (Join-Path $out 'EFDApiInterop.dll'), (Join-Path $out 'FloWorksInterop.dll'), 'System.Web.Extensions')
foreach ($r in $cfdRefs[0..3]) { Add-Type -Path $r }
Add-Type -AssemblyName System.Web.Extensions
