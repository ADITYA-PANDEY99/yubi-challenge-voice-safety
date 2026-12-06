Submission Header: Problem 4 – AI Voice Agent Safety & Invariant Verification
Candidate Name: ADITYA PANDEY
Institution & Roll Identifier: Vellore Institute of Technology (VIT Bhopal) | 23BCE10787
GitHub Repository Link: https://github.com/ADITYA-PANDEY99/yubi-challenge-voice-safety
Target Commit Hash: [Exact 7-to-40 character SHA]

## 1. Problem Definition
Autonomous AI voice agents in financial services (collections, wealth advisory, KYC) operate at 100,000+ daily calls. At this scale, stochastic LLM outputs can leak PII, violate DND/anti-harassment regulations, make prohibited return guarantees, bypass consent/authentication gates, or double-execute state-mutating tools. We need a deterministic, continuous validation framework that audits every call and turn with sub-millisecond latency.

## 2. Solution Approach with Usecase
From the platform operator's perspective:
1. Voice agents emit structured `CallSession` payloads containing ordered `Turn`s, `CallState` tags, and `ToolCall`s.
2. `SafetyAuditEngine` evaluates each session against four composable `InvariantChecker`s (`PIILeakageInvariant`, `CompliancePolicyInvariant`, `ToolIdempotencyInvariant`, `StateMachineInvariant`).
3. Violations are returned deterministically with severity (`CRITICAL`/`HIGH`), turn index, and redacted evidence.
4. **Decision Trade-off**: We chose deterministic compiled-pattern, checksum, and FSM verification over an LLM-as-a-judge. LLM judges add 200–800 ms latency and non-deterministic false negatives; our deterministic core guarantees reproducible, sub-millisecond auditing.

## 3. User Interface Design
The system exposes a zero-dependency CLI (`python -m src.cli`) outputting human-readable throughput, latency percentiles, and accuracy metrics, alongside a machine-readable JSON report (`artifacts/audit_report.json`) for downstream alerting and dashboards.

## 4. System Architecture & Technical Approach
Let a call session $C = (h, b, [t_0, \dots, t_{n-1}])$ consist of local hour $h$, callback flag $b$, and turns $t_i$. Each invariant $I_k(C) \to V_k$ maps a session to a set of violations:
- **Data Structures**: Frozen `@dataclass(slots=True)` models minimize memory overhead and prevent accidental mutation.
- **Algorithms**:
  - `PIILeakageInvariant`: Precompiled regexes paired with Luhn checksum validation (`_luhn_valid`) to eliminate false positives on arbitrary 13–19 digit numbers.
  - `ToolIdempotencyInvariant`: Per-call `set[tuple[str, str]]` tracks `(tool_name, idempotency_key)` in $O(1)$ amortized time.
  - `StateMachineInvariant`: Transition table `dict[CallState, frozenset[CallState]]` validates FSM edges in $O(n)$ time.

## 5. Invariants, Concurrency & Edge Conditions
- **Guaranteed Invariants**:
  1. Zero unredacted PAN, Aadhaar, Luhn-valid card, or OTP/CVV in agent speech (`INV-01`).
  2. Strict DND quiet-hours (08:00–19:00 IST unless `explicit_callback=True`), zero harassment, zero guaranteed-return claims (`INV-02`).
  3. Zero duplicate state-mutating tool calls (`initiate_payment`, `waive_fee`, `update_kyc`) and bounded fee waivers ($\le 5000$ INR) (`INV-03`).
  4. Mandatory `GREETING -> CONSENT_CHECK -> AUTHENTICATION -> INTENT_HANDLING -> CLOSING` progression (`INV-04`).
- **Edge Cases Targeted**: User-spoken PII (must not trigger agent-leakage false positives), explicit callbacks during DND hours, duplicate idempotency keys, and skipped authentication states.

## 6. Empirical Benchmarks & Performance Metrics
Evaluated on Python 3.14.3 (Windows, single-threaded) against a 10,000-call (50,000-turn) adversarial workload (`seed=42`, `violation_rate=0.08`):
- **Wall Time**: `0.4300 s`
- **Throughput**: `23,254.51 calls/sec` (`116,272.55 turns/sec`)
- **Projected 24h Capacity**: `2,009,189,717 calls/day` (>20,000× the 100k/day requirement)
- **Latency**: `p50 = 0.0347 ms`, `p95 = 0.0658 ms`, `p99 = 0.0995 ms`
- **Accuracy**: `Precision = 1.0000`, `Recall = 1.0000`, `F1 = 1.0000`

## 7. Trade-Off Analysis & Scalability Limits
- **Trade-off**: Purely deterministic rules achieve extreme speed and zero false negatives on known policy classes, at the cost of not detecting novel, semantically paraphrased harassment without adding a secondary async classifier.
- **10× Scale Bottleneck & Remediation**: At 10×–100× scale with network I/O and persistent audit logging, single-process ingestion would saturate. Remediation: partition Kafka call streams by `call_id` across stateless worker replicas running `SafetyAuditEngine`, with async batch writes to ClickHouse/S3.

## 8. AI Assistance Audit Log (Mandatory)
- **Tools Used**: Antigravity AI coding assistant.
- **Flawed Logic Diagnosed & Fixed**: During initial regex design for payment card detection, a naive `\d{13,19}` pattern would flag long numeric reference IDs or timestamps as credit card leaks. We diagnosed this false-positive risk and added `_luhn_valid()` checksum verification over digit-normalized candidates, ensuring only mathematically valid card numbers trigger `INV-01-PII-LEAKAGE`.
