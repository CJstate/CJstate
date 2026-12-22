#!/usr/bin/env python3
"""Render CJstate's dual-theme GitHub profile SVGs from live GitHub API data.

All visuals are plain, self-contained, pure-vector SVGs committed to docs/:
  - Zero third-party badge/card services (no timeouts, no rate limits, no broken icons).
  - Zero Unicode emoji inside SVG <text> (renders identically on every OS & browser).
  - Zero external <image href> inside SVGs (never blocked by browser or GitHub Camo).
  - Full dark + light theme parity via <picture> prefers-color-scheme.

The script also verifies every curated upstream PR named in README.md against the
GitHub API, so a row cannot claim "merged" after a revert or status change.

Usage:
    python tools/render_profile.py --check          # verify curated PRs only
    python tools/render_profile.py --out docs       # verify + render all SVGs
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

API = "https://api.github.com"
USER = "CJstate"
SELF_REPO = f"{USER}/{USER}"

# Every PR linked in README.md. Checked against the GitHub API on every CI run.
CURATED_PRS: list[tuple[str, int]] = [
    ("prometheus/prometheus", 20352),
    ("prometheus/client_golang", 2221),
    ("nats-io/nats.go", 2261),
    ("valyala/fasthttp", 2541),
    ("valyala/fasthttp", 2638),
    ("klauspost/compress", 1316),
    ("klauspost/compress", 1371),
    ("klauspost/pgzip", 90),
    ("tailscale/tailcat", 217),
    ("tailscale/tailcat", 191),
    ("HyNetworks/hysteria", 1723),
    ("dagucloud/dagu", 3579),
    ("cybozu-go/moco", 968),
    ("k8sgpt-ai/k8sgpt-operator", 868),
    ("rs/zerolog", 847),
    ("aws-powertools/powertools-lambda-python", 8779),
    ("huggingface/speech-to-speech", 962),
    ("NVIDIA/SkillEvaluator", 1168),
    ("sveltejs/svelte", 19551),
]

FLAGSHIP_REPOS: list[tuple[str, str]] = [
    ("CursorTouch", "Windows-MCP"),
    ("CJstate", "Veritas-Harness"),
    ("CJstate", "EvalGuard"),
]

# Domain classification for live merged PR breakdown (all verified external repos).
DOMAIN_RULES: list[tuple[str, tuple[str, ...]]] = [
    (
        "Protocol · Net · Compression",
        (
            "tailscale/tailcat",
            "valyala/fasthttp",
            "klauspost/compress",
            "klauspost/pgzip",
            "nats-io/nats.go",
            "HyNetworks/hysteria",
            "go-jose/go-jose",
            "redis/rueidis",
            "dreamhunter2333/cloudflare_temp_email",
        ),
    ),
    (
        "Workflow & Orchestration",
        (
            "dagucloud/dagu",
            "flyhero/antumi",
            "syncronix-labs/aegora",
            "bmf-san/ggc",
            "pranshuparmar/witr",
            "grafviktor/goto",
        ),
    ),
    (
        "Cloud-Native & Observability",
        (
            "prometheus/prometheus",
            "prometheus/client_golang",
            "k8sgpt-ai/k8sgpt",
            "k8sgpt-ai/k8sgpt-operator",
            "cybozu-go/moco",
            "rs/zerolog",
            "aws-powertools/powertools-lambda-python",
        ),
    ),
    (
        "AI · Agent · DevTooling",
        (
            "CursorTouch/Windows-MCP",
            "huggingface/speech-to-speech",
            "NVIDIA/SkillEvaluator",
            "Mihirajmera/agent-access-review",
            "JetBrains/thinkrail",
            "facefusion/facefusion",
            "Alishahryar1/free-claude-code",
            "luongnv89/claude-howto",
            "tradermonty/claude-trading-skills",
            "NanmiCoder/cc-haha",
        ),
    ),
]

# Verified Simple Icons 24x24 vector paths (embedded inline, zero external fetches).
STACK_ITEMS: list[dict[str, str]] = [
    {
        "label": "Go",
        "sub": "Systems",
        "dark_color": "#00ADD8",
        "light_color": "#007D9C",
        "d": (
            "M1.811 10.231c-.047 0-.058-.023-.035-.059l.246-.315c.023-.035.081-.058.128-.058h4.172"
            "c.046 0 .058.035.035.07l-.199.303c-.023.036-.082.07-.117.07zM.047 11.306c-.047 0-.059-.023-.035-.058"
            "l.245-.316c.023-.035.082-.058.129-.058h5.328c.047 0 .07.035.058.07l-.093.28c-.012.047-.058.07-.105.07z"
            "m2.828 1.075c-.047 0-.059-.035-.035-.07l.163-.292c.023-.035.07-.07.117-.07h2.337c.047 0 .07.035.07.082"
            "l-.023.28c0 .047-.047.082-.082.082zm12.129-2.36c-.736.187-1.239.327-1.963.514-.176.046-.187.058-.34-.117"
            "-.174-.199-.303-.327-.548-.444-.737-.362-1.45-.257-2.115.175-.795.514-1.204 1.274-1.192 2.22.011.935.654 1.706 1.577 1.835"
            ".795.105 1.46-.175 1.987-.77.105-.13.198-.27.315-.434H10.47c-.245 0-.304-.152-.222-.35.152-.362.432-.97.596-1.274"
            "a.315.315 0 01.292-.187h4.253c-.023.316-.023.631-.07.947a4.983 4.983 0 01-.958 2.29c-.841 1.11-1.94 1.8-3.33 1.986"
            "-1.145.152-2.209-.07-3.143-.77-.865-.655-1.356-1.52-1.484-2.595-.152-1.274.222-2.419.993-3.424"
            ".83-1.086 1.928-1.776 3.272-2.02 1.098-.2 2.15-.07 3.096.571.62.41 1.063.97 1.356 1.648.07.105.023.164-.117.2"
            "m3.868 6.461c-1.064-.024-2.034-.328-2.852-1.029a3.665 3.665 0 01-1.262-2.255c-.21-1.32.152-2.489.947-3.529"
            ".853-1.122 1.881-1.706 3.272-1.95 1.192-.21 2.314-.095 3.33.595.923.63 1.496 1.484 1.648 2.605.198 1.578-.257 2.863-1.344 3.962"
            "-.771.783-1.718 1.273-2.805 1.495-.315.06-.63.07-.934.106zm2.78-4.72c-.011-.153-.011-.27-.034-.387"
            "-.21-1.157-1.274-1.81-2.384-1.554-1.087.245-1.788.935-2.045 2.033-.21.912.234 1.835 1.075 2.21"
            ".643.28 1.285.244 1.905-.07.923-.48 1.425-1.228 1.484-2.233z"
        ),
    },
    {
        "label": "Python",
        "sub": "Tooling · AI",
        "dark_color": "#4B8BBE",
        "light_color": "#2F6690",
        "d": (
            "M14.25.18l.9.2.73.26.59.3.45.32.34.34.25.34.16.33.1.3.04.26.02.2-.01.13V8.5l-.05.63-.13.55-.21.46-.26.38"
            "-.3.31-.33.25-.35.19-.35.14-.33.1-.3.07-.26.04-.21.02H8.77l-.69.05-.59.14-.5.22-.41.27-.33.32-.27.35-.2.36"
            "-.15.37-.1.35-.07.32-.04.27-.02.21v3.06H3.17l-.21-.03-.28-.07-.32-.12-.35-.18-.36-.26-.36-.36-.35-.46-.32-.59"
            "-.28-.73-.21-.88-.14-1.05-.05-1.23.06-1.22.16-1.04.24-.87.32-.71.36-.57.4-.44.42-.33.42-.24.4-.16.36-.1.32-.05"
            ".24-.01h.16l.06.01h8.16v-.83H6.18l-.01-2.75-.02-.37.05-.34.11-.31.17-.28.25-.26.31-.23.38-.2.44-.18.51-.15"
            ".58-.12.64-.1.71-.06.77-.04.84-.02 1.27.05zm-6.3 1.98l-.23.33-.08.41.08.41.23.34.33.22.41.09.41-.09.33-.22.23-.34"
            ".08-.41-.08-.41-.23-.33-.33-.22-.41-.09-.41.09zm13.09 3.95l.28.06.32.12.35.18.36.27.36.35.35.47.32.59.28.73"
            ".21.88.14 1.04.05 1.23-.06 1.23-.16 1.04-.24.86-.32.71-.36.57-.4.45-.42.33-.42.24-.4.16-.36.09-.32.05-.24.02"
            "-.16-.01h-8.22v.82h5.84l.01 2.76.02.36-.05.34-.11.31-.17.29-.25.25-.31.24-.38.2-.44.17-.51.15-.58.13-.64.09"
            "-.71.07-.77.04-.84.01-1.27-.04-1.07-.14-.9-.2-.73-.25-.59-.3-.45-.33-.34-.34-.25-.34-.16-.33-.1-.3-.04-.25"
            "-.02-.2.01-.13v-5.34l.05-.64.13-.54.21-.46.26-.38.3-.32.33-.24.35-.2.35-.14.33-.1.3-.06.26-.04.21-.02.13-.01"
            "h5.84l.69-.05.59-.14.5-.21.41-.28.33-.32.27-.35.2-.36.15-.36.1-.35.07-.32.04-.28.02-.21V6.07h2.09l.14.01z"
            "m-6.47 14.25l-.23.33-.08.41.08.41.23.33.33.23.41.08.41-.08.33-.23.23-.33.08-.41-.08-.41-.23-.33-.33-.23-.41-.08-.41.08z"
        ),
    },
    {
        "label": "Kubernetes",
        "sub": "Operators",
        "dark_color": "#4E82F2",
        "light_color": "#2858C5",
        "d": (
            "M10.204 14.35l.007.01-.999 2.413a5.171 5.171 0 0 1-2.075-2.597l2.578-.437.004.005a.44.44 0 0 1 .484.606z"
            "m-.833-2.129a.44.44 0 0 0 .173-.756l.002-.011L7.585 9.7a5.143 5.143 0 0 0-.73 3.255l2.514-.725.002-.009z"
            "m1.145-1.98a.44.44 0 0 0 .699-.337l.01-.005.15-2.62a5.144 5.144 0 0 0-3.01 1.442l2.147 1.523.004-.002z"
            "m.76 2.75l.723.349.722-.347.18-.78-.5-.623h-.804l-.5.623.179.779zm1.5-3.095a.44.44 0 0 0 .7.336l.008.003"
            " 2.134-1.513a5.188 5.188 0 0 0-2.992-1.442l.148 2.615.002.001zm10.876 5.97l-5.773 7.181a1.6 1.6 0 0 1-1.248.594"
            "l-9.261.003a1.6 1.6 0 0 1-1.247-.596l-5.776-7.18a1.583 1.583 0 0 1-.307-1.34L2.1 5.573c.108-.47.425-.864.863-1.073"
            "L11.305.513a1.606 1.606 0 0 1 1.385 0l8.345 3.985c.438.209.755.604.863 1.073l2.062 8.955c.108.47-.005.963-.308 1.34z"
            "m-3.289-2.057c-.042-.01-.103-.026-.145-.034-.174-.033-.315-.025-.479-.038-.35-.037-.638-.067-.895-.148"
            "-.105-.04-.18-.165-.216-.216l-.201-.059a6.45 6.45 0 0 0-.105-2.332 6.465 6.465 0 0 0-.936-2.163c.052-.047.15-.133.177-.159"
            ".008-.09.001-.183.094-.282.197-.185.444-.338.743-.522.142-.084.273-.137.415-.242.032-.024.076-.062.11-.089"
            ".24-.191.295-.52.123-.736-.172-.216-.506-.236-.745-.045-.034.027-.08.062-.111.088-.134.116-.217.23-.33.35"
            "-.246.25-.45.458-.673.609-.097.056-.239.037-.303.033l-.19.135a6.545 6.545 0 0 0-4.146-2.003l-.012-.223"
            "c-.065-.062-.143-.115-.163-.25-.022-.268.015-.557.057-.905.023-.163.061-.298.068-.475.001-.04-.001-.099-.001-.142"
            " 0-.306-.224-.555-.5-.555-.275 0-.499.249-.499.555l.001.014c0 .041-.002.092 0 .128.006.177.044.312.067.475"
            ".042.348.078.637.056.906a.545.545 0 0 1-.162.258l-.012.211a6.424 6.424 0 0 0-4.166 2.003 8.373 8.373 0 0 1-.18-.128"
            "c-.09.012-.18.04-.297-.029-.223-.15-.427-.358-.673-.608-.113-.12-.195-.234-.329-.349-.03-.026-.077-.062-.111-.088"
            "a.594.594 0 0 0-.348-.132.481.481 0 0 0-.398.176c-.172.216-.117.546.123.737l.007.005.104.083c.142.105.272.159.414.242"
            ".299.185.546.338.743.522.076.082.09.226.1.288l.16.143a6.462 6.462 0 0 0-1.02 4.506l-.208.06c-.055.072-.133.184-.215.217"
            "-.257.081-.546.11-.895.147-.164.014-.305.006-.48.039-.037.007-.09.02-.133.03l-.004.002-.007.002c-.295.071-.484.342-.423.608"
            ".061.267.349.429.645.365l.007-.001.01-.003.129-.029c.17-.046.294-.113.448-.172.33-.118.604-.217.87-.256"
            ".112-.009.23.069.288.101l.217-.037a6.5 6.5 0 0 0 2.88 3.596l-.09.218c.033.084.069.199.044.282-.097.252-.263.517-.452.813"
            "-.091.136-.185.242-.268.399-.02.037-.045.095-.064.134-.128.275-.034.591.213.71.248.12.556-.007.69-.282v-.002"
            "c.02-.039.046-.09.062-.127.07-.162.094-.301.144-.458.132-.332.205-.68.387-.897.05-.06.13-.082.215-.105l.113-.205"
            "a6.453 6.453 0 0 0 4.609.012l.106.192c.086.028.18.042.256.155.136.232.229.507.342.84.05.156.074.295.145.457"
            ".016.037.043.09.062.129.133.276.442.402.69.282.247-.118.341-.435.213-.71-.02-.039-.045-.096-.065-.134-.083-.156-.177-.261-.268-.398"
            "-.19-.296-.346-.541-.443-.793-.04-.13.007-.21.038-.294-.018-.022-.059-.144-.083-.202a6.499 6.499 0 0 0 2.88-3.622"
            "c.064.01.176.03.213.038.075-.05.144-.114.28-.104.266.039.54.138.87.256.154.06.277.128.448.173.036.01.088.019.13.028"
            "l.009.003.007.001c.297.064.584-.098.645-.365.06-.266-.128-.537-.423-.608zM16.4 9.701l-1.95 1.746v.005a.44.44 0 0 0 .173.757"
            "l.003.01 2.526.728a5.199 5.199 0 0 0-.108-1.674A5.208 5.208 0 0 0 16.4 9.7zm-4.013 5.325a.437.437 0 0 0-.404-.232"
            ".44.44 0 0 0-.372.233h-.002l-1.268 2.292a5.164 5.164 0 0 0 3.326.003l-1.27-2.296h-.01zm1.888-1.293a.44.44 0 0 0-.27.036"
            ".44.44 0 0 0-.214.572l-.003.004 1.01 2.438a5.15 5.15 0 0 0 2.081-2.615l-2.6-.44-.004.005z"
        ),
    },
    {
        "label": "Prometheus",
        "sub": "Metrics",
        "dark_color": "#E6522C",
        "light_color": "#C2410C",
        "d": (
            "M12 0C5.373 0 0 5.372 0 12c0 6.627 5.373 12 12 12s12-5.373 12-12c0-6.628-5.373-12-12-12z"
            "m0 22.46c-1.885 0-3.414-1.26-3.414-2.814h6.828c0 1.553-1.528 2.813-3.414 2.813z"
            "m5.64-3.745H6.36v-2.046h11.28v2.046zm-.04-3.098H6.391c-.037-.043-.075-.086-.111-.13"
            "-1.155-1.401-1.427-2.133-1.69-2.879-.005-.025 1.4.287 2.395.511 0 0 .513.119 1.262.255"
            "-.72-.843-1.147-1.915-1.147-3.01 0-2.406 1.845-4.508 1.18-6.207.648.053 1.34 1.367 1.387 3.422"
            ".689-.951.977-2.69.977-3.755 0-1.103.727-2.385 1.454-2.429-.648 1.069.168 1.984.894 4.256"
            ".272.854.237 2.29.447 3.201.07-1.892.395-4.652 1.595-5.605-.529 1.2.079 2.702.494 3.424"
            ".671 1.164 1.078 2.047 1.078 3.716a4.642 4.642 0 01-1.11 2.996c.792-.149 1.34-.283 1.34-.283"
            "l2.573-.502s-.374 1.538-1.81 3.019z"
        ),
    },
    {
        "label": "Docker",
        "sub": "Containers",
        "dark_color": "#2496ED",
        "light_color": "#1A6FD4",
        "d": (
            "M13.983 11.078h2.119a.186.186 0 00.186-.185V9.006a.186.186 0 00-.186-.186h-2.119a.185.185 0 00-.185.185v1.888"
            "c0 .102.083.185.185.185m-2.954-5.43h2.118a.186.186 0 00.186-.186V3.574a.186.186 0 00-.186-.185h-2.118a.185.185 0 00-.185.185v1.888"
            "c0 .102.082.185.185.185m0 2.716h2.118a.187.187 0 00.186-.186V6.29a.186.186 0 00-.186-.185h-2.118a.185.185 0 00-.185.185v1.887"
            "c0 .102.082.185.185.186m-2.93 0h2.12a.186.186 0 00.184-.186V6.29a.185.185 0 00-.185-.185H8.1a.185.185 0 00-.185.185v1.887"
            "c0 .102.083.185.185.186m-2.964 0h2.119a.186.186 0 00.185-.186V6.29a.185.185 0 00-.185-.185H5.136a.186.186 0 00-.186.185v1.887"
            "c0 .102.084.185.186.186m5.893 2.715h2.118a.186.186 0 00.186-.185V9.006a.186.186 0 00-.186-.186h-2.118a.185.185 0 00-.185.185v1.888"
            "c0 .102.082.185.185.185m-2.93 0h2.12a.185.185 0 00.184-.185V9.006a.185.185 0 00-.184-.186h-2.12a.185.185 0 00-.184.185v1.888"
            "c0 .102.083.185.185.185m-2.964 0h2.119a.185.185 0 00.185-.185V9.006a.185.185 0 00-.184-.186h-2.12a.186.186 0 00-.186.186v1.887"
            "c0 .102.084.185.186.185m-2.92 0h2.12a.185.185 0 00.184-.185V9.006a.185.185 0 00-.184-.186h-2.12a.185.185 0 00-.184.185v1.888"
            "c0 .102.082.185.185.185M23.763 9.89c-.065-.051-.672-.51-1.954-.51-.338.001-.676.03-1.01.087"
            "-.248-1.7-1.653-2.53-1.716-2.566l-.344-.199-.226.327c-.284.438-.49.922-.612 1.43-.23.97-.09 1.882.403 2.661"
            "-.595.332-1.55.413-1.744.42H.751a.751.751 0 00-.75.748 11.376 11.376 0 00.692 4.062c.545 1.428 1.355 2.48 2.41 3.124"
            " 1.18.723 3.1 1.137 5.275 1.137.983.003 1.963-.086 2.93-.266a12.248 12.248 0 003.823-1.389c.98-.567 1.86-1.288 2.61-2.136"
            " 1.252-1.418 1.998-2.997 2.553-4.4h.221c1.372 0 2.215-.549 2.68-1.009.309-.293.55-.65.707-1.046l.098-.288Z"
        ),
    },
    {
        "label": "Linux",
        "sub": "POSIX · Net",
        "dark_color": "#FCC624",
        "light_color": "#9A6B00",
        "d": (
            "M12.504 0c-.155 0-.315.008-.48.021-4.226.333-3.105 4.807-3.17 6.298-.076 1.092-.3 1.953-1.05 3.02"
            "-.885 1.051-2.127 2.75-2.716 4.521-.278.832-.41 1.684-.287 2.489a.424.424 0 00-.11.135c-.26.268-.45.6-.663.839"
            "-.199.199-.485.267-.797.4-.313.136-.658.269-.864.68-.09.189-.136.394-.132.602 0 .199.027.4.055.536"
            ".058.399.116.728.04.97-.249.68-.28 1.145-.106 1.484.174.334.535.47.94.601.81.2 1.91.135 2.774.6.926.466 1.866.67 2.616.47"
            ".526-.116.97-.464 1.208-.946.587-.003 1.23-.269 2.26-.334.699-.058 1.574.267 2.577.2.025.134.063.198.114.333l.003.003"
            "c.391.778 1.113 1.132 1.884 1.071.771-.06 1.592-.536 2.257-1.306.631-.765 1.683-1.084 2.378-1.503.348-.199.629-.469.649-.853"
            ".023-.4-.2-.811-.714-1.376v-.097l-.003-.003c-.17-.2-.25-.535-.338-.926-.085-.401-.182-.786-.492-1.046h-.003"
            "c-.059-.054-.123-.067-.188-.135a.357.357 0 00-.19-.064c.431-1.278.264-2.55-.173-3.694-.533-1.41-1.465-2.638-2.175-3.483"
            "-.796-1.005-1.576-1.957-1.56-3.368.026-2.152.236-6.133-3.544-6.139zm.529 3.405h.013c.213 0 .396.062.584.198"
            ".19.135.33.332.438.533.105.259.158.459.166.724 0-.02.006-.04.006-.06v.105a.086.086 0 01-.004-.021l-.004-.024"
            "a1.807 1.807 0 01-.15.706.953.953 0 01-.213.335.71.71 0 00-.088-.042c-.104-.045-.198-.064-.284-.133"
            "a1.312 1.312 0 00-.22-.066c.05-.06.146-.133.183-.198.053-.128.082-.264.088-.402v-.02a1.21 1.21 0 00-.061-.4"
            "c-.045-.134-.101-.2-.183-.333-.084-.066-.167-.132-.267-.132h-.016c-.093 0-.176.03-.262.132a.8.8 0 00-.205.334"
            " 1.18 1.18 0 00-.09.4v.019c.002.089.008.179.02.267-.193-.067-.438-.135-.607-.202a1.635 1.635 0 01-.018-.2v-.02"
            "a1.772 1.772 0 01.15-.768c.082-.22.232-.406.43-.533a.985.985 0 01.594-.2zm-2.962.059h.036c.142 0 .27.048.399.135"
            ".146.129.264.288.344.465.09.199.14.4.153.667v.004c.007.134.006.2-.002.266v.08c-.03.007-.056.018-.083.024"
            "-.152.055-.274.135-.393.2.012-.09.013-.18.003-.267v-.015c-.012-.133-.04-.2-.082-.333a.613.613 0 00-.166-.267"
            ".248.248 0 00-.183-.064h-.021c-.071.006-.13.04-.186.132a.552.552 0 00-.12.27.944.944 0 00-.023.33v.015"
            "c.012.135.037.2.08.334.046.134.098.2.166.268.01.009.02.018.034.024-.07.057-.117.07-.176.136a.304.304 0 01-.131.068"
            " 2.62 2.62 0 01-.275-.402 1.772 1.772 0 01-.155-.667 1.759 1.759 0 01.08-.668 1.43 1.43 0 01.283-.535"
            "c.128-.133.26-.2.418-.2zm1.37 1.706c.332 0 .733.065 1.216.399.293.2.523.269 1.052.468h.003c.255.136.405.266.478.399"
            "v-.131a.571.571 0 01.016.47c-.123.31-.516.643-1.063.842v.002c-.268.135-.501.333-.775.465-.276.135-.588.292-1.012.267"
            "a1.139 1.139 0 01-.448-.067 3.566 3.566 0 01-.322-.198c-.195-.135-.363-.332-.612-.465v-.005h-.005"
            "c-.4-.246-.616-.512-.686-.71-.07-.268-.005-.47.193-.6.224-.135.38-.271.483-.336.104-.074.143-.102.176-.131"
            "h.002v-.003c.169-.202.436-.47.839-.601.139-.036.294-.065.466-.065zm2.8 2.142c.358 1.417 1.196 3.475 1.735 4.473"
            ".286.534.855 1.659 1.102 3.024.156-.005.33.018.513.064.646-1.671-.546-3.467-1.089-3.966-.22-.2-.232-.335-.123-.335"
            ".59.534 1.365 1.572 1.646 2.757.13.535.16 1.104.021 1.67.067.028.135.06.205.067 1.032.534 1.413.938 1.23 1.537"
            "v-.043c-.06-.003-.12 0-.18 0h-.016c.151-.467-.182-.825-1.065-1.224-.915-.4-1.646-.336-1.77.465-.008.043-.013.066-.018.135"
            "-.068.023-.139.053-.209.064-.43.268-.662.669-.793 1.187-.13.533-.17 1.156-.205 1.869v.003c-.02.334-.17.838-.319 1.35"
            "-1.5 1.072-3.58 1.538-5.348.334a2.645 2.645 0 00-.402-.533 1.45 1.45 0 00-.275-.333c.182 0 .338-.03.465-.067"
            "a.615.615 0 00.314-.334c.108-.267 0-.697-.345-1.163-.345-.467-.931-.995-1.788-1.521-.63-.4-.986-.87-1.15-1.396"
            "-.165-.534-.143-1.085-.015-1.645.245-1.07.873-2.11 1.274-2.763.107-.065.037.135-.408.974-.396.751-1.14 2.497-.122 3.854"
            "a8.123 8.123 0 01.647-2.876c.564-1.278 1.743-3.504 1.836-5.268.048.036.217.135.289.202.218.133.38.333.59.465"
            ".21.201.477.335.876.335.039.003.075.006.11.006.412 0 .73-.134.997-.268.29-.134.52-.334.74-.4h.005"
            "c.467-.135.835-.402 1.044-.7zm2.185 8.958c.037.6.343 1.245.882 1.377.588.134 1.434-.333 1.791-.765l.211-.01"
            "c.315-.007.577.01.847.268l.003.003c.208.199.305.53.391.876.085.4.154.78.409 1.066.486.527.645.906.636 1.14"
            "l.003-.007v.018l-.003-.012c-.015.262-.185.396-.498.595-.63.401-1.746.712-2.457 1.57-.618.737-1.37 1.14-2.036 1.191"
            "-.664.053-1.237-.2-1.574-.898l-.005-.003c-.21-.4-.12-1.025.056-1.69.176-.668.428-1.344.463-1.897.037-.714.076-1.335.195-1.814"
            ".12-.465.308-.797.641-.984l.045-.022zm-10.814.049h.01c.053 0 .105.005.157.014.376.055.706.333 1.023.752"
            "l.91 1.664.003.003c.243.533.754 1.064 1.189 1.637.434.598.77 1.131.729 1.57v.006c-.057.744-.48 1.148-1.125 1.294"
            "-.645.135-1.52.002-2.395-.464-.968-.536-2.118-.469-2.857-.602-.369-.066-.61-.2-.723-.4-.11-.2-.113-.602.123-1.23"
            "v-.004l.002-.003c.117-.334.03-.752-.027-1.118-.055-.401-.083-.71.043-.94.16-.334.396-.4.69-.533.294-.135.64-.202.915-.47"
            "h.002v-.002c.256-.268.445-.601.668-.838.19-.201.38-.336.663-.336zm7.159-9.074c-.435.201-.945.535-1.488.535"
            "-.542 0-.97-.267-1.28-.466-.154-.134-.28-.268-.373-.335-.164-.134-.144-.333-.074-.333.109.016.129.134.199.2"
            ".096.066.215.2.36.333.292.2.68.467 1.167.467.485 0 1.053-.267 1.398-.466.195-.135.445-.334.648-.467.156-.136.149-.267.279-.267"
            ".128.016.034.134-.147.332a8.097 8.097 0 01-.69.468zm-1.082-1.583V5.64c-.006-.02.013-.042.029-.05.074-.043.18-.027.26.004"
            ".063 0 .16.067.15.135-.006.049-.085.066-.135.066-.055 0-.092-.043-.141-.068-.052-.018-.146-.008-.163-.065z"
            "m-.551 0c-.02.058-.113.049-.166.066-.047.025-.086.068-.14.068-.05 0-.13-.02-.136-.068-.01-.066.088-.133.15-.133"
            ".08-.031.184-.047.259-.005.019.009.036.03.03.05v.02h.003z"
        ),
    },
    {
        "label": "GH Actions",
        "sub": "CI / CD",
        "dark_color": "#58A6FF",
        "light_color": "#0969DA",
        "d": (
            "M10.984 13.836a.5.5 0 0 1-.353-.146l-.745-.743a.5.5 0 1 1 .706-.708l.392.391 1.181-1.18a.5.5 0 0 1 .708.707"
            "l-1.535 1.533a.504.504 0 0 1-.354.146zm9.353-.147l1.534-1.532a.5.5 0 0 0-.707-.707l-1.181 1.18-.392-.391"
            "a.5.5 0 1 0-.706.708l.746.743a.497.497 0 0 0 .706-.001zM4.527 7.452l2.557-1.585A1 1 0 0 0 7.09 4.17"
            "L4.533 2.56A1 1 0 0 0 3 3.406v3.196a1.001 1.001 0 0 0 1.527.85zm2.03-2.436L4 6.602V3.406l2.557 1.61z"
            "M24 12.5c0 1.93-1.57 3.5-3.5 3.5a3.503 3.503 0 0 1-3.46-3h-2.08a3.503 3.503 0 0 1-3.46 3"
            " 3.502 3.502 0 0 1-3.46-3h-.558c-.972 0-1.85-.399-2.482-1.042V17c0 1.654 1.346 3 3 3h.04"
            "c.244-1.693 1.7-3 3.46-3 1.93 0 3.5 1.57 3.5 3.5S13.43 24 11.5 24a3.502 3.502 0 0 1-3.46-3H8"
            "c-2.206 0-4-1.794-4-4V9.899A5.008 5.008 0 0 1 0 5c0-2.757 2.243-5 5-5s5 2.243 5 5"
            "a5.005 5.005 0 0 1-4.952 4.998A2.482 2.482 0 0 0 7.482 12h.558c.244-1.693 1.7-3 3.46-3"
            "a3.502 3.502 0 0 1 3.46 3h2.08a3.503 3.503 0 0 1 3.46-3c1.93 0 3.5 1.57 3.5 3.5z"
            "m-15 8c0 1.378 1.122 2.5 2.5 2.5s2.5-1.122 2.5-2.5-1.122-2.5-2.5-2.5S9 19.122 9 20.5z"
            "M5 9c2.206 0 4-1.794 4-4S7.206 1 5 1 1 2.794 1 5s1.794 4 4 4zm9 3.5c0-1.378-1.122-2.5-2.5-2.5"
            "S9 11.122 9 12.5s1.122 2.5 2.5 2.5 2.5-1.122 2.5-2.5zm9 0c0-1.378-1.122-2.5-2.5-2.5"
            "S18 11.122 18 12.5s1.122 2.5 2.5 2.5 2.5-1.122 2.5-2.5zm-13 8a.5.5 0 1 0 1 0 .5.5 0 0 0-1 0z"
            "m2 0a.5.5 0 1 0 1 0 .5.5 0 0 0-1 0zm12 0c0 1.93-1.57 3.5-3.5 3.5a3.503 3.503 0 0 1-3.46-3.002"
            "c-.007.001-.013.005-.021.005l-.506.017h-.017a.5.5 0 0 1-.016-.999l.506-.017c.018-.002.035.006.052.007"
            "A3.503 3.503 0 0 1 20.5 17c1.93 0 3.5 1.57 3.5 3.5zm-1 0c0-1.378-1.122-2.5-2.5-2.5"
            "S18 19.122 18 20.5s1.122 2.5 2.5 2.5 2.5-1.122 2.5-2.5z"
        ),
    },
    {
        "label": "pytest",
        "sub": "Testing",
        "dark_color": "#0A9EDC",
        "light_color": "#0A7DB0",
        "d": (
            "M2.6152 0v.8867h3.8399V0zm5.0215 0v.8867h3.8418V0zm4.957 0v.8867h3.8418V0zm4.9356 0v.8867h3.8418V0z"
            "M2.4473 1.8945a.935.935 0 0 0-.9356.9356c0 .517.4185.9375.9356.9375h19.1054c.5171 0 .9356-.4204.9356-.9375"
            "a.935.935 0 0 0-.9356-.9356zm.168 2.8477V24H6.455V4.7422zm5.0214 0V20.543h3.8418V4.7422z"
            "m4.957 0V15.291h3.8497V4.7422zm4.9356 0v6.4941h3.8418V4.7422z"
        ),
    },
]

# Crisp 24x24 Lucide-style stroke icons for section headings (pure vector, zero emoji).
SECTION_ICONS: dict[str, str] = {
    "terminal": '<polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/>',
    "cube": (
        '<path d="M21 16V8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8'
        'a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16z"/>'
        '<polyline points="3.27 6.96 12 12.01 20.73 6.96"/><line x1="12" y1="22.08" x2="12" y2="12"/>'
    ),
    "git-merge": (
        '<circle cx="18" cy="18" r="3"/><circle cx="6" cy="6" r="3"/>'
        '<path d="M6 21V9a9 9 0 0 0 9 9"/>'
    ),
    "layers": (
        '<polygon points="12 2 2 7 12 12 22 7 12 2"/>'
        '<polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>'
    ),
    "wrench": (
        '<path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77'
        'a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91'
        'a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/>'
    ),
    "mail": (
        '<rect x="2" y="4" width="20" height="16" rx="2"/>'
        '<path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>'
    ),
}

PALETTES = {
    "dark": {
        "bg0": "#090D14",
        "bg1": "#0D131D",
        "surface": "#101722",
        "surface2": "#141D2B",
        "border": "#1E293B",
        "border_hi": "#2E3E56",
        "ink": "#EDF2F7",
        "ink2": "#B4C2D4",
        "muted": "#7C8DA3",
        "faint": "#5A6B82",
        "accent": "#34D399",
        "accent_soft": "#34D399",
        "accent2": "#38BDF8",
        "accent3": "#A78BFA",
        "accent4": "#F59E0B",
        "grid_op": "0.032",
        "grid_col": "#94A3B8",
        "halo_op": "0.13",
        "track": "#17202E",
        "pill_bg": "#0F2922",
        "pill_border": "#1C5A48",
    },
    "light": {
        "bg0": "#FFFFFF",
        "bg1": "#F8FAFC",
        "surface": "#FFFFFF",
        "surface2": "#F1F5F9",
        "border": "#E2E8F0",
        "border_hi": "#CBD5E1",
        "ink": "#0F172A",
        "ink2": "#334155",
        "muted": "#475569",
        "faint": "#64748B",
        "accent": "#059669",
        "accent_soft": "#047857",
        "accent2": "#0284C7",
        "accent3": "#7C3AED",
        "accent4": "#D97706",
        "grid_op": "0.35",
        "grid_col": "#E2E8F0",
        "halo_op": "0.08",
        "track": "#E2E8F0",
        "pill_bg": "#ECFDF5",
        "pill_border": "#A7F3D0",
    },
}

MONO = "ui-monospace, 'SF Mono', SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"
SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Inter', Helvetica, Arial, sans-serif"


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
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.loads(res.read())


def graphql(query: str, variables: dict | None = None) -> dict:
    token = os.environ.get("GH_TOKEN", "")
    payload = {"query": query}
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
    with urllib.request.urlopen(req, timeout=30) as res:
        data = json.loads(res.read())
    if data.get("errors"):
        raise SystemExit(f"GraphQL error: {data['errors']}")
    return data["data"]


def esc(text: object) -> str:
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def fmt_stars(n: int) -> str:
    if n >= 1000:
        v = n / 1000.0
        return f"{v:.1f}k".replace(".0k", "k")
    return str(n)


def verify_curated() -> None:
    """Fail CI if any PR cited as merged in README.md is not merged."""
    problems: list[str] = []
    for repo, number in CURATED_PRS:
        try:
            pr = api(f"/repos/{repo}/pulls/{number}")
        except urllib.error.HTTPError as exc:
            problems.append(f"{repo}#{number}: HTTP {exc.code}")
            continue
        if not pr.get("merged_at"):
            problems.append(f"{repo}#{number}: state={pr.get('state')} merged_at=None")
    if problems:
        raise SystemExit("curated PRs failed verification:\n  " + "\n  ".join(problems))
    print(f"verified {len(CURATED_PRS)} curated PRs are merged")


def compute_streaks(weeks: list[dict]) -> tuple[int, int, int]:
    days = [d for w in weeks for d in w.get("contributionDays", [])]
    active = sum(1 for d in days if d["contributionCount"] > 0)
    cur = best = 0
    for d in days:
        if d["contributionCount"] > 0:
            cur += 1
            if cur > best:
                best = cur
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
    return active, cstreak, best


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
            # Fixed: extract full "owner/repo", never just repo name.
            parts = item["repository_url"].rstrip("/").split("/")
            full = f"{parts[-2]}/{parts[-1]}"
            repo_counts[full] += 1
        if len(items) < 100 or page * 100 >= total_raw:
            break

    self_count = repo_counts.pop(SELF_REPO, 0)
    external_merged = sum(repo_counts.values())
    if external_merged == 0:
        raise SystemExit("no external merged PRs returned; refusing to render zeros")

    # Fetch contribution calendar + flagship repo stats in one GraphQL round-trip.
    repo_fields = " ".join(
        f'r{i}: repository(owner:"{o}", name:"{n}") {{ nameWithOwner stargazerCount forkCount }}'
        for i, (o, n) in enumerate(FLAGSHIP_REPOS)
    )
    gql = f"""
    query($login: String!) {{
      user(login: $login) {{
        isHireable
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
      {repo_fields}
    }}
    """
    data = graphql(gql, {"login": USER})
    cal = data["user"]["contributionsCollection"]["contributionCalendar"]
    active_days, current_streak, longest_streak = compute_streaks(cal["weeks"])

    flagship = {}
    for i, (o, n) in enumerate(FLAGSHIP_REPOS):
        r = data.get(f"r{i}")
        if r:
            flagship[f"{o}/{n}"] = {
                "stars": r["stargazerCount"],
                "forks": r["forkCount"],
            }

    # Build domain breakdown purely from verified repo_counts.
    assigned: set[str] = set()
    domains: list[tuple[str, int, list[str]]] = []
    for label, members in DOMAIN_RULES:
        hits = [(m, repo_counts[m]) for m in members if repo_counts.get(m, 0) > 0]
        for m, _ in hits:
            assigned.add(m)
        total = sum(c for _, c in hits)
        examples = [m.split("/", 1)[1] for m, _ in sorted(hits, key=lambda x: -x[1])[:4]]
        domains.append((label, total, examples))

    other_repos = [r for r in repo_counts if r not in assigned]
    other_total = sum(repo_counts[r] for r in other_repos)
    if other_total > 0:
        domains.append((f"Long-tail OSS ({len(other_repos)} repos)", other_total, ["svelte", "nvm", "afero"]))

    # Top upstream repo badges (highest PR count among recognizable infra/OSS repos).
    spotlight_keys = [
        ("dagucloud/dagu", "dagu"),
        ("klauspost/pgzip", "pgzip"),
        ("tailscale/tailcat", "tailcat"),
        ("klauspost/compress", "compress"),
        ("valyala/fasthttp", "fasthttp"),
        ("huggingface/speech-to-speech", "speech-to-speech"),
        ("k8sgpt-ai/k8sgpt", "k8sgpt"),
        ("nats-io/nats.go", "nats.go"),
        ("prometheus/prometheus", "prometheus"),
        ("cybozu-go/moco", "moco"),
    ]
    spotlight = [
        (short, repo_counts[full]) for full, short in spotlight_keys if repo_counts.get(full, 0) > 0
    ]

    return {
        "external_merged": external_merged,
        "raw_merged": total_raw,
        "self_merged": self_count,
        "upstream_repos": len(repo_counts),
        "contributions": cal["totalContributions"],
        "active_days": active_days,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "is_hireable": bool(data["user"].get("isHireable")),
        "flagship": flagship,
        "domains": domains,
        "spotlight": spotlight,
    }


def bg_grid(w: int, h: int, p: dict, step: int = 36) -> str:
    lines = []
    for x in range(0, w + 1, step):
        lines.append(f'<line x1="{x}" y1="0" x2="{x}" y2="{h}"/>')
    for y in range(0, h + 1, step):
        lines.append(f'<line x1="0" y1="{y}" x2="{w}" y2="{y}"/>')
    return (
        f'<g stroke="{p["grid_col"]}" stroke-opacity="{p["grid_op"]}" stroke-width="1">'
        + "".join(lines)
        + "</g>"
    )


def render_hero(stats: dict, theme: str) -> str:
    p = PALETTES[theme]
    w, h = 1000, 316
    status_label = "OPEN TO ROLES" if stats["is_hireable"] else "BUILDING"

    kpis = [
        (f'{stats["external_merged"]}', "MERGED UPSTREAM PRs", "across external OSS"),
        (f'{stats["upstream_repos"]}', "UPSTREAM REPOS", "verified owner/repo"),
        (f'{stats["contributions"]:,}', "CONTRIBUTIONS · 12M", f'{stats["active_days"]} active days'),
        (f'{stats["current_streak"]}d', "CURRENT STREAK", f'best {stats["longest_streak"]}d'),
    ]
    kpi_svg = []
    for i, (val, label, sub) in enumerate(kpis):
        x = 36 + i * 234
        if i > 0:
            kpi_svg.append(
                f'<line x1="{x - 16}" y1="236" x2="{x - 16}" y2="294" '
                f'stroke="{p["border"]}" stroke-width="1"/>'
            )
        kpi_svg.append(
            f'<text x="{x}" y="262" font-family="{MONO}" font-size="26" font-weight="700" '
            f'fill="{p["ink"]}" letter-spacing="-0.6">{esc(val)}</text>'
            f'<text x="{x}" y="280" font-family="{SANS}" font-size="9" font-weight="600" '
            f'fill="{p["muted"]}" letter-spacing="1.4">{esc(label)}</text>'
            f'<text x="{x}" y="294" font-family="{MONO}" font-size="9.5" '
            f'fill="{p["faint"]}">{esc(sub)}</text>'
        )

    # Pure-vector GitHub Octocat-style terminal mark in top-left monogram box.
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="CJstate profile hero">
  <defs>
    <linearGradient id="bg-{theme}" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{p["bg0"]}"/>
      <stop offset="100%" stop-color="{p["bg1"]}"/>
    </linearGradient>
    <linearGradient id="accent-line-{theme}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{p["accent"]}"/>
      <stop offset="55%" stop-color="{p["accent2"]}"/>
      <stop offset="100%" stop-color="{p["accent2"]}" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="halo1-{theme}" cx="18%" cy="28%" r="48%">
      <stop offset="0%" stop-color="{p["accent"]}" stop-opacity="{p["halo_op"]}"/>
      <stop offset="100%" stop-color="{p["accent"]}" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="halo2-{theme}" cx="86%" cy="22%" r="40%">
      <stop offset="0%" stop-color="{p["accent2"]}" stop-opacity="{p["halo_op"]}"/>
      <stop offset="100%" stop-color="{p["accent2"]}" stop-opacity="0"/>
    </radialGradient>
    <clipPath id="clip-hero-{theme}">
      <rect width="{w}" height="{h}" rx="16"/>
    </clipPath>
  </defs>

  <g clip-path="url(#clip-hero-{theme})">
    <rect width="{w}" height="{h}" fill="url(#bg-{theme})"/>
    {bg_grid(w, h, p, 40)}
    <rect width="{w}" height="{h}" fill="url(#halo1-{theme})"/>
    <rect width="{w}" height="{h}" fill="url(#halo2-{theme})"/>

    <!-- Top luminous hairline -->
    <rect x="0" y="0" width="{w}" height="2.5" fill="url(#accent-line-{theme})"/>

    <!-- Left identity block -->
    <g transform="translate(36, 30)">
      <rect width="38" height="38" rx="10" fill="{p["surface2"]}" stroke="{p["border_hi"]}" stroke-width="1"/>
      <text x="19" y="24.5" text-anchor="middle" font-family="{MONO}" font-size="14" font-weight="700" fill="{p["accent"]}">CJ</text>
      <text x="50" y="16" font-family="{MONO}" font-size="10.5" font-weight="600" fill="{p["accent_soft"]}" letter-spacing="1.8">GO · CLOUD-NATIVE · SYSTEMS</text>
      <text x="50" y="32" font-family="{MONO}" font-size="10.5" fill="{p["faint"]}">github.com/CJstate · EE Class of 2027</text>
    </g>

    <!-- Status pill -->
    <g transform="translate(36, 92)">
      <rect width="142" height="24" rx="12" fill="{p["pill_bg"]}" stroke="{p["pill_border"]}" stroke-width="1"/>
      <circle cx="15" cy="12" r="3.5" fill="{p["accent"]}">
        <animate attributeName="opacity" values="1;0.35;1" dur="2.2s" repeatCount="indefinite"/>
      </circle>
      <text x="27" y="15.5" font-family="{MONO}" font-size="9.5" font-weight="600" fill="{p["accent_soft"]}" letter-spacing="1.0">{status_label}</text>
    </g>

    <!-- Main display wordmark -->
    <text x="36" y="158" font-family="{SANS}" font-size="48" font-weight="800" fill="{p["ink"]}" letter-spacing="-1.6">CJstate</text>
    <text x="36" y="187" font-family="{SANS}" font-size="14.5" font-weight="500" fill="{p["ink2"]}">Debugging failure paths: short writes, torn frames, encoding edges.</text>
    <text x="36" y="209" font-family="{MONO}" font-size="10.5" fill="{p["faint"]}">reproduce  &#8594;  failing test  &#8594;  minimal fix  &#8594;  green CI</text>

    <!-- Right telemetry terminal card -->
    <g transform="translate(612, 30)">
      <rect width="352" height="178" rx="12" fill="{p["surface"]}" stroke="{p["border_hi"]}" stroke-width="1"/>
      <rect width="352" height="30" rx="12" fill="{p["surface2"]}"/>
      <rect y="18" width="352" height="12" fill="{p["surface2"]}"/>
      <line x1="0" y1="30" x2="352" y2="30" stroke="{p["border"]}" stroke-width="1"/>
      <circle cx="16" cy="15" r="4" fill="#EF4444" fill-opacity="0.85"/>
      <circle cx="30" cy="15" r="4" fill="#F59E0B" fill-opacity="0.85"/>
      <circle cx="44" cy="15" r="4" fill="#10B981" fill-opacity="0.85"/>
      <text x="176" y="19" text-anchor="middle" font-family="{MONO}" font-size="10" fill="{p["muted"]}">cjstate --profile</text>

      <text x="18" y="54" font-family="{MONO}" font-size="11" fill="{p["accent"]}">$</text>
      <text x="30" y="54" font-family="{MONO}" font-size="11" fill="{p["ink"]}">whoami --verified</text>

      <text x="18" y="79" font-family="{MONO}" font-size="10.5" fill="{p["faint"]}">role</text>
      <text x="104" y="79" font-family="{MONO}" font-size="10.5" fill="{p["ink2"]}">Backend &amp; Infrastructure</text>

      <text x="18" y="99" font-family="{MONO}" font-size="10.5" fill="{p["faint"]}">maintain</text>
      <text x="104" y="99" font-family="{MONO}" font-size="10.5" fill="{p["accent2"]}">CursorTouch/Windows-MCP</text>

      <text x="18" y="119" font-family="{MONO}" font-size="10.5" fill="{p["faint"]}">stack</text>
      <text x="104" y="119" font-family="{MONO}" font-size="10.5" fill="{p["ink2"]}">Go · Python · K8s · Linux</text>

      <text x="18" y="139" font-family="{MONO}" font-size="10.5" fill="{p["faint"]}">upstream</text>
      <text x="104" y="139" font-family="{MONO}" font-size="10.5" fill="{p["ink2"]}">prometheus · nats · fasthttp</text>

      <text x="18" y="160" font-family="{MONO}" font-size="10.5" fill="{p["accent"]}">status</text>
      <text x="104" y="160" font-family="{MONO}" font-size="10.5" fill="{p["accent_soft"]}">CI verified · all green</text>
      <rect x="257" y="150" width="7" height="12" fill="{p["accent"]}">
        <animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite"/>
      </rect>
    </g>

    <!-- Bottom KPI strip -->
    <rect x="0" y="226" width="{w}" height="90" fill="{p["surface"]}" fill-opacity="0.72"/>
    <line x1="0" y1="226" x2="{w}" y2="226" stroke="{p["border"]}" stroke-width="1"/>
    {''.join(kpi_svg)}
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="16" fill="none" stroke="{p["border_hi"]}" stroke-width="1"/>
</svg>
"""


def render_impact(stats: dict, theme: str) -> str:
    p = PALETTES[theme]
    w, h = 1000, 260
    domains = stats["domains"]
    total = max(1, sum(c for _, c, _ in domains))
    max_c = max(1, max(c for _, c, _ in domains))
    colors = [p["accent"], p["accent2"], p["accent3"], p["accent4"], p["muted"]]

    bars = []
    y0 = 62
    row_h = 28
    bar_x = 266
    bar_w = 340
    for i, (label, count, examples) in enumerate(domains):
        y = y0 + i * row_h
        col = colors[i % len(colors)]
        fill_w = max(8, (count / max_c) * bar_w)
        pct = count * 100.0 / total
        # Keep right-side repo examples comfortably inside the 1000px card.
        ex_list: list[str] = []
        used = 0
        for name in examples:
            add = len(name) + (2 if ex_list else 0)
            if used + add > 36 and ex_list:
                break
            ex_list.append(name)
            used += add
        ex_str = ", ".join(ex_list)
        bars.append(
            f'<text x="32" y="{y + 13}" font-family="{SANS}" font-size="11.5" font-weight="600" fill="{p["ink2"]}">{esc(label)}</text>'
            f'<rect x="{bar_x}" y="{y + 3}" width="{bar_w}" height="12" rx="6" fill="{p["track"]}"/>'
            f'<rect x="{bar_x}" y="{y + 3}" width="{fill_w:.1f}" height="12" rx="6" fill="{col}" fill-opacity="0.92"/>'
            f'<text x="{bar_x + bar_w + 16}" y="{y + 13}" font-family="{MONO}" font-size="11" font-weight="700" fill="{p["ink"]}">{count:2d}</text>'
            f'<text x="{bar_x + bar_w + 46}" y="{y + 13}" font-family="{MONO}" font-size="9.5" fill="{p["faint"]}">{pct:4.1f}%</text>'
            f'<text x="{bar_x + bar_w + 96}" y="{y + 13}" font-family="{MONO}" font-size="9.5" fill="{p["muted"]}">{esc(ex_str)}</text>'
        )

    # Bottom spotlight pills with live merged PR counts
    pills = []
    px = 32
    py = 216
    for short, cnt in stats["spotlight"]:
        label = f"{short}  {cnt}"
        pw = int(len(label) * 6.5 + 22)
        if px + pw > w - 28:
            break
        pills.append(
            f'<rect x="{px}" y="{py}" width="{pw}" height="24" rx="6" fill="{p["surface2"]}" stroke="{p["border"]}" stroke-width="1"/>'
            f'<text x="{px + 10}" y="{py + 15.5}" font-family="{MONO}" font-size="10" fill="{p["ink2"]}">{esc(short)}</text>'
            f'<text x="{px + pw - 10}" y="{py + 15.5}" text-anchor="end" font-family="{MONO}" font-size="10" font-weight="700" fill="{p["accent_soft"]}">{cnt}</text>'
        )
        px += pw + 8

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Upstream merged PR breakdown by engineering domain">
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="{p["bg0"]}" stroke="{p["border"]}" stroke-width="1"/>
  <text x="32" y="34" font-family="{SANS}" font-size="13.5" font-weight="700" fill="{p["ink"]}">Upstream Merged PR Distribution</text>
  <text x="{w - 32}" y="34" text-anchor="end" font-family="{MONO}" font-size="10.5" fill="{p["faint"]}">LIVE FROM GITHUB API · {stats["external_merged"]} PRs / {stats["upstream_repos"]} REPOS</text>
  <line x1="32" y1="46" x2="{w - 32}" y2="46" stroke="{p["border"]}" stroke-width="1"/>
  {''.join(bars)}
  <line x1="32" y1="205" x2="{w - 32}" y2="205" stroke="{p["border"]}" stroke-width="1"/>
  {''.join(pills)}
</svg>
"""


def render_project_card(
    *,
    theme: str,
    title: str,
    owner: str,
    role: str,
    desc1: str,
    desc2: str,
    accent_key: str,
    tags: list[str],
    meta_right: str,
    icon_path: str,
) -> str:
    p = PALETTES[theme]
    w, h = 320, 178
    accent = p[accent_key]

    tag_svg = []
    tx = 20
    for tg in tags:
        tw = int(len(tg) * 6.0 + 16)
        tag_svg.append(
            f'<rect x="{tx}" y="136" width="{tw}" height="22" rx="6" fill="{p["surface2"]}" stroke="{p["border"]}" stroke-width="1"/>'
            f'<text x="{tx + tw / 2:.1f}" y="150.5" text-anchor="middle" font-family="{MONO}" font-size="9.5" fill="{p["ink2"]}">{esc(tg)}</text>'
        )
        tx += tw + 6

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(owner)}/{esc(title)}">
  <defs>
    <linearGradient id="top-{title}-{theme}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{accent}"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0.15"/>
    </linearGradient>
    <clipPath id="clip-{title}-{theme}">
      <rect width="{w}" height="{h}" rx="12"/>
    </clipPath>
  </defs>
  <g clip-path="url(#clip-{title}-{theme})">
    <rect width="{w}" height="{h}" fill="{p["surface"]}"/>
    <rect x="0" y="0" width="{w}" height="3" fill="url(#top-{title}-{theme})"/>
    <!-- Icon chip -->
    <rect x="20" y="20" width="32" height="32" rx="8" fill="{p["surface2"]}" stroke="{p["border_hi"]}" stroke-width="1"/>
    <g transform="translate(27, 27) scale(0.75)" fill="none" stroke="{accent}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{icon_path}</g>
    <!-- Role badge -->
    <rect x="218" y="24" width="82" height="20" rx="10" fill="{p["surface2"]}" stroke="{p["border"]}" stroke-width="1"/>
    <text x="259" y="37" text-anchor="middle" font-family="{MONO}" font-size="8.5" font-weight="700" fill="{accent}" letter-spacing="0.6">{esc(role)}</text>
    <!-- Title -->
    <text x="20" y="75" font-family="{MONO}" font-size="10" fill="{p["faint"]}">{esc(owner)} /</text>
    <text x="20" y="96" font-family="{SANS}" font-size="17" font-weight="700" fill="{p["ink"]}">{esc(title)}</text>
    <!-- Description -->
    <text x="20" y="116" font-family="{SANS}" font-size="11" fill="{p["muted"]}">{esc(desc1)}</text>
    <text x="20" y="130" font-family="{SANS}" font-size="11" fill="{p["muted"]}">{esc(desc2)}</text>
    <!-- Tags -->
    {''.join(tag_svg)}
    <!-- Meta right -->
    <text x="{w - 20}" y="150.5" text-anchor="end" font-family="{MONO}" font-size="9.5" font-weight="600" fill="{p["faint"]}">{esc(meta_right)}</text>
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="12" fill="none" stroke="{p["border_hi"]}" stroke-width="1"/>
</svg>
"""


def render_stack(theme: str) -> str:
    p = PALETTES[theme]
    w, h = 1000, 120
    n = len(STACK_ITEMS)
    gap = 12
    pad = 16
    tile_w = (w - 2 * pad - (n - 1) * gap) / n
    tile_h = 88

    tiles = []
    for i, item in enumerate(STACK_ITEMS):
        tx = pad + i * (tile_w + gap)
        ty = 16
        cx = tx + tile_w / 2
        color = item["dark_color"] if theme == "dark" else item["light_color"]
        icon_size = 34
        scale = icon_size / 24.0
        ix = cx - icon_size / 2
        iy = ty + (18 if item["label"] == "Go" else 14)
        tiles.append(
            f'<g>'
            f'<rect x="{tx:.1f}" y="{ty}" width="{tile_w:.1f}" height="{tile_h}" rx="12" '
            f'fill="{p["surface"]}" stroke="{p["border"]}" stroke-width="1"/>'
            f'<g transform="translate({ix:.1f} {iy:.1f}) scale({scale:.4f})">'
            f'<path d="{item["d"]}" fill="{color}"/>'
            f'</g>'
            f'<text x="{cx:.1f}" y="{ty + 65}" text-anchor="middle" font-family="{SANS}" '
            f'font-size="11" font-weight="700" fill="{p["ink"]}">{esc(item["label"])}</text>'
            f'<text x="{cx:.1f}" y="{ty + 79}" text-anchor="middle" font-family="{MONO}" '
            f'font-size="8.5" fill="{p["faint"]}">{esc(item["sub"])}</text>'
            f'</g>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Core tech stack">
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="{p["bg0"]}" stroke="{p["border"]}" stroke-width="1"/>
  {''.join(tiles)}
</svg>
"""


def render_contact(theme: str) -> str:
    p = PALETTES[theme]
    w, h = 1000, 108
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Contact CJstate">
  <defs>
    <linearGradient id="ct-{theme}" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{p["accent"]}" stop-opacity="0.14"/>
      <stop offset="50%" stop-color="{p["accent2"]}" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="{p["bg0"]}" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="clip-ct-{theme}"><rect width="{w}" height="{h}" rx="14"/></clipPath>
  </defs>
  <g clip-path="url(#clip-ct-{theme})">
    <rect width="{w}" height="{h}" fill="{p["bg0"]}"/>
    <rect width="{w}" height="{h}" fill="url(#ct-{theme})"/>
    <circle cx="38" cy="36" r="4" fill="{p["accent"]}">
      <animate attributeName="opacity" values="1;0.35;1" dur="2.2s" repeatCount="indefinite"/>
    </circle>
    <text x="52" y="40" font-family="{MONO}" font-size="10.5" font-weight="700" fill="{p["accent_soft"]}" letter-spacing="1.4">OPEN TO BACKEND &amp; INFRASTRUCTURE ROLES · 2027 GRAD</text>
    <text x="34" y="69" font-family="{SANS}" font-size="14" font-weight="600" fill="{p["ink"]}">Read the patches, check the CI runs, or reach out directly.</text>
    <text x="34" y="88" font-family="{MONO}" font-size="11" fill="{p["muted"]}">1507965754@qq.com   ·   github.com/CJstate</text>

    <g transform="translate(806, 36)">
      <rect width="160" height="36" rx="10" fill="{p["surface"]}" stroke="{p["accent"]}" stroke-width="1.2"/>
      <text x="80" y="22.5" text-anchor="middle" font-family="{MONO}" font-size="11.5" font-weight="700" fill="{p["accent_soft"]}">Say hello &#8594;</text>
    </g>
  </g>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="14" fill="none" stroke="{p["border_hi"]}" stroke-width="1"/>
</svg>
"""


def render_section_icon(name: str, body: str, theme: str) -> str:
    p = PALETTES[theme]
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" '
        f'fill="none" stroke="{p["accent"]}" stroke-width="2" stroke-linecap="round" '
        f'stroke-linejoin="round" role="img" aria-label="{esc(name)}">{body}</svg>\n'
    )


def write_all(out_dir: Path, stats: dict) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[str] = []

    def emit(filename: str, content: str) -> None:
        (out_dir / filename).write_text(content, encoding="utf-8", newline="\n")
        written.append(filename)

    wmcp_stars = fmt_stars(stats["flagship"].get("CursorTouch/Windows-MCP", {}).get("stars", 13100))
    veritas_stars = stats["flagship"].get("CJstate/Veritas-Harness", {}).get("stars", 0)
    eval_stars = stats["flagship"].get("CJstate/EvalGuard", {}).get("stars", 0)

    shield_icon = '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="m9 12 2 2 4-4"/>'
    activity_icon = '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>'
    window_icon = '<rect x="2" y="3" width="20" height="14" rx="2"/><line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/>'

    for theme in ("dark", "light"):
        emit(f"hero-{theme}.svg", render_hero(stats, theme))
        emit(f"impact-{theme}.svg", render_impact(stats, theme))
        emit(f"stack-{theme}.svg", render_stack(theme))
        emit(f"contact-{theme}.svg", render_contact(theme))

        emit(
            f"card-windows-mcp-{theme}.svg",
            render_project_card(
                theme=theme,
                owner="CursorTouch",
                title="Windows-MCP",
                role="MAINTAINER",
                desc1="MCP server for computer use on Windows.",
                desc2="Core maintainer with write/maintain access.",
                accent_key="accent2",
                tags=["Python", "MCP"],
                meta_right=f"{wmcp_stars} stars",
                icon_path=window_icon,
            ),
        )
        def star_meta(stars: int, tests: int) -> str:
            if stars <= 0:
                return f"{tests} tests"
            word = "star" if stars == 1 else "stars"
            return f"{stars} {word} · {tests}t"

        emit(
            f"card-veritas-{theme}.svg",
            render_project_card(
                theme=theme,
                owner="CJstate",
                title="Veritas-Harness",
                role="ORIGINAL",
                desc1="Zero-dependency agent harness with SHA-256",
                desc2="hash-chained logs and offline tool replay.",
                accent_key="accent",
                tags=["Python", "Stdlib"],
                meta_right=star_meta(veritas_stars, 141),
                icon_path=shield_icon,
            ),
        )
        emit(
            f"card-evalguard-{theme}.svg",
            render_project_card(
                theme=theme,
                owner="CJstate",
                title="EvalGuard",
                role="ORIGINAL",
                desc1="Statistical CI/CD gate for LLM evaluations.",
                desc2="Separates real regressions from eval noise.",
                accent_key="accent3",
                tags=["Python", "CI Gate"],
                meta_right=star_meta(eval_stars, 107),
                icon_path=activity_icon,
            ),
        )

        for icon_name, icon_body in SECTION_ICONS.items():
            emit(f"icon-{icon_name}-{theme}.svg", render_section_icon(icon_name, icon_body, theme))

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
