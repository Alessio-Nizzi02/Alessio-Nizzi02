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
  <text x="168" y="104" class="sans" font-size="35" font-
