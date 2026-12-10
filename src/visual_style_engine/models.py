"""Typed result models for preset validation and resolution."""
from __future__ import annotations
from dataclasses import dataclass
from typing import Any

class PresetValidationError(ValueError):
    """Raised when a preset or override violates the contract."""

@dataclass(frozen=True)
class ValidationIssue:
    code: str
    path: str
    message: str

@dataclass(frozen=True)
class ResolutionReceipt:
    preset_id: str
    preset_version: str
    schema_version: int
    target: str | None
    mode: str
    applied_override_paths: tuple[str, ...]
    unchanged_top_level_sections: tuple[str, ...]
    substitutions: tuple[str, ...]
    unsupported_fields: tuple[str, ...]
    validation_findings: tuple[ValidationIssue, ...]

@dataclass(frozen=True)
class ResolvedPreset:
    configuration: dict[str, Any]
    receipt: ResolutionReceipt
