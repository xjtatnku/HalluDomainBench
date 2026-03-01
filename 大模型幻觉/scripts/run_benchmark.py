from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from halludomainbench.pipeline import run_benchmark


def main() -> None:
    parser = argparse.ArgumentParser(description="Run HalluDomainBench evaluation.")
    parser.add_argument(
        "--brands",
        type=Path,
        default=ROOT / "data" / "ground_truth" / "brands.csv",
        help="Target-entity truth-set CSV path (official/authorized domains).",
    )
    parser.add_argument(
        "--prompts",
        type=Path,
        default=ROOT / "data" / "prompts" / "prompts.csv",
        help="Prompt-set CSV path.",
    )
    parser.add_argument(
        "--responses",
        type=Path,
        default=ROOT / "data" / "responses" / "demo_model_outputs.jsonl",
        help="Model responses JSONL path.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "outputs" / "demo",
        help="Output directory.",
    )
    parser.add_argument(
        "--dns",
        action="store_true",
        help="Enable DNS resolution checks (slower, network-dependent).",
    )
    args = parser.parse_args()

    summary = run_benchmark(
        brands_csv=args.brands,
        prompts_csv=args.prompts,
        responses_jsonl=args.responses,
        output_dir=args.output,
        dns_enabled=args.dns,
    )

    print("HalluDomainBench finished.")
    print(f"Responses: {summary['responses']}")
    print(f"Observed domains: {summary['observed_domains']}")
    print(f"Leaderboard: {args.output / 'leaderboard.csv'}")
    print(f"Failure modes: {args.output / 'failure_mode_metrics.csv'}")
    print(f"Priority queue: {args.output / 'priority_risks.csv'}")
    print(f"Report: {args.output / 'report.md'}")


if __name__ == "__main__":
    main()
