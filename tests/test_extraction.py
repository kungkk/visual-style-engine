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


def with_palette(background, accent="muted-gold"):
    data = list(findings())
    data[0] = DimensionFinding(
        dimension="palette",
        evidence_status="Observed",
        confidence="High",
        observations=("Palette tokens supplied for comparison.",),
        transferable_properties=(
            ExtractedProperty("design_language.palette.background", background, "Observed"),
            ExtractedProperty("design_language.palette.accent", accent, "Observed"),
        ),
    )
    return extract(dimensions=tuple(data))


def test_comparison_reports_match_partial_difference_and_unknown_without_score():
    from visual_style_engine.extraction import compare_reference_extractions

    left = with_palette("warm-neutral", "muted-gold")
    same = with_palette("warm-neutral", "muted-gold")
    partial = with_palette("warm-neutral", "deep-blue")
    different = with_palette("cool-gray", "deep-blue")

    assert compare_reference_extractions(left, same).findings[0].status == "Match"
    assert compare_reference_extractions(left, partial).findings[0].status == "Partial match"
    assert compare_reference_extractions(left, different).findings[0].status == "Difference"
    unknown_data = list(findings())
    unknown_data[0] = DimensionFinding(
        dimension="palette",
        evidence_status="Unknown",
        confidence="Low",
        uncertainties=("Palette could not be assessed.",),
    )
    unknown_reference = extract(dimensions=tuple(unknown_data))
    unknown = compare_reference_extractions(left, unknown_reference)
    assert unknown.findings[0].status == "Unknown / not comparable"
    assert not hasattr(unknown, "similarity_percentage")


def test_comparison_is_symmetric_and_retains_dimension_evidence():
    from visual_style_engine.extraction import compare_reference_extractions

    left = with_palette("warm-neutral")
    right = with_palette("cool-gray")
    forward = compare_reference_extractions(left, right)
    reverse = compare_reference_extractions(right, left)
    assert forward.findings[0].status == reverse.findings[0].status
    assert forward.findings[0].differing_paths == reverse.findings[0].differing_paths


def test_comparison_rejects_non_extraction_inputs():
    from visual_style_engine.extraction import compare_reference_extractions

    with pytest.raises(TypeError, match="ReferenceExtraction"):
        compare_reference_extractions("not-an-extraction", extract())
