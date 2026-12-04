import base64
import html
import json
import os
import urllib.request
from datetime import datetime, timezone

USERNAME = os.environ.get("GITHUB_USERNAME", "alessio-nizzi02")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ASSETS_DIR = "assets"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    avatarUrl(size: 200)
    bio
    followers {
      totalCount
    }
    repositories(
      first: 100
      ownerAffiliations: OWNER
      isFork: false
      orderBy: { field: UPDATED_AT, direction: DESC }
    ) {
      totalCount
      nodes {
        name
        description
        stargazerCount
        updatedAt
        primaryLanguage {
          name
        }
        languages(first: 10, orderBy: { field: SIZE, direction: DESC }) {
          edges {
            size
            node {
              name
            }
          }
        }
      }
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            contributionLevel
            weekday
          }
        }
      }
    }
  }
}
"""


def fetch_github_data() -> dict:
    if not TOKEN:
        raise RuntimeError("GITHUB_TOKEN non impostato.")

    payload = json.dumps({
        "query": GRAPHQL_QUERY,
        "variables": {"login": USERNAME},
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "profile-svg-updater",
        },
        method="POST",
    )

    with urllib.request.urlopen(req, timeout=30) as resp:
        result = json.loads(resp.read().decode("utf-8"))

    if "errors" in result:
        raise RuntimeError(f"Errore API GraphQL: {result['errors']}")

    return result["data"]["user"]


def fetch_avatar_base64(avatar_url: str) -> str:
    req = urllib.request.Request(
        avatar_url,
        headers={"User-Agent": "profile-svg-updater"},
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw_type = resp.headers.get("Content-Type", "image/png").split(";")[0].strip()
        content_type = raw_type if raw_type.startswith("image/") else "image/png"
        encoded = base64.b64encode(resp.read()).decode("ascii")
    return f"data:{content_type};base64,{encoded}"


def format_relative_date(iso_str: str) -> str:
    updated = datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
    days = (datetime.now(timezone.utc) - updated).days
    if days <= 0:
        return "updated today"
    if days == 1:
        return "updated 1d ago"
    if days < 30:
        return f"updated {days}d ago"
    months = days // 30
    return f"updated {months}mo ago"


def truncate(text: str, max_len: int = 48) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 3].rstrip() + "..."


def generate_header_svg(avatar_data_uri: str, bio: str) -> str:
    safe_bio = html.escape(truncate(bio, 62))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 205" width="100%">
  <defs>
    <radialGradient id="bgGlow" cx="22%" cy="50%" r="75%">
      <stop offset="0%" stop-color="#113316" />
      <stop offset="55%" stop-color="#08140a" />
      <stop offset="100%" stop-color="#050a06" />
    </radialGradient>
    <linearGradient id="borderGlow" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#2e7d38" />
      <stop offset="50%" stop-color="#173d1c" />
      <stop offset="100%" stop-color="#25632d" />
    </linearGradient>
    <filter id="neon" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="3" result="blur" />
      <feMerge>
        <feMergeNode in="blur" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
    <clipPath id="avatarClip">
      <circle cx="102" cy="90" r="42" />
    </clipPath>
  </defs>

  <style>
    .mono {{ font-family: 'SF Mono', 'Fira Code', 'JetBrains Mono', Consolas, monospace; }}
    .sans {{ font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }}
    @keyframes pulseRadar {{
      0%, 100% {{ opacity: 0.25; transform: scale(0.96); }}
      50% {{ opacity: 0.7; transform: scale(1.04); }}
    }}
    .radar {{ transform-origin: 685px 102px; animation: pulseRadar 4s ease-in-out infinite; }}
  </style>

  <!-- Card principale -->
  <rect x="4" y="4" width="832" height="197" rx="16" fill="url(#bgGlow)" stroke="url(#borderGlow)" stroke-width="1.5" />

  <!-- Radar decorativo a destra -->
  <g class="radar">
    <circle cx="685" cy="102" r="54" fill="none" stroke="#1b4721" stroke-width="1" />
    <circle cx="685" cy="102" r="30" fill="none" stroke="#1b4721" stroke-width="1" stroke-dasharray="3 3" />
    <circle cx="685" cy="102" r="3" fill="#4ade80" filter="url(#neon)" />
  </g>

  <!-- Avatar GitHub -->
  <circle cx="102" cy="90" r="45" fill="none" stroke="#4ade80" stroke-width="2" filter="url(#neon)" />
  <g clip-path="url(#avatarClip)">
    <circle cx="102" cy="90" r="42" fill="#0b1f0e" />
    <image
      href="{avatar_data_uri}"
      x="60"
      y="48"
      width="84"
      height="84"
      preserveAspectRatio="xMidYMid slice"
    />
  </g>

  <!-- Testi profilo -->
  <text x="168" y="66" class="mono" font-size="13" fill="#689f73">@{html.escape(USERNAME)}</text>
  <text x="168" y="104" class="sans" font-size="35" font-weight="800" fill="#4ade80" filter="url(#neon)">{html.escape(USERNAME)}</text>
  <text x="168" y="130" class="mono" font-size="13" fill="#86b890">{safe_bio}</text>

  <!-- Pill Badge -->
  <g class="mono" font-size="11.5" fill="#7ec98e" text-anchor="middle">
    <rect x="58" y="152" width="108" height="26" rx="13" fill="#0b1f0e" stroke="#225729" stroke-width="1" />
    <text x="112" y="169">Open Source</text>

    <rect x="176" y="152" width="92" height="26" rx="13" fill="#0b1f0e" stroke="#225729" stroke-width="1" />
    <text x="222" y="169">Projects</text>

    <rect x="278" y="152" width="92" height="26" rx="13" fill="#0b1f0e" stroke="#225729" stroke-width="1" />
    <text x="324" y="169">Systems</text>
  </g>
</svg>
"""


def build_matrix_columns() -> str:
    columns = [
        (44, "col-med", "d2", "101100101101"),
        (68, "col-fast", "d4", "010011010110"),
        (93, "col-slow", "d1", "110101100101"),
        (117, "col-xslow", "d5", "001011011010"),
        (142, "col-fast", "d3", "100110101100"),
        (166, "col-med", "d6", "011001010011"),
        (191, "col-xslow", "d2", "110010110101"),
        (215, "col-fast", "d1", "010110011010"),
        (240, "col-slow", "d5", "101001101101"),
        (264, "col-med", "d4", "001101010110"),
        (289, "col-fast", "d6", "110110100101"),
        (313, "col-slow", "d3", "011010011010"),
    ]

    blocks = []
    for cx, speed_cls, delay_cls, bits in columns:
        tspans = "".join(f'<tspan x="{cx}" dy="18">{b}</tspan>' for b in bits[1:])
        col_a = f'<text x="{cx}" y="95">{bits[0]}{tspans}</text>'
        col_b = f'<text x="{cx}" y="-185">{bits[0]}{tspans}</text>'
        blocks.append(f'    <g class="{speed_cls} {delay_cls}">\n      {col_a}\n      {col_b}\n    </g>')
    return "\n".join(blocks)


def generate_terminal_svg(stats: dict) -> str:
    matrix_columns_svg = build_matrix_columns()
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 385" width="100%">
  <defs>
    <radialGradient id="termBg" cx="50%" cy="50%" r="70%">
      <stop offset="0%" stop-color="#0b1f0e" />
      <stop offset="100%" stop-color="#050a06" />
    </radialGradient>
    <linearGradient id="laserGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#4ade80" stop-opacity="0" />
      <stop offset="50%" stop-color="#6ee7b7" stop-opacity="0.28" />
      <stop offset="100%" stop-color="#4ade80" stop-opacity="0" />
    </linearGradient>
    <linearGradient id="streakGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#4ade80" stop-opacity="0.05" />
      <stop offset="65%" stop-color="#4ade80" stop-opacity="0.55" />
      <stop offset="92%" stop-color="#4ade80" stop-opacity="0.95" />
      <stop offset="100%" stop-color="#dcfce7" stop-opacity="1" />
    </linearGradient>
    <filter id="glow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="2.5" result="blur" />
      <feMerge>
        <feMergeNode in="blur" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
    <clipPath id="matrixClip">
      <rect x="24" y="80" width="310" height="256" rx="6" />
    </clipPath>
  </defs>

  <style>
    .mono {{ font-family: 'SF Mono', 'Fira Code', 'JetBrains Mono', Consolas, monospace; }}
    @keyframes scan {{
      0%, 100% {{ transform: translateY(0px); }}
      50% {{ transform: translateY(285px); }}
    }}
    @keyframes pulseDot {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.3; }}
    }}
    @keyframes matrixFall {{
      0% {{ transform: translateY(0px); }}
      100% {{ transform: translateY(280px); }}
    }}
    .scanline {{ animation: scan 4.5s ease-in-out infinite; }}
    .live-dot {{ animation: pulseDot 1.6s ease-in-out infinite; }}
    .col-fast {{ animation: matrixFall 3.0s linear infinite; }}
    .col-med {{ animation: matrixFall 4.1s linear infinite; }}
    .col-slow {{ animation: matrixFall 5.3s linear infinite; }}
    .col-xslow {{ animation: matrixFall 6.5s linear infinite; }}
    .d1 {{ animation-delay: -0.7s; }}
    .d2 {{ animation-delay: -1.5s; }}
    .d3 {{ animation-delay: -2.3s; }}
    .d4 {{ animation-delay: -3.1s; }}
    .d5 {{ animation-delay: -3.9s; }}
    .d6 {{ animation-delay: -4.7s; }}
  </style>

  <rect x="4" y="4" width="832" height="377" rx="14" fill="url(#termBg)" stroke="#1e5225" stroke-width="1.5" />

  <circle cx="24" cy="22" r="4.5" fill="#ff5f56" />
  <circle cx="40" cy="22" r="4.5" fill="#ffbd2e" />
  <circle cx="56" cy="22" r="4.5" fill="#27c93f" />
  <text x="420" y="26" class="mono" font-size="11.5" fill="#689f73" text-anchor="middle">{html.escape(USERNAME)}@github ~ $ ./profile.scan --live</text>
  <circle cx="772" cy="22" r="3.5" fill="#4ade80" class="live-dot" />
  <text x="812" y="26" class="mono" font-size="11" fill="#4ade80" text-anchor="end">LIVE</text>
  <line x1="4" y1="38" x2="836" y2="38" stroke="#163b1b" stroke-width="1" />

  <!-- Pannello sinistro: AVATAR.MAP (Pioggia Matrix) -->
  <rect x="18" y="50" width="322" height="317" rx="10" fill="#040805" stroke="#163b1b" stroke-width="1" />
  <text x="32" y="70" class="mono" font-size="10" fill="#4b7a54" letter-spacing="1">AVATAR.MAP</text>
  <text x="326" y="70" class="mono" font-size="9.5" fill="#4ade80" text-anchor="end">STREAM // 01</text>

  <g clip-path="url(#matrixClip)" class="mono" font-size="13" font-weight="700" fill="url(#streakGrad)" text-anchor="middle">
{matrix_columns_svg}
  </g>

  <text x="32" y="354" class="mono" font-size="9.5" fill="#2e7d38">0xFF // BIN</text>
  <text x="326" y="354" class="mono" font-size="9.5" fill="#4ade80" text-anchor="end">SYNC OK</text>

  <!-- Pannello destro: SYSTEM.INFO -->
  <rect x="352" y="50" width="470" height="317" rx="10" fill="#040805" stroke="#163b1b" stroke-width="1" />
  <text x="368" y="70" class="mono" font-size="10" fill="#4b7a54" letter-spacing="1">SYSTEM.INFO</text>

  <g class="mono" font-size="11.5">
    <text x="368" y="96" fill="#689f73">Subject</text>
    <line x1="468" y1="92" x2="545" y2="92" stroke="#1b4721" stroke-dasharray="1.5 3.5" />
    <text x="555" y="96" fill="#7ee898">{html.escape(USERNAME)}</text>

    <text x="368" y="121" fill="#689f73">Handle</text>
    <line x1="468" y1="117" x2="545" y2="117" stroke="#1b4721" stroke-dasharray="1.5 3.5" />
    <text x="555" y="121" fill="#7ee898">@{html.escape(USERNAME)}</text>

    <text x="368" y="146" fill="#689f73">Role</text>
    <line x1="468" y1="142" x2="545" y2="142" stroke="#1b4721" stroke-dasharray="1.5 3.5" />
    <text x="555" y="146" fill="#7ee898">Software developer building in public</text>

    <text x="368" y="171" fill="#689f73">Status</text>
    <line x1="468" y1="167" x2="545" y2="167" stroke="#1b4721" stroke-dasharray="1.5 3.5" />
    <text x="555" y="171" fill="#7ee898">Building | Learning | Shipping</text>

    <text x="368" y="196" fill="#689f73">Languages</text>
    <line x1="468" y1="192" x2="545" y2="192" stroke="#1b4721" stroke-dasharray="1.5 3.5" />
    <text x="555" y="196" fill="#7ee898">Public repositories</text>

    <text x="368" y="221" fill="#689f73">Repositories</text>
    <line x1="468" y1="217" x2="545" y2="217" stroke="#1b4721" stroke-dasharray="1.5 3.5" />
    <text x="555" y="221" fill="#7ee898">{stats['repos']}</text>

    <text x="368" y="246" fill="#689f73">Contributions</text>
    <line x1="468" y1="242" x2="545" y2="242" stroke="#1b4721" stroke-dasharray="1.5 3.5" />
    <text x="555" y="246" fill="#7ee898">{stats['contributions']}</text>

    <text x="368" y="271" fill="#689f73">Stars</text>
    <line x1="468" y1="267" x2="545" y2="267" stroke="#1b4721" stroke-dasharray="1.5 3.5" />
    <text x="555" y="271" fill="#7ee898">{stats['stars']}</text>

    <text x="368" y="296" fill="#689f73">Followers</text>
    <line x1="468" y1="292" x2="545" y2="292" stroke="#1b4721" stroke-dasharray="1.5 3.5" />
    <text x="555" y="296" fill="#7ee898">{stats['followers']}</text>

    <text x="368" y="321" fill="#689f73">Active Days</text>
    <line x1="468" y1="317" x2="545" y2="317" stroke="#1b4721" stroke-dasharray="1.5 3.5" />
    <text x="555" y="321" fill="#7ee898">{stats['active_days']}</text>

    <text x="368" y="346" fill="#689f73">Contact</text>
    <line x1="468" y1="342" x2="545" y2="342" stroke="#1b4721" stroke-dasharray="1.5 3.5" />
    <text x="555" y="346" fill="#7ee898">github.com/{html.escape(USERNAME)}</text>
  </g>

  <g class="scanline">
    <rect x="18" y="52" width="804" height="28" fill="url(#laserGrad)" />
    <line x1="18" y1="66" x2="822" y2="66" stroke="#86efac" stroke-width="1.2" stroke-opacity="0.75" filter="url(#glow)" />
  </g>
</svg>
"""


def generate_projects_svg(repos: list, total_repos: int) -> str:
    non_profile = [r for r in repos if r["name"].lower() != USERNAME.lower()]
    selected = (non_profile + [r for r in repos if r["name"].lower() == USERNAME.lower()])[:2]
    count_label = f"{total_repos} project" if total_repos == 1 else f"{total_repos} projects"

    cards_svg = []
    for idx, repo in enumerate(selected):
        x_card = 24 if idx == 0 else 428
        w_card = 792 if len(selected) == 1 else 388
        x_arrow = x_card + w_card - 18
        name = html.escape(truncate(repo["name"], 24))
        desc = html.escape(truncate(repo["description"] or "Building with code on GitHub.", 46))
        stars = repo["stargazerCount"]
        lang = (repo.get("primaryLanguage") or {}).get("name")
        meta = f"★ {stars}   {format_relative_date(repo['updatedAt'])}"
        if lang:
            meta += f" · {html.escape(lang)}"
        cursor = ' <tspan class="cursor">_</tspan>' if idx == 0 else ""

        cards_svg.append(f"""
  <rect x="{x_card}" y="62" width="{w_card}" height="142" rx="10" fill="#060e07" stroke="#1d4d23" stroke-width="1" />
  <circle cx="{x_card + 18}" cy="83" r="3.5" fill="#4ade80" />
  <text x="{x_card + 29}" y="87" class="mono" font-size="11" fill="#689f73">{html.escape(USERNAME)}</text>
  <text x="{x_arrow}" y="87" class="mono" font-size="12" fill="#4b7a54" text-anchor="end">↗</text>

  <text x="{x_card + 14}" y="122" class="mono" font-size="17" font-weight="700" fill="#52e57b">{name}{cursor}</text>
  <text x="{x_card + 14}" y="145" class="mono" font-size="11.5" fill="#689f73">{desc}</text>
  <text x="{x_card + 14}" y="186" class="mono" font-size="11" fill="#4b7a54">{meta}</text>""")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 225" width="100%">
  <defs>
    <radialGradient id="projBg" cx="65%" cy="85%" r="80%">
      <stop offset="0%" stop-color="#143618" />
      <stop offset="60%" stop-color="#071208" />
      <stop offset="100%" stop-color="#050a06" />
    </radialGradient>
  </defs>

  <style>
    .mono {{ font-family: 'SF Mono', 'Fira Code', 'JetBrains Mono', Consolas, monospace; }}
    @keyframes blink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    .cursor {{ animation: blink 1s infinite; }}
  </style>

  <rect x="4" y="4" width="832" height="217" rx="16" fill="url(#projBg)" stroke="#1e5225" stroke-width="1.5" />

  <text x="26" y="31" class="mono" font-size="12" font-weight="700" fill="#4ade80" letter-spacing="1.2">PROJECTS.LIST</text>
  <text x="165" y="31" class="mono" font-size="11.5" fill="#4b7a54">./projects.sh --all</text>
  <text x="812" y="31" class="mono" font-size="11.5" fill="#689f73" text-anchor="end">{count_label}</text>
  <line x1="24" y1="45" x2="816" y2="45" stroke="#163b1b" stroke-width="1" />
  {''.join(cards_svg)}
</svg>
"""


def generate_stack_svg(repos: list) -> str:
    lang_bytes = {}
    for repo in repos:
        for edge in repo.get("languages", {}).get("edges", []):
            name = edge["node"]["name"]
            lang_bytes[name] = lang_bytes.get(name, 0) + edge["size"]

    top_langs = sorted(lang_bytes.items(), key=lambda x: x[1], reverse=True)[:4]
    total_bytes = sum(size for _, size in top_langs) or 1

    if not top_langs:
        top_langs = [("Markdown", 1)]
        total_bytes = 1

    rows_svg = []
    for idx, (lang, size) in enumerate(top_langs):
        y_base = 100 + idx * 27
        pct = max(1, round((size / total_bytes) * 100))
        bar_width = max(8, round(538 * (pct / 100)))
        rows_svg.append(f"""
  <circle cx="43" cy="{y_base}" r="3.5" fill="#4ade80" />
  <text x="56" y="{y_base + 4}" class="mono" font-size="12" font-weight="700" fill="#a7f3bc">{html.escape(truncate(lang, 16))}</text>
  <text x="242" y="{y_base + 4}" class="mono" font-size="12" font-weight="700" fill="#4ade80" text-anchor="end">{pct}%</text>
  <rect x="258" y="{y_base - 4}" width="538" height="7" rx="3.5" fill="#112414" />
  <rect x="258" y="{y_base - 4}" width="{bar_width}" height="7" rx="3.5" fill="url(#barFill)" filter="url(#barGlow)" />""")

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 230" width="100%">
  <defs>
    <radialGradient id="stackBg" cx="25%" cy="50%" r="80%">
      <stop offset="0%" stop-color="#113316" />
      <stop offset="100%" stop-color="#050a06" />
    </radialGradient>
    <linearGradient id="barFill" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#22c55e" />
      <stop offset="100%" stop-color="#86efac" />
    </linearGradient>
    <filter id="barGlow" x="-10%" y="-40%" width="120%" height="180%">
      <feGaussianBlur stdDeviation="2" result="blur" />
      <feMerge>
        <feMergeNode in="blur" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>
  </defs>

  <style>
    .mono {{ font-family: 'SF Mono', 'Fira Code', 'JetBrains Mono', Consolas, monospace; }}
    .sans {{ font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }}
    @keyframes blink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0; }}
    }}
    .cursor {{ animation: blink 1s infinite; }}
  </style>

  <rect x="4" y="4" width="832" height="222" rx="16" fill="url(#stackBg)" stroke="#1e5225" stroke-width="1.5" />
  <rect x="18" y="18" width="804" height="194" rx="12" fill="#050c06" fill-opacity="0.65" stroke="#163b1b" stroke-width="1" />

  <text x="38" y="54" class="sans" font-size="24" font-weight="800" fill="#4ade80">Language Stack</text>
  <text x="38" y="74" class="mono" font-size="11.5" fill="#689f73">Repository-weighted technologies</text>
  <text x="796" y="54" class="mono" font-size="12" fill="#4ade80" text-anchor="end">&gt; stack.scan <tspan class="cursor">_</tspan></text>
  {''.join(rows_svg)}
</svg>
"""


def generate_activity_svg(calendar: dict) -> str:
    level_colors = {
        "NONE": "#102113",
        "FIRST_QUARTILE": "#184720",
        "SECOND_QUARTILE": "#237532",
        "THIRD_QUARTILE": "#32b34a",
        "FOURTH_QUARTILE": "#52e57b",
    }

    weeks = calendar["weeks"][-52:]
    cells = []
    for col_idx, week in enumerate(weeks):
        x = round(col_idx * 14.7, 1)
        for day in week["contributionDays"]:
            y = day["weekday"] * 13
            color = level_colors.get(day["contributionLevel"], "#102113")
            cells.append(f'<rect x="{x}" y="{y}" width="10.5" height="10.5" rx="2" fill="{color}" />')

    total = calendar["totalContributions"]
    label = "1 contribution in the last year" if total == 1 else f"{total} contributions in the last year"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 215" width="100%">
  <defs>
    <radialGradient id="actBg" cx="55%" cy="90%" r="80%">
      <stop offset="0%" stop-color="#143618" />
      <stop offset="100%" stop-color="#050a06" />
    </radialGradient>
  </defs>

  <style>
    .mono {{ font-family: 'SF Mono', 'Fira Code', 'JetBrains Mono', Consolas, monospace; }}
    .sans {{ font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }}
  </style>

  <rect x="4" y="4" width="832" height="207" rx="16" fill="url(#actBg)" stroke="#1e5225" stroke-width="1.5" />
  <rect x="18" y="18" width="804" height="179" rx="12" fill="#050c06" fill-opacity="0.65" stroke="#163b1b" stroke-width="1" />

  <text x="38" y="54" class="sans" font-size="24" font-weight="800" fill="#4ade80">Contribution Activity</text>
  <text x="38" y="74" class="mono" font-size="11.5" fill="#689f73">{label}</text>

  <g class="mono" font-size="10.5" fill="#689f73">
    <text x="692" y="53" text-anchor="end">Less</text>
    <rect x="700" y="44" width="10" height="10" rx="2" fill="#102113" />
    <rect x="714" y="44" width="10" height="10" rx="2" fill="#184720" />
    <rect x="728" y="44" width="10" height="10" rx="2" fill="#237532" />
    <rect x="742" y="44" width="10" height="10" rx="2" fill="#32b34a" />
    <rect x="756" y="44" width="10" height="10" rx="2" fill="#52e57b" />
    <text x="774" y="53">More</text>
  </g>

  <g transform="translate(38, 92)">
    {''.join(cells)}
  </g>
</svg>
"""


def main():
    os.makedirs(ASSETS_DIR, exist_ok=True)
    user = fetch_github_data()

    avatar_data_uri = fetch_avatar_base64(user["avatarUrl"])
    bio = (user.get("bio") or "").strip() or "Building with code on GitHub."

    repos_data = user["repositories"]
    repo_nodes = repos_data["nodes"]
    calendar = user["contributionsCollection"]["contributionCalendar"]

    active_days = sum(
        1
        for week in calendar["weeks"]
        for day in week["contributionDays"]
        if day["contributionCount"] > 0
    )

    stats = {
        "repos": repos_data["totalCount"],
        "contributions": calendar["totalContributions"],
        "stars": sum(r["stargazerCount"] for r in repo_nodes),
        "followers": user["followers"]["totalCount"],
        "active_days": active_days,
    }

    outputs = {
        "header.svg": generate_header_svg(avatar_data_uri, bio),
        "terminal.svg": generate_terminal_svg(stats),
        "projects.svg": generate_projects_svg(repo_nodes, repos_data["totalCount"]),
        "stack.svg": generate_stack_svg(repo_nodes),
        "activity.svg": generate_activity_svg(calendar),
    }

    for filename, content in outputs.items():
        path = os.path.join(ASSETS_DIR, filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"Aggiornato: {path}")


if __name__ == "__main__":
    main()
