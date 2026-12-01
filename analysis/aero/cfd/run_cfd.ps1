# Run one Flow Simulation case (cases/<name>.json from cfd_cases.py) in the open SOLIDWORKS session through the API.
#   powershell -ExecutionPolicy Bypass -File run_cfd.ps1 cases\wing.json [alphas, e.g. "0,3"]
param([Parameter(Mandatory = $true)][string]$case, [string]$alphas = "", [switch]$postOnly)
. (Join-Path $PSScriptRoot 'cfd_interop.ps1')
Add-Type -TypeDefinition (Get-Content (Join-Path $PSScriptRoot 'SwCfd.cs') -Raw) -ReferencedAssemblies $cfdRefs
$path = (Resolve-Path $case).Path
if ($alphas -or $postOnly) {
    $j = Get-Content $path -Raw | ConvertFrom-Json
    if ($alphas) { $j.alphas_deg = @($alphas.Split(',') | ForEach-Object { [double]$_ }) }
    if ($postOnly) { $j | Add-Member -NotePropertyName post_only -NotePropertyValue $true -Force }
    $path = Join-Path $env:TEMP ("cfd_case_" + [IO.Path]::GetFileName($case))
    $j | ConvertTo-Json -Depth 8 -Compress | Set-Content -Encoding UTF8 $path
}
$log = [SwCfd]::Run($path)
$log
$log | Add-Content -Encoding UTF8 (Join-Path $PSScriptRoot 'results\run_log.txt')

