from copy import deepcopy
import pytest
from visual_style_engine import PresetValidationError, resolve_preset
from visual_style_engine.resolver import preview_summary

def test_palette_leaf_override_preserves_unrelated_fields(editorial_preset):
    original = deepcopy(editorial_preset)
    result = resolve_preset(editorial_preset, {"design_language.palette.accent": "deep-forest"}, target="moodboard")
    assert result.configuration["design_language"]["palette"]["accent"] == "deep-forest"
    before, after = original["design_language"], result.configuration["design_language"]
    for section in ("typography", "composition", "imagery", "graphic_elements"):
        assert after[section] == before[section]
    assert result.configuration["atmosphere"] == original["atmosphere"]
    assert result.configuration["constraints"] == original["constraints"]
    assert editorial_preset == original

def test_override_paths_are_sorted_deterministically(editorial_preset):
    result = resolve_preset(editorial_preset, {
        "atmosphere.mood": "calm",
        "design_language.palette.accent": "muted-copper",
    })
    assert result.receipt.applied_override_paths == (
        "atmosphere.mood", "design_language.palette.accent"
    )

@pytest.mark.parametrize("path", [
    "constraints.preserve_identity", "constraints.preserve_content",
    "constraints.prevent_unrequested_text", "constraints.prevent_unrequested_decoration",
    "name", "id", "unknown.token",
])
def test_forbidden_or_unknown_override_paths_fail_closed(editorial_preset, path):
    with pytest.raises(PresetValidationError):
        resolve_preset(editorial_preset, {path: False})

def test_invalid_override_value_fails_validation(editorial_preset):
    with pytest.raises(PresetValidationError):
        resolve_preset(editorial_preset, {"design_language.palette.accent": None})

def test_receipt_is_explicitly_preview_only(editorial_preset):
    summary = preview_summary(resolve_preset(editorial_preset, target="presentation"))
    assert summary["mode"] == "preview"
    assert summary["notice"].startswith("Preview only")
