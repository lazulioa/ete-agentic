"""ÉTÈ Grid Sentinel · VC PoC pipeline · 永地耳空间化审计智能体演示.

Scenario: automated drone airspace auditing around critical power
infrastructure (high-voltage restricted zone). Hardware-agnostic by
design: Stage 1 mocks a *generic* industrial edge endpoint (any video
gateway / AI edge box that emits structured telemetry can sit there);
ÉTÈ operates strictly above it as the deterministic governance layer.

Philosophy, enforced in code:
  LLMs translate semantic rules. The deterministic engine computes the
  spatial math. Every violation record is signed and re-runnable.

Runs standalone (no package imports, only shapely / scipy / networkx /
cryptography from pyproject.toml):

    python src/ete_agentic/poc.py
    python -m ete_agentic.poc          # after pip install -e .
    pytest tests/test_poc.py -q
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterator

import networkx as nx
import numpy as np
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from scipy.spatial.distance import euclidean
from scipy.stats import wasserstein_distance
from shapely.geometry import Point, Polygon

# ============================================================================
# Stage 1 · Generic edge telemetry mock · 通用边缘遥测
# ----------------------------------------------------------------------------
# A generic industrial hardware endpoint (edge gateway + AI box class of
# device) streams structured JSON: timestamp, agent_id, [x, y, z] in a
# local metric frame (meters, plant-local ENU). The anomaly is scripted:
# Drone-Alpha-01 patrols legally, then cuts across the high-voltage zone.
# ============================================================================


def edge_telemetry_stream(agent_id: str = "Drone-Alpha-01") -> Iterator[dict[str, Any]]:
    """Simulated structured telemetry from a generic edge endpoint."""
    # (x, y, z) waypoints: legal standoff patrol, then a scripted breach arc
    waypoints = [
        (-220.0, -60.0, 40.0),   # approach, well outside
        (-160.0, -20.0, 45.0),
        (-120.0,  10.0, 50.0),   # skirting the perimeter, still legal
        ( -80.0,  30.0, 55.0),
        ( -30.0,  40.0, 60.0),   # ALERT REGION: enters restricted footprint
        (  10.0,  35.0, 70.0),   # deep inside, above transformer yard
        (  60.0,  20.0, 65.0),   # exits the far side
        ( 140.0, -10.0, 50.0),
    ]
    t0 = datetime(2026, 7, 27, 9, 0, 0, tzinfo=timezone.utc)
    for i, (x, y, z) in enumerate(waypoints):
        yield {
            "timestamp": t0.replace(second=i * 5).isoformat(),
            "agent_id": agent_id,
            "position_m": [x, y, z],
            "source": "edge-endpoint:generic-gw-07",
        }


# ============================================================================
# Stage 2 · Deterministic spatial sandbox · 确定性空间沙箱
# ----------------------------------------------------------------------------
# shapely: OGC-style envelope = 2D restricted footprint x altitude band
# (a 3D prism). Restricted zone semantics: presence INSIDE is a breach.
# scipy: risk distance to the zone core (3D euclidean) plus a trust
# reading, Wasserstein distance between the observed standoff profile
# and the required standoff profile. All pure functions, re-runnable.
# ============================================================================


@dataclass(frozen=True)
class RestrictedZone:
    zone_id: str
    instrument: str                       # the rule this zone compiles from
    footprint: Polygon                    # OGC polygon, plant-local meters
    min_alt_m: float
    max_alt_m: float
    core_xyz: tuple[float, float, float]  # zone core (e.g. transformer yard)

    def contains(self, x: float, y: float, z: float) -> bool:
        return (
            self.footprint.covers(Point(x, y))
            and self.min_alt_m <= z <= self.max_alt_m
        )


def high_voltage_zone() -> RestrictedZone:
    """The power plant's restricted compliance zone (would normally be
    compiled by the Legal-to-Logic agent from the clause text)."""
    return RestrictedZone(
        zone_id="hv-zone-alpha",
        instrument="Grid safety directive (illustrative) §4.1: no UAS "
                   "operation within the high-voltage perimeter below 500 m AGL",
        footprint=Polygon([(-50, -50), (100, -50), (100, 80), (-50, 80)]),
        min_alt_m=0.0,
        max_alt_m=500.0,
        core_xyz=(25.0, 15.0, 20.0),
    )


@dataclass(frozen=True)
class BreachEvent:
    zone_id: str
    instrument: str
    payload: dict[str, Any]               # the raw telemetry fix, verbatim
    risk_distance_m: float                # 3D distance to the zone core


def sweep_stream(
    zone: RestrictedZone, stream: Iterator[dict[str, Any]]
) -> tuple[list[dict[str, Any]], list[BreachEvent]]:
    """Deterministic sweep: same stream in, same events out, same digest."""
    fixes, events = [], []
    for payload in stream:
        fixes.append(payload)
        x, y, z = payload["position_m"]
        if zone.contains(x, y, z):
            events.append(BreachEvent(
                zone_id=zone.zone_id,
                instrument=zone.instrument,
                payload=payload,
                risk_distance_m=float(euclidean((x, y, z), zone.core_xyz)),
            ))
    return fixes, events


def trust_reading(
    fixes: list[dict[str, Any]],
    zone: RestrictedZone,
    required_standoff_m: float = 150.0,
    drift_fraction: float = 0.25,
    breach_fraction: float = 0.60,
) -> dict[str, Any]:
    """Trust as a distance d(observed, required).

    Observed: the distribution of standoff distances actually flown.
    Required: a constant-at-required-standoff profile. The Wasserstein
    distance between them, normalized by the required standoff, grades
    the whole mission A / B / C. Independently re-runnable by any party.
    """
    observed = np.array([
        euclidean(f["position_m"], zone.core_xyz) for f in fixes
    ])
    required = np.full_like(observed, required_standoff_m)
    d = float(wasserstein_distance(observed, required))
    ratio = d / required_standoff_m
    band = "A" if ratio <= drift_fraction else "B" if ratio <= breach_fraction else "C"
    return {
        "metric": "wasserstein_standoff_profile",
        "distance_m": round(d, 3),
        "normalized": round(ratio, 4),
        "risk_band": band,
        "required_standoff_m": required_standoff_m,
    }


# ============================================================================
# Stage 3 · Governance accountability graph · 问责图谱
# ----------------------------------------------------------------------------
# networkx: constraints and command chains as a directed graph. On a
# breach, one traversal binds the event to a named chain, root first.
# ============================================================================


def corporate_hierarchy() -> nx.DiGraph:
    g = nx.DiGraph()
    chain = [
        ("Grid Safety Supervisor · Meissner", "Subcontractor Firm X GmbH"),
        ("Subcontractor Firm X GmbH", "Drone Operator · Unit 7"),
        ("Drone Operator · Unit 7", "Drone-Alpha-01"),
    ]
    g.add_edges_from(chain, relation="commands")
    g.add_edge("hv-zone-alpha", "Drone-Alpha-01", relation="binds")
    return g


def trace_accountability(g: nx.DiGraph, agent_id: str) -> list[str]:
    """Root-first chain of command over `agent_id` (breach -> named parties)."""
    command_view = nx.DiGraph(
        (u, v) for u, v, r in g.edges(data="relation") if r == "commands"
    )
    roots = [n for n in command_view if command_view.in_degree(n) == 0]
    for root in roots:
        if nx.has_path(command_view, root, agent_id):
            return nx.shortest_path(command_view, root, agent_id)
    return [agent_id]


# ============================================================================
# Stage 4 · Evidence manifest + signature · 证据契约与签名
# ----------------------------------------------------------------------------
# cryptography: canonical JSON -> sha256 digest -> Ed25519 detached
# signature. verify_manifest() is what a third party runs; tampering
# with one byte fails verification.
# ============================================================================


def canonical(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


@dataclass
class EvidenceSigner:
    key: Ed25519PrivateKey = field(default_factory=Ed25519PrivateKey.generate)

    def public_key_hex(self) -> str:
        return self.key.public_key().public_bytes(
            Encoding.Raw, PublicFormat.Raw
        ).hex()

    def sign_manifest(
        self,
        breach: BreachEvent,
        chain: list[str],
        trust: dict[str, Any],
        sources: list[str],
    ) -> dict[str, Any]:
        body = {
            "claim_generator": "ete-agentic/poc-grid-sentinel/0.1",
            "assertion": "airspace.breach_manifest",
            "zone_id": breach.zone_id,
            "instrument": breach.instrument,
            "breach": {
                "agent_id": breach.payload["agent_id"],
                "timestamp": breach.payload["timestamp"],
                "position_m": breach.payload["position_m"],
                "risk_distance_to_core_m": round(breach.risk_distance_m, 3),
            },
            "trust_reading": trust,
            "accountability_chain_root_first": chain,
            "sources": sources,                       # Guardrail 01 证据强制
            "computed_at": datetime.now(timezone.utc).isoformat(),
        }
        payload = canonical(body)
        return {
            **body,
            "digest": "sha256:" + hashlib.sha256(payload).hexdigest(),
            "signature": {
                "scheme": "ed25519",
                "public_key": self.public_key_hex(),
                "value": self.key.sign(payload).hex(),
            },
        }


def verify_manifest(manifest: dict[str, Any]) -> bool:
    """Third-party verification: recompute digest, check signature."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

    body = {k: v for k, v in manifest.items() if k not in ("digest", "signature")}
    payload = canonical(body)
    if "sha256:" + hashlib.sha256(payload).hexdigest() != manifest["digest"]:
        return False
    pub = Ed25519PublicKey.from_public_bytes(
        bytes.fromhex(manifest["signature"]["public_key"])
    )
    try:
        pub.verify(bytes.fromhex(manifest["signature"]["value"]), payload)
        return True
    except InvalidSignature:
        return False


# ============================================================================
# Stage 5 · CLI audit log · 审计日志式演示
# ============================================================================

R, G, Y, C, DIM, END = "\033[31m", "\033[32m", "\033[33m", "\033[36m", "\033[2m", "\033[0m"


def _log(tag: str, msg: str, color: str = "") -> None:
    stamp = datetime.now(timezone.utc).strftime("%H:%M:%S.%f")[:-3]
    print(f"{DIM}{stamp}{END} {color}[{tag:>6}]{END} {msg}")
    time.sleep(0.12)


def main() -> dict[str, Any]:
    print(f"\n{C}ÉTÈ · GRID SENTINEL{END} · spatialized audit gateway · 永地耳"
          f"\n{DIM}LLM translates · deterministic engine computes · every record signed{END}\n")

    zone = high_voltage_zone()
    _log("INFO", f"Compiled restricted envelope '{zone.zone_id}' from: {zone.instrument}")
    _log("INFO", "Ingesting generic edge telemetry (hardware-agnostic endpoint) ...")

    fixes, events = sweep_stream(zone, edge_telemetry_stream())
    for f in fixes:
        x, y, z = f["position_m"]
        inside = zone.contains(x, y, z)
        tag, color = ("ALERT", R) if inside else ("SCAN", "")
        _log(tag, f"{f['agent_id']} @ ({x:7.1f}, {y:6.1f}, {z:5.1f}) m"
                  + ("  << HIGH-VOLTAGE ZONE BREACH" if inside else ""), color)

    trust = trust_reading(fixes, zone)
    _log("TRUST", f"Wasserstein standoff deviation {trust['distance_m']} m "
                  f"(normalized {trust['normalized']}) -> risk band {trust['risk_band']}", Y)

    if not events:
        _log("INFO", "Mission compliant. No manifest emitted.")
        return {}

    chain = trace_accountability(corporate_hierarchy(), events[0].payload["agent_id"])
    _log("AUDIT", "Tracing accountability: " + "  >  ".join(chain), Y)

    signer = EvidenceSigner()
    manifest = signer.sign_manifest(
        breach=events[0],
        chain=chain,
        trust=trust,
        sources=[f["source"] for f in fixes[:1]] + [f"telemetry:{len(fixes)}-fix-track"],
    )
    _log("SECURE", f"Evidence manifest signed · {manifest['digest'][:23]}... · ed25519", G)
    _log("VERIFY", f"Independent re-verification: {verify_manifest(manifest)}", G)

    print(f"\n{DIM}--- EVIDENCE MANIFEST (C2PA-shaped, third-party re-runnable) ---{END}")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    print(f"\n{C}{len(events)} breach fixes{END} inside '{zone.zone_id}' · "
          f"risk band {trust['risk_band']} · chain depth {len(chain)}\n")
    return manifest


if __name__ == "__main__":
    main()
