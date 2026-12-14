#!/usr/bin/env bash
# garp.co.in on AWS: S3 (private) + CloudFront + Route 53, replacing the shared host at webhostbox
# (Apache on 199.79.62.225, DNS on ns1/ns2.bh-41.webhostbox.net). Same pattern as keiritech.com
# (Ashu10061990/keiritech, infra/aws/site.sh). www.garp.co.in is the main address (the page's own links
# use it); garp.co.in redirects to it.
#
#   ./infra/aws/site.sh status                 what exists, what DNS says
#   ./infra/aws/site.sh zone <zonefile>        Route 53 zone garp.co.in, records copied from the webhostbox
#                                              export (apex/www keep pointing at webhostbox; mail stays Google)
#   (owner: at the registrar set the nameservers to the 4 printed; nothing changes for visitors)
#   ./infra/aws/site.sh cert                   ACM certificate (us-east-1) for apex + www, DNS-validated
#   ./infra/aws/site.sh infra                  bucket, edge function, distribution, bucket policy
#   ./infra/aws/site.sh role                   the GitHub publish role garp-site-publish (iam/)
#   ./infra/aws/site.sh upload                 publish public/ at HEAD (git), then invalidate
#   ./infra/aws/site.sh cutover                apex + www → CloudFront (the actual switch)
#   ./infra/aws/site.sh rollback               apex + www → webhostbox again
#
# Everything except `upload` and `status` creates or changes AWS resources: the owner runs those, from the
# Mac, signed in to account 425812050722. Needs: aws CLI v2, python3, git, dig. Run from the repo root.
set -euo pipefail

DOMAIN=garp.co.in
WWW="www.$DOMAIN"
REGION=ap-south-1
ACCOUNT="$(aws sts get-caller-identity --query Account --output text)"
BUCKET="garp-site-$ACCOUNT"
FN_NAME=garp-edge
OAC_NAME=garp-site
ROLE_NAME=garp-site-publish
COMMENT="garp.co.in website"
OLD_HOST_IPV4=199.79.62.225      # webhostbox's shared server (for rollback)
CF_ZONE=Z2FDTNDATAQYW2           # CloudFront's fixed hosted zone id for alias records
CACHING_OPTIMIZED=658327ea-f89d-4fab-a63d-7e88639e58f6     # managed cache policy (honours Cache-Control)
SECURITY_HEADERS=67f7725c-6f97-4210-82d7-5512b31e9d03      # managed response headers policy
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

zone_id() { aws route53 list-hosted-zones-by-name --dns-name "$DOMAIN." \
  --query "HostedZones[?Name=='$DOMAIN.' && Config.PrivateZone==\`false\`].Id | [0]" --output text | sed 's#/hostedzone/##;s#^None$##'; }
dist_id() { aws cloudfront list-distributions --query "DistributionList.Items[?Comment=='$COMMENT'].Id | [0]" --output text | sed 's#^None$##'; }
cert_arn() { aws acm list-certificates --region us-east-1 --certificate-statuses ISSUED PENDING_VALIDATION \
  --query "CertificateSummaryList[?DomainName=='$DOMAIN'].CertificateArn | [0]" --output text | sed 's#^None$##'; }

cmd_status() {
  local z d c; z="$(zone_id)"; d="$(dist_id)"; c="$(cert_arn)"
  echo "account     $ACCOUNT"
  echo "zone        ${z:-—}"
  [ -n "$z" ] && aws route53 get-hosted-zone --id "$z" --query 'DelegationSet.NameServers' --output text | tr '\t' '\n' | sed 's/^/  ns        /'
  echo "public NS   $(dig +short NS $DOMAIN | tr '\n' ' ')"
  echo "public MX   $(dig +short MX $DOMAIN | tr '\n' ' ')"
  echo "certificate ${c:-—} $([ -n "$c" ] && aws acm describe-certificate --region us-east-1 --certificate-arn "$c" --query Certificate.Status --output text)"
  echo "bucket      $(aws s3api head-bucket --bucket "$BUCKET" >/dev/null 2>&1 && echo "$BUCKET" || echo —)"
  if [ -n "$d" ]; then
    echo "distribution $d $(aws cloudfront get-distribution --id "$d" --query 'Distribution.[DomainName,Status]' --output text)"
  else echo "distribution —"; fi
  echo "role        $(aws iam get-role --role-name "$ROLE_NAME" --query Role.Arn --output text 2>/dev/null || echo —)"
  echo "apex now    $(dig +short $DOMAIN A | tr '\n' ' ')"
  echo "www now     $(dig +short $WWW | tr '\n' ' ')"
}

# ── Route 53 zone, records copied from the webhostbox zone export ─────────────────────────────
cmd_zone() {
  local file="${1:-}"; [ -s "$file" ] || { echo "usage: $0 zone <zone file exported from webhostbox / cPanel>" >&2; exit 2; }
  local z; z="$(zone_id)"
  if [ -z "$z" ]; then
    z="$(aws route53 create-hosted-zone --name "$DOMAIN" --caller-reference "garp-$(date +%s)" \
      --hosted-zone-config Comment="$COMMENT" --query HostedZone.Id --output text | sed 's#/hostedzone/##')"
    echo "created zone $z"
  fi
  python3 "$HERE/zonefile-to-route53.py" "$file" "$DOMAIN" > "$TMP/changes.json"
  echo "records to write:"; python3 -c 'import json,sys;[print("  %-6s %s"%(c["ResourceRecordSet"]["Type"],c["ResourceRecordSet"]["Name"])) for c in json.load(open(sys.argv[1]))["Changes"]]' "$TMP/changes.json"
  python3 - "$TMP/changes.json" "$DOMAIN" <<'PY'
import json,sys
ch=[c["ResourceRecordSet"] for c in json.load(open(sys.argv[1]))["Changes"]]
apex=sys.argv[2]+"."
if not any(r["Type"]=="MX" and r["Name"]==apex for r in ch):
    sys.exit("STOP: the export has no MX for the apex — Google Workspace mail would break. Fix the export first.")
PY
  aws route53 change-resource-record-sets --hosted-zone-id "$z" --change-batch "file://$TMP/changes.json" --query ChangeInfo.Status --output text
  echo "Compare with the live answers before the switch:"
  for t in A MX TXT; do echo "  $t  live: $(dig +short $DOMAIN $t | tr '\n' ' ')"; done
  echo "Next: at the registrar of $DOMAIN set the nameservers to:"; aws route53 get-hosted-zone --id "$z" --query 'DelegationSet.NameServers' --output text | tr '\t' '\n' | sed 's/^/  /'
}

# ── ACM certificate (CloudFront needs it in us-east-1) ─────────────────────────────────────────
cmd_cert() {
  local c z; c="$(cert_arn)"; z="$(zone_id)"
  [ -n "$z" ] || { echo "run 'zone' first" >&2; exit 2; }
  if [ -z "$c" ]; then
    c="$(aws acm request-certificate --region us-east-1 --domain-name "$DOMAIN" --subject-alternative-names "$WWW" \
      --validation-method DNS --query CertificateArn --output text)"; echo "requested $c"; sleep 8
  fi
  aws acm describe-certificate --region us-east-1 --certificate-arn "$c" \
    --query 'Certificate.DomainValidationOptions[].ResourceRecord' --output json > "$TMP/rr.json"
  python3 - "$TMP/rr.json" > "$TMP/val.json" <<'PY'
import json,sys
seen={}; [seen.setdefault(r["Name"],r) for r in json.load(open(sys.argv[1])) if r]
print(json.dumps({"Changes":[{"Action":"UPSERT","ResourceRecordSet":{"Name":r["Name"],"Type":r["Type"],"TTL":300,"ResourceRecords":[{"Value":r["Value"]}]}} for r in seen.values()]}))
PY
  aws route53 change-resource-record-sets --hosted-zone-id "$z" --change-batch "file://$TMP/val.json" >/dev/null
  echo "validation records written; waiting for ACM (needs the nameserver switch to be live)…"
  aws acm wait certificate-validated --region us-east-1 --certificate-arn "$c" && echo "certificate issued"
}

# ── bucket, edge function, distribution, bucket policy ─────────────────────────────────────────
cmd_infra() {
  local c; c="$(cert_arn)"
  [ -n "$c" ] && [ "$(aws acm describe-certificate --region us-east-1 --certificate-arn "$c" --query Certificate.Status --output text)" = ISSUED ] \
    || { echo "certificate not issued yet — run 'cert'" >&2; exit 2; }

  if ! aws s3api head-bucket --bucket "$BUCKET" >/dev/null 2>&1; then
    aws s3api create-bucket --bucket "$BUCKET" --region "$REGION" --create-bucket-configuration LocationConstraint="$REGION" >/dev/null
    aws s3api put-public-access-block --bucket "$BUCKET" --public-access-block-configuration \
      BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
    aws s3api put-bucket-encryption --bucket "$BUCKET" --server-side-encryption-configuration \
      '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'
    aws s3api put-bucket-versioning --bucket "$BUCKET" --versioning-configuration Status=Enabled
    aws s3api put-bucket-lifecycle-configuration --bucket "$BUCKET" --lifecycle-configuration \
      '{"Rules":[{"ID":"old-versions","Status":"Enabled","Filter":{},"NoncurrentVersionExpiration":{"NoncurrentDays":30}}]}'
    echo "bucket $BUCKET"
  fi

  local etag
  if etag="$(aws cloudfront describe-function --name "$FN_NAME" --query ETag --output text 2>/dev/null)"; then
    etag="$(aws cloudfront update-function --name "$FN_NAME" --if-match "$etag" --function-config Comment="$COMMENT",Runtime=cloudfront-js-2.0 \
      --function-code "fileb://$HERE/edge-function.js" --query ETag --output text)"
  else
    etag="$(aws cloudfront create-function --name "$FN_NAME" --function-config Comment="$COMMENT",Runtime=cloudfront-js-2.0 \
      --function-code "fileb://$HERE/edge-function.js" --query ETag --output text)"
  fi
  aws cloudfront publish-function --name "$FN_NAME" --if-match "$etag" >/dev/null
  local fn_arn; fn_arn="$(aws cloudfront describe-function --name "$FN_NAME" --stage LIVE --query FunctionSummary.FunctionMetadata.FunctionARN --output text)"

  local oac; oac="$(aws cloudfront list-origin-access-controls --query "OriginAccessControlList.Items[?Name=='$OAC_NAME'].Id | [0]" --output text | sed 's#^None$##')"
  [ -n "$oac" ] || oac="$(aws cloudfront create-origin-access-control --origin-access-control-config \
    Name=$OAC_NAME,SigningProtocol=sigv4,SigningBehavior=always,OriginAccessControlOriginType=s3 --query OriginAccessControl.Id --output text)"

  python3 - "$DOMAIN" "$WWW" "$BUCKET" "$REGION" "$oac" "$c" "$fn_arn" "$COMMENT" "$CACHING_OPTIMIZED" "$SECURITY_HEADERS" > "$TMP/dist.json" <<'PY'
import json,sys,time
dom,www,bucket,region,oac,cert,fn,comment,cache,headers=sys.argv[1:]
origin=f"{bucket}.s3.{region}.amazonaws.com"
print(json.dumps({
 "CallerReference":f"garp-{int(time.time())}","Comment":comment,"Enabled":True,
 "Aliases":{"Quantity":2,"Items":[dom,www]},"DefaultRootObject":"index.html",
 "Origins":{"Quantity":1,"Items":[{"Id":"site","DomainName":origin,"OriginAccessControlId":oac,
   "S3OriginConfig":{"OriginAccessIdentity":""}}]},
 "DefaultCacheBehavior":{"TargetOriginId":"site","ViewerProtocolPolicy":"redirect-to-https","Compress":True,
   "AllowedMethods":{"Quantity":2,"Items":["GET","HEAD"],"CachedMethods":{"Quantity":2,"Items":["GET","HEAD"]}},
   "CachePolicyId":cache,"ResponseHeadersPolicyId":headers,
   "FunctionAssociations":{"Quantity":1,"Items":[{"EventType":"viewer-request","FunctionARN":fn}]}},
 # a missing file (S3 answers 403 to CloudFront without ListBucket) shows the "page not found" page with a 404
 # status (public/404.html, built by tools/build.py; the home page until 2026-12-14)
 "CustomErrorResponses":{"Quantity":2,"Items":[
   {"ErrorCode":403,"ResponsePagePath":"/404.html","ResponseCode":"404","ErrorCachingMinTTL":60},
   {"ErrorCode":404,"ResponsePagePath":"/404.html","ResponseCode":"404","ErrorCachingMinTTL":60}]},
 # CloudFront refuses an update without the Logging block (IllegalUpdate "Logging is missing", 2026-12-14); off
 "Logging":{"Enabled":False,"IncludeCookies":False,"Bucket":"","Prefix":""},
 "PriceClass":"PriceClass_200","HttpVersion":"http2and3","IsIPV6Enabled":True,
 "ViewerCertificate":{"ACMCertificateArn":cert,"SSLSupportMethod":"sni-only","MinimumProtocolVersion":"TLSv1.2_2021"}}))
PY
  local d; d="$(dist_id)"
  if [ -z "$d" ]; then
    d="$(aws cloudfront create-distribution --distribution-config "file://$TMP/dist.json" --query Distribution.Id --output text)"
    echo "distribution $d created"
  else
    local e; e="$(aws cloudfront get-distribution-config --id "$d" --query ETag --output text)"
    # UpdateDistribution needs the whole config, every optional field included (CloudFront refused updates with
    # "Logging is missing", then "WebACLId is missing", 2026-12-14). So start from the live config and lay this
    # script's settings over it: fields it does not set keep their live values, the CallerReference included.
    aws cloudfront get-distribution-config --id "$d" --query DistributionConfig > "$TMP/live.json"
    python3 - "$TMP/dist.json" "$TMP/live.json" <<'PY'
import json,sys
def over(base,new):
    if isinstance(base,dict) and isinstance(new,dict):
        out=dict(base)
        for k,v in new.items(): out[k]=over(base.get(k),v)
        return out
    if isinstance(base,list) and isinstance(new,list) and len(base)==len(new) and all(isinstance(x,dict) for x in base+new):
        return [over(x,y) for x,y in zip(base,new)]
    return new
p,l=sys.argv[1:]; c=json.load(open(p)); live=json.load(open(l))
c.pop("CallerReference",None); json.dump(over(live,c),open(p,"w"))
PY
    aws cloudfront update-distribution --id "$d" --if-match "$e" --distribution-config "file://$TMP/dist.json" >/dev/null
    echo "distribution $d updated"
  fi

  cat > "$TMP/policy.json" <<JSON
{"Version":"2012-10-17","Statement":[{"Sid":"CloudFrontRead","Effect":"Allow","Principal":{"Service":"cloudfront.amazonaws.com"},
"Action":"s3:GetObject","Resource":"arn:aws:s3:::$BUCKET/*",
"Condition":{"StringEquals":{"AWS:SourceArn":"arn:aws:cloudfront::$ACCOUNT:distribution/$d"}}}]}
JSON
  aws s3api put-bucket-policy --bucket "$BUCKET" --policy "file://$TMP/policy.json"
  echo "next: ./infra/aws/site.sh role, then upload. Test before the switch:"
  echo "  curl -sI https://$(aws cloudfront get-distribution --id "$d" --query Distribution.DomainName --output text)/ -H 'Host: $WWW'"
}

# ── the role GitHub Actions signs in as (OIDC; no stored keys) ─────────────────────────────────
cmd_role() {
  local d; d="$(dist_id)"; [ -n "$d" ] || { echo "run 'infra' first" >&2; exit 2; }
  sed "s/__ACCOUNT__/$ACCOUNT/g" "$HERE/iam/publish-trust.json" > "$TMP/trust.json"
  sed -e "s/__ACCOUNT__/$ACCOUNT/g" -e "s/__DISTRIBUTION__/$d/g" "$HERE/iam/publish-policy.json" > "$TMP/perm.json"
  if aws iam get-role --role-name "$ROLE_NAME" >/dev/null 2>&1; then
    aws iam update-assume-role-policy --role-name "$ROLE_NAME" --policy-document "file://$TMP/trust.json"
  else
    aws iam create-role --role-name "$ROLE_NAME" --description "$COMMENT: publish from GitHub Ashu10061990/garp-website main" \
      --assume-role-policy-document "file://$TMP/trust.json" >/dev/null
  fi
  aws iam put-role-policy --role-name "$ROLE_NAME" --policy-name publish --policy-document "file://$TMP/perm.json"
  echo "role $(aws iam get-role --role-name "$ROLE_NAME" --query Role.Arn --output text)"
}

# the published files = public/ at HEAD (never untracked local files). Every staged file is stamped with the
# time of the run so `aws s3 sync` never skips a same-size change (keiritech PR #89).
export_public() { git -C "$ROOT" archive HEAD public | tar -x -C "$TMP"; find "$TMP/public" -type f -exec touch {} +; }

# ── publish ─────────────────────────────────────────────────────────────────────────────────────
cmd_upload() {
  local d; d="$(dist_id)"; [ -n "$d" ] || { echo "distribution not created yet ('infra'); nothing published"; return 0; }
  [ -z "$(git -C "$ROOT" status --porcelain public)" ] || echo "note: uncommitted changes under public/ are NOT published (HEAD only)"
  export_public
  local S="$TMP/public" B="s3://$BUCKET"
  local IMG=(--include '*.png' --include '*.jpg' --include '*.jpeg' --include '*.gif' --include '*.webp' --include '*.svg' --include '*.ico')
  local SKIP=(--exclude '.*' --exclude '*/.*' --exclude 'CLAUDE.md' --exclude '*/CLAUDE.md')
  # html: always revalidated; photos: 30 days (rename a photo to change it); anything else: 1 hour
  aws s3 sync "$S" "$B" --delete --only-show-errors --cache-control 'no-cache' --exclude '*' --include '*.html' "${SKIP[@]}"
  aws s3 sync "$S" "$B" --delete --only-show-errors --cache-control 'public, max-age=2592000' --exclude '*' "${IMG[@]}" "${SKIP[@]}"
  aws s3 sync "$S" "$B" --delete --only-show-errors --cache-control 'public, max-age=3600' \
    --exclude '*.html' "${IMG[@]/--include/--exclude}" "${SKIP[@]}"
  aws cloudfront create-invalidation --distribution-id "$d" --paths '/*' --query Invalidation.Id --output text >/dev/null
  echo "published $(find "$S" -type f | wc -l | tr -d ' ') files from $(git -C "$ROOT" rev-parse --short HEAD)"
}

# ── DNS switch ──────────────────────────────────────────────────────────────────────────────────
cmd_cutover() {
  local z d; z="$(zone_id)"; d="$(dist_id)"; [ -n "$d" ] && [ -n "$z" ] || { echo "zone / distribution missing" >&2; exit 2; }
  local cf; cf="$(aws cloudfront get-distribution --id "$d" --query Distribution.DomainName --output text)"
  aws route53 list-resource-record-sets --hosted-zone-id "$z" --output json > "$TMP/rrs.json"
  python3 - "$TMP/rrs.json" "$DOMAIN" "$cf" "$CF_ZONE" > "$TMP/cut.json" <<'PY'
import json,sys
rrs,dom,cf,cfz=json.load(open(sys.argv[1]))["ResourceRecordSets"],sys.argv[2],sys.argv[3],sys.argv[4]
names=[dom+".","www."+dom+"."]
ch=[{"Action":"DELETE","ResourceRecordSet":r} for r in rrs
    if r["Name"] in names and r["Type"] in ("A","AAAA","CNAME") and "AliasTarget" not in r]
for n in names:
    for t in ("A","AAAA"):
        ch.append({"Action":"UPSERT","ResourceRecordSet":{"Name":n,"Type":t,
          "AliasTarget":{"HostedZoneId":cfz,"DNSName":cf,"EvaluateTargetHealth":False}}})
print(json.dumps({"Comment":dom+" → CloudFront","Changes":ch}))
PY
  aws route53 change-resource-record-sets --hosted-zone-id "$z" --change-batch "file://$TMP/cut.json" --query ChangeInfo.Status --output text
  echo "switched. webhostbox keeps serving whoever still has the old answer cached (TTL); keep it until then."
}
cmd_rollback() {
  local z; z="$(zone_id)"
  aws route53 list-resource-record-sets --hosted-zone-id "$z" --output json > "$TMP/rrs.json"
  python3 - "$TMP/rrs.json" "$DOMAIN" "$OLD_HOST_IPV4" > "$TMP/rb.json" <<'PY'
import json,sys
rrs,dom,ip=json.load(open(sys.argv[1]))["ResourceRecordSets"],sys.argv[2],sys.argv[3]
names=[dom+".","www."+dom+"."]
ch=[{"Action":"DELETE","ResourceRecordSet":r} for r in rrs if r["Name"] in names and "AliasTarget" in r]
ch.append({"Action":"UPSERT","ResourceRecordSet":{"Name":dom+".","Type":"A","TTL":300,"ResourceRecords":[{"Value":ip}]}})
ch.append({"Action":"UPSERT","ResourceRecordSet":{"Name":"www."+dom+".","Type":"CNAME","TTL":300,"ResourceRecords":[{"Value":dom+"."}]}})
print(json.dumps({"Comment":"back to webhostbox","Changes":ch}))
PY
  aws route53 change-resource-record-sets --hosted-zone-id "$z" --change-batch "file://$TMP/rb.json" --query ChangeInfo.Status --output text
}

case "${1:-status}" in
  status) cmd_status ;; zone) cmd_zone "${2:-}" ;; cert) cmd_cert ;; infra) cmd_infra ;; role) cmd_role ;;
  upload) cmd_upload ;; cutover) cmd_cutover ;; rollback) cmd_rollback ;;
  *) echo "usage: $0 status|zone <file>|cert|infra|role|upload|cutover|rollback" >&2; exit 2 ;;
esac
