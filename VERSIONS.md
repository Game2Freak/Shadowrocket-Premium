# Known-good rollback references

These immutable Git commits pin only the custom Premium list; the upstream Sukka/OISD URLs in local profiles may still change. Replace just the Premium DOMAIN-SET URL, refresh the rules, and retain your known-good local profile.

| Device-tested channel | Pinned raw URL |
| --- | --- |
| v2.4 stable (40 entries) | [stable baseline](https://raw.githubusercontent.com/Game2Freak/Shadowrocket-Premium/e1c4e8bec339415e7fb330efb358f756b369c0fb/stable/ads-tracking.list) |
| v2.5 beta 1 (45 entries) | [beta 1 baseline](https://raw.githubusercontent.com/Game2Freak/Shadowrocket-Premium/87f2132446516a98fbee97eff4827a9989961752/beta/ads-tracking.list) |

Beta 2 changes monitoring and reporting only; the beta 1 list is identical. For normal updates use the main-branch channel URL; for rollback use the pinned one temporarily. Restore the main channel after the problem is corrected.
