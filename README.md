<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/hero-dark.svg">
    <img src="./docs/hero-light.svg" alt="CJstate — Go backend and cloud-native infrastructure" width="100%">
  </picture>
</div>

<p align="center">
  <a href="#about">About</a> ·
  <a href="#featured-work">Featured Work</a> ·
  <a href="#upstream-impact">Upstream Impact</a> ·
  <a href="#engineering-loop">Engineering Loop</a> ·
  <a href="#tech-stack">Tech Stack</a> ·
  <a href="#contact">Contact</a>
</p>

<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/snake-dark.svg?v=3">
    <img src="./docs/snake-light.svg?v=3" alt="CJstate contribution graph" width="100%">
  </picture>
</div>

---

<a id="about"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset="./docs/icon-terminal-dark.svg"><img src="./docs/icon-terminal-light.svg" width="18" height="18" align="absmiddle" alt=""></picture> About

I work on the **failure paths** — a writer that accepts 6 of 8 bytes and returns `nil`, a protocol frame that overflows an `int`, a replica promoting stale metadata, a UTF-8 boundary that splits a character.

Most of my work ships upstream into production open-source infrastructure (`prometheus`, `nats.go`, `fasthttp`, `klauspost/compress`, `tailscale/tailcat`, `dagu`). I also maintain **[`CursorTouch/Windows-MCP`](https://github.com/CursorTouch/Windows-MCP)** (13k+ stars), an MCP server for Windows computer use.

> Electrical engineering undergraduate, **Class of 2027**. Open to **Backend / Cloud-Native / Infrastructure** internships and full-time roles.

---

<a id="featured-work"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset="./docs/icon-cube-dark.svg"><img src="./docs/icon-cube-light.svg" width="18" height="18" align="absmiddle" alt=""></picture> Featured Work

<table>
  <tr>
    <td width="33.3%" align="center">
      <a href="https://github.com/CursorTouch/Windows-MCP">
        <picture>
          <source media="(prefers-color-scheme: dark)" srcset="./docs/card-windows-mcp-dark.svg">
          <img src="./docs/card-windows-mcp-light.svg" alt="CursorTouch/Windows-MCP" width="100%">
        </picture>
      </a>
    </td>
    <td width="33.3%" align="center">
      <a href="https://github.com/CJstate/Veritas-Harness">
        <picture>
          <source media="(prefers-color-scheme: dark)" srcset="./docs/card-veritas-dark.svg">
          <img src="./docs/card-veritas-light.svg" alt="CJstate/Veritas-Harness" width="100%">
        </picture>
      </a>
    </td>
    <td width="33.3%" align="center">
      <a href="https://github.com/CJstate/EvalGuard">
        <picture>
          <source media="(prefers-color-scheme: dark)" srcset="./docs/card-evalguard-dark.svg">
          <img src="./docs/card-evalguard-light.svg" alt="CJstate/EvalGuard" width="100%">
        </picture>
      </a>
    </td>
  </tr>
</table>

- **[`CursorTouch/Windows-MCP`](https://github.com/CursorTouch/Windows-MCP)** — Core maintainer (`maintain` role) on the 13k+ star MCP server for Windows computer use.
- **[`Veritas-Harness`](https://github.com/CJstate/Veritas-Harness)** — Zero-dependency agent harness with SHA-256 hash-chained JSONL logs and offline tool replay (`141` tests, Linux/macOS/Windows CI, Python 3.10–3.13).
- **[`EvalGuard`](https://github.com/CJstate/EvalGuard)** — Statistical CI/CD gate over `lm-evaluation-harness` outputs that catches real regressions with a pooled standard-error noise band (`107` tests, zero deps, offline demo).

---

<a id="upstream-impact"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset="./docs/icon-git-merge-dark.svg"><img src="./docs/icon-git-merge-light.svg" width="18" height="18" align="absmiddle" alt=""></picture> Upstream Impact

<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/impact-dark.svg">
    <img src="./docs/impact-light.svg" alt="CJstate upstream merged PR distribution" width="100%">
  </picture>
</div>

<br>

Every row below is **re-verified as merged** against the GitHub API on every CI run.

| Domain | Repository | Stars | Merged Fix | Failure Mode |
|:--|:--|--:|:--|:--|
| Observability | [`prometheus/prometheus`](https://github.com/prometheus/prometheus/pull/20352) | 68k | Map `GAUGE_HISTOGRAM` metadata type | Underscore mismatch classified gauge histograms as `UNKNOWN` |
| Observability | [`prometheus/client_golang`](https://github.com/prometheus/client_golang/pull/2221) | 6.1k | Guard `promlint` on unnamed `MetricFamily` | Single unnamed metric family panicked the linter |
| Messaging | [`nats-io/nats.go`](https://github.com/nats-io/nats.go/pull/2261) | 6.8k | Reject integer overflow in protocol parser | Oversized length wrapped and risked connection mis-framing |
| HTTP | [`valyala/fasthttp`](https://github.com/valyala/fasthttp/pull/2541) | 24k | Return `io.ErrShortWrite` in five `WriteTo` paths | Partial writes returned as success across headers, URI, cookie |
| Security | [`valyala/fasthttp`](https://github.com/valyala/fasthttp/pull/2638) | 24k | Stop dumping header block on bad start line | Malformed request leaked `Cookie` / `Authorization` into errors |
| Compression | [`klauspost/compress`](https://github.com/klauspost/compress/pull/1316) | 5.8k | Report short writes of gzip CRC/ISIZE footer | 4 of 8 footer bytes written still returned `nil` error |
| Compression | [`klauspost/pgzip`](https://github.com/klauspost/pgzip/pull/90) | 1.2k | Check short writes in gzip header & fields | Truncated stream header produced no error |
| Networking | [`tailscale/tailcat`](https://github.com/tailscale/tailcat/pull/217) | 13k | Reject port `0` in forward remote address | Invalid zero port accepted as a forwarding target |
| Networking | [`tailscale/tailcat`](https://github.com/tailscale/tailcat/pull/191) | 13k | Preserve connection addresses on half-close | Remote address dropped during half-close lifecycle |
| Networking | [`HyNetworks/hysteria`](https://github.com/HyNetworks/hysteria/pull/1723) | 23k | Reject UDP messages over `uint8` fragment limit | Oversized fragment count wrapped to a smaller value |
| Orchestration | [`dagucloud/dagu`](https://github.com/dagucloud/dagu/pull/3579) | 4.9k | Retry smaller batch after partial budget overrun | **31 merged PRs** across executors, `until`, and `foreach` |
| Kubernetes | [`cybozu-go/moco`](https://github.com/cybozu-go/moco/pull/968) | 387 | Clear stale replication metadata on failover | Promoted MySQL primary retained obsolete replica state |
| Kubernetes | [`k8sgpt-ai/k8sgpt-operator`](https://github.com/k8sgpt-ai/k8sgpt-operator/pull/868) | 494 | Emit one `Result` per analyzer filter kind | Multiple analyzer filter kinds collapsed during reconcile |
| Logging | [`rs/zerolog`](https://github.com/rs/zerolog/pull/847) | 13k | Keep attrs with empty key & non-zero value | Valid structured log attribute silently dropped |
| Cloud / Redis | [`aws-powertools`](https://github.com/aws-powertools/powertools-lambda-python/pull/8779) | 3.3k | Derive Redis orphan lock timeout from expiry | Idempotency lock timeout drifted from configured TTL |
| AI Infra | [`huggingface/speech-to-speech`](https://github.com/huggingface/speech-to-speech/pull/962) | 14k | Clean up completed ZeroGPU lease IPC artifacts | **6 merged PRs** covering IPC leaks, JSON compaction, VAD |
| AI Security | [`NVIDIA/SkillEvaluator`](https://github.com/NVIDIA/SkillEvaluator/pull/1168) | 5.1k | Exclude doc ranges & netmasks from PII IP scan | False-positive PII alerts on RFC documentation CIDRs |
| Compiler | [`sveltejs/svelte`](https://github.com/sveltejs/svelte/pull/19551) | 90k | Report invalid transition modifiers at compile time | Invalid modifier slipped past build and threw at runtime |

<details>
<summary><strong>More verified merged fixes</strong></summary>
<br>

- [`klauspost/compress#1371`](https://github.com/klauspost/compress/pull/1371) — Report `io.ErrShortWrite` when flate output truncates (6 merged PRs in `compress`, 7 in `pgzip`).
- Browse all merged PRs: [github.com/pulls (`author:CJstate is:merged`)](https://github.com/search?q=author%3ACJstate+type%3Apr+is%3Amerged&type=pullrequests).

</details>

---

<a id="engineering-loop"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset="./docs/icon-layers-dark.svg"><img src="./docs/icon-layers-light.svg" width="18" height="18" align="absmiddle" alt=""></picture> Engineering Loop

<table>
  <tr>
    <td width="25%" valign="top">
      <strong><code>01</code> Reproduce</strong><br><br>
      A minimal script, not a hunch. If it does not fail twice, it is not a bug report yet.
    </td>
    <td width="25%" valign="top">
      <strong><code>02</code> Lock It Red</strong><br><br>
      Write the smallest failing regression test first so the fix starts with proof.
    </td>
    <td width="25%" valign="top">
      <strong><code>03</code> Fix the Class</strong><br><br>
      Narrow, root-cause change that eliminates the whole failure class without churn.
    </td>
    <td width="25%" valign="top">
      <strong><code>04</code> Leave It Green</strong><br><br>
      Run the relevant suite and report exact commands so review takes one minute.
    </td>
  </tr>
</table>

---

<a id="tech-stack"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset="./docs/icon-wrench-dark.svg"><img src="./docs/icon-wrench-light.svg" width="18" height="18" align="absmiddle" alt=""></picture> Tech Stack

<div align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./docs/stack-dark.svg">
    <img src="./docs/stack-light.svg" alt="Go, Python, Kubernetes, Prometheus, Docker, Linux, GitHub Actions, pytest" width="100%">
  </picture>
</div>

---

<a id="contact"></a>

## <picture><source media="(prefers-color-scheme: dark)" srcset="./docs/icon-mail-dark.svg"><img src="./docs/icon-mail-light.svg" width="18" height="18" align="absmiddle" alt=""></picture> Contact

<div align="center">
  <a href="mailto:1507965754@qq.com">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="./docs/contact-dark.svg">
      <img src="./docs/contact-light.svg" alt="Contact CJstate — 1507965754@qq.com" width="100%">
    </picture>
  </a>
</div>

<p align="center">
  <a href="mailto:1507965754@qq.com"><strong>1507965754@qq.com</strong></a> ·
  <a href="https://github.com/CJstate"><strong>github.com/CJstate</strong></a>
</p>
