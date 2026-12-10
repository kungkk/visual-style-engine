import pytest

from visual_style_engine.visualize import (
    VisualizePolicy,
    create_visualize_adapter,
    resolve_visualize_adapter,
    validate_visualize_policy,
)


def configuration():
    return {
        "design_language": {
            "typography": {
                "heading": "editorial sans-serif",
                "body": "readable sans-serif",
                "hierarchy": "clear three-level hierarchy",
            },
            "palette": {
                "primary": "deep navy",
                "secondary": "pale blue-grey",
                "accent": "teal",
                "background": "light cool grey",
            },
            "composition": {
                "grid": "balanced modular grid",
                "balance": "central focal module with supporting panels",
                "whitespace": "generous margins and spacing",
            },
            "imagery": {
                "treatment": "clean vector illustration",
                "framing": "consistent crop",
                "layering": "controlled foreground and background",
            },
            "graphic_elements": {
                "borders": "thin cool-blue borders",
                "shapes": "rounded information panels",
                "texture": "restrained",
            },
        },
        "atmosphere": {
            "mood": "clear and professional",
            "visual_density": "medium",
            "contrast": "high legibility",
        },
        "constraints": {
            "preserve_content": True,
            "preserve_identity": True,
        },
    }


def test_visualize_adapter_declares_hybrid_roles_and_prompt_only_mode():
    adapter = create_visualize_adapter()
    assert adapter.target_id == "visualize"
    assert adapter.execution_mode == "prompt-only"
    assert any("Futuristic AI" in item for item in adapter.constraints)
    assert any("Modern Corporate" in item for item in adapter.constraints)


def test_default_policy_uses_hybrid_visual_roles():
    result = resolve_visualize_adapter(configuration())
    assert result.policy.central_module_style == "Futuristic AI"
    assert result.policy.surrounding_modules_style == "Modern Corporate"


def test_resolves_supported_and_partial_semantic_tokens():
    result = resolve_visualize_adapter(configuration())
    statuses = {item.path: item.status for item in result.capabilities.mappings}
    assert statuses["design_language.palette.primary"] == "Supported"
    assert statuses["design_language.typography.body"] == "Partial"
    assert statuses["atmosphere.mood"] == "Supported"


def test_undeclared_tokens_are_explicitly_unsupported():
    data = configuration()
    data["design_language"]["composition"]["unregistered_token"] = "do not drop"
    result = resolve_visualize_adapter(data)
    item = next(x for x in result.capabilities.mappings if x.path.endswith("unregistered_token"))
    assert item.status == "Unsupported"
    assert "No capability declaration" in item.rationale


def test_policy_can_accept_explicit_style_override_without_weakening_safeguards():
    policy = VisualizePolicy(
        central_module_style="Modern Corporate",
        surrounding_modules_style="Minimal Editorial",
    )
    validate_visualize_policy(policy)
    assert policy.central_module_style == "Modern Corporate"


@pytest.mark.parametrize("field", [
    "preserve_terminology", "preserve_facts", "preserve_numbers",
    "preserve_sequence", "preserve_caveats", "preserve_relationships",
    "prohibit_unsupported_claims", "prohibit_silent_omissions",
])
def test_mandatory_source_fidelity_safeguards_cannot_be_disabled(field):
    with pytest.raises(ValueError, match="cannot be disabled"):
        validate_visualize_policy(VisualizePolicy(**{field: False}))


def test_empty_style_role_is_rejected():
    with pytest.raises(ValueError, match="non-empty"):
        validate_visualize_policy(VisualizePolicy(central_module_style=""))


def test_non_policy_input_is_rejected():
    with pytest.raises(TypeError, match="VisualizePolicy"):
        validate_visualize_policy({"central_module_style": "neon"})
