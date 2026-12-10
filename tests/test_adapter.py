import pytest

from visual_style_engine.adapter import (
    AdapterPath,
    TargetAdapter,
    resolve_adapter,
    validate_adapter,
)


def adapter(**overrides):
    values = dict(
        adapter_id="moodboard-basic",
        adapter_version="1.0.0",
        target_id="moodboard",
        execution_mode="instruction-only",
        paths=(
            AdapterPath("design_language.palette.background", "Supported", "Palette tokens map to board swatches."),
            AdapterPath("design_language.typography.heading", "Partial", "Typeface selection is descriptive only."),
            AdapterPath("atmosphere.mood", "Unsupported", "Target has no mood control."),
            AdapterPath("design_language.imagery.treatment", "Not applicable", "No image asset in this fixture."),
        ),
        constraints=("No application execution is performed.",),
        evidence=("Adapter capability review, 2026-12-10.",),
        qa_profile=("VS-02", "VS-03"),
    )
    values.update(overrides)
    return TargetAdapter(**values)


def config():
    return {
        "design_language": {
            "palette": {"background": "warm-neutral", "accent": "muted-gold"},
            "typography": {"heading": "editorial-serif"},
        },
        "atmosphere": {"mood": "quiet sophistication"},
    }


def test_maps_declared_supported_partial_and_unsupported_paths():
    result = resolve_adapter(config(), adapter())
    statuses = {item.path: item.status for item in result.mappings}
    assert statuses["design_language.palette.background"] == "Supported"
    assert statuses["design_language.typography.heading"] == "Partial"
    assert statuses["atmosphere.mood"] == "Unsupported"
    assert statuses["design_language.palette.accent"] == "Unsupported"


def test_missing_capability_is_never_silently_dropped():
    result = resolve_adapter(config(), adapter(paths=()))
    assert len(result.mappings) == 4
    assert all(item.status == "Unsupported" for item in result.mappings)


def test_not_applicable_declarations_are_reported_when_path_is_absent():
    result = resolve_adapter(config(), adapter())
    assert result.not_applicable_paths == ("design_language.imagery.treatment",)


def test_resolution_retains_adapter_metadata_and_does_not_claim_execution():
    result = resolve_adapter(config(), adapter())
    payload = result.to_dict()
    assert payload["execution_mode"] == "instruction-only"
    assert payload["adapter_id"] == "moodboard-basic"
    assert payload["constraints"] == ("No application execution is performed.",)


def test_duplicate_adapter_paths_are_rejected():
    item = AdapterPath("atmosphere.mood", "Supported", "Explicit support.")
    with pytest.raises(ValueError, match="Duplicate"):
        validate_adapter(adapter(paths=(item, item)))


def test_missing_rationale_is_rejected():
    with pytest.raises(ValueError, match="Rationale"):
        validate_adapter(adapter(paths=(AdapterPath("atmosphere.mood", "Supported", ""),)))


def test_invalid_configuration_section_type_is_rejected():
    with pytest.raises(ValueError, match="design_language"):
        resolve_adapter({"design_language": "not-an-object"}, adapter())


def test_adapter_type_is_required():
    with pytest.raises(TypeError, match="TargetAdapter"):
        validate_adapter({"target_id": "moodboard"})


def test_paths_outside_semantic_contract_are_rejected():
    with pytest.raises(ValueError, match="design_language or atmosphere"):
        validate_adapter(adapter(paths=(AdapterPath("constraints.preserve_identity", "Supported", "Forbidden path."),)))
