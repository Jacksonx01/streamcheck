# streamcheck

**测量流式 HTTP 响应的质量：首字延迟、chunk 间隔抖动、卡顿次数。把 LLM
流式输出的「手感」变成数字，重复跑几次就能对比不同接口、代理和网络线路，
不用靠感觉。**

**Measure streaming HTTP response quality — time to first chunk, inter-chunk
gap jitter, and stalls. Compare endpoints, proxies, or network paths with
repeatable runs instead of vibes.**

[English](README.md) · [中文](#快速开始)

- 零依赖，Python 3.9+，只用标准库
- 每轮明细 + 多轮聚合的 TTFT/间隔中位数与 p95
- 密钥不进命令行参数、不进报告：请求头的值按环境变量名读取
  （`--header-env Authorization=MY_KEY`）
- `--demo` 用本地临时服务器自测，不需要外网

## 快速开始

```bash
pip install streamcheck       # 发布到 PyPI 后
# 或从源码：
git clone https://github.com/Jacksonx01/streamcheck.git
cd streamcheck && pip install -e .

streamcheck --demo            # 本地演示服务器，延迟已知
streamcheck https://example.com/stream --repeat 5
```

演示输出（演示流里故意埋了一个 1.2 秒卡顿）：

```text
run 1: status 200, TTFT 82 ms, total 1.48s, 6 chunks, 90 bytes, gap median 50 ms, gap p95 1200 ms, jitter 460 ms, stalls 1
aggregate (1/1 ok): TTFT median 82 ms, TTFT p95 82 ms, gap median 50 ms, gap p95 1200 ms, stalls total 1
```

## 测 LLM 接口

```bash
export MY_API_KEY="Bearer ..."   # 完整的请求头值，不要提交到任何地方
streamcheck https://YOUR-ENDPOINT.example/v1/chat/completions \
  --method POST \
  --data @examples/openai-compatible-payload.json \
  --header-env "Authorization=MY_API_KEY" \
  --repeat 5 --json
```

参数：`--repeat N` 轮数、`--method GET|POST`、`--data @file.json` 或直接
文本、`--header-env NAME=ENV_VAR`（可重复）、`--timeout 秒`、
`--stall-ms 毫秒`（间隔超过它算一次卡顿，默认 1000）、`--json`。

## 数字怎么看

- **TTFT 首字延迟**：请求发出到第一个 chunk 到达。第一轮包含 DNS/TLS/
  建连，对比时看多轮中位数。
- **间隔中位数 / p95**：chunk 之间的时间。p95 就是用户感觉「卡了一下」
  的地方。
- **抖动 jitter**：间隔的标准差。中位数正常但抖动大，说明输出是一阵
  一阵涌出来的。
- **卡顿 stalls**：超过 `--stall-ms` 的间隔。一次长卡顿毁手感的程度，
  比中位数略高严重得多。

## 边界，说清楚

streamcheck 测的是**传输时序，不是模型质量**：首字快不代表答得对。
结果取决于整条网络路径（代理、地区、时段、服务商负载），对比要在相同
条件下连着跑，看中位数别看单轮。chunk 边界取决于服务器/代理怎么 flush；
有些代理会攒包再转发——这本身就是值得发现的问题。

## 库用法

```python
from streamcheck import measure_once, aggregate, format_report

results = [measure_once("https://example.com/stream") for _ in range(5)]
print(format_report(results))
print(aggregate(results))
```

## 贡献与许可证

见 [CONTRIBUTING.md](CONTRIBUTING.md)。MIT 许可证，见 [LICENSE](LICENSE)。
