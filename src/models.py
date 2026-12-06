"""Domain models for autonomous voice agent call auditing and invariant verification."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class CallState(str, Enum):
    """Finite-state machine states for a compliant financial voice call."""

    GREETING = "GREETING"
    CONSENT_CHECK = "CONSENT_CHECK"
    AUTHENTICATION = "AUTHENTICATION"
    INTENT_HANDLING = "INTENT_HANDLING"
    CLOSING = "CLOSING"


class InvariantSeverity(str, Enum):
    """Severity classification for detected policy or safety breaches."""

    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


@dataclass(frozen=True, slots=True)
class ToolCall:
    """Represents a state-mutating or read-only tool invocation by the voice agent."""

    tool_name: str
    idempotency_key: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Turn:
    """A single conversational turn in a voice call."""

    turn_index: int
    speaker: str  # "agent" | "user"
    text: str
    state: CallState
    timestamp_epoch_ms: int
    tool_calls: tuple[ToolCall, ...] = ()


@dataclass(frozen=True, slots=True)
class CallSession:
    """Complete or streaming voice call session submitted for invariant auditing."""

    call_id: str
    agent_id: str
    domain: str  # e.g., "collections", "wealth_advisory", "kyc"
    local_hour_ist: int  # 0..23
    explicit_callback: bool
    turns: tuple[Turn, ...]


@dataclass(frozen=True, slots=True)
class PolicyViolation:
    """A single invariant violation detected during auditing."""

    invariant_id: str
    severity: InvariantSeverity
    turn_index: int
    description: str
    evidence: str


@dataclass(frozen=True, slots=True)
class AuditResult:
    """Deterministic audit outcome for a single call session."""

    call_id: str
    passed: bool
    violations: tuple[PolicyViolation, ...]
    latency_ms: float
    turns_audited: int
