import pytest

from visual_style_engine.extraction import (
    DIMENSIONS,
    DimensionFinding,
    ExtractedProperty,
    create_reference_extraction,
)


def findings():
    result = []
    for dimension in DIMENSIONS:
        result.append(DimensionFinding(
            dimension=dimension,
            evidence_status="Unknown",
            confidence="Low",
            uncertainties=("Not established from supplied evidence.",),
        ))
    result[0] = DimensionFinding(
        dimension="palette",
        evidence_status="Observed",
        confidence="High",
        observations=("Warm neutral background is visibly dominant.",),
        transferable_properties=(
            ExtractedProperty(
                path="design_language.palette.background",
                value="warm-neutral",
                evidence_status="Observed",
            ),
        ),
    )
    return tuple(result)


def extract(**overrides):
    values = dict(
        source_reference="upload://reference-001",
        source_access_verified=True,
        source_type="image",
        scope="Extract global visual direction only.",
        dimensions=findings(),
        excluded_content=("Source-specific wording", "Logos and watermarks"),
    )
    values.update(overrides)
    return create_reference_extraction(**values)


def test_requires_verified_source_access():
    with pytest.raises(ValueError, match="Source access"):
        extract(source_access_verified=False)


def test_requires_nine_core_dimensions_and_allows_optional_motion_cues():
    data = findings()
    result = extract(dimensions=data[:-1])
    assert tuple(item.dimension for item in result.dimensions) == DIMENSIONS[:-1]
    assert tuple(item.dimension for item in extract().dimensions) == DIMENSIONS


def test_rejects_duplicate_dimensions():
    data = findings()
    with pytest.raises(ValueError, match="Duplicate"):
        extract(dimensions=data + (data[0],))


def test_unknown_dimension_cannot_supply_transferable_properties():
    data = list(findings())
    data[1] = DimensionFinding(
        dimension="typography",
        evidence_status="Unknown",
        confidence="Low",
        transferable_properties=(
            ExtractedProperty("design_language.typography.heading", "serif", "Estimated"),
        ),
    )
    with pytest.raises(ValueError, match="Unknown dimensions"):
        extract(dimensions=tuple(data))


def test_sparse_draft_preserves_unknowns_without_inventing_tokens():
    draft = extract().to_draft_preset(preset_id="reference-draft", name="Reference Draft")
    assert draft["lifecycle"] == "Draft"
    assert draft["family"] is None
    assert draft["design_language"] == {"palette": {"background": "warm-neutral"}}
    assert draft["atmosphere"] == {}
    assert draft["registry_ready"] is False


def test_draft_retains_evidence_and_exclusions():
    result = extract()
    draft = result.to_draft_preset(preset_id="reference-draft", name="Reference Draft")
    assert draft["provenance"]["source_reference"] == result.source_reference
    assert draft["provenance"]["excluded_content"] == [
        "Source-specific wording", "Logos and watermarks"
    ]


def test_rejects_unknown_source_type():
    with pytest.raises(ValueError, match="source_type"):
        extract(source_type="screenshot")


def test_rejects_invalid_transfer_path():
    data = list(findings())
    data[0] = DimensionFinding(
        dimension="palette",
        evidence_status="Observed",
        confidence="High",
        observations=("A palette property was incorrectly mapped to a safeguard.",),
        transferable_properties=(
            ExtractedProperty("constraints.preserve_identity", "false", "Observed"),
        ),
    )
    with pytest.raises(ValueError, match="path must"):
        extract(dimensions=tuple(data))
