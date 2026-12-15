"""Core logic for streamcheck: measure streaming HTTP response timing.

Pure statistics functions are separated from the network measurement so they
can be unit-tested on synthetic timestamps. This measures *transport timing*
(how chunks arrive), not model quality.
"""

from __future__ import annotations

import json
import math
import statistics
import time
import urllib.request
from dataclasses import dataclass, field

__all__ = [
    "RunResult",
    "aggregate",
    "analyze_timestamps",
    "format_report",
    "measure_once",
    "median",
    "percentile",
]


def median(values: list[float]) -> float:
    if not values:
        return 0.0
    return float(statistics.median(values))


def percentile(values: list[float], pct: float) -> float:
    """Nearest-rank percentile; pct in [0, 100]."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, math.ceil(pct / 100 * len(ordered)))
    return float(ordered[min(rank, len(ordered)) - 1])


def analyze_timestamps(
    start: float,
    chunk_times: list[float],
    chunk_sizes: list[int] | None = None,
    stall_threshold: float = 1.0,
) -> dict:
    """Summarize one streaming run from chunk arrival timestamps.

    start: when the request was sent. chunk_times: arrival time of each
    chunk (monotonic clock). Returns TTFT, gaps, jitter, stalls, totals.
    """
    if not chunk_times:
        return {
            "ttft_s": None, "total_s": 0.0, "chunks": 0, "bytes": 0,
            "gaps_s": [], "gap_median_s": 0.0, "gap_p95_s": 0.0,
            "gap_max_s": 0.0, "jitter_s": 0.0, "stalls": 0,
        }
    gaps = [b - a for a, b in zip(chunk_times, chunk_times[1:])]
    jitter = float(statistics.pstdev(gaps)) if len(gaps) > 1 else 0.0
    return {
        "ttft_s": chunk_times[0] - start,
        "total_s": chunk_times[-1] - start,
        "chunks": len(chunk_times),
        "bytes": sum(chunk_sizes or []),
        "gaps_s": gaps,
        "gap_median_s": median(gaps),
        "gap_p95_s": percentile(gaps, 95),
        "gap_max_s": max(gaps) if gaps else 0.0,
        "jitter_s": jitter,
        "stalls": sum(1 for g in gaps if g > stall_threshold),
    }


@dataclass
class RunResult:
    url: str
    status: int | None = None
    error: str | None = None
    stats: dict = field(default_factory=dict)


def measure_once(
    url: str,
    method: str = "GET",
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    timeout: float = 30.0,
    stall_threshold: float = 1.0,
    read_size: int = 4096,
) -> RunResult:
    """Run one streaming request and time chunk arrivals.

    Header values are used for the request only; they are never stored in
    the result or printed.
    """
    request = urllib.request.Request(url, data=data, method=method)
    for name, value in (headers or {}).items():
        request.add_header(name, value)
    start = time.monotonic()
    times: list[float] = []
    sizes: list[int] = []
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = response.status
            # read1() returns whatever has arrived; read(n) would block
            # until n bytes or EOF and hide the streaming pattern.
            read_chunk = getattr(response, "read1", response.read)
            while True:
                chunk = read_chunk(read_size)
                if not chunk:
                    break
                times.append(time.monotonic())
                sizes.append(len(chunk))
    except Exception as exc:  # network/HTTP errors are reported, not raised
        return RunResult(url=url, error=f"{type(exc).__name__}: {exc}")
    stats = analyze_timestamps(start, times, sizes, stall_threshold)
    return RunResult(url=url, status=status, stats=stats)


def aggregate(results: list[RunResult]) -> dict:
    """Aggregate median/p95 TTFT and gap across successful runs."""
    ok = [r for r in results if r.error is None and r.stats.get("ttft_s") is not None]
    ttfts = [r.stats["ttft_s"] for r in ok]
    all_gaps = [g for r in ok for g in r.stats["gaps_s"]]
    return {
        "runs": len(results),
        "successful": len(ok),
        "ttft_median_s": median(ttfts),
        "ttft_p95_s": percentile(ttfts, 95),
        "gap_median_s": median(all_gaps),
        "gap_p95_s": percentile(all_gaps, 95),
        "stalls_total": sum(r.stats["stalls"] for r in ok),
    }


def _ms(seconds: float | None) -> str:
    return "n/a" if seconds is None else f"{seconds * 1000:.0f} ms"


def format_report(results: list[RunResult], as_json: bool = False) -> str:
    agg = aggregate(results)
    if as_json:
        payload = {
            "runs": [
                {"url": r.url, "status": r.status, "error": r.error,
                 **{k: v for k, v in r.stats.items() if k != "gaps_s"}}
                for r in results
            ],
            "aggregate": agg,
        }
        return json.dumps(payload, indent=2) + "\n"
    lines = []
    for i, r in enumerate(results, 1):
        if r.error:
            lines.append(f"run {i}: ERROR {r.error}")
            continue
        s = r.stats
        lines.append(
            f"run {i}: status {r.status}, TTFT {_ms(s['ttft_s'])}, "
            f"total {s['total_s']:.2f}s, {s['chunks']} chunks, {s['bytes']} bytes, "
            f"gap median {_ms(s['gap_median_s'])}, gap p95 {_ms(s['gap_p95_s'])}, "
            f"jitter {_ms(s['jitter_s'])}, stalls {s['stalls']}"
        )
    lines.append(
        f"aggregate ({agg['successful']}/{agg['runs']} ok): "
        f"TTFT median {_ms(agg['ttft_median_s'])}, TTFT p95 {_ms(agg['ttft_p95_s'])}, "
        f"gap median {_ms(agg['gap_median_s'])}, gap p95 {_ms(agg['gap_p95_s'])}, "
        f"stalls total {agg['stalls_total']}"
    )
    return "\n".join(lines) + "\n"
