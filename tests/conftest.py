from __future__ import annotations
import json
from pathlib import Path
import pytest

@pytest.fixture
def editorial_preset() -> dict:
    path = Path(__file__).parents[1] / "presets/curated/modern-editorial-board/1.0.0.json"
    return json.loads(path.read_text(encoding="utf-8"))
