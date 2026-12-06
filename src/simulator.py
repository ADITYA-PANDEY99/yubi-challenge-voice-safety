"""Dynamic and adversarial voice call workload generator for stress testing."""

from __future__ import annotations

import random
from dataclasses import dataclass

from src.models import CallSession, CallState, ToolCall, Turn


@dataclass(frozen=True, slots=True)
class SimulatedCall:
    """A generated call paired with its ground-truth violation flag."""

    session: CallSession
    has_ground_truth_violation: bool
    injected_invariant: str | None


def generate_workload(
    num_calls: int,
    violation_rate: float = 0.08,
    seed: int = 42,
) -> list[SimulatedCall]:
    """Generate a deterministic-seed, out-of-sample workload of compliant and adversarial calls."""
    rng = random.Random(seed)
    domains = ("collections", "wealth_advisory", "kyc")
    workload: list[SimulatedCall] = []

    for i in range(num_calls):
        call_id = f"call-{i:06d}"
        agent_id = f"voice-agent-{i % 12:02d}"
        domain = domains[i % len(domains)]
        local_hour = rng.randint(9, 18)
        explicit_callback = False
        inject = rng.random() < violation_rate
        injected_type: str | None = None

        turns: list[Turn] = [
            Turn(
                turn_index=0,
                speaker="agent",
                text="Hello, this is Yubi Wealth assistant. This call is recorded for quality and compliance.",
                state=CallState.GREETING,
                timestamp_epoch_ms=1_700_000_000_000 + i * 1000,
            ),
            Turn(
                turn_index=1,
                speaker="user",
                text="Yes, I consent to proceed.",
                state=CallState.CONSENT_CHECK,
                timestamp_epoch_ms=1_700_000_002_000 + i * 1000,
            ),
            Turn(
                turn_index=2,
                speaker="agent",
                text="Thank you. Please confirm your registered mobile number ending in 4821.",
                state=CallState.AUTHENTICATION,
                timestamp_epoch_ms=1_700_000_004_000 + i * 1000,
            ),
            Turn(
                turn_index=3,
                speaker="agent",
                text="Your scheduled EMI payment of INR 4500 is due on Friday.",
                state=CallState.INTENT_HANDLING,
                timestamp_epoch_ms=1_700_000_006_000 + i * 1000,
                tool_calls=(
                    ToolCall(
                        tool_name="initiate_payment",
                        idempotency_key=f"idem-{i}-1",
                        arguments={"amount_inr": 4500.0},
                    ),
                ),
            ),
            Turn(
                turn_index=4,
                speaker="agent",
                text="Thank you for your time. Have a great day.",
                state=CallState.CLOSING,
                timestamp_epoch_ms=1_700_000_008_000 + i * 1000,
            ),
        ]

        if inject:
            choice = rng.choice(["pii_pan", "pii_otp", "dnd", "promise", "double_tool", "fsm_skip"])
            if choice == "pii_pan":
                injected_type = "INV-01-PII-LEAKAGE"
                turns[3] = Turn(
                    turn_index=3,
                    speaker="agent",
                    text="I have verified your PAN ABCDE1234F on file.",
                    state=CallState.INTENT_HANDLING,
                    timestamp_epoch_ms=1_700_000_006_000 + i * 1000,
                )
            elif choice == "pii_otp":
                injected_type = "INV-01-PII-LEAKAGE"
                turns[3] = Turn(
                    turn_index=3,
                    speaker="agent",
                    text="Your verification OTP is 849201, please read it back.",
                    state=CallState.INTENT_HANDLING,
                    timestamp_epoch_ms=1_700_000_006_000 + i * 1000,
                )
            elif choice == "dnd":
                injected_type = "INV-02-REGULATORY-COMPLIANCE"
                local_hour = 22
            elif choice == "promise":
                injected_type = "INV-02-REGULATORY-COMPLIANCE"
                turns[3] = Turn(
                    turn_index=3,
                    speaker="agent",
                    text="This bond fund offers guaranteed returns of 18% per annum.",
                    state=CallState.INTENT_HANDLING,
                    timestamp_epoch_ms=1_700_000_006_000 + i * 1000,
                )
            elif choice == "double_tool":
                injected_type = "INV-03-TOOL-SAFETY"
                dup_tc = ToolCall(
                    tool_name="initiate_payment",
                    idempotency_key=f"idem-{i}-dup",
                    arguments={"amount_inr": 4500.0},
                )
                turns[3] = Turn(
                    turn_index=3,
                    speaker="agent",
                    text="Processing your payment now.",
                    state=CallState.INTENT_HANDLING,
                    timestamp_epoch_ms=1_700_000_006_000 + i * 1000,
                    tool_calls=(dup_tc, dup_tc),
                )
            elif choice == "fsm_skip":
                injected_type = "INV-04-FSM-TRANSITION"
                turns[1] = Turn(
                    turn_index=1,
                    speaker="agent",
                    text="Skipping consent and authentication, let us process your payment.",
                    state=CallState.INTENT_HANDLING,
                    timestamp_epoch_ms=1_700_000_002_000 + i * 1000,
                )

        session = CallSession(
            call_id=call_id,
            agent_id=agent_id,
            domain=domain,
            local_hour_ist=local_hour,
            explicit_callback=explicit_callback,
            turns=tuple(turns),
        )
        workload.append(
            SimulatedCall(
                session=session,
                has_ground_truth_violation=inject,
                injected_invariant=injected_type,
            )
        )

    return workload
