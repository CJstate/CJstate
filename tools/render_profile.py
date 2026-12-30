#!/usr/bin/env python3
"""Render CJstate's editorial GitHub profile SVGs from live GitHub API data.

Design principles:
  - Frameless, transparent canvas that sits directly on GitHub's light/dark page.
  - Real outlined vector typography loaded from tools/glyphs.json (Old Standard TT
    + IBM Plex Mono) so text renders identically on every OS, browser, and Camo.
  - Three modes for every visual block: desktop light (900px), desktop dark (900px),
    and mobile narrow (420px, self-adapting via prefers-color-scheme paint servers).
  - Zero third-party badge services, zero external <image href>, zero emoji in SVGs.
  - Every curated upstream PR cited in README.md is re-verified as merged via API.

Usage:
    python tools/render_profile.py --check          # verify curated PRs only
    python tools/render_profile.py --out docs       # verify + render all SVGs
"""

from __future__ import annotations

import json
import math
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

API = "https://api.github.com"
USER = "CJstate"
SELF_REPO = f"{USER}/{USER}"
HERE = Path(__file__).resolve().parent

# Every PR cited as merged in README.md. Checked live against the GitHub API on every run.
CURATED_PRS: list[tuple[str, int]] = [
    ("prometheus/prometheus", 20351),
    ("prometheus/prometheus", 20352),
    ("prometheus/client_golang", 2221),
    ("caddyserver/caddy", 8517),
    ("caddyserver/caddy", 8521),
    ("valyala/fasthttp", 2541),
    ("valyala/fasthttp", 2638),
    ("juanfont/headscale", 3650),
    ("labstack/echo", 3259),
    ("HyNetworks/hysteria", 1723),
    ("tailscale/tailcat", 217),
    ("tailscale/tailcat", 191),
    ("nats-io/nats.go", 2261),
    ("etcd-io/bbolt", 1400),
    ("klauspost/compress", 1316),
    ("klauspost/compress", 1372),
    ("klauspost/pgzip", 90),
    ("rs/zerolog", 847),
    ("dagucloud/dagu", 3579),
    ("pranshuparmar/witr", 260),
    ("cybozu-go/moco", 968),
    ("k8sgpt-ai/k8sgpt-operator", 868),
    ("aws-powertools/powertools-lambda-python", 8779),
    ("huggingface/speech-to-speech", 962),
    ("NVIDIA/SkillEvaluator", 1168),
    ("openai/codex-security", 3146),
    ("trycua/cua", 9922),
    ("vitali87/code-graph-rag", 4301),
    ("sveltejs/svelte", 19551),
    ("CursorTouch/Windows-MCP", 758),
    ("prest/prest", 1199),
]

FLAGSHIP_REPOS: list[tuple[str, str]] = [
    ("CursorTouch", "Windows-MCP"),
    ("CJstate", "ai-interview-coach"),
    ("CJstate", "Veritas-Harness"),
    ("CJstate", "EvalGuard"),
]

# Representative upstream repos classified by engineering domain.
# Examples shown in the chart are sorted by LIVE GitHub star count (descending),
# so recognizable production repositories always lead each row.
DOMAIN_DEFS: list[tuple[str, tuple[str, ...]]] = [
    (
        "Core Go · Compression · Workflow",
        (
            "dagucloud/dagu",
            "etcd-io/bbolt",
            "klauspost/compress",
            "klauspost/pgzip",
            "nats-io/nats.go",
            "rs/zerolog",
            "bmf-san/ggc",
            "syncronix-labs/aegora",
            "grafviktor/goto",
        ),
    ),
    (
        "Networking · HTTP · Transport",
        (
            "caddyserver/caddy",
            "juanfont/headscale",
            "labstack/echo",
            "valyala/fasthttp",
            "HyNetworks/hysteria",
            "tailscale/tailcat",
            "slack-go/slack",
            "dreamhunter2333/cloudflare_temp_email",
            "go-jose/go-jose",
            "redis/rueidis",
        ),
    ),
    (
        "Cloud-Native · K8s · Observability",
        (
            "prometheus/prometheus",
            "istio/istio",
            "prometheus/client_golang",
            "k8sgpt-ai/k8sgpt",
            "k8sgpt-ai/k8sgpt-operator",
            "stern/stern",
            "cybozu-go/moco",
            "aws-powertools/powertools-lambda-python",
            "DependencyTrack/dependency-track",
        ),
    ),
    (
        "AI Infra · Tooling · Security",
        (
            "pranshuparmar/witr",
            "trycua/cua",
            "projectdiscovery/nuclei",
            "openai/codex-security",
            "huggingface/speech-to-speech",
            "TencentCloud/Octop",
            "CursorTouch/Windows-MCP",
            "simonw/llm",
            "NVIDIA/SkillEvaluator",
            "dataiku/kiji-proxy",
            "flyhero/antumi",
            "JetBrains/thinkrail",
            "vitali87/code-graph-rag",
            "Mihirajmera/agent-access-review",
            "dsd2077/CyberVerse",
            "pingdotgg/t3code",
            "BuilderIO/agent-native",
            "ahujasid/mcp-for-blender",
            "jazzenchen/agent-hud-open",
            "Alishahryar1/free-claude-code",
            "Twigpine/openclaude",
            "YishenTu/claudian",
            "linshenkx/prompt-optimizer",
            "kyutai-labs/pocket-tts",
            "breezeblue-ai/breeze-tts",
            "AstrBotDevs/AstrBot",
        ),
    ),
]

# Inline clickable repo chips beneath Selected Work (verified counts pulled live).
CHIP_REPOS: list[tuple[str, str]] = [
    ("dagucloud/dagu", "dagu"),
    ("pranshuparmar/witr", "witr"),
    ("tailscale/tailcat", "tailcat"),
    ("klauspost/pgzip", "pgzip"),
    ("klauspost/compress", "compress"),
    ("valyala/fasthttp", "fasthttp"),
    ("huggingface/speech-to-speech", "speech-to-speech"),
    ("k8sgpt-ai/k8sgpt", "k8sgpt"),
]

# Quiet GitHub-native inks + one disciplined systems accent (Deep Veridian / Luminous Jade).
THEMES = {
    "light": {
        "bg": "#ffffff",
        "ink": "#1b1f24",
        "sub": "#4b5563",
        "muted": "#6e7781",
        "faint": "#8b949e",
        "line": "#d8dee4",
        "track": "#eaeef2",
        "wash": "#f3f7f6",
        "accent": "#0b7a68",
        "accent_soft": "#169c84",
    },
    "dark": {
        "bg": "#0d1117",
        "ink": "#f0f6fc",
        "sub": "#a6b1bd",
        "muted": "#7d8590",
        "faint": "#5c6672",
        "line": "#2a313a",
        "track": "#1b222c",
        "wash": "#111b1e",
        "accent": "#4ad6b8",
        "accent_soft": "#2da58f",
    },
}

PAINTS = ("bg", "ink", "sub", "muted", "faint", "line", "track", "wash", "accent", "accent_soft")
ADAPTIVE = {k: f"url(#p-{k})" for k in PAINTS}
ADAPTIVE["adaptive"] = True
MODES = {"light": THEMES["light"], "dark": THEMES["dark"], "narrow": ADAPTIVE}

SERIF_FALLBACK = "Georgia, 'Times New Roman', serif"
MONO_FALLBACK = "ui-monospace, 'SF Mono', Menlo, Consolas, monospace"

# Load pre-baked pure-vector glyph outlines (Old Standard TT + IBM Plex Mono).
GLYPHS: dict = json.loads((HERE / "glyphs.json").read_text(encoding="utf-8"))

# ---------- helpers ----------


def esc(text: object) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def r1(n: float) -> str:
    s = f"{n:.1f}"
    if s.endswith(".0"):
        return s[:-2]
    return "0" if s == "-0" else s


def fmt_stars(n: int) -> str:
    if n >= 1000:
        v = n / 1000.0
        return f"{v:.1f}k".replace(".0k", "k")
    return str(n)


def measure_text(text: str, size: float, font: str = "mono", spacing: float = 0.0) -> float:
    table = GLYPHS.get(font, {}).get("glyphs", {})
    upm = GLYPHS.get(font, {}).get("upm", 1000)
    total = 0.0
    for ch in text:
        entry = table.get(ch)
        adv = entry[0] if entry else (600.0 if font.startswith("mono") else 520.0)
        total += (adv / upm) * size + spacing
    return max(0.0, total - (spacing if text else 0.0))


def set_text(
    x: float,
    y: float,
    text: str,
    *,
    size: float,
    font: str = "serif",
    fill: str,
    anchor: str = "start",
    spacing: float = 0.0,
    opacity: float | None = None,
) -> str:
    """Render text as pure SVG vector paths from glyphs.json; fall back to <text> if missing."""
    spec = GLYPHS.get(font)
    if not spec:
        return _sys_text(x, y, text, size=size, font=font, fill=fill, anchor=anchor, spacing=spacing, opacity=opacity)
    table = spec["glyphs"]
    if any(ch not in table for ch in text):
        return _sys_text(x, y, text, size=size, font=font, fill=fill, anchor=anchor, spacing=spacing, opacity=opacity)

    upm = spec["upm"]
    width = measure_text(text, size, font, spacing)
    pen = x - width if anchor == "end" else (x - width / 2 if anchor == "middle" else x)
    scale = size / upm
    parts: list[str] = []
    for ch in text:
        adv, d = table[ch]
        if d:
            parts.append(f'<path transform="translate({r1(pen)} {r1(y)}) scale({scale:.4f})" d="{d}"/>')
        pen += adv * scale + spacing
    op_attr = f' opacity="{opacity}"' if opacity is not None else ""
    return f'<g fill="{fill}"{op_attr}>{"".join(parts)}</g>'


def _sys_text(
    x: float,
    y: float,
    text: str,
    *,
    size: float,
    font: str,
    fill: str,
    anchor: str,
    spacing: float,
    opacity: float | None,
) -> str:
    fam = MONO_FALLBACK if font.startswith("mono") else SERIF_FALLBACK
    wt = ' font-weight="600"' if font.endswith("bold") else ""
    it = ' font-style="italic"' if font.endswith("italic") else ""
    ls = f' letter-spacing="{r1(spacing)}"' if spacing else ""
    an = f' text-anchor="{anchor}"' if anchor != "start" else ""
    op = f' opacity="{opacity}"' if opacity is not None else ""
    return f'<text x="{r1(x)}" y="{r1(y)}" font-family="{fam}" font-size="{r1(size)}" fill="{fill}"{wt}{it}{ls}{an}{op}>{esc(text)}</text>'


def wrap_mono_serif(text: str, size: float, font: str, max_w: float, max_lines: int = 2) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = w if not cur else f"{cur} {w}"
        if measure_text(cand, size, font) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    if len(lines) <= max_lines:
        return lines
    kept = lines[: max_lines - 1]
    tail = " ".join(lines[max_lines - 1 :])
    while tail and measure_text(tail + "…", size, font) > max_w:
        tail = tail[:-1].rstrip()
    kept.append(tail + "…")
    return kept


def adaptive_defs() -> str:
    light_rules = "".join(f".s-{k}{{stop-color:{THEMES['light'][k]}}}" for k in PAINTS)
    dark_rules = "".join(f".s-{k}{{stop-color:{THEMES['dark'][k]}}}" for k in PAINTS)
    grads = "".join(
        f'<linearGradient id="p-{k}" gradientUnits="userSpaceOnUse" x1="0" x2="1"><stop class="s-{k}"/></linearGradient>'
        for k in PAINTS
    )
    return (
        f"<defs>{grads}</defs>"
        f"<style>{light_rules}.dn{{display:inline}}.dk{{display:none}}"
        f"@media (prefers-color-scheme:dark){{{dark_rules}.dn{{display:none}}.dk{{display:inline}}}}</style>"
    )


def stop_color(t: dict, key: str, offset: str, opacity: float = 1.0) -> str:
    if t.get("adaptive"):
        return f'<stop offset="{offset}" class="s-{key}" stop-opacity="{opacity}"/>'
    return f'<stop offset="{offset}" stop-color="{t[key]}" stop-opacity="{opacity}"/>'


def svg_wrap(t: dict, w: int, h: int, title: str, body: str) -> str:
    is_ad = bool(t.get("adaptive"))
    prefix = f'{adaptive_defs()}<rect width="{w}" height="{h}" fill="{t["bg"]}"/>' if is_ad else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'role="img" aria-label="{esc(title)}"><title>{esc(title)}</title>{prefix}{body}</svg>\n'
    )


def hairline(t: dict, x: float, y: float, w: float, opacity: float = 1.0) -> str:
    op = f' opacity="{opacity}"' if opacity != 1.0 else ""
    return f'<rect x="{r1(x)}" y="{r1(y)}" width="{r1(w)}" height="1" fill="{t["line"]}"{op}/>'


def star_icon(t: dict, x: float, y: float, size: float) -> str:
    # Octicon star outline (MIT), crisp on 16x16 grid.
    d = (
        "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 .416 1.279l-3.046 2.97"
        ".719 4.192a.751.751 0 0 1-1.088.791L8 12.347l-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194"
        "L.818 6.374a.75.75 0 0 1 .416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Z"
    )
    sc = size / 16.0
    return f'<path transform="translate({r1(x)} {r1(y)}) scale({sc:.3f})" fill="{t["accent"]}" d="{d}"/>'


# ---------- GitHub API ----------


def _request_json(req: urllib.request.Request, retries: int = 3) -> dict:
    import time

    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                return json.loads(res.read())
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_err = exc
            if isinstance(exc, urllib.error.HTTPError) and 400 <= exc.code < 500:
                raise
            if attempt + 1 < retries:
                time.sleep(0.8 * (attempt + 1))
    assert last_err is not None
    raise last_err


def api(path: str) -> dict:
    token = os.environ.get("GH_TOKEN", "")
    req = urllib.request.Request(
        API + path,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "cjstate-profile-render",
            **({"Authorization": f"Bearer {token}"} if token else {}),
        },
    )
    return _request_json(req)


def graphql(query: str, variables: dict | None = None) -> dict:
    token = os.environ.get("GH_TOKEN", "")
    payload: dict = {"query": query}
    if variables:
        payload["variables"] = variables
    req = urllib.request.Request(
        API + "/graphql",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "cjstate-profile-render",
        },
    )
    data = _request_json(req)
    if data.get("errors"):
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data["data"]


def verify_curated() -> None:
    """Fail CI if any PR cited as merged in README.md is not merged (1 batched GraphQL query)."""
    fields = []
    for i, (repo, number) in enumerate(CURATED_PRS):
        owner, name = repo.split("/", 1)
        fields.append(
            f'p{i}: repository(owner:"{owner}", name:"{name}") '
            f'{{ pullRequest(number:{number}) {{ state merged mergedAt }} }}'
        )
    data = graphql("query { " + " ".join(fields) + " }")
    problems: list[str] = []
    for i, (repo, number) in enumerate(CURATED_PRS):
        node = (data.get(f"p{i}") or {}).get("pullRequest")
        if not node:
            problems.append(f"{repo}#{number}: not found")
        elif not node.get("merged") or not node.get("mergedAt"):
            problems.append(f"{repo}#{number}: state={node.get('state')} merged={node.get('merged')}")
    if problems:
        raise SystemExit("curated PRs failed verification:\n  " + "\n  ".join(problems))
    print(f"verified {len(CURATED_PRS)} curated PRs are merged")


def compute_streaks(days: list[dict]) -> tuple[int, int, int, dict]:
    active = sum(1 for d in days if d["contributionCount"] > 0)
    cur = best = 0
    peak = max(days, key=lambda d: d["contributionCount"])
    for d in days:
        if d["contributionCount"] > 0:
            cur += 1
            best = max(best, cur)
        else:
            cur = 0
    cstreak = 0
    for i, d in enumerate(reversed(days)):
        if d["contributionCount"] > 0:
            cstreak += 1
        elif cstreak == 0 and i == 0:
            continue
        else:
            break
    return active, cstreak, best, peak


def collect() -> dict:
    # Paginate all merged PRs (GitHub search API caps at 1000 results / 10 pages).
    merged_q = urllib.parse.quote(f"author:{USER} type:pr is:merged")
    repo_counts: Counter[str] = Counter()
    total_raw = 0
    for page in range(1, 11):
        chunk = api(f"/search/issues?q={merged_q}&per_page=100&page={page}")
        if page == 1:
            total_raw = chunk.get("total_count", 0)
        items = chunk.get("items", [])
        for item in items:
            parts = item["repository_url"].rstrip("/").split("/")
            repo_counts[f"{parts[-2]}/{parts[-1]}"] += 1
        if len(items) < 100 or page * 100 >= total_raw:
            break

    repo_counts.pop(SELF_REPO, None)
    external_merged = sum(repo_counts.values())
    if external_merged == 0:
        raise SystemExit("no external merged PRs returned; refusing to render zeros")

    # Fetch star counts for all domain-classified repos + flagship repos in one GraphQL call.
    domain_members = sorted({m for _, members in DOMAIN_DEFS for m in members})
    aliases_flag = " ".join(
        f'f{i}: repository(owner:"{o}", name:"{n}") {{ nameWithOwner stargazerCount forkCount createdAt }}'
        for i, (o, n) in enumerate(FLAGSHIP_REPOS)
    )
    aliases_dom = " ".join(
        f'd{i}: repository(owner:"{m.split("/")[0]}", name:"{m.split("/")[1]}") {{ nameWithOwner stargazerCount }}'
        for i, m in enumerate(domain_members)
    )
    gql = f"""
    query($login: String!) {{
      user(login: $login) {{
        contributionsCollection {{
          contributionCalendar {{
            totalContributions
            weeks {{
              contributionDays {{
                date
                contributionCount
              }}
            }}
          }}
        }}
      }}
      {aliases_flag}
      {aliases_dom}
    }}
    """
    data = graphql(gql, {"login": USER})
    cal = data["user"]["contributionsCollection"]["contributionCalendar"]
    all_days = [d for w in cal["weeks"] for d in w.get("contributionDays", [])]
    active_days, current_streak, longest_streak, peak_day = compute_streaks(all_days)

    flagship: dict[str, dict] = {}
    for i, (o, n) in enumerate(FLAGSHIP_REPOS):
        r = data.get(f"f{i}")
        if r:
            flagship[f"{o}/{n}"] = {
                "stars": r["stargazerCount"],
                "forks": r["forkCount"],
                "created": r["createdAt"][:10],
            }

    stars_map: dict[str, int] = {}
    for i, m in enumerate(domain_members):
        r = data.get(f"d{i}")
        if r:
            stars_map[m] = r["stargazerCount"]

    # Build domain breakdown sorted by live star weight for displayed examples.
    assigned: set[str] = set()
    domains: list[tuple[str, int, list[str]]] = []
    for label, members in DOMAIN_DEFS:
        hits = [(m, repo_counts[m], stars_map.get(m, 0)) for m in members if repo_counts.get(m, 0) > 0]
        for m, _, _ in hits:
            assigned.add(m)
        total = sum(c for _, c, _ in hits)
        # Only surface recognizable repos (>= 1k stars) in the example strip.
        rep = [m.split("/", 1)[1] for m, _, s in sorted(hits, key=lambda x: (-x[2], -x[1])) if s >= 1000]
        if not rep:
            rep = [m.split("/", 1)[1] for m, _, s in sorted(hits, key=lambda x: (-x[2], -x[1]))[:3]]
        domains.append((label, total, rep[:4]))

    other_repos = [r for r in repo_counts if r not in assigned]
    other_total = sum(repo_counts[r] for r in other_repos)
    if other_total > 0:
        domains.append((f"Other OSS ({len(other_repos)} repos)", other_total, ["svelte", "expo", "nvm"]))

    # Slice calendar starting from the first active day (no empty 9-month void).
    first_idx = next((i for i, d in enumerate(all_days) if d["contributionCount"] > 0), 0)
    # Give a 7-day calm lead-in before the first commit when possible.
    lead_idx = max(0, first_idx - 7)
    active_window = all_days[lead_idx:]

    chips = [
        (full, short, repo_counts[full])
        for full, short in CHIP_REPOS
        if repo_counts.get(full, 0) > 0
    ]

    return {
        "external_merged": external_merged,
        "upstream_repos": len(repo_counts),
        "contributions": cal["totalContributions"],
        "active_days": active_days,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "peak_day": peak_day,
        "flagship": flagship,
        "domains": domains,
        "chips": chips,
        "days": active_window,
        "updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
    }


# ---------- shared motion ----------

SHARED_CSS = (
    "@keyframes rise{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:none}}"
    ".rise{animation:rise .85s cubic-bezier(.2,.7,.2,1) both}"
    "@keyframes pulse{0%,100%{transform:scale(1);opacity:.7}70%{transform:scale(2.8);opacity:0}}"
    ".pulse{transform-box:fill-box;transform-origin:center;animation:pulse 2.8s ease-out infinite}"
    "@keyframes scan{0%{transform:translateX(0);opacity:0}12%{opacity:1}88%{opacity:1}100%{transform:translateX(268px);opacity:0}}"
    ".scan{animation:scan 6.4s cubic-bezier(.4,0,.2,1) infinite}"
    "@keyframes scan-m{0%{transform:translateX(0);opacity:0}12%{opacity:1}88%{opacity:1}100%{transform:translateX(350px);opacity:0}}"
    ".scan-m{animation:scan-m 6.4s cubic-bezier(.4,0,.2,1) infinite}"
    "@keyframes drift{to{stroke-dashoffset:-8}}"
    ".drift{animation:drift 3.2s linear infinite}"
    "@keyframes sway{0%,100%{transform:translateY(0)}50%{transform:translateY(2.5px)}}"
    ".sway{animation:sway 7s ease-in-out infinite}"
    "@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
    ".draw{animation:draw 1.8s .1s cubic-bezier(.3,.5,.2,1) both}"
    "@media (prefers-reduced-motion:reduce){.rise,.pulse,.scan,.scan-m,.drift,.sway,.draw{animation:none}}"
)

# ---------- 01. hero masthead ----------


def oscilloscope_panel(t: dict, x: float, y: float, w: float, h: float, mobile: bool = False) -> str:
    """Original systems-engineering motif: damped signal wave + verified byte-frame rail."""
    # Calibrated top/bottom hairlines & tiny tick marks.
    mid_y = y + h * 0.44
    rail_y = y + h * 0.78
    ticks = []
    n_ticks = 16 if not mobile else 14
    for i in range(n_ticks + 1):
        tx = x + (i / n_ticks) * w
        th = 6 if i % 4 == 0 else 3
        ticks.append(f'<line x1="{r1(tx)}" y1="{r1(y)}" x2="{r1(tx)}" y2="{r1(y + th)}" stroke="{t["line"]}" stroke-width="1"/>')

    # Smooth damped sine carrier (honoring EE '27).
    pts = []
    steps = 120
    for i in range(steps + 1):
        u = i / steps
        px = x + u * w
        env = math.sin(math.pi * u) ** 0.75
        amp = h * 0.28 * env
        py = mid_y - math.sin(u * math.pi * 6.0 - 0.5) * amp
        pts.append((px, py))
    wave_d = "M" + " ".join(f"{r1(px)},{r1(py)}" for px, py in pts)

    # Secondary ghost harmonic.
    pts2 = []
    for i in range(steps + 1):
        u = i / steps
        px = x + u * w
        env = math.sin(math.pi * u) ** 1.1
        py = mid_y - math.sin(u * math.pi * 6.0 + 0.35) * (h * 0.16 * env)
        pts2.append((px, py))
    wave2_d = "M" + " ".join(f"{r1(px)},{r1(py)}" for px, py in pts2)

    # Hash-chained frame nodes along the bottom rail.
    labels = ["0x00", "HDR", "PAY", "CRC", "OK"]
    nodes = []
    for i, lbl in enumerate(labels):
        nx = x + 12 + (i / (len(labels) - 1)) * (w - 24)
        is_end = i == len(labels) - 1
        col = t["accent"] if is_end else t["ink"]
        nodes.append(
            f'<circle cx="{r1(nx)}" cy="{r1(rail_y)}" r="{4 if is_end else 3}" fill="{t["bg"]}" stroke="{col}" stroke-width="1.4"/>'
            + (f'<circle class="pulse" cx="{r1(nx)}" cy="{r1(rail_y)}" r="4" fill="none" stroke="{t["accent"]}" stroke-width="1"/>' if is_end else "")
            + set_text(nx, rail_y + 18, lbl, size=8.5, font="mono_bold" if is_end else "mono", fill=t["accent"] if is_end else t["muted"], anchor="middle", spacing=0.6)
        )

    scan_cls = "scan-m" if mobile else "scan"
    scan_line = f'<line class="{scan_cls}" x1="{r1(x + 12)}" y1="{r1(y + 10)}" x2="{r1(x + 12)}" y2="{r1(rail_y - 8)}" stroke="{t["accent"]}" stroke-width="1" stroke-dasharray="2 3" opacity="0.65"/>'

    return (
        f'<g class="rise" style="animation-delay:0.25s">'
        + hairline(t, x, y, w, 0.9)
        + "".join(ticks)
        + f'<line x1="{r1(x)}" y1="{r1(mid_y)}" x2="{r1(x + w)}" y2="{r1(mid_y)}" stroke="{t["line"]}" stroke-width="0.8" stroke-dasharray="2 4" opacity="0.85"/>'
        + f'<path d="{wave2_d}" fill="none" stroke="{t["accent"]}" stroke-width="1" opacity="0.26"/>'
        + f'<path class="draw" pathLength="1" stroke-dasharray="1 1.2" d="{wave_d}" fill="none" stroke="{t["accent"]}" stroke-width="1.65" stroke-linecap="round"/>'
        + scan_line
        + f'<line x1="{r1(x + 12)}" y1="{r1(rail_y)}" x2="{r1(x + w - 12)}" y2="{r1(rail_y)}" stroke="{t["line"]}" stroke-width="1"/>'
        + "".join(nodes)
        + set_text(x, y - 8, "FIG. 01 · SIGNAL & FRAME INTEGRITY", size=8.2, font="mono", fill=t["faint"], spacing=1.1)
        + "</g>"
    )


def render_hero(stats: dict, t: dict, mode: str) -> str:
    narrow = mode == "narrow"
    wmcp_stars = fmt_stars(stats["flagship"].get("CursorTouch/Windows-MCP", {}).get("stars", 13200))
    kpis = [
        (f'{stats["external_merged"]}+', "MERGED PRs"),
        (f'{stats["upstream_repos"]}', "UPSTREAM REPOS"),
        (f'{wmcp_stars}', "MAINTAINED STARS"),
        (f'{stats["contributions"]:,}', "CONTRIB · 12M"),
    ]

    if narrow:
        w, h = 420, 328
        pad = 14
        inner = w - pad * 2
        body = [f"<style>{SHARED_CSS}</style>"]
        body.append(set_text(pad, 24, "ENGINEERING DOSSIER · CLASS OF 2027", size=8.2, font="mono", fill=t["accent"], spacing=1.2))
        body.append(set_text(pad, 74, "CJstate", size=48, font="serif_bold", fill=t["ink"]))
        wm_w = measure_text("CJstate", 48, "serif_bold")
        body.append(f'<circle cx="{r1(pad + wm_w + 5)}" cy="68" r="4" fill="{t["accent"]}"/>')
        body.append(set_text(pad, 98, "Go backend, cloud-native & AI infrastructure.", size=14, font="serif_italic", fill=t["sub"]))
        body.append(set_text(pad, 118, "Maintainer @ CursorTouch/Windows-MCP", size=9.8, font="mono", fill=t["muted"]))
        body.append(oscilloscope_panel(t, pad, 156, inner, 88, mobile=True))
        body.append(hairline(t, pad, 260, inner))
        # 2x2 KPI strip on mobile
        col_w = inner / 2
        for i, (val, lbl) in enumerate(kpis):
            cx = pad + (i % 2) * col_w
            cy = 286 + (i // 2) * 32
            if i % 2 == 1:
                body.append(f'<line x1="{r1(cx - 10)}" y1="{r1(cy - 15)}" x2="{r1(cx - 10)}" y2="{r1(cy + 6)}" stroke="{t["line"]}" stroke-width="1"/>')
            body.append(set_text(cx, cy, val, size=17, font="mono_bold", fill=t["ink"]))
            vw = measure_text(val, 17, "mono_bold")
            body.append(set_text(cx + vw + 7, cy - 1, lbl, size=7.8, font="mono", fill=t["muted"], spacing=0.7))
        return svg_wrap(t, w, h, "CJstate — Go backend, cloud-native and AI infrastructure", "".join(body))

    w, h = 900, 272
    body = [f"<style>{SHARED_CSS}</style>"]
    body.append(set_text(0, 22, "ENGINEERING DOSSIER · EE CLASS OF 2027", size=9, font="mono", fill=t["accent"], spacing=1.6))
    body.append('<g class="rise" style="animation-delay:0.05s">')
    body.append(set_text(-2, 92, "CJstate", size=72, font="serif_bold", fill=t["ink"]))
    wm_w = measure_text("CJstate", 72, "serif_bold")
    body.append(f'<circle cx="{r1(wm_w + 6)}" cy="83" r="5.5" fill="{t["accent"]}"/>')
    body.append("</g>")
    body.append('<g class="rise" style="animation-delay:0.12s">')
    body.append(set_text(1, 124, "Go backend, cloud-native & AI infrastructure.", size=18.5, font="serif_italic", fill=t["sub"]))
    body.append(set_text(1, 150, "Correctness on failure paths — short writes, torn frames, protocol edges.", size=11.2, font="mono", fill=t["muted"]))
    body.append(set_text(1, 170, "Maintainer @ CursorTouch/Windows-MCP · github.com/CJstate", size=10.2, font="mono", fill=t["faint"]))
    body.append("</g>")

    # Right signature oscilloscope panel (frameless)
    body.append(oscilloscope_panel(t, 608, 42, 292, 134, mobile=False))

    # Bottom hairline KPI ledger (4 columns, zero boxes)
    body.append(hairline(t, 0, 198, w))
    col_w = w / 4
    kpi_subs = [
        "verified external OSS",
        "distinct owner/repo",
        "CursorTouch/Windows-MCP",
        f'{stats["active_days"]} active days · {stats["current_streak"]}d streak',
    ]
    for i, ((val, lbl), sub) in enumerate(zip(kpis, kpi_subs)):
        x = i * col_w
        if i > 0:
            body.append(f'<line x1="{r1(x - 1)}" y1="212" x2="{r1(x - 1)}" y2="258" stroke="{t["line"]}" stroke-width="1"/>')
        ox = x if i == 0 else x + 22
        body.append(set_text(ox, 234, val, size=24, font="mono_bold", fill=t["ink"]))
        vw = measure_text(val, 24, "mono_bold")
        body.append(set_text(ox + vw + 10, 231, lbl, size=8.5, font="mono", fill=t["muted"], spacing=1.0))
        body.append(set_text(ox, 253, sub, size=9.5, font="mono", fill=t["faint"]))
    body.append(hairline(t, 0, 270, w))

    return svg_wrap(t, w, h, "CJstate — Go backend, cloud-native and AI infrastructure", "".join(body))


# ---------- section label divider ----------


def render_label(t: dict, mode: str, num: str, title: str, subtitle: str) -> str:
    narrow = mode == "narrow"
    w = 420 if narrow else 900
    pad = 14 if narrow else 0
    h = 40 if narrow else 46
    base_y = 26 if narrow else 30
    num_w = measure_text(num, 13 if narrow else 14, "mono_bold")
    title_x = pad + num_w + 10
    title_w = measure_text(title, 19 if narrow else 22, "serif_bold")
    sub_x = title_x + title_w + 12
    sub_w = 0 if narrow else measure_text(subtitle, 13.5, "serif_italic")
    rule_x = (title_x + title_w + 14) if narrow else (sub_x + sub_w + 16)
    rule_w = max(24, w - pad - rule_x)

    body = [
        f"<style>{SHARED_CSS}</style>",
        set_text(pad, base_y - 1, num, size=11 if narrow else 11.5, font="mono_bold", fill=t["accent"], spacing=0.8),
        set_text(title_x, base_y, title, size=19 if narrow else 22, font="serif_bold", fill=t["ink"]),
        "" if narrow else set_text(sub_x, base_y - 1, subtitle, size=13.5, font="serif_italic", fill=t["muted"]),
        f'<line x1="{r1(rule_x)}" y1="{r1(base_y - 6)}" x2="{r1(w - pad)}" y2="{r1(base_y - 6)}" stroke="{t["line"]}" stroke-width="1"/>',
        f'<circle cx="{r1(w - pad - 2)}" cy="{r1(base_y - 6)}" r="2" fill="{t["accent"]}" opacity="0.85"/>',
    ]
    return svg_wrap(t, w, h, f"{num} {title} — {subtitle}", "".join(body))


# ---------- 02. selected work TOC rows ----------


def render_work_row(
    t: dict,
    mode: str,
    *,
    numeral: str,
    owner: str,
    name: str,
    metric: str,
    show_star: bool,
    desc: str,
    role_top: str,
    role_bottom: str,
    delay: float = 0.0,
) -> str:
    narrow = mode == "narrow"
    w = 420 if narrow else 900
    pad = 14 if narrow else 0
    left = pad + (26 if narrow else 44)
    title_y = 28 if narrow else 30

    owner_txt = f"{owner} / " if owner else ""
    owner_sz = 13.5 if narrow else 16
    name_sz = 19 if narrow else 22.5
    met_sz = 12 if narrow else 13.5

    owner_w = measure_text(owner_txt, owner_sz, "serif_italic") if owner_txt else 0
    name_w = measure_text(name, name_sz, "serif_bold")
    met_w = measure_text(metric, met_sz, "mono_bold")
    star_pad = 18 if show_star else 0
    met_right = w - pad - star_pad
    leader_from = left + owner_w + name_w + 14
    leader_to = met_right - met_w - 14

    head = [
        set_text(pad, title_y, numeral, size=14.5 if narrow else 16.5, font="serif_italic", fill=t["accent"]),
        set_text(left, title_y, owner_txt, size=owner_sz, font="serif_italic", fill=t["muted"]) if owner_txt else "",
        set_text(left + owner_w, title_y, name, size=name_sz, font="serif_bold", fill=t["ink"]),
        (
            f'<line class="drift" x1="{r1(leader_from)}" y1="{r1(title_y - 5)}" '
            f'x2="{r1(leader_to)}" y2="{r1(title_y - 5)}" stroke="{t["muted"]}" '
            f'stroke-width="1.3" stroke-linecap="round" stroke-dasharray="0.1 8" opacity="0.6"/>'
            if leader_to - leader_from > 24
            else ""
        ),
        set_text(met_right, title_y - 1, metric, size=met_sz, font="mono_bold", fill=t["ink"], anchor="end"),
        star_icon(t, w - pad - 13, title_y - 13, 13) if show_star else "",
    ]

    if narrow:
        lines = wrap_mono_serif(desc, 11, "mono", w - left - pad, max_lines=3)
        h = 52 + len(lines) * 16 + 22
        body = (
            head
            + [set_text(left, 50 + i * 16, ln, size=10.2, font="mono", fill=t["sub"]) for i, ln in enumerate(lines)]
            + [set_text(left, 50 + len(lines) * 16 + 4, f"{role_top} · {role_bottom}", size=9.2, font="mono", fill=t["faint"])]
            + [hairline(t, pad, h - 1, w - pad * 2, 0.55)]
        )
        return svg_wrap(t, w, h, f"{owner}/{name}: {desc}", f"<style>{SHARED_CSS}</style><g class=\"rise\" style=\"animation-delay:{delay}s\">{''.join(body)}</g>")

    role_w = 185
    lines = wrap_mono_serif(desc, 10.6, "mono", w - left - role_w - 16, max_lines=2)
    h = 92 if len(lines) == 2 else 78
    body = (
        head
        + [set_text(left, 54 + i * 17, ln, size=10.6, font="mono", fill=t["sub"]) for i, ln in enumerate(lines)]
        + [
            set_text(w, 54, role_top, size=10.5, font="serif_italic", fill=t["accent"], anchor="end"),
            set_text(w, 71, role_bottom, size=9.2, font="mono", fill=t["faint"], anchor="end"),
            hairline(t, 0, h - 1, w, 0.55),
        ]
    )
    return svg_wrap(t, w, h, f"{owner}/{name}: {desc}", f"<style>{SHARED_CSS}</style><g class=\"rise\" style=\"animation-delay:{delay}s\">{''.join(body)}</g>")


# ---------- inline clickable chips ----------


def render_chip(t: dict, text: str, count: str = "", *, plain: bool = False) -> str:
    label_font = "serif_italic" if plain else "mono"
    label_sz = 12.5 if plain else 10.0
    lw = measure_text(text, label_sz, label_font)
    cw = measure_text(count, 9.6, "mono_bold") + 8 if count else 0
    pad_x = 4 if plain else 11
    w = math.ceil(lw + cw + pad_x * 2)
    h = 24
    parts = []
    if not plain:
        parts.append(f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="none" stroke="{t["line"]}"/>')
    parts.append(set_text(pad_x, 16, text, size=label_sz, font=label_font, fill=t["muted"] if plain else t["sub"]))
    if count:
        parts.append(set_text(pad_x + lw + 7, 16, count, size=9.5, font="mono_bold", fill=t["accent"]))
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(text)}"><title>{esc(text)}</title>{"".join(parts)}</svg>\n'


# ---------- 03. frameless upstream domain bars ----------


def render_impact(stats: dict, t: dict, mode: str) -> str:
    narrow = mode == "narrow"
    domains = stats["domains"]
    total = max(1, sum(c for _, c, _ in domains))
    max_c = max(1, max(c for _, c, _ in domains))

    CURATED_DOMAIN_EXAMPLES = {
        "Core Go · Compression · Workflow": ["zerolog", "bbolt", "nats.go", "compress", "dagu"],
        "Networking · HTTP · Transport": ["caddy", "headscale", "echo", "fasthttp", "tailcat"],
        "Cloud-Native · K8s · Observability": ["prometheus", "istio", "k8sgpt", "client_golang"],
        "AI Infra · Tooling · Security": ["cua", "nuclei", "witr", "codex-security", "Windows-MCP"],
    }
    if narrow:
        w = 420
        pad = 14
        inner = w - pad * 2
        row_h = 42
        h = 28 + len(domains) * row_h + 12
        body = [f"<style>{SHARED_CSS}</style>"]
        body.append(set_text(pad, 16, f'{stats["external_merged"]} VERIFIED MERGED PRs · {stats["upstream_repos"]} REPOS', size=8.5, font="mono", fill=t["faint"], spacing=0.9))
        for i, (label, count, examples) in enumerate(domains):
            y = 34 + i * row_h
            is_other = label.startswith("Other OSS")
            pct = count * 100.0 / total
            fill_w = max(4.0, (count / max_c) * inner)
            bar_col = t["faint"] if is_other else (t["accent"] if i == 0 else t["accent_soft"])
            body.append(set_text(pad, y + 8, label, size=10.5, font="serif_bold" if not is_other else "serif_italic", fill=t["ink"] if not is_other else t["muted"]))
            body.append(set_text(w - pad, y + 8, f"{count} ({pct:.0f}%)", size=9.2, font="mono_bold" if not is_other else "mono", fill=t["ink"] if not is_other else t["muted"], anchor="end"))
            body.append(f'<rect x="{pad}" y="{y + 14}" width="{inner}" height="4" rx="2" fill="{t["track"]}"/>')
            body.append(f'<rect x="{pad}" y="{y + 14}" width="{r1(fill_w)}" height="4" rx="2" fill="{bar_col}" opacity="{0.55 if is_other else 0.9}"/>')
            cands = CURATED_DOMAIN_EXAMPLES.get(label, examples)
            ex = " · ".join(cands[:3])
            body.append(set_text(pad, y + 30, ex, size=8.5, font="mono", fill=t["faint"]))
        return svg_wrap(t, w, h, "Upstream merged PR distribution by domain", "".join(body))

    w = 900
    row_h = 34
    h = 36 + len(domains) * row_h + 10
    bar_x = 246
    bar_w = 278
    body = [f"<style>{SHARED_CSS}</style>"]
    body.append(set_text(0, 16, "DOMAIN BREAKDOWN · REPRESENTATIVE REPOSITORIES", size=8.8, font="mono", fill=t["faint"], spacing=1.1))
    body.append(set_text(w, 16, f'{stats["external_merged"]} PRs · {stats["upstream_repos"]} REPOS', size=9.0, font="mono_bold", fill=t["accent"], anchor="end", spacing=0.6))
    body.append(hairline(t, 0, 26, w, 0.7))

    for i, (label, count, examples) in enumerate(domains):
        y = 40 + i * row_h
        is_other = label.startswith("Other OSS")
        pct = count * 100.0 / total
        fill_w = max(6.0, (count / max_c) * bar_w)
        bar_col = t["faint"] if is_other else (t["accent"] if i % 2 == 0 else t["accent_soft"])
        body.append(
            set_text(
                0,
                y + 14,
                label,
                size=13.5,
                font="serif_italic" if is_other else "serif",
                fill=t["muted"] if is_other else t["ink"],
            )
        )
        body.append(f'<rect x="{bar_x}" y="{y + 7}" width="{bar_w}" height="6" rx="3" fill="{t["track"]}"/>')
        body.append(f'<rect x="{bar_x}" y="{y + 7}" width="{r1(fill_w)}" height="6" rx="3" fill="{bar_col}" opacity="{0.5 if is_other else 0.92}"/>')
        body.append(set_text(bar_x + bar_w + 32, y + 14, f"{count}", size=11, font="mono_bold", fill=t["muted"] if is_other else t["ink"], anchor="end"))
        body.append(set_text(bar_x + bar_w + 76, y + 14, f"{pct:4.1f}%", size=9.5, font="mono", fill=t["faint"], anchor="end"))
        candidates = CURATED_DOMAIN_EXAMPLES.get(label, examples)
        max_ex_w = w - (bar_x + bar_w + 96)
        chosen: list[str] = []
        for cand in candidates:
            trial = " · ".join(chosen + [cand])
            if chosen and measure_text(trial, 9.5, "mono") > max_ex_w:
                break
            chosen.append(cand)
        ex = " · ".join(chosen)
        body.append(set_text(bar_x + bar_w + 96, y + 14, ex, size=9.5, font="mono", fill=t["faint"] if is_other else t["sub"]))
        if i < len(domains) - 1:
            body.append(hairline(t, 0, y + 29, w, 0.35))

    return svg_wrap(t, w, h, "Upstream merged PR distribution by engineering domain", "".join(body))


# ---------- 04. flowing topographic contribution wave ----------


def catmull_rom(pts: list[tuple[float, float]]) -> str:
    d = f"M{r1(pts[0][0])} {r1(pts[0][1])}"
    for i in range(len(pts) - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(len(pts) - 1, i + 2)]
        c1x = p1[0] + (p2[0] - p0[0]) / 6.0
        c1y = p1[1] + (p2[1] - p0[1]) / 6.0
        c2x = p2[0] - (p3[0] - p1[0]) / 6.0
        c2y = p2[1] - (p3[1] - p1[1]) / 6.0
        d += f"C{r1(c1x)} {r1(c1y)} {r1(c2x)} {r1(c2y)} {r1(p2[0])} {r1(p2[1])}"
    return d


def render_year(stats: dict, t: dict, mode: str) -> str:
    narrow = mode == "narrow"
    w = 420 if narrow else 900
    pad = 14 if narrow else 0
    days = stats["days"]
    n = len(days)
    counts = [d["contributionCount"] for d in days]
    dates = [d["date"] for d in days]
    base = 176 if narrow else 188
    chart_h = 84 if narrow else 108
    width = w - pad * 2 - 8

    def x_at(i: int) -> float:
        return pad + (i / max(1, n - 1)) * width

    def smooth(reach: int) -> list[float]:
        out = []
        for i in range(n):
            lo, hi = max(0, i - reach), min(n - 1, i + reach)
            out.append(sum(counts[lo : hi + 1]) / (hi - lo + 1))
        return out

    top = max(max(smooth(3)), 1.0)

    def curve(reach: int, scale: float, phase: float) -> tuple[str, list[tuple[float, float]]]:
        vals = smooth(reach)
        pts: list[tuple[float, float]] = []
        step = 3
        idxs = list(range(0, n - 1, step)) + [n - 1]
        for i in idxs:
            vy = base - math.sqrt(min(vals[i] / top, 1.0)) * chart_h * scale - 1.1 * math.sin(i / 3.4 + phase) - 2.0
            pts.append((x_at(i), vy))
        return catmull_rom(pts), pts

    main_d, main_pts = curve(3, 1.0, 0.0)
    mid_d, _ = curve(5, 0.66, 1.1)
    low_d, _ = curve(7, 0.34, 2.2)

    # Compute real curve y lookup for milestone pins
    vals3 = smooth(3)

    def y_at(i: int) -> float:
        return base - math.sqrt(min(vals3[i] / top, 1.0)) * chart_h - 1.1 * math.sin(i / 3.4) - 2.0

    # Month ticks
    months = []
    for i, ds in enumerate(dates):
        dt = datetime.strptime(ds, "%Y-%m-%d")
        if dt.day == 1 or i == 0:
            months.append((x_at(i), dt.strftime("%b")))
    if len(months) > 1 and months[1][0] - months[0][0] < (46 if narrow else 54):
        months.pop(0)
    m_gap = 2 if narrow else 1

    # Milestone markers computed strictly from real API dates!
    milestones_raw = []
    for repo_key, label in (("CJstate/Veritas-Harness", "Veritas-Harness"), ("CJstate/EvalGuard", "EvalGuard")):
        created = stats["flagship"].get(repo_key, {}).get("created")
        if created and created in dates:
            milestones_raw.append((dates.index(created), label))
    peak = stats["peak_day"]
    if peak["date"] in dates:
        milestones_raw.append((dates.index(peak["date"]), f'peak {peak["contributionCount"]}/d'))

    # Place milestone labels strictly above the wave crest across the label's span.
    milestones_raw.sort(key=lambda item: item[0])
    m_svg = []
    placed: list[tuple[float, float, float, float]] = []
    lbl_sz = 8.2 if narrow else 9.0
    for idx, label in milestones_raw:
        mx = x_at(idx)
        my = y_at(idx)
        lw = measure_text(label, lbl_sz, "mono")
        on_left = mx > w - pad - lw - 26
        tx = mx - (10 if label.startswith("peak") else 6) if on_left else mx + 6
        x0 = tx - lw if on_left else tx
        x1 = tx if on_left else tx + lw
        i0 = max(0, min(n - 1, int(((x0 - pad) / max(1.0, width)) * (n - 1))))
        i1 = max(i0, min(n - 1, int(((x1 - pad) / max(1.0, width)) * (n - 1))))
        local_crest = min(y_at(k) for k in range(i0, i1 + 1))
        ty = max(56 if narrow else 60, min(my, local_crest) - (11 if label.startswith("peak") else 14))
        for px0, px1, py, _ in placed:
            if abs(py - ty) < 14 and not (x1 + 8 < px0 or x0 - 8 > px1):
                ty -= 15
        placed.append((x0, x1, ty, mx))
        m_svg.append(
            f'<line x1="{r1(mx)}" y1="{r1(my - 4)}" x2="{r1(mx)}" y2="{r1(ty - 3)}" stroke="{t["muted"]}" stroke-width="0.9" stroke-dasharray="1 3" opacity="0.75"/>'
            f'<circle cx="{r1(mx)}" cy="{r1(my)}" r="2.6" fill="{t["bg"]}" stroke="{t["accent"]}" stroke-width="1.4"/>'
            + set_text(tx, ty, label, size=lbl_sz, font="mono", fill=t["sub"], anchor="end" if on_left else "start")
        )

    end_x, end_y = main_pts[-1]
    h = base + 36
    subline = f'{stats["contributions"]:,} contributions · {stats["active_days"]} active days · {stats["current_streak"]}d streak (best {stats["longest_streak"]}d)'
    body = [
        f"<style>{SHARED_CSS}</style>",
        f'<defs><linearGradient id="wave-{mode}" x1="0" y1="0" x2="0" y2="1">'
        f'{stop_color(t, "accent", "0%", 0.24)}{stop_color(t, "accent", "100%", 0.01)}'
        f"</linearGradient></defs>",
        set_text(pad, 22, f'{stats["contributions"]:,} contributions in the past year.', size=15 if narrow else 17, font="serif_italic", fill=t["ink"]),
        set_text(pad, 40, subline if not narrow else f'{stats["active_days"]} active days · {stats["current_streak"]}d streak · best {stats["longest_streak"]}d', size=9.0 if narrow else 9.8, font="mono", fill=t["muted"]),
        f'<path d="{main_d}L{r1(pad + width)} {base + 4}L{pad} {base + 4}Z" fill="url(#wave-{mode})"/>',
        f'<path class="sway" style="animation-delay:-1.5s" d="{low_d}" fill="none" stroke="{t["accent"]}" stroke-width="0.9" opacity="0.28"/>',
        f'<path class="sway" d="{mid_d}" fill="none" stroke="{t["accent"]}" stroke-width="1.1" opacity="0.48"/>',
        f'<path class="draw" pathLength="1" stroke-dasharray="1 1.2" d="{main_d}" fill="none" stroke="{t["accent"]}" stroke-width="1.7" stroke-linecap="round"/>',
        hairline(t, pad, base + 4, width + 4, 0.7),
        "".join(m_svg),
        f'<circle class="pulse" cx="{r1(end_x)}" cy="{r1(end_y)}" r="3.2" fill="none" stroke="{t["accent"]}" stroke-width="1.2"/>',
        f'<circle cx="{r1(end_x)}" cy="{r1(end_y)}" r="3.2" fill="{t["accent"]}"/>',
        "".join(
            set_text(mx, base + 24, name, size=9.2, font="serif_italic", fill=t["muted"])
            for i, (mx, name) in enumerate(months)
            if i % m_gap == 0 and mx < w - pad - 24
        ),
    ]
    return svg_wrap(t, w, h, f'{stats["contributions"]:,} contributions in the past year', "".join(body))


# ---------- 05. approach & stack ledger (replaces cartoon icon grid + cramped table) ----------


def render_craft(t: dict, mode: str) -> str:
    narrow = mode == "narrow"
    steps = [
        ("01", "Reproduce", "Minimal failing script before theorizing."),
        ("02", "Lock It Red", "Smallest regression test captures the bug."),
        ("03", "Fix the Class", "Root-cause patch with zero unrelated churn."),
        ("04", "Leave It Green", "Exact commands and clean CI for fast review."),
    ]
    stack = [
        ("LANGUAGES", "Go · Python · SQL · Shell"),
        ("CLOUD & NET", "Kubernetes · Docker · Linux · TCP/UDP/HTTP · Redis"),
        ("OBSERVABILITY", "Prometheus · OpenTelemetry · Structured Logging · CI/CD"),
        ("RELIABILITY", "Regression Testing · Fuzzing · Hash-Chained Replay · Eval Gates"),
    ]

    if narrow:
        w = 420
        pad = 14
        inner = w - pad * 2
        h = 336
        body = [f"<style>{SHARED_CSS}</style>"]
        for i, (num, title, desc) in enumerate(steps):
            y = 18 + i * 44
            body.append(set_text(pad, y + 6, num, size=9.5, font="mono_bold", fill=t["accent"], spacing=0.6))
            body.append(set_text(pad + 26, y + 7, title, size=14.5, font="serif_bold", fill=t["ink"]))
            body.append(set_text(pad + 26, y + 23, desc, size=9.4, font="mono", fill=t["sub"]))
            body.append(hairline(t, pad, y + 34, inner, 0.35))
        sy0 = 204
        body.append(set_text(pad, sy0, "TECHNICAL STACK", size=8.2, font="mono", fill=t["faint"], spacing=1.2))
        for i, (k, v) in enumerate(stack):
            y = sy0 + 22 + i * 28
            body.append(set_text(pad, y, k, size=8.0, font="mono_bold", fill=t["accent"], spacing=0.8))
            body.append(set_text(pad, y + 13, v, size=9.0, font="mono", fill=t["sub"]))
        return svg_wrap(t, w, h, "Engineering method and technical stack", "".join(body))

    w = 900
    h = 208
    col_w = w / 4
    body = [f"<style>{SHARED_CSS}</style>"]
    # Thin horizontal progression rail connecting the 4 steps
    body.append(hairline(t, 0, 20, w, 0.7))
    for i, (num, title, desc) in enumerate(steps):
        x = i * col_w
        body.append(f'<circle cx="{r1(x + 3)}" cy="20.5" r="3" fill="{t["bg"]}" stroke="{t["accent"]}" stroke-width="1.4"/>')
        body.append(set_text(x, 42, f"{num} /", size=9.5, font="mono_bold", fill=t["accent"], spacing=0.8))
        body.append(set_text(x, 62, title, size=16.5, font="serif_bold", fill=t["ink"]))
        lines = wrap_mono_serif(desc, 9.6, "mono", col_w - 28, max_lines=2)
        for li, ln in enumerate(lines):
            body.append(set_text(x, 82 + li * 15, ln, size=9.6, font="mono", fill=t["sub"]))

    # Hairline stack ledger below
    body.append(hairline(t, 0, 120, w, 0.7))
    lx = 152
    for i, (k, v) in enumerate(stack):
        y = 142 + i * 20
        body.append(set_text(0, y, k, size=8.8, font="mono_bold", fill=t["muted"], spacing=1.2))
        body.append(set_text(lx, y, v, size=10.5, font="mono", fill=t["ink"]))
    return svg_wrap(t, w, h, "Engineering method and technical stack", "".join(body))


# ---------- 06. colophon footer ----------


def render_footer(stats: dict, t: dict, mode: str) -> str:
    narrow = mode == "narrow"
    w = 420 if narrow else 900
    h = 146 if narrow else 156
    cx = w / 2

    # Minimalist fading horizon oscilloscope pulse (original to CJstate)
    wave_y = 26
    pts = []
    span = w - (40 if narrow else 160)
    x0 = (w - span) / 2
    for i in range(141):
        u = i / 140
        px = x0 + u * span
        # Flat line with a calm heartbeat/impulse packet in the center
        d = (u - 0.5) * 14.0
        py = wave_y - math.exp(-d * d) * math.sin(d * 3.1) * 14.0
        pts.append((px, py))
    wave_d = "M" + " ".join(f"{r1(px)},{r1(py)}" for px, py in pts)

    body = [
        f"<style>{SHARED_CSS}</style>",
        f'<defs><linearGradient id="fade-{mode}" x1="0" y1="0" x2="1" y2="0">'
        f'{stop_color(t, "accent", "0%", 0.0)}{stop_color(t, "accent", "22%", 0.45)}'
        f'{stop_color(t, "accent", "50%", 0.95)}{stop_color(t, "accent", "78%", 0.45)}'
        f'{stop_color(t, "accent", "100%", 0.0)}</linearGradient></defs>',
        f'<path d="{wave_d}" fill="none" stroke="url(#fade-{mode})" stroke-width="1.35" stroke-linecap="round"/>',
        set_text(cx, 72, "Correctness on the failure path.", size=18.5 if narrow else 21, font="serif_italic", fill=t["ink"], anchor="middle"),
        set_text(cx, 96, "1507965754@qq.com  ·  github.com/CJstate", size=9.6 if narrow else 10.6, font="mono", fill=t["sub"], anchor="middle"),
        set_text(cx, 114, "Open to Backend / Cloud-Native / AI Infra roles · Class of 2027", size=8.3 if narrow else 9.0, font="mono", fill=t["faint"], anchor="middle"),
        # Tiny CJ monogram stamp
        f'<g transform="translate({r1(cx - 12)}, 126)">'
        f'<rect width="24" height="17" rx="3" fill="none" stroke="{t["accent"]}" stroke-width="1" opacity="0.75"/>'
        + set_text(12, 12, "CJ", size=8.5, font="mono_bold", fill=t["accent"], anchor="middle", spacing=0.6)
        + "</g>",
    ]
    return svg_wrap(t, w, h, "Contact CJstate — 1507965754@qq.com", "".join(body))


# ---------- emit all files ----------


def write_all(out_dir: Path, stats: dict) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []

    def emit(base: str, fn, modes: tuple[str, ...] = ("light", "dark", "narrow")) -> None:
        for mode in modes:
            fname = f"{base}-{mode}.svg"
            (out_dir / fname).write_text(fn(MODES[mode], mode), encoding="utf-8", newline="\n")
            written.append(fname)

    emit("hero", lambda t, m: render_hero(stats, t, m))
    emit("label-works", lambda t, m: render_label(t, m, "01", "Selected Work", "systems & core maintenance"))
    emit("label-impact", lambda t, m: render_label(t, m, "02", "Upstream Impact", "verified merged fixes in production infra"))
    emit("label-year", lambda t, m: render_label(t, m, "03", "The Past Year", "cadence & milestones"))
    emit("label-craft", lambda t, m: render_label(t, m, "04", "Approach & Stack", "how I debug production systems"))

    wmcp_stars = fmt_stars(stats["flagship"].get("CursorTouch/Windows-MCP", {}).get("stars", 13200))
    emit(
        "work-windows-mcp",
        lambda t, m: render_work_row(
            t,
            m,
            numeral="i.",
            owner="CursorTouch",
            name="Windows-MCP",
            metric=wmcp_stars,
            show_star=True,
            desc="Core maintainer (maintain access) on the MCP server for Windows computer use — review, triage, and merged fixes across snapshot, process & filesystem paths.",
            role_top="maintainer",
            role_bottom="Python · MCP",
            delay=0.05,
        ),
    )
    emit(
        "work-interview-coach",
        lambda t, m: render_work_row(
            t,
            m,
            numeral="ii.",
            owner="CJstate",
            name="ai-interview-coach",
            metric="20 tests",
            show_star=False,
            desc="Local-first AI mock interview coach: resume-tailored questions, Whisper ASR, MediaPipe telemetry, Edge TTS & STAR scoring.",
            role_top="author · MIT",
            role_bottom="FastAPI · React",
            delay=0.10,
        ),
    )
    emit(
        "work-veritas",
        lambda t, m: render_work_row(
            t,
            m,
            numeral="iii.",
            owner="CJstate",
            name="Veritas-Harness",
            metric="141 tests",
            show_star=False,
            desc="Zero-dependency agent harness with SHA-256 hash-chained JSONL logs and byte-level offline tool replay. Matrix CI on Linux, macOS, Windows (Python 3.10–3.13).",
            role_top="author · MIT",
            role_bottom="Python · Stdlib",
            delay=0.16,
        ),
    )
    emit(
        "work-evalguard",
        lambda t, m: render_work_row(
            t,
            m,
            numeral="iv.",
            owner="CJstate",
            name="EvalGuard",
            metric="107 tests",
            show_star=False,
            desc="Statistical CI/CD gate over lm-evaluation-harness using stderr noise bands, shipped as a GitHub Action with HTML reports.",
            role_top="author · MIT",
            role_bottom="Python · CI Gate",
            delay=0.22,
        ),
    )

    # Inline clickable repo chips (light + dark only, sized naturally for horizontal flex flow).
    emit("chip-also", lambda t, m: render_chip(t, "also", plain=True), ("light", "dark"))
    for full, short, cnt in stats["chips"]:
        slug = short.lower().replace("/", "-").replace(" ", "-")
        emit(f"chip-{slug}", lambda t, m, s=short, c=cnt: render_chip(t, s, str(c)), ("light", "dark"))
    emit("chip-merged", lambda t, m: render_chip(t, "all merged PRs ↗"), ("light", "dark"))

    emit("impact", lambda t, m: render_impact(stats, t, m))
    emit("year", lambda t, m: render_year(stats, t, m))
    emit("craft", lambda t, m: render_craft(t, m))
    emit("footer", lambda t, m: render_footer(stats, t, m))
    return written


def main(argv: list[str]) -> int:
    if "--check" in argv:
        verify_curated()
        return 0
    if "--out" not in argv:
        raise SystemExit("usage: render_profile.py [--check] [--out DIR]")
    out_dir = Path(argv[argv.index("--out") + 1])

    verify_curated()
    stats = collect()
    written = write_all(out_dir, stats)
    print(
        f"wrote {len(written)} SVGs to {out_dir} — "
        f"{stats['external_merged']} external merged PRs, "
        f"{stats['upstream_repos']} upstream repos, "
        f"{stats['contributions']} contributions, "
        f"{stats['current_streak']}d streak"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
