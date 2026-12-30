#!/usr/bin/env python3
"""Builds the website in public/ from the Markdown files in content/.

    python3 tools/build.py          build every page into public/
    python3 tools/build.py --check  fail if public/ is not what the content builds (run before a pull request)

How to add an insight, an opening, a person or a service: docs/EDITING.md. ICAI's rules for what the site may say:
docs/ICAI_RULES_AND_BRAND.md (read them before adding a claim). The firm's name is always set in plain type: a
decorative name counts as a logo under ICAI's rules. Python 3.9+, standard library only.

public/photos/ (with the event photographs in photos/events/), public/ca-india.svg and public/files/ (the checklists
as PDF, written by tools/checklist_pdf.py) are kept as they are; everything else in public/ is written by this script.
"""
import datetime
import hashlib
import html
import json
import pathlib
import re
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"
TOOLS = ROOT / "tools"
PUB = ROOT / "public"
SITE = "https://www.garp.co.in"
FIRM = "G A R P &amp; Associates"
FIRM_TEXT = "G A R P & Associates"
TODAY = datetime.date.today()
e = html.escape


# ------------------------------------------------------------------------------------------------ content files

def parse(path):
    """A content file: front matter between two '---' lines (key: value), then Markdown."""
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end < 0:
            raise SystemExit(f"{path}: the front matter has no closing ---")
        for n, line in enumerate(text[3:end].strip().splitlines(), 2):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            if ":" not in line:
                raise SystemExit(f"{path.relative_to(ROOT)}:{n}: expected 'key: value', found {line!r}")
            k, v = line.split(":", 1)
            meta[k.strip().lower()] = v.strip()
        body = text[end + 4:]
    meta["slug"] = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", path.stem)
    meta["body"] = body.strip()
    meta["file"] = str(path.relative_to(ROOT))
    return meta


def load(folder, required=("title",)):
    items = []
    for p in sorted((CONTENT / folder).glob("*.md")):
        if p.name.startswith("_"):
            continue                      # _template.md and the like
        m = parse(p)
        for k in required:
            if not m.get(k):
                raise SystemExit(f"{m['file']}: '{k}:' is missing from the front matter")
        if m.get("draft", "").lower() in ("yes", "true"):
            continue
        items.append(m)
    return items


def lst(v):
    return [x.strip() for x in (v or "").split(",") if x.strip()]


def date_of(m, key="date"):
    v = m.get(key, "")
    try:
        return datetime.date.fromisoformat(v)
    except ValueError:
        raise SystemExit(f"{m['file']}: '{key}: {v}' is not a date written like 2026-12-14")


def nice(d):
    return f"{d.day} {d:%B %Y}"


def slugify(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


# ------------------------------------------------------------------------------------------------ Markdown (a small subset)

def inline(t):
    t = e(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", t)

    def link(m):
        label, url = m.group(1), m.group(2).replace("&amp;", "&")
        ext = url.startswith("http") and not url.startswith(SITE)
        return f'<a href="{e(url)}"' + (' rel="noopener" target="_blank"' if ext else "") + f">{label}</a>"
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, t)


LIST_ITEM = re.compile(r"\s*(?:[-*]|\d+[.)])\s+(.*)")


def flow_steps(lines):
    """The lines of a ```flow block, one per box: `start: text`, `step: text | who`, `check: question | No: what to do`,
    `end: text`. Gives (kind, text, second part); a check's second part is (answer that leaves the line, what to do)."""
    out = []
    for x in lines:
        kind, _, rest = x.strip().partition(":")
        a, _, b = (c.strip() for c in rest.partition("|"))
        if kind not in ("start", "step", "check", "end") or not a:
            raise SystemExit(f"flow: a line must begin with start:, step:, check: or end: - {x!r}")
        if kind == "check":
            ans, _, do = (c.strip() for c in b.partition(":"))
            if ans not in ("Yes", "No") or not do:
                raise SystemExit(f"flow: a check needs '| No: what to do' or '| Yes: what to do' - {x!r}")
            b = (ans, do)
        out.append((kind, a, b))
    return out


def flow_html(lines):
    """A process flow as an ordered list, so it reads in order without its drawing too."""
    out = []
    for kind, a, b in flow_steps(lines):
        if kind == "check":
            on = "Yes" if b[0] == "No" else "No"
            out.append(f'<li class="fcheck"><div class="fbox">{inline(a)}</div><div class="fside"><b>{b[0]}</b> {inline(b[1])}</div><span class="fon">{on}</span></li>')
        else:
            out.append(f'<li class="f{kind}"><div class="fbox">{inline(a)}{f"<small>{inline(b)}</small>" if b else ""}</div></li>')
    return '<ol class="flow">' + "".join(out) + "</ol>"


def md(text):
    """## to #### headings, ```flow drawings (flow_steps), paragraphs, - and 1. lists, > quotes, | tables |, --- rules, **bold**, *italic*, [links](url)."""
    out, para, lines, i = [], [], text.splitlines(), 0

    def flush():
        if para:
            out.append("<p>" + inline(" ".join(para)) + "</p>")
            para.clear()
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            flush(); i += 1; continue
        if s == "```flow":
            flush(); q = []; i += 1
            while lines[i].strip() != "```":
                q += [lines[i]] if lines[i].strip() else []; i += 1
            out.append(flow_html(q)); i += 1; continue
        h = re.match(r"(#{2,4})\s+(.*)", s)
        if h:
            flush()
            lvl, txt = len(h.group(1)), h.group(2)
            out.append(f'<h{lvl} id="{slugify(txt)}">{inline(txt)}</h{lvl}>'); i += 1; continue
        if s in ("---", "***"):
            flush(); out.append("<hr>"); i += 1; continue
        if LIST_ITEM.match(lines[i]):
            flush()
            ordered = bool(re.match(r"\s*\d", lines[i]))
            star = lines[i].lstrip().startswith("* ")
            items = []
            while i < len(lines) and (LIST_ITEM.match(lines[i]) or (items and lines[i].startswith("  ") and lines[i].strip())):
                m = LIST_ITEM.match(lines[i])
                if m:
                    items.append(m.group(1))
                else:
                    items[-1] += " " + lines[i].strip()
                i += 1
            tag = "ol" if ordered else "ul"
            cls = ' class="plain"' if star else ""        # "* " items are notes; in a checklist only "- " items get a box
            out.append(f"<{tag}{cls}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>"); continue
        if s.startswith(">"):
            flush(); q = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q.append(lines[i].strip()[1:].strip()); i += 1
            out.append("<blockquote><p>" + inline(" ".join(q)) + "</p></blockquote>"); continue
        if s.startswith("|"):
            flush(); rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            head, body = rows[0], [r for r in rows[1:] if not all(re.fullmatch(r":?-+:?", c) for c in r)]
            out.append('<div class="tablewrap"><table><thead><tr>' + "".join(f"<th>{inline(c)}</th>" for c in head)
                       + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body)
                       + "</tbody></table></div>")
            continue
        para.append(s); i += 1
    flush()
    return "\n".join(out)


def sections(body):
    """Split a body at its '## ' headings: (text before the first, [(heading, markdown)])."""
    parts = re.split(r"^## +(.+)$", body, flags=re.M)
    return parts[0].strip(), [(parts[k].strip(), parts[k + 1].strip()) for k in range(1, len(parts), 2)]


def plain(text, n=None):
    t = re.sub(r"^(```flow|```|(start|step|check|end): )", "", text, flags=re.M)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"[*`#>|]", "", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t if not n or len(t) <= n else t[:n].rsplit(" ", 1)[0] + "…"


# ------------------------------------------------------------------------------------------------ the firm's content

FIRMF = parse(CONTENT / "firm.md")
SERVICES = sorted(load("services", ("title", "summary", "order", "icon")), key=lambda m: int(m["order"]))
SECTORS = sorted(load("sectors", ("title", "summary", "order", "icon")), key=lambda m: int(m["order"]))
PEOPLE = sorted(load("people", ("title", "role", "photo", "order")), key=lambda m: int(m["order"]))
OFFICES = sorted(load("offices", ("title", "kind", "order", "address")), key=lambda m: int(m["order"]))
INSIGHTS = sorted(load("insights", ("title", "date", "type", "summary")), key=lambda m: (m["date"], m["title"]), reverse=True)
INSIGHTS = [m for m in INSIGHTS if date_of(m) <= TODAY]          # an insight dated in the future waits for its day
OPENINGS = [m for m in load("careers", ("title", "kind", "office", "posted"))
            if not m.get("closes") or date_of(m, "closes") >= TODAY]
OPENINGS.sort(key=lambda m: m["posted"], reverse=True)
CALENDAR = parse(CONTENT / "compliance-calendar.md")
LINKS = parse(CONTENT / "useful-links.md")
EVENTS = [m for m in load("events", ("title", "date", "place", "basis", "summary")) if date_of(m) <= TODAY]
EVENTS.sort(key=lambda m: (m["date"], m["title"]), reverse=True)
# The groups of the Downloads page, in its order: a checklist's `group:` names one, and `order:` is its place in it.
DGROUPS = {"registrations": ("Registrations", "What to register for, and the documents to keep ready for each."),
           "accounts": ("Accounts and audit", "Working procedures (SOPs) step by step, each with a process flow and a list to tick."),
           "returns": ("GST and TDS returns", "Working procedures (SOPs) for each return, from collecting the data to keeping the proof of filing.")}
DOWNLOADS = load("downloads", ("title", "summary", "group", "order", "icon", "checked"))
for _m in DOWNLOADS:
    if _m["group"] not in DGROUPS:
        raise SystemExit(f"{_m['file']}: group must be one of {', '.join(DGROUPS)}")
DOWNLOADS.sort(key=lambda m: (list(DGROUPS).index(m["group"]), int(m["order"])))
SVC = {m["slug"]: m for m in SERVICES}
SEC = {m["slug"]: m for m in SECTORS}
PPL = {m["slug"]: m for m in PEOPLE}
PARTNERS = [p for p in PEOPLE if p.get("partner", "").lower() == "yes"]
TEAM = [p for p in PEOPLE if p.get("partner", "").lower() != "yes"]
FACTS = [x.split("|", 1) for x in lst(FIRMF.get("facts"))]
def insight_icon(m):
    """An insight's icon: its first practice area's."""
    first = lst(m.get("services"))
    return SVC[first[0]].get("icon", "audit") if first else "audit"


def check_refs():
    for m in SERVICES + SECTORS + INSIGHTS + PEOPLE:
        for k, table in (("services", SVC), ("sectors", SEC), ("contacts", PPL)):
            for ref in lst(m.get(k)):
                if ref not in table:
                    raise SystemExit(f"{m['file']}: {k}: '{ref}' is not one of: {', '.join(sorted(table))}")
        if m.get("author") and m["author"] not in PPL:
            raise SystemExit(f"{m['file']}: author: '{m['author']}' is not a file in content/people/")
        if m.get("photo") and not (PUB / "photos" / m["photo"]).exists():
            raise SystemExit(f"{m['file']}: photo public/photos/{m['photo']} does not exist")
        if m.get("icon") and m["icon"] not in ICONS:
            raise SystemExit(f"{m['file']}: icon '{m['icon']}' is not one of: {', '.join(sorted(ICONS))}")


EVENT_PHOTO = re.compile(r"^- ([\w.-]+\.jpe?g):\s*(\S.*)$")
EVENT_MAX = 900_000


def jpeg_info(path):
    """(width, height, has hidden details such as the place) of a JPEG, read from its headers."""
    b, i, hidden = path.read_bytes(), 2, False
    if b[:2] != b"\xff\xd8":
        raise SystemExit(f"{path.relative_to(ROOT)} is not a JPEG photograph")
    while i + 9 < len(b) and b[i] == 0xFF:
        mark, size = b[i + 1], int.from_bytes(b[i + 2:i + 4], "big")
        hidden = hidden or mark in (0xE1, 0xED)              # Exif / XMP, IPTC
        if 0xC0 <= mark <= 0xCF and mark not in (0xC4, 0xC8, 0xCC):
            return int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big"), hidden
        i += 2 + size
    raise SystemExit(f"{path.relative_to(ROOT)} cannot be read")


def event_photos(m):
    """An event's photographs, [(file, caption, width, height)]. Stops the build on anything ICAI's para 3.3.9 does not
    allow, on a missing consent and on a file still carrying a phone's hidden details (the repo and site are public)."""
    if m["basis"] not in ("organised", "lecture"):
        raise SystemExit(f"{m['file']}: basis: must be 'organised' (a professional event of the firm) or 'lecture' (by a partner); "
                         "ICAI allows no other photographs (docs/ICAI_RULES_AND_BRAND.md)")
    if m["basis"] == "lecture" and m.get("speaker") not in {p["slug"] for p in PARTNERS}:
        raise SystemExit(f"{m['file']}: speaker: a lecture needs a partner's file name from content/people/")
    if m.get("consent", "").lower() != "yes":
        raise SystemExit(f"{m['file']}: consent: write 'yes' once everyone who can be recognised has agreed")
    out = []
    for line in section_of(m["body"], "Photographs").splitlines():
        if not line.strip():
            continue
        g = EVENT_PHOTO.match(line.strip())
        if not g:
            raise SystemExit(f"{m['file']}: expected '- photo.jpg: what it shows', found {line!r}")
        f = PUB / "photos" / "events" / g.group(1)
        if not f.exists():
            raise SystemExit(f"{m['file']}: public/photos/events/{g.group(1)} does not exist")
        w, h, hidden = jpeg_info(f)
        if hidden or f.stat().st_size > EVENT_MAX:
            raise SystemExit(f"{m['file']}: {g.group(1)} is too large or carries hidden details (place, phone): run tools/event_photos.py")
        out.append((g.group(1), g.group(2).strip(), w, h))
    if not out:
        raise SystemExit(f"{m['file']}: no photographs under '## Photographs'")
    return out


def registration():
    """The FRN and a current peer review certificate, both allowed by ICAI. An expired certificate drops off by itself."""
    parts = []
    if FIRMF.get("frn"):
        parts.append(f"ICAI Firm Registration No. {e(FIRMF['frn'])}")
    if FIRMF.get("peer_review_certificate"):
        until = date_of(FIRMF, "peer_review_valid_until")
        if TODAY <= until:
            parts.append(f"Peer reviewed by the Peer Review Board of ICAI, certificate No. {e(FIRMF['peer_review_certificate'])} "
                         f"(review period {e(FIRMF.get('peer_review_period', ''))}), valid until {nice(until)}")
        else:
            print(f"warning: the peer review certificate expired on {until}: left off the site (content/firm.md)")
    return " · ".join(parts)


# ------------------------------------------------------------------------------------------------ the page frame

ICONS = {  # simple line icons, 24x24, stroke currentColor
    "factory": '<path d="M3 21V10l6 4V10l6 4V5h6v16z"/><path d="M3 21h18"/>',
    "bank": '<path d="M3 10l9-6 9 6"/><path d="M5 10v8M9.5 10v8M14.5 10v8M19 10v8M3 21h18"/>',
    "bolt": '<path d="M13 3L5 14h6l-1 7 8-11h-6z"/>',
    "cart": '<path d="M3 4h2l2.4 11h10.2L20 8H7"/><circle cx="9" cy="19" r="1.5"/><circle cx="17" cy="19" r="1.5"/>',
    "screen": '<rect x="3" y="4" width="18" height="12" rx="1.5"/><path d="M8 20h8M12 16v4"/>',
    "car": '<path d="M5 16V11l2-5h10l2 5v5"/><path d="M3 16h18v3H3z"/><circle cx="7.5" cy="13" r="1"/><circle cx="16.5" cy="13" r="1"/>',
    "plus": '<rect x="3" y="3" width="18" height="18" rx="3"/><path d="M12 8v8M8 12h8"/>',
    "building": '<path d="M4 21V5l8-2v18M12 9h8v12"/><path d="M7 8h2M7 12h2M7 16h2M15 13h2M15 17h2M3 21h18"/>',
    "audit": '<path d="M9 3h6l1 2h3v16H5V5h3z"/><path d="M9 12l2 2 4-4"/>',
    "tax": '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2z"/><path d="M9 8h6M9 12h6M9 16h3"/>',
    "cfo": '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
    "mis": '<rect x="3" y="4" width="18" height="14" rx="1.5"/><path d="M7 14l3-3 3 2 4-5"/>',
    "funding": '<circle cx="12" cy="12" r="8"/><path d="M14.5 9.5c-.5-1-1.5-1.5-2.5-1.5-1.4 0-2.5.8-2.5 2s1.1 1.7 2.5 2 2.5.8 2.5 2-1.1 2-2.5 2c-1 0-2-.5-2.5-1.5M12 6.5v1.5M12 16v1.5"/>',
    "accounting": '<rect x="4" y="3" width="16" height="18" rx="1.5"/><path d="M8 7h8M8 11h2M12 11h2M8 15h2M12 15h2M8 18h8"/>',
    "corporate": '<path d="M4 21V8l8-5 8 5v13"/><path d="M9 21v-6h6v6M3 21h18"/>',
    "search": '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
    "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
    "pin": '<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    "cal": '<rect x="3" y="5" width="18" height="16" rx="1.5"/><path d="M3 10h18M8 3v4M16 3v4"/>',
}


def icon(name, size=24):
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def tel(n):
    return "tel:" + re.sub(r"[^+0-9]", "", n)


NAV_ITEMS = [("/", "Home"), ("/about/", "About"), ("/people/", "G A R P Team"), ("/services/", "Services"), ("/sectors/", "Sectors"),
             ("/insights/", "Insights"), ("/careers/", "Careers"), ("/downloads/", "Downloads"),
             ("/useful-links/", "Useful links")]


def nav(active, over=False):
    menu = "".join(f'<li><a href="/services/{s["slug"]}/">{e(s["title"])}</a></li>' for s in SERVICES)
    items = []
    for href, label in NAV_ITEMS:
        cur = ' aria-current="page"' if active == href else ""
        if href == "/services/":
            items.append(f'<li class="has-menu"><a href="{href}"{cur}>{label}</a><ul class="menu">{menu}'
                         f'<li class="menu-all"><a href="/services/">All services</a></li></ul></li>')
        else:
            items.append(f'<li><a href="{href}"{cur}>{label}</a></li>')
    cur = ' aria-current="page"' if active == "/contact/" else ""
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="top{' over' if over else ''}">
  <div class="wrap bar">
    <div class="brand"><img class="hdr-ca" src="/ca-india.svg" width="128" height="100" alt="CA India, the logo of the Institute of Chartered Accountants of India">
      <a class="firm" href="/">{FIRM}<span>Chartered Accountants</span></a></div>
    <input type="checkbox" id="navt" class="navt" aria-label="Menu"><label for="navt" class="burger" aria-hidden="true"><span></span></label>
    <nav aria-label="Main"><ul class="mainnav">{"".join(items)}
      <li><a class="navsearch" href="/search/" aria-label="Search">{icon("search", 18)}<span>Search</span></a></li>
      <li><a class="cta" href="/contact/"{cur}>Contact</a></li></ul></nav>
  </div>
</header>'''


def footer():
    svc = "".join(f'<li><a href="/services/{s["slug"]}/">{e(s["title"])}</a></li>' for s in SERVICES)
    return f'''<footer class="foot">
  <div class="wrap fgrid">
    <div><p class="ffirm">{FIRM}</p><p>Chartered Accountants · established {e(FIRMF["established"])}</p>
      {f'<p>{REG}</p>' if REG else ''}
      <p>{" · ".join(e(o["title"]) for o in OFFICES)}</p>
      <p><a href="{tel(FIRMF["phone"])}">{e(FIRMF["phone"])}</a> · <a href="mailto:{e(FIRMF["email"])}">{e(FIRMF["email"])}</a></p></div>
    <div><p class="fh">Services</p><ul class="flist">{svc}</ul></div>
    <div><p class="fh">The firm</p><ul class="flist"><li><a href="/about/">About</a></li><li><a href="/people/">G A R P Team</a></li>
      <li><a href="/sectors/">Sectors</a></li><li><a href="/insights/">Insights</a></li>{'<li><a href="/events/">Professional events</a></li>' if EVENTS else ''}<li><a href="/compliance-calendar/">Compliance calendar</a></li>
      <li><a href="/careers/">Careers</a></li><li><a href="/downloads/">Downloads</a></li><li><a href="/useful-links/">Useful links</a></li><li><a href="/contact/">Contact and offices</a></li>
      <li><a href="/privacy.html">Privacy notice</a></li><li><a href="/privacy.html#disclaimer">Disclaimer</a></li></ul></div>
    <div><p class="fh">Regulator</p>
      <!-- ICAI's CA India logo exactly as ICAI issues it (public/ca-india.svg, from its own file): white background,
           colours, proportions and orientation unchanged; kept apart from the firm's name (firms may not have logos) -->
      <a class="ca-logo" href="https://www.icai.org" rel="noopener" target="_blank"><img src="/ca-india.svg" width="128" height="100" alt="CA India, the logo of the Institute of Chartered Accountants of India"></a>
      <p>Members of <a href="https://www.icai.org" rel="noopener" target="_blank">The Institute of Chartered Accountants of India</a></p></div>
  </div>
  <div class="wrap fnote">© {TODAY.year} {FIRM}. The content of this website is for information only and is not an advertisement, solicitation or professional advice.</div>
</footer>'''


GATE = f'''<div class="gate" id="gate" role="dialog" aria-modal="true" aria-labelledby="gate-h" hidden>
  <div class="gbox">
    <h2 id="gate-h">Before you continue</h2>
    <p>The rules of the Institute of Chartered Accountants of India do not permit Chartered Accountants to advertise or solicit work. By choosing “I agree”, you confirm that:</p>
    <ul><li>you are seeking information about {FIRM} of your own accord, and there has been no advertisement, solicitation or inducement by the firm or its members;</li>
      <li>the content of this website is for information only and is not professional advice;</li>
      <li>no relationship with the firm arises from using this website or from writing to the firm.</li></ul>
    <p class="gbtns"><button class="btn" id="gate-ok" type="button">I agree</button><button class="btn ghost" id="gate-no" type="button">Decline</button></p>
  </div>
</div>'''


def crumbs(trail):
    if not trail:
        return ""
    items = '<li><a href="/">Home</a></li>' + "".join(
        f'<li><a href="{h}">{e(t)}</a></li>' if h else f'<li aria-current="page">{e(t)}</li>' for t, h in trail)
    return f'<nav class="crumbs" aria-label="Breadcrumb"><div class="wrap"><ol>{items}</ol></div></nav>'


def page(path, title, desc, body, active="", trail=None, extra_js="", jsonld=None, kind="website", over=False, image=None, private=False):
    """A whole page. path: its address, such as '/services/audit/'."""
    full = title if title.startswith(FIRM) else f"{title} · {FIRM}"
    d = e(plain(desc, 300))
    ld = f'<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>\n' if jsonld else ""
    return f'''<!DOCTYPE html>
<html lang="en-IN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{full}</title>{NOINDEX if private else ''}
<meta name="description" content="{d}">
<link rel="canonical" href="{SITE}{path}">
<meta property="og:type" content="{kind}">
<meta property="og:title" content="{full}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{SITE}{path}">
{f'<meta property="og:image" content="{SITE}{image}">' if image else ''}
<script>document.documentElement.className = 'js';</script>
<meta name="theme-color" content="#12355b">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&display=swap" rel="stylesheet">
<style>
{CSS}</style>
{ld}</head>
<body>
{nav(active, over)}
<main id="main">
{crumbs(trail)}
{body}
</main>
{footer()}
{GATE}
<script>
{JS}{TRACK}{extra_js}
</script>
</body>
</html>
'''


def phero(eyebrow, title, lede="", extra="", tone=None, narrow=False):
    """A page's banner. tone: an icon's name; the banner is then navy with that icon drawn large (no photographs: ICAI)."""
    mark = f'<span class="pmark">{icon(tone, 260)}</span>' if tone else ""
    return f'''<section class="phero{' tone' if tone else ''}">{mark}<div class="wrap{' narrow' if narrow else ''}">
  <p class="eyebrow">{eyebrow}</p><h1>{title}</h1>{f'<p class="lede">{lede}</p>' if lede else ''}{extra}
</div></section>'''


def head2(eyebrow, title, href=None, label=None):
    link = f'<a class="textlink" href="{href}">{label} {icon("arrow", 16)}</a>' if href else ""
    return f'<div class="sechead"><div><p class="eyebrow">{eyebrow}</p><h2>{title}</h2></div>{link}</div>'


# ------------------------------------------------------------------------------------------------ shared pieces

def person_card(p, small=False):
    return f'''<a class="person{' small' if small else ''}" href="/people/{p["slug"]}/">
  <span class="ph"><img src="/photos/{e(p["photo"])}" alt="{e(p["title"])}" loading="lazy" width="240" height="280"></span>
  <span class="pi"><strong>{e(p["title"])}</strong><span class="role">{e(p["role"])}</span>{'' if small or not p.get("experience") else f'<span class="yrs">{e(p["experience"])} of experience</span>'}</span>
</a>'''


def insight_card(m):
    d = date_of(m)
    return f'''<article class="icard" data-type="{e(m["type"])}" data-year="{d.year}" data-svcs="{e(" ".join(lst(m.get("services"))))}" data-text="{e((m["title"] + " " + m["summary"]).lower())}">
  <div class="cbody"><span class="gico">{icon(insight_icon(m), 22)}</span><p class="imeta"><span class="itype">{e(m["type"])}</span><time datetime="{d.isoformat()}">{nice(d)}</time></p>
  <h3><a href="/insights/{m["slug"]}/">{e(m["title"])}</a></h3>
  <p>{e(m["summary"])}</p></div>
</article>'''


def service_card(s):
    return (f'<a class="scard" href="/services/{s["slug"]}/"><span class="sico">{icon(s["icon"], 22)}</span>'
            f'<span class="cbody"><h3>{e(s["title"])}</h3>'
            f'<p>{e(s["summary"])}</p><span class="more">Read more {icon("arrow", 16)}</span></span></a>')


def sector_card(s):
    return (f'<a class="seccard" href="/sectors/{s["slug"]}/"><span class="smark">{icon(s["icon"], 150)}</span>'
            f'<span class="tcap">{icon(s["icon"], 26)}<h3>{e(s["title"])}</h3><p>{e(s["summary"])}</p></span></a>')


def office_card(o):
    lines = "<br>".join(e(x.strip()) for x in o["address"].split(";"))
    phone = f'<p><a href="{tel(o["phone"])}">{e(o["phone"])}</a></p>' if o.get("phone") else ""
    q = re.sub(r"\s+", "+", o["address"].replace(";", " ") + " " + o["title"])
    return (f'<div class="office" id="{o["slug"]}"><p class="otype">{e(o["kind"])}</p><h3>{e(o["title"])}</h3><p>{lines}</p>{phone}'
            f'<p><a class="maplink" href="https://www.google.com/maps/search/?api=1&amp;query={e(q)}" rel="noopener" target="_blank">{icon("pin", 16)} Map</a></p></div>')


def related_insights(match, n=3):
    items = [m for m in INSIGHTS if match(m)][:n]
    if not items:
        return ""
    return (f'<section class="sec alt"><div class="wrap">{head2("Insights", "Related insights", "/insights/", "All insights")}'
            f'<div class="icards">{"".join(insight_card(m) for m in items)}</div></div></section>')


SPECIAL = ("how the work is done", "who it is for", "frequently asked questions")


def faq_html(text):
    """'### Question' followed by its answer, shown as <details> that open without JavaScript."""
    parts = re.split(r"^### +(.+)$", text, flags=re.M)
    return "".join(f'<details class="faq"><summary>{inline(parts[k].strip())}<span class="chev" aria-hidden="true"></span></summary><div class="prose">{md(parts[k + 1])}</div></details>'
                   for k in range(1, len(parts), 2))


def section_of(body, name):
    return next((b for h, b in sections(body)[1] if h.lower() == name.lower()), "")


# ------------------------------------------------------------------------------------------------ pages

def home():
    intro, _ = sections(FIRMF["body"])
    facts = "".join(f'<div class="fact"><b data-count="{e(n)}">{e(n)}</b><span>{e(l)}</span></div>' for n, l in FACTS)
    latest = "".join(insight_card(m) for m in INSIGHTS[:3])
    steps = re.findall(r"^\d+\.\s+\*\*(.+?)\*\*\s*(.*)$", section_of(FIRMF["body"], "How an engagement runs"), flags=re.M)
    steps_html = "".join(f'<li><b>{e(t.rstrip("."))}</b><span>{inline(x)}</span></li>' for t, x in steps)
    n = len(OPENINGS)
    careers = f"{n} current opening{'' if n == 1 else 's'}, and articleship" if n else "Articleship and positions for qualified professionals"
    reg = f'<p class="wrap reg">{REG}</p>' if REG else ""
    side = updates_side()
    parts = [f'''<section class="hero">
  <div class="hbg" aria-hidden="true"></div>
  <div class="wrap hgrid side{' two' if side else ''}"><div class="hin">
    <p class="eyebrow">Chartered Accountants · established {e(FIRMF["established"])}</p>
    <h1>{FIRM}</h1>
    <p class="lede">{inline(FIRMF["lede"])}</p>
    <p class="btns"><a class="btn gold" href="/services/">Practice areas</a><a class="btn ghost light" href="/contact/">Contact the firm</a></p>
  </div>{due_side()}{side}</div>
  <a class="cue" href="#firm" aria-label="Scroll to the firm"><span></span></a>
</section>

<section class="factband" id="firm"><div class="wrap facts">{facts}</div>{reg}</section>

<section class="sec"><div class="wrap two firmrow">
  <div><p class="eyebrow">The firm</p><h2>{e(FIRMF["about_heading"])}</h2></div>
  <div><div class="prose lead">{md(intro)}</div>
    <p class="btns"><a class="btn" href="/about/">About the firm</a><a class="btn ghost" href="/people/">Partners and team</a></p></div>
</div></section>

<section class="sec alt"><div class="wrap">
  {head2("Services", "Practice areas", "/services/", "All services")}
  <div class="scards">{"".join(service_card(s) for s in SERVICES)}</div>
</div></section>''']
    if steps:
        parts.append(f'''<section class="sec steps"><div class="wrap">
  <p class="eyebrow">How the firm works</p><h2>How an engagement runs</h2>
  <ol class="stepline">{steps_html}</ol>
</div></section>''')
    parts.append(f'''<section class="sec"><div class="wrap">
  {head2("Sectors", "Sectors the firm works in", "/sectors/", "All sectors")}
  <div class="seccards">{"".join(sector_card(s) for s in SECTORS)}</div>
</div></section>

<section class="sec alt"><div class="wrap">
  {head2("G A R P Team", "Partners", "/people/", "All people")}
  <div class="people">{"".join(person_card(p) for p in PARTNERS)}</div>
</div></section>''')
    if latest:
        parts.append(f'''<section class="sec"><div class="wrap">
  {head2("Insights", "Recent insights", "/insights/", "All insights")}
  <div class="icards">{latest}</div>
</div></section>''')
    parts.append(f'''<section class="sec alt"><div class="wrap">
  {head2("Offices", f"{len(OFFICES)} offices", "/contact/", "Contact and offices")}
  <div class="offices">{"".join(office_card(o) for o in OFFICES)}</div>
</div></section>

<section class="sec band"><div class="wrap bandgrid">
  <div>{icon("cal", 28)}<h2>Compliance calendar</h2><p>Monthly, quarterly and annual due dates under income tax, GST, labour laws and company law, month by month, to add to your own calendar.</p>
    <p><a class="btn gold" href="/compliance-calendar/">Open the calendar</a></p></div>
  <div>{icon("building", 28)}<h2>Careers and articleship</h2><p>{careers} in the firm's offices.</p>
    <p><a class="btn ghost light" href="/careers/">Careers</a></p></div>
</div></section>''')
    ld = {"@context": "https://schema.org", "@type": "AccountingService", "name": FIRM_TEXT, "url": SITE + "/",
          "email": FIRMF["email"], "telephone": FIRMF["phone"], "foundingDate": FIRMF["established"],
          "address": {"@type": "PostalAddress", "streetAddress": OFFICES[0]["address"].replace(";", ","), "addressCountry": "IN"}}
    return page("/", f"{FIRM} · Chartered Accountants", FIRMF["lede"], "\n\n".join(parts), active="/", jsonld=ld, over=True,
                extra_js=calendar_js("comingdue.js"))


GLANCE_ICONS = {"offices": "pin", "audit": "audit", "partner-led engagements": "building", "representation": "bank",
                "systems": "screen", "reconciliations": "mis"}
SPLIT_OUT = ("the practice at a glance", "how an engagement runs")   # drawn as cards and a timeline, not as text


def glance_cards(text):
    """'### Heading', a line, then a list: one card each (content/firm.md, 'The practice at a glance')."""
    parts = re.split(r"^### +(.+)$", text, flags=re.M)
    out = []
    for k in range(1, len(parts), 2):
        h, b = parts[k].strip(), parts[k + 1].strip()
        out.append(f'<div class="gcard"><span class="gico">{icon(GLANCE_ICONS.get(h.lower(), "arrow"), 24)}</span>'
                   f'<h3>{e(h)}</h3>{md(b)}</div>')
    return "".join(out)


def peer_card():
    """The peer review certificate as on the profile; only while it is valid (as registration())."""
    if not FIRMF.get("peer_review_certificate") or TODAY > date_of(FIRMF, "peer_review_valid_until"):
        return ""
    eff = f'<div><dt>Effective</dt><dd>{nice(date_of(FIRMF, "peer_review_effective"))}</dd></div>' if FIRMF.get("peer_review_effective") else ""
    return f'''<div class="peer"><div><p class="eyebrow">Peer review</p><h2>Peer reviewed by the Peer Review Board of ICAI</h2></div>
  <dl><div><dt>Certificate No.</dt><dd>{e(FIRMF["peer_review_certificate"])}</dd></div><div><dt>Review period</dt><dd>{e(FIRMF.get("peer_review_period", ""))}</dd></div>
  <div><dt>Valid until</dt><dd>{nice(date_of(FIRMF, "peer_review_valid_until"))}</dd></div>{eff}</dl></div>'''


def about():
    intro, secs = sections(FIRMF["body"])
    blocks = "".join(f'<section class="block"><h2>{e(h)}</h2>{md(b)}</section>' for h, b in secs if h.lower() not in SPLIT_OUT)
    glance = section_of(FIRMF["body"], "The practice at a glance")
    steps = re.findall(r"^\d+\.\s+\*\*(.+?)\*\*\s*(.*)$", section_of(FIRMF["body"], "How an engagement runs"), flags=re.M)
    steps_html = "".join(f'<li><b>{e(t.rstrip("."))}</b><span>{inline(x)}</span></li>' for t, x in steps)
    areas = "".join(f'''<a class="pa" href="/services/{s["slug"]}/"><span class="gico">{icon(s["icon"], 24)}</span>
  <h3>{e(s["title"])}</h3><p>{e(s["summary"])}</p>
  <ul>{"".join(f"<li>{e(h)}</li>" for h, _ in sections(s["body"])[1] if h.lower() not in SPECIAL)}</ul></a>''' for s in SERVICES)
    team = [p for p in PEOPLE if p not in PARTNERS]
    # The intro's first paragraph only: its second (partner-led) and the figures are already in the cards below.
    first = intro.split("\n\n")[0]
    body = phero("About the firm", e(FIRMF["about_heading"]), inline(FIRMF["lede"]), tone="building") + (f'''
<section class="sec alt"><div class="wrap">
  <p class="eyebrow">The firm</p><h2>The practice at a glance</h2>
  <div class="prose lead gintro">{md(first)}</div>
  <div class="gcards">{glance_cards(glance)}</div>
  {peer_card()}
</div></section>
''' if glance else "") + f'''<section class="sec"><div class="wrap">
  {head2("Services", "What the firm does", "/services/", "All services")}
  <div class="pas">{areas}</div>
</div></section>
''' + (f'''<section class="sec steps"><div class="wrap">
  <p class="eyebrow">How the firm works</p><h2>How an engagement runs</h2>
  <ol class="stepline">{steps_html}</ol>
</div></section>
''' if steps else "") + f'''<section class="sec"><div class="wrap narrow prose">{blocks}</div></section>
<section class="sec alt"><div class="wrap">{head2("G A R P Team", "Partners", "/people/", "All people")}
  <div class="people">{"".join(person_card(p) for p in PARTNERS)}</div>
  {f'<h2 class="h2b">The team</h2><div class="people">{"".join(person_card(p) for p in team)}</div>' if team else ""}</div></section>
<section class="sec"><div class="wrap">{head2("Offices", "Where the firm works", "/contact/", "Contact")}
  <div class="offices">{"".join(office_card(o) for o in OFFICES)}</div></div></section>'''
    return page("/about/", "About the firm", FIRMF["lede"], body, active="/about/", trail=[("About", None)])


def services_index():
    rows = "".join(f'''<section class="srow"><a class="sico" href="/services/{s["slug"]}/">{icon(s["icon"], 28)}</a>
  <div><h2><a href="/services/{s["slug"]}/">{e(s["title"])}</a></h2><p>{e(s["summary"])}</p>
  <ul class="chips">{"".join(f'<li><a href="/services/{s["slug"]}/#{slugify(h)}">{e(h)}</a></li>' for h, _ in sections(s["body"])[1] if h.lower() not in SPECIAL)}</ul></div></section>'''
                   for s in SERVICES)
    body = phero("Services", "Practice areas", f"The firm's work falls into {len(SERVICES)} practice areas. Each page lists the services within it, how the work is done, who it is for and the partners responsible.", tone="audit") + f'''
<section class="sec"><div class="wrap srows">{rows}</div></section>'''
    return page("/services/", "Services", f"Practice areas of {FIRM_TEXT}: " + ", ".join(s["title"] for s in SERVICES) + ".",
                body, active="/services/", trail=[("Services", None)])


def service_page(s):
    intro, secs = sections(s["body"])
    subs = [(h, b) for h, b in secs if h.lower() not in SPECIAL]
    faq = faq_html(section_of(s["body"], "Frequently asked questions"))
    how, who = section_of(s["body"], "How the work is done"), section_of(s["body"], "Who it is for")
    toc = "".join(f'<li><a href="#{slugify(h)}">{e(h)}</a></li>' for h, _ in subs)
    if how:
        toc += '<li><a href="#how-the-work-is-done">How the work is done</a></li>'
    if faq:
        toc += '<li><a href="#faq">Frequently asked questions</a></li>'
    cards = "".join(f'<section class="sub" id="{slugify(h)}"><h3>{e(h)}</h3>{md(b)}</section>' for h, b in subs)
    contacts = [PPL[c] for c in lst(s.get("contacts"))]
    sectors = [SEC[x] for x in lst(s.get("sectors"))]
    others = [x for x in SERVICES if x is not s]
    body = phero('<a href="/services/">Services</a>', e(s["title"]), e(s["summary"]), tone=s["icon"]) + f'''
<section class="sec"><div class="wrap withside">
  <div>
    <div class="prose lead">{md(intro)}</div>
    <h2 class="h2b">What the work covers</h2>
    <div class="subs">{cards}</div>
    {f'<section class="block" id="how-the-work-is-done"><h2>How the work is done</h2><div class="prose">{md(how)}</div></section>' if how else ''}
    {f'<section class="block"><h2>Who it is for</h2><div class="prose">{md(who)}</div></section>' if who else ''}
    {f'<section class="block" id="faq"><h2>Frequently asked questions</h2>{faq}</section>' if faq else ''}
  </div>
  <aside class="side"><div class="panel sticky"><h3>On this page</h3><ul class="toc">{toc}</ul>
    {f'<h3>Partners responsible</h3><div class="contacts">{"".join(person_card(p, True) for p in contacts)}</div>' if contacts else ''}
    <p><a class="btn full" href="/contact/?topic={e(s["title"])}">Write to the firm</a></p></div></aside>
</div></section>
''' + (f'''<section class="sec alt"><div class="wrap"><p class="eyebrow">Sectors</p><h2>Sectors where this work is common</h2>
  <div class="seccards">{"".join(sector_card(x) for x in sectors)}</div></div></section>''' if sectors else "") + \
        related_insights(lambda m: s["slug"] in lst(m.get("services"))) + f'''
<section class="sec"><div class="wrap"><p class="eyebrow">Services</p><h2>Other practice areas</h2>
  <ul class="chips big">{"".join(f'<li><a href="/services/{x["slug"]}/">{e(x["title"])}</a></li>' for x in others)}</ul></div></section>'''
    ld = {"@context": "https://schema.org", "@type": "Service", "name": s["title"], "description": s["summary"],
          "provider": {"@type": "AccountingService", "name": FIRM_TEXT, "url": SITE + "/"}}
    return page(f"/services/{s['slug']}/", s["title"], s["summary"] + " " + plain(intro, 200), body,
                active="/services/", trail=[("Services", "/services/"), (s["title"], None)], jsonld=ld)


def sectors_index():
    body = phero("Sectors", "Sectors the firm works in", "The firm's work is organised by service, but what a business needs depends on its sector. These pages describe the work the firm does in each.", tone="factory") + f'''
<section class="sec"><div class="wrap"><div class="seccards big">{"".join(sector_card(s) for s in SECTORS)}</div></div></section>'''
    return page("/sectors/", "Sectors", f"Sectors {FIRM_TEXT} works in: " + ", ".join(s["title"] for s in SECTORS) + ".",
                body, active="/sectors/", trail=[("Sectors", None)])


def sector_page(s):
    intro, secs = sections(s["body"])
    blocks = "".join(f'<section class="block"><h2>{e(h)}</h2>{md(b)}</section>' for h, b in secs)
    svcs = [SVC[x] for x in lst(s.get("services"))]
    contacts = [PPL[c] for c in lst(s.get("contacts"))]
    svc_list = "".join(f'<li><a href="/services/{x["slug"]}/">{e(x["title"])}</a></li>' for x in svcs)
    body = phero('<a href="/sectors/">Sectors</a>', e(s["title"]), e(s["summary"]), tone=s["icon"]) + f'''
<section class="sec"><div class="wrap withside">
  <div class="prose">{md(intro)}{blocks}</div>
  <aside class="side"><div class="panel sticky">
    {f'<h3>Practice areas</h3><ul class="toc">{svc_list}</ul>' if svcs else ''}
    {f'<h3>Partners responsible</h3><div class="contacts">{"".join(person_card(p, True) for p in contacts)}</div>' if contacts else ''}
    <p><a class="btn full" href="/contact/?topic={e(s["title"])}">Write to the firm</a></p></div></aside>
</div></section>
''' + related_insights(lambda m: s["slug"] in lst(m.get("sectors")) or bool(set(lst(m.get("services"))) & set(lst(s.get("services")))))
    return page(f"/sectors/{s['slug']}/", s["title"], s["summary"] + " " + plain(intro, 200), body,
                active="/sectors/", trail=[("Sectors", "/sectors/"), (s["title"], None)])


def people_index():
    body = phero("G A R P Team", "Partners and team", f"{len(PARTNERS)} partners lead the firm's engagements, with a team in audit, tax, finance, company law and advisory. Open a profile for areas of work and the practice areas each person leads.", tone="building") + f'''
<section class="sec"><div class="wrap"><h2>Partners</h2><div class="people">{"".join(person_card(p) for p in PARTNERS)}</div>
<h2 class="h2b">Team</h2><div class="people">{"".join(person_card(p) for p in TEAM)}</div>{'<p class="btns"><a class="btn ghost" href="/events/">Professional events</a></p>' if EVENTS else ''}</div></section>'''
    return page("/people/", "G A R P Team", f"Partners and team of {FIRM_TEXT}.", body, active="/people/", trail=[("G A R P Team", None)])


def person_page(p):
    svcs = [x for x in SERVICES if p["slug"] in lst(x.get("contacts"))]
    quals = lst(p.get("qualifications"))
    by = [m for m in INSIGHTS if m.get("author") == p["slug"]][:3]
    partner = p in PARTNERS
    facts = "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in (
        ("Experience", e(p.get("experience", ""))), ("Qualifications", e(", ".join(quals))), ("Office", e(p.get("office", ""))),
        ("Practice areas", ", ".join(f'<a href="/services/{x["slug"]}/">{e(x["title"])}</a>' for x in svcs))) if v)
    body = f'''<section class="phero person-hero"><div class="wrap phgrid">
  <div class="bigph"><img src="/photos/{e(p["photo"])}" alt="{e(p["title"])}" width="320" height="373"></div>
  <div><p class="eyebrow"><a href="/people/">{'Partner' if partner else 'Team'}</a></p><h1>{e(p["title"])}</h1>
    <p class="lede">{e(p["role"])}</p><dl class="pfacts">{facts}</dl>
    <p><a class="btn" href="/contact/?topic={e(p["title"])}">Write to the firm</a></p></div>
</div></section>
<section class="sec"><div class="wrap"><div class="prose">{md(p["body"])}</div></div></section>
''' + (f'''<section class="sec alt"><div class="wrap"><h2>Insights by {e(p["title"])}</h2><div class="icards">{"".join(insight_card(m) for m in by)}</div></div></section>''' if by else "") + f'''
<section class="sec"><div class="wrap"><h2>{'Other partners' if partner else 'Partners'}</h2>
  <div class="people">{"".join(person_card(x, True) for x in PARTNERS if x is not p)}</div></div></section>'''
    ld = {"@context": "https://schema.org", "@type": "Person", "name": p["title"], "jobTitle": p["role"],
          "worksFor": {"@type": "AccountingService", "name": FIRM_TEXT}, "image": f"{SITE}/photos/{p['photo']}"}
    return page(f"/people/{p['slug']}/", p["title"], f"{p['title']}, {p['role']}, {FIRM_TEXT}. " + plain(p["body"], 200), body,
                active="/people/", trail=[("G A R P Team", "/people/"), (p["title"], None)], jsonld=ld, kind="profile")


# ------------------------------------------------------------------------------------------------ official updates

UPDATES = json.loads((CONTENT / "updates.json").read_text()) if (CONTENT / "updates.json").exists() else {"sources": {}}
UPD_ICONS = {"income-tax": "tax", "gst": "bank"}


def upd_date(d):
    """2026-12-07 -> 7 Dec 2026; 2026-10 (a month only) -> Oct 2026."""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d or ""):
        x = datetime.date.fromisoformat(d)
        return f"{x.day} {x:%b %Y}"
    if re.fullmatch(r"\d{4}-\d{2}", d or ""):
        return datetime.date(int(d[:4]), int(d[5:]), 1).strftime("%b %Y")
    return ""


def updates_panel(n=5, heading=True):
    """'Latest from the tax departments': the newest official headlines per source (tools/updates.py, daily)."""
    cols = []
    for key, s in UPDATES.get("sources", {}).items():
        if not s.get("items"):
            continue
        lis = "".join(f'''<li><time{f' datetime="{e(i["date"])}"' if i.get("date") else ""}>{e(upd_date(i.get("date", "")))}</time>
      <a href="{e(i["url"])}" target="_blank" rel="noopener noreferrer">{e(i["title"])}</a></li>''' for i in s["items"][:n])
        when = upd_date(s.get("collected", "")) if s.get("error") else ""   # said only when today's read failed, so the
                                                                            # pages change only when a headline does
        cols.append(f'''<div class="ucol"><h3><span class="gico">{icon(UPD_ICONS.get(key, "arrow"), 20)}</span>{e(s["label"])}</h3>
    <ul class="ulist">{lis}</ul>
    <p class="usrc">From <a href="{e(s["page"])}" target="_blank" rel="noopener noreferrer">{e(s["name"])}</a>{f"; could not be read today, these are as collected on {when}" if when else ""}.</p></div>''')
    if not cols:
        return ""
    head = head2("Official updates", "Latest from the tax departments") if heading else ""
    return f'''{head}
  <div class="ucols">{"".join(cols)}</div>
  <p class="small unote">Headlines as published by the government departments, collected every morning; each links to the official text. They are reproduced for information only: read the notification itself before acting on it. The firm's own notes on changes that matter are under <a href="/insights/">Insights</a>.</p>'''


def updates_side(n=12):
    """The home page's right-hand 'Latest updates' panel (2026-12-15): the newest official headlines of every source in one
    list, newest first, each tagged with its source; the list scrolls slowly and stops under the pointer or the keyboard.
    The full panel, source by source, is on /insights/#official."""
    srcs = [(k, s) for k, s in UPDATES.get("sources", {}).items() if s.get("items")]
    items = [(i.get("date", ""), k, s, i) for k, s in srcs for i in s["items"]]
    if not items:
        return ""
    items.sort(key=lambda x: x[0], reverse=True)
    def li(d, k, s, i, hide=False):
        t = ' tabindex="-1"' if hide else ""
        dt = f' datetime="{e(d)}"' if d else ""
        return (f'<li><span class="utag u-{e(k)}">{e(s["label"])}</span>'
                f'<time{dt}>{e(upd_date(d))}</time>'
                f'<a href="{e(i["url"])}" target="_blank" rel="noopener noreferrer"{t}>{e(i["title"])}</a></li>')
    first = "".join(li(*x) for x in items[:n])
    again = "".join(li(*x, hide=True) for x in items[:n])
    names = " and ".join(f'<a href="{e(s["page"])}" target="_blank" rel="noopener noreferrer">{e(s["name"])}</a>' for _, s in srcs)
    return f'''<aside class="uside" aria-labelledby="uside-h">
    <p class="uhead"><b id="uside-h">Latest updates</b><span>Income tax · GST</span></p>
    <div class="uwin" tabindex="0" aria-label="Latest official headlines; the list scrolls, hover or focus to stop it">
      <div class="utrack"><ul class="ufeed">{first}</ul><ul class="ufeed" aria-hidden="true">{again}</ul></div>
    </div>
    <p class="ufoot">From {names}. <a href="/insights/#official">All updates</a></p>
  </aside>'''


def due_side():
    """The home page's 'Coming due' panel beside 'Latest updates' (2026-12-22): the next due dates from today, drawn in
    the browser by tools/comingdue.js from the calendar's data, with the extension labels of the daily watch."""
    return """<aside class="uside dside" aria-labelledby="dside-h">
    <p class="uhead"><b id="dside-h">Coming due</b><span>Compliance calendar</span></p>
    <div id="cdue"><p class="dfall">Monthly, quarterly and annual due dates under income tax, GST, PF and ESI and company law.</p></div>
    <p class="ufoot">Extensions read daily from official notices; check the notice before relying on a date. <a href="/compliance-calendar/">Full calendar</a></p>
  </aside>"""


def insights_index():
    types = sorted({m["type"] for m in INSIGHTS})
    years = sorted({date_of(m).year for m in INSIGHTS}, reverse=True)
    used = [s for s in SERVICES if any(s["slug"] in lst(m.get("services")) for m in INSIGHTS)]
    body = phero("Insights", "Insights", "Notes by the firm on tax, GST, audit, company law and finance: what changed, who it affects and what to do about it. General information, not advice on any particular case.", tone="mis") + f'''
<section class="sec"><div class="wrap">
  <form class="filters" role="search" onsubmit="return false">
    <label><span>Search</span><input type="search" id="iq" placeholder="Search insights"></label>
    <label><span>Type</span><select id="itype"><option value="">All types</option>{"".join(f"<option>{e(t)}</option>" for t in types)}</select></label>
    <label><span>Practice area</span><select id="isvc"><option value="">All practice areas</option>{"".join(f'<option value="{s["slug"]}">{e(s["title"])}</option>' for s in used)}</select></label>
    <label><span>Year</span><select id="iyear"><option value="">All years</option>{"".join(f"<option>{y}</option>" for y in years)}</select></label>
  </form>
  <p class="small" id="icount" aria-live="polite">{len(INSIGHTS)} insight{'' if len(INSIGHTS) == 1 else 's'}</p>
  <div class="icards list" id="ilist">{"".join(insight_card(m) for m in INSIGHTS) or '<p>No insights yet.</p>'}</div>
  <p class="empty" id="iempty" hidden>Nothing matches. Clear a filter or try other words.</p>
</div></section>''' + (f'''
<section class="sec alt updates" id="official"><div class="wrap">
  {updates_panel(8)}
</div></section>''' if UPDATES.get("sources") else "")
    return page("/insights/", "Insights", f"Notes on tax, GST, audit, company law and finance from {FIRM_TEXT}.", body,
                active="/insights/", trail=[("Insights", None)], extra_js=(TOOLS / "insights.js").read_text())


def insight_page(m):
    d = date_of(m)
    as_of = date_of(m, "updated") if m.get("updated") else d
    author = PPL.get(m.get("author", ""))
    svcs = [SVC[x] for x in lst(m.get("services"))]
    mins = max(1, round(len(plain(m["body"]).split()) / 200))
    updated = f' · updated <time datetime="{as_of.isoformat()}">{nice(as_of)}</time>' if m.get("updated") else ""
    more = [x for x in INSIGHTS if x is not m and set(lst(x.get("services"))) & set(lst(m.get("services")))][:3] \
        or [x for x in INSIGHTS if x is not m][:3]
    url = f"{SITE}/insights/{m['slug']}/"
    share = (f'<a href="mailto:?subject={e(m["title"])}&amp;body={e(url)}">E-mail</a>'
             f'<button type="button" class="copylink" data-url="{e(url)}">Copy link</button>')
    by = f'<a href="/people/{author["slug"]}/">{e(author["title"])}</a>' if author else FIRM
    banner = phero(f'<a href="/insights/">Insights</a> · {e(m["type"])}', e(m["title"]), e(m["summary"]),
                   f'<p class="ameta"><time datetime="{d.isoformat()}">{nice(d)}</time>{updated} · {mins} min read · {by}</p>',
                   tone=insight_icon(m), narrow=True)
    body = f'''<article>
{banner}
<section class="sec"><div class="wrap narrow prose article">
{md(m["body"])}
<p class="disclaimer">This note is general information on the law as it stood on {nice(as_of)}. It is not advice on any particular case. Rules, forms and dates change: check the current position, or <a href="/contact/">write to the firm</a>, before acting on it.</p>
<div class="share"><span>Share</span>{share}</div>
{f'<p class="tags">{"".join(f"""<a href="/services/{x["slug"]}/">{e(x["title"])}</a>""" for x in svcs)}</p>' if svcs else ''}
</div></section>
</article>
''' + (f'<section class="sec alt"><div class="wrap"><h2>More insights</h2><div class="icards">{"".join(insight_card(x) for x in more)}</div></div></section>' if more else "")
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": m["title"], "description": m["summary"],
          "datePublished": d.isoformat(), "dateModified": as_of.isoformat(),
          "author": {"@type": "Person", "name": author["title"]} if author else {"@type": "Organization", "name": FIRM_TEXT},
          "publisher": {"@type": "Organization", "name": FIRM_TEXT}, "mainEntityOfPage": url}
    return page(f"/insights/{m['slug']}/", m["title"], m["summary"], body, active="/insights/",
                trail=[("Insights", "/insights/"), (m["title"], None)], jsonld=ld, kind="article")


def careers_page():
    cp = parse(CONTENT / "careers.md")
    intro, secs = sections(cp["body"])
    blocks = "".join(f'<section class="block"><h2>{e(h)}</h2>{md(b)}</section>' for h, b in secs)
    offices = sorted({o for m in OPENINGS for o in lst(m["office"])})
    kinds = sorted({m["kind"] for m in OPENINGS})
    mail = FIRMF["careers_email"]

    def job(m):
        subj = f"Application: {m['title']} ({m['office']})"
        closes = f' · apply by {nice(date_of(m, "closes"))}' if m.get("closes") else ""
        exp = f" · {e(m['experience'])}" if m.get("experience") else ""
        return f'''<details class="job" data-office="{e(" ".join(lst(m["office"])))}" data-kind="{e(m["kind"])}" id="{m["slug"]}">
  <summary><span class="jt"><strong>{e(m["title"])}</strong><em>{e(m["kind"])} · {e(m["office"])}{exp}</em></span><span class="jd">Posted {nice(date_of(m, "posted"))}{closes}</span><span class="chev" aria-hidden="true"></span></summary>
  <div class="prose">{md(m["body"])}
  <p><a class="btn" href="mailto:{e(mail)}?subject={e(subj)}">Apply by e-mail</a></p>
  <p class="small">Attach your CV, and say which office you prefer and when you could join.</p></div>
</details>'''
    jobs = "".join(job(m) for m in OPENINGS) or '<p class="panel">No positions are open just now. Applications for articleship are welcome at any time.</p>'
    filt = (f'''<form class="filters" onsubmit="return false"><label><span>Office</span><select id="joffice"><option value="">All offices</option>{"".join(f"<option>{e(o)}</option>" for o in offices)}</select></label>
<label><span>Type</span><select id="jkind"><option value="">All</option>{"".join(f"<option>{e(k)}</option>" for k in kinds)}</select></label></form>''' if len(OPENINGS) > 2 else "")
    js = '''
(function () {
  var h = location.hash && document.querySelector('details.job' + location.hash); if (h) h.open = true;
  var o = document.getElementById('joffice'), k = document.getElementById('jkind'); if (!o) return;
  function f() { document.querySelectorAll('.job').forEach(function (j) {
    j.hidden = (o.value && (' ' + j.dataset.office + ' ').indexOf(' ' + o.value + ' ') < 0) || (k.value && j.dataset.kind !== k.value); }); }
  o.onchange = k.onchange = f;
})();'''
    body = phero("Careers", "Careers and articleship", inline(plain(intro, 320)), tone="building") + f'''
<section class="sec"><div class="wrap withside">
  <div><h2>Current openings</h2>{filt}<div class="jobs">{jobs}</div>
    <div class="prose">{blocks}</div></div>
  <aside class="side"><div class="panel sticky"><h3>How to apply</h3><p>E-mail your CV to <a href="mailto:{e(mail)}">{e(mail)}</a> with the position, or “Articleship”, in the subject, and the office you prefer.</p>
    <p class="small">The firm charges no fee for an application or an interview and does not recruit through agents who ask candidates for money.</p></div></aside>
</div></section>'''
    return page("/careers/", "Careers and articleship", f"Openings and articleship at {FIRM_TEXT}.", body,
                active="/careers/", trail=[("Careers", None)], extra_js=js)


def calendar_rows():
    rows = []
    for line in CALENDAR["body"].split("\n## Extensions", 1)[0].splitlines():
        if not line.strip().startswith("|"):
            continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        if len(c) != 5 or c[0].lower() == "months" or all(re.fullmatch(r":?-+:?", x) for x in c):
            continue
        if not c[1].isdigit():
            raise SystemExit(f"{CALENDAR['file']}: day '{c[1]}' must be a number ({line.strip()})")
        rows.append({"m": c[0], "d": int(c[1]), "w": c[2], "l": c[3], "a": c[4]})
    return rows


def calendar_extensions():
    """The 'Extensions' table at the end of content/compliance-calendar.md: due dates extended by a notice and confirmed
    by the firm (the daily job adds a row; it is live once the pull request is merged). Each row's 'What falls due' must
    be a row of the main table and its due date one of that row's dates."""
    if "\n## Extensions" not in CALENDAR["body"]:
        return []
    rows = {r["w"]: r for r in calendar_rows()}
    out = []
    for line in CALENDAR["body"].split("\n## Extensions", 1)[1].splitlines():
        c = [x.strip() for x in line.strip().strip("|").split("|")] if line.strip().startswith("|") else []
        if len(c) != 5 or c[0].lower() == "due date" or all(re.fullmatch(r":?-+:?", x) for x in c):
            continue
        try:
            due, to = datetime.date.fromisoformat(c[0]), datetime.date.fromisoformat(c[2])
        except ValueError:
            raise SystemExit(f"{CALENDAR['file']}: Extensions: dates are written like 2026-12-31 ({line.strip()})")
        r = rows.get(c[1])
        if not r:
            raise SystemExit(f"{CALENDAR['file']}: Extensions: '{c[1]}' is not a row of the calendar's table (copy it exactly)")
        last = ((due.replace(day=1) + datetime.timedelta(days=32)).replace(day=1) - datetime.timedelta(days=1)).day
        if not (r["m"] == "Every month" or f"{due:%b}" in lst(r["m"])) or due.day != min(r["d"], last):
            raise SystemExit(f"{CALENDAR['file']}: Extensions: {c[0]} is not a due date of '{c[1]}'")
        if to <= due or not c[4].startswith("https://"):
            raise SystemExit(f"{CALENDAR['file']}: Extensions: the new date must be after {c[0]} and the link an https address ({line.strip()})")
        out.append({"w": c[1], "due": c[0], "to": c[2], "n": c[3], "u": c[4]})
    return out


def calendar_watch():
    """What the daily job found (content/updates.json, 'watch'): notices that extend a due date but are not in the
    Extensions table — no clear new date, or only for some taxpayers — shown as a flag on that date, with the link."""
    w = UPDATES.get("watch", {})
    have = {(x["w"], x["due"]) for x in calendar_extensions()}
    names = {r["w"] for r in calendar_rows()}
    flags = [{"w": x["w"], "due": x["due"], "to": x.get("to", ""), "some": bool(x.get("partial")), "src": x["source"],
              "on": x["notice"], "t": x["title"], "u": x["url"]}
             for x in w.get("notices", []) if x["w"] in names and (x["w"], x["due"]) not in have
             and x["due"] >= (TODAY - datetime.timedelta(days=31)).isoformat()]
    return flags, w.get("checked", {})


LINK_ICONS = {"income tax": "tax", "gst, customs and foreign trade": "cart", "provident fund, esi and labour": "accounting",
              "company law and insolvency": "corporate", "regulators": "bank", "msme and business": "factory",
              "professional bodies": "building"}
LINK_LINE = re.compile(r"^- \[(.+?)\]\((https://[^)\s]+)\):?\s*(.*)$")


def link_groups():
    """content/useful-links.md: [(group, [(name, url, what), ...])]. Only https addresses."""
    out = []
    for h, b in sections(LINKS["body"])[1]:
        items = []
        for line in b.splitlines():
            if line.strip():
                m = LINK_LINE.match(line.strip())
                if not m:
                    raise SystemExit(f"content/useful-links.md: not a '- [Name](https://...): what' line: {line}")
                items.append(m.groups())
        out.append((h, items))
    return out


def events_page():
    """Professional events and their photographs (ICAI, para 3.3.9). Built only when content/events/ has an event."""
    def one(m):
        d = date_of(m)
        who = PPL.get(m.get("speaker", "")) if m["basis"] == "lecture" else None
        basis = f'Lecture by <a href="/people/{who["slug"]}/">{e(who["title"])}</a>' if who else "Organised by the firm"
        pics = "".join(f'''<li><a href="/photos/events/{e(f)}"><img src="/photos/events/{e(f)}" alt="{e(c)}" loading="lazy" width="{w}" height="{h}"></a><p>{e(c)}</p></li>'''
                       for f, c, w, h in event_photos(m))
        return f'''<section class="ev" id="{m["slug"]}"><h2>{e(m["title"])}</h2>
  <p class="evmeta"><time datetime="{d.isoformat()}">{nice(d)}</time> · {e(m["place"])} · {basis}</p>
  <p class="evsum">{e(m["summary"])}</p><ul class="evg">{pics}</ul></section>'''
    body = "<style>\n" + (TOOLS / "events.css").read_text() + "</style>\n" + phero(
        "Professional events", "Professional events", "Photographs of professional events organised by the firm, and of events where its partners gave a lecture.", tone="cal") + f'''
<section class="sec"><div class="wrap evs">{"".join(one(m) for m in EVENTS)}</div></section>
<dialog class="evbox" id="evbox" aria-label="Photograph"><figure><img alt=""><figcaption></figcaption></figure>
  <button type="button" class="evx" aria-label="Close">&times;</button><button type="button" class="evp" aria-label="Previous photograph">&lsaquo;</button><button type="button" class="evn" aria-label="Next photograph">&rsaquo;</button></dialog>'''
    return page("/events/", "Professional events", f"Professional events organised by {FIRM_TEXT}, and lectures by its partners.", body,
                active="/events/", trail=[("Professional events", None)], extra_js=strip_notes((TOOLS / "events.js").read_text()))


def checklist_stamp(m):
    """What a checklist's PDF was made from; tools/checklist_pdf.py writes it into the PDF's keywords."""
    return "src-" + hashlib.sha256("\n".join((m["title"], m["summary"], m["checked"], m["body"])).encode()).hexdigest()[:16]


def checklist_pdf(m):
    """The address and size in KB of a checklist's PDF. Stops the build if it was not made from the present text."""
    f = PUB / "files" / f"{m['slug']}.pdf"
    if not f.exists() or checklist_stamp(m).encode() not in f.read_bytes():
        raise SystemExit(f"{m['file']}: public/files/{f.name} is missing or older than the text: run python3 tools/checklist_pdf.py")
    return f"/files/{f.name}", max(1, round(f.stat().st_size / 1024))


def checklist_note(m):
    """The closing note of a checklist: a registration is applied for, a procedure is worked to."""
    if m["group"] == "registrations":
        return "The officer or portal may ask for more. Confirm the current form, fee and limit on the official portal before applying."
    return "A general working procedure: add or leave out steps to suit the entity. Confirm the current form, due date and limit on the official portal before filing."


def downloads_index():
    def row(m):
        return f'''<li><span class="sico">{icon(m["icon"], 22)}</span>
  <div><h3><a href="/downloads/{m["slug"]}/">{e(m["title"])}</a></h3><p>{e(m["summary"])}</p></div>
  <p class="dlb"><a class="btn" href="{checklist_pdf(m)[0]}" download aria-label="Download PDF: {e(m["title"])}">Download PDF</a><a class="textlink" href="/downloads/{m["slug"]}/" aria-label="Read on this page: {e(m["title"])}">Read online</a></p></li>'''
    jump, groups = "", ""
    for g, (name, intro) in DGROUPS.items():
        ms = [m for m in DOWNLOADS if m["group"] == g]
        jump += f'<li><a href="#{g}">{e(name)} <span>{len(ms)}</span></a></li>'
        groups += f'<section class="dgroup" id="{g}" aria-labelledby="{g}-h"><h2 id="{g}-h">{e(name)}</h2><p class="dintro">{e(intro)}</p><ul class="dlist">{"".join(map(row, ms))}</ul></section>'
    desc = "Checklists for business registrations, and step-by-step procedures with process flows for closing the accounts, audits, GST and TDS returns."
    body = phero("Downloads", "Checklists to download", desc, tone="corporate") + f'''
<section class="sec"><div class="wrap"><ul class="djump" aria-label="Groups">{jump}</ul>{groups}
  <p class="small lnote">General information, not advice on any particular case. Rules, forms, fees and limits change; each checklist carries the date it was last checked. Confirm on the official portal, in the <a href="/useful-links/">useful links</a>, before applying or filing.</p></div></section>'''
    return page("/downloads/", "Downloads", desc, body, active="/downloads/", trail=[("Downloads", None)])


def download_page(m):
    url, kb = checklist_pdf(m)
    intro, secs = sections(m["body"])
    toc = "".join(f'<li><a href="#{slugify(h)}">{e(h)}</a></li>' for h, _ in secs)
    text = "".join(f'<h2 id="{slugify(h)}">{e(h)}</h2>\n{md(b)}\n' for h, b in secs)
    btn = f'<a class="btn{{}}" href="{url}" download>Download PDF ({kb} KB)</a>'
    checked = nice(date_of(m, "checked"))
    gname = DGROUPS[m["group"]][0]
    others = "".join(f'<li><a href="/downloads/{x["slug"]}/">{e(x["title"])}</a></li>' for x in DOWNLOADS if x is not m and x["group"] == m["group"])
    body = phero(f'<a href="/downloads/">Downloads</a> · <a href="/downloads/#{m["group"]}">{e(gname)}</a>', e(m["title"]), e(m["summary"]),
                 f'<p class="ameta">Checked on {checked}</p><p class="btns">{btn.format(" light")}</p>', tone=m["icon"]) + f'''
<section class="sec"><div class="wrap withside">
  <div class="prose checks">{md(intro)}
{text}<p class="small lnote">General information as on {checked}, not advice on any particular case. {checklist_note(m)}</p></div>
  <aside class="side"><div class="panel"><h3>On this page</h3><ul class="toc">{toc}</ul>{btn.format(" full")}</div>
    <div class="panel"><h3>{e(gname)}</h3><ul class="toc">{others}<li><a href="/downloads/">All downloads</a></li></ul></div></aside>
</div></section>'''
    return page(f"/downloads/{m['slug']}/", m["title"], m["summary"], body, active="/downloads/",
                trail=[("Downloads", "/downloads/"), (m["title"], None)])


def useful_links():
    groups = link_groups()
    toc = "".join(f'<li><a href="#{slugify(h)}">{e(h)}</a></li>' for h, _ in groups)
    cards = "".join(f'''<section class="lgroup" id="{slugify(h)}"><h2><span class="gico">{icon(LINK_ICONS.get(h.lower(), "arrow"), 22)}</span>{e(h)}</h2>
  <ul class="llist">{"".join(f'<li><a href="{e(u)}" target="_blank" rel="noopener noreferrer"><span class="lname">{e(n)}</span><span class="lhost">{e(u.split("/")[2].removeprefix("www."))}</span></a><span>{e(w[:1].upper() + w[1:])}.</span></li>' for n, u, w in items)}</ul></section>'''
                    for h, items in groups)
    body = phero("Tools", e(LINKS["title"]), e(LINKS["summary"]), tone="bank") + f'''
<section class="sec"><div class="wrap withside">
  <div><div class="prose lead">{md(sections(LINKS["body"])[0])}</div><div class="lgroups">{cards}</div>
    <p class="small lnote">These are the official websites of government departments, regulators and professional bodies. {FIRM} has no connection with them and is not responsible for their content. Addresses checked on {nice(date_of(LINKS, "checked"))}.</p></div>
  <aside class="side"><div class="panel"><h3>On this page</h3><ul class="toc">{toc}</ul></div>
    <div class="panel"><h3>Due dates</h3><p>The month's due dates under these laws are in the <a href="/compliance-calendar/">compliance calendar</a>.</p></div></aside>
</div></section>'''
    return page("/useful-links/", LINKS["title"], LINKS["summary"], body, active="/useful-links/", trail=[("Useful links", None)])


def calendar_js(script):
    """The calendar's data (CAL rows, CALX confirmed extensions, CALW flags) and the script that draws it."""
    return ("\nvar CAL = " + json.dumps(calendar_rows(), ensure_ascii=False) + ";\nvar CALX = " + json.dumps(calendar_extensions(), ensure_ascii=False) +
            ";\nvar CALW = " + json.dumps(calendar_watch()[0], ensure_ascii=False) + ";\n" + (TOOLS / script).read_text())


def calendar_page():
    rows = calendar_rows()
    intro = CALENDAR["body"].split("\n|", 1)[0].strip()
    laws = sorted({r["l"] for r in rows})
    flags, checked = calendar_watch()
    ok = [x for x in checked.values() if x.get("checked") and not x.get("error")]
    bad = [x for x in checked.values() if x.get("error")]
    last = max((x["checked"] for x in ok), default="")
    checked_note = ("Every morning the official notice pages of " + " and ".join(", ".join(e(x["name"].split(":")[0]) for x in ok).rsplit(", ", 1)) +
                    " are read for notices that extend a due date" + (f" (last read on {nice(datetime.date.fromisoformat(last))})" if last else "") +
                    ". A date marked <b>extended</b> has been confirmed by the firm against the notice; a date marked "
                    "<b>extension notified</b> has a notice that the firm has not yet confirmed for everyone: read it before relying on the date." +
                    (" Not read: " + "; ".join(f'<a href="{e(x["page"])}" target="_blank" rel="noopener noreferrer">{e(x["name"])}</a> ({e(x["error"].split(": ", 1)[-1])})' for x in bad) + "." if bad else "")
                    ) if checked else "Extensions announced later are not shown."
    body = phero("Tools", "Compliance calendar", "Statutory due dates month by month: income tax and TDS, GST, PF and ESI, and company law. Choose a month to see what falls due in it.", tone="cal") + f'''
<section class="sec"><div class="wrap">
  <form class="filters" onsubmit="return false">
    <label><span>Month</span><select id="cmonth"></select></label>
    <label><span>Law</span><select id="claw"><option value="">All laws</option>{"".join(f"<option>{e(x)}</option>" for x in laws)}</select></label>
  </form>
  <div id="cal" class="cal" aria-live="polite"><noscript><p>Turn on JavaScript to see the calendar month by month.</p></noscript></div>
  <div class="prose small calnote">{md(intro)}<p>Dates as the law stood on {nice(date_of(CALENDAR, "as_of"))}. {checked_note}</p><p>The portals where these are filed and paid are in <a href="/useful-links/">Useful links</a>.</p></div>
</div></section>'''
    js = calendar_js("calendar.js")
    return page("/compliance-calendar/", "Compliance calendar", "Statutory due dates for income tax, TDS, GST, PF, ESI and company law, month by month.",
                body, trail=[("Compliance calendar", None)], extra_js=js)


def contact_page():
    opts = "".join(f"<option>{e(o)}</option>" for o in [s["title"] for s in SERVICES] + ["Careers / Articleship", "Other"])
    ho = OFFICES[0]
    phones = f'<a href="{tel(FIRMF["phone"])}">{e(FIRMF["phone"])}</a>' + (f' · <a href="{tel(FIRMF["phone2"])}">{e(FIRMF["phone2"])}</a>' if FIRMF.get("phone2") else "")
    body = phero("Contact", "Contact and offices", f"Write to the firm with the form below, or call or visit any of its {len(OFFICES)} offices.", tone="pin") + f'''
<section class="sec"><div class="wrap two">
  <div>
    <h2>Write to the firm</h2>
    <p>{e(ho["kind"])}: {e(", ".join(x.strip() for x in ho["address"].split(";")))}.</p>
    <p>{phones}<br><a href="mailto:{e(FIRMF["email"])}">{e(FIRMF["email"])}</a></p>
    <p class="small">What you send through this form is used only to reply to you; see the <a href="/privacy.html">privacy notice</a>.</p>
  </div>
  <form class="contact-form" id="enquiry" novalidate>
    <div class="form-row">
      <div class="form-group"><label for="f-name">Full name</label><input id="f-name" name="name" type="text" maxlength="120" autocomplete="name" required></div>
      <div class="form-group"><label for="f-org">Organisation</label><input id="f-org" name="company" type="text" maxlength="160" autocomplete="organization"></div>
    </div>
    <div class="form-row">
      <div class="form-group"><label for="f-email">E-mail</label><input id="f-email" name="email" type="email" maxlength="120" autocomplete="email" required></div>
      <div class="form-group"><label for="f-phone">Phone</label><input id="f-phone" name="phone" type="tel" maxlength="40" autocomplete="tel"></div>
    </div>
    <div class="form-group"><label for="f-service">Subject</label><select id="f-service" name="topic"><option value="">Select</option>{opts}</select></div>
    <div class="form-group"><label for="f-msg">Message</label><textarea id="f-msg" name="message" maxlength="4000" rows="6" required></textarea></div>
    <div class="form-hp" aria-hidden="true"><label for="f-hp">Leave this empty</label><input id="f-hp" name="hp" type="text" tabindex="-1" autocomplete="off"></div>
    <label class="form-consent"><input id="f-consent" type="checkbox" required> I agree that {FIRM} may contact me about this enquiry, as set out in the privacy notice.</label>
    <p class="form-status" id="f-status" role="status" aria-live="polite"></p>
    <button type="submit" id="f-send" class="btn">Send</button>
  </form>
</div></section>
<section class="sec alt"><div class="wrap"><h2>Offices</h2><div class="offices">{"".join(office_card(o) for o in OFFICES)}</div></div></section>'''
    js = "\n" + FORM_JS + '''
(function () {   // ?topic= from a "Write to the firm" button fills the subject, or starts the message
  var t = new URLSearchParams(location.search).get('topic'), s = document.getElementById('f-service'), m = document.getElementById('f-msg');
  if (!t) return;
  var hit = [].some.call(s.options, function (o) { if (o.text === t) { s.value = o.text; return true; } });
  if (!hit && !m.value) m.value = 'Regarding: ' + t + '\\n\\n';
})();'''
    return page("/contact/", "Contact and offices", f"Contact {FIRM_TEXT}: offices in " + ", ".join(o["title"] for o in OFFICES) + ".",
                body, active="/contact/", trail=[("Contact", None)], extra_js=js)


def search_page():
    body = phero("Search", "Search the site", "Services, sectors, people, insights and openings.") + '''
<section class="sec"><div class="wrap narrow">
  <form class="searchbox" role="search" onsubmit="return false"><label for="sq" class="vh">Search</label>
    <input id="sq" type="search" placeholder="For example: GST, tax audit, CMA data, Pune" autocomplete="off"></form>
  <p class="small" id="scount" aria-live="polite"></p><ol class="results" id="sresults"></ol>
  <noscript><p>Search needs JavaScript. The <a href="/services/">services</a>, <a href="/insights/">insights</a> and <a href="/people/">people</a> pages list everything on the site.</p></noscript>
</div></section>'''
    return page("/search/", "Search", f"Search the website of {FIRM_TEXT}.", body, trail=[("Search", None)],
                extra_js="\n" + (TOOLS / "search.js").read_text())


def privacy():
    p = parse(CONTENT / "privacy.md")
    body = phero("This website", "Privacy notice and disclaimer", f"Last updated {nice(date_of(p, 'updated'))}.") + \
        f'<section class="sec"><div class="wrap narrow prose">{md(p["body"])}</div></section>'
    return page("/privacy.html", "Privacy notice and disclaimer", "How the firm uses what you send through its website, and the terms of use of the website.",
                body, trail=[("Privacy notice and disclaimer", None)])


def traffic():
    """The firm's own traffic figures, behind a sign-in: in no menu, sitemap or search index, and noindex."""
    css, js = (TOOLS / "traffic.css").read_text(), strip_notes((TOOLS / "traffic.js").read_text())
    body = phero("For the firm", "Website traffic", "How this website is used. No visitor is named.") + \
        f'<style>{css}</style><section class="sec"><div class="wrap" id="tf"><noscript><p>This page needs JavaScript.</p></noscript></div></section>'
    return page("/traffic/", "Website traffic", "For the firm only.", body, extra_js="\n" + js, private=True)


def not_found():
    body = phero("Page not found", "This page is not here", "It may have moved when the website was rebuilt in December 2026. Search the site, or start from one of these.") + '''
<section class="sec"><div class="wrap"><ul class="chips big"><li><a href="/services/">Services</a></li><li><a href="/insights/">Insights</a></li>
<li><a href="/people/">G A R P Team</a></li><li><a href="/careers/">Careers</a></li><li><a href="/contact/">Contact</a></li><li><a href="/search/">Search</a></li></ul></div></section>'''
    return page("/404.html", "Page not found", "Page not found.", body)


def search_index():
    items = [{"t": "About the firm", "u": "/about/", "k": "Page", "x": plain(FIRMF["body"], 1500)},
             {"t": "Compliance calendar", "u": "/compliance-calendar/", "k": "Tool",
              "x": "due dates " + " ".join(r["w"] + " " + r["l"] for r in calendar_rows())},
             {"t": "Useful links", "u": "/useful-links/", "k": "Page",
              "x": "government websites portals " + " ".join(f"{n} {w}" for _, items in link_groups() for n, _, w in items)},
             {"t": "Careers and articleship", "u": "/careers/", "k": "Page",
              "x": "jobs articleship " + " ".join(m["title"] + " " + m["office"] for m in OPENINGS)},
             {"t": "Contact and offices", "u": "/contact/", "k": "Page", "x": " ".join(o["title"] + " " + o["address"] for o in OFFICES)}]
    items += [{"t": s["title"], "u": f"/services/{s['slug']}/", "k": "Service", "x": s["summary"] + " " + plain(s["body"], 4000)} for s in SERVICES]
    items += [{"t": s["title"], "u": f"/sectors/{s['slug']}/", "k": "Sector", "x": s["summary"] + " " + plain(s["body"], 2000)} for s in SECTORS]
    items += [{"t": p["title"], "u": f"/people/{p['slug']}/", "k": "Person", "x": p["role"] + " " + plain(p["body"], 1000)} for p in PEOPLE]
    items += [{"t": m["title"], "u": f"/insights/{m['slug']}/", "k": m["type"], "x": m["summary"] + " " + plain(m["body"], 4000)} for m in INSIGHTS]
    items += [{"t": m["title"], "u": f"/downloads/{m['slug']}/", "k": "Checklist", "x": "download checklist documents " + m["summary"] + " " + plain(m["body"], 4000)} for m in DOWNLOADS]
    items += [{"t": m["title"], "u": f"/events/#{m['slug']}", "k": "Event", "x": m["summary"] + " " + m["place"]} for m in EVENTS]
    items += [{"t": m["title"], "u": f"/careers/#{m['slug']}", "k": "Opening", "x": m["kind"] + " " + m["office"] + " " + plain(m["body"], 600)} for m in OPENINGS]
    return json.dumps(items, ensure_ascii=False, separators=(",", ":"))


def sitemap(paths):
    urls = "".join(f"<url><loc>{SITE}{p}</loc></url>" for p in paths if p not in ("/404.html", "/search/", "/traffic/"))
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>\n'


# ------------------------------------------------------------------------------------------------ build

REG = registration()
CSS = (TOOLS / "site.css").read_text()
JS = (TOOLS / "site.js").read_text()
FORM_JS = (TOOLS / "form.js").read_text()
NOINDEX = '\n<meta name="robots" content="noindex, nofollow">'


def strip_notes(js):
    """A script without its comment lines: the notes stay in tools/, not on the pages."""
    return re.sub(r"(?m)^\s*//.*\n", "", js)


TRACK = strip_notes((TOOLS / "track.js").read_text())
GENERATED_DIRS = ("about", "services", "sectors", "people", "insights", "careers", "compliance-calendar", "contact", "search", "useful-links", "traffic", "events", "downloads")


def build(out):
    check_refs()
    pages = {"/": home(), "/about/": about(), "/services/": services_index(), "/sectors/": sectors_index(),
             "/people/": people_index(), "/insights/": insights_index(), "/careers/": careers_page(),
             "/compliance-calendar/": calendar_page(), "/contact/": contact_page(), "/search/": search_page(),
             "/useful-links/": useful_links(), "/privacy.html": privacy(), "/404.html": not_found(), "/traffic/": traffic()}
    pages.update({f"/services/{s['slug']}/": service_page(s) for s in SERVICES})
    pages.update({f"/sectors/{s['slug']}/": sector_page(s) for s in SECTORS})
    pages.update({f"/people/{p['slug']}/": person_page(p) for p in PEOPLE})
    pages.update({f"/insights/{m['slug']}/": insight_page(m) for m in INSIGHTS})
    pages["/downloads/"] = downloads_index()
    pages.update({f"/downloads/{m['slug']}/": download_page(m) for m in DOWNLOADS})
    if EVENTS:                               # no event yet: no page, no links to it
        pages["/events/"] = events_page()
    files = {("index.html" if p == "/" else p.strip("/") + "/index.html" if p.endswith("/") else p.lstrip("/")): h for p, h in pages.items()}
    files["search-index.json"] = search_index()
    files["sitemap.xml"] = sitemap(pages)
    files["robots.txt"] = f"User-agent: *\nAllow: /\nSitemap: {SITE}/sitemap.xml\n"
    for rel, text in files.items():
        f = out / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    return files


def main():
    if "--check" in sys.argv:
        with tempfile.TemporaryDirectory() as t:
            files = build(pathlib.Path(t))
            stale = [r for r, text in files.items() if not (PUB / r).exists() or (PUB / r).read_text(encoding="utf-8") != text]
            extra = [str(p.relative_to(PUB)) for d in GENERATED_DIRS if (PUB / d).exists()
                     for p in (PUB / d).rglob("*") if p.is_file() and str(p.relative_to(PUB)) not in files]
            if stale or extra:
                print("public/ is out of date: run python3 tools/build.py and commit. Differs:", *(stale + extra)[:20], sep="\n  ")
                sys.exit(1)
            print(f"public/ is up to date ({len(files)} files)")
            return
    for d in GENERATED_DIRS:                 # pages of content that was removed disappear
        shutil.rmtree(PUB / d, ignore_errors=True)
    files = build(PUB)
    print(f"built {len(files)} files: {len(SERVICES)} services, {len(SECTORS)} sectors, {len(PEOPLE)} people, "
          f"{len(INSIGHTS)} insights, {len(OPENINGS)} openings")


if __name__ == "__main__":
    main()
