from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict


def load_config(path: str) -> Dict[str, Any]:
    config_path = Path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Config not found: {config_path}")

    data = json.loads(config_path.read_text(encoding="utf-8"))
    required = ["sources", "asset_keywords", "impact_keywords", "alert_score_threshold"]
    missing = [k for k in required if k not in data]
    if missing:
        raise ValueError(f"Missing config keys: {missing}")

    if not isinstance(data["sources"], list) or not data["sources"]:
        raise ValueError("sources must be a non-empty list")
    return data
