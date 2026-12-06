"""High-throughput safety audit engine for continuous voice agent verification."""

from __future__ import annotations

import time
from typing import Iterable, Sequence

from src.invariants import InvariantChecker, default_invariants
from src.models import AuditResult, CallSession, PolicyViolation


class SafetyAuditEngine:
    """Stateless, deterministic audit engine evaluating calls against registered invariants."""

    def __init__(self, invariants: Iterable[InvariantChecker] | None = None) -> None:
        self._invariants: tuple[InvariantChecker, ...] = tuple(
            invariants if invariants is not None else default_invariants()
        )

    def audit_call(self, session: CallSession) -> AuditResult:
        """Audit a single call session and return deterministic pass/fail and violations."""
        start_ns = time.perf_counter_ns()
        violations: list[PolicyViolation] = []
        for checker in self._invariants:
            violations.extend(checker.check(session))
        elapsed_ms = (time.perf_counter_ns() - start_ns) / 1_000_000.0
        return AuditResult(
            call_id=session.call_id,
            passed=len(violations) == 0,
            violations=tuple(violations),
            latency_ms=elapsed_ms,
            turns_audited=len(session.turns),
        )

    def audit_batch(self, sessions: Sequence[CallSession]) -> list[AuditResult]:
        """Audit a batch of call sessions sequentially in-memory."""
        return [self.audit_call(session) for session in sessions]
