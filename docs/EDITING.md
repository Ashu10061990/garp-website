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
| An office | `content/offices/<name>.md` |
| The firm's facts, FRN, peer review, phone, e-mail, About text | `content/firm.md` |
| A due date in the compliance calendar | `content/compliance-calendar.md` |
| The privacy notice and disclaimer | `content/privacy.md` |
| A government or regulator website on Useful links | `content/useful-links.md`: a line `- [Name](https://address): what it is for` under its group. Official sites only (ICAI allows links to government, regulators and professional bodies, never to a vendor or another firm); open the address first and change `checked:` to the date |
| The "Latest from the tax departments" headlines | Nothing to edit: `tools/updates.py` collects them every morning into `content/updates.json` (never edit that file by hand) and the daily rebuild opens a pull request when they change; merge it to publish. To refresh now: `python3 tools/updates.py && python3 tools/build.py`. They show in the "Live updates" panel on the right of the home page's first screen and on Insights. Only official sources, never a private publisher's (ICAI) |
| A stock photograph (banner or card) | `public/images/` and a row in `content/photos.md` (below) |

### Adding or changing a stock photograph

1. Only free photographs from https://unsplash.com (search with "Free" selected; never the "Unsplash+" ones), and
   only places, buildings and objects: **no people**, so no one takes a model for the firm's staff or clients.
2. Save two files in `public/images/`: `<name>.jpg` 1600×640 (the banner) and `<name>-card.jpg` 720×450 (the card),
   under 400 KB each. From the photo's page, "Download" gives the original; any editor can crop it.
3. Add the row `| <name> | https://unsplash.com/photos/<its page> |` to `content/photos.md`. The build stops if a
   photograph is used but not listed there, or a file is missing.
4. A service, sector or office uses `svc-<file name>`, `sec-<file name>` or `off-<file name>`; an insight names its
   photograph with `image: <name>` (else it takes its practice area's).
5. Photographs are cached for 30 days: to change one, give the new file a new name.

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
