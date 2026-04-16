#!/usr/bin/env python3
"""
AI Agent Orchestrator - CLI
Run multi-agent task orchestration from the terminal.

Usage:
    python main.py "Build a Python web scraper for e-commerce product data"
    python main.py "Analyze the pros and cons of microservices vs monolith" --session my-project
    python main.py "Write a blog post about LangGraph" --no-reflect --output result.md
"""

import argparse
import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from src.agents.orchestrator import Orchestrator
from src.utils.logger import get_logger

logger = get_logger("cli")


def main():
    parser = argparse.ArgumentParser(
        description="AI Agent Orchestrator — Multi-agent task execution",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py "Write a FastAPI authentication system with JWT"
  python main.py "Compare LangChain vs LlamaIndex for production RAG" --session research
  python main.py "Create a data analysis report on Python adoption trends" --output report.md
  python main.py "Debug this code: def fib(n): return fib(n-1)+fib(n-2)" --no-reflect
        """
    )
    parser.add_argument("task", help="Task for the agent team to execute")
    parser.add_argument("--session", "-s", default=None, help="Session ID for memory continuity")
    parser.add_argument("--context", "-c", default=None, help="Additional context for the task")
    parser.add_argument("--no-reflect", action="store_true", help="Skip reflection step")
    parser.add_argument("--output", "-o", default=None, help="Save final answer to file")
    parser.add_argument("--json", action="store_true", help="Output full JSON result")

    args = parser.parse_args()

    print(f"\n{'='*60}")
    print(f"  AI Agent Orchestrator")
    print(f"{'='*60}")
    print(f"  Task   : {args.task}")
    print(f"  Session: {args.session or 'new'}")
    print(f"  Reflect: {not args.no_reflect}")
    print(f"{'='*60}\n")

    orch = Orchestrator(session_id=args.session)
    result = orch.run(args.task, context=args.context, reflect=not args.no_reflect)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("\n📋 EXECUTION PLAN")
        print("-" * 40)
        plan = result["plan"]
        print(f"Strategy: {plan.get('plan_summary', '')}")
        for t in plan.get("tasks", []):
            deps = f" (depends on: {', '.join(t['depends_on'])})" if t.get("depends_on") else ""
            print(f"  [{t['task_id']}] {t['agent'].upper()}: {t['instruction'][:80]}{deps}")

        print("\n🤖 AGENT EXECUTION")
        print("-" * 40)
        for log in result.get("execution_log", []):
            print(f"  {log['task_id']} ({log['agent']}) — {log['duration_s']}s, {log['tokens']['output']} tokens")

        if result.get("reflection"):
            ref = result["reflection"]
            print(f"\n🔍 REFLECTION")
            print("-" * 40)
            print(f"  Quality    : {ref.get('quality_score', 0):.0%}")
            print(f"  Completeness: {ref.get('completeness', 0):.0%}")
            if ref.get("issues"):
                print(f"  Issues     : {', '.join(ref['issues'])}")

        print("\n✅ FINAL ANSWER")
        print("=" * 60)
        print(result["final_answer"])

        stats = result["stats"]
        print(f"\n{'='*60}")
        print(f"  Agents used : {', '.join(stats['agents_used'])}")
        print(f"  Total tokens: {stats['total_tokens']:,}")
        print(f"  Duration    : {stats['total_duration_s']:.1f}s")
        print(f"  Session     : {result['session_id']}")
        print(f"{'='*60}\n")

    if args.output:
        with open(args.output, "w") as f:
            f.write(result["final_answer"])
        print(f"Answer saved to: {args.output}")


if __name__ == "__main__":
    main()
