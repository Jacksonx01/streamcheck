"""streamcheck: measure streaming HTTP response timing quality."""

from .core import (
    RunResult,
    aggregate,
    analyze_timestamps,
    format_report,
    measure_once,
)

__version__ = "0.1.0"

__all__ = [
    "RunResult",
    "__version__",
    "aggregate",
    "analyze_timestamps",
    "format_report",
    "measure_once",
]
