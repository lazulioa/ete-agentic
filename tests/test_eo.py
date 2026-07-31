import pytest

from ete_agentic.eo import (
    audit_track, propose_envelopes, ratify, synthetic_samgeo_output,
)
from ete_agentic.guardrails import ApprovalRequired, Confidence
from ete_agentic.poc import verify_manifest


def _track():
    return [{"timestamp": f"t{i}", "agent_id": "uav-eo-01",
             "position_m": [x, 10.0, 60.0], "source": "edge:gw"}
            for i, x in enumerate(range(-120, 121, 30))]


def test_proposals_are_graded_medium_with_provenance():
    proposals = propose_envelopes(synthetic_samgeo_output(), provenance="samgeo3:img.tif")
    assert len(proposals) == 2
    assert all(p.confidence is Confidence.MEDIUM for p in proposals)
    assert all("samgeo3:img.tif#feature-" in p.value.provenance for p in proposals)
    assert not any(p.value.ratified for p in proposals)


def test_ratification_requires_signoff_and_upgrades_grade():
    proposal = propose_envelopes(synthetic_samgeo_output(), "samgeo3:img.tif")[0]
    with pytest.raises(ApprovalRequired):
        ratify(proposal, instrument="Directive §4.1", human_signoff_token=None)
    ratified = ratify(proposal, instrument="Directive §4.1", human_signoff_token="ok")
    assert ratified.confidence is Confidence.HIGH
    assert ratified.value.zone.instrument == "Directive §4.1"


def test_unratified_envelope_is_refused_and_ratified_audit_signs():
    proposal = propose_envelopes(synthetic_samgeo_output(), "samgeo3:img.tif")[0]
    with pytest.raises(ApprovalRequired):
        audit_track(proposal, _track())
    ratified = ratify(proposal, instrument="Directive §4.1", human_signoff_token="ok")
    result = audit_track(ratified, _track())
    assert result["breaches"] > 0
    assert verify_manifest(result["manifest"])
    assert "samgeo3:img.tif#feature-0" in result["manifest"]["sources"]
