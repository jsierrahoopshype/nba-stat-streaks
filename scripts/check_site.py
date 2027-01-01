"""check_site.py: look over the built pages before they are published (streaks-bdl-nightly.yml).
Fails on: a link inside the section to a page that is not there, a page without exactly one
H1, two pages with the same title, a canonical that is not the page's own hoopsmatic.com
address (or the page it says it copies), a noindex page in the sitemap or an indexed one
missing from it, pages from different nights, and leftover placeholders.

  python scripts/check_site.py"""
import collections
import gzip
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://hoopsmatic.com/streaks-droughts/"
SKIP = {".git", ".github", "data", "history", "scripts", "tests", "assets", "exports", "config", "node_modules", "__pycache__"}


def pages():
    for d, dirs, files in os.walk(ROOT):
        dirs[:] = [x for x in dirs if x not in SKIP]
        for f in files:
            if f.endswith(".html") and not f.startswith("_"):
                yield os.path.relpath(os.path.join(d, f), ROOT).replace(os.sep, "/")


def main():
    games = set()
    for part in ("h", "s"):
        with gzip.open(os.path.join(ROOT, "data", "finder", part, "games.json.gz")) as f:
            games |= set(json.loads(f.read())["gid"])
    have, bad, titles, through, indexed = set(pages()), [], collections.defaultdict(list), collections.defaultdict(list), set()
    for rel in sorted(have):
        with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
            t = f.read()
        if "http-equiv=\"refresh\"" in t:
            continue
        own = SITE + ("" if rel == "index.html" else rel)
        m = re.search(r'<link rel="canonical" href="([^"]+)"', t)
        if not m or m.group(1) != own:
            bad.append(f"{rel}: canonical is {m and m.group(1)}")
        if "github.io" in t.split("</head>")[0]:
            bad.append(f"{rel}: github.io in the head")
        n = len(re.findall(r"<h1[ >]", t))
        if n != 1:
            bad.append(f"{rel}: {n} H1")
        title = re.search(r"<title>(.*?)</title>", t, re.S).group(1)
        titles[title].append(rel)
        if not re.search(r'<meta name="robots" content="noindex', t):
            indexed.add(own)
        body = re.sub(r"<script.*?</script>", "", t, flags=re.S)
        for w in ("None,", ">None<", "NaN", "nan<", "undefined", "{self", "{W."):
            if w in body and "None now" not in body[max(0, body.find(w) - 3):body.find(w) + 12]:
                bad.append(f"{rel}: has “{w}”")
        for h in set(re.findall(r'<a\b[^>]*?\bhref="?([^"> ]+)', body)):
            h = html.unescape(h)
            if h.startswith(("http", "mailto:", "#", "?", "/")):
                continue
            to = os.path.normpath(os.path.join(os.path.dirname(rel), h.split("#")[0].split("?")[0])).replace(os.sep, "/")
            if re.fullmatch(r"games/\d{10}\.html", to):        # drawn by the hoopsmatic.com Worker: the game has to be on file
                if int(to[6:16]) not in games:
                    bad.append(f"{rel}: link to {h}, a game that is not on file")
                continue
            if to not in have and not os.path.isfile(os.path.join(ROOT, to)):
                bad.append(f"{rel}: link to {h}, which is not there")
        s = re.search(r'Games through <b>\w+, ([^<]+)</b>', t)
        if s:
            through[s.group(1)].append(rel)
    for t, r in titles.items():
        if len(r) > 1:
            bad.append(f"same title on {len(r)} pages: {t[:80]} ({', '.join(r[:3])})")
    if len(through) != 1:
        bad.append("pages from different nights: " + ", ".join(f"{k} ({len(v)}, {v[0]})" for k, v in through.items()))
    with open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8") as f:
        locs = set(html.unescape(x) for x in re.findall(r"<loc>(.*?)</loc>", f.read()))
    for u in sorted(locs - indexed)[:10]:
        bad.append(f"sitemap has {u}, which is not an indexed page")
    for u in sorted(indexed - locs)[:10]:
        bad.append(f"{u} is indexed and missing from the sitemap")
    print(f"{len(have):,} pages, {len(indexed):,} for Google, {len(bad)} problem(s)")
    for b in bad[:60]:
        print("  " + b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
