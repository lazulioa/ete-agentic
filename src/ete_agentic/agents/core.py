"""The four agents · 四大核心智能体.

I    Legal-to-Logic         法律契约解析      clause -> RuleSet JSON
II   Telemetry & Sandbox    遥测监控与沙箱    raw telemetry -> breach events
III  Trust & Risk           信任度量与风险    postures -> signed trust reading
IV   Governance Graph       问责追溯与图谱    breach -> named accountable party

Each agent that uses the LLM uses it for translation only, and each carries
a deterministic fallback so the full pipeline runs offline (demo mode, CI).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import networkx as nx

from ..engine.distance import TrustReading, posture_distance
from ..engine.geometry import BreachEvent, RegulatoryEnvelope, TelemetryFix, sweep
from ..guardrails import Confidence, Graded, rerun_consistent
from ..llm.client import LLMClient

# ---------------------------------------------------------------- I · Legal-to-Logic

LEGAL_TO_LOGIC_PROMPT = (
    "Translate the following legal or regulatory clause into a RuleSet JSON with keys: "
    "envelope_id (slug), source_instrument (citation), "
    "envelope {geometry (GeoJSON Polygon, WGS84 lon/lat), altitude_band_m [min, max|null]}, "
    "rules (object of named constraints), ambiguity_notes (array of strings)."
)


@dataclass
class LegalToLogicAgent:
    llm: LLMClient | None = None

    def compile(self, clause_text: str, fallback_ruleset: dict[str, Any] | None = None) -> Graded:
        """Clause text -> validated RegulatoryEnvelope.

        The LLM proposes the RuleSet; the deterministic engine validates it
        by constructing the envelope. Validation failure keeps the grade at
        LOW and surfaces the error rather than hiding it (Guardrail 03).
        """
        if self.llm is not None:
            ruleset = self.llm.translate(LEGAL_TO_LOGIC_PROMPT, clause_text)
            note = "llm translation"
        elif fallback_ruleset is not None:
            ruleset = fallback_ruleset
            note = "offline fallback ruleset"
        else:
            raise ValueError("No LLM configured and no fallback ruleset provided.")

        try:
            env = RegulatoryEnvelope.from_ruleset(ruleset)
        except Exception as exc:  # surfaced, never swallowed
            return Graded(value={"ruleset": ruleset, "error": str(exc)},
                          confidence=Confidence.LOW,
                          note=f"{note}; envelope construction failed")
        conf = Confidence.HIGH if not ruleset.get("ambiguity_notes") else Confidence.MEDIUM
        return Graded(value=env, confidence=conf, note=note)


# ------------------------------------------------------ II · Telemetry & Sandbox

@dataclass
class TelemetrySandboxAgent:
    """Ingests raw telemetry into the real-time sandbox and detects breaches."""

    def run(self, env: RegulatoryEnvelope, track: list[TelemetryFix]) -> Graded:
        graded = rerun_consistent(lambda: sweep(env, track))   # Guardrail 02
        return graded


# --------------------------------------------------------- III · Trust & Risk

@dataclass
class TrustRiskAgent:
    def assess(self, observed: list[float], required: list[float]) -> Graded:
        graded = rerun_consistent(lambda: posture_distance(observed, required))
        reading: TrustReading = graded.value
        return Graded(value=reading, confidence=Confidence.DETERMINISTIC,
                      note=f"risk band {reading.risk_band} · d={reading.distance:.4f}")


# ------------------------------------------------------ IV · Governance Graph

@dataclass
class GovernanceGraphAgent:
    """Accountability graph: constraints bound to named parties; breaches traced
    through guarantees and command chains to a responsible subject."""

    graph: nx.DiGraph = field(default_factory=nx.DiGraph)

    def bind(self, envelope_id: str, operator: str, chain: list[tuple[str, str]]) -> None:
        """Register who operates under an envelope and the command chain above them.

        `chain` edges point from supervisor to supervised, ending at operator.
        """
        self.graph.add_node(envelope_id, kind="constraint")
        self.graph.add_node(operator, kind="party")
        self.graph.add_edge(envelope_id, operator, relation="binds")
        for upper, lower in chain:
            self.graph.add_edge(upper, lower, relation="commands")

    def trace(self, breach: BreachEvent) -> Graded:
        """Breach -> ordered accountability chain, root first."""
        def _compute() -> dict[str, Any]:
            operators = [
                v for _, v in self.graph.out_edges(breach.envelope_id)
                if self.graph.nodes[v].get("kind") == "party"
            ]
            chains = []
            for op in operators:
                ancestors = nx.ancestors(self.graph, op) - {breach.envelope_id}
                ordered = [n for n in nx.topological_sort(self.graph) if n in ancestors]
                chains.append({"operator": op, "command_chain": ordered})
            return {
                "envelope_id": breach.envelope_id,
                "instrument": breach.source_instrument,
                "breach_kind": breach.kind,
                "breach_timestamp": breach.fix.timestamp,
                "accountable": chains,
            }
        return rerun_consistent(_compute)
