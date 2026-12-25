"""Refresh the public profile graphics using GitHub Actions' repository token."""
from collections import Counter
from html import escape
import json
from math import log2
from pathlib import Path
import subprocess

QUERY = """
query {
  user(login: "Ari-00") {
    repositories(first:100, privacy:PUBLIC, ownerAffiliations:OWNER, isFork:false) {
      totalCount
      nodes {
        name
        languages(first:20, orderBy:{field:SIZE,direction:DESC}) {
          edges {size node {name}}
        }
      }
    }
    contributionsCollection {
      contributionCalendar {weeks {contributionDays {date weekday contributionCount}}}
    }
  }
}
"""
data = json.loads(subprocess.check_output(["gh", "api", "graphql", "-f", "query=" + QUERY]))
user = data["data"]["user"]
repos = user["repositories"]
languages = Counter()
for repo in repos["nodes"]:
    if repo["name"] == "Ari-00":
        continue
    for edge in repo["languages"]["edges"]:
        languages[edge["node"]["name"]] += edge["size"]

weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
days = [(x, d["weekday"], d["contributionCount"]) for x, week in enumerate(weeks)
        for d in week["contributionDays"]]
assert len(days) >= 360 and languages
counts = [n for _, _, n in days]
colors = ["#4bd8fb", "#839bff", "#c29cff", "#64e8bf", "#f9be7a"]
assets = Path("assets")
assets.mkdir(exist_ok=True)

def text(x, y, label, size=20, fill="#b6c8e7", weight=400):
    return (f'<text x="{x}" y="{y}" fill="{fill}" font-size="{size}" '
            f'font-weight="{weight}">{escape(str(label))}</text>')

def write(name, height, content):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 {height}" '
           f'width="960" height="{height}" font-family="Arial,sans-serif">'
           f'<rect width="960" height="{height}" rx="18" fill="#0d172d"/>'
           + content + '</svg>\n')
    (assets / (name + ".svg")).write_text(svg, encoding="utf-8")

metrics = [(repos["totalCount"], "Public repos"), (sum(counts), "Contributions"),
           (sum(n > 0 for n in counts), "Active days")]
stats = ""
for i, (value, label) in enumerate(metrics):
    stats += text(32 + i * 160, 77, value, 46, colors[i], 700)
    stats += text(32 + i * 160, 110, label, 19)
stats += text(32, 161, "Activity over the last 12 months", 18)
stats += text(520, 34, "Top languages by code size", 20, "#f3f9ff", 700)
for i, (lang, size) in enumerate(languages.most_common(4)):
    share = size / languages.total()
    y = 68 + 32*i
    stats += text(520, y, lang, 18)
    stats += f'<rect x="640" y="{y-12}" width="205" height="11" rx="5" fill="#223452"/>'
    stats += f'<rect x="640" y="{y-12}" width="{205*share:.1f}" height="11" rx="5" fill="{colors[i]}"/>'
    stats += text(862, y, f"{share:.1%}", 18)
write("activity", 190, stats)

# Draw the calendar back to front. Log height keeps small contributions visible.
city = ""
snake = ""
targets = []
for week, day, count in days:
    x, y = 104 + week*15 - day*13, 117 + day*9
    h = round(80*log2(1+count)/log2(1+max(1,max(counts)))) + 3
    color = colors[min(3, int(log2(max(1,count))))] if count else "#2b405f"
    city += f'<g transform="translate({x} {y-h})" fill="{color}">'
    city += f'<path d="M-13 4L0 8v{h}l-13 -4Z" opacity=".7"/>'
    city += f'<path d="M0 8l13 -4v{h}l-13 4Z" opacity=".4"/>'
    city += '<path d="M0 0l13 4 -13 4 -13 -4Z"/></g>'
    sx, sy = 30+week*17, 24+day*17
    snake += f'<rect x="{sx-7}" y="{sy-7}" width="14" height="14" rx="3" fill="{color}"/>'
    if count:
        targets.append((sx, sy))
write("skyline", 201, city)
# Visit each active day in chronological order, turning on the calendar grid.
route = "M-30 75"
for x, y in targets:
    route += f"H{x}V{y}"
route += "H1010"
snake += '<style>@media(prefers-reduced-motion:reduce){.runner{display:none}}</style><g class="runner">'
for i in range(10, -1, -1):
    radius = 8 - i*.34
    snake += f'<g><animateMotion path="{route}" dur="19s" begin="-{1.5-i*.13:.2f}s" repeatCount="indefinite" rotate="auto"/>'
    snake += f'<circle r="{radius}" fill="#69ffcb" opacity="{1-i*.07:.2f}"/>'
    if not i:
        snake += '<circle cx="3" cy="-3" r="1.6"/><circle cx="3" cy="3" r="1.6"/>'
    snake += '</g>'
write("snake", 150, snake + '</g>')
