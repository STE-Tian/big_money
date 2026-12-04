#!/usr/bin/env python
"""Run the V2 P5 research agent.

The default path is offline. It reads the published P2 summary and writes a
Chinese report. It does not call an LLM API, and it does not place orders.

    uv run python scripts/run_v2_research_agent.py --question "根据已有 P2 结果，是否存在可交易优势？"
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from pquant.agents.p5_workflow import run_p5_research
from pquant.domain.errors import LiveTradingDisabledError, SafetyError


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the Big Money V2 P5 research agent. Offline by default. No orders.")
    parser.add_argument(
        "--question",
        default="根据已有 P2 结果，是否存在可交易优势？",
        help="Research question. The agent may not treat it as permission to retune or trade.",
    )
    parser.add_argument("--root", type=Path, default=None, help="Project root. Defaults to the directory that contains configs/.")
    parser.add_argument("--out", type=Path, default=None, help="Optional path for the markdown report.")
    parser.add_argument(
        "--retrain",
        action="store_true",
        help="Call scripts/train_v2_p2.py with the pre-registered config before reading artifacts. No grid overrides.",
    )
    args = parser.parse_args(argv)
    try:
        result = run_p5_research(args.question, root=args.root, retrain=args.retrain)
    except (SafetyError, LiveTradingDisabledError) as exc:
        print(f"research agent refused the request: {exc}", file=sys.stderr)
        return 2
    report = str(result.get("report") or "")
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(report, encoding="utf-8")
    sys.stdout.write(report)
    if not report.endswith("\n"):
        sys.stdout.write("\n")
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
