"""Command line interface for streamcheck."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from . import __version__
from .core import format_report, measure_once
from .demo import DemoServer


def _parse_header_env(items: list[str]) -> dict[str, str]:
    """--header-env Authorization=MY_TOKEN_ENV -> {Authorization: os.environ[...]}.

    Values come from the environment by name so secrets never appear in
    argv (visible in process listings) or in any report.
    """
    headers = {}
    for item in items:
        if "=" not in item:
            raise ValueError(f"--header-env expects NAME=ENV_VAR, got {item!r}")
        name, env_var = item.split("=", 1)
        if env_var not in os.environ:
            raise ValueError(f"environment variable {env_var} is not set")
        headers[name] = os.environ[env_var]
    return headers


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="streamcheck",
        description="Measure streaming HTTP response quality: time to first "
                    "chunk, inter-chunk gap jitter, and stalls — the feel "
                    "of LLM token streaming.")
    parser.add_argument("url", nargs="?", help="URL to measure")
    parser.add_argument("--demo", action="store_true",
                        help="measure a local throwaway streaming server "
                             "(no external network)")
    parser.add_argument("--repeat", type=int, default=1,
                        help="number of runs (default 1)")
    parser.add_argument("--method", choices=["GET", "POST"], default="GET")
    parser.add_argument("--data", help="request body: @file.json or literal text")
    parser.add_argument("--header-env", action="append", default=[],
                        metavar="NAME=ENV_VAR",
                        help="header whose value is read from an environment "
                             "variable, e.g. Authorization=MY_TOKEN_ENV")
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument("--stall-ms", type=float, default=1000.0,
                        help="gap longer than this counts as a stall")
    parser.add_argument("--json", action="store_true", help="JSON report")
    parser.add_argument("--version", action="version",
                        version=f"streamcheck {__version__}")
    args = parser.parse_args(argv)

    if args.repeat < 1:
        parser.error("--repeat must be >= 1")
    if not args.demo and not args.url:
        parser.error("give a URL or use --demo")

    try:
        headers = _parse_header_env(args.header_env)
        data = None
        if args.data:
            data = (Path(args.data[1:]).read_bytes()
                    if args.data.startswith("@")
                    else args.data.encode())
            headers.setdefault("Content-Type", "application/json")
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    def run(url: str):
        return [measure_once(url, method=args.method, data=data,
                             headers=headers, timeout=args.timeout,
                             stall_threshold=args.stall_ms / 1000)
                for _ in range(args.repeat)]

    if args.demo:
        with DemoServer() as server:
            results = run(server.url)
    else:
        results = run(args.url)

    sys.stdout.write(format_report(results, as_json=args.json))
    return 0 if any(r.error is None for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
