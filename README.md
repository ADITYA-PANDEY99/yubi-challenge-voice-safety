# Yubi AI Voice Agent Safety & Invariant Verification (Problem 4)

A deterministic, sub-millisecond validation framework for continuously auditing autonomous AI voice agents at 100,000+ daily calls against PII leakage, regulatory compliance breaches, unsafe tool executions, and conversational state-machine violations.

## Quickstart (One-Command Execution)

Run the end-to-end audit on a 10,000-call adversarial workload:

```bash
python -m src.cli --calls 10000
```

Or using `make`:

```bash
make run
```

Or using Docker:

```bash
docker build -t yubi-voice-verifier .
docker run --rm yubi-voice-verifier
```

## Run Automated Tests

```bash
python -m unittest discover -s tests -p "test_*.py" -v
```

## Architecture

- `src/models.py`: Immutable domain models (`CallSession`, `Turn`, `ToolCall`, `PolicyViolation`, `AuditResult`, `CallState`).
- `src/invariants.py`: Pluggable deterministic invariant checkers:
  - `INV-01-PII-LEAKAGE`: Precompiled regex + Luhn checksum validation for PAN, Aadhaar, payment cards, and OTP/CVV leaks.
  - `INV-02-REGULATORY-COMPLIANCE`: DND quiet-hours enforcement (08:00–19:00 IST), anti-harassment, and prohibited financial guarantee detection.
  - `INV-03-TOOL-SAFETY`: Zero duplicate state-mutating tool executions (idempotency) and parameter bounds enforcement.
  - `INV-04-FSM-TRANSITION`: Deterministic finite-state machine (`GREETING -> CONSENT_CHECK -> AUTHENTICATION -> INTENT_HANDLING -> CLOSING`) verification.
- `src/engine.py`: `SafetyAuditEngine` for stateless, low-latency call and batch auditing.
- `src/simulator.py`: Dynamic, seeded adversarial workload generator.
- `src/benchmark.py` & `src/cli.py`: Benchmarking harness and CLI outputting `artifacts/audit_report.json`.
