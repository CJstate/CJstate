#!/usr/bin/env python3
"""Render the profile visuals from live GitHub data.

Three plain SVGs, committed to docs/ so the README never depends on a
third-party card service being reachable:

  hero.svg    headline numbers, fetched at render time
  typing.svg  the animated tagline (text only, no API)

The script also re-checks every upstream PR named in the README against the
API, so a row cannot claim "merged" after a revert moved it back to open.

Usage:
    python tools/render_profile.py --check          # verify curated rows, no write
    python tools/render_profile.py --out docs       # write the SVGs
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
    ("tailscale/tailcat", 217),
    ("HyNetworks/hysteria", 1723),
    ("rs/zerolog", 847),
    ("klauspost/pgzip", 91),
    ("klauspost/pgzip", 92),
    ("klauspost/compress", 1371),
    ("opengeos/GeoLibre", 3948),
    ("makecindy/cindy", 17580),
    ("facefusion/facefusion", 1292),
    ("JetBrains/thinkrail", 1627),
    ("klauspost/compress", 1316),
    ("valyala/fasthttp", 2541),
    ("valyala/fasthttp", 2638),
    ("klauspost/pgzip", 90),
    ("prometheus/prometheus", 20352),
    ("nats-io/nats.go", 2261),
    ("sveltejs/svelte", 19551),
    ("prometheus/client_golang", 2221),
    ("tailscale/tailcat", 191),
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
    calendar = graphql(
        """
        query { user(login: "%s") {
          contributionsCollection {
            contributionCalendar {
              totalContributions
            }
          }
        } }
        """
        % USER
    )["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return {
        "merged": merged["total_count"],
        "repos": len(repos),
        "contributions": calendar["totalContributions"],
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
    name = "CJstate"
    name_size = 50
    name_w = advance(name, name_size, tracking=-1.0)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" \
viewBox="0 0 {W} {H}" role="img" aria-label="CJstate, Go backend and infrastructure">
{defs()}
  <rect width="{W}" height="{H}" fill="url(#bg)"/>
  {grid()}
  <ellipse cx="250" cy="150" rx="420" ry="190" fill="url(#halo)"/>

  <rect x="56" y="52" width="32" height="2" fill="{ACCENT}"/>
  <text x="56" y="86" font-family="{SANS}" font-size="10.5" font-weight="600"
        fill="{MUTED}" letter-spacing="2.3">GO · BACKEND INFRASTRUCTURE</text>

  <text x="56" y="152" font-family="{SANS}" font-size="{name_size}" font-weight="700"
        fill="{INK}" letter-spacing="-1.0">{esc(name)}</text>
  <text x="{56 + name_w + 18:.0f}" y="152" font-family="{MONO}" font-size="12"
        fill="{FAINT}">github.com/CJstate</text>

  <text x="56" y="208" font-family="{SANS}" font-size="19" fill="{INK_2}">
    I work on the failure paths.
  </text>
  <text x="56" y="232" font-family="{SANS}" font-size="12" fill="{MUTED}"
        letter-spacing="0.2">short writes · torn protocol frames · encoding edges · replayable agent runs</text>

  <line x1="56" y1="254" x2="944" y2="254" stroke="{LINE}" stroke-width="1"/>
  {stats_row(stats)}
</svg>
"""


def typing_svg(theme):
    """A self-contained typewriter: each line is revealed character by character.

    Transparent background, so it sits on the page instead of floating in a box.
    """
    lines = [
        "I fix the failure paths.",
        "Reproduce. Write the failing test. Fix the root cause.",
        "Go · Kubernetes · Prometheus · Linux",
    ]
    size = 19
    char_w = size * 0.60
    speed = 0.055  # seconds per character
    hold = 1.8
    width, height = 760, 54
    pad_x, baseline = 34, 34
    ink = "#1F2937" if theme == "light" else INK
    accent = "#0E9F6E" if theme == "light" else ACCENT

    durations = [len(line) * speed + hold for line in lines]
    total = sum(durations) + 0.4
    starts = []
    t = 0.0
    for d in durations:
        starts.append(t)
        t += d

    clips = []
    bodies = []
    for i, line in enumerate(lines):
        start = starts[i]
        full = len(line) * char_w
        kt = [0.0]
        vals = [0.0]
        cursor_vals = [pad_x]
        for k in range(1, len(line) + 1):
            kt.append((start + k * speed) / total)
            vals.append(k * char_w)
            cursor_vals.append(pad_x + k * char_w)
        end = start + durations[i]
        kt.append(end / total)
        vals.append(full)
        cursor_vals.append(pad_x + full)
        kt.append(1.0)
        vals.append(0.0)
        cursor_vals.append(pad_x)

        key_times = ";".join(f"{x:.4f}" for x in kt)
        clip_vals = ";".join(f"{x:.1f}" for x in vals)
        cur_vals = ";".join(f"{x:.1f}" for x in cursor_vals)
        clips.append(
            f'<clipPath id="t{i}"><rect x="{pad_x}" y="8" width="0" height="40">'
            f'<animate attributeName="width" calcMode="discrete" dur="{total:.2f}s" '
            f'repeatCount="indefinite" keyTimes="{key_times}" values="{clip_vals}"/>'
            f"</rect></clipPath>"
        )
        if i == 0:
            op_kt = (
                f"0;{end / total:.4f};"
                f"{min(1.0, (end + 0.12) / total):.4f};1"
            )
            op_vals = "1;1;0;0"
        else:
            op_kt = (
                f"0;{start / total:.4f};{end / total:.4f};"
                f"{min(1.0, (end + 0.12) / total):.4f};1"
            )
            op_vals = "0;1;1;0;0"
        bodies.append(
            f'<g opacity="0">'
            f'<animate attributeName="opacity" calcMode="discrete" '
            f'dur="{total:.2f}s" repeatCount="indefinite" '
            f'keyTimes="{op_kt}" values="{op_vals}"/>'
            f'<text x="{pad_x}" y="{baseline}" clip-path="url(#t{i})" '
            f'font-family="{MONO}" font-size="{size}" fill="{ink}">{esc(line)}</text>'
            f'<rect x="{pad_x}" y="18" width="9" height="22" fill="{accent}">'
            f'<animate attributeName="x" calcMode="discrete" dur="{total:.2f}s" '
            f'repeatCount="indefinite" keyTimes="{key_times}" values="{cur_vals}"/>'
            f'<animate attributeName="opacity" values="1;0;1" dur="0.85s" repeatCount="indefinite"/>'
            f"</rect>"
            f"</g>"
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" \
viewBox="0 0 {width} {height}" role="img" aria-label="CJstate tagline">
  <defs>{''.join(clips)}</defs>
  <text x="8" y="{baseline}" font-family="{MONO}" font-size="{size}"
        fill="{accent}">&gt;</text>
  {''.join(bodies)}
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
    (out_dir / "hero.svg").write_text(hero(stats), encoding="utf-8")
    (out_dir / "typing-dark.svg").write_text(typing_svg("dark"), encoding="utf-8")
    (out_dir / "typing-light.svg").write_text(typing_svg("light"), encoding="utf-8")
    print(
        f"wrote hero.svg, typing-dark.svg, typing-light.svg — {stats['merged']} merged, "
        f"{stats['repos']} repos, {stats['contributions']} contributions"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
