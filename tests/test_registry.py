from pathlib import Path
import pytest
from visual_style_engine import PresetValidationError
from visual_style_engine.registry import find_curated_preset

def test_exact_curated_preset_is_loadable(editorial_preset):
    root = Path(__file__).parents[1]
    assert find_curated_preset(root, "modern-editorial-board", "1.0.0") == editorial_preset

def test_unknown_version_is_not_silently_substituted(tmp_path):
    with pytest.raises(PresetValidationError, match="Unknown curated preset/version"):
        find_curated_preset(tmp_path, "modern-editorial-board", "9.9.9")
