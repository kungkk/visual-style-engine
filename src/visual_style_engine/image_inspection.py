"""Executable raster and OCR checks for rendered /visualize artifacts.

The backend verifies actual image bytes and delegates text recognition to an
explicit OCR provider. Tesseract is an optional provider; no OCR is silently
assumed when its runtime is absent.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import asdict, dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Protocol, Sequence


@dataclass(frozen=True)
class OCRSpan:
    text: str
    confidence: float
    left: int
    top: int
    width: int
    height: int


class OCRProvider(Protocol):
    provider_id: str
    provider_version: str

    def extract(self, image: object) -> Sequence[OCRSpan]:
        """Return recognized text spans and pixel bounding boxes."""


@dataclass(frozen=True)
class TextComparison:
    source_text: str
    recognized_text: str
    similarity: float
    missing_numbers: tuple[str, ...]
    unexpected_numbers: tuple[str, ...]
    missing_tokens: tuple[str, ...]


@dataclass(frozen=True)
class ImageInspectionReport:
    image_path: str
    sha256: str
    format: str
    width: int
    height: int
    mode: str
    ocr_provider: str
    ocr_version: str
    recognized_text: str
    spans: tuple[OCRSpan, ...]
    low_confidence_span_count: int
    edge_risk_span_count: int
    text_comparison: TextComparison

    def to_dict(self) -> dict[str, object]:
        return {
            **{k: v for k, v in asdict(self).items() if k not in {"spans", "text_comparison"}},
            "spans": [asdict(span) for span in self.spans],
            "text_comparison": asdict(self.text_comparison),
        }


def _normalize(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold(), flags=re.UNICODE))


def compare_source_text(source_text: str, recognized_text: str) -> TextComparison:
    """Compare OCR output with source text; numbers are checked exactly as tokens."""
    if not isinstance(source_text, str) or not source_text.strip():
        raise ValueError("source_text must be a non-empty string")
    if not isinstance(recognized_text, str):
        raise ValueError("recognized_text must be a string")
    source_norm = _normalize(source_text)
    recognized_norm = _normalize(recognized_text)
    source_tokens = source_norm.split()
    recognized_tokens = recognized_norm.split()
    source_numbers = re.findall(r"(?<!\w)[+-]?\d+(?:[.,]\d+)?%?(?!\w)", source_text)
    recognized_numbers = re.findall(r"(?<!\w)[+-]?\d+(?:[.,]\d+)?%?(?!\w)", recognized_text)
    source_number_set = set(source_numbers)
    recognized_number_set = set(recognized_numbers)
    missing = tuple(sorted(source_number_set - recognized_number_set))
    unexpected = tuple(sorted(recognized_number_set - source_number_set))
    recognized_set = set(recognized_tokens)
    missing_tokens = tuple(token for token in dict.fromkeys(source_tokens) if token not in recognized_set)
    ratio = SequenceMatcher(None, source_norm, recognized_norm).ratio() if source_norm or recognized_norm else 1.0
    return TextComparison(
        source_text=source_text,
        recognized_text=recognized_text,
        similarity=round(ratio, 4),
        missing_numbers=missing,
        unexpected_numbers=unexpected,
        missing_tokens=missing_tokens,
    )


class TesseractOCR:
    """Optional OCR provider backed by pytesseract and a system Tesseract binary."""

    provider_id = "tesseract"

    def __init__(self, language: str = "eng", config: str = "") -> None:
        self.language = language
        self.config = config
        try:
            import pytesseract
        except ImportError as exc:
            raise RuntimeError(
                "Install visual-style-engine[visual-qa] and the Tesseract OCR system runtime."
            ) from exc
        self._pytesseract = pytesseract
        try:
            self.provider_version = str(pytesseract.get_tesseract_version())
        except Exception as exc:
            raise RuntimeError(
                "Tesseract OCR binary is unavailable. Install Tesseract or use another OCRProvider."
            ) from exc

    def extract(self, image: object) -> Sequence[OCRSpan]:
        from pytesseract import Output

        data = self._pytesseract.image_to_data(
            image, lang=self.language, config=self.config, output_type=Output.DICT
        )
        spans: list[OCRSpan] = []
        for i, raw_text in enumerate(data["text"]):
            text = str(raw_text).strip()
            try:
                confidence = float(data["conf"][i])
            except (TypeError, ValueError):
                confidence = -1.0
            if not text or confidence < 0:
                continue
            spans.append(OCRSpan(
                text=text,
                confidence=confidence / 100.0,
                left=int(data["left"][i]),
                top=int(data["top"][i]),
                width=int(data["width"][i]),
                height=int(data["height"][i]),
            ))
        return tuple(spans)


def inspect_rendered_image(
    image_path: str | Path,
    *,
    source_text: str,
    ocr_provider: OCRProvider,
    minimum_ocr_confidence: float = 0.60,
    edge_margin_ratio: float = 0.015,
) -> ImageInspectionReport:
    """Inspect real image bytes, dimensions, OCR text, numeric fidelity and edge risk.

    This function does not assess spelling, semantic correctness, visual hierarchy,
    color contrast, hybrid-style role separation, or diagram semantics. OCR results
    are probabilistic and require human review.
    """
    if not 0.0 <= minimum_ocr_confidence <= 1.0:
        raise ValueError("minimum_ocr_confidence must be between 0 and 1")
    if not 0.0 <= edge_margin_ratio < 0.5:
        raise ValueError("edge_margin_ratio must be between 0 and 0.5")
    if not hasattr(ocr_provider, "extract"):
        raise TypeError("ocr_provider must implement OCRProvider.extract")
    path = Path(image_path)
    if not path.is_file():
        raise FileNotFoundError(path)
    raw = path.read_bytes()
    if not raw:
        raise ValueError("image file is empty")
    try:
        from PIL import Image, UnidentifiedImageError
    except ImportError as exc:
        raise RuntimeError("Install visual-style-engine[visual-qa] to inspect raster images.") from exc
    try:
        import io
        image = Image.open(io.BytesIO(raw))
        image.verify()
        image = Image.open(io.BytesIO(raw))
        image.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise ValueError("file is not a valid, readable raster image") from exc
    width, height = image.size
    if width <= 0 or height <= 0:
        raise ValueError("image dimensions must be positive")
    spans = tuple(ocr_provider.extract(image))
    for span in spans:
        if not isinstance(span, OCRSpan):
            raise TypeError("OCR provider must return OCRSpan records")
        if not 0.0 <= span.confidence <= 1.0:
            raise ValueError("OCR span confidence must be between 0 and 1")
        if min(span.left, span.top, span.width, span.height) < 0:
            raise ValueError("OCR bounding boxes cannot contain negative coordinates")
    recognized = " ".join(span.text for span in spans)
    low_confidence = sum(span.confidence < minimum_ocr_confidence for span in spans)
    edge_x, edge_y = width * edge_margin_ratio, height * edge_margin_ratio
    edge_risk = sum(
        span.left <= edge_x or span.top <= edge_y
        or span.left + span.width >= width - edge_x
        or span.top + span.height >= height - edge_y
        for span in spans
    )
    return ImageInspectionReport(
        image_path=str(path),
        sha256=hashlib.sha256(raw).hexdigest(),
        format=str(image.format or "unknown"),
        width=width,
        height=height,
        mode=str(image.mode),
        ocr_provider=str(ocr_provider.provider_id),
        ocr_version=str(ocr_provider.provider_version),
        recognized_text=recognized,
        spans=spans,
        low_confidence_span_count=low_confidence,
        edge_risk_span_count=edge_risk,
        text_comparison=compare_source_text(source_text, recognized),
    )
