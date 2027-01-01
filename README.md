# Shadowrocket Premium

Generic domain-filtering rules for Shadowrocket. No personal configurations, VPN credentials, network addresses, private hostnames, Wi-Fi names or certificates belong in this public repository.

## Feeds

| Channel | Raw domain set |
| --- | --- |
| Stable | [ads-tracking.list](https://raw.githubusercontent.com/Game2Freak/Shadowrocket-Premium/main/stable/ads-tracking.list) |
| Beta | [ads-tracking.list](https://raw.githubusercontent.com/Game2Freak/Shadowrocket-Premium/main/beta/ads-tracking.list) |

In your own private configuration, add **one** of these lines in the `[Rule]` section, after any required local exceptions and before the final catch-all rule:

```ini
DOMAIN-SET,https://raw.githubusercontent.com/Game2Freak/Shadowrocket-Premium/main/stable/ads-tracking.list,REJECT
```

For beta testing, substitute `beta` for `stable`. Retain a known-good local configuration and existing blocklists. Stable 1.1.0 (profile v2.5) and beta both currently contain the same 45 entries. The five added analytics suffixes were tested in the Away beta profile before promotion. Experimental changes go to beta first, and only tested changes are promoted to stable. Refresh remote rule sets in Shadowrocket to retrieve changes. Domain rules cannot block every ad, and false positives are possible.

## Validation and rollback

Run `python3 scripts/validate.py` from the repository root. Validation checks format, duplicates, sorting, redundant suffixes, and a limited list of protected domains; it does not verify runtime compatibility or whether a domain should be blocked. Inspect changes before promotion. To roll back, restore a known-good feed from Git history or use a raw URL pinned to its commit SHA, then refresh the remote rules. Do not automatically promote beta.

## Compatibility and safety

Stable 1.1.0 includes five additional analytics collection suffixes, not entire service providers. These may overlap existing third-party lists and can still affect legitimate analytics-dependent features. Report a suspected false positive with the exact hostname and channel (never share credentials or private network details). If both channels contain the same rule, revert to the previous known-good pinned feed in [VERSIONS.md]; if a separate existing list also blocks the hostname, inspect its matching rule. Avoid broad allowlists or changing VPN routing just to bypass a block. No TLS interception or security setting changes are required. A syntax pass is not an app compatibility test.

For threat filtering, use a reputable threat-blocking DNS resolver, such as [Quad9 secure DNS](https://docs.quad9.net/services/); this repository is an analytics/ad filter and does not claim to provide independent malware detection.

## Upstream monitoring (beta 2)

The [upstream health workflow](https://github.com/Game2Freak/Shadowrocket-Premium/actions/workflows/upstream-health.yml) checks the public Sukka reject and OISD Big (Surge-format mirror) endpoints daily at approximately 06:23 UTC and on demand. It tests download status, format and minimum size, and compares a normalized SHA-256 digest and unique-entry count with the previous successful report (when available). Changes of at least 20% in size are flagged for review. Reports contain metadata only and expire after 30 days; no third-party list is copied or promoted. Failed health checks do not alter your configurations. The phone must still refresh upstream feeds independently; their existing URLs remain live and are not pinned by this repository.

The validation workflow reports additions/removals to the two local feeds and runs health-monitor unit tests. Check the Actions tab for results; use [known-good rollback URLs](VERSIONS.md) if needed. GitHub may delay scheduled runs and disable scheduling on inactive public repositories. A health check cannot determine whether a listed domain is appropriate to block.

### Compatibility exceptions

No new allowlist entries are shipped without a confirmed false positive. If an app fails, compare stable and beta (or the previous pinned baseline if they are identical), review Shadowrocket's matching rule and hostname, and remove or narrow the offending beta suffix where possible. If a separate external list is the cause, place a narrowly scoped exception before the offending list in the private profile using the existing scene's appropriate routing policy (never blanket bypass the VPN). Keep authentication, security and LAN routes intact; verify on the phone before promoting.

## Beta 3 diagnostics and workflow dependencies

Health summaries now include HTTP status, file size, unique/exact/suffix counts, duplicate rows, malformed percentages and categories, and elapsed check time. The metadata artifact distinguishes normalized rule changes from changes to file bytes (including comments or ordering). The monitor's conservative grammar is not a complete Shadowrocket parser; unusual rows are review signals, not proof of invalid Shadowrocket rules. The monitor does not copy upstream entries or change them. Warnings and large count changes are surfaced in GitHub Actions annotations; no automated promotions or notifications outside GitHub are configured.

Workflow actions are pinned to reviewed upstream commit SHAs (checkout v6 and upload-artifact v7, both declaring Node 24). Dependabot is configured weekly to propose GitHub Actions dependency updates for review; no automatic merging is configured.
