#!/usr/bin/env python3
"""Render the profile header from live GitHub data.

One board, drawn from the GitHub API at render time, committed as plain SVG so
the README never depends on a third-party card service being reachable.

Two rules this script enforces instead of trusting a human:

  * the headline numbers are fetched, never typed;
  * every upstream PR named in the README is re-checked against the API in
    ``--check`` mode, so a row cannot claim "merged" after a rebase, a revert
    or a force-push moved it back to open.

Usage:
    python tools/render_profile.py --check          # verify curated rows, no write
    python tools/render_profile.py --out docs       # write docs/hero.svg
"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.github.com"
USER = "CJstate"
SELF_REPO = "CJstate"

# Curated, and verified on every CI run. Keep this list short and specific:
# a reader should be able to tell what broke and who it hurt.
CURATED = [
    ("klauspost/compress", 1316),
    ("valyala/fasthttp", 2541),
    ("prometheus/prometheus", 20352),
    ("juanfont/headscale", 3650),
    ("prometheus/client_golang", 2221),
    ("huggingface/speech-to-speech", 848),
    ("dagucloud/dagu", 3579),
]

# One accent, four greys, near-black. Restraint is the point.
BG_0 = "#070A0E"
BG_1 = "#0B1016"
INK = "#E9F0F7"
INK_2 = "#A9B8C9"
MUTED = "#6C7B90"
FAINT = "#4C5A6E"
LINE = "#18202A"
ACCENT = "#5BE49B"

MONO = "ui-monospace, 'SF Mono', SFMono-Regular, Menlo, Consolas, monospace"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"

W, H = 1000, 320


def api(path):
    token = os.environ.get("GH_TOKEN", "")
    req = urllib.request.Request(
        API + path,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "profile-render",
            **({"Authorization": f"Bearer {token}"} if token else {}),
        },
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.loads(res.read())


def graphql(query):
    token = os.environ.get("GH_TOKEN", "")
    req = urllib.request.Request(
        API + "/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"Bearer {token}", "User-Agent": "profile-render"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.loads(res.read())


def collect():
    user = api(f"/users/{USER}")
    merged_q = urllib.parse.quote(f"author:{USER} type:pr is:merged")
    merged = api(f"/search/issues?q={merged_q}&per_page=100")
    repos = set()
    for page in (1, 2):
        chunk = api(f"/search/issues?q={merged_q}&per_page=100&page={page}")
        for item in chunk.get("items", []):
            repos.add(item["repository_url"].rsplit("/", 2)[-1])
    repos.discard(SELF_REPO)
    if not repos:
        raise SystemExit("no merged PRs returned; refusing to render a zero board")
    contributions = graphql(
        """
        query { user(login: "%s") {
          contributionsCollection { contributionCalendar { totalContributions } }
        } }
        """
        % USER
    )["data"]["user"]["contributionsCollection"]["contributionCalendar"][
        "totalContributions"
    ]
    return {
        "merged": merged["total_count"],
        "repos": len(repos),
        "contributions": contributions,
        "public_repos": user["public_repos"],
    }


def verify_curated():
    """Fail if any curated row is not, in fact, merged."""
    problems = []
    for repo, number in CURATED:
        try:
            pr = api(f"/repos/{repo}/pulls/{number}")
        except urllib.error.HTTPError as exc:
            problems.append(f"{repo}#{number}: HTTP {exc.code}")
            continue
        if not pr.get("merged_at"):
            problems.append(f"{repo}#{number}: state={pr.get('state')} merged_at=None")
    if problems:
        raise SystemExit("curated rows are not all merged:\n  " + "\n  ".join(problems))
    print(f"verified {len(CURATED)} curated PRs are merged")


def esc(text):
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def advance(text, size, mono=False, tracking=0.0):
    """Rough advance width. Deliberately generous: overlap is worse than slack."""
    per = 0.60 if mono else 0.56
    return len(text) * size * per + max(0, len(text) - 1) * tracking


def defs():
    return f"""
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="0.4" y2="1">
      <stop offset="0" stop-color="{BG_0}"/>
      <stop offset="1" stop-color="{BG_1}"/>
    </linearGradient>
    <radialGradient id="halo" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="{ACCENT}" stop-opacity="0.10"/>
      <stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/>
    </radialGradient>
  </defs>"""


def grid():
    out = []
    for x in range(0, W + 1, 40):
        out.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{H}"/>')
    for y in range(0, H + 1, 40):
        out.append(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}"/>')
    return (
        f'<g stroke="#ffffff" stroke-opacity="0.018" stroke-width="1">'
        + "".join(out)
        + "</g>"
    )


def stats_row(stats):
    tiles = [
        (f'{stats["merged"]}', "MERGED UPSTREAM PRs"),
        (f'{stats["repos"]}', "UPSTREAM REPOSITORIES"),
        (f'{stats["contributions"]:,}', "CONTRIBUTIONS · 12 MO"),
    ]
    out = []
    for i, (value, label) in enumerate(tiles):
        x = 56 + i * 300
        out.append(
            f'<text x="{x}" y="284" font-family="{MONO}" font-size="25" '
            f'font-weight="600" fill="{INK}" letter-spacing="-0.4">{esc(value)}</text>'
        )
        out.append(
            f'<text x="{x}" y="302" font-family="{SANS}" font-size="8.5" '
            f'font-weight="600" fill="{FAINT}" letter-spacing="1.75">{esc(label)}</text>'
        )
    return "".join(out)


def hero(stats):
    name = "JINHUI CHEN"
    name_size = 50
    name_w = advance(name, name_size, tracking=-1.0)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" \
viewBox="0 0 {W} {H}" role="img" aria-label="Jinhui Chen, Go backend and infrastructure">
{defs()}
  <rect width="{W}" height="{H}" fill="url(#bg)"/>
  {grid()}
  <ellipse cx="250" cy="150" rx="420" ry="190" fill="url(#halo)"/>

  <rect x="56" y="52" width="32" height="2" fill="{ACCENT}"/>
  <text x="56" y="86" font-family="{SANS}" font-size="10.5" font-weight="600"
        fill="{MUTED}" letter-spacing="2.3">GO · BACKEND INFRASTRUCTURE</text>
  <text x="944" y="86" text-anchor="end" font-family="{MONO}" font-size="8.5"
        fill="{FAINT}" letter-spacing="1.5">NUMBERS READ FROM THE GITHUB API</text>

  <text x="56" y="152" font-family="{SANS}" font-size="{name_size}" font-weight="700"
        fill="{INK}" letter-spacing="-1.0">{esc(name)}</text>
  <text x="{56 + name_w + 18:.0f}" y="152" font-family="{MONO}" font-size="12"
        fill="{FAINT}">@CJstate</text>

  <text x="56" y="208" font-family="{SANS}" font-size="19" fill="{INK_2}">
    I work on the failure paths.
  </text>
  <text x="56" y="232" font-family="{SANS}" font-size="12" fill="{MUTED}"
        letter-spacing="0.2">short writes · torn protocol frames · encoding edges · replayable agent runs</text>

  <line x1="56" y1="254" x2="944" y2="254" stroke="{LINE}" stroke-width="1"/>
  {stats_row(stats)}
</svg>
"""


def main(argv):
    out_dir = None
    if "--check" in argv:
        verify_curated()
        return 0
    if "--out" in argv:
        out_dir = Path(argv[argv.index("--out") + 1])
    if out_dir is None:
        raise SystemExit("usage: render_profile.py [--check] [--out DIR]")

    verify_curated()
    stats = collect()
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "hero.svg"
    target.write_text(hero(stats), encoding="utf-8")
    print(
        f"wrote {target} — {stats['merged']} merged, {stats['repos']} repos, "
        f"{stats['contributions']} contributions"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
