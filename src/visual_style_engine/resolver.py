"""Deterministic leaf-scoped resolution and preview receipts."""
from __future__ import annotations
from copy import deepcopy
from typing import Any
from .models import PresetValidationError, ResolutionReceipt, ResolvedPreset
from .validator import require_valid_preset

_ALLOWED_ROOTS = {"design_language", "atmosphere"}

def _set_leaf(configuration: dict[str, Any], path: str, value: Any) -> None:
    parts = path.split(".")
    if len(parts) < 2 or parts[0] not in _ALLOWED_ROOTS:
        raise PresetValidationError(f"Override path {path!r} is not an allowed design/atmosphere leaf.")
    node: Any = configuration
    for part in parts[:-1]:
        if not isinstance(node, dict) or part not in node or not isinstance(node[part], dict):
            raise PresetValidationError(f"Unknown override path: {path}")
        node = node[part]
    if parts[-1] not in node:
        raise PresetValidationError(f"Unknown override path: {path}")
    node[parts[-1]] = value

def resolve_preset(
    preset: dict[str, Any],
    overrides: dict[str, Any] | None = None,
    *,
    target: str | None = None,
) -> ResolvedPreset:
    """Return a read-only preview result; never mutate the source preset."""
    require_valid_preset(preset)
    if overrides is None:
        overrides = {}
    if not isinstance(overrides, dict):
        raise PresetValidationError("Overrides must be a mapping of dotted paths to values.")
    resolved = deepcopy(preset)
    original = deepcopy(resolved)
    paths: list[str] = []
    for path in sorted(overrides):
        _set_leaf(resolved, path, overrides[path])
        paths.append(path)
    require_valid_preset(resolved)
    changed_roots = {path.split(".", 1)[0] for path in paths}
    unchanged = tuple(
        key for key in sorted(original)
        if key not in changed_roots and original[key] == resolved[key]
    )
    receipt = ResolutionReceipt(
        preset_id=preset["id"],
        preset_version=preset["version"],
        schema_version=preset["schema_version"],
        target=target,
        mode="preview",
        applied_override_paths=tuple(paths),
        unchanged_top_level_sections=unchanged,
        substitutions=(),
        unsupported_fields=(),
        validation_findings=(),
    )
    return ResolvedPreset(configuration=resolved, receipt=receipt)

def preview_summary(result: ResolvedPreset) -> dict[str, Any]:
    """Produce a plain-data preview and explicit non-application receipt."""
    return {
        "mode": result.receipt.mode,
        "preset": {
            "id": result.receipt.preset_id,
            "version": result.receipt.preset_version,
            "schema_version": result.receipt.schema_version,
        },
        "target": result.receipt.target,
        "configuration": deepcopy(result.configuration),
        "receipt": {
            "applied_override_paths": list(result.receipt.applied_override_paths),
            "unchanged_top_level_sections": list(result.receipt.unchanged_top_level_sections),
            "substitutions": list(result.receipt.substitutions),
            "unsupported_fields": list(result.receipt.unsupported_fields),
            "validation_findings": [],
        },
        "notice": "Preview only; no target application or persistence was performed.",
    }
