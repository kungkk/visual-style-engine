"""Read-only, evidence-labelled reference extraction contracts.

This module records supplied observations. It does not inspect image pixels or
perform computer-vision inference.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Literal

EvidenceStatus = Literal["Observed", "Estimated", "Unknown"]
Confidence = Literal["High", "Medium", "Low"]
Dimension = Literal[
    "palette", "typography", "grid_layout", "hierarchy", "spacing",
    "imagery", "graphic_elements", "texture_material", "atmosphere",
    "motion_cues",
]
SourceType = Literal["image", "document", "webpage", "video", "other"]

REQUIRED_DIMENSIONS: tuple[str, ...] = (
    "palette", "typography", "grid_layout", "hierarchy", "spacing",
    "imagery", "graphic_elements", "texture_material", "atmosphere",
)
DIMENSIONS: tuple[str, ...] = REQUIRED_DIMENSIONS + ("motion_cues",)
_EVIDENCE_STATUSES = {"Observed", "Estimated", "Unknown"}
_CONFIDENCE = {"High", "Medium", "Low"}
_SOURCE_TYPES = {"image", "document", "webpage", "video", "other"}


@dataclass(frozen=True)
class ExtractedProperty:
    """One transferable semantic token with explicit evidence provenance."""

    path: str
    value: str
    evidence_status: EvidenceStatus


@dataclass(frozen=True)
class DimensionFinding:
    """Evidence and uncertainty for one extraction dimension."""

    dimension: Dimension
    evidence_status: EvidenceStatus
    confidence: Confidence
    observations: tuple[str, ...] = ()
    transferable_properties: tuple[ExtractedProperty, ...] = ()
    uncertainties: tuple[str, ...] = ()


@dataclass(frozen=True)
class ReferenceExtraction:
    """Read-only extraction record; construction is validated by the factory."""

    source_reference: str
    source_type: SourceType
    scope: str
    dimensions: tuple[DimensionFinding, ...]
    excluded_content: tuple[str, ...] = ()
    provenance_note: str | None = None

    def to_dict(self) -> dict[str, object]:
        """Return a plain-data record suitable for JSON serialization."""
        return asdict(self)

    def to_draft_preset(self, *, preset_id: str, name: str) -> dict[str, object]:
        """Create a sparse Draft proposal; unknown tokens are never invented.

        The result intentionally remains a proposal, not a validated canonical
        preset. Missing schema-required tokens must be resolved before registry
        admission.
        """
        design_language: dict[str, dict[str, str]] = {}
        atmosphere: dict[str, str] = {}
        for finding in self.dimensions:
            for item in finding.transferable_properties:
                if item.evidence_status == "Unknown":
                    continue
                if item.path.startswith("design_language."):
                    _, section, leaf = item.path.split(".", 2)
                    design_language.setdefault(section, {})[leaf] = item.value
                elif item.path.startswith("atmosphere."):
                    _, leaf = item.path.split(".", 1)
                    atmosphere[leaf] = item.value
        return {
            "id": preset_id,
            "name": name,
            "description": f"Draft extracted from {self.source_type} reference.",
            "version": "0.1.0",
            "schema_version": 1,
            "family": None,
            "tags": ["extracted-draft"],
            "design_language": design_language,
            "atmosphere": atmosphere,
            "constraints": {
                "preserve_content": True,
                "preserve_identity": True,
                "prevent_unrequested_text": True,
                "prevent_unrequested_decoration": True,
            },
            "supported_targets": [],
            "provenance": {
                "source_reference": self.source_reference,
                "source_type": self.source_type,
                "scope": self.scope,
                "provenance_note": self.provenance_note,
                "evidence": [asdict(item) for item in self.dimensions],
                "excluded_content": list(self.excluded_content),
            },
            "lifecycle": "Draft",
            "draft_status": "incomplete_extraction_proposal",
            "registry_ready": False,
        }


def create_reference_extraction(
    *,
    source_reference: str,
    source_access_verified: bool,
    source_type: SourceType,
    scope: str,
    dimensions: tuple[DimensionFinding, ...],
    excluded_content: tuple[str, ...] = (),
    provenance_note: str | None = None,
) -> ReferenceExtraction:
    """Validate supplied evidence and create a read-only extraction record.

    A reference locator alone is insufficient: the caller must affirm that the
    actual source content was accessible during inspection.
    """
    if source_access_verified is not True:
        raise ValueError("Source access must be verified before extraction.")
    if not isinstance(source_reference, str) or not source_reference.strip():
        raise ValueError("source_reference must be a non-empty locator.")
    if source_type not in _SOURCE_TYPES:
        raise ValueError(f"source_type must be one of {sorted(_SOURCE_TYPES)}.")
    if not isinstance(scope, str) or not scope.strip():
        raise ValueError("scope must be a non-empty description.")

    if not isinstance(dimensions, tuple):
        raise ValueError("dimensions must be a tuple of DimensionFinding records.")
    by_dimension: dict[str, DimensionFinding] = {}
    for finding in dimensions:
        if not isinstance(finding, DimensionFinding):
            raise ValueError("Every dimension entry must be a DimensionFinding.")
        if finding.dimension not in DIMENSIONS:
            raise ValueError(f"Unknown extraction dimension: {finding.dimension!r}.")
        if finding.dimension in by_dimension:
            raise ValueError(f"Duplicate extraction dimension: {finding.dimension}.")
        if finding.evidence_status not in _EVIDENCE_STATUSES:
            raise ValueError(f"Invalid evidence status for {finding.dimension}.")
        if finding.confidence not in _CONFIDENCE:
            raise ValueError(f"Invalid confidence for {finding.dimension}.")
        if finding.evidence_status == "Unknown" and finding.transferable_properties:
            raise ValueError("Unknown dimensions cannot contain transferable properties.")
        if finding.evidence_status in {"Observed", "Estimated"} and not finding.observations:
            raise ValueError("Observed or Estimated dimensions require an observation.")
        if finding.evidence_status == "Unknown" and not finding.uncertainties:
            raise ValueError("Unknown dimensions require an uncertainty note.")
        for observation in finding.observations + finding.uncertainties:
            if not isinstance(observation, str) or not observation.strip():
                raise ValueError("Observations and uncertainties must be non-empty strings.")
        for item in finding.transferable_properties:
            if not isinstance(item, ExtractedProperty):
                raise ValueError("Transferable properties must be ExtractedProperty records.")
            if not isinstance(item.path, str):
                raise ValueError("Transferable property paths must be strings.")
            parts = item.path.split(".")
            valid_design_path = (
                len(parts) == 3
                and parts[0] == "design_language"
                and parts[1] in {"typography", "palette", "composition", "imagery", "graphic_elements"}
            )
            valid_atmosphere_path = len(parts) == 2 and parts[0] == "atmosphere"
            if not (valid_design_path or valid_atmosphere_path):
                raise ValueError("Transferable property path must be a valid design_language or atmosphere leaf.")
            if not isinstance(item.value, str) or not item.value.strip():
                raise ValueError("Transferable property values must be non-empty semantic tokens.")
            if item.evidence_status not in {"Observed", "Estimated"}:
                raise ValueError("Transferable properties must be Observed or Estimated.")
            if finding.evidence_status == "Unknown":
                raise ValueError("Unknown dimensions cannot supply transferable properties.")
        by_dimension[finding.dimension] = finding

    missing = sorted(set(REQUIRED_DIMENSIONS) - by_dimension.keys())
    if missing:
        raise ValueError(f"All nine core extraction dimensions must be represented; missing: {missing}.")
    if not isinstance(excluded_content, tuple) or any(
        not isinstance(item, str) or not item.strip() for item in excluded_content
    ):
        raise ValueError("excluded_content must be a tuple of non-empty strings.")
    if provenance_note is not None and (
        not isinstance(provenance_note, str) or not provenance_note.strip()
    ):
        raise ValueError("provenance_note must be omitted or a non-empty string.")

    ordered = tuple(by_dimension[name] for name in DIMENSIONS if name in by_dimension)
    return ReferenceExtraction(
        source_reference=source_reference,
        source_type=source_type,
        scope=scope,
        dimensions=ordered,
        excluded_content=excluded_content,
        provenance_note=provenance_note,
    )


ComparisonStatus = Literal["Match", "Partial match", "Difference", "Unknown / not comparable"]


@dataclass(frozen=True)
class ComparisonFinding:
    """A dimension-level comparison; deliberately has no aggregate score."""

    dimension: Dimension
    status: ComparisonStatus
    shared_paths: tuple[str, ...] = ()
    differing_paths: tuple[str, ...] = ()
    note: str | None = None


@dataclass(frozen=True)
class ExtractionComparison:
    """Dimension-by-dimension comparison of two extracted references."""

    left_source_reference: str
    right_source_reference: str
    findings: tuple[ComparisonFinding, ...]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def compare_reference_extractions(
    left: ReferenceExtraction,
    right: ReferenceExtraction,
) -> ExtractionComparison:
    """Compare normalized properties without claiming perceptual similarity.

    A dimension is Unknown / not comparable if either side is unknown or if
    either side has no transferable semantic properties for that dimension.
    Match requires identical path/value maps; Partial match requires at least
    one shared path/value pair and at least one difference; otherwise the
    dimension is Difference. No aggregate similarity percentage is produced.
    """
    if not isinstance(left, ReferenceExtraction) or not isinstance(right, ReferenceExtraction):
        raise TypeError("Both comparison inputs must be ReferenceExtraction records.")

    left_by_dimension = {item.dimension: item for item in left.dimensions}
    right_by_dimension = {item.dimension: item for item in right.dimensions}
    findings: list[ComparisonFinding] = []

    for dimension in DIMENSIONS:
        left_finding = left_by_dimension.get(dimension)
        right_finding = right_by_dimension.get(dimension)
        if left_finding is None or right_finding is None:
            findings.append(ComparisonFinding(
                dimension=dimension,
                status="Unknown / not comparable",
                note="One reference has no finding for this dimension.",
            ))
            continue
        if (
            left_finding.evidence_status == "Unknown"
            or right_finding.evidence_status == "Unknown"
        ):
            findings.append(ComparisonFinding(
                dimension=dimension,
                status="Unknown / not comparable",
                note="At least one reference marks this dimension Unknown.",
            ))
            continue

        left_map = {item.path: item.value for item in left_finding.transferable_properties}
        right_map = {item.path: item.value for item in right_finding.transferable_properties}
        if not left_map or not right_map:
            findings.append(ComparisonFinding(
                dimension=dimension,
                status="Unknown / not comparable",
                note="Both references need comparable transferable properties.",
            ))
            continue

        shared = tuple(sorted(
            path for path in left_map.keys() & right_map.keys()
            if left_map[path] == right_map[path]
        ))
        differing = tuple(sorted(
            path for path in left_map.keys() | right_map.keys()
            if left_map.get(path) != right_map.get(path)
        ))
        if not differing:
            status: ComparisonStatus = "Match"
        elif shared:
            status = "Partial match"
        else:
            status = "Difference"
        findings.append(ComparisonFinding(
            dimension=dimension,
            status=status,
            shared_paths=shared,
            differing_paths=differing,
        ))

    return ExtractionComparison(
        left_source_reference=left.source_reference,
        right_source_reference=right.source_reference,
        findings=tuple(findings),
    )
