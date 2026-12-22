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

It also watches the official notice pages for extended due dates and writes the clear ones into the compliance
calendar's Extensions table (see "The due-date watch" below).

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


# ---------------------------------------------------------------------------------------------------------------
# The due-date watch (added 2026-12-22). Every morning the official notice pages below are read for a notice that
# extends or postpones a due date of the compliance calendar (content/compliance-calendar.md). A notice that names
# one of the calendar's forms and the new date, for every taxpayer, is written into the calendar's "Extensions"
# table; one that gives no clear date, or only for some States or taxpayers, is only flagged on the calendar with a
# link to it. Either way the change reaches the site only when the owner merges the daily pull request, which says
# what it changes. Nothing is guessed: a notice must name the form (GSTR-3B, Form 26Q, AOC-4 ...) in the same
# sentence as the extension.

WATCH_KEEP_DAYS = 120                      # notices older than this are not read
TODAY = datetime.datetime.now(IST).date()
CALENDAR = ROOT / "content" / "compliance-calendar.md"
MON3 = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# What in a calendar row (left) makes which words in a notice (right) refer to it.
WATCH_RULES = [
    (r"\bGSTR-(\d+[A-Z]?)\b", None),                       # the form itself: GSTR-1, GSTR-3B, GSTR-9C ...
    (r"\b(CMP-08|PMT-06|MSME-1|DPT-3|ADT-1|AOC-4|MGT-7A?)\b", None),
    (r"\bIFF\b", r"\bIFF\b|Invoice Furnishing Facility"),
    (r"^Quarterly TDS statement", r"\bTDS (?:statements?|returns?)\b|\bForms? (?:No\.? ?)?(?:24Q|26Q|27Q)\b|\b2[46]Q\b|\b27Q\b"),
    (r"^Quarterly TCS statement", r"\bTCS (?:statements?|returns?)\b|\b27EQ\b"),
    (r"^TDS certificates", r"\bForms? (?:No\.? ?)?16A?\b|\bTDS certificates?\b"),
    (r"^Advance tax", r"\badvance tax\b"),
    (r"^Tax audit report", r"\btax audit\b|\bForms? (?:No\.? ?)?3C[ABD]\b|\baudit report\b"),
    (r"transfer pricing", r"\bForm (?:No\.? ?)?3CEB\b|\btransfer pricing\b|\binternational transactions?\b"),
    (r"^Income tax return", r"\breturns? of income\b|\bincome[- ]tax returns?\b|\bITRs?\b"),
    (r"^Last date for a belated or revised", r"\bbelated\b|\brevised returns?\b"),
    (r"^Provident fund and ESI", r"\bECR\b|\b(?:EPF|PF|ESI|ESIC) contributions?\b|\bprovident fund contributions?\b"),
    (r"^Annual general meeting", r"\bannual general meetings?\b|\bAGMs?\b"),
    (r"^Form 11, annual return of the LLP", r"\bForm[- ]11\b.*\bLLP|\bLLP.*\bForm[- ]11\b"),
    (r"^Form 8, statement of account", r"\bForm[- ]8\b.*\bLLP|\bLLP.*\bForm[- ]8\b"),
]
EXTEND = re.compile(r"\bextend(?:s|ed|ing)?\b|\bextension\b|\bpostpone(?:s|d)?\b", re.I)
SOME_ONLY = re.compile(r"\bStates? of\b|\bdistricts?\b|\bUnion Territor|\baffected\b|\bflood|\bcyclone|\bearthquake|\blandslide|"
                       r"\bManipur\b|\bJammu\b|\bKashmir\b|\bLadakh\b|\bKerala\b|\bAssam\b|\bcertain (?:class|taxpayers|assessees)|"
                       r"\bclause \([a-z]\) of Explanation\b|\bsub-section \(\d+[A-Z]?\)", re.I)
ONE_OF_TWO = re.compile(r"^Provident fund and ESI")    # one row for two laws: a notice extends one of them, so flag only
MONTH_WORDS = {m.lower(): i for i, m in enumerate(["January", "February", "March", "April", "May", "June", "July", "August",
                                                   "September", "October", "November", "December"], 1)}
DATE_AFTER = re.compile(r"\b(?:to|till|upto|up to|until|on or before|by)\s+(?:the\s+)?"
                        r"(\d{1,2}(?:st|nd|rd|th)?(?:[./-]\d{1,2}[./-]\d{2,4}|\s+(?:of\s+)?[A-Za-z]+,?\s+\d{4})|[A-Za-z]+\s+\d{1,2}(?:st|nd|rd|th)?,?\s+\d{4})", re.I)


def date_from(s):
    """'31.01.2027', '31/01/2027', '31st January, 2027', 'January 31, 2027' -> date, else None."""
    s = s.strip().rstrip(",")
    m = re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)?[./-](\d{1,2})[./-](\d{2,4})", s)
    try:
        if m:
            y = int(m.group(3)); y += 2000 if y < 100 else 0
            return datetime.date(y, int(m.group(2)), int(m.group(1)))
        m = re.fullmatch(r"(\d{1,2})(?:st|nd|rd|th)?\s+(?:of\s+)?([A-Za-z]+),?\s+(\d{4})", s)
        if m and m.group(2).lower() in MONTH_WORDS:
            return datetime.date(int(m.group(3)), MONTH_WORDS[m.group(2).lower()], int(m.group(1)))
        m = re.fullmatch(r"([A-Za-z]+)\s+(\d{1,2})(?:st|nd|rd|th)?,?\s+(\d{4})", s)
        if m and m.group(1).lower() in MONTH_WORDS:
            return datetime.date(int(m.group(3)), MONTH_WORDS[m.group(1).lower()], int(m.group(2)))
    except ValueError:
        return None
    return None


def calendar_rows(text=None):
    """The rows of the calendar's main table (before '## Extensions'): [{'m', 'd', 'w'}]."""
    body = (text if text is not None else CALENDAR.read_text(encoding="utf-8")).split("\n## Extensions", 1)[0]
    rows = []
    for line in body.splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")] if line.strip().startswith("|") else []
        if len(c) == 5 and c[1].isdigit():
            rows.append({"m": c[0], "d": int(c[1]), "w": c[2]})
    return rows


def row_words(w):
    """The pattern that a notice must contain to refer to this row, or None (the row is not watched)."""
    pats = []
    for row_pat, notice_pat in WATCH_RULES:
        for m in re.finditer(row_pat, w):
            pats.append(notice_pat or (r"\b" + re.escape(m.group(0)) + r"\b"))
            if notice_pat:
                break
    return re.compile("|".join(f"(?:{p})" for p in pats), re.I) if pats else None


def occurrences(row, start, end):
    """The row's due dates from start to end (a day past a short month's end is its last day)."""
    out, y, mo = [], start.year, start.month
    while (y, mo) <= (end.year, end.month):
        if row["m"] == "Every month" or MON3[mo - 1] in [x.strip() for x in row["m"].split(",")]:
            last = (datetime.date(y + (mo == 12), mo % 12 + 1, 1) - datetime.timedelta(days=1)).day
            d = datetime.date(y, mo, min(row["d"], last))
            if start <= d <= end:
                out.append(d)
        y, mo = (y + 1, 1) if mo == 12 else (y, mo + 1)
    return out


def sentences(t):
    return [x.strip() for x in re.split(r"(?<=[.;:])\s+(?=[A-Z(])|\n+", t) if x.strip()]


def match_notice(n, rows):
    """A notice {date, title, text, url, source} -> the calendar dates it extends: [{w, due, to, partial, said}]."""
    nd = datetime.date.fromisoformat(n["date"]) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", n.get("date", "")) else TODAY
    found = {}
    for sen in sentences(n["title"] + ".\n" + n.get("text", "")):
        if not EXTEND.search(sen):
            continue
        dm = DATE_AFTER.search(sen)
        to = date_from(dm.group(1)) if dm else None
        if to and not (nd - datetime.timedelta(days=31) <= to <= nd + datetime.timedelta(days=400)):
            to = None                                       # a date that cannot be the new due date
        for r in rows:
            pat = row_words(r["w"])
            if not pat or not pat.search(sen):
                continue
            if to:                                          # the due date it moves: the last before the new one
                cands = [d for d in occurrences(r, to - datetime.timedelta(days=92), to - datetime.timedelta(days=1))
                         if d >= nd - datetime.timedelta(days=20)]
            else:                                           # no date given: the next one after the notice
                cands = occurrences(r, nd, nd + datetime.timedelta(days=60))[:1]
            if not cands:
                continue
            key = (r["w"], cands[-1].isoformat())
            if key not in found:
                found[key] = {"w": r["w"], "due": cands[-1].isoformat(), "to": to.isoformat() if to else "",
                              "partial": bool(SOME_ONLY.search(sen) or ONE_OF_TWO.search(r["w"])), "said": sen[:400]}
    out = list(found.values())
    if len({x["w"] for x in out if x["to"]}) > 1:          # one notice, several rows (monthly and quarterly GSTR-3B,
        for x in out:                                       # the return dates by kind of assessee): flag, do not propose
            x["partial"] = True
    return out


def watch_gst_portal():
    base = "https://www.gst.gov.in"
    req = urllib.request.Request(base + "/fomessage/newsupdates", headers={"User-Agent": UA, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode("utf-8", "replace"))["data"]
    out = []
    for x in data:
        m = re.fullmatch(r"(\d{2})/(\d{2})/(\d{4})", (x.get("date") or "").strip())
        if not m:
            continue
        url = (x.get("linkURl") or "").strip()
        out.append({"date": f"{m.group(3)}-{m.group(2)}-{m.group(1)}", "title": text(x.get("title", "")),
                    "text": text(re.sub(r"</(?:p|li|div|tr)>", ". ", x.get("content", "")))[:6000],
                    "url": official(url, base) if url.startswith(("http", "/")) else base + "/newsandupdates"})
    if not out:
        raise ValueError("no dated items found: the service's answer may have changed")
    return out


def watch_income_tax():
    return [dict(x, text="") for x in income_tax()]


def watch_epfo():
    base = "https://www.epfo.gov.in"
    s = get(base + "/circulars/")
    out = []
    for part in s.split('class="download-title">')[1:61]:     # one circular each (the page is several megabytes)
        part = part[:6000]
        t, d, url = part.split("</h3>", 1)[0], re.search(r"(\d{2})/(\d{2})/(\d{4})", part), re.search(r'href="([^"]+\.pdf)"', part)
        if d and url:
            out.append({"date": f"{d.group(3)}-{d.group(2)}-{d.group(1)}", "title": text(t), "text": "", "url": official(url.group(1), base)})
    if not out:
        raise ValueError("no circulars found: the page's layout may have changed")
    return out


def watch_esic():
    base = "https://www.esic.gov.in"
    s = get(base + "/circulars")
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", s, re.S):
        d = re.search(r"(\d{2})-(\d{2})-(\d{4})", row)
        a = re.search(r'href="([^"]+)"', row)
        cells = re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        if not d or not a or len(cells) < 4:
            continue
        out.append({"date": f"{d.group(3)}-{d.group(2)}-{d.group(1)}", "title": re.sub(r"\s*-?\s*PDF size:.*$", "", text(cells[3])),
                    "text": "", "url": official(a.group(1), base)})
    if not out:
        raise ValueError("no circulars found: the page's layout may have changed")
    return out


def watch_refused(url):
    def fn():
        get(url)
        raise ValueError("read, but no reader is written for this page yet")
    return fn


WATCH_SOURCES = [
    ("gst-portal", "GST portal: news and updates", "https://www.gst.gov.in/newsandupdates", watch_gst_portal),
    ("income-tax", "Income-tax e-filing portal: latest news", "https://www.incometax.gov.in/iec/foportal/latest-news", watch_income_tax),
    ("epfo", "EPFO: circulars", "https://www.epfo.gov.in/circulars/", watch_epfo),
    ("esic", "ESIC: circulars", "https://www.esic.gov.in/circulars", watch_esic),
    ("mca", "Ministry of Corporate Affairs: latest news", "https://www.mca.gov.in/content/mca/global/en/notifications-tender/news-updates/latest-news.html",
     watch_refused("https://www.mca.gov.in/content/mca/global/en/notifications-tender/news-updates/latest-news.html")),
    ("cbdt", "Income Tax Department: CBDT circulars", "https://incometaxindia.gov.in/Pages/communications/circulars.aspx",
     watch_refused("https://incometaxindia.gov.in/Pages/communications/circulars.aspx")),
]


def refusal(ex):
    s = str(ex)
    if "403" in s or "401" in s:
        return "the site refuses automated readers"
    if "SSL" in s or "timed out" in s or "urlopen error" in s:
        return "the site could not be reached"
    return s


def watch(prev):
    """Reads the notice pages; returns the 'watch' block of content/updates.json."""
    rows = calendar_rows()
    checked, notices = {}, []
    for key, name, page, fn in WATCH_SOURCES:
        p = prev.get("checked", {}).get(key, {})
        try:
            items = [x for x in fn() if x.get("date", "")[:10] >= (TODAY - datetime.timedelta(days=WATCH_KEEP_DAYS)).isoformat()]
            checked[key] = {"name": name, "page": page, "checked": TODAY.isoformat(), "error": ""}
            hits = 0
            for n in items:
                for m in match_notice(n, rows):
                    notices.append(dict(m, source=name, notice=n["date"], title=n["title"][:300], url=n["url"]))
                    hits += 1
            print(f"watch {name}: {len(items)} notices read, {hits} due-date extensions found")
        except Exception as ex:
            checked[key] = {"name": name, "page": page, "checked": p.get("checked", ""), "error": f"{TODAY}: {refusal(ex)}"[:200]}
            print(f"watch {name}: could not be checked ({refusal(ex)})")
    seen = {(x["w"], x["due"], x["url"]) for x in notices}
    for x in prev.get("notices", []):                       # a notice that left its list is kept until its date passes
        if (x["w"], x["due"], x["url"]) not in seen and x.get("to", x["due"]) >= (TODAY - datetime.timedelta(days=30)).isoformat():
            notices.append(x)
    notices.sort(key=lambda x: (x["due"], x["w"]))
    return {"checked": checked, "notices": notices}


EXT_HEAD = "| Due date | What falls due | Extended to | Notice | Link |"


def extensions(text):
    """The 'Extensions' table of the calendar: [{due, w, to, notice, url}]."""
    if "\n## Extensions" not in text:
        return []
    out = []
    for line in text.split("\n## Extensions", 1)[1].splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")] if line.strip().startswith("|") else []
        if len(c) == 5 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", c[0]):
            out.append({"due": c[0], "w": c[1], "to": c[2], "notice": c[3], "url": c[4]})
    return out


def propose(block):
    """Writes each clear extension (a new date, for every taxpayer) into the calendar's Extensions table.
    Returns the lines added; the daily pull request lists them for the owner to check before merging."""
    text = CALENDAR.read_text(encoding="utf-8")
    have = {(x["due"], x["w"]) for x in extensions(text)}
    added = []
    for x in block["notices"]:
        if x["partial"] or not x["to"] or (x["due"], x["w"]) in have or x["to"] < TODAY.isoformat():
            continue
        cell = lambda s: s.replace("|", "/").replace("\n", " ").strip()
        added.append(f"| {x['due']} | {cell(x['w'])} | {x['to']} | {cell(x['source'])}, {x['notice']}: {cell(x['title'])[:200]} | {x['url']} |")
        have.add((x["due"], x["w"]))
    if not added:
        return []
    if "\n## Extensions" not in text:
        text = text.rstrip("\n") + ("\n\n## Extensions\n\nDue dates extended by a notice, confirmed by the firm. The daily job adds a row when an official "
                                    "notice names one of the forms above and its new date; it reaches the site only when the pull request is merged. "
                                    "Due date: the date in the table above that was extended.\n\n" + EXT_HEAD + "\n|---|---|---|---|---|\n")
    text = text.rstrip("\n") + "\n" + "\n".join(added) + "\n"
    CALENDAR.write_text(text, encoding="utf-8")
    return added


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
    out["watch"] = watch(old.get("watch", {}))
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    for line in propose(out["watch"]):
        print("calendar: extension added for the owner to confirm:", line)


if __name__ == "__main__":
    if "--show" in sys.argv:
        print(OUT.read_text())
    else:
        main()
