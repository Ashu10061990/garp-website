#!/usr/bin/env python3
"""Turn the zone-file export (BIND format) of the old DNS host (webhostbox / cPanel) into a Route 53
change batch (used by site.sh zone). Copied from keiritech's infra/aws/zonefile-to-route53.py.

Copies every record except the zone's own SOA and NS (Route 53 has its own) and GoDaddy-style
domain-connect helpers. The apex and www are copied as they are (still the old host), so switching the
nameservers changes nothing for visitors; `site.sh cutover` moves them to CloudFront later.
A CNAME at the apex (not allowed in Route 53) is reported and skipped.
"""
import json
import sys
from collections import OrderedDict


def main():
    path, domain = sys.argv[1], sys.argv[2].rstrip(".")
    origin, ttl_default, last_name = domain + ".", 3600, None
    sets = OrderedDict()
    skipped = []
    data = open(path, encoding="utf-8", errors="replace").read()
    # join parenthesised multi-line records (SOA)
    lines, buf, depth = [], "", 0
    for raw in data.splitlines():
        line = strip_comment(raw)
        if not line.strip() and not buf:
            continue
        depth += line.count("(") - line.count(")")
        buf += (" " if buf else "") + line.replace("(", " ").replace(")", " ")
        if depth <= 0:
            lines.append((raw[:1].isspace(), buf)); buf, depth = "", 0

    for leading_space, line in lines:
        tok = split(line)
        if not tok:
            continue
        if tok[0].upper() == "$ORIGIN":
            origin = tok[1] if tok[1].endswith(".") else tok[1] + "."; continue
        if tok[0].upper() == "$TTL":
            ttl_default = int(tok[1]); continue
        if leading_space:
            name = last_name
        else:
            name, tok = fqdn(tok[0], origin), tok[1:]
        last_name = name
        ttl = ttl_default
        while tok and (tok[0].isdigit() or tok[0].upper() in ("IN", "CH", "HS")):
            if tok[0].isdigit():
                ttl = int(tok[0])
            tok = tok[1:]
        if not tok:
            continue
        rtype, rdata = tok[0].upper(), tok[1:]
        if rtype in ("SOA",) or (rtype == "NS" and name == domain + "."):
            continue
        if rtype == "CNAME" and name == domain + ".":
            skipped.append(f"apex CNAME {' '.join(rdata)} (not allowed; apex goes to CloudFront at cutover)"); continue
        if rtype in ("CNAME", "NS", "PTR"):
            value = fqdn(rdata[0], origin)
        elif rtype == "MX":
            value = f"{rdata[0]} {fqdn(rdata[1], origin)}"
        elif rtype == "SRV":
            value = f"{rdata[0]} {rdata[1]} {rdata[2]} {fqdn(rdata[3], origin)}"
        elif rtype in ("TXT", "SPF"):
            value = " ".join(quote(t) for t in rdata)
        elif rtype == "CAA":
            value = f"{rdata[0]} {rdata[1]} {quote(rdata[2])}"
        elif rtype in ("A", "AAAA"):
            value = rdata[0]
        else:
            skipped.append(f"{rtype} {name}"); continue
        if "_domainconnect" in name:
            skipped.append(f"{rtype} {name} (domain-connect helper)"); continue
        key = (name, rtype)
        s = sets.setdefault(key, {"Name": name, "Type": rtype, "TTL": ttl, "ResourceRecords": []})
        s["TTL"] = min(s["TTL"], ttl)
        if {"Value": value} not in s["ResourceRecords"]:
            s["ResourceRecords"].append({"Value": value})

    for s in skipped:
        print("skipped: " + s, file=sys.stderr)
    print(json.dumps({"Comment": "copied from the old zone of " + domain,
                      "Changes": [{"Action": "UPSERT", "ResourceRecordSet": s} for s in sets.values()]}))


def strip_comment(line):
    out, q = [], False
    for ch in line:
        if ch == '"':
            q = not q
        if ch == ";" and not q:
            break
        out.append(ch)
    return "".join(out).rstrip()


def split(line):
    out, cur, q = [], "", False
    for ch in line:
        if ch == '"':
            q = not q; cur += ch; continue
        if ch.isspace() and not q:
            if cur:
                out.append(cur); cur = ""
            continue
        cur += ch
    if cur:
        out.append(cur)
    return out


def fqdn(name, origin):
    if name == "@":
        return origin
    if name.endswith(".@"):          # some hosts write _sip._tls.@ for _sip._tls.<domain>
        name = name[:-2]
    return name if name.endswith(".") else f"{name}.{origin}"


def quote(t):
    t = t.strip('"')
    # Route 53: one string ≤ 255 characters; split longer ones (DKIM keys)
    chunks = [t[i:i + 255] for i in range(0, len(t), 255)] or [""]
    return " ".join('"' + c.replace('"', '\\"') + '"' for c in chunks)


if __name__ == "__main__":
    main()
