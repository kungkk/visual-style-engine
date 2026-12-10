"""Structural and semantic validation for visual-style presets."""
from __future__ import annotations
import re
from typing import Any
from .models import PresetValidationError, ValidationIssue

_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
_SEMVER = re.compile(r"^\\d+\\.\\d+\\.\\d+$")
_LIFECYCLES = {"Draft", "Preview", "Validated", "Published", "Deprecated"}
_REQUIRED_CONSTRAINTS = {
    "preserve_content": True,
    "preserve_identity": True,
    "prevent_unrequested_text": True,
    "prevent_unrequested_decoration": True,
}
_SECTIONS = {
    "typography": {"heading", "body", "hierarchy"},
    "palette": {"primary", "secondary", "accent", "background"},
    "composition": {"grid", "balance", "whitespace"},
    "imagery": {"treatment", "framing", "layering"},
    "graphic_elements": {"borders", "shapes", "texture"},
    "atmosphere": {"mood", "visual_density", "contrast"},
}

def validate_preset(preset: dict[str, Any]) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []
    if not isinstance(preset, dict):
        return [ValidationIssue("type", "$", "Preset must be an object.")]
    required = {
        "id", "name", "description", "version", "schema_version", "family",
        "design_language", "atmosphere", "constraints", "supported_targets",
        "provenance", "lifecycle",
    }
    for field in sorted(required - preset.keys()):
        issues.append(ValidationIssue("required", field, "Required field is missing."))
    value = preset.get("id")
    if value is not None and (not isinstance(value, str) or not _ID.fullmatch(value)):
        issues.append(ValidationIssue("id", "id", "ID must be lowercase kebab-case."))
    value = preset.get("version")
    if value is not None and (not isinstance(value, str) or not _SEMVER.fullmatch(value)):
        issues.append(ValidationIssue("version", "version", "Version must be semantic X.Y.Z."))
    value = preset.get("schema_version")
    if value is not None and (not isinstance(value, int) or isinstance(value, bool) or value != 1):
        issues.append(ValidationIssue("schema_version", "schema_version", "Only schema_version 1 is supported."))
    if preset.get("lifecycle") not in _LIFECYCLES:
        issues.append(ValidationIssue("lifecycle", "lifecycle", f"Lifecycle must be one of {sorted(_LIFECYCLES)}."))
    design = preset.get("design_language")
    if isinstance(design, dict):
        for section in ("typography", "palette", "composition", "imagery", "graphic_elements"):
            value = design.get(section)
            if not isinstance(value, dict):
                issues.append(ValidationIssue("section", f"design_language.{section}", "Required section must be an object."))
                continue
            for leaf in sorted(_SECTIONS[section] - value.keys()):
                issues.append(ValidationIssue("required", f"design_language.{section}.{leaf}", "Required semantic token is missing."))
    elif "design_language" in preset:
        issues.append(ValidationIssue("type", "design_language", "design_language must be an object."))
    atmosphere = preset.get("atmosphere")
    if isinstance(atmosphere, dict):
        for leaf in sorted(_SECTIONS["atmosphere"] - atmosphere.keys()):
            issues.append(ValidationIssue("required", f"atmosphere.{leaf}", "Required semantic token is missing."))
    elif "atmosphere" in preset:
        issues.append(ValidationIssue("type", "atmosphere", "atmosphere must be an object."))
    constraints = preset.get("constraints")
    if isinstance(constraints, dict):
        for key, expected in _REQUIRED_CONSTRAINTS.items():
            if constraints.get(key) is not expected:
                issues.append(ValidationIssue("safeguard", f"constraints.{key}", f"Mandatory safeguard must be {expected}."))
    elif "constraints" in preset:
        issues.append(ValidationIssue("type", "constraints", "constraints must be an object."))
    targets = preset.get("supported_targets")
    if targets is not None and (not isinstance(targets, list) or any(not isinstance(x, str) or not x.strip() for x in targets)):
        issues.append(ValidationIssue("targets", "supported_targets", "Targets must be a list of non-empty strings."))
    if "provenance" in preset and not isinstance(preset["provenance"], dict):
        issues.append(ValidationIssue("type", "provenance", "provenance must be an object."))
    for field in ("name", "description", "family"):
        value = preset.get(field)
        if value is not None and (not isinstance(value, str) or not value.strip()):
            issues.append(ValidationIssue("value", field, "Value must be a non-empty string."))
    return issues

def require_valid_preset(preset: dict[str, Any]) -> None:
    issues = validate_preset(preset)
    if issues:
        raise PresetValidationError("; ".join(f"{x.path}: {x.message}" for x in issues))
