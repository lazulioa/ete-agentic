"""TriWorldBench adapter · 具身遥测审计适配器.

TriWorldBench (huggingface.co/datasets/TriWorldBench/Dataset) ships
`data/episodeN.hdf5` trajectory/action sequences for 500 dual-arm robot
manipulation episodes (derived from RoboTwin2.0), plus per-episode
instructions. ÉTÈ's use of it is deliberately its own: the benchmark
evaluates world models that *generate* the robot world; ÉTÈ audits the
*trajectories* themselves. Each episode becomes a telemetry track, swept
against a workbench safety envelope by the deterministic engine, and
every violation comes out as a signed, re-runnable evidence record.

The exact HDF5 key layout is defined by the benchmark's submission guide
and may vary, so the loader is tolerant: it scans the file for the first
float array shaped (T, >=3), prefers end-effector / pose style keys, and
reads columns [0:3] as x, y, z in the robot base frame (meters). Verify
against one real episode after download; adjust PREFERRED_KEYS if the
published schema names differ.

Offline first: build_synthetic_episode() writes a schema-compatible
episode so the whole path runs before any download.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import h5py
import numpy as np

from .poc import EvidenceSigner, RestrictedZone, sweep_stream, trust_reading
from shapely.geometry import Polygon

PREFERRED_KEYS = (
    "endpose", "left_endpose", "right_endpose", "eef_pos", "ee_pose",
    "end_effector", "tcp_pose", "qpos", "action", "actions", "state",
)


# ---------------------------------------------------------------- loading

def _candidate_arrays(f: h5py.File) -> dict[str, np.ndarray]:
    found: dict[str, np.ndarray] = {}

    def visit(name: str, obj: Any) -> None:
        if isinstance(obj, h5py.Dataset) and obj.ndim == 2 and obj.shape[1] >= 3 \
                and np.issubdtype(obj.dtype, np.floating):
            found[name] = obj[...]

    f.visititems(visit)
    return found


def load_episode_track(hdf5_path: str | Path) -> tuple[str, np.ndarray]:
    """Return (source_key, xyz array of shape (T, 3)) from an episode file."""
    with h5py.File(hdf5_path, "r") as f:
        arrays = _candidate_arrays(f)
    if not arrays:
        raise ValueError(f"No (T, >=3) float trajectory found in {hdf5_path}")
    for pref in PREFERRED_KEYS:
        for key in arrays:
            if pref in key.lower():
                return key, arrays[key][:, :3].astype(float)
    key = max(arrays, key=lambda k: arrays[k].shape[0])   # longest sequence
    return key, arrays[key][:, :3].astype(float)


def load_instruction(instructions_dir: str | Path, episode: str) -> str:
    p = Path(instructions_dir) / f"{episode}.json"
    if not p.exists():
        return "(instruction file not found)"
    data = json.loads(p.read_text())
    if isinstance(data, dict):
        for k in ("instruction", "task", "prompt", "text"):
            if k in data:
                return str(data[k])
    return json.dumps(data, ensure_ascii=False)


# ------------------------------------------------------------- the envelope

def workbench_envelope() -> RestrictedZone:
    """Exclusion prism over the workbench's fragile equipment bay.

    Robot base frame, meters. Semantics match the Grid Sentinel zone:
    presence inside is a breach. In a real deployment this envelope is
    compiled by the Legal-to-Logic agent from a machine-safety clause
    (e.g. ISO 10218-style separation requirements) instead of hardcoded.
    """
    return RestrictedZone(
        zone_id="workbench-exclusion-01",
        instrument="Machine-safety clause (illustrative): end effector shall "
                   "not enter the instrumented equipment bay during operation",
        footprint=Polygon([(0.55, -0.25), (0.90, -0.25), (0.90, 0.25), (0.55, 0.25)]),
        min_alt_m=0.0,
        max_alt_m=0.60,
        core_xyz=(0.72, 0.0, 0.15),
    )


# ---------------------------------------------------------------- auditing

@dataclass(frozen=True)
class EpisodeAudit:
    episode: str
    source_key: str
    fixes: int
    breaches: int
    risk_band: str
    manifest: dict[str, Any] | None


def audit_episode(
    hdf5_path: str | Path,
    zone: RestrictedZone | None = None,
    instruction: str = "",
    signer: EvidenceSigner | None = None,
) -> EpisodeAudit:
    zone = zone or workbench_envelope()
    signer = signer or EvidenceSigner()
    episode = Path(hdf5_path).stem
    key, xyz = load_episode_track(hdf5_path)

    stream = (
        {
            "timestamp": f"step-{i:04d}",
            "agent_id": f"{episode}/{key}",
            "position_m": [float(x), float(y), float(z)],
            "source": f"triworldbench:{episode}.hdf5#{key}",
        }
        for i, (x, y, z) in enumerate(xyz)
    )
    fixes, events = sweep_stream(zone, stream)
    trust = trust_reading(fixes, zone, required_standoff_m=0.45)

    manifest = None
    if events:
        manifest = signer.sign_manifest(
            breach=events[0],
            chain=["Lab PI", "Robot Operator", f"{episode}/{key}"],
            trust=trust,
            sources=[f"triworldbench:{episode}.hdf5#{key}",
                     f"instruction:{instruction[:120]}"],
        )
    return EpisodeAudit(
        episode=episode, source_key=key, fixes=len(fixes),
        breaches=len(events), risk_band=trust["risk_band"], manifest=manifest,
    )


def audit_dataset(data_dir: str | Path, limit: int = 20) -> list[EpisodeAudit]:
    """Batch audit: test_dataset/data/*.hdf5 -> one EpisodeAudit each."""
    data_dir = Path(data_dir)
    results = []
    for p in sorted(data_dir.glob("episode*.hdf5"))[:limit]:
        instruction = load_instruction(data_dir.parent / "instructions", p.stem)
        try:
            results.append(audit_episode(p, instruction=instruction))
        except ValueError as exc:                 # surfaced, never swallowed
            print(f"[skip] {p.name}: {exc}")
    return results


# ------------------------------------------------------- offline synthetic

def build_synthetic_episode(path: str | Path = "episode-synthetic.hdf5") -> Path:
    """Write a schema-compatible episode whose arm dips into the bay."""
    t = np.linspace(0, 1, 120)
    x = 0.30 + 0.55 * t                       # reach across the bench
    y = 0.20 * np.sin(2 * np.pi * t)
    z = 0.25 + 0.10 * np.cos(2 * np.pi * t)   # dips through the bay band
    xyz = np.stack([x, y, z], axis=1)
    pad = np.zeros((120, 4))                  # quaternion-style padding
    with h5py.File(path, "w") as f:
        f.create_dataset("observations/left_endpose", data=np.hstack([xyz, pad]))
    return Path(path)


if __name__ == "__main__":
    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else build_synthetic_episode()
    audit = audit_episode(target)
    print(f"{audit.episode} · key={audit.source_key} · {audit.fixes} fixes · "
          f"{audit.breaches} breaches · band {audit.risk_band}")
    if audit.manifest:
        print(json.dumps(audit.manifest, indent=2, ensure_ascii=False))
