"""Draws the activity card on my profile. Runs daily from GitHub Actions.

It asks GitHub for my contribution calendar, works out the streaks,
and saves the card as an SVG. The colours are mid-tones on purpose,
so the card is readable on both light and dark GitHub themes.
"""
import json
import os
import urllib.request

ACCENT = "#0d9488"
MUTED = "#737c87"
FONT = "-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif"

QUERY = """query($login: String!) {
  user(login: $login) { contributionsCollection { contributionCalendar {
    totalContributions
    weeks { contributionDays { contributionCount } }
  } } }
}"""


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    request = urllib.request.Request(
        "https://api.github.com/graphql", data=body,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        reply = json.load(response)
    if reply.get("errors"):
        raise SystemExit(f"GitHub returned an error: {reply['errors']}")
    calendar = reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[d["contributionCount"] for d in w["contributionDays"]] for w in calendar["weeks"]]
    return calendar["totalContributions"], weeks


def streaks(days):
    """Return (current, longest) runs of days with at least one contribution."""
    longest = run = 0
    for count in days:
        run = run + 1 if count else 0
        longest = max(longest, run)
    # Today isn't over yet, so an empty today doesn't break the streak.
    if days and days[-1] == 0:
        days = days[:-1]
    current = 0
    for count in reversed(days):
        if count == 0:
            break
        current += 1
    return current, longest


def draw(numbers, weekly):
    labels = ["contributions this year", "day streak now", "day longest streak"]
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 190" font-family="{FONT}">']
    for x, number, label in zip((0, 250, 420), numbers, labels):
        parts.append(f'<text x="{x}" y="42" font-size="44" font-weight="600" fill="{ACCENT}">{number}</text>')
        parts.append(f'<text x="{x}" y="70" font-size="17" fill="{MUTED}">{label}</text>')
    top = max(weekly, default=0) or 1
    step = 600 / max(len(weekly), 1)
    for i, total in enumerate(weekly):
        height = 4 + 80 * total / top if total else 3
        colour = ACCENT if total else MUTED
        opacity = 1 if total else 0.4
        parts.append(f'<rect x="{i * step:.1f}" y="{186 - height:.1f}" width="{step - 3:.1f}" '
                     f'height="{height:.1f}" rx="1.5" fill="{colour}" opacity="{opacity}"/>')
    return "\n".join(parts + ["</svg>\n"])


def save(numbers, weekly, path="assets/stats.svg"):
    with open(path, "w", encoding="utf-8") as f:
        f.write(draw(numbers, weekly))


if __name__ == "__main__":
    total, weeks = fetch(os.environ["LOGIN"], os.environ["GITHUB_TOKEN"])
    current, longest = streaks([day for week in weeks for day in week])
    save([total, current, longest], [sum(week) for week in weeks])
