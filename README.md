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

## 🏢 Organizations

<table>
  <tr>
    <td width="64" valign="middle"><a href="https://github.com/CursorTouch"><img src="https://avatars.githubusercontent.com/u/201312842?v=4" width="48" alt="CursorTouch"></a></td>
    <td valign="middle">
      <strong><a href="https://github.com/CursorTouch">CursorTouch</a></strong><br>
      Maintainer of <a href="https://github.com/CursorTouch/Windows-MCP"><code>Windows-MCP</code></a> — MCP server for computer use on Windows, 13k+ stars.
    </td>
  </tr>
</table>

## 🔧 Selected upstream work

Selected upstream fixes in widely deployed projects — a frontend compiler, metrics pipelines,
a NATS client, HTTP and compression libraries, a data plane and a workflow engine. Ordered by
reach, not by date. Every row links to the merged PR.

| Repository | Change | What broke |
|:--|:--|:--|
| [`sveltejs/svelte`](https://github.com/sveltejs/svelte/pull/19551) | Report invalid transition modifiers at compile time | A bad modifier reached the runtime and threw instead of failing the build |
| [`prometheus/prometheus`](https://github.com/prometheus/prometheus/pull/20352) | Map GAUGE_HISTOGRAM to its metadata type | An underscore mismatch shipped gauge histograms as UNKNOWN |
| [`prometheus/client_golang`](https://github.com/prometheus/client_golang/pull/2221) | promlint no longer panics on unnamed MetricFamily | One unnamed family took down the linter |
| [`nats-io/nats.go`](https://github.com/nats-io/nats.go/pull/2261) | Reject overflow when parsing protocol integers | An oversized length wrapped and could mis-frame the connection |
| [`valyala/fasthttp`](https://github.com/valyala/fasthttp/pull/2541) | io.ErrShortWrite from five WriteTo paths | Args, Cookie, URI and both header types returned one Write result unchanged |
| [`valyala/fasthttp`](https://github.com/valyala/fasthttp/pull/2638) | Report a missing protocol without dumping the header block | A malformed first line leaked Cookie and Authorization into the error |
| [`klauspost/compress`](https://github.com/klauspost/compress/pull/1371) | Report io.ErrShortWrite when flate output truncates | Truncated output could be reported as success |
| [`klauspost/compress`](https://github.com/klauspost/compress/pull/1316) | Close reports short writes of the gzip CRC/ISIZE footer | A destination that took 4 of 8 footer bytes produced a truncated stream and a nil error |
| [`klauspost/pgzip`](https://github.com/klauspost/pgzip/pull/90) | Report short writes in the gzip header and optional fields | A short header Write left a half-written stream with no error |
| [`klauspost/pgzip`](https://github.com/klauspost/pgzip/pull/91) | Make Reader.Close idempotent and reusable | Closing the reader twice could not be done safely |
| [`klauspost/pgzip`](https://github.com/klauspost/pgzip/pull/92) | Validate FHCRC and report truncated gzip headers | A corrupt optional header was not validated |
| [`tailscale/tailcat`](https://github.com/tailscale/tailcat/pull/217) | Reject port 0 in a forward remote address | A zero port was accepted as a valid forwarding target |
| [`tailscale/tailcat`](https://github.com/tailscale/tailcat/pull/191) | Keep connection addresses after a half close | The remote address was dropped at half close |
| [`HyNetworks/hysteria`](https://github.com/HyNetworks/hysteria/pull/1723) | Reject UDP messages over the uint8 fragment limit | An oversized fragment count wrapped to a smaller value |
| [`dagucloud/dagu`](https://github.com/dagucloud/dagu/pull/3579) | Let an act retry a smaller batch after a partial overrun | A 6-action run with 5 left was told the budget was gone |
| [`rs/zerolog`](https://github.com/rs/zerolog/pull/847) | Keep attrs with an empty key and a non-zero value | A valid attribute was dropped solely because its key was empty |
| [`opengeos/GeoLibre`](https://github.com/opengeos/GeoLibre/pull/3948) | Fix polygon boundary hits in synchronous identify | Points on a polygon edge were missed on the synchronous path |
| [`makecindy/cindy`](https://github.com/makecindy/cindy/pull/17580) | Accept IPv6 loopback URLs in the gateway | IPv6 loopback was treated as an invalid target |
| [`facefusion/facefusion`](https://github.com/facefusion/facefusion/pull/1292) | Keep synced CLI state independent | CLI state leaked between synced runs |
| [`JetBrains/thinkrail`](https://github.com/JetBrains/thinkrail/pull/1627) | Keep /skill: head with a trailing newline | A trailing newline changed command parsing |

Across these, the recurring theme is the same: a caller that reports success on partial work. The largest cluster is in [`dagu`](https://github.com/dagucloud/dagu/pulls?q=is%3Apr+author%3ACJstate+is%3Amerged) (executor config validation across eight backends, `until` retry exhaustion, `foreach` scope) and [`tailcat`](https://github.com/tailscale/tailcat/pulls?q=is%3Apr+author%3ACJstate+is%3Amerged) (protocol edge cases in a data plane).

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

## 📫 Contact

Electrical engineering undergraduate, graduating in 2027. I learned Go by reading other
people's servers and sending them patches, and the patches are the transcript.

Open to backend and infrastructure roles:
[1507965754@qq.com](mailto:1507965754@qq.com) · [github.com/CJstate](https://github.com/CJstate)
