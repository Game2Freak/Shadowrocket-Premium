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

For beta testing, substitute `beta` for `stable`. Retain a known-good local configuration and existing blocklists. Stable contains 40 baseline entries; beta currently contains 45 entries. Experimental changes go to beta first, and only tested changes are promoted to stable. Refresh remote rule sets in Shadowrocket to retrieve changes. Domain rules cannot block every ad, and false positives are possible.

## Validation and rollback

Run `python3 scripts/validate.py` from the repository root. Validation checks format, duplicates, sorting, redundant suffixes, and a limited list of protected domains; it does not verify runtime compatibility or whether a domain should be blocked. Inspect changes before promotion. To roll back, restore a known-good feed from Git history or use a raw URL pinned to its commit SHA, then refresh the remote rules. Do not automatically promote beta.

## Compatibility and safety

Beta 1.1.0 adds five analytics collection suffixes, not entire service providers. These may overlap existing third-party lists and can still affect legitimate analytics-dependent features. Report a suspected false positive with the exact hostname and channel (never share credentials or private network details). Revert to stable first; if a separate existing list also blocks the hostname, inspect its matching rule. Avoid broad allowlists or changing VPN routing just to bypass a block. No TLS interception or security setting changes are required. A syntax pass is not an app compatibility test.

For threat filtering, use a reputable threat-blocking DNS resolver, such as [Quad9 secure DNS](https://docs.quad9.net/services/); this repository is an analytics/ad filter and does not claim to provide independent malware detection.
