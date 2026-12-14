# Moving garp.co.in from webhostbox to AWS

**Status 2026-12-14: steps 0–7 done.** Zone created 14:20 IST (15 records, all matching webhostbox's answers);
nameservers changed at GoDaddy and live at the .in registry at 14:37; certificate issued; CloudFront
`E1KVYAOU8S9EUA` deployed; first publish (15 files, run 49251259551) by the role; cutover done: garp.co.in and www
answer from CloudFront, garp.co.in → https://www.garp.co.in (301), MX still `1 smtp.google.com.`.
**Step 8, part done:** webhostbox's records were removed from Route 53 on 2026-12-14 (16:10 IST). The hosting plan
itself is still paid, by the CA's choice; cancel it through the reseller named on its invoice (webhostbox.net no
longer exists; the server is PDR's) whenever convenient: nothing uses it.

Today (checked 2026-12-14): `garp.co.in` and `www` → 199.79.62.225 (Apache, webhostbox shared hosting);
nameservers `ns1/ns2.bh-41.webhostbox.net`; mail on Google Workspace (MX `1 smtp.google.com.`, SPF TXT).
`app.garp.co.in` has no record (Keiri360's CORS list names it, but it is not live).

Every step except 0 and 7 creates or changes AWS or DNS: **the owner** runs them on the Mac, signed in to
account 425812050722, from a clean, up-to-date `main` of this repo. Visitors notice nothing until step 6.

| # | Step | Who | Command / place |
|---|---|---|---|
| 0 | Merge the pull request that brings the site and these scripts into `main` | owner | GitHub |
| 1 | Export the DNS zone of garp.co.in from webhostbox (cPanel → Zone Editor, or ask webhostbox support for the zone file) and save it outside the repo | owner | webhostbox |
| 2 | Route 53 zone with the same records: `./infra/aws/site.sh zone ~/garp.co.in.zone`. Check the printed list has the apex A, www, the MX and the SPF TXT (and any DKIM / Google verification TXT) | owner | Mac |
| 3 | At the registrar of garp.co.in (whoever renews the domain; likely webhostbox / its reseller) replace the nameservers with the 4 Route 53 ones printed. Wait until `dig +short NS garp.co.in` shows them; send a test mail to office@garp.co.in | owner | registrar |
| 4 | `./infra/aws/site.sh cert` (waits until ACM has validated), then `./infra/aws/site.sh infra`, then `./infra/aws/site.sh role` | owner | Mac |
| 5 | Run "Publish website" once from the repo's Actions tab (Run workflow on `main`); it runs on GitHub's machines | owner | GitHub |
| 6 | Test on the CloudFront address (`site.sh infra` prints the curl), then `./infra/aws/site.sh cutover` | owner | Mac |
| 7 | Check https://www.garp.co.in and https://garp.co.in (301 to www) on a phone and a laptop; mail still arrives | CA / Claude | browser |
| 8 | After a week with no problem: end the webhostbox hosting plan (keep the domain registration), and delete `mail`, `webmail`, `cpanel` from the Route 53 zone | owner | webhostbox, Mac |

Rollback after step 6: `./infra/aws/site.sh rollback` points apex and www back at 199.79.62.225 (only while
the webhostbox plan is still paid; the site there is the old copy, without the contact form that sends).

Notes
- The OIDC trust (`infra/aws/iam/publish-trust.json`) uses the subject GitHub sends for this repo, with the owner's
  and the repo's ids: `repo:Ashu10061990@135077643/garp-website@1496005018:ref:refs/heads/main` (checked with
  `gh api repos/Ashu10061990/garp-website/actions/oidc/customization/sub`, 2026-12-14; keiritech's is the same form).
- The zone file: webhostbox refused a zone transfer, so on 2026-12-14 the records were rebuilt from the
  nameservers' answers (about 70 usual names asked; no wildcard): 15 record sets, all matching the live answers.
  Google DKIM (`google._domainkey`) is not set up, so there is none to copy. Keep the file outside this repo.
- The repo is public (2026-12-14), so the action runs free on GitHub's machines; no runner on the Mac. Never put a
  secret, a client file or a zone export in it.
- Cost: S3 and CloudFront for one page are a few rupees a month; a Route 53 zone is USD 0.50 a month.
