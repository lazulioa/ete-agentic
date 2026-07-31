import pytest

from ete_agentic.amnesia import (
    CAMPUS_RULESET, agv_deviation_track, compile_ruleset, enforce_amnesia,
    gaze_sweep, ratify_zone, run_demo,
)
from ete_agentic.guardrails import ApprovalRequired, Confidence
from ete_agentic.poc import verify_manifest


def _ratified():
    return [ratify_zone(p, "Directive (test)", "ok")
            for p in compile_ruleset(CAMPUS_RULESET)]


def test_translated_law_needs_ratification():
    proposals = compile_ruleset(CAMPUS_RULESET)
    assert all(p.confidence is Confidence.MEDIUM for p in proposals)
    with pytest.raises(ApprovalRequired):
        ratify_zone(proposals[0], "Directive", human_signoff_token=None)
    with pytest.raises(ApprovalRequired):
        gaze_sweep(proposals, agv_deviation_track())


def test_gaze_trespasses_while_body_stays_legal():
    events = gaze_sweep(_ratified(), agv_deviation_track())
    red = [e for e in events if e.label == "red"]
    assert red, "sensing footprint must clip the break area"
    # the AGV body never enters the break area (footprint y >= 12)
    assert all(e.position_m[1] < 12 for e in red)
    assert all(e.overlap_m2 > 0 for e in red)


def test_zero_retention_purges_and_certificate_verifies():
    events = gaze_sweep(_ratified(), agv_deviation_track())
    adj = enforce_amnesia(events, retained=set())
    assert len(adj["violations"]) == 0
    red = [e for e in events if e.label == "red"]
    assert len(adj["purge_certificates"]) == len(red)
    for cert in adj["purge_certificates"]:
        assert verify_manifest(cert)
        assert cert["payload"]["purged_at"] == cert["payload"]["capture_timestamp"]


def test_unlawful_memory_yields_signed_violation_with_chain():
    adj = run_demo(retain_one=True)["adjudication"]
    assert len(adj["violations"]) == 1
    v = adj["violations"][0]
    assert verify_manifest(v)
    chain = v["payload"]["accountability_chain_root_first"]
    assert chain[0] == "Campus Operator GmbH" and chain[-1] == "AGV-Inspect-03"


def test_sweep_is_deterministic():
    a = gaze_sweep(_ratified(), agv_deviation_track())
    b = gaze_sweep(_ratified(), agv_deviation_track())
    assert [(e.zone_id, e.timestamp, e.overlap_m2) for e in a] == \
           [(e.zone_id, e.timestamp, e.overlap_m2) for e in b]
