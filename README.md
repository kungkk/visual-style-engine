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

## Reference extraction contract

The `visual_style_engine.extraction` module records read-only, evidence-labelled observations across ten dimensions: palette, typography, grid/layout, hierarchy, spacing, imagery, graphic elements, texture/material, atmosphere, and optional motion cues. Each dimension records Observed, Estimated, or Unknown evidence and a High, Medium, or Low confidence level.

`create_reference_extraction(...)` requires explicit confirmation that the actual source content was accessible. A locator, filename, thumbnail, or remembered description alone is not source-access evidence. Sparse Draft proposals preserve provenance, excluded source content, and unknown fields; they are marked `registry_ready: false` until all canonical preset requirements are supplied and validated.

This is an evidence-capture contract, not an image-analysis engine: it does not sample pixels, identify exact fonts or colours, infer authorship/software, inspect image files, or automatically extract visual properties. Callers supply the observations and evidence status.

## Status

Implementation remains in progress. No application adapter, MCP server, UI, database, or visual renderer is claimed.


`compare_reference_extractions(left, right)` compares transferable semantic properties dimension by dimension and reports Match, Partial match, Difference, or Unknown / not comparable. It intentionally does not calculate an aggregate similarity percentage; missing or unknown evidence remains explicitly non-comparable.
