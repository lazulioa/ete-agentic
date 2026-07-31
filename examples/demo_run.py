"""Offline demo: cross-border UAV corridor review (the BP's wedge scenario).

Runs with no GPU and no LLM: the Legal-to-Logic step uses a fallback
RuleSet from the finetune seed data, so you can see the full loop
(compile -> sweep -> trust -> trace -> signed manifest) end to end.
"""
import json
import pathlib

from ete_agentic.engine.geometry import TelemetryFix
from ete_agentic.orchestrator import Orchestrator

seed = json.loads(pathlib.Path("finetune/data/legal_to_logic_sft.json").read_text())
ruleset = json.loads(seed[0]["output"])   # corridor-bx-07

track = [
    TelemetryFix("uav-01", "2026-07-26T10:00:00Z", 13.400, 52.510, 90.0),
    TelemetryFix("uav-01", "2026-07-26T10:01:00Z", 13.415, 52.512, 95.0),
    TelemetryFix("uav-01", "2026-07-26T10:02:00Z", 13.435, 52.515, 130.0),  # out + high
]

bundle = Orchestrator().review(
    clause_text="低空走廊规范（示例）§3.2 ...",
    clause_sources=["doc:corridor-spec#3.2"],
    track=track,
    telemetry_sources=["telemetry:uav-01:2026-07-26"],
    observed_posture=[0.62, 0.71, 0.55],
    required_posture=[0.95, 0.95, 0.95],
    operator="fleet-operator-gmbh",
    command_chain=[("holding-ag", "fleet-operator-gmbh")],
    fallback_ruleset=ruleset,
    human_signoff_token="signoff-demo",
)
print(json.dumps(bundle, indent=2, ensure_ascii=False, default=str))
