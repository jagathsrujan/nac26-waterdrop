"""Single-source-of-truth Rev C configuration loader.

All CAD builders, FEA runners, flight-dynamics solvers, shop exporters, BOM
generators and key-number scripts import parameters from here (backed by
aircraft/config_revc.json) so no stale Rev A/B default can silently leak in.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "aircraft" / "config_revc.json"


def load_config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


CFG = load_config()
