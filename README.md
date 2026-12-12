<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/typing-dark.svg">
    <img src="./docs/typing-light.svg" alt="CJstate: Go backend and infrastructure" width="760">
  </picture>
</div>

<div align="center">
  <img src="./docs/hero.svg" alt="CJstate: merged upstream work and live metrics" width="100%">
</div>

<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/snake-dark.svg?v=2">
    <img src="./docs/snake-light.svg?v=2" alt="CJstate contribution graph snake" width="100%">
  </picture>
</div>

## <img src="./docs/wave.svg" width="30" alt=""> About

I work on failure paths. A writer that accepts six of eight bytes and reports success.
A protocol frame that overflows an `int`. A UTF-8 boundary that splits a character. Most of
that code belongs to someone else, so the fix goes upstream.

The loop is the same every time: reproduce it, write the test that fails, fix the root
cause, leave the suite green.

## 🔧 Selected upstream work

| Repository | Change | What broke |
|:--|:--|:--|
| [`klauspost/compress`](https://github.com/klauspost/compress/pull/1316) | `Close` reports short writes of the gzip CRC/ISIZE footer | A destination that took 4 of 8 footer bytes produced a truncated stream and a `nil` error |
| [`klauspost/pgzip`](https://github.com/klauspost/pgzip/pull/90) | Short writes in the gzip header and optional fields are reported | A short `Write` in the header left a half-written stream with no error returned |
| [`valyala/fasthttp`](https://github.com/valyala/fasthttp/pull/2541) | `io.ErrShortWrite` from five `WriteTo` paths | `Args`, `Cookie`, `URI` and both header types returned one `Write` result unchanged, so short writes vanished |
| [`valyala/fasthttp`](https://github.com/valyala/fasthttp/pull/2638) | No protocol in a request line is reported without quoting the whole header block | In secure-log mode a malformed first line dumped `Cookie` and `Authorization` into the error |
| [`prometheus/prometheus`](https://github.com/prometheus/prometheus/pull/20352) | Map `GAUGE_HISTOGRAM` to its metadata type in remote write | `dto` spells it with an underscore, the lookup table doesn't, so gauge histograms shipped as `UNKNOWN` |
| [`sveltejs/svelte`](https://github.com/sveltejs/svelte/pull/19551) | Report invalid transition modifiers at compile time | A bad modifier reached the runtime and threw instead of failing the build |
| [`nats-io/nats.go`](https://github.com/nats-io/nats.go/pull/2261) | Reject overflow when parsing protocol integers | An oversized length wrapped during parsing and could mis-frame the connection |
| [`prometheus/client_golang`](https://github.com/prometheus/client_golang/pull/2221) | `promlint` no longer panics on a `MetricFamily` without a name | One unnamed family took down the linter instead of being reported as a finding |
| [`tailscale/tailcat`](https://github.com/tailscale/tailcat/pull/191) | Keep connection addresses after a half close | The remote address was dropped at half close, breaking callers that log or route by peer |
| [`dagucloud/dagu`](https://github.com/dagucloud/dagu/pull/3579) | Let an act retry a smaller batch after a partial overrun | A model that sent 6 actions with 5 left was told the budget was gone, and stopped working |

The largest cluster is in
[`dagu`](https://github.com/dagucloud/dagu/pulls?q=is%3Apr+author%3ACJstate+is%3Amerged):
executor config validation across eight backends, `until` retry exhaustion, and
`foreach` environment scope.

## <img src="./docs/rocket.svg" width="30" alt=""> Things I built

**[Veritas-Harness](https://github.com/CJstate/Veritas-Harness)** is an agent harness where a run
can be checked instead of trusted. Every tool call, model reply and MCP request lands in a
hash-chained JSONL log. `veritas replay` verifies the chain, re-runs the tool half offline and
compares every result by SHA-256. Pure standard library, 141 tests, CI on Linux, Windows and
macOS across Python 3.10 to 3.13.

**[EvalGuard](https://github.com/CJstate/EvalGuard)** is a CI gate for LLM evaluation results. It
separates a real regression from noise with a relative threshold and a pooled standard-error band
over `lm-evaluation-harness` output, so a third-decimal wobble does not turn the build red.
107 tests, standard library only, offline demo included.

## 🧪 How I work

1. **Reproduce it.** A script, not a hunch. If I cannot make it fail twice, it is not a bug
   report yet.
2. **Write the failing test.** The diff starts red, or it does not start.
3. **Fix the class, not the instance.** The narrowest change that makes this kind of bug
   impossible.
4. **Leave the suite green.** And say exactly what I ran, so a maintainer can check it in one
   command.

## 🧰 Toolbox

<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/stack-dark.svg">
    <img src="./docs/stack-light.svg" alt="Go, Python, Kubernetes, Prometheus, Docker, Linux, GitHub Actions, pytest" width="900">
  </picture>
</div>

<!-- TODAY-PR-BLOCK:BEGIN -->

## <img src="./docs/wave.svg" width="30" alt=""> Today's upstream (2026-12-12)

Fourteen regression-tested fixes sent upstream today, all open for review:

| Repository | PR | Fix |
|:--|:--|:--|
| [`soxoj/maigret`](https://github.com/soxoj/maigret) | [#3757](https://github.com/soxoj/maigret/pull/3757) | Handle empty field names in CaseConverter |
| [`kunchenguid/no-mistakes`](https://github.com/kunchenguid/no-mistakes) | [#1906](https://github.com/kunchenguid/no-mistakes/pull/1906) | doctor verifies gh supports api --slurp |
| [`Ryder191/haloflux`](https://github.com/Ryder191/haloflux) | [#7](https://github.com/Ryder191/haloflux/pull/7) | URL preset wins over saved values |
| [`CharlesPikachu/musicdl`](https://github.com/CharlesPikachu/musicdl) | [#124](https://github.com/CharlesPikachu/musicdl/pull/124) | HLS download with progress omitted |
| [`htdt/godogen`](https://github.com/htdt/godogen) | [#61](https://github.com/htdt/godogen/pull/61) | Keep edge pixels slicing a non-dividing grid |
| [`hiyouga/LlamaFactory`](https://github.com/hiyouga/LlamaFactory) | [#11114](https://github.com/hiyouga/LlamaFactory/pull/11114) | Escape string args in LFM2 tool calls |
| [`wzpan/wukong-robot`](https://github.com/wzpan/wukong-robot) | [#362](https://github.com/wzpan/wukong-robot/pull/362) | Fix greedy image URL regex in history |
| [`usestrix/strix`](https://github.com/usestrix/strix) | [#1971](https://github.com/usestrix/strix/pull/1971) | Treat zero-padded versions as equal |
| [`Panniantong/Agent-Reach`](https://github.com/Panniantong/Agent-Reach) | [#1088](https://github.com/Panniantong/Agent-Reach/pull/1088) | Return None for out-of-range unix time |
| [`firecrawl/pdf-inspector`](https://github.com/firecrawl/pdf-inspector) | [#712](https://github.com/firecrawl/pdf-inspector/pull/712) | Keep balanced parens + query in URLs |
| [`wrong-nebula/bonedry`](https://github.com/wrong-nebula/bonedry) | [#18](https://github.com/wrong-nebula/bonedry/pull/18) | Honor fill="none" inside a filled group |
| [`vercel-labs/skills`](https://github.com/vercel-labs/skills) | [#3069](https://github.com/vercel-labs/skills/pull/3069) | Trim leading/trailing dots in linear time |
| [`alibaba/page-agent`](https://github.com/alibaba/page-agent) | [#799](https://github.com/alibaba/page-agent/pull/799) | Stop at exactly maxSteps |
| [`cordiverse/cordis`](https://github.com/cordiverse/cordis) | [#445](https://github.com/cordiverse/cordis/pull/445) | head() rejects error statuses |

Each diff starts red and ends green; the failing test is named in the PR body.

<!-- TODAY-PR-BLOCK:END -->

## 📫 Contact

Electrical engineering undergraduate, graduating in 2027. I learned Go by reading other
people's servers and sending them patches, and the patches are the transcript.

Open to backend and infrastructure roles:
[1507965754@qq.com](mailto:1507965754@qq.com) · [github.com/CJstate](https://github.com/CJstate)
