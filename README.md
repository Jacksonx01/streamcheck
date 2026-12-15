# streamcheck

**Measure streaming HTTP response quality — time to first chunk, inter-chunk
gap jitter, and stalls. It is the "feel" of LLM token streaming, as numbers:
compare endpoints, proxies, or network paths with repeatable runs instead of
vibes.**

**测量流式 HTTP 响应的质量：首字延迟、chunk 间隔抖动、卡顿次数。把 LLM
流式输出的「手感」变成数字，重复跑几次就能对比不同接口、代理和网络线路，
不用靠感觉。**

[中文说明](README.zh-CN.md) · [English](#quick-start)

- Zero dependencies, Python 3.9+, standard library only.
- Per-run stats plus aggregate median/p95 for TTFT and chunk gaps.
- Secrets stay out of argv and reports: header values are read from
  environment variables by name (`--header-env Authorization=MY_KEY`).
- `--demo` runs against a local throwaway server — no network needed.

## Quick start

```bash
pip install streamcheck       # once published to PyPI
# or from source:
git clone https://github.com/Jacksonx01/streamcheck.git
cd streamcheck && pip install -e .

streamcheck --demo            # local demo server, known delays
streamcheck https://example.com/stream --repeat 5
```

Demo output (the demo stream includes one deliberate 1.2s stall):

```text
run 1: status 200, TTFT 82 ms, total 1.48s, 6 chunks, 90 bytes, gap median 50 ms, gap p95 1200 ms, jitter 460 ms, stalls 1
aggregate (1/1 ok): TTFT median 82 ms, TTFT p95 82 ms, gap median 50 ms, gap p95 1200 ms, stalls total 1
```

## Measuring an LLM endpoint

```bash
export MY_API_KEY="Bearer ..."   # full header value; never commit it
streamcheck https://YOUR-ENDPOINT.example/v1/chat/completions \
  --method POST \
  --data @examples/openai-compatible-payload.json \
  --header-env "Authorization=MY_API_KEY" \
  --repeat 5 --json
```

Options: `--repeat N`, `--method GET|POST`, `--data @file.json` or literal
text, `--header-env NAME=ENV_VAR` (repeatable), `--timeout SECONDS`,
`--stall-ms MS` (gap longer than this counts as a stall, default 1000),
`--json`.

## What the numbers mean

- **TTFT** — request sent to first chunk received. Includes DNS/TLS/connect
  on the first run; compare medians across repeats.
- **Gap median / p95** — time between chunks. p95 is where users feel
  "it froze for a moment".
- **Jitter** — standard deviation of gaps. High jitter with a fine median
  means bursty delivery.
- **Stalls** — gaps over `--stall-ms`. One long stall ruins the feel more
  than a slightly higher median.

## Limits, honestly

streamcheck measures **transport timing, not model quality**: a fast TTFT
says nothing about answer correctness. Results depend on the whole network
path (your proxy, region, time of day, provider load), so compare runs made
back-to-back under the same conditions, and prefer medians over single runs.
Chunk boundaries are whatever the server/proxy flushes; some proxies buffer
and re-chunk, which is itself a finding worth seeing.

## Library use

```python
from streamcheck import measure_once, aggregate, format_report

results = [measure_once("https://example.com/stream") for _ in range(5)]
print(format_report(results))
print(aggregate(results))
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Reports with a reproducible local
server setup are especially welcome.

## License

MIT — see [LICENSE](LICENSE).
