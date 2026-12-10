"""Provider-neutral vision inspection for rendered /visualize artifacts.

This module defines an injected provider contract. It does not ship a live model
client, make network requests, or treat model judgments as authoritative QA.
"""
from __future__ import annotations

import hashlib
import mimetypes
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol, Sequence

from .visualize_qa import VISUALIZE_CHECKS

VISION_PROMPT_VERSION = "visualize-visual-review-1.0"
VISUAL_REVIEW_CHECKS = ("HYB-01", "HIER-01", "READ-01", "CLIP-01", "REL-01")
VISION_REVIEW_PROMPT = """Inspect only visible visual properties of this rendered infographic.
Return one finding for each requested check, with outcome Pass, Fail, Unknown, or Blocked,
a concise observed description, confidence from 0 to 1, and evidence describing the
visible region or feature. Do not infer source-text accuracy, exact numbers, factual
correctness, sequence correctness, omissions, or semantic equivalence. Do not guess
hidden content. Use Unknown when evidence is insufficient.

HYB-01: Futuristic AI styling is confined to the central/core module; surrounding
modules use Modern Corporate styling.
HIER-01: Visual hierarchy and information grouping are clear.
READ-01: Text appears legible at the displayed scale and contrast is adequate.
CLIP-01: No visible clipping, cropping, overlap, or unsafe margins.
REL-01: Diagram connectors, grouping, and directional relationships are visually clear.
"""


@dataclass(frozen=True)
class VisionFinding:
    check_id: str
    outcome: str
    observed: str
    confidence: float
    evidence: str

    def validate(self) -> tuple[str, ...]:
        errors: list[str] = []
        if self.check_id not in VISUAL_REVIEW_CHECKS:
            errors.append(f"check_id must be one of {VISUAL_REVIEW_CHECKS}")
        if self.outcome not in {"Pass", "Fail", "Unknown", "Blocked"}:
            errors.append("outcome must be Pass, Fail, Unknown, or Blocked")
        if not isinstance(self.observed, str) or not self.observed.strip():
            errors.append("observed must be a non-empty string")
        if not isinstance(self.evidence, str) or not self.evidence.strip():
            errors.append("evidence must be a non-empty string")
        if isinstance(self.confidence, bool) or not isinstance(self.confidence, (int, float)) or not 0 <= self.confidence <= 1:
            errors.append("confidence must be a number between 0 and 1")
        if self.outcome == "Pass" and self.confidence < 0.5:
            errors.append("a Pass finding requires confidence of at least 0.5")
        return tuple(errors)


class VisionInspectionProvider(Protocol):
    """Injected provider; implementations must identify provider and model versions."""

    provider_id: str
    provider_version: str
    model_id: str
    model_version: str

    def inspect(self, image_bytes: bytes, media_type: str, prompt: str) -> Sequence[VisionFinding]:
        """Return structured findings for the supplied image bytes."""
        ...


@dataclass(frozen=True)
class VisionInspectionReport:
    image_path: str
    image_sha256: str
    media_type: str
    width: int
    height: int
    provider_id: str
    provider_version: str
    model_id: str
    model_version: str
    prompt_version: str
    findings: tuple[VisionFinding, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            **{key: value for key, value in asdict(self).items() if key != "findings"},
            "findings": [asdict(item) for item in self.findings],
        }


@dataclass(frozen=True)
class VisionInspectionResult:
    machine_checks_clear: bool
    finding_count: int
    passed_count: int
    failed_count: int
    unknown_count: int
    blocked_count: int
    blockers: tuple[str, ...]
    human_review_required: bool = True

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def inspect_with_vision(
    image_path: str | Path,
    *,
    provider: VisionInspectionProvider,
) -> VisionInspectionReport:
    """Decode actual raster bytes and request structured visual findings.

    The provider is explicitly injected. No default provider, credentials, network
    client, or implicit API call is included.
    """
    path = Path(image_path)
    if not path.is_file():
        raise FileNotFoundError(path)
    raw = path.read_bytes()
    if not raw:
        raise ValueError("image file is empty")
    for attr in ("provider_id", "provider_version", "model_id", "model_version", "inspect"):
        if not hasattr(provider, attr):
            raise TypeError(f"provider must define {attr}")
    try:
        from PIL import Image, UnidentifiedImageError
        import io
        image = Image.open(io.BytesIO(raw))
        image.verify()
        image = Image.open(io.BytesIO(raw))
        image.load()
    except ImportError as exc:
        raise RuntimeError("Install visual-style-engine[visual-qa] to inspect raster images.") from exc
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("file is not a valid, readable raster image") from exc

    media_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    findings = tuple(provider.inspect(raw, media_type, VISION_REVIEW_PROMPT))
    for finding in findings:
        if not isinstance(finding, VisionFinding):
            raise TypeError("vision provider must return VisionFinding records")
        errors = finding.validate()
        if errors:
            raise ValueError(f"{finding.check_id}: " + "; ".join(errors))
    return VisionInspectionReport(
        image_path=str(path),
        image_sha256=hashlib.sha256(raw).hexdigest(),
        media_type=media_type,
        width=image.width,
        height=image.height,
        provider_id=str(provider.provider_id),
        provider_version=str(provider.provider_version),
        model_id=str(provider.model_id),
        model_version=str(provider.model_version),
        prompt_version=VISION_PROMPT_VERSION,
        findings=findings,
    )


def evaluate_vision_inspection(report: VisionInspectionReport) -> VisionInspectionResult:
    """Evaluate visual-only findings; this is not an overall release gate.

    All five visual checks must be present and Pass. Missing, duplicate, Fail,
    Unknown, and Blocked findings fail closed. Human review remains mandatory.
    Text/fact/number/sequence/omission checks are intentionally excluded.
    """
    if not isinstance(report, VisionInspectionReport):
        raise TypeError("report must be a VisionInspectionReport")
    blockers: list[str] = []
    by_id: dict[str, VisionFinding] = {}
    for finding in report.findings:
        errors = finding.validate()
        blockers.extend(f"{finding.check_id}: {error}" for error in errors)
        if finding.check_id in by_id:
            blockers.append(f"{finding.check_id}: duplicate vision finding")
        by_id[finding.check_id] = finding
    for check_id in VISUAL_REVIEW_CHECKS:
        finding = by_id.get(check_id)
        if finding is None:
            blockers.append(f"{check_id}: required visual finding is missing")
        elif finding.outcome != "Pass":
            blockers.append(f"{check_id}: visual finding is {finding.outcome}")
    counts = {state: sum(item.outcome == state for item in report.findings)
              for state in ("Pass", "Fail", "Unknown", "Blocked")}
    return VisionInspectionResult(
        machine_checks_clear=not blockers,
        finding_count=len(report.findings),
        passed_count=counts["Pass"],
        failed_count=counts["Fail"],
        unknown_count=counts["Unknown"],
        blocked_count=counts["Blocked"],
        blockers=tuple(dict.fromkeys(blockers)),
        human_review_required=True,
    )
