"""Structured QA evidence records and fail-closed release-gate evaluation."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Iterable, Literal

Outcome = Literal["Pass", "Fail", "Blocked", "Not run", "N/A"]
Severity = Literal["Critical", "Major", "Minor", "Informational"]
_OUTCOMES = {"Pass", "Fail", "Blocked", "Not run", "N/A"}
_SEVERITIES = {"Critical", "Major", "Minor", "Informational"}
_HARD_STOP_SEVERITIES = {"Critical", "Major"}


@dataclass(frozen=True)
class EvidenceRecord:
    """One immutable test-evidence observation; source facts are not inferred."""

    test_id: str
    requirement: str
    outcome: Outcome
    severity: Severity
    preset_id: str
    preset_version: str
    schema_version: int
    expected: str
    observed: str
    target: str | None = None
    adapter_id: str | None = None
    adapter_version: str | None = None
    environment: str | None = None
    fixture_ref: str | None = None
    evidence_ref: str | None = None
    reviewer: str | None = None
    tested_at: str | None = None
    defect_ref: str | None = None
    rationale: str | None = None

    def validate(self) -> tuple[str, ...]:
        errors: list[str] = []
        for name in ("test_id", "requirement", "preset_id", "preset_version", "expected", "observed"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{name} must be a non-empty string")
        if self.outcome not in _OUTCOMES:
            errors.append(f"outcome must be one of {sorted(_OUTCOMES)}")
        if self.severity not in _SEVERITIES:
            errors.append(f"severity must be one of {sorted(_SEVERITIES)}")
        if not isinstance(self.schema_version, int) or isinstance(self.schema_version, bool) or self.schema_version < 1:
            errors.append("schema_version must be a positive integer")
        if self.outcome == "N/A" and not (self.rationale and self.rationale.strip()):
            errors.append("N/A evidence requires a rationale")
        if self.outcome == "Fail" and self.severity in {"Minor", "Informational"} and not (self.rationale and self.rationale.strip()):
            errors.append("accepted non-blocking failure requires a rationale")
        if self.tested_at:
            try:
                datetime.fromisoformat(self.tested_at.replace("Z", "+00:00"))
            except ValueError:
                errors.append("tested_at must be an ISO-8601 timestamp")
        return tuple(errors)

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serializable representation."""
        return asdict(self)


@dataclass(frozen=True)
class ReleaseGateResult:
    ready: bool
    record_count: int
    passed_count: int
    failed_count: int
    blocked_count: int
    not_run_count: int
    not_applicable_count: int
    blockers: tuple[str, ...] = field(default_factory=tuple)
    warnings: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def evaluate_release_gate(
    records: Iterable[EvidenceRecord],
    *,
    required_test_ids: Iterable[str] = (),
) -> ReleaseGateResult:
    """Evaluate evidence without allowing scores to override hard-stop defects.

    Critical/Major Fail, Blocked, or Not run evidence blocks release. Invalid
    records block release. Required test IDs must have a Pass or justified N/A.
    Minor/Informational failures may be accepted only with a recorded rationale.
    """
    items = tuple(records)
    blockers: list[str] = []
    warnings: list[str] = []
    seen: set[str] = set()

    for index, record in enumerate(items):
        label = record.test_id if isinstance(record.test_id, str) and record.test_id else f"record[{index}]"
        errors = record.validate()
        if errors:
            blockers.extend(f"{label}: {error}" for error in errors)
            continue
        if record.test_id in seen:
            blockers.append(f"{label}: duplicate test_id")
        seen.add(record.test_id)

        if record.severity in _HARD_STOP_SEVERITIES and record.outcome in {"Fail", "Blocked", "Not run"}:
            blockers.append(f"{label}: {record.severity} evidence is {record.outcome}")
        elif record.outcome == "Fail":
            warnings.append(f"{label}: accepted {record.severity} failure — {record.rationale}")
        elif record.outcome == "Blocked":
            blockers.append(f"{label}: test is Blocked")

    for test_id in sorted(set(required_test_ids) - seen):
        blockers.append(f"{test_id}: required test evidence is missing")
    by_id = {r.test_id: r for r in items if isinstance(r.test_id, str)}
    for test_id in sorted(set(required_test_ids) & seen):
        record = by_id[test_id]
        if record.outcome not in {"Pass", "N/A"}:
            blockers.append(f"{test_id}: required test must Pass or be justified N/A")

    counts = {outcome: sum(r.outcome == outcome for r in items) for outcome in _OUTCOMES}
    return ReleaseGateResult(
        ready=not blockers,
        record_count=len(items),
        passed_count=counts["Pass"],
        failed_count=counts["Fail"],
        blocked_count=counts["Blocked"],
        not_run_count=counts["Not run"],
        not_applicable_count=counts["N/A"],
        blockers=tuple(dict.fromkeys(blockers)),
        warnings=tuple(warnings),
    )
