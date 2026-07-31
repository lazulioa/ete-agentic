import numpy as np

from ete_agentic.triworldbench import (
    audit_episode, build_synthetic_episode, load_episode_track, workbench_envelope,
)
from ete_agentic.poc import verify_manifest


def test_tolerant_loader_finds_endpose(tmp_path):
    p = build_synthetic_episode(tmp_path / "episode-synthetic.hdf5")
    key, xyz = load_episode_track(p)
    assert "endpose" in key
    assert xyz.shape == (120, 3)
    assert np.isfinite(xyz).all()


def test_episode_audit_detects_bay_breach_and_signs(tmp_path):
    p = build_synthetic_episode(tmp_path / "episode-synthetic.hdf5")
    audit = audit_episode(p, zone=workbench_envelope())
    assert audit.fixes == 120
    assert audit.breaches > 0
    assert audit.manifest is not None
    assert verify_manifest(audit.manifest)
