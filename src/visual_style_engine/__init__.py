"""Deterministic visual-style preset validation, resolution, and QA evidence."""
from .models import PresetValidationError, ResolutionReceipt, ResolvedPreset, ValidationIssue
from .qa import EvidenceRecord, ReleaseGateResult, evaluate_release_gate
from .adapter import AdapterPath, AdapterResolution, TargetAdapter, TokenMapping, resolve_adapter, validate_adapter
from .visualize import VisualizeAdapterResolution, VisualizePolicy, create_visualize_adapter, resolve_visualize_adapter, validate_visualize_policy
from .visualize_qa import VisualInspectionCheck, VisualizeInspectionRecord, VisualizeInspectionResult, evaluate_visualize_inspection
from .image_inspection import ImageInspectionReport, OCRProvider, OCRSpan, TesseractOCR, TextComparison, compare_source_text, inspect_rendered_image
from .vision_inspection import (
    VISION_PROMPT_VERSION, VISION_REVIEW_CHECKS, VISION_REVIEW_PROMPT,
    VisionFinding, VisionInspectionProvider, VisionInspectionReport,
    VisionInspectionResult, evaluate_vision_inspection, inspect_with_vision,
)
from .resolver import resolve_preset
from .validator import validate_preset

__all__ = [
    "PresetValidationError", "ResolutionReceipt", "ResolvedPreset",
    "ValidationIssue", "resolve_preset", "validate_preset",
    "EvidenceRecord", "ReleaseGateResult", "evaluate_release_gate",
    "AdapterPath", "AdapterResolution", "TargetAdapter", "TokenMapping",
    "resolve_adapter", "validate_adapter",
    "VisualizeAdapterResolution", "VisualizePolicy", "create_visualize_adapter",
    "resolve_visualize_adapter", "validate_visualize_policy",
    "VisualInspectionCheck", "VisualizeInspectionRecord", "VisualizeInspectionResult",
    "evaluate_visualize_inspection",
    "ImageInspectionReport", "OCRProvider", "OCRSpan", "TesseractOCR",
    "TextComparison", "compare_source_text", "inspect_rendered_image",
    "VISION_PROMPT_VERSION", "VISION_REVIEW_CHECKS", "VISION_REVIEW_PROMPT",
    "VisionFinding", "VisionInspectionProvider", "VisionInspectionReport",
    "VisionInspectionResult", "evaluate_vision_inspection", "inspect_with_vision",
]
