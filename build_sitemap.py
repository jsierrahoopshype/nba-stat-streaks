"""
Build sitemap.xml for the streaks-droughts section with honest per-URL <lastmod>.

A URL's lastmod moves only when that page's content changes. The content hash of
every listed page is kept in sitemap-lastmod.json (committed); each run compares:
  new or changed page -> today's date (UTC)
  unchanged page      -> keeps its stored date
  removed page        -> dropped from the sitemap and the state file
First run (no state file) seeds every page with today's date.

"Public" page = any .html under this folder that is not robots-noindex and whose
<link rel="canonical"> points at itself (redirect stubs like lastgame.html and the
legacy city-era team pages are skipped automatically).

Stdlib only, paths relative to this file, so it runs the same locally and in CI.
"""
import os
import re
import sys
import json
import hashlib
import datetime
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.abspath(__file__))
# Must match build_site.SITE_URL (not imported: that module needs pandas/numpy).
SITE_URL = "https://hoopsmatic.com/streaks-droughts/"
SITEMAP_FILE = os.path.join(ROOT, "sitemap.xml")
STATE_FILE = os.path.join(ROOT, "sitemap-lastmod.json")

SKIP_DIRS = {".git", ".github", "data", "assets", "tests", "node_modules", "__pycache__"}
NOINDEX_RE = re.compile(r'<meta[^>]+name=["\']robots["\'][^>]*noindex', re.I)
PAGE_TAIL = b"</body></html>\n"
# The script that shortens tables on a phone (build_site.PLAYER_TABLES_TAG): layout, not content.
LAYOUT_TAGS = (b'<script src="../player-tables.js"></script>\n',)
VOLATILE = [re.compile(p, re.S) for p in (
    rb"<style>.*?</style>", rb"\?v=[0-9a-f]{8}", rb'<p class="stamp">.*?</p>', rb'<nav class="nav".*?</nav>',
    rb'<section class="share".*?</section>', rb',"asof":"[^"]*"',
    rb'<nav class="next".*?</nav>')]      # the neighbors at the end of a run's page
SCRIPT_RE = re.compile(rb"<(script|template|svg)\b.*?</\1>", re.S)
TITLE_RE = re.compile(rb'<title>.*?</title>|<meta name="description"[^>]*>', re.S)
CANON_RE = re.compile(r'<link[^>]+rel=["\']canonical["\'][^>]*href=["\']([^"\']+)["\']', re.I)


def page_url(rel):
    """players/x.html -> SITE_URL + players/x.html ; index.html -> SITE_URL (dir form)."""
    if rel == "index.html":
        return SITE_URL
    if rel.endswith("/index.html"):
        return SITE_URL + rel[: -len("index.html")]
    return SITE_URL + rel


def public_pages():
    """Yield (url, content_hash) for every public HTML page."""
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith((".", "_")))
        for fn in sorted(filenames):
            # _-prefixed files are local previews/scratch (see .gitignore)
            if not fn.endswith(".html") or fn.startswith("_"):
                continue
            path = os.path.join(dirpath, fn)
            rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
            with open(path, "rb") as f:
                raw = f.read()
            # Normalise line endings so a Windows (CRLF) build and a Linux CI checkout
            # of the same page hash identically.
            raw = raw.replace(b"\r\n", b"\n")
            # Closing tags are boilerplate, not content: excluded from the hash so adding
            # them (build_site.scripts_for) did not move any page's lastmod.
            if raw.endswith(PAGE_TAIL):
                raw = raw[: -len(PAGE_TAIL)]
            for tag in LAYOUT_TAGS:
                raw = raw.replace(tag, b"")
            # Look and dates that move every day are not content: styles, scripts' and the
            # stylesheet's version, the "games through" line, the section row.
            for rx in VOLATILE:
                raw = rx.sub(b"", raw)
            text = raw.decode("utf-8", errors="replace")
            # What is left is hashed as the reader sees it: the title, the description and the
            # words. New photos, buttons or a new layout do not move a page's date.
            words = TITLE_RE.findall(raw) + [re.sub(rb"\s+", b" ", re.sub(rb"<[^>]+>", b" ", SCRIPT_RE.sub(b"", raw)))]
            if NOINDEX_RE.search(text):
                continue
            url = page_url(rel)
            m = CANON_RE.search(text)
            if m and m.group(1).strip() != url:
                continue   # canonicalises elsewhere -> not its own public URL
            yield url, hashlib.sha256(b"\n".join(words)).hexdigest()


def main():
    today = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            state = json.load(f)
    except FileNotFoundError:
        state = {}

    new_state, added, changed = {}, 0, 0
    for url, h in public_pages():
        prev = state.get(url)
        if prev and prev.get("hash") == h:
            new_state[url] = prev
        else:
            new_state[url] = {"hash": h, "lastmod": today}
            if prev:
                changed += 1
            else:
                added += 1
    removed = len(set(state) - set(new_state))

    # Homepage first, then alphabetical: stable output, no churn between runs.
    urls = sorted(new_state, key=lambda u: (u != SITE_URL, u))
    lines = ['<?xml version="1.0" encoding="UTF-8"?>',
             '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        lines.append(f"  <url><loc>{escape(u)}</loc><lastmod>{new_state[u]['lastmod']}</lastmod></url>")
    lines.append("</urlset>")

    with open(SITEMAP_FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")
    with open(STATE_FILE, "w", encoding="utf-8", newline="\n") as f:
        json.dump({u: new_state[u] for u in urls}, f, indent=1, sort_keys=False)
        f.write("\n")

    print(f"sitemap.xml: {len(urls)} URLs ({added} new, {changed} changed, "
          f"{removed} removed, {len(urls) - added - changed} unchanged)")


if __name__ == "__main__":
    sys.exit(main())
