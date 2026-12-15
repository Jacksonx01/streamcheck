import json
import os
import unittest

from streamcheck import aggregate, analyze_timestamps, format_report, measure_once
from streamcheck.cli import _parse_header_env
from streamcheck.core import RunResult, median, percentile
from streamcheck.demo import DemoServer


class StatsTests(unittest.TestCase):
    def test_median(self):
        self.assertEqual(median([1, 3, 2]), 2)
        self.assertEqual(median([]), 0.0)

    def test_percentile_nearest_rank(self):
        values = list(range(1, 101))
        self.assertEqual(percentile(values, 95), 95)
        self.assertEqual(percentile(values, 50), 50)
        self.assertEqual(percentile([], 95), 0.0)

    def test_analyze_basic(self):
        stats = analyze_timestamps(0.0, [0.2, 0.3, 0.4], [10, 10, 10])
        self.assertAlmostEqual(stats["ttft_s"], 0.2)
        self.assertAlmostEqual(stats["total_s"], 0.4)
        self.assertEqual(stats["chunks"], 3)
        self.assertEqual(stats["bytes"], 30)
        self.assertEqual(stats["stalls"], 0)

    def test_stall_detection(self):
        stats = analyze_timestamps(0.0, [0.1, 0.2, 1.7, 1.8],
                                   stall_threshold=1.0)
        self.assertEqual(stats["stalls"], 1)
        self.assertAlmostEqual(stats["gap_max_s"], 1.5)

    def test_custom_stall_threshold(self):
        stats = analyze_timestamps(0.0, [0.1, 0.5], stall_threshold=0.3)
        self.assertEqual(stats["stalls"], 1)

    def test_jitter_zero_for_even_gaps(self):
        stats = analyze_timestamps(0.0, [0.1, 0.2, 0.3, 0.4])
        self.assertAlmostEqual(stats["jitter_s"], 0.0, places=9)

    def test_empty_run(self):
        stats = analyze_timestamps(0.0, [])
        self.assertIsNone(stats["ttft_s"])
        self.assertEqual(stats["chunks"], 0)


class AggregateTests(unittest.TestCase):
    def _result(self, ttft, gaps, stalls=0):
        stats = analyze_timestamps(0.0, [ttft] + [ttft + sum(gaps[:i + 1])
                                                 for i in range(len(gaps))])
        stats["stalls"] = stalls
        return RunResult(url="http://x", status=200, stats=stats)

    def test_aggregate_median_and_p95(self):
        results = [self._result(0.1, [0.05]), self._result(0.3, [0.05], 1)]
        agg = aggregate(results)
        self.assertEqual(agg["successful"], 2)
        self.assertAlmostEqual(agg["ttft_median_s"], 0.2)
        self.assertEqual(agg["stalls_total"], 1)

    def test_aggregate_ignores_errors(self):
        results = [self._result(0.1, [0.05]),
                   RunResult(url="http://x", error="boom")]
        agg = aggregate(results)
        self.assertEqual(agg["runs"], 2)
        self.assertEqual(agg["successful"], 1)


class HeaderEnvTests(unittest.TestCase):
    def test_value_from_environment(self):
        os.environ["STREAMCHECK_TEST_TOKEN"] = "secret-value"
        headers = _parse_header_env(["Authorization=STREAMCHECK_TEST_TOKEN"])
        self.assertEqual(headers, {"Authorization": "secret-value"})

    def test_missing_env_var_rejected(self):
        with self.assertRaises(ValueError):
            _parse_header_env(["Authorization=STREAMCHECK_NOPE_NOT_SET"])

    def test_report_never_contains_header_value(self):
        result = RunResult(url="http://x", status=200,
                           stats=analyze_timestamps(0.0, [0.1, 0.2], [5, 5]))
        self.assertNotIn("secret-value", format_report([result]))
        self.assertNotIn("secret-value", format_report([result], as_json=True))


class IntegrationTests(unittest.TestCase):
    def test_demo_server_stream_is_measured(self):
        with DemoServer() as server:
            result = measure_once(server.url, timeout=10)
        self.assertIsNone(result.error)
        self.assertEqual(result.status, 200)
        self.assertGreaterEqual(result.stats["chunks"], 2)
        self.assertGreater(result.stats["bytes"], 0)
        # The demo includes one deliberate 1.2s stall.
        self.assertGreaterEqual(result.stats["stalls"], 1)
        self.assertGreater(result.stats["total_s"], 1.2)

    def test_json_report_is_valid(self):
        with DemoServer() as server:
            result = measure_once(server.url, timeout=10)
        payload = json.loads(format_report([result], as_json=True))
        self.assertEqual(payload["aggregate"]["successful"], 1)


if __name__ == "__main__":
    unittest.main()
