import json, math, os, sys, urllib.request
from datetime import datetime, timedelta, timezone, date
from html import escape

USER, SIGN = "astrilo-monk", "FARHAN"
LAT, LON = 22.5726, 88.3639  # Kolkata
IST = timezone(timedelta(hours=5, minutes=30))
DEMO = "--demo" in sys.argv
PROJECTS = [  # repo, title, two description lines, stack, accent
 ("sih-26155","NetAuditAI",["Network config security auditor","with verified fixes (SIH 2026)"],"Python · FastAPI · React","#f08a5d"),
 ("code-tracer","Code Tracer",["Visual debugger that replays Java,","C and Python line by line"],"Java · Python · Docker","#6ab7ff"),
 ("tempo","Tempo",["Native focus app for Windows and","Linux, about 7 MB idle memory"],"Rust · SQLite","#f2c14e"),
 ("dsa-tracker","DSA Tracker",["Keeps track of my data structures","and algorithms practice"],"DSA","#7ee787"),
]

def call(url, body=None):
    h = {"User-Agent": USER}
    if "api.github.com" in url:
        h["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    data = json.dumps(body).encode() if body else None
    with urllib.request.urlopen(urllib.request.Request(url, data, h), timeout=30) as r:
        return json.load(r)

def gql(q):
    r = call("https://api.github.com/graphql", {"query": q})
    if "errors" in r: raise RuntimeError(r["errors"])
    return r["data"]["user"]

def weather():
    try:
        c = call(f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}&current=temperature_2m,weather_code,is_day")["current"]
        n = c["weather_code"]
        kind = "storm" if n >= 95 else "rain" if n >= 51 else "fog" if n in (45,48) else "cloud" if n >= 2 else "clear"
        return kind, bool(c["is_day"]), f'{round(c["temperature_2m"])}°C'
    except Exception as e:
        print("weather failed:", e)
        return "cloud", 6 <= datetime.now(IST).hour < 18, "--°C"

def stats():
    if DEMO:
        return 1234, 12, [f"demo-repo: sample commit {i}" for i in range(1,8)]
    years = gql(f'{{user(login:"{USER}"){{contributionsCollection{{contributionYears}}}}}}')["contributionsCollection"]["contributionYears"]
    commits, days = 0, {}
    for y in years:
        c = gql(f'{{user(login:"{USER}"){{contributionsCollection(from:"{y}-01-01T00:00:00Z",to:"{y}-12-31T23:59:59Z"){{totalCommitContributions contributionCalendar{{weeks{{contributionDays{{date contributionCount}}}}}}}}}}}}')["contributionsCollection"]
        commits += c["totalCommitContributions"]
        for w in c["contributionCalendar"]["weeks"]:
            for d in w["contributionDays"]: days[d["date"]] = d["contributionCount"]
    best = run = 0; prev = None
    for k in sorted(days):
        d = date.fromisoformat(k)
        run = (run + 1 if prev and (d - prev).days == 1 else 1) if days[k] else 0
        best, prev = max(best, run), d
    items = call(f"https://api.github.com
