#!/usr/bin/env python3
"""Collects the latest official GST and income-tax headlines into content/updates.json.

    python3 tools/updates.py          fetch every source and rewrite content/updates.json
    python3 tools/updates.py --show   print what is in content/updates.json

Runs every morning in .github/workflows/scheduled-rebuild.yml, before tools/build.py, which draws the "Latest from the
tax departments" panel from the file (home page and Insights). Only headlines, dates and links to the official page are
kept: the full text stays on the government's site. Python 3.9+, standard library only.

Sources (each read as a normal visitor's browser would read the page; nothing is signed in, no picture-code check is
ever answered: a source that asks for one is dropped, not worked around):
- Income tax: the e-filing portal's "Latest news" (www.incometax.gov.in/iec/foportal/latest-news), dated items.
- GST: the GST Council's "What's new" (gstcouncil.gov.in/what-s-new): meeting recommendations, FAQs, newsletters;
  vacancy and appointment notices are left out. The GST portal (www.gst.gov.in) answers scripts with a picture-code
  check and CBIC's sites load their lists through a service that refuses outside callers, so neither is used.

If a source cannot be read (down, changed its layout, refused), its previous items and the date they were collected
are kept, and the panel says when each source was last collected. The script exits 0 in that case, so the daily
rebuild still runs; it exits 1 only if the file cannot be written.
"""
import datetime
import html
import json
import pathlib
import re
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "content" / "updates.json"
UA = "Mozilla/5.0 (compatible; garp.co.in-updates/1.0; +https://www.garp.co.in/insights/)"
KEEP = 8                      # items kept per source
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,application/xhtml+xml"})
    with urllib.request.urlopen(req, timeout=30) as r:
        body = r.read().decode("utf-8", "replace")
    if re.search(r"What code is in the image|captcha", body, re.I):
        raise ValueError("the site answered with a picture-code check")
    return body


def text(fragment):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


ABBR = re.compile(r"(?:\b(?:No|Nos|Sl|S|Rs|Sec|Secs|Cl|Para|Art|viz|Dr|Mr|Ms|Smt|Shri|St|Ltd|Pvt|Co|Govt|Dept|Vol|i\.e|e\.g|etc|u/s)|\b[A-Z])\.$")


def short(s, n=300):
    """The headline: the item's first sentence (a full stop after "No.", "Sl.", "Rs." and the like does not end it),
    at most n characters."""
    s = re.sub(r"\s*Click here\.?$", "", s).strip()
    for m in re.finditer(r"\.(?=\s+[A-Z(\[]|\s*$)", s):
        if m.start() >= 40 and not ABBR.search(s[: m.end()]):
            s = s[: m.end()]
            break
    return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def official(url, base):
    """An absolute https address on the source's own site."""
    url = html.unescape(url).split("#")[0].strip()
    if url.startswith("/"):
        url = base + url
    url = re.sub(r"^http://", "https://", url)
    url = url.replace("https://wwwnew.incometax.gov.in/", "https://www.incometax.gov.in/")
    return url


def income_tax():
    base = "https://www.incometax.gov.in"
    s = get(base + "/iec/foportal/latest-news")
    items = []
    for row in re.findall(r'<div class="views-row">(.*?)(?=<div class="views-row">|</div>\s*</div>\s*<nav|<footer)', s, re.S):
        d = re.search(r'class="up-date">\s*(\d{1,2})-([A-Za-z]{3})-(\d{4})', row)
        body = re.search(r'class="d-flex gry-ft">(.*)', row, re.S)
        if not d or not body:
            continue
        link = re.search(r'<a[^>]+href="([^"]+)"', body.group(1))
        t = short(text(body.group(1)))
        if len(t) < 20:
            continue
        date = datetime.date(int(d.group(3)), MONTHS[d.group(2).lower()], int(d.group(1)))
        items.append({"date": date.isoformat(), "title": t,
                      "url": official(link.group(1), base) if link else base + "/iec/foportal/latest-news"})
    if not items:
        raise ValueError("no dated items found: the page's layout may have changed")
    return items[:KEEP]


SKIP_GST = re.compile(r"vacanc|appointment|recruit|engage|deputation|tender|empanel", re.I)


def gst_council():
    base = "https://gstcouncil.gov.in"
    s = get(base + "/what-s-new")
    items = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", s, re.S):
        a = re.search(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', row, re.S)
        if not a:
            continue
        t = text(a.group(2)).rstrip(".")
        if len(t) < 20 or SKIP_GST.search(t):
            continue
        url = official(a.group(1), base)
        m = re.search(r"/files/(\d{4})-(\d{2})/", url)          # the month the file was put up
        items.append({"date": f"{m.group(1)}-{m.group(2)}" if m else "", "title": short(t), "url": url})
    if not items:
        raise ValueError("no items found: the page's layout may have changed")
    return items[:KEEP]


SOURCES = [
    ("income-tax", "Income tax", "Income Tax Department, e-filing portal: latest news",
     "https://www.incometax.gov.in/iec/foportal/latest-news", income_tax),
    ("gst", "GST", "GST Council: what's new", "https://gstcouncil.gov.in/what-s-new", gst_council),
]


def main():
    old = json.loads(OUT.read_text()) if OUT.exists() else {}
    now = datetime.datetime.now(IST).date().isoformat()
    out = {"_note": "Written by tools/updates.py; do not edit by hand.", "sources": {}}
    for key, label, name, page, fn in SOURCES:
        prev = old.get("sources", {}).get(key, {})
        try:
            items = fn()
            out["sources"][key] = {"label": label, "name": name, "page": page, "collected": now, "error": "", "items": items}
            print(f"{label}: {len(items)} items")
        except Exception as ex:                                   # keep yesterday's items, say what went wrong
            out["sources"][key] = {"label": label, "name": name, "page": page, "collected": prev.get("collected", ""),
                                   "error": f"{now}: {ex}"[:300], "items": prev.get("items", [])}
            print(f"{label}: could not be read ({ex}); kept {len(prev.get('items', []))} items from {prev.get('collected') or 'never'}")
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    if "--show" in sys.argv:
        print(OUT.read_text())
    else:
        main()
