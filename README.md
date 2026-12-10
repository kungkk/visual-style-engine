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
