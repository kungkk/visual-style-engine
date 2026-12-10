import pytest

from visual_style_engine.visualize_qa import (
    VISUALIZE_CHECKS,
    VisualInspectionCheck,
    VisualizeInspectionRecord,
    evaluate_visualize_inspection,
)


def make_record(**overrides):
    checks = tuple(
        VisualInspectionCheck(
            check_id=check_id,
            outcome="Pass",
            expected=f"Expected {description}",
            observed=f"Observed {description}",
            evidence_ref=f"evidence://{check_id}",
        )
        for check_id, (description, _severity) in VISUALIZE_CHECKS.items()
    )
    values = dict(
        source_content_ref="source://infographic-brief",
        rendered_image_ref="artifact://rendered-infographic.png",
        rendered_image_sha256="a" * 64,
        model_id="image-model",
        model_version="2026-12",
        inspection_method="manual",
        reviewer="reviewer-1",
        inspected_at="2026-12-10T18:00:00+08:00",
        checks=checks,
    )
    values.update(overrides)
    return VisualizeInspectionRecord(**values)


def replace_check(record, check_id, **changes):
    checks = tuple(
        VisualInspectionCheck(**{**check.to_dict(), **changes}) if check.check_id == check_id else check
        for check in record.checks
    )
    return make_record(checks=checks)


def test_complete_passing_inspection_is_ready():
    result = evaluate_visualize_inspection(make_record())
    assert result.ready is True
    assert result.check_count == len(VISUALIZE_CHECKS)
    assert result.passed_count == len(VISUALIZE_CHECKS)
    assert result.blockers == ()


@pytest.mark.parametrize("check_id", ["TXT-01", "NUM-01", "SEQ-01", "OMIT-01"])
def test_content_fidelity_failures_are_hard_stops(check_id):
    record = replace_check(make_record(), check_id, outcome="Fail")
    result = evaluate_visualize_inspection(record)
    assert result.ready is False
    assert any(check_id in item for item in result.blockers)


@pytest.mark.parametrize("outcome", ["Blocked", "Not run"])
def test_unresolved_major_checks_block(outcome):
    record = replace_check(make_record(), "READ-01", outcome=outcome)
    assert evaluate_visualize_inspection(record).ready is False


def test_missing_check_blocks_even_if_other_checks_pass():
    record = make_record(checks=make_record().checks[:-1])
    result = evaluate_visualize_inspection(record)
    assert result.ready is False
    assert any("REL-01: required visual check is missing" in item for item in result.blockers)


def test_duplicate_check_blocks():
    record = make_record(checks=make_record().checks + (make_record().checks[0],))
    result = evaluate_visualize_inspection(record)
    assert result.ready is False
    assert any("duplicate check" in item for item in result.blockers)


def test_severity_cannot_be_downgraded():
    record = replace_check(make_record(), "NUM-01", severity="Minor", outcome="Fail")
    result = evaluate_visualize_inspection(record)
    assert result.ready is False
    assert any("severity for NUM-01 is fixed at Critical" in item for item in result.blockers)


def test_vision_assisted_method_is_explicit_but_not_claimed_automatic():
    record = make_record(inspection_method="vision-assisted")
    assert evaluate_visualize_inspection(record).ready is True


def test_invalid_hash_or_timestamp_metadata_blocks():
    record = make_record(rendered_image_sha256="", inspected_at="yesterday")
    result = evaluate_visualize_inspection(record)
    assert result.ready is False
    assert any("rendered_image_sha256" in item for item in result.blockers)
    assert any("ISO-8601" in item for item in result.blockers)


def test_inspection_serializes_with_provenance():
    payload = make_record().to_dict()
    assert payload["rendered_image_sha256"] == "a" * 64
    assert payload["inspection_method"] == "manual"
    assert len(payload["checks"]) == len(VISUALIZE_CHECKS)


def test_non_visual_record_is_rejected():
    with pytest.raises(TypeError):
        evaluate_visualize_inspection(object())
