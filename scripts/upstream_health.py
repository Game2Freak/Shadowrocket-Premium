"""Read-only health monitor for the upstream DOMAIN-SET feeds."""
import argparse
import hashlib
import http.client
import json
import os
import re
import sys
import time
from collections import Counter
from urllib.error import HTTPError, URLError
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

def inspect_payload(data, minimum, entries_out=None):
    text = data.decode("utf-8-sig")
    entries = set()
    invalid = duplicates = comments = 0
    reasons = Counter()
    for raw in text.splitlines():
        line = raw.strip().lower()
        if not line:
            continue
        if line.startswith(("#", ";", "//", "!")):
            comments += 1
            continue
        suffix = line.startswith(".")
        host = line[1:] if suffix else line
        try:
            ascii_host = host.encode("idna").decode("ascii")
        except UnicodeError:
            invalid += 1
            reasons["IDNA encoding rejected"] += 1
            continue
        if len(ascii_host) > 253 or not DOMAIN.fullmatch(ascii_host):
            invalid += 1
            if len(ascii_host) > 253:
                reasons["Overlong hostname"] += 1
            elif any(c.isspace() for c in host):
                reasons["Whitespace or hosts-file row"] += 1
            elif "*" in host:
                reasons["Wildcard syntax"] += 1
            elif "." not in ascii_host:
                reasons["Single-label entry"] += 1
            else:
                reasons["Other hostname syntax"] += 1
            continue
        item = ("." if suffix else "") + ascii_host
        if item in entries:
            duplicates += 1
        entries.add(item)
    if entries_out is not None:
        entries_out.update(entries)
    valid = len(entries) + duplicates
    fraction = invalid / max(1, valid + invalid)
    result = {
        "entries": len(entries), "duplicates": duplicates, "invalid": invalid,
        "invalid_percent": round(fraction * 100, 5), "invalid_reasons": dict(reasons),
        "comment_rows": comments, "suffix_entries": sum(e.startswith(".") for e in entries),
        "exact_entries": sum(not e.startswith(".") for e in entries),
        "raw_sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data), "sha256": hashlib.sha256(("\n".join(sorted(entries)) + "\n").encode()).hexdigest(),
    }
    if len(entries) < minimum or fraction > 0.005:
        result.update(status="failed", detail="Too few valid entries or over 0.5% malformed rows")
    elif invalid:
        result.update(status="warning", detail="Rows outside monitor grammar; review categories (not proof of Shadowrocket rejection)")
    else:
        result.update(status="ok", detail="Format and minimum size checks passed")
    return result

def check_source(url, minimum, entries_out=None):
    started = time.monotonic()
    request = Request(url, headers={"User-Agent": "Shadowrocket-Premium-Health/1.1", "Accept": "text/plain, */*"})
    with build_opener(SafeRedirect()).open(request, timeout=25) as response:
        if response.status != 200:
            raise ValueError(f"Unexpected HTTP status {response.status}")
        if response.headers.get_content_type() == "text/html":
            raise ValueError("Received HTML rather than a domain list")
        data = response.read(MAX_BYTES + 1)
        http_status = response.status
        content_type = response.headers.get_content_type()
    if len(data) > MAX_BYTES:
        raise ValueError("Response exceeded configured size limit")
    result = inspect_payload(data, minimum, entries_out)
    result.update(http_status=http_status, content_type=content_type, elapsed_ms=round((time.monotonic() - started)*1000))
    return result

def compare(current, previous):
    if current["status"] == "failed":
        return "Unavailable or invalid"
    if not previous or not previous.get("sha256"):
        return "Initial baseline"
    if current["sha256"] == previous["sha256"]:
        if previous.get("raw_sha256") and current.get("raw_sha256") != previous["raw_sha256"]:
            return "Rules unchanged (file bytes changed)"
        return "Unchanged"
    old = previous.get("entries", 0)
    if not isinstance(old, int) or old < 0:
        return "Initial baseline"
    delta = current["entries"] - old
    flag = " — REVIEW large count change" if old and abs(delta) / old >= 0.20 else ""
    return f"Changed ({delta:+,} entries){flag}"

def covers(rule, upstream):
    """Conservative suffix coverage, not a Shadowrocket runtime parser."""
    suffix = rule.startswith(".")
    host = rule[1:] if suffix else rule
    labels = host.split(".")
    if not suffix and host in upstream:
        return True
    return any("." + ".".join(labels[i:]) in upstream for i in range(len(labels) - 1))

def coverage_counts(local_rules, upstream):
    return {
        "local_unique": len(local_rules),
        "covered": sum(covers(rule, upstream) for rule in local_rules),
    }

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
    upstream_entries = {}
    summary = ["## Upstream domain-set health", "", "| Source | Status | HTTP | Unique entries | Invalid rows | Size (MiB) | Change |", "|---|---|---:|---:|---:|---:|---|"]
    for name, (url, minimum) in SOURCES.items():
        try:
            entries = set()
            report = check_source(url, minimum, entries)
            if report["status"] != "failed":
                upstream_entries[name] = entries
        except HTTPError as exc:
            report = {"status": "failed", "http_status": exc.code, "detail": f"HTTP {exc.code}"}
        except URLError as exc:
            report = {"status": "failed", "detail": f"Network error ({type(exc.reason).__name__})"}
        except (OSError, ValueError, TimeoutError, http.client.HTTPException) as exc:
            report = {"status": "failed", "detail": f"{type(exc).__name__}: upstream request or validation failed"}
        report["change"] = compare(report, previous.get(name))
        reports[name] = report
        http = report.get("http_status", "—")
        count = f"{report['entries']:,}" if "entries" in report else "—"
        invalid = f"{report['invalid']:,} ({report['invalid_percent']}%)" if "invalid" in report else "—"
        size = f"{report['bytes'] / (1024*1024):.2f}" if "bytes" in report else "—"
        summary.append(f"| {name} | {report['status']} | {http} | {count} | {invalid} | {size} | {report['change']} |")
        print(f"{name}: {report['status']}; {report['detail']}; {report['change']}")
        if report.get("invalid_reasons"):
            print(f"{name}: invalid row categories: {report['invalid_reasons']}")
        if report["status"] == "warning" or "REVIEW" in report["change"]:
            print(f"::warning title=Upstream review::{name}: check the job summary")
    summary += ["", "### Diagnostic details", ""]
    for name, report in reports.items():
        summary.append(f"- **{name}:** {report['detail']}")
        if "entries" in report:
            summary.append(f"  - Exact: {report['exact_entries']:,}; suffix: {report['suffix_entries']:,}; duplicate rows: {report['duplicates']:,}; comments: {report['comment_rows']:,}; check: {report.get('elapsed_ms', 0):,} ms.")
            if report["invalid_reasons"]:
                summary.append("  - Rows outside monitor grammar: " + "; ".join(f"{reason}: {count:,}" for reason, count in sorted(report["invalid_reasons"].items())) + ".")
    coverage = {}
    summary += ["", "### Generic feed overlap (diagnostic only)", "",
                "| Local channel | Upstream | Covered rules | Total local rules |",
                "|---|---|---:|---:|"]
    root = Path(__file__).resolve().parent.parent
    for channel in ("stable", "beta"):
        local = set()
        try:
            result = inspect_payload((root / channel / "ads-tracking.list").read_bytes(), 1, local)
        except (OSError, UnicodeError):
            continue
        if result["status"] == "failed":
            continue
        coverage[channel] = {}
        for name, entries in upstream_entries.items():
            count = coverage_counts(local, entries)
            coverage[channel][name] = count
            summary.append(f"| {channel} | {name} | {count['covered']} | {count['local_unique']} |")
        if len(upstream_entries) == len(SOURCES):
            combined = set().union(*upstream_entries.values())
            count = coverage_counts(local, combined)
            coverage[channel]["Combined"] = count
            summary.append(f"| {channel} | Combined | {count['covered']} | {count['local_unique']} |")
    summary += ["", "A local suffix is covered only by an identical or ancestor upstream suffix; exact rules cannot cover a whole suffix. Unavailable upstreams are omitted. Overlap is intentional for fallback and never automatically removes rules."]
    summary += ["", "Read-only check. No feeds are copied, changed, or promoted. Availability from a GitHub runner does not prove availability on a phone."]
    args.output.write_text(json.dumps({"checked_utc": datetime.now(timezone.utc).isoformat(), "sources": reports, "coverage": coverage}, indent=2) + "\n")
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as out:
            out.write("\n".join(summary) + "\n")
    return int(any(r["status"] == "failed" for r in reports.values()))

if __name__ == "__main__":
    sys.exit(main())
