#!/usr/bin/env python3
"""RevInsight command-line entry point.

    python run.py seed              # (re)generate the synthetic dataset
    python run.py report            # run the agent graph, print the brief
    python run.py report --inject   # inject a wrong figure to watch the verifier catch it
    python run.py evaluate          # anomaly precision/recall + verifier check
"""
import argparse
import json
from revinsight.seed_data import seed
from revinsight.graph import run_report
from revinsight.evaluate import run_all
from revinsight.llm import provider_in_use
from revinsight.models import Report


def cmd_seed(_):
    print("Seeding synthetic RevOps data...")
    print(json.dumps(seed(), indent=2))


def cmd_report(args):
    print(f"LLM provider: {provider_in_use()}")
    result = run_report(window_weeks=args.weeks, inject_error=args.inject)
    print("\n--- agent trace ---")
    for line in result["log"]:
        print(" •", line)
    print("\n--- executive brief ---")
    print(Report(**result["report"]).summary_text())
    print(f"\ngroundedness={result.get('groundedness')} "
          f"verifier_passed={result.get('verifier_passed')} "
          f"revisions={result.get('revision_count')} "
          f"(persisted as report #{result.get('report_id')})")


def cmd_evaluate(_):
    print(json.dumps(run_all(), indent=2))


def main():
    p = argparse.ArgumentParser(description="RevInsight RevOps agent")
    sub = p.add_subparsers(required=True)
    s = sub.add_parser("seed"); s.set_defaults(fn=cmd_seed)
    r = sub.add_parser("report"); r.set_defaults(fn=cmd_report)
    r.add_argument("--weeks", type=int, default=8)
    r.add_argument("--inject", action="store_true", help="inject a wrong figure")
    e = sub.add_parser("evaluate"); e.set_defaults(fn=cmd_evaluate)
    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
