from pathlib import Path

import pytest

pytest.importorskip("PIL")
from PIL import Image

from visual_style_engine.vision_inspection import (
    VISION_REVIEW_CHECKS,
    VisionFinding,
    VisionInspectionReport,
    evaluate_vision_inspection,
    inspect_with_vision,
)


class FakeVision:
    provider_id = "fixture-provider"
    provider_version = "0.1"
    model_id = "fixture-model"
    model_version = "fixture-1"

    def __init__(self, findings):
        self.findings = findings
        self.received_bytes = None
        self.received_prompt = None

    def inspect(self, image_bytes, media_type, prompt):
        self.received_bytes = image_bytes
        self.received_prompt = prompt
        assert media_type == "image/png"
        return self.findings


def findings(outcome="Pass"):
    return tuple(
        VisionFinding(check_id, outcome, f"Observed {check_id}", .91, f"region://{check_id}")
        for check_id in VISION_REVIEW_CHECKS
    )


def image_file(tmp_path: Path) -> Path:
    path = tmp_path / "infographic.png"
    Image.new("RGB", (320, 180), "white").save(path)
    return path


def test_provider_receives_actual_image_bytes_and_versioned_prompt(tmp_path):
    path = image_file(tmp_path)
    provider = FakeVision(findings())
    report = inspect_with_vision(path, provider=provider)
    assert provider.received_bytes == path.read_bytes()
    assert "HYB-01" in provider.received_prompt
    assert report.media_type == "image/png"
    assert (report.width, report.height) == (320, 180)
    assert len(report.image_sha256) == 64
    assert report.prompt_version == "visualize-visual-review-1.0"


def test_all_visual_findings_pass_but_human_review_is_still_required(tmp_path):
    report = inspect_with_vision(image_file(tmp_path), provider=FakeVision(findings()))
    result = evaluate_vision_inspection(report)
    assert result.machine_checks_clear is True
    assert result.human_review_required is True
    assert result.passed_count == len(VISION_REVIEW_CHECKS)


@pytest.mark.parametrize("outcome", ["Fail", "Unknown", "Blocked"])
def test_non_pass_visual_findings_fail_closed(tmp_path, outcome):
    report = inspect_with_vision(image_file(tmp_path), provider=FakeVision(findings(outcome)))
    result = evaluate_vision_inspection(report)
    assert result.machine_checks_clear is False
    assert any(f"visual finding is {outcome}" in item for item in result.blockers)


def test_missing_and_duplicate_findings_fail_closed(tmp_path):
    incomplete = findings()[:-1]
    report = inspect_with_vision(image_file(tmp_path), provider=FakeVision(incomplete))
    result = evaluate_vision_inspection(report)
    assert any("required visual finding is missing" in item for item in result.blockers)

    duplicated = findings() + (findings()[0],)
    report = inspect_with_vision(image_file(tmp_path), provider=FakeVision(duplicated))
    assert any("duplicate vision finding" in item for item in evaluate_vision_inspection(report).blockers)


def test_content_fidelity_checks_cannot_be_asserted_by_vision_provider(tmp_path):
    bad = findings() + (
        VisionFinding("NUM-01", "Pass", "Numbers look correct", .99, "whole-image"),
    )
    with pytest.raises(ValueError, match="check_id must be one of"):
        inspect_with_vision(image_file(tmp_path), provider=FakeVision(bad))


def test_invalid_confidence_and_empty_evidence_are_rejected(tmp_path):
    bad = list(findings())
    bad[0] = VisionFinding("HYB-01", "Pass", "Looks good", 1.5, "")
    with pytest.raises(ValueError):
        inspect_with_vision(image_file(tmp_path), provider=FakeVision(bad))


def test_invalid_image_and_missing_file_are_rejected(tmp_path):
    missing = tmp_path / "missing.png"
    with pytest.raises(FileNotFoundError):
        inspect_with_vision(missing, provider=FakeVision(findings()))
    broken = tmp_path / "broken.png"
    broken.write_bytes(b"not-a-raster")
    with pytest.raises(ValueError, match="valid, readable raster"):
        inspect_with_vision(broken, provider=FakeVision(findings()))


def test_report_serializes_provider_and_findings(tmp_path):
    report = inspect_with_vision(image_file(tmp_path), provider=FakeVision(findings()))
    data = report.to_dict()
    assert data["provider_id"] == "fixture-provider"
    assert data["model_id"] == "fixture-model"
    assert len(data["findings"]) == len(VISION_REVIEW_CHECKS)
