"""Evidence-based rendered-output QA for the /visualize target.

This module evaluates human- or externally supplied inspection evidence. It does
not load images, run OCR, or claim automatic visual understanding.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Iterable, Literal

InspectionMethod = Literal["manual", "vision-assisted"]
CheckOutcome = Literal["Pass", "Fail", "Blocked", "Not run"]
CheckSeverity = Literal["Critical", "Major", "Minor", "Informational"]

# Required for every inspection. Content-fidelity checks are deliberately hard stops.
VISUALIZE_CHECKS: dict[str, tuple[str, CheckSeverity]] = {
    "TXT-01": ("Source terminology and wording fidelity", "Critical"),
    "TXT-02": ("Spelling and text transcription accuracy", "Major"),
    "NUM-01": ("Numeric values, units, and labels", "Critical"),
    "SEQ-01": ("Sequence, ordering, and causal flow", "Critical"),
    "HYB-01": ("Futuristic AI core / Modern Corporate surrounding-style separation", "Major"),
    "HIER-01": ("Visual hierarchy and information grouping", "Major"),
    "READ-01": ("Text readability and contrast", "Major"),
    "CLIP-01": ("Clipping, cropping, overlap, and safe margins", "Major"),
    "OMIT-01": ("Material content, caveats, and relationship omissions", "Critical"),
    "REL-01": ("Diagram relationships, connectors, and directional meaning", "Major"),
}


@dataclass(frozen=True)
class VisualInspectionCheck:
    """One observed check; expected/observed and evidence remain reviewer supplied."""

    check_id: str
    outcome: CheckOutcome
    expected: str
    observed: str
    evidence_ref: str
    severity: CheckSeverity | None = None
    rationale: str | None = None

    def validate(self) -> tuple[str, ...]:
        errors: list[str] = []
        if self.check_id not in VISUALIZE_CHECKS:
            errors.append(f"unknown check_id: {self.check_id}")
            return tuple(errors)
        if self.outcome not in {"Pass", "Fail", "Blocked", "Not run"}:
            errors.append("outcome must be Pass, Fail, Blocked, or Not run")
        if not isinstance(self.expected, str) or not self.expected.strip():
            errors.append("expected must be a non-empty string")
        if not isinstance(self.observed, str) or not self.observed.strip():
            errors.append("observed must be a non-empty string")
        if not isinstance(self.evidence_ref, str) or not self.evidence_ref.strip():
            errors.append("evidence_ref must be a non-empty string")
        required_severity = VISUALIZE_CHECKS[self.check_id][1]
        if self.severity is not None and self.severity != required_severity:
            errors.append(f"severity for {self.check_id} is fixed at {required_severity}")
        if self.outcome == "Fail" and required_severity in {"Minor", "Informational"} and not (self.rationale and self.rationale.strip()):
            errors.append("non-blocking failure requires a rationale")
        return tuple(errors)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True)
class VisualizeInspectionRecord:
    """One rendered artifact inspection linked to its source and generation context."""

    source_content_ref: str
    rendered_image_ref: str
    rendered_image_sha256: str
    model_id: str
    model_version: str
    inspection_method: InspectionMethod
    reviewer: str
    inspected_at: str
    checks: tuple[VisualInspectionCheck, ...]

    def validate(self) -> tuple[str, ...]:
        errors: list[str] = []
        for name in (
            "source_content_ref", "rendered_image_ref", "rendered_image_sha256",
            "model_id", "model_version", "reviewer", "inspected_at",
        ):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{name} must be a non-empty string")
        if self.inspection_method not in {"manual", "vision-assisted"}:
            errors.append("inspection_method must be manual or vision-assisted")
        try:
            datetime.fromisoformat(self.inspected_at.replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            errors.append("inspected_at must be an ISO-8601 timestamp")
        if not isinstance(self.checks, tuple):
            errors.append("checks must be a tuple of VisualInspectionCheck records")
            return tuple(errors)
        seen: set[str] = set()
        for check in self.checks:
            if not isinstance(check, VisualInspectionCheck):
                errors.append("checks must contain only VisualInspectionCheck records")
                continue
            errors.extend(f"{check.check_id}: {item}" for item in check.validate())
            if check.check_id in seen:
                errors.append(f"{check.check_id}: duplicate check")
            seen.add(check.check_id)
        missing = sorted(set(VISUALIZE_CHECKS) - seen)
        errors.extend(f"{check_id}: required visual check is missing" for check_id in missing)
        return tuple(errors)

    def to_dict(self) -> dict[str, object]:
        return {
            "source_content_ref": self.source_content_ref,
            "rendered_image_ref": self.rendered_image_ref,
            "rendered_image_sha256": self.rendered_image_sha256,
            "model_id": self.model_id,
            "model_version": self.model_version,
            "inspection_method": self.inspection_method,
            "reviewer": self.reviewer,
            "inspected_at": self.inspected_at,
            "checks": [check.to_dict() for check in self.checks],
        }


@dataclass(frozen=True)
class VisualizeInspectionResult:
    ready: bool
    check_count: int
    passed_count: int
    failed_count: int
    blocked_count: int
    not_run_count: int
    blockers: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def evaluate_visualize_inspection(
    record: VisualizeInspectionRecord,
    *,
    required_check_ids: Iterable[str] = VISUALIZE_CHECKS,
) -> VisualizeInspectionResult:
    """Fail closed when required visual checks are absent, invalid, or unresolved.

    Critical/Major Fail, Blocked, and Not run outcomes prevent readiness. The
    evaluator trusts supplied reviewer evidence; it does not verify image bytes,
    OCR results, image hashes, or the truth of an inspection.
    """
    if not isinstance(record, VisualizeInspectionRecord):
        raise TypeError("record must be a VisualizeInspectionRecord")
    blockers = list(record.validate())
    warnings: list[str] = []
    checks = record.checks if isinstance(record.checks, tuple) else ()
    by_id = {c.check_id: c for c in checks if isinstance(c, VisualInspectionCheck)}
    required = set(required_check_ids)
    for check_id in sorted(required - set(VISUALIZE_CHECKS)):
        blockers.append(f"{check_id}: unknown required check")
    for check_id in sorted(required - set(by_id)):
        blockers.append(f"{check_id}: required visual check evidence is missing")
    for check_id, check in by_id.items():
        if check_id not in VISUALIZE_CHECKS:
            continue
        severity = VISUALIZE_CHECKS[check_id][1]
        if severity in {"Critical", "Major"} and check.outcome in {"Fail", "Blocked", "Not run"}:
            blockers.append(f"{check_id}: {severity} visual check is {check.outcome}")
        elif check.outcome == "Fail":
            warnings.append(f"{check_id}: accepted {severity} failure — {check.rationale}")
    counts = {outcome: sum(c.outcome == outcome for c in checks if isinstance(c, VisualInspectionCheck))
              for outcome in ("Pass", "Fail", "Blocked", "Not run")}
    return VisualizeInspectionResult(
        ready=not blockers,
        check_count=sum(counts.values()),
        passed_count=counts["Pass"],
        failed_count=counts["Fail"],
        blocked_count=counts["Blocked"],
        not_run_count=counts["Not run"],
        blockers=tuple(dict.fromkeys(blockers)),
        warnings=tuple(warnings),
    )
