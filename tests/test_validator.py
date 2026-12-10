from copy import deepcopy
from visual_style_engine.validator import validate_preset


def test_canonical_preset_is_valid(editorial_preset):
    assert validate_preset(editorial_preset) == []


def test_missing_required_token_is_reported(editorial_preset):
    candidate = deepcopy(editorial_preset)
    del candidate["design_language"]["palette"]["accent"]
    assert any(
        issue.path == "design_language.palette.accent"
        for issue in validate_preset(candidate)
    )


def test_mandatory_safeguards_cannot_be_disabled(editorial_preset):
    candidate = deepcopy(editorial_preset)
    candidate["constraints"]["preserve_identity"] = False
    assert any(issue.code == "safeguard" for issue in validate_preset(candidate))


def test_unknown_schema_version_is_rejected(editorial_preset):
    candidate = deepcopy(editorial_preset)
    candidate["schema_version"] = 2
    assert any(issue.code == "schema_version" for issue in validate_preset(candidate))


def test_empty_semantic_token_is_rejected(editorial_preset):
    candidate = deepcopy(editorial_preset)
    candidate["design_language"]["palette"]["accent"] = "  "
    assert any(issue.code == "token" for issue in validate_preset(candidate))


def test_non_string_semantic_token_is_rejected(editorial_preset):
    candidate = deepcopy(editorial_preset)
    candidate["atmosphere"]["contrast"] = 0.7
    assert any(issue.path == "atmosphere.contrast" for issue in validate_preset(candidate))


def test_constraint_values_must_be_boolean(editorial_preset):
    candidate = deepcopy(editorial_preset)
    candidate["constraints"]["preserve_content"] = 1
    assert any(issue.code == "constraint_type" for issue in validate_preset(candidate))
