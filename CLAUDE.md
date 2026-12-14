# garp-website — CLAUDE.md

## Purpose
Source of https://www.garp.co.in, the website of G A R P & Associates, Chartered Accountants. Created on
2026-12-14 to move the site off the shared host at webhostbox onto the owner's AWS, published from GitHub like
keiritech.com. The owner's handbook (`~/.claude/CLAUDE.md`) sets the rules for branches, pull requests and
hosting; where it conflicts with this file on infrastructure, the handbook wins.

## Files
| Path | What it is |
|---|---|
| `public/` | Exactly what is published. `index.html` (one page: about, why us, services tabs, industries, team, offices, contact) and `photos/` (the 14 team photos it shows). Copied byte for byte from the live site on 2026-12-14 |
| `infra/aws/site.sh` | Creates and publishes the AWS side: Route 53 zone, ACM certificate, S3 bucket `garp-site-<account>`, CloudFront distribution (comment `garp.co.in website`), edge function `garp-edge`, publish role `garp-site-publish`; `upload`, `cutover`, `rollback` |
| `infra/aws/edge-function.js` | CloudFront viewer-request function: `garp.co.in` → `https://www.garp.co.in` (301), a folder address gets `index.html` |
| `infra/aws/zonefile-to-route53.py` | Turns the zone file exported from webhostbox into Route 53 records (from keiritech's copy) |
| `infra/aws/iam/` | Trust and permissions of the publish role (`__ACCOUNT__` / `__DISTRIBUTION__` filled by `site.sh role`) |
| `.github/workflows/publish-site.yml` | "Publish website" on GitHub's machines: `check` (scripts, policies, photos referenced exist) on every pull request and push; `publish` on a push to `main` that changes `public/`, `infra/aws/` or itself — runs `site.sh upload` and checks the home page answers 200 |
| `docs/MOVE_TO_AWS.md` | The one-time move from webhostbox, step by step, with who does each step |

## How it works
- The page is plain HTML with its CSS and a small script inline; fonts come from Google Fonts. No server code.
- `www.garp.co.in` is the main address (the page links to it, and the old host redirected `robots.txt` and
  `sitemap.xml` there). The bare domain redirects to it at the edge.
- A missing file shows the home page with status 404 (CloudFront custom error responses).
- Cache: `.html` `no-cache`, photos 30 days (to change a photo, give it a new file name), anything else 1 hour.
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

## Data it reads and writes
The contact form's fields (name, organisation, e-mail, phone, service, message) are sent to Keiri Tech's data API,
stored there (DynamoDB, `COL#siteEnquiries`, `kind: garp`) and mailed to office@garp.co.in. No cookies, no
analytics.

## How to test
- `bash -n infra/aws/site.sh`
- Open `public/index.html` in a browser (or `python3 -m http.server -d public 8080`) and click the menu, the
  services tabs and the team section; check the phone width.
- After a publish: `curl -sI https://www.garp.co.in/` (200, `server: AmazonS3`, `x-cache` from CloudFront) and
  `curl -sI https://garp.co.in/` (301 to www).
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
- The webhostbox hosting plan is still paid (the CA chose to leave it, 2026-12-14). webhostbox.net no longer exists;
  the server 199.79.62.225 is PDR's, so the plan is cancelled through the reseller named on its invoice.

## Change log

Newest first. Columns: date · change · files · what users notice · pull request.

| Date | Change | Files | What users notice | PR |
|---|---|---|---|---|
| 2026-12-14 | chore(dns): webhostbox's records removed from the Route 53 zone | `CLAUDE.md`, `docs/MOVE_TO_AWS.md` (the zone itself is not in the repo) | Nothing: `mail`, `webmail`, `cpanel`, `ftp` and the other cPanel names no longer resolve; the site, the certificate and mail (Google) unchanged | PR #4 |
| 2026-12-14 | feat(site): the contact form sends enquiries to office@garp.co.in | `public/index.html` (the form, its styles and script; `handleSubmit` gone), `CLAUDE.md` | "Submit Enquiry" sends the enquiry (it only showed an alert); the visitor sees "Thank you", the office gets a mail to reply to; if sending fails, an e-mail link with the message filled in. Needs keiritech PR #204 (the `garp` kind of `/api/enquiries`) live first | PR #3 |
| 2026-12-14 | docs: the move to AWS is done | `CLAUDE.md`, `docs/MOVE_TO_AWS.md` | garp.co.in is served from AWS since 2026-12-14 ~15:00 IST; garp.co.in redirects to www; mail unchanged | PR #2 |
| 2026-12-14 | fix(infra): the publish role trusts the id-based subject GitHub sends for this repo | `infra/aws/iam/publish-trust.json`, `docs/MOVE_TO_AWS.md` | Nothing; without it every publish would have been refused by AWS | PR #1 |
| 2026-12-14 | chore(ci): the repo is public; "Publish website" runs on GitHub's machines with a `check` job on pull requests | `.github/workflows/publish-site.yml`, `docs/MOVE_TO_AWS.md`, `CLAUDE.md` | Nothing: no runner on the owner's Mac is needed for this site | PR #1 |
| 2026-12-14 | feat(site): garp.co.in into GitHub with its AWS publishing (S3 + CloudFront + Route 53) | `public/` (from the live site), `infra/aws/`, `.github/workflows/publish-site.yml`, `docs/MOVE_TO_AWS.md`, `CLAUDE.md`, `README.md` | Nothing yet: the site stays on webhostbox until the owner runs the move; then the same page is served from AWS, and garp.co.in redirects to www.garp.co.in | PR #1 |
