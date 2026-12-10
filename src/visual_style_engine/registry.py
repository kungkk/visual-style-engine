"""Read-only JSON preset registry."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any
from .models import PresetValidationError
from .validator import require_valid_preset

def load_preset(path: str | Path) -> dict[str, Any]:
    """Load one JSON preset and validate its contract."""
    preset_path = Path(path)
    try:
        with preset_path.open("r", encoding="utf-8") as stream:
            preset = json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise PresetValidationError(f"Unable to load preset {preset_path}: {exc}") from exc
    require_valid_preset(preset)
    return preset

def find_curated_preset(root: str | Path, preset_id: str, version: str) -> dict[str, Any]:
    """Load an exact curated ID/version; never silently substitute."""
    path = Path(root) / "presets" / "curated" / preset_id / f"{version}.json"
    if not path.is_file():
        raise PresetValidationError(f"Unknown curated preset/version: {preset_id}@{version}")
    preset = load_preset(path)
    if preset["id"] != preset_id or preset["version"] != version:
        raise PresetValidationError("Preset path and embedded identity/version do not match.")
    return preset
