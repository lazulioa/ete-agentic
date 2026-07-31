"""Trust Engine · 信任引擎.

Trust measured as a distance d(x, y) between an observed posture and a
required posture. Deterministic, independently re-runnable by any third
party. The LLM never computes here.
"""

from __future__ import annotations

from dataclasses import dataclass

import networkx as nx
import numpy as np
from scipy.stats import wasserstein_distance


@dataclass(frozen=True)
class TrustReading:
    metric: str                 # "wasserstein" | "graph_edit"
    distance: float
    risk_band: str              # "A" (aligned) | "B" (drift) | "C" (breach-level)
    observed_digest: str
    required_digest: str


def _band(distance: float, drift: float, breach: float) -> str:
    if distance <= drift:
        return "A"
    if distance <= breach:
        return "B"
    return "C"


def posture_distance(
    observed: list[float],
    required: list[float],
    drift_threshold: float = 0.10,
    breach_threshold: float = 0.30,
) -> TrustReading:
    """Wasserstein distance between observed and required compliance postures.

    Postures are 1-D score distributions, e.g. per-clause CSDDD conformity
    scores in [0, 1] across a partner's supply chain nodes.
    """
    from .signing import digest_of

    d = float(wasserstein_distance(np.asarray(observed), np.asarray(required)))
    return TrustReading(
        metric="wasserstein",
        distance=d,
        risk_band=_band(d, drift_threshold, breach_threshold),
        observed_digest=digest_of(observed),
        required_digest=digest_of(required),
    )


def structure_distance(
    observed_edges: list[tuple[str, str]],
    required_edges: list[tuple[str, str]],
    drift_threshold: float = 2.0,
    breach_threshold: float = 6.0,
    timeout_s: float = 10.0,
) -> TrustReading:
    """Graph edit distance between an observed and a required org / process graph.

    Suited to command-chain and guarantee-network comparison feeding the
    Governance Graph.
    """
    from .signing import digest_of

    g_obs = nx.DiGraph(observed_edges)
    g_req = nx.DiGraph(required_edges)
    d = nx.graph_edit_distance(g_obs, g_req, timeout=timeout_s)
    d = float(d) if d is not None else float("inf")
    return TrustReading(
        metric="graph_edit",
        distance=d,
        risk_band=_band(d, drift_threshold, breach_threshold),
        observed_digest=digest_of(sorted(observed_edges)),
        required_digest=digest_of(sorted(required_edges)),
    )
