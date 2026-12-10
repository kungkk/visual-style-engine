from visual_style_engine.qa import EvidenceRecord, evaluate_release_gate


def record(**overrides):
    values = dict(
        test_id="VS-01", requirement="Preset identity/version is correct",
        outcome="Pass", severity="Major", preset_id="modern-editorial-board",
        preset_version="1.0.0", schema_version=1,
        expected="1.0.0", observed="1.0.0",
        tested_at="2026-12-10T10:00:00+08:00",
    )
    values.update(overrides)
    return EvidenceRecord(**values)


def test_passing_required_evidence_opens_gate():
    result = evaluate_release_gate([record()], required_test_ids=["VS-01"])
    assert result.ready is True
    assert result.passed_count == 1
    assert result.blockers == ()


def test_critical_failure_is_hard_stop():
    result = evaluate_release_gate([record(outcome="Fail", severity="Critical")])
    assert result.ready is False
    assert any("Critical evidence is Fail" in item for item in result.blockers)


def test_major_blocked_and_not_run_are_hard_stops():
    for outcome in ("Blocked", "Not run"):
        result = evaluate_release_gate([record(outcome=outcome, severity="Major")])
        assert result.ready is False


def test_minor_failure_needs_rationale_and_can_be_accepted():
    invalid = evaluate_release_gate([record(outcome="Fail", severity="Minor")])
    assert invalid.ready is False
    accepted = evaluate_release_gate([
        record(outcome="Fail", severity="Minor", rationale="Cosmetic issue accepted; follow-up VS-11.")
    ])
    assert accepted.ready is True
    assert accepted.warnings


def test_not_applicable_requires_reason():
    result = evaluate_release_gate([record(outcome="N/A")], required_test_ids=["VS-01"])
    assert result.ready is False
    justified = evaluate_release_gate([
        record(outcome="N/A", rationale="No identity-bearing subject in this fixture.")
    ], required_test_ids=["VS-01"])
    assert justified.ready is True


def test_missing_required_test_blocks_gate():
    result = evaluate_release_gate([], required_test_ids=["VS-09"])
    assert result.ready is False
    assert "VS-09: required test evidence is missing" in result.blockers


def test_duplicate_test_ids_block_gate():
    result = evaluate_release_gate([record(), record(test_id="VS-01")])
    assert result.ready is False
    assert any("duplicate test_id" in item for item in result.blockers)


def test_invalid_timestamp_blocks_gate():
    result = evaluate_release_gate([record(tested_at="yesterday")])
    assert result.ready is False
    assert any("ISO-8601" in item for item in result.blockers)


def test_evidence_record_serializes_to_plain_data():
    item = record()
    payload = item.to_dict()
    assert payload["test_id"] == "VS-01"
    assert payload["outcome"] == "Pass"
