# Moving garp.co.in from webhostbox to AWS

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
| 5 | Register a self-hosted runner for this repo labelled `garp-site-mac` (GitHub → repo Settings → Actions → Runners → New, into `~/actions-runner-garp-site`, `./svc.sh install && ./svc.sh start`), then run "Publish website" once from the Actions tab (or `./infra/aws/site.sh upload`) | owner | GitHub, Mac |
| 6 | Test on the CloudFront address (`site.sh infra` prints the curl), then `./infra/aws/site.sh cutover` | owner | Mac |
| 7 | Check https://www.garp.co.in and https://garp.co.in (301 to www) on a phone and a laptop; mail still arrives | CA / Claude | browser |
| 8 | After a week with no problem: end the webhostbox hosting plan (keep the domain registration), and delete `mail`, `webmail`, `cpanel` from the Route 53 zone | owner | webhostbox, Mac |

Rollback after step 6: `./infra/aws/site.sh rollback` points apex and www back at 199.79.62.225 (only while
the webhostbox plan is still paid).

Notes
- The OIDC trust (`infra/aws/iam/publish-trust.json`) uses GitHub's standard subject
  `repo:Ashu10061990/garp-website:ref:refs/heads/main`. keiritech's role uses a customised subject with ids; if the
  account customises the OIDC subject for new repos too, check `gh api repos/Ashu10061990/garp-website/actions/oidc/customization/sub`
  and use the same form.
- If the owner prefers not to run a third runner, making this repo public would let the action run on GitHub's
  free machines (`runs-on: ubuntu-24.04`); the site's files are public anyway. That is the owner's decision.
- Cost: S3 and CloudFront for one page are a few rupees a month; a Route 53 zone is USD 0.50 a month.
