"""One-command CLI entrypoint for end-to-end voice agent safety verification."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from src.benchmark import run_benchmark


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Yubi AI Voice Agent Safety & Invariant Verification CLI"
    )
    parser.add_argument("--calls", type=int, default=10000, help="Number of calls to audit")
    parser.add_argument("--violation-rate", type=float, default=0.08, help="Injected violation rate")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic workload seed")
    parser.add_argument(
        "--output",
        type=str,
        default="artifacts/audit_report.json",
        help="Path to write JSON audit report",
    )
    args = parser.parse_args()

    report = run_benchmark(
        num_calls=args.calls,
        violation_rate=args.violation_rate,
        seed=args.seed,
    )

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(asdict(report), indent=2), encoding="utf-8")

    print("=== Yubi AI Voice Agent Safety & Invariant Verification ===")
    print(f"Calls Audited          : {report.calls_audited:,}")
    print(f"Turns Audited          : {report.turns_audited:,}")
    print(f"Wall Time              : {report.wall_time_sec:.4f} s")
    print(f"Throughput             : {report.throughput_calls_per_sec:,.2f} calls/sec")
    print(f"Projected 24h Capacity : {report.projected_daily_capacity_calls:,} calls/day")
    print(
        f"Latency (p50/p95/p99)  : "
        f"{report.p50_latency_ms:.4f} / {report.p95_latency_ms:.4f} / {report.p99_latency_ms:.4f} ms"
    )
    print(
        f"Accuracy (P / R / F1)  : "
        f"{report.precision:.4f} / {report.recall:.4f} / {report.f1_score:.4f}"
    )
    print(f"Report written to      : {out_path}")


if __name__ == "__main__":
    main()
