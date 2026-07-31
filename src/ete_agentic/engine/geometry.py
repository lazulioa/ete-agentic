"""Deterministic spatial engine · 构造器核心.

OGC-aligned envelope compilation and breach detection.
The LLM never touches this module. Every number here is recomputable:
same inputs, same outputs, same hash. f: Space -> RuleSet lands here
as executable geometry.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from shapely.geometry import Point, shape
from shapely.geometry.base import BaseGeometry


@dataclass(frozen=True)
class RegulatoryEnvelope:
    """A compiled regulatory envelope: 2D OGC geometry + altitude band + rule set.

    Produced by the Legal-to-Logic agent (LLM translates the clause),
    but validated and evaluated only here (deterministic).
    """

    envelope_id: str
    source_instrument: str          # e.g. "EU CSDDD Art. 8", "低空空域走廊规范 §3.2"
    geometry: BaseGeometry          # OGC geometry (WGS84 lon/lat)
    min_altitude_m: float = 0.0
    max_altitude_m: float = float("inf")
    rule_set: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_ruleset(cls, ruleset: dict[str, Any]) -> "RegulatoryEnvelope":
        """Build from the JSON RuleSet emitted by the Legal-to-Logic agent."""
        geom = shape(ruleset["envelope"]["geometry"])   # GeoJSON -> OGC geometry
        alt = ruleset["envelope"].get("altitude_band_m", [0.0, float("inf")])
        return cls(
            envelope_id=ruleset["envelope_id"],
            source_instrument=ruleset["source_instrument"],
            geometry=geom,
            min_altitude_m=float(alt[0]),
            max_altitude_m=float(alt[1]) if alt[1] is not None else float("inf"),
            rule_set=ruleset.get("rules", {}),
        )


@dataclass(frozen=True)
class TelemetryFix:
    """One timestamped telemetry sample from a robot, vehicle, site or satellite."""

    agent_id: str
    timestamp: str                  # ISO 8601, kept verbatim as evidence
    lon: float
    lat: float
    altitude_m: float = 0.0

    def as_point(self) -> Point:
        return Point(self.lon, self.lat)


@dataclass(frozen=True)
class BreachEvent:
    """A spatial boundary breach, carrying its own raw evidence."""

    envelope_id: str
    source_instrument: str
    fix: TelemetryFix
    kind: str                       # "horizontal" | "vertical" | "both"


def check_breach(env: RegulatoryEnvelope, fix: TelemetryFix) -> BreachEvent | None:
    """Pure function: one fix against one envelope.

    Convention: the envelope is the *permitted* region. A fix outside the
    horizontal geometry or outside the altitude band is a breach.
    """
    horizontal_ok = env.geometry.covers(fix.as_point())
    vertical_ok = env.min_altitude_m <= fix.altitude_m <= env.max_altitude_m
    if horizontal_ok and vertical_ok:
        return None
    if not horizontal_ok and not vertical_ok:
        kind = "both"
    elif not horizontal_ok:
        kind = "horizontal"
    else:
        kind = "vertical"
    return BreachEvent(
        envelope_id=env.envelope_id,
        source_instrument=env.source_instrument,
        fix=fix,
        kind=kind,
    )


def sweep(env: RegulatoryEnvelope, track: list[TelemetryFix]) -> list[BreachEvent]:
    """Evaluate a whole telemetry track. Deterministic, order-preserving."""
    events = []
    for fix in track:
        ev = check_breach(env, fix)
        if ev is not None:
            events.append(ev)
    return events
