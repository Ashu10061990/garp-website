# Editing the website through GitHub

Everything a visitor reads on www.garp.co.in comes from the Markdown files in `content/`. To change the site,
change a file there in a pull request; when the owner merges it, the site is rebuilt and published in about two
minutes. Nobody edits `public/` by hand.

Before writing anything, read `docs/ICAI_RULES_AND_BRAND.md`: no claims of being the best or leading, no "why choose
us", no client names without the client's written permission, no fees, no testimonials, no rankings or empanelment.

## Two ways to make a change

**On github.com (no software needed).**

1. Open https://github.com/Ashu10061990/garp-website, go to the `content/` folder and the file to change, and press
   the pencil icon. To add a file, open the folder and choose **Add file → Create new file**.
2. When done, choose **Commit changes… → Create a new branch … and start a pull request**, then **Propose changes**
   and **Create pull request**.
3. The pull request still has to be built: on a computer with the repo, check out the branch and run
   `python3 tools/build.py`, then commit the changes in `public/` to the same branch. (Claude Code can do this:
   "build the garp site for pull request N".)

**On a computer with the repo (or with Claude Code).**

```bash
git checkout main && git pull --ff-only
git checkout -b content/<short-name>
# edit or add files in content/
python3 tools/build.py
python3 tools/build.py --check
git add content public && git commit -m "content: <what changed>"
git push -u origin content/<short-name>
gh pr create
```

Preview before the pull request: `python3 -m http.server -d public 8080` and open http://localhost:8080.

## What lives where

| To change | Edit |
|---|---|
| An insight (article, tax alert, GST update, checklist, budget note, newsletter) | `content/insights/` — copy `_template.md` |
| A job opening | `content/careers/` — copy `_template.md` |
| The careers and articleship text | `content/careers.md` |
| A practice area | `content/services/<name>.md` |
| A sector | `content/sectors/<name>.md` |
| A person | `content/people/<name>.md`, and the photo in `public/photos/` |
| A professional event and its photographs | `content/events/` — copy `_template.md`; see "Professional events" below |
| An office | `content/offices/<name>.md` |
| A checklist on Downloads | `content/downloads/<name>.md`: `group:` is `registrations`, `accounts` or `returns`; a process flow is a block between ` ```flow ` and ` ``` ` with one box a line, as in `sop-tds-return.md`; `- ` is an item to tick, `* ` a note; change `checked:` to the day you read the rules. Then `python3 tools/checklist_pdf.py` (needs `pip install reportlab`) and `python3 tools/build.py`. Sources: `docs/CHECKLIST_SOURCES.md` |
| The firm's facts, FRN, peer review, phone, e-mail, About text | `content/firm.md` |
| A due date in the compliance calendar | `content/compliance-calendar.md` |
| The privacy notice and disclaimer | `content/privacy.md` |
| A government or regulator website on Useful links | `content/useful-links.md`: a line `- [Name](https://address): what it is for` under its group. Official sites only (ICAI allows links to government, regulators and professional bodies, never to a vendor or another firm); open the address first and change `checked:` to the date |
| The "Latest from the tax departments" headlines | Nothing to edit: `tools/updates.py` collects them every morning into `content/updates.json` (never edit that file by hand) and the daily rebuild opens a pull request when they change; merge it to publish. To refresh now: `python3 tools/updates.py && python3 tools/build.py`. They show in the "Latest updates" panel on the right of the home page's first screen and on Insights. Only official sources, never a private publisher's (ICAI) |

### Photographs

Passport-style photographs of the firm's own people (`public/photos/`), and photographs of professional events (below).
**No stock photographs, office pictures, outings, festivals, AI-made pictures or other images** (see
`docs/ICAI_RULES_AND_BRAND.md`).
Banners and cards use a plain colour and a line icon, chosen by `icon:` in the service's or sector's file.

### Professional events

ICAI allows a gallery of professional events the firm organised, or where a partner gave a lecture, and no other event
(para 3.3.9). The page `/events/` and the links to it (the footer, the G A R P Team page, search) appear by themselves
with the first event, and disappear with the last.

1. Ask everyone who can be recognised. Leave out children, client papers and screens. Remember that this repository is
   public: a photograph is public as soon as it is pushed, before the merge.
2. Prepare the photographs: `python3 tools/event_photos.py 2027-01-15-gst-training ~/Downloads/a.jpg ~/Downloads/b.jpg`.
   It turns them upright, makes them small, removes the place and phone details, and prints the lines for step 3.
   (Or give the photographs to Claude Code: "add this event to the garp site".)
3. Copy `content/events/_template.md` to `content/events/2027-01-15-gst-training.md`, fill it in and paste the lines
   under `## Photographs`, with a factual caption for each.
4. Build and open a pull request as above. The build stops if the event is neither `organised` nor a partner's
   `lecture`, if `consent: yes` is missing, or if a photograph is too large or still carries hidden details.

## How a content file is written

The part between the two `---` lines holds the fields (`key: value`, one per line; lines starting with `#` are
notes). Below it is the text, in Markdown:

```
## A heading
A paragraph. **Bold**, *italic*, [a link](https://www.gst.gov.in).

- a list item
1. a numbered item

| Column | Column |
|---|---|
| cell | cell |
```

- **Insights**: name the file `YYYY-MM-DD-short-title.md`; the date is dropped from the address
  (`/insights/short-title/`). `type` becomes a filter on the Insights page. `services` and `sectors` (file names,
  separated by commas) put the insight on those pages. `author` is a file name in `content/people/`, or empty for
  the firm. Add `updated: YYYY-MM-DD` when the law changes and the note is revised; every insight ends with a
  notice that it reflects the law on that date.
- **Openings**: `closes` is the last date to apply; the opening disappears in the first build after it.
- **Services**: the text before the first `##` is the introduction; each `##` heading is a card of the service.
  Three headings are special: `## How the work is done`, `## Who it is for` and `## Frequently asked questions`
  (whose questions are `### Question` headings). `contacts` are people's file names; `sectors` link sector pages.
- **People**: `partner: yes` puts a person among the partners. `order` sets the order on every list.
- **Draft**: `draft: yes` keeps a file off the site. A file whose name starts with `_` is never published.

`python3 tools/build.py` stops with the file and line if a field is missing, a date is malformed or a name in
`services`, `sectors`, `contacts` or `author` does not exist.

## Things that change only when someone builds

The site changes only when a pull request is merged. An insight dated in the future, an opening past its closing
date and the peer review line after 31 May 2029 depend on the date: the "Scheduled rebuild" action builds the site
every morning at 06:00 IST and, when the date has changed a page, opens a pull request labelled
`scheduled-rebuild`. Merge it and the change goes live. So an insight can be merged days ahead with a future
`date:`; it appears after the morning's pull request for that day is merged.
