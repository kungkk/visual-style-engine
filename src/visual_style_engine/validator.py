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
    """Return structural/semantic issues; do not silently fill missing values."""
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
    if value is not None and (
        not isinstance(value, int) or isinstance(value, bool) or value != 1
    ):
        issues.append(ValidationIssue(
            "schema_version", "schema_version", "Only schema_version 1 is supported."
        ))

    if preset.get("lifecycle") not in _LIFECYCLES:
        issues.append(ValidationIssue(
            "lifecycle", "lifecycle", f"Lifecycle must be one of {sorted(_LIFECYCLES)}."
        ))

    design = preset.get("design_language")
    if isinstance(design, dict):
        for section in ("typography", "palette", "composition", "imagery", "graphic_elements"):
            section_value = design.get(section)
            if not isinstance(section_value, dict):
                issues.append(ValidationIssue(
                    "section", f"design_language.{section}",
                    "Required section must be an object.",
                ))
                continue
            for leaf in sorted(_SECTIONS[section] - section_value.keys()):
                issues.append(ValidationIssue(
                    "required", f"design_language.{section}.{leaf}",
                    "Required semantic token is missing.",
                ))
            for leaf, token in section_value.items():
                if not isinstance(token, str) or not token.strip():
                    issues.append(ValidationIssue(
                        "token", f"design_language.{section}.{leaf}",
                        "Semantic tokens must be non-empty strings.",
                    ))
    else:
        issues.append(ValidationIssue(
            "type", "design_language", "design_language must be an object."
        ))

    atmosphere = preset.get("atmosphere")
    if isinstance(atmosphere, dict):
        for leaf in sorted(_SECTIONS["atmosphere"] - atmosphere.keys()):
            issues.append(ValidationIssue(
                "required", f"atmosphere.{leaf}", "Required semantic token is missing."
            ))
        for leaf, token in atmosphere.items():
            if not isinstance(token, str) or not token.strip():
                issues.append(ValidationIssue(
                    "token", f"atmosphere.{leaf}",
                    "Atmosphere tokens must be non-empty strings.",
                ))
    else:
        issues.append(ValidationIssue(
            "type", "atmosphere", "atmosphere must be an object."
        ))

    constraints = preset.get("constraints")
    if isinstance(constraints, dict):
        for key, expected in _REQUIRED_CONSTRAINTS.items():
            if constraints.get(key) is not expected:
                issues.append(ValidationIssue(
                    "safeguard", f"constraints.{key}",
                    f"Mandatory safeguard must be {expected}.",
                ))
        for key, value in constraints.items():
            if not isinstance(value, bool):
                issues.append(ValidationIssue(
                    "constraint_type", f"constraints.{key}",
                    "Constraint values must be booleans.",
                ))
    else:
        issues.append(ValidationIssue(
            "type", "constraints", "constraints must be an object."
        ))

    targets = preset.get("supported_targets")
    if not isinstance(targets, list) or any(
        not isinstance(item, str) or not item.strip() for item in targets
    ):
        issues.append(ValidationIssue(
            "targets", "supported_targets",
            "Targets must be a list of non-empty strings.",
        ))

    if not isinstance(preset.get("provenance"), dict):
        issues.append(ValidationIssue(
            "type", "provenance", "provenance must be an object."
        ))

    for field in ("name", "description", "family"):
        value = preset.get(field)
        if not isinstance(value, str) or not value.strip():
            issues.append(ValidationIssue(
                "value", field, "Value must be a non-empty string."
            ))

    tags = preset.get("tags", [])
    if not isinstance(tags, list) or any(
        not isinstance(item, str) or not item.strip() for item in tags
    ):
        issues.append(ValidationIssue(
            "tags", "tags", "Tags must be a list of non-empty strings."
        ))

    return issues


def require_valid_preset(preset: dict[str, Any]) -> None:
    """Raise a stable error when validation fails."""
    issues = validate_preset(preset)
    if issues:
        details = "; ".join(f"{issue.path}: {issue.message}" for issue in issues)
        raise PresetValidationError(details)
