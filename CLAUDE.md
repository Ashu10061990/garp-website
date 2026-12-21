# garp-website — CLAUDE.md

## Purpose
Source of https://www.garp.co.in, the website of G A R P & Associates, Chartered Accountants. Created on
2026-12-14 to move the site off the shared host at webhostbox onto the owner's AWS, published from GitHub like
keiritech.com. The owner's handbook (`~/.claude/CLAUDE.md`) sets the rules for branches, pull requests and
hosting; where it conflicts with this file on infrastructure, the handbook wins.

## Files
| Path | What it is |
|---|---|
| `content/` | The text of every page, as Markdown with fields at the top (since 2026-12-14, PR #8): `firm.md` (lede, facts, FRN, peer review with its effective date, phone, e-mail, About text; its "The practice at a glance" section, `### ` cards from the firm profile, and "How an engagement runs" are drawn as cards and a timeline on the About page, not as text), `services/` (7 practice areas), `sectors/` (8), `people/` (12; `partner: yes` for the six partners), `offices/` (5), `insights/` (articles, alerts, checklists), `careers/` (openings), `careers.md`, `compliance-calendar.md` (one table row per due date), `privacy.md`, `updates.json` (the official GST and income-tax headlines, written by `tools/updates.py`, never by hand; since 2026-12-15), `useful-links.md` (the Useful links page: one `## ` group per subject, one `- [Name](https://…): what it is for` line per official site; since 2026-12-14, PR #16). `_template.md` files show the fields and are never published. **How to edit: `docs/EDITING.md`** |
| `public/` | Exactly what is published. Everything except `photos/` (the team's passport-style photos; no other photographs since 2026-12-15, PR #23) and `ca-india.svg` (ICAI's CA India logo, made from ICAI's own file; see the ICAI notes before touching it) is **generated** by `tools/build.py`: `index.html`, `about/`, `services/<slug>/`, `sectors/<slug>/`, `people/<slug>/`, `insights/<slug>/`, `careers/`, `compliance-calendar/`, `useful-links/`, `contact/`, `search/`, `privacy.html`, `404.html`, `search-index.json`, `sitemap.xml`, `robots.txt`. Never edit them by hand |
| `tools/build.py` | Builds `public/` from `content/` (Python 3.9+, standard library only, its own small Markdown reader). Checks that every `services`, `sectors`, `contacts`, `author`, `icon` and `photo` named in a content file exists. Banners and cards are plain navy with a line icon: a service's or sector's own `icon:`, an insight's first practice area's (`phero(tone=…)`, `insight_icon()`). `--check` fails if `public/` is not what the content builds. Deletes and rewrites the generated folders on every run |
| `tools/site.css`, `tools/site.js` | The stylesheet and the script every page carries inline (the notice on entry, the phone menu, "Copy link"; since 2026-12-14, PR #12: the header over the home page's dark opening screen turning solid on scroll, sections rising into view, the figures counting up; all off under reduced motion, nothing hidden without the script). Gold (`--gold`) is for rules, eyebrows and buttons only, never the firm's name |
| `tools/form.js`, `tools/insights.js`, `tools/calendar.js`, `tools/search.js` | Inline on one page each: the contact form; the Insights filters (search, type, practice area, year, kept in the address); the calendar (twelve months from the current one, a law filter, an `.ics` file per month, made in the browser); the site search (reads `/search-index.json`) |
| `tools/track.js` | The firm's own count of visits (since 2026-12-17), inline on every page without its comments: one message per page opened to Keiri Tech's counter, `POST https://keiritech.com/api/track` with `p: 'garp'` (the keiritech repo, `api/src/routes/track.mjs`). Only www.garp.co.in sends it. |
| `tools/traffic.js`, `tools/traffic.css` | The firm's traffic page, `/traffic/` (since 2026-12-17): a sign-in (a Keiri Tech account in the Cognito group `admin`; password, then the authenticator code if the account has one), then the figures from `GET https://keiritech.com/api/track/report?site=garp`: totals, a day chart, pages, addresses not found, states and cities (since 2026-12-18), each enquiry of the period (when, name, organisation, e-mail, phone, subject; since 2026-12-20; never the message, and not in the CSV), "Visits, one by one" (since 2026-12-21, `GET /api/track/visits?site=garp`, at most 30 days), sources, labelled links, devices, hours, enquiries by subject, a CSV. The session stays in the tab's sessionStorage (`garp-traffic`). The page is in no menu, sitemap or search index, is `noindex`, and is not counted. Password reset is done at keiritech.com |
| `docs/EDITING.md` | How the firm adds an insight, an opening or a person through GitHub, and how each content file is written |
| `docs/ICAI_RULES_AND_BRAND.md` | What ICAI allows on the website, why the firm has no logo, the options for a brand name, and the 20 firm sites surveyed. **Read it before adding a claim, a logo or a new section** |
| `infra/aws/site.sh` | Creates and publishes the AWS side: Route 53 zone, ACM certificate, S3 bucket `garp-site-<account>`, CloudFront distribution (comment `garp.co.in website`), edge function `garp-edge`, publish role `garp-site-publish`; `upload`, `cutover`, `rollback` |
| `infra/aws/edge-function.js` | CloudFront viewer-request function: `garp.co.in` → `https://www.garp.co.in` (301); a page address without its final slash (`/services`) → with it (301; a last part with a dot, a file, is left alone); a folder address gets `index.html` |
| `infra/aws/zonefile-to-route53.py` | Turns the zone file exported from webhostbox into Route 53 records (from keiritech's copy) |
| `infra/aws/iam/` | Trust and permissions of the publish role (`__ACCOUNT__` / `__DISTRIBUTION__` filled by `site.sh role`) |
| `tools/updates.py` | Collects the newest official headlines into `content/updates.json` (since 2026-12-15): income tax from the e-filing portal's Latest news (`www.incometax.gov.in/iec/foportal/latest-news`, dated items, each linking to its notification) and GST from the GST Council's What's new (`gstcouncil.gov.in/what-s-new`; vacancy and appointment notices left out; the month comes from the file's address). Keeps 8 per source: the headline (the item's first sentence, at most 300 characters), the date and the official link. A source it cannot read keeps its previous items and records the error; `build.py` then says on the panel when they were collected. The GST portal (`www.gst.gov.in`) answers scripts with a picture-code check and CBIC's sites load their lists from a service that refuses outside callers, so neither is read; never work around such a check. `build.py` draws them twice: `updates_side()` is the "Latest updates" panel (called "Live updates" until PR #23) on the right-hand side of the home page's opening screen (since 2026-12-15, PR #21: the newest 12 of all sources in one list, newest first, each tagged Income tax or GST; the list scrolls slowly, stops under the pointer or keyboard focus, and stands still with a scroll bar under reduced motion; below the text on screens under 1020px), and `updates_panel()` draws "Latest from the tax departments" (two columns, 8 each) on Insights (`#official`), which the panel's "All updates" opens |
| `.github/workflows/scheduled-rebuild.yml` | "Scheduled rebuild", every day at 06:00 IST: runs `tools/updates.py`, then `tools/build.py` with the IST date and, if `public/` changed (an insight's date came, an opening closed, the peer review expired), opens a pull request labelled `scheduled-rebuild` (with `content/updates.json`) for the owner to merge; does nothing if one is already open. So the headlines on the live site are as fresh as the last merged daily pull request. Needs the repository setting "Allow GitHub Actions to create and approve pull requests" |
| `.github/workflows/publish-site.yml` | "Publish website" on GitHub's machines: `check` (scripts, policies, photos referenced exist; on pull requests also `tools/build.py --check`) on every pull request and push; `publish` on a push to `main` that changes `public/`, `infra/aws/` or itself — runs `site.sh upload` and checks the home page answers 200 |
| `docs/MOVE_TO_AWS.md` | The one-time move from webhostbox, step by step, with who does each step |

## How it works
- About 45 plain HTML pages with their CSS and scripts inline, generated by `tools/build.py` from `content/`; fonts
  (Inter, Source Serif 4) come from Google Fonts. No server code, no database: the site is "dynamic" through
  GitHub — a merged pull request that adds a Markdown file adds a page. Every page links with a trailing slash
  (`/services/audit/`), which the edge function turns into `index.html`.
- The structure follows the best mid-size CA firm sites (`docs/ICAI_RULES_AND_BRAND.md` §5): a page per practice
  area (introduction, service cards, how the work is done, who it is for, questions as `<details>`, sectors,
  related insights, the partners responsible, "Write to the firm" which fills the contact form's subject through
  `?topic=`), sector pages, a page per person, Insights with filters, careers, the calendar, search, contact and
  offices with a Google Maps link. Breadcrumbs on every inner page; schema.org data (AccountingService, Service,
  Person, Article) for search engines; `sitemap.xml`.
- Insights dated in the future, openings past `closes` and an expired peer review are left out by the build that
  runs after that date. `scheduled-rebuild.yml` builds every morning and opens a pull request when that changes a
  page; the live site changes when the owner merges it.
- The firm's name is always in plain type (Inter, one colour, never the serif face, never a coloured "&"): under
  ICAI's rules a name in a decorative font counts as a logo, and firms may not have logos.
- On the first visit a notice (ICAI does not permit advertising or solicitation; information only) asks the visitor
  to agree; "Decline" goes back. The choice is kept in the browser's localStorage (`garp-notice-2026`); without
  JavaScript the page shows without it, and search engines see the content.
- `www.garp.co.in` is the main address (the page links to it, and the old host redirected `robots.txt` and
  `sitemap.xml` there). The bare domain redirects to it at the edge.
- A missing file shows the home page with status 404 (CloudFront custom error responses).
- Cache: `.html` `no-cache`, photos 30 days (to change a photo, give it a new file name), anything else (the
  search index, the sitemap) 1 hour.
- An address without its trailing slash (`/services`) is redirected to `/services/` by the edge function, and a
  missing page shows `public/404.html` ("This page is not here", with search and the main sections) with status
  404 (CloudFront's custom error responses, set by `site.sh infra`). Until the owner ran `site.sh infra` after PR
  #9, both showed the home page.
- The contact form (`<form id="enquiry">`, since 2026-12-14) posts JSON to `https://keiritech.com/api/enquiries` with
  `kind: 'garp'` (Keiri Tech's data API, repo `Ashu10061990/keiritech`, `api/src/routes/enquiries.mjs`). That route
  checks the fields, keeps the enquiry, and mails `office@garp.co.in` through Amazon SES (sender
  `noreply@keiritech.com`, shown as "garp.co.in website", the visitor as Reply-To). Required: name, a valid e-mail,
  the message and the consent box; a hidden field `hp` catches bots. If the answer is not 200 (or after 15 s), the
  page says so and offers a `mailto:office@garp.co.in` link with the message filled in, and the phone number.
  The API allows this site's origins (`https://www.garp.co.in`, `https://garp.co.in`) on that one route only.

## Rules and limits
- Only committed files on `main` go live; never upload to S3 or invalidate CloudFront from a Mac.
- **The repo is public** (since 2026-12-14): never commit a secret, a client's file, a zone export or anything
  that is not already on the website.
- `infra/` and `.github/workflows/` change only with the owner's written approval in the pull request.
- E-mail for `@garp.co.in` is Google Workspace (MX `1 smtp.google.com.`, SPF `v=spf1 include:_spf.google.com ~all`).
  Any DNS change must keep those records; `site.sh zone` refuses an export without an MX.
- Team photos and names are real people: change them only when the firm asks.
- Registration details live in `content/firm.md` (`frn`, `peer_review_*`) and show under the opening, on About
  and in the footer. The FRN is not on the site yet (the firm has to give it). The peer review line (certificate 026135,
  review period 2022–2025, valid until 2029-05-31, from the firm's profile) is left out by any build after its
  expiry date, but the live page changes only when someone builds and merges: renew the `peer_review_*` fields of `content/firm.md` before 31 May 2029.
- The only logo on the site is ICAI's CA India logo, in the footer on white: never recolour, crop, rotate or stretch
  it, never put it on a dark background or beside the firm's name.
- ICAI's rules (`docs/ICAI_RULES_AND_BRAND.md`): no logo or monogram, no "why choose us", superlatives or
  catchwords, no ranking, grading or empanelment claims, no client names without their written permission, no
  testimonials or fees, no vision / mission. Describe funding work as analysis and documents, never as arranging
  loans.

## Data it reads and writes
The contact form's fields (name, organisation, e-mail, phone, service, message) are sent to Keiri Tech's data API,
stored there (DynamoDB, `COL#siteEnquiries`, `kind: garp`) and mailed to office@garp.co.in; `privacy.html` says
so. No cookies and no outside analytics. The firm's own count (`tools/track.js`, 2026-12-17) sends the page's path, the
referring site's host, the kind of device, the utm tags and whether it is a first page or a first visit (since
2026-12-18 the API also adds the visit's city and state, from CloudFront's viewer-location headers); Keiri Tech's data
API keeps daily totals (`TRAFFIC#garp / <day>`) and, since 2026-12-21, a row per visit for 180 days
(`TRAFFIC#VISITS#garp#<day>`: pages, clicks, time in view, under two random codes); no name or IP address. If what it sends changes, change
`content/privacy.md` in the same pull request. localStorage keeps the acceptance of the notice, `garp-seen` and `garp-vis` (a random code for the browser);
sessionStorage keeps `garp-visit`, `garp-vid` (the visit's code) and, for the firm's own sign-in on `/traffic/`, `garp-traffic`. Never show a visitor counter on the site. `tools/updates.py`
reads two public government pages each morning (on GitHub's machine, not the visitor's) and writes
`content/updates.json`; the visitor's browser only follows the links.

## How to test
- `bash -n infra/aws/site.sh`
- `python3 tools/build.py` and `python3 tools/build.py --check`, then serve `public/` (`python3 -m http.server -d
  public 8080`) and click: the notice, the Services menu, a service page (contents list, questions, "Write to the
  firm" filling the subject), a person, Insights with each filter, an article, the calendar (month, law, the .ics
  file), search, careers, contact; at phone width the menu button and no sideways scroll.
- After a publish: `curl -sI https://www.garp.co.in/` (200, `server: AmazonS3`, `x-cache` from CloudFront) and
  `curl -sI https://garp.co.in/` (301 to www).
- The official headlines: `python3 tools/updates.py` (prints how many items each source gave, or why it could not
  read one), then build and look at the panel on `/` and `/insights/#official`; every link must open the
  government's page or PDF.
- The count: the route's tests are in keiritech (`cd api && node --test test/track.test.mjs`). A local preview sends
  nothing; on the live site open a page and look for it on `/traffic/`. That page signs in only against the live
  services, and the API refuses `localhost`: locally you see the sign-in form.
- The form: the route's tests are in keiritech (`cd api && node --test test/enquiries.test.mjs`). Locally the page
  posts to the live API, which refuses `localhost` (no CORS): you see the fallback e-mail link. On the live site,
  send one enquiry and check it reaches office@garp.co.in.

## How it goes live
Open a pull request into `main`; when the owner merges it the "Publish website" action uploads `public/` to S3
and refreshes CloudFront. The action runs on GitHub's own machines (`ubuntu-24.04`, free because the repo is
public) and signs in through OIDC as `garp-site-publish`. Since 2026-12-14 the site is served from AWS (the move in
`docs/MOVE_TO_AWS.md`); webhostbox no longer serves it, and its cPanel is not where the site is edited.

Live resources (2026-12-14): Route 53 zone `Z03202501VT67S2I1HWON`; ACM certificate (us-east-1) for garp.co.in and
www; S3 bucket `garp-site-425812050722` (ap-south-1); CloudFront distribution `E1KVYAOU8S9EUA`
(`d3m0eiqwqsl73c.cloudfront.net`); edge function `garp-edge`; IAM role `garp-site-publish`. Nameservers at GoDaddy
(registrar; the account that holds garp.co.in, not the keiritech.com one): `ns-1022.awsdns-63.net`,
`ns-258.awsdns-32.com`, `ns-2010.awsdns-59.co.uk`, `ns-1283.awsdns-32.org`.

## Gotchas
- CloudFront certificates must be in `us-east-1`; the bucket is in `ap-south-1`.
- webhostbox's DNS cannot point the bare domain at CloudFront (no ALIAS), so the zone moves to Route 53.
- The zone holds only what the site and mail need (since 2026-12-14): the apex and www aliases to CloudFront (A and
  AAAA), MX `1 smtp.google.com.`, the SPF TXT, NS / SOA, and the two `acm-validations.aws` CNAMEs. Keep those two:
  ACM renews the certificate through them. webhostbox's records (`mail`, `webmail`, `cpanel`, `whm`, `webdisk`,
  `cpcalendars`, `cpcontacts`, `ftp`, the TXT `default._domainkey`, `_cpanel-dcv-test-record`, `_acme-challenge`)
  were deleted that day; a JSON copy of the zone before the deletion is outside the repo
  (`~/Documents/GARP-Associates/garp.co.in-route53-before-cleanup-2026-12-14.json`).
- The official headlines' pages change their layout now and then: when `updates.py` prints "could not be read" for
  days running, the panel keeps the old items with a note; fix the reader in `income_tax()` or `gst_council()`.
  The income-tax items are long single sentences: the page shows three lines and the link leads to the full text.
- The webhostbox hosting plan is still paid (the CA chose to leave it, 2026-12-14). webhostbox.net no longer exists;
  the server 199.79.62.225 is PDR's, so the plan is cancelled through the reseller named on its invoice.

## Change log

Newest first. Columns: date · change · files · what users notice · pull request.

| Date | Change | Files | What users notice | PR |
|---|---|---|---|---|
| 2026-12-21 | feat(site): the traffic page lists each enquiry and each visit | `tools/traffic.js`, `tools/traffic.css`, `tools/track.js` (visit and browser codes, actions), `tools/build.py`, `content/privacy.md`, `public/` (rebuilt), `CLAUDE.md` | /traffic/ has "Enquiries received" (when, name, organisation, e-mail, phone, subject) and "Visits, one by one" (when, a random visitor code, source, device, place, pages, time in view, actions; a click opens the steps). The privacy notice describes the log. Needs keiritech's pull request live | PR #29 |
| 2026-12-18 | feat(site): the traffic page shows visitors' states and cities | `tools/traffic.js`, `tools/traffic.css`, `content/privacy.md`, `public/` (rebuilt), `CLAUDE.md` | /traffic/ has "Where visitors are": visits by state and by city, in the CSV too. The privacy notice says the city and state are counted. Needs keiritech's pull request live; counting starts from its publish | PR #28 |
| 2026-12-17 | feat(site): the firm's traffic page on its own site, /traffic/ | `tools/traffic.js`, `tools/traffic.css` (new), `tools/build.py` (`traffic`, `private`, `strip_notes`), `tools/track.js` (that page is not counted), `public/` (rebuilt), `CLAUDE.md` | The firm reads the website's figures at www.garp.co.in/traffic/ after signing in, instead of on keiritech.com. Visitors see no link to it. Needs keiritech's pull request live to load the figures | PR #27 |
| 2026-12-17 | feat(site): the firm's own count of visits | `tools/track.js` (new), `tools/build.py` (`TRACK`), `content/privacy.md`, `public/` (rebuilt), `CLAUDE.md` | Nothing on the pages looks different. The privacy notice explains the count (daily totals, no name, identifier or internet address). The figures (pages, where visits came from, devices, hours, addresses not found, enquiries by subject) were on keiritech.com/traffic until they moved to this site the same day. Needs keiritech's pull request live first | PR #26 |
| 2026-12-15 | feat(site): Home in the top menu | `tools/build.py` (`NAV_ITEMS`; the home page marked as current), `tools/site.css` (the menu button from 1080 px down; the home header's white menu text from 1081 px up), `public/` (rebuilt), `CLAUDE.md` | The menu starts with Home, on computers and phones. Screens 1001 to 1080 px wide now get the menu button, because the longer menu ran into the firm's name there. On the home page at 861 to 1000 px the opened menu had white text on white; it is readable now | PR #24 |
| 2026-12-15 | fix(site): ICAI website rules — stock photographs, certificate courses, debt-collection wording, subjective claims and the LinkedIn / WhatsApp buttons removed | `public/images/` and `content/photos.md` (removed), `tools/build.py` (`phero(tone=…)`, `insight_icon`, the photo code removed), `tools/site.css`, `tools/site.js`, `content/firm.md`, `content/people/` (five), `content/services/accounting.md`, `funding.md`, `content/sectors/banking-public-sector.md`, `content/insights/*.md` (`image:` removed), `content/privacy.md`, `public/` (rebuilt), `docs/ICAI_RULES_AND_BRAND.md`, `docs/EDITING.md`, `CLAUDE.md` | Banners and cards are plain navy with line icons; only the firm's own people are shown in photographs. The About page no longer lists certificate courses; people and services are described in neutral words; the panel is called "Latest updates"; an insight is shared by e-mail or by copying its link | PR #23 |
| 2026-12-15 | feat(site): the official updates in a "Live updates" panel on the right of the home page's opening screen | `tools/build.py` (`updates_side`, the hero as text and panel; the two-column section left the home page), `tools/site.css` (`.hgrid.side`, `.uside`, `.uwin`, `.ufeed`), `public/` (rebuilt), `CLAUDE.md` | The first screen of www.garp.co.in has a dark glass panel on the right, "Live updates" with a green live dot, listing the latest income-tax and GST headlines, each tagged and dated, scrolling slowly upwards (it stops under the mouse) with a link to all updates; on a phone it sits under the buttons. The two-column block lower down the home page is gone; Insights keeps it | PR #21 |
| 2026-12-15 | feat(site): Latest from the tax departments — the official GST and income-tax headlines, collected every morning | `tools/updates.py` (new), `content/updates.json` (new), `tools/build.py` (`updates_panel`, the home page, Insights), `tools/site.css` (`.ucols`, `.ulist`), `tools/site.js`, `.github/workflows/scheduled-rebuild.yml` (the collect step, `content/updates.json` in the pull request; owner's approval quoted in the PR), `public/` (rebuilt), `docs/EDITING.md`, `docs/ICAI_RULES_AND_BRAND.md`, `CLAUDE.md` | The home page (after Recent insights) and Insights show two columns, Income tax and GST, with the latest notifications of the Income Tax Department's e-filing portal and the GST Council's announcements: date, headline and a link to the official text, with a note that they are for information only. The daily rebuild collects them; they reach the live site when its pull request is merged | PR #20 |
| 2026-12-15 | fix(site): the Services photo replaced; it showed another company's name | `public/images/services-office.jpg`, `services-office-card.jpg` (new; the old `services.jpg` and `services-card.jpg` removed), `content/photos.md`, `tools/build.py` (the three `img("services-office", …)`), `public/` (rebuilt), `CLAUDE.md` | The banner of Services and Useful links and the band on the home page show a calm office in Mumbai instead of a glass building whose sign read "Bankopedia". The new photo (Unsplash `zCQsBI7ZltQ`) is cropped to its left two-thirds, because box files on the right carry a maker's name | PR #19 |
| 2026-12-15 | feat(site): Useful links in the top menu | `tools/build.py` (`NAV_ITEMS`), `tools/site.css` (the phone menu from 1000 px down, menu links and the firm's name on one line), `public/` (rebuilt), `CLAUDE.md` | The menu reads About, Services, Sectors, Insights, People, Careers, Useful links, Search, Contact (before, Useful links was only in the footer); screens narrower than 1000 px get the menu button, as phones did below 860 px, because the longer menu no longer fits on one line there | PR #18 |
| 2026-12-14 | feat(site): a Useful links page of official government and regulator websites | `content/useful-links.md` (new), `tools/build.py` (`link_groups`, `useful_links`, the footer, the calendar's note, search, `GENERATED_DIRS`), `tools/site.css`, `tools/site.js`, `docs/EDITING.md`, `CLAUDE.md` | /useful-links/ lists 31 official sites in seven groups (income tax; GST, customs and foreign trade; PF, ESI and labour; company law and insolvency; regulators; MSME and business; professional bodies), each opening in a new tab with its address and what it is for; linked from the footer, the compliance calendar and site search | PR #16 |
| 2026-12-14 | chore(people): CA Poorva Jain and CS Anu Luthra removed | `content/people/` (two files), `public/photos/` (two photos), `content/services/accounting.md`, `content/services/corporate.md`, `content/sectors/banking-public-sector.md` (contacts), `content/firm.md`, `CLAUDE.md` | Their profiles, photos and names are gone from People, About and the service and sector pages (the publish deletes the old pages). With no Company Secretary on the team, "Secretarial audit" (reserved for a Company Secretary in practice) is no longer listed, and the team is described as Chartered Accountants and an Advocate | PR #15 |
| 2026-12-14 | fix(site): paragraphs justified; the CA India logo before the firm's name; the repeated block at the top of About removed | `tools/site.css` (justify with hyphenation; `.brand`, `.hdr-ca`), `tools/build.py` (`nav`: the logo before the name; `about`: only the intro's first paragraph, no "At a glance" panel), `docs/ICAI_RULES_AND_BRAND.md`, `CLAUDE.md` | Paragraphs on every page are justified; the header shows ICAI's CA India logo, on its white background, before "G A R P & Associates"; About no longer repeats the figures and the partner-led line above the cards that already say them | PR #14 |
| 2026-12-14 | feat(about): the firm profile's content on the About page | `content/firm.md` ("The practice at a glance", `peer_review_effective`; "Systems the team works with" folded into it), `tools/build.py` (`about`, `glance_cards`, `peer_card`), `tools/site.css`, `tools/site.js`, `CLAUDE.md` | About now carries the profile's "firm at a glance": six cards (offices, audit, partner-led engagements, representation, systems, reconciliations), the peer review certificate as a card (No. 026135, 2022–2025, valid until 31 May 2029, effective 15 May 2026), the seven practice areas with what each covers, the engagement timeline, and the whole qualified team below the partners | PR #13 |
| 2026-12-14 | feat(site): photographs, colour and motion — a full-height photograph on the home page, photo banners on every page, photo cards for services, sectors, insights and offices | `public/images/` (33 Unsplash photographs, two sizes each), `content/photos.md` (new), `content/insights/*.md` (`image:`), `tools/build.py` (`PHOTOS`, `img`, `img_of`, the home page, banners, cards, photo credits on the privacy page), `tools/site.css`, `tools/site.js`, `docs/EDITING.md`, `docs/ICAI_RULES_AND_BRAND.md` | The home page opens on a city skyline at night with the firm's name in plain white type, a gold button and the figures counting up on a navy band; the firm beside two photographs; photo cards for the practice areas, sector tiles that show their text on hover, an engagement timeline 01–05 on a dark band, insights and the five offices with a photograph each; every inner page opens on a dark photo banner; sections rise into view as the page scrolls. The photographs are stock images of places and objects, never people, and the privacy page says so and lists them | PR #12 |
| 2026-12-14 | fix(infra): `site.sh infra` updates the distribution from its live config with the script's settings laid over it | `infra/aws/site.sh`, `CLAUDE.md` (owner's approval: the CA, 2026-12-14, "do the owner request changes too") | Nothing until the owner runs `site.sh infra`; then a wrong address shows "This page is not here". After PR #10 CloudFront refused the update again (`WebACLId is missing`): it wants every optional field, so the script now keeps the live ones | PR #11 |
| 2026-12-14 | fix(infra): `site.sh infra` sends the distribution's Logging block (off), which CloudFront now requires on an update | `infra/aws/site.sh`, `CLAUDE.md` (owner's approval: the CA, 2026-12-14, "do the owner request changes too") | Nothing until the owner runs `site.sh infra`; then a wrong address shows "This page is not here". The first run after PR #9 published the slash redirect but stopped with `IllegalUpdate: Logging is missing` before the error pages | PR #10 |
| 2026-12-14 | chore(infra): page addresses without the final slash redirect, a missing page shows the 404 page, `build.py --check` on pull requests, a daily scheduled rebuild | `infra/aws/edge-function.js`, `infra/aws/site.sh` (error responses → `/404.html`), `.github/workflows/publish-site.yml` (the check), `.github/workflows/scheduled-rebuild.yml` (new), `docs/EDITING.md`, `CLAUDE.md` (owner's approval quoted in the PR) | After the owner runs `site.sh infra`: `/services` opens the Services page instead of the home page, and a wrong address shows "This page is not here" with search and links. Each morning a pull request appears if a dated insight or a closed opening changes the site | PR #9 |
| 2026-12-14 | feat(site): the site becomes a multi-page site written from Markdown in `content/`, benchmarked page by page against 14 firms | `content/` (new: firm, 7 services, 8 sectors, 14 people, 5 offices, 4 insights, careers, the compliance calendar, privacy), `tools/build.py` (rewritten), `tools/site.css`, `tools/site.js`, `tools/insights.js`, `tools/calendar.js`, `tools/search.js` (new), `public/` (45 pages, search index, sitemap, robots), `docs/EDITING.md` (new), `docs/ICAI_RULES_AND_BRAND.md` (§5), `README.md`, `CLAUDE.md` | A menu of About, Services (with a drop-down of the seven practice areas), Sectors, Insights, People, Careers, Search and Contact; a full page for each practice area, sector and person; Insights with four notes and filters; a compliance calendar with due dates month by month that can be added to Outlook or Google Calendar; site search; careers with articleship; a contact page with offices and map links. The firm adds insights and openings through GitHub pull requests | PR #8 |
| 2026-12-14 | feat(site): peer review status under the opening and in the footer | `tools/build.py` (`FRN`, `PEER`, `registration()`), `tools/site.css`, `public/index.html`, `public/privacy.html`, `CLAUDE.md` | Under the facts and in the footer: "Peer reviewed by the Peer Review Board of ICAI, certificate No. 026135 (review period 2022–2025), valid until 31 May 2029" | PR #7 |
| 2026-12-14 | feat(site): ICAI's CA India logo in the footer | `public/ca-india.svg` (new, from ICAI's logo PDF), `tools/build.py`, `tools/site.css`, `public/index.html`, `public/privacy.html`, `docs/ICAI_RULES_AND_BRAND.md`, `CLAUDE.md` | The footer's Regulator column shows the CA India logo on a white tile, linking to icai.org, above "Members of The Institute of Chartered Accountants of India" | PR #6 |
| 2026-12-14 | feat(site): the site rebuilt within ICAI's rules — plain-type name, no logo, the notice on entry, privacy page | `tools/build.py`, `tools/site.css`, `tools/form.js` (new), `public/index.html`, `public/privacy.html` (new), `docs/ICAI_RULES_AND_BRAND.md` (new), `CLAUDE.md` | A cleaner page (one navy colour, plain type, seven practice areas that open, sectors, partners and team, five offices, careers, the enquiry form); a notice on the first visit; a privacy notice and disclaimer. Removed: Category–I and C&AG empanelment claims, "Why G A R P", vision / mission / values and catchwords; the funding services reworded as analysis and documents | PR #5 |
| 2026-12-14 | chore(dns): webhostbox's records removed from the Route 53 zone | `CLAUDE.md`, `docs/MOVE_TO_AWS.md` (the zone itself is not in the repo) | Nothing: `mail`, `webmail`, `cpanel`, `ftp` and the other cPanel names no longer resolve; the site, the certificate and mail (Google) unchanged | PR #4 |
| 2026-12-14 | feat(site): the contact form sends enquiries to office@garp.co.in | `public/index.html` (the form, its styles and script; `handleSubmit` gone), `CLAUDE.md` | "Submit Enquiry" sends the enquiry (it only showed an alert); the visitor sees "Thank you", the office gets a mail to reply to; if sending fails, an e-mail link with the message filled in. Needs keiritech PR #204 (the `garp` kind of `/api/enquiries`) live first | PR #3 |
| 2026-12-14 | docs: the move to AWS is done | `CLAUDE.md`, `docs/MOVE_TO_AWS.md` | garp.co.in is served from AWS since 2026-12-14 ~15:00 IST; garp.co.in redirects to www; mail unchanged | PR #2 |
| 2026-12-14 | fix(infra): the publish role trusts the id-based subject GitHub sends for this repo | `infra/aws/iam/publish-trust.json`, `docs/MOVE_TO_AWS.md` | Nothing; without it every publish would have been refused by AWS | PR #1 |
| 2026-12-14 | chore(ci): the repo is public; "Publish website" runs on GitHub's machines with a `check` job on pull requests | `.github/workflows/publish-site.yml`, `docs/MOVE_TO_AWS.md`, `CLAUDE.md` | Nothing: no runner on the owner's Mac is needed for this site | PR #1 |
| 2026-12-14 | feat(site): garp.co.in into GitHub with its AWS publishing (S3 + CloudFront + Route 53) | `public/` (from the live site), `infra/aws/`, `.github/workflows/publish-site.yml`, `docs/MOVE_TO_AWS.md`, `CLAUDE.md`, `README.md` | Nothing yet: the site stays on webhostbox until the owner runs the move; then the same page is served from AWS, and garp.co.in redirects to www.garp.co.in | PR #1 |
