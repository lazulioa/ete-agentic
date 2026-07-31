"""The four guardrails · 四道护栏.

01 证据强制  Evidence required: no conclusion without a source; enforced in
             signing.signed_record (structural, not advisory).
02 计算一致  Deterministic rerun: any deterministic computation must
             reproduce byte-identically; verified here by re-executing.
03 置信分级  Confidence grading: uncertainty is graded and shown, always.
04 行动审批  Action approval: high-impact actions require a human sign-off
             token before execution.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable

from .engine.signing import digest_of


class Confidence(str, Enum):
    DETERMINISTIC = "deterministic"     # engine output, re-runnable
    HIGH = "high"                       # LLM translation validated by the engine
    MEDIUM = "medium"                   # LLM translation, schema-valid, unverified
    LOW = "low"                         # LLM translation with open ambiguity


@dataclass(frozen=True)
class Graded:
    """Guardrail 03: every surfaced value carries its grade explicitly."""

    value: Any
    confidence: Confidence
    note: str = ""


def rerun_consistent(fn: Callable[[], Any]) -> Graded:
    """Guardrail 02: execute twice, compare canonical digests.

    Raises if the two runs diverge; otherwise returns the value graded
    DETERMINISTIC.
    """
    first, second = fn(), fn()
    d1, d2 = digest_of(first), digest_of(second)
    if d1 != d2:
        raise RuntimeError(f"Guardrail 02 (计算一致) failed: {d1} != {d2}")
    return Graded(value=first, confidence=Confidence.DETERMINISTIC, note=d1)


class ApprovalRequired(Exception):
    """Raised when a high-impact action reaches execution without sign-off."""


HIGH_IMPACT_ACTIONS = {"block_agent", "revoke_permit", "notify_regulator"}


def approve_action(action: str, human_signoff_token: str | None) -> None:
    """Guardrail 04: high-impact actions demand a human token."""
    if action in HIGH_IMPACT_ACTIONS and not human_signoff_token:
        raise ApprovalRequired(
            f"Guardrail 04 (行动审批): action '{action}' requires human sign-off."
        )
