"""CLI interface for code-graph."""
import argparse
import json
import sys
from pathlib import Path
from code_graph.graph import CodeGraph

def main() -> None:
    parser = argparse.ArgumentParser(
        description="code-graph: AST Blast Radius & Dependency Impact Analyzer for AI Agents"
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    impact_parser = subparsers.add_parser("impact", help="Calculate blast radius for a symbol")
    impact_parser.add_argument("symbol", help="Function, class, or variable name")
    impact_parser.add_argument("--root", default=".", help="Root directory to analyze")
    impact_parser.add_argument("--json", action="store_true", help="Output raw JSON")

    summary_parser = subparsers.add_parser("summary", help="Aggregate metrics for the codebase")
    summary_parser.add_argument("--root", default=".", help="Root directory to analyze")

    args = parser.parse_args()
    graph = CodeGraph(args.root).build()

    if args.command == "impact":
        res = graph.blast_radius(args.symbol)
        if args.json:
            print(json.dumps(res, indent=2))
        else:
            print(f"\n🎯 Blast Radius for symbol '{args.symbol}':")
            print(f"  • Definitions: {len(res['definitions'])}")
            for d in res['definitions']:
                print(f"    - {d['type']} in {d['file']}:{d['line']}")
            print(f"  • Total Usages: {res['total_usages']}")
            print(f"  • Affected Files ({res['affected_files_count']}):")
            for f in res['affected_files']:
                print(f"    - {f}")
            if res['direct_callers']:
                print(f"  • Direct Caller Functions: {', '.join(res['direct_callers'])}")
    elif args.command == "summary":
        res = graph.file_summary()
        print(json.dumps(res, indent=2))

if __name__ == "__main__":
    main()
