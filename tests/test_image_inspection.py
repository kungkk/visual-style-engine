from pathlib import Path

import pytest

PIL = pytest.importorskip("PIL")
from PIL import Image

from visual_style_engine.image_inspection import (
    OCRSpan,
    compare_source_text,
    inspect_rendered_image,
)


class FakeOCR:
    provider_id = "test-ocr"
    provider_version = "fixture-1"

    def __init__(self, spans):
        self.spans = spans

    def extract(self, image):
        assert image.size == (200, 100)
        return self.spans


def png_file(tmp_path: Path) -> Path:
    path = tmp_path / "render.png"
    Image.new("RGB", (200, 100), "white").save(path)
    return path


def test_image_inspection_reads_real_bytes_and_reports_hash_and_dimensions(tmp_path):
    path = png_file(tmp_path)
    report = inspect_rendered_image(
        path,
        source_text="Project launch 2026",
        ocr_provider=FakeOCR([OCRSpan("Project launch 2026", .98, 30, 30, 100, 20)]),
    )
    assert report.format == "PNG"
    assert report.width == 200 and report.height == 100
    assert len(report.sha256) == 64
    assert report.text_comparison.missing_numbers == ()
    assert report.low_confidence_span_count == 0
    assert report.edge_risk_span_count == 0


def test_numeric_fidelity_detects_missing_and_unexpected_numbers():
    result = compare_source_text("Budget 1200 RM, tax 6%", "Budget 1000 RM, tax")
    assert result.missing_numbers == ("1200", "6%")
    assert result.unexpected_numbers == ("1000",)
    assert "tax" not in result.missing_tokens


def test_ocr_low_confidence_and_edge_risk_are_flagged(tmp_path):
    report = inspect_rendered_image(
        png_file(tmp_path),
        source_text="Total 42",
        ocr_provider=FakeOCR([OCRSpan("Total 42", .25, 0, 5, 40, 10)]),
    )
    assert report.low_confidence_span_count == 1
    assert report.edge_risk_span_count == 1


def test_invalid_image_is_rejected(tmp_path):
    path = tmp_path / "broken.png"
    path.write_bytes(b"not an image")
    with pytest.raises(ValueError, match="valid, readable raster"):
        inspect_rendered_image(path, source_text="Hello", ocr_provider=FakeOCR([]))


def test_missing_file_is_rejected(tmp_path):
    with pytest.raises(FileNotFoundError):
        inspect_rendered_image(tmp_path / "missing.png", source_text="Hello", ocr_provider=FakeOCR([]))


def test_bad_configuration_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="minimum_ocr_confidence"):
        inspect_rendered_image(
            png_file(tmp_path), source_text="Hello", ocr_provider=FakeOCR([]),
            minimum_ocr_confidence=1.2,
        )


def test_empty_or_invalid_source_text_is_rejected():
    with pytest.raises(ValueError):
        compare_source_text(" ", "anything")


def test_report_serializes_inspection_evidence(tmp_path):
    report = inspect_rendered_image(
        png_file(tmp_path), source_text="Alpha 7",
        ocr_provider=FakeOCR([OCRSpan("Alpha 7", .9, 10, 10, 40, 10)]),
    )
    data = report.to_dict()
    assert data["ocr_provider"] == "test-ocr"
    assert data["text_comparison"]["missing_numbers"] == ()
