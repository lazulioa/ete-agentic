"""Earth-observation perception adapter · 遥感感知适配器.

The seam between the 2026 geospatial AI stack and the ÉTÈ judgment layer.

Tools like segment-geospatial (SamGeo3, SAM3 zero-shot segmentation) and
Earth-Agent emit vector geometry: building footprints, water bodies,
substations, new construction, as GeoJSON FeatureCollections
(samgeo's raster_to_vector / tiff_to_geojson output lands here directly).

ÉTÈ's position, enforced in this module:

  Perception models PROPOSE geometry. They never enforce it.

A segmentation mask is model output, so every envelope compiled from it
enters graded MEDIUM (Guardrail 03) and carries its provenance
(Guardrail 01). Only ratification, a human sign-off binding the geometry
to a legal instrument (Guardrail 04), upgrades it to an enforceable
exclusion zone. From there the deterministic engine takes over: sweeps,
distances, signatures, all re-runnable.

    SAM3 mask -> GeoJSON -> propose_envelopes() -> ratify() -> sweep -> sign
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Iterator

from shapely.geometry import shape

from .guardrails import ApprovalRequired, Confidence, Graded
from .poc import EvidenceSigner, RestrictedZone, sweep_stream, trust_reading


# ------------------------------------------------------------------ loading

def load_feature_collection(source: str | Path | dict[str, Any]) -> dict[str, Any]:
    """Accept a GeoJSON path or an already-parsed dict (samgeo output)."""
    if isinstance(source, dict):
        fc = source
    else:
        fc = json.loads(Path(source).read_text())
    if fc.get("type") != "FeatureCollection":
        raise ValueError("Expected a GeoJSON FeatureCollection")
    return fc


# ----------------------------------------------------------------- proposal

@dataclass(frozen=True)
class ProposedEnvelope:
    """A model-derived exclusion zone awaiting ratification."""

    zone: RestrictedZone
    provenance: str                 # e.g. "samgeo3:wa_building_image.tif#feature-3"
    ratified: bool = False
    instrument: str = "(unratified: model-derived geometry, no legal force)"


def propose_envelopes(
    fc: dict[str, Any],
    provenance: str,
    altitude_band_m: tuple[float, float] = (0.0, 120.0),
    min_area: float = 0.0,
    zone_prefix: str = "eo-zone",
) -> list[Graded]:
    """Compile segmentation features into graded envelope proposals.

    Every proposal is Confidence.MEDIUM: schema-valid, engine-validated
    geometry whose meaning is still unadjudicated. The grade is the
    honest one for perception output and it is displayed, never hidden.
    """
    proposals: list[Graded] = []
    for i, feature in enumerate(fc.get("features", [])):
        geom = shape(feature["geometry"])
        if geom.geom_type not in ("Polygon", "MultiPolygon") or geom.area < min_area:
            continue
        if geom.geom_type == "MultiPolygon":
            geom = max(geom.geoms, key=lambda g: g.area)
        centroid = geom.centroid
        zone = RestrictedZone(
            zone_id=f"{zone_prefix}-{i:03d}",
            instrument="(unratified: model-derived geometry, no legal force)",
            footprint=geom,
            min_alt_m=altitude_band_m[0],
            max_alt_m=altitude_band_m[1],
            core_xyz=(centroid.x, centroid.y,
                      (altitude_band_m[0] + altitude_band_m[1]) / 2),
        )
        proposals.append(Graded(
            value=ProposedEnvelope(zone=zone, provenance=f"{provenance}#feature-{i}"),
            confidence=Confidence.MEDIUM,
            note="perception proposal; requires ratification before enforcement",
        ))
    return proposals


# --------------------------------------------------------------- ratification

def ratify(
    proposal: Graded,
    instrument: str,
    human_signoff_token: str | None,
) -> Graded:
    """Bind a proposed envelope to a legal instrument, under human sign-off.

    Guardrail 04: enforcement authority is granted by a person, never by
    a segmentation model. Without a token this raises, loudly.
    """
    if not human_signoff_token:
        raise ApprovalRequired(
            "Guardrail 04 (行动审批): ratifying an envelope for enforcement "
            "requires a human sign-off token."
        )
    env: ProposedEnvelope = proposal.value
    ratified = replace(
        env,
        ratified=True,
        instrument=instrument,
        zone=RestrictedZone(
            zone_id=env.zone.zone_id,
            instrument=instrument,
            footprint=env.zone.footprint,
            min_alt_m=env.zone.min_alt_m,
            max_alt_m=env.zone.max_alt_m,
            core_xyz=env.zone.core_xyz,
        ),
    )
    return Graded(
        value=ratified,
        confidence=Confidence.HIGH,
        note=f"ratified under sign-off; geometry provenance {env.provenance}",
    )


# ------------------------------------------------------------------ auditing

def audit_track(
    ratified: Graded,
    track: Iterator[dict[str, Any]] | list[dict[str, Any]],
    signer: EvidenceSigner | None = None,
    chain: list[str] | None = None,
) -> dict[str, Any]:
    """Sweep a telemetry track against one ratified envelope; sign on breach.

    Refuses unratified input: an unratified proposal has no legal force,
    so auditing against it would launder model output into enforcement.
    """
    env: ProposedEnvelope = ratified.value
    if not env.ratified:
        raise ApprovalRequired("Refusing to audit against an unratified envelope.")
    signer = signer or EvidenceSigner()
    fixes, events = sweep_stream(env.zone, iter(track))
    trust = trust_reading(fixes, env.zone,
                          required_standoff_m=max(env.zone.max_alt_m, 1.0))
    result: dict[str, Any] = {
        "zone_id": env.zone.zone_id,
        "fixes": len(fixes),
        "breaches": len(events),
        "risk_band": trust["risk_band"],
        "geometry_provenance": env.provenance,
        "manifest": None,
    }
    if events:
        result["manifest"] = signer.sign_manifest(
            breach=events[0],
            chain=chain or ["(operator chain unbound)"],
            trust=trust,
            sources=[env.provenance, f"telemetry:{len(fixes)}-fix-track"],
        )
    return result


# --------------------------------------------------------- offline synthetic

def synthetic_samgeo_output() -> dict[str, Any]:
    """A FeatureCollection shaped like samgeo raster_to_vector output:
    two building-scale footprints in a plant-local metric frame."""
    def rect(x0: float, y0: float, x1: float, y1: float) -> dict[str, Any]:
        return {
            "type": "Feature",
            "properties": {"value": 1},
            "geometry": {"type": "Polygon", "coordinates": [[
                [x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]]},
        }
    return {"type": "FeatureCollection",
            "features": [rect(-40, -30, 60, 50), rect(120, 80, 180, 140)]}


if __name__ == "__main__":
    fc = synthetic_samgeo_output()
    proposals = propose_envelopes(fc, provenance="samgeo3:synthetic.tif")
    print(f"{len(proposals)} proposals, graded "
          f"{[p.confidence.value for p in proposals]}")
    ratified = ratify(proposals[0],
                      instrument="Grid safety directive (illustrative) §4.1",
                      human_signoff_token="signoff-demo")
    track = [{"timestamp": f"t{i}", "agent_id": "uav-eo-01",
              "position_m": [x, 10.0, 60.0],
              "source": "edge-endpoint:generic-gw-07"}
             for i, x in enumerate(range(-120, 121, 30))]
    result = audit_track(ratified, track)
    print(json.dumps({k: v for k, v in result.items() if k != "manifest"},
                     indent=2))
    print("manifest signed:", result["manifest"] is not None)
