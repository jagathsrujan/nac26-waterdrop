# Workspace rules — water-drop RC aircraft (NAC 2026-27)

The rules for every agent are in `AGENTS.md` (imported below); keep them there, not here, so Claude Code, Codex,
Cursor and the others follow the same file. Current status and next steps: `HANDOFF.md`.

@AGENTS.md

## Claude Code only
- MATLAB through the `matlab` MCP (`run_matlab_file`, `evaluate_matlab_code`); never call `restoredefaultpath`.
- The rev B CAD is in **Fusion** through `tools/fusion_bridge/` (this project's rule, over the global FreeCAD
  default). FEA / CFD through the SOLIDWORKS C# runners in `analysis/`, not the SolidWorks MCP.
- Fast CAD runs: `REVB_FAST=1` (set by `tools/fusion_bridge/rebuild_all.py`); one `get_view` / screenshot per
  finished stage, not per part.
