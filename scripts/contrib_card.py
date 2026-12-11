"""Builds assets/contributions.svg: contributions counted from START_DATE."""
import datetime as dt
import json
import os
import urllib.request

USERNAME = os.environ.get("USERNAME", "Aryan-Pathare")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
START_DATE = dt.date(2026, 1, 1)
OUT = "assets/contributions.svg"

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar { weeks { contributionDays { date contributionCount } } }
    }
  }
}"""


def fetch_days(today):
    """Returns {date: count} from START_DATE to today (one request per year)."""
    days = {}
    start = START_DATE
    while start <= today:
        end = min(dt.date(start.year, 12, 31), today)
        body = json.dumps({"query": QUERY, "variables": {
            "login": USERNAME,
            "from": f"{start}T00:00:00Z",
            "to": f"{end}T23:59:59Z",
        }}).encode()
        req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
            "Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"})
        data = json.load(urllib.request.urlopen(req))
        if "errors" in data:
            raise SystemExit(f"GitHub API error: {data['errors']}")
        weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        for w in weeks:
            for d in w["contributionDays"]:
                day = dt.date.fromisoformat(d["date"])
                if START_DATE <= day <= today:
                    days[day] = d["contributionCount"]
        start = dt.date(start.year + 1, 1, 1)
    return days


def stats(days, today):
    total = sum(days.values())
    # longest streak
    longest, longest_range, run, run_start = 0, None, 0, None
    d = START_DATE
    while d <= today:
        if days.get(d, 0) > 0:
            if run == 0:
                run_start = d
            run += 1
            if run > longest:
                longest, longest_range = run, (run_start, d)
        else:
            run = 0
        d += dt.timedelta(days=1)
    # current streak: today not counted as a break until it is over
    d = today if days.get(today, 0) > 0 else today - dt.timedelta(days=1)
    current, cur_end = 0, d
    while d >= START_DATE and days.get(d, 0) > 0:
        current += 1
        d -= dt.timedelta(days=1)
    cur_range = (d + dt.timedelta(days=1), cur_end) if current else None
    return total, current, cur_range, longest, longest_range


def fmt(day):
    return f"{day.strftime('%b')} {day.day}, {day.year}"


def fmt_range(r):
    if not r:
        return "-"
    a, b = r
    short = lambda x: f"{x.strftime('%b')} {x.day}"
    return short(a) if a == b else f"{short(a)} - {short(b)}"


def svg(total, current, cur_range, longest, longest_range):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="495" height="195" viewBox="0 0 495 195">
  <style>
    .n {{ font: 700 28px 'Segoe UI', Ubuntu, sans-serif; }}
    .l {{ font: 400 14px 'Segoe UI', Ubuntu, sans-serif; }}
    .d {{ font: 400 12px 'Segoe UI', Ubuntu, sans-serif; fill: #38bdae; }}
  </style>
  <rect width="495" height="195" rx="4.5" fill="#1a1b27"/>
  <line x1="165" y1="28" x2="165" y2="170" stroke="#e4e2e2" stroke-opacity="0.25"/>
  <line x1="330" y1="28" x2="330" y2="170" stroke="#e4e2e2" stroke-opacity="0.25"/>

  <text x="82.5" y="79" text-anchor="middle" class="n" fill="#70a5fd">{total}</text>
  <text x="82.5" y="118" text-anchor="middle" class="l" fill="#70a5fd">Total Contributions</text>
  <text x="82.5" y="142" text-anchor="middle" class="d">{fmt(START_DATE)} - Present</text>

  <circle cx="247.5" cy="71" r="40" fill="none" stroke="#70a5fd" stroke-width="5"/>
  <text x="247.5" y="81" text-anchor="middle" class="n" fill="#bf91f3">{current}</text>
  <text x="247.5" y="137" text-anchor="middle" class="l" fill="#bf91f3" font-weight="700">Current Streak</text>
  <text x="247.5" y="161" text-anchor="middle" class="d">{fmt_range(cur_range)}</text>

  <text x="412.5" y="79" text-anchor="middle" class="n" fill="#70a5fd">{longest}</text>
  <text x="412.5" y="118" text-anchor="middle" class="l" fill="#70a5fd">Longest Streak</text>
  <text x="412.5" y="142" text-anchor="middle" class="d">{fmt_range(longest_range)}</text>
</svg>
"""


if __name__ == "__main__":
    today = dt.datetime.now(dt.timezone.utc).date()
    days = fetch_days(today)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(svg(*stats(days, today)))
    print(f"Wrote {OUT}")
