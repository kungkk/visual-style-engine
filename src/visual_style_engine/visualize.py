"""Concrete /visualize target adapter policy and capability mapping.

The adapter applies the existing hybrid infographic design contract while
keeping content-preservation safeguards mandatory. It creates prompt-level
mapping receipts only; it does not generate or inspect rendered images.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Mapping

from .adapter import (
    AdapterPath,
    AdapterResolution,
    TargetAdapter,
    resolve_adapter,
    validate_adapter,
)


@dataclass(frozen=True)
class VisualizePolicy:
    """Per-run visual roles and non-optional source-fidelity safeguards."""

    central_module_style: str = "Futuristic AI"
    surrounding_modules_style: str = "Modern Corporate"
    preserve_terminology: bool = True
    preserve_facts: bool = True
    preserve_numbers: bool = True
    preserve_sequence: bool = True
    preserve_caveats: bool = True
    preserve_relationships: bool = True
    prohibit_unsupported_claims: bool = True
    prohibit_silent_omissions: bool = True


@dataclass(frozen=True)
class VisualizeAdapterResolution:
    """Prompt-level /visualize capability result and its policy receipt."""

    capabilities: AdapterResolution
    policy: VisualizePolicy
    mandatory_constraints: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "capabilities": self.capabilities.to_dict(),
            "policy": asdict(self.policy),
            "mandatory_constraints": list(self.mandatory_constraints),
        }


MANDATORY_CONSTRAINTS = (
    "Preserve source terminology, facts, and numeric values.",
    "Preserve ordered steps, causal sequence, and relationships.",
    "Retain material caveats and qualifications.",
    "Do not add unsupported claims or silently omit source content.",
    "Keep Futuristic AI styling within the central/core module by default.",
    "Keep surrounding modules in Modern Corporate styling by default.",
)

_VISUALIZE_PATHS = (
    AdapterPath("design_language.typography.heading", "Supported", "Prompt-level heading hierarchy; rendered text still requires inspection."),
    AdapterPath("design_language.typography.body", "Partial", "Body typography can be described, but exact font rendering is not guaranteed."),
    AdapterPath("design_language.typography.hierarchy", "Supported", "Semantic title, section, and body hierarchy maps to prompt instructions."),
    AdapterPath("design_language.palette.primary", "Supported", "Primary palette direction maps to prompt instructions; exact pixel values are not guaranteed."),
    AdapterPath("design_language.palette.secondary", "Supported", "Secondary palette direction maps to prompt instructions."),
    AdapterPath("design_language.palette.accent", "Supported", "Accent palette direction maps to prompt instructions."),
    AdapterPath("design_language.palette.background", "Supported", "Background treatment maps to prompt instructions."),
    AdapterPath("design_language.composition.grid", "Supported", "Grid and alignment map to prompt-level composition instructions."),
    AdapterPath("design_language.composition.balance", "Supported", "Visual balance maps to prompt-level composition instructions."),
    AdapterPath("design_language.composition.whitespace", "Supported", "Whitespace maps to prompt-level composition instructions."),
    AdapterPath("design_language.imagery.treatment", "Supported", "Illustration and imagery treatment map to prompt instructions."),
    AdapterPath("design_language.imagery.framing", "Supported", "Image framing maps to prompt instructions."),
    AdapterPath("design_language.imagery.layering", "Supported", "Image layering maps to prompt instructions."),
    AdapterPath("design_language.graphic_elements.borders", "Supported", "Panel borders map to prompt instructions."),
    AdapterPath("design_language.graphic_elements.shapes", "Supported", "Diagram and card shapes map to prompt instructions."),
    AdapterPath("design_language.graphic_elements.texture", "Partial", "Texture can be described but fine detail is renderer-dependent."),
    AdapterPath("atmosphere.mood", "Supported", "Overall mood maps to prompt instructions."),
    AdapterPath("atmosphere.visual_density", "Supported", "Information density maps to prompt instructions."),
    AdapterPath("atmosphere.contrast", "Supported", "Contrast direction maps to prompt instructions."),
)


def create_visualize_adapter() -> TargetAdapter:
    """Return the versioned prompt-only capability profile for /visualize."""
    adapter = TargetAdapter(
        adapter_id="visualize-hybrid-infographic",
        adapter_version="1.0.0",
        target_id="visualize",
        execution_mode="prompt-only",
        paths=_VISUALIZE_PATHS,
        constraints=MANDATORY_CONSTRAINTS,
        evidence=(
            "Notion Skill: Hybrid Infographic Design — /visualize (page 4309ec37-4d01-8130-af93-ccdbb4c39ab0).",
            "Capability classifications are prompt-level contracts, not measured renderer guarantees.",
        ),
        qa_profile=(
            "VIS-01 hybrid role separation",
            "VIS-02 source terminology and facts preserved",
            "VIS-03 numeric values and sequence preserved",
            "VIS-04 caveats and relationships preserved",
            "VIS-05 unsupported claims and silent omissions prevented",
            "VIS-06 rendered text and layout inspected",
        ),
    )
    validate_adapter(adapter)
    return adapter


def validate_visualize_policy(policy: VisualizePolicy) -> None:
    """Allow explicit style-role changes, but never weaken source safeguards."""
    if not isinstance(policy, VisualizePolicy):
        raise TypeError("policy must be a VisualizePolicy.")
    for name in ("central_module_style", "surrounding_modules_style"):
        value = getattr(policy, name)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name} must be a non-empty style description.")
    safeguards = (
        "preserve_terminology",
        "preserve_facts",
        "preserve_numbers",
        "preserve_sequence",
        "preserve_caveats",
        "preserve_relationships",
        "prohibit_unsupported_claims",
        "prohibit_silent_omissions",
    )
    weakened = [name for name in safeguards if getattr(policy, name) is not True]
    if weakened:
        raise ValueError(
            "Mandatory source-fidelity safeguards cannot be disabled: "
            + ", ".join(weakened)
        )


def resolve_visualize_adapter(
    configuration: Mapping[str, Any],
    policy: VisualizePolicy = VisualizePolicy(),
) -> VisualizeAdapterResolution:
    """Resolve visual tokens for /visualize and attach validated policy.

    The current default uses Futuristic AI for the central/core module and
    Modern Corporate for surrounding modules. A caller may supply a deliberate
    per-run style-role override, but source-fidelity safeguards remain locked.
    """
    validate_visualize_policy(policy)
    adapter = create_visualize_adapter()
    capability_result = resolve_adapter(configuration, adapter)
    return VisualizeAdapterResolution(
        capabilities=capability_result,
        policy=policy,
        mandatory_constraints=MANDATORY_CONSTRAINTS,
    )
