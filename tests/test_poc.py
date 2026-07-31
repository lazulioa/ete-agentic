"""Investor-facing proofs: the spatial math and the signature chain hold."""

from ete_agentic.poc import (
    BreachEvent,
    EvidenceSigner,
    corporate_hierarchy,
    edge_telemetry_stream,
    high_voltage_zone,
    sweep_stream,
    trace_accountability,
    trust_reading,
    verify_manifest,
)


def test_spatial_collision_logic_is_exact():
    """Points inside the prism breach; points outside or above do not."""
    zone = high_voltage_zone()
    assert zone.contains(0.0, 0.0, 50.0)            # inside footprint + band
    assert zone.contains(100.0, 80.0, 0.0)          # boundary counts (covers)
    assert not zone.contains(-51.0, 0.0, 50.0)      # outside footprint
    assert not zone.contains(0.0, 0.0, 500.1)       # above the altitude band


def test_scripted_anomaly_is_detected_with_evidence():
    zone = high_voltage_zone()
    fixes, events = sweep_stream(zone, edge_telemetry_stream())
    assert len(fixes) == 8
    assert len(events) == 3                          # the scripted breach arc
    assert all(isinstance(e, BreachEvent) for e in events)
    assert all(e.payload["timestamp"] for e in events)   # raw evidence kept
    assert all(e.risk_distance_m > 0 for e in events)
    trust = trust_reading(fixes, zone)
    assert trust["risk_band"] in {"B", "C"}          # deviation is graded, shown


def test_deterministic_rerun_matches():
    zone = high_voltage_zone()
    _, first = sweep_stream(zone, edge_telemetry_stream())
    _, second = sweep_stream(zone, edge_telemetry_stream())
    assert [e.payload for e in first] == [e.payload for e in second]


def test_signature_verifies_and_tampering_fails():
    zone = high_voltage_zone()
    fixes, events = sweep_stream(zone, edge_telemetry_stream())
    chain = trace_accountability(corporate_hierarchy(), "Drone-Alpha-01")
    assert chain[0] == "Grid Safety Supervisor · Meissner"
    assert chain[-1] == "Drone-Alpha-01"

    manifest = EvidenceSigner().sign_manifest(
        events[0], chain, trust_reading(fixes, zone), sources=["edge-endpoint:generic-gw-07"]
    )
    assert verify_manifest(manifest)

    tampered = dict(manifest)
    tampered["breach"] = {**manifest["breach"], "position_m": [0.0, 0.0, 0.0]}
    assert not verify_manifest(tampered)
