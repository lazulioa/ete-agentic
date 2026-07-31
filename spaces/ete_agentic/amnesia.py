"""Spatial Amnesia · 空间失忆 · The Architecture of Forgetting.

Berlin Science Week demo core, engineered on the ÉTÈ principle: the
model translates, the deterministic engine computes, every record is
signed. This module adds the memory dimension: space as a hard drive
that the law obliges to forget.

Scenario (Terra Forum): a sustainable precision manufacturing campus
with three ratified memory zones:

  green  · logistics corridor   full capture permitted, 72 h retention
  red    · employee break area  spatial amnesia, 0 s retention
  yellow · R&D prototyping lab  capture permitted, local-only + masking

An inspection AGV with a 360-degree camera deviates around a fallen
pallet; its sensing footprint clips the break-area glass wall. The
engine detects the capture geometrically, computes the purge obligation
from the ratified retention policy, executes the purge, and signs an
amnesia certificate: cryptographic proof of forgetting that any third
party can verify. Retention beyond the deadline produces a signed
violation manifest with a named accountability chain instead.

Legal anchors are carried as citations on each policy (GDPR Art. 5(1)(e)
storage limitation, Art. 17 right to erasure; AI Act workplace
provisions; labeled illustrative in the demo ruleset). The LLM's only
role is upstream: translating those clauses into the RuleSet JSON this
module compiles. It proposes; people ratify; the engine enforces.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from typing import Any, Iterator

from shapely.geometry import Point, shape

from .engine.signing import Ed25519Signer, Signer, signed_record
from .guardrails import ApprovalRequired, Confidence, Graded
from .poc import RestrictedZone

CLAIM_GENERATOR = "ete-agentic/spatial-amnesia/0.1"


# ------------------------------------------------------------------ ruleset
# The shape Agent I (Legal-to-Logic) emits. Kept as a module constant so
# the demo runs offline and the finetune dataset has a target schema.

CAMPUS_RULESET: dict[str, Any] = {
    "ruleset_id": "campus-memory-v1",
    "source_instrument": "GDPR Art. 5(1)(e), Art. 17; AI Act workplace "
                         "monitoring provisions (illustrative compilation)",
    "zones": [
        {
            "zone_id": "logistics-corridor",
            "label": "green",
            "geometry": {"type": "Polygon", "coordinates": [[
                [-100, -10], [100, -10], [100, 10], [-100, 10], [-100, -10]]]},
            "retention_seconds": 259200,
            "processing": "full capture permitted for routing optimization",
            "legal_basis": "legitimate interest; machine-cooperation area",
        },
        {
            "zone_id": "employee-break-area",
            "label": "red",
            "geometry": {"type": "Polygon", "coordinates": [[
                [-20, 12], [20, 12], [20, 40], [-20, 40], [-20, 12]]]},
            "retention_seconds": 0,
            "processing": "spatial amnesia: immediate destruction on capture",
            "legal_basis": "GDPR Art. 17; works-council agreement: "
                           "physical privacy refuge",
        },
        {
            "zone_id": "rnd-prototyping-lab",
            "label": "yellow",
            "geometry": {"type": "Polygon", "coordinates": [[
                [40, 12], [90, 12], [90, 50], [40, 50], [40, 12]]]},
            "retention_seconds": 259200,
            "processing": "local-only; on-device masking of faces and devices; "
                          "no cloud upload",
            "legal_basis": "trade-secret protection; data-sovereignty clause",
        },
    ],
}


# ------------------------------------------------------------------- zones

@dataclass(frozen=True)
class CapturePolicy:
    retention_seconds: float
    processing: str
    legal_basis: str


@dataclass(frozen=True)
class MemoryZone:
    """A ratifiable zone whose geometry carries a data-retention policy."""

    zone: RestrictedZone
    policy: CapturePolicy
    label: str
    provenance: str
    ratified: bool = False


def compile_ruleset(ruleset: dict[str, Any]) -> list[Graded]:
    """RuleSet JSON -> graded MemoryZone proposals (Guardrails 01 + 03).

    Model-translated law enters at Confidence.MEDIUM with provenance and
    stays unenforceable until a person ratifies it.
    """
    proposals: list[Graded] = []
    for z in ruleset["zones"]:
        geom = shape(z["geometry"])
        c = geom.centroid
        zone = RestrictedZone(
            zone_id=z["zone_id"],
            instrument="(unratified: translated law, no legal force)",
            footprint=geom,
            min_alt_m=0.0,
            max_alt_m=float("inf"),
            core_xyz=(c.x, c.y, 0.0),
        )
        proposals.append(Graded(
            value=MemoryZone(
                zone=zone,
                policy=CapturePolicy(
                    retention_seconds=float(z["retention_seconds"]),
                    processing=z["processing"],
                    legal_basis=z["legal_basis"],
                ),
                label=z["label"],
                provenance=f"{ruleset['ruleset_id']}#{z['zone_id']}",
            ),
            confidence=Confidence.MEDIUM,
            note="translated ruleset; requires ratification before enforcement",
        ))
    return proposals


def ratify_zone(
    proposal: Graded, instrument: str, human_signoff_token: str | None
) -> Graded:
    """Guardrail 04: retention law is bound to geometry by a person."""
    if not human_signoff_token:
        raise ApprovalRequired(
            "Guardrail 04 (行动审批): ratifying a memory zone requires a "
            "human sign-off token."
        )
    mz: MemoryZone = proposal.value
    ratified = replace(mz, ratified=True,
                       zone=replace(mz.zone, instrument=instrument))
    return Graded(value=ratified, confidence=Confidence.HIGH,
                  note=f"ratified; geometry provenance {mz.provenance}")


# --------------------------------------------------------------- gaze sweep

@dataclass(frozen=True)
class CaptureEvent:
    """The machine gaze touched a memory zone: data now exists."""

    zone_id: str
    label: str
    agent_id: str
    timestamp: str                    # ISO 8601, verbatim evidence
    position_m: tuple[float, float]
    overlap_m2: float
    policy: CapturePolicy
    provenance: str

    def purge_deadline(self) -> str:
        t = datetime.fromisoformat(self.timestamp)
        return (t + timedelta(seconds=self.policy.retention_seconds)).isoformat()

    def data_digest(self) -> str:
        import hashlib
        raw = json.dumps(
            [self.zone_id, self.agent_id, self.timestamp, self.position_m],
            sort_keys=True, default=str).encode()
        return "sha256:" + hashlib.sha256(raw).hexdigest()


def gaze_sweep(
    zones: list[Graded],
    track: Iterator[dict[str, Any]] | list[dict[str, Any]],
    sensing_radius_m: float = 6.0,
) -> list[CaptureEvent]:
    """Deterministic sweep of a 360-degree sensing footprint over ratified
    memory zones. The body may stay legal while the gaze trespasses:
    capture is decided by frustum-zone intersection, not by presence.

    Refuses unratified zones: translated law has no force until signed.
    """
    for g in zones:
        if not g.value.ratified:
            raise ApprovalRequired(
                f"Refusing to sweep against unratified zone "
                f"'{g.value.zone.zone_id}'."
            )
    events: list[CaptureEvent] = []
    for fix in track:
        x, y = fix["position_m"][0], fix["position_m"][1]
        footprint = Point(x, y).buffer(sensing_radius_m, quad_segs=16)
        for g in zones:
            mz: MemoryZone = g.value
            overlap = footprint.intersection(mz.zone.footprint)
            if overlap.is_empty:
                continue
            events.append(CaptureEvent(
                zone_id=mz.zone.zone_id, label=mz.label,
                agent_id=fix["agent_id"], timestamp=fix["timestamp"],
                position_m=(x, y), overlap_m2=round(float(overlap.area), 3),
                policy=mz.policy, provenance=mz.provenance,
            ))
    return events


# ---------------------------------------------------- forgetting, as evidence

def purge_certificate(
    event: CaptureEvent,
    signer: Signer,
    purged_at: str,
    sources: list[str],
) -> dict[str, Any]:
    """Proof of forgetting: a signed record that specific captured data
    was destroyed under a named legal basis. The Right to be Forgotten
    becomes a verifiable event instead of a policy PDF."""
    return signed_record(
        CLAIM_GENERATOR, "memory.purge_certificate",
        {
            "zone_id": event.zone_id,
            "agent_id": event.agent_id,
            "capture_timestamp": event.timestamp,
            "capture_overlap_m2": event.overlap_m2,
            "data_digest_destroyed": event.data_digest(),
            "retention_seconds": event.policy.retention_seconds,
            "purge_deadline": event.purge_deadline(),
            "purged_at": purged_at,
            "legal_basis": event.policy.legal_basis,
        },
        signer, sources=sources,
    )


def retention_violation(
    event: CaptureEvent,
    signer: Signer,
    observed_at: str,
    chain: list[str],
    sources: list[str],
) -> dict[str, Any]:
    """Unlawful memory: data alive past its purge deadline. Signed, with
    the accountability chain bound in (Agent IV semantics)."""
    return signed_record(
        CLAIM_GENERATOR, "memory.retention_violation",
        {
            "zone_id": event.zone_id,
            "agent_id": event.agent_id,
            "capture_timestamp": event.timestamp,
            "purge_deadline": event.purge_deadline(),
            "observed_still_retained_at": observed_at,
            "data_digest": event.data_digest(),
            "legal_basis_breached": event.policy.legal_basis,
            "accountability_chain_root_first": chain,
        },
        signer, sources=sources,
    )


def enforce_amnesia(
    events: list[CaptureEvent],
    signer: Signer | None = None,
    now: datetime | None = None,
    retained: set[str] | None = None,
    chain: list[str] = ("Campus Operator GmbH", "Facility Ops · Shift B",
                        "AGV-Inspect-03"),
) -> dict[str, Any]:
    """Adjudicate every capture against its retention policy.

    `retained` holds data digests an operator failed to purge (the
    counterfactual, for the violation half of the demo). Zero-retention
    captures purge immediately; everything else records its obligation.
    """
    signer = signer or Ed25519Signer()
    now = now or datetime.now(timezone.utc)
    certificates, obligations, violations = [], [], []
    for e in events:
        src = [e.provenance, f"telemetry:{e.agent_id}@{e.timestamp}"]
        if e.data_digest() in (retained or set()):
            violations.append(retention_violation(
                e, signer, now.isoformat(), list(chain), src))
        elif e.policy.retention_seconds == 0:
            certificates.append(purge_certificate(
                e, signer, purged_at=e.timestamp, sources=src))
        else:
            obligations.append({
                "zone_id": e.zone_id, "data_digest": e.data_digest(),
                "purge_deadline": e.purge_deadline(),
                "processing": e.policy.processing,
            })
    return {"claim_generator": CLAIM_GENERATOR,
            "captures": len(events),
            "purge_certificates": certificates,
            "retention_obligations": obligations,
            "violations": violations}


# --------------------------------------------------------------------- demo

def agv_deviation_track() -> list[dict[str, Any]]:
    """AGV-Inspect-03 eastbound in the corridor; a fallen pallet forces a
    northward deviation whose sensing footprint clips the break area."""
    t0 = datetime(2026, 11, 5, 10, 0, 0, tzinfo=timezone.utc)
    fixes = []
    for i, x in enumerate(range(-60, 61, 8)):
        y = 7.0 if -12 <= x <= 12 else 0.0        # the deviation
        fixes.append({
            "timestamp": (t0 + timedelta(seconds=2 * i)).isoformat(),
            "agent_id": "AGV-Inspect-03",
            "position_m": [float(x), y, 0.0],
            "source": "edge-endpoint:campus-gw-01",
        })
    return fixes


def run_demo(retain_one: bool = True) -> dict[str, Any]:
    proposals = compile_ruleset(CAMPUS_RULESET)
    zones = [ratify_zone(p, CAMPUS_RULESET["source_instrument"], "signoff-demo")
             for p in proposals]
    events = gaze_sweep(zones, agv_deviation_track())
    retained = set()
    if retain_one:
        red = [e for e in events if e.label == "red"]
        if red:
            retained = {red[-1].data_digest()}     # the counterfactual
    return {"events": events,
            "adjudication": enforce_amnesia(events, retained=retained)}


if __name__ == "__main__":
    from .poc import verify_manifest

    out = run_demo()
    by_label: dict[str, int] = {}
    for e in out["events"]:
        by_label[e.label] = by_label.get(e.label, 0) + 1
    adj = out["adjudication"]
    print(f"captures by zone: {by_label}")
    print(f"purge certificates (spatial amnesia): {len(adj['purge_certificates'])}")
    print(f"retention obligations (72h zones):    {len(adj['retention_obligations'])}")
    print(f"violations (unlawful memory):         {len(adj['violations'])}")
    cert = adj["purge_certificates"][0]
    print(f"certificate verifies independently:   {verify_manifest(cert)}")
    print(json.dumps(cert, indent=2, ensure_ascii=False)[:900])
