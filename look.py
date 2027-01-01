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
NAV = [("", "index.html", "Streaks & Droughts"), ("active", "active-streaks.html", "Active streaks"), ("records", "records.html", "Records"),
       ("droughts", "droughts.html", "Droughts"), ("onrun", "on-a-run.html", "On a run"), ("feats", "feats.html", "Rare feats"),
       ("teams", "teams.html", "Teams"), ("following", "following.html", "Following")]
ABBR = {"Atlanta Hawks": "atl", "Boston Celtics": "bos", "Brooklyn Nets": "bkn", "Charlotte Hornets": "cha", "Chicago Bulls": "chi",
        "Cleveland Cavaliers": "cle", "Dallas Mavericks": "dal", "Denver Nuggets": "den", "Detroit Pistons": "det", "Golden State Warriors": "gsw",
        "Houston Rockets": "hou", "Indiana Pacers": "ind", "LA Clippers": "lac", "Los Angeles Lakers": "lal", "Memphis Grizzlies": "mem",
        "Miami Heat": "mia", "Milwaukee Bucks": "mil", "Minnesota Timberwolves": "min", "New Orleans Pelicans": "nop", "New York Knicks": "nyk",
        "Oklahoma City Thunder": "okc", "Orlando Magic": "orl", "Philadelphia 76ers": "phi", "Phoenix Suns": "phx", "Portland Trail Blazers": "por",
        "Sacramento Kings": "sac", "San Antonio Spurs": "sas", "Toronto Raptors": "tor", "Utah Jazz": "uta", "Washington Wizards": "was"}
TEAM = {v.upper(): k for k, v in ABBR.items()}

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

    def logo(self, franchise, size=20):
        a = ABBR.get(franchise)
        return f'<img class="l" src="{HS}teams/logos/primary/{a}.png" alt="" width="{size}" height="{size}" style="--s:{size}px" loading="lazy" decoding="async">' if a else ""

    def page(self, path, title, desc, body, here="", crumbs=(), noindex=False, share=None, card=None, canonical=None, scripts="", pre=None, head=""):
        """path: address inside the section. share: (sentence, address) or None."""
        pre = "../" * path.count("/") if pre is None else pre
        url = SITE_URL + ("" if path == "index.html" else path)
        canon = SITE_URL + canonical if canonical is not None else url
        trail = [("", "Streaks & Droughts")] + list(crumbs)
        ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE_URL + p} for i, (p, n) in enumerate(trail)]}
        nav = "".join(f'<a href="{pre}{h}"{" class=active aria-current=page" if k == here else ""}>{n.replace("&", "&amp;")}</a>' for k, h, n in NAV)
        bc = ('<p class="bc">' + "".join(f'<a href="{pre}{p or "index.html"}">{esc(n)}</a><i aria-hidden="true">/</i>' for p, n in trail[:-1]) +
              f'<span aria-current="page">{esc(trail[-1][1])}</span></p>') if crumbs else ""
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
                f'{self.share(*share, card=card, pre=pre) if share else ""}</main>\n{FOOT}\n'
                f'<script src="{pre}assets/streaks.js?v={self.v}" defer></script>{scripts}\n</body></html>\n')

    def share(self, text, url, card=None, pre=""):
        """Copy stat, copy link, the six networks and a picture. The sentence carries its own
        date, so what was copied stays true after the next update."""
        full = url if url.startswith("http") else SITE_URL + url
        u, t, both = (urllib.parse.quote(x, safe="") for x in (full, text, text + " " + full))
        to = {"x": ("X", f"https://twitter.com/intent/tweet?text={t}&url={u}"), "bsky": ("Bluesky", f"https://bsky.app/intent/compose?text={both}"),
              "fb": ("Facebook", f"https://www.facebook.com/sharer/sharer.php?u={u}"), "wa": ("WhatsApp", f"https://wa.me/?text={both}"),
              "reddit": ("Reddit", f"https://www.reddit.com/submit?url={u}&title={t}"), "telegram": ("Telegram", f"https://t.me/share/url?url={u}&text={t}")}
        soc = "".join(f'<a class="soc {k}" href="{esc(h)}" target="_blank" rel="noopener nofollow">{SOC[k]}<span>{n}</span></a>' for k, (n, h) in to.items())
        pic = (f'<div class="make" data-card="{esc(js(card))}" data-js="{pre}assets/card.js?v={self.v}"><p>Make an image to post</p><div>'
               '<button type="button" data-size="1080x1080">Square</button><button type="button" data-size="1080x1350">Portrait</button>'
               '<button type="button" data-size="1080x1920">Vertical</button><button type="button" data-size="1920x1080">Wide</button></div>'
               '<div class="made" aria-live="polite"></div></div>') if card else ""
        return (f'<section class="share" id="share"><h2>Share</h2><p class="quote" id="stat">{esc(text)}</p>'
                f'<p class="acts"><button type="button" data-copy="{esc(text + " " + full)}">Copy stat</button>'
                f'<button type="button" data-copy="{esc(full)}">Copy link</button></p><div class="socs">{soc}</div>{pic}</section>')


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
