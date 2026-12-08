import json
import os
import sys
import urllib.request
from html import escape

USER = os.environ.get("GH_USER", "eyxzz")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
EXCLUDE = {"HTML", "CSS", "JavaScript"}
TOP = 6
OUT = os.environ.get("OUT_DIR", "assets")

PALETTE = ["FFB7DD", "F9A8D4", "F0ABFC", "E8B4F8", "D8B4FE", "C9B6FF", "BDB4FE", "B4A7F5"]
TITLE = "FFB7DD"
TEXT = "E9D5FF"
EMPTY = "E9D5FF"
FONT = "'Courier New',Courier,monospace"


def api(path):
    headers = {"User-Agent": "lang-charts", "Accept": "application/vnd.github+json"}
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request("https://api.github.com" + path, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def list_repos():
    repos, page = [], 1
    while True:
        chunk = api(f"/users/{USER}/repos?per_page=100&type=owner&page={page}")
        repos += chunk
        if len(chunk) < 100:
            return [r for r in repos if not r["fork"]]
        page += 1


def collect():
    size, count = {}, {}
    for r in list_repos():
        if r.get("language") and r["language"] not in EXCLUDE:
            count[r["language"]] = count.get(r["language"], 0) + 1
        for lang, b in api(f"/repos/{USER}/{r['name']}/languages").items():
            if lang not in EXCLUDE:
                size[lang] = size.get(lang, 0) + b
    return size, count


def heart(x):
    return (
        f'<g fill="#{PALETTE[3]}">'
        f'<rect x="{x}" y="16" width="3" height="3"/>'
        f'<rect x="{x + 6}" y="16" width="3" height="3"/>'
        f'<rect x="{x - 3}" y="19" width="15" height="3"/>'
        f'<rect x="{x}" y="22" width="9" height="3"/>'
        f'<rect x="{x + 3}" y="25" width="3" height="3"/>'
        "</g>"
    )


def chart(title, data):
    items = sorted(data.items(), key=lambda kv: kv[1], reverse=True)[:TOP]
    total = sum(v for _, v in items) or 1
    w, row, top = 330, 26, 52
    h = top + max(len(items), 1) * row + 14
    blocks, bs, gap, bx = 14, 9, 2, 112
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title)}">',
        f'<text x="{w // 2}" y="26" text-anchor="middle" font-family="{FONT}" font-size="13" font-weight="bold" fill="#{TITLE}">{escape(title)}</text>',
        heart(14),
        heart(w - 26),
    ]
    if not items:
        out.append(
            f'<text x="{w // 2}" y="{top + 16}" text-anchor="middle" font-family="{FONT}" font-size="11" fill="#{TEXT}">updating soon ~</text>'
        )
    for i, (lang, v) in enumerate(items):
        y = top + i * row
        pct = v / total * 100
        filled = max(1, round(pct / 100 * blocks))
        color = PALETTE[i % len(PALETTE)]
        out.append(
            f'<text x="14" y="{y + 9}" font-family="{FONT}" font-size="11" font-weight="bold" fill="#{TEXT}">{escape(lang[:11])}</text>'
        )
        for b in range(blocks):
            fill, opacity = (color, 1) if b < filled else (EMPTY, 0.14)
            out.append(
                f'<rect x="{bx + b * (bs + gap)}" y="{y}" width="{bs}" height="{bs}" fill="#{fill}" fill-opacity="{opacity}"/>'
            )
        out.append(
            f'<text x="{w - 14}" y="{y + 9}" text-anchor="end" font-family="{FONT}" font-size="11" fill="#{color}">{pct:.0f}%</text>'
        )
    out.append("</svg>")
    return "\n".join(out)


def main():
    os.makedirs(OUT, exist_ok=True)
    try:
        size, count = collect()
    except Exception as e:
        print("Could not read GitHub right now:", e)
        sys.exit(1)
    with open(os.path.join(OUT, "languages-size.svg"), "w", encoding="utf-8") as f:
        f.write(chart("Most Used Languages", size))
    with open(os.path.join(OUT, "languages-count.svg"), "w", encoding="utf-8") as f:
        f.write(chart("Languages by Project", count))
    print("Charts updated:", dict(sorted(size.items(), key=lambda kv: -kv[1])[:TOP]))


if __name__ == "__main__":
    main()