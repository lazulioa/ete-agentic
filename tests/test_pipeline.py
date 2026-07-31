import json
import pathlib

from ete_agentic.engine.geometry import TelemetryFix
from ete_agentic.orchestrator import Orchestrator

RULESET = json.loads(
    json.loads(pathlib.Path("finetune/data/legal_to_logic_sft.json").read_text())[0]["output"]
)


def _track(inside: bool):
    lon = 13.40 if inside else 13.50
    return [TelemetryFix("uav-01", f"2026-07-26T10:0{i}:00Z", lon, 52.51, 90.0) for i in range(3)]


def test_compliant_run_produces_signed_records():
    bundle = Orchestrator().review(
        clause_text="(offline)", clause_sources=["doc:corridor-spec#3.2"],
        track=_track(inside=True), telemetry_sources=["telemetry:uav-01"],
        observed_posture=[0.9, 0.95, 0.92], required_posture=[0.95, 0.95, 0.95],
        operator="fleet-operator-gmbh", command_chain=[("holding-ag", "fleet-operator-gmbh")],
        fallback_ruleset=RULESET,
    )
    assert bundle["verdict"] == "compliant"
    assert all("signature" in r and r["sources"] for r in bundle["records"])


def test_breach_traces_accountability_with_signoff():
    bundle = Orchestrator().review(
        clause_text="(offline)", clause_sources=["doc:corridor-spec#3.2"],
        track=_track(inside=False), telemetry_sources=["telemetry:uav-01"],
        observed_posture=[0.5, 0.6, 0.4], required_posture=[0.95, 0.95, 0.95],
        operator="fleet-operator-gmbh", command_chain=[("holding-ag", "fleet-operator-gmbh")],
        fallback_ruleset=RULESET, human_signoff_token="signoff-demo",
    )
    assert bundle["verdict"] == "breach"
    labels = [r["assertion"] for r in bundle["records"]]
    assert "governance.accountability_trace" in labels


def test_breach_without_signoff_is_blocked():
    import pytest
    from ete_agentic.guardrails import ApprovalRequired
    with pytest.raises(ApprovalRequired):
        Orchestrator().review(
            clause_text="(offline)", clause_sources=["doc:corridor-spec#3.2"],
            track=_track(inside=False), telemetry_sources=["telemetry:uav-01"],
            observed_posture=[0.5], required_posture=[0.95],
            operator="fleet-operator-gmbh", command_chain=[("holding-ag", "fleet-operator-gmbh")],
            fallback_ruleset=RULESET,
        )
