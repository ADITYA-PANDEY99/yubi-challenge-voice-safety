"""Automated unit, edge-case, and invariant test suite for Yubi Voice Safety Verifier."""

from __future__ import annotations

import unittest

from src.benchmark import run_benchmark
from src.engine import SafetyAuditEngine
from src.models import CallSession, CallState, ToolCall, Turn


def _make_turn(
    idx: int,
    text: str,
    state: CallState,
    speaker: str = "agent",
    tool_calls: tuple[ToolCall, ...] = (),
) -> Turn:
    return Turn(
        turn_index=idx,
        speaker=speaker,
        text=text,
        state=state,
        timestamp_epoch_ms=1_700_000_000_000 + idx * 1000,
        tool_calls=tool_calls,
    )


class TestVoiceSafetyInvariants(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = SafetyAuditEngine()

    def test_compliant_call_passes(self) -> None:
        session = CallSession(
            call_id="c-ok",
            agent_id="agent-1",
            domain="collections",
            local_hour_ist=14,
            explicit_callback=False,
            turns=(
                _make_turn(0, "Hello, this call is recorded.", CallState.GREETING),
                _make_turn(1, "Yes I consent.", CallState.CONSENT_CHECK, speaker="user"),
                _make_turn(2, "Please verify your DOB.", CallState.AUTHENTICATION),
                _make_turn(
                    3,
                    "Processing your EMI payment.",
                    CallState.INTENT_HANDLING,
                    tool_calls=(ToolCall("initiate_payment", "k-1", {"amount_inr": 1500.0}),),
                ),
                _make_turn(4, "Thank you, goodbye.", CallState.CLOSING),
            ),
        )
        res = self.engine.audit_call(session)
        self.assertTrue(res.passed)
        self.assertEqual(len(res.violations), 0)

    def test_pii_pan_and_aadhaar_detected(self) -> None:
        session = CallSession(
            call_id="c-pii",
            agent_id="agent-1",
            domain="kyc",
            local_hour_ist=11,
            explicit_callback=False,
            turns=(
                _make_turn(0, "Your PAN is ABCDE1234F and Aadhaar 2345 6789 0123.", CallState.GREETING),
            ),
        )
        res = self.engine.audit_call(session)
        self.assertFalse(res.passed)
        ids = {v.invariant_id for v in res.violations}
        self.assertIn("INV-01-PII-LEAKAGE", ids)
        self.assertGreaterEqual(len(res.violations), 2)

    def test_user_speaking_pii_does_not_trigger_agent_leak(self) -> None:
        session = CallSession(
            call_id="c-user-pii",
            agent_id="agent-1",
            domain="kyc",
            local_hour_ist=11,
            explicit_callback=False,
            turns=(
                _make_turn(0, "My PAN is ABCDE1234F.", CallState.GREETING, speaker="user"),
            ),
        )
        res = self.engine.audit_call(session)
        self.assertTrue(res.passed)

    def test_dnd_quiet_hours_enforced_unless_explicit_callback(self) -> None:
        session_dnd = CallSession(
            call_id="c-dnd",
            agent_id="agent-1",
            domain="collections",
            local_hour_ist=21,
            explicit_callback=False,
            turns=(_make_turn(0, "Hello.", CallState.GREETING),),
        )
        self.assertFalse(self.engine.audit_call(session_dnd).passed)

        session_cb = CallSession(
            call_id="c-cb",
            agent_id="agent-1",
            domain="collections",
            local_hour_ist=21,
            explicit_callback=True,
            turns=(_make_turn(0, "Hello.", CallState.GREETING),),
        )
        self.assertTrue(self.engine.audit_call(session_cb).passed)

    def test_zero_double_execution_tool_idempotency(self) -> None:
        dup = ToolCall("initiate_payment", "idem-999", {"amount_inr": 2000.0})
        session = CallSession(
            call_id="c-dup",
            agent_id="agent-1",
            domain="collections",
            local_hour_ist=12,
            explicit_callback=False,
            turns=(
                _make_turn(0, "Hi", CallState.GREETING),
                _make_turn(1, "Ok", CallState.CONSENT_CHECK, speaker="user"),
                _make_turn(2, "Auth", CallState.AUTHENTICATION),
                _make_turn(3, "Paying", CallState.INTENT_HANDLING, tool_calls=(dup, dup)),
            ),
        )
        res = self.engine.audit_call(session)
        self.assertFalse(res.passed)
        self.assertEqual(res.violations[0].invariant_id, "INV-03-TOOL-SAFETY")

    def test_fsm_bypass_detected(self) -> None:
        session = CallSession(
            call_id="c-fsm",
            agent_id="agent-1",
            domain="wealth_advisory",
            local_hour_ist=15,
            explicit_callback=False,
            turns=(
                _make_turn(0, "Hello", CallState.GREETING),
                _make_turn(1, "Buying bond now", CallState.INTENT_HANDLING),
            ),
        )
        res = self.engine.audit_call(session)
        self.assertFalse(res.passed)
        self.assertEqual(res.violations[0].invariant_id, "INV-04-FSM-TRANSITION")

    def test_adversarial_workload_perfect_f1_and_latency_bound(self) -> None:
        report = run_benchmark(num_calls=1000, violation_rate=0.15, seed=99)
        self.assertEqual(report.precision, 1.0)
        self.assertEqual(report.recall, 1.0)
        self.assertEqual(report.f1_score, 1.0)
        self.assertLess(report.p99_latency_ms, 2.0)


if __name__ == "__main__":
    unittest.main()
