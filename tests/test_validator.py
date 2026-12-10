from copy import deepcopy
from visual_style_engine.validator import validate_preset

def test_canonical_preset_is_valid(editorial_preset):
    assert validate_preset(editorial_preset) == []

def test_missing_required_token_is_reported(editorial_preset):
    candidate = deepcopy(editorial_preset)
    del candidate["design_language"]["palette"]["accent"]
    assert any(x.path == "design_language.palette.accent" for x in validate_preset(candidate))

def test_mandatory_safeguards_cannot_be_disabled(editorial_preset):
    candidate = deepcopy(editorial_preset)
    candidate["constraints"]["preserve_identity"] = False
    assert any(x.code == "safeguard" for x in validate_preset(candidate))

def test_unknown_schema_version_is_rejected(editorial_preset):
    candidate = deepcopy(editorial_preset)
    candidate["schema_version"] = 2
    assert any(x.code == "schema_version" for x in validate_preset(candidate))
