"""look.py: the section's shared page shell, in the Market Value look.

Page width, section row and footer match hoopsmatic.com/market-value/. The hoopsmatic.com
Worker swaps <nav class="nav"> for the site-wide section row (section-headers-src.js) and
adds the site menu; opened anywhere else, the page shows the plain row below."""
import hashlib
import html
import json
import os
import re
import urllib.parse

from build_site import SITE_URL, slugify
from franchises import team_slug

BASE = os.path.dirname(os.path.abspath(__file__))
HS = "https://hoopsmatic.com/img/nba-headshots/"
NAV = [("", "index.html", "Streaks & Droughts"), ("active", "active-streaks.html", "Active streaks"), ("records", "records.html", "Records"), ("finder", "finder.html", "Finder"),
       ("droughts", "droughts.html", "Droughts"), ("onrun", "on-a-run.html", "On a run"), ("feats", "feats.html", "Rare feats"),
       ("teams", "teams.html", "Teams"), ("following", "following.html", "Following")]
ABBR = {"Atlanta Hawks": "atl", "Boston Celtics": "bos", "Brooklyn Nets": "bkn", "Charlotte Hornets": "cha", "Chicago Bulls": "chi",
        "Cleveland Cavaliers": "cle", "Dallas Mavericks": "dal", "Denver Nuggets": "den", "Detroit Pistons": "det", "Golden State Warriors": "gsw",
        "Houston Rockets": "hou", "Indiana Pacers": "ind", "LA Clippers": "lac", "Los Angeles Lakers": "lal", "Memphis Grizzlies": "mem",
        "Miami Heat": "mia", "Milwaukee Bucks": "mil", "Minnesota Timberwolves": "min", "New Orleans Pelicans": "nop", "New York Knicks": "nyk",
        "Oklahoma City Thunder": "okc", "Orlando Magic": "orl", "Philadelphia 76ers": "phi", "Phoenix Suns": "phx", "Portland Trail Blazers": "por",
        "Sacramento Kings": "sac", "San Antonio Spurs": "sas", "Toronto Raptors": "tor", "Utah Jazz": "uta", "Washington Wizards": "was"}
TEAM = {v.upper(): k for k, v in ABBR.items()}
# Logos of names no longer used (nba-headshots, teams/logos/historical/). A name without one gets none.
OLD_LOGOS = {"Washington Bullets": "washington-bullets.svg", "Seattle SuperSonics": "seattle-supersonics.svg", "Vancouver Grizzlies": "vancouver-grizzlies.svg",
             "San Diego Clippers": "san-diego-clippers.svg", "New Orleans Hornets": "new-orleans-hornets.svg", "New Jersey Nets": "new-jersey-nets.svg",
             "Charlotte Bobcats": "charlotte-bobcats.svg", "Rochester Royals": "web/rochester-royals.webp", "Buffalo Braves": "buffalo-braves.svg",
             "New Orleans Jazz": "web/new-orleans-jazz.webp", "Indianapolis Olympians": "web/indianapolis-olympians.webp", "Minneapolis Lakers": "web/minneapolis-lakers.webp",
             "Cincinnati Royals": "cincinnati-royals.svg", "New Orleans/Oklahoma City Hornets": "web/new-orleans-oklahoma-city-hornets.webp",
             "Washington Capitols": "washington-capitols.svg", "Chicago Stags": "web/chicago-stags.webp", "Providence Steamrollers": "providence-steamrollers.svg",
             "St. Louis Bombers": "web/st-louis-bombers.webp", "Toronto Huskies": "web/toronto-huskies.webp", "Philadelphia Warriors": "web/philadelphia-warriors.webp",
             "San Francisco Warriors": "web/san-francisco-warriors.webp", "Syracuse Nationals": "web/syracuse-nationals.webp",
             "Kansas City-Omaha Kings": "web/kansas-city-omaha-kings.webp", "Kansas City Kings": "web/kansas-city-kings.webp"}


def logo_file(name, season=9999):
    """Logo of a team as it was called that season, under teams/logos/, or "" when there is none."""
    if name == "Baltimore Bullets":
        return "historical/web/baltimore-bullets-19" + ("47" if season < 1960 else "63") + ".webp"
    if name == "Charlotte Hornets" and season < 2003:
        return "historical/charlotte-hornets-original.svg"
    if name == "Denver Nuggets" and season < 1960:
        return "historical/web/denver-nuggets-1950.webp"
    if name in OLD_LOGOS:
        return "historical/" + OLD_LOGOS[name]
    a = ABBR.get("LA Clippers" if name == "Los Angeles Clippers" else name)
    return f"primary/{a}.png" if a else ""

esc = lambda s: html.escape(str(s), quote=True)
js = lambda o: json.dumps(o, separators=(",", ":"), ensure_ascii=False).replace("<", "\\u003c")


def version():
    h = hashlib.sha256()
    for f in ("streaks.css", "streaks.js", "card.js"):
        with open(os.path.join(BASE, "assets", f), "rb") as fh:
            h.update(fh.read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:8]


def faces():
    """{player id: file name} of the photos that exist (data/headshots.json)."""
    with open(os.path.join(BASE, "data", "headshots.json"), encoding="utf-8") as f:
        return {int(k): v for k, v in json.load(f).items()}


class Look:
    def __init__(self, names):
        self.names, self.hs, self.v = names, faces(), version()
        self.pages = set(os.listdir(os.path.join(BASE, "players")))

    def slug(self, pid):
        return slugify(self.names[pid], pid)

    def player(self, pid, pre="", text=None, cls=""):
        s, t = self.slug(pid), esc(text or self.names[pid])
        c = f' class="{cls}"' if cls else ""
        return f'<a{c} href="{pre}players/{s}.html">{t}</a>' if s + ".html" in self.pages else t

    def team(self, franchise, pre="", text=None):
        return f'<a href="{pre}teams/{team_slug(franchise)}.html">{esc(text or franchise)}</a>'

    def face(self, pid, size=40, lazy=True):
        """Photo, or an empty space of the same size so the names line up."""
        f = self.hs.get(int(pid))
        if not f:
            return f'<span class="f" style="--s:{size}px"></span>'
        d = "face-fill" if size <= 64 else "face-fill-320"
        return (f'<img class="f" src="{HS}players/headshots/{d}/{esc(f)}.webp" alt="" width="{size}" height="{size}" style="--s:{size}px"'
                f'{" loading=lazy" if lazy else ""} decoding="async">')

    def logo(self, name, size=20, season=9999):
        f = logo_file(name, season)
        return f'<img class="l" src="{HS}teams/logos/{f}" alt="" width="{size}" height="{size}" style="--s:{size}px" loading="lazy" decoding="async">' if f else ""

    def who(self, pid, pre="", sub="", size=32, text=None):
        """Photo, name and a line under it for phones: the player cell of every table."""
        return f'<span class="pl">{self.face(pid, size)}<span>{self.player(pid, pre, text)}{f"<span class=\'s only\'>{sub}</span>" if sub else ""}</span></span>'

    def page(self, path, title, desc, body, here="", crumbs=(), noindex=False, share=None, card=None, canonical=None, scripts="", pre=None, head="", again=True):
        """path: address inside the section. share: (sentence, address) or None."""
        pre = "../" * path.count("/") if pre is None else pre
        url = SITE_URL + ("" if path == "index.html" else path)
        canon = SITE_URL + canonical if canonical is not None else url
        trail = [("", "Streaks & Droughts")] + list(crumbs)
        ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE_URL + p} for i, (p, n) in enumerate(trail)]}
        nav = "".join(f'<a href="{pre}{h}"{" class=active aria-current=page" if k == here else ""}>{n.replace("&", "&amp;")}</a>' for k, h, n in NAV)
        bc = ('<p class="bc">' + "".join(f'<a href="{pre}{p or "index.html"}">{esc(n)}</a><i aria-hidden="true">/</i>' for p, n in trail[1:-1]) +
              f'<span aria-current="page">{esc(trail[-1][1])}</span></p>') if len(crumbs) > 2 else ""      # the section row above already says the rest
        if share:
            b = bar(*share, card=card, pre=pre, v=self.v)
            if "<!--bar-->" in body:
                body = body.replace("<!--bar-->", b, 1)
            else:
                body = re.sub(r'(<p class="stamp">.*?</p>)', lambda m: m.group(1) + b, body, count=1, flags=re.S)
        og = "https://hoopsmatic.com/og-images/sections/streaks-droughts.jpg"
        return (f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                f'<title>{esc(title)}</title>\n<meta name="description" content="{esc(desc)}">\n'
                f'<meta name="robots" content="{"noindex, follow" if noindex else "index, follow, max-image-preview:large"}">\n'
                f'<link rel="canonical" href="{esc(canon)}">\n'
                + ("" if path == "index.html" else
                   f'<meta property="og:type" content="website"><meta property="og:site_name" content="HoopsMatic"><meta property="og:title" content="{esc(title.replace(" | HoopsMatic", ""))}">'
                   f'<meta property="og:description" content="{esc(desc)}"><meta property="og:url" content="{esc(canon)}"><meta property="og:image" content="{og}">'
                   f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{og}">\n') +
                '<link rel="icon" href="https://hoopsmatic.com/favicon.ico" sizes="48x48"><link rel="icon" href="https://hoopsmatic.com/favicon.svg" type="image/svg+xml">\n'
                '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
                '<link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">\n'
                f'<link rel="stylesheet" href="{pre}assets/streaks.css?v={self.v}">\n'
                f'<script type="application/ld+json">{js(ld)}</script>\n{head}</head>\n<body data-pre="{pre}">\n'
                f'<nav class="nav" aria-label="Streaks and droughts">{nav}</nav>\n<main class="w">{bc}\n{body}\n'
                f'{end_share(*share, pre=pre, v=self.v) if share and again else ""}</main>\n{FOOT}\n'
                f'<script src="{pre}assets/streaks.js?v={self.v}" defer></script>{scripts}\n</body></html>\n')


NETS = ("x", "bsky", "fb", "wa", "reddit", "telegram")


def links_to(text, url):
    """{network: (name, address)} for a sentence and the page it is about."""
    u, t, both = (urllib.parse.quote(x, safe="") for x in (url, text, text + " " + url))
    return {"x": ("X", f"https://twitter.com/intent/tweet?text={t}&url={u}"), "bsky": ("Bluesky", f"https://bsky.app/intent/compose?text={both}"),
            "fb": ("Facebook", f"https://www.facebook.com/sharer/sharer.php?u={u}"), "wa": ("WhatsApp", f"https://wa.me/?text={both}"),
            "reddit": ("Reddit", f"https://www.reddit.com/submit?url={u}&title={t}"), "telegram": ("Telegram", f"https://t.me/share/url?url={u}&text={t}")}


def bar(text, url, card=None, pre="", v=None, cls=""):
    """The share buttons, on every page of the section: right under the title, and again at the
    end. The sentence carries its own date, so a copied stat stays true after the next update."""
    full = url if url.startswith("http") else SITE_URL + url
    soc = "".join(f'<a class="soc {k}" href="{esc(h)}" target="_blank" rel="noopener nofollow" aria-label="Share on {n}">{SOC[k]}<span>{n}</span></a>' for k, (n, h) in links_to(text, full).items())
    pic = (f'<details class="make" data-card="{esc(js(card))}" data-js="{pre}assets/card.js?v={v or version()}"><summary>Make an image to post</summary><div>'
           '<button type="button" data-size="1080x1080">Square</button><button type="button" data-size="1080x1350">Portrait</button>'
           '<button type="button" data-size="1080x1920">Vertical</button><button type="button" data-size="1920x1080">Wide</button></div>'
           '<div class="made" aria-live="polite"></div></details>') if card else ""
    return (f'<div class="sh{" " + cls if cls else ""}" role="group" aria-label="Share"><div class="socs">{soc}'
            f'<button type="button" class="soc copy" data-copy="{esc(text + " " + full)}">{COPY}<span>Copy</span></button></div>{pic}</div>')


def end_share(text, url, pre="", v=None):
    return f'<section class="share" id="share"><h2>Share</h2><p class="quote" id="stat">{esc(text)}</p>{bar(text, url, pre=pre, v=v, cls="end")}</section>'


COPY = ('<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/></svg>')

FOOT = ('<footer class="mv"><div class="w"><p>Anything wrong? Email us at <a href="mailto:hoopsmatic@hoopsmatic.com">hoopsmatic@hoopsmatic.com</a><br>'
        'For any other inquiry, contact us at <a href="mailto:ads@hoopsmatic.com">ads@hoopsmatic.com</a></p></div></footer>')

SEARCH = ('<form class="find" role="search" action="{pre}records.html"><label class="sr" for="q">Find a player or team</label>'
          '<input id="q" type="search" placeholder="Find a player or team" autocomplete="off" spellcheck="false"><div class="hits" id="hits" aria-live="polite" hidden></div></form>')


def search(pre=""):
    return SEARCH.format(pre=pre)


def section(title, body, more=None, sid="", note="", cls=""):
    if not body:
        return ""
    m = f'<a class="more" href="{more[0]}">{esc(more[1])}</a>' if more else ""
    return (f'<section{f" id={sid}" if sid else ""}{f" class={cls}" if cls else ""}><h2>{title}</h2>{body}'
            f'{f"<p class=note>{note}</p>" if note else ""}{m}</section>')


def _soc():
    out = {}
    with open(os.path.join(BASE, "assets", "social-icons.json"), encoding="utf-8") as f:
        for k, v in json.load(f).items():
            out[k] = v.replace("<svg", '<svg aria-hidden="true"', 1)
    return out


SOC = _soc()
