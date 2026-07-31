"""Orchestrator · 语义解释与编排中枢.

The BP's typical closed loop, end to end:

  intent -> Legal-to-Logic -> deterministic sandbox sweep -> trust reading
         -> guardrail checks -> Governance Graph trace -> signed manifest

Output is a C2PA-shaped evidence bundle any third party can re-run.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from .agents.core import (
    GovernanceGraphAgent,
    LegalToLogicAgent,
    TelemetrySandboxAgent,
    TrustRiskAgent,
)
from .engine.geometry import TelemetryFix
from .engine.signing import Ed25519Signer, Signer, signed_record
from .guardrails import approve_action
from .llm.client import LLMClient

CLAIM_GENERATOR = "ete-agentic/0.1"


class Orchestrator:
    def __init__(self, llm: LLMClient | None = None, signer: Signer | None = None):
        self.legal = LegalToLogicAgent(llm=llm)
        self.sandbox = TelemetrySandboxAgent()
        self.trust = TrustRiskAgent()
        self.governance = GovernanceGraphAgent()
        self.signer = signer or Ed25519Signer()

    def review(
        self,
        clause_text: str,
        clause_sources: list[str],
        track: list[TelemetryFix],
        telemetry_sources: list[str],
        observed_posture: list[float],
        required_posture: list[float],
        operator: str,
        command_chain: list[tuple[str, str]],
        fallback_ruleset: dict[str, Any] | None = None,
        human_signoff_token: str | None = None,
    ) -> dict[str, Any]:
        """One full compliance review. Returns the signed evidence bundle."""

        records: list[dict[str, Any]] = []

        # I · clause -> envelope
        compiled = self.legal.compile(clause_text, fallback_ruleset=fallback_ruleset)
        env = compiled.value
        records.append(signed_record(
            CLAIM_GENERATOR, "legal_to_logic.envelope",
            {"envelope_id": env.envelope_id, "instrument": env.source_instrument,
             "confidence": compiled.confidence.value, "note": compiled.note},
            self.signer, sources=clause_sources,
        ))

        # II · telemetry sweep (deterministic, rerun-verified)
        swept = self.sandbox.run(env, track)
        breaches = swept.value
        records.append(signed_record(
            CLAIM_GENERATOR, "sandbox.breach_sweep",
            {"envelope_id": env.envelope_id,
             "fixes_evaluated": len(track),
             "breaches": [asdict(b) for b in breaches],
             "confidence": swept.confidence.value,
             "rerun_digest": swept.note},
            self.signer, sources=telemetry_sources,
        ))

        # III · trust reading
        assessed = self.trust.assess(observed_posture, required_posture)
        reading = assessed.value
        records.append(signed_record(
            CLAIM_GENERATOR, "trust.posture_distance",
            {"metric": reading.metric, "distance": reading.distance,
             "risk_band": reading.risk_band,
             "observed_digest": reading.observed_digest,
             "required_digest": reading.required_digest,
             "confidence": assessed.confidence.value},
            self.signer,
            sources=[reading.observed_digest, reading.required_digest],
        ))

        # IV · accountability trace on the first breach, with action approval
        verdict = "compliant"
        if breaches:
            verdict = "breach"
            self.governance.bind(env.envelope_id, operator, command_chain)
            traced = self.governance.trace(breaches[0])
            approve_action("notify_regulator", human_signoff_token)  # Guardrail 04
            records.append(signed_record(
                CLAIM_GENERATOR, "governance.accountability_trace",
                {**traced.value, "confidence": traced.confidence.value},
                self.signer,
                sources=[r["digest"] for r in records],
            ))

        return {
            "claim_generator": CLAIM_GENERATOR,
            "verdict": verdict,
            "risk_band": reading.risk_band,
            "records": records,
        }
