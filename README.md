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

For beta testing, substitute `beta` for `stable`. Retain a known-good local configuration and existing blocklists. Initially both feeds contain the same 40 domains; future experimental changes go to beta first, and only tested changes are promoted to stable. Refresh remote rule sets in Shadowrocket to retrieve changes. Domain rules cannot block every ad, and false positives are possible.

## Validation and rollback

Run `python3 scripts/validate.py` from the repository root. Validation checks format, duplicates, sorting and public-looking domain syntax; it does not verify runtime compatibility or whether a domain should be blocked. Inspect changes before promotion. To roll back, restore a known-good feed from Git history or use a raw URL pinned to its commit SHA, then refresh the remote rules. Do not automatically promote beta.
