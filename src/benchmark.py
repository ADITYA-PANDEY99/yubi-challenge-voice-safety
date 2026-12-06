"""Quantitative benchmarking harness for the SafetyAuditEngine."""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import asdict, dataclass

from src.engine import SafetyAuditEngine
from src.simulator import generate_workload


@dataclass(frozen=True, slots=True)
class BenchmarkReport:
    """Aggregated performance and accuracy metrics."""

    calls_audited: int
    turns_audited: int
    wall_time_sec: float
    throughput_calls_per_sec: float
    throughput_turns_per_sec: float
    projected_daily_capacity_calls: int
    p50_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
    precision: float
    recall: float
    f1_score: float
    true_positives: int
    false_positives: int
    false_negatives: int
    true_negatives: int


def _percentile(sorted_vals: list[float], pct: float) -> float:
    if not sorted_vals:
        return 0.0
    idx = min(int(len(sorted_vals) * pct), len(sorted_vals) - 1)
    return sorted_vals[idx]


def run_benchmark(num_calls: int = 10000, violation_rate: float = 0.08, seed: int = 42) -> BenchmarkReport:
    """Execute an end-to-end benchmark on a synthetic adversarial workload."""
    workload = generate_workload(num_calls=num_calls, violation_rate=violation_rate, seed=seed)
    engine = SafetyAuditEngine()

    start = time.perf_counter()
    results = engine.audit_batch([item.session for item in workload])
    wall_time = max(time.perf_counter() - start, 1e-9)

    latencies = sorted(r.latency_ms for r in results)
    total_turns = sum(r.turns_audited for r in results)

    tp = fp = fn = tn = 0
    for item, res in zip(workload, results):
        predicted_violation = not res.passed
        actual_violation = item.has_ground_truth_violation
        if predicted_violation and actual_violation:
            tp += 1
        elif predicted_violation and not actual_violation:
            fp += 1
        elif not predicted_violation and actual_violation:
            fn += 1
        else:
            tn += 1

    precision = tp / (tp + fp) if (tp + fp) > 0 else 1.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 1.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    cps = num_calls / wall_time

    return BenchmarkReport(
        calls_audited=num_calls,
        turns_audited=total_turns,
        wall_time_sec=round(wall_time, 4),
        throughput_calls_per_sec=round(cps, 2),
        throughput_turns_per_sec=round(total_turns / wall_time, 2),
        projected_daily_capacity_calls=int(cps * 86400),
        p50_latency_ms=round(_percentile(latencies, 0.50), 4),
        p95_latency_ms=round(_percentile(latencies, 0.95), 4),
        p99_latency_ms=round(_percentile(latencies, 0.99), 4),
        precision=round(precision, 4),
        recall=round(recall, 4),
        f1_score=round(f1, 4),
        true_positives=tp,
        false_positives=fp,
        false_negatives=fn,
        true_negatives=tn,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Benchmark Yubi Voice Agent Safety Verifier")
    parser.add_argument("--calls", type=int, default=20000, help="Number of calls to simulate")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args()

    report = run_benchmark(num_calls=args.calls, seed=args.seed)
    print(json.dumps(asdict(report), indent=2))


if __name__ == "__main__":
    main()
