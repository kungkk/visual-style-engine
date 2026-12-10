"""Deterministic visual-style preset validation, resolution, and QA evidence."""
from .models import PresetValidationError, ResolutionReceipt, ResolvedPreset, ValidationIssue
from .extraction import (ComparisonFinding, DimensionFinding, ExtractedProperty, ExtractionComparison, ReferenceExtraction, compare_reference_extractions, create_reference_extraction)
from .qa import EvidenceRecord, ReleaseGateResult, evaluate_release_gate
from .resolver import resolve_preset
from .validator import validate_preset

__all__ = [
    "PresetValidationError", "ResolutionReceipt", "ResolvedPreset",
    "ValidationIssue", "resolve_preset", "validate_preset",
    "EvidenceRecord", "ReleaseGateResult", "evaluate_release_gate",
    "DimensionFinding", "ExtractedProperty", "ReferenceExtraction", "create_reference_extraction",
    "ComparisonFinding", "ExtractionComparison", "compare_reference_extractions",
]
