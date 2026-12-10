"""Target adapter capability contracts and explicit mapping receipts.

This module classifies semantic token paths for a target. It does not execute
an application, render an image, or claim that a target accepted a setting.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Literal, Mapping

ExecutionMode = Literal["prompt-only", "instruction-only", "executable"]
MappingStatus = Literal["Supported", "Partial", "Unsupported", "Not applicable"]


@dataclass(frozen=True)
class AdapterPath:
    """A declared semantic path and its target capability."""

    path: str
    status: MappingStatus
    rationale: str


@dataclass(frozen=True)
class TargetAdapter:
    """Versioned target capability declaration; evidence is caller supplied."""

    adapter_id: str
    adapter_version: str
    target_id: str
    execution_mode: ExecutionMode
    paths: tuple[AdapterPath, ...]
    constraints: tuple[str, ...] = ()
    evidence: tuple[str, ...] = ()
    qa_profile: tuple[str, ...] = ()


@dataclass(frozen=True)
class TokenMapping:
    """Resolution status for one semantic token; not an execution receipt."""

    path: str
    value: str
    status: MappingStatus
    rationale: str


@dataclass(frozen=True)
class AdapterResolution:
    """Explicit capability mapping for a target and semantic configuration."""

    adapter_id: str
    adapter_version: str
    target_id: str
    execution_mode: ExecutionMode
    mappings: tuple[TokenMapping, ...]
    not_applicable_paths: tuple[str, ...]
    constraints: tuple[str, ...]
    evidence: tuple[str, ...]
    qa_profile: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _semantic_leaves(value: Mapping[str, Any], prefix: str = "") -> list[tuple[str, str]]:
    leaves: list[tuple[str, str]] = []
    for key in sorted(value):
        item = value[key]
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(item, Mapping):
            leaves.extend(_semantic_leaves(item, path))
        elif (prefix.startswith("design_language.") or prefix == "atmosphere") and isinstance(item, str) and item.strip():
            leaves.append((path, item))
    return leaves


def validate_adapter(adapter: TargetAdapter) -> None:
    """Fail closed on malformed or ambiguous adapter declarations."""
    if not isinstance(adapter, TargetAdapter):
        raise TypeError("adapter must be a TargetAdapter.")
    for field_name in ("adapter_id", "adapter_version", "target_id"):
        value = getattr(adapter, field_name)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} must be a non-empty string.")
    if adapter.execution_mode not in {"prompt-only", "instruction-only", "executable"}:
        raise ValueError("Unsupported adapter execution_mode.")
    if not isinstance(adapter.paths, tuple):
        raise ValueError("paths must be a tuple of AdapterPath records.")
    seen: set[str] = set()
    for item in adapter.paths:
        if not isinstance(item, AdapterPath):
            raise ValueError("paths must contain AdapterPath records.")
        parts = item.path.split(".") if isinstance(item.path, str) else []
        if not parts or any(not part.strip() for part in parts):
            raise ValueError("Adapter path must be a non-empty dotted path.")
        if parts[0] not in {"design_language", "atmosphere"} or len(parts) < 2:
            raise ValueError("Adapter paths must target design_language or atmosphere leaves.")
        if item.path in seen:
            raise ValueError(f"Duplicate adapter path: {item.path}.")
        seen.add(item.path)
        if item.status not in {"Supported", "Partial", "Unsupported", "Not applicable"}:
            raise ValueError(f"Invalid mapping status for {item.path}.")
        if not isinstance(item.rationale, str) or not item.rationale.strip():
            raise ValueError(f"Rationale is required for {item.path}.")
    for field_name in ("constraints", "evidence", "qa_profile"):
        values = getattr(adapter, field_name)
        if not isinstance(values, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in values
        ):
            raise ValueError(f"{field_name} must be a tuple of non-empty strings.")


def resolve_adapter(
    configuration: Mapping[str, Any],
    adapter: TargetAdapter,
) -> AdapterResolution:
    """Classify semantic leaf tokens against explicit adapter capabilities.

    Missing capability declarations are reported as Unsupported rather than
    silently dropped. No target execution is performed.
    """
    validate_adapter(adapter)
    if not isinstance(configuration, Mapping):
        raise TypeError("configuration must be a mapping.")

    declarations = {item.path: item for item in adapter.paths}
    leaves: list[tuple[str, str]] = []
    for section in ("design_language", "atmosphere"):
        value = configuration.get(section, {})
        if value is None:
            continue
        if not isinstance(value, Mapping):
            raise ValueError(f"{section} must be a mapping.")
        leaves.extend(_semantic_leaves(value, section))

    mappings: list[TokenMapping] = []
    for path, value in sorted(leaves):
        declaration = declarations.get(path)
        if declaration is None:
            mappings.append(TokenMapping(
                path=path,
                value=value,
                status="Unsupported",
                rationale="No capability declaration exists for this semantic path.",
            ))
        else:
            mappings.append(TokenMapping(
                path=path,
                value=value,
                status=declaration.status,
                rationale=declaration.rationale,
            ))

    not_applicable = tuple(sorted(
        path for path, item in declarations.items()
        if item.status == "Not applicable" and path not in {p for p, _ in leaves}
    ))
    return AdapterResolution(
        adapter_id=adapter.adapter_id,
        adapter_version=adapter.adapter_version,
        target_id=adapter.target_id,
        execution_mode=adapter.execution_mode,
        mappings=tuple(mappings),
        not_applicable_paths=not_applicable,
        constraints=adapter.constraints,
        evidence=adapter.evidence,
        qa_profile=adapter.qa_profile,
    )
