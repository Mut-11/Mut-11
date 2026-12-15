"""Generate an animated SVG: a cat walks over your GitHub contribution grid
and eats the days that have contributions. Output: dist/cat-contrib.svg"""
import json, os, sys, urllib.request
from datetime import date

USER = os.environ.get("GH_USER", "Mut-11")
TOKEN = os.environ.get("GITHUB_TOKEN")
CELL, GAP, PAD_X, PAD_TOP, PAD_BOTTOM = 12, 3, 24, 34, 24
DUR = 40  # seconds for one full walk

QUERY = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{weeks{contributionDays{contributionCount date}}}}}}"""


def fetch_weeks():
    if os.environ.get("FAKE_DATA"):
        import random
        random.seed(3)
        return [[{"contributionCount": random.choice([0, 0, 0, 1, 2, 4, 7]), "date": ""}
                 for _ in range(7)] for _ in range(53)]
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "Content-Type": "application/json"},
    )
    data = json.load(urllib.request.urlopen(req))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [w["contributionDays"] for w in weeks]


def level(c, mx):
    if c == 0:
        return 0
    return min(4, 1 + int(3 * (c - 1) / max(1, mx - 1))) if mx > 1 else 1


COLORS = ["#ffe3f0", "#ffc2e0", "#ff9ec8", "#ff5fa2", "#c2185b"]


def build(weeks):
    ncols = len(weeks)
    step = CELL + GAP
    width = PAD_X * 2 + ncols * step - GAP
    height = PAD_TOP + 7 * step - GAP + PAD_BOTTOM
    mx = max((d["contributionCount"] for w in weeks for d in w), default=1)

    # snake-like walk: down col 0, up col 1, ...
    order = []
    for ci, w in enumerate(weeks):
        rows = list(range(len(w)))
        if ci % 2:
            rows.reverse()
        order += [(ci, r) for r in rows]
    n = len(order)

    def center(ci, r):
        return PAD_X + ci * step + CELL / 2, PAD_TOP + r * step + CELL / 2

    path = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in (center(*p) for p in order))

    cells = []
    for k, (ci, r) in enumerate(order):
        day = weeks[ci][r]
        c = day["contributionCount"]
        lv = level(c, mx)
        x = PAD_X + ci * step
        y = PAD_TOP + r * step
        rect = f'<rect x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="3" fill="{COLORS[lv]}"'
        if lv == 0:
            cells.append(rect + "/>")
        else:
            t = k / (n - 1)
            kt = f"0;{t:.4f};{min(t + 0.0005, 0.999):.4f};0.985;1"
            cells.append(
                rect + f'><animate attributeName="opacity" calcMode="discrete" '
                f'values="1;1;0.12;0.12;1" keyTimes="{kt}" dur="{DUR}s" repeatCount="indefinite"/></rect>'
            )

    cat = f"""
<g>
  <animateMotion dur="{DUR}s" repeatCount="indefinite" path="{path}" calcMode="linear"/>
  <g transform="translate(-9,-10)">
    <polygon points="1,6 3,-3 8,2" fill="#ff7eb6" stroke="#c2185b" stroke-width="1.2" stroke-linejoin="round"/>
    <polygon points="17,6 15,-3 10,2" fill="#ff7eb6" stroke="#c2185b" stroke-width="1.2" stroke-linejoin="round"/>
    <ellipse cx="9" cy="10" rx="9.5" ry="8.5" fill="#ffb3d1" stroke="#c2185b" stroke-width="1.4"/>
    <circle cx="5.8" cy="9" r="1.3" fill="#4a1030"/><circle cx="12.2" cy="9" r="1.3" fill="#4a1030"/>
    <polygon points="8,12 10,12 9,13.4" fill="#c2185b"/>
    <path d="M9 13.4 Q7.5 15.2 6 14.2 M9 13.4 Q10.5 15.2 12 14.2" fill="none" stroke="#4a1030" stroke-width=".9" stroke-linecap="round"/>
    <g stroke="#c2185b" stroke-width=".8" stroke-linecap="round">
      <line x1="2" y1="12" x2="-3" y2="11"/><line x1="2" y1="14" x2="-3" y2="15"/>
      <line x1="16" y1="12" x2="21" y2="11"/><line x1="16" y1="14" x2="21" y2="15"/>
    </g>
  </g>
</g>"""

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="Kucing berjalan memakan kontribusi GitHub">
<rect width="{width}" height="{height}" rx="18" fill="#fff7fb" stroke="#ff9ec8" stroke-width="2"/>
<text x="{PAD_X}" y="22" font-family="monospace" font-size="12" fill="#e91e8c">🐾 {USER}: kucing lagi makan kontribusi</text>
{''.join(cells)}
{cat}
</svg>"""


if __name__ == "__main__":
    weeks = fetch_weeks()
    os.makedirs("dist", exist_ok=True)
    with open("dist/cat-contrib.svg", "w", encoding="utf-8") as f:
        f.write(build(weeks))
    print("ok", len(weeks), "weeks")
