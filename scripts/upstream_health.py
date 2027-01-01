"""Read-only health monitor for the upstream DOMAIN-SET feeds."""
import argparse
import hashlib
import http.client
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, HTTPRedirectHandler, build_opener

SOURCES = {
    "Sukka": ("https://ruleset.skk.moe/List/domainset/reject.conf", 1000),
    "OISD Big (Surge format)": ("https://raw.githubusercontent.com/entropi-hk/surge-rule-sets/main/blocklist-domain-sets/oisd-big.txt", 10000),
}
MAX_BYTES = 32 * 1024 * 1024
ALLOWED_HOSTS = {"ruleset.skk.moe", "raw.githubusercontent.com"}
DOMAIN = re.compile(r"(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+(?:[a-z]{2,63}|xn--[a-z0-9-]{2,59})")

class SafeRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urlsplit(newurl)
        if target.scheme != "https" or target.hostname not in ALLOWED_HOSTS or target.username or target.password or target.port not in (None, 443):
            raise ValueError("Unexpected redirect destination")
        return super().redirect_request(req, fp, code, msg, headers, newurl)

def inspect_payload(data, minimum):
    text = data.decode("utf-8-sig")
    entries = set()
    invalid = duplicates = 0
    for raw in text.splitlines():
        line = raw.strip().lower()
        if not line or line.startswith(("#", ";", "//", "!")):
            continue
        suffix = line.startswith(".")
        host = line[1:] if suffix else line
        try:
            ascii_host = host.encode("idna").decode("ascii")
        except UnicodeError:
            invalid += 1
            continue
        if len(ascii_host) > 253 or not DOMAIN.fullmatch(ascii_host):
            invalid += 1
            continue
        item = ("." if suffix else "") + ascii_host
        if item in entries:
            duplicates += 1
        entries.add(item)
    valid = len(entries) + duplicates
    fraction = invalid / max(1, valid + invalid)
    result = {
        "entries": len(entries), "duplicates": duplicates, "invalid": invalid,
        "bytes": len(data), "sha256": hashlib.sha256(("\n".join(sorted(entries)) + "\n").encode()).hexdigest(),
    }
    if len(entries) < minimum or fraction > 0.005:
        result.update(status="failed", detail="Too few valid entries or over 0.5% malformed rows")
    elif invalid:
        result.update(status="warning", detail="Some malformed rows; inspect upstream before relying on them")
    else:
        result.update(status="ok", detail="Format and minimum size checks passed")
    return result

def check_source(url, minimum):
    request = Request(url, headers={"User-Agent": "Shadowrocket-Premium-Health/1.0", "Accept": "text/plain, */*"})
    with build_opener(SafeRedirect()).open(request, timeout=25) as response:
        if response.status != 200:
            raise ValueError(f"Unexpected HTTP status {response.status}")
        if response.headers.get_content_type() == "text/html":
            raise ValueError("Received HTML rather than a domain list")
        data = response.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Response exceeded configured size limit")
    return inspect_payload(data, minimum)

def compare(current, previous):
    if current["status"] == "failed":
        return "Unavailable or invalid"
    if not previous or not previous.get("sha256"):
        return "Initial baseline"
    if current["sha256"] == previous["sha256"]:
        return "Unchanged"
    old = previous.get("entries", 0)
    delta = current["entries"] - old
    flag = " — REVIEW large count change" if old and abs(delta) / old >= 0.20 else ""
    return f"Changed ({delta:+,} entries){flag}"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--output", type=Path, default=Path("upstream-health.json"))
    args = parser.parse_args()
    previous = {}
    if args.previous and args.previous.is_file():
        try:
            previous = json.loads(args.previous.read_text()).get("sources", {})
            if not isinstance(previous, dict) or any(not isinstance(r, dict) for r in previous.values()):
                previous = {}
        except (ValueError, OSError, AttributeError):
            print("Previous report unavailable; creating a fresh baseline")
    reports = {}
    summary = ["## Upstream domain-set health", "", "| Source | Status | Unique entries | Change |", "|---|---|---:|---|"]
    for name, (url, minimum) in SOURCES.items():
        try:
            report = check_source(url, minimum)
        except (OSError, ValueError, TimeoutError, http.client.HTTPException) as exc:
            report = {"status": "failed", "detail": f"{type(exc).__name__}: upstream request or validation failed"}
        report["change"] = compare(report, previous.get(name))
        reports[name] = report
        summary.append(f"| {name} | {report['status']} | {report.get('entries', 0):,} | {report['change']} |")
        print(f"{name}: {report['status']}; {report['detail']}; {report['change']}")
    summary += ["", "Read-only check. No feeds are copied, changed, or promoted. Availability from a GitHub runner does not prove availability on a phone."]
    args.output.write_text(json.dumps({"checked_utc": datetime.now(timezone.utc).isoformat(), "sources": reports}, indent=2) + "\n")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write("\n".join(summary) + "\n")
    return int(any(r["status"] == "failed" for r in reports.values()))

if __name__ == "__main__":
    sys.exit(main())
