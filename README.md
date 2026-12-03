<div align="center">
  <img src="./docs/hero.svg" alt="Jinhui Chen — Go backend and infrastructure" width="100%">
</div>

<br>

### What I work on

The failure paths — the ones a happy-path test never reaches. A writer that accepts six of eight
bytes and reports success. A protocol frame that overflows an `int`. A UTF-8 boundary that splits a
character. An agent run nobody can replay.

Most of that work lands upstream, in codebases I don't own. The loop is always the same: reproduce
it, write the test that fails, fix the root cause, leave the suite green.

### Selected upstream work

| Repository | Change | What broke |
|:--|:--|:--|
| [`klauspost/compress`](https://github.com/klauspost/compress/pull/1316) | `Close` reports short writes of the gzip CRC/ISIZE footer | A destination that took 4 of 8 footer bytes produced a truncated stream and a `nil` error |
| [`valyala/fasthttp`](https://github.com/valyala/fasthttp/pull/2541) | `io.ErrShortWrite` from five `WriteTo` paths ([#2542](https://github.com/valyala/fasthttp/pull/2542), [#2543](https://github.com/valyala/fasthttp/pull/2543)) | `Args`, `Cookie`, `URI` and both header types returned one `Write` result unchanged, so short writes vanished |
| [`prometheus/prometheus`](https://github.com/prometheus/prometheus/pull/20352) | Map `GAUGE_HISTOGRAM` to its metadata type in remote write | `dto` spells it with an underscore, the lookup table doesn't — gauge histograms shipped as `UNKNOWN` |
| [`juanfont/headscale`](https://github.com/juanfont/headscale/pull/3650) | Reject pre-0.23 databases that lack a `migrations` table | An old database could be migrated with no record of which migrations had already run |
| [`prometheus/client_golang`](https://github.com/prometheus/client_golang/pull/2221) | `promlint` no longer panics on a `MetricFamily` without a name | One unnamed family took down the linter instead of being reported as a finding |
| [`huggingface/speech-to-speech`](https://github.com/huggingface/speech-to-speech/pull/848) | Sanitize schema property names before building the tool signature | A schema containing `user-name` or `class` crashed tool setup before a single token was emitted |
| [`dagucloud/dagu`](https://github.com/dagucloud/dagu/pull/3579) | Let an act retry a smaller batch after a partial overrun | A model that sent 6 actions with 5 left was told the budget was gone, and stopped working |

Twenty-nine more merged PRs sit in
[`dagu`](https://github.com/dagucloud/dagu/pulls?q=is%3Apr+author%3ACJstate+is%3Amerged) — executor
config validation across eight backends, `until` retry exhaustion, `foreach` environment scope.

Every row above is a merged PR. `tools/render_profile.py --check` re-verifies that against the API
on each CI run, so the table cannot quietly drift into a claim.

### Things I built

**[Veritas-Harness](https://github.com/CJstate/Veritas-Harness)** — an agent harness that makes a run
verifiable instead of trusted. Every tool call, model reply and MCP request lands in a hash-chained
JSONL log; `veritas replay` checks the chain, re-runs the tool half offline and compares every result
by SHA-256. Pure standard library, 141 tests, CI on Linux / Windows / macOS × Python 3.10–3.13.

**[EvalGuard](https://github.com/CJstate/EvalGuard)** — a CI gate for LLM evaluation results that
separates a real regression from noise: a relative threshold plus a pooled standard-error band over
`lm-evaluation-harness` output, so a third-decimal wobble doesn't page anyone. 107 tests, standard
library only, offline demo included.

Both started from the same irritation: a green build that told me nothing.

### How I work

1. **Reproduce it.** A script, not a hunch — if I can't make it fail twice, it isn't a bug report yet.
2. **Write the failing test.** The diff starts red, or it doesn't start.
3. **Fix the class, not the instance.** The narrowest change that makes this kind of bug impossible.
4. **Leave the suite green.** And say exactly what I ran, so a maintainer can check it in one command.

### Toolbox

`Go` · `Python` · `Kubernetes` · `Prometheus` · `Docker` · `Linux` · `gRPC` · `SQL` ·
`GitHub Actions` · `pytest`

### Background

Electrical engineering undergrad, class of 2027. I learned Go by reading other people's servers and
sending them patches — the patches are the transcript.

Open to backend and infrastructure roles where this kind of work matters:
[1507965754@qq.com](mailto:1507965754@qq.com) · [@CJstate](https://github.com/CJstate)

<p align="right"><sub>Header rendered from the GitHub API by a stdlib Python script. No third-party cards.</sub></p>
