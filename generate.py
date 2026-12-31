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
    items = call(f"https://api.github.com/search/commits?q=author:{USER}&sort=author-date&per_page=12")["items"]
    log = [f'{i["repository"]["name"]}: {i["commit"]["message"].splitlines()[0]}' for i in items]
    return commits, best, log or ["no public commits yet"]

def R(x,y,w,h,f,extra=""): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{f}" {extra}/>'
def T(x,y,s,size,f,extra=""): return f'<text x="{x}" y="{y}" font-size="{size}" fill="{f}" {extra}>{escape(str(s))}</text>'
def svg(w,h,body,css=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="Consolas,Menlo,monospace"><style>{css}</style>{body}</svg>'

def window(kind, day):
    sky = ("#6fb8e8" if day else "#0f1a3d") if kind == "clear" else ("#8a9bab" if day else "#1c2438")
    s = R(34,44,190,150,"#6b4a36") + R(42,52,174,134,sky)
    if kind == "clear" and day:
        s += '<circle cx="170" cy="90" r="20" fill="#ffd95a" class="glow"/>'
    elif kind == "clear":
        s += f'<circle cx="170" cy="88" r="17" fill="#f3f1d8"/><circle cx="179" cy="82" r="15" fill="{sky}"/>'
        s += "".join(R(x,y,3,3,"#fff",f'class="glow" style="animation-delay:{i*.4}s"') for i,(x,y) in enumerate([(60,70),(95,110),(140,66),(75,160),(190,145)]))
    cloud = lambda x,y,f: f'<g class="drift" fill="{f}">{R(x,y,50,16,f)}{R(x+10,y-10,28,12,f)}</g>'
    if kind != "clear":
        f = "#e8eef2" if day and kind == "cloud" else "#56627a"
        s += cloud(58,85,f) + cloud(132,70,f)
    if kind in ("rain","storm"):
        s += "".join(R(48+i*11.5,100,2,9,"#bfe0ff",f'class="rain" style="animation-delay:-{(i*7%10)/10}s"') for i in range(15))
    if kind == "storm":
        s += '<path class="flash" d="M128 92l-18 34h13l-8 30 28-42h-14l10-22z" fill="#fff27a"/>'
    if kind == "fog":
        s += "".join(R(46,y,160,9,"#dfe5ea",'opacity=".6" class="drift"') for y in (105,130,155))
    return s + R(126,52,6,134,"#6b4a36") + R(42,116,174,6,"#6b4a36") + R(28,194,202,8,"#8a6248")

def room(wx, log, now):
    kind, day, temp = wx
    s = R(0,0,800,400,"#2a2d45") + "".join(R(x,0,16,310,"#2e314b") for x in range(0,800,48))
    s += R(0,310,800,90,"#5a3b2e") + "".join(R(0,y,800,2,"#4a3026") for y in (332,358,384))
    s += window(kind, day) + T(129,222,f"Kolkata {temp}, {kind}",13,"#c9cbe0",'text-anchor="middle"')
    s += R(300,30,200,44,"#f3e9d2") + T(400,62,SIGN,30,"#2a1d17",'text-anchor="middle" font-weight="bold" letter-spacing="3"')
    # monitor with looping git log
    s += R(268,92,264,156,"#8b8fa3") + R(276,100,248,140,"#0d1117") + R(390,248,20,26,"#8b8fa3")
    lines = ["$ git log --oneline"] + log
    rows = "".join(T(284,118+i*17,l if len(l)<=32 else l[:30]+"..",12,"#7ee787") for i,l in enumerate(lines*2))
    H = len(lines)*17
    s += f'<clipPath id="m">{R(276,104,248,132,"#000")}</clipPath><g clip-path="url(#m)"><g class="scroll">{rows}</g></g>'
    # desk, mug, lamp
    s += R(230,274,340,14,"#8a5a3b") + R(248,288,12,74,"#6e452d") + R(540,288,12,74,"#6e452d")
    s += R(536,252,20,22,"#e8e4da") + R(556,257,7,11,"#e8e4da")
    s += R(250,200,6,74,"#9a9db0") + R(232,188,40,18,"#f2c14e") + '<path d="M232 206h40l18 68h-76z" fill="#f2c14e" opacity=".12"/>'
    # clock
    s += '<circle cx="740" cy="60" r="30" fill="#f3e9d2" stroke="#6b4a36" stroke-width="6"/>'
    for ang, ln, w in (((now.hour%12)*30+now.minute/2, 14, 4), (now.minute*6, 22, 2)):
        a = math.radians(ang)
        s += f'<line x1="740" y1="60" x2="{740+ln*math.sin(a):.1f}" y2="{60-ln*math.cos(a):.1f}" stroke="#2a1d17" stroke-width="{w}"/>'
    s += T(740,112,f"as of {now:%H:%M}",12,"#c9cbe0",'text-anchor="middle"')
    # one book per language
    books = [("Java","#e76f51"),("Python","#3d7ecc"),("C","#8d99ae"),("Rust","#c96f3b"),("TS","#4d9de0"),("SQL","#f2c14e")]
    for i,(n,c) in enumerate(books):
        x = 602+i*25
        s += R(x,142,21,62,c) + T(0,0,n,11,"#111",f'transform="translate({x+15},196) rotate(-90)"')
    s += R(590,204,180,9,"#8a5a3b") + R(590,262,180,9,"#8a5a3b")
    # plant and sleeping cat
    s += R(70,326,44,40,"#b0603e") + R(89,262,6,64,"#4f9d5d") + "".join(R(x,y,26,9,"#5cb86b") for x,y in ((66,276),(92,264),(64,304),(92,294)))
    s += '<g class="breathe" fill="#e3a45c"><rect x="640" y="340" width="66" height="26"/><rect x="694" y="324" width="30" height="30"/><path d="M696 326l4-12 9 12zM712 326l9-12 3 12z"/><rect x="616" y="356" width="28" height="9"/></g>'
    s += T(720,310,"z",16,"#fff",'class="glow"')
    css = f""".scroll{{animation:s {len(lines)*1.4}s linear infinite}}@keyframes s{{to{{transform:translateY(-{H}px)}}}}
.glow{{animation:g 3s ease-in-out infinite}}@keyframes g{{50%{{opacity:.3}}}}
.drift{{animation:d 6s ease-in-out infinite alternate}}@keyframes d{{to{{transform:translateX(12px)}}}}
.rain{{animation:r 1s linear infinite}}@keyframes r{{from{{transform:translateY(-40px)}}to{{transform:translateY(75px)}}}}
.flash{{animation:f 4s steps(1) infinite}}@keyframes f{{0%{{opacity:1}}8%{{opacity:0}}}}
.breathe{{animation:b 3s ease-in-out infinite}}@keyframes b{{50%{{transform:translateY(2px)}}}}"""
    return svg(800,400,s,css)

def main():
    commits, best, log = stats()
    now = datetime.now(IST)
    os.makedirs("dist", exist_ok=True)
    def save(name, text):
        open("dist/"+name, "w", encoding="utf-8").write(text)
    save("room.svg", room(weather(), log, now))
    s = R(0,0,800,110,"#0d1117",'rx="10"')
    for x, v, label in ((200,f"{commits:,}","total commits"),(600,f"{best} days","best streak")):
        s += T(x,58,v,40,"#7ee787",f'text-anchor="middle" font-weight="bold"') + T(x,88,label,15,"#9aa4b2",'text-anchor="middle"')
    save("stats.svg", svg(800,110,s+R(399,22,2,66,"#30363d")))
    for repo, title, desc, stack, col in PROJECTS:
        s = R(0,0,390,140,"#0d1117",'rx="10"') + R(18,20,6,22,col) + T(34,38,title,20,"#e6edf3",'font-weight="bold"')
        s += T(18,70,desc[0],14,"#9aa4b2") + T(18,90,desc[1],14,"#9aa4b2") + T(18,122,stack,13,col)
        save(repo+".svg", svg(390,140,s))

main()
