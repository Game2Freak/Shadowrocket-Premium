# Changelog

## 1.1.0 Stable (profile v2.5) — 2027-01-01

- Promote the five analytics collection suffixes from the device-tested Away beta into stable (45 entries total). No removals and no changes to beta.
- Preserve all diagnostic, validation and dependency-monitoring features from beta 3.
- Retain the pinned 40-entry baseline for rollback. Existing stable profiles receive the rules at their next successful remote refresh; no new profile import is required.
- Home/Public Wi-Fi compatibility with the new stable feed should still be checked on-device.

## 1.1.0-beta.3 — 2027-01-01

- Detailed upstream row diagnostics, byte-vs-normalized-rule change detection, HTTP/error details and review annotations.
- Upgrade checkout and upload-artifact to verified Node 24 runtime revisions, pinned by commit SHA.
- Weekly Dependabot workflow dependency monitoring (PRs only, no automatic merge).
- Existing 40 stable and 45 beta domain entries unchanged; no device changes required.

## 1.1.0-beta.2 — 2027-01-01

- Daily and manual read-only Sukka/OISD upstream health checks; report counts, normalized fingerprints, failures and large changes.
- Compare against the previous successful metadata report, when available; no upstream data mirroring or automated promotion.
- Local rule change summaries on validation runs, unit tests, and immutable rollback references.
- Compatibility troubleshooting guidance; no speculative exceptions.
- Stable and beta lists unchanged at 40 and 45 entries respectively. No iPhone configuration changes needed.

## 1.1.0-beta.1 — 2027-01-01

- Beta only: 5 additional documented analytics collection domain suffixes (45 total). Stable remains unchanged at 40.
- Retain existing DNS-based threat protection; no independent malware list added.
- Add protected-domain and redundant-suffix validation and compatibility guidance.
- No automatic promotion or automatic upstream-list mirroring; review and device test first.

Sources: [Amplitude event collection](https://amplitude.com/docs/apis/analytics/http-api-quickstart), [Google Analytics collection](https://developers.google.com/analytics/devguides/collection/protocol/ga4/reference), [Microsoft Clarity collection](https://learn.microsoft.com/en-us/clarity/setup-and-installation/clarity-setup).

## 1.0.0 — 2027-01-01

- Initial stable and beta feeds, each containing 40 identical, alphabetically sorted domain suffixes.
- No new blocking domains compared with the baseline.
- Added validation and rollback instructions.
