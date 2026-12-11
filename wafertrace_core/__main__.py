"""Command line: python -m wafertrace_core run|serve"""
from __future__ import annotations

import argparse
import json
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="wafertrace")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run", help="Run the pipeline and write the report")
    serve = sub.add_parser("serve", help="Serve the static report")
    serve.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)

    if args.cmd == "run":
        from wafertrace_core.pipeline import run_pipeline

        result = run_pipeline(write=True)
        summary = {
            "fab_planted_rank": result["root_cause"]["fab"]["hit"],
            "mfi_officer_rank": result["root_cause"]["microfinance"]["hit"],
            "mfi_branch_rank": result["root_cause"]["microfinance"]["branch_hit"],
            "models": {k: v["accuracy"] for k, v in result["models"].items()},
        }
        print(json.dumps(summary, indent=2, default=str))
        return

    site = ROOT / "site"
    if not (site / "index.html").exists():
        from wafertrace_core.pipeline import run_pipeline

        run_pipeline(write=True)
    handler = partial(SimpleHTTPRequestHandler, directory=str(site))
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler)
    print(f"Serving http://127.0.0.1:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
