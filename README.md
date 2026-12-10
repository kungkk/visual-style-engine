# Visual Style Engine

A deterministic, UI-independent core for the `/visual-style` visual-direction system.

## Scope

- Versioned preset contract and validation.
- File-based curated preset registry.
- Deterministic resolution with leaf-level overrides.
- Read-only preview receipts.
- Structured QA evidence records and fail-closed release-gate evaluation.

This repository is separate from Prompt Studio and Reference Resolution Engine.

## QA evidence harness

The `visual_style_engine.qa` module provides:

- immutable `EvidenceRecord` records with requirement, preset/version, target/adapter, environment, fixture, expected/observed result, outcome, severity, evidence reference, reviewer, timestamp, defect reference, and rationale fields;
- validation of required fields, outcome/severity values, timestamps, and rationale requirements;
- `evaluate_release_gate(...)`, which blocks Critical/Major failures, blocked or unrun hard-stop tests, invalid evidence, duplicate test IDs, and missing required test IDs;
- explicit warnings for accepted Minor/Informational failures with rationale;
- justified `N/A` records.

Example:

```python
from visual_style_engine.qa import EvidenceRecord, evaluate_release_gate

evidence = EvidenceRecord(
    test_id="VS-01",
    requirement="Preset identity/version is correct",
    outcome="Pass",
    severity="Major",
    preset_id="modern-editorial-board",
    preset_version="1.0.0",
    schema_version=1,
    expected="1.0.0",
    observed="1.0.0",
)
gate = evaluate_release_gate([evidence], required_test_ids=["VS-01"])
assert gate.ready
```

The harness evaluates supplied records; it does not itself execute visual tests, verify evidence URLs, inspect target outputs, publish presets, or persist a central evidence ledger.

## Status

Implementation remains in progress. No application adapter, MCP server, UI, database, or visual renderer is claimed.

## Target adapter capability contract

The `visual_style_engine.adapter` module declares target-specific capability paths and produces explicit mapping receipts for semantic tokens. Each path is classified as Supported, Partial, Unsupported, or Not applicable, with a rationale. Missing declarations default to Unsupported rather than being silently dropped.

Adapter metadata includes an ID/version, target ID, execution mode (prompt-only, instruction-only, or executable), constraints, evidence references, and a QA profile. The resolution is a capability classification only: it does not launch or control an application, render output, or prove that a target accepted a setting. An `executable` declaration describes the adapter's intended mode, not evidence of execution.

## Concrete /visualize adapter

The `visual_style_engine.visualize` module provides the first target-specific adapter on top of the generic capability contract. Its default `VisualizePolicy` assigns Futuristic AI styling to the central/core module and Modern Corporate styling to surrounding modules, following the enabled /visualize Skill.

Source-fidelity safeguards are mandatory: terminology, facts, numbers, sequence, caveats, and relationships must be preserved; unsupported claims and silent omissions are prohibited. A caller may explicitly override visual-role styles for a run, but cannot disable these safeguards.

The adapter resolves semantic tokens to prompt-level capability statuses and retains unsupported paths. It does not generate an infographic, inspect rendered text, or guarantee exact typography or pixel-level rendering. Rendered output still requires a separate inspection step.

## /visualize rendered-output QA

The `visual_style_engine.visualize_qa` module defines a fail-closed inspection record for a specific rendered artifact. It requires provenance for the source content and rendered image (including a caller-supplied SHA-256), model/version, inspection method, reviewer, timestamp, and evidence for each required check:

- source terminology and wording fidelity;
- spelling/transcription accuracy and numeric values/units;
- sequence and causal flow;
- Futuristic AI core versus Modern Corporate surrounding-style separation;
- hierarchy, readability/contrast, clipping/cropping, omissions/caveats, and diagram relationships.

`evaluate_visualize_inspection(...)` blocks missing or invalid checks and Critical/Major Fail, Blocked, or Not run outcomes. Check severities are fixed by the contract and cannot be downgraded by the caller. A complete passing record means the supplied inspection evidence passed the gate; it does not prove that the image bytes, hash, evidence references, OCR, or reviewer observations were independently verified.

This remains an evidence contract/evaluator. Automatic visual assessment is provided separately through the injected vision provider contract below.

## Executable raster and OCR inspection

The optional `visual_style_engine.image_inspection` module reads actual raster bytes, verifies that the image can be decoded, computes SHA-256 from those bytes, records dimensions/format, runs an explicit OCR provider, and reports:

- OCR text and per-span confidence;
- text similarity against supplied source copy;
- missing and unexpected numeric tokens (including percentages);
- OCR text regions close to image edges as potential clipping risks.

Install the optional Python dependencies with `pip install -e ".[visual-qa,dev]"`. The built-in `TesseractOCR` provider additionally requires the Tesseract system executable and the appropriate language data. Other OCR engines can implement the small `OCRProvider.extract(image)` protocol.

Example:

```python
from visual_style_engine.image_inspection import TesseractOCR, inspect_rendered_image

report = inspect_rendered_image(
    "rendered-infographic.png",
    source_text="Paste the authoritative source text here",
    ocr_provider=TesseractOCR(language="eng"),
)
print(report.to_dict())
```

OCR is probabilistic. Low-confidence spans, missing/unexpected numbers, and edge-risk regions require review; text similarity is a diagnostic, not a proof of semantic equivalence. OCR does not validate factual meaning, sequence, omissions, visual hierarchy, color contrast, hybrid-style separation, or diagram semantics. The backend never fabricates a pass when OCR is unavailable.

## Provider-neutral vision inspection

The optional `visual_style_engine.vision_inspection` module defines a provider-neutral interface for visual-only assessment of a rendered raster image. It reads and decodes the actual image bytes, computes their SHA-256, records dimensions and provider/model/prompt versions, then passes the bytes and a versioned inspection prompt to an explicitly injected `VisionInspectionProvider`.

The five visual checks are:

- `HYB-01`: Futuristic AI core versus Modern Corporate surrounding-style separation;
- `HIER-01`: visual hierarchy and information grouping;
- `READ-01`: visible text legibility and contrast;
- `CLIP-01`: clipping, cropping, overlap, and safe margins;
- `REL-01`: visible connector and diagram relationship clarity.

Example provider shape:

```python
class MyVisionProvider:
    provider_id = "my-provider"
    provider_version = "1.0"
    model_id = "vision-model"
    model_version = "2026-12"

    def inspect(self, image_bytes, media_type, prompt):
        # Call an authorized vision model and normalize its response
        # into a sequence of VisionFinding records.
        ...
```

No live provider, API client, credentials, or network call is bundled. The library does not choose a vendor or send data anywhere unless the caller supplies a provider implementation. Tests use a deterministic fake provider; they do not call a vision model.

Each finding includes outcome, confidence, observed description, and evidence. Missing, duplicate, Fail, Unknown, or Blocked visual findings fail closed. A model cannot claim source terminology, numeric accuracy, sequence, factual correctness, or omission checks: those remain separate OCR/source and human-review responsibilities. A machine-clear visual result is **not** an overall release pass; human review remains mandatory because model judgments are probabilistic and evidence may be incomplete.
