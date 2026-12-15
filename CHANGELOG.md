# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-15

### Added

- `streamcheck URL`: measure streaming HTTP timing — TTFT, inter-chunk gap
  median/p95, jitter, stalls, total time, bytes, chunks — with `--repeat`
  aggregation (median/p95 across runs).
- `--method POST`, `--data @file.json`, `--timeout`, `--stall-ms`, `--json`.
- `--header-env NAME=ENV_VAR`: header values read from environment variables
  by name, never from argv and never printed in reports.
- `--demo`: local throwaway streaming server with known delays (including a
  deliberate stall) for smoke tests and CI without external network.
- Library API: `measure_once`, `analyze_timestamps`, `aggregate`,
  `format_report`. English and Chinese READMEs.
