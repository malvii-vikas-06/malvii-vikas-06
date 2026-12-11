import os
import json
import urllib.request
import urllib.error
from pathlib import Path
from collections import Counter
from html import escape
from datetime import datetime, timezone

USERNAME = os.getenv("GITHUB_USERNAME", "malvii-vikas-06")
TOKEN = os.getenv("GITHUB_TOKEN", "")

ASSETS = Path("assets")
ASSETS.mkdir(parents=True, exist_ok=True)


def request(url, payload=None):
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": USERNAME
    }

    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"

    data = None

    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"

    req = urllib.request.Request(
        url, data=data, headers=headers
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            return json.load(response)

    except urllib.error.HTTPError as error:
        print(f"GitHub request failed: HTTP {error.code}")
        raise


def text(x, y, value, color="#C9D1D9", size=16):
    return (
        f'<text x="{x}" y="{y}" '
        f'fill="{color}" font-size="{size}">'
        f'{escape(str(value))}</text>'
    )


def save_svg(filename, title, content, height):
    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg"
         width="800" height="{height}"
         viewBox="0 0 800 {height}">

        <defs>
            <linearGradient id="background"
                            x1="0%" y1="0%"
                            x2="100%" y2="100%">
                <stop offset="0%" stop-color="#0D1117"/>
                <stop offset="100%" stop-color="#102436"/>
            </linearGradient>
        </defs>

        <rect x="1" y="1" width="798"
              height="{height - 2}" rx="15"
              fill="url(#background)"
              stroke="#30363D"/>

        <g font-family="Arial, sans-serif">

            <text x="25" y="35"
                  font-size="23"
                  font-weight="bold"
                  fill="#22D3EE">
                {escape(title)}
            </text>

            <line x1="25" y1="48"
                  x2="775" y2="48"
                  stroke="#24516D"/>

            {content}

        </g>
    </svg>
    """

    (ASSETS / filename).write_text(
        svg, encoding="utf-8"
    )

    print(f"Generated: {filename}")


# Fetch GitHub repositories

print("Fetching public repositories...")

repos = []
page = 1

while True:
    batch = request(
        f"https://api.github.com/users/{USERNAME}"
        f"/repos?per_page=100&page={page}"
    )

    repos.extend(batch)

    if len(batch) < 100:
        break

    page += 1

owned = [repo for repo in repos if not repo["fork"]]

profile = request(
    f"https://api.github.com/users/{USERNAME}"
)

stars = sum(repo["stargazers_count"] for repo in owned)
forks = sum(repo["forks_count"] for repo in owned)


# GitHub statistics

stats = [
    ("Public Repositories", len(repos)),
    ("Original Projects", len(owned)),
    ("Total Stars", stars),
    ("Repository Forks", forks),
    ("Followers", profile["followers"]),
    ("Following", profile["following"])
]

content = ""

for i, (label, value) in enumerate(stats):
    y = 85 + i * 35

    content += (
        f'<circle cx="35" cy="{y - 5}" '
        f'r="5" fill="#22D3EE"/>'
    )

    content += text(55, y, label)
    content += text(680, y, value, "#22D3EE", 20)

save_svg(
    "github-stats.svg",
    "Vikas's GitHub Statistics",
    content,
    290
)


# Programming language statistics

print("Fetching programming languages...")

languages = Counter()

for repo in owned:
    try:
        result = request(repo["languages_url"])
        languages.update(result)

    except Exception as error:
        print(f"Skipped {repo['name']}: {error}")

colors = {
    "Java": "#B07219",
    "Python": "#3572A5",
    "JavaScript": "#F1E05A",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "TypeScript": "#3178C6",
    "C++": "#F34B7D",
    "PHP": "#4F5D95",
    "C": "#555555",
    "C#": "#178600",
    "Shell": "#89E051"
}

top = languages.most_common(8)
total = sum(languages.values())

content = ""
position = 25

if total > 0:

    for language, count in top:
        width = 750 * count / total
        color = colors.get(language, "#22D3EE")

        content += (
            f'<rect x="{position}" y="65" '
            f'width="{width}" height="20" '
            f'fill="{color}"/>'
        )

        position += width

    remaining = total - sum(count for _, count in top)

    if remaining > 0:
        width = 750 * remaining / total

        content += (
            f'<rect x="{position}" y="65" '
            f'width="{width}" height="20" '
            f'fill="#6E7681"/>'
        )

    for i, (language, count) in enumerate(top):

        x = 30 + (i % 2) * 390
        y = 125 + (i // 2) * 30

        percentage = count / total * 100
        color = colors.get(language, "#22D3EE")

        content += (
            f'<circle cx="{x}" cy="{y - 5}" '
            f'r="6" fill="{color}"/>'
        )

        content += text(
            x + 15,
            y,
            f"{language}: {percentage:.1f}%"
        )

    if remaining > 0:
        content += text(
            30, 250,
            f"Other languages: {remaining / total * 100:.1f}%"
        )

else:
    content += text(
        30, 100,
        "No language data available"
    )

save_svg(
    "languages.svg",
    "Most Used Programming Languages",
    content,
    280
)


# GitHub contribution activity

print("Fetching contribution activity...")

query = """
query($login: String!) {
    user(login: $login) {
        contributionsCollection {
            contributionCalendar {
                totalContributions
                weeks {
                    contributionDays {
                        date
                        contributionCount
                    }
                }
            }
        }
    }
}
"""

calendar = None
days = []
total_contributions = None

try:

    result = request(
        "https://api.github.com/graphql",
        {
            "query": query,
            "variables": {"login": USERNAME}
        }
    )

    if result.get("errors"):
        raise RuntimeError(result["errors"])

    calendar = result["data"]["user"][
        "contributionsCollection"
    ]["contributionCalendar"]

    total_contributions = calendar["totalContributions"]

    for week in calendar["weeks"]:
        days.extend(week["contributionDays"])

    today = datetime.now(timezone.utc).date().isoformat()

    days = [
        day for day in days
        if day["date"] <= today
    ][-30:]

except Exception as error:
    print(f"Contribution data unavailable: {error}")


# Generate activity graph

content = ""

if days:

    counts = [
        day["contributionCount"]
        for day in days
    ]

    maximum = max(counts + [1])

    for i in range(5):

        y = 75 + i * 35

        content += (
            f'<line x1="30" y1="{y}" '
            f'x2="770" y2="{y}" '
            f'stroke="#30363D" '
            f'stroke-dasharray="4 4"/>'
        )

    points = []

    for i, count in enumerate(counts):

        x = 30 + i * 740 / max(len(counts) - 1, 1)
        y = 215 - count / maximum * 140

        points.append(f"{x},{y}")

    point_string = " ".join(points)

    content += (
        f'<polygon points="30,215 {point_string} 770,215" '
        f'fill="#22D3EE" opacity="0.12"/>'
    )

    content += (
        f'<polyline points="{point_string}" '
        f'fill="none" stroke="#22D3EE" '
        f'stroke-width="3"/>'
    )

    for point in points:

        x, y = point.split(",")

        content += (
            f'<circle cx="{x}" cy="{y}" '
            f'r="3" fill="#67E8F9"/>'
        )

    content += text(
        30, 250,
        f"Last 30 days: {sum(counts)} contributions",
        "#22D3EE"
    )

    content += text(
        30, 275,
        f"{days[0]['date']} to {days[-1]['date']}",
        "#8B949E",
        13
    )

else:

    content += text(
        30, 120,
        "Contribution data is currently unavailable."
    )

    content += text(
        30, 155,
        "The other analytics cards remain available.",
        "#8B949E"
    )

save_svg(
    "activity-graph.svg",
    "Contribution Activity - Last 30 Days",
    content,
    300
)


# Custom development achievements

contribution_label = (
    f"{total_contributions} contributions this year"
    if total_contributions is not None
    else "Contribution data unavailable"
)

milestones = [
    ("Project Builder", f"{len(owned)} original repos"),
    ("Contributor", contribution_label),
    ("Code Explorer", f"{len(languages)} languages")
]

content = ""

for i, (title, description) in enumerate(milestones):

    x = 20 + i * 260

    content += (
        f'<rect x="{x}" y="65" '
        f'width="240" height="135" '
        f'rx="12" fill="#101E2D" '
        f'stroke="#0891B2"/>'
    )

    content += (
        f'<circle cx="{x + 120}" cy="95" '
        f'r="16" fill="#0891B2"/>'
    )

    content += (
        f'<path d="M{x + 112} 95 '
        f'L{x + 118} 101 L{x + 129} 89" '
        f'fill="none" stroke="white" '
        f'stroke-width="3"/>'
    )

    content += text(
        x + 15, 145,
        title, "#22D3EE", 19
    )

    content += text(
        x + 15, 175,
        description, "#C9D1D9", 13
    )

save_svg(
    "achievements.svg",
    "Development Milestones",
    content,
    225
)

print("All four GitHub analytics graphics generated.")
